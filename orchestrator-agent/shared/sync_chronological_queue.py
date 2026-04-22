#!/usr/bin/env python3
"""
Chronological queue + automatic Planned_Publish_Date (no human date entry).

Rules:
- Work order follows CSV row order (top → bottom), skipping Status published/skipped.
- tasks.json queue.cursor_episode_id is the active head.
- When an episode is "picked up" (≥1 task exists for that Episode_ID), if Planned_Publish_Date
  is empty, set it from queue.next_planned_publish_date (LA calendar), then bump that date
  by queue.slot_spacing_days (default 1).
- When the cursor episode is done (Roll/finished task succeeded + script/video/thumb CSV gates
  filled), advance cursor to the next eligible row in file order.

Run on a short cron (e.g. every 5–10 min) before or after build_mission_control.py:
  python3 .../sync_chronological_queue.py && python3 .../build_mission_control.py
"""
from __future__ import annotations

import csv
import json
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

SHARED = Path(__file__).resolve().parent
WORKSPACE = SHARED.parent.parent
CSV_PATH = WORKSPACE / "SocialMedia" / "SocialMediaTracker.csv"
TASKS_PATH = SHARED / "tasks.json"
TZ = ZoneInfo("America/Los_Angeles")
# Terminal / done rows — excluded from chronological chain (case-insensitive Status).
SKIP_STATUS = {
    "published",
    "skipped",
    "complete",
    "done",
    "finalized",
    "shipped",
    "finished",  # common manual value; treated like complete for queue purposes
}


def today_iso() -> str:
    return datetime.now(TZ).date().isoformat()


def add_days(iso: str, n: int) -> str:
    d = date.fromisoformat(iso[:10])
    return (d + timedelta(days=n)).isoformat()


def norm_status(s: str) -> str:
    return (s or "").strip().lower()


def load_tasks() -> dict:
    if not TASKS_PATH.is_file():
        return {"version": 1, "tasks": [], "policy": {"serial_pipeline": True}}
    with open(TASKS_PATH, encoding="utf-8") as f:
        return json.load(f)


def save_tasks(data: dict) -> None:
    data["updated_at"] = datetime.now(TZ).replace(microsecond=0).isoformat()
    TASKS_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")


def read_csv_ordered() -> tuple[list[str], list[dict]]:
    """Return (fieldnames, rows) preserving file order."""
    if not CSV_PATH.is_file():
        return [], []
    with open(CSV_PATH, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []
        rows = list(reader)
    return list(fieldnames), rows


def write_csv(fieldnames: list[str], rows: list[dict]) -> None:
    tmp = CSV_PATH.with_suffix(".tmp.csv")
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    tmp.replace(CSV_PATH)


def chain_skip_row(r: dict) -> bool:
    """True if this row is finished / out of the active chain."""
    st_raw = (r.get("Status") or "").strip()
    st = norm_status(st_raw)
    if st in SKIP_STATUS:
        return True
    if "finalized" in st_raw.lower():
        return True
    return False


def eligible_chain(rows: list[dict]) -> list[str]:
    """Episode_IDs in file order, excluding terminal Status values."""
    out: list[str] = []
    for r in rows:
        eid = (r.get("Episode_ID") or "").strip()
        if not eid:
            continue
        if chain_skip_row(r):
            continue
        out.append(eid)
    return out


def tasks_for_episode(tasks: list[dict], eid: str) -> list[dict]:
    return [t for t in tasks if (t.get("episode_id") or t.get("reel_slug") or "").strip() == eid]


def episode_picked_up(tasks: list[dict], eid: str) -> bool:
    return len(tasks_for_episode(tasks, eid)) > 0


def episode_done_for_advance(tasks: list[dict], row: dict | None, eid: str) -> bool:
    """True when human gates through thumb are set and Roll (or finished) actually succeeded."""
    if not row:
        return False
    if not (row.get("Script_Approved_At") or "").strip():
        return False
    if not (row.get("Video_Plan_Approved_At") or "").strip():
        return False
    if not (row.get("Thumbnail_Choice") or "").strip():
        return False
    if not (row.get("Thumbnail_Asset_Approved_At") or "").strip():
        return False
    ts = tasks_for_episode(tasks, eid)
    if not ts:
        return False
    if any(t.get("status") not in ("succeeded", "cancelled") for t in ts):
        return False
    roll_done = False
    for t in ts:
        if t.get("status") != "succeeded":
            continue
        stage = (t.get("pipeline_stage") or "").lower()
        ttype = (t.get("task_type") or "").lower()
        if stage in ("roll", "finished") or "roll" in ttype:
            roll_done = True
            break
    return roll_done


def row_by_episode(rows: list[dict], eid: str) -> tuple[int | None, dict | None]:
    for i, r in enumerate(rows):
        if (r.get("Episode_ID") or "").strip() == eid:
            return i, r
    return None, None


def main() -> None:
    fieldnames, rows = read_csv_ordered()
    if not fieldnames or not rows:
        print("No CSV; skip.")
        return

    data = load_tasks()
    tasks = data.get("tasks") or []
    chain = eligible_chain(rows)
    q = data.setdefault(
        "queue",
        {
            "cursor_episode_id": None,
            "next_planned_publish_date": None,
            "slot_spacing_days": 1,
        },
    )
    if not chain:
        print("No eligible episodes in chain; clearing queue cursor.")
        q["cursor_episode_id"] = None
        data["primary_episode_id_today"] = None
        save_tasks(data)
        return
    spacing = int(q.get("slot_spacing_days") or 1)

    cursor = (q.get("cursor_episode_id") or "").strip() or None
    if cursor not in chain:
        cursor = chain[0]
        q["cursor_episode_id"] = cursor

    if not (q.get("next_planned_publish_date") or "").strip():
        q["next_planned_publish_date"] = today_iso()

    idx, crow = row_by_episode(rows, cursor)
    if crow is None:
        cursor = chain[0]
        q["cursor_episode_id"] = cursor
        idx, crow = row_by_episode(rows, cursor)

    cur = q["cursor_episode_id"]

    # Auto-fill Planned_Publish_Date on pickup (chronological slot; Mala never edits dates)
    if crow and episode_picked_up(tasks, cur):
        planned = (rows[idx].get("Planned_Publish_Date") or "").strip()
        if not planned:
            slot = (q.get("next_planned_publish_date") or "").strip() or today_iso()
            rows[idx]["Planned_Publish_Date"] = slot
            q["next_planned_publish_date"] = add_days(slot, spacing)
            st = norm_status(rows[idx].get("Status", ""))
            if st not in ("blocked", "in_progress", "published", "skipped", "approved"):
                rows[idx]["Status"] = "in_progress"

    # Advance cursor when pipeline + gates complete (file order → next episode)
    idx2, crow2 = row_by_episode(rows, q["cursor_episode_id"])
    if crow2 and episode_done_for_advance(tasks, crow2, q["cursor_episode_id"]):
        try:
            pos = chain.index(q["cursor_episode_id"])
        except ValueError:
            pos = -1
        if pos >= 0 and pos + 1 < len(chain):
            old = q["cursor_episode_id"]
            q["cursor_episode_id"] = chain[pos + 1]
            print(f"Advanced cursor {old} -> {q['cursor_episode_id']}")
        else:
            print(f"Cursor {q['cursor_episode_id']} complete; no next episode in chain.")

    data["primary_episode_id_today"] = q["cursor_episode_id"]
    save_tasks(data)
    write_csv(fieldnames, rows)
    print(f"Queue cursor={q['cursor_episode_id']} next_slot={q.get('next_planned_publish_date')}")


if __name__ == "__main__":
    main()
