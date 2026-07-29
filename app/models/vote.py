from app.extensions import db
from datetime import datetime
from sqlalchemy import UniqueConstraint


class Vote(db.Model):
    __tablename__ = "votes"

    id = db.Column(db.Integer, primary_key=True)
    poll_id = db.Column(db.Integer, db.ForeignKey("polls.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    option_id = db.Column(db.Integer, db.ForeignKey("poll_options.id"), nullable=False)
    voted_at = db.Column(db.DateTime, default=datetime.utcnow)

    # This constraint is the primary safeguard against duplicate voting.
    # Even if application logic fails, the database will reject a second vote.
    __table_args__ = (
        UniqueConstraint("user_id", "poll_id", name="uq_user_poll_vote"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "poll_id": self.poll_id,
            "user_id": self.user_id,
            "option_id": self.option_id,
            "voted_at": self.voted_at.isoformat() if self.voted_at else None,
        }

    def __repr__(self):
        return f"<Vote user={self.user_id} poll={self.poll_id} option={self.option_id}>"
