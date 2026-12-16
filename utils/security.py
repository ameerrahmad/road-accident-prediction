"""Auth guards, CSRF protection and request validation helpers."""
import functools
import secrets

from flask import (g, redirect, render_template, request, session, url_for)

import config
from database.db import query

USER_COLUMNS = ("latitude", "longitude", "weather", "road_type", "road_surface",
                "visibility", "speed_limit", "lighting", "day_of_week", "hour",
                "traffic_density")


# ---------------------------------------------------------------------------
# Session helpers
# ---------------------------------------------------------------------------
def login_user(user_row):
    session.clear()
    session["user_id"] = user_row["id"]
    session["username"] = user_row["username"]
    session["role"] = user_row["role"]
    session.permanent = True


def current_user():
    if getattr(g, "_user_loaded", False):
        return g._user
    g._user_loaded = True
    g._user = None
    uid = session.get("user_id")
    if uid is not None:
        g._user = query("SELECT * FROM users WHERE id = ?", (uid,), one=True)
    return g._user


def log_action(action, details=""):
    user = current_user()
    query(
        "INSERT INTO admin_logs (user_id, username, action, details, ip_address) "
        "VALUES (?, ?, ?, ?, ?)",
        (user["id"] if user else None,
         user["username"] if user else "anonymous",
         action, details,
         request.remote_addr or "-"),
    )


# ---------------------------------------------------------------------------
# Decorators
# ---------------------------------------------------------------------------
def login_required(view):
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if current_user() is None:
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        user = current_user()
        if user is None:
            return redirect(url_for("auth.login", next=request.path))
        if user["role"] != "admin":
            return render_template("error.html", code=403,
                                   message="Administrator access is required for this page."), 403
        return view(*args, **kwargs)
    return wrapped


# ---------------------------------------------------------------------------
# CSRF
# ---------------------------------------------------------------------------
def csrf_token():
    """Return (and create if missing) a CSRF token that works for anonymous sessions too."""
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_hex(16)
        session.modified = True
    return session["_csrf"]


def validate_csrf():
    sent = request.form.get("_csrf") or request.headers.get("X-CSRF-Token")
    if not sent or not secrets.compare_digest(sent, session.get("_csrf", "")):
        return False
    return True


# ---------------------------------------------------------------------------
# Input validation
# ---------------------------------------------------------------------------
def validate_prediction_payload(data):
    """Return (payload, error). ``data`` is a dict of form or JSON fields."""
    try:
        lat = float(data.get("latitude"))
        lng = float(data.get("longitude"))
        speed = int(float(data.get("speed_limit")))
        hour = int(float(data.get("hour")))
    except (TypeError, ValueError):
        return None, "Latitude, longitude, speed limit and hour must be numeric."

    if not (-90 <= lat <= 90):
        return None, "Latitude must be between -90 and 90."
    if not (-180 <= lng <= 180):
        return None, "Longitude must be between -180 and 180."
    if not (5 <= speed <= 140):
        return None, "Speed limit must be between 5 and 140 km/h."
    if not (0 <= hour <= 23):
        return None, "Hour must be between 0 and 23."

    payload = {"latitude": lat, "longitude": lng, "speed_limit": speed, "hour": hour}
    choices = {
        "weather": config.WEATHER_OPTIONS,
        "road_type": config.ROAD_TYPES,
        "road_surface": config.ROAD_SURFACES,
        "visibility": config.VISIBILITY_OPTIONS,
        "lighting": config.LIGHTING_OPTIONS,
        "day_of_week": config.DAYS_OF_WEEK,
        "traffic_density": config.TRAFFIC_OPTIONS,
    }
    for field, options in choices.items():
        val = str(data.get(field, "")).strip()
        if val not in options:
            return None, f"Invalid value for {field.replace('_', ' ')}."
        payload[field] = val
    return payload, None


def nearby_location_score(lat, lng):
    """Historical-density risk score for the area around a coordinate."""
    rows = query(
        """
        SELECT COUNT(*) AS n,
               SUM(CASE WHEN severity = 'Fatal' THEN 1 ELSE 0 END) AS fatal,
               SUM(CASE WHEN severity = 'Serious' THEN 1 ELSE 0 END) AS serious
        FROM accident_records
        WHERE latitude BETWEEN ? AND ? AND longitude BETWEEN ? AND ?
        """,
        (lat - config.NEARBY_RADIUS_DEG, lat + config.NEARBY_RADIUS_DEG,
         lng - config.NEARBY_RADIUS_DEG, lng + config.NEARBY_RADIUS_DEG),
        one=True,
    )
    n = rows["n"] or 0
    if n == 0:
        return 0.0, 0
    weighted = ((rows["fatal"] or 0) * 1.0 + (rows["serious"] or 0) * 0.6 +
                (n - (rows["fatal"] or 0) - (rows["serious"] or 0)) * 0.2)
    avg = weighted / n
    density = min(1.0, n / 25.0)
    score = 0.6 * avg + 0.4 * density
    return round(min(score, 1.0), 4), n
