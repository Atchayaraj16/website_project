"""
Lightweight local sentiment analysis for workout feedback comments.

Uses a small lexicon-based approach so the project works fully offline,
without an external NLP/ML API. Good enough to classify short fitness
feedback text into positive / neutral / negative.
"""
import re

POSITIVE_WORDS = {
    'great', 'good', 'awesome', 'amazing', 'strong', 'energized', 'energised',
    'happy', 'proud', 'motivated', 'easy', 'fun', 'love', 'loved', 'excellent',
    'fantastic', 'solid', 'crushed', 'progress', 'improved', 'better', 'best',
    'refreshed', 'confident', 'enjoyed', 'smooth', 'powerful',
}
NEGATIVE_WORDS = {
    'tired', 'exhausted', 'sore', 'pain', 'painful', 'hard', 'difficult',
    'bad', 'terrible', 'awful', 'weak', 'injury', 'injured', 'hurt', 'sick',
    'frustrated', 'dizzy', 'nauseous', 'quit', 'skip', 'skipped', 'lazy',
    'unmotivated', 'sluggish', 'struggled', 'struggle', 'worse', 'disappointed',
}
NEGATIONS = {'not', "n't", 'no', 'never', 'hardly', 'barely'}


def _tokenize(text):
    return re.findall(r"[a-zA-Z']+", text.lower())


def analyze_sentiment(text):
    """
    Classify free-text feedback as 'positive', 'neutral', or 'negative'.

    Returns a dict with the label and a rough confidence score so callers
    (and tests) can inspect the reasoning.
    """
    if not text or not text.strip():
        return {'label': 'neutral', 'score': 0.0, 'positive_hits': 0, 'negative_hits': 0}

    tokens = _tokenize(text)
    score = 0
    positive_hits = 0
    negative_hits = 0

    for i, token in enumerate(tokens):
        negated = i > 0 and tokens[i - 1] in NEGATIONS
        if token in POSITIVE_WORDS:
            positive_hits += 1
            score += -1 if negated else 1
        elif token in NEGATIVE_WORDS:
            negative_hits += 1
            score += 1 if negated else -1

    if score > 0:
        label = 'positive'
    elif score < 0:
        label = 'negative'
    else:
        label = 'neutral'

    return {
        'label': label,
        'score': score,
        'positive_hits': positive_hits,
        'negative_hits': negative_hits,
    }


def sentiment_label(text):
    """Convenience wrapper returning just the label string."""
    return analyze_sentiment(text)['label']


def summarize_sentiment_trend(logs):
    """
    Given an iterable of objects with a `.sentiment` attribute (already
    labeled positive/neutral/negative), return counts and a trend summary.
    """
    counts = {'positive': 0, 'neutral': 0, 'negative': 0}
    for log in logs:
        label = getattr(log, 'sentiment', '') or 'neutral'
        if label not in counts:
            label = 'neutral'
        counts[label] += 1

    total = sum(counts.values())
    if total == 0:
        return {'counts': counts, 'total': 0, 'dominant': 'neutral', 'positive_ratio': 0}

    dominant = max(counts, key=counts.get)
    positive_ratio = round((counts['positive'] / total) * 100, 1)
    return {'counts': counts, 'total': total, 'dominant': dominant, 'positive_ratio': positive_ratio}
