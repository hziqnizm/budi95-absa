"""PDF report of the combined monthly trend."""

import base64
import io
from datetime import datetime

from reportlab.lib.units import cm
from reportlab.platypus import Image, PageBreak

from app.services.reports import base

HEADINGS = {
    "TREND OVERVIEW": "3.1  Trend Overview",
    "PEAK CONCERN PERIOD": "3.2  Peak Concern Period",
    "ASPECT TREND ANALYSIS": "3.3  Aspect Trend Analysis",
    "POSITIVE DEVELOPMENTS": "3.4  Positive Developments",
    "POLICY IMPLICATIONS": "3.5  Policy Implications",
    "ANALYST NOTE": "3.6  Analyst Note",
}


def trend_pdf(report, sentiment_chart, aspect_chart, period, total_comments, officer_id):
    """The two charts are PNG data URLs, drawn by the browser."""
    story = [
        *base.cover(
            "Combined Analysis Report", "Period", period,
            [
                f"Total Comments: {total_comments}",
                f"Prepared by Officer: {officer_id}",
                f"Generated: {datetime.now():%d %B %Y, %H:%M}",
            ],
        ),
        *base.contents([
            "1.0  Sentiment Trend", "2.0  Aspect Trend", "3.0  AI Trend Analysis", *HEADINGS.values(),
        ]),
        *base.section("1.0  Sentiment Trend"),
        *_chart(sentiment_chart),
        PageBreak(),
        *base.section("2.0  Aspect Trend"),
        *_chart(aspect_chart),
        PageBreak(),
        *base.section("3.0  AI Trend Analysis"),
        *(
            base.subsection(HEADINGS[heading], f"{label} {body}")
            for heading, label, body in base.split_sections(report, HEADINGS)
        ),
    ]
    return base.build(story, "BUDI95 ABSA System  |  Combined Analysis Report")


def _chart(data_url):
    if not data_url:
        return []
    picture = io.BytesIO(base64.b64decode(data_url.split(",")[-1]))
    return [Image(picture, width=base.CONTENT_WIDTH, height=8 * cm)]
