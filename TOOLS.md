# TOOLS.md - Local Notes

Skills define _how_ tools work. This file is for _your_ specifics — the stuff that's unique to your setup.

## What Goes Here

Routing for **Aria vs specialist playbooks** lives in root **`AGENTS.md`** (section **Aria: manager model and role playbooks**). Use that table when deciding which folder to load for a task.

Things like:

- Camera names and locations
- SSH hosts and aliases
- Preferred voices for TTS
- Speaker/room names
- Device nicknames
- Anything environment-specific

## Examples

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

## OpenClaw registered agents (this machine)

Your gateway runs **one Telegram bot** → it is bound to **`main` (Aria)** in `openclaw.json` under top-level `bindings`. **Discord is not in `openclaw.json` yet** on purpose: a `channels.discord.token` that points at an env var you have not set will make **`openclaw agents list` fail**. Add Discord using **Discord setup** below when you have a bot token. Specialist agents do **not** receive Telegram DMs unless you add another bot + account + binding (see [multi-agent routing](https://docs.openclaw.ai/concepts/multi-agent)).

| Agent id | Role | Workspace | How you talk to it |
|----------|------|-----------|-------------------|
| `main` | Aria — default, Telegram, Control UI | `~/.openclaw/workspace` | Telegram, dashboard at `http://127.0.0.1:18789/`, or `openclaw agent --agent main -m "..."` (Discord after you finish setup below) |
| `orchestrator-agent` | Pipeline coordinator | `~/.openclaw/workspace/orchestrator-agent` | Control UI agent switch, or CLI: `openclaw agent --agent orchestrator-agent -m "..."` |
| `trend-scout` | Angles / trends | `~/.openclaw/workspace/trend-scout` | CLI (same pattern) |
| `content-agent` | Scripts / drafts | `~/.openclaw/workspace/content-agent` | CLI |
| `thumbnail-generator` | Visuals / thumbnails | `~/.openclaw/workspace/thumbnail-generator` | CLI |
| `publish-agent` | Caption pack + `publish_package/` + checklist (old distribution lane) | `~/.openclaw/workspace/publish-agent` | CLI |
| `editor-brief-agent` | Edit / brief polish | `~/.openclaw/workspace/editor-brief-agent` | CLI |
| `sales-agent` | Sales messaging | `~/.openclaw/workspace/sales-agent` | CLI |
| `fact-checker` | Claims / verification | `~/.openclaw/workspace/fact-checker` | CLI |
| `monitor-agent` | Metrics / monitoring | `~/.openclaw/workspace/monitor-agent` | CLI |
| `dev-agent` | Automation / code | `~/.openclaw/workspace/dev-agent` | CLI |

**Verify:** `openclaw agents list --bindings` · **Health:** `openclaw gateway status` · **Restart after config edits:** `openclaw gateway restart`

**First use:** the first `openclaw agent --agent <id> -m "hi"` run creates `~/.openclaw/agents/<id>/agent/` if it was missing.

**Social tracker (local):** `~/.openclaw/SocialMedia/SocialMediaTracker.csv`

---

## Discord setup (one server, one bot, channels → agents)

Official guide: [Discord channel](https://docs.openclaw.ai/channels/discord) · [Multi-agent + Discord](https://docs.openclaw.ai/concepts/multi-agent#discord-bots-per-agent).

### 1) Create the bot (Discord Developer Portal)

1. [Applications](https://discord.com/developers/applications) → **New Application** → open **Bot** → **Reset Token** and copy it (treat like a password).
2. Under **Privileged Gateway Intents**, enable **Message Content Intent** (required) and **Server Members Intent** (recommended for allowlists).
3. **OAuth2 → URL Generator**: scopes **`bot`** + **`applications.commands`**. Bot permissions at minimum: **View Channels**, **Send Messages**, **Read Message History**, **Embed Links**, **Attach Files**.
4. Open the generated URL, pick your server, authorize.
5. In Discord: **User Settings → Advanced → Developer Mode** on. Right-click your **server** → **Copy Server ID**. Right-click **your avatar** → **Copy User ID**.

### 2) Register the bot with OpenClaw (pick one)

**Preferred — CLI writes the channel account** (avoids half-configured `SecretRef` env stubs that break `openclaw agents list`):

```bash
openclaw channels add --channel discord --token '<YOUR_BOT_TOKEN>'
openclaw channels list
```

**Or — env + manual JSON:** set `DISCORD_BOT_TOKEN` in `~/Library/LaunchAgents/ai.openclaw.gateway.plist` under `EnvironmentVariables`, then merge a `channels.discord` object into `openclaw.json` only after the variable exists (see [secrets](https://docs.openclaw.ai/gateway/secrets)).

**Enable the Discord plugin** in `openclaw.json` under `plugins.entries` (mirror your `telegram` entry):

```json
"discord": { "enabled": true }
```

Never commit tokens to git or paste them into chat logs.

### 3) Allow your server (guild allowlist)

Merge this under `channels.discord` in `openclaw.json` (adjust if `channels add` already wrote fields — avoid duplicating `token`):

With **`groupPolicy: "allowlist"`**, you must list your server under `guilds` and (recommended) restrict who can trigger the bot with `users` (your user id). Optionally list **only certain text channels** under `guilds.<SERVER_ID>.channels` (numeric channel IDs — right-click channel → Copy Channel ID).

Example shape (replace placeholders with real snowflake IDs):

```json
"guilds": {
  "YOUR_SERVER_ID": {
    "requireMention": false,
    "users": ["YOUR_DISCORD_USER_ID"],
    "channels": {
      "CHANNEL_ID_ORCHESTRATOR": { "allow": true, "requireMention": false },
      "CHANNEL_ID_TRENDS": { "allow": true, "requireMention": false },
      "CHANNEL_ID_CONTENT": { "allow": true, "requireMention": false }
    }
  }
}
```

If you omit `channels` under that guild, **all channels** in the server are allowed (still gated by `users` if set).

Resolve names to IDs when needed:

`openclaw channels resolve --channel discord --help`

### 4) Route each Discord channel to an agent (`bindings`)

OpenClaw picks the **first matching** binding. Put **specific channel → specialist** entries **above** the broad Discord → `main` rule.

Append to the existing `bindings` array in `~/.openclaw/openclaw.json` (keep your **Telegram → `main`** entry). Example **order** (replace channel IDs; remove lines you do not use):

```json
[
  { "agentId": "orchestrator-agent", "match": { "channel": "discord", "peer": { "kind": "channel", "id": "CHANNEL_ID_ORCHESTRATOR" } } },
  { "agentId": "trend-scout", "match": { "channel": "discord", "peer": { "kind": "channel", "id": "CHANNEL_ID_TRENDS" } } },
  { "agentId": "content-agent", "match": { "channel": "discord", "peer": { "kind": "channel", "id": "CHANNEL_ID_CONTENT" } } },
  { "agentId": "thumbnail-generator", "match": { "channel": "discord", "peer": { "kind": "channel", "id": "CHANNEL_ID_THUMB" } } },
  { "agentId": "publish-agent", "match": { "channel": "discord", "peer": { "kind": "channel", "id": "CHANNEL_ID_PUBLISH" } } },
  { "agentId": "publish-agent", "match": { "channel": "discord", "peer": { "kind": "channel", "id": "CHANNEL_ID_DIST_LEGACY" } } },
  { "agentId": "editor-brief-agent", "match": { "channel": "discord", "peer": { "kind": "channel", "id": "CHANNEL_ID_EDITOR" } } },
  { "agentId": "sales-agent", "match": { "channel": "discord", "peer": { "kind": "channel", "id": "CHANNEL_ID_SALES" } } },
  { "agentId": "fact-checker", "match": { "channel": "discord", "peer": { "kind": "channel", "id": "CHANNEL_ID_FACTS" } } },
  { "agentId": "monitor-agent", "match": { "channel": "discord", "peer": { "kind": "channel", "id": "CHANNEL_ID_MONITOR" } } },
  { "agentId": "dev-agent", "match": { "channel": "discord", "peer": { "kind": "channel", "id": "CHANNEL_ID_DEV" } } },
  { "agentId": "main", "match": { "channel": "telegram" } },
  { "agentId": "main", "match": { "channel": "discord" } }
]
```

You only need rows for channels you actually create; **remove** unused lines. Keep **`telegram`** and the final **`discord` → `main`** catch-all.

### 5) DM pairing (first contact)

Discord DMs default to **pairing**: DM the bot, get a code, then run `openclaw pairing approve discord <CODE>` (or use the Control UI flow). See [pairing](https://docs.openclaw.ai/channels/pairing).

### 6) Turn it on

1. Ensure `plugins.entries.discord.enabled` is `true`.
2. Fill `channels.discord.guilds` (step 3) and set `"enabled": true` on `channels.discord` if the CLI did not already.
3. `openclaw config validate` then `openclaw gateway restart`.
4. `openclaw channels status --probe` and send a test message in your orchestrator channel.

If any CLI command errors about **unresolved SecretRef**, you have a `token` ref without a matching env var — fix the token (step 2) before adding more config.

### Alternative: one Discord bot per agent

Heavier operationally: create **separate Discord applications/bots**, use `channels.discord.accounts.<accountId>` with one token each, and bindings like `{ "agentId": "content-agent", "match": { "channel": "discord", "accountId": "content" } }`. See [multi-agent doc](https://docs.openclaw.ai/concepts/multi-agent#discord-bots-per-agent).

---

Add whatever helps you do your job. This is your cheat sheet.
