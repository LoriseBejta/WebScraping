from typing import List, Dict, Any, Optional
from datetime import date
from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings
from media_sentiment.spiders.news_spider import NewsSpider
from media_sentiment.config import get_all_outlet_keys

_crawl_results: List[Dict[str, Any]] = []

try:
    from media_sentiment.pipelines import _pipeline_results
except ImportError:
    _pipeline_results = []


def run_search(
    keywords: List[str],
    start_date_str: str,
    end_date_str: str,
    selected_sources: Optional[List[str]] = None
) -> List[Dict[str, Any]]:
    
    return run_search_sync(keywords, start_date_str, end_date_str, selected_sources)


def run_search_sync(
    keywords: List[str],
    start_date_str: str,
    end_date_str: str,
    selected_sources: Optional[List[str]] = None
) -> List[Dict[str, Any]]:
    
    if not keywords:
        raise ValueError("keywords list cannot be empty")
    
    if not start_date_str or not end_date_str:
        raise ValueError("start_date_str and end_date_str are required")
    
    if not selected_sources:
        selected_sources = get_all_outlet_keys()
    
    global _crawl_results
    _crawl_results.clear()
    
    try:
        from media_sentiment.pipelines import _pipeline_results
        _pipeline_results.clear()
    except ImportError:
        pass
    
    settings = get_project_settings()
    
    process = CrawlerProcess(settings)
    
    spider_kwargs = {
        "keywords": keywords,
        "start_date_str": start_date_str,
        "end_date_str": end_date_str,
        "source_keys": selected_sources,
    }
    
    process.crawl(NewsSpider, **spider_kwargs)
    
    process.start()
    
    try:
        from media_sentiment.pipelines import _pipeline_results
        results = _pipeline_results.copy()
    except ImportError:
        results = _crawl_results.copy()
    
    return results

