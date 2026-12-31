import io
from types import SimpleNamespace

import pytest

from app import create_app
from app.models import Officer, db

ANALYSIS_REPORT = """EXECUTIVE SUMMARY

Most comments are negative.

KEY ISSUE 1: ADEQUACY

The quota is < 300 litres & too small.

KEY ISSUE 2: Government Trust

Some positive signals were seen in this text.

KEY ISSUE 3: GENERAL

Mixed views.

POSITIVE SIGNALS

People like the price.

POLICY RECOMMENDATIONS

Raise the quota.

ANALYST NOTE

Based on social media."""


class FakePredictor:
    """Rules in place of the model, so the tests are fast and need no model files."""

    name = "fake-model"

    def predict(self, texts):
        return [
            {
                "aspect": "Eligibility" if "layak" in text else "Adequacy",
                "sentiment": "Positive" if "bagus" in text else "Negative",
                "aspect_confidence": 0.9,
                "sentiment_confidence": 0.8,
            }
            for text in texts
        ]


@pytest.fixture
def app(tmp_path):
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test",
        "WTF_CSRF_ENABLED": False,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'test.db'}",
        "GEMINI_API_KEY": None,
        "APIFY_API_TOKEN": None,
        "MODEL_DIR": tmp_path / "model",
    })
    app.extensions["absa_predictor"] = FakePredictor()
    with app.app_context():
        for officer_id, role in (("officer1", "officer"), ("officer2", "officer"), ("admin", "admin")):
            account = Officer(officer_id=officer_id, role=role)
            account.set_password("secret1")
            db.session.add(account)
        db.session.commit()
    return app


@pytest.fixture
def login(app):
    def _login(officer_id, password="secret1"):
        client = app.test_client()
        client.response = client.post("/login", data={"officer_id": officer_id, "password": password})
        return client
    return _login


@pytest.fixture
def officer(login):
    return login("officer1")


@pytest.fixture
def admin(login):
    return login("admin")


@pytest.fixture
def gemini(app, monkeypatch):
    """Replace the Gemini client. Returns the prompts that were sent."""
    prompts = []

    class Client:
        def __init__(self, **options):
            self.models = self

        def generate_content(self, model, contents):
            prompts.append(contents)
            return SimpleNamespace(text=ANALYSIS_REPORT)

    monkeypatch.setattr("app.services.gemini.genai.Client", Client)
    app.config["GEMINI_API_KEY"] = "test"
    return prompts


def csv_file(*rows, header="comment,video_url,date", name="comments.csv"):
    return io.BytesIO("\n".join([header, *rows]).encode()), name


def upload(client, *rows, name="Batch 1", **options):
    response = client.post("/analyse", data={"file": csv_file(*rows, **options), "analysis_name": name})
    return response


ROWS = (
    "kuota tak cukup,https://www.tiktok.com/@demo/video/1,2025-10-01T08:00:00.000Z",
    "saya tak layak ke,https://www.tiktok.com/@demo/video/2,2025-10-02T08:00:00.000Z",
    "bagus program ni,https://www.tiktok.com/@demo/video/3,2025-11-03T08:00:00.000Z",
)
