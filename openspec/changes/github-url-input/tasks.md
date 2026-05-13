# Tasks: GitHub URL Input

## Backend Tasks
- [x] Add `gitpython` to `requirements.txt`
- [x] Add `git` to Dockerfile (`apt-get install git`)
- [x] Create `GitHubScanRequest` Pydantic model
- [x] Implement `POST /api/scan-github` endpoint
- [x] Add GitHub URL validation (regex)
- [x] Add URL cleaning (strip `.git`, `/tree/branch` suffixes)
- [x] Implement shallow clone (`depth=1`, `single_branch=True`)
- [x] Add branch fallback logic
- [x] Refactor scan logic into shared `_run_scan()` function
- [x] Add temp directory cleanup in `finally` block
- [x] Test with public FastAPI repos

## Frontend Tasks
- [x] Add tab toggle UI (Upload ZIP / GitHub URL)
- [x] Create GitHub URL input section with URL + branch fields
- [x] Add `switchTab()` function
- [x] Implement `startGithubScan()` function
- [x] Add inline error display (not alert)
- [x] Add Enter key listener on URL input
- [x] Update scanning steps (5 steps instead of 4)
