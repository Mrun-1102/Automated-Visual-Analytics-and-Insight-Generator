# core/charts.py
"""ECharts configuration builder - V3 with ENHANCED LABELING"""

import pandas as pd
import numpy as np
import json
from typing import Dict, Any


def build_histogram(df: pd.DataFrame, column: str, config: Dict[str, Any]) -> Dict[str, Any]:
    """Build histogram chart configuration with enhanced labels"""
    
    if 'bins' in config and 'counts' in config:
        bins = config['bins']
        counts = config['counts']
        
        labels = [f"{bins[i]:.1f}-{bins[i+1]:.1f}" for i in range(len(bins)-1)]
    else:
        series = pd.to_numeric(df[column], errors='coerce').dropna()
        if series.empty:
            return {}
        
        counts, bins = np.histogram(series.values, bins=20)
        labels = [f"{bins[i]:.1f}-{bins[i+1]:.1f}" for i in range(len(bins)-1)]
        counts = counts.tolist()
    
    mean_val = df[column].mean() if pd.api.types.is_numeric_dtype(df[column]) else 0
    
    return {
        'title': {
            'text': f'Distribution of {column}',
            'subtext': f'Mean: {mean_val:.2f}',
            'left': 'center',
            'textStyle': {'fontSize': 18, 'fontWeight': 'bold'},
            'subtextStyle': {'fontSize': 14}
        },
        'tooltip': {
            'trigger': 'axis',
            'axisPointer': {'type': 'shadow'},
            'formatter': '{b}<br/>Count: {c}'
        },
        'legend': {
            'data': [column],
            'top': '10%'
        },
        'grid': {
            'left': '3%',
            'right': '4%',
            'bottom': '15%',
            'top': '20%',
            'containLabel': True
        },
        'xAxis': {
            'name': 'Range',
            'nameLocation': 'middle',
            'nameGap': 30,
            'nameTextStyle': {'fontSize': 14, 'fontWeight': 'bold'},
            'type': 'category',
            'data': labels,
            'axisLabel': {
                'rotate': 45,
                'fontSize': 11
            }
        },
        'yAxis': {
            'name': 'Frequency',
            'nameLocation': 'middle',
            'nameGap': 50,
            'nameTextStyle': {'fontSize': 14, 'fontWeight': 'bold'},
            'type': 'value'
        },
        'series': [{
            'name': column,
            'type': 'bar',
            'data': counts,
            'itemStyle': {
                'color': {
                    'type': 'linear',
                    'x': 0, 'y': 0, 'x2': 0, 'y2': 1,
                    'colorStops': [
                        {'offset': 0, 'color': '#5470c6'},
                        {'offset': 1, 'color': '#91cc75'}
                    ]
                }
            },
            'emphasis': {
                'itemStyle': {
                    'color': '#fac858'
                }
            }
        }]
    }


def build_bar(df: pd.DataFrame, column: str, config: Dict[str, Any]) -> Dict[str, Any]:
    """Build bar chart configuration with enhanced labels"""
    
    if 'labels' in config and 'values' in config:
        labels = config['labels']
        values = config['values']
    else:
        series = df[column].dropna()
        if series.empty:
            return {}
        
        value_counts = series.value_counts().head(15)
        labels = [str(x)[:30] for x in value_counts.index.tolist()]  # Truncate long labels
        values = value_counts.values.tolist()
    
    total = sum(values)
    
    return {
        'title': {
            'text': f'Top Categories in {column}',
            'subtext': f'Total: {total} entries',
            'left': 'center',
            'textStyle': {'fontSize': 18, 'fontWeight': 'bold'},
            'subtextStyle': {'fontSize': 14}
        },
        'tooltip': {
            'trigger': 'axis',
            'axisPointer': {'type': 'shadow'},
            'formatter': '{b}<br/>Count: {c} ({d}%)'
        },
        'legend': {
            'data': [column],
            'top': '10%'
        },
        'grid': {
            'left': '3%',
            'right': '4%',
            'bottom': '20%',
            'top': '20%',
            'containLabel': True
        },
        'xAxis': {
            'name': 'Categories',
            'nameLocation': 'middle',
            'nameGap': 50,
            'nameTextStyle': {'fontSize': 14, 'fontWeight': 'bold'},
            'type': 'category',
            'data': labels,
            'axisLabel': {
                'rotate': 45,
                'fontSize': 11,
                'interval': 0
            }
        },
        'yAxis': {
            'name': 'Count',
            'nameLocation': 'middle',
            'nameGap': 50,
            'nameTextStyle': {'fontSize': 14, 'fontWeight': 'bold'},
            'type': 'value'
        },
        'series': [{
            'name': column,
            'type': 'bar',
            'data': values,
            'itemStyle': {
                'color': {
                    'type': 'linear',
                    'x': 0, 'y': 0, 'x2': 0, 'y2': 1,
                    'colorStops': [
                        {'offset': 0, 'color': '#91cc75'},
                        {'offset': 1, 'color': '#fac858'}
                    ]
                }
            },
            'emphasis': {
                'itemStyle': {
                    'color': '#ee6666'
                }
            },
            'label': {
                'show': True,
                'position': 'top',
                'fontSize': 10
            }
        }]
    }


def build_scatter(df: pd.DataFrame, columns: list, config: Dict[str, Any]) -> Dict[str, Any]:
    """Build scatter plot configuration with enhanced labels"""
    
    if len(columns) < 2:
        return {}
    
    col_x, col_y = columns[0], columns[1]
    
    clean = df[[col_x, col_y]].dropna()
    if clean.empty:
        return {}
    
    # Sample if too many points
    if len(clean) > 1000:
        clean = clean.sample(1000, random_state=42)
    
    data = clean.values.tolist()
    
    corr = config.get('correlation', 0)
    
    # Determine correlation strength
    if abs(corr) > 0.7:
        corr_strength = "Strong"
    elif abs(corr) > 0.4:
        corr_strength = "Moderate"
    else:
        corr_strength = "Weak"
    
    corr_direction = "Positive" if corr > 0 else "Negative"
    
    return {
        'title': {
            'text': f'{col_x} vs {col_y}',
            'subtext': f'{corr_strength} {corr_direction} Correlation: {corr:.3f}',
            'left': 'center',
            'textStyle': {'fontSize': 18, 'fontWeight': 'bold'},
            'subtextStyle': {'fontSize': 14}
        },
        'tooltip': {
            'trigger': 'item',
            'formatter': f'{{c}}<br/>{col_x}: {{c[0]}}<br/>{col_y}: {{c[1]}}'
        },
        'legend': {
            'data': [f'{col_x} vs {col_y}'],
            'top': '10%'
        },
        'grid': {
            'left': '3%',
            'right': '4%',
            'bottom': '12%',
            'top': '20%',
            'containLabel': True
        },
        'xAxis': {
            'name': col_x,
            'nameLocation': 'middle',
            'nameGap': 30,
            'nameTextStyle': {'fontSize': 14, 'fontWeight': 'bold'},
            'type': 'value',
            'scale': True
        },
        'yAxis': {
            'name': col_y,
            'nameLocation': 'middle',
            'nameGap': 50,
            'nameTextStyle': {'fontSize': 14, 'fontWeight': 'bold'},
            'type': 'value',
            'scale': True
        },
        'series': [{
            'name': f'{col_x} vs {col_y}',
            'type': 'scatter',
            'data': data,
            'symbolSize': 10,
            'itemStyle': {
                'color': 'rgba(250, 200, 88, 0.7)',
                'borderColor': '#fac858',
                'borderWidth': 1
            },
            'emphasis': {
                'itemStyle': {
                    'color': '#ee6666',
                    'borderColor': '#333',
                    'borderWidth': 2
                }
            }
        }]
    }


def build_chart(engine, table_name: str, chart_type: str, columns: list, config: Dict[str, Any]) -> Dict[str, Any]:
    """Build chart configuration based on type"""
    
    # Load data
    df = pd.read_sql_table(table_name, engine)
    
    if chart_type == 'histogram':
        return build_histogram(df, columns[0], config)
    elif chart_type == 'bar':
        return build_bar(df, columns[0], config)
    elif chart_type == 'scatter':
        return build_scatter(df, columns, config)
    else:
        return {}
