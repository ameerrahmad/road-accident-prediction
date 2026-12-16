"""Road Accident Risk Prediction System - Flask entry point."""
import datetime
import os

from flask import Flask, redirect, render_template, session, url_for

import config
from database.db import close_db, seed_database
from routes import analytics, auth, admin, dashboard, history, map_routes
from routes import model_performance, prediction
from utils.security import csrf_token, current_user

app = Flask(__name__)
app.config.update(
    SECRET_KEY=config.SECRET_KEY,
    SESSION_COOKIE_HTTPONLY=config.SESSION_COOKIE_HTTPONLY,
    SESSION_COOKIE_SAMESITE=config.SESSION_COOKIE_SAMESITE,
    PERMANENT_SESSION_LIFETIME=datetime.timedelta(
        minutes=config.PERMANENT_SESSION_LIFETIME_MINUTES),
)

for blueprint in (auth.bp, dashboard.bp, prediction.bp, map_routes.bp,
                  history.bp, analytics.bp, model_performance.bp, admin.bp):
    app.register_blueprint(blueprint)


@app.context_processor
def inject_globals():
    return {"csrf_token": csrf_token, "current_user": current_user()}


@app.before_request
def bootstrap():
    session.permanent = True


@app.teardown_appcontext
def teardown(_exc):
    close_db()


@app.route("/")
def home_redirect():
    if current_user():
        return redirect(url_for("dashboard.home"))
    return redirect(url_for("auth.login"))


@app.route("/favicon.ico")
def favicon():
    return app.send_static_file("favicon.ico")


@app.errorhandler(404)
def not_found(_e):
    return render_template("error.html", code=404,
                           message="The page you requested does not exist."), 404


@app.errorhandler(500)
def server_error(_e):
    return render_template("error.html", code=500,
                           message="Something went wrong on our side."), 500


def ensure_ready():
    """Create schema/seed data and train the model when artifacts are missing."""
    if not os.path.exists(config.DB_PATH) or os.path.getsize(config.DB_PATH) == 0:
        seed_database()
    if not os.path.exists(config.DATASET_PATH):
        from ml.generate_dataset import generate_dataset
        generate_dataset(n=6000, out_path=config.DATASET_PATH)
        generate_dataset(n=500, out_path=config.SAMPLE_DATASET_PATH)
    if not os.path.exists(config.MODEL_PATH):
        try:
            from ml.train_model import train
            train(verbose=False)
        except Exception as exc:
            print(f"[startup] model training skipped: {exc}")


if __name__ == "__main__":
    ensure_ready()
    app.run(debug=True, host="127.0.0.1", port=5000)
