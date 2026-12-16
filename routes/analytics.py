"""Analytics & reports page plus aggregated JSON endpoints."""
from flask import Blueprint, jsonify, render_template

from database.db import query
from utils.helpers import month_label
from utils.security import admin_required, login_required

bp = Blueprint("analytics", __name__)


@bp.route("/analytics")
@login_required
def index():
    rows = query(
        """
        SELECT COUNT(*) AS total,
               SUM(CASE WHEN severity = 'Fatal' THEN 1 ELSE 0 END) AS fatal,
               SUM(CASE WHEN severity = 'Serious' THEN 1 ELSE 0 END) AS serious,
               COUNT(DISTINCT ROUND(latitude, 2)) AS areas
        FROM accident_records
        """
    , one=True)
    stats = dict(rows)
    preds = query("SELECT COUNT(*) AS c, ROUND(AVG(risk_score), 4) AS avg_score "
                 "FROM risk_predictions", one=True)
    return render_template("analytics.html", stats=stats,
                           predictions={"count": preds["c"],
                                        "avg_score": preds["avg_score"] or 0})


@bp.route("/api/analytics/road-type")
@login_required
def api_road_type():
    rows = query(
        "SELECT road_type, COUNT(*) AS c, "
        "SUM(CASE WHEN severity = 'Fatal' THEN 1 ELSE 0 END) AS fatal "
        "FROM accident_records GROUP BY road_type ORDER BY c DESC"
    )
    return jsonify({
        "labels": [r["road_type"] for r in rows],
        "totals": [r["c"] for r in rows],
        "fatal": [r["fatal"] for r in rows],
    })


@bp.route("/api/analytics/surface")
@login_required
def api_surface():
    rows = query(
        "SELECT road_surface, COUNT(*) AS c FROM accident_records "
        "GROUP BY road_surface ORDER BY c DESC"
    )
    return jsonify({
        "labels": [r["road_surface"] for r in rows],
        "values": [r["c"] for r in rows],
    })


@bp.route("/api/analytics/lighting")
@login_required
def api_lighting():
    rows = query(
        "SELECT lighting, COUNT(*) AS c FROM accident_records "
        "GROUP BY lighting ORDER BY c DESC"
    )
    return jsonify({
        "labels": [r["lighting"] for r in rows],
        "values": [r["c"] for r in rows],
    })


@bp.route("/api/analytics/day-of-week")
@login_required
def api_day_of_week():
    rows = query(
        "SELECT day_of_week, COUNT(*) AS c FROM accident_records "
        "GROUP BY day_of_week"
    )
    return jsonify({
        "labels": [r["day_of_week"] for r in rows],
        "values": [r["c"] for r in rows],
    })


@bp.route("/api/analytics/weather-severity")
@login_required
def api_weather_severity():
    rows = query(
        "SELECT weather, accident_count, serious_count, fatal_count, avg_severity "
        "FROM weather_records ORDER BY accident_count DESC"
    )
    return jsonify({"records": [dict(r) for r in rows]})


@bp.route("/api/analytics/monthly-severity")
@login_required
def api_monthly_severity():
    rows = query(
        """
        SELECT substr(occurred_at, 1, 7) AS ym, severity, COUNT(*) AS c
        FROM accident_records GROUP BY ym, severity ORDER BY ym
        """
    )
    months, by_month = [], {}
    for r in rows:
        if r["ym"] not in by_month:
            months.append(r["ym"])
            by_month[r["ym"]] = {"Slight": 0, "Serious": 0, "Fatal": 0}
        by_month[r["ym"]][r["severity"]] = r["c"]
    months.sort()
    return jsonify({
        "labels": [month_label(m) for m in months],
        "slight": [by_month[m]["Slight"] for m in months],
        "serious": [by_month[m]["Serious"] for m in months],
        "fatal": [by_month[m]["Fatal"] for m in months],
    })


@bp.route("/api/analytics/top-locations")
@login_required
def api_top_locations():
    rows = query(
        """
        SELECT latitude, longitude, accident_count, fatal_count, risk_category
        FROM locations ORDER BY risk_score DESC LIMIT 10
        """
    )
    return jsonify({"locations": [dict(r) for r in rows]})


@bp.route("/api/analytics/summary")
@admin_required
def api_summary():
    rows = query(
        "SELECT username, action, details, ip_address, created_at "
        "FROM admin_logs ORDER BY created_at DESC LIMIT 20"
    )
    return jsonify({"logs": [dict(r) for r in rows]})
