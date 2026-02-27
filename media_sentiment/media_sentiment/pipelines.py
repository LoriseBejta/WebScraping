from datetime import date
from typing import List, Dict, Any
from scrapy.exceptions import DropItem
from media_sentiment.keyword_utils import match_keywords, contains_any_keyword
from media_sentiment.date_utils import date_in_range, parse_article_date
from media_sentiment.sentiment import classify_sentiment
from media_sentiment.config import get_outlet_config

_pipeline_results = []


class ArticlePipeline:
    def __init__(self):
        self.keywords: List[str] = []
        self.start_date: date = None
        self.end_date: date = None
        self.processed_articles: List[Dict[str, Any]] = []
    
    def open_spider(self, spider):
        self.keywords = getattr(spider, "keywords", [])
        self.start_date = getattr(spider, "start_date", None)
        self.end_date = getattr(spider, "end_date", None)
        self.processed_articles = []
    
    def process_item(self, item, spider):
        outlet_config = get_outlet_config(item.get("source_key", ""))
        date_format = outlet_config.get("date_format")
        
        date_str = item.get("date")
        if isinstance(date_str, str):
            article_date = parse_article_date(date_str, date_format)
        elif isinstance(date_str, date):
            article_date = date_str
        else:
            article_date = None
        
        if not article_date:
            spider.logger.debug(f"No valid date found for article: {item.get('url')} (date_str: {date_str})")
            raise DropItem(f"No valid date found for article: {item.get('url')}")
        
        if self.start_date and self.end_date:
            if not date_in_range(article_date, self.start_date, self.end_date):
                spider.logger.debug(f"Article date {article_date} outside range {self.start_date} to {self.end_date} for: {item.get('url')}")
                raise DropItem(f"Article date {article_date} outside range {self.start_date} to {self.end_date}")
        
        title = item.get("title", "")
        body = item.get("body", "")
        article_text = f"{title} {body}".strip()
        
        if self.keywords:
            if not contains_any_keyword(article_text, self.keywords):
                spider.logger.debug(f"No keywords matched for article: {item.get('url')} (title: {item.get('title', '')[:50]})")
                raise DropItem(f"No keywords matched for article: {item.get('url')}")
            
            matched = match_keywords(article_text, self.keywords)
            item["keywords_matched"] = matched
            spider.logger.debug(f"Article matched keywords: {matched} - {item.get('url')}")
        else:
            item["keywords_matched"] = []
        
        snippet_length = 280
        if body:
            snippet = body[:snippet_length].strip()
            if len(body) > snippet_length:
                snippet += "..."
        else:
            snippet = title[:snippet_length] if title else ""
        
        item["snippet"] = snippet
        
        sentiment_text = article_text[:5000]  
        item["sentiment"] = classify_sentiment(sentiment_text)
        
        item["date"] = article_date.isoformat() if article_date else None
        
        article_dict = {
            "source_key": item.get("source_key"),
            "source_label": item.get("source"), 
            "url": item.get("url"),
            "title": item.get("title"),
            "date": item.get("date"),
            "snippet": item.get("snippet"),
            "keywords_matched": item.get("keywords_matched", []),  
            "sentiment": item.get("sentiment"),
        }
        self.processed_articles.append(article_dict)
        
        _pipeline_results.append(article_dict)
        
        return item
    
    def close_spider(self, spider):
        spider.final_results = self.processed_articles

