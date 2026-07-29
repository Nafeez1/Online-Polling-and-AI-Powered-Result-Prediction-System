from flask import Blueprint, request
from flask_login import login_required, current_user
from app.models.prediction import ModelEvaluation
from app.utils import success, error, log_action
from app.routes.admin import admin_required

ml_bp = Blueprint("ml", __name__, url_prefix="/api/ml")


@ml_bp.post("/train")
@admin_required
def train_models():
    from ml.train import run_training
    try:
        results = run_training()
        log_action("ml.train", "ML models trained", user_id=current_user.id)
        return success(results, "Training complete")
    except FileNotFoundError:
        return error("Dataset not found. Run 'python scripts/generate_dataset.py' first.", 400)
    except Exception as e:
        return error(f"Training failed: {str(e)}", 500)


@ml_bp.get("/evaluation")
@login_required
def get_evaluation():
    evals = ModelEvaluation.query.order_by(ModelEvaluation.created_at.desc()).all()
    if not evals:
        return error("No model evaluations found. Train models first.", 404)
    return success([e.to_dict() for e in evals])


@ml_bp.get("/comparison")
@login_required
def compare_models():
    # Get latest evaluation for each model
    from sqlalchemy import func
    from app.extensions import db

    evals = (
        ModelEvaluation.query
        .order_by(ModelEvaluation.model_name, ModelEvaluation.created_at.desc())
        .all()
    )

    # Deduplicate: keep latest per model
    seen = {}
    for e in evals:
        if e.model_name not in seen:
            seen[e.model_name] = e

    comparison = list(seen.values())
    if not comparison:
        return error("No model data available. Please train models first.", 404)

    best = max(comparison, key=lambda e: e.accuracy or 0)
    return success({
        "models": [e.to_dict() for e in comparison],
        "best_model": best.model_name,
        "note": "Values are calculated from the actual training run.",
    })
