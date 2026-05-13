"""
Framework Detector — Auto-detect web framework from project structure.
Returns a framework identifier and the appropriate route extractor function.
"""

import os
import re
from typing import Tuple, Callable, List, Dict, Optional


def detect_framework(project_dir: str) -> Tuple[str, Optional[str]]:
    """
    Detect the web framework used in a project.

    Returns:
        (framework_name, detail_string)
        framework_name: "fastapi" | "flask" | "express" | "unknown"
        detail_string: human-readable detection reason
    """
    scores = {
        "fastapi": 0,
        "flask": 0,
        "express": 0,
    }
    details = {
        "fastapi": [],
        "flask": [],
        "express": [],
    }

    # ── Check package files ──────────────────────────────────────────────

    # Python: requirements.txt, Pipfile, pyproject.toml, setup.py
    py_dep_files = ["requirements.txt", "Pipfile", "pyproject.toml", "setup.py", "setup.cfg"]
    py_deps_content = ""
    for dep_file in py_dep_files:
        dep_path = os.path.join(project_dir, dep_file)
        if os.path.exists(dep_path):
            try:
                with open(dep_path, "r", encoding="utf-8", errors="ignore") as f:
                    py_deps_content += f.read().lower() + "\n"
            except:
                pass

    if "fastapi" in py_deps_content:
        scores["fastapi"] += 3
        details["fastapi"].append("found 'fastapi' in dependencies")

    if "flask" in py_deps_content:
        scores["flask"] += 3
        details["flask"].append("found 'flask' in dependencies")

    # Node.js: package.json
    pkg_json_path = os.path.join(project_dir, "package.json")
    if os.path.exists(pkg_json_path):
        try:
            with open(pkg_json_path, "r", encoding="utf-8", errors="ignore") as f:
                pkg_content = f.read().lower()
            if "express" in pkg_content:
                scores["express"] += 3
                details["express"].append("found 'express' in package.json")
        except:
            pass

    # ── Check source file imports ────────────────────────────────────────

    py_files = []
    js_files = []

    for root, dirs, files in os.walk(project_dir):
        dirs[:] = [d for d in dirs if d not in {"venv", "env", ".venv", "__pycache__", "node_modules", ".git", "dist", "build"}]
        for f in files:
            full = os.path.join(root, f)
            if f.endswith(".py"):
                py_files.append(full)
            elif f.endswith((".js", ".ts", ".mjs")) and not f.endswith((".d.ts", ".min.js")):
                js_files.append(full)

    # Sample up to 20 files per language
    for fp in py_files[:20]:
        try:
            with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()

            if re.search(r'from\s+fastapi\s+import|import\s+fastapi', content):
                scores["fastapi"] += 2
                details["fastapi"].append(f"import fastapi in {os.path.relpath(fp, project_dir)}")

            if re.search(r'from\s+flask\s+import|import\s+flask', content):
                scores["flask"] += 2
                details["flask"].append(f"import flask in {os.path.relpath(fp, project_dir)}")

            # Check for framework-specific patterns
            if "FastAPI()" in content or "APIRouter(" in content:
                scores["fastapi"] += 1
            if "Flask(__name__" in content or "Blueprint(" in content:
                scores["flask"] += 1

        except:
            pass

    for fp in js_files[:20]:
        try:
            with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()

            if re.search(r'''require\s*\(\s*['"]express['"]\s*\)|from\s+['"]express['"]''', content):
                scores["express"] += 2
                details["express"].append(f"express import in {os.path.relpath(fp, project_dir)}")

            if "express()" in content or "express.Router()" in content:
                scores["express"] += 1

        except:
            pass

    # ── Pick the winner ──────────────────────────────────────────────────

    max_score = max(scores.values())
    if max_score == 0:
        return "unknown", "No recognized web framework detected"

    winner = max(scores, key=scores.get)
    detail_str = f"{winner} (score={scores[winner]}): {'; '.join(details[winner][:3])}"

    return winner, detail_str


def get_extractor(framework: str) -> Callable:
    """Return the appropriate route extractor function for a framework."""
    if framework == "fastapi":
        from scanner.route_extractor import extract_routes
        return extract_routes

    elif framework == "flask":
        from scanner.flask_extractor import extract_flask_routes
        return extract_flask_routes

    elif framework == "express":
        from scanner.express_extractor import extract_express_routes
        return extract_express_routes

    else:
        # Fallback: try all extractors and return the one with the most results
        return _extract_all_frameworks


def _extract_all_frameworks(project_dir: str) -> List[Dict]:
    """Fallback: try all extractors, return the one that finds the most routes."""
    from scanner.route_extractor import extract_routes
    from scanner.flask_extractor import extract_flask_routes
    from scanner.express_extractor import extract_express_routes

    results = [
        ("fastapi", extract_routes(project_dir)),
        ("flask", extract_flask_routes(project_dir)),
        ("express", extract_express_routes(project_dir)),
    ]

    best = max(results, key=lambda x: len(x[1]))
    return best[1]
