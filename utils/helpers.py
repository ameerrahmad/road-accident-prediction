"""Miscellaneous view helpers."""
import re

from werkzeug.security import generate_password_hash

from database.db import query

USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,30}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validate_registration(form):
    username = (form.get("username") or "").strip()
    email = (form.get("email") or "").strip().lower()
    password = form.get("password") or ""
    confirm = form.get("confirm_password") or ""
    role = form.get("role") or "user"

    if not USERNAME_RE.match(username):
        return None, "Username must be 3-30 characters (letters, digits, dot, dash, underscore)."
    if not EMAIL_RE.match(email):
        return None, "Please provide a valid email address."
    if len(password) < 6:
        return None, "Password must be at least 6 characters long."
    if password != confirm:
        return None, "Passwords do not match."
    if role not in ("admin", "user"):
        role = "user"

    dup = query("SELECT id FROM users WHERE username = ? OR email = ?",
                (username, email), one=True)
    if dup:
        return None, "An account with that username or email already exists."
    return {"username": username, "email": email, "password": password, "role": role}, None


def create_user(data):
    return query(
        "INSERT INTO users (username, email, password_hash, role) VALUES (?, ?, ?, ?)",
        (data["username"], data["email"], generate_password_hash(data["password"]),
         data["role"]),
    )


def month_label(ym):
    names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
             "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    year, month = ym.split("-")
    return f"{names[int(month) - 1]} {year}"
