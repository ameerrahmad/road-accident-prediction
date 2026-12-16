"""Interactive risk map page and geo endpoints."""
from flask import Blueprint, jsonify, render_template, request

from database.db import query
from utils.security import login_required

bp = Blueprint("map_routes", __name__)


@bp.route("/map")
@login_required
def accident_map():
    return render_template("accident_map.html")


@bp.route("/api/map/accidents")
@login_required
def api_accidents():
    severity = request.args.get("severity")
    params = []
    where = ""
    if severity in ("Slight", "Serious", "Fatal"):
        where = "WHERE severity = ?"
        params.append(severity)
    rows = query(
        f"""
        SELECT id, occurred_at, latitude, longitude, weather, road_type,
               road_surface, visibility, speed_limit, lighting, day_of_week,
               hour, traffic_density, severity
        FROM accident_records {where}
        ORDER BY occurred_at DESC LIMIT 3000
        """,
        tuple(params),
    )
    color = {"Slight": "#22c55e", "Serious": "#f59e0b", "Fatal": "#ef4444"}
    features = []
    for r in rows:
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [r["longitude"], r["latitude"]]},
            "properties": {
                "id": r["id"], "occurred_at": r["occurred_at"], "severity": r["severity"],
                "color": color[r["severity"]], "weather": r["weather"],
                "road_type": r["road_type"], "road_surface": r["road_surface"],
                "visibility": r["visibility"], "speed_limit": r["speed_limit"],
                "lighting": r["lighting"], "day_of_week": r["day_of_week"],
                "hour": r["hour"], "traffic_density": r["traffic_density"],
            },
        })
    return jsonify({"type": "FeatureCollection", "features": features})


def request_args():
    return request.args


@bp.route("/api/map/zones")
@login_required
def api_zones():
    rows = query(
        """
        SELECT latitude, longitude, accident_count, serious_count, fatal_count,
               avg_severity, risk_score, risk_category
        FROM locations ORDER BY risk_score DESC LIMIT 400
        """
    )
    return jsonify({"zones": [dict(r) for r in rows]})


@bp.route("/api/map/heatmap")
@login_required
def api_heatmap():
    rows = query(
        "SELECT latitude, longitude, severity FROM accident_records LIMIT 5000"
    )
    weight = {"Slight": 0.3, "Serious": 0.6, "Fatal": 1.0}
    points = [[r["latitude"], r["longitude"], weight[r["severity"]]] for r in rows]
    return jsonify({"points": points})
