"""Prediction form page, JSON prediction API and prediction history."""
import json
import os

from flask import (Blueprint, flash, jsonify, redirect, render_template,
                   request, url_for)

import config
from database.db import query
from utils.security import (current_user, login_required, log_action,
                            validate_csrf, validate_prediction_payload,
                            nearby_location_score)

bp = Blueprint("prediction", __name__)


def _model_available():
    return os.path.exists(config.MODEL_PATH)


def _run_prediction(payload):
    from ml.predict import get_predictor

    loc_score, nearby = nearby_location_score(payload["latitude"], payload["longitude"])
    result = get_predictor().predict(payload, location_score=loc_score)
    result["nearby_accidents"] = nearby
    result["latitude"] = payload["latitude"]
    result["longitude"] = payload["longitude"]
    result["disclaimer"] = (
        "This score estimates relative accident severity risk for the given "
        "conditions. It is not a guarantee that an accident will or will not occur."
    )
    return result


def _store_prediction(user, payload, result):
    query(
        """
        INSERT INTO risk_predictions
            (user_id, latitude, longitude, weather, road_type, road_surface,
             visibility, speed_limit, lighting, day_of_week, hour,
             traffic_density, severity_probs, risk_score, risk_category)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (user["id"], payload["latitude"], payload["longitude"], payload["weather"],
         payload["road_type"], payload["road_surface"], payload["visibility"],
         payload["speed_limit"], payload["lighting"], payload["day_of_week"],
         payload["hour"], payload["traffic_density"],
         json.dumps(result["severity_probs"]), result["risk_score"],
         result["risk_category"]),
    )


@bp.route("/predict", methods=["GET"])
@login_required
def form():
    pref = request.args
    return render_template(
        "prediction.html",
        options={
            "weather": config.WEATHER_OPTIONS,
            "road_types": config.ROAD_TYPES,
            "surfaces": config.ROAD_SURFACES,
            "visibility": config.VISIBILITY_OPTIONS,
            "lighting": config.LIGHTING_OPTIONS,
            "traffic": config.TRAFFIC_OPTIONS,
            "days": config.DAYS_OF_WEEK,
        },
        model_available=_model_available(),
        prefill={
            "latitude": pref.get("lat", ""),
            "longitude": pref.get("lng", ""),
            "weather": pref.get("weather", "Clear"),
            "road_type": pref.get("road_type", "Urban Road"),
            "road_surface": pref.get("road_surface", "Dry"),
            "visibility": pref.get("visibility", "Good"),
            "speed_limit": pref.get("speed_limit", "60"),
            "lighting": pref.get("lighting", "Daylight"),
            "day_of_week": pref.get("day_of_week", "Monday"),
            "hour": pref.get("hour", "9"),
            "traffic_density": pref.get("traffic_density", "Medium"),
        },
    )


@bp.route("/predict", methods=["POST"])
@login_required
def submit():
    if not validate_csrf():
        flash("Session expired - please submit the form again.", "danger")
        return redirect(url_for("prediction.form"))
    if not _model_available():
        flash("Trained model not found. Run: python ml/train_model.py", "danger")
        return redirect(url_for("prediction.form"))

    payload, err = validate_prediction_payload(request.form)
    options = {
        "weather": config.WEATHER_OPTIONS,
        "road_types": config.ROAD_TYPES,
        "surfaces": config.ROAD_SURFACES,
        "visibility": config.VISIBILITY_OPTIONS,
        "lighting": config.LIGHTING_OPTIONS,
        "traffic": config.TRAFFIC_OPTIONS,
        "days": config.DAYS_OF_WEEK,
    }
    prefill = {k: request.form.get(k, "") for k in request.form}
    if err:
        flash(err, "danger")
        return render_template("prediction.html", options=options,
                               model_available=True, prefill=prefill), 400

    try:
        result = _run_prediction(payload)
    except Exception as exc:  # defensive: never leak a stack trace to the user
        flash(f"Prediction failed: {exc}", "danger")
        return render_template("prediction.html", options=options,
                               model_available=True, prefill=prefill), 500

    _store_prediction(current_user(), payload, result)
    log_action("prediction", f"Risk {result['risk_category']} ({result['risk_score']})")
    return render_template("prediction.html", options=options,
                           model_available=True, prefill=prefill,
                           result=result, payload=payload)


@bp.route("/api/predict", methods=["POST"])
@login_required
def api_predict():
    if request.headers.get("X-Requested-With") != "XMLHttpRequest":
        return jsonify({"error": "AJAX requests only"}), 400
    if not _model_available():
        return jsonify({"error": "Model artifact missing. Train the model first."}), 503
    data = request.get_json(silent=True) or {}
    payload, err = validate_prediction_payload(data)
    if err:
        return jsonify({"error": err}), 400
    try:
        result = _run_prediction(payload)
    except Exception as exc:
        return jsonify({"error": f"Prediction failed: {exc}"}), 500
    _store_prediction(current_user(), payload, result)
    return jsonify(result)


@bp.route("/api/predictions/recent")
@login_required
def api_recent_predictions():
    rows = query(
        """
        SELECT rp.*, u.username FROM risk_predictions rp
        JOIN users u ON u.id = rp.user_id
        ORDER BY rp.created_at DESC LIMIT 10
        """
    )
    return jsonify({"predictions": [dict(r) for r in rows]})
