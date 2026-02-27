from typing import Dict, Any

MEDIA_OUTLETS: Dict[str, Dict[str, Any]] = {
    "telegrafi": {
        "source_key": "telegrafi",
        "label": "Telegrafi",
        "base_url": "https://www.telegrafi.com",
        "search_url_template": "https://www.telegrafi.com/search/?q={query}",
        "selectors": {
            "article_links": "article a, .post-title a, .entry-title a, h2 a, h3 a, .search-result a",
            "title": "h1, .post-title, .entry-title, article h1",
            "date": ".date, .post-date, time, [datetime], .published-date, .article-date",
            "body": ".post-content, .entry-content, article .content, .article-body, .post-body",
        },
        "date_format": "%d.%m.%Y",  
        "date_meta_selector": 'meta[property="article:published_time"], meta[name="publish-date"]',
    },
    
    "indeksonline": {
        "source_key": "indeksonline",
        "label": "Indeks Online",
        "base_url": "https://indeksonline.net",
        "search_url_template": "https://indeksonline.net/?s={query}",
        "selectors": {
            "article_links": "article a, .post-title a, .entry-title a, h2 a, .search-results a",
            "title": "h1, .post-title, .entry-title, article h1",
            "date": ".date, .post-date, time, .published, .article-date",
            "body": ".post-content, .entry-content, article .content, .article-body",
        },
        "date_format": "%d.%m.%Y",
        "date_meta_selector": 'meta[property="article:published_time"]',
    },
    
    "insajderi": {
        "source_key": "insajderi",
        "label": "Insajderi",
        "base_url": "https://insajderi.com",
        "search_url_template": "https://insajderi.com/?s={query}",
        "selectors": {
            "article_links": "article a, .post-title a, .entry-title a, h2 a, .search-result a",
            "title": "h1, .post-title, .entry-title, article h1",
            "date": ".date, .post-date, time, .published-date, .article-date",
            "body": ".post-content, .entry-content, article .content, .article-body, .post-body",
        },
        "date_format": "%d.%m.%Y",
        "date_meta_selector": 'meta[property="article:published_time"]',
    },
}


def get_outlet_config(source_key: str) -> Dict[str, Any]:
    """Get configuration for a specific outlet."""
    return MEDIA_OUTLETS.get(source_key, {})


def get_all_outlet_keys() -> list:
    """Get list of all configured outlet keys."""
    return list(MEDIA_OUTLETS.keys())


def get_outlets_by_keys(source_keys: list) -> Dict[str, Dict[str, Any]]:
    """Get configurations for specified outlet keys."""
    if not source_keys:
        return MEDIA_OUTLETS
    return {key: MEDIA_OUTLETS[key] for key in source_keys if key in MEDIA_OUTLETS}

