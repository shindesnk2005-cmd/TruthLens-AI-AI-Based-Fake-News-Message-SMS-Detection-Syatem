import pandas as pd
import streamlit as st

from src.config import CONTENT_TYPES, MAX_BATCH_ROWS
from src.predict import ModelNotTrainedError, predict
from src.ui import page_header, require_login

require_login()
page_header("Batch Mode", f"Upload a CSV with a `text` column (up to {MAX_BATCH_ROWS} rows) and get results in bulk.", "📦")

kind = st.selectbox("Content type", list(CONTENT_TYPES), format_func=lambda k: CONTENT_TYPES[k]["title"])
up = st.file_uploader("CSV file", type=["csv"])

if up is not None:
    try:
        df = pd.read_csv(up, encoding="latin-1")
    except Exception:
        st.error("Could not read this CSV.")
        st.stop()
    col = next((c for c in df.columns if c.strip().lower() in ("text", "message", "body", "content")), None)
    if col is None:
        st.error(f"No text column found. Columns present: {list(df.columns)}. Rename one to `text`.")
        st.stop()
    if len(df) > MAX_BATCH_ROWS:
        st.warning(f"Only the first {MAX_BATCH_ROWS} rows will be analysed.")
        df = df.head(MAX_BATCH_ROWS)

    if st.button("Run batch analysis", type="primary"):
        rows, bar = [], st.progress(0.0)
        for i, t in enumerate(df[col].astype(str)):
            try:
                r = predict(t, kind)
                rows.append({"text": t[:150], "result": r["label"], "threat_probability": round(r["threat_prob"], 3),
                             "risk_score": r["risk_score"], "risk_level": r["risk_level"]})
            except ModelNotTrainedError as e:
                st.error(str(e))
                st.stop()
            except ValueError:
                rows.append({"text": t[:150], "result": "Skipped (too short)", "threat_probability": None,
                             "risk_score": None, "risk_level": None})
            bar.progress((i + 1) / len(df))
        out = pd.DataFrame(rows)
        st.dataframe(out, use_container_width=True)
        st.download_button("Download results (CSV)", out.to_csv(index=False).encode(), "truthlens_batch_results.csv",
                           "text/csv")
