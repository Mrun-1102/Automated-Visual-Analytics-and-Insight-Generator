# ui/dashboard.py
"""Excel Insight Dashboard - V3.1 with Better Correlations & AI"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))

import streamlit as st
import pandas as pd
from sqlalchemy import text
from streamlit_echarts import st_echarts
import tempfile
import json
import numpy as np

from config.database import engine, init_database
from core.pipeline import ExcelPipeline
from core.charts import build_chart

# Page config
st.set_page_config(
    page_title="Excel Insight Engine",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Premium CSS (same as before)
st.markdown("""
<style>
.stButton > button {
    background: linear-gradient(135deg, #6366f1, #8b5cf6) !important;
    color: white !important;
    font-weight: 700 !important;
    font-size: 1rem !important;
    padding: 0.75rem 1.5rem !important;
    border-radius: 12px !important;
    border: none !important;
    box-shadow: 0 10px 30px rgba(99,102,241,0.4) !important;
    transition: all 0.3s ease !important;
}
.stButton > button:hover {
    transform: translateY(-2px);
    box-shadow: 0 15px 40px rgba(139,92,246,0.6) !important;
}

:root {
    --bg-dark: #020617;
    --bg-light: #1e293b;
    --primary: #6366f1;
    --secondary: #8b5cf6;
    --success: #22c55e;
    --warning: #f59e0b;
    --danger: #ef4444;
    --text-main: #e5e7eb;
    --text-muted: #94a3b8;
    --border: rgba(148,163,184,0.25);
}

.stApp {
    background: radial-gradient(circle at top, var(--bg-light), var(--bg-dark) 65%);
}

.main-header {
    text-align: center;
    padding: 2rem 0 1rem 0;
    background: linear-gradient(135deg, rgba(99,102,241,0.1), rgba(139,92,246,0.1));
    border-radius: 20px;
    margin-bottom: 2rem;
    border: 1px solid var(--border);
}

.main-title {
    font-size: 2.5rem;
    font-weight: 800;
    background: linear-gradient(135deg, #6366f1, #8b5cf6, #ec4899);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 0.5rem;
}

.main-subtitle {
    color: var(--text-muted);
    font-size: 1rem;
    font-style: italic;
}

.premium-card {
    background: rgba(30,41,59,0.8);
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 1.5rem;
    margin-bottom: 1.5rem;
    box-shadow: 0 8px 32px rgba(0,0,0,0.3);
}

.metric-card {
    background: linear-gradient(135deg, rgba(99,102,241,0.15), rgba(139,92,246,0.15));
    border: 1px solid rgba(99,102,241,0.3);
    border-radius: 12px;
    padding: 1rem;
    text-align: center;
}

.metric-value {
    font-size: 2rem;
    font-weight: 800;
    color: var(--text-main);
    margin: 0.5rem 0;
}

.metric-label {
    color: var(--text-muted);
    font-size: 0.85rem;
    text-transform: uppercase;
    letter-spacing: 1px;
}

.chart-container {
    background: rgba(30,41,59,0.6);
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 1.5rem;
    margin-bottom: 1.5rem;
}

.chart-title {
    font-size: 1.3rem;
    font-weight: 700;
    color: var(--text-main);
    margin-bottom: 0.5rem;
}

.chart-insight {
    color: var(--text-muted);
    font-size: 0.9rem;
    margin-bottom: 1rem;
    padding: 0.5rem 1rem;
    background: rgba(99,102,241,0.1);
    border-left: 3px solid var(--primary);
    border-radius: 4px;
}

.ai-insight-box {
    background: linear-gradient(135deg, rgba(139,92,246,0.2), rgba(236,72,153,0.15));
    border: 2px solid rgba(139,92,246,0.5);
    border-radius: 16px;
    padding: 1.5rem;
    margin: 1rem 0;
    box-shadow: 0 8px 24px rgba(139,92,246,0.2);
}

.ai-insight-icon {
    font-size: 2rem;
    margin-right: 1rem;
    display: inline-block;
}

.ai-insight-title {
    font-size: 1.2rem;
    font-weight: 700;
    color: #c084fc;
    margin-bottom: 0.75rem;
    display: flex;
    align-items: center;
}

.ai-insight-text {
    color: #e5e7eb;
    line-height: 1.8;
    font-size: 1rem;
}

.correlation-card {
    background: linear-gradient(135deg, rgba(99,102,241,0.1), rgba(139,92,246,0.1));
    border: 1px solid rgba(99,102,241,0.3);
    border-radius: 12px;
    padding: 1.25rem;
    margin: 0.75rem 0;
    transition: transform 0.2s, box-shadow 0.2s;
}

.correlation-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 12px 32px rgba(99,102,241,0.3);
}

.correlation-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 0.75rem;
}

.correlation-columns {
    font-size: 1.1rem;
    font-weight: 700;
    color: #e5e7eb;
}

.correlation-value {
    font-size: 1.5rem;
    font-weight: 800;
    padding: 0.5rem 1rem;
    border-radius: 8px;
    background: rgba(99,102,241,0.2);
}

.correlation-bar {
    height: 8px;
    border-radius: 4px;
    background: linear-gradient(90deg, #ef4444, #f59e0b, #22c55e);
    position: relative;
    margin-top: 0.5rem;
}

.correlation-indicator {
    position: absolute;
    top: -4px;
    width: 4px;
    height: 16px;
    background: white;
    border-radius: 2px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.5);
}

.success-banner {
    background: rgba(34,197,94,0.15);
    border: 1px solid rgba(34,197,94,0.3);
    color: #4ade80;
    padding: 1rem;
    border-radius: 10px;
    margin: 1rem 0;
    text-align: center;
    font-weight: 600;
}

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, var(--bg-light), var(--bg-dark));
    border-right: 1px solid var(--border);
}

.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
    background: rgba(30,41,59,0.6);
    padding: 0.5rem;
    border-radius: 12px;
}

.stTabs [data-baseweb="tab"] {
    background: transparent;
    border-radius: 8px;
    color: var(--text-muted);
    font-weight: 600;
    padding: 0.75rem 1.5rem;
}

.stTabs [aria-selected="true"] {
    background: linear-gradient(135deg, var(--primary), var(--secondary));
    color: white !important;
}
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'pipeline_ran_for' not in st.session_state:
    st.session_state.pipeline_ran_for = None
if 'ai_insights' not in st.session_state:
    st.session_state.ai_insights = {}


def safe_json_parse(value):
    """Parse JSON value"""
    if value is None:
        return None
    if isinstance(value, str):
        try:
            return json.loads(value)
        except:
            return None
    return value


def generate_enhanced_ai_insights(df: pd.DataFrame, table_name: str) -> dict:
    """Generate enhanced AI-powered insights"""
    insights = {
        'key_findings': [],
        'recommendations': [],
        'data_quality': [],
        'statistical_summary': []
    }
    
    # Data quality
    total_nulls = df.isnull().sum().sum()
    total_cells = df.shape[0] * df.shape[1]
    null_pct = (total_nulls / total_cells) * 100
    
    if null_pct > 10:
        insights['data_quality'].append({
            'icon': '',
            'title': 'Data Completeness Alert',
            'text': f"Found {null_pct:.1f}% missing values across the dataset. High missing data can impact analysis accuracy. Consider data cleaning or imputation strategies."
        })
    else:
        insights['data_quality'].append({
            'icon': '',
            'title': 'Excellent Data Quality',
            'text': f"Only {null_pct:.1f}% missing values detected. Your dataset is well-populated and ready for analysis."
        })
    
    # Numeric insights
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    if len(numeric_cols) > 0:
        insights['statistical_summary'].append({
            'icon': '',
            'title': 'Numeric Features Detected',
            'text': f"Found {len(numeric_cols)} numeric columns: {', '.join(numeric_cols[:5])}{'...' if len(numeric_cols) > 5 else ''}. These columns are suitable for statistical analysis, correlation studies, and predictive modeling."
        })
        
        for col in numeric_cols[:3]:
            mean_val = df[col].mean()
            std_val = df[col].std()
            cv = (std_val / mean_val * 100) if mean_val != 0 else 0
            
            if cv > 100:
                insights['key_findings'].append({
                    'icon': '',
                    'title': f'High Variability in {col}',
                    'text': f"Coefficient of Variation: {cv:.1f}%. This indicates extremely diverse data distribution with significant spread. Consider outlier analysis or data transformation."
                })
            elif cv > 50:
                insights['key_findings'].append({
                    'icon': '',
                    'title': f'Moderate Variability in {col}',
                    'text': f"Coefficient of Variation: {cv:.1f}%. Shows healthy data diversity suitable for statistical analysis."
                })
    
    # Categorical insights
    cat_cols = df.select_dtypes(include=['object']).columns
    if len(cat_cols) > 0:
        for col in cat_cols[:3]:
            unique_count = df[col].nunique()
            unique_ratio = (unique_count / len(df)) * 100
            
            if unique_ratio < 2:
                insights['key_findings'].append({
                    'icon': '',
                    'title': f'Low Diversity in {col}',
                    'text': f"Only {unique_count} unique categories ({unique_ratio:.1f}% of records). Perfect for grouping and categorical analysis."
                })
            elif unique_ratio > 90:
                insights['recommendations'].append({
                    'icon': '',
                    'title': f'High Cardinality in {col}',
                    'text': f"{unique_count} unique values ({unique_ratio:.1f}% unique). Consider feature engineering or grouping strategies."
                })
    
    # Recommendations
    if len(numeric_cols) >= 2:
        insights['recommendations'].append({
            'icon': '',
            'title': 'Correlation Analysis Available',
            'text': f"With {len(numeric_cols)} numeric columns, you can explore {len(numeric_cols)*(len(numeric_cols)-1)//2} unique correlations. Check the Statistics tab for detailed correlation matrix."
        })
    
    if len(df) > 5000:
        insights['recommendations'].append({
            'icon': '',
            'title': 'Large Dataset Optimization',
            'text': f"Dataset contains {len(df):,} rows. Consider using sampling, aggregation, or filtering for faster exploratory analysis."
        })
    
    return insights


# Header
st.markdown("""
<div class="main-header">
    <div class="main-title">Excel Insight Engine</div>
    <div class="main-subtitle">AI-powered data analysis with interactive visualizations</div>
</div>
""", unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.markdown("### Upload Excel File")
    
    uploaded_file = st.file_uploader(
        "Choose an Excel file",
        type=['xlsx', 'xls'],
        help="Upload an Excel file to analyze",
        label_visibility="collapsed"
    )
    
    if uploaded_file:
        if st.session_state.pipeline_ran_for != uploaded_file.name:
            if st.button("Run Analysis", type="primary", use_container_width=True):
                with st.spinner("Processing Excel file..."):
                    with tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx') as tmp:
                        tmp.write(uploaded_file.read())
                        tmp_path = tmp.name
                    
                    try:
                        pipeline = ExcelPipeline(engine)
                        pipeline.process(tmp_path)
                        
                        st.session_state.pipeline_ran_for = uploaded_file.name
                        st.success("Analysis completed!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error: {str(e)}")
        else:
            st.markdown('<div class="success-banner">File analyzed</div>', unsafe_allow_html=True)
    
    st.divider()
    
    st.markdown("### Select Dataset")
    
    datasets = pd.read_sql(
        "SELECT * FROM dataset_registry ORDER BY upload_time DESC",
        engine
    )
    
    if datasets.empty:
        st.info("No datasets yet. Upload an Excel file to begin.")
        st.stop()
    
    selected_dataset = st.selectbox(
        "Dataset",
        datasets.to_dict('records'),
        format_func=lambda x: f"{x['filename'][:20]}... ({x['upload_time'].strftime('%m/%d %H:%M')})",
        label_visibility="collapsed"
    )
    
    dataset_id = selected_dataset['dataset_id']
    
    sheets = pd.read_sql(
        text("SELECT * FROM sheet_metadata WHERE dataset_id = :did"),
        engine,
        params={'did': dataset_id}
    )
    
    if sheets.empty:
        st.warning("No sheets found for this dataset")
        st.stop()
    
    selected_sheet = st.selectbox(
        "Sheet",
        sheets.to_dict('records'),
        format_func=lambda x: f"{x['sheet_name']} ({x['row_count']} rows)",
        label_visibility="collapsed"
    )
    
    table_name = selected_sheet['clean_table']
    sheet_name = selected_sheet['sheet_name']

# Main content
df = pd.read_sql_table(table_name, engine)

if table_name not in st.session_state.ai_insights:
    st.session_state.ai_insights[table_name] = generate_enhanced_ai_insights(df, table_name)

ai_insights = st.session_state.ai_insights[table_name]

# Metrics
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">Sheet Name</div>
        <div class="metric-value" style="font-size:1.3rem;">{sheet_name}</div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">Total Rows</div>
        <div class="metric-value">{selected_sheet['row_count']:,}</div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">Columns</div>
        <div class="metric-value">{selected_sheet['column_count']}</div>
    </div>
    """, unsafe_allow_html=True)

with col4:
    insights_count = pd.read_sql(
        text("SELECT COUNT(*) as cnt FROM insights WHERE table_name = :tn"),
        engine,
        params={'tn': table_name}
    ).iloc[0]['cnt']
    
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">Insights Found</div>
        <div class="metric-value">{insights_count}</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# Tabs
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "Data Overview",
    "Visualizations", 
    "AI Insights",
    "Key Findings",
    "Statistics"
])

# TAB 1: Data Overview
with tab1:
    st.markdown('<div class="premium-card">', unsafe_allow_html=True)
    st.markdown("### Data Preview")
    st.dataframe(df.head(100), use_container_width=True, height=400)
    st.markdown('</div>', unsafe_allow_html=True)
    
    st.markdown('<div class="premium-card">', unsafe_allow_html=True)
    st.markdown("### Column Statistics")
    
    profiles = pd.read_sql(
        text("SELECT * FROM column_profiles WHERE table_name = :tn"),
        engine,
        params={'tn': table_name}
    )
    
    if not profiles.empty:
        display_df = profiles[[
            'column_name', 'data_type', 'null_count', 'unique_count', 
            'min_value', 'max_value', 'mean_value'
        ]].copy()
        st.dataframe(display_df, use_container_width=True, height=400)
    st.markdown('</div>', unsafe_allow_html=True)

# TAB 2: Visualizations
with tab2:
    st.markdown("### Interactive Charts")
    
    charts = pd.read_sql(
        text("SELECT * FROM chart_specs WHERE table_name = :tn ORDER BY id"),
        engine,
        params={'tn': table_name}
    )
    
    if charts.empty:
        st.warning("No charts available. Run analysis to generate charts.")
    else:
        for idx, row in charts.iterrows():
            chart_type = row['chart_type']
            columns = safe_json_parse(row['columns'])
            config = safe_json_parse(row['config'])
            insight = row['insight']
            
            if columns is None or config is None:
                continue
            
            st.markdown('<div class="chart-container">', unsafe_allow_html=True)
            
            col_names = ', '.join(columns)
            st.markdown(f'<div class="chart-title">{chart_type.title()}: {col_names}</div>', unsafe_allow_html=True)
            
            if insight:
                st.markdown(f'<div class="chart-insight">{insight}</div>', unsafe_allow_html=True)
            
            try:
                chart_config = build_chart(
                    engine=engine,
                    table_name=table_name,
                    chart_type=chart_type,
                    columns=columns,
                    config=config
                )
                
                if chart_config:
                    st_echarts(options=chart_config, height="450px")
            except Exception as e:
                st.error(f"Error rendering chart: {str(e)}")
            
            st.markdown('</div>', unsafe_allow_html=True)

# TAB 3: AI Insights (ENHANCED!)
with tab3:
    st.markdown("### AI-Powered Analysis")
    
    for category in ['statistical_summary', 'key_findings', 'data_quality', 'recommendations']:
        if ai_insights.get(category):
            for insight in ai_insights[category]:
                st.markdown(f"""
                <div class="ai-insight-box">
                    <div class="ai-insight-title">
                        <span class="ai-insight-icon">{insight['icon']}</span>
                        {insight['title']}
                    </div>
                    <div class="ai-insight-text">{insight['text']}</div>
                </div>
                """, unsafe_allow_html=True)

# TAB 4: Key Findings
with tab4:
    st.markdown("### Automated Insights")
    
    insights = pd.read_sql(
        text("SELECT * FROM insights WHERE table_name = :tn ORDER BY created_at DESC"),
        engine,
        params={'tn': table_name}
    )
    
    if insights.empty:
        st.info("No insights generated yet. Run analysis to generate insights.")
    else:
        for _, row in insights.iterrows():
            severity = row['severity']
            badge_class = 'success' if severity == 'info' else 'warning'
            
            st.markdown(f"""
            <div class="ai-insight-box">
                <div class="ai-insight-title">
                    {row['title']}
                </div>
                <div class="ai-insight-text">{row['description']}</div>
            </div>
            """, unsafe_allow_html=True)

# TAB 5: Statistics (ENHANCED CORRELATIONS!)
with tab5:
    st.markdown("### Detailed Statistical Analysis")
    
    eda = pd.read_sql(
        text("SELECT * FROM eda_results WHERE table_name = :tn"),
        engine,
        params={'tn': table_name}
    )
    
    if not eda.empty:
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown('<div class="premium-card">', unsafe_allow_html=True)
            st.markdown("#### Univariate Analysis")
            univariate = eda[eda['analysis_type'] == 'univariate']
            if not univariate.empty:
                pivot = univariate.pivot_table(
                    index='column_name',
                    columns='metric',
                    values='value',
                    aggfunc='first'
                )
                st.dataframe(pivot, use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)
        
        with col2:
            st.markdown('<div class="premium-card">', unsafe_allow_html=True)
            st.markdown("#### Correlation Matrix")
            bivariate = eda[eda['analysis_type'] == 'bivariate']
            if not bivariate.empty:
                for _, row in bivariate.iterrows():
                    if row['metric'] == 'correlation':
                        details = safe_json_parse(row['details'])
                        if details:
                            with_col = details.get('with', 'Unknown')
                            corr_val = row['value']
                            
                            # Calculate position on scale (-1 to 1 → 0 to 100%)
                            position = ((corr_val + 1) / 2) * 100
                            
                            # Color based on correlation
                            if corr_val > 0.7:
                                color = '#22c55e'
                            elif corr_val < -0.7:
                                color = '#ef4444'
                            else:
                                color = '#6366f1'
                            
                            st.markdown(f"""
                            <div class="correlation-card">
                                <div class="correlation-header">
                                    <div class="correlation-columns">{row['column_name']} ↔ {with_col}</div>
                                    <div class="correlation-value" style="color:{color}">{corr_val:.3f}</div>
                                </div>
                                <div class="correlation-bar">
                                    <div class="correlation-indicator" style="left:{position}%"></div>
                                </div>
                            </div>
                            """, unsafe_allow_html=True)
            st.markdown('</div>', unsafe_allow_html=True)
    
    st.markdown('<div class="premium-card">', unsafe_allow_html=True)
    st.markdown("#### Complete Column Profiles")
    profiles = pd.read_sql(
        text("SELECT * FROM column_profiles WHERE table_name = :tn"),
        engine,
        params={'tn': table_name}
    )
    
    if not profiles.empty:
        st.dataframe(profiles, use_container_width=True, height=500)
    st.markdown('</div>', unsafe_allow_html=True)

# Footer
st.divider()
st.markdown("""
<div style='text-align:center; color:#94a3b8; padding:1rem;'>
    <strong>Excel Insight Engine v3.1</strong> | Powered by Streamlit, PostgreSQL & AI
</div>
""", unsafe_allow_html=True)
