"""Counts and percentages of a set of predictions."""

from app.taxonomy import SENTIMENTS, with_known_aspects


def percentage(part, whole):
    return round(part / whole * 100, 1) if whole else 0


def summarize(predictions):
    """`predictions` is a non-empty list of dicts with `aspect` and `sentiment`."""
    total = len(predictions)
    aspects = with_known_aspects(p["aspect"] for p in predictions)
    table = {aspect: dict.fromkeys(SENTIMENTS, 0) for aspect in aspects}
    for p in predictions:
        table[p["aspect"]][p["sentiment"]] += 1

    aspect_counts = {aspect: sum(row.values()) for aspect, row in table.items()}
    sentiment_counts = {s: sum(row[s] for row in table.values()) for s in SENTIMENTS}
    return {
        "total": total,
        "aspect_counts": aspect_counts,
        "sentiment_counts": sentiment_counts,
        "aspect_sentiment": table,
        "sentiment_pct": {s: percentage(n, total) for s, n in sentiment_counts.items()},
        "aspect_pct": {a: percentage(n, total) for a, n in aspect_counts.items()},
        "most_negative_aspect": max(table, key=lambda a: table[a]["Negative"]),
    }
