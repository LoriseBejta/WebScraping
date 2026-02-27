 WebScraping

# Media Intelligence Platform (CBK Mentions + Sentiment)

A lightweight media monitoring tool built to track **how often Kosovo media mention the Central Bank of Kosovo (BQK/CBK)**, and **what they’re talking about** when they mention it — using **keywords + date filtering** and a **simple sentiment signal** (positive/neutral/negative).

## Main goal
- Measure **media attention** toward the Central Bank of Kosovo (frequency of mentions)
- Understand **context/topics** of those mentions through keyword matching (e.g., policy, inflation, banking, regulations, etc.)
- Estimate the **tone/impact** of coverage with sentiment: **positive vs negative** (plus neutral)

## What it does
- Scrapes multiple news outlets and extracts full articles (title, date, body, snippet, URL)
- Filters results by:
  - **Date range** (inclusive)
  - **Keywords** (case-insensitive + accent-insensitive; optional fuzzy matching for typos)
- Detects / highlights when articles mention the Central Bank (e.g., “BQK”, “Banka Qendrore e Kosovës”, “Central Bank of Kosovo”)
- Adds a basic **sentiment label**: `positive | neutral | negative`
- Lets you **download results as CSV/JSON** from the UI (or save JSON via CLI)
- Uses **caching** to speed up repeated runs and reduce re-downloading

## Two ways to run it (dual architecture)
### 1) Streamlit App (simple + interactive)
Uses `requests + BeautifulSoup` for direct scraping and shows results in a UI.

```bash
pip install -r requirements.txt
streamlit run app.py