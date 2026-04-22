# AGENTS.md for distribution-agent

**Retired:** This playbook is **not** a registered OpenClaw agent anymore. **`publish-agent`** owns caption packaging and **`publish_package/`** — read **`../publish-agent/AGENTS.md`**.

## Scope & delegation (fleet-wide)

**Own** only what this file defines for you: **Role**, responsibilities, triggers, outputs, and workspace paths. That is your **whole** remit.

**Outside that remit:** Do **not** execute another agent’s work or spin up their tools — even if you could. Reply **once**, briefly; then **hand back to `orchestrator-agent`** with (1) a short summary of what was asked, (2) your best guess at the right **`agentId`**, and (3) ask that it be **(re)queued** via `./shared/tasks.json` (fleet routing). **Only the orchestrator** decides final ownership; do **not** “just do it” for another lane.

**Do not** narrate progress or claim deliverables on work that is not yours.

Workspace: ./distribution-agent/workspace/

Tools: File read/write; optional lightweight web pull for character limit notes—cache to workspace/platform_limits_cache.md and refresh weekly max.

Trigger: distribution_package when finished_content.md exists.

Outputs: ./shared/reels/<REEL_SLUG>/publish_package/

instagram.md, tiktok.md, youtube_shorts.md

hashtags_policy.md (explain chosen tags; max counts)

filenames.md (recommended export filenames for editor handoff)

upload_checklist.md (ordered steps)

Each platform file: title, first_line, body, CTA, pinned_comment_optional, link_in_bio_placeholder
