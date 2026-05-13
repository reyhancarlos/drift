# Delta for AI

## ADDED Requirements

### Requirement: AI Fix Suggestions
The system MUST generate AI-powered fix suggestions for each drift item.

#### Scenario: Method mismatch suggestion
- GIVEN a drift where docs say GET but code uses DELETE
- WHEN AI suggestion is generated
- THEN the suggestion explains what to change with example documentation text

#### Scenario: API unavailable fallback
- GIVEN the OpenAI API is unavailable or rate limited
- WHEN AI suggestion is requested
- THEN the system falls back to rule-based suggestion text

### Requirement: Corrected README Generation
The system MUST generate a complete corrected README on demand.

#### Scenario: Generate corrected README
- GIVEN a completed scan with drifts found
- WHEN user requests corrected README via GET /api/corrected-readme/{scan_id}
- THEN a full Markdown README is returned matching actual code routes

#### Scenario: Fallback README
- GIVEN the OpenAI API is unavailable
- WHEN user requests corrected README
- THEN a basic structured README is generated from route data without AI
