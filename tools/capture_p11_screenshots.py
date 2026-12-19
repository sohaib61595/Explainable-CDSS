"""Capture real screenshots of the P11 9-page offline Streamlit app (`reports/figures/app_*.png`).

Purpose:
    Starts a temporary local headless Streamlit server on port 8509, drives Chrome via
    Playwright to visit key workspace pages, saves PNG screenshots, and stops the server cleanly.
Why:
    Satisfies §6 P11 Acceptance / GATE G7 documentation screenshot evidence.
"""

from __future__ import annotations

import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
APP_PATH = ROOT / "src" / "cdss" / "app" / "streamlit_app.py"
OUT_DIR = ROOT / "reports" / "figures"

PAGE_CAPTURES = [
    ("(a) Home & Disclaimer", "app_home.png", "Research Scope, Cohort Provenance"),
    ("(b) Patient Assessment", "app_assessment.png", "Shared Patient-Context Intake"),
    ("(c) Explanation", "app_explanation.png", "Explainability Breakdown"),
    ("(d) What-If", "app_what_if.png", "What-If Sensitivity Explorer"),
    ("(e) Evidence", "app_evidence.png", "Offline Clinical Evidence Grounding"),
    ("(f) ED Triage Queue", "app_ed_triage_queue.png", "Minimum Risk Filter (%)"),
    ("(g) Model Cards & Care Labels", "app_model_cards.png", "Model Cards & One-Page AI Care Labels"),
    ("(h) Audit Log", "app_audit_log.png", "Cryptographic Hash-Chained Audit Log Viewer"),
    ("(i) Settings", "app_settings.png", "System Settings, Localization"),
]


def _wait_for_server(url: str, timeout_s: float = 40.0) -> None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                if resp.status == 200:
                    return
        except Exception:
            time.sleep(0.5)
    raise TimeoutError(f"Streamlit server at {url} did not become ready within {timeout_s}s.")


def capture_all_streamlit_screenshots(port: int = 8509) -> None:
    """Launch headless Streamlit briefly and save screenshots for all 9 P11 pages."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    url = f"http://127.0.0.1:{port}"
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            str(APP_PATH),
            "--server.port",
            str(port),
            "--server.address",
            "127.0.0.1",
            "--server.headless",
            "true",
            "--browser.gatherUsageStats",
            "false",
        ],
        cwd=str(ROOT),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        _wait_for_server(f"{url}/_stcore/health", timeout_s=45.0)
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", headless=True)
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.goto(url, wait_until="networkidle", timeout=45000)
            page.wait_for_selector("[data-testid='stAppViewContainer']", timeout=45000)
            # Wait for cold st.cache_resource ML pipeline load so sidebar radio mounts cleanly
            page.get_by_text("(a) Home & Disclaimer").first.wait_for(state="visible", timeout=60000)
            page.wait_for_timeout(1500)

            for idx, (label, filename, ready_text) in enumerate(PAGE_CAPTURES):
                if idx > 0:
                    # Wait for any previous rerun spinner before switching pages
                    try:
                        page.locator("[data-testid='stStatusWidget']").wait_for(state="hidden", timeout=15000)
                    except Exception:
                        pass
                    radio_item = page.locator("[data-testid='stSidebar']").get_by_text(label).first
                    radio_item.click(timeout=20000)
                page.get_by_text(ready_text).first.wait_for(state="visible", timeout=45000)
                if filename == "app_ed_triage_queue.png":
                    page.locator("[data-testid='stDataFrame']").first.wait_for(state="visible", timeout=25000)
                page.wait_for_timeout(1500)
                out_file = OUT_DIR / filename
                page.screenshot(path=str(out_file), full_page=True)
                print(f"Saved {out_file} ({out_file.stat().st_size} bytes)", flush=True)
            browser.close()
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    capture_all_streamlit_screenshots()
