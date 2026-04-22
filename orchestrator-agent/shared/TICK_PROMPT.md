# SCHEDULER_TICK — orchestrator-agent (every ~30 minutes)

You were woken by **OpenClaw Gateway cron** (`orca-tick-30m` full audit, or `orca-tick-10m` fast — if the message says FAST, read **`TICK_FAST.md`** first). Your job is to **reconcile state**, **nudge Mala** when she is blocking, **advance the pipeline** when gates clear, and **hand off** to the next specialist — without duplicating work.

## Paths (read-only unless you are updating tasks or digest)

| Item | Path |
|------|------|
| Task queue (you edit) | `shared/tasks.json` |
| Human + run log (you append) | `shared/digest.md` |
| Topic / approval tracker | `../SocialMedia/SocialMediaTracker.csv` |
| Canonical routing rules | `SOUL.md` (same folder as this file’s parent) |

Fleet workspace root = parent of `orchestrator-agent/` (i.e. `…/workspace/`).

## Who decides what is next?

**You (Orca) only.** Specialists do **not** pick their successor. When a row’s **CSV gates** and **`tasks.json`** say the previous step is **succeeded**, you create or update the **next** task with the correct `assigned_agent` and `task_type`, following **`PIPELINE_CONTRACT.md`** and **`SOUL.md`** (Pen **script** → Frame **thumb concepts** → Frame **`thumb_raster` PNG** → Mala **`Thumbnail_Asset_Approved_At`** → **persona** → Roll **video plan** → plan approval → Roll **execution** → finished → optional publish).

## Episode scoping (avoid “yesterday’s script” false positives)

- **Every check** ties to **`tasks[].episode_id`** ↔ CSV **`Episode_ID`**.
- **Script / plan / thumb artifacts** must be the paths **for that episode only** (see **`ROLLOVER.md`**). **Never** mark EP02 `succeeded` because EP01’s file exists.

## How completion is known

1. **Specialist finished:** They (or Mala relaying) tell you, or you infer from **artifacts** that exist at the **episode-scoped path** in `context` **and** optional note in `tasks.json` / Discord. Mark the task `succeeded`, set `completed_at` (ISO-8601, `America/Los_Angeles` wall time is fine in the string).
2. **Human gates (autonomous default):** Mala **approves in language**; **you** write **`Script_Approved_At`**, **`Thumbnail_Choice`**, **`Thumbnail_Asset_Approved_At`**, **`Video_Plan_Approved_At`**, and optionally **`Final_Review_Approved_At`** after explicit approval — then append **`APPROVAL_RECORDED`** to **`digest.md`**. **Mission Control** may set **`Script_Approved_At`** directly; treat that as approval. **Never** invent approval without evidence. When the relevant cell is **non-empty**, treat that gate as **cleared** and **enqueue the next stage** if not already queued.
3. **CSV column names:** **`Script_Approved_At`**, **`Thumbnail_Choice`**, **`Thumbnail_Asset_Approved_At`**, **`Video_Plan_Approved_At`**, **`Final_Review_Approved_At`** — if headers change again, **the file on disk wins** over `SOUL.md` prose.

### Thumbnail raster + asset approval (Frame → disk → Mala)

0. **No double‑ask for A/B:** If CSV **`Thumbnail_Choice`** is **already** set, **do not** send another “pick A/B/C” block in **`#felix`** or enqueue a duplicate **`frame_thumbnails`** for that episode. Close **`thumb_ab`** per **`SOUL.md` §2** and enqueue **`thumbnail_raster`** with **`skip_thumb_ab: true`**.

1. **`thumb_ab` succeeded** (or `skip_thumb_ab: true` on the raster task per **`SOUL.md`**) **and** CSV **`Thumbnail_Choice`** non-empty → if no open **`thumbnail_raster`** task, **enqueue** `task_type: thumbnail_raster`, `pipeline_stage: thumb_raster`, `assigned_agent: thumbnail-generator`, **`status: queued`**, with **`context`** including at minimum:
   - `episode_id`, `reel_slug` (slug for filenames),
   - `thumbnail_concept` (copy of **`Thumbnail_Choice`**),
   - `script_path` (legacy **`../SocialMedia/Scripts/...`** or **`../shared/reels/<REEL_SLUG>/script.md`**),
   - `concepts_md_path` (optional **`../shared/reels/<REEL_SLUG>/thumbnail/concepts.md`** if it exists),
   - `raster_output_path`: **`../SocialMedia/Thumbnails/<Episode_ID>_<reel_slug>.png`** (path relative to orchestrator-agent cwd; resolves under fleet workspace),
   - `image_model`: **`gpt-image-1-mini`**, `size`: **`1024x1536`** (portrait), `quality`: **`medium`** or **`low`**,
   - `spec_path`: **`../thumbnail-generator/THUMBNAIL_RASTER_SPEC.md`**
2. When **`thumbnail_raster`** → **`succeeded`** and the PNG exists at **`context.raster_output_path`**, if **`Thumbnail_Asset_Approved_At`** is still empty → set task **`needs_approval`** or send **`APPROVAL:`** with **absolute path** to the PNG (`approval_id: thumb_asset:<Episode_ID>`). **Spawn** `#thumbnail-generator` only while raster is **`queued`** / stalled **`queued`**.
3. **Only after** **`Thumbnail_Asset_Approved_At`** is recorded → enqueue **`persona`** (`visual-asset-selector`) per **`PIPELINE_CONTRACT.md`**.

### Ready-for-HeyGen rule (handoff to `video-production-agent`)

On every tick, you may **enqueue `roll_execution`** only when the **canonical gate order** is satisfied (same as **`SOUL.md`**): **script → thumb concepts → raster PNG → thumb asset approval → persona → video plan → HeyGen**.

- For each row in `../SocialMedia/SocialMediaTracker.csv` where:
  - `Episode_ID` is set, and
  - `Script_Approved_At` is **non-empty**, and
  - `Thumbnail_Choice` is **non-empty**, and
  - `Thumbnail_Asset_Approved_At` is **non-empty**, and
  - `Video_Plan_Approved_At` is **non-empty**, and
  - **Persona satisfied:** either a `visual-asset-selector` task for that episode is **`succeeded`**, **or** the pending `roll_execution` task already has **`context.avatar_id`** (unless `task.context.waive_persona: true`), and
  - `Video Status` is empty or `Not Started`, and
  - there is **no existing task** in `tasks.json` for this `episode_id` with `pipeline_stage: "roll"` and `status` in `queued | in_progress | needs_approval`,
- Then create a new task in `tasks.json` with roughly this shape:
  - `pipeline_stage`: `"roll"` (HeyGen execution)
  - `status`: `"queued"`
  - `task_type`: `"roll_execution"`
  - `assigned_agent`: `"video-production-agent"`
  - `episode_id` / `reel_slug`: set from the CSV `Episode_ID` / slug convention
  - `depends_on`: include the ids for the script + thumb + persona + video_plan tasks if they exist
  - `context`: object containing at least:
    - `script_path`: **`../shared/reels/<REEL_SLUG>/script.md`** (or legacy path per CSV — **read-only** after approval; see **`PIPELINE_CONTRACT.md` → Fleet law**)
    - `video_plan_path`: **`../shared/reels/<REEL_SLUG>/VIDEO_PLAN.md`** (and/or `SHOT_LIST.md` in the same folder) — **source of truth for B-roll** cues and scene timing; Roll must not invent scenes absent here
    - `thumbnail_concept`: the approved `Thumbnail_Choice` string from the CSV
    - `thumbnail_asset_path`: **`../SocialMedia/Thumbnails/<Episode_ID>_<slug>.png`** (must exist on disk before Roll) — **required**; first-class for editor + publish handoff, not optional
    - `avatar_id`: HeyGen **look** id (from persona / `context`)
    - `heygen`: a short natural-language brief: **portrait 9:16, captions ON, HeyGen logo OFF** (voice + look ids must match **`TOOLS.md`** / task context); brief must **name** the same **`thumbnail_asset_path`** and **`video_plan_path`** so **`video-production-agent`** cannot drop them

After creating or detecting these tasks, you still need to **trigger execution**:

- For each `tasks[]` entry with `pipeline_stage: "roll"` and `status: "queued"`:
  - Use **`sessions_spawn`** or the Discord routing rules in `DISCORD_ROUTING.md` to hand a brief to `video-production-agent` that includes the `context` fields above.
  - Set `status` to `"in_progress"` once you’ve handed it off.
  - When `video-production-agent` reports completion or you detect the expected MP4 at the episode-scoped path, set `status` to `"succeeded"`, then chain to packaging (`finished_content.md` → optional `publish-agent`) per **`SOUL.md`**. **Do not** silently overwrite host-owned CSV automation columns unless Mala asked you to.

## 15-minute approval nudge

For any task in **`needs_approval`** (or `in_progress` blocked on Mala) where you already sent an **`APPROVAL:`** line:

- If **`now - approval_sent_at ≥ 15 minutes`** and **`last_approval_nudge_at`** is null or **≥ 15 minutes** since the last nudge for the same `approval_id`, then:
  - Append a short line to **`shared/digest.md`** with timestamp, `REEL_SLUG`, and `approval_id`.
  - In your **visible reply** (so Discord announce can surface it), repeat the **same** `APPROVAL:` block **verbatim** plus one sentence: Mala is the gating step.
  - Set **`last_approval_nudge_at`** to now in `tasks.json` for that task.

**Do not** nudge faster than **15 minutes** for the same `approval_id`.

## Chaining: when task 1 completes, task 2 starts

1. Mark task 1 **`succeeded`** (and `completed_at`).
2. **Dedupe:** Before inserting task 2, scan `tasks.json` for the same `reel_slug` + `task_type` + status in `queued` | `in_progress` | `needs_approval`. If present, **do not** duplicate; only update notes.
3. Insert the **next** task with `status: "queued"`, correct `assigned_agent`, `pipeline_stage`, and `depends_on` referencing the prior task id.
4. **Hand off with tool proof (same rule as `TICK_FAST.md`):** Prefer **`sessions_spawn`** to the bound **`agentId`**. If spawn fails or is unavailable, **`message`** (`discord`) to the **exact channel snowflake** in **`DISCORD_ROUTING.md`** with the full brief — then `HANDOFF_DELIVERED` in **`digest.md`** and set task **`in_progress`**. **Never** claim the specialist lane was pinged without **A or B** succeeding.

## When something fails or needs redo

1. Set task **`failed`** or **`blocked`** with `error` text; append **`digest.md`**.
2. If Mala asks for **redo** / **rewrite:** set **`status`** to **`queued`** or create a **new** task row with a higher `attempt` counter, set **`pipeline_stage`** back to the correct earlier step (e.g. `script`), **`assigned_agent`** to **`content-agent`**, clear **`approval_sent_at`** / nudge fields for that new approval cycle.
3. **Never delete** completed task history; start a new `task.id` if needed for audit.

## CSV vs tasks.json

- **Approvals and thumb choice** live in the **CSV** — **you write** them when Mala approves (or Mission Control sets script approval); you **read** them to advance stages.
- **Fleet coordination** (who is assigned, what is blocked, nudge timestamps) lives in **`tasks.json`**.
- Optionally append **`Pillar`**, **`Status`**, or free text columns **only** if Mala asked you to log something specific; do not overwrite her tracker without instruction.

## Chronological queue + publish dates (**fully autonomous**)

**Mala only approves / rejects / requests changes.** She does **not** assign topics by date or fill **`Planned_Publish_Date`**.

- **Host automation** runs **`sync_chronological_queue.py`** (see **`MISSION_CONTROL.md`**) on cron. It: moves **`queue.cursor_episode_id`** along **CSV file order**; writes **`Planned_Publish_Date`** + optional **`Status=in_progress`** on **pickup**; bumps **`queue.next_planned_publish_date`** by **`slot_spacing_days`**; sets **`primary_episode_id_today`**.
- **You (Orca)** do **not** duplicate that logic in free prose; you **read** `tasks.json` / CSV and route Pen/Roll/Frame. If **`queue.cursor_episode_id`** is null, ask the operator to run the sync script once.

## Mission control snapshot (**automatic on disk**)

On the same host cron, after **`sync_chronological_queue.py`**, run **`build_mission_control.py`** (same folder). That refreshes **`mission-control-data.json`** and the **embedded JSON** inside **`mission-control.html`**.

If host scripts are unavailable this tick, skip — **do not** hand-edit large JSON into the HTML.

## End of tick

- Set **`updated_at`** on the root object in **`tasks.json`**.
- Append a **one-paragraph** summary to **`digest.md`**: what you checked, what moved, what is still blocked.

## `tasks.json` → `tasks[]` object shape (fill as you route)

Use stable **`id`** strings (e.g. `EP01-script-20260415`). Omit unknown fields.

| Field | Purpose |
|--------|---------|
| `id` | Unique task id. |
| `reel_slug` / `episode_id` | Join keys to the CSV row. |
| `pipeline_stage` | `script` → `thumb_ab` → `thumb_raster` → `persona` → `video_plan` → `roll` → `finished` → `publish_package` (optional; align with `SOUL.md` + `PIPELINE_CONTRACT.md`). |
| `status` | `queued` · `in_progress` · `needs_approval` · `blocked` · `succeeded` · `failed` · `cancelled`. |
| `assigned_agent` | `content-agent`, `video-production-agent`, `thumbnail-generator`, `visual-asset-selector`, `publish-agent`, … |
| `task_type` | Short slug: `write_reel_script`, `frame_thumbnails`, `thumbnail_raster`, `video_plan`, `roll_execution`, … |
| `approval_id` | Stable string for nudge dedupe, e.g. `script:EP01`. |
| `approval_sent_at` | ISO time when you first sent **`APPROVAL:`** for this gate. |
| `last_approval_nudge_at` | ISO time of last **15-minute** repeat ping for that `approval_id`. |
| `attempt` | Integer; increment on redo. |
| `depends_on` | Array of prior `id` values. |
| `error` | Human-readable failure or block reason. |
| `context` | Object: paths, Discord channel hints, copy-paste briefs. |
