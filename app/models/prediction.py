from app.extensions import db
from datetime import datetime


class Prediction(db.Model):
    __tablename__ = "predictions"

    id = db.Column(db.Integer, primary_key=True)
    poll_id = db.Column(db.Integer, db.ForeignKey("polls.id"), nullable=False)
    model_name = db.Column(db.String(100), nullable=False)   # logistic_regression | random_forest
    predicted_option = db.Column(db.String(255), nullable=True)
    prediction_probability = db.Column(db.Float, nullable=True)
    # JSON string: {option_id: probability, ...}
    probabilities_json = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        import json
        probs = {}
        if self.probabilities_json:
            try:
                probs = json.loads(self.probabilities_json)
            except Exception:
                pass
        return {
            "id": self.id,
            "poll_id": self.poll_id,
            "model_name": self.model_name,
            "predicted_option": self.predicted_option,
            "prediction_probability": self.prediction_probability,
            "probabilities": probs,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self):
        return f"<Prediction poll={self.poll_id} model={self.model_name}>"


class ModelEvaluation(db.Model):
    __tablename__ = "model_evaluations"

    id = db.Column(db.Integer, primary_key=True)
    model_name = db.Column(db.String(100), nullable=False)
    accuracy = db.Column(db.Float, nullable=True)
    precision = db.Column(db.Float, nullable=True)
    recall = db.Column(db.Float, nullable=True)
    f1_score = db.Column(db.Float, nullable=True)
    roc_auc = db.Column(db.Float, nullable=True)
    training_time_seconds = db.Column(db.Float, nullable=True)
    dataset_size = db.Column(db.Integer, nullable=True)
    # Feature importances as JSON string
    feature_importances_json = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        import json
        fi = {}
        if self.feature_importances_json:
            try:
                fi = json.loads(self.feature_importances_json)
            except Exception:
                pass
        return {
            "id": self.id,
            "model_name": self.model_name,
            "accuracy": round(self.accuracy, 4) if self.accuracy else None,
            "precision": round(self.precision, 4) if self.precision else None,
            "recall": round(self.recall, 4) if self.recall else None,
            "f1_score": round(self.f1_score, 4) if self.f1_score else None,
            "roc_auc": round(self.roc_auc, 4) if self.roc_auc else None,
            "training_time_seconds": self.training_time_seconds,
            "dataset_size": self.dataset_size,
            "feature_importances": fi,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self):
        return f"<ModelEvaluation {self.model_name} acc={self.accuracy}>"


class AIInsight(db.Model):
    __tablename__ = "ai_insights"

    id = db.Column(db.Integer, primary_key=True)
    poll_id = db.Column(db.Integer, db.ForeignKey("polls.id"), nullable=False)
    summary = db.Column(db.Text, nullable=True)
    trends = db.Column(db.Text, nullable=True)
    recommendations = db.Column(db.Text, nullable=True)
    is_mock = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "poll_id": self.poll_id,
            "summary": self.summary,
            "trends": self.trends,
            "recommendations": self.recommendations,
            "is_mock": self.is_mock,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self):
        return f"<AIInsight poll={self.poll_id}>"
