#!/usr/bin/env python3
"""
Local HTTP server for the read-only mission control dashboard + JSON.

  python3 serve_mission_control.py
  open http://127.0.0.1:8765/

Serves mission-control.html and mission-control-data.json. The UI has no sheet actions;
edit the CSV yourself, then run sync + build (this script runs that pipeline on startup).

Optional CLI (writes CSV): --approve / --skip

Binds 127.0.0.1 only.
"""
from __future__ import annotations

import argparse
import errno
import json
import subprocess
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path


class ReuseAddrHTTPServer(HTTPServer):
    allow_reuse_address = True

SHARED = Path(__file__).resolve().parent
WORKSPACE = SHARED.parent.parent
CSV_PATH = WORKSPACE / "SocialMedia" / "SocialMediaTracker.csv"
HTML_PATH = SHARED / "mission-control.html"
JSON_PATH = SHARED / "mission-control-data.json"


def run_pipeline() -> None:
    subprocess.run(
        [sys.executable, str(SHARED / "sync_chronological_queue.py")],
        check=False,
    )
    subprocess.run(
        [sys.executable, str(SHARED / "build_mission_control.py")],
        check=False,
    )


def safe_workspace_file(rel: str) -> Path | None:
    if not rel or ".." in rel:
        return None
    p = (WORKSPACE / rel).resolve()
    try:
        p.relative_to(WORKSPACE.resolve())
    except ValueError:
        return None
    return p if p.is_file() else None


def read_csv_rows() -> tuple[list[str], list[dict]]:
    import csv

    if not CSV_PATH.is_file():
        return [], []
    with open(CSV_PATH, encoding="utf-8", newline="") as f:
        r = csv.DictReader(f)
        return list(r.fieldnames or []), list(r)


def write_csv(fieldnames: list[str], rows: list[dict]) -> None:
    import csv

    tmp = CSV_PATH.with_suffix(".tmp.csv")
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    tmp.replace(CSV_PATH)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args) -> None:
        print(f"[mission-control] {fmt % args}")

    def _send(self, code: int, body: bytes, ctype: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(parsed.query)

        if parsed.path in ("/", "/mission-control.html"):
            if HTML_PATH.is_file():
                self._send(200, HTML_PATH.read_bytes(), "text/html; charset=utf-8")
            else:
                self._send(404, b"missing mission-control.html", "text/plain")
            return

        if parsed.path == "/mission-control-data.json":
            if JSON_PATH.is_file():
                self._send(200, JSON_PATH.read_bytes(), "application/json")
            else:
                run_pipeline()
                if JSON_PATH.is_file():
                    self._send(200, JSON_PATH.read_bytes(), "application/json")
                else:
                    self._send(404, b"{}", "application/json")
            return

        if parsed.path == "/api/script":
            rel = (q.get("path") or [""])[0]
            p = safe_workspace_file(rel)
            if not p:
                self._send(404, b"Script file not found.", "text/plain; charset=utf-8")
                return
            self._send(200, p.read_bytes(), "text/plain; charset=utf-8")
            return

        self._send(404, b"not found", "text/plain")

    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path != "/api/action":
            self._send(404, b"not found", "text/plain")
            return
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        try:
            payload = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            self._send(400, b"invalid json", "text/plain")
            return

        action = payload.get("action")
        eid = (payload.get("episode_id") or "").strip()
        if not eid or action not in ("approve_script", "skip_topic"):
            self._send(400, b"missing episode_id or action", "text/plain")
            return

        code, msg = apply_episode_action(action, eid)
        if code != 200:
            self._send(code, msg.encode("utf-8"), "text/plain; charset=utf-8")
            return
        self._send(
            200,
            json.dumps({"ok": True, "episode_id": eid, "action": action}).encode(),
            "application/json",
        )


def apply_episode_action(action: str, eid: str) -> tuple[int, str]:
    """Apply approve_script or skip_topic to CSV, then rebuild. Returns (http_status, message)."""
    from datetime import datetime
    from zoneinfo import ZoneInfo

    if action not in ("approve_script", "skip_topic"):
        return 400, "action must be approve_script or skip_topic"
    eid = eid.strip()
    if not eid:
        return 400, "missing episode_id"

    tz = ZoneInfo("America/Los_Angeles")
    fieldnames, rows = read_csv_rows()
    if not fieldnames:
        return 500, "no csv"

    found = False
    for row in rows:
        if (row.get("Episode_ID") or "").strip() != eid:
            continue
        found = True
        if action == "approve_script":
            row["Script_Approved_At"] = datetime.now(tz).strftime("%Y-%m-%d %H:%M")
            row["Status"] = "Approved"
        else:
            row["Status"] = "skipped"
        break

    if not found:
        return 404, "episode not in csv"

    write_csv(fieldnames, rows)
    run_pipeline()
    return 200, "ok"


def main() -> None:
    parser = argparse.ArgumentParser(description="Mission control HTTP server or one-shot CSV actions.")
    parser.add_argument(
        "--approve",
        metavar="EPISODE_ID",
        help="Set Script_Approved_At + Status=Approved, sync + build, then exit (no server).",
    )
    parser.add_argument(
        "--skip",
        metavar="EPISODE_ID",
        help="Set Status=skipped for this Episode_ID, sync + build, then exit (no server).",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8765,
        metavar="N",
        help="Listen port (default 8765). Use another if this one is already in use.",
    )
    args = parser.parse_args()

    if args.approve:
        code, msg = apply_episode_action("approve_script", args.approve)
        if code != 200:
            print(msg, file=sys.stderr)
            raise SystemExit(1)
        print(f"Approved script timestamp for {args.approve.strip()!r}.")
        return
    if args.skip:
        code, msg = apply_episode_action("skip_topic", args.skip)
        if code != 200:
            print(msg, file=sys.stderr)
            raise SystemExit(1)
        print(f"Skipped {args.skip.strip()!r}.")
        return

    run_pipeline()
    host, port = "127.0.0.1", args.port
    try:
        server = ReuseAddrHTTPServer((host, port), Handler)
    except OSError as e:
        if e.errno in (errno.EADDRINUSE, getattr(errno, "WSAEADDRINUSE", -1)):
            print(
                f"Port {port} is already in use — another process (often an older mission control server) "
                f"is still listening.\n\n"
                f"  • Open the dashboard: http://{host}:{port}/\n"
                f"  • Or stop the old server:  lsof -nP -iTCP:{port} -sTCP:LISTEN\n"
                f"    then:  kill <PID>\n"
                f"  • Or use a different port:  python3 serve_mission_control.py --port 8766\n",
                file=sys.stderr,
            )
            raise SystemExit(1) from e
        raise
    print(f"Mission control: http://{host}:{port}/  (Ctrl+C to stop)")
    server.serve_forever()


if __name__ == "__main__":
    main()
