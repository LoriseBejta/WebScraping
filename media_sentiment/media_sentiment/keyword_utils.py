import unicodedata
from typing import List, Set
from difflib import SequenceMatcher


def normalize_text(text: str) -> str:
    if not text:
        return ""
    
    text = text.lower()
    
    
    text = unicodedata.normalize("NFD", text)
    text = "".join(char for char in text if unicodedata.category(char) != "Mn")
    
    return text


def match_keywords(article_text: str, keywords: List[str], fuzzy_threshold: float = 0.85) -> List[str]:
    if not article_text or not keywords:
        return []
    
    normalized_article = normalize_text(article_text)
    
    matched_keywords = []
    normalized_keywords_seen = set()
    
    for keyword in keywords:
        if not keyword:
            continue
        
        normalized_keyword = normalize_text(keyword)
        
        if normalized_keyword in normalized_keywords_seen:
            continue
        
        if normalized_keyword in normalized_article:
            matched_keywords.append(keyword)
            normalized_keywords_seen.add(normalized_keyword)
            continue
        
        article_words = normalized_article.split()
        for word in article_words:
            if len(word) < 3: 
                continue
            similarity = SequenceMatcher(None, normalized_keyword, word).ratio()
            if similarity >= fuzzy_threshold:
                matched_keywords.append(keyword)
                normalized_keywords_seen.add(normalized_keyword)
                break
    
    return matched_keywords


def contains_any_keyword(article_text: str, keywords: List[str]) -> bool:
    return len(match_keywords(article_text, keywords)) > 0

