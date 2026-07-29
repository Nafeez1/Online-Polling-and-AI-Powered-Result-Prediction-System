from flask import Blueprint, render_template, redirect, url_for
from flask_login import current_user, login_required

pages_bp = Blueprint("pages", __name__)


@pages_bp.get("/")
def index():
    return render_template("index.html")


@pages_bp.get("/login")
def login_page():
    if current_user.is_authenticated:
        return redirect(url_for("pages.dashboard"))
    return render_template("login.html")


@pages_bp.get("/register")
def register_page():
    if current_user.is_authenticated:
        return redirect(url_for("pages.dashboard"))
    return render_template("register.html")


@pages_bp.get("/dashboard")
@login_required
def dashboard():
    if current_user.is_admin:
        return render_template("admin/dashboard.html")
    return render_template("user/dashboard.html")


@pages_bp.get("/polls")
def polls_page():
    return render_template("polls/list.html")


@pages_bp.get("/polls/<int:poll_id>")
def poll_detail(poll_id):
    return render_template("polls/detail.html", poll_id=poll_id)


@pages_bp.get("/polls/<int:poll_id>/results")
def results_page(poll_id):
    return render_template("polls/results.html", poll_id=poll_id)


@pages_bp.get("/admin/polls")
@login_required
def admin_polls():
    if not current_user.is_admin:
        return redirect(url_for("pages.dashboard"))
    return render_template("admin/polls.html")


@pages_bp.get("/admin/analytics")
@login_required
def admin_analytics():
    if not current_user.is_admin:
        return redirect(url_for("pages.dashboard"))
    return render_template("admin/analytics.html")


@pages_bp.get("/admin/ml")
@login_required
def admin_ml():
    if not current_user.is_admin:
        return redirect(url_for("pages.dashboard"))
    return render_template("admin/ml.html")


@pages_bp.get("/admin/audit-logs")
@login_required
def admin_audit_logs():
    if not current_user.is_admin:
        return redirect(url_for("pages.dashboard"))
    return render_template("admin/audit_logs.html")


@pages_bp.get("/chatbot")
@login_required
def chatbot_page():
    return render_template("chatbot.html")


@pages_bp.get("/profile")
@login_required
def profile_page():
    return render_template("user/profile.html")
