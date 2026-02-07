import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from sqlalchemy import create_engine, MetaData, Table, Column, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import select
from sqlalchemy.exc import IntegrityError

from code_pipeline.static_analysis import (
    analyze_code,
    analyze_code_from_string,
    save_output,
)
from code_pipeline.memgraph_writer import write_graph
from code_pipeline.ollama_responser import enrich_graph

# =========================================================
# 🔌 Reuse SAME INSIGHTS DB as text pipeline
# =========================================================
DATABASE_URL_INSIGHTS = "postgresql+psycopg2://postgres:postgres@localhost:5432/insights_db"
engine_insights = create_engine(DATABASE_URL_INSIGHTS)
metadata = MetaData()

# =========================================================
# 📦 Code cache table (SAME DB)
# =========================================================
code_cache = Table(
    "code_cache",
    metadata,
    Column("code_hash", String(64), primary_key=True),
    Column("result", JSONB, nullable=False),
)

metadata.create_all(engine_insights)

# =========================================================
# 🔑 Helpers (UNCHANGED)
# =========================================================
def compute_code_hash(code: str) -> str:
    return hashlib.sha256(code.strip().encode("utf-8")).hexdigest()


def check_cache(code_hash: str):
    with engine_insights.connect() as conn:
        row = conn.execute(
            select(code_cache.c.result).where(code_cache.c.code_hash == code_hash)
        ).fetchone()
        return row[0] if row else None


def save_cache(code_hash: str, result: dict):
    with engine_insights.begin() as conn:
        try:
            conn.execute(
                code_cache.insert().values(
                    code_hash=code_hash,
                    result=result,
                )
            )
        except IntegrityError:
            pass

# =========================================================
# 🚀 Pipeline runners (EXISTING – DO NOT TOUCH)
# =========================================================
def run_pipeline_from_string(code: str):
    code_hash = compute_code_hash(code)
    cached = check_cache(code_hash)
    if cached:
        return {"status": "cached", "result": cached}

    result = analyze_code_from_string(code)
    if "error" in result:
        return result

    save_output(result)
    write_graph(result)
    enrich_graph()

    final_result = {"status": "success"}
    save_cache(code_hash, final_result)
    return final_result


def run_pipeline_from_file(file_path: str):
    with open(file_path, "r", encoding="utf-8") as f:
        code = f.read()

    code_hash = compute_code_hash(code)
    cached = check_cache(code_hash)
    if cached:
        return {"status": "cached", "result": cached}

    result = analyze_code(file_path)
    if "error" in result:
        return result

    save_output(result)
    write_graph(result)
    enrich_graph()

    final_result = {"status": "success"}
    save_cache(code_hash, final_result)
    return final_result

# =========================================================
# 🌐 NEW: GitHub Repository Pipeline (TOP‑LEVEL ✔)
# =========================================================
def run_pipeline_from_github(repo_url: str):
    """
    Accepts a GitHub REPOSITORY URL (not file URL),
    clones repo, analyzes all .py files,
    reuses existing pipeline logic without changes.
    """

    # 🚫 Reject file URLs
    if "/blob/" in repo_url:
        return {
            "error": "Please provide a GitHub repository URL, not a file URL."
        }

    temp_dir = Path(tempfile.mkdtemp(prefix="repo_"))

    try:
        # 📥 Clone repository
        subprocess.run(
            ["git", "clone", "--depth", "1", repo_url, str(temp_dir)],
            check=True,
            capture_output=True,
            text=True,
        )

        py_files = list(temp_dir.rglob("*.py"))
        if not py_files:
            return {"error": "No Python files found in repository"}

        # 🔑 Hash entire repo content
        combined_code = ""
        for f in py_files:
            try:
                combined_code += f.read_text(encoding="utf-8") + "\n"
            except Exception:
                continue

        code_hash = compute_code_hash(combined_code)
        cached = check_cache(code_hash)
        if cached:
            return {"status": "cached", "result": cached}

        # 🔍 Analyze each file
        for f in py_files:
            result = analyze_code(str(f))
            if "error" in result:
                return result
            save_output(result)
            write_graph(result)

        enrich_graph()

        final_result = {"status": "success"}
        save_cache(code_hash, final_result)
        return final_result

    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)

