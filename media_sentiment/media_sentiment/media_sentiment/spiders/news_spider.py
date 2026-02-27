"""
Main Scrapy spider for crawling news articles from multiple outlets.
"""

import scrapy
from urllib.parse import urljoin, quote
from typing import List, Set
from media_sentiment.items import ArticleItem
from media_sentiment.config import get_outlets_by_keys, get_outlet_config


class NewsSpider(scrapy.Spider):
    """
    Spider that crawls multiple news outlets based on keywords and date range.
    
    For each outlet and keyword:
    1. Builds search URL
    2. Extracts article links from search results
    3. Visits each article page
    4. Extracts title, date, body
    5. Pipeline filters by date/keywords and adds sentiment
    """
    
    name = "news"
    
    def __init__(
        self,
        keywords: List[str] = None,
        start_date_str: str = None,
        end_date_str: str = None,
        source_keys: List[str] = None,
        *args,
        **kwargs
    ):
        """
        Initialize spider with search parameters.
        
        Args:
            keywords: List of keyword strings to search for
            start_date_str: Start date in DD/MM/YYYY format
            end_date_str: End date in DD/MM/YYYY format
            source_keys: List of outlet source keys (e.g. ["telegrafi", "indeksonline"])
        """
        super(NewsSpider, self).__init__(*args, **kwargs)
        
        # Store parameters for pipeline
        self.keywords = keywords or []
        self.start_date = None
        self.end_date = None
        self.source_keys = source_keys or []
        
        # Parse dates
        if start_date_str and end_date_str:
            from media_sentiment.date_utils import parse_user_date
            self.start_date = parse_user_date(start_date_str)
            self.end_date = parse_user_date(end_date_str)
        
        # Get outlet configurations
        self.outlets = get_outlets_by_keys(self.source_keys)
        
        # Track visited URLs to avoid duplicates
        self.visited_urls: Set[str] = set()
        
        # Store final results
        self.final_results: List[dict] = []
    
    def start_requests(self):
        """Generate initial requests for each outlet and keyword combination."""
        if not self.keywords:
            self.logger.warning("No keywords provided. Spider will not crawl.")
            return
        
        if not self.outlets:
            self.logger.warning("No outlets configured. Spider will not crawl.")
            return
        
        # Generate search requests for each outlet and keyword
        for source_key, outlet_config in self.outlets.items():
            search_template = outlet_config.get("search_url_template", "")
            base_url = outlet_config.get("base_url", "")
            
            for keyword in self.keywords:
                # Build search URL
                if "{query}" in search_template:
                    query_encoded = quote(keyword)
                    search_url = search_template.format(query=query_encoded)
                else:
                    search_url = search_template
                
                # Create request for search results page
                yield scrapy.Request(
                    url=search_url,
                    callback=self.parse_search_results,
                    meta={
                        "source_key": source_key,
                        "outlet_config": outlet_config,
                        "keyword": keyword,
                    },
                    dont_filter=True,  # Allow same search URL for different keywords
                )
    
    def parse_search_results(self, response):
        """
        Parse search results page and extract article links.
        
        Args:
            response: Scrapy response object
        """
        source_key = response.meta.get("source_key")
        outlet_config = response.meta.get("outlet_config", {})
        keyword = response.meta.get("keyword", "")
        
        self.logger.info(f"Parsing search results for {source_key} with keyword: {keyword}")
        
        # Get selector for article links
        article_links_selector = outlet_config.get("selectors", {}).get("article_links", "a")
        
        # Extract article links
        article_links = []
        for selector in article_links_selector.split(", "):
            links = response.css(selector + "::attr(href)").getall()
            article_links.extend(links)
        
        # Also try generic approach: all links that look like articles
        if not article_links:
            all_links = response.css("a::attr(href)").getall()
            base_url = outlet_config.get("base_url", "")
            for link in all_links:
                full_url = urljoin(base_url, link)
                # Filter out non-article links
                if (full_url.startswith("http") and 
                    not any(x in full_url.lower() for x in [
                        "#", "javascript:", "tel:", "mailto:", 
                        "/category/", "/tag/", "/author/", "/page/", 
                        "/search/", "/contact", "/about"
                    ])):
                    article_links.append(full_url)
        
        # Deduplicate and visit each article
        seen = set()
        for link in article_links:
            # Make URL absolute
            full_url = urljoin(response.url, link)
            
            # Skip if already visited
            if full_url in self.visited_urls or full_url in seen:
                continue
            
            seen.add(full_url)
            self.visited_urls.add(full_url)
            
            # Request article page
            yield scrapy.Request(
                url=full_url,
                callback=self.parse_article,
                meta={
                    "source_key": source_key,
                    "outlet_config": outlet_config,
                },
            )
        
        # Handle pagination if present
        # Look for "next page" links
        next_page_selectors = [
            "a.next::attr(href)",
            ".pagination a.next::attr(href)",
            ".pager a.next::attr(href)",
            "a[rel='next']::attr(href)",
        ]
        
        for selector in next_page_selectors:
            next_page = response.css(selector).get()
            if next_page:
                next_url = urljoin(response.url, next_page)
                yield scrapy.Request(
                    url=next_url,
                    callback=self.parse_search_results,
                    meta=response.meta,
                )
                break
    
    def parse_article(self, response):
        """
        Parse individual article page and extract content.
        
        Args:
            response: Scrapy response object
        """
        source_key = response.meta.get("source_key")
        outlet_config = response.meta.get("outlet_config", {})
        selectors = outlet_config.get("selectors", {})
        
        # Extract title
        title = None
        title_selectors = selectors.get("title", "h1").split(", ")
        for selector in title_selectors:
            title_elem = response.css(selector).get()
            if title_elem:
                # Use Selector to get text
                title = response.css(selector + "::text").get()
                if title:
                    title = title.strip()
                    break
        
        # Fallback: use page title
        if not title:
            title = response.css("title::text").get()
            if title:
                title = title.strip()
        
        # Extract date
        date_str = None
        date_selectors = selectors.get("date", "").split(", ")
        
        # Try CSS selectors first
        for selector in date_selectors:
            if selector == "[datetime]":
                # Look for time element with datetime attribute
                date_str = response.css("time::attr(datetime)").get()
            else:
                date_str = response.css(selector + "::text").get()
            if date_str:
                date_str = date_str.strip()
                break
        
        # Try meta tags
        if not date_str:
            meta_selector = outlet_config.get("date_meta_selector", "")
            if meta_selector:
                date_str = response.css(meta_selector + "::attr(content)").get()
        
        # Extract body
        body_parts = []
        body_selectors = selectors.get("body", "article").split(", ")
        
        for selector in body_selectors:
            paragraphs = response.css(selector + " p::text").getall()
            if paragraphs:
                body_parts = paragraphs
                break
        
        # Fallback: get all paragraphs
        if not body_parts:
            body_parts = response.css("p::text").getall()
        
        # Join body text
        body = " ".join(p.strip() for p in body_parts if p.strip())
        
        # Create article item
        item = ArticleItem()
        item["source_key"] = source_key
        item["source"] = outlet_config.get("label", source_key)
        item["url"] = response.url
        item["title"] = title or ""
        item["date"] = date_str or ""
        item["body"] = body
        
        yield item

