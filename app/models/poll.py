from app.extensions import db
from datetime import datetime


class Poll(db.Model):
    __tablename__ = "polls"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=True)
    question = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(100), nullable=True, default="General")

    # Date range during which the poll is active
    start_date = db.Column(db.DateTime, nullable=True)
    end_date = db.Column(db.DateTime, nullable=True)

    # Status: draft | active | closed
    status = db.Column(db.String(20), nullable=False, default="draft")

    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    options = db.relationship(
        "PollOption",
        backref="poll",
        lazy="joined",
        cascade="all, delete-orphan",
        order_by="PollOption.id",
    )
    votes = db.relationship("Vote", backref="poll", lazy="dynamic", cascade="all, delete-orphan")
    predictions = db.relationship("Prediction", backref="poll", lazy="dynamic", cascade="all, delete-orphan")
    ai_insights = db.relationship("AIInsight", backref="poll", lazy="dynamic", cascade="all, delete-orphan")
    creator = db.relationship("User", foreign_keys=[created_by])

    @property
    def total_votes(self) -> int:
        return self.votes.count()

    @property
    def is_open(self) -> bool:
        now = datetime.utcnow()
        if self.status != "active":
            return False
        if self.start_date and now < self.start_date:
            return False
        if self.end_date and now > self.end_date:
            return False
        return True

    def to_dict(self, include_options=True):
        data = {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "question": self.question,
            "category": self.category,
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "end_date": self.end_date.isoformat() if self.end_date else None,
            "status": self.status,
            "created_by": self.created_by,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "total_votes": self.total_votes,
            "is_open": self.is_open,
        }
        if include_options:
            data["options"] = [opt.to_dict() for opt in self.options]
        return data

    def __repr__(self):
        return f"<Poll {self.id}: {self.title} [{self.status}]>"


class PollOption(db.Model):
    __tablename__ = "poll_options"

    id = db.Column(db.Integer, primary_key=True)
    poll_id = db.Column(db.Integer, db.ForeignKey("polls.id"), nullable=False)
    option_text = db.Column(db.String(500), nullable=False)

    votes = db.relationship("Vote", backref="option", lazy="dynamic")

    def vote_count(self) -> int:
        return self.votes.count()

    def to_dict(self):
        return {
            "id": self.id,
            "poll_id": self.poll_id,
            "option_text": self.option_text,
        }

    def __repr__(self):
        return f"<PollOption {self.id}: {self.option_text}>"
