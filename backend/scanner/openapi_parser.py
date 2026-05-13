"""
OpenAPI Parser — Extract endpoint info from FastAPI's auto-generated OpenAPI spec.
Enables 3-way comparison: Code AST vs OpenAPI spec vs README docs.

FastAPI auto-generates openapi.json from decorated routes. If code has type hints
or Pydantic models, the OpenAPI spec captures richer info than AST alone.
This module parses openapi.json / swagger.json files found in the repo,
OR generates the spec by importing the FastAPI app.
"""

import json
import os
import re
import subprocess
import sys
import tempfile
from typing import List, Dict, Optional


def parse_openapi(project_dir: str) -> List[Dict]:
    """
    Try to extract OpenAPI endpoints from the project.
    Strategy:
      1. Look for static openapi.json / swagger.json files
      2. Try to generate spec by running FastAPI app introspection
    """
    # Strategy 1: Static spec files
    spec = _find_static_spec(project_dir)

    # Strategy 2: Try to generate from FastAPI app
    if not spec:
        spec = _generate_spec_from_app(project_dir)

    if not spec:
        return []

    return _parse_spec(spec)


def parse_openapi_from_spec(spec: dict) -> List[Dict]:
    """Parse an already-loaded OpenAPI spec dict."""
    return _parse_spec(spec)


def _find_static_spec(project_dir: str) -> Optional[dict]:
    """Look for openapi.json or swagger.json in common locations."""
    candidates = [
        "openapi.json",
        "swagger.json",
        "docs/openapi.json",
        "docs/swagger.json",
        "api/openapi.json",
        "static/openapi.json",
        "spec/openapi.json",
        "openapi.yaml",
        "swagger.yaml",
    ]

    for candidate in candidates:
        filepath = os.path.join(project_dir, candidate)
        if not os.path.exists(filepath):
            continue

        try:
            with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()

            if filepath.endswith((".yaml", ".yml")):
                # Basic YAML support — try json first, fall back
                try:
                    return json.loads(content)
                except json.JSONDecodeError:
                    # Skip YAML for now (would need pyyaml)
                    continue
            else:
                return json.loads(content)
        except (json.JSONDecodeError, IOError):
            continue

    return None


def _generate_spec_from_app(project_dir: str) -> Optional[dict]:
    """
    Try to generate OpenAPI spec by finding the FastAPI app and calling .openapi().
    Uses a subprocess to avoid polluting the main process.
    """
    # Find main app file
    app_file, app_var = _find_fastapi_app(project_dir)
    if not app_file:
        return None

    # Write a tiny script that imports the app and dumps the spec
    script = f"""
import sys, json, os
sys.path.insert(0, {repr(project_dir)})
os.chdir({repr(project_dir)})
try:
    module_name = {repr(app_file.replace('.py', '').replace('/', '.').replace(os.sep, '.'))}
    import importlib
    mod = importlib.import_module(module_name)
    app = getattr(mod, {repr(app_var)})
    spec = app.openapi()
    print(json.dumps(spec))
except Exception as e:
    print(json.dumps({{"error": str(e)}}), file=sys.stderr)
    sys.exit(1)
"""

    try:
        result = subprocess.run(
            [sys.executable, "-c", script],
            capture_output=True,
            text=True,
            timeout=10,
            cwd=project_dir,
        )
        if result.returncode == 0 and result.stdout.strip():
            spec = json.loads(result.stdout.strip())
            if "paths" in spec:
                return spec
    except (subprocess.TimeoutExpired, json.JSONDecodeError, Exception):
        pass

    return None


def _find_fastapi_app(project_dir: str) -> tuple:
    """Find the main FastAPI app variable in the project."""
    candidates = ["main.py", "app.py", "api.py", "server.py", "app/main.py", "src/main.py"]

    for candidate in candidates:
        filepath = os.path.join(project_dir, candidate)
        if not os.path.exists(filepath):
            continue

        try:
            with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()

            # Look for: app = FastAPI(...) or application = FastAPI(...)
            match = re.search(r'(\w+)\s*=\s*FastAPI\s*\(', content)
            if match:
                return candidate.replace(".py", ""), match.group(1)
        except IOError:
            continue

    return None, None


def _parse_spec(spec: dict) -> List[Dict]:
    """Parse an OpenAPI spec dict into our standard route format."""
    endpoints = []
    paths = spec.get("paths", {})

    for path, methods in paths.items():
        for method, details in methods.items():
            method_upper = method.upper()
            if method_upper not in {"GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"}:
                continue

            # Extract parameters
            params = []
            # Path/query parameters
            for param in details.get("parameters", []):
                param_name = param.get("name", "")
                param_type = _resolve_schema_type(param.get("schema", {}))
                param_in = param.get("in", "query")
                if param_name and param_in in ("path", "query"):
                    params.append({
                        "name": param_name,
                        "type": param_type,
                        "in": param_in,
                    })

            # Request body parameters (from schema properties)
            request_body = details.get("requestBody", {})
            if request_body:
                body_schema = (
                    request_body
                    .get("content", {})
                    .get("application/json", {})
                    .get("schema", {})
                )
                body_params = _extract_body_params(body_schema, spec)
                params.extend(body_params)

            # Extract response type
            responses = details.get("responses", {})
            response_type = "any"
            success_resp = responses.get("200", responses.get("201", {}))
            if success_resp:
                resp_schema = (
                    success_resp
                    .get("content", {})
                    .get("application/json", {})
                    .get("schema", {})
                )
                if resp_schema:
                    response_type = _resolve_schema_type(resp_schema)

            endpoints.append({
                "path": path,
                "method": method_upper,
                "params": params,
                "response_type": response_type,
                "summary": details.get("summary", ""),
                "operation_id": details.get("operationId", ""),
                "source": "openapi",
            })

    return endpoints


def _extract_body_params(schema: dict, full_spec: dict) -> List[Dict]:
    """Extract parameters from a request body schema."""
    params = []

    # Resolve $ref if present
    if "$ref" in schema:
        schema = _resolve_ref(schema["$ref"], full_spec)

    properties = schema.get("properties", {})
    required = set(schema.get("required", []))

    for name, prop in properties.items():
        param_type = _resolve_schema_type(prop)
        params.append({
            "name": name,
            "type": param_type,
            "in": "body",
            "required": name in required,
        })

    return params


def _resolve_ref(ref: str, spec: dict) -> dict:
    """Resolve a $ref pointer like '#/components/schemas/User'."""
    parts = ref.lstrip("#/").split("/")
    current = spec
    for part in parts:
        current = current.get(part, {})
    return current


def _resolve_schema_type(schema: dict) -> str:
    """Convert an OpenAPI schema to a readable type string."""
    if not schema:
        return "any"

    schema_type = schema.get("type", "")

    type_map = {
        "string": "str",
        "integer": "int",
        "number": "float",
        "boolean": "bool",
        "array": "list",
        "object": "dict",
    }

    if schema_type in type_map:
        result = type_map[schema_type]
        # Handle array items
        if schema_type == "array" and "items" in schema:
            inner = _resolve_schema_type(schema["items"])
            result = f"List[{inner}]"
        return result

    # Check for anyOf / oneOf
    if "anyOf" in schema or "oneOf" in schema:
        variants = schema.get("anyOf", schema.get("oneOf", []))
        types = [_resolve_schema_type(v) for v in variants if v.get("type") != "null"]
        if types:
            return types[0]

    # Check for title (Pydantic model name)
    if "title" in schema:
        return schema["title"]

    return "any"
