# Proposal: Multi-Framework Support

## Intent
Extend Drift beyond FastAPI-only scanning to support Flask and Express.js projects, with automatic framework detection. This makes Drift universally useful for any web API project, dramatically expanding its target audience.

## Scope
- New `flask_extractor.py` — Python AST-based extraction of Flask route definitions (`@app.route()`, Flask 2.0+ shorthand `@app.get()`, Blueprint support)
- New `express_extractor.py` — Regex-based extraction of Express.js route definitions (`app.get()`, `router.post()`, `app.use()` prefix mounting)
- New `framework_detector.py` — Auto-detect framework by analyzing `requirements.txt`, `package.json`, and import patterns in source files
- Update `_run_scan()` in `app.py` to auto-select the correct extractor based on detected framework
- Update frontend tagline and UI to reflect universal framework support

## Out of Scope
- Django, Spring Boot, Go frameworks (roadmap items)
- Framework-specific OpenAPI generation (reuse existing generic parser)

## Motivation
FastAPI-only support limits Drift to a niche audience. Flask and Express.js are the two most popular web frameworks alongside FastAPI, covering the majority of API projects judges and users might test with.
