import json
from datetime import datetime

from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

db = SQLAlchemy()


class Officer(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    officer_id = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    is_active = db.Column(db.Boolean, default=True)
    role = db.Column(db.String(20), nullable=False, default="officer")

    analyses = db.relationship("Analysis", backref="officer", lazy=True, cascade="all, delete-orphan")

    @property
    def is_admin(self):
        return self.role == "admin"

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Analysis(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    program = db.Column(db.String(100), nullable=False, default="BUDI95")
    total_comments = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.now)
    status = db.Column(db.String(50), default="completed")
    officer_id = db.Column(db.Integer, db.ForeignKey("officer.id"), nullable=True)
    summary_json = db.Column(db.Text, default="{}")
    ai_analysis = db.Column(db.Text)

    comments = db.relationship("Comment", backref="analysis", lazy=True, cascade="all, delete-orphan")

    @property
    def summary(self):
        return json.loads(self.summary_json or "{}")

    def overview(self):
        """Fields shown wherever analyses are listed."""
        percentages = self.summary.get("sentiment_pct", {})
        return {
            "id": self.id,
            "name": self.name,
            "program": self.program,
            "officer_id": self.officer.officer_id if self.officer else "Unknown",
            "total_comments": self.total_comments,
            "created_at": self.created_at.strftime("%d %b %Y, %H:%M"),
            "negative_pct": percentages.get("Negative", 0),
            "neutral_pct": percentages.get("Neutral", 0),
            "positive_pct": percentages.get("Positive", 0),
            "most_negative_aspect": self.summary.get("most_negative_aspect", "-"),
        }


class Comment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    analysis_id = db.Column(db.Integer, db.ForeignKey("analysis.id"), nullable=False)
    original_text = db.Column(db.Text, nullable=False)
    video_url = db.Column(db.String(500))
    date = db.Column(db.String(100))
    predicted_aspect = db.Column(db.String(100))
    predicted_sentiment = db.Column(db.String(50))
    aspect_confidence = db.Column(db.Float, default=0.0)
    sentiment_confidence = db.Column(db.Float, default=0.0)

    def as_dict(self):
        return {
            "text": self.original_text,
            "video_url": self.video_url or None,
            "date": self.date or "-",
            "aspect": self.predicted_aspect,
            "sentiment": self.predicted_sentiment,
            "aspect_conf": round(self.aspect_confidence * 100, 1),
            "sentiment_conf": round(self.sentiment_confidence * 100, 1),
        }
