from neo4j import GraphDatabase

URI = "bolt://localhost:7687"
USER = "memgraph"
PASSWORD = "memgraph"

driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))

def run_query(query):
    with driver.session() as session:
        return [r.data() for r in session.run(query)]

def high_risk_functions():
    return run_query("""
        MATCH (f:Function)
        WHERE size(f.risks) > 0
        RETURN f.name AS function, f.risks AS risks
    """)

def dependency_hotspots():
    return run_query("""
        MATCH (f:Function)<-[:CALLS]-()
        RETURN f.name AS function, count(*) AS fan_in
        ORDER BY fan_in DESC
        LIMIT 10
    """)

def unknown_complexity():
    return run_query("""
        MATCH (f:Function)
        WHERE f.complexity = "unknown"
        RETURN f.name AS function
    """)
