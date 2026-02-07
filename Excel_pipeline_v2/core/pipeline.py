# core/pipeline.py
"""Complete Excel processing pipeline - FIXED NaN handling"""

import pandas as pd
import numpy as np
import uuid
import json
import re
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Tuple
from sqlalchemy import text
from scipy.stats import chi2_contingency, pearsonr
import warnings
import math

# Suppress datetime warnings
warnings.filterwarnings('ignore', category=UserWarning, module='pandas')


class ExcelPipeline:
    """All-in-one Excel processing pipeline"""
    
    def __init__(self, engine):
        self.engine = engine
        self.dataset_id = None
        self.sheets_data = {}
    
    # ==================== HELPER: Safe JSON conversion ====================
    
    def _safe_float(self, value):
        """Convert value to JSON-safe float (no NaN/Inf)"""
        if value is None:
            return 0.0
        if isinstance(value, (int, float)):
            if math.isnan(value) or math.isinf(value):
                return 0.0
            return float(value)
        return 0.0
    
    def _safe_json_dict(self, d: dict) -> dict:
        """Recursively clean dictionary of NaN/Inf values"""
        cleaned = {}
        for key, value in d.items():
            if isinstance(value, dict):
                cleaned[key] = self._safe_json_dict(value)
            elif isinstance(value, list):
                cleaned[key] = [self._safe_float(v) if isinstance(v, (int, float)) else v for v in value]
            elif isinstance(value, (int, float)):
                cleaned[key] = self._safe_float(value)
            else:
                cleaned[key] = value
        return cleaned
        
    # ==================== FILE READING ====================
    
    def read_excel(self, file_path: str) -> Dict[str, pd.DataFrame]:
        """Read Excel file and return all sheets"""
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
            
        excel_file = pd.ExcelFile(file_path)
        sheets = {}
        
        for sheet_name in excel_file.sheet_names:
            df = excel_file.parse(sheet_name)
            
            # Clean column names immediately
            df.columns = [self._clean_column_name(c) for c in df.columns]
            
            # Remove unnamed columns
            df = df.loc[:, [c for c in df.columns if not c.startswith('unnamed')]]
            
            if not df.empty and len(df.columns) > 0:
                sheets[sheet_name] = df
                
        return sheets
    
    def _clean_column_name(self, col: str) -> str:
        """Sanitize column name for SQL"""
        if not isinstance(col, str):
            col = str(col)
        col = col.strip().lower()
        col = re.sub(r'[^\w]+', '_', col)
        col = re.sub(r'^_+|_+$', '', col)
        if col and col[0].isdigit():
            col = f'col_{col}'
        return col or 'col'
    
    # ==================== DATA REGISTRATION ====================
    
    def register_dataset(self, filename: str, sheets: Dict[str, pd.DataFrame]) -> str:
        """Register dataset and sheets in database"""
        self.dataset_id = str(uuid.uuid4())
        
        with self.engine.begin() as conn:
            conn.execute(text("""
                INSERT INTO dataset_registry (dataset_id, filename, upload_time, num_sheets, status)
                VALUES (:did, :fn, :ut, :ns, :st)
            """), {
                'did': self.dataset_id,
                'fn': filename,
                'ut': datetime.utcnow(),
                'ns': len(sheets),
                'st': 'PROCESSING'
            })
            
        return self.dataset_id
    
    # ==================== SMART NUMERIC CONVERSION ====================
    
    def _convert_to_numeric(self, series: pd.Series) -> pd.Series:
        """Smart conversion of text to numeric - handles special formats"""
        if pd.api.types.is_numeric_dtype(series):
            return series
        
        series = series.astype(str)
        
        # Remove common text patterns
        cleaned = series.str.replace(',', '', regex=False)
        cleaned = cleaned.str.replace('+', '', regex=False)
        cleaned = cleaned.str.replace('$', '', regex=False)
        cleaned = cleaned.str.replace('Free', '0', regex=False)
        
        # Handle size formats
        cleaned = cleaned.str.replace('M', '', regex=False)
        cleaned = cleaned.str.replace('k', '', regex=False)
        
        # Convert to numeric
        numeric = pd.to_numeric(cleaned, errors='coerce')
        
        return numeric
    
    # ==================== DATA CLEANING ====================
    
    def clean_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean and type-cast dataframe - ENHANCED VERSION"""
        df = df.copy()
        
        for col in df.columns:
            if df[col].notna().sum() < 2:
                df[col] = df[col].fillna('').astype(str)
                continue
            
            try:
                numeric = self._convert_to_numeric(df[col])
                non_null_ratio = numeric.notna().sum() / len(df)
                
                if non_null_ratio > 0.5:
                    median_val = numeric.median()
                    if pd.isna(median_val):
                        median_val = 0
                    df[col] = numeric.fillna(median_val)
                    continue
            except:
                pass
            
            df[col] = df[col].fillna('').astype(str)
        
        df = df.drop_duplicates(keep='first', ignore_index=True)
        
        return df
    
    # ==================== STORAGE ====================
    
    def save_to_database(self, sheet_name: str, df: pd.DataFrame) -> Tuple[str, str]:
        """Save raw and clean tables to database"""
        sheet_id = str(uuid.uuid4())
        safe_name = re.sub(r'[^\w]+', '_', sheet_name.lower())
        
        raw_table = f'raw_{self.dataset_id[:8]}_{safe_name}'
        clean_table = f'clean_{self.dataset_id[:8]}_{safe_name}'
        
        df_raw = df.astype(str)
        df_raw.to_sql(raw_table, self.engine, if_exists='replace', index=False)
        
        df_clean = self.clean_dataframe(df)
        df_clean.to_sql(clean_table, self.engine, if_exists='replace', index=False)
        
        with self.engine.begin() as conn:
            conn.execute(text("""
                INSERT INTO sheet_metadata 
                (sheet_id, dataset_id, sheet_name, raw_table, clean_table, row_count, column_count, created_at)
                VALUES (:sid, :did, :sn, :rt, :ct, :rc, :cc, :ca)
            """), {
                'sid': sheet_id,
                'did': self.dataset_id,
                'sn': sheet_name,
                'rt': raw_table,
                'ct': clean_table,
                'rc': len(df_clean),
                'cc': len(df_clean.columns),
                'ca': datetime.utcnow()
            })
        
        return clean_table, sheet_id
    
    # ==================== COLUMN PROFILING ====================
    
    def profile_columns(self, table_name: str, df: pd.DataFrame):
        """Profile all columns and save results"""
        with self.engine.begin() as conn:
            for col in df.columns:
                series = df[col]
                
                null_count = int(series.isna().sum())
                unique_count = int(series.nunique())
                
                profile = {
                    'table_name': table_name,
                    'column_name': col,
                    'data_type': str(series.dtype),
                    'null_count': null_count,
                    'unique_count': unique_count,
                    'min_value': None,
                    'max_value': None,
                    'mean_value': None,
                    'std_dev': None
                }
                
                if pd.api.types.is_numeric_dtype(series):
                    s = series.dropna()
                    if not s.empty:
                        profile['min_value'] = str(float(s.min()))
                        profile['max_value'] = str(float(s.max()))
                        profile['mean_value'] = self._safe_float(s.mean())
                        profile['std_dev'] = self._safe_float(s.std()) if len(s) > 1 else 0.0
                
                conn.execute(text("""
                    INSERT INTO column_profiles 
                    (table_name, column_name, data_type, null_count, unique_count, min_value, max_value, mean_value, std_dev)
                    VALUES (:table_name, :column_name, :data_type, :null_count, :unique_count, :min_value, :max_value, :mean_value, :std_dev)
                """), profile)
    
    # ==================== EDA ====================
    
    def run_eda(self, table_name: str, df: pd.DataFrame) -> Dict[str, Any]:
        """Run exploratory data analysis"""
        results = {
            'numeric_distributions': [],
            'categorical_distributions': [],
            'correlations': [],
            'outliers': []
        }
        
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        categorical_cols = df.select_dtypes(include=['object']).columns.tolist()
        
        # Univariate analysis
        for col in numeric_cols:
            series = df[col].dropna()
            if series.empty or len(series) < 10:
                continue
            
            mean_val = self._safe_float(series.mean())
            std_val = self._safe_float(series.std())
            
            Q1 = series.quantile(0.25)
            Q3 = series.quantile(0.75)
            IQR = Q3 - Q1
            outliers = ((series < Q1 - 1.5 * IQR) | (series > Q3 + 1.5 * IQR)).sum()
            outlier_pct = self._safe_float((outliers / len(series)) * 100)
            
            dist_info = {
                'column': col,
                'mean': mean_val,
                'std': std_val,
                'outlier_count': int(outliers),
                'outlier_pct': outlier_pct
            }
            results['numeric_distributions'].append(dist_info)
            
            with self.engine.begin() as conn:
                conn.execute(text("""
                    INSERT INTO eda_results (table_name, column_name, analysis_type, metric, value)
                    VALUES (:tn, :cn, :at, :m, :v)
                """), [
                    {'tn': table_name, 'cn': col, 'at': 'univariate', 'm': 'mean', 'v': mean_val},
                    {'tn': table_name, 'cn': col, 'at': 'univariate', 'm': 'std', 'v': std_val},
                    {'tn': table_name, 'cn': col, 'at': 'univariate', 'm': 'outlier_pct', 'v': outlier_pct}
                ])
        
        # Correlation analysis - FIXED NaN handling
        if len(numeric_cols) >= 2:
            for i, col_x in enumerate(numeric_cols):
                for col_y in numeric_cols[i+1:]:
                    try:
                        clean_data = df[[col_x, col_y]].dropna()
                        if len(clean_data) >= 10:
                            # Check if columns have variance
                            if clean_data[col_x].std() == 0 or clean_data[col_y].std() == 0:
                                continue  # Skip constant columns
                            
                            corr, pval = pearsonr(clean_data[col_x], clean_data[col_y])
                            
                            # CRITICAL: Skip if correlation is NaN or Inf
                            if math.isnan(corr) or math.isinf(corr):
                                continue
                            
                            corr_safe = self._safe_float(corr)
                            pval_safe = self._safe_float(pval)
                            
                            results['correlations'].append({
                                'col_x': col_x,
                                'col_y': col_y,
                                'correlation': corr_safe,
                                'pvalue': pval_safe
                            })
                            
                            with self.engine.begin() as conn:
                                conn.execute(text("""
                                    INSERT INTO eda_results (table_name, column_name, analysis_type, metric, value, details)
                                    VALUES (:tn, :cn, :at, :m, :v, :d)
                                """), {
                                    'tn': table_name,
                                    'cn': col_x,
                                    'at': 'bivariate',
                                    'm': 'correlation',
                                    'v': corr_safe,
                                    'd': json.dumps({'with': col_y, 'pvalue': pval_safe})
                                })
                    except Exception as e:
                        # Skip problematic correlations
                        continue
        
        results['correlations'].sort(key=lambda x: abs(x['correlation']), reverse=True)
        
        return results
    
    # ==================== CHART GENERATION ====================
    
    def generate_charts(self, table_name: str, df: pd.DataFrame, eda_results: Dict[str, Any]):
        """Generate chart specifications - FIXED NaN handling"""
        charts = []
        
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        cat_cols = df.select_dtypes(include=['object']).columns.tolist()
        
        # Histograms
        for col in numeric_cols:
            series = df[col].dropna()
            if series.empty or len(series) < 10:
                continue
                
            try:
                counts, bins = np.histogram(series.values, bins=20)
                
                mean_val = self._safe_float(series.mean())
                std_val = self._safe_float(series.std())
                
                insight = f"Distribution of {col}: Mean={mean_val:.2f}, Std={std_val:.2f}"
                
                config = {
                    'bins': [self._safe_float(b) for b in bins.tolist()],
                    'counts': [int(c) for c in counts.tolist()]
                }
                
                chart = {
                    'chart_type': 'histogram',
                    'columns': [col],
                    'config': self._safe_json_dict(config),
                    'insight': insight
                }
                charts.append(chart)
            except:
                continue
        
        # Bar charts
        for col in cat_cols:
            series = df[col].dropna()
            unique_count = series.nunique()
            
            if series.empty or unique_count > 100 or unique_count < 2:
                continue
                
            try:
                value_counts = series.value_counts().head(15)
                
                insight = f"Top categories in {col}: {unique_count} unique values"
                
                config = {
                    'labels': [str(x) for x in value_counts.index.tolist()],
                    'values': [int(v) for v in value_counts.values.tolist()]
                }
                
                chart = {
                    'chart_type': 'bar',
                    'columns': [col],
                    'config': config,
                    'insight': insight
                }
                charts.append(chart)
            except:
                continue
        
        # Scatter plots - FIXED NaN handling
        for corr in eda_results.get('correlations', [])[:15]:
            col_x, col_y = corr['col_x'], corr['col_y']
            corr_val = self._safe_float(corr['correlation'])
            
            # Skip if correlation is too weak or zero
            if abs(corr_val) < 0.001:
                continue
            
            insight = f"Correlation between {col_x} and {col_y}: {corr_val:.3f}"
            
            config = {'correlation': corr_val}
            
            chart = {
                'chart_type': 'scatter',
                'columns': [col_x, col_y],
                'config': config,
                'insight': insight
            }
            charts.append(chart)
        
        # Save charts
        if charts:
            with self.engine.begin() as conn:
                for chart in charts:
                    conn.execute(text("""
                        INSERT INTO chart_specs (table_name, chart_type, columns, config, insight)
                        VALUES (:tn, :ct, :cols, :conf, :ins)
                    """), {
                        'tn': table_name,
                        'ct': chart['chart_type'],
                        'cols': json.dumps(chart['columns']),
                        'conf': json.dumps(chart['config']),
                        'ins': chart['insight']
                    })
        
        return len(charts)
    
    # ==================== INSIGHTS GENERATION ====================
    
    def generate_insights(self, table_name: str, df: pd.DataFrame, eda_results: Dict[str, Any]):
        """Generate human-readable insights"""
        insights = []
        
        null_cols = [(c, df[c].isna().sum() / len(df) * 100) for c in df.columns]
        high_null = [(c, pct) for c, pct in null_cols if pct > 20]
        
        if high_null:
            for col, pct in high_null[:3]:
                insights.append({
                    'type': 'data_quality',
                    'title': f'High Missing Values in {col}',
                    'description': f'{pct:.1f}% of values are missing',
                    'severity': 'warning'
                })
        
        for dist in eda_results.get('numeric_distributions', [])[:3]:
            if dist['outlier_pct'] > 5:
                insights.append({
                    'type': 'outliers',
                    'title': f'Outliers Detected in {dist["column"]}',
                    'description': f'{dist["outlier_pct"]:.1f}% of values are outliers',
                    'severity': 'info'
                })
        
        for corr in eda_results.get('correlations', [])[:5]:
            if abs(corr['correlation']) > 0.7:
                direction = "positively" if corr['correlation'] > 0 else "negatively"
                insights.append({
                    'type': 'correlation',
                    'title': f'Strong Correlation Found',
                    'description': f'{corr["col_x"]} and {corr["col_y"]} are {direction} correlated ({corr["correlation"]:.2f})',
                    'severity': 'info'
                })
        
        if insights:
            with self.engine.begin() as conn:
                for insight in insights:
                    conn.execute(text("""
                        INSERT INTO insights (table_name, insight_type, title, description, severity)
                        VALUES (:tn, :it, :t, :d, :s)
                    """), {
                        'tn': table_name,
                        'it': insight['type'],
                        't': insight['title'],
                        'd': insight['description'],
                        's': insight['severity']
                    })
        
        return len(insights)
    
    # ==================== MAIN PIPELINE ====================
    
    def process(self, file_path: str):
        """Run complete pipeline"""
        print(f"\n{'='*60}")
        print(f"📊 EXCEL PIPELINE STARTED (ENHANCED VERSION)")
        print(f"{'='*60}\n")
        
        print("📖 Step 1: Reading Excel file...")
        sheets = self.read_excel(file_path)
        print(f"   ✓ Found {len(sheets)} sheets: {list(sheets.keys())[:5]}{'...' if len(sheets) > 5 else ''}")
        
        print("\n📝 Step 2: Registering dataset...")
        filename = Path(file_path).name
        self.register_dataset(filename, sheets)
        print(f"   ✓ Dataset ID: {self.dataset_id}")
        
        total_charts = 0
        total_insights = 0
        
        for idx, (sheet_name, df) in enumerate(sheets.items(), 1):
            print(f"\n🔄 Processing sheet {idx}/{len(sheets)}: {sheet_name}")
            print(f"   Rows: {len(df)}, Columns: {len(df.columns)}")
            
            try:
                print("   💾 Saving to database...")
                clean_table, sheet_id = self.save_to_database(sheet_name, df)
                
                df_clean = pd.read_sql_table(clean_table, self.engine)
                
                print("   📊 Profiling columns...")
                self.profile_columns(clean_table, df_clean)
                
                print("   🔍 Running EDA...")
                eda_results = self.run_eda(clean_table, df_clean)
                
                print("   📈 Generating charts...")
                num_charts = self.generate_charts(clean_table, df_clean, eda_results)
                total_charts += num_charts
                print(f"      Created {num_charts} charts")
                
                print("   💡 Generating insights...")
                num_insights = self.generate_insights(clean_table, df_clean, eda_results)
                total_insights += num_insights
                print(f"      Created {num_insights} insights")
                
                print(f"   ✓ Sheet '{sheet_name}' processed successfully")
            
            except Exception as e:
                print(f"   ❌ Error processing sheet '{sheet_name}': {e}")
                import traceback
                traceback.print_exc()
                continue
        
        with self.engine.begin() as conn:
            conn.execute(text("""
                UPDATE dataset_registry SET status = 'COMPLETED' WHERE dataset_id = :did
            """), {'did': self.dataset_id})
        
        print(f"\n{'='*60}")
        print(f"✅ PIPELINE COMPLETED SUCCESSFULLY")
        print(f"{'='*60}")
        print(f"📈 Total charts generated: {total_charts}")
        print(f"💡 Total insights generated: {total_insights}")
        print(f"\n🚀 Ready for dashboard at: streamlit run ui/dashboard.py\n")


if __name__ == "__main__":
    import sys
    from config.database import engine, init_database
    
    if len(sys.argv) < 2:
        print("Usage: python -m core.pipeline <excel_file>")
        sys.exit(1)
    
    init_database()
    
    pipeline = ExcelPipeline(engine)
    pipeline.process(sys.argv[1])
