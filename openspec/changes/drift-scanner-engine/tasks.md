# Tasks

## 1. Route Extractor
- [x] 1.1 Walk project directory, find all .py files (skip venv, __pycache__)
- [x] 1.2 Parse each file with Python AST
- [x] 1.3 Detect FastAPI route decorators (@app.get, @router.post, etc.)
- [x] 1.4 Extract path, method, parameters, return type, file, line number
- [x] 1.5 Handle APIRouter prefix concatenation

## 2. Doc Parser
- [x] 2.1 Find README.md and docs files
- [x] 2.2 Pattern 1: inline endpoint mentions (GET /api/users)
- [x] 2.3 Pattern 2: markdown table rows
- [x] 2.4 Pattern 3: endpoint: /path format
- [x] 2.5 Extract parameters from surrounding context

## 3. Drift Comparator
- [x] 3.1 Normalize paths for comparison
- [x] 3.2 Exact match comparison (method, params)
- [x] 3.3 Fuzzy match for similar paths
- [x] 3.4 Detect undocumented endpoints
- [x] 3.5 Detect outdated doc endpoints
- [x] 3.6 Classify severity per drift type

## 4. Score Calculator
- [x] 4.1 Implement scoring formula
- [x] 4.2 Coverage bonus/penalty logic

## 5. API Endpoint
- [x] 5.1 POST /api/scan accepting ZIP upload
- [x] 5.2 ZIP extraction with nested folder handling
- [x] 5.3 Full pipeline: extract, parse, compare, score, respond
- [x] 5.4 Error handling (bad ZIP, empty repo, no docs)
