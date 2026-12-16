# Road Accident Risk Prediction System

A full-stack, machine-learning web application for road accident risk analysis and
road safety planning. Flask serves a smart-city style dashboard, an interactive
Leaflet risk map, historical accident analytics, and a prediction module backed by
a trained Random Forest model. Data lives in SQLite.

## Features

* Authentication with hashed passwords, sessions, CSRF protection and role-based access (admin / user).
* **Accident risk prediction** form (location, weather, traffic, road type, surface, visibility, speed limit, lighting, day, hour) that returns a risk score, Low/Medium/High category, severity probability profile, contributing factors and safety recommendations - served by the trained model, never hardcoded.
* **Interactive risk map** (Leaflet + OpenStreetMap): colour-coded accident markers, severity filtering, geographic heatmap, high-risk zone circles, popups with a one-click "predict risk here" deep link, and a click-to-pick location map on the prediction page.
* **Admin dashboard**: totals, high-risk locations, prediction counts, severity statistics, monthly trends, weather analysis, most accident-prone locations and risk distribution charts.
* **Accident history**: search, severity/date filters, pagination and CSV export.
* **Analytics and reports**: stacked monthly severity trends, road-type/surface/lighting/day-of-week breakdowns, weather impact table and top risk zones.
* **Model performance page**: accuracy, macro F1, macro one-vs-rest ROC-AUC, per-class precision/recall/F1, confusion matrix and feature importance chart.

## Important modelling note

The bundled dataset contains **accident records only** - there is no exposure data
for journeys that ended without a crash. The trained model therefore predicts
**accident severity conditioned on the environmental inputs**, and the system reports
a **relative risk score** that blends the model's severity expectation with the
historical accident density around the chosen coordinates. The UI states plainly
that the score does not mean an accident will or will not occur. To build a true
occurrence model, feed a dataset with matched non-accident exposure through
`RAPS_DATASET_PATH`.

## Project layout

```
road_accident_prediction/
├── app.py                     # Flask application entry point
├── config.py                  # paths, vocabularies, thresholds (env-overridable)
├── requirements.txt
├── database/
│   ├── schema.sql             # users, accident_records, risk_predictions,
│   │                          # locations, weather_records, admin_logs
│   └── db.py                  # connection layer, aggregates, seeding
├── ml/
│   ├── generate_dataset.py    # clearly-labelled synthetic data generator
│   ├── preprocess.py          # cleaning, feature engineering, encoding
│   ├── train_model.py         # Random Forest training + metrics.json
│   ├── predict.py             # prediction service, factor ablation, advice
│   └── evaluate.py            # classification report / confusion matrix CLI
├── models/                    # severity_rf.joblib + metrics.json artifacts
├── datasets/                  # accidents_full.csv, sample_accidents.csv, docs
├── routes/                    # auth, dashboard, prediction, map_routes,
│                              # history, analytics, model_performance, admin
├── utils/                     # security guards, CSRF, validation, helpers
├── static/css/style.css       # dark navy dashboard theme
├── static/js/                 # dashboard, prediction, map, analytics, performance
└── templates/                 # base layout + one template per page
```

## Installation

Python 3.10+ required.

```bash
cd road_accident_prediction
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
# source .venv/bin/activate

pip install -r requirements.txt
```

## Prepare data, model and database

```bash
python ml/generate_dataset.py    # writes synthetic CSVs into datasets/
python ml/train_model.py         # trains the Random Forest, saves models/
python ml/evaluate.py           # optional: full evaluation report
python database/db.py           # creates schema + seeds users and records
```

`python app.py` performs the missing steps automatically on first launch, so in
practice `python app.py` alone is enough for a clean checkout.

## Run

```bash
python app.py
```

Open http://127.0.0.1:5000 and sign in:

| Role | Username | Password |
|---|---|---|
| Admin | admin | admin123 |
| User | user | user123 |

Change these passwords immediately (Settings page) before any real deployment.

## Using a real dataset (US Accidents, UK road safety, Pakistan-specific)

Export a CSV with these columns - `timestamp, latitude, longitude, weather,
road_type, road_surface, visibility, speed_limit, lighting, day_of_week, hour,
traffic_density, severity` - where severity is `Slight`, `Serious` or `Fatal`,
then:

```bash
set RAPS_DATASET_PATH=C:\data\real_accidents.csv
python ml/train_model.py
python database\db.py          # reseeds the database from the real CSV
```

Suggested public sources are listed in `datasets/README.md`. The bundled CSVs are
clearly labelled synthetic demonstration data.

## Security

* Passwords hashed with Werkzeug PBKDF2-SHA256.
* All SQL access uses parameterised queries.
* Session cookies are HttpOnly with SameSite=Lax and a 60-minute lifetime.
* Every mutating form is CSRF-token protected; the AJAX prediction endpoint
  requires both the `X-CSRF-Token` header and same-origin credentials.
* Role checks guard user management and admin-only endpoints.
* Prediction inputs are range-validated before reaching the model.
* Errors render a friendly page; stack traces never reach the browser.

## REST endpoints (JSON, session-authenticated)

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/dashboard/{monthly,severity,weather,hourly,top-locations,prediction-risk}` | Dashboard chart data |
| GET | `/api/map/accidents?severity=` | Accident GeoJSON |
| GET | `/api/map/zones` | High-risk zone list |
| GET | `/api/map/heatmap` | Heatmap point weights |
| POST | `/api/predict` | Risk prediction (JSON in, JSON out) |
| GET | `/api/predictions/recent` | Latest stored predictions |
| GET | `/api/analytics/*` | Report aggregations |
| GET | `/api/model/metrics` | Trained-model evaluation metrics |
| GET | `/history/export` | CSV download honouring active filters |
