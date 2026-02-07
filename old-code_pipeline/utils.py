# utils.py
from typing import List, Dict, Set

def build_tree(
    edges: List[Dict],
    risky_functions: Set[str],
    medium_risky_functions: Set[str] = None,   # 🔥 ADDITIVE (safe default)
) -> Dict:
    """
    Convert edge list into ECharts tree structure
    ✅ No circular references
    ✅ Streamlit JSON safe
    """

    if medium_risky_functions is None:
        medium_risky_functions = set()

    # parent -> [children]
    children_map: Dict[str, List[str]] = {}
    all_nodes: Set[str] = set()
    child_nodes: Set[str] = set()

    # ----------------------
    # Build adjacency
    # ----------------------
    for edge in edges:
        parent = edge["parent"]
        child = edge["child"]
        all_nodes.add(parent)
        all_nodes.add(child)
        child_nodes.add(child)
        children_map.setdefault(parent, []).append(child)

    # ----------------------
    # Recursive node builder
    # ----------------------
    def make_node(name: str) -> Dict:
        if name in risky_functions:
            color = "#ef4444"      # 🔴 High risk
        elif name in medium_risky_functions:
            color = "#eab308"      # 🟡 Medium risk (YELLOW)
        else:
            color = "#22c55e"      # 🟢 Low risk

        return {
            "name": name,
            "value": name,  # useful for click / tooltip
            "itemStyle": {
                "color": color
            },
            "children": [
                make_node(child)
                for child in children_map.get(name, [])
            ],
        }

    # ----------------------
    # Roots = never called
    # ----------------------
    roots = [n for n in all_nodes if n not in child_nodes]

    # Single root → return directly
    if len(roots) == 1:
        return make_node(roots[0])

    # Multiple roots → virtual root
    return {
        "name": "Codebase",
        "value": "Codebase",
        "children": [make_node(r) for r in sorted(roots)],
    }

