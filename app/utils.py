from flask import request
from app.extensions import db
from app.models.audit_log import AuditLog


def log_action(action: str, description: str = None, user_id: int = None):
    """Write an entry to the audit log."""
    ip = request.remote_addr if request else None
    entry = AuditLog(
        action=action,
        description=description,
        user_id=user_id,
        ip_address=ip,
    )
    db.session.add(entry)
    db.session.commit()


def success(data=None, message="OK", status=200):
    """Standard success JSON response."""
    from flask import jsonify
    resp = {"success": True, "message": message}
    if data is not None:
        resp["data"] = data
    return jsonify(resp), status


def error(message="An error occurred", status=400, details=None):
    """Standard error JSON response."""
    from flask import jsonify
    resp = {"success": False, "error": message}
    if details:
        resp["details"] = details
    return jsonify(resp), status
