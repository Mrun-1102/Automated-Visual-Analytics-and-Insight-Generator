import json
import subprocess
from pathlib import Path
from neo4j import GraphDatabase

# -------------------------
# Memgraph connection
# -------------------------
URI = "bolt://localhost:7687"
USER = "memgraph"
PASSWORD = "memgraph"
driver = GraphDatabase.driver(
    URI,
    auth=(USER, PASSWORD),
    encrypted=False
)

# -------------------------
# Ollama model
# -------------------------
OLLAMA_MODEL = "gemma3:4b"

# -------------------------
# Helpers
# -------------------------
def extract_json(text: str):
    try:
        start = text.index("{")
        end = text.rindex("}") + 1
        return json.loads(text[start:end])
    except Exception:
        return None


def run_ollama(prompt: str) -> dict:
    try:
        result = subprocess.run(
            ["ollama", "run", OLLAMA_MODEL],
            input=prompt,
            text=True,
            capture_output=True,
            timeout=90,
        )
        parsed = extract_json(result.stdout)
        if parsed:
            return parsed
    except subprocess.TimeoutExpired:
        pass

    # 🔒 SAFE FALLBACK
    return {
        "purpose": "Unable to infer purpose",
        "responsibility": "Insufficient information available",
        "dependencies": [],
        "complexity": "unknown",
        "risk_level": "low",
        "risks": [],
    }

# -------------------------
# Fetch functions
# -------------------------
def get_functions(session):
    return session.run(
        """
        MATCH (f:Function)
        OPTIONAL MATCH (f)-[:CALLS]->(g:Function)
        RETURN f.name AS function, collect(g.name) AS calls
        """
    )

# -------------------------
# 🔥 NEW: Risk fallback logic (ADD ONLY)
# -------------------------
def ensure_risk_explanation(reasoning: dict) -> dict:
    risk_level = reasoning.get("risk_level", "low")
    risks = reasoning.get("risks") or []

    if risk_level == "high" and not risks:
        risks = [
            "This function performs operations that may lead to security vulnerabilities, data corruption, or unsafe execution paths."
        ]

    elif risk_level == "medium" and not risks:
        risks = [
            "This function has moderate complexity or indirect dependencies that could lead to maintainability or reliability issues."
        ]

    reasoning["risks"] = risks
    return reasoning

# -------------------------
# Enrich graph
# -------------------------
def enrich_graph():
    prompt_path = (
        Path(__file__).resolve().parent / "prompts" / "function_reasoning.txt"
    )
    prompt_template = prompt_path.read_text(encoding="utf-8")

    with driver.session() as session:
        for record in get_functions(session):
            function_name = record["function"]
            calls = record["calls"]

            prompt = (
                prompt_template
                .replace("{{function_name}}", function_name)
                .replace(
                    "{{called_functions}}",
                    ", ".join(calls) if calls else "None",
                )
            )

            reasoning = run_ollama(prompt)

            # 🔥 APPLY SAFETY LOGIC (ADD ONLY)
            reasoning = ensure_risk_explanation(reasoning)

            session.run(
                """
                MATCH (f:Function {name: $name})
                SET
                    f.purpose = $purpose,
                    f.responsibility = $responsibility,
                    f.dependencies = $dependencies,
                    f.complexity = $complexity,
                    f.risk_level = $risk_level,
                    f.risks = $risks
                """,
                name=function_name,
                purpose=reasoning.get("purpose", ""),
                responsibility=reasoning.get("responsibility", ""),
                dependencies=reasoning.get("dependencies", []),
                complexity=reasoning.get("complexity", "unknown"),
                risk_level=reasoning.get("risk_level", "low"),
                risks=reasoning.get("risks", []),
            )

# -------------------------
# CLI entry
# -------------------------
if __name__ == "__main__":
    enrich_graph()
    print("✅ Stage 4: Ollama reasoning + risk_level stored in graph")

