import json
import subprocess
from typing import List, Dict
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

# =========================================================
# 📊 CONTEXT BUILDER - Fetch relevant graph data
# =========================================================
def get_graph_context() -> Dict:
    """
    Fetch comprehensive context from the graph database
    """
    with driver.session() as session:
        # Get all functions with their metadata
        functions = session.run("""
            MATCH (f:Function)
            RETURN 
                f.name AS name,
                f.risk_level AS risk_level,
                f.complexity AS complexity,
                f.purpose AS purpose,
                f.responsibility AS responsibility,
                f.risks AS risks
            ORDER BY 
                CASE f.risk_level
                    WHEN 'high' THEN 1
                    WHEN 'medium' THEN 2
                    ELSE 3
                END,
                f.name
        """).data()
        
        # Get function calls (relationships)
        calls = session.run("""
            MATCH (f:Function)-[:CALLS]->(g:Function)
            RETURN f.name AS caller, g.name AS callee
        """).data()
        
        # Get file metrics
        file_info = session.run("""
            MATCH (f:File)
            RETURN 
                f.name AS file,
                f.import_count AS import_count,
                f.global_var_count AS global_var_count,
                f.local_var_count AS local_var_count
        """).data()
        
        # Get dependency hotspots
        hotspots = session.run("""
            MATCH (caller:Function)-[:CALLS]->(f:Function)
            RETURN 
                f.name AS function,
                count(caller) AS fan_in
            ORDER BY fan_in DESC
            LIMIT 5
        """).data()
        
        # Get summary statistics
        stats = session.run("""
            MATCH (f:Function)
            RETURN 
                count(f) AS total_functions,
                sum(CASE WHEN f.risk_level = 'high' THEN 1 ELSE 0 END) AS high_risk,
                sum(CASE WHEN f.risk_level = 'medium' THEN 1 ELSE 0 END) AS medium_risk,
                sum(CASE WHEN f.risk_level = 'low' THEN 1 ELSE 0 END) AS low_risk
        """).data()[0]
        
        return {
            "functions": functions,
            "calls": calls,
            "file_info": file_info[0] if file_info else {},
            "hotspots": hotspots,
            "stats": stats
        }

# =========================================================
# 🤖 CHAT AGENT - Answer questions using LLM
# =========================================================
def chat_with_project(question: str) -> str:
    """
    Answer questions about the analyzed codebase using AI
    
    Args:
        question: User's natural language question
        
    Returns:
        AI-generated answer based on graph data
    """
    
    # Fetch context from graph
    context = get_graph_context()
    
    # Build prompt with context
    prompt = f"""You are a senior software engineer analyzing a Python codebase.

CODEBASE ANALYSIS CONTEXT:
========================

SUMMARY STATISTICS:
- Total Functions: {context['stats']['total_functions']}
- High Risk Functions: {context['stats']['high_risk']}
- Medium Risk Functions: {context['stats']['medium_risk']}
- Low Risk Functions: {context['stats']['low_risk']}

FILE INFORMATION:
{json.dumps(context['file_info'], indent=2)}

TOP DEPENDENCY HOTSPOTS (most called functions):
{json.dumps(context['hotspots'], indent=2)}

HIGH-RISK FUNCTIONS:
{json.dumps([f for f in context['functions'] if f.get('risk_level') == 'high'], indent=2)}

MEDIUM-RISK FUNCTIONS:
{json.dumps([f for f in context['functions'] if f.get('risk_level') == 'medium'], indent=2)}

ALL FUNCTION CALLS:
{json.dumps(context['calls'][:20], indent=2)}  # First 20 calls

========================

USER QUESTION: {question}

Provide a clear, concise answer based ONLY on the analysis data above.
If the data doesn't contain enough information, say so.
Be specific and reference actual function names, risk levels, and metrics.
Keep your answer under 200 words.

ANSWER:"""

    try:
        # Call Ollama
        result = subprocess.run(
            ["ollama", "run", OLLAMA_MODEL],
            input=prompt,
            text=True,
            capture_output=True,
            timeout=60,
        )
        
        answer = result.stdout.strip()
        
        # Clean up the response
        if answer:
            return answer
        else:
            return "I couldn't generate an answer. Please try rephrasing your question."
            
    except subprocess.TimeoutExpired:
        return "⏱️ Response timed out. Please try a simpler question."
    
    except Exception as e:
        return f"❌ Error: {str(e)}"

# =========================================================
# 🎯 SPECIFIC QUERY HANDLERS
# =========================================================
def why_is_risky(function_name: str) -> str:
    """
    Explain why a specific function is risky
    """
    with driver.session() as session:
        result = session.run("""
            MATCH (f:Function {name: $name})
            RETURN 
                f.risk_level AS risk_level,
                f.risks AS risks,
                f.responsibility AS responsibility,
                f.complexity AS complexity
        """, name=function_name).data()
        
        if not result:
            return f"Function '{function_name}' not found in the analysis."
        
        func = result[0]
        
        if func['risk_level'] == 'low':
            return f"✅ '{function_name}' is marked as LOW risk. No significant concerns identified."
        
        risk_explanation = f"""
🚨 RISK ANALYSIS: {function_name}

Risk Level: {func['risk_level'].upper()}
Complexity: {func['complexity']}

Responsibility:
{func['responsibility']}

Identified Risks:
"""
        for idx, risk in enumerate(func['risks'] or [], 1):
            risk_explanation += f"{idx}. {risk}\n"
        
        return risk_explanation.strip()


def which_file_to_refactor() -> str:
    """
    Recommend which file/functions to refactor first
    """
    context = get_graph_context()
    
    # Priority: high risk + high fan-in (dependency hotspots)
    high_risk = [f['name'] for f in context['functions'] if f.get('risk_level') == 'high']
    hotspot_names = [h['function'] for h in context['hotspots'][:3]]
    
    priority_functions = list(set(high_risk) & set(hotspot_names))
    
    recommendation = f"""
🔧 REFACTORING RECOMMENDATIONS

HIGH PRIORITY (High Risk + High Dependencies):
"""
    if priority_functions:
        for func in priority_functions:
            recommendation += f"  • {func}\n"
    else:
        recommendation += "  None (no overlap between high-risk and hotspots)\n"

    recommendation += f"\nHIGH RISK FUNCTIONS:\n"
    for func in high_risk[:5]:
        recommendation += f"  • {func}\n"
    
    recommendation += f"\nDEPENDENCY HOTSPOTS (most used):\n"
    for h in context['hotspots'][:5]:
        recommendation += f"  • {h['function']} (called {h['fan_in']} times)\n"
    
    return recommendation.strip()

# =========================================================
# 🧪 CLI TEST
# =========================================================
if __name__ == "__main__":
    print("=== Testing Chat Agent ===\n")
    
    # Test general question
    print("Q: What are the main risks in this codebase?")
    print(chat_with_project("What are the main risks in this codebase?"))
    print("\n" + "="*50 + "\n")
    
    # Test refactoring recommendation
    print("Q: Which file should I refactor first?")
    print(which_file_to_refactor())
