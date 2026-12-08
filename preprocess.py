"""Text cleaning and TF-IDF vectorizer factory (shared by training and inference)."""
from __future__ import annotations

import re

from sklearn.feature_extraction.text import TfidfVectorizer

URL_RE = re.compile(r"(?:https?://|www\.)\S+", re.I)
EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
LONGNUM_RE = re.compile(r"\d{5,}")
WS_RE = re.compile(r"\s+")

# Keep symbols that are strong spam/phishing signals (! $ ₹ £ € %) as tokens.
TOKEN_PATTERN = r"(?u)\b\w\w+\b|[!$₹£€%]"


def clean_text(text) -> str:
    """Lowercase and normalise URLs, e-mail addresses and long numbers.

    This function is pickled inside the saved models, so keep its name and
    module path (`src.preprocess.clean_text`) stable.
    """
    if text is None:
        return ""
    if not isinstance(text, str):
        text = str(text)
    text = text.lower()
    text = URL_RE.sub(" urltoken ", text)
    text = EMAIL_RE.sub(" emailtoken ", text)
    text = LONGNUM_RE.sub(" longnum ", text)
    return WS_RE.sub(" ", text).strip()


def make_vectorizer(kind: str) -> TfidfVectorizer:
    is_news = kind == "news"
    return TfidfVectorizer(
        preprocessor=clean_text,
        token_pattern=TOKEN_PATTERN,
        ngram_range=(1, 2),
        sublinear_tf=True,
        min_df=2 if is_news else 1,
        max_df=0.95,
        max_features=50_000 if is_news else 20_000,
    )
