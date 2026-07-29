from flask import Blueprint, request, current_app
from flask_login import login_user, logout_user, login_required, current_user
from app.extensions import db
from app.models.user import User
from app.utils import log_action, success, error
import jwt
import datetime
import re

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def _generate_token(user: User) -> str:
    payload = {
        "sub": str(user.id),
        "role": user.role,
        "exp": datetime.datetime.utcnow() + datetime.timedelta(
            hours=current_app.config["JWT_EXPIRE_HOURS"]
        ),
    }
    return jwt.encode(payload, current_app.config["JWT_SECRET_KEY"], algorithm="HS256")


def _validate_email(email: str) -> bool:
    return bool(re.match(r"^[^\s@]+@[^\s@]+\.[^\s@]+$", email))


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}

    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    confirm = data.get("confirm_password") or ""
    age_group = data.get("age_group")
    gender = data.get("gender")
    location = data.get("location")

    # Validation
    if not name:
        return error("Name is required")
    if not email or not _validate_email(email):
        return error("A valid email address is required")
    if len(password) < 8:
        return error("Password must be at least 8 characters")
    if password != confirm:
        return error("Passwords do not match")

    if User.query.filter_by(email=email).first():
        return error("This email is already registered", 409)

    user = User(name=name, email=email, age_group=age_group, gender=gender, location=location)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    log_action("user.register", f"New user registered: {email}", user_id=user.id)
    login_user(user)

    token = _generate_token(user)
    return success({"token": token, "user": user.to_dict()}, "Registration successful", 201)


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}

    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return error("Email and password are required")

    user = User.query.filter_by(email=email).first()

    if not user or not user.check_password(password):
        return error("Invalid email or password", 401)

    if not user.is_active:
        return error("Your account has been deactivated. Contact support.", 403)

    login_user(user, remember=True)
    log_action("user.login", f"User logged in: {email}", user_id=user.id)

    token = _generate_token(user)
    return success({"token": token, "user": user.to_dict()}, "Login successful")


@auth_bp.post("/logout")
@login_required
def logout():
    log_action("user.logout", f"User logged out: {current_user.email}", user_id=current_user.id)
    logout_user()
    return success(message="Logged out successfully")


@auth_bp.get("/profile")
@login_required
def profile():
    polls_participated = current_user.votes.count()
    return success({
        "user": current_user.to_dict(),
        "polls_participated": polls_participated,
    })
