# Design: AI-Powered Suggestions

## Architecture

AI Suggestions is an optional enhancement layer in the scan pipeline. It runs after drift comparison and before response.

1. Each drift item is sent to OpenAI with a prompt template
2. OpenAI returns contextual fix suggestion in Bahasa Indonesia
3. The suggestion replaces the default rule-based text
4. If API fails, the original rule-based suggestion is kept

For corrected README:
1. User calls GET /api/corrected-readme/{scan_id}
2. Backend sends original README + actual routes + drifts to OpenAI
3. OpenAI rewrites the full README to match actual code
4. If API fails, a basic structured README is generated from route data

## API Integration
- Endpoint: https://api.openai.com/v1/responses
- Model: gpt-5.4-mini
- Temperature: 0.3 (low for consistent, factual output)
- Max tokens: 1024 per suggestion, higher for full README
- Uses stdlib urllib only (no external HTTP libraries needed)
