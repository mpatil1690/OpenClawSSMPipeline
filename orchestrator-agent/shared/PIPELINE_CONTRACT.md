# Pipeline contract — single source of truth

## Fleet law — no loopholes (Mala’s rulebook)

1. **Approved script is immutable** — After **`Script_Approved_At`** is recorded, downstream agents (**Roll**, **publish**, **Felix** for quotes) treat the approved script artifact as **read-only**. A wording change requires a **new** **`content-agent`** revision task and a **fresh** approval timestamp — Orca does **not** “quietly” ask Pen to edit an already-approved file for the same episode.
2. **Thumbnails and B-roll are first-class** — **`roll_execution`** `context` must carry **`thumbnail_asset_path`** (approved cover PNG) and **`video_plan_path`** (scene table with **A vs B** and visual prompts). HeyGen / assembly briefs **must** reference those paths; publish packaging must be able to trace the same assets (see **`HANDOFF_HEYGEN.md`**, **`video-production-agent/AGENTS.md`**).
3. **Heavy generation stays in specialist + cron lanes** — **`gpt-image-1-mini`**, **`heygen`**, Buffer, and similar **run only** in **`thumbnail-generator`**, **`video-production-agent`**, **`publish-agent`**, or **host cron** (`deliver_discord_handoffs.py`, `run_thumbnail_raster_cli.py`, `sync_chronological_queue.py`). **Orca** routes and logs; it does **not** invoke image/video tools.

---

**Canonical stage order (locked):**  
**script → thumbnails (A/B concepts) → raster PNG on disk → Mala approves raster → persona / avatar → video plan → HeyGen execution → finished handoff → publish (optional).**

`pipeline_stage` progression in `tasks.json`:  
`script` → `thumb_ab` → `thumb_raster` → `persona` → `video_plan` → `roll` → `finished` → `publish_package` (optional).

**CSV:** after concept pick, **`Thumbnail_Choice`** is set. After the PNG exists and Mala approves it, Orca records **`Thumbnail_Asset_Approved_At`** (ISO). **Do not** enqueue **`persona`** until **`Thumbnail_Asset_Approved_At`** is set.

## Who invokes whom (triggers)

| Step | Agent | Invoked when |
|------|--------|----------------|
| Queue / cursor | Host `sync_chronological_queue.py` + Orca | Host cron ~5–10m; Orca **`orca-tick-30m`**, **`orca-tick-10m`**, **`orca-daily-kickoff`**. |
| Script | `content-agent` | Orca inserts `write_reel_script` / `pipeline_stage: script` when episode needs script or redo; **same tick** prefer **`sessions_spawn`** to `#content-agent`. |
| Thumbnail concepts (A/B) | `thumbnail-generator` | Orca after `Script_Approved_At` recorded (`task_type: frame_thumbnails`, `pipeline_stage: thumb_ab`). |
| Thumbnail raster (PNG) | `thumbnail-generator` | Orca after **`Thumbnail_Choice`** is non-empty and **`thumb_ab`** is **`succeeded`** (or waived via `task.context.skip_thumb_ab: true`). Writes **`SocialMedia/Thumbnails/<Episode_ID>_<slug>.png`**. |
| Thumb asset approval | Orca + Mala | After raster **`succeeded`**, Orca sends **`APPROVAL:`** / **`needs_approval`** with **absolute path** to the PNG; Mala approves; Orca sets **`Thumbnail_Asset_Approved_At`**. |
| Persona | `visual-asset-selector` | Orca after **`Thumbnail_Asset_Approved_At`** recorded (unless `waive_persona`). |
| Video plan | `video-production-agent` | Orca after persona context + `context.avatar_id` set. |
| HeyGen | `video-production-agent` | Orca after `Video_Plan_Approved_At` recorded. |
| Publish | `publish-agent` | Orca when Mala wants `publish_package` / Buffer; requires `finished_content.md`. |

## Approvals

- Mala **only approves in natural language** (Discord / session / Mission Control button).  
- **Orca** writes **`Script_Approved_At`**, **`Thumbnail_Choice`**, **`Thumbnail_Asset_Approved_At`**, **`Video_Plan_Approved_At`** to CSV and logs **`APPROVAL_RECORDED`** in `digest.md`.  
- **Felix** never replaces Pen/Roll/Frame; he **appends** `APPROVAL_RECEIVED` lines (see **`TICK_FAST.md`**) for Orca to consume.

## Video plan minimum content

See **`video-production-agent/SOUL.md`** — every scene row: **scene id**, **background**, **avatar/look for each spoken line**, **line text**, **delivery notes**, **camera + angle**, **A vs B roll**.

## Packaging

- **`finished_content.md`**: created by **`video-production-agent`** when **`roll_execution`** succeeds (technical handoff). Path: **`./shared/reels/<REEL_SLUG>/finished_content.md`**.  
- **`publish_package/`** titles, hooks, tags, viral checklist, Buffer text: **`publish-agent`**.

## HeyGen checklist file

Fleet-wide doc: **`../shared/HANDOFF_HEYGEN.md`** (from `orchestrator-agent/`, i.e. `workspace/shared/HANDOFF_HEYGEN.md`).

**Host CLI repair (PATH, key, gateway restart):** **`../../video-production-agent/HOST_HEYGEN_CLI_SETUP.md`** (from this file’s directory: `orchestrator-agent/shared/` → workspace root → `video-production-agent/`)
