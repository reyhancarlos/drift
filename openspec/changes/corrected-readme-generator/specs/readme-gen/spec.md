# Spec: Corrected README Generator

## ADDED Requirements

### Requirement: Generate Corrected README via AI
The system MUST generate a complete, corrected README.md based on actual code routes and detected drifts.

#### Scenario: Successful AI generation
- GIVEN a completed scan with `scan_id`
- AND the Gemini API key is configured
- WHEN the user requests corrected README via `GET /api/corrected-readme/{scan_id}`
- THEN the system calls Gemini API with original README, code routes, and drifts
- AND returns a corrected README in Markdown format
- AND the corrected README includes ALL endpoints found in code
- AND the corrected README does NOT include endpoints that no longer exist in code

#### Scenario: AI API unavailable
- GIVEN a completed scan with `scan_id`
- AND the Gemini API key is NOT configured or API call fails
- WHEN the user requests corrected README
- THEN the system generates a template-based README listing all code routes
- AND each route includes method, path, and parameter names with types

#### Scenario: Invalid scan_id
- GIVEN a `scan_id` that does not exist in the scan cache
- WHEN the user requests corrected README
- THEN the system returns HTTP 404 with message "Scan ID tidak ditemukan. Lakukan scan ulang."

### Requirement: Frontend README Modal
The frontend MUST display the corrected README in a modal with copy functionality.

#### Scenario: Generate button click
- GIVEN the report page with scan results
- WHEN the user clicks "Generate Corrected README"
- THEN the button shows a loading spinner
- AND the system fetches the corrected README from the API
- AND displays it in a full-screen modal overlay

#### Scenario: Copy to clipboard
- GIVEN the README modal is open with generated content
- WHEN the user clicks "Copy to Clipboard"
- THEN the full README text is copied to the system clipboard
- AND the button changes to green with "Copied!" text for 2 seconds

#### Scenario: Close modal
- GIVEN the README modal is open
- WHEN the user clicks the backdrop or the X button
- THEN the modal is closed and page scrolling is restored
