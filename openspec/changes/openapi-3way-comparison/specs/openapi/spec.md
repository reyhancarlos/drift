# Spec: OpenAPI 3-Way Comparison

## ADDED Requirements

### Requirement: OpenAPI Spec Detection
The system MUST attempt to detect or generate an OpenAPI spec from FastAPI projects.

#### Scenario: Static spec file exists
- GIVEN a project with `openapi.json` in the root or `docs/` directory
- WHEN the scan runs
- THEN the system parses the static spec file and extracts endpoint definitions

#### Scenario: No static spec, FastAPI app found
- GIVEN a project with a FastAPI app but no static OpenAPI file
- WHEN the scan runs
- THEN the system attempts to import the app and call `.openapi()` to generate the spec dynamically

#### Scenario: No FastAPI app detected
- GIVEN a project where no FastAPI app variable is found
- WHEN the scan runs
- THEN the system falls back to 2-way comparison (Code vs Docs only)
- AND `summary.has_openapi` is set to `false`

### Requirement: 3-Way Drift Detection
The system MUST compare endpoints across Code AST, OpenAPI spec, and README docs simultaneously.

#### Scenario: Endpoint in code and OpenAPI but not in docs
- GIVEN an endpoint exists in source code and OpenAPI spec
- AND the endpoint is NOT mentioned in README documentation
- WHEN comparison runs
- THEN a drift item is created with severity "critical" and type "missing_endpoint"
- AND the drift description mentions both Code and OpenAPI as sources

#### Scenario: Endpoint in docs but not in code or OpenAPI
- GIVEN an endpoint is documented in README
- AND the endpoint does NOT exist in source code or OpenAPI spec
- WHEN comparison runs
- THEN a drift item is created with type "outdated_endpoint"

#### Scenario: Parameter mismatch across 3 sources
- GIVEN an endpoint exists in all 3 sources
- AND the parameter list differs between code and docs
- WHEN comparison runs
- THEN a drift item includes `openapi_says` field showing what OpenAPI spec reports

### Requirement: Response Format
The API response MUST include OpenAPI metadata.

#### Scenario: OpenAPI detected
- GIVEN a scan where OpenAPI spec was successfully parsed
- THEN `summary.has_openapi` equals `true`
- AND `summary.total_endpoints_in_openapi` shows the count
- AND applicable drift items include `openapi_says` field

#### Scenario: OpenAPI not detected
- GIVEN a scan where no OpenAPI spec was found
- THEN `summary.has_openapi` equals `false`
- AND `summary.total_endpoints_in_openapi` equals `0`
- AND drift items do NOT include `openapi_says` field
