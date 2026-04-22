#!/usr/bin/env python3
"""
Validate reel pipeline ordering in tasks.json + CSV sanity.

Canonical order: script -> thumb_ab -> thumb_raster -> persona -> video_plan -> roll -> finished -> publish_package

Usage:
  python3 validate_pipeline_order.py
  python3 validate_pipeline_order.py --strict  # exit 1 on any warning

Exit 0 = no issues; 1 = issues in strict mode; 2 = file errors.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

SHARED = Path(__file__).resolve().parent
WORKSPACE = SHARED.parent.parent
CSV_PATH = WORKSPACE / "SocialMedia" / "SocialMediaTracker.csv"
TASKS_PATH = SHARED / "tasks.json"

ORDER = ["script", "thumb_ab", "thumb_raster", "persona", "video_plan", "roll", "finished", "publish_package"]


def stage_rank(stage: str) -> int:
    s = (stage or "").lower().strip()
    try:
        return ORDER.index(s)
    except ValueError:
        return -1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()

    if not TASKS_PATH.is_file():
        print("tasks.json missing:", TASKS_PATH, file=sys.stderr)
        return 2

    data = json.loads(TASKS_PATH.read_text(encoding="utf-8"))
    tasks = data.get("tasks") or []

    issues: list[str] = []

    # Group by episode
    by_ep: dict[str, list[dict]] = {}
    for t in tasks:
        eid = (t.get("episode_id") or t.get("reel_slug") or "").strip()
        if not eid:
            continue
        by_ep.setdefault(eid, []).append(t)

    for eid, ep_tasks in sorted(by_ep.items()):
        # Consider open + recently completed tasks for ordering leaks
        stages_seen: list[tuple[str, str, str]] = []  # (stage, status, id)
        for t in ep_tasks:
            st = (t.get("pipeline_stage") or "").lower().strip()
            if not st or st == "unknown":
                continue
            r = stage_rank(st)
            if r < 0:
                continue
            stages_seen.append((st, (t.get("status") or "").lower(), t.get("id") or ""))

        for i in range(1, len(stages_seen)):
            prev_s, prev_status, _ = stages_seen[i - 1]
            cur_s, cur_status, cur_id = stages_seen[i]
            rp, rc = stage_rank(prev_s), stage_rank(cur_s)
            if rc < rp and cur_status in ("queued", "in_progress", "needs_approval"):
                issues.append(
                    f"{eid}: task {cur_id} has pipeline_stage={cur_s!r} before earlier stage {prev_s!r} (open work)"
                )

    # CSV: video plan approved but thumbnail missing (legacy wrong order)
    if CSV_PATH.is_file():
        with open(CSV_PATH, encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                eid = (row.get("Episode_ID") or "").strip()
                if not eid:
                    continue
                vpa = (row.get("Video_Plan_Approved_At") or "").strip()
                thumb = (row.get("Thumbnail_Choice") or "").strip()
                script = (row.get("Script_Approved_At") or "").strip()
                if vpa and not thumb:
                    issues.append(
                        f"{eid}: CSV has Video_Plan_Approved_At but empty Thumbnail_Choice (invalid vs canonical order)"
                    )
                if thumb and not script:
                    issues.append(
                        f"{eid}: CSV has Thumbnail_Choice but empty Script_Approved_At (invalid)"
                    )

    if not issues:
        print("validate_pipeline_order: OK")
        return 0

    for msg in issues:
        print("WARN:", msg)
    if args.strict:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
