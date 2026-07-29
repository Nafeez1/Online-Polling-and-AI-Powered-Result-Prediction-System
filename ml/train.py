"""
Model training script.

Trains two models:
  1. Logistic Regression
  2. Random Forest Classifier

Each model is wrapped in a sklearn Pipeline with preprocessing.
Evaluation metrics are calculated on the held-out test set.
Models are saved to /models directory using joblib.

Do NOT hardcode accuracy values. All metrics come from actual training.
"""
import os
import time
import json
import joblib
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline
from ml.preprocessing import load_and_clean, build_preprocessor, prepare_data, CATEGORICAL_FEATURES, NUMERICAL_FEATURES
from ml.evaluate import evaluate_model

MODELS_DIR = os.path.join(os.path.dirname(__file__), "../models")


def _save_model(pipeline, name: str):
    os.makedirs(MODELS_DIR, exist_ok=True)
    path = os.path.join(MODELS_DIR, f"{name}.pkl")
    joblib.dump(pipeline, path)
    print(f"Model saved: {path}")
    return path


def _get_feature_importances(pipeline, feature_names: list) -> dict:
    """Extract feature importances from Random Forest. Returns dict."""
    try:
        model = pipeline.named_steps["classifier"]
        if hasattr(model, "feature_importances_"):
            importances = model.feature_importances_
            return dict(sorted(
                zip(feature_names, importances),
                key=lambda x: x[1],
                reverse=True
            ))
    except Exception:
        pass
    return {}


def run_training() -> dict:
    """
    Full training run. Returns evaluation results for both models.
    Called by the admin ML train endpoint.
    """
    df = load_and_clean()
    X_train, X_val, X_test, y_train, y_val, y_test, label_encoder = prepare_data(df)

    # Get feature names after encoding (needed for feature importance labels)
    preprocessor = build_preprocessor()
    preprocessor.fit(X_train)
    cat_features = preprocessor.named_transformers_["cat"].get_feature_names_out(
        [c for c in CATEGORICAL_FEATURES if c in X_train.columns]
    ).tolist()
    num_features = [c for c in NUMERICAL_FEATURES if c in X_train.columns]
    all_feature_names = cat_features + num_features

    results = {}

    # ── Model 1: Logistic Regression ──────────────────────────────────────────
    print("\nTraining Logistic Regression...")
    t0 = time.time()
    lr_pipeline = Pipeline([
        ("preprocessor", build_preprocessor()),
        ("classifier", LogisticRegression(max_iter=1000, random_state=42, class_weight="balanced")),
    ])
    lr_pipeline.fit(X_train, y_train)
    lr_time = round(time.time() - t0, 2)

    lr_metrics = evaluate_model(lr_pipeline, X_test, y_test, label_encoder)
    lr_metrics["training_time_seconds"] = lr_time
    lr_metrics["dataset_size"] = len(df)
    _save_model(lr_pipeline, "logistic_regression")
    _save_evaluation("logistic_regression", lr_metrics, label_encoder)

    results["logistic_regression"] = lr_metrics
    print(f"Logistic Regression — Accuracy: {lr_metrics['accuracy']:.4f}, Time: {lr_time}s")

    # ── Model 2: Random Forest ─────────────────────────────────────────────────
    print("\nTraining Random Forest...")
    t0 = time.time()
    rf_pipeline = Pipeline([
        ("preprocessor", build_preprocessor()),
        ("classifier", RandomForestClassifier(
            n_estimators=200,
            max_depth=15,
            random_state=42,
            class_weight="balanced",
            n_jobs=-1,
        )),
    ])
    rf_pipeline.fit(X_train, y_train)
    rf_time = round(time.time() - t0, 2)

    rf_metrics = evaluate_model(rf_pipeline, X_test, y_test, label_encoder)
    rf_metrics["training_time_seconds"] = rf_time
    rf_metrics["dataset_size"] = len(df)

    # Feature importances for Random Forest
    fi = _get_feature_importances(rf_pipeline, all_feature_names)
    rf_metrics["feature_importances"] = fi

    _save_model(rf_pipeline, "random_forest")
    _save_evaluation("random_forest", rf_metrics, label_encoder, fi)

    results["random_forest"] = rf_metrics
    print(f"Random Forest — Accuracy: {rf_metrics['accuracy']:.4f}, Time: {rf_time}s")

    # Save label encoder for prediction use
    joblib.dump(label_encoder, os.path.join(MODELS_DIR, "label_encoder.pkl"))
    print("\nTraining complete.")
    return results


def _save_evaluation(model_name: str, metrics: dict, label_encoder, feature_importances: dict = None):
    """Persist evaluation results to the database."""
    try:
        from app import create_app
        from app.extensions import db
        from app.models.prediction import ModelEvaluation

        app = create_app()
        with app.app_context():
            eval_record = ModelEvaluation(
                model_name=model_name,
                accuracy=metrics.get("accuracy"),
                precision=metrics.get("precision"),
                recall=metrics.get("recall"),
                f1_score=metrics.get("f1_score"),
                roc_auc=metrics.get("roc_auc"),
                training_time_seconds=metrics.get("training_time_seconds"),
                dataset_size=metrics.get("dataset_size"),
                feature_importances_json=json.dumps(feature_importances or {}),
            )
            db.session.add(eval_record)
            db.session.commit()
            print(f"Evaluation saved to database for {model_name}")
    except Exception as e:
        print(f"Warning: could not save evaluation to DB: {e}")
