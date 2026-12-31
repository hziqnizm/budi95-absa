import pytest

from app.models import Analysis, Comment, Officer
from tests.conftest import ROWS, upload


def form(officer_id="officer3", password="secret3", confirm=None, **extra):
    return {
        "officer_id": officer_id,
        "password": password,
        "confirm_password": password if confirm is None else confirm,
        **extra,
    }


def test_added_officer_can_log_in(admin, login):
    assert "created successfully" in admin.post("/admin/officers/add", data=form()).text
    assert login("officer3", "secret3").response.location == "/dashboard"


@pytest.mark.parametrize("data, message", [
    (form(officer_id="abc"), "at least 4 characters"),
    (form(password="12345"), "at least 6 characters"),
    (form(confirm="other"), "Passwords do not match"),
    (form(password=""), "required"),
    (form(officer_id="officer1"), "already exists"),
])
def test_add_officer_validation(app, admin, data, message):
    assert message in admin.post("/admin/officers/add", data=data).text
    with app.app_context():
        assert Officer.query.count() == 3


def test_edit_officer(admin, login):
    data = form("officer9", "secret9", is_active="on")
    assert "updated successfully" in admin.post("/admin/officers/edit/1", data=data).text
    assert login("officer9", "secret9").response.location == "/dashboard"


def test_edit_without_password_keeps_the_old_one(admin, login):
    admin.post("/admin/officers/edit/1", data=form("officer9", "", is_active="on"))
    assert login("officer9").response.location == "/dashboard"


def test_rejected_edit_changes_nothing(app, admin):
    admin.post("/admin/officers/edit/1", data=form("officer9", "123", is_active="on"))
    with app.app_context():
        assert Officer.query.filter_by(officer_id="officer1").one().is_active


def test_toggle_officer(admin, login):
    assert admin.post("/admin/officers/toggle/1").json["is_active"] is False
    assert "deactivated" in login("officer1").response.text
    assert admin.post("/admin/officers/toggle/1").json["is_active"] is True


def test_deleting_an_officer_deletes_their_analyses_only(app, admin, login):
    upload(login("officer1"), *ROWS)
    upload(login("officer2"), *ROWS)
    assert admin.post("/admin/officers/delete/1").json["success"]
    with app.app_context():
        assert Officer.query.filter_by(officer_id="officer1").first() is None
        assert Analysis.query.one().officer.officer_id == "officer2"
        assert Comment.query.count() == 3


def test_admin_account_cannot_be_edited_or_deleted(admin):
    assert admin.post("/admin/officers/delete/3").status_code == 403
    assert admin.get("/admin/officers/edit/3").status_code == 403


def test_admin_sees_the_analyses_of_every_officer(admin, login):
    upload(login("officer1"), *ROWS, name="From one")
    upload(login("officer2"), *ROWS, name="From two")
    everything = admin.get("/admin/analyses").text
    assert "From one" in everything and "From two" in everything
    filtered = admin.get("/admin/analyses?officer=officer2").text
    assert "From one" not in filtered and "From two" in filtered
    assert "From one" in admin.get("/admin").text


def test_model_status(app, admin):
    assert "Model Online" in admin.get("/model-status").text
    del app.extensions["absa_predictor"]
    assert "Model Offline" in admin.get("/model-status").text
