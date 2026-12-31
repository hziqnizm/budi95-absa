"""CSV export of one analysis batch."""

import csv
import io

HEADER = [
    "Comment", "Video URL", "Date", "Predicted Aspect", "Predicted Sentiment",
    "Aspect Confidence", "Sentiment Confidence",
]


def analysis_csv(comments):
    text = io.StringIO()
    writer = csv.writer(text)
    writer.writerow(HEADER)
    for c in comments:
        writer.writerow([
            c.original_text, c.video_url or "", c.date or "", c.predicted_aspect,
            c.predicted_sentiment, f"{c.aspect_confidence:.4f}", f"{c.sentiment_confidence:.4f}",
        ])
    return io.BytesIO(text.getvalue().encode("utf-8-sig"))  # the BOM makes Excel read it as UTF-8
