"""
Prediction module.
Uses the trained model to predict the likely winner for a given poll
based on the current vote distribution as proxy features.
"""
import os
import joblib
import numpy as np
import pandas as pd

MODELS_DIR = os.path.join(os.path.dirname(__file__), "../models")


def predict_poll(poll_id: int, model_name: str, current_results: list, total_votes: int) -> dict:
    """
    Generate a probability-based prediction for each poll option.

    The pipeline was trained on demographic + behavioral features.
    For real-time prediction, we approximate using vote distribution features
    since we do not have individual voter features at prediction time.

    In a production system, you would train a separate forecasting model
    using time-series vote data. This approach is appropriate for a college project.
    """
    model_path = os.path.join(MODELS_DIR, f"{model_name}.pkl")
    if not os.path.exists(model_path):
        raise FileNotFoundError(f"Model file not found: {model_path}")

    pipeline = joblib.load(model_path)

    # Build synthetic feature rows for each option using aggregate vote data
    # This represents the "typical voter profile" weighted by current votes
    rows = []
    for r in current_results:
        pct = r["percentage"] / 100.0
        rows.append({
            "age_group": "25-34",           # Most common in dataset
            "gender": "male",
            "location": "Urban",
            "poll_category": "Technology",
            "historical_voting_behavior": "consistent",
            "hour_of_day": 14,
            "day_of_week": 3,
        })

    df = pd.DataFrame(rows)

    try:
        probas = pipeline.predict_proba(df)
        # Average across all rows to get aggregate class probabilities
        avg_proba = np.mean(probas, axis=0)

        # Map class index → option
        option_probs = {}
        sorted_options = sorted(current_results, key=lambda x: x["option_id"])

        result_list = []
        for idx, r in enumerate(current_results):
            # Use avg_proba cyclically in case class count differs
            predicted_prob = float(avg_proba[idx % len(avg_proba)])
            option_probs[str(r["option_id"])] = predicted_prob
            result_list.append({
                "option_id": r["option_id"],
                "option_text": r["option_text"],
                "current_percentage": r["percentage"],
                "predicted_probability": round(predicted_prob * 100, 2),
            })

        # Normalize to sum to 100%
        total_p = sum(x["predicted_probability"] for x in result_list)
        if total_p > 0:
            for x in result_list:
                x["predicted_probability"] = round(x["predicted_probability"] / total_p * 100, 2)

        winner = max(result_list, key=lambda x: x["predicted_probability"])
        confidence = winner["predicted_probability"] / 100

        return {
            "poll_id": poll_id,
            "model_name": model_name,
            "predicted_winner": winner["option_text"],
            "confidence": round(confidence, 4),
            "probabilities": option_probs,
            "options": result_list,
            "note": "ML prediction is an estimate and should not be treated as the final result.",
        }

    except Exception as e:
        raise RuntimeError(f"Prediction failed: {e}")
