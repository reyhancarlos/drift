"""
Drift Score Calculator — Calculate a documentation health score (0-100).
Higher = healthier documentation.

Scoring uses ratio-based approach so the score is proportional
to project size, not just absolute drift count.
"""

from typing import List, Dict


def calculate_drift_score(routes: List[Dict], docs: List[Dict], drifts: List[Dict]) -> int:
    """
    Calculate drift score (0-100) using weighted ratio approach.

    Components:
    1. Coverage Score (40%): How many code endpoints are documented?
    2. Accuracy Score (40%): Of documented endpoints, how many are correct?
    3. Freshness Score (20%): Are there outdated/phantom endpoints in docs?

    This ensures the score scales with project size — a project with
    100 endpoints and 5 drifts scores much higher than a project with
    5 endpoints and 5 drifts.
    """
    total_routes = len(routes)
    total_docs = len(docs)

    # Edge case: no code routes found
    if total_routes == 0:
        return 100 if len(drifts) == 0 else 50

    # --- Count drift types ---
    missing = 0       # in code, not in docs
    outdated = 0      # in docs, not in code
    method_mismatch = 0
    path_mismatch = 0
    param_mismatch = 0
    openapi_orphan = 0

    for d in drifts:
        dtype = d.get("type", "")
        if dtype == "missing_endpoint":
            missing += 1
        elif dtype == "outdated_endpoint":
            outdated += 1
        elif dtype == "method_mismatch":
            method_mismatch += 1
        elif dtype == "path_mismatch":
            path_mismatch += 1
        elif dtype == "parameter_mismatch":
            param_mismatch += 1
        elif dtype == "openapi_orphan":
            openapi_orphan += 1

    # --- 1. Coverage Score (40%) ---
    # What fraction of code endpoints are documented at all?
    documented = max(0, total_routes - missing)
    coverage_ratio = documented / total_routes
    coverage_score = coverage_ratio * 40

    # --- 2. Accuracy Score (40%) ---
    # Of the documented endpoints, how many have correct method/path/params?
    accuracy_issues = method_mismatch + path_mismatch + param_mismatch
    if documented > 0:
        accuracy_ratio = max(0, 1 - (accuracy_issues / documented))
    else:
        accuracy_ratio = 0  # nothing documented = no accuracy to score
    accuracy_score = accuracy_ratio * 40

    # --- 3. Freshness Score (20%) ---
    # Are there phantom/outdated endpoints in docs that don't exist in code?
    if total_docs > 0:
        freshness_ratio = max(0, 1 - (outdated / total_docs))
    else:
        # No docs at all — freshness is N/A, give partial credit
        freshness_ratio = 0.5
    freshness_score = freshness_ratio * 20

    # --- Final Score ---
    score = coverage_score + accuracy_score + freshness_score

    # Clamp 0-100
    return max(0, min(100, round(score)))
