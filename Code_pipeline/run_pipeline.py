import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path
import time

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
# 📌 Reuse SAME INSIGHTS DB as text pipeline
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
# 🚀 Pipeline runners (EXISTING — DO NOT TOUCH)
# =========================================================
def run_pipeline_from_string(code: str):
    """Analyze Python code from a string"""
    if not code or not code.strip():
        return {"error": "Empty code provided"}
    
    code_hash = compute_code_hash(code)
    cached = check_cache(code_hash)
    if cached:
        return {"status": "cached", "result": cached}

    try:
        result = analyze_code_from_string(code)
        if "error" in result:
            return result

        save_output(result)
        write_graph(result)
        enrich_graph()

        final_result = {"status": "success"}
        save_cache(code_hash, final_result)
        return final_result
    except Exception as e:
        return {"error": f"Analysis failed: {str(e)}"}


def run_pipeline_from_file(file_path: str):
    """Analyze Python code from a file"""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            code = f.read()
    except Exception as e:
        return {"error": f"Could not read file: {str(e)}"}

    if not code or not code.strip():
        return {"error": "File is empty"}

    code_hash = compute_code_hash(code)
    cached = check_cache(code_hash)
    if cached:
        return {"status": "cached", "result": cached}

    try:
        result = analyze_code(file_path)
        if "error" in result:
            return result

        save_output(result)
        write_graph(result)
        enrich_graph()

        final_result = {"status": "success"}
        save_cache(code_hash, final_result)
        return final_result
    except Exception as e:
        return {"error": f"Analysis failed: {str(e)}"}

# =========================================================
# 🌐 IMPROVED: GitHub Repository Pipeline
# =========================================================
def should_skip_file(file_path: Path) -> bool:
    """
    Smart filtering to skip unnecessary files
    """
    # Skip common non-essential directories
    skip_dirs = {
        "venv", "env", ".venv", 
        "node_modules", "__pycache__", 
        ".git", ".pytest_cache",
        "tests", "test", "migrations",
        "docs", "examples", "scripts",
        ".github", ".vscode", ".idea",
        "build", "dist", ".tox",
        "htmlcov", "coverage",
        ".mypy_cache", ".ruff_cache"
    }
    
    # Check if file is in a skip directory
    for part in file_path.parts:
        if part in skip_dirs:
            return True
    
    # Skip test files
    if "test_" in file_path.name or "_test.py" in file_path.name:
        return True
    
    # Skip setup/config files
    skip_files = {
        "setup.py", "conftest.py", "__init__.py",
        "manage.py", "wsgi.py", "asgi.py"
    }
    if file_path.name in skip_files:
        return True
    
    # Skip very large files (> 500 KB)
    try:
        if file_path.stat().st_size > 500_000:
            return True
    except:
        pass
    
    return False


def run_pipeline_from_github(repo_url: str, max_files: int = 50, timeout: int = 300):
    """
    ✅ FIXED VERSION with better timeout handling and progress tracking
    
    Accepts a GitHub REPOSITORY URL (not file URL),
    clones repo, analyzes Python files INCREMENTALLY,
    with smart filtering and file limits
    
    Args:
        repo_url: GitHub repository URL
        max_files: Maximum number of files to analyze (default: 50)
        timeout: Timeout for git clone in seconds (default: 300 = 5 minutes)
    
    Returns:
        dict: Result with status, analyzed_files, failed_files, total_files
    """

    # Input validation
    if not repo_url or not repo_url.strip():
        return {"error": "Repository URL is empty"}

    # 🚫 Reject file URLs
    if "/blob/" in repo_url or "/tree/" in repo_url:
        return {
            "error": "Please provide a GitHub repository URL (e.g., https://github.com/user/repo), not a file or tree URL"
        }

    # Validate URL format
    if not repo_url.startswith(("http://", "https://", "git@")):
        return {"error": "Invalid repository URL format. Use https://github.com/user/repo"}

    temp_dir = Path(tempfile.mkdtemp(prefix="repo_"))

    try:
        # 📥 Clone repository with INCREASED TIMEOUT and better error handling
        print(f"📥 Cloning repository: {repo_url}")
        print(f"⏱️  Timeout set to {timeout} seconds")
        
        start_time = time.time()
        
        try:
            result = subprocess.run(
                ["git", "clone", "--depth", "1", repo_url, str(temp_dir)],
                check=True,
                capture_output=True,
                text=True,
                timeout=timeout  # ✅ CONFIGURABLE TIMEOUT (default: 5 minutes)
            )
            
            clone_time = time.time() - start_time
            print(f"✅ Clone completed in {clone_time:.1f} seconds")
            
        except subprocess.TimeoutExpired:
            return {
                "error": f"Repository cloning timed out after {timeout} seconds. This could be because:\n"
                        f"• The repository is very large\n"
                        f"• Your internet connection is slow\n"
                        f"• GitHub is experiencing issues\n\n"
                        f"Try:\n"
                        f"• Using a smaller repository first\n"
                        f"• Checking your internet connection\n"
                        f"• Trying again later"
            }
        
        except subprocess.CalledProcessError as e:
            error_msg = e.stderr if e.stderr else str(e)
            
            # Better error messages
            if "fatal: could not read Username" in error_msg or "Authentication failed" in error_msg:
                return {
                    "error": "Repository is private or does not exist.\n\n"
                            "Make sure:\n"
                            "• The URL is correct\n"
                            "• The repository is public\n"
                            "• You have internet access"
                }
            elif "fatal: repository" in error_msg and "not found" in error_msg:
                return {
                    "error": f"Repository not found: {repo_url}\n\n"
                            "Check if:\n"
                            "• The URL is typed correctly\n"
                            "• The repository exists\n"
                            "• The repository hasn't been renamed or deleted"
                }
            else:
                return {"error": f"Git clone failed: {error_msg}"}

        # 🔍 Find Python files with smart filtering
        print("🔍 Scanning for Python files...")
        all_py_files = list(temp_dir.rglob("*.py"))
        py_files = [f for f in all_py_files if not should_skip_file(f)]
        
        if not py_files:
            return {
                "error": f"No Python files found in repository.\n\n"
                        f"Found {len(all_py_files)} .py files total, but all were filtered out "
                        f"(tests, configs, __init__.py, etc.)\n\n"
                        f"This might be:\n"
                        f"• A non-Python repository\n"
                        f"• A repository with only test/config files\n"
                        f"• A repository structure we don't recognize"
            }

        # 📊 Limit number of files
        original_count = len(py_files)
        if len(py_files) > max_files:
            print(f"⚠️  Found {len(py_files)} files, analyzing top {max_files}")
            # Sort by size (smaller files first for faster processing)
            py_files = sorted(py_files, key=lambda f: f.stat().st_size)[:max_files]
        
        print(f"📂 Analyzing {len(py_files)} Python files (filtered from {original_count} candidates)...")

        # 🔑 Hash for caching (use first 10 file hashes)
        sample_hashes = []
        for f in py_files[:10]:
            try:
                content = f.read_text(encoding="utf-8")
                sample_hashes.append(compute_code_hash(content))
            except Exception as e:
                print(f"    ⚠️  Could not read {f.name}: {e}")
                continue
        
        if not sample_hashes:
            return {"error": "Could not read any files for analysis"}
        
        combined_hash = hashlib.sha256(
            "".join(sample_hashes).encode("utf-8")
        ).hexdigest()

        # Check cache
        cached = check_cache(combined_hash)
        if cached:
            print("✅ Using cached analysis")
            return {
                "status": "cached",
                "result": cached,
                "analyzed_files": len(py_files),
                "failed_files": 0,
                "total_files": len(py_files)
            }

        # 🔍 Analyze each file INCREMENTALLY with better error handling
        analyzed_count = 0
        failed_count = 0
        failed_files = []
        
        for idx, f in enumerate(py_files, 1):
            try:
                print(f"  [{idx}/{len(py_files)}] Analyzing {f.name}...")
                
                # Read file content
                try:
                    content = f.read_text(encoding="utf-8")
                except Exception as e:
                    print(f"    ⚠️  Could not read file: {e}")
                    failed_count += 1
                    failed_files.append(f.name)
                    continue
                
                # Skip empty files
                if not content.strip():
                    print(f"    ⚠️  Skipped (empty file)")
                    failed_count += 1
                    failed_files.append(f.name)
                    continue
                
                # Analyze
                result = analyze_code(str(f))
                
                if "error" in result:
                    print(f"    ⚠️  Analysis error: {result['error']}")
                    failed_count += 1
                    failed_files.append(f.name)
                    continue
                
                # Save results
                save_output(result)
                write_graph(result)
                analyzed_count += 1
                print(f"    ✅ Success")
                
            except Exception as e:
                print(f"    ⚠️  Unexpected error: {e}")
                failed_count += 1
                failed_files.append(f.name)
                continue

        # Check if we got any successful analysis
        if analyzed_count == 0:
            return {
                "error": f"Failed to analyze any files. All {len(py_files)} files had errors.\n\n"
                        f"First few failures: {', '.join(failed_files[:3])}\n\n"
                        f"This might be because:\n"
                        f"• The Python files have syntax errors\n"
                        f"• The files use unsupported Python features\n"
                        f"• The analysis pipeline has issues"
            }

        # 🤖 Run AI enrichment ONCE after all files
        print("🤖 Running AI enrichment...")
        try:
            enrich_graph()
        except Exception as e:
            print(f"⚠️  AI enrichment failed: {e}")
            # Don't fail the whole pipeline if enrichment fails

        # Save to cache
        final_result = {
            "status": "success",
            "analyzed_files": analyzed_count,
            "failed_files": failed_count,
            "total_files": len(py_files),
            "original_file_count": original_count
        }
        save_cache(combined_hash, final_result)
        
        print(f"✅ Analysis complete: {analyzed_count} files analyzed, {failed_count} skipped")
        if failed_count > 0:
            print(f"   Failed files: {', '.join(failed_files[:5])}{'...' if len(failed_files) > 5 else ''}")
        
        return final_result

    except Exception as e:
        return {"error": f"Unexpected error during repository analysis: {str(e)}"}
    
    finally:
        # Cleanup with better error handling
        try:
            shutil.rmtree(temp_dir, ignore_errors=True)
        except Exception as e:
            print(f"⚠️  Could not clean up temporary directory: {e}")
