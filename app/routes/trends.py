from datetime import datetime
from math import ceil

from flask import Blueprint, abort, jsonify, redirect, render_template, request, send_file, url_for
from flask_login import current_user, login_required

from app.models import Analysis
from app.services.gemini import GeminiUnavailable
from app.services.narrative import trend_report
from app.services.reports.trend_pdf import trend_pdf
from app.services.summary import percentage
from app.services.trends import comments_by_month, monthly_statistics, parse_month
from app.taxonomy import ASPECT_COLORS, ASPECTS, SENTIMENTS

bp = Blueprint("trends", __name__, url_prefix="/combined")

PAGE_SIZE = 25


@bp.before_request
@login_required
def officers_only():
    """Trends combine the analyses of one officer, so the admin has none."""
    if current_user.is_admin and request.method == "GET":
        return redirect(url_for("admin.dashboard"))
    if current_user.is_admin:
        abort(403)


@bp.get("")
def combined():
    total = Analysis.query.filter_by(officer_id=current_user.id).count()
    return render_template(
        "combined.html",
        insufficient_data=total < 2,
        total_analyses=total,
        monthly_data=monthly_statistics(current_user.id),
        aspects=ASPECTS,
        aspect_colors=ASPECT_COLORS,
    )


@bp.get("/month/<month_key>")
def month(month_key):
    """The 100 most certain predictions of a month as JSON."""
    date = parse_month(month_key)
    if date is None:
        return jsonify({"error": "Invalid month key"}), 400
    comments = _sorted_comments(month_key)
    return jsonify({
        "month_label": date.strftime("%B %Y"),
        "total": len(comments),
        "comments": [_with_long_names(c) for c in comments[:100]],
    })


@bp.get("/month-detail/<month_key>")
def month_detail(month_key):
    date = parse_month(month_key)
    if date is None:
        return redirect(url_for("trends.combined"))
    aspect = request.args.get("aspect", "all")
    sentiment = request.args.get("sentiment", "all")
    everything = _sorted_comments(month_key)
    selected = [
        c for c in everything
        if aspect in ("all", c.predicted_aspect) and sentiment in ("all", c.predicted_sentiment)
    ]
    pages = max(1, ceil(len(selected) / PAGE_SIZE))
    page = min(max(request.args.get("page", 1, type=int), 1), pages)
    start = (page - 1) * PAGE_SIZE

    def share(name):
        return percentage(sum(c.predicted_sentiment == name for c in everything), len(everything))

    return render_template(
        "month_detail.html",
        month_key=month_key,
        month_label=date.strftime("%B %Y"),
        comments=[_with_long_names(c) for c in selected[start:start + PAGE_SIZE]],
        total=len(selected),
        total_all=len(everything),
        page=page,
        per_page=PAGE_SIZE,
        total_pages=pages,
        aspect_filter=aspect,
        sentiment_filter=sentiment,
        neg_pct=share("Negative"),
        neu_pct=share("Neutral"),
        pos_pct=share("Positive"),
        ASPECTS=ASPECTS,
        SENTIMENTS=SENTIMENTS,
        aspect_colors=ASPECT_COLORS,
    )


@bp.post("/generate-narrative")
def generate_narrative():
    months = monthly_statistics(current_user.id)
    if not months:
        return jsonify({"error": "No data to analyse."}), 400
    try:
        return jsonify({"success": True, "ai_analysis": trend_report(months)})
    except GeminiUnavailable as error:
        return jsonify({"success": False, "error": str(error)}), 503


@bp.post("/export-pdf")
def export_pdf():
    data = request.get_json(silent=True) or {}
    report = data.get("ai_analysis") or ""
    if not report.strip():
        return jsonify({"error": "AI analysis must be generated before exporting."}), 400
    file = trend_pdf(
        report,
        sentiment_chart=data.get("sentiment_chart"),
        aspect_chart=data.get("aspect_chart"),
        period=data.get("date_range") or "All periods",
        total_comments=data.get("total_comments") or 0,
        officer_id=current_user.officer_id,
    )
    name = f"BUDI95_Combined_Report_{datetime.now():%Y%m%d_%H%M}.pdf"
    return send_file(file, as_attachment=True, download_name=name)


def _sorted_comments(month_key):
    comments = comments_by_month(current_user.id).get(month_key, [])
    return sorted(comments, key=lambda c: c.sentiment_confidence, reverse=True)


def _with_long_names(comment):
    data = comment.as_dict()
    data["aspect_confidence"] = data.pop("aspect_conf")
    data["sentiment_confidence"] = data.pop("sentiment_conf")
    return data
