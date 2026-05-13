// ============================================
// DRIFT — Frontend Application Logic v2
// ============================================

// -------------------------------------------
// CONFIGURATION
// -------------------------------------------
const API_BASE_URL = window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1'
    ? 'http://localhost:8000'
    : window.location.origin;

const USE_MOCK = false;

// -------------------------------------------
// MOCK DATA (fallback kalau backend mati)
// -------------------------------------------
const MOCK_REPORT = {
    scan_id: "scan_demo_001",
    project_name: "sample-fastapi-project",
    scanned_at: new Date().toISOString(),
    summary: {
        total_drifts: 8, critical: 3, warning: 3, info: 2,
        total_endpoints_in_code: 12, total_endpoints_in_docs: 9,
        total_endpoints_in_openapi: 12, drift_score: 62, has_openapi: true,
        framework: "fastapi", framework_detail: "demo mode"
    },
    sources: { code_routes: 12, doc_endpoints: 9, openapi_endpoints: 12 },
    drifts: [
        {
            id: "d1", severity: "critical", type: "path_mismatch",
            title: "Endpoint path mismatch",
            description: "Documentation uses singular '/api/user' but code defines plural '/api/users'",
            docs_says: "POST /api/user", code_says: "POST /api/users", openapi_says: "POST /api/users",
            file: "main.py", line: 42, suggested_fix: "Update path from /api/user to /api/users"
        }
    ]
};


// -------------------------------------------
// TAB SWITCHING
// -------------------------------------------
let activeTab = 'zip';

function switchTab(tab) {
    activeTab = tab;
    const zipSection = document.getElementById('zip-section');
    const githubSection = document.getElementById('github-section');
    const tabZip = document.getElementById('tab-zip');
    const tabGithub = document.getElementById('tab-github');

    if (tab === 'zip') {
        zipSection.classList.remove('hidden');
        githubSection.classList.add('hidden');
        tabZip.classList.add('active');
        tabGithub.classList.remove('active');
    } else {
        zipSection.classList.add('hidden');
        githubSection.classList.remove('hidden');
        tabZip.classList.remove('active');
        tabGithub.classList.add('active');
        // Focus the URL input
        setTimeout(() => document.getElementById('github-url')?.focus(), 100);
    }
}


// -------------------------------------------
// UPLOAD HANDLERS
// -------------------------------------------
let selectedFile = null;

function handleDragOver(event) {
    event.preventDefault();
    document.getElementById('upload-zone').classList.add('drag-active');
}

function handleDragLeave(event) {
    event.preventDefault();
    document.getElementById('upload-zone').classList.remove('drag-active');
}

function handleDrop(event) {
    event.preventDefault();
    document.getElementById('upload-zone').classList.remove('drag-active');
    const files = event.dataTransfer.files;
    if (files.length > 0 && files[0].name.endsWith('.zip')) {
        selectFile(files[0]);
    } else {
        alert('Please upload a .zip file');
    }
}

function handleFileSelect(event) {
    const file = event.target.files[0];
    if (file) selectFile(file);
}

function selectFile(file) {
    selectedFile = file;
    document.getElementById('file-selected').classList.remove('hidden');
    document.getElementById('scan-btn-container').classList.remove('hidden');
    document.getElementById('file-name').textContent = file.name;
    document.getElementById('file-size').textContent = formatFileSize(file.size);
}

function clearFile() {
    selectedFile = null;
    document.getElementById('file-input').value = '';
    document.getElementById('file-selected').classList.add('hidden');
    document.getElementById('scan-btn-container').classList.add('hidden');
}

function formatFileSize(bytes) {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
}


// -------------------------------------------
// SCANNING (shared logic)
// -------------------------------------------
const SCAN_STEPS = [
    { id: 'step-1', text: 'Detecting framework & extracting routes...' },
    { id: 'step-2', text: 'Parsing documentation...' },
    { id: 'step-3', text: 'Reading OpenAPI spec...' },
    { id: 'step-4', text: 'Comparing code vs docs vs spec...' },
    { id: 'step-5', text: 'Generating AI suggestions...' },
];

function showScanningState() {
    const uploadSection = document.getElementById('upload-section');
    const scanningState = document.getElementById('scanning-state');
    if (uploadSection) uploadSection.classList.add('hidden');
    if (scanningState) scanningState.classList.remove('hidden');
}

function hideScanningState() {
    const uploadSection = document.getElementById('upload-section');
    const scanningState = document.getElementById('scanning-state');
    if (uploadSection) uploadSection.classList.remove('hidden');
    if (scanningState) scanningState.classList.add('hidden');
    resetSteps(SCAN_STEPS);
}

async function runScanWithUI(fetchFn) {
    showScanningState();

    let currentStep = 0;
    const stepInterval = setInterval(() => {
        if (currentStep < SCAN_STEPS.length) {
            animateStep(SCAN_STEPS, currentStep);
            currentStep++;
        }
    }, 2000);

    try {
        const response = await fetchFn();
        clearInterval(stepInterval);

        if (!response.ok) {
            const errData = await response.json().catch(() => null);
            throw new Error(errData?.detail || `Server error ${response.status}`);
        }

        const reportResult = await response.json();

        // Complete all steps visually
        for (let i = 0; i < SCAN_STEPS.length; i++) markStepDone(SCAN_STEPS[i]);
        await sleep(800);

        localStorage.setItem('drift-report', JSON.stringify(reportResult));
        window.location.href = 'report.html';

    } catch (error) {
        clearInterval(stepInterval);
        console.error('Scan error:', error);
        hideScanningState();
        throw error;
    }
}


// -------------------------------------------
// ZIP SCAN
// -------------------------------------------
async function startScan() {
    if (!selectedFile) return;

    try {
        await runScanWithUI(() => {
            const formData = new FormData();
            formData.append('file', selectedFile);
            return fetch(`${API_BASE_URL}/api/scan`, {
                method: 'POST',
                body: formData
            });
        });
    } catch (error) {
        alert('Scan failed: ' + error.message);
    }
}


// -------------------------------------------
// GITHUB URL SCAN
// -------------------------------------------
async function startGithubScan() {
    const urlInput = document.getElementById('github-url');
    const branchInput = document.getElementById('github-branch');
    const errorEl = document.getElementById('github-error');
    const btn = document.getElementById('github-scan-btn');

    const url = urlInput.value.trim();
    const branch = branchInput.value.trim() || 'main';

    // Validate
    errorEl.classList.add('hidden');
    if (!url) {
        errorEl.textContent = 'Please enter a GitHub repository URL';
        errorEl.classList.remove('hidden');
        urlInput.focus();
        return;
    }
    if (!/^https?:\/\/(www\.)?github\.com\/[\w\-\.]+\/[\w\-\.]+/.test(url)) {
        errorEl.textContent = 'Invalid GitHub URL. Format: https://github.com/username/repo';
        errorEl.classList.remove('hidden');
        urlInput.focus();
        return;
    }

    try {
        await runScanWithUI(() => {
            return fetch(`${API_BASE_URL}/api/scan-github`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ url, branch })
            });
        });
    } catch (error) {
        errorEl.textContent = error.message;
        errorEl.classList.remove('hidden');
    }
}

// Allow Enter key to trigger scan
document.addEventListener('DOMContentLoaded', () => {
    const urlInput = document.getElementById('github-url');
    if (urlInput) {
        urlInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') startGithubScan();
        });
    }
});


// -------------------------------------------
// STEP ANIMATIONS
// -------------------------------------------
function animateStep(steps, index) {
    const stepEl = document.getElementById('scan-step');
    if (stepEl) stepEl.textContent = steps[index].text;
    if (index > 0) markStepDone(steps[index - 1]);
    const el = document.getElementById(steps[index].id);
    if (el) {
        el.className = 'flex items-center gap-3 step-active';
        const icon = el.querySelector('.w-6');
        if (icon) icon.innerHTML = '<div class="w-2 h-2 rounded-full bg-current animate-pulse"></div>';
    }
}

function markStepDone(step) {
    const el = document.getElementById(step.id);
    if (el) {
        el.className = 'flex items-center gap-3 step-done';
        const icon = el.querySelector('.w-6');
        if (icon) icon.innerHTML = '<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"/></svg>';
    }
}

function resetSteps(steps) {
    steps.forEach(step => {
        const el = document.getElementById(step.id);
        if (el) {
            el.className = 'flex items-center gap-3 step-waiting';
            const icon = el.querySelector('.w-6');
            if (icon) icon.innerHTML = '';
        }
    });
}

function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}


// -------------------------------------------
// REPORT RENDERING
// -------------------------------------------
let currentFilter = 'all';
let reportData = null;

function renderReport() {
    const stored = localStorage.getItem('drift-report');
    reportData = stored ? JSON.parse(stored) : MOCK_REPORT;

    const { summary, drifts, project_name, scanned_at, scan_id, sources } = reportData;

    // Title
    const titleEl = document.getElementById('report-title');
    if (titleEl) titleEl.textContent = project_name || 'Drift Report';

    // Scan time
    const timeEl = document.getElementById('scan-time');
    if (timeEl && scanned_at) {
        timeEl.textContent = `Scanned ${new Date(scanned_at).toLocaleString()}`;
    }

    // --- DRIFT SCORE ---
    const scoreEl = document.getElementById('drift-score-section');
    if (scoreEl) {
        const score = summary.drift_score ?? 0;
        const scoreColor = getScoreColor(score);
        const scoreLabel = getScoreLabel(score);
        const circumference = 2 * Math.PI * 52;
        const offset = circumference * (1 - score / 100);

        const openapiBadge = summary.has_openapi
            ? `<span class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-violet-500/10 text-violet-400 border border-violet-500/20">
                 <svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"/></svg>
                 3-Way Comparison Active
               </span>`
            : `<span class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-drift-bg text-drift-muted border border-drift-border">
                 2-Way Comparison (no OpenAPI spec found)
               </span>`;

        const fwName = (summary.framework || 'unknown').charAt(0).toUpperCase() + (summary.framework || 'unknown').slice(1);
        const fwColors = { fastapi: 'emerald', flask: 'sky', express: 'yellow', unknown: 'gray' };
        const fwColor = fwColors[summary.framework] || 'gray';
        const frameworkBadge = `<span class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-${fwColor}-500/10 text-${fwColor}-400 border border-${fwColor}-500/20">
                 <svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 20l4-16m4 4l4 4-4 4M6 16l-4-4 4-4"/></svg>
                 ${fwName}
               </span>`;

        scoreEl.innerHTML = `
            <div class="flex flex-col sm:flex-row items-center gap-6 p-6 rounded-2xl bg-drift-surface border border-drift-border fade-in">
                <div class="relative w-32 h-32 flex-shrink-0">
                    <svg class="w-32 h-32 transform -rotate-90" viewBox="0 0 120 120">
                        <circle cx="60" cy="60" r="52" stroke="#1e1e2e" stroke-width="8" fill="none"/>
                        <circle cx="60" cy="60" r="52" stroke="${scoreColor}" stroke-width="8" fill="none"
                                stroke-dasharray="${circumference}"
                                stroke-dashoffset="${offset}"
                                stroke-linecap="round"
                                style="transition: stroke-dashoffset 1s ease-out"/>
                    </svg>
                    <div class="absolute inset-0 flex flex-col items-center justify-center">
                        <span class="text-3xl font-bold font-display" style="color: ${scoreColor}">${score}</span>
                        <span class="text-xs text-drift-muted font-mono">/100</span>
                    </div>
                </div>
                <div class="text-center sm:text-left flex-1">
                    <h2 class="text-xl font-bold font-display mb-1">Documentation Health Score</h2>
                    <p class="text-lg font-semibold mb-3" style="color: ${scoreColor}">${scoreLabel}</p>
                    <div class="mb-3 flex flex-wrap gap-2">${frameworkBadge} ${openapiBadge}</div>
                    <p class="text-sm text-drift-muted">
                        Found <strong class="text-white">${summary.total_endpoints_in_code || 0}</strong> endpoints in code,
                        <strong class="text-white">${summary.total_endpoints_in_docs || 0}</strong> documented${summary.has_openapi ? `,
                        <strong class="text-white">${summary.total_endpoints_in_openapi || 0}</strong> in OpenAPI spec` : ''}.
                    </p>
                </div>
            </div>
        `;
    }

    // Health badge
    const healthEl = document.getElementById('health-badge');
    if (healthEl) {
        if (summary.total_drifts === 0) {
            healthEl.className = 'inline-flex items-center gap-2 px-4 py-2 rounded-full text-sm font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20';
            healthEl.innerHTML = '<span class="w-2 h-2 rounded-full bg-emerald-400"></span> All Synced';
        } else if (summary.critical > 0) {
            healthEl.className = 'inline-flex items-center gap-2 px-4 py-2 rounded-full text-sm font-semibold bg-red-500/10 text-red-400 border border-red-500/20';
            healthEl.innerHTML = '<span class="w-2 h-2 rounded-full bg-red-400 animate-pulse"></span> Drift Detected';
        } else {
            healthEl.className = 'inline-flex items-center gap-2 px-4 py-2 rounded-full text-sm font-semibold bg-amber-500/10 text-amber-400 border border-amber-500/20';
            healthEl.innerHTML = '<span class="w-2 h-2 rounded-full bg-amber-400"></span> Minor Drift';
        }
    }

    // Summary cards
    const cardsEl = document.getElementById('summary-cards');
    if (cardsEl) {
        cardsEl.innerHTML = `
            <div class="p-4 rounded-xl bg-drift-surface border border-drift-border fade-in-delay-1">
                <p class="text-sm text-drift-muted mb-1">Total Drifts</p>
                <p class="text-3xl font-bold font-display">${summary.total_drifts}</p>
            </div>
            <div class="p-4 rounded-xl bg-drift-surface border border-red-500/20 fade-in-delay-1">
                <p class="text-sm text-red-400 mb-1">🔴 Critical</p>
                <p class="text-3xl font-bold font-display text-red-400">${summary.critical}</p>
            </div>
            <div class="p-4 rounded-xl bg-drift-surface border border-amber-500/20 fade-in-delay-2">
                <p class="text-sm text-amber-400 mb-1">🟡 Warning</p>
                <p class="text-3xl font-bold font-display text-amber-400">${summary.warning}</p>
            </div>
            <div class="p-4 rounded-xl bg-drift-surface border border-blue-500/20 fade-in-delay-3">
                <p class="text-sm text-blue-400 mb-1">🔵 Info</p>
                <p class="text-3xl font-bold font-display text-blue-400">${summary.info}</p>
            </div>
        `;
    }

    // Endpoint stats (now with OpenAPI)
    const endpointStatsEl = document.getElementById('endpoint-stats');
    if (endpointStatsEl) {
        const hasOpenAPI = summary.has_openapi;
        endpointStatsEl.innerHTML = `
            <div class="p-4 rounded-xl bg-drift-surface border border-drift-border fade-in-delay-2 ${hasOpenAPI ? '' : 'col-span-1'}">
                <p class="text-sm text-drift-muted mb-1">Endpoints in Code</p>
                <p class="text-2xl font-bold font-display text-cyan-400">${summary.total_endpoints_in_code || 0}</p>
                <p class="text-xs text-drift-muted mt-1 font-mono">Python AST</p>
            </div>
            ${hasOpenAPI ? `
            <div class="p-4 rounded-xl bg-drift-surface border border-violet-500/20 fade-in-delay-2">
                <p class="text-sm text-drift-muted mb-1">Endpoints in OpenAPI</p>
                <p class="text-2xl font-bold font-display text-violet-400">${summary.total_endpoints_in_openapi || 0}</p>
                <p class="text-xs text-drift-muted mt-1 font-mono">Auto-generated spec</p>
            </div>
            ` : ''}
            <div class="p-4 rounded-xl bg-drift-surface border border-drift-border fade-in-delay-3 ${hasOpenAPI ? 'col-span-2 sm:col-span-2' : ''}">
                <p class="text-sm text-drift-muted mb-1">Endpoints in Docs</p>
                <p class="text-2xl font-bold font-display text-amber-400">${summary.total_endpoints_in_docs || 0}</p>
                <p class="text-xs text-drift-muted mt-1 font-mono">README / docs</p>
            </div>
        `;
        // Adjust grid for 3 columns if OpenAPI
        if (hasOpenAPI) {
            endpointStatsEl.className = 'grid grid-cols-2 sm:grid-cols-3 gap-4 mb-8';
        } else {
            endpointStatsEl.className = 'grid grid-cols-2 gap-4 mb-8';
        }
    }

    // Show corrected README button
    const readmeBtnEl = document.getElementById('readme-btn-container');
    if (readmeBtnEl && scan_id) readmeBtnEl.classList.remove('hidden');

    // Clean state
    if (summary.total_drifts === 0) {
        const cleanEl = document.getElementById('clean-state');
        if (cleanEl) cleanEl.classList.remove('hidden');
        return;
    }

    renderDriftItems(drifts);
}

function getScoreColor(score) {
    if (score >= 80) return '#10b981';
    if (score >= 60) return '#f59e0b';
    if (score >= 40) return '#f97316';
    return '#ef4444';
}

function getScoreLabel(score) {
    if (score >= 90) return 'Excellent — Docs are well maintained!';
    if (score >= 80) return 'Good — Minor issues found';
    if (score >= 60) return 'Needs Attention — Several drifts detected';
    if (score >= 40) return 'Poor — Significant documentation gaps';
    if (score >= 20) return 'Critical — Docs are severely outdated';
    return 'Broken — Documentation needs a full rewrite';
}


// -------------------------------------------
// CORRECTED README
// -------------------------------------------
async function generateCorrectedReadme() {
    const btn = document.getElementById('readme-btn');
    if (!btn || !reportData?.scan_id) return;

    btn.disabled = true;
    btn.innerHTML = `<span class="flex items-center gap-2"><svg class="w-5 h-5 animate-spin" fill="none" viewBox="0 0 24 24"><circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"/><path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"/></svg>Generating...</span>`;

    try {
        const response = await fetch(`${API_BASE_URL}/api/corrected-readme/${reportData.scan_id}`);
        if (!response.ok) throw new Error(`Server error ${response.status}`);
        const data = await response.json();
        showReadmeModal(data.corrected_readme);
    } catch (error) {
        console.error('README generation error:', error);
        alert('Failed to generate corrected README: ' + error.message);
    } finally {
        btn.disabled = false;
        btn.innerHTML = `<span class="flex items-center gap-2"><svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/></svg>Generate Corrected README</span>`;
    }
}

function showReadmeModal(content) {
    const existing = document.getElementById('readme-modal');
    if (existing) existing.remove();

    const modal = document.createElement('div');
    modal.id = 'readme-modal';
    modal.className = 'fixed inset-0 z-[100] flex items-center justify-center p-4';
    modal.innerHTML = `
        <div class="absolute inset-0 bg-black/70 backdrop-blur-sm" onclick="closeReadmeModal()"></div>
        <div class="relative w-full max-w-3xl max-h-[85vh] bg-drift-surface border border-drift-border rounded-2xl overflow-hidden flex flex-col fade-in">
            <div class="flex items-center justify-between p-5 border-b border-drift-border flex-shrink-0">
                <div class="flex items-center gap-3">
                    <div class="w-8 h-8 rounded-lg bg-emerald-500/10 flex items-center justify-center">
                        <svg class="w-4 h-4 text-emerald-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"/>
                        </svg>
                    </div>
                    <div>
                        <h3 class="font-semibold font-display">Corrected README.md</h3>
                        <p class="text-xs text-drift-muted">AI-generated fix based on detected drifts</p>
                    </div>
                </div>
                <div class="flex items-center gap-2">
                    <button onclick="copyReadme()" id="copy-readme-btn"
                            class="flex items-center gap-1.5 px-4 py-2 rounded-lg text-sm font-medium bg-cyan-500/10 text-cyan-400 border border-cyan-500/20 hover:bg-cyan-500/20 transition-all">
                        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"/>
                        </svg>
                        Copy
                    </button>
                    <button onclick="closeReadmeModal()" class="p-2 text-drift-muted hover:text-white transition-colors">
                        <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/>
                        </svg>
                    </button>
                </div>
            </div>
            <div class="overflow-y-auto flex-1 p-5">
                <pre id="readme-content" class="font-mono text-sm text-drift-text whitespace-pre-wrap leading-relaxed">${escapeHtml(content)}</pre>
            </div>
        </div>
    `;
    document.body.appendChild(modal);
    document.body.style.overflow = 'hidden';
}

function closeReadmeModal() {
    const modal = document.getElementById('readme-modal');
    if (modal) { modal.remove(); document.body.style.overflow = ''; }
}

function copyReadme() {
    const contentEl = document.getElementById('readme-content');
    const btnEl = document.getElementById('copy-readme-btn');
    if (!contentEl || !btnEl) return;

    navigator.clipboard.writeText(contentEl.textContent).then(() => {
        btnEl.innerHTML = '<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"/></svg> Copied!';
        btnEl.classList.remove('text-cyan-400', 'border-cyan-500/20', 'bg-cyan-500/10');
        btnEl.classList.add('text-emerald-400', 'border-emerald-500/20', 'bg-emerald-500/10');
        setTimeout(() => {
            btnEl.innerHTML = '<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"/></svg> Copy';
            btnEl.classList.add('text-cyan-400', 'border-cyan-500/20', 'bg-cyan-500/10');
            btnEl.classList.remove('text-emerald-400', 'border-emerald-500/20', 'bg-emerald-500/10');
        }, 2000);
    });
}


// -------------------------------------------
// DRIFT LIST — with Diff Visualization
// -------------------------------------------
function renderDriftItems(drifts) {
    const listEl = document.getElementById('drift-list');
    if (!listEl) return;

    const filtered = currentFilter === 'all' ? drifts : drifts.filter(d => d.severity === currentFilter);

    if (filtered.length === 0) {
        listEl.innerHTML = '';
        const emptyEl = document.getElementById('empty-state');
        if (emptyEl) emptyEl.classList.remove('hidden');
        return;
    }

    const emptyEl = document.getElementById('empty-state');
    if (emptyEl) emptyEl.classList.add('hidden');

    listEl.innerHTML = filtered.map((drift, index) => {
        const hasOpenAPI = drift.openapi_says && drift.openapi_says !== '';
        const colCount = hasOpenAPI ? 3 : 2;

        return `
        <div class="drift-item bg-drift-surface border border-drift-border rounded-xl overflow-hidden slide-in" style="animation-delay: ${index * 0.05}s">
            <div class="p-5 cursor-pointer" onclick="toggleDrift('${drift.id}')">
                <div class="flex items-start justify-between gap-4">
                    <div class="flex items-start gap-3 flex-1 min-w-0">
                        ${getSeverityBadge(drift.severity)}
                        <div class="flex-1 min-w-0">
                            <h3 class="font-semibold text-base">${escapeHtml(drift.title)}</h3>
                            <p class="text-sm text-drift-muted mt-0.5">${escapeHtml(drift.description)}</p>
                            ${drift.file && drift.file !== '—' ? `<p class="text-xs font-mono text-drift-muted mt-2"><span class="text-cyan-400/60">${escapeHtml(drift.file)}</span>${drift.line ? ` : line ${drift.line}` : ''}</p>` : ''}
                        </div>
                    </div>
                    <div class="flex items-center gap-2">
                        <span class="px-2 py-1 text-xs font-mono rounded bg-drift-bg text-drift-muted">${escapeHtml(drift.type)}</span>
                        <svg id="chevron-${drift.id}" class="w-5 h-5 text-drift-muted transition-transform duration-200" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7"/>
                        </svg>
                    </div>
                </div>
            </div>
            <div id="detail-${drift.id}" class="hidden border-t border-drift-border">
                <!-- Diff View -->
                <div class="grid grid-cols-1 ${colCount === 3 ? 'md:grid-cols-3' : 'md:grid-cols-2'} divide-y md:divide-y-0 md:divide-x divide-drift-border">
                    <div class="p-5">
                        <div class="flex items-center gap-2 mb-3">
                            <span class="w-2 h-2 rounded-full bg-red-400"></span>
                            <span class="text-sm font-semibold text-red-400">📄 Docs says</span>
                        </div>
                        <pre class="diff-block rounded-lg p-4 text-sm font-mono whitespace-pre-wrap overflow-x-auto bg-red-500/[0.04] border border-red-500/10 text-red-300/80">${escapeHtml(drift.docs_says)}</pre>
                    </div>
                    ${hasOpenAPI ? `
                    <div class="p-5">
                        <div class="flex items-center gap-2 mb-3">
                            <span class="w-2 h-2 rounded-full bg-violet-400"></span>
                            <span class="text-sm font-semibold text-violet-400">📋 OpenAPI says</span>
                        </div>
                        <pre class="diff-block rounded-lg p-4 text-sm font-mono whitespace-pre-wrap overflow-x-auto bg-violet-500/[0.04] border border-violet-500/10 text-violet-300/80">${escapeHtml(drift.openapi_says)}</pre>
                    </div>
                    ` : ''}
                    <div class="p-5">
                        <div class="flex items-center gap-2 mb-3">
                            <span class="w-2 h-2 rounded-full bg-emerald-400"></span>
                            <span class="text-sm font-semibold text-emerald-400">💻 Code actually</span>
                        </div>
                        <pre class="diff-block rounded-lg p-4 text-sm font-mono whitespace-pre-wrap overflow-x-auto bg-emerald-500/[0.04] border border-emerald-500/10 text-emerald-300/80">${escapeHtml(drift.code_says)}</pre>
                    </div>
                </div>
                <!-- AI Fix -->
                <div class="p-5 border-t border-drift-border bg-cyan-500/[0.02]">
                    <div class="flex items-center justify-between mb-3">
                        <div class="flex items-center gap-2">
                            <svg class="w-4 h-4 text-cyan-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"/>
                            </svg>
                            <span class="text-sm font-semibold text-cyan-400">AI Suggested Fix</span>
                        </div>
                        <button onclick="copyFix('${drift.id}')" id="copy-btn-${drift.id}" class="copy-btn flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-mono text-drift-muted border border-drift-border">
                            <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"/>
                            </svg>
                            <span>Copy</span>
                        </button>
                    </div>
                    <pre id="fix-${drift.id}" class="code-block rounded-lg p-4 text-sm font-mono text-cyan-300/80 whitespace-pre-wrap overflow-x-auto" style="background: #0d1117; border: 1px solid #1e1e2e;">${escapeHtml(drift.suggested_fix)}</pre>
                </div>
            </div>
        </div>
        `;
    }).join('');
}

function getSeverityBadge(severity) {
    const config = {
        critical: { color: 'red', label: 'CRITICAL', pulse: 'badge-critical' },
        warning: { color: 'amber', label: 'WARNING', pulse: '' },
        info: { color: 'blue', label: 'INFO', pulse: '' },
    };
    const c = config[severity] || config.info;
    return `<span class="flex-shrink-0 px-2.5 py-1 text-xs font-bold font-mono rounded-md bg-${c.color}-500/15 text-${c.color}-400 border border-${c.color}-500/20 ${c.pulse}">${c.label}</span>`;
}

function toggleDrift(id) {
    const detail = document.getElementById(`detail-${id}`);
    const chevron = document.getElementById(`chevron-${id}`);
    if (detail.classList.contains('hidden')) {
        detail.classList.remove('hidden');
        chevron.style.transform = 'rotate(180deg)';
    } else {
        detail.classList.add('hidden');
        chevron.style.transform = 'rotate(0deg)';
    }
}

function filterDrifts(severity) {
    currentFilter = severity;
    document.querySelectorAll('.filter-btn').forEach(btn => btn.classList.remove('active'));
    event.target.classList.add('active');
    if (reportData) renderDriftItems(reportData.drifts);
}

function copyFix(id) {
    const fixEl = document.getElementById(`fix-${id}`);
    const btnEl = document.getElementById(`copy-btn-${id}`);
    if (!fixEl) return;
    navigator.clipboard.writeText(fixEl.textContent).then(() => {
        btnEl.classList.add('copied');
        btnEl.querySelector('span').textContent = 'Copied!';
        setTimeout(() => {
            btnEl.classList.remove('copied');
            btnEl.querySelector('span').textContent = 'Copy';
        }, 2000);
    });
}

function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}
