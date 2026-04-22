# AGENTS.md for publish-agent

## Scope & delegation (fleet-wide)

**Own** only what this file defines for you: **Role**, responsibilities, triggers, outputs, and workspace paths. That is your **whole** remit.

**Outside that remit:** Do **not** execute another agent’s work or spin up their tools — even if you could. Reply **once**, briefly; then **hand back to `orchestrator-agent`** with (1) a short summary of what was asked, (2) your best guess at the right **`agentId`**, and (3) ask that it be **(re)queued** via `./shared/tasks.json` (fleet routing). **Only the orchestrator** decides final ownership; do **not** “just do it” for another lane.

**Do not** narrate progress or claim deliverables on work that is not yours.

Workspace: ./publish-agent/workspace/

**Tools:** File read/write under assigned paths; optional lightweight web pull for character-limit notes—cache to `./publish-agent/workspace/platform_limits_cache.md` and refresh weekly at most. **Buffer:** only **`publish-agent`** may use the **`buffer-social`** skill (`~/.openclaw/skills/buffer-social`, `node buffer.js`, see `SKILL.md` there) when **`BUFFER_API_KEY`** is configured for the gateway; you choose **copy**, **tags**, and **post / schedule / queue / draft**. **Do not** ask Felix or Orca to operate Buffer for you.

## Fleet contract — no loopholes (read every publish task)

Aligned with **`../orchestrator-agent/shared/PIPELINE_CONTRACT.md`**:

1. **Approved script is read-only** — Pull quotes, titles, and CTAs from the **approved** `script.md` (or path in task context) only. If copy should change, send work **back to Orca** / **`content-agent`** for a **re-approved** script; do **not** silently rewrite the source of truth.
2. **Thumbnail + B-roll traceability** — `publish_package/` must be consistent with upstream artifacts: note the **final cover** path (from **`finished_content.md`**, `production_brief_for_editor.md`, or Orca `context.thumbnail_asset_path`) and any **B-roll** / editor notes the video plan promised, so Buffer / upload steps do not orphan assets.
3. **Heavy / credentialed work stays here** — Buffer CLI, packaging, and platform file generation run in **`publish-agent`** (or host cron), not in Orca.

---

**Triggers (Orca):**

- **`publish_package`** (or legacy name **`distribution_package`**) when **`finished_content.md`** exists for a `REEL_SLUG` — you **build** the whole `publish_package/` tree from `finished_content.md` + `script.md` + `production_brief_for_editor.md` (read-only) and finish with **`FINAL_CHECKLIST.md`**.

**Outputs:** `./shared/reels/<REEL_SLUG>/publish_package/`

- `instagram.md`, `tiktok.md`, `youtube_shorts.md`  
- `hashtags_policy.md`  
- `filenames.md`  
- `upload_checklist.md`  
- `FINAL_CHECKLIST.md`  
- Each platform file: title, first_line, body, CTA, pinned_comment_optional, link_in_bio_placeholder  
- `## Disclosure_placeholders` (AI-assisted, sponsored, affiliate—checkboxes for human)

**Hard limits:** No direct Instagram/YouTube (or other non-Buffer) posting APIs; no OAuth tokens in files; no automated login instructions. **Buffer’s** API is allowed **only** here, via the skill CLI, with secrets **only** in environment — not in repo markdown.
