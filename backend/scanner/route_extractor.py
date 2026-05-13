"""
Route Extractor — Parse FastAPI route definitions from Python source files using AST.
Extracts: path, method, parameters, return type, file location, line number.
"""

import ast
import os
from typing import List, Dict


# FastAPI HTTP method decorators to look for
HTTP_METHODS = {"get", "post", "put", "delete", "patch", "head", "options"}

# FastAPI objects that have route decorators
ROUTER_NAMES = {"app", "router"}


def extract_routes(project_dir: str) -> List[Dict]:
    """Walk through all .py files and extract FastAPI route definitions."""
    routes = []

    for root, dirs, files in os.walk(project_dir):
        # Skip common non-source directories
        dirs[:] = [d for d in dirs if d not in {"venv", "env", ".venv", "__pycache__", "node_modules", ".git"}]

        for filename in files:
            if not filename.endswith(".py"):
                continue

            filepath = os.path.join(root, filename)
            rel_path = os.path.relpath(filepath, project_dir)

            try:
                with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                    source = f.read()

                tree = ast.parse(source, filename=rel_path)
                file_routes = _extract_from_ast(tree, rel_path, source)
                routes.extend(file_routes)
            except SyntaxError:
                continue

    return routes


def _extract_from_ast(tree: ast.AST, filepath: str, source: str) -> List[Dict]:
    """Extract route definitions from an AST tree."""
    routes = []

    # Find router prefix (e.g., router = APIRouter(prefix="/api/users"))
    router_prefixes = _find_router_prefixes(tree)

    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue

        for decorator in node.decorator_list:
            route_info = _parse_decorator(decorator, router_prefixes)
            if route_info is None:
                continue

            method, path = route_info

            # Extract function parameters (skip self, request, db, etc.)
            params = _extract_params(node)

            # Extract return type
            return_type = _extract_return_type(node)

            routes.append({
                "path": path,
                "method": method.upper(),
                "function_name": node.name,
                "params": params,
                "return_type": return_type,
                "file": filepath,
                "line": node.lineno,
            })

    return routes


def _find_router_prefixes(tree: ast.AST) -> Dict[str, str]:
    """Find APIRouter instances and their prefixes."""
    prefixes = {}

    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign):
            continue

        # Look for: router = APIRouter(prefix="/api/users")
        if not isinstance(node.value, ast.Call):
            continue

        func = node.value
        func_name = ""
        if isinstance(func.func, ast.Name):
            func_name = func.func.id
        elif isinstance(func.func, ast.Attribute):
            func_name = func.func.attr

        if func_name != "APIRouter":
            continue

        # Get variable name
        if node.targets and isinstance(node.targets[0], ast.Name):
            var_name = node.targets[0].id
        else:
            continue

        # Get prefix from keyword arguments
        prefix = ""
        for kw in func.keywords:
            if kw.arg == "prefix" and isinstance(kw.value, ast.Constant):
                prefix = str(kw.value.value)
                break

        prefixes[var_name] = prefix

    return prefixes


def _parse_decorator(decorator, router_prefixes: Dict[str, str]):
    """Parse a decorator to check if it's a route decorator. Returns (method, path) or None."""

    # Pattern: @app.get("/path") or @router.post("/path")
    if isinstance(decorator, ast.Call) and isinstance(decorator.func, ast.Attribute):
        obj = decorator.func.value
        method = decorator.func.attr

        if method not in HTTP_METHODS:
            return None

        # Get object name
        obj_name = ""
        if isinstance(obj, ast.Name):
            obj_name = obj.id

        # Check if it's a known router object
        if obj_name not in ROUTER_NAMES and obj_name not in router_prefixes:
            # Still accept it — could be custom named router
            pass

        # Get path from first argument
        path = ""
        if decorator.args and isinstance(decorator.args[0], ast.Constant):
            path = str(decorator.args[0].value)

        # Prepend router prefix if exists
        prefix = router_prefixes.get(obj_name, "")
        full_path = prefix + path

        return method, full_path

    return None


def _extract_params(node: ast.FunctionDef) -> List[Dict]:
    """Extract meaningful parameters from function signature."""
    params = []

    # Names to skip (not API params)
    skip_names = {"self", "cls", "request", "req", "db", "session", "background_tasks", "response"}
    skip_types = {"Request", "Response", "Session", "BackgroundTasks", "Depends"}

    for arg in node.args.args:
        name = arg.arg
        if name in skip_names:
            continue

        # Get type annotation
        type_str = "any"
        if arg.annotation:
            type_str = _annotation_to_str(arg.annotation)

        # Skip dependency injection params
        if type_str in skip_types:
            continue

        params.append({
            "name": name,
            "type": type_str,
        })

    return params


def _extract_return_type(node: ast.FunctionDef) -> str:
    """Extract return type annotation."""
    if node.returns:
        return _annotation_to_str(node.returns)
    return "any"


def _annotation_to_str(annotation) -> str:
    """Convert an AST annotation node to a readable string."""
    if isinstance(annotation, ast.Constant):
        return str(annotation.value)
    elif isinstance(annotation, ast.Name):
        return annotation.id
    elif isinstance(annotation, ast.Attribute):
        return annotation.attr
    elif isinstance(annotation, ast.Subscript):
        base = _annotation_to_str(annotation.value)
        if isinstance(annotation.slice, ast.Tuple):
            inner = ", ".join(_annotation_to_str(e) for e in annotation.slice.elts)
        else:
            inner = _annotation_to_str(annotation.slice)
        return f"{base}[{inner}]"
    return "any"
