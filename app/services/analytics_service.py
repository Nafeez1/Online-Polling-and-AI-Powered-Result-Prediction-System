from app.extensions import db
from app.models.poll import Poll, PollOption
from app.models.vote import Vote
from app.models.user import User
from app.models.prediction import Prediction, ModelEvaluation
from app.services.voting_service import VotingService
from sqlalchemy import func


class AnalyticsService:

    @staticmethod
    def build_poll_context(poll_id: int) -> dict:
        """
        Build structured context for the GenAI module.
        The LLM receives only pre-calculated data — it never calculates anything itself.
        """
        poll = Poll.query.get(poll_id)
        if not poll:
            return {}

        results = VotingService.get_results(poll_id)
        total_votes = sum(r["vote_count"] for r in results)

        # Latest prediction
        pred = Prediction.query.filter_by(poll_id=poll_id).order_by(Prediction.created_at.desc()).first()
        prediction_data = pred.to_dict() if pred else None

        # Best model
        best_eval = ModelEvaluation.query.order_by(ModelEvaluation.accuracy.desc()).first()

        # Votes over time
        votes_timeline = (
            db.session.query(
                func.date(Vote.voted_at).label("date"),
                func.count(Vote.id).label("count"),
            )
            .filter(Vote.poll_id == poll_id)
            .group_by(func.date(Vote.voted_at))
            .order_by(func.date(Vote.voted_at))
            .all()
        )

        # Demographic distribution (aggregated)
        age_dist = (
            db.session.query(User.age_group, func.count(Vote.id).label("count"))
            .join(Vote, Vote.user_id == User.id)
            .filter(Vote.poll_id == poll_id)
            .group_by(User.age_group)
            .all()
        )

        return {
            "poll_title": poll.title,
            "poll_question": poll.question,
            "poll_status": poll.status,
            "total_votes": total_votes,
            "current_results": results,
            "prediction": prediction_data,
            "best_model_accuracy": round(best_eval.accuracy * 100, 2) if best_eval and best_eval.accuracy else None,
            "best_model_name": best_eval.model_name if best_eval else None,
            "votes_over_time": [{"date": str(r.date), "count": r.count} for r in votes_timeline],
            "age_distribution": [{"group": r.age_group or "Unknown", "count": r.count} for r in age_dist],
        }
