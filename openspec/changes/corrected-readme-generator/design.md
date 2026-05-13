# Design: Corrected README Generator

## Architecture

### Backend Flow
```
GET /api/corrected-readme/{scan_id}
  ├── Lookup scan data from in-memory cache (_scans dict)
  ├── Call generate_corrected_readme() from scanner/ai_suggestions.py
  │   ├── Build prompt with:
  │   │   ├── Original README content (truncated to 3000 chars)
  │   │   ├── Actual code routes (JSON, truncated to 3000 chars)
  │   │   └── Detected drifts list (JSON, truncated to 2000 chars)
  │   │
  │   ├── Call Gemini API (gemini-2.0-flash, temperature=0.3)
  │   │   └── Prompt instructs: rewrite README with correct endpoints,
  │   │       keep Markdown format, ensure ALL code endpoints documented
  │   │
  │   └── Fallback: template-based README if API unavailable
  │       └── Lists all routes with method, path, params in Markdown
  │
  └── Return { scan_id, corrected_readme }
```

### AI Prompt Strategy
- Provide original README as context so AI preserves writing style and structure
- Provide actual routes as ground truth
- Provide drift list so AI knows exactly what to fix
- Constrain output: "Tulis HANYA README content, tanpa penjelasan tambahan"
- Low temperature (0.3) for factual accuracy over creativity

### Frontend
- "Generate Corrected README" button on report page
- Loading state with spinner while AI generates
- Modal overlay displaying generated README in monospace font
- Copy-to-clipboard button with visual feedback (green checkmark)
- Modal dismissable via backdrop click or X button

### Scan Data Caching
- Scan results stored in `_scans` dict keyed by `scan_id`
- Includes: routes, docs, openapi_endpoints, drifts, original_readme
- In-memory only (no persistence across restarts)
- Required because README generation happens as separate request after scan
