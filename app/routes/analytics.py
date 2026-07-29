from flask import Blueprint, request
from app.models.poll import Poll
from app.models.vote import Vote
from app.models.user import User
from app.models.prediction import ModelEvaluation
from app.extensions import db
from app.utils import success
from app.routes.admin import admin_required
from sqlalchemy import func

analytics_bp = Blueprint("analytics", __name__, url_prefix="/api/analytics")


@analytics_bp.get("/dashboard")
@admin_required
def dashboard():
    total_polls = Poll.query.count()
    active_polls = Poll.query.filter_by(status="active").count()
    closed_polls = Poll.query.filter_by(status="closed").count()
    total_votes = Vote.query.count()
    total_users = User.query.filter_by(role="user").count()

    # Votes per day (last 14 days)
    votes_over_time = (
        db.session.query(
            func.date(Vote.voted_at).label("date"),
            func.count(Vote.id).label("count"),
        )
        .group_by(func.date(Vote.voted_at))
        .order_by(func.date(Vote.voted_at))
        .limit(14)
        .all()
    )

    # Most popular poll
    popular = (
        db.session.query(Poll, func.count(Vote.id).label("vote_count"))
        .outerjoin(Vote, Vote.poll_id == Poll.id)
        .group_by(Poll.id)
        .order_by(func.count(Vote.id).desc())
        .first()
    )

    # Best model evaluation
    best_model = (
        ModelEvaluation.query
        .order_by(ModelEvaluation.accuracy.desc())
        .first()
    )

    return success({
        "total_polls": total_polls,
        "active_polls": active_polls,
        "closed_polls": closed_polls,
        "total_votes": total_votes,
        "total_users": total_users,
        "votes_over_time": [{"date": str(r.date), "count": r.count} for r in votes_over_time],
        "most_popular_poll": {
            "id": popular[0].id,
            "title": popular[0].title,
            "votes": popular[1],
        } if popular and popular[0] else None,
        "best_model": best_model.to_dict() if best_model else None,
    })


@analytics_bp.get("/polls/<int:poll_id>")
@admin_required
def poll_analytics(poll_id):
    poll = Poll.query.get_or_404(poll_id)

    # Votes per option
    from app.services.voting_service import VotingService
    results = VotingService.get_results(poll_id)

    # Votes over time for this poll
    votes_over_time = (
        db.session.query(
            func.date(Vote.voted_at).label("date"),
            func.count(Vote.id).label("count"),
        )
        .filter(Vote.poll_id == poll_id)
        .group_by(func.date(Vote.voted_at))
        .order_by(func.date(Vote.voted_at))
        .all()
    )

    # Demographic breakdown (aggregated, no individual data exposed)
    age_dist = (
        db.session.query(User.age_group, func.count(Vote.id).label("count"))
        .join(Vote, Vote.user_id == User.id)
        .filter(Vote.poll_id == poll_id)
        .group_by(User.age_group)
        .all()
    )
    gender_dist = (
        db.session.query(User.gender, func.count(Vote.id).label("count"))
        .join(Vote, Vote.user_id == User.id)
        .filter(Vote.poll_id == poll_id)
        .group_by(User.gender)
        .all()
    )

    return success({
        "poll": poll.to_dict(include_options=False),
        "results": results,
        "votes_over_time": [{"date": str(r.date), "count": r.count} for r in votes_over_time],
        "demographics": {
            "age_group": [{"group": r.age_group or "Unknown", "count": r.count} for r in age_dist],
            "gender": [{"group": r.gender or "Unknown", "count": r.count} for r in gender_dist],
        },
    })
