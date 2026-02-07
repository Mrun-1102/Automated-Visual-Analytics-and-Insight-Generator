import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from wordcloud import WordCloud
import matplotlib.pyplot as plt
import networkx as nx

TEXT = "#e5e7eb"

# =========================================================
# 🔘 SENTIMENT GAUGE — PLOTLY (DYNAMIC BAR COLOR FIX)
# =========================================================
def render_sentiment_gauge(score: float):
    # Safety clamp
    try:
        score = float(score)
    except:
        score = 0.0

    score = max(-1.0, min(1.0, score))

    # 🔥 ONLY CHANGE: dynamic needle/bar color
    if score > 0.2:
        bar_color = "#22c55e"   # green
    elif score < -0.2:
        bar_color = "#ef4444"   # red
    else:
        bar_color = "#6366f1"   # neutral purple

    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=score,
        number={
            "font": {"size": 42, "color": TEXT},
            "valueformat": ".2f"
        },
        gauge={
            "axis": {"range": [-1, 1]},
            "bar": {"color": bar_color},   # ✅ FIX HERE
            "steps": [
                {"range": [-1, -0.35], "color": "#ef4444"},
                {"range": [-0.35, -0.1], "color": "#f97316"},
                {"range": [-0.1, 0.1], "color": "#6366f1"},
                {"range": [0.1, 0.35], "color": "#84cc16"},
                {"range": [0.35, 1], "color": "#22c55e"},
            ],
        }
    ))

    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"color": TEXT},
        height=320,
        margin=dict(t=20, b=20, l=20, r=20)
    )

    st.plotly_chart(fig, use_container_width=True)


# =========================================================
# 📊 ENTITY DISTRIBUTION
# =========================================================
def render_entity_distribution(entity_counts: dict):
    st.markdown("### 📊 Entity Distribution")

    data = {k: v for k, v in entity_counts.items() if v > 0}
    if not data:
        st.info("No entities extracted.")
        return

    df = pd.DataFrame({
        "Entity": list(data.keys()),
        "Count": list(data.values())
    })

    fig = px.bar(
        df,
        x="Entity",
        y="Count",
        text="Count"
    )

    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=TEXT)
    )

    st.plotly_chart(fig, use_container_width=True)


# =========================================================
# 🧠 CONCEPT GRAPH
# =========================================================
def render_concept_graph(concepts):
    st.markdown("### 🧠 Concept Graph")

    names = []
    for c in concepts:
        if isinstance(c, str):
            names.append(c)
        elif isinstance(c, dict):
            names.append(c.get("name", ""))

    names = [n for n in names if n]

    if len(names) < 2:
        st.info("Not enough concepts to build graph.")
        return

    G = nx.Graph()
    for n in names:
        G.add_node(n)

    for i in range(len(names) - 1):
        G.add_edge(names[i], names[i + 1])

    pos = nx.spring_layout(G, seed=42)

    fig = go.Figure()

    for e in G.edges():
        fig.add_trace(go.Scatter(
            x=[pos[e[0]][0], pos[e[1]][0]],
            y=[pos[e[0]][1], pos[e[1]][1]],
            mode="lines",
            line=dict(color="#94a3b8", width=2),
            hoverinfo="none"
        ))

    fig.add_trace(go.Scatter(
        x=[pos[n][0] for n in G.nodes()],
        y=[pos[n][1] for n in G.nodes()],
        text=list(G.nodes()),
        mode="markers+text",
        marker=dict(
            size=42,
            color="#6366f1",
            line=dict(color="#e5e7eb", width=3)
        ),
        textfont=dict(color=TEXT),
        textposition="bottom center"
    ))

    fig.update_layout(
        showlegend=False,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=20, r=20, t=20, b=20),
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False)
    )

    st.plotly_chart(fig, use_container_width=True)


# =========================================================
# 💬 CLAIMS TABLE
# =========================================================
def render_claims_table(claims):
    st.markdown("### 💬 Extracted Claims")

    if not claims:
        st.info("No claims extracted.")
        return

    safe_claims = []
    for c in claims:
        if isinstance(c, dict):
            c.setdefault("confidence_score", 0.5)
            safe_claims.append(c)

    df = pd.DataFrame(safe_claims)
    st.dataframe(df, use_container_width=True)


# =========================================================
# ☁️ WORD CLOUD
# =========================================================
def render_wordcloud(text):
    st.markdown("### ☁️ Word Cloud")

    if not text or not text.strip():
        st.info("No text available for word cloud.")
        return

    words = text.split()
    if len(words) < 10:
        text = " ".join(words * 5)

    wc = WordCloud(
        width=1200,
        height=450,
        background_color="#020617",
        colormap="Greys"
    ).generate(text)

    fig, ax = plt.subplots(figsize=(14, 5))
    ax.imshow(wc, interpolation="bilinear")
    ax.axis("off")
    st.pyplot(fig)


# =========================================================
# 🎯 MASTER RENDER
# =========================================================
def render_all_visualizations(data: dict):
    render_entity_distribution(data.get("entity_counts", {}))
    render_concept_graph(data.get("entities", {}).get("concepts", []))
    render_claims_table(data.get("claims", []))

    text = (
        data.get("summary", {}).get("short_summary", "") + " " +
        data.get("summary", {}).get("detailed_summary", "")
    )
    render_wordcloud(text)
