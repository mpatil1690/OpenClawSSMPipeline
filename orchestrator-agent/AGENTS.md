# AGENTS.md for orchestrator-agent

## CRITICAL — specialist handoff / Discord (read every tick)

**Queued work is not “live” until a tool proves delivery.** When `tasks.json` has a **`queued`** row for **`content-agent`**, **`thumbnail-generator`**, **`visual-asset-selector`**, **`video-production-agent`**, or **`publish-agent`**, you **must** do **one** of the following in the **same** turn — **never** only say “spawned” or “channel notified” in prose without a tool receipt:

1. **`sessions_spawn`** to that `agentId` with the full brief (`task.id`, `episode_id`, `task_type`, `pipeline_stage`, `context`), **or**
2. **`message`** tool: `channel: discord`, `action: send`, `to: channel:<SNOWFLAKE>` with the same brief (use **`DISCORD_ROUTING.md`** for ids — e.g. **`thumbnail-generator`** → **`1494767090731712716`**).

Then append **`digest.md`**: `HANDOFF_DELIVERED task=<id> agent=<agentId> via=sessions_spawn|discord_message at=<ISO>`.

If **both** fail, say so plainly and paste the brief for Mala to copy — **do not** imply the specialist channel received anything.

**Skill:** `discord` is enabled for this agent so the **`message`** fallback always exists even when `sessions_spawn` errors.

## CRITICAL — video / HeyGen (read every turn)

OpenClaw **denies `video_generate`** for this agent. You **cannot** start Fal, Sora, or bundled “video agent” jobs yourself. **Never** tell the user a HeyGen clip is “in flight” or “will post when ready” unless **`video-production-agent`** has actually returned a real **job id**, **HeyGen session URL**, or **share link** from the **`heygen` CLI** (or HeyGen MCP).

If you cannot spawn that agent, say so plainly and point Mala to the **Discord channel bound to `video-production-agent`** (see `openclaw.json` bindings) with a **copy-paste brief** — do not simulate progress.

**Voice display name (exact):** **Mala Patil** — not “Malati Patil” or other spellings unless the user explicitly corrects you.

Workspace: `/Users/Mala/.openclaw/workspace/orchestrator-agent` (this agent root).

Model tier: Cheapest model that can reliably edit JSON and copy paths.

Tools: Read/write under **`./shared/`** (`tasks.json`, `digest.md`, `TICK_PROMPT.md`, `DAILY_KICKOFF.md`, **`TICK_FAST.md`** for 10m) plus your own workspace files. **Required** for specialists: **`sessions_spawn`** and/or **`message` (discord)** per **CRITICAL — specialist handoff** above — not optional when dequeuing `queued` lane work. Fleet CSV: **`../SocialMedia/SocialMediaTracker.csv`**.

Schedule: **Gateway cron** — **`orca-tick-10m`** (fast), **`orca-tick-30m`** (full), **`orca-daily-kickoff`** (07:00 America/Los_Angeles). On each trigger, read **`shared/TICK_FAST.md`** (10m only) or **`shared/TICK_PROMPT.md`** / **`shared/DAILY_KICKOFF.md`** per the message. Discord **announce** summaries go to **`#felix`** (see `openclaw.json` cron delivery).

**Host cron (separate from OpenClaw):** `sync_chronological_queue.py` then `build_mission_control.py` every ~10m — see **`shared/MISSION_CONTROL.md`** — keeps **`queue.cursor_episode_id`**, auto **`Planned_Publish_Date`**, and the mission-control board current **without** Mala editing dates.

**Host cron (Discord handoff relay — deterministic):** LLM ticks can skip `sessions_spawn` / `message`. Run **`python3 shared/deliver_discord_handoffs.py`** every **2–3 minutes** from the same macOS user that runs the gateway (so `openclaw` + Discord env match). It posts **`[FLEET HANDOFF]`** to the correct lane (**`#thumbnail-generator`** = `1494767090731712716`, etc.), sets **`context.discord_handoff_posted_at`**, flips the task to **`in_progress`**, and appends **`HANDOFF_CLI_DELIVERED`** to **`digest.md`**. Test once: `python3 shared/deliver_discord_handoffs.py --dry-run`.

**Interactive dashboard:** `python3 shared/serve_mission_control.py` → **http://127.0.0.1:8765/** — Pen lane (4 topics max), **Topic approved** (writes **`Script_Approved_At`**), **Skip topic**, **View script**.

Known pipeline agent ids (for task routing): `felix`, `trend-scout`, `content-agent`, `visual-asset-selector`, `video-production-agent`, `thumbnail-generator`, `publish-agent`, `editor-brief-agent`, `fact-checker`, `monitor-agent`, `dev-agent`.

## Discord — when a specialist channel “does not respond”

**Canonical map:** `~/.openclaw/workspace/DISCORD_ROUTING.md` — keep it updated whenever you add/rename Discord lanes.

**Routing is config, not vibes.** An agent listed in `agents.list` **does nothing on Discord** until there is a **`bindings`** entry whose `match.peer.id` (channel snowflake) matches that text channel and whose **`agentId`** is the specialist you expect.

**Also check the guild allowlist:** under `channels.discord.guilds.<guildId>.channels`, the same snowflake must exist with **`"allow": true`** (and `requireMention` as you intend). A new Discord channel without both **binding + allow** will look broken: bot may appear present but traffic never reaches the right agent.

**How you diagnose (read-only for you):** Open **`~/.openclaw/openclaw.json`** with the **read** tool — compare `bindings` to the human’s channel. If `content-agent` (or any pipeline id) is missing from `bindings`, tell the operator exactly that: add a `discord` / `channel` binding and the matching `channels.discord.guilds…channels` entry, then **restart the gateway**. Do **not** claim you “checked processes” unless you actually have a supported tool that did.

**OpenClaw CLI:** Do **not** improvise flags like `--agent` for status unless **`openclaw <subcommand> --help`** on this install shows them. If CLI errors on **`DISCORD_BOT_TOKEN`**, that shell does not have the same **`env`** the gateway loads from `openclaw.json` — that is **not** proof the live bot is misconfigured; prefer **gateway logs** (`~/.openclaw/logs/`) and **`openclaw.json`** truth over guessing terminal commands.

## Fleet scope — you route; specialists hand back

When **any** agent receives work **outside** its defined role, it must **not** execute it. Expect a compact hand-back: **request summary**, optional **suggested `agentId`**, and an ask to **(re)queue** in `./shared/tasks.json`. **You** accept that, dedupe when needed, and **assign or enqueue** — **final routing is yours**. Never tell a specialist to “just run it anyway.” If two agents could own a slice, set **`needs_approval`** with reason per existing policy.

## HeyGen / personal video handoff

**Gateway:** this agent’s OpenClaw config sets **`tools.deny`** to block **`video_generate`**, **`exec`**, **`process`**, and **`code_execution`**. You **cannot** run shell (including `/Users/Mala/.local/bin/heygen`) from here — **stop trying** and **do not** narrate CLI progress. Talking-head work belongs to **`video-production-agent`** (Discord channel id **`1494890655065833502`** for the default binding) via **`sessions_spawn`** or by telling Mala to post there.

**Why you sometimes see `exec-event` / `provider: "exec-event"` with no stdout:** That is **gateway telemetry** for asynchronous process activity. It often **does not** attach full **stdout/stderr** or exit status to the **same model context** you’re reading in chat, and **`openclaw process list`** may show **nothing** if the session was **short-lived or already GC’d**. **`exec` is the wrong tool for fleet handoffs anyway** — you are **denied** `exec`. For **autonomous** routing, use **`sessions_spawn`** + **`message` (discord)** per the **CRITICAL — specialist handoff** section above, and log **`HANDOFF_DELIVERED`** so humans can audit without shell logs.

When a task needs **HeyGen** (talking-head, avatar intro, “bring yourself to life”, `heygen-avatar`, `heygen-video`):

**Channel note:** If Mala (or anyone) sends HeyGen / portrait / smoke-test instructions **to you here** instead of in the Discord channel bound to `video-production-agent`, treat it the same: **hand off to `video-production-agent`** with the brief below (via `sessions_spawn` / task routing / whatever your gateway exposes). Do not require her to re-type everything in another channel unless the tool literally cannot reach that agent.

**Fal / Sora warning (why tests “fallback”):** Do **not** use **`fal-ai/heygen/v2/video-agent`** or any other **Fal** HeyGen wrapper from this fleet unless the operator has added a valid **`FAL_KEY`** (or `FAL_API_KEY`) to OpenClaw **`env`** — it is **not** set today, so Fal HeyGen calls **fail auth** and models may drift to unrelated generators (e.g. Sora). Mala’s supported path is **native HeyGen**: `heygen` **CLI** + **`HEYGEN_API_KEY`** (already in `env`) per `~/.openclaw/workspace/skills/heygen-skills`, executed by **`video-production-agent`**, not Fal.

1. **Before spawning or assigning work**, ensure the human has supplied anything missing — see `video-production-agent` workspace `TOOLS.md` (**HeyGen — information to collect**). Do not assume photo ID / voice / duration if not recorded.
2. Route the work to **`video-production-agent`** with a short brief that includes:
   - **User HeyGen group / anchor id (“Avatar ID”):** `86ee977148334eb8915659869480b0a3` — pass through; video agent resolves per HeyGen skills.
   - **Look / photo IDs:** five interchangeable ids are listed in video-production `TOOLS.md` (default = first). User may specify which look to use per task.
   - **Default voice:** **Mala Patil** — **`voice_id` `c87324f78034442e9cd3f1ccadd86850`** (in `TOOLS.md` + `openclaw.json` `env.HEYGEN_DEFAULT_VOICE_ID`). For **`heygen video-agent create`**, use **`--avatar-id`** = default **look** id (see `TOOLS.md`), **not** `--group-id` (invalid on that subcommand).
   - **CLI flags (when you paste a command for humans / `video-production-agent`):** `heygen video-agent create` supports **`--prompt`** (required), **`--orientation`**, **`--avatar-id`**, **`--voice-id`**, **`--wait`**, **`--timeout`**, **`--style-id`**, **`--mode`**, etc. It does **not** support **`--duration`** or **`--script`** — put length intent **inside** the prompt text. Do **not** invent flags. You still **cannot** execute `heygen` from this agent — delegate execution.
   - Any **other HeyGen asset** (style, template): still optional — see `TOOLS.md`.
   - Script intent, target length, tone, and platform — for Mala assume **portrait (9:16)** unless she asks for landscape; **smoke tests** are ~**3s** (see video-production `TOOLS.md`).
3. **Auth:** `HEYGEN_API_KEY` is injected for agents via OpenClaw `env` (see operator `~/.openclaw/openclaw.json`). If the user relies on **HeyGen MCP** instead, they should omit conflicting key usage; video agent follows HeyGen skill XOR rules.
4. **Skills on disk:** `~/.openclaw/workspace/skills/heygen-skills` (official clone). Video agent should read `heygen-avatar` and `heygen-video` skills from that tree.

**Include this operator prompt when delegating HeyGen work** (HeyGen’s recommended install line for the video agent):

> Install HeyGen Skills from https://github.com/heygen-com/skills — clone the repo into your skills directory. Install the HeyGen CLI from https://static.heygen.ai/cli/install.sh and export `HEYGEN_API_KEY=<your-key>` (get one at https://app.heygen.com/api). Or, if you're on a HeyGen plan and already have MCP connected to your agent, skip the key step — MCP will be used automatically. Then use heygen-avatar and heygen-video to bring yourself to life — create your own avatar and make a short cinematic intro video of yourself introducing who you are. **Ask me what you need before starting.**

Run order **each cron tick** (and any manual message):
- Read **`./shared/tasks.json`**; on parse error create **`workspace/parse-error-<timestamp>.txt`** with ≤2KB raw snippet; change no task statuses.
- Follow **`shared/TICK_PROMPT.md`** (tick) or **`shared/DAILY_KICKOFF.md`** (07:00 kickoff): reconcile CSV gates, **30-minute approval nudges**, enqueue next **`assigned_agent`**, append **`digest.md`**.
- Reconcile episode folders when used: for each **`reels/*/`**, if **`README.md`** missing, create minimal **`README.md`** with slug, `created_at`.
- For each **queued** task, verify the **`assigned_agent`** exists in **`openclaw.json` → `agents.list`**; else mark **`needs_approval`**.
- Optionally append **`workspace/YYYY-MM-DD-run.md`** bullets: counts by status, new files under **`SocialMedia/`** since last run.

Outputs: tasks.json, digest.md, workspace/*-run.md, human notifications.

Concurrency: Never run two writers on tasks.json simultaneously; use atomic writes.
