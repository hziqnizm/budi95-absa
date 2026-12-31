import io
from types import SimpleNamespace

import pytest
from openpyxl import load_workbook

URL = "https://www.tiktok.com/@demo/video/1"


@pytest.fixture
def apify(app, monkeypatch):
    """Replace the Apify client. `items` is what it returns, `inputs` what it was asked."""
    state = SimpleNamespace(items=[], inputs=[])

    class Client:
        def __init__(self, token):
            pass

        def actor(self, actor_id):
            return self

        def call(self, run_input):
            state.inputs.append(run_input)
            return SimpleNamespace(default_dataset_id="dataset")

        def dataset(self, dataset_id):
            return self

        def iterate_items(self):
            return iter(state.items)

    monkeypatch.setattr("app.services.scraper.ApifyClient", Client)
    app.config["APIFY_API_TOKEN"] = "test"
    return state


def scrape(client, url=URL, count="100"):
    return client.post("/scraping/run", data={"video_url": url, "comments_count": count})


def test_comments_are_returned_as_excel_without_personal_data(officer, apify):
    apify.items = [
        {"text": "kuota tak cukup", "submittedVideoUrl": URL, "createTimeISO": "2025-10-01", "uniqueId": "a"},
        {"text": "=1+1", "submittedVideoUrl": URL, "createTimeISO": "2025-10-02", "uniqueId": "b"},
        {"text": " "},
    ]
    response = scrape(officer, count="5000")
    rows = list(load_workbook(io.BytesIO(response.data)).active.iter_rows(values_only=True))
    assert rows == [
        ("comment", "video_url", "date"),
        ("kuota tak cukup", URL, "2025-10-01"),
        ("=1+1", URL, "2025-10-02"),
    ]
    assert apify.inputs[0]["commentsPerPost"] == 1000
    officer.post("/analyse", data={"file": (io.BytesIO(response.data), "scraped.xlsx")})
    assert officer.get("/api/analysis/1/comments").json["comments"][1]["text"] == "=1+1"


@pytest.mark.parametrize("url, count, message", [
    ("", "100", "Please enter a TikTok video URL"),
    ("tiktok.com/video", "100", "Must start with http"),
    ("https://example.com", "100", "valid TikTok video URL"),
    (URL, "many", "valid number"),
])
def test_invalid_input(officer, url, count, message):
    response = scrape(officer, url, count)
    assert response.status_code == 400 and message in response.json["error"]


def test_scraping_failures(app, officer, apify, monkeypatch):
    empty = scrape(officer)
    assert empty.status_code == 400 and "No comments found" in empty.json["error"]

    def fail(token):
        raise ConnectionError("no network")

    monkeypatch.setattr("app.services.scraper.ApifyClient", fail)
    assert scrape(officer).status_code == 502

    app.config["APIFY_API_TOKEN"] = None
    closed = scrape(officer)
    assert closed.status_code == 503 and "APIFY_API_TOKEN" in closed.json["error"]
