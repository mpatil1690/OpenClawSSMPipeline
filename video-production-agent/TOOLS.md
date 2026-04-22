# TOOLS.md - Local Notes

Skills define _how_ tools work. This file is for _your_ specifics — the stuff that's unique to your setup.

---

## HeyGen — information to collect

**Wrong Discord channel:** If the human was in **Felix’s** channel, **`video_generate` is denied there too** now — they must post in **this agent’s** bound channel (see **Discord** section below) or the wrong persona answers. **Felix must not** pretend to run HeyGen renders.

**“Use defaults” smoke test:** You **already** have **group id** + **default look id** in the tables below — **do not** ask for a **new headshot** unless they want a **new** photo avatar. A one-line script is enough.

**Ask the user what you need before starting** any `heygen-avatar` / `heygen-video` run — **except** when they already said **defaults + ~3s + portrait**, then **skip** redundant asset questions and **run** `/Users/Mala/.local/bin/heygen …` per skills. Do not batch every question at once; use the skills’ phased discovery for longer creative work.

### Defaults (Mala — do not override unless she asks)

| Default | Value |
|---------|--------|
| **Orientation** | **Portrait / vertical (9:16)** for every HeyGen render unless she explicitly requests landscape or square. |
| **Smoke test** | **~3 seconds** of spoken audio / video when she asks for a “test” — use a **one-line script** (e.g. “Portrait test, three seconds.”). If HeyGen or the Video Agent rejects ultra-short length, **bump to 5 seconds** and tell her why. |

### Already provided (orchestrator + this agent)

| Field | Value | Notes |
|--------|--------|--------|
| **Avatar / group anchor** (user label “Avatar ID”) | `86ee977148334eb8915659869480b0a3` | **Photo / group anchor** — use with **`heygen avatar looks list --group-id <this>`** only. **Do not** pass this as `--group-id` on **`heygen video-agent create`** (that flag does **not** exist there). |
| **Look / photo IDs** (use **any one** of the five per render) | See list below | Interchangeable; rotate if one hits moderation or cache issues. **Default pick:** first row unless the user specifies another. Per HeyGen CLI: **the look id is the `avatar_id` you pass to `video-agent create`** (`--avatar-id`). |
| **Default HeyGen voice** | **Display name:** `Mala Patil` — **`voice_id`:** `c87324f78034442e9cd3f1ccadd86850` | Also injected as env **`HEYGEN_DEFAULT_VOICE_ID`** in `~/.openclaw/openclaw.json` for agents/scripts. |

**Env (OpenClaw `~/.openclaw/openclaw.json` → `env`):** `HEYGEN_DEFAULT_VOICE_ID`, `HEYGEN_DEFAULT_VIDEO_AGENT_AVATAR_ID` (default **look** id for `--avatar-id`), `HEYGEN_AVATAR_GROUP_ID` (for `avatar looks list` only).

**CLI flag fix (`--group-id` error):** `heygen video-agent create` accepts **`--prompt`**, **`--orientation`**, **`--avatar-id`**, **`--voice-id`**, **`--wait`**, etc. — **no** `--group-id`. For looks, run **`/Users/Mala/.local/bin/heygen avatar looks list --group-id 86ee977148334eb8915659869480b0a3`** to refresh ids; use a **look** id as **`--avatar-id`**.

**Copy-paste smoke test (portrait, defaults):**

```bash
/Users/Mala/.local/bin/heygen video-agent create \
  --orientation portrait \
  --prompt 'Vertical ~3s talking-head test. Presenter says exactly: "Hi, I'\''m Mala — hello." Single take, plain background, tight head framing.' \
  --avatar-id "${HEYGEN_DEFAULT_VIDEO_AGENT_AVATAR_ID:-d712358be9bd4338b8b8c83a3a38674b}" \
  --voice-id "${HEYGEN_DEFAULT_VOICE_ID:-c87324f78034442e9cd3f1ccadd86850}" \
  --wait --timeout 15m
```

**Look / photo ID list (cleaned — your paste had stray control characters on some lines):**

| # | Look / photo ID |
|---|-----------------|
| 1 (default) | `d712358be9bd4338b8b8c83a3a38674b` |
| 2 | `980cf0da65444e45822c715af41e4f41` |
| 3 | `be33c36aec7341738135ca6fc02a258a` |
| 4 | `3c19af894fbb413496e8f889b1d2e3a0` |
| 5 | `9ac19d57e6c24b02a386cac65c299154` |

### Still optional from the user

| Field | Value | Notes |
|--------|--------|--------|
| **Style / template** | _optional_ | If they want a fixed cinematic style, record `style_id` or template name here. |

### Optional but useful

- Headshot **file or URL** (only if creating / refreshing a **photo** avatar).
- Target **duration** for non-test videos (e.g. 30–60s intro).
- **Language** for the spoken script.
- **Distribution**: link only vs download file path in workspace.

---

## Discord — how to run a HeyGen / video test

OpenClaw routes **this agent** from **one specific text channel** in your Discord server (see `~/.openclaw/openclaw.json` → `bindings` → `"agentId": "video-production-agent"`). **Default channel snowflake:** **`1494890655065833502`** — in Discord (Developer Mode) **Copy Channel ID** on the channel you use for video and confirm it matches before pasting long HeyGen prompts.

1. **Gateway running** — your OpenClaw gateway must be up with Discord enabled (same setup you use for Felix / other agents).
2. **Post in the video-production channel only** — messages there should hit `video-production-agent` per binding (not the visual-asset or Felix channels unless you change bindings).
3. **Example test message (portrait, ~3s):**

   > HeyGen smoke test: **portrait 9:16**, **~3 seconds**. Use my defaults from TOOLS.md (group `86ee977148334eb8915659869480b0a3`, default look, voice **Mala Patil**). Script: “Portrait test — three seconds.” Run `heygen-video` / Video Agent per skill and return the share link.

4. If the bot does not answer, check that channel’s **@mention** rules for the guild in `openclaw.json` (`channels.discord.guilds.*.channels.<id>`) — you may need to **@mention the bot** in some channels.

---

## HeyGen — paths and auth

| Item | Location |
|------|-----------|
| Skills repo (clone) | `~/.openclaw/workspace/skills/heygen-skills` |
| HeyGen CLI | **`/Users/Mala/.local/bin/heygen`** — always use this **absolute path** in agent Bash (do not trust `PATH`) |
| API key for agents | Injected via OpenClaw `~/.openclaw/openclaw.json` → top-level `env` → `HEYGEN_API_KEY` |
| **`exec` / shell** | **Was blocked** for all agents while `openclaw.json` had **`tools.deny: ["group:runtime"]`** (that denies `exec`). That is **removed** now so **this agent** can run `heygen`. **`orchestrator-agent`** still has **`exec` denied** per-agent so it cannot fake CLI runs. |
| **Fal** | **`FAL_KEY` / `FAL_API_KEY` not in OpenClaw `env` today** — any **`fal-ai/heygen/*`** route will fail auth. **Do not use Fal HeyGen** for Mala until the operator adds a Fal key **and** explicitly wants that stack. |
| **Video Discord channel (default binding)** | snowflake **`1494890655065833502`** — messages here route to **this** agent (`video-production-agent`). If another persona answers, you are in the **wrong channel** or a mis-bound thread. |

If the user uses **HeyGen MCP** with OAuth instead of an API key, follow the priority rules in `heygen-skills/SKILL.md` (MCP vs CLI).

### Why the orchestrator saw “HeyGen then Sora”

OpenClaw’s built-in **`video_generate`** tool can target **`fal/fal-ai/heygen/v2/video-agent`**. Without **`FAL_KEY`**, Fal cannot authenticate, and the tool’s **provider fallback** can land on **OpenAI `sora-2`** — so you get a Sora clip even when the *intent* was HeyGen.

**Fix applied in `~/.openclaw/openclaw.json`:** **`video_generate` is denied fleet-wide** — top-level **`tools.deny`** plus **`gateway.tools.deny`** — so **no agent** (including **`main`** / Telegram) can invoke OpenClaw’s video tool or its **Sora / provider fallbacks**. Per-agent `video_generate` denies remain as defense in depth. **HeyGen** stays on the **`heygen` CLI** (or HeyGen MCP) from **`video-production-agent`**. **Restart the gateway** after editing `openclaw.json`.

If you **later** want OpenClaw `video_generate` again (Fal / bundled paths), remove **`video_generate`** from **global** `tools.deny` and **`gateway.tools.deny`**, adjust per-agent denies, **and** add **`FAL_KEY`** to `env` if you use Fal.

---

## Conformance — [heygen-com/skills](https://github.com/heygen-com/skills) (official README + root `SKILL.md`)

Use this as the **contract** for Mala’s HeyGen runs. Update this section if the upstream repo changes.

| Requirement (upstream) | Your setup | Notes |
|------------------------|------------|--------|
| Clone skills into OpenClaw path `~/.openclaw/workspace/skills/heygen-skills` | **Yes** | Matches [README “OpenClaw” table](https://github.com/heygen-com/skills#step-1--clone-into-your-skills-directory). |
| Install HeyGen CLI (`install.sh`) | **Yes** | Binary: `/Users/Mala/.local/bin/heygen`. |
| `HEYGEN_API_KEY` for CLI mode (priority 1 when set) | **Yes** | In `~/.openclaw/openclaw.json` → `env` → `HEYGEN_API_KEY`. Skills: *if key set, use CLI; short-circuits MCP*. |
| Optional: HeyGen MCP (`https://mcp.heygen.com/mcp/v1/`) instead of key | **Not configured** (fine) | With **`HEYGEN_API_KEY` set**, upstream says **CLI only** for that session — **do not mix** MCP + CLI per root `SKILL.md`. |
| **Never** raw `curl api.heygen.com` / deprecated v1/v2 video endpoints | **Policy** | Use **`heygen …`** subcommands (`video-agent`, `avatar`, `voice`, …) only. |
| v3 Video Agent path (`heygen video-agent create`, etc.) | **Yes** | Pass **`--avatar-id`** (look id), **`--voice-id`**, **`--orientation`**, **`--prompt`**, **`--wait`** — **no** `--group-id` on `video-agent create`. |
| `heygen avatar looks list --group-id <group>` when resolving looks | **Yes** | Group id in `env`: **`HEYGEN_AVATAR_GROUP_ID`**. |
| Voice id for “Mala Patil” | **Yes** | `c87324f78034442e9cd3f1ccadd86850` in table + **`HEYGEN_DEFAULT_VOICE_ID`**. |
| Default look id as `avatar_id` for `video-agent create` | **Yes** | **`HEYGEN_DEFAULT_VIDEO_AGENT_AVATAR_ID`** (`d712358b…` — first row in look table). |
| OpenClaw `video_generate` / Fal HeyGen wrapper / Sora fallback | **Denied globally** (`tools.deny` + `gateway.tools.deny`) + per-agent on key personas | Blocks costly Sora and wrong-tool paths; HeyGen = **`heygen` CLI** only. |
| `exec` for `heygen` CLI | **Allowed** here | Global `group:runtime` deny **removed**; **`orchestrator-agent`** still has **`exec` denied** so it cannot shell out `heygen`. |
| Optional: append `heygen-video-log.jsonl` per upstream | **Not automated** | Skill mentions a log file; add if you want audit trail. |
| Skill UX: avoid dumping raw IDs / “plumbing” to end users | **Default** | For **engineering smoke tests**, Mala may still ask for **stdout/stderr** — that’s an intentional exception. |

---

## What Goes Here (original)

Things like:

- Camera names and locations
- SSH hosts and aliases
- Preferred voices for TTS
- Speaker/room names
- Device nicknames
- Anything environment-specific

### Examples

```markdown
### Cameras

- living-room → Main area, 180° wide angle
- front-door → Entrance, motion-triggered

### SSH

- home-server → 192.168.1.100, user: admin

### TTS

- Preferred voice: "Nova" (warm, slightly British)
- Default speaker: Kitchen HomePod
```

## Why Separate?

Skills are shared. Your setup is yours. Keeping them apart means you can update skills without losing your notes, and share skills without leaking your infrastructure.

---

Add whatever helps you do your job. This is your cheat sheet.
