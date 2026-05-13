# Tasks: Multi-Framework Support

## 1. Framework Detection
- [x] 1.1 Create `scanner/framework_detector.py`
- [x] 1.2 Implement dependency file scanning (requirements.txt, package.json)
- [x] 1.3 Implement import pattern scanning (sample up to 20 files per language)
- [x] 1.4 Implement scoring system with weighted signals
- [x] 1.5 Return extractor function via `get_extractor()` helper

## 2. Flask Route Extractor
- [x] 2.1 Create `scanner/flask_extractor.py`
- [x] 2.2 Parse `@app.route()` with methods parameter using Python AST
- [x] 2.3 Parse Flask 2.0+ shorthand (`@app.get`, `@app.post`, etc.)
- [x] 2.4 Resolve Blueprint `url_prefix` for combined paths
- [x] 2.5 Extract function parameters as route params
- [x] 2.6 Test with sample Flask project (5 routes detected) ✅

## 3. Express.js Route Extractor
- [x] 3.1 Create `scanner/express_extractor.py`
- [x] 3.2 Parse `app.get('/path', handler)` patterns with regex
- [x] 3.3 Parse `router.method()` patterns
- [x] 3.4 Resolve `app.use('/prefix', router)` mounting
- [x] 3.5 Support `.js`, `.ts`, `.mjs` file extensions
- [x] 3.6 Test with sample Express project (5 routes detected) ✅

## 4. Backend Integration
- [x] 4.1 Update `_run_scan()` to call `detect_framework()` first
- [x] 4.2 Add `framework` and `framework_detail` fields to scan response
- [x] 4.3 Fallback: try all extractors if framework unknown

## 5. Frontend Updates
- [x] 5.1 Remove "FastAPI" from tagline → "Upload your project"
- [x] 5.2 Add "Supports FastAPI · Flask · Express.js" hint text
- [x] 5.3 Show framework badge on report page (color-coded per framework)
- [x] 5.4 Update loading text to "Detecting framework & extracting routes..."
