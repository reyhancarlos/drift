# Proposal: Drift Scanner Engine

## Intent
Build the core engine that detects documentation-code drift in FastAPI projects by comparing actual route definitions against documented API endpoints.

## Scope
- Parse FastAPI route definitions from Python source files using AST
- Parse README.md and docs folder to extract documented API endpoints
- Compare both sides and identify mismatches (path, method, parameter, missing, outdated)
- Classify each drift by severity (critical, warning, info)
- Calculate documentation health score (0-100)

## Approach
Use Python AST module for reliable code parsing (not regex) to extract route decorators, parameters, and return types. Use regex patterns for documentation parsing since README is free-text. Comparison logic uses normalized path matching with fuzzy matching for similar paths (e.g., /api/user vs /api/users).
