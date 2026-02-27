import scrapy
from urllib.parse import urljoin, quote
from typing import List, Set
from media_sentiment.items import ArticleItem
from media_sentiment.config import get_outlets_by_keys, get_outlet_config


class NewsSpider(scrapy.Spider):
    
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
        super(NewsSpider, self).__init__(*args, **kwargs)
        
        
        self.keywords = keywords or []
        self.start_date = None
        self.end_date = None
        self.source_keys = source_keys or []
        
        if start_date_str and end_date_str:
            from media_sentiment.date_utils import parse_user_date
            self.start_date = parse_user_date(start_date_str)
            self.end_date = parse_user_date(end_date_str)
        
        self.outlets = get_outlets_by_keys(self.source_keys)
        
        self.visited_urls: Set[str] = set()
        
        self.final_results: List[dict] = []
    
    def start_requests(self):
        if not self.keywords:
            self.logger.warning("No keywords provided. Spider will not crawl.")
            return
        
        if not self.outlets:
            self.logger.warning("No outlets configured. Spider will not crawl.")
            return
        
        for source_key, outlet_config in self.outlets.items():
            search_template = outlet_config.get("search_url_template", "")
            base_url = outlet_config.get("base_url", "")
            
            for keyword in self.keywords:
                if "{query}" in search_template:
                    query_encoded = quote(keyword)
                    search_url = search_template.format(query=query_encoded)
                else:
                    search_url = search_template
                
                yield scrapy.Request(
                    url=search_url,
                    callback=self.parse_search_results,
                    meta={
                        "source_key": source_key,
                        "outlet_config": outlet_config,
                        "keyword": keyword,
                    },
                    dont_filter=True,  
                )
    
    def parse_search_results(self, response):
        source_key = response.meta.get("source_key")
        outlet_config = response.meta.get("outlet_config", {})
        keyword = response.meta.get("keyword", "")
        
        self.logger.info(f"Parsing search results for {source_key} with keyword: {keyword}")
        self.logger.debug(f"Search URL: {response.url}")
        
        article_links_selector = outlet_config.get("selectors", {}).get("article_links", "a")
        
        article_links = []
        for selector in article_links_selector.split(", "):
            selector = selector.strip()
            if selector:
                links = response.css(selector + "::attr(href)").getall()
                article_links.extend(links)
                self.logger.debug(f"Found {len(links)} links with selector: {selector}")
        
        if not article_links:
            self.logger.warning(f"No article links found with configured selectors for {source_key}, trying generic approach")
            all_links = response.css("a::attr(href)").getall()
            base_url = outlet_config.get("base_url", "")
            for link in all_links:
                if not link:
                    continue
                full_url = urljoin(base_url, link)
                if (full_url.startswith("http") and 
                    not any(x in full_url.lower() for x in [
                        "#", "javascript:", "tel:", "mailto:", 
                        "/category/", "/tag/", "/author/", "/page/", 
                        "/search/", "/contact", "/about", "/login",
                        "/register", "/privacy", "/terms"
                    ]) and
                    not full_url.endswith((".jpg", ".png", ".gif", ".pdf", ".zip"))):
                    article_links.append(full_url)
        
        self.logger.info(f"Found {len(article_links)} potential article links for {source_key}")
        
        seen = set()
        for link in article_links:
            full_url = urljoin(response.url, link)
            
            if full_url in self.visited_urls or full_url in seen:
                continue
            
            seen.add(full_url)
            self.visited_urls.add(full_url)
            
            yield scrapy.Request(
                url=full_url,
                callback=self.parse_article,
                meta={
                    "source_key": source_key,
                    "outlet_config": outlet_config,
                },
            )
        
        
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
        source_key = response.meta.get("source_key")
        outlet_config = response.meta.get("outlet_config", {})
        selectors = outlet_config.get("selectors", {})
        
        title = None
        title_selectors = selectors.get("title", "h1").split(", ")
        for selector in title_selectors:
            title_elem = response.css(selector).get()
            if title_elem:
                title = response.css(selector + "::text").get()
                if title:
                    title = title.strip()
                    break
        
        if not title:
            title = response.css("title::text").get()
            if title:
                title = title.strip()
        
        date_str = None
        date_selectors = selectors.get("date", "").split(", ")
        
        for selector in date_selectors:
            selector = selector.strip()
            if not selector:
                continue
            if selector == "[datetime]":
                date_str = response.css("time::attr(datetime)").get()
            else:
                date_str = response.css(selector + "::text").get()
            if date_str:
                date_str = date_str.strip()
                if date_str:
                    break
        
        if not date_str:
            meta_selector = outlet_config.get("date_meta_selector", "")
            if meta_selector:
                date_str = response.css(meta_selector + "::attr(content)").get()
                if date_str:
                    date_str = date_str.strip()
        
        if not date_str:
            for meta_attr in ['meta[property="article:published_time"]', 
                             'meta[name="publish-date"]',
                             'meta[name="date"]',
                             'meta[property="og:published_time"]']:
                date_str = response.css(f'{meta_attr}::attr(content)').get()
                if date_str:
                    date_str = date_str.strip()
                    break
        
        body_parts = []
        body_selectors = selectors.get("body", "article").split(", ")
        
        for selector in body_selectors:
            paragraphs = response.css(selector + " p::text").getall()
            if paragraphs:
                body_parts = paragraphs
                break
        
        if not body_parts:
            body_parts = response.css("p::text").getall()
        
        body = " ".join(p.strip() for p in body_parts if p.strip())
        
        item = ArticleItem()
        item["source_key"] = source_key
        item["source"] = outlet_config.get("label", source_key)
        item["url"] = response.url
        item["title"] = title or ""
        item["date"] = date_str or ""
        item["body"] = body
        
        yield item

