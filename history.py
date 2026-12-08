import streamlit as st

from src import db
from src.config import CONTENT_TYPES
from src.ui import page_header, require_login

user = require_login()
page_header("Analysis History", "Everything you have analysed, newest first.", "🕘")

c1, c2, c3 = st.columns([1, 1, 2])
kind = c1.selectbox("Type", ["all"] + list(CONTENT_TYPES), format_func=lambda k: "All types" if k == "all" else CONTENT_TYPES[k]["title"])
outcome = c2.selectbox("Result", ["all", "threat", "safe"], format_func=lambda k: {"all": "All results", "threat": "Threats only", "safe": "Safe only"}[k])
search = c3.text_input("Search text")

df = db.get_history(user["id"], kind, outcome, search or None)
if df.empty:
    st.info("No matching history yet.")
else:
    view = df.assign(
        Date=df["created_at"].dt.strftime("%d %b %Y, %H:%M"),
        Type=df["content_type"].str.upper(),
        Result=df["result_label"],
        Risk=df["risk_level"],
        Score=df["risk_score"],
        Text=df["input_snippet"].str.slice(0, 120),
    )[["Date", "Type", "Result", "Risk", "Score", "Text"]]
    st.dataframe(view, use_container_width=True, hide_index=True)
    c1, c2 = st.columns([1, 5])
    c1.download_button("Download CSV", view.to_csv(index=False).encode(), "truthlens_history.csv", "text/csv")
    with c2.popover("Clear all history"):
        st.warning("This permanently deletes all of your saved analyses.")
        if st.button("Yes, delete everything", type="primary"):
            db.clear_history(user["id"])
            st.rerun()
