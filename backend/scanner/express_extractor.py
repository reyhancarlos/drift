"""
Express.js Route Extractor — Parse Express route definitions from JS/TS files using regex.
Supports: app.get(), router.post(), app.use('/prefix', router), etc.
Output format matches route_extractor.py for seamless integration.
"""

import os
import re
from typing import List, Dict


HTTP_METHODS = {"get", "post", "put", "delete", "patch", "head", "options"}

# Regex patterns for Express route definitions
# Matches: app.get('/path', ...) or router.post("/path", ...)
ROUTE_PATTERN = re.compile(
    r'''(?:^|[;\s])'''
    r'''(\w+)\.(''' + '|'.join(HTTP_METHODS) + r''')'''
    r'''\(\s*['"](.*?)['"]\s*[,)]''',
    re.MULTILINE
)

# Matches: app.use('/prefix', someRouter)
USE_PATTERN = re.compile(
    r'''(\w+)\.use\(\s*['"](/[^'"]*)['"]\s*,\s*(\w+)''',
    re.MULTILINE
)

# Matches: const router = express.Router()
ROUTER_PATTERN = re.compile(
    r'''(?:const|let|var)\s+(\w+)\s*=\s*(?:express\.Router|Router)\s*\(''',
    re.MULTILINE
)

# URL param pattern for Express (:param)
PARAM_PATTERN = re.compile(r':(\w+)')


def extract_express_routes(project_dir: str) -> List[Dict]:
    """Walk through all .js/.ts files and extract Express route definitions."""
    routes = []
    router_prefixes = {}

    js_files = []
    for root, dirs, files in os.walk(project_dir):
        dirs[:] = [d for d in dirs if d not in {"node_modules", ".git", "dist", "build", ".next", "coverage"}]

        for filename in files:
            if not filename.endswith((".js", ".ts", ".mjs")) or filename.endswith((".d.ts", ".min.js")):
                continue
            filepath = os.path.join(root, filename)
            rel_path = os.path.relpath(filepath, project_dir)
            js_files.append((filepath, rel_path))

    # First pass: find router-to-prefix mappings (app.use('/api', usersRouter))
    for filepath, rel_path in js_files:
        try:
            with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                source = f.read()

            for match in USE_PATTERN.finditer(source):
                prefix = match.group(2).rstrip("/")
                router_var = match.group(3)
                router_prefixes[router_var] = prefix

        except Exception:
            continue

    # Second pass: extract routes
    for filepath, rel_path in js_files:
        try:
            with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                source = f.read()

            # Track which variable names are Router instances in this file
            local_routers = set()
            for match in ROUTER_PATTERN.finditer(source):
                local_routers.add(match.group(1))

            # Find all route definitions
            lines = source.split('\n')
            for match in ROUTE_PATTERN.finditer(source):
                obj_name = match.group(1)
                method = match.group(2)
                path = match.group(3)

                # Calculate line number
                line_no = source[:match.start()].count('\n') + 1

                # Add prefix if this is a router with a mounted prefix
                prefix = ""
                if obj_name in local_routers:
                    # This router variable might be exported and mounted with a prefix
                    # Check by variable name heuristics
                    prefix = router_prefixes.get(obj_name, "")
                    if not prefix:
                        # Try to match by file name pattern
                        prefix = _guess_prefix_from_file(rel_path)

                full_path = prefix + path if not path.startswith(prefix) else path

                # Normalize path
                if not full_path.startswith("/"):
                    full_path = "/" + full_path

                params = _extract_express_params(full_path)

                routes.append({
                    "path": full_path,
                    "method": method.upper(),
                    "function_name": f"handler@L{line_no}",
                    "params": params,
                    "return_type": "any",
                    "file": rel_path,
                    "line": line_no,
                })

        except Exception:
            continue

    return routes


def _extract_express_params(path: str) -> List[Dict]:
    """Extract URL parameters from Express-style paths like /users/:id."""
    params = []
    for match in PARAM_PATTERN.finditer(path):
        params.append({"name": match.group(1), "type": "string"})
    return params


def _guess_prefix_from_file(rel_path: str) -> str:
    """Heuristic: routes/users.js likely mounts at /users."""
    basename = os.path.basename(rel_path).replace(".js", "").replace(".ts", "")
    dirname = os.path.dirname(rel_path)

    # If file is in a routes/ folder, use the filename as prefix hint
    if "route" in dirname.lower():
        if basename not in ("index", "main", "app", "server"):
            return f"/{basename}"

    return ""
