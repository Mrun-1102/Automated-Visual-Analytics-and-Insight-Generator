import json
from neo4j import GraphDatabase
from pathlib import Path

# -------------------------
# Memgraph connection
# -------------------------
URI = "bolt://localhost:7687"
USER = "memgraph"
PASSWORD = "memgraph"
driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))

# ==========================================================
# 🔥 CLEAR OLD GRAPH DATA (VERY IMPORTANT)
# ==========================================================
def clear_graph(session):
    session.run("MATCH (n) DETACH DELETE n")

# ==========================================================
# WRITE GRAPH
# ==========================================================
def write_graph(data: dict):
    with driver.session() as session:
        # 1️⃣ Clear old data so latest analysis is shown
        clear_graph(session)

        # -------------------------
        # 📄 FILE NODE (🔥 ADDITIVE ONLY)
        # -------------------------
        session.run(
            """
            MERGE (f:File {name: $name})
            SET
                f.imports = $imports,
                f.global_vars = $global_vars,
                f.local_vars = $local_vars,
                f.system_vars = $system_vars,
                f.import_count = $import_count,
                f.global_var_count = $global_var_count,
                f.local_var_count = $local_var_count,
                f.system_var_count = $system_var_count
            """,
            name=data.get("file", "unknown"),
            imports=data.get("imports", []),
            global_vars=data.get("global_vars", []),
            local_vars=data.get("local_vars", []),
            system_vars=data.get("system_vars", []),
            import_count=data.get("import_count", 0),
            global_var_count=data.get("global_var_count", 0),
            local_var_count=data.get("local_var_count", 0),
            system_var_count=data.get("system_var_count", 0),
        )

        # -------------------------
        # Functions (UNCHANGED)
        # -------------------------
        for func in data.get("functions", []):
            session.run(
                """
                MERGE (f:Function {name: $name})
                """,
                name=func
            )

        # -------------------------
        # Classes (UNCHANGED)
        # -------------------------
        for cls in data.get("classes", []):
            session.run(
                """
                MERGE (c:Class {name: $name})
                """,
                name=cls
            )

        # -------------------------
        # Modules / Imports (UNCHANGED)
        # -------------------------
        for module in data.get("imports", []):
            session.run(
                """
                MERGE (m:Module {name: $name})
                """,
                name=module
            )

        # -------------------------
        # Function Calls (UNCHANGED)
        # -------------------------
        for call in data.get("calls", []):
            session.run(
                """
                MERGE (a:Function {name: $from_name})
                MERGE (b:Function {name: $to_name})
                MERGE (a)-[:CALLS]->(b)
                """,
                from_name=call["from"],
                to_name=call["to"]
            )

        # -------------------------
        # Function → Module usage (UNCHANGED)
        # -------------------------
        for func in data.get("functions", []):
            for module in data.get("imports", []):
                session.run(
                    """
                    MATCH (f:Function {name: $func})
                    MATCH (m:Module {name: $module})
                    MERGE (f)-[:USES_MODULE]->(m)
                    """,
                    func=func,
                    module=module
                )

# ==========================================================
# CLI ENTRY (UNCHANGED)
# ==========================================================
if __name__ == "__main__":
    input_path = Path("outputs/stage2_output.json")
    if not input_path.exists():
        raise FileNotFoundError("❌ outputs/stage2_output.json not found")

    data = json.loads(input_path.read_text())
    write_graph(data)
    print("✅ Stage 3: Memgraph updated with latest analysis")

