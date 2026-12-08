"""Rule-based signals, URL checks, risk scoring and model explainability.

The ML model gives the probability. This module adds human-readable reasons on top:
  * pattern checks (urgent language, prize claims, sensational wording, ...)
  * URL checks (shorteners, odd TLDs, IP hosts, ...)
  * a blended 0-100 risk score
  * the words that pushed the model towards the "threat" class
"""
from __future__ import annotations

import re
from urllib.parse import urlparse

from .preprocess import URL_RE

# ------------------------------------------------------------------ patterns
URGENT = r"\b(?:urgent(?:ly)?|immediately|asap|act now|right now|within \d+ hours?|expires?(?: today| soon)?|last chance|final (?:notice|warning)|hurry|today only|limited time|tonight)\b"
MONEY = r"\b(?:send money|gift cards?|bank details|wire transfer|upi|otp|pin|cvv|password|credit card|card number|net banking|payment details|processing fee)\b"
PRIZE = r"\b(?:won|winner|prize|lottery|reward|free gift|cashback|congratulations|jackpot|voucher|lucky draw|selected for|claim your)\b"
THREAT = r"\b(?:suspend(?:ed)?|blocked|locked|disconnected|deactivated|verify your (?:account|identity)|kyc|permanently (?:closed|deleted)|unusual activity|unauthori[sz]ed|account (?:will be|has been))\b"
SENSATIONAL = r"\b(?:shocking|bombshell|you won'?t believe|miracle|exposed?|secretly|cover-?up|hoax|scandal|outrageous|unbelievable|breaking!+|hiding the truth|silenced|speechless|furious)\b"
UNVERIFIED = r"\b(?:insiders?|anonymous sources?|sources claim|leaked|they don'?t want you to know|mainstream media|big pharma|according to rumou?rs|viral video)\b"
PRESSURE = r"\b(?:share this|forward this|before it(?: gets)? deleted|share with everyone|send this to)\b"
NO_SHARE = re.compile(r"\b(?:do not|don'?t|never) share\b", re.I)

SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "is.gd", "cutt.ly", "rb.gy", "shorturl.at", "ow.ly", "tiny.cc"}
SUSPICIOUS_TLDS = (".xyz", ".top", ".click", ".tk", ".ml", ".gq", ".cf", ".work", ".country", ".zip", ".rest")
IP_HOST = re.compile(r"^\d{1,3}(?:\.\d{1,3}){3}$")


def _matches(pattern: str, text: str) -> list[str]:
    return sorted({m.lower() for m in re.findall(pattern, text, flags=re.I)})


# ------------------------------------------------------------------ URL analysis
def analyze_urls(text: str) -> list[dict]:
    """Return every URL found with the reasons (if any) it looks suspicious."""
    found = []
    for raw in URL_RE.findall(text or ""):
        url = raw.rstrip(".,;:!?)\"'")
        parsed = urlparse(url if url.lower().startswith("http") else "http://" + url)
        host = (parsed.hostname or "").lower()
        reasons = []
        if host in SHORTENERS:
            reasons.append("link shortener")
        if host.endswith(SUSPICIOUS_TLDS):
            reasons.append("unusual domain ending")
        if IP_HOST.match(host):
            reasons.append("IP address instead of domain")
        if "@" in url:
            reasons.append("contains '@'")
        if host.count("-") >= 2:
            reasons.append("many hyphens in domain")
        if host.startswith("xn--") or ".xn--" in host:
            reasons.append("punycode domain")
        if len(url) > 75:
            reasons.append("very long URL")
        found.append({"url": url, "suspicious": bool(reasons), "reasons": reasons})
    return found


# ------------------------------------------------------------------ checks
def _check_links(text):
    return [f"{u['url']} ({', '.join(u['reasons'])})" for u in analyze_urls(text) if u["suspicious"]]


def _check_urgent(text):
    return _matches(URGENT, text)


def _check_money(text):
    hits = _matches(MONEY, text)
    if NO_SHARE.search(text):  # legit OTP messages say "do not share"
        hits = [h for h in hits if h not in {"otp", "pin"}]
    return hits


def _check_prize(text):
    return _matches(PRIZE, text)


def _check_threat(text):
    return _matches(THREAT, text)


def _check_sensational(text):
    return _matches(SENSATIONAL, text)


def _check_unverified(text):
    return _matches(UNVERIFIED, text)


def _check_pressure(text):
    return _matches(PRESSURE, text)


def _check_shouting(text):
    caps = re.findall(r"\b[A-Z]{3,}\b", text)
    words = max(1, len(text.split()))
    hits = []
    if len(caps) >= 3 or len(caps) / words > 0.15:
        hits.append("excessive ALL-CAPS words")
    if "!!" in text or text.count("!") >= 3:
        hits.append("excessive exclamation marks")
    return hits


SMS_EMAIL_CHECKS = [
    ("Suspicious Link", "No suspicious links", _check_links),
    ("Urgent Language", "No urgent language", _check_urgent),
    ("Money / Credential Request", "No money or credential request", _check_money),
    ("Prize / Reward Claim", "No prize or reward claims", _check_prize),
    ("Account Threat", "No account threats", _check_threat),
]
NEWS_CHECKS = [
    ("Sensational Language", "Neutral tone", _check_sensational),
    ("Unverified Sourcing", "No unverified-source claims", _check_unverified),
    ("Share Pressure", "No pressure to share", _check_pressure),
    ("Shouting Style", "Calm writing style", _check_shouting),
]
CHECKS = {"sms": SMS_EMAIL_CHECKS, "email": SMS_EMAIL_CHECKS, "news": NEWS_CHECKS}


def run_checks(text: str, kind: str) -> tuple[list[dict], list[dict]]:
    """Return (indicators_triggered, reasons_for_ui).

    reasons_for_ui: [{"text": str, "ok": bool}] - one entry per check, passing or failing.
    """
    indicators, reasons = [], []
    for name, pass_text, fn in CHECKS[kind]:
        hits = fn(text)
        if hits:
            indicators.append({"name": name, "details": hits[:6]})
            reasons.append({"text": name, "ok": False})
        else:
            reasons.append({"text": pass_text, "ok": True})
    return indicators, reasons


def suspicious_keywords(text: str, kind: str, limit: int = 8) -> list[str]:
    patterns = [SENSATIONAL, UNVERIFIED, PRESSURE] if kind == "news" else [URGENT, MONEY, PRIZE, THREAT]
    words: list[str] = []
    for p in patterns:
        words += _matches(p, text)
    if NO_SHARE.search(text):  # "do not share your OTP" is a safety warning, not a red flag
        words = [w for w in words if w not in {"otp", "pin"}]
    seen, out = set(), []
    for w in words:
        if w not in seen:
            seen.add(w)
            out.append(w)
    return out[:limit]


# ------------------------------------------------------------------ risk
def risk_level(score: int) -> str:
    if score < 30:
        return "Low"
    if score < 60:
        return "Moderate"
    if score < 85:
        return "High"
    return "Very High"


def compute_risk(threat_prob: float, n_indicators: int) -> tuple[int, str]:
    """Blend model probability (80%) with rule-based indicators (up to +20)."""
    score = int(round(min(100.0, 0.8 * threat_prob * 100 + min(20, 6 * n_indicators))))
    return score, risk_level(score)


# ------------------------------------------------------------------ model explainability
def top_words(explainer_pipeline, text: str, n: int = 6) -> list[dict]:
    """Words in `text` that pushed a linear model towards the threat class."""
    try:
        vec = explainer_pipeline.named_steps["tfidf"]
        clf = explainer_pipeline.named_steps["clf"]
        X = vec.transform([text]).tocoo()
        names = vec.get_feature_names_out()
        coefs = clf.coef_[0]
    except Exception:
        return []
    contrib = [(names[j], float(v * coefs[j])) for j, v in zip(X.col, X.data) if v * coefs[j] > 0]
    contrib.sort(key=lambda t: t[1], reverse=True)
    return [{"word": w, "weight": round(c, 3)} for w, c in contrib[:n]]


def build_explanation(kind: str, is_threat: bool, indicators: list[dict]) -> str:
    names = ", ".join(i["name"].lower() for i in indicators)
    what = {"news": "fake or misleading news", "sms": "spam SMS", "email": "phishing emails"}[kind]
    if is_threat and indicators:
        return f"This content contains patterns commonly associated with {what}: {names}."
    if is_threat:
        return f"The model found wording patterns similar to {what}, even though no single red flag stood out."
    text = "No strong red flags were found."
    if indicators:
        text += f" Minor signals noticed: {names}."
    if kind == "news":
        text += (" Note: this checks writing patterns, not facts. Always verify important claims with a trusted source.")
    return text
