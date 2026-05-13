"""
AI Suggestion Generator — Uses Google Gemini to generate intelligent fix suggestions
and a full corrected README.
"""

import os
import json
import urllib.request
import urllib.error
from typing import List, Dict


GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent"


def enhance_suggestions(drifts: List[Dict]) -> List[Dict]:
    """Enhance each drift item with AI-generated fix suggestions."""
    if not GEMINI_API_KEY:
        return drifts

    for drift in drifts:
        try:
            prompt = _build_suggestion_prompt(drift)
            response = _call_gemini(prompt)
            if response:
                drift["suggested_fix"] = response
        except Exception:
            # Keep original suggested_fix if AI fails
            pass

    return drifts


def generate_corrected_readme(
    routes: List[Dict], docs: List[Dict], drifts: List[Dict], original_readme: str
) -> str:
    """Generate a full corrected README based on actual code routes."""
    if not GEMINI_API_KEY:
        return _fallback_readme(routes)

    prompt = f"""Kamu adalah technical writer yang ahli menulis API documentation.

Berikut adalah README dokumentasi API yang SUDAH OUTDATED:
---
{original_readme[:3000]}
---

Berikut adalah ACTUAL API routes yang ada di code saat ini:
{json.dumps(routes, indent=2, default=str)[:3000]}

Berikut adalah daftar drift/mismatch yang ditemukan:
{json.dumps([{"type": d["type"], "title": d["title"], "docs_says": d["docs_says"], "code_says": d["code_says"]} for d in drifts], indent=2)[:2000]}

TUGAS:
Tulis ulang README dokumentasi API yang BENAR berdasarkan actual code routes.
- Gunakan format Markdown yang rapi
- Setiap endpoint harus punya: Method, Path, Parameters (name + type), Response
- Pastikan SEMUA endpoint dari code terdokumentasi
- Hapus endpoint yang sudah tidak ada di code
- Tulis dalam Bahasa Inggris
- Jangan tambahkan endpoint yang tidak ada di code

Tulis HANYA README content, tanpa penjelasan tambahan."""

    try:
        response = _call_gemini(prompt)
        if response:
            return response
    except Exception:
        pass

    return _fallback_readme(routes)


def _build_suggestion_prompt(drift: Dict) -> str:
    """Build a prompt for generating fix suggestion for a single drift."""
    return f"""Kamu adalah technical writer. Berikan saran perbaikan dokumentasi API yang singkat dan actionable.

Tipe masalah: {drift['type']}
Judul: {drift['title']}
Dokumentasi bilang: {drift['docs_says']}
Code sebenarnya: {drift['code_says']}

Berikan saran perbaikan dalam 2-3 kalimat. Sertakan contoh teks dokumentasi yang benar.
Tulis dalam Bahasa Indonesia. Langsung ke intinya, tanpa basa-basi."""


def _call_gemini(prompt: str) -> str:
    """Call Google Gemini API."""
    url = f"{GEMINI_URL}?key={GEMINI_API_KEY}"

    payload = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.3,
            "maxOutputTokens": 1024,
        }
    }).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data["candidates"][0]["content"]["parts"][0]["text"].strip()
    except (urllib.error.URLError, KeyError, IndexError, json.JSONDecodeError):
        return ""


def _fallback_readme(routes: List[Dict]) -> str:
    """Generate a basic README without AI if API is unavailable."""
    lines = ["# API Documentation\n", "## Endpoints\n"]

    for route in routes:
        lines.append(f"### {route['method']} {route['path']}\n")
        if route.get("params"):
            lines.append("**Parameters:**")
            for p in route["params"]:
                lines.append(f"- `{p['name']}` ({p['type']})")
            lines.append("")
        lines.append("---\n")

    return "\n".join(lines)
