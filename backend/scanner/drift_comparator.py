"""
Drift Comparator — Compare extracted routes with documented endpoints.
Identifies mismatches and classifies severity.
"""

import re
from typing import List, Dict
from difflib import SequenceMatcher


def compare_drifts(routes: List[Dict], docs: List[Dict]) -> List[Dict]:
    """Compare code routes with documentation and return list of drift items."""
    drifts = []
    drift_counter = 0

    matched_routes = set()
    matched_docs = set()

    # Normalize paths for comparison
    norm_routes = {_normalize_path(r["path"]): r for r in routes}
    norm_docs = {_normalize_path(d["path"]): d for d in docs}

    # Step 1: Try exact match first (normalized)
    for norm_path, route in norm_routes.items():
        if norm_path in norm_docs:
            doc = norm_docs[norm_path]

            # Method match check
            if route["method"] != doc["method"]:
                drift_counter += 1
                drifts.append(_make_drift(
                    id=f"d{drift_counter}",
                    severity="critical",
                    drift_type="method_mismatch",
                    title="HTTP method tidak cocok",
                    description=f"Docs bilang {doc['method']} tapi code pakai {route['method']}",
                    docs_says=f"{doc['method']} {doc['path']}",
                    code_says=f"{route['method']} {route['path']}",
                    file=route.get("file", ""),
                    line=route.get("line"),
                ))

            # Param comparison
            param_drifts = _compare_params(route, doc, drift_counter)
            for pd in param_drifts:
                drift_counter += 1
                pd["id"] = f"d{drift_counter}"
                drifts.append(pd)

            matched_routes.add(norm_path)
            matched_docs.add(norm_path)

    # Step 2: Fuzzy match unmatched routes to unmatched docs
    unmatched_routes = {k: v for k, v in norm_routes.items() if k not in matched_routes}
    unmatched_docs = {k: v for k, v in norm_docs.items() if k not in matched_docs}

    fuzzy_matched_routes = set()
    fuzzy_matched_docs = set()

    for rpath, route in unmatched_routes.items():
        best_match = None
        best_score = 0

        for dpath, doc in unmatched_docs.items():
            if dpath in fuzzy_matched_docs:
                continue
            score = _path_similarity(rpath, dpath)
            if score > best_score and score >= 0.6:
                best_score = score
                best_match = (dpath, doc)

        if best_match:
            dpath, doc = best_match
            drift_counter += 1
            drifts.append(_make_drift(
                id=f"d{drift_counter}",
                severity="critical",
                drift_type="path_mismatch",
                title="Endpoint path tidak cocok",
                description=f"Path di docs berbeda dari path di code (similarity: {best_score:.0%})",
                docs_says=f"{doc['method']} {doc['path']}",
                code_says=f"{route['method']} {route['path']}",
                file=route.get("file", ""),
                line=route.get("line"),
                suggested_fix=f"Update docs: ubah `{doc['path']}` menjadi `{route['path']}`",
            ))

            # Also check params for fuzzy matched
            param_drifts = _compare_params(route, doc, drift_counter)
            for pd in param_drifts:
                drift_counter += 1
                pd["id"] = f"d{drift_counter}"
                drifts.append(pd)

            fuzzy_matched_routes.add(rpath)
            fuzzy_matched_docs.add(dpath)

    # Step 3: Undocumented endpoints (in code but not in docs)
    for rpath, route in unmatched_routes.items():
        if rpath in fuzzy_matched_routes:
            continue
        drift_counter += 1
        param_str = ", ".join(p["name"] for p in route.get("params", []))
        drifts.append(_make_drift(
            id=f"d{drift_counter}",
            severity="critical",
            drift_type="missing_endpoint",
            title="Endpoint tidak terdokumentasi",
            description=f"Endpoint ada di code tapi tidak ada di docs",
            docs_says="(tidak terdokumentasi)",
            code_says=f"{route['method']} {route['path']}\nParameters: {param_str or 'none'}\nFile: {route.get('file', '')}",
            file=route.get("file", ""),
            line=route.get("line"),
            suggested_fix=f"Tambahkan section di docs:\n\n## {route['method']} {route['path']}\n{f'Parameters: {param_str}' if param_str else ''}",
        ))

    # Step 4: Outdated docs (in docs but not in code)
    for dpath, doc in unmatched_docs.items():
        if dpath in fuzzy_matched_docs:
            continue
        drift_counter += 1
        drifts.append(_make_drift(
            id=f"d{drift_counter}",
            severity="info",
            drift_type="outdated_endpoint",
            title="Endpoint di docs sudah tidak ada di code",
            description=f"Docs mendeskripsikan endpoint yang sudah dihapus atau dipindahkan",
            docs_says=f"{doc['method']} {doc['path']}",
            code_says="(endpoint tidak ditemukan di codebase)",
            file="—",
            line=None,
            suggested_fix=f"Hapus section `{doc['method']} {doc['path']}` dari docs, atau tandai sebagai deprecated.",
        ))

    # Sort by severity
    severity_order = {"critical": 0, "warning": 1, "info": 2}
    drifts.sort(key=lambda d: severity_order.get(d["severity"], 3))

    return drifts


def _compare_params(route: Dict, doc: Dict, counter: int) -> List[Dict]:
    """Compare parameters between a route and its doc entry."""
    drifts = []

    code_params = {p["name"].lower() for p in route.get("params", [])}
    doc_params = {p["name"].lower() for p in doc.get("params", [])}

    # Params in code but not in docs
    missing_in_docs = code_params - doc_params
    if missing_in_docs:
        drifts.append(_make_drift(
            id="",
            severity="warning",
            drift_type="parameter_mismatch",
            title="Parameter tidak terdokumentasi",
            description=f"Parameter {', '.join(missing_in_docs)} ada di code tapi tidak di docs",
            docs_says=f"Parameters: {', '.join(doc_params) if doc_params else 'none'}",
            code_says=f"Parameters: {', '.join(code_params)}",
            file=route.get("file", ""),
            line=route.get("line"),
            suggested_fix=f"Tambahkan parameter `{', '.join(missing_in_docs)}` ke dokumentasi endpoint `{route['path']}`",
        ))

    # Params in docs but not in code
    extra_in_docs = doc_params - code_params
    if extra_in_docs:
        drifts.append(_make_drift(
            id="",
            severity="warning",
            drift_type="parameter_mismatch",
            title="Parameter di docs sudah tidak ada di code",
            description=f"Parameter {', '.join(extra_in_docs)} ada di docs tapi tidak di code",
            docs_says=f"Parameters: {', '.join(doc_params)}",
            code_says=f"Parameters: {', '.join(code_params) if code_params else 'none'}",
            file=route.get("file", ""),
            line=route.get("line"),
            suggested_fix=f"Hapus parameter `{', '.join(extra_in_docs)}` dari dokumentasi endpoint `{route['path']}`",
        ))

    return drifts


def _normalize_path(path: str) -> str:
    """Normalize a path for comparison."""
    path = path.strip().rstrip("/")
    if not path.startswith("/"):
        path = "/" + path
    # Normalize path params: {id}, {user_id}, :id → {param}
    path = re.sub(r'\{[^}]+\}', '{param}', path)
    path = re.sub(r':(\w+)', '{param}', path)
    return path.lower()


def _path_similarity(path1: str, path2: str) -> float:
    """Calculate similarity between two paths."""
    seg1 = [s for s in path1.split("/") if s]
    seg2 = [s for s in path2.split("/") if s]

    if not seg1 or not seg2:
        return 0.0

    # Check for singular/plural difference (user vs users)
    if len(seg1) == len(seg2):
        matches = 0
        for s1, s2 in zip(seg1, seg2):
            if s1 == s2:
                matches += 1
            elif s1.rstrip("s") == s2.rstrip("s"):
                matches += 0.85  # High score for singular/plural
            elif SequenceMatcher(None, s1, s2).ratio() > 0.7:
                matches += 0.7
        return matches / len(seg1)

    return SequenceMatcher(None, seg1, seg2).ratio()


def _make_drift(id: str, severity: str, drift_type: str, title: str,
                description: str, docs_says: str, code_says: str,
                file: str = "", line: int = None, suggested_fix: str = "",
                openapi_says: str = "") -> Dict:
    """Create a drift item dict."""
    d = {
        "id": id,
        "severity": severity,
        "type": drift_type,
        "title": title,
        "description": description,
        "docs_says": docs_says,
        "code_says": code_says,
        "file": file,
        "line": line,
        "suggested_fix": suggested_fix or f"Update dokumentasi untuk endpoint ini.",
    }
    if openapi_says:
        d["openapi_says"] = openapi_says
    return d


# ─── 3-Way Comparison (Code AST vs OpenAPI vs README) ────────────────

def compare_drifts_3way(
    routes: List[Dict], docs: List[Dict], openapi_endpoints: List[Dict]
) -> List[Dict]:
    """
    3-way comparison: Code AST routes vs OpenAPI spec vs README docs.
    This catches discrepancies between all three sources of truth.
    """
    drifts = []
    drift_counter = 0

    # Build lookup dicts by normalized path
    norm_routes = {}
    for r in routes:
        key = _normalize_path(r["path"])
        norm_routes.setdefault(key, []).append(r)

    norm_docs = {}
    for d in docs:
        key = _normalize_path(d["path"])
        norm_docs.setdefault(key, []).append(d)

    norm_openapi = {}
    for o in openapi_endpoints:
        key = _normalize_path(o["path"])
        norm_openapi.setdefault(key, []).append(o)

    # Collect all known paths across all 3 sources
    all_paths = set(norm_routes.keys()) | set(norm_docs.keys()) | set(norm_openapi.keys())

    for norm_path in sorted(all_paths):
        in_code = norm_routes.get(norm_path, [])
        in_docs = norm_docs.get(norm_path, [])
        in_openapi = norm_openapi.get(norm_path, [])

        code_methods = {r["method"] for r in in_code}
        doc_methods = {d["method"] for d in in_docs}
        openapi_methods = {o["method"] for o in in_openapi}

        all_methods = code_methods | doc_methods | openapi_methods
        # Use original path from whichever source has it
        display_path = (in_code[0]["path"] if in_code
                        else in_openapi[0]["path"] if in_openapi
                        else in_docs[0]["path"] if in_docs else norm_path)

        for method in sorted(all_methods):
            has_code = method in code_methods
            has_docs = method in doc_methods
            has_openapi = method in openapi_methods

            code_item = next((r for r in in_code if r["method"] == method), None)
            doc_item = next((d for d in in_docs if d["method"] == method), None)
            openapi_item = next((o for o in in_openapi if o["method"] == method), None)

            source_flags = []
            if has_code:
                source_flags.append("Code")
            if has_openapi:
                source_flags.append("OpenAPI")
            if has_docs:
                source_flags.append("Docs")

            file_ref = code_item.get("file", "") if code_item else ""
            line_ref = code_item.get("line") if code_item else None

            # Case 1: In code + OpenAPI but NOT in docs → undocumented
            if has_code and not has_docs:
                drift_counter += 1
                param_str = ", ".join(p["name"] for p in (code_item or {}).get("params", []))
                drifts.append(_make_drift(
                    id=f"d{drift_counter}",
                    severity="critical",
                    drift_type="missing_endpoint",
                    title="Endpoint tidak terdokumentasi",
                    description=f"Endpoint ada di code{' & OpenAPI' if has_openapi else ''} tapi tidak ada di README",
                    docs_says="(tidak terdokumentasi)",
                    code_says=f"{method} {display_path}\nParams: {param_str or 'none'}\nFile: {file_ref}",
                    openapi_says=f"{method} {display_path}" if has_openapi else "",
                    file=file_ref,
                    line=line_ref,
                    suggested_fix=f"Tambahkan `{method} {display_path}` ke README docs.",
                ))
                continue

            # Case 2: In docs but NOT in code → outdated docs
            if has_docs and not has_code:
                drift_counter += 1
                drifts.append(_make_drift(
                    id=f"d{drift_counter}",
                    severity="critical" if not has_openapi else "info",
                    drift_type="outdated_endpoint",
                    title="Endpoint di docs sudah tidak ada di code",
                    description=f"README mendokumentasikan endpoint yang tidak ada di code{' maupun OpenAPI' if not has_openapi else ''}",
                    docs_says=f"{method} {display_path}",
                    code_says="(tidak ditemukan di codebase)",
                    openapi_says="(tidak ada)" if not has_openapi else f"{method} {display_path}",
                    file="—",
                    line=None,
                    suggested_fix=f"Hapus `{method} {display_path}` dari README, atau tandai deprecated.",
                ))
                continue

            # Case 3: In OpenAPI but NOT in code → spec/code desync (rare but possible)
            if has_openapi and not has_code:
                drift_counter += 1
                drifts.append(_make_drift(
                    id=f"d{drift_counter}",
                    severity="warning",
                    drift_type="openapi_orphan",
                    title="Endpoint ada di OpenAPI tapi tidak di code AST",
                    description="OpenAPI spec punya endpoint yang tidak terdeteksi di source code",
                    docs_says=f"{method} {display_path}" if has_docs else "(tidak ada di docs)",
                    code_says="(tidak ditemukan via AST)",
                    openapi_says=f"{method} {display_path}",
                    file="—",
                    line=None,
                ))
                continue

            # Case 4: All present — check for method/param mismatches
            if has_code and has_docs:
                # Method mismatch between docs and code
                # (already same method in this loop, so check param mismatches)
                param_drifts = _compare_params_3way(
                    code_item, doc_item, openapi_item, drift_counter, display_path
                )
                for pd in param_drifts:
                    drift_counter += 1
                    pd["id"] = f"d{drift_counter}"
                    drifts.append(pd)

    # Also run fuzzy matching for paths that are close but not exact
    # (catch renamed endpoints)
    _fuzzy_path_drifts = _find_fuzzy_mismatches(routes, docs, drifts, drift_counter)
    drifts.extend(_fuzzy_path_drifts)

    # Sort by severity
    severity_order = {"critical": 0, "warning": 1, "info": 2}
    drifts.sort(key=lambda d: severity_order.get(d["severity"], 3))

    return drifts


def _compare_params_3way(
    code_item: Dict, doc_item: Dict, openapi_item: Dict, counter: int, path: str
) -> List[Dict]:
    """Compare parameters across code, docs, and optionally OpenAPI."""
    drifts = []

    code_params = {p["name"].lower() for p in (code_item or {}).get("params", [])}
    doc_params = {p["name"].lower() for p in (doc_item or {}).get("params", [])}
    openapi_params = {p["name"].lower() for p in (openapi_item or {}).get("params", [])} if openapi_item else set()

    file_ref = (code_item or {}).get("file", "")
    line_ref = (code_item or {}).get("line")

    # Params in code but not in docs
    missing_in_docs = code_params - doc_params
    if missing_in_docs:
        also_in_openapi = missing_in_docs & openapi_params
        desc_parts = [f"Parameter {', '.join(missing_in_docs)} ada di code"]
        if also_in_openapi:
            desc_parts.append(f"dan OpenAPI spec")
        desc_parts.append("tapi tidak di README")

        drifts.append(_make_drift(
            id="",
            severity="warning",
            drift_type="parameter_mismatch",
            title="Parameter tidak terdokumentasi",
            description=" ".join(desc_parts),
            docs_says=f"Params: {', '.join(doc_params) if doc_params else 'none'}",
            code_says=f"Params: {', '.join(code_params)}",
            openapi_says=f"Params: {', '.join(openapi_params)}" if openapi_params else "",
            file=file_ref,
            line=line_ref,
            suggested_fix=f"Tambahkan parameter `{', '.join(missing_in_docs)}` ke docs endpoint `{path}`",
        ))

    # Params in docs but not in code
    extra_in_docs = doc_params - code_params
    if extra_in_docs:
        drifts.append(_make_drift(
            id="",
            severity="warning",
            drift_type="parameter_mismatch",
            title="Parameter di docs sudah tidak ada di code",
            description=f"Parameter {', '.join(extra_in_docs)} ada di docs tapi tidak di code",
            docs_says=f"Params: {', '.join(doc_params)}",
            code_says=f"Params: {', '.join(code_params) if code_params else 'none'}",
            openapi_says=f"Params: {', '.join(openapi_params)}" if openapi_params else "",
            file=file_ref,
            line=line_ref,
            suggested_fix=f"Hapus parameter `{', '.join(extra_in_docs)}` dari docs endpoint `{path}`",
        ))

    return drifts


def _find_fuzzy_mismatches(
    routes: List[Dict], docs: List[Dict], existing_drifts: List[Dict], counter: int
) -> List[Dict]:
    """Find path mismatches via fuzzy matching for routes/docs not already covered."""
    drifts = []

    # Paths already covered in existing drifts
    covered_code = set()
    covered_docs = set()
    for d in existing_drifts:
        code_str = d.get("code_says", "")
        docs_str = d.get("docs_says", "")
        for r in routes:
            if r["path"] in code_str:
                covered_code.add(_normalize_path(r["path"]))
        for doc in docs:
            if doc["path"] in docs_str:
                covered_docs.add(_normalize_path(doc["path"]))

    uncovered_routes = [r for r in routes if _normalize_path(r["path"]) not in covered_code]
    uncovered_docs = [d for d in docs if _normalize_path(d["path"]) not in covered_docs]

    matched_docs = set()
    for route in uncovered_routes:
        rpath = _normalize_path(route["path"])
        best_match = None
        best_score = 0

        for doc in uncovered_docs:
            dpath = _normalize_path(doc["path"])
            if dpath in matched_docs:
                continue
            score = _path_similarity(rpath, dpath)
            if score > best_score and score >= 0.6:
                best_score = score
                best_match = doc

        if best_match:
            counter += 1
            matched_docs.add(_normalize_path(best_match["path"]))
            drifts.append(_make_drift(
                id=f"d{counter}",
                severity="critical",
                drift_type="path_mismatch",
                title="Endpoint path tidak cocok",
                description=f"Path di docs berbeda dari code (similarity: {best_score:.0%})",
                docs_says=f"{best_match['method']} {best_match['path']}",
                code_says=f"{route['method']} {route['path']}",
                file=route.get("file", ""),
                line=route.get("line"),
                suggested_fix=f"Update docs: ubah `{best_match['path']}` → `{route['path']}`",
            ))

    return drifts
