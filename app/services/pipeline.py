"""One analysis batch from start to end: predict, summarise, write the AI report, store."""

import json

from flask import current_app

from app.models import Analysis, Comment, db
from app.services.gemini import GeminiUnavailable
from app.services.inference import get_predictor
from app.services.narrative import analysis_report
from app.services.summary import summarize

PROGRAMME = "BUDI95"


def run_analysis(name, comments, officer, with_report=True):
    """`comments` is a list of dicts with `text`, `video_url` and `date`."""
    predictions = get_predictor().predict([c["text"] for c in comments])
    rows = [comment | prediction for comment, prediction in zip(comments, predictions, strict=True)]

    analysis = Analysis(
        name=name,
        program=PROGRAMME,
        officer_id=officer.id,
        total_comments=len(rows),
        summary_json=json.dumps(summarize(rows)),
        ai_analysis=_write_report(rows) if with_report else None,
        comments=[
            Comment(
                original_text=row["text"],
                video_url=row["video_url"],
                date=row["date"],
                predicted_aspect=row["aspect"],
                predicted_sentiment=row["sentiment"],
                aspect_confidence=row["aspect_confidence"],
                sentiment_confidence=row["sentiment_confidence"],
            )
            for row in rows
        ],
    )
    db.session.add(analysis)
    db.session.commit()
    return analysis


def _write_report(rows):
    """The report is an extra: without it the analysis is still saved and can be completed later."""
    try:
        return analysis_report(rows, PROGRAMME)
    except GeminiUnavailable as error:
        current_app.logger.warning("Analysis saved without an AI report: %s", error)
        return None
