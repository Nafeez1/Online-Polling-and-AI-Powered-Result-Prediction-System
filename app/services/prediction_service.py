import os
import json
import joblib
import numpy as np
from app.extensions import db
from app.models.poll import Poll, PollOption
from app.models.prediction import Prediction
from app.services.voting_service import VotingService

MODELS_DIR = os.path.join(os.path.dirname(__file__), "../../models")


class PredictionService:

    _cache = {}  # In-memory model cache to avoid reloading every request

    @classmethod
    def _load_model(cls, model_name: str):
        if model_name in cls._cache:
            return cls._cache[model_name]

        path = os.path.join(MODELS_DIR, f"{model_name}.pkl")
        if not os.path.exists(path):
            return None

        model = joblib.load(path)
        cls._cache[model_name] = model
        return model

    @classmethod
    def predict(cls, poll_id: int, model_name: str = "random_forest") -> dict:
        poll = Poll.query.get(poll_id)
        if not poll:
            return {"error": "Poll not found"}

        model = cls._load_model(model_name)
        if model is None:
            return {"error": f"Model '{model_name}' not found. Please train models first via the admin panel."}

        results = VotingService.get_results(poll_id)
        total_votes = sum(r["vote_count"] for r in results)

        if total_votes == 0:
            return {"error": "No votes recorded for this poll yet. Prediction requires at least some votes."}

        # Build a simple feature vector from current vote distribution
        # The actual model uses the full dataset features; here we approximate
        # using current vote percentages as the feature vector for demonstration
        try:
            from ml.predict import predict_poll
            prediction_result = predict_poll(poll_id, model_name, results, total_votes)
        except Exception as e:
            return {"error": f"Prediction error: {str(e)}"}

        # Persist prediction
        pred = Prediction(
            poll_id=poll_id,
            model_name=model_name,
            predicted_option=prediction_result.get("predicted_winner"),
            prediction_probability=prediction_result.get("confidence"),
            probabilities_json=json.dumps(prediction_result.get("probabilities", {})),
        )
        db.session.add(pred)
        db.session.commit()

        return prediction_result
