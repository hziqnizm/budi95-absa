import pytest

from tests.conftest import ROWS, upload


@pytest.fixture
def with_data(officer):
    upload(officer, *ROWS)
    upload(officer, "kuota tak cukup lagi,,2025-10-20", "tarikh pelik,,unknown", "tiada tarikh,,")
    return officer


def test_two_analyses_are_needed(officer):
    upload(officer, *ROWS)
    assert "Not Enough Data" in officer.get("/combined").text


def test_comments_are_grouped_by_the_month_they_were_posted(with_data):
    page = with_data.get("/combined").text
    assert "Oct 2025" in page and "Nov 2025" in page
    october = with_data.get("/combined/month/2025-10").json
    assert october["month_label"] == "October 2025"
    assert october["total"] == 3
    assert october["comments"][0]["sentiment_confidence"] == 80.0


def test_month_detail_filters(with_data):
    assert "3 of 3 comments" in with_data.get("/combined/month-detail/2025-10").text
    filtered = with_data.get("/combined/month-detail/2025-10?aspect=Eligibility&sentiment=Negative").text
    assert "1 of 3 comments" in filtered
    assert "saya tak layak ke" in filtered and "kuota tak cukup" not in filtered


def test_invalid_month(with_data):
    assert with_data.get("/combined/month/2025-13").status_code == 400
    assert with_data.get("/combined/month-detail/abc").location == "/combined"


def test_trends_hold_only_the_officers_own_comments(with_data, login):
    assert login("officer2").get("/combined/month/2025-10").json["total"] == 0


def test_ai_trend_report(with_data, gemini):
    assert with_data.post("/combined/generate-narrative").json["success"]
    assert "from Oct 2025 to Nov 2025" in gemini[0]
    assert "Oct 2025: 3 comments, Negative 100.0%" in gemini[0]


def test_ai_trend_report_without_data_or_key(officer, with_data, login):
    assert login("officer2").post("/combined/generate-narrative").status_code == 400
    assert with_data.post("/combined/generate-narrative").status_code == 503


def test_admin_has_no_trends(admin):
    assert admin.get("/combined").location == "/admin"
    assert admin.post("/combined/generate-narrative").status_code == 403
