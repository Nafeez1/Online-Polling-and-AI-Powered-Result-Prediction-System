from flask import Blueprint, request
from flask_login import login_required, current_user
from app.utils import success, error, log_action
from app.models.prediction import AIInsight
from app.models.poll import Poll

genai_bp = Blueprint("genai", __name__, url_prefix="/api/ai")


@genai_bp.post("/insights/<int:poll_id>")
@login_required
def generate_insights(poll_id):
    poll = Poll.query.get_or_404(poll_id)
    from app.services.genai_service import GenAIService
    from app.services.analytics_service import AnalyticsService

    context = AnalyticsService.build_poll_context(poll_id)
    if not context:
        return error("Not enough data to generate insights", 400)

    result = GenAIService.generate_insights(poll_id, context)
    log_action("ai.insights", f"AI insights generated for poll {poll_id}", user_id=current_user.id)
    return success(result)


@genai_bp.post("/chat")
@login_required
def chat():
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()
    poll_id = data.get("poll_id")

    if not message:
        return error("Message is required")

    from app.services.genai_service import GenAIService
    from app.services.analytics_service import AnalyticsService

    context = AnalyticsService.build_poll_context(poll_id) if poll_id else {}
    reply = GenAIService.chat(message, context)
    return success({"reply": reply})


@genai_bp.get("/insights/<int:poll_id>")
@login_required
def get_insights(poll_id):
    insight = (
        AIInsight.query
        .filter_by(poll_id=poll_id)
        .order_by(AIInsight.created_at.desc())
        .first()
    )
    if not insight:
        return error("No insights generated for this poll yet.", 404)
    return success(insight.to_dict())
