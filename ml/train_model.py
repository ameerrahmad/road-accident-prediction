"""Train the accident SEVERITY classifier and persist the model bundle.

Run:  python ml/train_model.py

The bundle saved to models/severity_rf.joblib contains the fitted RandomForest,
the category encoders, the label encoder and evaluation metrics. metrics.json is
written alongside it for the Model Performance dashboard page.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,
                             precision_recall_fscore_support, roc_auc_score)

import config
from ml import preprocess as pp


def encode_labels(y_series):
    classes = config.SEVERITY_LABELS  # fixed order: Slight, Serious, Fatal
    mapping = {label: i for i, label in enumerate(classes)}
    return y_series.map(mapping).astype(int).values, mapping


def train(verbose=True):
    df = pp.clean_dataset(pp.load_dataset(config.DATASET_PATH))
    if verbose:
        print(f"Loaded {len(df)} accident records from {config.DATASET_PATH}")

    X_frame = pp.build_features(df)
    y, label_mapping = encode_labels(df[pp.TARGET_COL])

    encoders = pp.fit_encoders(df)
    X = pp.transform_frame(X_frame, encoders)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=config.TEST_SIZE, random_state=config.RANDOM_STATE,
        stratify=y,
    )

    model = RandomForestClassifier(
        n_estimators=300,
        max_depth=None,
        min_samples_leaf=2,
        class_weight="balanced",  # severity classes are imbalanced in real data
        random_state=config.RANDOM_STATE,
        n_jobs=-1,
    )
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    probs = model.predict_proba(X_test)

    classes = list(model.classes_)
    acc = accuracy_score(y_test, y_pred)
    prec, rec, f1, support = precision_recall_fscore_support(
        y_test, y_pred, labels=classes, average=None, zero_division=0)

    # Macro one-vs-rest ROC-AUC (needs all three classes in the split).
    try:
        auc = roc_auc_score(y_test, probs, multi_class="ovr", average="macro",
                            labels=classes)
    except ValueError:
        auc = None

    per_class = []
    for i, cls in enumerate(classes):
        per_class.append({
            "severity": config.SEVERITY_LABELS[cls],
            "precision": round(float(prec[i]), 4),
            "recall": round(float(rec[i]), 4),
            "f1": round(float(f1[i]), 4),
            "support": int(support[i]),
        })

    metrics = {
        "accuracy": round(float(acc), 4),
        "macro_f1": round(float(f1_score(y_test, y_pred, average="macro")), 4),
        "weighted_f1": round(float(f1_score(y_test, y_pred, average="weighted")), 4),
        "roc_auc_macro_ovr": None if auc is None else round(float(auc), 4),
        "n_samples": int(len(df)),
        "n_train": int(len(y_train)),
        "n_test": int(len(y_test)),
        "class_distribution": {
            config.SEVERITY_LABELS[i]: int((y == i).sum()) for i in range(3)
        },
        "per_class": per_class,
        "confusion_matrix": confusion_matrix(y_test, y_pred, labels=classes).tolist(),
        "labels": [config.SEVERITY_LABELS[c] for c in classes],
        "feature_importance": [
            {"feature": name, "importance": round(float(imp), 4)}
            for name, imp in sorted(
                zip(pp.FEATURE_NAMES, model.feature_importances_),
                key=lambda kv: -kv[1])
        ][:15],
        "trained_at": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
        "model": "RandomForestClassifier(n_estimators=300, class_weight=balanced)",
        "dataset": os.path.basename(config.DATASET_PATH),
    }

    bundle = {
        "model": model,
        "encoders": encoders,
        "feature_names": pp.FEATURE_NAMES,
        "categorical_cols": pp.CATEGORICAL_COLS,
        "numeric_cols": pp.NUMERIC_COLS,
        "class_to_severity": {c: config.SEVERITY_LABELS[c] for c in classes},
        "metrics": metrics,
    }
    os.makedirs(os.path.dirname(config.MODEL_PATH), exist_ok=True)
    joblib.dump(bundle, config.MODEL_PATH)
    with open(config.METRICS_PATH, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    if verbose:
        print(f"Accuracy      : {metrics['accuracy']}")
        print(f"Macro F1      : {metrics['macro_f1']}")
        print(f"ROC-AUC (ovr): {metrics['roc_auc_macro_ovr']}")
        print(f"Saved model   : {config.MODEL_PATH}")
        print(f"Saved metrics : {config.METRICS_PATH}")
    return bundle, metrics


if __name__ == "__main__":
    if not os.path.exists(config.DATASET_PATH):
        from ml.generate_dataset import generate_dataset
        generate_dataset(n=6000, out_path=config.DATASET_PATH)
        generate_dataset(n=500, out_path=config.SAMPLE_DATASET_PATH)
    train()
