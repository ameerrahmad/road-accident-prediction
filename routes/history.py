"""Historical accident records: browsing, filtering and CSV export."""
import csv
import io

from flask import Blueprint, Response, flash, render_template, request, url_for

import config
from database.db import query
from utils.security import login_required, log_action

bp = Blueprint("history", __name__)

SEVERITIES = ("Slight", "Serious", "Fatal")


def _filters():
    q = (request.args.get("q") or "").strip()
    severity = request.args.get("severity") or ""
    date_from = request.args.get("date_from") or ""
    date_to = request.args.get("date_to") or ""
    page = max(1, int(request.args.get("page", 1) or 1))
    return q, severity, date_from, date_to, page


def _where_with_params(q, severity, date_from, date_to):
    where, params = [], []
    if q:
        where.append("(CAST(latitude AS TEXT) LIKE ? OR CAST(longitude AS TEXT) LIKE ? "
                     "OR weather LIKE ? OR road_type LIKE ?)")
        like = f"%{q}%"
        params.extend([like, like, like, like])
    if severity in SEVERITIES:
        where.append("severity = ?")
        params.append(severity)
    if date_from:
        where.append("date(occurred_at) >= date(?)")
        params.append(date_from)
    if date_to:
        where.append("date(occurred_at) <= date(?)")
        params.append(date_to)
    clause = ("WHERE " + " AND ".join(where)) if where else ""
    return clause, params


@bp.route("/history")
@login_required
def index():
    q, severity, date_from, date_to, page = _filters()
    clause, params = _where_with_params(q, severity, date_from, date_to)
    per_page = 25

    total = query(f"SELECT COUNT(*) AS c FROM accident_records {clause}",
                  tuple(params), one=True)["c"]
    rows = query(
        f"""
        SELECT * FROM accident_records {clause}
        ORDER BY occurred_at DESC LIMIT ? OFFSET ?
        """,
        tuple(params) + (per_page, (page - 1) * per_page),
    )
    pages = max(1, (total + per_page - 1) // per_page)

    export_url = url_for("history.export", **{
        "q": q, "severity": severity, "date_from": date_from, "date_to": date_to})

    return render_template(
        "history.html", records=[dict(r) for r in rows], total=total,
        page=page, pages=pages, filters={"q": q, "severity": severity,
                                         "date_from": date_from, "date_to": date_to},
        export_url=export_url, severities=SEVERITIES,
    )


@bp.route("/history/export")
@login_required
def export():
    q, severity, date_from, date_to, _page = _filters()
    clause, params = _where_with_params(q, severity, date_from, date_to)
    rows = query(f"SELECT * FROM accident_records {clause} ORDER BY occurred_at DESC",
                 tuple(params))
    log_action("export_csv", f"{len(rows)} rows exported")

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["id", "occurred_at", "latitude", "longitude", "weather",
                     "road_type", "road_surface", "visibility", "speed_limit",
                     "lighting", "day_of_week", "hour", "traffic_density",
                     "severity", "description"])
    for r in rows:
        writer.writerow([r[c] for c in ("id", "occurred_at", "latitude", "longitude",
                                        "weather", "road_type", "road_surface",
                                        "visibility", "speed_limit", "lighting",
                                        "day_of_week", "hour", "traffic_density",
                                        "severity", "description")])
    out = buf.getvalue().encode("utf-8")
    return Response(
        out,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=accident_history.csv"},
    )
