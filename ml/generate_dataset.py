"""Synthetic accident dataset generator.

The generated rows are accident records with severity labels (Slight / Serious /
Fatal). They are used to train the SEVERITY model. They are NOT a sample of all
road exposure (safe journeys are not included), so model outputs must be read as
relative severity-condition risk, never as an absolute accident probability.

Point RAPS_DATASET_PATH at a real CSV (US Accidents, UK road-safety data, or a
Pakistan-specific export) with the columns listed in DATASET_COLUMNS to retrain
on real data. The pipeline only requires those columns to exist.
"""
import csv
import datetime
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config

random.seed(config.RANDOM_STATE)

DATASET_COLUMNS = [
    "timestamp", "latitude", "longitude", "weather", "road_type", "road_surface",
    "visibility", "speed_limit", "lighting", "day_of_week", "hour",
    "traffic_density", "severity", "description",
]

# Demo region: Pakistani metropolitan areas (configurable source of coordinates).
REGIONS = [
    ("Karachi", 24.8607, 67.0011, 0.12),
    ("Lahore", 31.5204, 74.3587, 0.12),
    ("Islamabad", 33.6844, 73.0479, 0.10),
    ("Rawalpindi", 33.5651, 73.0169, 0.08),
    ("Faisalabad", 31.4187, 73.0791, 0.08),
    ("Multan", 30.1575, 71.5249, 0.07),
]

# Hazard scores used only to synthesise plausible severity labels.
WEATHER_HAZARD = {"Clear": 0.0, "Cloudy": 0.05, "Rain": 0.20, "Fog": 0.25, "Snow": 0.30, "Storm": 0.35}
SURFACE_HAZARD = {"Dry": 0.0, "Wet": 0.18, "Snowy": 0.28, "Icy": 0.35}
VISIBILITY_HAZARD = {"Good": 0.0, "Moderate": 0.10, "Poor": 0.22, "Very Poor": 0.30}
LIGHTING_HAZARD = {"Daylight": 0.0, "Dusk/Dawn": 0.08, "Dark - Lit": 0.12, "Dark - Unlit": 0.28}
ROADTYPE_HAZARD = {"Highway": 0.20, "Urban Road": 0.05, "Rural Road": 0.18,
                   "Intersection": 0.12, "Roundabout": 0.06, "Bridge/Tunnel": 0.10}
TRAFFIC_HAZARD = {"Low": 0.0, "Medium": 0.05, "High": 0.12, "Congested": 0.16}


def _pick(options, weights=None):
    return random.choices(options, weights=weights, k=1)[0]


def _sample_row():
    region = _pick([r[0] for r in REGIONS])
    idx = [r[0] for r in REGIONS].index(region)
    _, clat, clng, spread = REGIONS[idx]
    lat = round(clat + random.uniform(-spread, spread), 5)
    lng = round(clng + random.uniform(-spread, spread), 5)

    weather = _pick(config.WEATHER_OPTIONS,
                    weights=[30, 22, 20, 8, 5, 5])
    road_type = _pick(config.ROAD_TYPES,
                      weights=[18, 30, 14, 18, 10, 10])
    surface_probs = {
        "Clear": [70, 25, 3, 2], "Cloudy": [60, 32, 5, 3], "Rain": [10, 82, 5, 3],
        "Fog": [45, 40, 10, 5], "Snow": [5, 25, 40, 30], "Storm": [8, 74, 10, 8],
    }[weather]
    road_surface = _pick(config.ROAD_SURFACES, weights=surface_probs)
    visibility = _pick(config.VISIBILITY_OPTIONS, weights=[45, 30, 18, 7])
    hour = _pick(list(range(24)),
                 weights=[2, 1, 1, 1, 2, 4, 6, 9, 8, 7, 7, 8, 8, 8, 8, 8, 8, 9, 9, 8, 7, 6, 4, 3])
    lighting = ("Daylight" if 7 <= hour <= 17 else
                "Dusk/Dawn" if hour in (5, 6, 18, 19) else
                _pick(["Dark - Lit", "Dark - Unlit"], weights=[60, 40]))
    speed_limit = _pick([30, 40, 50, 60, 70, 80, 100],
                        weights=[18, 18, 16, 15, 12, 12, 9])
    traffic_density = _pick(config.TRAFFIC_OPTIONS,
                            weights=[20, 30, 35, 15])
    day_of_week = _pick(config.DAYS_OF_WEEK)

    hazard = (WEATHER_HAZARD[weather] + SURFACE_HAZARD[road_surface] +
              VISIBILITY_HAZARD[visibility] + LIGHTING_HAZARD[lighting] +
              ROADTYPE_HAZARD[road_type] + TRAFFIC_HAZARD[traffic_density])
    hazard += max(0.0, (speed_limit - 60) / 100.0)
    if day_of_week in ("Friday", "Saturday", "Sunday"):
        hazard += 0.05
    if hour >= 22 or hour <= 4:
        hazard += 0.08

    occurred = datetime.datetime(2024, 1, 1) + datetime.timedelta(
        days=random.randint(0, 364), hours=hour, minutes=random.randint(0, 59))
    row = {
        "timestamp": occurred.strftime("%Y-%m-%d %H:%M:%S"),
        "latitude": lat, "longitude": lng,
        "weather": weather, "road_type": road_type, "road_surface": road_surface,
        "visibility": visibility, "speed_limit": speed_limit, "lighting": lighting,
        "day_of_week": day_of_week, "hour": hour,
        "traffic_density": traffic_density, "severity": "",
        "description": f"Synthetic demo accident record near {region}.",
    }
    return row, hazard


def _assign_severities(rows, hazards):
    """Turn hazard scores into severity labels with quantile-calibrated thresholds.

    Label noise is bounded (Gaussian sigma) so the classifier can genuinely learn
    the hazard structure while still missing an irreducible share of rows.
    """
    noisy = [h + random.gauss(0.0, 0.12) for h in hazards]
    ordered = sorted(noisy)
    slight_cut = ordered[int(len(ordered) * 0.55)]
    fatal_cut = ordered[int(len(ordered) * 0.87)]
    for row, score in zip(rows, noisy):
        if score >= fatal_cut:
            row["severity"] = "Fatal"
        elif score >= slight_cut:
            row["severity"] = "Serious"
        else:
            row["severity"] = "Slight"


def generate_dataset(n, out_path):
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    rows, hazards = [], []
    for _ in range(n):
        row, hazard = _sample_row()
        rows.append(row)
        hazards.append(hazard)
    _assign_severities(rows, hazards)
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=DATASET_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    return out_path


if __name__ == "__main__":
    generate_dataset(n=6000, out_path=config.DATASET_PATH)
    generate_dataset(n=500, out_path=config.SAMPLE_DATASET_PATH)
    print(f"Wrote {config.DATASET_PATH} and {config.SAMPLE_DATASET_PATH}")
