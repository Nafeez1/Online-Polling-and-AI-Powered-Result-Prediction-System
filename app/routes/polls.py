from flask import Blueprint, request
from flask_login import login_required, current_user
from app.extensions import db
from app.models.poll import Poll, PollOption
from app.utils import success, error, log_action
from datetime import datetime

polls_bp = Blueprint("polls", __name__, url_prefix="/api/polls")


def _parse_datetime(value):
    """Parse ISO datetime string or return None."""
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except (ValueError, TypeError):
        return None


@polls_bp.get("")
def list_polls():
    status_filter = request.args.get("status")
    search = request.args.get("search", "").strip()
    category = request.args.get("category")
    page = int(request.args.get("page", 1))
    per_page = int(request.args.get("per_page", 12))

    query = Poll.query
    if status_filter:
        query = query.filter(Poll.status == status_filter)
    if category:
        query = query.filter(Poll.category == category)
    if search:
        query = query.filter(Poll.title.ilike(f"%{search}%"))

    total = query.count()
    polls = query.order_by(Poll.created_at.desc()).paginate(page=page, per_page=per_page, error_out=False)

    return success({
        "polls": [p.to_dict() for p in polls.items],
        "total": total,
        "page": page,
        "per_page": per_page,
        "pages": polls.pages,
    })


@polls_bp.get("/<int:poll_id>")
def get_poll(poll_id):
    poll = Poll.query.get_or_404(poll_id)
    data = poll.to_dict()

    # If user is logged in, indicate whether they've already voted
    if current_user.is_authenticated:
        from app.models.vote import Vote
        data["user_has_voted"] = Vote.query.filter_by(
            user_id=current_user.id, poll_id=poll_id
        ).first() is not None
    return success(data)


@polls_bp.get("/<int:poll_id>/results")
def get_results(poll_id):
    from app.services.voting_service import VotingService
    poll = Poll.query.get_or_404(poll_id)
    results = VotingService.get_results(poll_id)
    return success({"poll": poll.to_dict(include_options=False), "results": results})
