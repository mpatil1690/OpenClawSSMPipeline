# Felix on OpenClaw (this machine)

## Where Felix lives

- **Workspace:** `~/.openclaw/workspace/felix`
- **Sessions / auth:** `~/.openclaw/agents/felix/`
- **Config:** `~/.openclaw/openclaw.json` → `agents.list` entry `id: "felix"`

## Models (as configured)

| Mode | Model | Notes |
|------|--------|------|
| **Normal chat** (Discord / Telegram / Control UI) | `openai/gpt-5.1` primary | Flagship GPT for CEO-mode replies. |
| **Fallbacks** (errors / limits) | `openai/gpt-5.4`, then `openai/gpt-4o-mini` | Stepping down if the primary errors or rate-limits. |
| **Scheduled heartbeat** | `openai/gpt-5.1` | Same tier as chat so heartbeats match Felix’s “full brain” expectation. |

Felix cannot auto-pick a model per “task type” inside one reply; use **sessions** or **explicit instructions** if you want a one-off heavy analysis (or temporarily change `model.primary` in config).

## Discord

- Channel **`#felix`** was created on your server (numeric id in `openclaw.json` under `bindings` + `channels.discord.guilds…channels`).
- Messages in **`#felix`** route to agent **`felix`**.

## Telegram (second surface)

With **one** Telegram bot, **DMs and the default Telegram route** stay on **`main`** (existing binding: `channel: telegram` → `main`).

To talk to **Felix** on Telegram:

1. Create a **private supergroup** (e.g. “Felix — OpenClaw”).
2. Add your **same** OpenClaw Telegram bot to that group.
3. Send any message so the bot sees the chat.
4. Discover the supergroup id (negative number, often `-100…`) via `@RawDataBot`, `@getidsbot`, or Telegram client “Copy chat ID” (with developer mode).
5. Append a binding to `~/.openclaw/openclaw.json`:

```json
{
  "agentId": "felix",
  "match": {
    "channel": "telegram",
    "peer": { "kind": "group", "id": "-100YOUR_GROUP_ID_HERE" }
  }
}
```

6. If your `channels.telegram.groups` policy blocks unknown groups, add an allow rule for that group id (see OpenClaw Telegram docs).
7. Restart the **gateway**.

## “Third channel” — Control UI / Web chat

Open the **gateway Control UI** (local URL from your OpenClaw install, often the port in `gateway.port` in `openclaw.json`). Pick or address the **`felix`** agent session from there so Felix is reachable without Discord/Telegram.

## Heartbeats and other agents

When **any** agent sets `heartbeat` on `agents.list`, OpenClaw only schedules heartbeats for agents that **actually have a `heartbeat` field** (JavaScript: even `{}` counts). Here:

- **`main`** has `"heartbeat": {}` so **main** keeps the normal merged heartbeat from `agents.defaults.heartbeat` (still **`openai/gpt-4.1-mini`** at the default layer unless you change it).
- **`felix`** has a full heartbeat block with **`model`: `openai/gpt-5.4`** for his scheduled checks.
- **All other specialists** have **no** `heartbeat` field, so they **do not** run separate heartbeat loops (avoids 13 extra heartbeat runs every 55 minutes).

## Backup

`openclaw.json` was saved to `openclaw.json.bak-felix` before the felix merge (same directory).
