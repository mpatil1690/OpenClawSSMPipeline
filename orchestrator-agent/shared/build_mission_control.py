#!/usr/bin/env python3
"""
Rebuild mission-control-data.json and refresh the embedded snapshot inside
mission-control.html.

Pen lane: active topic + up to 2 next rows in CSV order (3 cards max).
Other desks: fleet tasks + stages, excluding Pen-only duplicates.

Run after CSV/tasks change, or on a host cron (e.g. every 10 min):
  python3 ~/.openclaw/workspace/orchestrator-agent/shared/build_mission_control.py
"""
from __future__ import annotations

import csv
import json
import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

SHARED = Path(__file__).resolve().parent
WORKSPACE = SHARED.parent.parent
CSV_PATH = WORKSPACE / "SocialMedia" / "SocialMediaTracker.csv"
SCRIPTS_DIR = WORKSPACE / "SocialMedia" / "Scripts"
TASKS_PATH = SHARED / "tasks.json"
DATA_OUT = SHARED / "mission-control-data.json"
HTML_OUT = SHARED / "mission-control.html"

SKIP_STATUS = {
    "published",
    "skipped",
    "complete",
    "done",
    "finalized",
    "shipped",
    "finished",
}
PEN_LANE_MAX = 3
RECENT_COMPLETED_MAX = 5
TZ = ZoneInfo("America/Los_Angeles")


def today_iso() -> str:
    return datetime.now(TZ).strftime("%Y-%m-%d")


def load_tasks() -> dict:
    if not TASKS_PATH.is_file():
        return {"version": 1, "tasks": [], "policy": {"serial_pipeline": False}}
    with open(TASKS_PATH, encoding="utf-8") as f:
        return json.load(f)


def norm_status(s: str) -> str:
    return (s or "").strip().lower()


def chain_skip_row(r: dict) -> bool:
    st_raw = (r.get("Status") or "").strip()
    st = norm_status(st_raw)
    if st in SKIP_STATUS:
        return True
    if "finalized" in st_raw.lower():
        return True
    return False


def eligible_chain(rows: list[dict]) -> list[str]:
    out: list[str] = []
    for r in rows:
        eid = (r.get("Episode_ID") or "").strip()
        if not eid:
            continue
        if chain_skip_row(r):
            continue
        out.append(eid)
    return out


def row_included(row: dict) -> bool:
    return not chain_skip_row(row)


def discover_script_relpath(eid: str) -> str | None:
    if not SCRIPTS_DIR.is_dir():
        return None
    matches: list[Path] = []
    for p in SCRIPTS_DIR.iterdir():
        if p.is_file() and eid in p.name:
            matches.append(p)
    if not matches:
        return None
    matches.sort(key=lambda x: x.name)
    try:
        return str(matches[0].relative_to(WORKSPACE))
    except ValueError:
        return None


FLEET_STATUS_RANK = {
    "needs_approval": 0,
    "blocked": 1,
    "in_progress": 2,
    "queued": 3,
    "succeeded": 20,
    "cancelled": 20,
}


def pick_representative_task(tasks: list[dict]) -> dict | None:
    """Prefer urgent / active tasks over succeeded when multiple rows exist."""
    if not tasks:
        return None

    def sort_key(t: dict) -> tuple[int, str]:
        st = norm_status(str(t.get("status") or ""))
        return (FLEET_STATUS_RANK.get(st, 50), str(t.get("updated_at") or t.get("created_at") or ""))

    return sorted(tasks, key=sort_key)[0]


def collect_tasks_by_episode(tasks_root: dict) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = defaultdict(list)
    for t in tasks_root.get("tasks") or []:
        eid = (t.get("episode_id") or t.get("reel_slug") or "").strip()
        if eid:
            out[eid].append(t)
    return dict(out)


def gate_snapshot(row: dict) -> dict[str, str]:
    snap: dict[str, str] = {}
    for k in (
        "Script_Approved_At",
        "Video_Plan_Approved_At",
        "Thumbnail_Choice",
        "Final_Review_Approved_At",
    ):
        v = (row.get(k) or "").strip()
        if v:
            snap[k] = v if len(v) <= 96 else v[:95] + "…"
    return snap


def infer_stage(row: dict, task: dict | None) -> tuple[str, str, str]:
    if task:
        return (
            task.get("pipeline_stage") or "unknown",
            task.get("status") or "queued",
            task.get("assigned_agent") or "",
        )
    if not row:
        return "script", "pipeline_idle", ""
    if not (row.get("Script_Approved_At") or "").strip():
        return "script", "pipeline_idle", ""
    if not (row.get("Video_Plan_Approved_At") or "").strip():
        return "video_plan", "pipeline_idle", ""
    if not (row.get("Thumbnail_Choice") or "").strip():
        return "thumb_ab", "pipeline_idle", ""
    return "roll", "pipeline_idle", ""


def pen_lane_ids(chain: list[str], cursor: str) -> list[str]:
    if cursor and cursor in chain:
        i = chain.index(cursor)
    else:
        i = 0
    return chain[i : i + PEN_LANE_MAX]


def episode_card(
    eid: str,
    row: dict,
    tasks_list: list[dict],
    cursor: str,
    *,
    for_pen: bool,
) -> dict:
    rep = pick_representative_task(tasks_list)
    stage, status, ag = infer_stage(row, rep)
    topic = (row.get("Topic_Question") or "").strip()
    script_rel = discover_script_relpath(eid)
    st_csv = norm_status(row.get("Status", ""))
    approved = bool((row.get("Script_Approved_At") or "").strip()) or st_csv == "approved"
    approval_id = ""
    for t in tasks_list:
        aid = (t.get("approval_id") or "").strip()
        if aid:
            approval_id = aid
            break
    fleet_tasks = []
    for t in sorted(tasks_list, key=lambda x: str(x.get("pipeline_stage") or "")):
        fleet_tasks.append(
            {
                "pipeline_stage": (t.get("pipeline_stage") or "").strip() or None,
                "status": (t.get("status") or "").strip() or None,
                "assigned_agent": (t.get("assigned_agent") or "").strip() or None,
                "task_type": (t.get("task_type") or "").strip() or None,
            }
        )
    return {
        "episode_id": eid,
        "topic_short": (topic[:120] + ("…" if len(topic) > 120 else "")) if topic else eid,
        "pipeline_stage": stage,
        "status": status,
        "assigned_agent": ag,
        "approval_id": approval_id,
        "planned_publish_date": (row.get("Planned_Publish_Date") or "").strip() or None,
        "csv_status": (row.get("Status") or "").strip() or None,
        "csv_script_status": (row.get("Script Status") or "").strip() or None,
        "csv_video_status": (row.get("Video Status") or "").strip() or None,
        "csv_gates": gate_snapshot(row),
        "fleet_tasks": fleet_tasks,
        "fleet_task_count": len(tasks_list),
        "fleet_summary_source": "tasks.json" if rep else "csv_gates_only",
        "is_active_topic": eid == cursor,
        "script_relative_path": script_rel,
        "script_approved": approved,
        "for_pen_lane": for_pen,
    }


def desk_kind(stage: str, status: str, ag: str) -> str:
    st = status or ""
    ps = (stage or "").lower()
    agl = (ag or "").lower()
    if st in ("needs_approval", "blocked"):
        return "orca"
    if st == "pipeline_idle":
        if ps == "script":
            return "pen"
        if ps == "thumb_ab":
            return "frame"
        if ps in ("video_plan", "roll", "finished"):
            return "roll"
    if "content-agent" in agl or ps == "script":
        return "pen"
    if "video-production" in agl or ps in ("video_plan", "roll", "finished"):
        return "roll"
    if "thumbnail" in agl or ps == "thumb_ab":
        return "frame"
    if "publish" in agl:
        return "pub"
    return "orca"


def build_payload(tasks_root: dict) -> dict:
    rows_ordered: list[dict] = []
    rows_by_ep: dict[str, dict] = {}
    if CSV_PATH.is_file():
        with open(CSV_PATH, encoding="utf-8", newline="") as f:
            rows_ordered = list(csv.DictReader(f))
        for row in rows_ordered:
            eid = (row.get("Episode_ID") or "").strip()
            if eid:
                rows_by_ep[eid] = row

    chain = eligible_chain(rows_ordered)
    cursor = str((tasks_root.get("queue") or {}).get("cursor_episode_id") or "").strip()
    if cursor not in chain and chain:
        cursor = chain[0]

    task_by_ep = collect_tasks_by_episode(tasks_root)

    pl_ids = pen_lane_ids(chain, cursor)
    pen_lane = []
    for eid in pl_ids:
        row = rows_by_ep.get(eid, {})
        pen_lane.append(episode_card(eid, row, task_by_ep.get(eid, []), cursor, for_pen=True))

    pen_set = set(pl_ids)
    rest_ids: set[str] = set(task_by_ep.keys())
    rest_ids.add(cursor)
    for row in rows_ordered:
        eid = (row.get("Episode_ID") or "").strip()
        if not eid or not row_included(row):
            continue
        st = norm_status(row.get("Status", ""))
        if st in ("blocked", "in_progress"):
            rest_ids.add(eid)

    order: list[str] = []
    seen: set[str] = set()
    for row in rows_ordered:
        eid = (row.get("Episode_ID") or "").strip()
        if eid in rest_ids and eid not in seen:
            seen.add(eid)
            order.append(eid)

    episodes_rest: list[dict] = []
    for eid in order:
        row = rows_by_ep.get(eid, {})
        tl = task_by_ep.get(eid, [])
        rep = pick_representative_task(tl)
        stage, status, ag = infer_stage(row, rep)
        dk = desk_kind(stage, status, ag)
        if eid in pen_set and dk == "pen":
            continue
        episodes_rest.append(episode_card(eid, row, tl, cursor, for_pen=False))

    now = datetime.now(TZ).replace(microsecond=0).isoformat()
    today = today_iso()
    episodes_with_id = sum(1 for r in rows_ordered if (r.get("Episode_ID") or "").strip())
    terminal_count = sum(
        1
        for r in rows_ordered
        if (r.get("Episode_ID") or "").strip() and chain_skip_row(r)
    )
    recent_completed: list[dict] = []
    for row in reversed(rows_ordered):
        eid = (row.get("Episode_ID") or "").strip()
        if not eid or not chain_skip_row(row):
            continue
        recent_completed.append(
            episode_card(eid, rows_by_ep.get(eid, {}), task_by_ep.get(eid, []), cursor, for_pen=False)
        )
        if len(recent_completed) >= RECENT_COMPLETED_MAX:
            break

    csv_rel = str(CSV_PATH.relative_to(WORKSPACE)) if CSV_PATH.is_file() else "SocialMedia/SocialMediaTracker.csv"
    diag_hint = None
    if not CSV_PATH.is_file():
        diag_hint = f"CSV not found at {csv_rel} (from workspace root). Run build from the machine that has SocialMedia/."
    elif not episodes_with_id:
        diag_hint = "CSV has no Episode_ID values."
    elif not chain and episodes_with_id:
        diag_hint = (
            "Every row is treated as finished/skipped/published for the queue "
            f"({terminal_count} terminal). Use Status values like Approved / in_progress for active work, "
            "or Finished / Complete / Skipped when done."
        )

    tasks_rel = str(TASKS_PATH.relative_to(WORKSPACE)) if TASKS_PATH.is_file() else "orchestrator-agent/shared/tasks.json"

    return {
        "updated_at": now,
        "fleet_calendar_focus_date": tasks_root.get("fleet_calendar_focus_date") or today,
        "policy": tasks_root.get("policy") or {"serial_pipeline": True},
        "queue_cursor_episode_id": cursor if chain else None,
        "tasks_json": {
            "relative_to_workspace": tasks_rel,
            "updated_at": tasks_root.get("updated_at"),
            "task_rows": len(tasks_root.get("tasks") or []),
        },
        "active_topic_help": (
            "Cards show **Sheet** columns (Script Status / Video Status / Status + approval gates) and **Fleet** rows "
            "from tasks.json when present. Pipeline stage + colored status come from the representative fleet task "
            "if any; otherwise they are inferred from CSV approval gates only."
        ),
        "pen_lane": pen_lane,
        "episodes": episodes_rest,
        "recent_completed": recent_completed,
        "stats": {
            "episodes_in_sheet": episodes_with_id,
            "active_in_queue": len(chain),
            "terminal_or_done": terminal_count,
        },
        "diagnostics": {
            "csv_relative": csv_rel,
            "csv_present": CSV_PATH.is_file(),
            "rows_read": len(rows_ordered),
            "chain_length": len(chain),
            "hint": diag_hint,
        },
        "api_hint": "Read-only board. Edit SocialMediaTracker.csv manually, then run sync + build (or open via serve_mission_control.py to load fresh JSON).",
    }


def main() -> None:
    tasks_root = load_tasks()
    payload = build_payload(tasks_root)

    DATA_OUT.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    json_text = json.dumps(payload, separators=(",", ":"))
    html = HTML_OUT.read_text(encoding="utf-8")
    pattern = re.compile(
        r'(<script\s+type="application/json"\s+id="embedded-fleet-data">\s*)([\s\S]*?)(\s*</script>)',
        re.IGNORECASE,
    )

    def repl(m: re.Match) -> str:
        return m.group(1) + json_text + m.group(3)

    new_html, n = pattern.subn(repl, html, count=1)
    if n != 1:
        raise SystemExit(
            'Could not find <script type="application/json" id="embedded-fleet-data"> in mission-control.html'
        )
    HTML_OUT.write_text(new_html, encoding="utf-8")
    print(
        f"Wrote {DATA_OUT} (pen_lane={len(payload['pen_lane'])}, other_desks={len(payload['episodes'])}) "
        f"and updated embedded JSON in {HTML_OUT}"
    )


if __name__ == "__main__":
    main()
