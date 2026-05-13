from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import zipfile
import tempfile
import shutil
import os
import uuid
import re
from datetime import datetime

from scanner.route_extractor import extract_routes
from scanner.doc_parser import parse_docs
from scanner.openapi_parser import parse_openapi
from scanner.drift_comparator import compare_drifts, compare_drifts_3way
from scanner.score_calculator import calculate_drift_score
from scanner.ai_suggestions import enhance_suggestions, generate_corrected_readme
from scanner.framework_detector import detect_framework, get_extractor

app = FastAPI(title="Drift API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Store scans for corrected README generation
_scans = {}


class GitHubScanRequest(BaseModel):
    url: str
    branch: str = "main"


# ─── Shared scan logic ────────────────────────────────────────────────

def _run_scan(extract_dir: str, project_name: str) -> dict:
    """Core scan logic shared by ZIP upload and GitHub URL endpoints."""

    # Step 0: Auto-detect framework
    framework, detection_detail = detect_framework(extract_dir)
    extractor = get_extractor(framework)

    # Step 1: Extract routes from code (AST/regex)
    routes = extractor(extract_dir)

    # Step 2: Parse docs (README)
    docs = parse_docs(extract_dir)

    # Step 3: Parse OpenAPI spec (if available)
    openapi_endpoints = parse_openapi(extract_dir)

    # Step 4: Compare — use 3-way if OpenAPI available, else 2-way
    if openapi_endpoints:
        drifts = compare_drifts_3way(routes, docs, openapi_endpoints)
    else:
        drifts = compare_drifts(routes, docs)

    # Step 5: AI enhance suggestions
    drifts = enhance_suggestions(drifts)

    # Step 6: Score
    score = calculate_drift_score(routes, docs, drifts)

    # Read original README
    original_readme = ""
    for readme_name in ["README.md", "readme.md", "README.MD"]:
        readme_path = os.path.join(extract_dir, readme_name)
        if os.path.exists(readme_path):
            with open(readme_path, "r", encoding="utf-8", errors="ignore") as f:
                original_readme = f.read()
            break

    # Build response
    scan_id = str(uuid.uuid4())[:8]

    # Store for corrected README
    _scans[scan_id] = {
        "routes": routes,
        "docs": docs,
        "openapi_endpoints": openapi_endpoints,
        "drifts": drifts,
        "original_readme": original_readme,
    }

    summary = {
        "total_drifts": len(drifts),
        "critical": len([d for d in drifts if d["severity"] == "critical"]),
        "warning": len([d for d in drifts if d["severity"] == "warning"]),
        "info": len([d for d in drifts if d["severity"] == "info"]),
        "total_endpoints_in_code": len(routes),
        "total_endpoints_in_docs": len(docs),
        "total_endpoints_in_openapi": len(openapi_endpoints),
        "drift_score": score,
        "has_openapi": len(openapi_endpoints) > 0,
        "framework": framework,
        "framework_detail": detection_detail,
    }

    return {
        "scan_id": scan_id,
        "project_name": project_name,
        "scanned_at": datetime.now().isoformat(),
        "summary": summary,
        "drifts": drifts,
        "sources": {
            "code_routes": len(routes),
            "doc_endpoints": len(docs),
            "openapi_endpoints": len(openapi_endpoints),
        },
    }


# ─── Endpoints ────────────────────────────────────────────────────────

@app.get("/")
def root():
    return {"message": "Drift Backend Running", "version": "2.0.0"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/scan")
async def scan_repo(file: UploadFile = File(...)):
    """Upload ZIP repo, scan for documentation drift."""
    if not file.filename.endswith(".zip"):
        raise HTTPException(status_code=400, detail="File harus berformat .zip")

    tmp_dir = None
    try:
        tmp_dir = tempfile.mkdtemp()
        zip_path = os.path.join(tmp_dir, "repo.zip")

        with open(zip_path, "wb") as f:
            content = await file.read()
            f.write(content)

        extract_dir = os.path.join(tmp_dir, "repo")
        with zipfile.ZipFile(zip_path, "r") as z:
            z.extractall(extract_dir)

        # Handle nested folder
        items = os.listdir(extract_dir)
        if len(items) == 1 and os.path.isdir(os.path.join(extract_dir, items[0])):
            extract_dir = os.path.join(extract_dir, items[0])

        project_name = file.filename.replace(".zip", "")
        return _run_scan(extract_dir, project_name)

    except zipfile.BadZipFile:
        raise HTTPException(status_code=400, detail="File ZIP corrupt atau tidak valid")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Scan error: {str(e)}")
    finally:
        if tmp_dir and os.path.exists(tmp_dir):
            shutil.rmtree(tmp_dir)


@app.post("/api/scan-github")
async def scan_github(request: GitHubScanRequest):
    """Clone a GitHub repo by URL and scan for documentation drift."""
    url = request.url.strip()
    branch = request.branch.strip() or "main"

    # Validate GitHub URL
    if not re.match(r'^https?://(www\.)?github\.com/[\w\-\.]+/[\w\-\.]+', url):
        raise HTTPException(status_code=400, detail="URL harus berupa GitHub repository URL yang valid")

    # Clean URL (remove trailing .git, slashes, tree/branch paths)
    url = re.sub(r'\.git$', '', url)
    url = re.sub(r'/tree/.*$', '', url)
    url = url.rstrip('/')

    # Extract project name from URL
    project_name = url.split("/")[-1]

    tmp_dir = None
    try:
        import git

        tmp_dir = tempfile.mkdtemp()
        clone_dir = os.path.join(tmp_dir, "repo")

        # Clone with depth=1 for speed
        try:
            git.Repo.clone_from(
                url + ".git",
                clone_dir,
                branch=branch,
                depth=1,
                single_branch=True,
            )
        except git.exc.GitCommandError:
            # Try without specifying branch (use default)
            try:
                git.Repo.clone_from(url + ".git", clone_dir, depth=1)
            except git.exc.GitCommandError as e:
                raise HTTPException(
                    status_code=400,
                    detail=f"Gagal clone repository. Pastikan URL valid dan repo public. Error: {str(e)[:200]}"
                )

        return _run_scan(clone_dir, project_name)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Scan error: {str(e)}")
    finally:
        if tmp_dir and os.path.exists(tmp_dir):
            shutil.rmtree(tmp_dir)


@app.get("/api/corrected-readme/{scan_id}")
def get_corrected_readme(scan_id: str):
    """Generate a corrected README based on actual code routes."""
    if scan_id not in _scans:
        raise HTTPException(status_code=404, detail="Scan ID tidak ditemukan. Lakukan scan ulang.")

    data = _scans[scan_id]
    corrected = generate_corrected_readme(
        routes=data["routes"],
        docs=data["docs"],
        drifts=data["drifts"],
        original_readme=data["original_readme"],
    )

    return {
        "scan_id": scan_id,
        "corrected_readme": corrected,
    }


@app.get("/api/scan/{scan_id}")
def get_scan_details(scan_id: str):
    """Get stored scan details by ID."""
    if scan_id not in _scans:
        raise HTTPException(status_code=404, detail="Scan ID tidak ditemukan.")

    data = _scans[scan_id]
    return {
        "scan_id": scan_id,
        "routes": data["routes"],
        "docs": data["docs"],
        "openapi_endpoints": data["openapi_endpoints"],
        "drifts": data["drifts"],
    }
