"""
Flask Route Extractor — Parse Flask route definitions from Python source files using AST.
Supports both classic @app.route() and Flask 2.0+ shorthand (@app.get, @app.post, etc.)
Output format matches route_extractor.py for seamless integration.
"""

import ast
import os
from typing import List, Dict


HTTP_METHODS = {"get", "post", "put", "delete", "patch", "head", "options"}
BLUEPRINT_CONSTRUCTORS = {"Blueprint"}
ROUTER_NAMES = {"app", "bp", "blueprint", "api"}


def extract_flask_routes(project_dir: str) -> List[Dict]:
    """Walk through all .py files and extract Flask route definitions."""
    routes = []

    for root, dirs, files in os.walk(project_dir):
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
                file_routes = _extract_from_ast(tree, rel_path)
                routes.extend(file_routes)
            except SyntaxError:
                continue

    return routes


def _extract_from_ast(tree: ast.AST, filepath: str) -> List[Dict]:
    """Extract Flask route definitions from an AST tree."""
    routes = []

    blueprint_prefixes = _find_blueprint_prefixes(tree)

    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue

        for decorator in node.decorator_list:
            route_info = _parse_flask_decorator(decorator, blueprint_prefixes)
            if route_info is None:
                continue

            methods, path = route_info
            params = _extract_url_params(path)

            for method in methods:
                routes.append({
                    "path": path,
                    "method": method.upper(),
                    "function_name": node.name,
                    "params": params,
                    "return_type": "any",
                    "file": filepath,
                    "line": node.lineno,
                })

    return routes


def _find_blueprint_prefixes(tree: ast.AST) -> Dict[str, str]:
    """Find Blueprint instances and their url_prefix."""
    prefixes = {}

    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign):
            continue
        if not isinstance(node.value, ast.Call):
            continue

        func = node.value
        func_name = ""
        if isinstance(func.func, ast.Name):
            func_name = func.func.id
        elif isinstance(func.func, ast.Attribute):
            func_name = func.func.attr

        if func_name not in BLUEPRINT_CONSTRUCTORS:
            continue

        if node.targets and isinstance(node.targets[0], ast.Name):
            var_name = node.targets[0].id
        else:
            continue

        prefix = ""
        for kw in func.keywords:
            if kw.arg == "url_prefix" and isinstance(kw.value, ast.Constant):
                prefix = str(kw.value.value)
                break

        prefixes[var_name] = prefix

    return prefixes


def _parse_flask_decorator(decorator, blueprint_prefixes: Dict[str, str]):
    """
    Parse Flask decorators:
    1. @app.route('/path', methods=['GET', 'POST'])
    2. @app.get('/path')  — Flask 2.0+ shorthand
    3. @bp.route('/path')
    Returns (methods_list, path) or None.
    """

    if not isinstance(decorator, ast.Call):
        return None

    func = decorator.func
    if not isinstance(func, ast.Attribute):
        return None

    obj_name = ""
    if isinstance(func.value, ast.Name):
        obj_name = func.value.id

    attr = func.attr

    # Flask 2.0+ shorthand: @app.get('/path'), @bp.post('/path')
    if attr in HTTP_METHODS:
        path = _get_first_str_arg(decorator)
        prefix = blueprint_prefixes.get(obj_name, "")
        return [attr], prefix + path

    # Classic: @app.route('/path', methods=['GET'])
    if attr == "route":
        path = _get_first_str_arg(decorator)
        methods = _get_methods_kwarg(decorator)
        if not methods:
            methods = ["GET"]  # Flask default
        prefix = blueprint_prefixes.get(obj_name, "")
        return methods, prefix + path

    return None


def _get_first_str_arg(call: ast.Call) -> str:
    """Get the first string argument from a Call node."""
    if call.args and isinstance(call.args[0], ast.Constant) and isinstance(call.args[0].value, str):
        return call.args[0].value
    return "/"


def _get_methods_kwarg(call: ast.Call) -> List[str]:
    """Extract methods=['GET', 'POST'] keyword argument."""
    for kw in call.keywords:
        if kw.arg == "methods" and isinstance(kw.value, ast.List):
            methods = []
            for elt in kw.value.elts:
                if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                    methods.append(elt.value.upper())
            return methods
    return []


def _extract_url_params(path: str) -> List[Dict]:
    """Extract URL parameters from Flask-style paths like /users/<int:id>."""
    import re
    params = []
    # Match <type:name> or <name>
    for match in re.finditer(r'<(?:(\w+):)?(\w+)>', path):
        type_str = match.group(1) or "string"
        name = match.group(2)
        params.append({"name": name, "type": type_str})
    return params
