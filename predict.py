"""Inference: text in -> structured result dict out."""
from __future__ import annotations

import re

import joblib

from . import explain
from .config import CONTENT_TYPES, MAX_TEXT_CHARS, MIN_TEXT_CHARS, MODELS_DIR


class ModelNotTrainedError(RuntimeError):
    pass


_CACHE: dict[str, tuple[float, dict]] = {}


def model_path(kind: str):
    return MODELS_DIR / f"{kind}_model.joblib"


def models_available() -> dict[str, bool]:
    return {k: model_path(k).exists() for k in CONTENT_TYPES}


def clear_cache() -> None:
    _CACHE.clear()


def load_bundle(kind: str) -> dict:
    path = model_path(kind)
    if not path.exists():
        raise ModelNotTrainedError(
            f"The {CONTENT_TYPES[kind]['title']} model is not trained yet. "
            f"Run `python -m src.train --kind {kind}` in the project folder, then try again."
        )
    mtime = path.stat().st_mtime
    cached = _CACHE.get(kind)
    if cached and cached[0] == mtime:  # reload automatically after retraining
        return cached[1]
    bundle = joblib.load(path)
    _CACHE[kind] = (mtime, bundle)
    return bundle


def detect_type(text: str) -> str:
    """Guess news / sms / email for the 'any text' analyzer."""
    t, low = text.strip(), text.strip().lower()
    looks_email = bool(re.match(r"^\s*subject\s*:", low)) or (
        len(t) > 120 and re.search(r"\b(?:dear (?:customer|user|sir|madam)|regards|sincerely)\b", low)
    )
    if looks_email:
        return "email"
    return "sms" if len(t) <= 320 else "news"


def predict(text: str, kind: str = "auto") -> dict:
    text = (text or "").strip()
    if len(text) < MIN_TEXT_CHARS:
        raise ValueError(f"Please enter at least {MIN_TEXT_CHARS} characters.")
    text = text[:MAX_TEXT_CHARS]
    if kind == "auto":
        kind = detect_type(text)

    cfg = CONTENT_TYPES[kind]
    bundle = load_bundle(kind)
    pipe = bundle["best"]
    proba = pipe.predict_proba([text])[0]
    threat_prob = float(proba[list(pipe.classes_).index(1)])
    is_threat = threat_prob >= 0.5

    indicators, reasons = explain.run_checks(text, kind)
    score, level = explain.compute_risk(threat_prob, len(indicators))
    snippet = re.sub(r"\s+", " ", text)[:300]

    return {
        "kind": kind,
        "label": cfg["threat_label"] if is_threat else cfg["safe_label"],
        "is_threat": is_threat,
        "threat_prob": threat_prob,
        "safe_prob": 1.0 - threat_prob,
        "risk_score": score,
        "risk_level": level,
        "indicators": indicators,
        "reasons": reasons,
        "keywords": explain.suspicious_keywords(text, kind),
        "urls": explain.analyze_urls(text),
        "top_words": explain.top_words(bundle["explainer"], text),
        "explanation": explain.build_explanation(kind, is_threat, indicators),
        "model_name": bundle["best_name"],
        "data_source": bundle.get("data_source", "unknown"),
        "snippet": snippet,
    }


if __name__ == "__main__":  # quick manual test:  python -m src.predict "You won Rs 50,000! Click http://bit.ly/x"
    import json
    import sys

    msg = " ".join(sys.argv[1:]) or "Congratulations! You won Rs 1,00,000. Click http://bit.ly/prize to claim now."
    print(json.dumps(predict(msg), indent=2, default=str))
