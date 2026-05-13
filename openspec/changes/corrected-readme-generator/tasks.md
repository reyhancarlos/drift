# Tasks: Corrected README Generator

## Backend Tasks
- [x] Implement `generate_corrected_readme()` in `scanner/ai_suggestions.py`
- [x] Build AI prompt with original README, routes, and drifts
- [x] Implement Gemini API call with low temperature (0.3)
- [x] Implement `_fallback_readme()` template-based generation
- [x] Create `GET /api/corrected-readme/{scan_id}` endpoint
- [x] Store original README content in scan cache
- [x] Handle scan_id not found (404)
- [x] Truncate prompt inputs to stay within token limits

## Frontend Tasks
- [x] Add "Generate Corrected README" button on report page
- [x] Implement `generateCorrectedReadme()` with loading state
- [x] Create README modal overlay (`showReadmeModal()`)
- [x] Add copy-to-clipboard with visual feedback
- [x] Add close modal on backdrop click and X button
- [x] Style modal with monospace font and proper overflow scrolling
