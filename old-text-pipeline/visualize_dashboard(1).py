# =========================================================
# visualize_dashboard.py  (FINAL – PLOTLY GAUGE)
# =========================================================

import streamlit as st
from insight_pipeline import get_llm_output
from visualization_utils import (
    render_all_visualizations,
    render_sentiment_gauge   # ✅ Plotly gauge
)

# =========================================================
# PAGE CONFIG
# =========================================================
st.set_page_config(
    page_title="LLM Insights Dashboard",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# =========================================================
# SESSION STATE
# =========================================================
if "analysis_result" not in st.session_state:
    st.session_state.analysis_result = None

# =========================================================
# GLOBAL CSS — RICH UI + PURPLE BUTTON
# =========================================================
st.markdown("""
<style>
/* ===== Purple Primary Button ===== */
.stButton > button {
    background: linear-gradient(135deg, #6366f1, #8b5cf6) !important;
    color: white !important;
    font-weight: 700 !important;
    font-size: 1.1rem !important;
    padding: 0.85rem 1.8rem !important;
    border-radius: 14px !important;
    border: none !important;
    box-shadow: 0 12px 35px rgba(99,102,241,0.45) !important;
}
.stButton > button:hover {
    transform: translateY(-2px);
    box-shadow: 0 18px 45px rgba(139,92,246,0.6) !important;
}

/* ===== Theme ===== */
:root {
    --bg-dark:#020617;
    --bg-light:#1e293b;
    --primary:#6366f1;
    --text-main:#e5e7eb;
    --text-muted:#94a3b8;
    --border:rgba(148,163,184,0.25);
}
.stApp {
    background: radial-gradient(circle at top, var(--bg-light), var(--bg-dark) 65%);
}
.main {
    max-width:1150px;
    margin:auto;
    padding:3rem 2rem;
}
.title {
    text-align:center;
    font-size:2.9rem;
    font-weight:800;
    color:var(--text-main);
}
.subtitle {
    text-align:center;
    color:var(--text-muted);
    margin-bottom:3rem;
}
.section {
    text-align:center;
    font-size:2.1rem;
    font-weight:800;
    color:var(--primary);
    margin:3rem 0 2rem;
}
.card {
    background:rgba(30,41,59,0.72);
    border:1px solid var(--border);
    border-radius:18px;
    padding:2rem;
    margin-bottom:2rem;
}
textarea {
    font-size:1.05rem !important;
}
</style>
""", unsafe_allow_html=True)

# =========================================================
# LAYOUT
# =========================================================
st.markdown('<div class="main">', unsafe_allow_html=True)
st.markdown('<div class="title">📊 LLM Insights Dashboard</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle">AI-powered structured text analysis</div>', unsafe_allow_html=True)

# =========================================================
# INPUT
# =========================================================
input_type = st.selectbox(
    "INPUT TYPE",
    ["Text", "Code", "Social Links", "Excel"],
)

st.markdown('<div class="card">', unsafe_allow_html=True)
text = st.text_area("Enter input", height=260)
st.markdown('</div>', unsafe_allow_html=True)

if st.button("✨ Generate Insights"):
    if not text.strip():
        st.warning("Please enter text.")
        st.stop()

    with st.spinner("Analyzing..."):
        st.session_state.analysis_result = get_llm_output(text)

    st.success("Analysis completed successfully.")

# =========================================================
# RESULTS
# =========================================================
if st.session_state.analysis_result:
    data = st.session_state.analysis_result

    sentiment = data.get("sentiment", {})
    score = float(sentiment.get("sentiment_score", 0.0))
    confidence = float(sentiment.get("sentiment_confidence", 0.0))

    # ---------------- SUMMARY ----------------
    st.markdown('<div class="section">📝 Summary</div>', unsafe_allow_html=True)

    st.markdown(f"""
    <div class="card">
        <div style="font-size:1.4rem;font-weight:700;text-align:center;color:#e5e7eb;">
            {data["summary"]["short_summary"]}
        </div>
        <div style="text-align:center;margin-top:1rem;color:#94a3b8;">
            Confidence Score: <b>{confidence:.2f}</b>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ---------------- SENTIMENT GAUGE (PLOTLY) ----------------
    st.markdown('<div class="section">🎯 Sentiment</div>', unsafe_allow_html=True)
    render_sentiment_gauge(score)

    # ---------------- DETAILS ----------------
    if data["summary"]["detailed_summary"]:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown(data["summary"]["detailed_summary"])
        st.markdown('</div>', unsafe_allow_html=True)

    # ---------------- VISUALS ----------------
    st.markdown('<div class="section">📊 Visual Insights</div>', unsafe_allow_html=True)
    render_all_visualizations(data)

st.markdown('</div>', unsafe_allow_html=True)

