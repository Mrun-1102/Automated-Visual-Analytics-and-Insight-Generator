import json
from pathlib import Path
from stage5_insights.graph_queries import (
    high_risk_functions,
    dependency_hotspots,
    unknown_complexity
)

BASE_DIR = Path(__file__).parent
OUTPUT_DIR = BASE_DIR / "outputs"

def save(filename, data):
    OUTPUT_DIR.mkdir(exist_ok=True)
    path = OUTPUT_DIR / filename
    with open(path, "w") as f:
        json.dump(data, f, indent=2)

if __name__ == "__main__":
    save(
        "risk_summary.json",
        high_risk_functions()
    )
    save(
        "dependency_hotspots.json",
        dependency_hotspots()
    )
    save(
        "complexity_report.json",
        unknown_complexity()
    )
    print("Stage 5: Insights generated successfully")

