import ast
import json
from pathlib import Path
# ==========================================================
# CORE ANALYZER
# ==========================================================
class CodeAnalyzer(ast.NodeVisitor):
    def __init__(self, file_name: str):
        self.file_name = file_name
        # existing (DO NOT TOUCH behavior)
        self.functions = set()
        self.classes = set()
        self.imports = set()
        self.calls = []
        self.current_function = None
        # 🔥 NEW (added safely)
        self.global_vars = set()
        self.local_vars = set()
        self.system_vars = set()   # ✅ SYSTEM VARIABLES

    # ----------------------
    # IMPORTS
    # ----------------------
    def visit_Import(self, node):
        for alias in node.names:
            self.imports.add(alias.name.split(".")[0])
        self.generic_visit(node)

    def visit_ImportFrom(self, node):
        if node.module:
            self.imports.add(node.module.split(".")[0])
        self.generic_visit(node)

    # ----------------------
    # FUNCTIONS
    # ----------------------
    def visit_FunctionDef(self, node):
        self.functions.add(node.name)
        prev = self.current_function
        self.current_function = node.name
        # function arguments = local variables
        for arg in node.args.args:
            self.local_vars.add(arg.arg)
        self.generic_visit(node)
        self.current_function = prev

    # ----------------------
    # CLASSES
    # ----------------------
    def visit_ClassDef(self, node):
        self.classes.add(node.name)
        self.generic_visit(node)

    # ----------------------
    # ASSIGNMENTS (GLOBAL vs LOCAL)
    # ----------------------
    def visit_Assign(self, node):
        for target in node.targets:
            if isinstance(target, ast.Name):
                if self.current_function is None:
                    self.global_vars.add(target.id)
                else:
                    self.local_vars.add(target.id)
        self.generic_visit(node)

    def visit_AnnAssign(self, node):
        if isinstance(node.target, ast.Name):
            if self.current_function is None:
                self.global_vars.add(node.target.id)
            else:
                self.local_vars.add(node.target.id)
        self.generic_visit(node)

    # ----------------------
    # SYSTEM VARIABLES (MAGIC / DUNDER)
    # ----------------------
    def visit_Name(self, node):
        if node.id.startswith("__") and node.id.endswith("__"):
            self.system_vars.add(node.id)
        self.generic_visit(node)

    # ----------------------
    # FUNCTION CALLS
    # ----------------------
    def visit_Call(self, node):
        if not self.current_function:
            return
        if isinstance(node.func, ast.Name):
            self.calls.append({
                "from": self.current_function,
                "to": node.func.id,
                "file": self.file_name
            })
        elif isinstance(node.func, ast.Attribute):
            self.calls.append({
                "from": self.current_function,
                "to": node.func.attr,
                "file": self.file_name
            })
        self.generic_visit(node)

# ==========================================================
# ANALYZE FROM FILE
# ==========================================================
def analyze_code(file_path: str):
    file_path = Path(file_path)
    code = file_path.read_text(encoding="utf-8")
    return analyze_code_from_string(code, file_path.name)

# ==========================================================
# ANALYZE FROM STRING (PASTE INPUT)
# ==========================================================
def analyze_code_from_string(code: str, file_name: str = "pasted_code.py"):
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return {
            "error": "SyntaxError in uploaded/pasted code",
            "message": str(e),
            "line": e.lineno,
            "text": e.text
        }

    analyzer = CodeAnalyzer(file_name)
    analyzer.visit(tree)

    # ✅ EXTENDED RESULT (nothing removed)
    return {
        "file": file_name,
        # existing outputs
        "functions": sorted(analyzer.functions),
        "classes": sorted(analyzer.classes),
        "imports": sorted(analyzer.imports),
        "calls": analyzer.calls,
        # 🔥 NEW outputs
        "global_vars": sorted(analyzer.global_vars),
        "local_vars": sorted(analyzer.local_vars),
        "system_vars": sorted(analyzer.system_vars),
        # derived counts (safe + useful)
        "global_var_count": len(analyzer.global_vars),
        "local_var_count": len(analyzer.local_vars),
        "system_var_count": len(analyzer.system_vars),
        "import_count": len(analyzer.imports),
    }

# ==========================================================
# SAVE OUTPUT (UNCHANGED)
# ==========================================================
def save_output(result: dict):
    output_dir = Path("outputs")
    output_dir.mkdir(exist_ok=True)
    output_file = output_dir / "stage2_output.json"
    output_file.write_text(json.dumps(result, indent=2))
    return output_file

# ==========================================================
# CLI TEST
# ==========================================================
if __name__ == "__main__":
    res = analyze_code("sample_input.py")
    save_output(res)
    print(json.dumps(res, indent=2))

