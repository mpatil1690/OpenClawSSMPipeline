#!/usr/bin/env python3
"""
Normalize SocialMediaTracker.csv header (remove duplicate columns) and add
Thumbnail_Asset_Approved_At. Heal Thumbnail_Choice cells that were shifted by
duplicate headers (DictReader merged keys incorrectly).

Run once from host:
  python3 migrate_tracker_columns.py
"""
from __future__ import annotations

import csv
import re
import shutil
from pathlib import Path

SHARED = Path(__file__).resolve().parent
WORKSPACE = SHARED.parent.parent
CSV_PATH = WORKSPACE / "SocialMedia" / "SocialMediaTracker.csv"

ISO_START = re.compile(r"^\d{4}-\d{2}-\d{2}")


def is_iso_like(s: str) -> bool:
    return bool(ISO_START.match((s or "").strip()))


def pick_thumbnail_choice(cells: list[str]) -> str:
    """Pick best non-empty, non-ISO concept text from legacy tail columns."""
    tail = [((cells[i] if i < len(cells) else "") or "").strip() for i in range(9, min(len(cells), 14))]
    text_candidates = [t for t in tail if t and not is_iso_like(t)]
    if not text_candidates:
        return ""
    return max(text_candidates, key=len)


def pick_final_review(cells: list[str]) -> str:
    """Only keep a final-review timestamp if exactly one plausible ISO in tail."""
    isos = []
    for i in range(10, min(len(cells), 14)):
        t = ((cells[i] if i < len(cells) else "") or "").strip()
        if is_iso_like(t):
            isos.append(t)
    if len(isos) == 1:
        return isos[0]
    return ""


def main() -> None:
    if not CSV_PATH.is_file():
        raise SystemExit(f"Missing {CSV_PATH}")

    new_fields = [
        "Episode_ID",
        "Planned_Publish_Date",
        "Topic_Question",
        "Pillar",
        "Script Status",
        "Video Status",
        "VIRALITY SCORE",
        "Script_Approved_At",
        "Video_Plan_Approved_At",
        "Thumbnail_Choice",
        "Final_Review_Approved_At",
        "Thumbnail_Asset_Approved_At",
    ]

    with open(CSV_PATH, encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f))
    if not rows:
        raise SystemExit("empty csv")

    backup = CSV_PATH.with_suffix(".bak.csv")
    shutil.copy2(CSV_PATH, backup)
    print("Wrote backup:", backup)

    out_rows: list[list[str]] = [new_fields]
    for raw in rows[1:]:
        cells = list(raw)
        while cells and cells[-1] == "":
            cells.pop()
        pad = cells + [""] * 14
        episode = (pad[0] or "").strip()
        thumb = pick_thumbnail_choice(pad)
        final = pick_final_review(pad)
        # Preserve explicit thumb in col9 if it already looks like a concept
        col9 = (pad[9] or "").strip()
        if col9 and not is_iso_like(col9) and len(col9) > 3:
            thumb = col9 if len(col9) >= len(thumb) else thumb
        thumb_asset = ""
        out_rows.append(
            [
                pad[0],
                pad[1],
                pad[2],
                pad[3],
                pad[4],
                pad[5],
                pad[6],
                pad[7],
                pad[8],
                thumb,
                final,
                thumb_asset,
            ]
        )

    tmp = CSV_PATH.with_suffix(".tmp.csv")
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerows(out_rows)
    tmp.replace(CSV_PATH)
    print(f"Migrated {len(out_rows) - 1} rows; header deduped + Thumbnail_Asset_Approved_At added.")


if __name__ == "__main__":
    main()
