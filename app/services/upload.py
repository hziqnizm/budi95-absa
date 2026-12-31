"""File upload handler: turns a CSV or Excel file into a list of comments."""

import pandas as pd

COMMENT_COLUMNS = ("comment", "comments", "text", "komen", "teks")
VIDEO_COLUMNS = ("video_url", "video url", "videourl", "url", "link")
DATE_COLUMNS = ("date", "created_at", "timestamp", "tarikh", "createtimeiso")
MIN_LENGTH = 3


class UploadError(ValueError):
    """The file cannot be used. The message is shown to the officer."""


def read_comments(file):
    if file is None:
        raise UploadError("No file uploaded")
    name = (file.filename or "").lower()
    if not name:
        raise UploadError("No file selected")
    if not name.endswith((".csv", ".xlsx", ".xls")):
        raise UploadError("Only CSV or Excel files are accepted")

    try:
        table = pd.read_csv(file) if name.endswith(".csv") else pd.read_excel(file)
    except Exception as error:
        raise UploadError(f"Could not read file: {error}") from error

    columns = {str(column).lower().strip(): column for column in table.columns}
    comment_column = _first(columns, COMMENT_COLUMNS)
    if comment_column is None:
        raise UploadError(f'Column "comment" not found. Available columns: {list(table.columns)}')
    video_column = _first(columns, VIDEO_COLUMNS)
    date_column = _first(columns, DATE_COLUMNS)

    comments = []
    for _, row in table.iterrows():
        text = _cell(row, comment_column)
        if text and len(text) >= MIN_LENGTH:
            comments.append({
                "text": text,
                "video_url": _web_link(_cell(row, video_column)),
                "date": _cell(row, date_column),
            })
    if not comments:
        raise UploadError("No valid comments found in file")
    return comments


def _first(columns, names):
    return next((columns[name] for name in names if name in columns), None)


def _web_link(value):
    """Links are shown on the results page, so anything that is not a web address is dropped."""
    return value if value and value.startswith(("https://", "http://")) else None


def _cell(row, column):
    if column is None or pd.isna(row[column]):
        return None
    return str(row[column]).strip() or None
