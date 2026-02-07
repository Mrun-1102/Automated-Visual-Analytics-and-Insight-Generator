from neo4j import GraphDatabase

# =========================
# Neo4j / Memgraph Connection
# =========================
URI = "bolt://localhost:7687"
USER = "memgraph"
PASSWORD = "memgraph"
driver = GraphDatabase.driver(
    URI,
    auth=(USER, PASSWORD),
    encrypted=False
)

# =========================
# Core Runner
# =========================
def run_query(query, params=None):
    with driver.session() as session:
        result = session.run(query, params or {})
        return [r.data() for r in result]

# =========================
# OPTIONAL: Clear graph
# =========================
def clear_graph():
    run_query("MATCH (n) DETACH DELETE n")

# =========================
# 🌳 Tree Graph (Function → Function)
# =========================
def get_function_calls():
    return run_query("""
        MATCH (f:Function)-[:CALLS]->(g:Function)
        RETURN
            f.name AS parent,
            g.name AS child
        ORDER BY parent, child
    """)

# =========================
# 🕸 Network Graph (🔥 risk_level EXPOSED – REQUIRED)
# =========================
def get_network_graph():
    data = run_query("""
        MATCH (f:Function)
        OPTIONAL MATCH (f)-[:CALLS]->(g:Function)
        RETURN
            collect(DISTINCT {
                id: f.name,
                name: f.name,
                risk_level: f.risk_level
            }) AS nodes,
            collect(DISTINCT {
                source: f.name,
                target: g.name
            }) AS edges
    """)
    if not data:
        return {"nodes": [], "edges": []}

    graph = data[0]

    # Remove NULL edges (important for ECharts)
    graph["edges"] = [
        e for e in graph["edges"] if e["target"] is not None
    ]
    return graph

# =========================
# 📊 Overview Metrics
# =========================
def overview():
    return {
        "functions": run_query(
            "MATCH (f:Function) RETURN count(f) AS count"
        )[0]["count"],
        "high_risk": run_query(
            "MATCH (f:Function) WHERE f.risk_level = 'high' RETURN count(f) AS count"
        )[0]["count"],
        "medium_risk": run_query(
            "MATCH (f:Function) WHERE f.risk_level = 'medium' RETURN count(f) AS count"
        )[0]["count"],
        "low_risk": run_query(
            "MATCH (f:Function) WHERE f.risk_level = 'low' RETURN count(f) AS count"
        )[0]["count"],
        "unknown_complexity": run_query(
            "MATCH (f:Function) WHERE f.complexity = 'unknown' RETURN count(f) AS count"
        )[0]["count"],
    }

# =========================
# 🚨 High Risk Functions
# =========================
def high_risk_functions():
    return run_query("""
        MATCH (f:Function)
        WHERE f.risk_level = 'high'
        RETURN
            f.name AS name,
            f.risks AS risks,
            f.responsibility AS responsibility
        ORDER BY name
    """)

# =========================
# ⚠️ Medium Risk Functions
# =========================
def medium_risk_functions():
    return run_query("""
        MATCH (f:Function)
        WHERE f.risk_level = 'medium'
        RETURN
            f.name AS name,
            f.risks AS risks,
            f.responsibility AS responsibility
        ORDER BY name
    """)

# =========================
# 🔥 Dependency Hotspots
# =========================
def dependency_hotspots():
    return run_query("""
        MATCH (caller:Function)-[:CALLS]->(f:Function)
        RETURN
            f.name AS name,
            count(caller) AS fan_in
        ORDER BY fan_in DESC
        LIMIT 10
    """)

# =========================
# 📃 All Functions
# =========================
def all_functions():
    return run_query("""
        MATCH (f:Function)
        RETURN
            f.name AS name,
            f.risk_level AS risk_level,
            f.complexity AS complexity
        ORDER BY name
    """)

# =========================================================
# 📄 File-level Imports & Variables (UNCHANGED)
# =========================================================
def get_file_metrics():
    data = run_query("""
        MATCH (f:File)
        RETURN
            f.name AS file,
            f.imports AS imports,
            f.global_vars AS global_vars,
            f.local_vars AS local_vars,
            f.system_vars AS system_vars,
            f.import_count AS import_count,
            f.global_var_count AS global_var_count,
            f.local_var_count AS local_var_count,
            f.system_var_count AS system_var_count
    """)
    if not data:
        return {
            "file": "",
            "imports": [],
            "global_vars": [],
            "local_vars": [],
            "system_vars": [],
            "import_count": 0,
            "global_var_count": 0,
            "local_var_count": 0,
            "system_var_count": 0,
        }
    return data[0]

# =========================================================
# 🆕 CHAT-SPECIFIC QUERIES
# =========================================================
def get_function_details(function_name: str):
    """
    Get detailed information about a specific function
    """
    result = run_query("""
        MATCH (f:Function {name: $name})
        OPTIONAL MATCH (f)-[:CALLS]->(called:Function)
        OPTIONAL MATCH (caller:Function)-[:CALLS]->(f)
        RETURN
            f.name AS name,
            f.risk_level AS risk_level,
            f.complexity AS complexity,
            f.purpose AS purpose,
            f.responsibility AS responsibility,
            f.risks AS risks,
            collect(DISTINCT called.name) AS calls,
            collect(DISTINCT caller.name) AS called_by
    """, {"name": function_name})
    
    return result[0] if result else None


def search_functions(keyword: str):
    """
    Search for functions containing a keyword
    """
    return run_query("""
        MATCH (f:Function)
        WHERE toLower(f.name) CONTAINS toLower($keyword)
        RETURN
            f.name AS name,
            f.risk_level AS risk_level,
            f.complexity AS complexity
        ORDER BY name
        LIMIT 20
    """, {"keyword": keyword})


def get_risky_call_chains():
    """
    Find call chains that lead to high-risk functions
    """
    return run_query("""
        MATCH path = (start:Function)-[:CALLS*1..3]->(end:Function)
        WHERE end.risk_level = 'high'
        AND start.name <> end.name
        RETURN
            start.name AS entry_point,
            end.name AS risky_function,
            length(path) AS chain_length
        ORDER BY chain_length DESC
        LIMIT 10
    """)


def get_isolated_functions():
    """
    Find functions that don't call anything and aren't called
    """
    return run_query("""
        MATCH (f:Function)
        WHERE NOT (f)-[:CALLS]->() 
        AND NOT ()-[:CALLS]->(f)
        RETURN
            f.name AS name,
            f.risk_level AS risk_level
        ORDER BY name
    """)


def get_complexity_distribution():
    """
    Get distribution of complexity levels
    """
    return run_query("""
        MATCH (f:Function)
        RETURN
            f.complexity AS complexity,
            count(f) AS count
        ORDER BY count DESC
    """)
