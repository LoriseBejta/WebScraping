from datetime import date, datetime
from typing import Optional
import re


def parse_user_date(date_str: str) -> Optional[date]:
    
    if not date_str:
        return None
    
    try:
        date_str = date_str.strip()
        
        parts = date_str.split("/")
        if len(parts) != 3:
            return None
        
        day = int(parts[0])
        month = int(parts[1])
        year = int(parts[2])
        
        if not (1 <= day <= 31) or not (1 <= month <= 12) or not (1900 <= year <= 2100):
            return None
        
        return date(year, month, day)
    except (ValueError, AttributeError, TypeError):
        return None


def parse_article_date(date_str: str, date_format: str = None) -> Optional[date]:
    if not date_str:
        return None
    
    date_str = date_str.strip()
    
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
    
    import re
    albanian_pattern = r'(\d{1,2})\s+([a-zë]+)\s+(\d{4})'
    match = re.search(albanian_pattern, date_str.lower())
    if match:
        try:
            day = int(match.group(1))
            month_name = match.group(2).strip()
            year = int(match.group(3))
            month = albanian_months.get(month_name)
            if month:
                return date(year, month, day)
        except (ValueError, KeyError):
            pass
    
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
        "%d.%m.%Y %H:%M",     
        "%d/%m/%Y %H:%M",     
        "%Y-%m-%dT%H:%M:%SZ", 
        "%Y-%m-%dT%H:%M:%S%z", 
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

