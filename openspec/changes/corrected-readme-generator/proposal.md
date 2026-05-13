# Proposal: Corrected README Generator

## Intent
Go beyond just detecting documentation drift — automatically generate a fully corrected README.md based on actual code routes. This transforms Drift from a "problem detector" into a "problem solver."

## Scope
- API endpoint `GET /api/corrected-readme/{scan_id}` returns AI-generated corrected README
- Uses Gemini API (gemini-2.0-flash) to rewrite the README based on actual routes and detected drifts
- Fallback to template-based generation if AI API is unavailable
- Frontend modal to display corrected README with copy-to-clipboard functionality
- Generated README includes all endpoints from code with correct methods, paths, and parameters

## Out of Scope
- Direct file writing to repo (user must copy-paste or download)
- Git commit/PR creation
- Non-API documentation sections (installation, configuration, etc.)

## Motivation
Most documentation tools stop at reporting problems. Drift goes further by providing a complete solution: a ready-to-use corrected README. During demo, judges see: "Drift found 10 problems in your docs. Here's the fixed version — copy and paste." This differentiates Drift from every other doc analysis tool.
