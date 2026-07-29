from flask import Blueprint, request
from flask_login import login_required, current_user
from app.models.prediction import Prediction
from app.utils import success, error
from app.routes.admin import admin_required

prediction_bp = Blueprint("prediction", __name__, url_prefix="/api/prediction")


@prediction_bp.post("/<int:poll_id>")
@admin_required
def run_prediction(poll_id):
    from app.services.prediction_service import PredictionService
    from app.utils import log_action
    model_name = request.get_json(silent=True, force=True).get("model_name", "random_forest") if request.data else "random_forest"
    result = PredictionService.predict(poll_id, model_name)
    if "error" in result:
        return error(result["error"], 400)
    log_action("prediction.run", f"Prediction generated for poll {poll_id} using {model_name}", user_id=current_user.id)
    return success(result)


@prediction_bp.get("/<int:poll_id>")
@login_required
def get_prediction(poll_id):
    latest = (
        Prediction.query
        .filter_by(poll_id=poll_id)
        .order_by(Prediction.created_at.desc())
        .first()
    )
    if not latest:
        return error("No prediction available for this poll. Ask an admin to run a prediction.", 404)
    return success(latest.to_dict())
