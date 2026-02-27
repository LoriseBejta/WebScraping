from datetime import date, datetime
from typing import Optional
import re


def parse_user_date(date_str: str) -> Optional[date]:
    if not date_str:
        return None
    
    try:
        day, month, year = map(int, date_str.split("/"))
        return date(year, month, day)
    except (ValueError, AttributeError):
        return None


def parse_article_date(date_str: str, date_format: str = None) -> Optional[date]:
    if not date_str:
        return None
    
    date_str = date_str.strip()
    
    if date_format:
        try:
            dt = datetime.strptime(date_str, date_format)
            return dt.date()
        except (ValueError, AttributeError):
            pass
    
    common_formats = [
        "%Y-%m-%d",           
        "%d.%m.%Y",           
        "%d/%m/%Y",         
        "%d-%m-%Y",           
        "%d %B %Y",           
        "%d %b %Y",           
        "%B %d, %Y",          
        "%b %d, %Y",          
        "%Y-%m-%dT%H:%M:%S",  
        "%Y-%m-%d %H:%M:%S", 
    ]
    
    for fmt in common_formats:
        try:
            dt = datetime.strptime(date_str, fmt)
            return dt.date()
        except (ValueError, AttributeError):
            continue
    
    iso_pattern = r'(\d{4}-\d{2}-\d{2})'
    match = re.search(iso_pattern, date_str)
    if match:
        try:
            return datetime.strptime(match.group(1), "%Y-%m-%d").date()
        except (ValueError, AttributeError):
            pass
    
    return None


def date_in_range(article_date: date, start_date: date, end_date: date) -> bool:
    if not article_date:
        return False
    return start_date <= article_date <= end_date

