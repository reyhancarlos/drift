# Tasks: OpenAPI 3-Way Comparison

## Backend Tasks
- [x] Wire `parse_openapi()` into `_run_scan()` pipeline in `app.py`
- [x] Implement `compare_drifts_3way()` in `scanner/drift_comparator.py`
- [x] Add `_compare_params_3way()` for parameter comparison across 3 sources
- [x] Add `_find_fuzzy_mismatches()` for renamed endpoint detection
- [x] Update `_make_drift()` to support `openapi_says` field
- [x] Add conditional logic: use 3-way if OpenAPI available, else fallback to 2-way
- [x] Add `total_endpoints_in_openapi` and `has_openapi` to summary response
- [x] Add `sources.openapi_endpoints` to response
- [x] Store `openapi_endpoints` in scan cache for detail retrieval
- [x] Add `GET /api/scan/{scan_id}` endpoint for raw scan data access
- [x] Test 3-way comparison with sample-ecommerce project

## Frontend Tasks
- [x] Add "3-Way Comparison Active" badge in score section
- [x] Add OpenAPI endpoint stats card (purple theme)
- [x] Update drift detail view to support 3-column layout
- [x] Add purple-themed OpenAPI diff block
- [x] Auto-detect and show/hide OpenAPI column based on `openapi_says` field
- [x] Update endpoint stats grid (2 cols → 3 cols when OpenAPI present)
