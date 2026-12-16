"""Central configuration for the Road Accident Risk Prediction System."""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------------------
# Security
# ---------------------------------------------------------------------------
SECRET_KEY = os.environ.get("SECRET_KEY", "change-me-in-production-9f2c1b7a")
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
PERMANENT_SESSION_LIFETIME_MINUTES = int(os.environ.get("SESSION_LIFETIME", "60"))

# ---------------------------------------------------------------------------
# Storage paths
# ---------------------------------------------------------------------------
DATABASE_DIR = os.path.join(BASE_DIR, "database")
MODEL_DIR = os.path.join(BASE_DIR, "models")
DATASET_DIR = os.path.join(BASE_DIR, "datasets")

DB_PATH = os.environ.get("RAPS_DB_PATH", os.path.join(DATABASE_DIR, "road_safety.db"))
MODEL_PATH = os.environ.get("RAPS_MODEL_PATH", os.path.join(MODEL_DIR, "severity_rf.joblib"))
METRICS_PATH = os.environ.get("RAPS_METRICS_PATH", os.path.join(MODEL_DIR, "metrics.json"))

# Full training dataset (synthetic by default; point these at a real CSV such
# as the US Accidents or UK road-safety dataset to retrain on real data).
DATASET_PATH = os.environ.get(
    "RAPS_DATASET_PATH", os.path.join(DATASET_DIR, "accidents_full.csv")
)
# Small sample used for quick tests / repository seeding.
SAMPLE_DATASET_PATH = os.environ.get(
    "RAPS_SAMPLE_DATASET_PATH", os.path.join(DATASET_DIR, "sample_accidents.csv")
)

os.makedirs(DATABASE_DIR, exist_ok=True)
os.makedirs(MODEL_DIR, exist_ok=True)
os.makedirs(DATASET_DIR, exist_ok=True)

# ---------------------------------------------------------------------------
# Machine learning settings
# ---------------------------------------------------------------------------
RANDOM_STATE = 42
TEST_SIZE = 0.2

# Severity labels used across the dataset, model and UI.
SEVERITY_LABELS = ["Slight", "Serious", "Fatal"]

# Risk score thresholds (score in [0, 1]).
RISK_LOW_MAX = 0.35
RISK_MEDIUM_MAX = 0.65

# Contribution of historical location density to the final risk score.
LOCATION_WEIGHT = 0.3
MODEL_WEIGHT = 0.7

# Radius (degrees, approx. 5 km) used when looking up nearby historical accidents.
NEARBY_RADIUS_DEG = 0.05

# ---------------------------------------------------------------------------
# Domain vocabularies (used for form validation and synthetic data generation)
# ---------------------------------------------------------------------------
WEATHER_OPTIONS = ["Clear", "Cloudy", "Rain", "Fog", "Snow", "Storm"]
ROAD_TYPES = ["Highway", "Urban Road", "Rural Road", "Intersection", "Roundabout", "Bridge/Tunnel"]
ROAD_SURFACES = ["Dry", "Wet", "Snowy", "Icy"]
VISIBILITY_OPTIONS = ["Good", "Moderate", "Poor", "Very Poor"]
LIGHTING_OPTIONS = ["Daylight", "Dusk/Dawn", "Dark - Lit", "Dark - Unlit"]
TRAFFIC_OPTIONS = ["Low", "Medium", "High", "Congested"]
DAYS_OF_WEEK = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

# Seed accounts (demo only - change after first login).
SEED_ADMIN = {"username": "admin", "email": "admin@example.com", "password": "admin123", "role": "admin"}
SEED_USER = {"username": "user", "email": "user@example.com", "password": "user123", "role": "user"}
