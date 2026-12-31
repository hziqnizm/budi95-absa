"""PDF report of one analysis batch."""

from app.services.reports import base
from app.taxonomy import SENTIMENTS, with_known_aspects

HEADINGS = {
    "EXECUTIVE SUMMARY": "3.1  Executive Summary",
    "KEY ISSUE 1": "3.2  Key Issues",
    "KEY ISSUE 2": "3.2  Key Issues",
    "KEY ISSUE 3": "3.2  Key Issues",
    "POSITIVE SIGNALS": "3.3  Positive Signals",
    "POLICY RECOMMENDATIONS": "3.4  Policy Recommendations",
    "ANALYST NOTE": "3.5  Analyst Note",
}
NO_REPORT = (
    "AI analysis was not generated for this batch. Use the Regenerate Analysis button "
    "in the dashboard to generate it before exporting."
)


def analysis_pdf(analysis):
    summary = analysis.summary
    story = [
        *base.cover(
            "Public Aspect-Based Sentiment Analysis Report", "Analysis Name", analysis.name,
            [
                f"Programme: {analysis.program}",
                f"Date of Analysis: {analysis.created_at:%d %B %Y, %H:%M}",
                f"Total Comments Analysed: {analysis.total_comments}",
                f"Prepared by Officer: {analysis.officer.officer_id if analysis.officer else 'Unknown'}",
            ],
        ),
        *base.contents([
            "1.0  Sentiment Summary", "2.0  Aspect Distribution", "3.0  Key Findings",
            *dict.fromkeys(HEADINGS.values()),
        ]),
        *base.section("1.0  Sentiment Summary"),
        *base.table(_sentiment_rows(summary), [7, 4.5, 4.5]),
        *base.section("2.0  Aspect Distribution"),
        *base.table(_aspect_rows(summary), [5, 2.5, 2.5, 2.5, 2, 1.5]),
        *base.section("3.0  Key Findings"),
        *_findings(analysis.ai_analysis),
    ]
    return base.build(story, "BUDI95 ABSA System")


def _sentiment_rows(summary):
    counts, percentages = summary["sentiment_counts"], summary["sentiment_pct"]
    return [["Sentiment", "Count", "Percentage"]] + [
        [s, counts[s], f"{percentages[s]}%"] for s in SENTIMENTS
    ]


def _aspect_rows(summary):
    counts, percentages = summary["aspect_counts"], summary["aspect_pct"]
    table = summary["aspect_sentiment"]
    return [["Aspect", *SENTIMENTS, "Total", "%"]] + [
        [a, *(table.get(a, {}).get(s, 0) for s in SENTIMENTS), counts.get(a, 0), f"{percentages.get(a, 0)}%"]
        for a in with_known_aspects(counts)
    ]


def _findings(report):
    if not report:
        return [base.text(NO_REPORT, base.BODY)]
    story, issues = [], 0
    for heading, label, body in base.split_sections(report, HEADINGS):
        if not heading.startswith("KEY ISSUE"):
            story.append(base.subsection(HEADINGS[heading], f"{label} {body}"))
            continue
        if not issues:
            story.append(base.text(HEADINGS[heading], base.HEADING_2))
        title = f"{'abc'[issues]}) {label.title() or heading.title()}"
        story.append(base.subsection(title, body, base.HEADING_3))
        issues = min(issues + 1, 2)
    return story
