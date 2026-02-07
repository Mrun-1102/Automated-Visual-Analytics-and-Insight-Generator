import streamlit as st
import pandas as pd
import networkx as nx
from collections import Counter
import re
import json
import uuid

TEXT = "#e5e7eb"

# =========================================================
# TOP 10 SENTIMENT WORDS - USING STREAMLIT COLUMNS
# =========================================================
def render_top_sentiment_words(sentiment_words: list, sentiment_score: float):
    st.markdown("### Top 10 Sentiment Words")
    
    if not sentiment_words or len(sentiment_words) == 0:
        st.info("No sentiment words available.")
        return
    
    # Get top 10 words by frequency
    word_counts = Counter(sentiment_words)
    top_10 = word_counts.most_common(10)
    
    if not top_10:
        st.info("No sentiment words available.")
        return
    
    # Determine color based on sentiment
    if sentiment_score > 0.2:
        word_color = "#22c55e"  # green
    elif sentiment_score < -0.2:
        word_color = "#ef4444"  # red
    else:
        word_color = "#6366f1"  # neutral purple
    
    # Create columns for display (5 columns, 2 rows)
    cols = st.columns(5)
    
    for idx, (word, freq) in enumerate(top_10):
        col_idx = idx % 5
        with cols[col_idx]:
            st.markdown(f"""
            <div style='text-align: center; padding: 0.5rem; margin-bottom: 0.5rem;'>
                <div style='font-size: 1.5rem; font-weight: 700; color: {word_color};'>
                    {word}
                </div>
                <div style='font-size: 0.75rem; color: #94a3b8;'>
                    {freq}x
                </div>
            </div>
            """, unsafe_allow_html=True)


# =========================================================
# ENTITY DISTRIBUTION - DYNAMIC SIZE
# =========================================================
def render_entity_distribution(entity_counts: dict, entities_dict: dict):
    st.markdown("### Entity Distribution")

    data = {k: v for k, v in entity_counts.items() if v > 0}
    if not data:
        st.info("No entities extracted.")
        return

    entities = list(data.keys())
    counts = list(data.values())
    
    # Dynamic height based on number of entities
    num_entities = len(entities)
    if num_entities <= 2:
        chart_height = 250
    elif num_entities <= 4:
        chart_height = 300
    else:
        chart_height = 350
    
    # Prepare detailed tooltip information
    tooltip_data = []
    for entity_type in entities:
        entity_list = entities_dict.get(entity_type, [])
        names = []
        
        for item in entity_list:
            if isinstance(item, str):
                names.append(item)
            elif isinstance(item, dict):
                names.append(item.get("name", ""))
        
        names = [n for n in names if n]
        names_str = ", ".join(names[:10]) if names else "No names"
        
        tooltip_data.append({
            "entity_type": entity_type,
            "count": entity_counts.get(entity_type, 0),
            "names": names_str
        })
    
    chart_id = f"entity-dist-{uuid.uuid4().hex[:8]}"
    
    # Dynamic bar width
    bar_width = max(30, min(80, 300 / num_entities))
    
    echarts_html = f"""
    <div id="{chart_id}" style="width: 100%; height: {chart_height}px; background-color: transparent;"></div>
    <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
    <script type="text/javascript">
        (function() {{
            var chartDom = document.getElementById('{chart_id}');
            if (!chartDom) return;
            
            var myChart = echarts.init(chartDom);
            var tooltipData = {json.dumps(tooltip_data)};
            
            var option = {{
                tooltip: {{
                    trigger: 'axis',
                    axisPointer: {{
                        type: 'shadow'
                    }},
                    formatter: function(params) {{
                        var item = tooltipData.find(d => d.entity_type === params[0].name);
                        if (item) {{
                            return '<b>Entity: ' + item.entity_type + '</b><br/>' +
                                   'Count: ' + item.count + '<br/>' +
                                   'Names: ' + item.names;
                        }}
                        return params[0].name + ': ' + params[0].value;
                    }}
                }},
                grid: {{
                    left: '5%',
                    right: '5%',
                    bottom: '15%',
                    top: '10%',
                    containLabel: true
                }},
                xAxis: {{
                    type: 'category',
                    data: {json.dumps(entities)},
                    axisLabel: {{
                        color: '{TEXT}',
                        rotate: 45,
                        fontSize: 11
                    }},
                    axisLine: {{
                        lineStyle: {{
                            color: '#94a3b8'
                        }}
                    }}
                }},
                yAxis: {{
                    type: 'value',
                    axisLabel: {{
                        color: '{TEXT}',
                        fontSize: 11
                    }},
                    axisLine: {{
                        lineStyle: {{
                            color: '#94a3b8'
                        }}
                    }},
                    splitLine: {{
                        lineStyle: {{
                            color: 'rgba(148, 163, 184, 0.2)'
                        }}
                    }}
                }},
                series: [{{
                    data: {json.dumps(counts)},
                    type: 'bar',
                    barWidth: '{bar_width}%',
                    itemStyle: {{
                        color: '#6366f1'
                    }},
                    label: {{
                        show: true,
                        position: 'top',
                        color: '{TEXT}',
                        fontSize: 11
                    }}
                }}]
            }};
            
            myChart.setOption(option);
            
            window.addEventListener('resize', function() {{
                myChart.resize();
            }});
        }})();
    </script>
    """
    
    st.components.v1.html(echarts_html, height=chart_height + 50)


# =========================================================
# CONCEPT GRAPH - COMPACT
# =========================================================
def render_concept_graph(entities_dict: dict, entity_counts: dict):
    st.markdown("### Concept Graph")

    # Collect all entities with their types
    all_entities = []
    
    for entity_type, entity_list in entities_dict.items():
        if entity_type == "custom_key_value_entities":
            continue
            
        for entity in entity_list:
            if isinstance(entity, str):
                all_entities.append({
                    "name": entity,
                    "type": entity_type,
                    "count": entity_counts.get(entity_type, 0)
                })
            elif isinstance(entity, dict):
                all_entities.append({
                    "name": entity.get("name", ""),
                    "type": entity_type,
                    "count": entity_counts.get(entity_type, 0)
                })

    # Filter out empty names
    all_entities = [e for e in all_entities if e["name"]]

    if len(all_entities) < 2:
        st.info("Not enough entities to build graph.")
        return

    G = nx.Graph()
    for e in all_entities:
        G.add_node(e["name"], entity_type=e["type"], count=e["count"])

    # Create edges between consecutive entities
    for i in range(len(all_entities) - 1):
        G.add_edge(all_entities[i]["name"], all_entities[i + 1]["name"])
    
    # Add cross-connections for better visualization
    if len(all_entities) > 3:
        G.add_edge(all_entities[0]["name"], all_entities[-1]["name"])
        if len(all_entities) > 4:
            mid = len(all_entities) // 2
            G.add_edge(all_entities[0]["name"], all_entities[mid]["name"])

    pos = nx.spring_layout(G, k=2, iterations=50, seed=42)

    # Prepare nodes data
    nodes_data = []
    for node in G.nodes():
        node_data = G.nodes[node]
        x, y = pos[node]
        nodes_data.append({
            "name": node,
            "x": float(x * 300),
            "y": float(y * 300),
            "symbolSize": 50,
            "itemStyle": {
                "color": "#6366f1",
                "borderColor": "#e5e7eb",
                "borderWidth": 2
            },
            "label": {
                "show": True,
                "position": "bottom",
                "color": TEXT,
                "fontSize": 10
            }
        })
    
    # Prepare edges data
    edges_data = []
    for edge in G.edges():
        edges_data.append({
            "source": edge[0],
            "target": edge[1],
            "lineStyle": {
                "color": "#94a3b8",
                "width": 2,
                "curveness": 0.1
            }
        })
    
    # Prepare tooltip data
    tooltip_info = {}
    for node in G.nodes():
        node_data = G.nodes[node]
        tooltip_info[node] = {
            "name": node,
            "type": node_data.get('entity_type', 'unknown'),
            "count": node_data.get('count', 0)
        }
    
    chart_id = f"concept-graph-{uuid.uuid4().hex[:8]}"
    
    echarts_html = f"""
    <div id="{chart_id}" style="width: 100%; height: 350px; background-color: transparent;"></div>
    <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
    <script type="text/javascript">
        (function() {{
            var chartDom = document.getElementById('{chart_id}');
            if (!chartDom) return;
            
            var myChart = echarts.init(chartDom);
            var tooltipInfo = {json.dumps(tooltip_info)};
            
            var option = {{
                tooltip: {{
                    formatter: function(params) {{
                        if (params.dataType === 'node') {{
                            var info = tooltipInfo[params.name];
                            if (info) {{
                                return '<b>' + info.name + '</b><br/>' +
                                       'Type: ' + info.type + '<br/>' +
                                       'Count: ' + info.count;
                            }}
                        }} else if (params.dataType === 'edge') {{
                            return params.data.source + ' ↔ ' + params.data.target;
                        }}
                        return params.name;
                    }}
                }},
                series: [{{
                    type: 'graph',
                    layout: 'none',
                    roam: true,
                    label: {{
                        show: true,
                        position: 'bottom',
                        fontSize: 10
                    }},
                    edgeSymbol: ['none', 'none'],
                    data: {json.dumps(nodes_data)},
                    links: {json.dumps(edges_data)},
                    lineStyle: {{
                        opacity: 0.9,
                        width: 2
                    }},
                    emphasis: {{
                        focus: 'adjacency',
                        lineStyle: {{
                            width: 4
                        }}
                    }}
                }}]
            }};
            
            myChart.setOption(option);
            
            window.addEventListener('resize', function() {{
                myChart.resize();
            }});
        }})();
    </script>
    """
    
    st.components.v1.html(echarts_html, height=400)


# =========================================================
# CLAIMS TABLE - FIXED (NO EMPTY ROWS)
# =========================================================
def render_claims_table(claims):
    st.markdown("### Extracted Claims")

    if not claims:
        st.info("No claims extracted.")
        return

    # Strictly validate and filter claims
    valid_claims = []
    for c in claims:
        if not isinstance(c, dict):
            continue
            
        # Get claim text
        claim_text = c.get("claim_text") or c.get("claim") or ""
        if not claim_text or not str(claim_text).strip():
            continue
        
        # Build valid claim object with required fields
        valid_claim = {
            "claim_text": str(claim_text).strip(),
            "supporting_evidence": str(c.get("supporting_evidence", "")).strip() or "N/A",
            "confidence_score": float(c.get("confidence_score", 0.5))
        }
        
        valid_claims.append(valid_claim)
    
    if not valid_claims:
        st.info("No valid claims extracted.")
        return

    # Create DataFrame
    df = pd.DataFrame(valid_claims)
    
    # Display with proper height
    st.dataframe(
        df, 
        use_container_width=True, 
        height=min(300, len(valid_claims) * 40 + 50),
        hide_index=True
    )


# =========================================================
# COMPACT WORD CLOUD
# =========================================================
def render_wordcloud(text):
    st.markdown("### Word Cloud")

    if not text or not text.strip():
        st.info("No text available for word cloud.")
        return

    # Process text to get word frequencies
    words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())
    
    if len(words) < 10:
        st.info("Not enough words for word cloud.")
        return
    
    word_counts = Counter(words)
    top_words = word_counts.most_common(50)
    
    # Prepare data for ECharts
    max_count = top_words[0][1] if top_words else 1
    data_list = []
    for word, count in top_words:
        scaled_value = int((count / max_count) * 100) + 20
        data_list.append({"name": word, "value": scaled_value})
    
    chart_id = f"wordcloud-{uuid.uuid4().hex[:8]}"
    
    echarts_html = f"""
    <div id="{chart_id}" style="width: 100%; height: 350px; background-color: transparent; border-radius: 10px;"></div>
    <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/echarts-wordcloud@2.1.0/dist/echarts-wordcloud.min.js"></script>
    <script type="text/javascript">
        (function() {{
            var chartDom = document.getElementById('{chart_id}');
            if (!chartDom) return;
            
            var myChart = echarts.init(chartDom);
            var originalData = {json.dumps(data_list)};
            
            var option = {{
                tooltip: {{
                    show: true,
                    formatter: function(params) {{
                        return params.name;
                    }}
                }},
                series: [{{
                    type: 'wordCloud',
                    sizeRange: [14, 50],
                    rotationRange: [0, 0],
                    gridSize: 10,
                    shape: 'circle',
                    width: '95%',
                    height: '95%',
                    drawOutOfBound: false,
                    textStyle: {{
                        fontFamily: 'sans-serif',
                        fontWeight: 'bold',
                        color: '#ffffff'
                    }},
                    emphasis: {{
                        focus: 'self',
                        textStyle: {{
                            shadowBlur: 20,
                            shadowColor: '#6366f1',
                            textBorderColor: '#6366f1',
                            textBorderWidth: 2
                        }}
                    }},
                    data: originalData
                }}]
            }};
            
            myChart.setOption(option);
            
            // Hover behavior
            myChart.on('mouseover', function(params) {{
                var newData = originalData.map(function(item) {{
                    if (item.name === params.name) {{
                        return {{
                            name: item.name,
                            value: item.value,
                            textStyle: {{
                                color: '#ffffff',
                                shadowBlur: 25,
                                shadowColor: '#6366f1',
                                textBorderColor: '#6366f1',
                                textBorderWidth: 3
                            }}
                        }};
                    }} else {{
                        return {{
                            name: item.name,
                            value: item.value,
                            textStyle: {{
                                color: 'rgba(255, 255, 255, 0.4)'
                            }}
                        }};
                    }}
                }});
                
                myChart.setOption({{
                    series: [{{
                        data: newData
                    }}]
                }});
            }});
            
            myChart.on('mouseout', function(params) {{
                myChart.setOption({{
                    series: [{{
                        data: originalData
                    }}]
                }});
            }});
            
            window.addEventListener('resize', function() {{
                myChart.resize();
            }});
        }})();
    </script>
    """
    
    st.components.v1.html(echarts_html, height=400)
