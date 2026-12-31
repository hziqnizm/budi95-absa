from functools import wraps

from flask import abort
from flask_login import current_user, login_required

from app.models import Analysis, db


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapper(*args, **kwargs):
        if not current_user.is_admin:
            abort(403)
        return view(*args, **kwargs)
    return wrapper


def get_analysis(analysis_id):
    """An analysis the current user may open: their own, or any for the admin."""
    analysis = db.get_or_404(Analysis, analysis_id)
    if analysis.officer_id != current_user.id and not current_user.is_admin:
        abort(403)
    return analysis
