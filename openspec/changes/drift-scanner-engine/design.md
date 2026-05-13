# Design: Drift Scanner Engine

## Architecture

The scanner follows a pipeline architecture:

1. **Upload Handler** receives ZIP file, extracts to temporary directory
2. **Route Extractor** walks Python files, uses AST to find FastAPI decorators
3. **Doc Parser** reads README.md, uses regex to find endpoint mentions
4. **Drift Comparator** normalizes and matches routes vs docs, classifies mismatches
5. **Score Calculator** computes health score based on drift count and severity
6. **AI Suggestions** enhances each drift with OpenAI-generated fix text

## Data Flow

Upload Handler outputs extracted project directory.
Route Extractor outputs list of route objects (path, method, params, file, line).
Doc Parser outputs list of documented endpoint objects (path, method, params, source).
Drift Comparator outputs list of drift objects (severity, type, docs_says, code_says).
Score Calculator outputs integer 0-100.

## Key Technical Decisions
- **Python AST over regex for code parsing**: More reliable for nested decorators, avoids false matches
- **Fuzzy path matching**: Uses SequenceMatcher to detect singular/plural differences (user vs users)
- **Severity classification**: Critical (missing/wrong endpoints), Warning (param mismatch), Info (outdated docs)
- **Score formula**: Start at 100, deduct 15/critical, 8/warning, 3/info, clamp to 0-100

## Tech Stack
- FastAPI for API server
- Python ast module for code parsing
- Regex for documentation parsing
- OpenAI gpt-5.4-mini for AI suggestions
- Docker + Kubernetes for deployment
