"""Main dashboard page and its JSON chart endpoints."""
from flask import Blueprint, jsonify, render_template

from database.db import query
from utils.helpers import month_label
from utils.security import current_user, login_required

bp = Blueprint("dashboard", __name__)


def _dashboard_stats():
    total = query("SELECT COUNT(*) AS c FROM accident_records", one=True)["c"]
    high_risk = query("SELECT COUNT(*) AS c FROM locations WHERE risk_category = 'High'",
                      one=True)["c"]
    predictions = query("SELECT COUNT(*) AS c FROM risk_predictions", one=True)["c"]
    users = query("SELECT COUNT(*) AS c FROM users", one=True)["c"]
    fatal = query("SELECT COUNT(*) AS c FROM accident_records WHERE severity = 'Fatal'",
                  one=True)["c"]
    serious = query("SELECT COUNT(*) AS c FROM accident_records WHERE severity = 'Serious'",
                   one=True)["c"]
    latest = query("SELECT MAX(occurred_at) AS m FROM accident_records", one=True)["m"]
    return {
        "total_accidents": total,
        "high_risk_locations": high_risk,
        "total_predictions": predictions,
        "total_users": users,
        "fatal_accidents": fatal,
        "serious_accidents": serious,
        "latest_accident": latest,
    }


@bp.route("/dashboard")
@login_required
def home():
    return render_template("dashboard.html", stats=_dashboard_stats())


@bp.route("/api/dashboard/monthly")
@login_required
def api_monthly():
    rows = query(
        """
        SELECT substr(occurred_at, 1, 7) AS ym,
               COUNT(*) AS total,
               SUM(CASE WHEN severity = 'Fatal' THEN 1 ELSE 0 END) AS fatal,
               SUM(CASE WHEN severity = 'Serious' THEN 1 ELSE 0 END) AS serious
        FROM accident_records
        GROUP BY ym ORDER BY ym
        """
    )
    return jsonify({
        "labels": [month_label(r["ym"]) for r in rows],
        "totals": [r["total"] for r in rows],
        "fatal": [r["fatal"] for r in rows],
        "serious": [r["serious"] for r in rows],
    })


@bp.route("/api/dashboard/severity")
@login_required
def api_severity():
    rows = query(
        "SELECT severity, COUNT(*) AS c FROM accident_records GROUP BY severity"
    )
    data = {r["severity"]: r["c"] for r in rows}
    return jsonify({
        "labels": ["Slight", "Serious", "Fatal"],
        "values": [data.get(s, 0) for s in ("Slight", "Serious", "Fatal")],
    })


@bp.route("/api/dashboard/weather")
@login_required
def api_weather():
    rows = query(
        "SELECT weather, accident_count, fatal_count FROM weather_records "
        "ORDER BY accident_count DESC"
    )
    return jsonify({
        "labels": [r["weather"] for r in rows],
        "totals": [r["accident_count"] for r in rows],
        "fatal": [r["fatal_count"] for r in rows],
    })


@bp.route("/api/dashboard/hourly")
@login_required
def api_hourly():
    rows = query(
        """
        SELECT hour, COUNT(*) AS total,
               SUM(CASE WHEN severity = 'Fatal' THEN 1 ELSE 0 END) AS fatal
        FROM accident_records GROUP BY hour ORDER BY hour
        """
    )
    by_hour = {r["hour"]: r for r in rows}
    return jsonify({
        "labels": [f"{h:02d}:00" for h in range(24)],
        "totals": [by_hour[h]["total"] if h in by_hour else 0 for h in range(24)],
        "fatal": [by_hour[h]["fatal"] if h in by_hour else 0 for h in range(24)],
    })


@bp.route("/api/dashboard/top-locations")
@login_required
def api_top_locations():
    rows = query(
        """
        SELECT latitude, longitude, accident_count, fatal_count, serious_count,
               risk_score, risk_category
        FROM locations
        ORDER BY fatal_count DESC, accident_count DESC
        LIMIT 8
        """
    )
    return jsonify({"locations": [dict(r) for r in rows]})


@bp.route("/api/dashboard/prediction-risk")
@login_required
def api_prediction_risk():
    rows = query(
        "SELECT risk_category, COUNT(*) AS c FROM risk_predictions GROUP BY risk_category"
    )
    data = {r["risk_category"]: r["c"] for r in rows}
    return jsonify({
        "labels": ["Low", "Medium", "High"],
        "values": [data.get(k, 0) for k in ("Low", "Medium", "High")],
    })
