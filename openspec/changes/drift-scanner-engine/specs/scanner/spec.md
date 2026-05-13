# Delta for Scanner

## ADDED Requirements

### Requirement: Route Extraction
The system MUST extract all FastAPI route definitions from Python source files.

#### Scenario: Standard route decorator
- GIVEN a Python file with `@app.get("/api/users")`
- WHEN the route extractor processes the file
- THEN it extracts path="/api/users", method="GET", and all function parameters

#### Scenario: APIRouter with prefix
- GIVEN a router with `APIRouter(prefix="/api")` and `@router.post("/users")`
- WHEN the route extractor processes the file
- THEN it extracts the combined path="/api/users"

### Requirement: Documentation Parsing
The system MUST extract API endpoint claims from README.md and documentation files.

#### Scenario: Markdown endpoint pattern
- GIVEN a README containing `POST /api/users`
- WHEN the doc parser processes the file
- THEN it extracts method="POST", path="/api/users"

#### Scenario: Markdown table format
- GIVEN a README with table rows like `| GET | /api/users | List users |`
- WHEN the doc parser processes the file
- THEN it extracts each row as a documented endpoint

### Requirement: Drift Comparison
The system MUST identify mismatches between extracted routes and documented endpoints.

#### Scenario: Path mismatch
- GIVEN code has `/api/users` but docs say `/api/user`
- WHEN comparison runs
- THEN a critical drift of type "path_mismatch" is reported

#### Scenario: Method mismatch
- GIVEN code uses PUT but docs say PATCH
- WHEN comparison runs
- THEN a critical drift of type "method_mismatch" is reported

#### Scenario: Missing documentation
- GIVEN a route exists in code but not in docs
- WHEN comparison runs
- THEN a critical drift of type "missing_endpoint" is reported

#### Scenario: Outdated documentation
- GIVEN docs describe an endpoint not in code
- WHEN comparison runs
- THEN an info drift of type "outdated_endpoint" is reported

### Requirement: Drift Score
The system MUST calculate a documentation health score from 0 to 100.

#### Scenario: Perfect documentation
- GIVEN all routes are correctly documented
- WHEN score is calculated
- THEN the score is 100

#### Scenario: Many drifts
- GIVEN 5 critical and 3 warning drifts
- WHEN score is calculated
- THEN the score reflects deductions per severity level
