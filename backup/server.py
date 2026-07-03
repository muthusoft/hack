#!/usr/bin/env python3
"""
AI-lazza Simple Server
Run with: python server.py
This serves the UI and can actually run the factory from the browser.
"""

import http.server
import socketserver
import subprocess
import threading
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs

PORT = 8001
HOST = "0.0.0.0"
SCRIPT_DIR = Path(__file__).resolve().parent

# Global state for current run
current_state = {
    "running": False,
    "current_phase": None,
    "logs": [],
    "run_path": None,
    "error": None,
}

# Global state for code review
review_state = {
    "running": False,
    "output": "",
    "error": None,
    "path": None,
    "report_path": None,
}

# Map phase names from script output to our UI keys
PHASE_MAP = {
    "business_analyst": "analyst",
    "product_owner": "po",
    "architecture": "arch",
    "database": "db",
    "wireframes": "ssd",
    "ssd + specs": "ssd",
    "api": "api",
    "prompt_generator": "prompts",
    "code_generator": "code",
    "code_validation": "code",
    "test_cases": "final",
    "traceability": "final",
    "code_quality_review": "final",
    "final assembly": "final",
}


def reset_state():
    global current_state
    current_state = {
        "running": False,
        "current_phase": None,
        "logs": [],
        "run_path": None,
        "error": None,
    }


def detect_run_path(line: str) -> str | None:
    """Extract generated/... run folder from ailazza log lines."""
    for pattern in (
        r"Output:\s*(generated[/\\][^\s]+)",
        r"Folder:\s*(generated[/\\][^\s]+)",
        r"(generated[/\\][A-Za-z0-9_-]+-\d{8}-\d{4})",
    ):
        match = re.search(pattern, line, re.I)
        if match:
            return match.group(1).replace("\\", "/")
    return None


def detect_phase(line: str) -> str | None:
    if "=== PHASE:" not in line:
        return None
    phase_raw = line.split("PHASE:")[1].strip().lower()
    for key, ui_key in PHASE_MAP.items():
        if key in phase_raw:
            return ui_key
    return None


def list_generated_runs() -> list[dict]:
    runs = []
    gen_dir = SCRIPT_DIR / "generated"
    if not gen_dir.is_dir():
        return runs
    for entry in sorted(gen_dir.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
        if not entry.is_dir():
            continue
        has_app = (entry / "app").is_dir()
        rel = f"generated/{entry.name}"
        runs.append(
            {
                "path": rel,
                "name": entry.name,
                "has_app": has_app,
                "review_path": f"{rel}/app" if has_app else rel,
            }
        )
    return runs


def run_factory(problem, api_key, project_name, tagline, from_run="", from_phase=""):
    """Run the actual ailazza.py and stream progress."""
    global current_state
    reset_state()
    current_state["running"] = True

    cmd = [
        sys.executable,
        "-u",
        str(SCRIPT_DIR / "ailazza.py"),
        "--api-key",
        api_key,
    ]
    if project_name:
        cmd += ["--name", project_name]
    if tagline:
        cmd += ["--tagline", tagline]
    if from_run:
        cmd += ["--from-run", from_run]
    if from_phase:
        cmd += ["--from-phase", from_phase]
    if problem:
        cmd.append(problem)

    try:
        current_state["logs"].append("▶ Starting real generation...")

        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"

        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            universal_newlines=True,
            cwd=str(SCRIPT_DIR),
            env=env,
        )

        for line in process.stdout:
            line = line.rstrip()
            if not line:
                continue

            current_state["logs"].append(line)
            try:
                print(f"[GEN] {line}")
            except UnicodeEncodeError:
                print(f"[GEN] {line.encode('ascii', errors='replace').decode('ascii')}")

            phase = detect_phase(line)
            if phase:
                current_state["current_phase"] = phase

            run_path = detect_run_path(line)
            if run_path:
                current_state["run_path"] = run_path

        process.wait()

        if process.returncode == 0:
            current_state["logs"].append("✅ Generation complete!")
            current_state["current_phase"] = "final"
        else:
            current_state["error"] = f"Process exited with code {process.returncode}"

    except Exception as e:
        current_state["error"] = str(e)
        current_state["logs"].append(f"ERROR: {e}")

    finally:
        current_state["running"] = False


def run_review(folder_path: str):
    """Run ailazza.py --review-folder and capture its full output."""
    global review_state
    review_state = {
        "running": True,
        "output": "",
        "error": None,
        "path": folder_path,
        "report_path": None,
    }

    cmd = [sys.executable, "-u", str(SCRIPT_DIR / "ailazza.py"), "--review-folder", folder_path]

    try:
        review_state["output"] += f"Running code review on: {folder_path}\n\n"

        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"

        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            universal_newlines=True,
            cwd=str(SCRIPT_DIR),
            env=env,
        )

        for line in process.stdout:
            line = line.rstrip()
            if line:
                review_state["output"] += line + "\n"
                try:
                    print(f"[REVIEW] {line}")
                except UnicodeEncodeError:
                    print(f"[REVIEW] {line.encode('ascii', errors='replace').decode('ascii')}")

                saved_match = re.search(r"Report saved to (.+)", line)
                if saved_match:
                    report = saved_match.group(1).strip().replace("\\", "/")
                    if not report.startswith("generated/"):
                        report_path = Path(report)
                        try:
                            report = str(report_path.relative_to(SCRIPT_DIR)).replace("\\", "/")
                        except ValueError:
                            report = report.replace("\\", "/")
                    review_state["report_path"] = report

        process.wait()

        if process.returncode != 0:
            review_state["error"] = f"Review exited with code {process.returncode}"

    except Exception as e:
        review_state["error"] = str(e)
        review_state["output"] += f"\nERROR: {e}\n"

    finally:
        review_state["running"] = False


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(SCRIPT_DIR), **kwargs)

    def do_GET(self):
        if self.path.split("?")[0] == "/status":
            self.send_response(200)
            self.send_header("Content-type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(json.dumps(current_state).encode())
            return

        if self.path.split("?")[0] == "/review-status":
            self.send_response(200)
            self.send_header("Content-type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(json.dumps(review_state).encode())
            return

        if self.path.split("?")[0] == "/list-runs":
            payload = {"runs": list_generated_runs()}
            self.send_response(200)
            self.send_header("Content-type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(json.dumps(payload).encode())
            return

        super().do_GET()

    def do_POST(self):
        content_length = int(self.headers.get("Content-Length", 0))
        post_data = self.rfile.read(content_length).decode()
        params = parse_qs(post_data)

        if self.path == "/run":
            problem = params.get("problem", [""])[0]
            api_key = params.get("api_key", [""])[0]
            project_name = params.get("project_name", [""])[0]
            tagline = params.get("tagline", [""])[0]
            from_run = params.get("from_run", [""])[0]
            from_phase = params.get("from_phase", [""])[0]

            if not api_key:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b"Missing api_key")
                return
            if not problem and not from_run:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b"Missing problem or from_run")
                return

            if current_state["running"]:
                self.send_response(409)
                self.send_header("Content-type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"error": "A generation run is already in progress"}).encode())
                return

            thread = threading.Thread(
                target=run_factory,
                args=(problem, api_key, project_name, tagline, from_run, from_phase),
                daemon=True,
            )
            thread.start()

            self.send_response(200)
            self.send_header("Content-type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(json.dumps({"status": "started"}).encode())
            return

        if self.path == "/review":
            folder_path = params.get("path", [""])[0]

            if not folder_path:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b"Missing path")
                return

            if review_state["running"]:
                self.send_response(409)
                self.send_header("Content-type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"error": "A code review is already in progress"}).encode())
                return

            thread = threading.Thread(target=run_review, args=(folder_path,), daemon=True)
            thread.start()

            self.send_response(200)
            self.send_header("Content-type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(json.dumps({"status": "started"}).encode())
            return

        self.send_response(404)
        self.end_headers()

    def end_headers(self):
        clean = self.path.split("?")[0]
        if clean.endswith((".html", ".htm")) or clean in ("/", "/AI-Lazza.html"):
            self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
            self.send_header("Pragma", "no-cache")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def log_request(self, code="-", size="-"):
        if self.path.split("?")[0] in ("/status", "/review-status", "/list-runs"):
            return
        if self.path in ("/run", "/review"):
            print(f"[SERVER] {self.address_string()} - {self.command} {self.path}")
            return
        super().log_request(code, size)


if __name__ == "__main__":
    os.chdir(SCRIPT_DIR)
    print(f"AI-lazza Server running at http://localhost:{PORT}")
    print("\n1. Open this URL in your browser:")
    print(f"   http://localhost:{PORT}/AI-Lazza.html")
    print("\n2. Fill in the form and click 'Launch Pipeline'")
    print("   → The UI drives real generation (panels and logs update live).")
    print("\n3. Use 'Code Quality Review' to pick a generated folder and review its app.")
    print("\nPress Ctrl+C to stop the server.\n")

    try:
        with socketserver.TCPServer((HOST, PORT), Handler) as httpd:
            try:
                httpd.serve_forever()
            except KeyboardInterrupt:
                print("\nShutting down...")
    except OSError as exc:
        if getattr(exc, "winerror", None) == 10048 or exc.errno in (48, 98, 10048):
            print(f"\n[ERROR] Port {PORT} is already in use.")
            print("Stop the other server (Ctrl+C in that terminal), or run:")
            print(f'  Get-NetTCPConnection -LocalPort {PORT} | ForEach-Object {{ Stop-Process -Id $_.OwningProcess -Force }}')
            sys.exit(1)
        raise