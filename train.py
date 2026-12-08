"""Train and evaluate the detectors.

Usage:
    python -m src.train                  # train news + sms + email
    python -m src.train --kind sms       # just one
    python -m src.train --skip-rf        # skip Random Forest (faster on big datasets)
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime

import joblib
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

from .config import KINDS, METRICS_PATH, MODELS_DIR
from .data_loader import load_dataset
from .preprocess import make_vectorizer


def model_zoo(skip_rf: bool = False) -> dict:
    zoo = {
        "Logistic Regression": LogisticRegression(max_iter=2000, class_weight="balanced"),
        "Naive Bayes": MultinomialNB(),
        "SVM": CalibratedClassifierCV(LinearSVC(class_weight="balanced"), cv=3),
        "Random Forest": RandomForestClassifier(
            n_estimators=200, n_jobs=-1, class_weight="balanced", random_state=42
        ),
    }
    if skip_rf:
        zoo.pop("Random Forest")
    return zoo


def train_kind(kind: str, skip_rf: bool = False, verbose: bool = True) -> dict:
    df, source = load_dataset(kind)
    if df["label"].nunique() < 2 or df["label"].value_counts().min() < 5:
        raise ValueError(f"[{kind}] need at least 5 examples of each class.")

    X_tr, X_te, y_tr, y_te = train_test_split(
        df["text"], df["label"], test_size=0.2, stratify=df["label"], random_state=42
    )
    if verbose:
        print(f"\n=== {kind.upper()} | data source: {source} | train={len(X_tr)} test={len(X_te)} ===")
        if source == "sample":
            print("  (!) Using synthetic DEMO data - metrics are not meaningful. See README to use real datasets.")

    fitted, rows = {}, []
    for name, clf in model_zoo(skip_rf).items():
        pipe = Pipeline([("tfidf", make_vectorizer(kind)), ("clf", clf)])
        pipe.fit(X_tr, y_tr)
        pred = pipe.predict(X_te)
        m = {
            "name": name,
            "accuracy": accuracy_score(y_te, pred),
            "precision": precision_score(y_te, pred, zero_division=0),
            "recall": recall_score(y_te, pred, zero_division=0),
            "f1": f1_score(y_te, pred, zero_division=0),
        }
        m["_cm"] = confusion_matrix(y_te, pred, labels=[0, 1]).tolist()
        fitted[name] = pipe
        rows.append(m)
        if verbose:
            print(f"  {name:<20} acc={m['accuracy']:.3f} prec={m['precision']:.3f} "
                  f"rec={m['recall']:.3f} f1={m['f1']:.3f}")

    best = max(rows, key=lambda r: (r["f1"], r["accuracy"]))
    (tn, fp), (fn, tp) = best["_cm"]
    bundle = {
        "kind": kind,
        "best_name": best["name"],
        "best": fitted[best["name"]],
        "explainer": fitted["Logistic Regression"],  # linear model -> word contributions
        "trained_at": datetime.now().isoformat(timespec="seconds"),
        "data_source": source,
    }
    joblib.dump(bundle, MODELS_DIR / f"{kind}_model.joblib")

    metrics = {
        "best": best["name"],
        "data_source": source,
        "n_train": int(len(X_tr)),
        "n_test": int(len(X_te)),
        "trained_at": bundle["trained_at"],
        "models": [{k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items() if k != "_cm"} for r in rows],
        "confusion": {"tn": tn, "fp": fp, "fn": fn, "tp": tp},
    }
    all_metrics = json.loads(METRICS_PATH.read_text()) if METRICS_PATH.exists() else {}
    all_metrics[kind] = metrics
    METRICS_PATH.write_text(json.dumps(all_metrics, indent=2))
    if verbose:
        print(f"  -> best: {best['name']} (saved models/{kind}_model.joblib)")
    return metrics


def main() -> None:
    ap = argparse.ArgumentParser(description="Train TruthLens AI models")
    ap.add_argument("--kind", choices=KINDS + ["all"], default="all")
    ap.add_argument("--skip-rf", action="store_true", help="skip Random Forest")
    args = ap.parse_args()
    for kind in KINDS if args.kind == "all" else [args.kind]:
        train_kind(kind, skip_rf=args.skip_rf)


if __name__ == "__main__":
    main()
