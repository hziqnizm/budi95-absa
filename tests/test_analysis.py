import io

import pandas as pd
import pytest

from app.models import Analysis
from tests.conftest import ANALYSIS_REPORT, ROWS, csv_file, upload


def comments_of(client, analysis_id=1, query=""):
    return client.get(f"/api/analysis/{analysis_id}/comments?{query}").json


def test_csv_upload_stores_every_prediction(app, officer):
    assert upload(officer, *ROWS).json == {"success": True, "analysis_id": 1}
    data = comments_of(officer)
    assert data["total"] == 3
    assert data["comments"][1] == {
        "text": "saya tak layak ke",
        "video_url": "https://www.tiktok.com/@demo/video/2",
        "date": "2025-10-02T08:00:00.000Z",
        "aspect": "Eligibility",
        "sentiment": "Negative",
        "aspect_conf": 90.0,
        "sentiment_conf": 80.0,
    }
    with app.app_context():
        summary = Analysis.query.one().summary
    assert summary["sentiment_counts"] == {"Negative": 2, "Neutral": 0, "Positive": 1}
    assert summary["aspect_sentiment"]["Adequacy"] == {"Negative": 1, "Neutral": 0, "Positive": 1}
    assert summary["most_negative_aspect"] == "Adequacy"


def test_excel_upload(officer):
    file = io.BytesIO()
    pd.DataFrame({"Komen": ["kuota tak cukup"], "Tarikh": ["2025-10-01"]}).to_excel(file, index=False)
    file.seek(0)
    assert officer.post("/analyse", data={"file": (file, "comments.xlsx")}).json["success"]
    assert comments_of(officer)["comments"][0]["date"] == "2025-10-01"


def test_repeated_comments_keep_their_own_date_and_link(officer):
    upload(officer, "sama je,https://a.my/1,2025-10-01", "sama je,https://a.my/2,2025-11-01")
    stored = comments_of(officer)["comments"]
    assert [c["date"] for c in stored] == ["2025-10-01", "2025-11-01"]
    assert [c["video_url"] for c in stored] == ["https://a.my/1", "https://a.my/2"]


def test_empty_comments_and_unsafe_links_are_dropped(officer):
    upload(officer, "ok,,", ",,", "kuota tak cukup,javascript:alert(1),")
    data = comments_of(officer)
    assert data["total"] == 1
    assert data["comments"][0]["video_url"] is None


@pytest.mark.parametrize("data, message", [
    ({}, "No file uploaded"),
    ({"file": csv_file("x", name="comments.txt")}, "Only CSV or Excel"),
    ({"file": csv_file("1,2", header="a,b")}, 'Column "comment" not found'),
    ({"file": csv_file("ok")}, "No valid comments"),
    ({"file": (io.BytesIO(b"not excel"), "broken.xlsx")}, "Could not read file"),
])
def test_unusable_files_are_rejected(officer, data, message):
    response = officer.post("/analyse", data=data)
    assert response.status_code == 400
    assert message in response.json["error"]


def test_missing_model_stops_the_analysis(app, officer):
    del app.extensions["absa_predictor"]
    response = upload(officer, *ROWS)
    assert response.status_code == 503
    assert "model is not available" in response.json["error"]
    with app.app_context():
        assert Analysis.query.count() == 0


def test_predictions_can_be_filtered_and_paged(officer):
    upload(officer, *ROWS)
    assert comments_of(officer, query="sentiment=Positive")["total"] == 1
    assert comments_of(officer, query="aspect=Eligibility&sentiment=Negative")["total"] == 1
    page = comments_of(officer, query="per_page=2&page=2")
    assert page["total"] == 3 and len(page["comments"]) == 1


def test_results_and_history_show_the_analysis(officer):
    upload(officer, *ROWS, name="October batch")
    assert "October batch" in officer.get("/dashboard").text
    results = officer.get("/results/1").text
    assert "October batch" in results and "66.7%" in results
    profile = officer.get("/profile?filter=week").text
    assert "October batch" in profile


def test_rename_and_delete(app, officer):
    upload(officer, *ROWS)
    assert officer.post("/analysis/1/rename", json={"name": " New "}).json["name"] == "New"
    assert officer.post("/analysis/1/rename", json={"name": " "}).status_code == 400
    assert officer.post("/analysis/1/rename", json={"name": "x" * 101}).status_code == 400
    assert officer.delete("/delete/1").json["success"]
    assert officer.get("/results/1").status_code == 404


@pytest.mark.parametrize("method, url", [
    ("get", "/results/1"), ("get", "/api/analysis/1/comments"), ("get", "/export/csv/1"),
    ("get", "/export/pdf/1"), ("post", "/analysis/1/rename"), ("post", "/regenerate-analysis/1"),
    ("delete", "/delete/1"),
])
def test_officer_cannot_touch_the_analysis_of_another(login, admin, method, url):
    upload(login("officer1"), *ROWS)
    assert getattr(login("officer2"), method)(url).status_code == 403
    assert admin.get("/results/1").status_code == 200


def test_ai_report_is_saved_with_the_analysis(app, officer, gemini):
    upload(officer, *ROWS)
    assert "1. [Adequacy | Negative | conf:0.80] kuota tak cukup" in gemini[0]
    assert "KEY ISSUE 1: ADEQUACY" in gemini[0]
    with app.app_context():
        assert Analysis.query.one().ai_analysis == ANALYSIS_REPORT


def test_analysis_works_without_gemini_and_can_be_completed_later(officer, request):
    upload(officer, *ROWS)
    refused = officer.post("/regenerate-analysis/1")
    assert refused.status_code == 503 and "GEMINI_API_KEY" in refused.json["error"]
    request.getfixturevalue("gemini")
    assert officer.post("/regenerate-analysis/1").json["ai_analysis"] == ANALYSIS_REPORT


def test_gemini_failure_keeps_the_old_report(app, officer, gemini, monkeypatch):
    upload(officer, *ROWS)

    def fail(**options):
        raise ConnectionError("no network")

    monkeypatch.setattr("app.services.gemini.genai.Client", fail)
    response = officer.post("/regenerate-analysis/1")
    assert response.status_code == 503 and "unavailable" in response.json["error"]
    with app.app_context():
        assert Analysis.query.one().ai_analysis == ANALYSIS_REPORT
