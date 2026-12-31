from datetime import datetime, timedelta

from flask import Blueprint, jsonify, redirect, render_template, request, send_file, url_for
from flask_login import current_user, login_required

from app.models import Analysis, Comment, db
from app.routes.access import get_analysis
from app.services.gemini import GeminiUnavailable
from app.services.inference import ModelUnavailable
from app.services.narrative import analysis_report
from app.services.pipeline import run_analysis
from app.services.reports.analysis_csv import analysis_csv
from app.services.reports.analysis_pdf import analysis_pdf
from app.services.upload import UploadError, read_comments
from app.taxonomy import ASPECT_COLORS, with_known_aspects

bp = Blueprint("analysis", __name__)

MAX_NAME_LENGTH = 100
MAX_PAGE_SIZE = 100


@bp.get("/dashboard")
@login_required
def dashboard():
    if current_user.is_admin:
        return redirect(url_for("admin.dashboard"))
    return render_template("index.html", history=[a.overview() for a in _own_analyses()])


@bp.post("/analyse")
@login_required
def analyse():
    name = request.form.get("analysis_name") or f"Analysis {datetime.now():%d%m%Y %H%M}"
    try:
        comments = read_comments(request.files.get("file"))
        analysis = run_analysis(name, comments, current_user)
    except UploadError as error:
        return jsonify({"error": str(error)}), 400
    except ModelUnavailable as error:
        return jsonify({"error": str(error)}), 503
    return jsonify({"success": True, "analysis_id": analysis.id})


@bp.get("/results/<int:analysis_id>")
@login_required
def results(analysis_id):
    analysis = get_analysis(analysis_id)
    return render_template(
        "results.html",
        analysis=analysis,
        summary=analysis.summary,
        aspects=with_known_aspects(analysis.summary.get("aspect_counts", {})),
        aspect_colors=ASPECT_COLORS,
        created_at=analysis.created_at.strftime("%d %b %Y, %H:%M"),
        ai_analysis=analysis.ai_analysis,
    )


@bp.get("/api/analysis/<int:analysis_id>/comments")
@login_required
def comments(analysis_id):
    analysis = get_analysis(analysis_id)
    query = Comment.query.filter_by(analysis_id=analysis.id)
    aspect = request.args.get("aspect", "all")
    sentiment = request.args.get("sentiment", "all")
    if aspect != "all":
        query = query.filter_by(predicted_aspect=aspect)
    if sentiment != "all":
        query = query.filter_by(predicted_sentiment=sentiment)
    page = query.order_by(Comment.id).paginate(
        per_page=request.args.get("per_page", 50, type=int), max_per_page=MAX_PAGE_SIZE, error_out=False
    )
    return jsonify({
        "total": page.total,
        "page": page.page,
        "per_page": page.per_page,
        "comments": [comment.as_dict() for comment in page.items],
    })


@bp.post("/regenerate-analysis/<int:analysis_id>")
@login_required
def regenerate(analysis_id):
    """Write a new AI report from the stored predictions. The model does not run again."""
    analysis = get_analysis(analysis_id)
    rows = [
        {
            "text": c.original_text,
            "aspect": c.predicted_aspect,
            "sentiment": c.predicted_sentiment,
            "sentiment_confidence": c.sentiment_confidence,
        }
        for c in analysis.comments
    ]
    try:
        analysis.ai_analysis = analysis_report(rows, analysis.program)
    except GeminiUnavailable as error:
        return jsonify({"success": False, "error": str(error)}), 503
    db.session.commit()
    return jsonify({"success": True, "ai_analysis": analysis.ai_analysis})


@bp.post("/analysis/<int:analysis_id>/rename")
@login_required
def rename(analysis_id):
    analysis = get_analysis(analysis_id)
    name = str((request.get_json(silent=True) or {}).get("name") or "").strip()
    if not name:
        return jsonify({"success": False, "error": "Analysis name cannot be empty."}), 400
    if len(name) > MAX_NAME_LENGTH:
        message = f"Analysis name cannot exceed {MAX_NAME_LENGTH} characters."
        return jsonify({"success": False, "error": message}), 400
    analysis.name = name
    db.session.commit()
    return jsonify({"success": True, "name": name})


@bp.delete("/delete/<int:analysis_id>")
@login_required
def delete(analysis_id):
    db.session.delete(get_analysis(analysis_id))
    db.session.commit()
    return jsonify({"success": True})


@bp.get("/export/csv/<int:analysis_id>")
@login_required
def export_csv(analysis_id):
    analysis = get_analysis(analysis_id)
    name = _file_name("ABSA", analysis, "csv")
    return send_file(analysis_csv(analysis.comments), as_attachment=True, download_name=name)


@bp.get("/export/pdf/<int:analysis_id>")
@login_required
def export_pdf(analysis_id):
    analysis = get_analysis(analysis_id)
    name = _file_name("ABSA_Report", analysis, "pdf")
    return send_file(analysis_pdf(analysis), as_attachment=True, download_name=name)


@bp.get("/profile")
@login_required
def profile():
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    starts = {
        "week": today - timedelta(days=today.weekday()),
        "month": today.replace(day=1),
        "year": today.replace(month=1, day=1),
    }
    period = request.args.get("filter")
    if period not in starts:
        period = "month"
    analyses = _own_analyses()
    recent = [a for a in analyses if a.created_at >= starts[period]]
    return render_template(
        "profile.html",
        filter_type=period,
        total_analyses=len(analyses),
        total_comments=sum(a.total_comments for a in analyses),
        filtered_count=len(recent),
        filtered_comments=sum(a.total_comments for a in recent),
        analyses=[a.overview() for a in recent],
    )


def _own_analyses():
    return Analysis.query.filter_by(officer_id=current_user.id).order_by(Analysis.created_at.desc()).all()


def _file_name(prefix, analysis, extension):
    return f"{prefix}_{analysis.name.replace(' ', '_')}_{analysis.created_at:%Y%m%d}.{extension}"
