from datetime import datetime

from flask import Blueprint, jsonify, request, send_file
from flask_login import login_required

from app.services.scraper import ScrapingError, scrape_comments

bp = Blueprint("scraping", __name__)


@bp.post("/scraping/run")
@login_required
def run():
    video_url = request.form.get("video_url", "").strip()
    count = request.form.get("comments_count", "100").strip()
    error = None
    if not count.isdigit():
        error = "Please enter a valid number for comments to scrape."
    elif not video_url:
        error = "Please enter a TikTok video URL."
    elif not video_url.startswith("http"):
        error = "Invalid URL. Must start with http or https."
    elif "tiktok.com" not in video_url.lower():
        error = "Please enter a valid TikTok video URL."
    if error:
        return jsonify({"error": error}), 400
    try:
        file = scrape_comments(video_url, int(count))
    except ScrapingError as error:
        return jsonify({"error": str(error)}), error.status
    name = f"tiktok_comments_{datetime.now():%Y%m%d_%H%M%S}.xlsx"
    return send_file(file, as_attachment=True, download_name=name)
