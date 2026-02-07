# =========================================================
# visualize_dashboard.py  (CORRECTED - MATCHING IMAGE)
# =========================================================

import streamlit as st
from insight_pipeline import get_llm_output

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
# GLOBAL CSS — ONE PAGE LAYOUT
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
    max-width:1600px;
    margin:auto;
    padding:1.5rem 1rem;
}
.title {
    text-align:center;
    font-size:2.2rem;
    font-weight:800;
    color:var(--text-main);
    margin-bottom:0.5rem;
}
.subtitle {
    text-align:center;
    color:var(--text-muted);
    margin-bottom:1.5rem;
    font-size:0.95rem;
}
.card {
    background:rgba(30,41,59,0.72);
    border:1px solid var(--border);
    border-radius:18px;
    padding:1.5rem;
    margin-bottom:1rem;
    height:100%;
}
.summary-card {
    background:rgba(30,41,59,0.72);
    border:1px solid var(--border);
    border-radius:18px;
    padding:1.5rem;
    margin-bottom:1rem;
}
.summary-positive {
    border-left: 5px solid #22c55e;
}
.summary-negative {
    border-left: 5px solid #ef4444;
}
.summary-neutral {
    border-left: 5px solid #6366f1;
}
.badges-container {
    display: flex;
    gap: 0.75rem;
    margin-bottom: 1rem;
    flex-wrap: wrap;
}
.badge {
    padding: 0.4rem 1rem;
    border-radius: 20px;
    font-size: 0.8rem;
    font-weight: 600;
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    white-space: nowrap;
}
.badge-type {
    background: linear-gradient(135deg, #3b82f6, #2563eb);
    color: white;
}
.badge-tone {
    background: linear-gradient(135deg, #8b5cf6, #7c3aed);
    color: white;
}
.badge-emoji {
    background: linear-gradient(135deg, #f59e0b, #d97706);
    color: white;
}
.legend {
    display: flex;
    justify-content: center;
    gap: 2rem;
    margin-top: 1rem;
    padding: 0.75rem;
    background: rgba(15, 23, 42, 0.5);
    border-radius: 10px;
}
.legend-item {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    font-size: 0.85rem;
    color: #e5e7eb;
}
.legend-color {
    width: 18px;
    height: 18px;
    border-radius: 4px;
}
textarea {
    font-size:1.05rem !important;
}
/* Compact spacing */
.stMarkdown h3 {
    margin-top: 0.5rem !important;
    margin-bottom: 0.5rem !important;
}
</style>
""", unsafe_allow_html=True)

# =========================================================
# LAYOUT
# =========================================================
st.markdown('<div class="title">LLM Insights Dashboard</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle">AI-powered structured text analysis with context understanding</div>', unsafe_allow_html=True)

# =========================================================
# INPUT SECTION - COMPACT
# =========================================================
col_input1, col_input2 = st.columns([1, 3])

with col_input1:
    input_type = st.selectbox(
        "INPUT TYPE",
        ["Text", "Code", "Social Links", "Excel"],
    )

with col_input2:
    text = st.text_area("Enter input", height=120, label_visibility="collapsed", placeholder="Enter your text here...")

if st.button("Generate Insights"):
    if not text.strip():
        st.warning("Please enter text.")
        st.stop()

    with st.spinner("Analyzing..."):
        st.session_state.analysis_result = get_llm_output(text)

    st.success("Analysis completed successfully.")

# =========================================================
# RESULTS - ONE PAGE GRID LAYOUT
# =========================================================
if st.session_state.analysis_result:
    data = st.session_state.analysis_result

    sentiment = data.get("sentiment", {})
    score = float(sentiment.get("sentiment_score", 0.0))
    confidence = float(sentiment.get("sentiment_confidence", 0.0))
    sentiment_label = sentiment.get("sentiment", "neutral")

    # Get metadata
    metadata = data.get("metadata", {})
    text_type_info = metadata.get("text_type", {})
    tone_info = metadata.get("tone", {})
    emoji_info = metadata.get("emoji_analysis", {})

    # Determine color class based on sentiment
    if score > 0.2:
        color_class = "summary-positive"
        text_color = "#22c55e"
    elif score < -0.2:
        color_class = "summary-negative"
        text_color = "#ef4444"
    else:
        color_class = "summary-neutral"
        text_color = "#6366f1"

    # ============ SUMMARY SECTION (MATCHING IMAGE LAYOUT) ============
    st.markdown(f'<div class="summary-card {color_class}">', unsafe_allow_html=True)
    
    # Badges on the same line as summary
    badges_html = '<div class="badges-container">'
    
    # Text Type Badge
    if text_type_info:
        primary_type = text_type_info.get("primary_type", "General")
        type_confidence = text_type_info.get("confidence", "medium")
        badges_html += f'<div class="badge badge-type">📝 {primary_type} ({type_confidence} confidence)</div>'
    
    # Tone Badge
    if tone_info:
        formality = tone_info.get("formality", "neutral").capitalize()
        emotional_tone = tone_info.get("primary_emotional_tone", "neutral").capitalize()
        tone_strength = tone_info.get("tone_strength", "neutral")
        badges_html += f'<div class="badge badge-tone">💬 {formality} | {emotional_tone} ({tone_strength})</div>'
    
    # Emoji Badge
    if emoji_info and emoji_info.get("has_emojis"):
        emoji_count = emoji_info.get("emoji_count", 0)
        emoji_sentiment = emoji_info.get("emoji_sentiment", "neutral").capitalize()
        badges_html += f'<div class="badge badge-emoji">😊 {emoji_count} Emojis | {emoji_sentiment}</div>'
    
    badges_html += '</div>'
    
    st.markdown(badges_html, unsafe_allow_html=True)
    
    # Short Summary (Large colored text)
    short_summary = data['summary']['short_summary']
    st.markdown(
        f"<div style='font-size:1.5rem;font-weight:700;color:{text_color};margin:0.5rem 0 1rem;line-height:1.4;'>"
        f"{short_summary}"
        f"</div>",
        unsafe_allow_html=True
    )
    
    # Detailed Summary (Gray text)
    detailed_summary = data['summary']['detailed_summary']
    st.markdown(
        f"<div style='color:#94a3b8;font-size:1rem;line-height:1.6;'>"
        f"{detailed_summary}"
        f"</div>",
        unsafe_allow_html=True
    )
    
    # Confidence Score (Centered, white)
    st.markdown(
        f"<div style='text-align:center;margin-top:1.25rem;color:#ffffff;font-weight:600;font-size:1.05rem;'>"
        f"Confidence Score: {confidence:.2f}"
        f"</div>",
        unsafe_allow_html=True
    )
    
    # Sentiment Legend
    st.markdown("""
    <div class="legend">
      <div class="legend-item">
        <div class="legend-color" style="background:#ef4444;"></div>
        <span>Negative</span>
      </div>
      <div class="legend-item">
        <div class="legend-color" style="background:#6366f1;"></div>
        <span>Neutral</span>
      </div>
      <div class="legend-item">
        <div class="legend-color" style="background:#22c55e;"></div>
        <span>Positive</span>
      </div>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown('</div>', unsafe_allow_html=True)

    # ============ ROW 2: TWO COLUMNS - SENTIMENT WORDS & ENTITY DISTRIBUTION ============
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        from visualization_utils import render_top_sentiment_words
        render_top_sentiment_words(
            sentiment.get("sentiment_words", []),
            sentiment.get("sentiment_score", 0.0)
        )
        st.markdown('</div>', unsafe_allow_html=True)
    
    with col2:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        from visualization_utils import render_entity_distribution
        render_entity_distribution(
            data.get("entity_counts", {}),
            data.get("entities", {})
        )
        st.markdown('</div>', unsafe_allow_html=True)

    # ============ ROW 3: TWO COLUMNS - CONCEPT GRAPH & WORD CLOUD ============
    col3, col4 = st.columns([1, 1])
    
    with col3:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        from visualization_utils import render_concept_graph
        render_concept_graph(
            data.get("entities", {}),
            data.get("entity_counts", {})
        )
        st.markdown('</div>', unsafe_allow_html=True)
    
    with col4:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        from visualization_utils import render_wordcloud
        text_for_cloud = (
            data.get("summary", {}).get("short_summary", "") + " " +
            data.get("summary", {}).get("detailed_summary", "")
        )
        render_wordcloud(text_for_cloud)
        st.markdown('</div>', unsafe_allow_html=True)

    # ============ ROW 4: CLAIMS TABLE (IF EXISTS AND VALID) ============
    claims = data.get("claims", [])
    if claims:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        from visualization_utils import render_claims_table
        render_claims_table(claims)
        st.markdown('</div>', unsafe_allow_html=True)
