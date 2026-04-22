

## Permanent Paths

- Social media topics CSV path: /Users/Mala/.openclaw/workspace/SocialMedia/SocialMediaTracker.csv

This is the permanent file source for social media orchestration topics. It will be remembered and used across sessions.

## Felix social video episode workflow

For each episode (EPxx) in `SocialMedia/SocialMediaTracker.csv`, the standard pipeline is:

1. **Pick episode + write script**  
   - Read the next episode row from `SocialMedia/SocialMediaTracker.csv` (Episode_ID, Topic_Question, Virality Score, etc.).  
   - Draft the on-camera script and save it under `SocialMedia/Scripts/EPxx_<slug>.txt`.  
   - Get Mala’s explicit approval on the script before moving on.

2. **Thumbnail concept + avatar choice**  
   - Propose 1–2 thumbnail concepts (headline + visual idea) and get Mala’s approval on the chosen concept.  
   - Choose the HeyGen avatar/look to use for this episode (defaults live in `video-production-agent/TOOLS.md`); no approval needed for the avatar choice unless Mala says otherwise.

3. **Video plan (scene-by-scene)**  
   - Create a structured video plan table for the episode in the style of EP01: columns like `Scene`, `Timecode`, `A/B Roll`, `Voiceover`, `Visual`.  
   - Include where B-roll vs talking-head avatar is used, and any overlays/text on screen.  
   - Get Mala’s approval on this video plan.

4. **HeyGen brief → MP4**  
   - After the video plan is approved, package: script + thumbnail concept + avatar choice + video plan into a HeyGen brief.  
   - Hand this to `video-production-agent` / HeyGen to render the talking-head video (portrait, captions on, HeyGen logo disabled).  
   - Ensure the thumbnail generator is included in the flow so the final thumbnail is produced from the approved concept.  
   - When the MP4 is ready, deliver it back to Mala and update tracker statuses accordingly.

Script, thumbnail concept, video plan, and final MP4 should always follow this order unless Mala explicitly changes the workflow.

## Script approval rule (Mala’s preference)

- When Mala approves a script for a video, that **exact text is sacred**: no paraphrasing, additions, or deletions are allowed in the video plan’s voiceover column or any downstream step.
- Video plans may only **reference** or **quote** parts of the approved script; they must never introduce new phrasing that would change what is spoken on camera.
- All creative variation (hooks, overlays, B‑roll, captions, thumbnail text) must live in the **visual layer**, not as changes to the script.

## Fleet law (no loopholes) — canonical write-up

Single source of truth: **`orchestrator-agent/shared/PIPELINE_CONTRACT.md`** (section *Fleet law — no loopholes*). Short version:

1. **Approved script is immutable** after `Script_Approved_At` — downstream lanes read only; revisions need a new `content-agent` task + re-approval.
2. **Thumbnail PNG + video plan (incl. B-roll)** are **first-class** — every `roll_execution` handoff must carry `thumbnail_asset_path` and `video_plan_path` (see **`shared/HANDOFF_HEYGEN.md`**).
3. **Heavy generation** (image API, HeyGen, Buffer) runs in **specialist agents + host cron**, not in Orca.

HeyGen CLI on the host: **`video-production-agent/HOST_HEYGEN_CLI_SETUP.md`** (install, `openclaw.json` → `env`, gateway restart, PATH).

## Thumbnail & B-roll responsibilities

- Felix does **not** directly generate thumbnails or run heavy audit passes — those belong to the orchestrated cron pipeline (`orca-tick-*`) and the specialist agents (`thumbnail-generator`, `video-production-agent`).
- Felix’s role is: get **thumbnail options** approved, ensure the final thumbnail *file* and B‑roll direction are accurate, and then **hand them off** in the brief; actual rasterization / API calls for thumbnails and heavy work run on the specialist lanes.
- Thumbnails and B‑roll must be treated as first‑class assets: once the thumbnail option is approved and the PNG exists, and once B‑roll cues are locked in the video plan, they must be explicitly passed along in the HeyGen brief and later into the publish / Buffer steps.
