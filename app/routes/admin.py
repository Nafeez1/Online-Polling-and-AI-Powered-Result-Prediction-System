from flask import Blueprint, request
from flask_login import login_required, current_user
from app.extensions import db
from app.models.poll import Poll, PollOption
from app.models.user import User
from app.models.audit_log import AuditLog
from app.utils import success, error, log_action
from datetime import datetime
from functools import wraps

admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")


def admin_required(f):
    @wraps(f)
    @login_required
    def decorated(*args, **kwargs):
        if not current_user.is_admin:
            return error("Admin access required", 403)
        return f(*args, **kwargs)
    return decorated


def _parse_dt(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except (ValueError, TypeError):
        return None


@admin_bp.post("/polls")
@admin_required
def create_poll():
    data = request.get_json(silent=True) or {}

    title = (data.get("title") or "").strip()
    question = (data.get("question") or "").strip()
    options_data = data.get("options", [])

    if not title:
        return error("Poll title is required")
    if not question:
        return error("Poll question is required")
    if len(options_data) < 2:
        return error("A poll must have at least 2 options")

    poll = Poll(
        title=title,
        description=data.get("description"),
        question=question,
        category=data.get("category", "General"),
        start_date=_parse_dt(data.get("start_date")),
        end_date=_parse_dt(data.get("end_date")),
        status=data.get("status", "draft"),
        created_by=current_user.id,
    )
    db.session.add(poll)
    db.session.flush()  # get poll.id before adding options

    for opt_text in options_data:
        text = (opt_text if isinstance(opt_text, str) else opt_text.get("option_text", "")).strip()
        if text:
            db.session.add(PollOption(poll_id=poll.id, option_text=text))

    db.session.commit()
    log_action("poll.create", f"Poll created: '{title}' (id={poll.id})", user_id=current_user.id)
    return success(poll.to_dict(), "Poll created", 201)


@admin_bp.put("/polls/<int:poll_id>")
@admin_required
def update_poll(poll_id):
    poll = Poll.query.get_or_404(poll_id)
    data = request.get_json(silent=True) or {}

    if "title" in data and data["title"].strip():
        poll.title = data["title"].strip()
    if "description" in data:
        poll.description = data["description"]
    if "question" in data and data["question"].strip():
        poll.question = data["question"].strip()
    if "category" in data:
        poll.category = data["category"]
    if "start_date" in data:
        poll.start_date = _parse_dt(data["start_date"])
    if "end_date" in data:
        poll.end_date = _parse_dt(data["end_date"])
    if "status" in data:
        allowed = {"draft", "active", "closed"}
        if data["status"] in allowed:
            poll.status = data["status"]

    db.session.commit()
    log_action("poll.update", f"Poll updated: '{poll.title}' (id={poll_id})", user_id=current_user.id)
    return success(poll.to_dict(), "Poll updated")


@admin_bp.delete("/polls/<int:poll_id>")
@admin_required
def delete_poll(poll_id):
    poll = Poll.query.get_or_404(poll_id)
    title = poll.title
    db.session.delete(poll)
    db.session.commit()
    log_action("poll.delete", f"Poll deleted: '{title}' (id={poll_id})", user_id=current_user.id)
    return success(message="Poll deleted")


@admin_bp.get("/users")
@admin_required
def list_users():
    page = int(request.args.get("page", 1))
    per_page = int(request.args.get("per_page", 20))
    users = User.query.order_by(User.created_at.desc()).paginate(page=page, per_page=per_page, error_out=False)
    return success({
        "users": [u.to_dict() for u in users.items],
        "total": users.total,
        "page": page,
    })


@admin_bp.get("/audit-logs")
@admin_required
def audit_logs():
    page = int(request.args.get("page", 1))
    per_page = int(request.args.get("per_page", 50))
    action_filter = request.args.get("action")

    query = AuditLog.query
    if action_filter:
        query = query.filter(AuditLog.action.ilike(f"%{action_filter}%"))

    logs = query.order_by(AuditLog.timestamp.desc()).paginate(page=page, per_page=per_page, error_out=False)
    return success({
        "logs": [log.to_dict() for log in logs.items],
        "total": logs.total,
        "page": page,
        "pages": logs.pages,
    })
