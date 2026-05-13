# Design: Frontend Dashboard

## Architecture

Single-page React application with three main views:

1. **Upload Page** - Landing page with ZIP upload area
2. **Report Dashboard** - Summary cards, drift score, drift list
3. **Detail View** - Side-by-side comparison with AI suggestions

## Tech Stack
- React 18 with functional components and hooks
- Vite for build tooling
- Tailwind CSS for styling
- Fetch API for backend communication

## API Integration
- POST /api/scan (multipart/form-data with ZIP file)
- GET /api/corrected-readme/{scan_id}
- Backend URL configured via environment variable

## UI Components
- UploadZone: drag-and-drop file input
- SummaryCards: total, critical, warning, info counts
- DriftScore: circular or bar display of 0-100 score
- DriftList: filterable list of drift items with severity badges
- DriftDetail: side-by-side docs vs code comparison
- SuggestionPanel: AI-generated fix text with copy button
- ReadmeViewer: rendered markdown of corrected README
