from flask import Flask, jsonify, render_template, request
from flask_login import LoginManager
from flask_wtf.csrf import CSRFError, CSRFProtect

from app.config import Config
from app.models import Officer, db

login_manager = LoginManager()
login_manager.login_view = "auth.login"
csrf = CSRFProtect()


@login_manager.user_loader
def load_user(user_id):
    officer = db.session.get(Officer, int(user_id))
    return officer if officer and officer.is_active else None


def create_app(overrides=None):
    app = Flask(__name__, instance_path=str(Config.MODEL_DIR.parent / "instance"))
    app.config.from_object(Config)
    app.config.update(overrides or {})
    if not app.config["SECRET_KEY"]:
        raise RuntimeError("SECRET_KEY is not set. Copy .env.example to .env and fill it in.")

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    from app.cli import create_admin, load_demo
    from app.routes import admin, analysis, auth, scraping, trends

    for module in (auth, analysis, scraping, trends, admin):
        app.register_blueprint(module.bp)
    app.cli.add_command(create_admin)
    app.cli.add_command(load_demo)

    app.register_error_handler(CSRFError, expired_form)
    app.register_error_handler(403, forbidden)
    app.register_error_handler(413, file_too_large)

    with app.app_context():
        db.create_all()
    return app


def forbidden(error):
    return _refuse("Access denied. You do not have permission to view this page.", 403)


def expired_form(error):
    return _refuse("This page has expired. Reload it and try again.", 400)


def file_too_large(error):
    return jsonify({"error": "File is too large. Maximum upload size is 16MB."}), 413


def _refuse(message, status):
    """Browser pages get a readable page, requests made by JavaScript get JSON."""
    if "text/html" in request.headers.get("Accept", ""):
        return render_template("login.html", error=message), status
    return jsonify({"error": message}), status
