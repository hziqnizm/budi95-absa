from flask import Blueprint, abort, current_app, jsonify, render_template, request

from app.models import Analysis, Officer, db
from app.routes.access import admin_required
from app.services.inference import ModelUnavailable, get_predictor
from app.taxonomy import ASPECTS

bp = Blueprint("admin", __name__)

MIN_ID_LENGTH, MIN_PASSWORD_LENGTH = 4, 6
PAGE_SIZE = 20


@bp.get("/admin")
@admin_required
def dashboard():
    latest = Analysis.query.order_by(Analysis.created_at.desc()).limit(5)
    return render_template(
        "admin/dashboard.html",
        total_officers=Officer.query.filter_by(role="officer").count(),
        total_analyses=Analysis.query.count(),
        total_comments=db.session.query(db.func.sum(Analysis.total_comments)).scalar() or 0,
        recent_analyses=[a.overview() for a in latest],
    )


@bp.get("/admin/analyses")
@admin_required
def analyses():
    selected = request.args.get("officer", "all")
    query = Analysis.query
    if selected != "all":
        query = query.join(Officer).filter(Officer.officer_id == selected)
    page = query.order_by(Analysis.created_at.desc()).paginate(per_page=PAGE_SIZE, error_out=False)
    return render_template(
        "admin/analyses.html",
        analyses=[a.overview() for a in page.items],
        total=page.total,
        page=page.page,
        per_page=PAGE_SIZE,
        total_pages=max(page.pages, 1),
        filter_officer=selected,
        officers_list=Officer.query.filter_by(role="officer").all(),
    )


@bp.get("/admin/officers")
@admin_required
def officers():
    rows = Officer.query.filter_by(role="officer").order_by(Officer.created_at.desc())
    return render_template("admin/officers.html", officers=[
        {
            "id": o.id,
            "officer_id": o.officer_id,
            "is_active": o.is_active,
            "created_at": o.created_at.strftime("%d %b %Y"),
            "analysis_count": len(o.analyses),
        }
        for o in rows
    ])


@bp.route("/admin/officers/add", methods=["GET", "POST"])
@admin_required
def add_officer():
    error = success = None
    if request.method == "POST":
        officer = Officer(role="officer")
        error = _save(officer, password_required=True)
        success = None if error else f'Officer "{officer.officer_id}" created successfully.'
    return render_template("admin/add_officer.html", error=error, success=success)


@bp.route("/admin/officers/edit/<int:officer_db_id>", methods=["GET", "POST"])
@admin_required
def edit_officer(officer_db_id):
    officer = _get_officer(officer_db_id)
    error = success = None
    if request.method == "POST":
        error = _save(officer, password_required=False)
        success = None if error else f'Officer "{officer.officer_id}" updated successfully.'
    return render_template("admin/edit_officer.html", officer=officer, error=error, success=success)


@bp.post("/admin/officers/toggle/<int:officer_db_id>")
@admin_required
def toggle_officer(officer_db_id):
    officer = _get_officer(officer_db_id)
    officer.is_active = not officer.is_active
    db.session.commit()
    status = "activated" if officer.is_active else "deactivated"
    return jsonify({"success": True, "is_active": officer.is_active, "status": status})


@bp.post("/admin/officers/delete/<int:officer_db_id>")
@admin_required
def delete_officer(officer_db_id):
    officer = _get_officer(officer_db_id)
    message = f'Officer "{officer.officer_id}" and all associated analyses deleted.'
    db.session.delete(officer)
    db.session.commit()
    return jsonify({"success": True, "message": message})


@bp.get("/model-status")
@admin_required
def model_status():
    weights = current_app.config["MODEL_DIR"] / "model_weights.pt"
    found = weights.exists()
    try:
        architecture = f"IndoBERT ({get_predictor().name})"
    except ModelUnavailable:
        architecture = None
    return render_template(
        "model_status.html",
        model_loaded=architecture is not None,
        base_architecture=architecture or "Not loaded",
        model_path=f"{weights.parent.name}/{weights.name}",
        file_exists=found,
        file_size_mb=round(weights.stat().st_size / 1024**2, 1) if found else None,
        gemini_configured=bool(current_app.config["GEMINI_API_KEY"]),
        gemini_model_name=current_app.config["GEMINI_MODEL"],
        aspects=ASPECTS,
    )


def _get_officer(officer_db_id):
    officer = db.get_or_404(Officer, officer_db_id)
    if officer.is_admin:
        abort(403)
    return officer


def _save(officer, password_required):
    """Validate the submitted form and store it. Returns an error message or None."""
    officer_id = request.form.get("officer_id", "").strip()
    password = request.form.get("password", "").strip()
    if not officer_id or (password_required and not password):
        return "Officer ID and password are required." if password_required else "Officer ID is required."
    if len(officer_id) < MIN_ID_LENGTH:
        return f"Officer ID must be at least {MIN_ID_LENGTH} characters."
    if password and len(password) < MIN_PASSWORD_LENGTH:
        return f"Password must be at least {MIN_PASSWORD_LENGTH} characters."
    if password != request.form.get("confirm_password", "").strip():
        return "Passwords do not match."
    existing = Officer.query.filter_by(officer_id=officer_id).first()
    if existing and existing is not officer:
        return f'Officer ID "{officer_id}" already exists.'

    officer.officer_id = officer_id
    if password:
        officer.set_password(password)
    if officer.id:
        officer.is_active = request.form.get("is_active") == "on"
    db.session.add(officer)
    db.session.commit()
    return None
