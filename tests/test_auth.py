import pytest

from app import create_app
from app.models import Officer, db

PAGE = {"Accept": "text/html"}  # what a browser sends when it opens a page


def test_officer_and_admin_open_their_own_dashboard(login):
    assert login("officer1").response.location == "/dashboard"
    assert login("admin").response.location == "/admin"


@pytest.mark.parametrize("officer_id, password, message", [
    ("nobody", "secret1", "Officer ID not recognised"),
    ("officer1", "wrong", "Incorrect password"),
    ("", "", "Officer ID and password are required"),
])
def test_invalid_login_is_rejected(login, officer_id, password, message):
    client = login(officer_id, password)
    assert message in client.response.text
    assert client.get("/dashboard").status_code == 302


def test_deactivated_officer_cannot_log_in_and_loses_an_open_session(app, login):
    open_session = login("officer1")
    with app.app_context():
        Officer.query.filter_by(officer_id="officer1").one().is_active = False
        db.session.commit()
    assert "deactivated" in login("officer1").response.text
    assert open_session.get("/dashboard").status_code == 302


@pytest.mark.parametrize("url", ["/admin", "/admin/officers", "/admin/analyses", "/model-status"])
def test_officer_cannot_open_admin_pages(officer, url):
    response = officer.get(url, headers=PAGE)
    assert response.status_code == 403
    assert "Access denied" in response.text


def test_logout(officer):
    assert officer.get("/logout").location == "/landing"
    assert officer.get("/dashboard").status_code == 302


def test_post_without_csrf_token_is_refused(app, login):
    client = login("admin")
    app.config["WTF_CSRF_ENABLED"] = True
    response = client.post("/admin/officers/delete/1")
    assert response.status_code == 400
    assert "expired" in response.json["error"]


def test_app_does_not_start_without_a_secret_key():
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app({"SECRET_KEY": None})
