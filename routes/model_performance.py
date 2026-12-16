"""Model performance page - serves metrics produced by ml/train_model.py."""
import json
import os

from flask import Blueprint, jsonify, render_template

import config
from database.db import query
from utils.security import current_user, login_required

bp = Blueprint("model_performance", __name__)


def _load_metrics():
    if not os.path.exists(config.METRICS_PATH):
        return None
    try:
        with open(config.METRICS_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


@bp.route("/model-performance")
@login_required
def index():
    metrics = _load_metrics()
    model_ready = os.path.exists(config.MODEL_PATH)
    last_prediction = query(
        "SELECT risk_category, risk_score, created_at FROM risk_predictions "
        "ORDER BY created_at DESC LIMIT 1", one=True)
    return render_template("model_performance.html", metrics=metrics,
                           model_ready=model_ready,
                           last_prediction=dict(last_prediction) if last_prediction else None,
                           model_path=os.path.relpath(config.MODEL_PATH, config.BASE_DIR),
                           dataset_path=os.path.relpath(config.DATASET_PATH, config.BASE_DIR))


@bp.route("/api/model/metrics")
@login_required
def api_metrics():
    metrics = _load_metrics()
    if metrics is None:
        return jsonify({"error": "No metrics found. Train the model first."}), 503
    return jsonify(metrics)
