# Host-side HeyGen CLI wiring — checklist (operator)

On **this** Mac, the checklist was applied end-to-end (CLI present, **`HEYGEN_API_KEY`** already in **`~/.openclaw/openclaw.json` → `env`**, **`openclaw gateway restart`**, **`~/.zshrc`** prepends **`$HOME/.local/bin`**). **`heygen voice list`** succeeds when the key is loaded from that JSON.

On other machines or sandboxes that cannot reach **`openclaw.json`**, apply the steps below **on the host that runs the gateway** and any **cron** that invokes `heygen`.

## 1. Install the HeyGen CLI

```bash
curl -fsSL https://static.heygen.ai/cli/install.sh | bash
```

Confirm the binary (common location):

```bash
test -x "$HOME/.local/bin/heygen" && echo OK || echo MISSING
"$HOME/.local/bin/heygen" --version
```

## 2. API key for non-interactive use

- Create or copy **`HEYGEN_API_KEY`** from [HeyGen API](https://app.heygen.com/api).
- Put it in **`~/.openclaw/openclaw.json`** under **`env`** (same object where other fleet keys live), e.g. **`"HEYGEN_API_KEY": "…"`**.
- **Restart the OpenClaw gateway** after editing JSON so agent sessions inherit the new env.

Sanity check in a **login shell** (optional):

```bash
export HEYGEN_API_KEY='…paste…'
"$HOME/.local/bin/heygen" voice list | head
```

## 3. PATH for agents, cron, and Cursor

Many environments **omit** `~/.local/bin` from **`PATH`**.

- **video-production-agent:** use the **absolute** binary **`/Users/Mala/.local/bin/heygen`** in pasted commands and internal runbooks (already in **`AGENTS.md`**).
- **Cron / launchd:** prefix `PATH` in the job, e.g.  
  `PATH="/Users/Mala/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"`  
  or invoke **`/Users/Mala/.local/bin/heygen`** explicitly.  
  *(This user’s `crontab -l` was empty at setup time — when you add jobs, paste that `PATH=` line at the top of the crontab or in each job.)*
- **Human Terminal:** `export PATH="$HOME/.local/bin:$PATH"` is in **`~/.zshrc`** here so bare **`heygen`** works in new shells.

## 4. Smoke test (Video Agent)

Use defaults from **`video-production-agent/TOOLS.md`** (`--avatar-id`, `--voice-id`). Example shape (adjust ids if yours differ):

```bash
export HEYGEN_API_KEY='…'
/Users/Mala/.local/bin/heygen video-agent create \
  --prompt "Smoke test. One sentence. Portrait." \
  --orientation portrait \
  --avatar-id '<LOOK_ID_FROM_TOOLS.md>' \
  --voice-id 'c87324f78034442e9cd3f1ccadd86850' \
  --wait --timeout 600
```

Expect JSON with **`video_id`** / **`session_id`** or explicit stderr on failure.

## 5. MCP vs CLI (XOR)

If HeyGen **MCP** is connected and you rely on plan credits, follow **`~/.openclaw/workspace/skills/heygen-skills/SKILL.md`** — do **not** mix MCP and CLI auth in one session without operator intent.

## 6. Fleet contract reminder

After CLI works: **`roll_execution`** tasks must still carry **`thumbnail_asset_path`** + **`video_plan_path`** per **`../shared/HANDOFF_HEYGEN.md`** and **`../orchestrator-agent/shared/PIPELINE_CONTRACT.md`**.
