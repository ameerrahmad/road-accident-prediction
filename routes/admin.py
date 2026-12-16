"""User management, settings and administrative activity logs."""
from flask import (Blueprint, flash, redirect, render_template, request,
                   url_for)
from werkzeug.security import check_password_hash, generate_password_hash

from database.db import query
from utils.helpers import create_user, validate_registration
from utils.security import (admin_required, current_user, login_required,
                            log_action, validate_csrf)

bp = Blueprint("admin", __name__)


@bp.route("/users")
@admin_required
def users():
    rows = query("SELECT id, username, email, role, created_at, last_login "
                 "FROM users ORDER BY created_at DESC")
    logs = query("SELECT username, action, details, ip_address, created_at "
                 "FROM admin_logs ORDER BY created_at DESC LIMIT 25")
    return render_template("users.html", users=[dict(r) for r in rows],
                           logs=[dict(r) for r in logs])


@bp.route("/users/add", methods=["POST"])
@admin_required
def add_user():
    if not validate_csrf():
        flash("Session expired - please try again.", "danger")
        return redirect(url_for("admin.users"))
    data, err = validate_registration(request.form)
    if err:
        flash(err, "danger")
        return redirect(url_for("admin.users"))
    create_user(data)
    log_action("create_user", f"Created {data['role']} account '{data['username']}'")
    flash(f"Account '{data['username']}' created.", "success")
    return redirect(url_for("admin.users"))


@bp.route("/users/<int:uid>/role", methods=["POST"])
@admin_required
def change_role(uid):
    if not validate_csrf():
        flash("Session expired - please try again.", "danger")
        return redirect(url_for("admin.users"))
    role = request.form.get("role")
    if role not in ("admin", "user"):
        flash("Invalid role.", "danger")
        return redirect(url_for("admin.users"))
    target = query("SELECT * FROM users WHERE id = ?", (uid,), one=True)
    if target is None:
        flash("User not found.", "danger")
        return redirect(url_for("admin.users"))
    if target["id"] == current_user()["id"] and role != target["role"]:
        flash("You cannot change your own role.", "warning")
        return redirect(url_for("admin.users"))
    admins = query("SELECT COUNT(*) AS c FROM users WHERE role = 'admin'",
                   one=True)["c"]
    if target["role"] == "admin" and admins <= 1:
        flash("At least one administrator must remain.", "warning")
        return redirect(url_for("admin.users"))
    query("UPDATE users SET role = ? WHERE id = ?", (role, uid))
    log_action("change_role", f"'{target['username']}' -> {role}")
    flash(f"Role updated for '{target['username']}'.", "success")
    return redirect(url_for("admin.users"))


@bp.route("/users/<int:uid>/delete", methods=["POST"])
@admin_required
def delete_user(uid):
    if not validate_csrf():
        flash("Session expired - please try again.", "danger")
        return redirect(url_for("admin.users"))
    me = current_user()
    if uid == me["id"]:
        flash("You cannot delete your own account.", "warning")
        return redirect(url_for("admin.users"))
    target = query("SELECT * FROM users WHERE id = ?", (uid,), one=True)
    if target is None:
        flash("User not found.", "danger")
        return redirect(url_for("admin.users"))
    query("DELETE FROM users WHERE id = ?", (uid,))
    log_action("delete_user", f"Deleted '{target['username']}'")
    flash(f"Account '{target['username']}' deleted.", "success")
    return redirect(url_for("admin.users"))


@bp.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    user = current_user()
    predictions = query(
        "SELECT risk_category, risk_score, latitude, longitude, created_at "
        "FROM risk_predictions WHERE user_id = ? ORDER BY created_at DESC LIMIT 5",
        (user["id"],))
    recent = [dict(r) for r in predictions]
    return render_template("settings.html", user=dict(user), recent=recent)


@bp.route("/settings/password", methods=["POST"])
@login_required
def change_password():
    if not validate_csrf():
        flash("Session expired - please try again.", "danger")
        return redirect(url_for("admin.settings"))
    user = current_user()
    current_pw = request.form.get("current_password") or ""
    new_pw = request.form.get("new_password") or ""
    confirm = request.form.get("confirm_password") or ""
    if not check_password_hash(user["password_hash"], current_pw):
        flash("Current password is incorrect.", "danger")
        return redirect(url_for("admin.settings"))
    if len(new_pw) < 6:
        flash("New password must be at least 6 characters.", "danger")
        return redirect(url_for("admin.settings"))
    if new_pw != confirm:
        flash("New passwords do not match.", "danger")
        return redirect(url_for("admin.settings"))
    query("UPDATE users SET password_hash = ? WHERE id = ?",
          (generate_password_hash(new_pw), user["id"]))
    log_action("change_password", "Password updated")
    flash("Password updated successfully.", "success")
    return redirect(url_for("admin.settings"))
