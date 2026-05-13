# Proposal: AI-Powered Suggestions

## Intent
Enhance drift detection with AI-generated fix suggestions and full corrected README generation using OpenAI API.

## Scope
- Replace rule-based suggested_fix with AI-generated contextual suggestions
- Add endpoint to generate a complete corrected README based on actual code
- Fallback to rule-based suggestions if API unavailable

## Approach
Use OpenAI Responses API (gpt-5.4-mini) for each drift item to generate actionable fix suggestions in Bahasa Indonesia. For corrected README, send full context (original README + actual routes + drifts) and ask AI to rewrite.
