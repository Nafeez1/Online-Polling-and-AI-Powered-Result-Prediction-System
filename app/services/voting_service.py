from app.extensions import db
from app.models.poll import Poll, PollOption
from app.models.vote import Vote
from sqlalchemy import func


class VotingService:

    @staticmethod
    def get_results(poll_id: int) -> list:
        """Return vote count and percentage for each option in a poll."""
        rows = (
            db.session.query(
                PollOption.id,
                PollOption.option_text,
                func.count(Vote.id).label("vote_count"),
            )
            .outerjoin(Vote, Vote.option_id == PollOption.id)
            .filter(PollOption.poll_id == poll_id)
            .group_by(PollOption.id, PollOption.option_text)
            .order_by(PollOption.id)
            .all()
        )
        total = sum(r.vote_count for r in rows)
        results = []
        for r in rows:
            pct = round((r.vote_count / total * 100), 2) if total > 0 else 0.0
            results.append({
                "option_id": r.id,
                "option_text": r.option_text,
                "vote_count": r.vote_count,
                "percentage": pct,
            })
        return results
