# Delta for Multi-Framework Support

## ADDED Requirements

### Requirement: Framework Auto-Detection
The system MUST automatically detect the web framework used in a scanned project.

#### Scenario: FastAPI project detection
- GIVEN a project with `requirements.txt` containing "fastapi"
- WHEN the framework detector analyzes the project
- THEN it returns framework="fastapi" and selects the FastAPI route extractor

#### Scenario: Flask project detection
- GIVEN a project with `requirements.txt` containing "flask"
- WHEN the framework detector analyzes the project
- THEN it returns framework="flask" and selects the Flask route extractor

#### Scenario: Express.js project detection
- GIVEN a project with `package.json` containing "express" dependency
- WHEN the framework detector analyzes the project
- THEN it returns framework="express" and selects the Express route extractor

#### Scenario: Unknown framework fallback
- GIVEN a project with no recognized framework signals
- WHEN the framework detector analyzes the project
- THEN it returns framework="unknown" and tries all available extractors

### Requirement: Flask Route Extraction
The system MUST extract route definitions from Flask applications.

#### Scenario: Classic route decorator
- GIVEN a Python file with `@app.route('/users', methods=['GET', 'POST'])`
- WHEN the Flask extractor processes the file
- THEN it extracts two routes: GET /users and POST /users

#### Scenario: Flask 2.0+ shorthand
- GIVEN a Python file with `@app.get('/users')`
- WHEN the Flask extractor processes the file
- THEN it extracts path="/users", method="GET"

#### Scenario: Blueprint with prefix
- GIVEN a Blueprint with `url_prefix="/api"` and route `@bp.post('/items')`
- WHEN the Flask extractor processes the file
- THEN it extracts the combined path="/api/items"

### Requirement: Express.js Route Extraction
The system MUST extract route definitions from Express.js applications.

#### Scenario: App-level route
- GIVEN a JS file with `app.get('/api/users', getUsers)`
- WHEN the Express extractor processes the file
- THEN it extracts path="/api/users", method="GET"

#### Scenario: Router with mounting
- GIVEN `router.post('/items', createItem)` and `app.use('/api', router)`
- WHEN the Express extractor processes the file
- THEN it extracts the combined path="/api/items"

## MODIFIED Requirements

### Requirement: Scan Pipeline
The scan pipeline MUST auto-select the appropriate route extractor based on detected framework.
(Previously: hardcoded to FastAPI extractor only)

#### Scenario: Mixed signals
- GIVEN a project with both Flask and Express signals
- WHEN the framework detector analyzes the project
- THEN it selects the framework with the highest confidence score
