from typing import Optional

try:
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
    VADER_AVAILABLE = True
except ImportError:
    VADER_AVAILABLE = False
    print("Warning: vaderSentiment not available. Install with: pip install vaderSentiment")


_analyzer: Optional[SentimentIntensityAnalyzer] = None


def _get_analyzer() -> Optional[SentimentIntensityAnalyzer]:
    global _analyzer
    if not VADER_AVAILABLE:
        return None
    if _analyzer is None:
        _analyzer = SentimentIntensityAnalyzer()
    return _analyzer


def classify_sentiment(text: str) -> str:
    if not text:
        return "neutral"
    
    analyzer = _get_analyzer()
    
    if analyzer:
        scores = analyzer.polarity_scores(text)
        compound = scores["compound"]
        
        if compound >= 0.05:
            return "positive"
        elif compound <= -0.05:
            return "negative"
        else:
            return "neutral"
    else:
        return _simple_sentiment(text)


def _simple_sentiment(text: str) -> str:
    text_lower = text.lower()
    
    positive_words = [
        "sukses", "rritje", "pozitiv", "mirë", "të mira", "përmirësim",
        "fitim", "rrit", "zhvillim", "përparim", "ekselent", "shkëlqyer",
        "success", "growth", "positive", "good", "improvement", "profit",
        "increase", "development", "progress", "excellent", "outstanding",
        "triumph", "achievement", "win", "victory"
    ]
    
    negative_words = [
        "problem", "krizë", "rënie", "negativ", "keq", "dështim", "humbje",
        "ankim", "kritikë", "skandal", "korrupsion", "paditje", "gjobë",
        "crisis", "decline", "negative", "bad", "failure", "loss", "complaint",
        "criticism", "scandal", "corruption", "lawsuit", "fine", "problem",
        "issue", "concern", "worry", "threat"
    ]
    
    positive_count = sum(1 for word in positive_words if word in text_lower)
    negative_count = sum(1 for word in negative_words if word in text_lower)
    
    if positive_count > negative_count and positive_count > 0:
        return "positive"
    elif negative_count > positive_count and negative_count > 0:
        return "negative"
    else:
        return "neutral"

