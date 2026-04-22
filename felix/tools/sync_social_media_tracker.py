#!/usr/bin/env python3
"""
Copy the canonical SocialMediaTracker.csv into Felix's sandbox tree.

Why:
  Felix is sandboxed to /Users/Mala/.openclaw/workspace/felix and cannot read
  sibling paths like /Users/Mala/.openclaw/workspace/SocialMedia/...

Usage:
  python3 tools/sync_social_media_tracker.py
  python3 tools/sync_social_media_tracker.py --src /path/to/SocialMediaTracker.csv
  python3 tools/sync_social_media_tracker.py --dst SocialMedia/SocialMediaTracker.csv
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path


def main() -> None:
    felix_root = Path(__file__).resolve().parents[1]
    default_src = felix_root.parent / "SocialMedia" / "SocialMediaTracker.csv"
    default_dst = felix_root / "SocialMedia" / "SocialMediaTracker.csv"

    p = argparse.ArgumentParser(description="Sync SocialMediaTracker.csv into Felix sandbox.")
    p.add_argument("--src", type=Path, default=default_src, help="Canonical tracker CSV path.")
    p.add_argument(
        "--dst",
        type=Path,
        default=default_dst,
        help="Destination path under Felix root (recommended).",
    )
    args = p.parse_args()

    src = args.src.expanduser().resolve()
    dst = args.dst
    if not dst.is_absolute():
        dst = (felix_root / dst).resolve()

    # Safety: dst must stay under Felix root.
    try:
        dst.relative_to(felix_root)
    except ValueError as e:
        raise SystemExit(f"Refusing to write outside Felix root: {dst}") from e

    if not src.is_file():
        raise SystemExit(f"Source tracker not found: {src}")

    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    print(f"Synced tracker into Felix sandbox:\n  src: {src}\n  dst: {dst}")


if __name__ == "__main__":
    main()

