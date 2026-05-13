"""
Doc Parser — Parse README.md and documentation files to extract API endpoint claims.
Supports multiple common documentation patterns.
"""

import os
import re
from typing import List, Dict


# Files to look for documentation
DOC_FILES = [
    "README.md", "readme.md", "README.MD",
    "API.md", "api.md",
    "DOCS.md", "docs.md",
    "docs/README.md", "docs/api.md", "docs/API.md",
    "documentation.md", "DOCUMENTATION.md",
]


def parse_docs(project_dir: str) -> List[Dict]:
    """Find and parse documentation files, extract API endpoint claims."""
    endpoints = []

    for doc_file in DOC_FILES:
        filepath = os.path.join(project_dir, doc_file)
        if not os.path.exists(filepath):
            continue

        try:
            with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()

            file_endpoints = _parse_markdown(content, doc_file)
            endpoints.extend(file_endpoints)
        except Exception:
            continue

    # Deduplicate by method + path
    seen = set()
    unique = []
    for ep in endpoints:
        key = f"{ep['method']}:{ep['path']}"
        if key not in seen:
            seen.add(key)
            unique.append(ep)

    return unique


def _parse_markdown(content: str, source_file: str) -> List[Dict]:
    """Parse markdown content and extract endpoint references using multiple patterns."""
    endpoints = []

    # Pattern 1: "GET /api/users" or "POST /api/users" (with optional backticks)
    # Matches: GET /path, `GET /path`, **GET** /path, `GET` `/path`
    pattern1 = re.finditer(
        r'[`*]*\s*(GET|POST|PUT|DELETE|PATCH|HEAD|OPTIONS)\s*[`*]*\s*[`]?(/[^\s`\n,)]+)[`]?',
        content,
        re.IGNORECASE
    )
    for match in pattern1:
        method = match.group(1).upper()
        path = match.group(2).rstrip(".")

        # Extract params mentioned near this endpoint
        # Look at text until next endpoint or heading (max 300 chars)
        context_start = match.end()
        context_end = min(context_start + 300, len(content))
        context = content[context_start:context_end]
        # Cut at next endpoint mention or heading
        next_endpoint = re.search(r'\n#{1,4}\s|\n(?:GET|POST|PUT|DELETE|PATCH)\s', context)
        if next_endpoint:
            context = context[:next_endpoint.start()]
        params = _extract_params_from_context(context)

        endpoints.append({
            "method": method,
            "path": path,
            "params": params,
            "source_file": source_file,
            "raw_text": match.group(0).strip(),
        })

    # Pattern 2: Markdown table rows like "| GET | /api/users | ... |"
    pattern2 = re.finditer(
        r'\|\s*(GET|POST|PUT|DELETE|PATCH)\s*\|\s*[`]?(/[^\s`|]+)[`]?\s*\|([^|]*)\|',
        content,
        re.IGNORECASE
    )
    for match in pattern2:
        method = match.group(1).upper()
        path = match.group(2).rstrip(".")
        desc = match.group(3).strip()

        params = _extract_params_from_context(desc)

        key = f"{method}:{path}"
        if not any(f"{e['method']}:{e['path']}" == key for e in endpoints):
            endpoints.append({
                "method": method,
                "path": path,
                "params": params,
                "source_file": source_file,
                "raw_text": match.group(0).strip(),
            })

    # Pattern 3: URL-style mentions like "endpoint: /api/users"
    pattern3 = re.finditer(
        r'(?:endpoint|route|url|path)\s*[:=]\s*[`"]?(/[a-zA-Z0-9_/{}\-]+)[`"]?',
        content,
        re.IGNORECASE
    )
    for match in pattern3:
        path = match.group(1)
        # Try to find method near this mention
        line_start = content.rfind("\n", 0, match.start()) + 1
        line_end = content.find("\n", match.end())
        line = content[line_start:line_end if line_end != -1 else len(content)]

        method_match = re.search(r'(GET|POST|PUT|DELETE|PATCH)', line, re.IGNORECASE)
        method = method_match.group(1).upper() if method_match else "GET"

        key = f"{method}:{path}"
        if not any(f"{e['method']}:{e['path']}" == key for e in endpoints):
            endpoints.append({
                "method": method,
                "path": path,
                "params": [],
                "source_file": source_file,
                "raw_text": match.group(0).strip(),
            })

    return endpoints


def _extract_params_from_context(text: str) -> List[Dict]:
    """Extract parameter names and types from surrounding text context."""
    params = []
    seen = set()

    # Pattern: `param_name` (type) or param_name: type or - param_name (type)
    patterns = [
        # `name` (str) or `name` (string)
        r'[`\-*]\s*(\w+)\s*[`]?\s*\((\w+)\)',
        # name: str or name: string
        r'[\-*]\s*(\w+)\s*:\s*(\w+)',
        # param_name (type, required/optional)
        r'(\w+)\s*\((\w+)(?:,\s*(?:required|optional))?\)',
    ]

    for pattern in patterns:
        for match in re.finditer(pattern, text):
            name = match.group(1).lower()
            type_str = match.group(2).lower()

            # Skip common non-param words
            if name in {"the", "a", "an", "is", "are", "this", "that", "returns", "response",
                        "request", "example", "description", "note", "status", "code", "error",
                        "http", "api", "json", "body", "header", "query"}:
                continue

            # Normalize types
            type_map = {"string": "str", "integer": "int", "boolean": "bool", "number": "float"}
            type_str = type_map.get(type_str, type_str)

            if name not in seen:
                seen.add(name)
                params.append({"name": name, "type": type_str})

    return params
