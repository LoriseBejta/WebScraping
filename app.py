import csv
import io
import streamlit as st
from typing import Tuple, List, Dict, Optional
from datetime import datetime, timedelta
import json
import time

from scraper import (
    get_available_banks, cache_clear, get_media_outlets, 
    search_bank_in_media, search_bank_in_media_with_playwright,
    crawl_articles_by_keywords, BANK_KEYWORDS
)

st.set_page_config(
    page_title="Media Intelligence Platform",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items=None
)

st.markdown("""
<style>
    /* Main title styling */
    [data-testid="stHeader"] { background-color: #0a1628; }
    
    /* Sidebar styling */
    /* Sidebar styling (dark + readable) */
    section[data-testid="stSidebar"] {
        background-color: #0e1117 !important;
        border-right: 1px solid rgba(255,255,255,0.08);
    }
    section[data-testid="stSidebar"] * {
        color: #e5e7eb !important;
    }

    /* Sidebar inputs */
    section[data-testid="stSidebar"] input,
    section[data-testid="stSidebar"] textarea {
        background-color: #111827 !important;
        color: #e5e7eb !important;
        border: 1px solid rgba(255,255,255,0.15) !important;
        border-radius: 8px !important;
    }
    section[data-testid="stSidebar"] [data-baseweb="select"] > div {
        background-color: #111827 !important;
        color: #e5e7eb !important;
        border: 1px solid rgba(255,255,255,0.15) !important;
        border-radius: 8px !important;
    }
    
    /* Custom metrics styling */
    [data-testid="metric-container"] { background-color: #f0f2f6; padding: 15px; border-radius: 10px; }
    
    /* Expander styling */
    [data-testid="stExpander"] { border: 1px solid #ddd; border-radius: 8px; }
    
    /* Container styling */
    [data-testid="stVerticalBlock"] > [style*="flex-direction: column"] > [data-testid="stVerticalBlock"] { 
        background-color: #ffffff; 
        border-radius: 8px;
        padding: 12px;
    }
    
    /* Custom text styling */
    h1 { color: #0a1628; font-weight: 700; letter-spacing: -0.5px; }
    h2 { color: #1a365d; font-weight: 600; }
    h3 { color: #2d3748; font-weight: 500; }
    
    /* Button styling */
    .stButton > button {
        background-color: #0066cc;
        color: white;
        border: none;
        border-radius: 6px;
        padding: 10px 20px;
        font-weight: 600;
        transition: background-color 0.3s ease;
    }
    
    .stButton > button:hover {
        background-color: #0052a3;
    }
    
    /* Link button styling */
    .stLinkButton > a {
        border-radius: 6px !important;
        padding: 8px 16px !important;
    }
    
    /* Success/Info boxes */
    .stSuccess, .stInfo, .stWarning {
        border-radius: 8px;
        border-left: 4px solid;
    }
    
    .stSuccess { border-left-color: #22c55e; background-color: #f0fdf4; }
    .stInfo { border-left-color: #3b82f6; background-color: #eff6ff; }
    .stWarning { border-left-color: #f59e0b; background-color: #fffbeb; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div style="background: linear-gradient(135deg, #0a1628 0%, #1a365d 100%); padding: 30px; border-radius: 10px; margin-bottom: 20px;">
    <h1 style="color: white; margin: 0; text-align: center;">📊 Media Intelligence Platform</h1>
    <p style="color: #cbd5e1; text-align: center; margin: 10px 0 0 0;">Track bank mentions across Kosovo media outlets in real-time</p>
</div>
""", unsafe_allow_html=True)

if "search_history" not in st.session_state:
    st.session_state.search_history = []

with st.sidebar:
    st.markdown("### ⚙️ Configuration")
    
    with st.expander("🗑️ Cache Settings", expanded=False):
        cache_ttl = st.text_input("Cache TTL (seconds)", value="86400", help="Default: 24 hours")
        if st.button("Clear All Cache", use_container_width=True):
            msg = cache_clear()
            st.success(msg)
    
    st.markdown("### 🔍 Search Settings")
    use_playwright = st.checkbox("⚡ Optimized fast search", value=False, help="Uses concurrent HTTP requests")
    
    st.markdown("### 📋 History")
    if st.session_state.search_history:
        with st.expander(f"Recent searches ({len(st.session_state.search_history)})", expanded=True):
            for idx, item in enumerate(st.session_state.search_history[-5:]):
                col1, col2 = st.columns([4, 1])
                with col1:
                    if st.button(
                        f"🔗 {item['bank']} ({item['time'].split(' ')[1]})",
                        key=f"hist_{idx}",
                        use_container_width=True,
                        help=f"Mode: {item['search_mode']}"
                    ):
                        st.session_state.selected_history = item
                with col2:
                    if st.button("✕", key=f"del_{idx}", help="Remove"):
                        st.session_state.search_history.pop(idx)
                        st.rerun()
            
            if st.button("🗑️ Clear History", use_container_width=True):
                st.session_state.search_history = []
                st.rerun()
    else:
        st.info("No searches yet. Start by running a search below.", icon="ℹ️")
    
    st.divider()
    st.caption("🔒 All data is processed locally • No external APIs")

st.markdown("### 🎯 Search Parameters")

col1, col2 = st.columns(2)
with col1:
    banks = get_available_banks()
    bank = st.selectbox("Select Bank", list(banks.keys()), help="Choose which bank to search for")

with col2:
    search_mode = st.selectbox(
        "Search Mode",
        ["Article Crawler", "Media Mentions"],
        help="Article Crawler: Extract full articles | Media Mentions: Count mentions"
    )

st.divider()

st.markdown("### 📅 Date Filter")
date_filter_mode = st.radio(
    "Filter by:",
    ["Last X days", "Date Range", "No filter"],
    horizontal=True,
    help="Filter articles by publication date"
)

date_from = None
date_to = None
if date_filter_mode == "Last X days":
    days = st.number_input("Number of days", min_value=1, max_value=365, value=7, help="Show articles from the last X days")
    today = datetime.now().date()
    date_to = datetime.combine(today, datetime.max.time())  
    date_from = datetime.combine(today - timedelta(days=days-1), datetime.min.time()) 
elif date_filter_mode == "Date Range":
    col1, col2 = st.columns(2)
    with col1:
        date_from_input = st.date_input("From date", value=datetime.now().date() - timedelta(days=7))
    with col2:
        date_to_input = st.date_input("To date", value=datetime.now().date())
    date_from = datetime.combine(date_from_input, datetime.min.time())
    date_to = datetime.combine(date_to_input, datetime.max.time())

st.divider()

st.markdown("### 🔑 Keywords")
if search_mode == "Article Crawler":
    selected_keywords = st.multiselect(
        "Select keywords to search",
        options=BANK_KEYWORDS,
        default=["BQK", "bizneset", "ekonomia", "bankat", "Zgjedhjet"],
        help="Articles must contain at least one of these keywords"
    )
    if not selected_keywords:
        selected_keywords = ["BQK"]
else:
    selected_keywords = None

col1, col2 = st.columns(2)
with col1:
    max_results = st.slider("Max articles per outlet", 1, 20, 10, help="Maximum articles to fetch per media outlet")
with col2:
    concurrency = st.slider("Concurrent workers", 1, 8, 4, help="Parallel search threads")

keyword_filter = None
comparison_mode = False
bank2 = None
if search_mode == "Media Mentions":
    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        keyword_filter = st.text_input(
            "Filter by keyword (optional)",
            placeholder="e.g., 'loan', 'interest', 'service'",
            help="Show only mentions containing this keyword"
        ).lower().strip()
    with col2:
        comparison_mode = st.checkbox("📊 Compare 2 banks", value=False, help="Compare side-by-side")
    if comparison_mode and col3:
        with col3:
            banks = get_available_banks()
            banks_list = list(banks.keys())
            bank2 = st.selectbox("2nd Bank", banks_list, help="Select second bank to compare")

st.markdown("")
col1, col2, col3 = st.columns([1, 1, 2])
with col1:
    search_button = st.button("🔍 Start Search", use_container_width=True, type="primary")
with col2:
    if st.session_state.search_history:
        if st.button("↺ Last Search", use_container_width=True):
            if st.session_state.search_history:
                last = st.session_state.search_history[-1]
                st.info(f"Loaded: {last['bank']} ({last['search_mode']})")

results_store: List[Dict] = []




@st.cache_data(ttl=3600, show_spinner=False)
def cached_media_search(bank_name: str, max_results: int, workers: int, _compare_mode: bool = False):
    media_outlet_names = list(get_media_outlets().keys())
    return search_bank_in_media(bank_name, media_outlets=media_outlet_names, max_results=max_results, workers=workers)


@st.cache_data(ttl=3600, show_spinner=False)
def cached_media_search_playwright(bank_name: str, max_results: int, _compare_mode: bool = False):
    media_outlet_names = list(get_media_outlets().keys())
    return search_bank_in_media_with_playwright(bank_name, media_outlets=media_outlet_names, max_results=max_results)


@st.cache_data(ttl=3600, show_spinner=False)
def cached_crawl_articles(
    keywords: Tuple[str, ...], 
    date_from: Optional[datetime], 
    date_to: Optional[datetime],
    max_articles: int,
    workers: int
):
    result = crawl_articles_by_keywords(
        keywords=list(keywords),
        date_from=date_from,
        date_to=date_to,
        max_articles_per_outlet=max_articles,
        workers=workers
    )
    return result


if search_button:
    progress_bar = st.progress(0, text="Initializing search...")
    results = None
    
    if search_mode == "Article Crawler":
        progress_bar.progress(10, text="🔍 Crawling articles from media outlets...")
        media_outlet_names = list(get_media_outlets().keys())
        from scraper import expand_keywords
        expanded_keywords = expand_keywords(selected_keywords)
        
        crawl_result = cached_crawl_articles(
            keywords=tuple(expanded_keywords),
            date_from=date_from,
            date_to=date_to,
            max_articles=max_results,
            workers=concurrency
        )
        articles = crawl_result.get("articles", [])
        outlet_results = crawl_result.get("outlet_results", {})
        
        if date_from or date_to:
            filtered_articles = []
            filtered_outlet_results = {}
            
            for article in articles:
                article_date = article.get("date")
                if not article_date:
                    continue  
                
                if isinstance(article_date, datetime):
                    article_date_obj = article_date.date() 
                elif isinstance(article_date, str):
                    try:
                        parsed = datetime.fromisoformat(article_date.replace('Z', '+00:00'))
                        article_date_obj = parsed.date() 
                    except:
                        try:
                            from dateutil import parser as date_parser
                            parsed = date_parser.parse(article_date)
                            article_date_obj = parsed.date() 
                        except:
                            continue  
                elif hasattr(article_date, 'date'):
                    article_date_obj = article_date.date()
                else:
                    article_date_obj = article_date
                
                if date_from:
                    if isinstance(date_from, datetime):
                        date_from_obj = date_from.date()
                    elif hasattr(date_from, 'date'):
                        date_from_obj = date_from.date()
                    else:
                        date_from_obj = date_from
                    
                    if article_date_obj < date_from_obj:
                        continue  
                
                if date_to:
                    if isinstance(date_to, datetime):
                        date_to_obj = date_to.date()
                    elif hasattr(date_to, 'date'):
                        date_to_obj = date_to.date()
                    else:
                        date_to_obj = date_to
                    
                    if article_date_obj > date_to_obj:
                        continue  
                
                keywords_found = article.get("keywords_found", [])
                if keywords_found:
                    has_keyword = any(kw in selected_keywords for kw in keywords_found)
                else:
                    article_text = (article.get("title", "") + " " + article.get("content", "")).lower()
                    has_keyword = any(kw.lower() in article_text for kw in selected_keywords)
                
                if not has_keyword:
                    continue
                
                filtered_articles.append(article)
            
            for outlet_name, outlet_articles in outlet_results.items():
                filtered_outlet_articles = [
                    a for a in outlet_articles 
                    if a in filtered_articles or any(
                        a.get("url") == fa.get("url") for fa in filtered_articles
                    )
                ]
                if filtered_outlet_articles:
                    filtered_outlet_results[outlet_name] = filtered_outlet_articles
            
            articles = filtered_articles
            outlet_results = filtered_outlet_results
        progress_bar.progress(100, text="✅ Complete!")
        time.sleep(0.5)
        progress_bar.empty()
        
        results_store = articles
        last_updated = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        history_item = {
            "bank": f"Keywords: {', '.join(selected_keywords)}",
            "time": last_updated,
            "search_mode": search_mode,
            "results": articles
        }
        st.session_state.search_history.append(history_item)
        
        date_range_str = ""
        if date_from and date_to:
            date_range_str = f" ({date_from.strftime('%Y-%m-%d')} to {date_to.strftime('%Y-%m-%d')})"
        elif date_from:
            date_range_str = f" (from {date_from.strftime('%Y-%m-%d')})"
        elif date_to:
            date_range_str = f" (until {date_to.strftime('%Y-%m-%d')})"
        
        st.markdown("### 📰 Articles Found")
        metric_cols = st.columns(4)
        with metric_cols[0]:
            st.metric("Total Articles", len(articles))
        with metric_cols[1]:
            positive_count = sum(1 for a in articles if a.get("sentiment") == "positive")
            st.metric("Positive", positive_count, delta=f"{(positive_count/len(articles)*100):.0f}%" if articles else "0%")
        with metric_cols[2]:
            negative_count = sum(1 for a in articles if a.get("sentiment") == "negative")
            st.metric("Negative", negative_count, delta=f"{(negative_count/len(articles)*100):.0f}%" if articles else "0%")
        with metric_cols[3]:
            neutral_count = sum(1 for a in articles if a.get("sentiment") == "neutral")
            st.metric("Neutral", neutral_count)
        
        st.caption(f"🕐 Last updated: {last_updated}{date_range_str}")
        st.divider()
        
        st.markdown("### 📄 Results by Media Outlet")
        
        all_outlets = list(get_media_outlets().keys())
        for outlet_name in all_outlets:
            outlet_articles = outlet_results.get(outlet_name, [])
            article_count = len(outlet_articles)
            
            if article_count > 0:
                with st.expander(f"✅ {outlet_name} - Found {article_count} article{'s' if article_count != 1 else ''}", expanded=True):
                    for article in outlet_articles:
                        with st.container(border=True):
                            col1, col2 = st.columns([4, 1])
                            with col1:
                                st.markdown(f"**{article.get('title', 'No title')}**")
                                if article.get("date"):
                                    try:
                                        if isinstance(article["date"], str):
                                            try:
                                                date_obj = datetime.fromisoformat(article["date"].replace('Z', '+00:00'))
                                                st.caption(f"📅 {date_obj.strftime('%Y-%m-%d')}")
                                            except:
                                                from dateutil import parser as date_parser
                                                date_obj = date_parser.parse(article["date"])
                                                st.caption(f"📅 {date_obj.strftime('%Y-%m-%d')}")
                                        elif isinstance(article["date"], datetime):
                                            st.caption(f"📅 {article['date'].strftime('%Y-%m-%d')}")
                                        else:
                                            date_val = article["date"]
                                            if hasattr(date_val, 'strftime'):
                                                st.caption(f"📅 {date_val.strftime('%Y-%m-%d')}")
                                            elif hasattr(date_val, 'date'):
                                                st.caption(f"📅 {date_val.date().strftime('%Y-%m-%d')}")
                                            else:
                                                st.caption(f"📅 {str(date_val)}")
                                    except:
                                        st.caption(f"📅 {str(article.get('date', 'Date not available'))}")
                                else:
                                    st.caption("📅 Date not available")
                                
                                sentiment = article.get("sentiment", "neutral")
                                sentiment_colors = {
                                    "positive": "🟢",
                                    "negative": "🔴",
                                    "neutral": "🟡"
                                }
                                st.markdown(f"{sentiment_colors.get(sentiment, '🟡')} **Sentiment:** {sentiment.upper()}")
                                
                                if article.get("snippet"):
                                    st.markdown(f"_{article['snippet']}_")
                                
                                if article.get("keywords_found"):
                                    keywords_str = ", ".join(article["keywords_found"][:3])
                                    st.caption(f"🔑 Keywords: {keywords_str}")
                            
                            with col2:
                                if article.get("url"):
                                    st.link_button("Read Article", article["url"], use_container_width=True)
                            
                            st.divider()
            else:
                date_info = ""
                if date_from and date_to:
                    date_info = f" ({date_from.strftime('%Y-%m-%d')} to {date_to.strftime('%Y-%m-%d')})"
                elif date_from:
                    days = (datetime.now().date() - date_from.date()).days
                    date_info = f" (last {days} days)"
                
                st.info(f"⚠️ **{outlet_name}** - No articles found{date_info}")
        
        if not articles:
            st.warning("⚠️ **No articles found**")
            st.info("No articles were found matching your search criteria. The crawler searched all configured media outlets.")
    
    elif comparison_mode and search_mode == "Media Mentions":
        progress_bar.progress(20, text=f"🔍 Searching {bank} in media outlets...")
        if use_playwright:
            results_bank1 = cached_media_search_playwright(bank, max_results, True)
        else:
            results_bank1 = cached_media_search(bank, max_results, concurrency, True)
        
        progress_bar.progress(50, text=f"🔍 Searching {bank2} in media outlets...")
        if use_playwright:
            results_bank2 = cached_media_search_playwright(bank2, max_results, True)
        else:
            results_bank2 = cached_media_search(bank2, max_results, concurrency, True)
        
        progress_bar.progress(90, text="📊 Sorting by relevance...")
        results_bank1 = sorted(results_bank1, key=lambda x: x.get("mention_count", 0), reverse=True)
        results_bank2 = sorted(results_bank2, key=lambda x: x.get("mention_count", 0), reverse=True)
        
        bank1_outlets = set(r.get("outlet") for r in results_bank1)
        bank2_outlets = set(r.get("outlet") for r in results_bank2)
        
        results = {"bank1": (bank, results_bank1), "bank2": (bank2, results_bank2)}
    
    elif search_mode == "Media Mentions":
        progress_bar.progress(20, text=f"🔍 Searching {bank} in media outlets...")
        if use_playwright:
            results = cached_media_search_playwright(bank, max_results)
        else:
            results = cached_media_search(bank, max_results, concurrency)
        progress_bar.progress(90, text="📊 Sorting by relevance...")
        results = sorted(results, key=lambda x: x.get("mention_count", 0), reverse=True)
    
    progress_bar.progress(100, text="✅ Complete!")
    time.sleep(0.5)
    progress_bar.empty()
    
    if search_mode != "Article Crawler":
        results_store = results
        last_updated = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        history_item = {
            "bank": bank if not comparison_mode else f"{bank} vs {bank2}",
            "time": last_updated,
            "search_mode": search_mode,
            "results": results
        }
        st.session_state.search_history.append(history_item)
    
    if comparison_mode and search_mode == "Media Mentions":
        st.markdown("### 📊 Bank Comparison")
        col1, col2 = st.columns(2)
        
        with col1:
            bank1_name, results1 = results["bank1"]
            mentioned_count1 = sum(1 for r in results1 if r.get("mentioned"))
            total_outlets = len([r for r in results1 if r.get("outlet")])
            st.markdown(f"#### {bank1_name}")
            metric_cols = st.columns(3)
            with metric_cols[0]:
                st.metric("Mentions", mentioned_count1)
            with metric_cols[1]:
                st.metric("Outlets", total_outlets)
            with metric_cols[2]:
                st.metric("Coverage", f"{(mentioned_count1/total_outlets*100):.0f}%" if total_outlets > 0 else "0%")
        
        with col2:
            bank2_name, results2 = results["bank2"]
            mentioned_count2 = sum(1 for r in results2 if r.get("mentioned"))
            total_outlets = len([r for r in results2 if r.get("outlet")])
            st.markdown(f"#### {bank2_name}")
            metric_cols = st.columns(3)
            with metric_cols[0]:
                st.metric("Mentions", mentioned_count2)
            with metric_cols[1]:
                st.metric("Outlets", total_outlets)
            with metric_cols[2]:
                st.metric("Coverage", f"{(mentioned_count2/total_outlets*100):.0f}%" if total_outlets > 0 else "0%")
        
        st.divider()
        st.markdown("### 📈 Mention Distribution")
        
        chart_data = []
        outlets_set = set([r.get("outlet") for r in results1] + [r.get("outlet") for r in results2])
        
        for outlet in sorted(outlets_set):
            count1 = next((r.get("mention_count", 0) for r in results1 if r.get("outlet") == outlet), 0)
            count2 = next((r.get("mention_count", 0) for r in results2 if r.get("outlet") == outlet), 0)
            chart_data.append({"Outlet": outlet, bank1_name: count1, bank2_name: count2})
        
        if chart_data:
            import pandas as pd
            chart_df = pd.DataFrame(chart_data)
            st.bar_chart(chart_df.set_index("Outlet"))
        
        st.divider()
        st.markdown("### 📰 Detailed Results")
        
        tab1, tab2 = st.tabs([f"📄 {bank1_name}", f"📄 {bank2_name}"])
        
        with tab1:
            mentioned1 = [r for r in results1 if r.get("mentioned")]
            if mentioned1:
                st.markdown(f"**✅ Mentioned in {len(mentioned1)} outlets**")
                for res in mentioned1[:5]:
                    with st.container(border=True):
                        col1, col2 = st.columns([3, 1])
                        with col1:
                            st.markdown(f"**{res.get('outlet')}** — {res.get('mention_count')} mentions")
                        with col2:
                            st.link_button("Visit", res.get("url", "#"), use_container_width=True)
                        if res.get("excerpt"):
                            st.caption(f"_{res.get('excerpt')}_")
            else:
                st.info(f"No mentions found for {bank1_name}")
        
        with tab2:
            mentioned2 = [r for r in results2 if r.get("mentioned")]
            if mentioned2:
                st.markdown(f"**✅ Mentioned in {len(mentioned2)} outlets**")
                for res in mentioned2[:5]:
                    with st.container(border=True):
                        col1, col2 = st.columns([3, 1])
                        with col1:
                            st.markdown(f"**{res.get('outlet')}** — {res.get('mention_count')} mentions")
                        with col2:
                            st.link_button("Visit", res.get("url", "#"), use_container_width=True)
                        if res.get("excerpt"):
                            st.caption(f"_{res.get('excerpt')}_")
            else:
                st.info(f"No mentions found for {bank2_name}")
    
    elif search_mode == "Media Mentions" and not comparison_mode:
        mentioned_count = sum(1 for r in results if r.get("mentioned"))
        total_outlets = len([r for r in results if r.get("outlet")])
        
        st.markdown("### 📊 Search Results")
        metric_cols = st.columns(4)
        with metric_cols[0]:
            st.metric("Bank", bank, delta="Active search")
        with metric_cols[1]:
            st.metric("Outlets Searched", total_outlets)
        with metric_cols[2]:
            st.metric("Mentions Found", mentioned_count)
        with metric_cols[3]:
            st.metric("Coverage Rate", f"{(mentioned_count/total_outlets*100):.0f}%" if total_outlets > 0 else "0%")
        
        st.caption(f"🕐 Last updated: {last_updated}")
        st.divider()
        
        if keyword_filter:
            filtered_results = []
            for r in results:
                search_text = (
                    r.get("excerpt", "").lower() + " " +
                    r.get("title", "").lower() + " " +
                    r.get("outlet", "").lower()
                )
                if keyword_filter in search_text:
                    filtered_results.append(r)
            
            st.info(f"🔍 Filtered: {len(filtered_results)}/{len(results)} results contain '{keyword_filter}'")
            display_results = filtered_results
        else:
            display_results = results
        
        if search_mode == "Media Mentions":
            st.markdown("### 📈 Mention Frequency by Outlet")
            chart_data = []
            for res in display_results:
                if res.get("mentioned"):
                    chart_data.append({"Outlet": res.get("outlet"), "Mentions": res.get("mention_count", 0)})
            
            if chart_data:
                import pandas as pd
                chart_df = pd.DataFrame(chart_data).sort_values("Mentions", ascending=False)
                st.bar_chart(chart_df.set_index("Outlet"))
        
        st.divider()
        
       
        mentioned_results = [r for r in display_results if r.get("mentioned")]
        not_mentioned = [r for r in display_results if not r.get("mentioned") and not r.get("error")]
        errors = [r for r in display_results if r.get("error")]
        
        if mentioned_results:
            with st.expander(f"✅ **Mentioned in Media** ({len(mentioned_results)} outlets) — High Priority", expanded=True):
                st.markdown("")
                for idx, res in enumerate(mentioned_results, 1):
                    with st.container(border=True):
                        col1, col2, col3 = st.columns([2.5, 0.8, 0.7])
                        outlet_name = res.get('outlet', 'Unknown')
                        with col1:
                            outlet_emoji = {
                                "Telegrafi": "📰",
                                "Indeks Online": "📄",
                                "Koha": "🗞️",
                                "Express": "📑",
                                "ABC News": "📻",
                                "Blic": "📋"
                            }.get(outlet_name, "📌")
                            st.markdown(f"**{outlet_emoji} {outlet_name}**")
                            if res.get("title"):
                                st.caption(f"_{res.get('title')}_")
                        with col2:
                            mention_count = res.get("mention_count", 1)
                            if mention_count > 1:
                                st.metric("Mentions", mention_count)
                            else:
                                st.metric("Status", "Found ✓")
                        with col3:
                            if res.get("url"):
                                st.link_button("→ Visit", res.get("url"), use_container_width=True)
                        
                        if res.get("excerpt"):
                            st.markdown(
                                f'<div style="background-color: #f0f4ff; border-left: 3px solid #0066cc; padding: 12px; border-radius: 4px; margin-top: 10px;">'
                                f'<small><b>📝 Context:</b><br><i>"{res.get("excerpt")}"</i></small>'
                                f'</div>',
                                unsafe_allow_html=True
                            )
                        
                        if res.get("links"):
                            st.markdown("<small><b>📰 Related Articles</b></small>", unsafe_allow_html=True)
                            for link in res.get("links", [])[:3]:
                                st.markdown(f"<small>• [{link.get('text')}]({link.get('href')})</small>", unsafe_allow_html=True)
        
        if not_mentioned:
            with st.expander(f"⚪ **No Mentions** ({len(not_mentioned)} outlets) — Low Priority", expanded=False):
                cols = st.columns(min(3, len(not_mentioned)))
                for idx, res in enumerate(not_mentioned):
                    with cols[idx % len(cols)]:
                        outlet_name = res.get('outlet', 'Unknown')
                        outlet_emoji = {
                            "Telegrafi": "📰",
                            "Indeks Online": "📄",
                            "Koha": "🗞️",
                            "Express": "📑",
                            "ABC News": "📻",
                            "Blic": "📋"
                        }.get(outlet_name, "📌")
                        st.markdown(f"<div style='text-align: center;'><p><b>{outlet_emoji}<br>{outlet_name}</b></p>", unsafe_allow_html=True)
                        if res.get("url"):
                            st.link_button("Visit", res.get("url"), use_container_width=True)
                        st.markdown("</div>", unsafe_allow_html=True)
        
        if errors:
            with st.expander(f"🔴 **Connection Issues** ({len(errors)} outlets) — Check Later", expanded=False):
                for res in errors:
                    st.warning(f"**{res.get('outlet', 'Unknown')}**: {res.get('error')}", icon="⚠️")
    
    def results_to_csv(rows, is_comparison: bool = False) -> str:
        out = io.StringIO()
        writer = csv.writer(out)
        
        if is_comparison and isinstance(rows, dict):
            all_rows = []
            for bank_key, (bank_name, bank_results) in rows.items():
                for r in bank_results:
                    r_copy = r.copy()
                    r_copy["bank"] = bank_name
                    all_rows.append(r_copy)
            rows = all_rows
        
        if search_mode == "Media Mentions":
            writer.writerow(["Outlet", "Bank", "Mentioned", "URL", "Mention Count", "Timestamp"])
            for r in rows:
                if isinstance(r, dict):
                    writer.writerow([
                        r.get("outlet", ""),
                        r.get("bank", r.get("search_term", "")),
                        "Yes" if r.get("mentioned") else "No",
                        r.get("url", ""),
                        r.get("mention_count", ""),
                        last_updated
                    ])
        else:
            writer.writerow(["URL", "Title", "Meta Description", "H1", "Top Links", "Timestamp"])
            for r in rows:
                if isinstance(r, dict):
                    links_text = " | ".join([f"{l.get('text')}<{l.get('href')}>" for l in r.get("links", [])])
                    writer.writerow([r.get("url",""), r.get("title",""), r.get("meta",""), r.get("h1",""), links_text, last_updated])
        return out.getvalue()

    if search_mode != "Article Crawler":
        if results is not None:
            csv_data = results_to_csv(results, is_comparison=comparison_mode)
            st.divider()
            st.markdown("### 📤 Export Results")
            col1, col2, col3 = st.columns(3)
            with col1:
                st.download_button(
                    label="📊 Download CSV",
                    data=csv_data,
                    file_name=f"{bank}_media_report_{last_updated.replace(':', '-')}.csv",
                    mime="text/csv",
                    use_container_width=True
                )
            with col2:
                json_data = json.dumps(results, indent=2, default=str)
                st.download_button(
                    label="📋 Download JSON",
                    data=json_data,
                    file_name=f"{bank}_media_report_{last_updated.replace(':', '-')}.json",
                    mime="application/json",
                    use_container_width=True
                )
            with col3:
                if st.button("📋 Copy Results", use_container_width=True):
                    st.info("✅ Results copied! (Use st.copy_to_clipboard() when available)")
    elif search_mode == "Article Crawler" and articles:
        st.divider()
        st.markdown("### 📤 Export Results")
        
        csv_output = io.StringIO()
        csv_writer = csv.writer(csv_output)
        csv_writer.writerow(["Keyword", "URL", "Media Outlet", "Date", "Title", "Sentiment"])
        
        for article in articles:
            date_str = ""
            if article.get("date"):
                date_val = article["date"]
                if isinstance(date_val, datetime):
                    date_str = date_val.strftime("%Y-%m-%d %H:%M:%S")
                elif isinstance(date_val, str):
                    date_str = date_val
                else:
                    date_str = str(date_val)
            
            keywords_matched = ", ".join(article.get("keywords_found", []))
            if not keywords_matched:
                keywords_matched = ", ".join(selected_keywords)
            
            csv_writer.writerow([
                keywords_matched,
                article.get("url", ""),
                article.get("outlet", ""),
                date_str,
                article.get("title", ""),
                article.get("sentiment", "")
            ])
        
        csv_data = csv_output.getvalue()
        
        st.download_button(
            label="📊 Download CSV",
            data=csv_data,
            file_name=f"articles_{last_updated.replace(':', '-')}.csv",
            mime="text/csv",
            use_container_width=True
        )

