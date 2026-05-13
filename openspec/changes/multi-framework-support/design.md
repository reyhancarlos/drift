# Design: Multi-Framework Support

## Architecture

All extractors follow the same plugin pattern — each returns `List[Dict]` with identical schema:
```python
[{"path": "/api/users", "method": "GET", "params": [...], "file": "app.py", "line": 12}]
```

### Framework Detection Pipeline
```
project_dir/
    │
    ▼
framework_detector.detect_framework(project_dir)
    │
    ├─ Check requirements.txt → "fastapi" → FastAPI
    ├─ Check requirements.txt → "flask" → Flask
    ├─ Check package.json → "express" → Express
    ├─ Scan .py imports → from fastapi/flask import
    ├─ Scan .js imports → require('express')
    │
    ▼
Returns: (framework_name, detail_string, extractor_function)
```

### Scoring System
Each detection signal has a weight score. Framework with highest score wins:
- Dependency file mention: +3 points
- Import statement found: +2 points per file (sampled up to 20)
- Framework-specific pattern (e.g. `Flask(__name__)`): +1 point

### Flask Extractor (`flask_extractor.py`)
- Uses Python AST to parse decorators
- Handles `@app.route('/path', methods=['GET', 'POST'])`
- Handles Flask 2.0+ shorthand: `@app.get('/path')`
- Resolves Blueprint `url_prefix` for combined paths
- Extracts function parameters as route params

### Express Extractor (`express_extractor.py`)
- Uses regex (no JS AST parser needed — keeps dependencies minimal)
- Handles `app.get('/path', handler)` and `router.post('/path', handler)`
- Resolves `app.use('/prefix', router)` mounting
- Supports `.js`, `.ts`, `.mjs` files
- Skips `node_modules/`, `dist/`, `build/`

## Integration
`app.py._run_scan()` calls `detect_framework()` first, receives the correct extractor function, then proceeds with existing pipeline. Response JSON includes `framework` and `framework_detail` fields.
