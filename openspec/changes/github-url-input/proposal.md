# Proposal: GitHub URL Input

## Intent
Enable users to scan repositories directly from a GitHub URL instead of requiring manual ZIP upload. This dramatically improves the demo experience — judges can paste any public repo URL and see results instantly.

## Scope
- New API endpoint `POST /api/scan-github` accepting `{ url, branch }`
- GitHub URL validation (must be valid github.com URL)
- Shallow clone with GitPython (`depth=1` for speed)
- Branch fallback (try specified branch, fall back to default)
- Frontend tab toggle between ZIP Upload and GitHub URL modes
- Shared scan pipeline — both input methods feed into the same `_run_scan()` core logic

## Out of Scope
- Private repository support (would require GitHub OAuth)
- GitLab, Bitbucket, or other Git hosts
- Webhook-triggered scans

## Motivation
ZIP upload adds friction to the user experience. During a live demo, asking judges to download a ZIP, then re-upload it, breaks flow. With GitHub URL input, the experience becomes: paste URL → click scan → see results. This is the expected UX for a modern developer tool.
