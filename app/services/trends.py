"""Monthly trends, grouped by the date a comment was posted on TikTok."""

from collections import defaultdict
from datetime import datetime

from app.models import Analysis, Comment
from app.services.summary import percentage
from app.taxonomy import ASPECTS, SENTIMENTS

FIRST_YEAR, LAST_YEAR = 2020, 2030


def parse_month(key):
    """Return the first day of a "YYYY-MM" month, or None when it is not a valid month."""
    try:
        month = datetime.strptime(key, "%Y-%m")
    except ValueError:
        return None
    return month if FIRST_YEAR <= month.year <= LAST_YEAR else None


def comments_by_month(officer_id):
    """All dated comments of an officer as {"YYYY-MM": [Comment, ...]}, oldest month first."""
    dated = (
        Comment.query.join(Analysis)
        .filter(Analysis.officer_id == officer_id, Comment.date.isnot(None))
        .all()
    )
    months = defaultdict(list)
    for comment in dated:
        key = comment.date.strip()[:7]
        if parse_month(key):
            months[key].append(comment)
    return dict(sorted(months.items()))


def monthly_statistics(officer_id):
    return {key: _statistics(key, comments) for key, comments in comments_by_month(officer_id).items()}


def _statistics(key, comments):
    total = len(comments)
    table = {aspect: dict.fromkeys(SENTIMENTS, 0) for aspect in ASPECTS}
    for comment in comments:
        row = table.setdefault(comment.predicted_aspect, dict.fromkeys(SENTIMENTS, 0))
        row[comment.predicted_sentiment] += 1
    counts = {s: sum(row[s] for row in table.values()) for s in SENTIMENTS}
    return {
        "total": total,
        "negative": counts["Negative"],
        "neutral": counts["Neutral"],
        "positive": counts["Positive"],
        "aspect_sentiment": table,
        "neg_pct": percentage(counts["Negative"], total),
        "neu_pct": percentage(counts["Neutral"], total),
        "pos_pct": percentage(counts["Positive"], total),
        "month_label": parse_month(key).strftime("%b %Y"),
    }
