# Tasks

## 1. Setup
- [x] 1.1 Initialize React + Vite + Tailwind
- [x] 1.2 Setup routing (Upload page and Report page)

## 2. Upload Page
- [x] 2.1 ZIP file upload with drag-and-drop
- [x] 2.2 Loading state during scan
- [x] 2.3 Error handling for invalid files

## 3. Report Dashboard
- [ ] 3.1 Drift Score display (0-100 with color coding)
- [x] 3.2 Summary cards (total, critical, warning, info)
- [x] 3.3 Drift list with severity badges
- [x] 3.4 Detail view with side-by-side comparison
- [x] 3.5 AI suggested fix display
- [ ] 3.6 Generate Corrected README button

## 4. Integration
- [ ] 4.1 Connect upload to POST /api/scan
- [ ] 4.2 Connect README button to GET /api/corrected-readme/{scan_id}
- [ ] 4.3 Handle loading and error states from real API
