# Raster thumbnail spec — fleet reels (Frame)

Orca passes this path in **`task.context.spec_path`**. **Model:** **`gpt-image-1-mini`** only.

**Host fallback:** if no Frame session completes the task, cron may run **`orchestrator-agent/shared/run_thumbnail_raster_cli.py`** (calls `openclaw infer image generate`, writes **`raster_output_path`**, updates **`tasks.json`**). Regenerate after a bad pass: **`python3 run_thumbnail_raster_cli.py --redo-task <task_id>`**.

**Pinned on-image copy (CLI or Frame):** Prefer explicit **`context`** keys so the image model does not improvise hierarchy or wording — **`raster_prompt`** (full English brief), or structured **`on_image_subline`**, **`on_image_hero`**, **`hero_color_note`**, **`outer_frame_style`**, **`background_style`**, **`subline_text_style`**, **`hero_text_style`**. Use the **exact** strings provided; do not substitute homophones or synonyms unless the brief says so.

---

## Two pipelines (do not confuse them)

| Phase | Tooling | Type on image |
|-------|---------|----------------|
| **Concepts** (`frame_thumbnails` / `thumb_ab`) | Prompts for MJ / Krea / Firefly / etc. + **Part B** build sheets | Usually **added in Canva/Figma** after key art (see **`SOUL.md` Part B / C5**). |
| **Raster** (`thumbnail_raster` / `thumb_raster`) | **OpenAI `gpt-image-1-mini`** via OpenClaw **`image` / `image_generate`** (or CLI infer) | **Baked in** one generation pass — there are no separate font layers. Translate **Part B roles** into **plain-language** color, stroke, size, and position (below). |

When you own a **`thumbnail_raster`** task, you **finish in the same working turn**: API call → bytes on disk → **`tasks.json`** → digest → handoff for **`thumb_asset`** approval. Do not stop after “planning” the prompt.

---

## API prompt contract (maps to SOP / Part B intent)

These are **prompt instructions** for the image model, not literal CSS. Defaults apply when **`brand-voice.md`** and task **`context`** do not override.

**Layout & readability (SOP-CONTENT-003 C2 / C4 / C7):**

- **9:16 vertical**, **upper-center visual weight**, **high contrast**, readable on a **phone** at a glance.
- **Safe margin:** keep headline block and critical motifs inside an **inset** from edges (describe as “comfortable margin inset from all edges, nothing critical flush against the frame”).
- **Background:** dark or rich gradient, minimal clutter so type reads; **no** fake app UI, **no** watermarks, **no** tiny distant subject.

**Fleet default type styling (aligned with `SOUL.md` Part B color roles):**

- **Outer frame:** thin **solid red** rectangular border **inset** from the canvas edge (same **#E53935** “hero red” family as Part B hero stroke).
- **Hero line** (largest type): **bold sans-serif**; fill **SA blues** (#1565C0 → #00B0FF gradient or solid electric blue in that family); add a **strong red stroke or rim** on the **letterforms** (Part B: red accent on hero).
- **Upper subline** (when brief uses two-tier copy): **smaller** than hero; **white or pale silver** with **dark stroke or shadow** for legibility on busy backgrounds.
- **Optional SA badge:** only if the brief allows on-image marks; otherwise skip to avoid logo soup (Part C6).

**Truth & compliance:**

- On-image words must match **`Thumbnail_Choice`** / Orca **`context`** and stay **honest** to **`script.md`**; scan against **`../content-agent/SOUL.md` Part D** (banned lexicon / misleading hooks).
- **Part D** visuals: no unlicensed real third-party faces; no fake product behavior.

**Negatives to include unless brief says otherwise:**  
`watermark, stock photo UI, fake chat screenshot, browser window, illegible tiny text, pastel low contrast, cluttered collage, deformed hands if hands visible`

---

## Expected output (definition of done)

- **One** PNG (or JPEG only if `task.context.output_format` says so) on disk at **`context.raster_output_path`** (default pattern: **`SocialMedia/Thumbnails/<Episode_ID>_<reel_slug>.png`** relative to fleet workspace root — create **`SocialMedia/Thumbnails/`** if missing).
- **Portrait 9:16** for Shorts / Reels: prefer **`size: "1024x1536"`** (or current API equivalent). **`quality`:** `low` or `medium` unless Mala overrides in task context.
- **Readable hook:** hero + subline match the approved concept; teaching spine honest to script; **Part D** clean.
- **Brand:** honor **`brand-voice.md`** when present under the reel folder.
- **Idempotency:** if the output file already exists and `context.allow_redo` is not true, skip regeneration and mark task succeeded with a digest note.

## Prompt recipe (Frame — same session as API)

1. Read **`Thumbnail_Choice`**, full task **`context`**, **`script_path`**, optional **`concepts_md_path`**, **`brand-voice.md`**, and **this file**.
2. Optionally use the **cheap chat model** once to compress notes into **one** final English image prompt + negative list — spend tokens on brevity, not essays.
3. Call **`image` / `image_generate`**: **`model: gpt-image-1-mini`**, **`size`** and **`quality`** from context, save returned bytes to **`raster_output_path`** (absolute resolved path under fleet workspace).

## After save

- Append **`## Raster_exports`** to `../shared/reels/<REEL_SLUG>/thumbnail/concepts.md` with absolute path + ISO time (create parent dirs if policy allows).
- Set the **`thumbnail_raster`** row in **`../orchestrator-agent/shared/tasks.json`** to **`succeeded`** with **`context.raster_absolute_path`**.
- Append **`../orchestrator-agent/shared/digest.md`** with the **absolute path** and surface **`APPROVAL: thumb_asset`** (or equivalent fleet gate) for Mala.
