# Delta for Frontend

## ADDED Requirements

### Requirement: Repository Upload
The system MUST allow users to upload a ZIP file for scanning.

#### Scenario: Drag and drop upload
- GIVEN a user on the upload page
- WHEN the user drags a ZIP file onto the upload area
- THEN the file is uploaded and scanning begins

#### Scenario: Invalid file type
- GIVEN a user uploads a non-ZIP file
- WHEN the upload is attempted
- THEN an error message is shown

### Requirement: Drift Report Dashboard
The system MUST display scan results in a clear, visual dashboard.

#### Scenario: Summary display
- GIVEN a completed scan
- WHEN the report loads
- THEN summary cards show total drifts, critical count, warning count, info count

#### Scenario: Drift score display
- GIVEN a completed scan with drift_score in response
- WHEN the report loads
- THEN the drift score (0-100) is prominently displayed with color coding

#### Scenario: Drift list
- GIVEN drifts are found
- WHEN viewing the report
- THEN each drift shows severity badge, type, and description

### Requirement: Drift Detail View
The system MUST show side-by-side comparison for each drift.

#### Scenario: Side-by-side view
- GIVEN a user clicks on a drift item
- WHEN the detail view opens
- THEN docs_says is shown on the left and code_says on the right

#### Scenario: AI suggestion display
- GIVEN a drift with suggested_fix
- WHEN viewing drift detail
- THEN the AI suggestion is displayed below the comparison

### Requirement: Corrected README
The system MUST allow users to generate a corrected README.

#### Scenario: Generate README
- GIVEN a completed scan
- WHEN user clicks Generate Corrected README
- THEN the system calls the API and displays the corrected markdown
