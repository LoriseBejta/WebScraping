import os
import time
import json
import hashlib
import pickle
import re
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timedelta, date as date_type

try:
    from dateutil import parser as date_parser
except ImportError:
    date_parser = None

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter, Retry
from urllib.parse import urljoin


BANKS = {
    "BQK": [
        "https://bqk-kos.org/",
        "https://www.bqk-kos.org/",
    ],
    "TEB": [
        "https://teb-kos.com/",
        "https://www.tebglobal.com/",
    ],
    "Raiffeisen": [
        "https://www.raiffeisenbank.com/",
        "https://www.raiffeisen-kosovo.com/",
    ],
}


def get_available_banks() -> Dict:
    return BANKS



MEDIA_OUTLETS = {
    "Telegrafi": {
        "home": "https://www.telegrafi.com/",
        "search": "https://www.telegrafi.com/search/?q={query}",
        "article_selectors": {
            "links": [
                "article a", ".post-title a", ".entry-title a", "h2 a", "h3 a",
                ".article-title a", ".news-item a", ".post a", ".entry a",
                ".search-result a", ".result-item a", "main article a"
            ],
            "title": ["h1", ".post-title", ".entry-title", "title", "article h1", ".article-title", ".entry-header h1"],
            "date": [
                ".date", ".post-date", "time", "[datetime]", ".published-date", 
                ".article-date", ".entry-date", "time[datetime]", ".meta-date",
                "meta[property='article:published_time']", "meta[name='publish-date']"
            ],
            "content": [
                ".post-content", ".entry-content", "article", ".content", 
                ".article-content", ".entry-body", ".post-body", "main article",
                ".article-text", ".story-content"
            ]
        }
    },
    "Indeks Online": {
        "home": "https://indeksonline.net/",
        "search": "https://indeksonline.net/?s={query}",
        "article_selectors": {
            "links": [
                "article a", ".post-title a", ".entry-title a", "h2 a", "h3 a",
                ".article-title a", ".post a", ".entry a", ".search-result a",
                ".result-item a", "main article a", ".news-item a"
            ],
            "title": [
                "h1", ".post-title", ".entry-title", "article h1", 
                ".article-title", ".entry-header h1", "title"
            ],
            "date": [
                ".date", ".post-date", "time", ".published-date", 
                ".article-date", ".entry-date", "time[datetime]",
                "meta[property='article:published_time']", "meta[name='publish-date']"
            ],
            "content": [
                ".post-content", ".entry-content", "article", 
                ".article-content", ".entry-body", ".post-body",
                "main article", ".article-text", ".story-content"
            ]
        }
    },
    "Koha": {
        "home": "https://www.koha.net/",
        "search": "https://www.koha.net/ekonomi",  
        "article_selectors": {
            "links": [
                "article a", ".post-title a", ".entry-title a", "h2 a", "h3 a",
                ".article-title a", ".post a", ".entry a", ".search-result a",
                ".result-item a", "main article a", ".news-item a",
                "h2 a", "h3 a", "h4 a", ".article-link a",
                "main a", ".content a", ".article-list a"
            ],
            "title": [
                "h1", ".post-title", ".entry-title", "article h1",
                ".article-title", ".entry-header h1", "title",
                "h1.article-title", "h1.entry-title"
            ],
            "date": [
                ".date", ".post-date", "time", ".published-date",
                ".article-date", ".entry-date", "time[datetime]",
                "meta[property='article:published_time']", "meta[name='publish-date']",
                "meta[property='og:published_time']"
            ],
            "content": [
                ".post-content", ".entry-content", "article",
                ".article-content", ".entry-body", ".post-body",
                "main article", ".article-text", ".story-content",
                ".article-body", ".content-body", ".article-main"
            ]
        }
    },
    "Blic": {
        "home": "https://gazetablic.com/",
        "search": "https://gazetablic.com/?s={query}",
        "article_selectors": {
            "links": [
                "article a", ".post-title a", ".entry-title a", "h2 a", "h3 a",
                ".article-title a", ".post a", ".entry a", ".search-result a",
                ".result-item a", "main article a", ".news-item a"
            ],
            "title": [
                "h1", ".post-title", ".entry-title", "article h1",
                ".article-title", ".entry-header h1", "title"
            ],
            "date": [
                ".date", ".post-date", "time", ".published-date",
                ".article-date", ".entry-date", "time[datetime]",
                "meta[property='article:published_time']", "meta[name='publish-date']"
            ],
            "content": [
                ".post-content", ".entry-content", "article",
                ".article-content", ".entry-body", ".post-body",
                "main article", ".article-text", ".story-content"
            ]
        }
    },
    "ABC News": {
        "home": "https://www.abcnews.al/",
        "search": "https://www.abcnews.al/kategoria/ekonomi/",  
        "article_selectors": {
            "links": [
                "article a", ".post-title a", ".entry-title a", "h2 a", "h3 a",
                ".article-title a", ".post a", ".entry a", ".search-result a",
                ".result-item a", "main article a", ".news-item a",
                "h2 a", "h3 a", ".article-link a",
                "a[href^='/']:not([href*='/kategoria/']):not([href*='/emisione/']):not([href*='/moti/'])",
                "main a", ".content a", ".article-list a"
            ],
            "title": [
                "h1", ".post-title", ".entry-title", "article h1",
                ".article-title", ".entry-header h1", "title",
                ".article-heading", "h1.entry-title", "h1.article-title"
            ],
            "date": [
                ".date", ".post-date", "time", ".published-date",
                ".article-date", ".entry-date", "time[datetime]",
                "._schedule", ".schedule", "[class*='schedule']",
                "span._schedule", "span.schedule", 
                "meta[property='article:published_time']", "meta[name='publish-date']",
                "meta[property='og:published_time']"
            ],
            "content": [
                ".post-content", ".entry-content", "article",
                ".article-content", ".entry-body", ".post-body",
                "main article", ".article-text", ".story-content",
                ".article-body", ".content-body", ".article-main"
            ]
        }
    },
}

BANK_KEYWORDS = [
    "BQK",
    "Banka Qendrore e Kosovës",
    "banka qendrore e kosovës",
    "banka qendrore e kosoves",
    "Raiffeisen",
    "Raiffeisen Bank",
    "Banka Raiffeisen",
    "TEB",
    "Banka TEB",
    "Banka Teb",
    "Zgjedhjet",
    "Zgjedhjet ne Kosove",
    "Zgjedhjet 2025",
    "Zgjdhjet 2025",
    "kredite",
    "Kredite",
    "Kreditë",
    "Kreditimi",
    "Banka",
    "bankat",
    "Financat",
    "financat",
    "Inflacioni",
    "inflacioni",
    "bizneset",
    "bizneseve",
    "ekonomia",
    "Ekonomia",
    "ekonomi",
    "Ekonomi",
    "tregtia",
    "Tregtia",
    "investime",
    "Investime",
    "investim",
    "Investim"
]


def expand_keywords(keywords: List[str]) -> List[str]:
    expanded = []
    seen_normalized = set()
    
    import unicodedata
    def normalize_text(text):
        if not text:
            return ""
        text = text.lower()
        text = unicodedata.normalize("NFD", text)
        text = "".join(char for char in text if unicodedata.category(char) != "Mn")
        return text
    
    for keyword in keywords:
        if not keyword:
            continue
        
        keyword_lower = keyword.lower().strip()
        normalized = normalize_text(keyword_lower)
        
        if normalized not in seen_normalized:
            expanded.append(keyword)
            seen_normalized.add(normalized)
        
        if normalized in ["bqk", "banka qendrore e kosoves", "banka qendrore e kosovës"]:
            bqk_variations = [
                "BQK",
                "bqk",
                "Banka Qendrore e Kosovës",
                "banka qendrore e kosovës",
                "banka qendrore e kosoves",
                "Banka Qendrore e Kosoves",
                "bankës qendrore",
                "bankes qendrore"
            ]
            for var in bqk_variations:
                var_norm = normalize_text(var)
                if var_norm not in seen_normalized:
                    expanded.append(var)
                    seen_normalized.add(var_norm)
        
        if normalized in ["ekonomia", "ekonomi", "ekonomise", "ekonomike", "ekonomive"]:
            economia_variations = [
                "ekonomia",
                "Ekonomia",
                "ekonomi",
                "Ekonomi",
                "ekonomise",
                "Ekonomise",
                "ekonomisë",
                "Ekonomisë",
                "ekonomike",
                "Ekonomike",
                "ekonomive",
                "Ekonomive",
                "ekonomik",
                "Ekonomik",
                "ekonomikeve",
                "Ekonomikeve"
            ]
            for var in economia_variations:
                var_norm = normalize_text(var)
                if var_norm not in seen_normalized:
                    expanded.append(var)
                    seen_normalized.add(var_norm)
    
    return expanded


def get_media_outlets() -> Dict:
    return MEDIA_OUTLETS


def parse_article_date(soup: BeautifulSoup, outlet_name: str) -> Optional[datetime]:
    
    if date_parser is None:
        return None
    
    albanian_months = {
        'janar': 1, 'janari': 1, 'jan': 1,
        'shkurt': 2, 'shkurti': 2, 'shk': 2,
        'mars': 3, 'marsi': 3, 'mar': 3,
        'prill': 4, 'prilli': 4, 'pri': 4,
        'maj': 5, 'maji': 5,
        'qershor': 6, 'qershori': 6, 'qer': 6,
        'korrik': 7, 'korriku': 7, 'kor': 7,
        'gusht': 8, 'gushti': 8, 'gus': 8,
        'shtator': 9, 'shtatori': 9, 'sht': 9,
        'tetor': 10, 'tetori': 10, 'tet': 10,
        'nëntor': 11, 'nëntori': 11, 'nën': 11, 'nentor': 11, 'nentori': 11,
        'dhjetor': 12, 'dhjetori': 12, 'dhj': 12
    }
    
    outlet_config = MEDIA_OUTLETS.get(outlet_name, {})
    selectors = outlet_config.get("article_selectors", {}).get("date", [])
    
    for selector in selectors:
        if selector == "[datetime]":
            time_elem = soup.find("time", datetime=True)
            if time_elem and time_elem.get("datetime"):
                try:
                    return date_parser.parse(time_elem["datetime"])
                except:
                    pass
        else:
            elem = soup.select_one(selector)
            if not elem and selector.startswith("span."):
                elem = soup.select_one(selector.replace("span.", ""))
            if not elem and selector.startswith("."):
                class_name = selector.replace(".", "").replace("_", "")
                elem = soup.find(class_=lambda x: x and class_name in str(x).lower())
            
            if elem:
                date_text = elem.get_text(strip=True)
                if not date_text and elem.get("content"):
                    date_text = elem.get("content")
                if date_text:
                    abc_pattern = r'(\d{1,2}):\d{2}\s*-\s*(\d{1,2})\s+([a-zë]+)[,\s]+(\d{4})'
                    match = re.search(abc_pattern, date_text.lower())
                    if match:
                        try:
                            day = int(match.group(2))
                            month_name = match.group(3).strip().rstrip(',')
                            year = int(match.group(4))
                            month = albanian_months.get(month_name)
                            if month:
                                return datetime(year, month, day)
                        except (ValueError, KeyError):
                            pass
                    
                    albanian_pattern = r'(\d{1,2})\s+([a-zë]+)[,\s]+(\d{4})'
                    match = re.search(albanian_pattern, date_text.lower())
                    if match:
                        try:
                            day = int(match.group(1))
                            month_name = match.group(2).strip().rstrip(',')
                            year = int(match.group(3))
                            month = albanian_months.get(month_name)
                            if month:
                                return datetime(year, month, day)
                        except (ValueError, KeyError):
                            pass
                    
                    try:
                        return date_parser.parse(date_text, fuzzy=True)
                    except:
                        pass
    
    for meta in soup.find_all("meta", property=["article:published_time", "og:published_time"]):
        if meta.get("content"):
            try:
                return date_parser.parse(meta["content"])
            except:
                pass
    
    for meta in soup.find_all("meta", attrs={"name": ["publish-date", "date", "pubdate"]}):
        if meta.get("content"):
            try:
                return date_parser.parse(meta["content"])
            except:
                pass
    
    text = soup.get_text()[:1000]  
    
    albanian_pattern = r'(\d{1,2})\s+([a-zë]+)\s+(\d{4})'
    match = re.search(albanian_pattern, text.lower())
    if match:
        try:
            day = int(match.group(1))
            month_name = match.group(2).strip()
            year = int(match.group(3))
            month = albanian_months.get(month_name)
            if month:
                return datetime(year, month, day)
        except (ValueError, KeyError):
            pass
    
    date_patterns = [
        r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}',
        r'\d{4}[/-]\d{1,2}[/-]\d{1,2}',
        r'\w+\s+\d{1,2},?\s+\d{4}',
    ]
    for pattern in date_patterns:
        matches = re.findall(pattern, text)
        if matches:
            try:
                return date_parser.parse(matches[0], fuzzy=True)
            except:
                pass
    
    return None


def analyze_sentiment(text: str, keywords: List[str]) -> str:
    text_lower = text.lower()
    
    positive_words = [
        "sukses", "rritje", "pozitiv", "mirë", "të mira", "përmirësim",
        "fitim", "rrit", "zhvillim", "përparim", "ekselent", "shkëlqyer",
        "success", "growth", "positive", "good", "improvement", "profit",
        "increase", "development", "progress", "excellent", "outstanding"
    ]
    
    negative_words = [
        "problem", "krizë", "rënie", "negativ", "keq", "dështim", "humbje",
        "ankim", "kritikë", "skandal", "korrupsion", "paditje", "gjobë",
        "crisis", "decline", "negative", "bad", "failure", "loss", "complaint",
        "criticism", "scandal", "corruption", "lawsuit", "fine"
    ]
    
    positive_count = sum(1 for word in positive_words if word in text_lower)
    negative_count = sum(1 for word in negative_words if word in text_lower)
    
    if positive_count > negative_count and positive_count > 0:
        return "positive"
    elif negative_count > positive_count and negative_count > 0:
        return "negative"
    else:
        return "neutral"


def extract_article_links(soup: BeautifulSoup, base_url: str, outlet_name: str) -> List[str]:
    outlet_config = MEDIA_OUTLETS.get(outlet_name, {})
    selectors = outlet_config.get("article_selectors", {}).get("links", [])
    
    article_links = set()
    is_abc_news = "abcnews.al" in base_url.lower()
    is_koha = "koha.net" in base_url.lower()
    
    for selector in selectors:
        links = soup.select(selector)
        for link in links:
            href = link.get("href", "")
            if href:
                full_url = urljoin(base_url, href)
                
                excluded_patterns = ["#", "javascript:", "tel:", "mailto:", "/category/", "/tag/", "/author/", "/page/"]
                
                if is_abc_news:
                    excluded_patterns.extend(["/kategoria/", "/emisione/", "/edicionet/", "/moti/", "/life/", "/opinion/"])
                    if "/kategoria/" in full_url.lower():
                        continue
                
                if is_koha:
                    if full_url.lower().endswith("/ekonomi") or full_url.lower().endswith("/ekonomi/"):
                        continue 
                
                if (full_url.startswith("http") and 
                    not any(x in full_url.lower() for x in excluded_patterns)):
                    article_links.add(full_url)
    
    if not article_links:
        for a in soup.find_all("a", href=True):
            href = a.get("href", "")
            text = a.get_text(strip=True)
            if (href and text and len(text) > 10 and 
                (href.startswith("http") or href.startswith("/"))):
                full_url = urljoin(base_url, href)
                
                excluded_patterns = ["#", "javascript:", "tel:", "mailto:", "/category/", "/tag/", "/author/", "/page/", "/search/"]
                
                if is_abc_news:
                    excluded_patterns.extend(["/kategoria/", "/emisione/", "/edicionet/", "/moti/", "/life/", "/opinion/"])
                    if "/kategoria/" in full_url.lower():
                        continue
                
                if is_koha:
                    if full_url.lower().endswith("/ekonomi") or full_url.lower().endswith("/ekonomi/"):
                        continue  
                
                if (full_url.startswith("http") and 
                    not any(x in full_url.lower() for x in excluded_patterns) and
                    not full_url.endswith((".jpg", ".png", ".gif", ".pdf", ".zip", ".css", ".js", ".xml"))):
                    article_links.add(full_url)
    
    return list(article_links)[:30]  


def extract_article_content(soup: BeautifulSoup, url: str, outlet_name: str) -> Dict:
    outlet_config = MEDIA_OUTLETS.get(outlet_name, {})
    
    title = ""
    title_selectors = outlet_config.get("article_selectors", {}).get("title", [])
    for selector in title_selectors:
        elem = soup.select_one(selector)
        if elem:
            title = elem.get_text(strip=True)
            break
    if not title and soup.title:
        title = soup.title.get_text(strip=True)
    
    article_date = parse_article_date(soup, outlet_name)
    
    content_text = ""
    content_selectors = outlet_config.get("article_selectors", {}).get("content", [])
    for selector in content_selectors:
        elem = soup.select_one(selector)
        if elem:
            for script in elem(["script", "style", "nav", "footer", "header"]):
                script.decompose()
            content_text = elem.get_text(separator=" ", strip=True)
            if len(content_text) > 100:
                break
    
    if not content_text or len(content_text) < 100:
        paragraphs = soup.find_all("p")
        content_text = " ".join([p.get_text(strip=True) for p in paragraphs if p.get_text(strip=True)])
    
    snippet = content_text[:200].strip() + "..." if len(content_text) > 200 else content_text
    
    return {
        "title": title,
        "date": article_date,
        "content": content_text,
        "snippet": snippet,
        "url": url
    }


def fetch_article(url: str, outlet_name: str, keywords: List[str], date_from: Optional[datetime] = None, date_to: Optional[datetime] = None) -> Optional[Dict]:
    try:
        cache_ttl = int(os.environ.get("CACHE_TTL", "86400"))
        cached = cache_get("article_html", {"url": url}, ttl=cache_ttl)
        
        if cached:
            html = cached.decode("utf-8")
            soup = BeautifulSoup(html, "lxml")
        else:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
            r = SESSION.get(url, timeout=15, headers=headers)
            r.raise_for_status()
            html = r.text
            try:
                cache_set("article_html", {"url": url}, html.encode("utf-8"), ttl=cache_ttl)
            except:
                pass
            soup = BeautifulSoup(html, "lxml")
        
        article = extract_article_content(soup, url, outlet_name)
        
        article_text = (article["title"] + " " + article["content"]).lower()
        
        import unicodedata
        def normalize_text(text):
            if not text:
                return ""
            text = text.lower()
            text = unicodedata.normalize("NFD", text)
            text = "".join(char for char in text if unicodedata.category(char) != "Mn")
            return text
        
        normalized_article_text = normalize_text(article_text)
        
        expanded_keywords = expand_keywords(keywords)
        
        keyword_found = False
        matched_keywords = []
        original_keywords_normalized = {normalize_text(k.strip()): k for k in keywords if k and k.strip()}
        
        for keyword in expanded_keywords:
            if not keyword or not keyword.strip():
                continue
            keyword_normalized = normalize_text(keyword.strip())
            if keyword_normalized and keyword_normalized in normalized_article_text:
                keyword_found = True
                if keyword_normalized in original_keywords_normalized:
                    original_keyword = original_keywords_normalized[keyword_normalized]
                    if original_keyword not in matched_keywords:
                        matched_keywords.append(original_keyword)
        
        if not keyword_found:
            return None
        
        if date_from or date_to:
            if not article["date"]:
                return None  
            
            article_date = article["date"]
            if isinstance(article_date, datetime):
                article_date_only = article_date.date()  
            elif isinstance(article_date, date_type):
                article_date_only = article_date
            else:
                try:
                    if isinstance(article_date, str):
                        parsed = date_parser.parse(article_date)
                        article_date_only = parsed.date()  
                    else:
                        return None  
                except:
                    return None  
            
            if date_from:
                if isinstance(date_from, datetime):
                    date_from_only = date_from.date() 
                elif isinstance(date_from, date_type):
                    date_from_only = date_from
                else:
                    date_from_only = None
                
                if date_from_only and article_date_only < date_from_only:
                    return None 
            
            if date_to:
                if isinstance(date_to, datetime):
                    date_to_only = date_to.date()  
                elif isinstance(date_to, date_type):
                    date_to_only = date_to
                else:
                    date_to_only = None
                
                if date_to_only and article_date_only > date_to_only:
                    return None  
        
        sentiment = analyze_sentiment(article["content"], keywords)
        
        article["sentiment"] = sentiment
        article["outlet"] = outlet_name
        article["keywords_found"] = matched_keywords
        
        return article
        
    except Exception as e:
        return None


def create_session() -> requests.Session:
    s = requests.Session()
    retries = Retry(total=3, backoff_factor=0.5, status_forcelist=(429,500,502,503,504))
    s.mount("https://", HTTPAdapter(max_retries=retries))
    s.headers.update({"User-Agent":"streamlit-bank-scraper/1.0 (+https://example.com)"})
    return s

SESSION = create_session()

_REDIS_CLIENT = None
_CACHE_DIR = os.path.join(os.path.dirname(__file__), "_cache")
os.makedirs(_CACHE_DIR, exist_ok=True)

try:
    import redis
    redis_url = os.environ.get("REDIS_URL")
    if redis_url:
        _REDIS_CLIENT = redis.from_url(redis_url)
except Exception:
    _REDIS_CLIENT = None


def _make_key(namespace: str, key_obj) -> str:
    raw = f"{namespace}:{json.dumps(key_obj, sort_keys=True, default=str)}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def cache_get(namespace: str, key_obj, ttl: int = 86400) -> Optional[bytes]:
    key = _make_key(namespace, key_obj)
    if _REDIS_CLIENT:
        try:
            raw = _REDIS_CLIENT.get(key)
            return raw
        except Exception:
            pass
    path = os.path.join(_CACHE_DIR, key)
    if not os.path.exists(path):
        return None
    try:
        with open(path, "rb") as f:
            meta = pickle.load(f)
        ts = meta.get("ts", 0)
        if ttl and (time.time() - ts) > ttl:
            try:
                os.remove(path)
            except Exception:
                pass
            return None
        return meta.get("value")
    except Exception:
        return None


def cache_set(namespace: str, key_obj, value: bytes, ttl: int = 86400):
    key = _make_key(namespace, key_obj)
    if _REDIS_CLIENT:
        try:
            _REDIS_CLIENT.setex(key, ttl, value)
            return
        except Exception:
            pass
    path = os.path.join(_CACHE_DIR, key)
    try:
        with open(path, "wb") as f:
            meta = {"ts": time.time(), "value": value}
            pickle.dump(meta, f)
    except Exception:
        pass


def cache_clear() -> str:
    removed = 0
    try:
        for fname in os.listdir(_CACHE_DIR):
            path = os.path.join(_CACHE_DIR, fname)
            try:
                os.remove(path)
                removed += 1
            except Exception:
                pass
    except Exception:
        pass

    redis_cleared = False
    if _REDIS_CLIENT:
        allow = os.environ.get("ALLOW_REDIS_FLUSH", "0")
        if allow == "1":
            try:
                _REDIS_CLIENT.flushdb()
                redis_cleared = True
            except Exception:
                redis_cleared = False

    msg = f"Cleared {removed} file cache entries."
    if _REDIS_CLIENT:
        msg += " Redis flush performed." if redis_cleared else " Redis configured but flush not allowed (set ALLOW_REDIS_FLUSH=1)."
    return msg


def fetch_and_parse(url: str) -> Dict:
    cache_ttl = int(os.environ.get("CACHE_TTL", "86400"))
    cached = cache_get("page_html", {"url": url}, ttl=cache_ttl)
    if cached:
        try:
            html = cached.decode("utf-8")
            soup = BeautifulSoup(html, "lxml")
        except Exception:
            soup = None
    else:
        try:
            r = SESSION.get(url, timeout=15)
            r.raise_for_status()
            html = r.text
            try:
                cache_set("page_html", {"url": url}, html.encode("utf-8"), ttl=cache_ttl)
            except Exception:
                pass
            soup = BeautifulSoup(html, "lxml")
        except Exception as e:
            return {"url": url, "error": f"Request failed: {e}"}
    title = soup.title.string.strip() if soup.title else ""
    meta_tag = soup.find("meta", attrs={"name": "description"}) or soup.find("meta", attrs={"property": "og:description"})
    meta = meta_tag["content"].strip() if meta_tag and meta_tag.get("content") else ""
    h1 = soup.find("h1").get_text(strip=True) if soup.find("h1") else ""
    links = []
    for a in soup.find_all("a", href=True)[:10]:
        text = a.get_text(strip=True) or a["href"]
        href = urljoin(url, a["href"])
        links.append({"text": text, "href": href})
    return {"url": url, "title": title, "meta": meta, "h1": h1, "links": links}

def scrape_for_bank(terms: List[str], max_results: int = 3, workers: Optional[int] = None) -> List[Dict]:
    urls = [t for t in terms if isinstance(t, str) and t.strip()]
    urls = urls[:max_results]
    outputs = []
    seen = set()
    from concurrent.futures import ThreadPoolExecutor, as_completed

    if workers is None:
        worker_count = min(8, max(1, len(urls)))
    else:
        try:
            worker_count = int(workers)
            worker_count = max(1, min(32, worker_count))
        except Exception:
            worker_count = min(8, max(1, len(urls)))

    with ThreadPoolExecutor(max_workers=worker_count) as ex:
        future_to_url = {ex.submit(fetch_and_parse, u): u for u in urls}
        for fut in as_completed(future_to_url):
            u = future_to_url[fut]
            if u in seen:
                continue
            seen.add(u)
            try:
                parsed = fut.result()
            except Exception as e:
                parsed = {"url": u, "error": f"Fetch error: {e}"}
            outputs.append(parsed)
    return outputs


def search_bank_in_media(bank_name: str, media_outlets: List[str] = None, max_results: int = 5, workers: Optional[int] = None) -> List[Dict]:
    if not media_outlets:
        media_outlets = list(MEDIA_OUTLETS.keys())
    
    outputs = []
    seen = set()
    from concurrent.futures import ThreadPoolExecutor, as_completed
    
    if workers is None:
        worker_count = min(8, max(1, len(media_outlets)))
    else:
        try:
            worker_count = int(workers)
            worker_count = max(1, min(32, worker_count))
        except Exception:
            worker_count = min(8, max(1, len(media_outlets)))
    
    def search_outlet_with_query(outlet_name: str) -> Dict:
        outlet_config = MEDIA_OUTLETS.get(outlet_name, {})
        search_url = outlet_config.get("search", "")
        home_url = outlet_config.get("home", "")
        
        if not search_url:
            search_url = home_url
        
        from urllib.parse import quote
        bank_encoded = quote(bank_name)
        
        if "{query}" in search_url:
            final_url = search_url.format(query=bank_encoded)
        else:
            final_url = search_url
        
        result = {
            "outlet": outlet_name,
            "search_term": bank_name,
            "mentioned": False,
            "url": final_url,
            "mention_count": 0,
            "links": []
        }
        
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
            r = SESSION.get(final_url, timeout=15, headers=headers)
            r.raise_for_status()
            
            html_text = r.text
            soup = BeautifulSoup(html_text, "lxml")
            
            for script in soup(["script", "style"]):
                script.decompose()
            
            text_content = soup.get_text()
            text_lower = text_content.lower()
            bank_lower = bank_name.lower()
            
            mention_count = text_lower.count(bank_lower)
            result["mentioned"] = mention_count > 0
            result["mention_count"] = mention_count
            result["title"] = f"Search results for {bank_name} on {outlet_name}"
            
            excerpt = ""
            if mention_count > 0:
                mention_idx = text_lower.find(bank_lower)
                if mention_idx >= 0:
                    context_start = max(0, mention_idx - 100)
                    context_end = min(len(text_content), mention_idx + len(bank_name) + 100)
                    excerpt = text_content[context_start:context_end].strip()
            result["excerpt"] = excerpt
            
            links = []
            for a in soup.find_all("a", href=True)[:15]:
                link_text = a.get_text(strip=True)
                href = a.get("href", "")
                
                if href:
                    href = urljoin(final_url, href)
                
                if (link_text and len(link_text) > 5 and 
                    href and href.startswith("http") and 
                    not any(x in href.lower() for x in ["#", "javascript:", "tel:", "mailto:"])):
                    links.append({
                        "text": link_text[:100],
                        "href": href
                    })
            
            result["links"] = links[:8]
            
            if mention_count > 0:
                mention_idx = text_lower.find(bank_lower)
                if mention_idx > 0:
                    context_start = max(0, mention_idx - 120)
                    context_end = min(len(text_content), mention_idx + len(bank_name) + 120)
                    context = text_content[context_start:context_end].strip()
                    result["excerpt"] = context
        
        except Exception as e:
            result["error"] = str(e)[:100]
            result["mentioned"] = False
        
        return result
    
    with ThreadPoolExecutor(max_workers=worker_count) as ex:
        future_to_outlet = {ex.submit(search_outlet_with_query, outlet): outlet for outlet in media_outlets}
        for fut in as_completed(future_to_outlet):
            outlet = future_to_outlet[fut]
            if outlet in seen:
                continue
            seen.add(outlet)
            try:
                parsed = fut.result()
            except Exception as e:
                parsed = {"outlet": outlet, "search_term": bank_name, "error": f"Media search error: {e}"}
            outputs.append(parsed)
    
    return outputs


def search_bank_in_media_with_playwright(bank_name: str, media_outlets: List[str] = None, max_results: int = 3, timeout_sec: int = 15) -> List[Dict]:
    if not media_outlets:
        media_outlets = list(MEDIA_OUTLETS.keys())
    
    outputs = []
    bank_lower = bank_name.lower()
    from urllib.parse import quote
    bank_encoded = quote(bank_name)
    
    for outlet_name in media_outlets:
        outlet_config = MEDIA_OUTLETS.get(outlet_name, {})
        search_url = outlet_config.get("search", "")
        home_url = outlet_config.get("home", "")
        
        if not search_url:
            search_url = home_url
        
        if "{query}" in search_url:
            final_url = search_url.format(query=bank_encoded)
        else:
            final_url = search_url
        
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
            r = SESSION.get(final_url, timeout=timeout_sec, headers=headers)
            r.raise_for_status()
            
            html_content = r.text
            soup = BeautifulSoup(html_content, "lxml")
            
            for script in soup(["script", "style"]):
                script.decompose()
            
            text_content = soup.get_text()
            text_lower = text_content.lower()
            
            mention_count = text_lower.count(bank_lower)
            mentioned = mention_count > 0
            
            title = ""
            if soup.find("title"):
                title = soup.find("title").get_text(strip=True)
            
            links = []
            for a in soup.find_all("a", href=True)[:15]:
                link_text = a.get_text(strip=True)
                href = urljoin(final_url, a["href"])
                if (link_text and len(link_text) > 5 and 
                    href.startswith("http") and 
                    not any(x in href.lower() for x in ["#", "javascript:", "tel:", "mailto:"])):
                    links.append({"text": link_text[:80], "href": href})
            
            excerpt = ""
            if mentioned:
                mention_idx = text_lower.find(bank_lower)
                if mention_idx > 0:
                    context_start = max(0, mention_idx - 100)
                    context_end = min(len(text_content), mention_idx + len(bank_name) + 100)
                    excerpt = text_content[context_start:context_end].strip()
            
            result = {
                "outlet": outlet_name,
                "url": final_url,
                "title": title,
                "mentioned": mentioned,
                "mention_count": mention_count,
                "browser_rendered": False,
                "search_term": bank_name,
                "links": links[:5],
                "excerpt": excerpt
            }
            outputs.append(result)
            
        except requests.Timeout:
            outputs.append({
                "outlet": outlet_name,
                "url": final_url,
                "mentioned": False,
                "error": "Timeout - outlet may be slow or unreachable",
                "browser_rendered": False
            })
        except Exception as e:
            outputs.append({
                "outlet": outlet_name,
                "url": final_url,
                "mentioned": False,
                "error": f"Error: {str(e)[:80]}",
                "browser_rendered": False
            })
    
    return outputs


def crawl_articles_by_keywords(
    keywords: List[str],
    media_outlets: List[str] = None,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    max_articles_per_outlet: int = 10,
    workers: Optional[int] = None
) -> Dict:
    if not media_outlets:
        media_outlets = list(MEDIA_OUTLETS.keys())
    
    if not keywords:
        keywords = BANK_KEYWORDS
    
    all_articles = []
    seen_urls = set()
    outlet_results = {}
    
    from concurrent.futures import ThreadPoolExecutor, as_completed
    from urllib.parse import quote
    
    if workers is None:
        worker_count = min(4, max(1, len(media_outlets)))
    else:
        try:
            worker_count = int(workers)
            worker_count = max(1, min(8, worker_count))
        except Exception:
            worker_count = min(4, max(1, len(media_outlets)))
    
    def crawl_outlet(outlet_name: str) -> tuple:
        outlet_articles = []
        outlet_config = MEDIA_OUTLETS.get(outlet_name, {})
        search_url_template = outlet_config.get("search", "")
        home_url = outlet_config.get("home", "")
        
        if not search_url_template:
            search_url_template = home_url
        
        for keyword in keywords:
            try:
                keyword_encoded = quote(keyword)
                if "{query}" in search_url_template:
                    search_url = search_url_template.format(query=keyword_encoded)
                else:
                    search_url = search_url_template
                
                if outlet_name == "ABC News":
                    if any(kw in keyword.lower() for kw in ["ekonomi", "biznes", "bqk", "bank", "ekonomia", "bizneset"]):
                        search_url = "https://www.abcnews.al/kategoria/ekonomi/"
                    elif "kategoria" not in search_url:
                        search_url = "https://www.abcnews.al/kategoria/ekonomi/"
                
                if outlet_name == "Koha":
                    if any(kw in keyword.lower() for kw in ["ekonomi", "biznes", "bqk", "bank", "ekonomia", "bizneset"]):
                        search_url = "https://www.koha.net/ekonomi"
                    elif "/ekonomi" not in search_url:
                        search_url = "https://www.koha.net/ekonomi"
                
                headers = {
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                }
                r = SESSION.get(search_url, timeout=20, headers=headers)
                r.raise_for_status()
                
                soup = BeautifulSoup(r.text, "lxml")
                
                article_links = extract_article_links(soup, search_url, outlet_name)
                
                if len(article_links) < max_articles_per_outlet:
                    try:
                        home_soup = BeautifulSoup(SESSION.get(home_url, timeout=15, headers=headers).text, "lxml")
                        home_links = extract_article_links(home_soup, home_url, outlet_name)
                        article_links.extend(home_links)
                    except:
                        pass
                
                for article_url in article_links[:max_articles_per_outlet * 2]:  
                    if article_url in seen_urls:
                        continue
                    seen_urls.add(article_url)
                    
                    article = fetch_article(article_url, outlet_name, keywords, date_from, date_to)
                    if article:
                        outlet_articles.append(article)
                        
                        if len(outlet_articles) >= max_articles_per_outlet:
                            break
                
                if len(outlet_articles) >= max_articles_per_outlet:
                    break
                    
            except Exception as e:
                continue
        
        return (outlet_name, outlet_articles)
    
    for outlet_name in media_outlets:
        outlet_results[outlet_name] = []
    
    with ThreadPoolExecutor(max_workers=worker_count) as ex:
        future_to_outlet = {ex.submit(crawl_outlet, outlet): outlet for outlet in media_outlets}
        for fut in as_completed(future_to_outlet):
            try:
                outlet_name, articles = fut.result()
                outlet_results[outlet_name] = articles
                all_articles.extend(articles)
            except Exception:
                outlet_name = future_to_outlet.get(fut, "Unknown")
                if outlet_name in outlet_results:
                    outlet_results[outlet_name] = []
    
    def get_sort_date(article):
        date_val = article.get("date")
        if not date_val:
            return datetime.min.replace(tzinfo=None)
        if isinstance(date_val, datetime):
            if date_val.tzinfo is not None:
                return date_val.replace(tzinfo=None)
            return date_val
        return datetime.min.replace(tzinfo=None)
    
    all_articles.sort(key=get_sort_date, reverse=True)
    
    return {
        "articles": all_articles,
        "outlet_results": outlet_results
    }
