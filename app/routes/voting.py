from flask import Blueprint, request
from flask_login import login_required, current_user
from app.extensions import db
from app.models.vote import Vote
from app.models.poll import Poll
from app.utils import success, error, log_action
from sqlalchemy.exc import IntegrityError
from datetime import datetime

voting_bp = Blueprint("voting", __name__, url_prefix="/api")


@voting_bp.post("/polls/<int:poll_id>/vote")
@login_required
def cast_vote(poll_id):
    poll = Poll.query.get_or_404(poll_id)

    if not poll.is_open:
        return error("This poll is not currently accepting votes", 400)

    data = request.get_json(silent=True) or {}
    option_id = data.get("option_id")
    if not option_id:
        return error("Please select an option to vote", 400)

    # Verify option belongs to this poll
    valid_ids = {opt.id for opt in poll.options}
    if option_id not in valid_ids:
        return error("Invalid option for this poll", 400)

    # Application-level duplicate check
    if Vote.query.filter_by(user_id=current_user.id, poll_id=poll_id).first():
        return error("You have already voted in this poll", 409)

    try:
        vote = Vote(poll_id=poll_id, user_id=current_user.id, option_id=option_id)
        db.session.add(vote)
        db.session.commit()
    except IntegrityError:
        # Database-level UNIQUE constraint caught a race condition
        db.session.rollback()
        return error("You have already voted in this poll", 409)

    log_action("vote.cast", f"User {current_user.id} voted on poll {poll_id}", user_id=current_user.id)
    return success(vote.to_dict(), "Vote cast successfully", 201)


@voting_bp.get("/user/voting-history")
@login_required
def voting_history():
    votes = (
        Vote.query
        .filter_by(user_id=current_user.id)
        .order_by(Vote.voted_at.desc())
        .all()
    )
    history = []
    for v in votes:
        poll = Poll.query.get(v.poll_id)
        history.append({
            "vote_id": v.id,
            "poll_id": v.poll_id,
            "poll_title": poll.title if poll else "Unknown",
            "option_id": v.option_id,
            "voted_at": v.voted_at.isoformat() if v.voted_at else None,
        })
    return success(history)
