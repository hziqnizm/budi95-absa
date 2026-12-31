from flask import Blueprint, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app.models import Officer
from app.taxonomy import ASPECTS

bp = Blueprint("auth", __name__)


@bp.get("/")
def root():
    return redirect(url_for("analysis.dashboard" if current_user.is_authenticated else "auth.landing"))


@bp.get("/landing")
def landing():
    if current_user.is_authenticated:
        return redirect(url_for("analysis.dashboard"))
    return render_template("landing.html", aspects=ASPECTS)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("analysis.dashboard"))
    error = None
    if request.method == "POST":
        officer_id = request.form.get("officer_id", "").strip()
        password = request.form.get("password", "").strip()
        officer = Officer.query.filter_by(officer_id=officer_id).first()
        if not officer_id or not password:
            error = "Officer ID and password are required."
        elif officer is None:
            error = "Officer ID not recognised. Please check your credentials."
        elif not officer.check_password(password):
            error = "Incorrect password. Please try again."
        elif not officer.is_active:
            error = "This account has been deactivated. Contact your administrator."
        else:
            login_user(officer)
            return redirect(url_for("admin.dashboard" if officer.is_admin else "analysis.dashboard"))
    return render_template("login.html", error=error)


@bp.get("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("auth.landing"))
