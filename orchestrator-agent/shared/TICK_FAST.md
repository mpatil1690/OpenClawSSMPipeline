# SCHEDULER_TICK_FAST — orchestrator-agent (~every 10 minutes)

You were woken by **`orca-tick-10m`**. This is a **narrow, latency-cutting pass** — **not** a substitute for the full **`orca-tick-30m`** audit.

## Read first

1. **`shared/TICK_PROMPT.md`** (shared rules: paths, dedupe, shapes) — skim **CSV vs tasks.json** + **Chaining**.  
2. This file — execute **only** the bullets below.

## Scope (do these; then stop)

0. **Thumbnails are not rendered here** — `orca-tick-10m` never calls the image API. **`thumbnail_raster`** pixels are produced by a **`thumbnail-generator`** session (tools) **or** host cron running **`shared/run_thumbnail_raster_cli.py`**. Discord **`[FLEET HANDOFF]`** is notice + context, not automatic PNG delivery.

1. **`APPROVAL_RECEIVED` lines in `digest.md`**  
   Scan the last **~40 lines** for lines starting with:  
   `APPROVAL_RECEIVED gate=`  
   Fields (pipe-separated or key=value): `gate` (`script` | `thumb` | `thumb_asset` | `video_plan`), `episode` (Episode_ID), `evidence="..."`  
   - `thumb` → CSV **`Thumbnail_Choice`** (concept A/B pick).  
   - `thumb_asset` → CSV **`Thumbnail_Asset_Approved_At`** (final PNG on disk approved).
   For each **new** line not yet mirrored by a matching **`APPROVAL_RECORDED`** line above it: **write the CSV cell** per **`orchestrator-agent/SOUL.md`**, then append **`APPROVAL_RECORDED`** with the same evidence.

2. **Deliver queued specialist work (mandatory tool proof)**  
   For each `queued` task whose `assigned_agent` is one of **`content-agent`**, **`thumbnail-generator`**, **`visual-asset-selector`**, **`video-production-agent`**, **`publish-agent`**, and there is **no** `in_progress` duplicate for the same `reel_slug` + `task_type`:

   - **Step A —** Call **`sessions_spawn`** with `agentId` = `assigned_agent` and an initial user message that includes **`tasks[].id`**, **`episode_id`**, **`task_type`**, **`pipeline_stage`**, and the full **`context`** (paths + brief).  
   - **Step B (fallback — same turn if A fails or is unavailable):** Use the **`message`** tool per **`~/.openclaw/skills/discord/SKILL.md`**: `channel: "discord"`, `action: "send"`, `to: "channel:<SNOWFLAKE>"`, body = the same brief. **Channel ids** (guild `1494489897992585346`):  
     - `thumbnail-generator` → **`1494767090731712716`** (`#thumbnail-generator`)  
     - `content-agent` → **`1494766986243346511`**  
     - `video-production-agent` → **`1494890655065833502`**  
     - `visual-asset-selector` → **`1494890814218698783`**  
     - `publish-agent` → **`1494766875744407684`** (see **`DISCORD_ROUTING.md`** for alts)  
   - **Step C —** After **A or B succeeds**, append **`digest.md`**: `HANDOFF_DELIVERED task=<id> agent=<assigned_agent> via=sessions_spawn|discord_message at=<ISO>`. Then set the task **`status`** to **`in_progress`** and set **`context.handoff_via`** accordingly.  
   - **Forbidden:** Ending the tick claiming the specialist “was notified” or “will pick up” **without** a successful **`sessions_spawn`** or **`message`** tool result for that task.

3. **HeyGen poll nudge**  
   If any `roll_execution` is `in_progress`, has `context.video_id`, and **`tasks.json` note** or **`digest.md`** shows **no Roll update** for that `video_id` in **≥15 minutes**, append **`digest.md`** and ping **`#video-production`** once per `video_id` (dedupe with `last_poll_nudge_video_id` on the task if you add that field).

4. **Skip heavy work**  
   If a full **`orca-tick-30m`** run completed **< 8 minutes** ago (check `digest.md` / task notes if tracked), **only** do items **1–3** above (item **0** is context only).

## Felix line format (copy-paste contract)

When Mala approves in `#felix`, **Felix** appends **exactly one line** to **`orchestrator-agent/shared/digest.md`**:

```text
APPROVAL_RECEIVED gate=script episode=EP02 evidence="approved — ship it"
```

Use `gate=thumb` after **concept** pick verbal, `gate=thumb_asset` after Mala confirms the **raster PNG**, `gate=video_plan` after plan verbal.
