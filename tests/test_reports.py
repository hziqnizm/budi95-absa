import base64
import csv
import io

from PIL import Image
from pypdf import PdfReader

from app.services.reports.base import split_sections
from tests.conftest import ANALYSIS_REPORT, ROWS, upload


def pdf_text(response):
    assert response.mimetype == "application/pdf"
    pages = PdfReader(io.BytesIO(response.data)).pages
    return " ".join(" ".join(page.extract_text() for page in pages).split())


def test_csv_export(officer):
    upload(officer, *ROWS)
    response = officer.get("/export/csv/1")
    assert response.data.startswith(b"\xef\xbb\xbf")
    rows = list(csv.DictReader(io.StringIO(response.data.decode("utf-8-sig"))))
    assert len(rows) == 3
    assert rows[0]["Comment"] == "kuota tak cukup"
    assert rows[0]["Predicted Aspect"] == "Adequacy"
    assert rows[0]["Sentiment Confidence"] == "0.8000"


def test_pdf_export_with_ai_report(officer, gemini):
    upload(officer, *ROWS, name="Quota & price <test>")
    text = pdf_text(officer.get("/export/pdf/1"))
    for expected in (
        "Quota & price <test>", "Prepared by Officer: officer1", "Negative 2 66.7%",
        "Adequacy 1 0 1 2 66.7%", "a) Adequacy", "b) Government Trust", "c) General",
        "The quota is < 300 litres & too small.", "3.5 Analyst Note Based on social media.",
    ):
        assert expected in text


def test_key_issues_heading_stays_with_the_first_issue(officer, gemini, monkeypatch):
    long_issue = "Many people say the quota is too small. " * 60
    report = ANALYSIS_REPORT.replace("The quota is < 300 litres & too small.", long_issue)
    monkeypatch.setattr("app.services.narrative.write_report", lambda prompt: report)
    upload(officer, *ROWS)
    pages = PdfReader(io.BytesIO(officer.get("/export/pdf/1").data)).pages[2:]
    page = next(p.extract_text() for p in pages if "Key Issues" in p.extract_text())
    assert "a) Adequacy" in page


def test_pdf_export_without_ai_report(officer):
    upload(officer, *ROWS)
    assert "AI analysis was not generated" in pdf_text(officer.get("/export/pdf/1"))


def test_heading_words_inside_a_sentence_do_not_split_the_report():
    report = "TREND OVERVIEW\n\nThe trend overview is good.\n\nANALYST NOTE: short\nEnd."
    assert split_sections(report, ["TREND OVERVIEW", "ANALYST NOTE"]) == [
        ("TREND OVERVIEW", "", "The trend overview is good."),
        ("ANALYST NOTE", "short", "End."),
    ]


def test_trend_pdf_contains_the_charts(officer):
    file = io.BytesIO()
    Image.new("RGBA", (10, 10), "green").save(file, "PNG")
    picture = "data:image/png;base64," + base64.b64encode(file.getvalue()).decode()
    response = officer.post("/combined/export-pdf", json={
        "ai_analysis": "TREND OVERVIEW\n\nNegative views fell.",
        "date_range": "Oct 2025 — Nov 2025",
        "total_comments": 3,
        "sentiment_chart": picture,
        "aspect_chart": picture,
    })
    text = pdf_text(response)
    assert "Oct 2025 — Nov 2025" in text and "3.1 Trend Overview Negative views fell." in text
    assert sum(len(page.images) for page in PdfReader(io.BytesIO(response.data)).pages) == 2


def test_trend_pdf_needs_the_ai_report(officer):
    assert officer.post("/combined/export-pdf", json={}).status_code == 400
