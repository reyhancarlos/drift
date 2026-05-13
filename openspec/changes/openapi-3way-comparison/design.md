# Design: OpenAPI 3-Way Comparison

## Architecture

### OpenAPI Spec Detection (existing module: `scanner/openapi_parser.py`)
Two strategies for obtaining the OpenAPI spec:
1. **Static file detection** — search for `openapi.json`, `swagger.json` in common locations
2. **Dynamic generation** — find the FastAPI app variable, import it via subprocess, call `.openapi()` to generate spec

### 3-Way Comparison Logic (`compare_drifts_3way()`)
```
Inputs: routes (AST), docs (README), openapi_endpoints (OpenAPI spec)

For each unique endpoint path across all 3 sources:
  Case 1: In Code + OpenAPI but NOT in Docs → "Endpoint tidak terdokumentasi" (critical)
  Case 2: In Docs but NOT in Code → "Endpoint di docs sudah tidak ada" (critical/info)
  Case 3: In OpenAPI but NOT in Code AST → "OpenAPI orphan" (warning, rare)
  Case 4: In all sources → compare parameters across all 3 (param mismatch detection)
  
After exact matching: fuzzy path matching for renamed endpoints
```

### Data Flow
```
_run_scan(extract_dir)
  ├── extract_routes()        → routes (AST)
  ├── parse_docs()            → docs (README)
  ├── parse_openapi()         → openapi_endpoints (spec)
  │
  ├── if openapi_endpoints:
  │     compare_drifts_3way(routes, docs, openapi_endpoints)
  │   else:
  │     compare_drifts(routes, docs)    # fallback to 2-way
  │
  ├── enhance_suggestions()
  └── calculate_drift_score()
```

### API Response Changes
- `summary.total_endpoints_in_openapi` — new field (int)
- `summary.has_openapi` — new field (bool)
- `sources.openapi_endpoints` — new field (int)
- Each drift item may include `openapi_says` field (string, only when OpenAPI data exists)

### Frontend Changes
- Score section: "3-Way Comparison Active" badge (purple) when `has_openapi: true`
- Endpoint stats: 3 cards instead of 2 when OpenAPI detected
- Drift detail: 3-column diff view (docs=red, openapi=purple, code=green)
- Auto-fallback to 2-column when no OpenAPI data
