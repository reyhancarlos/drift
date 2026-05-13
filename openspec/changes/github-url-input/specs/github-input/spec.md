# Spec: GitHub URL Input

## ADDED Requirements

### Requirement: GitHub URL Scan Endpoint
The system MUST accept a GitHub repository URL and scan it for documentation drift.

#### Scenario: Valid public repository
- GIVEN a valid GitHub URL `https://github.com/user/repo`
- WHEN the user submits a scan request with this URL
- THEN the system clones the repository (shallow, depth=1)
- AND runs the full drift scan pipeline
- AND returns the same response format as ZIP upload scan

#### Scenario: Invalid URL format
- GIVEN an invalid URL like `not-a-url` or `https://gitlab.com/user/repo`
- WHEN the user submits a scan request
- THEN the system returns HTTP 400 with error message "URL harus berupa GitHub repository URL yang valid"

#### Scenario: Private or non-existent repository
- GIVEN a GitHub URL pointing to a private or non-existent repo
- WHEN the system attempts to clone
- THEN the system returns HTTP 400 with descriptive error about clone failure

#### Scenario: Branch not found
- GIVEN a valid repo URL but non-existent branch name
- WHEN the system attempts to clone with specified branch
- THEN the system falls back to cloning with default branch

### Requirement: Frontend Tab Toggle
The frontend MUST provide two input modes: ZIP Upload and GitHub URL.

#### Scenario: Tab switching
- GIVEN the upload page
- WHEN the user clicks "GitHub URL" tab
- THEN the ZIP upload zone is hidden
- AND the GitHub URL input form is shown
- AND the URL input is auto-focused

#### Scenario: Enter key submission
- GIVEN the GitHub URL input is focused and contains a valid URL
- WHEN the user presses Enter
- THEN the scan is triggered automatically
