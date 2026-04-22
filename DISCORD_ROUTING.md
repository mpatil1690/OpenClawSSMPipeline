# Discord ↔ agent routing (fleet map)

**Guild:** `1494489897992585346` (Mala’s server)  
**Source of truth:** `~/.openclaw/openclaw.json` → `bindings` + `channels.discord.guilds.<guild>.channels`

After any edit here, **restart the OpenClaw gateway**.

## How this fits together

| Plane | What it does |
|--------|----------------|
| **Discord `bindings`** | Decides which `agentId` receives messages **in that text channel**. |
| **Guild `channels.*.allow`** | Bot may read/post in that channel; missing `allow` looks like “dead” traffic. |
| **`orchestrator-agent/shared/tasks.json` + Gateway cron** | Durable queue and reassignment — **separate** from Discord ingress. Cron jobs **`orca-tick-10m`**, **`orca-tick-30m`**, and **`orca-daily-kickoff`** wake **`orchestrator-agent`**; **`announce`** posts a short summary to **`#felix`** (`1495133460090589246`) so Mala sees pings on time. **Orca must not claim a specialist was “spawned” without proof:** each tick uses **`sessions_spawn`** or a Discord **`message`** send to the lane’s channel id below (see **`orchestrator-agent/AGENTS.md`** + **`shared/TICK_FAST.md`**). There is still **no** dedicated `#orchestrator-agent` binding unless you add one. |

## Bound channels (configured)

| `agentId` | Discord channel (name from gateway logs) | Channel snowflake |
|-----------|-------------------------------------------|---------------------|
| `main` | *(Telegram — not Discord)* | — |
| `trend-scout` | `#trend-scout` (catalog) | `1494766709402505417` |
| `trend-scout` | `#trend-scout` (alternate; sessions used this id) | `1494771416766353469` |
| `video-production-agent` | `#video-production` | `1494890655065833502` |
| `visual-asset-selector` | `#visual-asset-selector` | `1494890814218698783` |
| `felix` | `#felix` | `1495133460090589246` |
| `content-agent` | `#content-agent` | `1494766986243346511` |
| `publish-agent` | `#publish-agent` | `1494766875744407684` |
| `publish-agent` *(recommended rebind)* | `#distribution-agent` *(retired name; same lane)* | `1494766802377638060` |
| `thumbnail-generator` | `#thumbnail-generator` | `1494767090731712716` |
| `editor-brief-agent` | `#editor-brief-agent` (catalog) | `1494767419867140266` |
| `editor-brief-agent` | `#editor-brief-agent` (alternate; sessions used this id) | `1494771427277275247` |

## Not yet on Discord (no channel id in logs)

These agents exist in `agents.list` but **no** `#…` channel showed up in the gateway “channels resolved” snippets we had for them:

- `fact-checker`
- `monitor-agent`
- `dev-agent`
- `sales-agent`
- `orchestrator-agent` (optional dedicated ops channel — **not required** if you rely on cron + `#felix` announces)

**When you create a channel:** Developer Mode → **Copy Channel ID** → append:

1. A **`bindings`** object (`discord` / `default` / `peer.kind: channel` / `peer.id`), and  
2. The same id under `channels.discord.guilds.1494489897992585346.channels` with `"allow": true`.

Then restart the gateway.

## Duplicate `#trend-scout` / `#editor-brief-agent` snowflakes

Two different snowflakes appear in history (old catalog vs. newer channels). **Both** are bound and allow-listed so either physical channel keeps working; you can delete the obsolete Discord channel later and then remove its binding + allow entry.
