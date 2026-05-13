# Proposal: OpenAPI 3-Way Comparison

## Intent
Upgrade drift detection from 2-way (Code vs Docs) to 3-way (Code AST vs OpenAPI Spec vs README Docs). FastAPI auto-generates an OpenAPI/Swagger spec from code — this is a third source of truth that no other documentation drift tool compares against.

## Scope
- Integrate existing `openapi_parser.py` module into the scan pipeline
- New `compare_drifts_3way()` function in drift comparator
- Detect discrepancies between all three sources simultaneously
- Add `openapi_says` field to drift items when OpenAPI data is available
- Frontend shows 3-column diff view (red=docs, purple=OpenAPI, green=code)
- Summary includes OpenAPI endpoint count and "3-Way Comparison Active" badge

## Out of Scope
- Remote OpenAPI spec fetching (only local spec files or auto-generated)
- OpenAPI v2 (Swagger) full support (basic support only)
- YAML spec parsing (JSON only for now)

## Motivation
This is Drift's unique differentiator globally. Other doc drift tools compare docs vs code (2 sources). Drift compares 3 sources simultaneously: what the code says (AST parsing), what the auto-generated spec says (OpenAPI), and what the human-written docs say (README). When all 3 disagree, that's a clear signal of drift. This level of analysis doesn't exist in any other tool.
