# HeyGen submit — required inputs (Roll / `video-production-agent`)

**You do not need all three CSV approval timestamps on the same wall-clock second.** You need **every dependency below satisfied** before `heygen video-agent create` (or MCP equivalent).

## Required artifacts (episode-scoped paths in `task.context`)

| Item | Typical path | Notes |
|------|----------------|------|
| Approved script | `./shared/reels/<REEL_SLUG>/script.md` (or legacy **`SocialMedia/Scripts/…`** per `task.context`) | VO lines clear; **immutable** after **`Script_Approved_At`** — Roll reads only; changes require a new Pen task + re-approval. |
| Thumbnail direction | `concepts.md` + **`Thumbnail_Choice`** in CSV | Hook + visual tone for planning. |
| Raster cover PNG | **`SocialMedia/Thumbnails/<Episode_ID>_<slug>.png`** + **`Thumbnail_Asset_Approved_At`** in CSV | Written by **`thumbnail-generator`** (`thumbnail_raster`); Mala approves the file before **persona** / **HeyGen**. Pass **`context.thumbnail_asset_path`** (absolute resolved path) on **every** **`roll_execution`** task — **first-class** for packaging and editor continuity, not optional. |
| Avatar / look | `context.avatar_id` (HeyGen **look** id) from **`visual-asset-selector`** | Default fallbacks only if `task.context` explicitly says so. |
| Video plan (includes **B-roll contract**) | `./shared/reels/<REEL_SLUG>/VIDEO_PLAN.md` (+ `SHOT_LIST.md` if split) | Per-scene matrix per **`video-production-agent/SOUL.md`** (**A vs B**, backgrounds, prompts). **`Video_Plan_Approved_At`** must be recorded before execution. **`video-production-agent`** must execute **B-roll** cues from this file (or explicit `context.b_roll_notes`) — **do not invent** B-roll not in the plan. |
| Voice | `voice_id` per `TOOLS.md` / `HEYGEN_DEFAULT_VOICE_ID` | **Mala Patil** default unless brief overrides. |

## Required gates (CSV / tasks)

- **`Script_Approved_At`** — recorded (Orca / Mission Control) before thumbnails.
- **`Thumbnail_Choice`** — recorded before **`thumbnail_raster`**.
- **`Thumbnail_Asset_Approved_At`** — recorded after Mala approves the **PNG on disk**; required before **persona** and before **`roll_execution`**.
- **`Video_Plan_Approved_At`** — recorded before **`roll_execution`** starts HeyGen.

## Thumbnail “layer” vs publish

1. **Pre-production (Frame):** A/B **concepts** lock marketing hook + visual direction **before** `VIDEO_PLAN.md` so Roll can reference them in backgrounds and B-roll prompts.  
2. **Post-render (publish-agent):** Final **platform cover** / filenames / upload checklist / Buffer attachment use **exported stills** or designer exports — see **`publish-agent/SOUL.md`**.

## Monitoring downloads

**Owner:** **`video-production-agent`** — poll HeyGen by `video_id`, download MP4 to canonical path, mark `tasks.json` **`roll_execution`** `succeeded` or `failed`.  
**Orca:** on **`orca-tick-10m`**, if `roll_execution` is `in_progress` with `context.video_id` and **no** Roll update for **>15 minutes**, **one** nudge to `#video-production` per `video_id` (see **`TICK_FAST.md`**).
