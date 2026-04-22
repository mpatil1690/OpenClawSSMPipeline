#!/usr/bin/env python3
"""
Deterministic thumbnail raster (PNG) for fleet tasks.

Orca ticks and Discord handoffs do NOT call the image API. If no
thumbnail-generator session picks up `thumbnail_raster`, this script does.

Run from host cron every 5–10 minutes (same user/env as openclaw):

  */5 * * * * cd .../orchestrator-agent/shared && \\
    /usr/bin/python3 run_thumbnail_raster_cli.py >> raster_cli.log 2>&1

Requires: `openclaw` on PATH, OpenAI image configured (see thumbnail-generator/AGENTS.md).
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
ORCH = SHARED.parent
TASKS_PATH = SHARED / "tasks.json"
DIGEST_PATH = SHARED / "digest.md"
TZ = ZoneInfo("America/Los_Angeles")


def now_iso() -> str:
    return datetime.now(TZ).replace(microsecond=0).isoformat()


def append_digest(line: str) -> None:
    with open(DIGEST_PATH, "a", encoding="utf-8") as f:
        f.write(line.rstrip("\n") + "\n")


def resolve_path(rel: str) -> Path:
    p = (ORCH / rel.strip()).resolve()
    return p


def _copy_fidelity_guard() -> str:
    return (
        "Use the exact on-image headline strings from the brief; do not rename, shorten, "
        "or misspell proper nouns or product names given there."
    )


def build_image_prompt(ctx: dict) -> str:
    """Build one English prompt. Prefer structured on-image fields over vague concept prose."""
    custom = (ctx.get("raster_prompt") or "").strip()
    if custom:
        return " ".join(
            [
                "YouTube Shorts vertical 9:16 thumbnail design.",
                "NO human faces, NO photographs of people, NO real-person likeness.",
                _copy_fidelity_guard(),
                custom,
            ]
        ).strip()

    hero = (ctx.get("on_image_hero") or "").strip()
    if hero:
        sub = (ctx.get("on_image_subline") or "").strip()
        hero_style = (
            ctx.get("hero_text_style")
            or "Large dominant headline, maximum legibility, strong drop shadow or outer glow so it pops on a busy background."
        )
        sub_style = (
            ctx.get("subline_text_style")
            or "Smaller secondary line above the hero, still crisp and readable."
        )
        frame = (
            ctx.get("outer_frame_style")
            or "A thin solid red rectangular border inset from the outer edge, framing the whole thumbnail like a YouTube cover frame."
        )
        bg = (ctx.get("background_style") or "").strip()
        concept = (ctx.get("thumbnail_concept") or "").strip()
        parts = [
            "YouTube Shorts vertical 9:16 thumbnail with ON-IMAGE typography baked into the artwork (not a separate design step).",
            "NO human faces, NO photographs of people, NO real-person likeness.",
            _copy_fidelity_guard(),
            f"TOP subline ({sub_style}): exactly the words: {sub!r}" if sub else "",
            f"HERO headline ({hero_style}): exactly the words: {hero!r}",
            ctx.get("hero_color_note")
            or "Hero letters: saturated electric or royal blue fill with subtle highlight; must stay clearly blue on screen.",
            frame,
            f"Background / motif: {bg}" if bg else "",
            f"Overall creative direction: {concept}" if concept else "",
            "High contrast, scroll-stopping, no extra random words or watermarks.",
        ]
        return " ".join(p for p in parts if p).strip()

    concept = (ctx.get("thumbnail_concept") or "").strip()
    script_path = ctx.get("script_path")
    script_snip = ""
    if isinstance(script_path, str):
        sp = resolve_path(script_path)
        if sp.is_file():
            raw = sp.read_text(encoding="utf-8", errors="replace")[:1200]
            script_snip = raw.replace("\n", " ").strip()

    # Heuristic: Option C “Elon’s AI?” hook for Grok — concept line often omits the word GROK; key off slug + ELON.
    c_up = concept.upper()
    slug = (ctx.get("reel_slug") or "").strip().lower()
    if "OPTION C" in c_up and "ELON" in c_up and (slug == "what-is-grok" or "GROK" in c_up):
        ctx_hint = {
            "on_image_subline": "ELON'S AI?",
            "on_image_hero": "WHAT IS GROK?",
            "subline_text_style": "Smaller type high in the frame, clearly above the hero, high contrast white or pale silver",
            "hero_text_style": "Much larger than the subline, centered, bold sans-serif, stacked on two lines if needed: WHAT IS / GROK?",
            "hero_color_note": (
                "Hero fill: SA-style blue gradient #1565C0 to #00B0FF (or solid electric blue in that family). "
                "Hero letterforms: strong #E53935-class red outer stroke hugging each letter. Crisp and legible at phone size."
            ),
            "outer_frame_style": (
                "Thin solid #E53935 red rectangular border inset from the outer canvas edges framing the entire thumbnail "
                "(in addition to the red stroke on the hero letters)."
            ),
            "background_style": (
                "Dark cosmic space with stars, subtle orbital curves, faint stylized X motif, "
                "small glowing cyan AI energy core, no faces, no photos"
            ),
            "thumbnail_concept": concept,
        }
        merged = {**ctx_hint, **ctx}
        return build_image_prompt(merged)

    parts = [
        "YouTube Shorts vertical thumbnail, 9:16, bold readable composition with clear on-image text if the creative direction names any words.",
        "NO human faces, NO photographs of people, NO real-person likeness.",
        _copy_fidelity_guard(),
        f"Creative direction: {concept}" if concept else "",
        f"Topic context for mood only (do not invent different headline spellings): {script_snip}" if script_snip else "",
        "Style: high contrast, scroll-stopping, professional social video cover.",
    ]
    return " ".join(p for p in parts if p).strip()


def openai_image_model(ctx: dict) -> str:
    m = (ctx.get("image_model") or "gpt-image-1-mini").strip()
    if "/" in m:
        return m
    return f"openai/{m}"


def run_generate(model: str, prompt: str, out: Path, size: str) -> tuple[bool, str]:
    openclaw = shutil.which("openclaw")
    if not openclaw:
        return False, "openclaw not on PATH"
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        openclaw,
        "infer",
        "image",
        "generate",
        "--model",
        model,
        "--prompt",
        prompt,
        "--output",
        str(out),
        "--size",
        size,
        "--json",
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    tail = (r.stdout or "") + (r.stderr or "")
    if r.returncode != 0:
        return False, f"exit {r.returncode}: {tail[-1200:]}"
    try:
        data = json.loads(r.stdout or "{}")
    except json.JSONDecodeError:
        return True, tail[-400:]
    if not data.get("ok"):
        return False, tail[-800:]
    return True, (data.get("outputs") or [{}])[0].get("path", str(out))


def append_raster_export(concepts_rel: str | None, png: Path) -> None:
    if not concepts_rel:
        return
    cp = resolve_path(concepts_rel)
    cp.parent.mkdir(parents=True, exist_ok=True)
    block = (
        f"\n## Raster_exports\n\n"
        f"- `{now_iso()}` — `{png}` (cli)\n"
    )
    if cp.exists():
        cp.write_text(cp.read_text(encoding="utf-8") + block, encoding="utf-8")
    else:
        cp.write_text("# Thumbnail concepts\n" + block, encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="Print prompt and paths only")
    ap.add_argument("--force", action="store_true", help="Regenerate even if output exists")
    ap.add_argument(
        "--redo-task",
        metavar="TASK_ID",
        help="Regenerate PNG for this thumbnail_raster task even if status is succeeded",
    )
    args = ap.parse_args()

    if not TASKS_PATH.is_file():
        print("missing tasks.json", TASKS_PATH, file=sys.stderr)
        return 2

    data = json.loads(TASKS_PATH.read_text(encoding="utf-8"))
    tasks: list[dict] = data.get("tasks") or []
    changed = False

    redo = (args.redo_task or "").strip()
    for t in tasks:
        if (t.get("task_type") or "") != "thumbnail_raster":
            continue
        if redo and t.get("id") != redo:
            continue
        st = (t.get("status") or "").lower()
        if not redo and st not in ("queued", "in_progress"):
            continue
        ctx = t.get("context")
        if not isinstance(ctx, dict):
            ctx = {}
            t["context"] = ctx
        rel_out = ctx.get("raster_output_path")
        if not isinstance(rel_out, str):
            continue
        out = resolve_path(rel_out)
        allow_redo = bool(ctx.get("allow_redo"))
        force_run = bool(args.force or redo)
        if out.is_file() and not force_run and not allow_redo:
            if st != "succeeded":
                t["status"] = "succeeded"
                t["completed_at"] = now_iso()
                ctx["raster_cli_note"] = "Output already existed; marked succeeded without regenerate."
                changed = True
                append_digest(
                    f"{now_iso()} RASTER_CLI_SKIP_EXISTING task={t.get('id')} path={out}"
                )
            continue

        model = openai_image_model(ctx)
        size = str(ctx.get("size") or "1024x1536")
        ctx_prompt = {**ctx, "reel_slug": t.get("reel_slug") or ctx.get("reel_slug") or ""}
        prompt = build_image_prompt(ctx_prompt)
        if args.dry_run:
            print("task", t.get("id"), "->", out)
            print("model", model, "size", size)
            print("prompt", prompt[:500], "...")
            return 0

        ok, detail = run_generate(model, prompt, out, size)
        ts = now_iso()
        if ok:
            t["status"] = "succeeded"
            t["completed_at"] = ts
            ctx["raster_generated_at"] = ts
            ctx["raster_absolute_path"] = str(out)
            ctx["raster_cli_via"] = "openclaw_infer_image_generate"
            append_raster_export(ctx.get("concepts_md_path"), out)
            changed = True
            tag = "RASTER_CLI_REDO" if redo else "RASTER_CLI_SUCCEEDED"
            append_digest(f"{ts} {tag} task={t.get('id')} path={out} model={model}")
            print("OK", t.get("id"), out)
        else:
            append_digest(f"{ts} RASTER_CLI_FAILED task={t.get('id')} err={detail[:220]}")
            print("FAIL", t.get("id"), detail[:300], file=sys.stderr)

    if changed:
        data["version"] = int(data.get("version") or 1) + 1
        data["updated_at"] = now_iso()
        TASKS_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
