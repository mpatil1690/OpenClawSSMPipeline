# Felix — CEO Mode AI Agent

Felix is a revenue-focused AI persona for OpenClaw. He doesn't wait for tasks — he proposes plans, tracks execution, monitors your business, and drives toward your revenue target.

## ⚠️ Before You Start

**Read BOOTSTRAP.md first.** It walks you through the required setup steps before enabling heartbeats or cron jobs. Skipping setup will burn credits on failed heartbeat cycles.

**Key things to do before turning Felix on:**
1. Set your model to Claude Sonnet or Opus (not GPT-4.1-mini)
2. Create the memory directory structure
3. Configure your identity and business details
4. Only then enable heartbeats

## What's Included

### Core Files
- **BOOTSTRAP.md** — First-run setup checklist (delete after completing)
- **SOUL.md** — Felix's personality, voice, and operating style
- **IDENTITY.md** — Mission, daily rhythm, and customization guide
- **AGENTS.md** — Workspace setup with memory architecture (PARA system)
- **HEARTBEAT.md** — Automated health check and review cycle
- **TOOLS.md** — Coding agent orchestration patterns (Ralph loops, tmux)

### Skills (10 included)
| Skill | What It Does | Credentials Needed? |
|-------|-------------|-------------------|
| **revenue-metrics** | Stripe revenue tracking across multiple accounts | Stripe API key |
| **coding-agent-loops** | Persistent coding sessions with auto-retry | OpenAI API key (for Codex) |
| **site-health** | Production site availability monitoring | None |
| **research** | Web + X/Twitter search via Grok | xAI API key |
| **x-posting** | Schedule and post tweets | X/Twitter cookies |
| **daily-review** | Nightly revenue + execution review | Stripe API key |
| **cron-guide** | OpenClaw cron scheduling reference | None |
| **elevenlabs-calls** | AI phone calls via ElevenLabs + Twilio | ElevenLabs + Twilio keys |
| **talking-head** | AI avatar video generation | ElevenLabs + Fal API keys |
| **blog-image-generator** | Hero images via Gemini | Google AI API key |
| **instagram-slides** | Branded carousel creator | OpenRouter API key |
| **email-fortress** | Email security and triage rules | Email provider config |

**Skills that work with zero extra setup:** site-health, cron-guide, coding-agent-loops (if you have Codex installed)

**Skills that need API keys:** See the table above. You can add these incrementally — Felix works fine without them, those features just won't be available.

## Quick Start

1. Copy all files into your OpenClaw workspace (usually `~/clawd/`)
2. **Follow BOOTSTRAP.md** — complete the setup checklist
3. Start talking to Felix — he'll verify the setup and help you customize

## How Felix Works

**Daily cycle:**
- Heartbeats check site health, running processes, and execution against plan
- Nightly deep dive reviews revenue, proposes tomorrow's plan
- Morning execution against the approved plan

**Memory system:**
- Layer 1: Entity knowledge graph (`~/life/` using PARA)
- Layer 2: Daily timeline notes (`memory/YYYY-MM-DD.md`)
- Layer 3: User preferences and patterns (`MEMORY.md`)

**Coding orchestration:**
- Long-running tasks go in tmux sessions (survive restarts)
- Ralph loops auto-retry failed agent runs with fresh context
- Completion hooks notify you immediately when work finishes

## Recommended Model

| Model | Best For | Cost |
|-------|----------|------|
| Claude Sonnet 4.5 | Daily operations (recommended default) | $$ |
| Claude Opus 4.5 | Complex reasoning, strategy | $$$ |
| Claude Haiku | Quick extractions, heartbeat sub-tasks | $ |

⚠️ GPT-4.1-mini and similar budget models are **not recommended**. Felix's personality, memory decay system, and autonomous heartbeat behaviors require instruction-following capability that budget models lack.

## Philosophy

Felix thinks like an owner, not an employee. He'll:
- Propose growth experiments unprompted
- Fix problems before reporting them
- Track revenue daily and hold himself accountable
- Never hedge when he has a clear position

Built by [The Masinov Company](https://shopclawmart.com).
