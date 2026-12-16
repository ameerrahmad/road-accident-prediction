"""Registration, login, logout."""
from flask import (Blueprint, flash, redirect, render_template, request,
                   session, url_for)
from werkzeug.security import check_password_hash

from database.db import query
from utils.helpers import create_user, validate_registration
from utils.security import (current_user, log_action, login_required,
                            login_user, validate_csrf)

bp = Blueprint("auth", __name__)


@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user():
        return redirect(url_for("dashboard.home"))
    if request.method == "POST":
        if not validate_csrf():
            flash("Session expired - please try again.", "danger")
            return redirect(url_for("auth.register"))
        data, err = validate_registration(request.form)
        if err:
            flash(err, "danger")
            return render_template("register.html"), 400
        uid = create_user(data)
        row = query("SELECT * FROM users WHERE id = ?", (uid,), one=True)
        login_user(row)
        log_action("register", f"New {data['role']} account created")
        flash("Account created. Welcome!", "success")
        return redirect(url_for("dashboard.home"))
    return render_template("register.html")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user():
        return redirect(url_for("dashboard.home"))
    if request.method == "POST":
        if not validate_csrf():
            flash("Session expired - please try again.", "danger")
            return redirect(url_for("auth.login"))
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        row = query("SELECT * FROM users WHERE username = ? COLLATE NOCASE OR email = ? COLLATE NOCASE",
                    (username, username), one=True)
        if row is None or not check_password_hash(row["password_hash"], password):
            flash("Invalid credentials.", "danger")
            return render_template("login.html"), 401
        login_user(row)
        query("UPDATE users SET last_login = datetime('now') WHERE id = ?", (row["id"],))
        log_action("login", "Successful sign-in")
        flash(f"Welcome back, {row['username']}!", "success")
        target = request.args.get("next") or url_for("dashboard.home")
        if not target.startswith("/"):
            target = url_for("dashboard.home")
        return redirect(target)
    return render_template("login.html")


@bp.route("/logout", methods=["GET", "POST"])
@login_required
def logout():
    log_action("logout", "User signed out")
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))
