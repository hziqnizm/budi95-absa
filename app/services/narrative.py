"""Prompts for the two Gemini reports: one analysis batch, and the monthly trend."""

from collections import Counter

from app.services.gemini import write_report
from app.services.summary import percentage
from app.taxonomy import ASPECT_DEFINITIONS, ASPECTS, SENTIMENTS

SAMPLE_SIZE = 200
MAX_COMMENT_LENGTH = 150

ANALYSIS_PROMPT = """You are a senior policy data analyst reviewing public sentiment analysis \
results for the {programme} fuel subsidy programme in Malaysia. \
The comments were collected from TikTok and classified using an IndoBERT \
Aspect-Based Sentiment Analysis (ABSA) model across five policy aspects:
{aspect_list_text}

STATISTICAL SUMMARY:
{stats_summary}

CLASSIFIED COMMENTS (sample of up to 200):
{predictions_text}

Based on this data, write a structured analytical report with the following sections.
Write in clear, professional English suitable for a government policy officer.
Be specific — reference actual themes, numbers, and patterns from the data.

Structure your response EXACTLY as follows.
CRITICAL FORMATTING RULES:
- Each section header MUST be on its own separate line
- There MUST be a blank line before each section header
- There MUST be a blank line after each section header
- Write each section as flowing prose paragraphs, NOT bullet points
- Do NOT use markdown symbols like **, ##, *, or numbered lists
- Use EXACTLY the section headers shown below — do not change them

Use this EXACT format with these EXACT headers:

EXECUTIVE SUMMARY

[Write 2-3 sentences summarising the overall public sentiment and the most critical finding from the data. You MUST explicitly name all five aspect categories together with their comment counts somewhere in this section, so an aspect that is not chosen as a Key Issue below is still visible to the officer. Comment counts by aspect: {aspect_count_summary}.]

KEY ISSUE 1: {issue1_aspect}

[Write a detailed paragraph explaining the main complaints and concerns under the {issue1_aspect} aspect. Reference specific themes, comment numbers, and patterns from the data. Explain why this matters for policy.]

KEY ISSUE 2: {issue2_aspect}

[Write a detailed paragraph for the {issue2_aspect} aspect using the same structure. Reference specific themes from the classified comments.]

KEY ISSUE 3: {issue3_aspect}

[Write a detailed paragraph for the {issue3_aspect} aspect. Reference specific themes from the classified comments.]

POSITIVE SIGNALS

[Write a paragraph on what the public appreciates or finds positive about the programme. If positive sentiment is very low (under 15%), note this explicitly and describe the limited positive feedback that exists.]

POLICY RECOMMENDATIONS

[Write 2-3 specific actionable recommendations for programme improvement based directly on the key issues above. Reference the data. Write as flowing sentences, not a numbered or bulleted list.]

ANALYST NOTE

[Write exactly one sentence noting the limitations of this analysis — that it is based on social media comments and model predictions.]
"""

TREND_PROMPT = """You are a senior policy data analyst reviewing monthly \
sentiment trends for the BUDI95 fuel subsidy programme in Malaysia \
from {period_label}. The data was collected from TikTok \
comments and classified using an IndoBERT ABSA model.

MONTHLY TREND DATA:
{trend_summary}

Write a structured trend analysis report with the following sections.
Write in clear, professional English for a government policy officer.
Be specific — reference actual months, numbers, and patterns.

CRITICAL FORMATTING RULES:
- Each section header MUST be on its own separate line
- There MUST be a blank line before and after each header
- Write in flowing prose paragraphs, NOT bullet points
- Do NOT use markdown symbols like **, ##, or *

Use this EXACT format:

TREND OVERVIEW

[2-3 sentences summarising the overall sentiment pattern across {period_label}.]

PEAK CONCERN PERIOD

[Identify which month(s) showed the highest negative sentiment and why.]

ASPECT TREND ANALYSIS

[Analyse which policy aspects showed the most concerning trends across the months.]

POSITIVE DEVELOPMENTS

[Note any months or periods where sentiment improved and what this suggests.]

POLICY IMPLICATIONS

[2-3 specific actionable recommendations based on the trend patterns.]

ANALYST NOTE

[One sentence on the limitations of this trend analysis.]
"""


def analysis_report(predictions, programme):
    return write_report(analysis_prompt(predictions, programme))


def trend_report(monthly_data):
    return write_report(trend_prompt(monthly_data))


def analysis_prompt(predictions, programme):
    total = len(predictions)
    aspects = Counter(p["aspect"] for p in predictions)
    sentiments = Counter(p["sentiment"] for p in predictions)
    negatives = Counter(p["aspect"] for p in predictions if p["sentiment"] == "Negative")

    statistics = "\n".join([
        f"Total comments analysed: {total}",
        "Sentiment distribution: "
        + ", ".join(f"{s} {percentage(sentiments[s], total)}%" for s in SENTIMENTS),
        "Aspect distribution: " + ", ".join(f"{a}: {n}" for a, n in aspects.most_common()),
    ])
    comments = "\n".join(
        f"{i}. [{p['aspect']} | {p['sentiment']} | conf:{p['sentiment_confidence']:.2f}] "
        f"{p['text'][:MAX_COMMENT_LENGTH]}"
        for i, p in enumerate(predictions[:SAMPLE_SIZE], 1)
    )
    most_negative = [aspect for aspect, _ in negatives.most_common() if aspect in ASPECTS]
    issues = (most_negative + [a for a in ASPECTS if a not in most_negative])[:3]

    return ANALYSIS_PROMPT.format(
        programme=programme,
        aspect_list_text="\n".join(f"- {a} ({ASPECT_DEFINITIONS[a]})" for a in ASPECTS),
        aspect_count_summary=", ".join(f"{a} ({aspects[a]})" for a in ASPECTS),
        stats_summary=statistics,
        predictions_text=comments,
        issue1_aspect=issues[0].upper(),
        issue2_aspect=issues[1].upper(),
        issue3_aspect=issues[2].upper(),
    )


def trend_prompt(monthly_data):
    months = [month for _, month in sorted(monthly_data.items())]
    first, last = months[0]["month_label"], months[-1]["month_label"]
    lines = []
    for month in months:
        negatives = ", ".join(
            f"{a}: {month['aspect_sentiment'].get(a, {}).get('Negative', 0)} neg" for a in ASPECTS
        )
        lines.append(
            f"{month['month_label']}: {month['total']} comments, Negative {month['neg_pct']}%, "
            f"Neutral {month['neu_pct']}%, Positive {month['pos_pct']}% | Aspects — {negatives}"
        )
    return TREND_PROMPT.format(
        period_label=first if first == last else f"{first} to {last}",
        trend_summary="\n".join(lines),
    )
