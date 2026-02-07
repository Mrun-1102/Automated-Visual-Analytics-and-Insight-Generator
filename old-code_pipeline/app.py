import sys
from pathlib import Path
import streamlit as st
from streamlit_echarts import st_echarts

# =========================
# 🔥 FIX PYTHON PATH (CRITICAL)
# =========================
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

# =========================
# Internal imports
# =========================
from code_pipeline.run_pipeline import (
    run_pipeline_from_string,
    run_pipeline_from_file,
    run_pipeline_from_github,   # 🔥 ADD ONLY THIS
)
from code_pipeline.stage6_ui.queries import (
    get_function_calls,
    get_network_graph,
    overview,
    high_risk_functions,
    medium_risk_functions,
    dependency_hotspots,
    all_functions,
    get_file_metrics,
)
from code_pipeline.stage6_ui.utils import build_tree

# =========================
# Page config
# =========================
st.set_page_config(page_title="AI Code Insight Engine", layout="wide")
st.title("🧠 AI Code Insight Engine")

# =========================
# 📥 USER INPUT
# =========================
st.subheader("📥 Provide Python Code")

tab1, tab2, tab3 = st.tabs(
    ["✍ Paste Code", "📂 Upload File", "🌐 GitHub Repository"]
)

# ---------- Paste Code ----------
with tab1:
    code_input = st.text_area("Paste your Python code here", height=300)
    if st.button("Analyze Pasted Code"):
        with st.spinner("Running analysis pipeline..."):
            result = run_pipeline_from_string(code_input)
        if result.get("status") == "cached":
            st.info("♻️ Cached result used")
        elif "error" in result:
            st.error(result["error"])
        else:
            st.success("✅ Code analyzed successfully")

# ---------- Upload File ----------
with tab2:
    uploaded_file = st.file_uploader("Upload a Python file", type=["py"])
    if uploaded_file:
        temp_path = ROOT / "temp_input.py"
        temp_path.write_text(uploaded_file.read().decode("utf-8"))
        with st.spinner("Running analysis pipeline..."):
            result = run_pipeline_from_file(str(temp_path))
        if result.get("status") == "cached":
            st.info("♻️ Cached result used")
        elif "error" in result:
            st.error(result["error"])
        else:
            st.success("✅ File analyzed successfully")

# ---------- GitHub Repository (🔥 NEW TAB ONLY) ----------
with tab3:
    repo_url = st.text_input(
        "Enter GitHub repository URL",
        placeholder="https://github.com/username/repository"
    )
    if st.button("Analyze GitHub Repository"):
        if not repo_url.strip():
            st.warning("Please enter a valid GitHub repository URL")
        else:
            with st.spinner("Cloning repository and analyzing code..."):
                result = run_pipeline_from_github(repo_url)
            if result.get("status") == "cached":
                st.info("♻️ Cached result used")
            elif "error" in result:
                st.error(result["error"])
            else:
                st.success("✅ Repository analyzed successfully")

st.divider()

# =========================
# 📊 Overview
# =========================
stats = overview()
c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Functions", stats["functions"])
c2.metric("High Risk", stats["high_risk"])
c3.metric("Medium Risk", stats["medium_risk"])
c4.metric("Unknown Complexity", stats["unknown_complexity"])
st.divider()

# =========================
# 📄 File Metrics (COUNTS)
# =========================
st.subheader("📄 File Variables & Imports")
file_metrics = get_file_metrics()
m1, m2, m3, m4 = st.columns(4)
m1.metric("Imported Libraries", file_metrics["import_count"])
m2.metric("Global Variables", file_metrics["global_var_count"])
m3.metric("Local Variables", file_metrics["local_var_count"])
m4.metric("System Variables", file_metrics["system_var_count"])
st.divider()

# =========================
# 📄 File Metrics (LISTS)
# =========================
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.markdown("### 📦 Imported Libraries")
    st.code("\n".join(file_metrics["imports"]) if file_metrics["imports"] else "None")
with col2:
    st.markdown("### 🌍 Global Variables")
    st.code("\n".join(file_metrics["global_vars"]) if file_metrics["global_vars"] else "None")
with col3:
    st.markdown("### 🔧 Local Variables")
    st.code("\n".join(file_metrics["local_vars"]) if file_metrics["local_vars"] else "None")
with col4:
    st.markdown("### 🧩 System Variables")
    st.code("\n".join(file_metrics["system_vars"]) if file_metrics["system_vars"] else "None")
st.divider()

# =========================
# 🌳 Function Call Tree
# =========================
st.subheader("🌳 Function Call Tree")
edges = get_function_calls()
high = high_risk_functions()
medium = medium_risk_functions()
high_names = {f["name"] for f in high}
medium_names = {f["name"] for f in medium}
tree_data = build_tree(edges, high_names, medium_names)

st_echarts(
    {
        "backgroundColor": "#0f172a",
        "series": [
            {
                "type": "tree",
                "data": [tree_data],
                "expandAndCollapse": True,
                "initialTreeDepth": 1,
                "symbolSize": 14,
                "animationDurationUpdate": 700,
                "label": {
                    "position": "left",
                    "fontSize": 16,
                    "color": "#ffffff",
                },
                "leaves": {
                    "label": {
                        "position": "right",
                        "fontSize": 16,
                        "color": "#ffffff",
                    }
                },
                "emphasis": {
                    "focus": "descendant",
                    "label": {
                        "fontSize": 18,
                        "color": "#ffffff",
                    }
                },
            }
        ],
    },
    height="700px",
)
st.divider()

# =========================
# 🕸️ Function Call Network
# =========================
st.subheader("🕸️ Function Call Network")
graph = get_network_graph()

def node_color(risk):
    return {
        "high": "#ef4444",
        "medium": "#eab308",
        "low": "#22c55e",
    }.get(risk, "#64748b")

nodes = [
    {
        "id": n["id"],
        "name": n["name"],
        "symbolSize": 44 if n.get("risk_level") == "high" else 34,
        "itemStyle": {"color": node_color(n.get("risk_level"))},
        "label": {
            "show": True,
            "color": "#ffffff",
            "fontSize": 16,
            "fontWeight": "bold",
            "position": "right",
        },
        "emphasis": {
            "label": {
                "fontSize": 18,
                "color": "#ffffff",
            }
        },
    }
    for n in graph["nodes"]
]

links = [
    {
        "source": e["source"],
        "target": e["target"],
        "lineStyle": {
            "color": "rgba(255,255,255,0.35)",
            "width": 1.5,
        },
    }
    for e in graph["edges"]
]

st_echarts(
    {
        "backgroundColor": "#020617",
        "series": [
            {
                "type": "graph",
                "layout": "force",
                "roam": True,
                "data": nodes,
                "links": links,
                "force": {
                    "repulsion": 400,
                    "edgeLength": 120,
                    "gravity": 0.08,
                },
                "focusNodeAdjacency": True,
                "emphasis": {"scale": True},
            }
        ],
    },
    height="750px",
)
st.divider()

# =========================
# 🔥 Dependency Hotspots
# =========================
st.subheader("🔥 Dependency Hotspots")
hotspots = dependency_hotspots()
st.bar_chart(hotspots, x="name", y="fan_in")
st.divider()

# =========================
# 🔍 Function Explorer
# =========================
st.subheader("🔍 Function Explorer")
functions = [f["name"] for f in all_functions()]
selected = st.selectbox("Select a function", functions)
if selected:
    match = [f for f in high if f["name"] == selected]
    if match:
        st.error("⚠️ High Risk Function")
        st.write("**Risks:**", match[0]["risks"])
        st.write("**Responsibility:**", match[0]["responsibility"])
    else:
        st.success("✅ No high risk detected")

