import argparse
import json
import sys
from typing import List


sys.path.insert(0, "media_sentiment")

from media_sentiment.runner import run_search_sync # type: ignore


def parse_args():
    parser = argparse.ArgumentParser(
        description="Crawl news articles from Kosovo/Albanian media outlets",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Search with specific keywords and date range
  python run_scrape.py --keywords "BQK,Banka Qendrore e Kosovës" --start 25/11/2025 --end 01/12/2025
  
  # Search all outlets with default keywords
  python run_scrape.py --start 25/11/2025 --end 01/12/2025
  
  # Search specific outlets only
  python run_scrape.py --keywords "Raiffeisen,TEB" --start 01/12/2025 --end 07/12/2025 --sources telegrafi,indeksonline
  
  # Output as JSON
  python run_scrape.py --start 25/11/2025 --end 01/12/2025 --output results.json
        """
    )
    
    parser.add_argument(
        "--keywords",
        type=str,
        help="Comma-separated list of keywords (e.g. 'BQK,Banka Qendrore e Kosovës,Zgjedhjet 2025')",
    )
    
    parser.add_argument(
        "--start",
        type=str,
        required=True,
        help="Start date in DD/MM/YYYY format (e.g. '25/11/2025')",
    )
    
    parser.add_argument(
        "--end",
        type=str,
        required=True,
        help="End date in DD/MM/YYYY format (e.g. '01/12/2025')",
    )
    
    parser.add_argument(
        "--sources",
        type=str,
        help="Comma-separated list of outlet source keys (e.g. 'telegrafi,indeksonline'). If not specified, uses all outlets.",
    )
    
    parser.add_argument(
        "--output",
        type=str,
        help="Output file path for JSON results (e.g. 'results.json'). If not specified, prints to stdout.",
    )
    
    parser.add_argument(
        "--pretty",
        action="store_true",
        help="Pretty-print JSON output",
    )
    
    return parser.parse_args()


def get_default_keywords() -> List[str]:
    return [
        "BQK",
        "bqk",
        "Banka Qendrore e Kosovës",
        "banka qendrore e kosoves",
        "banka qendrore e kosovës",
        "Banka Qendrore e Kosoves",
        "Raiffeisen",
        "Raiffeisen Bank",
        "Banka Raiffeisen",
        "Banka Teb",
        "Banka TEB",
        "TEB",
        "Zgjedhjet",
        "Zgjedhjet 2025",
        "Zgjdhjet 2025",  
        "Kredite",
        "Kreditë",
        "Kreditimi",
        "Inflacioni",
        "bizneset",
        "bizneseve",
    ]


def main():
    args = parse_args()
    
    if args.keywords:
        keywords = [k.strip() for k in args.keywords.split(",") if k.strip()]
    else:
        keywords = get_default_keywords()
        print(f"Using default keywords: {', '.join(keywords[:5])}... ({len(keywords)} total)")
    
    if args.sources:
        sources = [s.strip() for s in args.sources.split(",") if s.strip()]
    else:
        sources = None
        print("Using all configured outlets")
    
    if not args.start or not args.end:
        print("Error: --start and --end are required", file=sys.stderr)
        sys.exit(1)
    
    print(f"\n🔍 Starting crawl...")
    print(f"   Keywords: {len(keywords)} keywords")
    print(f"   Date range: {args.start} to {args.end}")
    print(f"   Sources: {', '.join(sources) if sources else 'all'}")
    print()
    
    try:
        results = run_search_sync(
            keywords=keywords,
            start_date_str=args.start,
            end_date_str=args.end,
            selected_sources=sources,
        )
        
        print(f"\n✅ Crawl complete! Found {len(results)} articles.\n")
        
        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                if args.pretty:
                    json.dump(results, f, indent=2, ensure_ascii=False)
                else:
                    json.dump(results, f, ensure_ascii=False)
            print(f"Results saved to: {args.output}")
        else:
            if args.pretty:
                print(json.dumps(results, indent=2, ensure_ascii=False))
            else:
                print(json.dumps(results, ensure_ascii=False))
        
        if results:
            print(f"\n📊 Summary:")
            print(f"   Total articles: {len(results)}")
            
            by_source = {}
            for article in results:
                source = article.get("source_label", article.get("source", "Unknown"))
                by_source[source] = by_source.get(source, 0) + 1
            
            print(f"   By source:")
            for source, count in sorted(by_source.items()):
                print(f"     - {source}: {count}")
            
            sentiment_counts = {}
            for article in results:
                sentiment = article.get("sentiment", "neutral")
                sentiment_counts[sentiment] = sentiment_counts.get(sentiment, 0) + 1
            
            print(f"   By sentiment:")
            for sentiment, count in sorted(sentiment_counts.items()):
                print(f"     - {sentiment}: {count}")
        
    except Exception as e:
        print(f"\n❌ Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

