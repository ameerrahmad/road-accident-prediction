"""Prediction service wrapping the trained severity model.

Output contract (returned to the Flask layer):
    risk_score      float in [0, 1] - relative severity-condition risk score,
                    NOT a calibrated accident probability.
    risk_category   "Low" | "Medium" | "High"
    severity_probs  {Slight: p, Serious: p, Fatal: p}
    factors         [{feature, contribution, direction}] sorted by magnitude
    recommendations [str]

Factor contributions are computed with one-at-a-time ablation: the risk score
is re-evaluated with each feature replaced by a low-hazard baseline value, and
the score drop is reported as that feature's contribution.
"""
import joblib

import config

# Baseline (low-hazard) values used for the ablation-based explanations.
SAFE_BASELINE = {
    "weather": "Clear",
    "road_surface": "Dry",
    "visibility": "Good",
    "lighting": "Daylight",
    "traffic_density": "Low",
    "road_type": "Urban Road",
    "day_of_week": "Tuesday",
    "speed_limit": 30,
    "hour": 10,
}

SEVERITY_WEIGHT = {"Slight": 0.2, "Serious": 0.6, "Fatal": 1.0}

FACTOR_LABELS = {
    "weather": "Weather conditions",
    "road_type": "Road type",
    "road_surface": "Road surface",
    "visibility": "Visibility",
    "lighting": "Lighting conditions",
    "traffic_density": "Traffic density",
    "day_of_week": "Day of week",
    "speed_limit": "Speed limit",
    "hour": "Time of day",
}

_PREDICTOR = None


def get_predictor():
    global _PREDICTOR
    if _PREDICTOR is None:
        _PREDICTOR = RiskPredictor(config.MODEL_PATH)
    return _PREDICTOR


class RiskPredictor:
    def __init__(self, model_path):
        self.bundle = joblib.load(model_path)
        self.model = self.bundle["model"]
        self.encoders = self.bundle["encoders"]
        self.class_to_severity = self.bundle["class_to_severity"]

    # ------------------------------------------------------------------
    def _probas(self, features):
        from ml.preprocess import transform_row
        X = transform_row(features, self.encoders)
        probs = self.model.predict_proba(X)[0]
        out = {label: 0.0 for label in config.SEVERITY_LABELS}
        for idx, cls in enumerate(self.model.classes_):
            out[self.class_to_severity[int(cls)]] = float(probs[idx])
        return out

    @staticmethod
    def _score(probs):
        return sum(SEVERITY_WEIGHT[k] * probs.get(k, 0.0) for k in SEVERITY_WEIGHT)

    @staticmethod
    def _category(score):
        if score >= config.RISK_MEDIUM_MAX:
            return "High"
        if score >= config.RISK_LOW_MAX:
            return "Medium"
        return "Low"

    # ------------------------------------------------------------------
    def predict(self, payload, location_score=None):
        """payload: dict with categorical cols + latitude/longitude/speed_limit/hour."""
        features = dict(payload)
        probs = self._probas(features)
        model_score = self._score(probs)

        if location_score is None:
            location_score = model_score
        final = round(config.MODEL_WEIGHT * model_score +
                      config.LOCATION_WEIGHT * location_score, 4)

        result = {
            "severity_probs": {k: round(v, 4) for k, v in probs.items()},
            "risk_score": round(min(final, 1.0), 4),
            "risk_category": self._category(final),
            "model_score": round(model_score, 4),
            "location_score": round(location_score, 4),
            "factors": self._explain(features),
            "recommendations": self._recommend(features, final),
        }
        return result

    # ------------------------------------------------------------------
    def _explain(self, features):
        base = self._score(self._probas(features))
        factors = []
        for key, label in FACTOR_LABELS.items():
            if key not in features:
                continue
            variant = dict(features)
            variant[key] = SAFE_BASELINE[key]
            reduced = self._score(self._probas(variant))
            contribution = round(base - reduced, 4)  # >0 means feature raises risk
            if abs(contribution) < 1e-4:
                continue
            factors.append({
                "feature": label,
                "value": str(features[key]),
                "contribution": contribution,
                "direction": "increases risk" if contribution > 0 else "reduces risk",
            })
        factors.sort(key=lambda f: -abs(f["contribution"]))
        return factors[:5]

    @staticmethod
    def _recommend(f, score):
        recs = []
        if f.get("speed_limit") and int(f["speed_limit"]) >= 70:
            recs.append("Reduce speed well below the posted limit; severity rises sharply with impact speed.")
        if f.get("road_surface") in ("Wet", "Snowy", "Icy"):
            recs.append(f"Surface is {f['road_surface'].lower()}: increase following distance and brake early.")
        if f.get("visibility") in ("Poor", "Very Poor"):
            recs.append("Use low-beam headlights and fog lamps; avoid overtaking in low visibility.")
        if f.get("lighting", "").startswith("Dark"):
            recs.append("Unlit or dark stretches hide hazards - slow down and watch for pedestrians.")
        if f.get("weather") in ("Rain", "Storm", "Snow", "Fog"):
            recs.append(f"Adapt driving to {f['weather'].lower()} conditions and postpone non-essential trips.")
        if f.get("traffic_density") in ("High", "Congested"):
            recs.append("Keep a safe gap in heavy traffic and signal lane changes early.")
        if isinstance(f.get("hour"), int) and (f["hour"] >= 22 or f["hour"] <= 5):
            recs.append("Late-night hours show elevated severity - stay alert and avoid fatigue.")
        if f.get("day_of_week") in ("Friday", "Saturday", "Sunday"):
            recs.append("Weekend travel correlates with more severe crashes - expect erratic traffic.")
        if f.get("road_type") == "Highway":
            recs.append("Highway segments need lane discipline and strict speed compliance.")
        if score >= config.RISK_MEDIUM_MAX:
            recs.append("Deploy enforcement (speed cameras, patrols) and improve road furniture at this location.")
        else:
            recs.append("Conditions are comparatively moderate; maintain standard defensive driving practices.")
        seen = set()
        out = []
        for r in recs:
            if r not in seen:
                seen.add(r)
                out.append(r)
        return out[:6]
