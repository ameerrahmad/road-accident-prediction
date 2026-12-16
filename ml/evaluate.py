"""Standalone evaluation report for the trained severity model.

Run:  python ml/evaluate.py
Reproduces the stratified train/test split (same random_state), scores the saved
model on the held-out test set and prints a full classification report plus the
confusion matrix. metrics.json is refreshed with the results.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import joblib
import numpy as np
from sklearn.metrics import (accuracy_score, classification_report,
                             confusion_matrix, f1_score, roc_auc_score)
from sklearn.model_selection import train_test_split

import config
from ml import preprocess as pp
from ml.train_model import encode_labels


def evaluate():
    bundle = joblib.load(config.MODEL_PATH)
    model = bundle["model"]
    encoders = bundle["encoders"]

    df = pp.clean_dataset(pp.load_dataset(config.DATASET_PATH))
    X_frame = pp.build_features(df)
    y, _ = encode_labels(df[pp.TARGET_COL])
    X = pp.transform_frame(X_frame, encoders)

    _, X_test, _, y_test = train_test_split(
        X, y, test_size=config.TEST_SIZE, random_state=config.RANDOM_STATE,
        stratify=y,
    )

    y_pred = model.predict(X_test)
    probs = model.predict_proba(X_test)
    classes = list(model.classes_)
    names = [config.SEVERITY_LABELS[c] for c in classes]

    print(classification_report(y_test, y_pred, labels=classes, target_names=names))
    print("Confusion matrix (rows=true, cols=predicted):")
    print(confusion_matrix(y_test, y_pred, labels=classes))
    acc = accuracy_score(y_test, y_pred)
    try:
        auc = roc_auc_score(y_test, probs, multi_class="ovr", average="macro",
                            labels=classes)
    except ValueError:
        auc = None
    print(f"Accuracy: {acc:.4f}  Macro F1: {f1_score(y_test, y_pred, average='macro'):.4f}"
          f"  ROC-AUC(macro ovr): {'n/a' if auc is None else f'{auc:.4f}'}")

    metrics = bundle.get("metrics", {})
    metrics["accuracy"] = round(float(acc), 4)
    metrics["macro_f1"] = round(float(f1_score(y_test, y_pred, average="macro")), 4)
    metrics["roc_auc_macro_ovr"] = None if auc is None else round(float(auc), 4)
    with open(config.METRICS_PATH, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)
    print(f"Refreshed {config.METRICS_PATH}")
    return metrics


if __name__ == "__main__":
    evaluate()
