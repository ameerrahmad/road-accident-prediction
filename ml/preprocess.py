"""Dataset loading, cleaning, feature engineering and encoding.

Encoding is fitted at training time and the fitted encoders are saved inside the
model bundle, so the exact same transformation is applied at prediction time
(train/serve consistency, no target leakage: the severity column never takes
part in any feature).
"""
import numpy as np
import pandas as pd

import config

CATEGORICAL_COLS = [
    "weather", "road_type", "road_surface", "visibility", "lighting",
    "day_of_week", "traffic_density",
]
NUMERIC_COLS = ["latitude", "longitude", "speed_limit", "hour"]
TARGET_COL = "severity"


def load_dataset(path=None):
    path = path or config.DATASET_PATH
    df = pd.read_csv(path)
    missing = [c for c in CATEGORICAL_COLS + NUMERIC_COLS + [TARGET_COL] if c not in df.columns]
    if missing:
        raise ValueError(f"Dataset {path} is missing required columns: {missing}")
    return df


def clean_dataset(df):
    df = df.copy()
    df = df.drop_duplicates()
    for col in CATEGORICAL_COLS + [TARGET_COL]:
        df[col] = df[col].fillna("Unknown").astype(str).str.strip()
        df[col] = df[df[col] != ""][col]
    df = df.dropna(subset=[TARGET_COL])
    df = df[df[TARGET_COL].isin(config.SEVERITY_LABELS)]
    for col in NUMERIC_COLS:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["speed_limit"] = df["speed_limit"].fillna(df["speed_limit"].median())
    df["hour"] = df["hour"].fillna(12).clip(0, 23).astype(int)
    df[["latitude", "longitude"]] = (
        df[["latitude", "longitude"]].apply(lambda s: s.fillna(s.median()))
    )
    return df.reset_index(drop=True)


def build_features(df):
    """Add engineered features derived only from model inputs."""
    df = df.copy()
    hour = df["hour"].astype(int)
    df["hour_sin"] = np.sin(2 * np.pi * hour / 24.0)
    df["hour_cos"] = np.cos(2 * np.pi * hour / 24.0)
    df["is_night"] = ((hour >= 21) | (hour <= 5)).astype(int)
    df["is_rush_hour"] = hour.isin([7, 8, 9, 17, 18, 19]).astype(int)
    df["is_weekend"] = df["day_of_week"].isin(["Saturday", "Sunday"]).astype(int)
    df["high_speed"] = (df["speed_limit"] >= 80).astype(int)
    return df


ENGINEERED_COLS = ["hour_sin", "hour_cos", "is_night", "is_rush_hour", "is_weekend", "high_speed"]
FEATURE_NAMES = NUMERIC_COLS + ENGINEERED_COLS + CATEGORICAL_COLS


def fit_encoders(df):
    """Store category -> index maps for every categorical column."""
    encoders = {}
    for col in CATEGORICAL_COLS:
        categories = sorted(df[col].astype(str).unique().tolist())
        encoders[col] = {c: i for i, c in enumerate(categories)}
    return encoders


def transform_row(features_dict, encoders):
    """Turn a single prediction payload into the model's numeric feature vector.

    ``features_dict`` keys: latitude, longitude, speed_limit, hour plus all
    categorical column names. Unknown categories fall back to category 0.
    """
    row = []
    for col in NUMERIC_COLS:
        row.append(float(features_dict.get(col, 0)))
    hour = int(features_dict.get("hour", 12))
    row.extend([
        np.sin(2 * np.pi * hour / 24.0),
        np.cos(2 * np.pi * hour / 24.0),
        1 if (hour >= 21 or hour <= 5) else 0,
        1 if hour in (7, 8, 9, 17, 18, 19) else 0,
        1 if features_dict.get("day_of_week") in ("Saturday", "Sunday") else 0,
        1 if float(features_dict.get("speed_limit", 0)) >= 80 else 0,
    ])
    for col in CATEGORICAL_COLS:
        mapping = encoders.get(col, {})
        row.append(mapping.get(str(features_dict.get(col, "")), 0))
    return np.array(row, dtype=float).reshape(1, -1)


def transform_frame(df, encoders):
    rows = []
    for _, r in df.iterrows():
        d = {c: r[c] for c in NUMERIC_COLS}
        d.update({c: r[c] for c in CATEGORICAL_COLS})
        rows.append(transform_row(d, encoders)[0])
    return np.array(rows, dtype=float)
