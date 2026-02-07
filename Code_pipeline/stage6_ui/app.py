import sys
from pathlib import Path
import streamlit as st
from streamlit_echarts import st_echarts
import pandas as pd

# =========================================================
# PATH FIX
# =========================================================
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

# =========================================================
# INTERNAL IMPORTS
# =========================================================
from code_pipeline.run_pipeline import (
    run_pipeline_from_string,
    run_pipeline_from_file,
    run_pipeline_from_github,
)

from code_pipeline.stage6_ui.queries import (
    overview,
    get_function_calls,
    get_network_graph,
    dependency_hotspots,
    high_risk_functions,
    medium_risk_functions,
    all_functions,
    get_file_metrics,
    get_function_details,
    search_functions,
)

from code_pipeline.stage6_ui.utils import build_tree

# Import chat agent
from code_pipeline.chat_agent import (
    chat_with_project,
    why_is_risky,
    which_file_to_refactor
)

# =========================================================
# PAGE CONFIG
# =========================================================
st.set_page_config(
    page_title="AI Code Insight Engine",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# =========================================================
# PROFESSIONAL UI STYLES (NO EMOJIS)
# =========================================================
st.markdown("""
<style>
/* Modern gradient background */
body {
    background: linear-gradient(135deg, #0f172a 0%, #1e293b 50%, #0f172a 100%);
    color: #e5e7eb;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 4rem;
    max-width: 1400px;
}

/* Typography */
h1 {
    background: linear-gradient(135deg, #60a5fa 0%, #a78bfa 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    font-weight: 800 !important;
    font-size: 2.5rem !important;
    margin-bottom: 0.5rem !important;
}

h2, h3 {
    color: #c7d2fe !important;
    font-weight: 700;
}

/* Metric cards with glassmorphism */
[data-testid="stMetricValue"] {
    background: linear-gradient(135deg, rgba(56, 189, 248, 0.1) 0%, rgba(139, 92, 246, 0.1) 100%);
    color: #38bdf8 !important;
    font-size: 32px !important;
    font-weight: 800 !important;
    padding: 0.5rem;
    border-radius: 8px;
    border: 1px solid rgba(56, 189, 248, 0.3);
}

[data-testid="stMetricLabel"] {
    color: #cbd5e1 !important;
    font-weight: 600 !important;
    font-size: 0.95rem !important;
}

/* Modern card design */
div[data-testid="stVerticalBlock"] > div[data-testid="stVerticalBlock"] {
    background: rgba(30, 41, 59, 0.5);
    backdrop-filter: blur(10px);
    border-radius: 12px;
    border: 1px solid rgba(148, 163, 184, 0.1);
    padding: 1.5rem;
    margin-bottom: 1rem;
}

/* Buttons */
.stButton > button {
    background: linear-gradient(135deg, #3b82f6 0%, #8b5cf6 100%);
    color: white;
    border: none;
    border-radius: 8px;
    padding: 0.6rem 1.5rem;
    font-weight: 600;
    transition: all 0.3s ease;
    box-shadow: 0 4px 15px rgba(59, 130, 246, 0.3);
}

.stButton > button:hover {
    transform: translateY(-2px);
    box-shadow: 0 6px 20px rgba(59, 130, 246, 0.4);
}

/* Input fields */
.stTextInput > div > div > input,
.stTextArea > div > div > textarea {
    background-color: rgba(15, 23, 42, 0.8) !important;
    border: 1px solid rgba(148, 163, 184, 0.3) !important;
    border-radius: 8px !important;
    color: #e5e7eb !important;
    font-size: 0.95rem !important;
}

.stTextInput > div > div > input:focus,
.stTextArea > div > div > textarea:focus {
    border-color: #60a5fa !important;
    box-shadow: 0 0 0 2px rgba(96, 165, 250, 0.2) !important;
}

/* Tabs */
.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
    background-color: rgba(15, 23, 42, 0.6);
    padding: 0.5rem;
    border-radius: 10px;
}

.stTabs [data-baseweb="tab"] {
    background-color: transparent;
    color: #94a3b8;
    border-radius: 6px;
    padding: 0.5rem 1rem;
    font-weight: 600;
}

.stTabs [aria-selected="true"] {
    background: linear-gradient(135deg, #3b82f6 0%, #8b5cf6 100%);
    color: white;
}

/* Chat message styling */
.chat-message {
    padding: 1.2rem;
    border-radius: 10px;
    margin-bottom: 1rem;
    border-left: 4px solid #38bdf8;
    background: linear-gradient(135deg, rgba(56, 189, 248, 0.15) 0%, rgba(139, 92, 246, 0.15) 100%);
    backdrop-filter: blur(10px);
}

.chat-question {
    padding: 1rem;
    border-radius: 10px;
    margin-bottom: 0.5rem;
    background: rgba(30, 41, 59, 0.6);
    border: 1px solid rgba(148, 163, 184, 0.2);
}

/* Status badges */
.status-badge {
    display: inline-block;
    padding: 0.25rem 0.75rem;
    border-radius: 12px;
    font-size: 0.85rem;
    font-weight: 600;
    margin-right: 0.5rem;
}

.badge-high {
    background-color: rgba(239, 68, 68, 0.2);
    color: #fca5a5;
    border: 1px solid rgba(239, 68, 68, 0.4);
}

.badge-medium {
    background-color: rgba(234, 179, 8, 0.2);
    color: #fde047;
    border: 1px solid rgba(234, 179, 8, 0.4);
}

.badge-low {
    background-color: rgba(34, 197, 94, 0.2);
    color: #86efac;
    border: 1px solid rgba(34, 197, 94, 0.4);
}

/* Dividers */
hr {
    border: none;
    height: 1px;
    background: linear-gradient(90deg, transparent, rgba(148, 163, 184, 0.3), transparent);
    margin: 2rem 0;
}

/* Code blocks */
code {
    background-color: rgba(15, 23, 42, 0.9) !important;
    color: #e5e7eb !important;
    padding: 0.2rem 0.4rem;
    border-radius: 4px;
    border: 1px solid rgba(148, 163, 184, 0.2);
}

/* Selectbox */
.stSelectbox > div > div {
    background-color: rgba(15, 23, 42, 0.8) !important;
    border: 1px solid rgba(148, 163, 184, 0.3) !important;
    border-radius: 8px !important;
}

/* Radio buttons */
.stRadio > div {
    background-color: rgba(30, 41, 59, 0.5);
    padding: 0.5rem;
    border-radius: 8px;
}

/* Success/Warning/Error messages */
.stSuccess, .stWarning, .stError, .stInfo {
    border-radius: 10px !important;
    border-left-width: 4px !important;
}
</style>
""", unsafe_allow_html=True)

# =========================================================
# HEADER
# =========================================================
st.markdown("""
<div style='text-align: center; margin-bottom: 2rem;'>
    <h1>AI Code Insight Engine</h1>
    <p style='color: #94a3b8; font-size: 1.1rem; margin-top: -0.5rem;'>
        Automated Visual Analytics and Risk Intelligence with AI Chat
    </p>
</div>
""", unsafe_allow_html=True)

# =========================================================
# INPUT SECTION
# =========================================================
st.subheader("Provide Python Code")

tab1, tab2, tab3 = st.tabs(["Paste Code", "Upload File", "GitHub Repository"])

with tab1:
    code_input = st.text_area("Paste Python code", height=220, placeholder="def example():\n    return 'Hello World'")
    if st.button("Analyze Code", key="analyze_paste", use_container_width=True):
        if not code_input.strip():
            st.error("Please enter some code to analyze")
        else:
            with st.spinner("Analyzing code..."):
                result = run_pipeline_from_string(code_input)
                if "error" in result:
                    st.error(f"Error: {result['error']}")
                else:
                    st.success("Analysis complete!")
                    st.rerun()

with tab2:
    uploaded = st.file_uploader("Upload .py file", type=["py"])
    if uploaded:
        temp = Path("temp_input.py")
        temp.write_text(uploaded.read().decode("utf-8"))
        with st.spinner("Analyzing file..."):
            result = run_pipeline_from_file(str(temp))
            if "error" in result:
                st.error(f"Error: {result['error']}")
            else:
                st.success("Analysis complete!")
                st.rerun()

with tab3:
    st.info("📌 **Enter the main repository URL** (not a file URL)\n\nExample: `https://github.com/username/repo-name`")
    
    repo_url = st.text_input(
        "Enter GitHub repository URL",
        placeholder="https://github.com/username/repository",
        help="Enter the main repository URL, not a specific file"
    )
    
    col1, col2 = st.columns(2)
    with col1:
        max_files = st.slider("Maximum files to analyze", 10, 100, 50, 5)
    with col2:
        timeout = st.slider("Clone timeout (seconds)", 60, 600, 300, 30, 
                           help="Increase if you have slow internet or large repos")
    
    if st.button("Analyze GitHub Repository", use_container_width=True):
        if not repo_url.strip():
            st.error("❌ Please enter a GitHub repository URL")
        elif "/blob/" in repo_url or "/tree/" in repo_url:
            st.error("❌ Please provide a **repository URL**, not a file URL\n\nExample: `https://github.com/user/repo`")
        else:
            with st.spinner(f"🔍 Cloning and analyzing repository (max {max_files} files, timeout: {timeout}s)..."):
                result = run_pipeline_from_github(repo_url, max_files=max_files, timeout=timeout)
                
                if "error" in result:
                    st.error(f"❌ {result['error']}")
                elif result.get("status") == "cached":
                    st.info("✅ Using cached analysis")
                    st.rerun()
                else:
                    st.success(f"✅ Analyzed {result.get('analyzed_files', 0)} files successfully!")
                    if result.get('failed_files', 0) > 0:
                        st.warning(f"⚠️ Skipped {result['failed_files']} files due to errors")
                    st.rerun()

st.divider()

# =========================================================
# CHECK IF DATA EXISTS
# =========================================================
stats = overview()
has_data = stats["functions"] > 0

if not has_data:
    st.warning("⚠️ **No code analyzed yet**. Please use one of the options above to analyze Python code.")
    st.stop()

# =========================================================
# SUMMARY - ALWAYS VISIBLE AT TOP
# =========================================================
st.subheader("Summary")

c1, c2, c3, c4 = st.columns(4)
with c1:
    st.metric("Total Functions", stats["functions"], help="Total number of functions analyzed")
with c2:
    st.metric("High Risk", stats["high_risk"], delta=f"-{stats['high_risk']}" if stats['high_risk'] > 0 else None, delta_color="inverse", help="Functions with high risk level")
with c3:
    st.metric("Medium Risk", stats["medium_risk"], help="Functions with medium risk level")
with c4:
    st.metric("Unknown Complexity", stats["unknown_complexity"], help="Functions with unknown complexity")

# Add risk distribution visualization
if stats["functions"] > 0:
    st.markdown("#### Risk Distribution")
    risk_chart_option = {
        "backgroundColor": "transparent",
        "tooltip": {"trigger": "item"},
        "legend": {
            "orient": "horizontal",
            "bottom": "0%",
            "textStyle": {"color": "#e5e7eb"}
        },
        "series": [
            {
                "name": "Risk Level",
                "type": "pie",
                "radius": ["40%", "70%"],
                "avoidLabelOverlap": False,
                "itemStyle": {
                    "borderRadius": 10,
                    "borderColor": "#0f172a",
                    "borderWidth": 2
                },
                "label": {
                    "show": True,
                    "formatter": "{b}: {c} ({d}%)",
                    "color": "#ffffff"
                },
                "emphasis": {
                    "label": {
                        "show": True,
                        "fontSize": 16,
                        "fontWeight": "bold"
                    }
                },
                "data": [
                    {"value": stats["high_risk"], "name": "High Risk", "itemStyle": {"color": "#ef4444"}},
                    {"value": stats["medium_risk"], "name": "Medium Risk", "itemStyle": {"color": "#eab308"}},
                    {"value": stats["low_risk"], "name": "Low Risk", "itemStyle": {"color": "#22c55e"}},
                ]
            }
        ]
    }
    st_echarts(risk_chart_option, height="300px")

st.divider()

# =========================================================
# FILE VARIABLES & IMPORTS - ALWAYS VISIBLE
# =========================================================
file_metrics = get_file_metrics()

st.subheader("File Variables and Imports")

m1, m2, m3, m4 = st.columns(4)
with m1:
    st.metric("Imported Libraries", file_metrics["import_count"], help="Number of imported libraries")
with m2:
    st.metric("Global Variables", file_metrics["global_var_count"], help="Number of global variables")
with m3:
    st.metric("Local Variables", file_metrics["local_var_count"], help="Number of local variables")
with m4:
    st.metric("System Variables", file_metrics["system_var_count"], help="Number of system variables")

# Expandable details
with st.expander("View Detailed Breakdown", expanded=False):
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown("**Imported Libraries**")
        if file_metrics["imports"]:
            for imp in file_metrics["imports"]:
                st.code(imp, language="python")
        else:
            st.write("None")
    
    with c2:
        st.markdown("**Global Variables**")
        if file_metrics["global_vars"]:
            for var in file_metrics["global_vars"]:
                st.code(var, language="python")
        else:
            st.write("None")
    
    with c3:
        st.markdown("**Local Variables**")
        if file_metrics["local_vars"]:
            for var in file_metrics["local_vars"]:
                st.code(var, language="python")
        else:
            st.write("None")
    
    with c4:
        st.markdown("**System Variables**")
        if file_metrics["system_vars"]:
            for var in file_metrics["system_vars"]:
                st.code(var, language="python")
        else:
            st.write("None")

st.divider()

# =========================================================
# FUNCTION CALL TREE - HORIZONTAL LAYOUT
# =========================================================
st.subheader("Function Call Tree")
st.caption("Hierarchical view of function dependencies (scroll and zoom enabled)")

edges = get_function_calls()

if not edges:
    st.info("No function call relationships detected. Add more code to see the call tree.")
else:
    high_risk = [f["name"] for f in high_risk_functions()]
    medium_risk = [f["name"] for f in medium_risk_functions()]
    
    tree_data = build_tree(
        [{"parent": e["parent"], "child": e["child"]} for e in edges],
        set(high_risk),
        set(medium_risk)
    )

    st_echarts(
        {
            "backgroundColor": "transparent",
            "tooltip": {
                "trigger": "item",
                "triggerOn": "mousemove",
                "backgroundColor": "rgba(15,23,42,0.95)",
                "borderColor": "#64748b",
                "borderWidth": 1,
                "textStyle": {"color": "#ffffff"}
            },
            "series": [
                {
                    "type": "tree",
                    "data": [tree_data],
                    "orient": "LR",
                    "layout": "orthogonal",
                    "roam": True,
                    "initialTreeDepth": -1,
                    "symbolSize": 14,
                    "expandAndCollapse": True,
                    "label": {
                        "position": "right",
                        "fontSize": 14,
                        "color": "#ffffff",
                        "backgroundColor": "rgba(15,23,42,0.85)",
                        "padding": [6, 10],
                        "borderRadius": 6,
                        "shadowBlur": 10,
                        "shadowColor": "rgba(0,0,0,0.3)"
                    },
                    "leaves": {
                        "label": {
                            "position": "right",
                            "fontSize": 13,
                            "color": "#ffffff",
                            "backgroundColor": "rgba(15,23,42,0.85)",
                            "padding": [4, 8],
                            "borderRadius": 6
                        }
                    },
                    "emphasis": {
                        "focus": "descendant",
                        "label": {
                            "fontSize": 16,
                            "fontWeight": "bold"
                        }
                    },
                    "lineStyle": {
                        "color": "rgba(148,163,184,0.5)",
                        "width": 2,
                        "curveness": 0.5
                    }
                }
            ]
        },
        height="800px"
    )

st.divider()

# =========================================================
# FUNCTION CALL NETWORK - ALWAYS VISIBLE
# =========================================================
st.subheader("Function Call Network")
st.caption("Interactive network graph showing function relationships")

graph = get_network_graph()

if "selected_node" not in st.session_state:
    st.session_state.selected_node = None

if not graph or not graph.get("nodes"):
    st.warning("Function call network not available. Analyze some code first.")
else:
    # Legend
    st.markdown("""
    <div style='display: flex; gap: 1rem; margin-bottom: 1rem; padding: 0.75rem; background: rgba(30,41,59,0.5); border-radius: 8px;'>
        <span style='color: #ef4444;'>● High Risk</span>
        <span style='color: #eab308;'>● Medium Risk</span>
        <span style='color: #22c55e;'>● Low Risk</span>
    </div>
    """, unsafe_allow_html=True)
    
    option = {
        "backgroundColor": "transparent",
        "tooltip": {
            "formatter": "{b}",
            "backgroundColor": "rgba(15,23,42,0.95)",
            "borderColor": "#64748b",
            "textStyle": {"color": "#ffffff"}
        },
        "series": [
            {
                "type": "graph",
                "layout": "force",
                "roam": True,
                "draggable": True,
                "label": {
                    "show": True,
                    "fontSize": 14,
                    "color": "#ffffff",
                    "fontWeight": "bold"
                },
                "emphasis": {
                    "focus": "adjacency",
                    "label": {
                        "fontSize": 18,
                        "color": "#ffffff"
                    },
                    "lineStyle": {
                        "width": 4
                    }
                },
                "data": [
                    {
                        "id": n["id"],
                        "name": n["name"],
                        "value": n["name"],
                        "symbolSize": 60 if n.get("risk_level") == "high"
                        else 45 if n.get("risk_level") == "medium"
                        else 35,
                        "itemStyle": {
                            "color": "#ef4444" if n.get("risk_level") == "high"
                            else "#eab308" if n.get("risk_level") == "medium"
                            else "#22c55e",
                            "borderColor": "#ffffff",
                            "borderWidth": 2,
                            "shadowBlur": 10,
                            "shadowColor": "rgba(0,0,0,0.3)"
                        }
                    }
                    for n in graph["nodes"]
                ],
                "links": [
                    {
                        "source": link["source"],
                        "target": link["target"],
                        "lineStyle": {
                            "color": "rgba(148,163,184,0.4)",
                            "curveness": 0.2
                        }
                    }
                    for link in graph["edges"]
                ],
                "force": {
                    "repulsion": 600,
                    "edgeLength": 150,
                    "gravity": 0.1,
                    "friction": 0.6
                }
            }
        ]
    }

    selected = st_echarts(
        option,
        height="700px",
        key="network_graph",
        events={
            "click": "function(params){ return params.data.name; }"
        }
    )

    if selected:
        st.session_state.selected_node = selected

# =========================================================
# SELECTED NODE DETAILS
# =========================================================
if st.session_state.selected_node:
    st.markdown("---")
    st.subheader("Selected Function Details")

    fn = st.session_state.selected_node
    fn_details = get_function_details(fn)
    
    if fn_details:
        risk_level = fn_details.get("risk_level", "low")
        
        # Risk badge
        if risk_level == "high":
            st.markdown(f"<h3>{fn} <span class='status-badge badge-high'>HIGH RISK</span></h3>", unsafe_allow_html=True)
        elif risk_level == "medium":
            st.markdown(f"<h3>{fn} <span class='status-badge badge-medium'>MEDIUM RISK</span></h3>", unsafe_allow_html=True)
        else:
            st.markdown(f"<h3>{fn} <span class='status-badge badge-low'>LOW RISK</span></h3>", unsafe_allow_html=True)
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**Purpose:**")
            st.info(fn_details.get("purpose", "N/A"))
            
            st.markdown("**Responsibility:**")
            st.info(fn_details.get("responsibility", "N/A"))
            
            st.markdown("**Complexity:**")
            complexity = fn_details.get("complexity", "unknown")
            st.code(complexity, language="text")
        
        with col2:
            st.markdown("**Calls these functions:**")
            calls = fn_details.get("calls", [])
            if calls and calls != [None]:
                st.code("\n".join(calls), language="python")
            else:
                st.write("_None_")
            
            st.markdown("**Called by:**")
            called_by = fn_details.get("called_by", [])
            if called_by and called_by != [None]:
                st.code("\n".join(called_by), language="python")
            else:
                st.write("_None_")
        
        if fn_details.get("risks"):
            st.markdown("**Identified Risks:**")
            for idx, risk in enumerate(fn_details["risks"], 1):
                st.warning(f"**{idx}.** {risk}")

st.divider()

# =========================================================
# DEPENDENCY HOTSPOTS - ALWAYS VISIBLE
# =========================================================
st.subheader("Dependency Hotspots")
st.caption("Most frequently called functions")

hotspots = dependency_hotspots()

if not hotspots:
    st.info("No dependency hotspots detected.")
else:
    view_mode = st.radio(
        "View mode",
        ["Bar Chart", "Table"],
        horizontal=True,
        key="hotspot_view"
    )

    if view_mode == "Bar Chart":
        st_echarts(
            {
                "backgroundColor": "transparent",
                "tooltip": {
                    "trigger": "axis",
                    "axisPointer": {"type": "shadow"},
                    "backgroundColor": "rgba(15,23,42,0.95)",
                    "borderColor": "#64748b",
                    "textStyle": {"color": "#ffffff"}
                },
                "grid": {
                    "left": "3%",
                    "right": "4%",
                    "bottom": "15%",
                    "containLabel": True
                },
                "xAxis": {
                    "type": "category",
                    "data": [h["name"] for h in hotspots],
                    "axisLabel": {
                        "rotate": 45,
                        "color": "#94a3b8",
                        "fontSize": 12
                    },
                    "axisLine": {"lineStyle": {"color": "#334155"}}
                },
                "yAxis": {
                    "type": "value",
                    "axisLabel": {"color": "#94a3b8"},
                    "axisLine": {"lineStyle": {"color": "#334155"}},
                    "splitLine": {"lineStyle": {"color": "#1e293b"}}
                },
                "series": [
                    {
                        "name": "Fan-in Count",
                        "type": "bar",
                        "data": [h["fan_in"] for h in hotspots],
                        "itemStyle": {
                            "color": {
                                "type": "linear",
                                "x": 0, "y": 0, "x2": 0, "y2": 1,
                                "colorStops": [
                                    {"offset": 0, "color": "#60a5fa"},
                                    {"offset": 1, "color": "#3b82f6"}
                                ]
                            },
                            "borderRadius": [8, 8, 0, 0]
                        },
                        "emphasis": {
                            "itemStyle": {
                                "color": {
                                    "type": "linear",
                                    "x": 0, "y": 0, "x2": 0, "y2": 1,
                                    "colorStops": [
                                        {"offset": 0, "color": "#93c5fd"},
                                        {"offset": 1, "color": "#60a5fa"}
                                    ]
                                }
                            }
                        },
                        "label": {
                            "show": True,
                            "position": "top",
                            "color": "#ffffff",
                            "fontWeight": "bold"
                        }
                    }
                ]
            },
            height="450px"
        )
    else:
        df = pd.DataFrame(hotspots)
        st.dataframe(
            df,
            use_container_width=True,
            column_config={
                "name": st.column_config.TextColumn("Function Name", width="large"),
                "fan_in": st.column_config.NumberColumn("Fan-in Count", width="small", help="Number of times this function is called")
            },
            hide_index=True
        )

        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Download CSV",
            data=csv,
            file_name="dependency_hotspots.csv",
            mime="text/csv"
        )

st.divider()

# =========================================================
# FUNCTION SEARCH & EXPLORER - ALWAYS VISIBLE
# =========================================================
st.subheader("Function Explorer")
st.caption("Search and explore functions in your codebase")

search_term = st.text_input(
    "Search functions by name",
    placeholder="e.g., analyze, process, run",
    help="Type keywords to filter functions"
)

if search_term:
    results = search_functions(search_term)
    if results:
        st.success(f"Found {len(results)} function(s) matching '{search_term}'")
        for func in results:
            risk_emoji = "[HIGH]" if func["risk_level"] == "high" else "[MED]" if func["risk_level"] == "medium" else "[LOW]"
            risk_badge = f"<span class='status-badge badge-{func['risk_level']}'>{func['risk_level'].upper()}</span>"
            st.markdown(
                f"{risk_emoji} **{func['name']}** {risk_badge} • Complexity: `{func['complexity']}`",
                unsafe_allow_html=True
            )
    else:
        st.info(f"No functions found matching '{search_term}'")
else:
    functions_data = all_functions()
    functions = [f["name"] for f in functions_data]

    if not functions:
        st.info("No functions available. Analyze some code first.")
    else:
        selected = st.selectbox(
            "Select a function",
            functions,
            help="Choose a function to view its details"
        )
        fn_details = get_function_details(selected)
        
        if fn_details:
            risk_level = fn_details.get("risk_level", "low")
            
            if risk_level == "high":
                st.error("High risk function detected.")
            elif risk_level == "medium":
                st.warning("Medium risk function detected.")
            else:
                st.success("Low risk function.")
            
            with st.expander("View Function Details", expanded=True):
                st.markdown(f"**Purpose:** {fn_details.get('purpose', 'N/A')}")
                st.markdown(f"**Responsibility:** {fn_details.get('responsibility', 'N/A')}")
                st.markdown(f"**Complexity:** `{fn_details.get('complexity', 'unknown')}`")
                
                if fn_details.get("risks"):
                    st.markdown("**Risks:**")
                    for idx, risk in enumerate(fn_details["risks"], 1):
                        st.warning(f"{idx}. {risk}")

st.divider()

# =========================================================
# AI CHAT SECTION - AT THE BOTTOM
# =========================================================
st.subheader("Ask Your Project")
st.caption("Get AI-powered insights about your codebase")

# Initialize chat history
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

# Quick action buttons
col1, col2, col3 = st.columns(3)

with col1:
    if st.button("Show Risks", use_container_width=True, key="btn_risks"):
        with st.spinner("Analyzing risks..."):
            answer = chat_with_project("What are the main risks in this codebase?")
            st.session_state.chat_history.append({
                "question": "What are the main risks in this codebase?",
                "answer": answer
            })
            st.rerun()

with col2:
    if st.button("Refactor Guide", use_container_width=True, key="btn_refactor"):
        with st.spinner("Generating refactor guide..."):
            answer = which_file_to_refactor()
            st.session_state.chat_history.append({
                "question": "Which file should I refactor first?",
                "answer": answer
            })
            st.rerun()

with col3:
    if st.button("Summary", use_container_width=True, key="btn_summary"):
        with st.spinner("Generating summary..."):
            answer = chat_with_project("Give me a summary of this codebase")
            st.session_state.chat_history.append({
                "question": "Give me a summary of this codebase",
                "answer": answer
            })
            st.rerun()

# Chat input with form
with st.form(key="chat_form", clear_on_submit=True):
    chat_input = st.text_input(
        "Ask questions about your code:",
        placeholder="e.g., What are the main risks? Which functions have high complexity?",
        key="chat_input_field"
    )
    submit_button = st.form_submit_button("Send", use_container_width=False)

if submit_button and chat_input.strip():
    with st.spinner("Thinking..."):
        # Special handlers for specific questions
        if "which file" in chat_input.lower() and "refactor" in chat_input.lower():
            answer = which_file_to_refactor()
        elif "why" in chat_input.lower() and "risky" in chat_input.lower():
            words = chat_input.split()
            if len(words) > 2:
                func_name = words[-1].strip("?.")
                answer = why_is_risky(func_name)
            else:
                answer = chat_with_project(chat_input)
        else:
            answer = chat_with_project(chat_input)
        
        st.session_state.chat_history.append({
            "question": chat_input,
            "answer": answer
        })
        st.rerun()

# Display chat history
if st.session_state.chat_history:
    st.markdown("### Conversation History")
    
    for idx, msg in enumerate(reversed(st.session_state.chat_history[-5:])):
        with st.container():
            st.markdown(f"<div class='chat-question'><strong>You:</strong> {msg['question']}</div>", 
                       unsafe_allow_html=True)
            st.markdown(f"<div class='chat-message'><strong>AI:</strong><br><br>{msg['answer']}</div>", 
                       unsafe_allow_html=True)

# Clear chat history button
if st.session_state.chat_history:
    if st.button("Clear Chat History", use_container_width=False):
        st.session_state.chat_history = []
        st.rerun()

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #64748b; padding: 2rem 0;'>
    <p>AI Code Insight Engine • Built with Streamlit & Memgraph</p>
</div>
""", unsafe_allow_html=True)
