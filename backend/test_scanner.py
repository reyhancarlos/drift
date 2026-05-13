"""
Quick test — run: python test_scanner.py
"""
import json
from scanner.route_extractor import extract_routes
from scanner.doc_parser import parse_docs
from scanner.openapi_parser import parse_openapi
from scanner.drift_comparator import compare_drifts, compare_drifts_3way
from scanner.score_calculator import calculate_drift_score

PROJECT = "test_repos/sample-ecommerce"

def main():
    print("=" * 60)
    print("DRIFT SCANNER TEST — sample-ecommerce")
    print("=" * 60)

    routes = extract_routes(PROJECT)
    docs = parse_docs(PROJECT)
    openapi = parse_openapi(PROJECT)

    print(f"\n📦 Sources detected:")
    print(f"   Code routes (AST):     {len(routes)}")
    print(f"   Doc endpoints (README): {len(docs)}")
    print(f"   OpenAPI endpoints:      {len(openapi)}")

    # Use 3-way if OpenAPI available
    if openapi:
        print("\n🔺 Using 3-WAY comparison (Code vs OpenAPI vs Docs)")
        drifts = compare_drifts_3way(routes, docs, openapi)
    else:
        print("\n🔺 Using 2-WAY comparison (Code vs Docs)")
        drifts = compare_drifts(routes, docs)

    score = calculate_drift_score(routes, docs, drifts)

    print(f"\n📊 Drift Score: {score}/100")
    print(f"   Total drifts: {len(drifts)}")
    print(f"   Critical: {len([d for d in drifts if d['severity'] == 'critical'])}")
    print(f"   Warning:  {len([d for d in drifts if d['severity'] == 'warning'])}")
    print(f"   Info:     {len([d for d in drifts if d['severity'] == 'info'])}")

    print("\n--- Drift Details ---")
    for d in drifts:
        icon = {"critical": "🔴", "warning": "🟡", "info": "🔵"}.get(d["severity"], "⚪")
        print(f"\n{icon} [{d['severity'].upper()}] {d['title']}")
        print(f"   Type: {d['type']}")
        print(f"   Docs says: {d['docs_says']}")
        print(f"   Code says: {d['code_says']}")
        if d.get("openapi_says"):
            print(f"   OpenAPI says: {d['openapi_says']}")
        print(f"   Fix: {d['suggested_fix'][:100]}")

    print("\n" + "=" * 60)
    print("TEST COMPLETE")

if __name__ == "__main__":
    main()
