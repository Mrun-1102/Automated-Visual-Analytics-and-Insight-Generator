# utils.py
from typing import List, Dict, Set

def build_tree(
    edges: List[Dict],
    risky_functions: Set[str],
    medium_risky_functions: Set[str] = None,
) -> Dict:
    """
    Convert edge list into ECharts tree structure
    ✅ No circular references
    ✅ Streamlit JSON safe
    ✅ Handles cycles gracefully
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
    # Recursive node builder WITH CYCLE DETECTION
    # ----------------------
    def make_node(name: str, visited: Set[str] = None) -> Dict:
        """
        Build tree node recursively, detecting cycles
        
        Args:
            name: Function name
            visited: Set of already visited nodes in current path
        """
        if visited is None:
            visited = set()
        
        # 🔥 CYCLE DETECTION: Stop if we've seen this node before
        if name in visited:
            # Return leaf node (no children) to break the cycle
            if name in risky_functions:
                color = "#ef4444"      # 🔴 High risk
            elif name in medium_risky_functions:
                color = "#eab308"      # 🟡 Medium risk
            else:
                color = "#22c55e"      # 🟢 Low risk
            
            return {
                "name": f"{name} (↻)",  # Mark as circular
                "value": name,
                "itemStyle": {
                    "color": color,
                    "borderColor": "#ffffff",
                    "borderWidth": 2
                },
                "children": []  # No children to break cycle
            }
        
        # Add current node to visited set
        new_visited = visited | {name}
        
        # Determine color
        if name in risky_functions:
            color = "#ef4444"      # 🔴 High risk
        elif name in medium_risky_functions:
            color = "#eab308"      # 🟡 Medium risk
        else:
            color = "#22c55e"      # 🟢 Low risk

        return {
            "name": name,
            "value": name,
            "itemStyle": {
                "color": color
            },
            "children": [
                make_node(child, new_visited)
                for child in children_map.get(name, [])
            ],
        }

    # ----------------------
    # Roots = never called
    # ----------------------
    roots = [n for n in all_nodes if n not in child_nodes]

    # If no roots found (all nodes are called by something)
    # Pick the first node as root
    if not roots:
        roots = [sorted(all_nodes)[0]] if all_nodes else []

    # Single root → return directly
    if len(roots) == 1:
        return make_node(roots[0])

    # Multiple roots → virtual root
    return {
        "name": "Codebase",
        "value": "Codebase",
        "itemStyle": {
            "color": "#64748b"
        },
        "children": [make_node(r) for r in sorted(roots)],
    }
