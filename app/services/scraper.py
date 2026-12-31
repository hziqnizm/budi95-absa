"""TikTok comments through the Apify scraper, returned as an Excel file."""

import io

from apify_client import ApifyClient
from flask import current_app
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

ACTOR_ID = "BDec00yAmCm1QbMEI"
MIN_COMMENTS, MAX_COMMENTS = 10, 1000


class ScrapingError(RuntimeError):
    """The comments could not be collected. The message is shown to the officer."""

    def __init__(self, message, status):
        super().__init__(message)
        self.status = status


def scrape_comments(video_url, count):
    token = current_app.config["APIFY_API_TOKEN"]
    if not token:
        raise ScrapingError("TikTok scraping is switched off. Set APIFY_API_TOKEN in the .env file.", 503)
    try:
        client = ApifyClient(token=token)
        run = client.actor(ACTOR_ID).call(run_input={
            "commentsPerPost": min(max(count, MIN_COMMENTS), MAX_COMMENTS),
            "excludePinnedPosts": False,
            "maxRepliesPerComment": 0,
            "postURLs": [video_url],
            "resultsPerPage": 100,
        })
        items = list(client.dataset(run.default_dataset_id).iterate_items())
    except Exception as error:
        current_app.logger.exception("Apify request failed")
        raise ScrapingError("Scraping failed. Please try again later.", 502) from error

    # Only these three fields are kept: names and user IDs of the commenters are dropped here.
    rows = [
        (text, item.get("submittedVideoUrl") or "", item.get("createTimeISO") or "")
        for item in items
        if (text := str(item.get("text") or "").strip())
    ]
    if not rows:
        raise ScrapingError("No comments found for this video.", 400)
    return to_excel(rows)


def to_excel(rows):
    book = Workbook()
    sheet = book.active
    sheet.title = "TikTok Comments"
    sheet.append(("comment", "video_url", "date"))
    for cell in sheet[1]:
        cell.font = Font(bold=True)
    for column, width in (("A", 60), ("B", 50), ("C", 25)):
        sheet.column_dimensions[column].width = width
    for row in rows:
        sheet.append(row)
        for cell in sheet[sheet.max_row]:
            cell.data_type = "s"  # a comment that starts with "=" is text, not a formula
        sheet.cell(sheet.max_row, 1).alignment = Alignment(wrap_text=True)
    file = io.BytesIO()
    book.save(file)
    file.seek(0)
    return file
