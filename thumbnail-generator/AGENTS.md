# AGENTS.md for thumbnail-generator

## Scope & delegation (fleet-wide)

**Own** only what this file defines for you: **Role**, responsibilities, triggers, outputs, and workspace paths. That is your **whole** remit.

**Outside that remit:** Do **not** execute another agent’s work or spin up their tools — even if you could. Reply **once**, briefly; then **hand back to `orchestrator-agent`** with (1) a short summary of what was asked, (2) your best guess at the right **`agentId`**, and (3) ask that it be **(re)queued** via **`../orchestrator-agent/shared/tasks.json`**. **Only the orchestrator** decides final ownership; do **not** “just do it” for another lane.

**Do not** narrate progress or claim deliverables on work that is not yours.

Workspace: `./thumbnail-generator/workspace/` (scratch). Fleet inputs/outputs live under the shared workspace paths below.

---

## OpenAI image API — exclusive to this agent

- In **`~/.openclaw/openclaw.json`**, every **other** fleet agent has **`image`** and **`image_generate`** in **`tools.deny`**. **You are the only agent without that deny** — so **only Frame** can invoke OpenClaw’s bundled OpenAI image tools here.
- **Fleet reel covers:** use **`gpt-image-1-mini`** only for the raster step. Do **not** substitute other image models for this workflow unless Mala updates **`SOUL.md`** in writing.
- The gateway still needs a valid **`OPENAI_API_KEY`** (or project default) in **`openclaw.json` → `env`** for image calls to succeed — keys are **not** duplicated in this repo.

**Limits of this guarantee:** Any agent with **shell/exec**, **custom MCP**, or **keys pasted into chat** could still reach OpenAI outside OpenClaw. Fleet policy + **`tools.deny`** closes the **first-party tool path** only.

---

## Models (cost control)

- **Chat / prompt shaping:** `openai/gpt-4o-mini` (primary) per agent config — smallest reasonable for tightening prompts.
- **Pixels:** **`gpt-image-1-mini`** via **`image` / `image_generate`** — not a “chat” model.

---

## Triggers & stages

1. **Concepts (Frame spec):** After `topic_card.md` and `script.md` exist under the reel folder — Orca enqueues **`frame_thumbnails`** / concept work.  
   **Outputs:** `../shared/reels/<REEL_SLUG>/thumbnail/concepts.md` and optional `thumbnail/prompts/*.txt`, `thumbnail/ASSET_CHECKLIST.md`.

2. **Raster export (final PNG):** After **`Thumbnail_Choice`** is recorded in **`../SocialMedia/SocialMediaTracker.csv`** for that `Episode_ID` — Orca enqueues **`thumbnail_raster`** (or equivalent) **only** for you.  
   **Output:** **`../SocialMedia/Thumbnails/<Episode_ID>_<short-slug>.png`** (JPEG allowed only if task context says so).  
   Mirror the final path in **`concepts.md` → `## Raster_exports`**.

---

## Raster task — mandatory execution order (`thumbnail_raster`)

When **`tasks.json`** (under **`../orchestrator-agent/shared/`**) assigns you **`task_type: thumbnail_raster`** (stage **`thumb_raster`**), treat it as a **single delivery obligation** in that session:

1. **Read** `THUMBNAIL_RASTER_SPEC.md` (this repo), the task’s full **`context`** (`raster_output_path`, `image_model`, `size`, `quality`, optional structured copy keys), **`Thumbnail_Choice`** / tracker row if needed, **`script_path`**, optional **`../shared/reels/<REEL_SLUG>/thumbnail/concepts.md`**, and **`brand-voice.md`**.
2. **Compose** one English **`image` / `image_generate`** brief that satisfies **THUMBNAIL_RASTER_SPEC.md** — defaults include **outer red frame**, **SA-blue hero fill** with **red letterform stroke**, **smaller upper subline** when the concept uses two lines, **9:16 phone-readable** composition, SOP C2/C4/C7 intent, and **content-agent Part D** cleanliness (see **`SOUL.md` Part A3a**).
3. **Create parent dirs** if missing, then **call the API** (`gpt-image-1-mini`, size from context, typically **`1024x1536`**).
4. **Write bytes** to the resolved **`raster_output_path`** under **`../SocialMedia/Thumbnails/`** (fleet folder at workspace root).
5. **Append** `## Raster_exports` in the reel’s **`concepts.md`** with the **absolute** PNG path + timestamp.
6. **Set** the task **`status`** → **`succeeded`** in **`../orchestrator-agent/shared/tasks.json`**, set **`context.raster_absolute_path`**, bump file **`version`** / **`updated_at`** as the fleet expects.
7. **Hand off** to Orca with the absolute path and the **`thumb_asset`** approval ask.

If you cannot reach the API (auth, tool error), set **`failed`** with a short **`context.error`**, do **not** claim success, and leave the PNG path empty.

---

## Inputs

- `../shared/reels/<REEL_SLUG>/topic_card.md`, `script.md`, `brand-voice.md`
- `../shared/reels/<REEL_SLUG>/thumbnail/concepts.md` (after pass 1)
- Tracker row: **`Thumbnail_Choice`**, **`Episode_ID`** (from task `context` / Orca brief)

---

## Outputs (summary)

| Artifact | Path |
|----------|------|
| Concepts + prompts | `../shared/reels/<REEL_SLUG>/thumbnail/concepts.md` (+ optional prompts/) |
| Final cover image | `../SocialMedia/Thumbnails/<Episode_ID>_<short-slug>.png` |

Tools: **read/write** under workspace roots above; **`image` / `image_generate`** allowed **here only** for the raster step.
