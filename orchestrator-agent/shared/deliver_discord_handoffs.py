#!/usr/bin/env python3
"""
Deterministic Discord handoff for queued specialist tasks.

Orca's LLM tick can skip tools; this script does NOT use the model. It reads
tasks.json and posts a brief to each specialist's bound Discord channel using:

  openclaw message send --channel discord --target channel:<snowflake> -m "..."

Run from host cron every 2–3 minutes (same user/env as the gateway):

  */3 * * * * cd /Users/Mala/.openclaw/workspace/orchestrator-agent/shared && \\
    /usr/bin/python3 deliver_discord_handoffs.py >> deliver_handoffs.log 2>&1

Requires: `openclaw` on PATH, gateway config + Discord token (same as OpenClaw).
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

SHARED = Path(__file__).resolve().parent
TASKS_PATH = SHARED / "tasks.json"
DIGEST_PATH = SHARED / "digest.md"
TZ = ZoneInfo("America/Los_Angeles")

# Must match DISCORD_ROUTING.md (guild 1494489897992585346)
AGENT_CHANNELS: dict[str, str] = {
    "thumbnail-generator": "1494767090731712716",
    "content-agent": "1494766986243346511",
    "video-production-agent": "1494890655065833502",
    "visual-asset-selector": "1494890814218698783",
    "publish-agent": "1494766875744407684",
}


def now_iso() -> str:
    return datetime.now(TZ).replace(microsecond=0).isoformat()


def build_body(task: dict) -> str:
    ctx = task.get("context") if isinstance(task.get("context"), dict) else {}
    lines = [
        "[FLEET HANDOFF — queued task]",
        f"task_id: {task.get('id')}",
        f"episode_id: {task.get('episode_id')}",
        f"reel_slug: {task.get('reel_slug')}",
        f"pipeline_stage: {task.get('pipeline_stage')}",
        f"task_type: {task.get('task_type')}",
        "",
        "context (JSON):",
        json.dumps(ctx, indent=2)[:1200],
        "",
        "If you use OpenClaw CLI/cron, status may already be in_progress — complete work and set succeeded.",
        "Otherwise: pick up from orchestrator-agent/shared/tasks.json; host can run shared/run_thumbnail_raster_cli.py.",
    ]
    body = "\n".join(lines)
    if len(body) > 1900:
        body = body[:1890] + "\n…(truncated)"
    return body


def send_discord(channel_snowflake: str, body: str, dry_run: bool) -> tuple[bool, str]:
    openclaw = shutil.which("openclaw")
    if not openclaw:
        return False, "openclaw not on PATH"
    cmd = [
        openclaw,
        "message",
        "send",
        "--channel",
        "discord",
        "--target",
        f"channel:{channel_snowflake}",
        "-m",
        body,
        "--json",
    ]
    if dry_run:
        cmd.append("--dry-run")
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    out = (r.stdout or "") + (r.stderr or "")
    if r.returncode != 0:
        return False, f"exit {r.returncode}: {out[:800]}"
    return True, out[:500]


def append_digest(line: str) -> None:
    line = line.rstrip("\n") + "\n"
    with open(DIGEST_PATH, "a", encoding="utf-8") as f:
        f.write(line)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="Pass --dry-run to openclaw message send")
    args = ap.parse_args()

    if not TASKS_PATH.is_file():
        print("missing tasks.json", TASKS_PATH, file=sys.stderr)
        return 2

    data = json.loads(TASKS_PATH.read_text(encoding="utf-8"))
    tasks: list[dict] = data.get("tasks") or []
    changed = False

    for t in tasks:
        if (t.get("status") or "").lower() != "queued":
            continue
        agent = (t.get("assigned_agent") or "").strip()
        ch = AGENT_CHANNELS.get(agent)
        if not ch:
            continue
        ctx = t.setdefault("context", {})
        if not isinstance(ctx, dict):
            continue
        if ctx.get("discord_handoff_posted_at"):
            continue

        body = build_body(t)
        ok, detail = send_discord(ch, body, dry_run=args.dry_run)
        ts = now_iso()
        if ok:
            ctx["discord_handoff_posted_at"] = ts
            ctx["handoff_via"] = "openclaw_message_cli" + ("_dry_run" if args.dry_run else "")
            ctx["handoff_channel_id"] = ch
            t["status"] = "in_progress"
            changed = True
            append_digest(
                f"{ts} HANDOFF_CLI_DELIVERED task={t.get('id')} agent={agent} "
                f"channel={ch} dry_run={args.dry_run}"
            )
            print("OK", t.get("id"), "->", agent, ch)
        else:
            append_digest(f"{ts} HANDOFF_CLI_FAILED task={t.get('id')} agent={agent} err={detail[:200]}")
            print("FAIL", t.get("id"), detail[:200], file=sys.stderr)

    if changed:
        data["version"] = int(data.get("version") or 1) + 1
        data["updated_at"] = now_iso()
        TASKS_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
