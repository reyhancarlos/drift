# Design: GitHub URL Input

## Architecture

### Backend
- New Pydantic model `GitHubScanRequest` with fields `url: str` and `branch: str = "main"`
- New endpoint `POST /api/scan-github` in `app.py`
- Uses `GitPython` library for shallow cloning (`git.Repo.clone_from()`)
- Clone into temp directory, run shared `_run_scan()`, cleanup temp dir in `finally` block

### Frontend
- Tab toggle component switching between "Upload ZIP" and "GitHub URL" views
- GitHub URL input with real-time validation
- Branch input (defaults to "main")
- Inline error display (no alert popups)
- Enter key triggers scan for better UX

### Request Flow
```
User pastes URL → Frontend validates format → POST /api/scan-github
→ Backend validates URL (regex) → Clean URL (strip .git, /tree/branch)
→ git clone --depth=1 → _run_scan(clone_dir) → Return results
→ Frontend stores in localStorage → Redirect to report.html
```

### Error Handling
- Invalid URL format → 400 with validation message
- Clone failure (private repo, bad URL) → 400 with descriptive error
- Branch not found → Auto-fallback to default branch
- Timeout → Clone has 30s timeout via subprocess

### Dependencies Added
- `gitpython` in `requirements.txt`
- `git` package in Dockerfile (`apt-get install git`)
