from app.models import Analysis, Officer
from app.services.trends import comments_by_month


def run(app, *command):
    return app.test_cli_runner().invoke(args=command)


def test_create_admin(app, login):
    assert "created" in run(app, "create-admin", "--id", "boss", "--password", "secret1").output
    assert login("boss").response.location == "/admin"
    assert "already exists" in run(app, "create-admin", "--id", "boss", "--password", "secret1").output
    assert "at least 6" in run(app, "create-admin", "--id", "other", "--password", "123").output


def test_load_demo_twice_adds_the_data_once(app, login):
    assert run(app, "load-demo", "--password", "secret1").exit_code == 0
    with app.app_context():
        before = Analysis.query.count()
        north = Officer.query.filter_by(officer_id="officer.north").one()
        assert len(comments_by_month(north.id)) == 6
    assert "already loaded" in run(app, "load-demo", "--password", "secret1").output
    with app.app_context():
        assert Analysis.query.count() == before == 9
    assert "Combined Analysis" in login("officer.north").get("/combined").text


def test_load_demo_needs_the_model(app):
    del app.extensions["absa_predictor"]
    result = run(app, "load-demo", "--password", "secret1")
    assert result.exit_code == 1 and "model is not available" in result.output
    with app.app_context():
        assert Officer.query.count() == 3
