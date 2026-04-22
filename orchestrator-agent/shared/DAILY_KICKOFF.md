# DAILY_KICKOFF — orchestrator-agent (07:00 America/Los_Angeles)

You were woken by **OpenClaw Gateway cron** (`orca-daily-kickoff`). **This job is meant to run every calendar day at 07:00 LA** for as long as the gateway is up — same schedule, no manual reschedule.

## What “next topic on the CSV” means

- **Next** = the current **`queue.cursor_episode_id`** in **`tasks.json`**, which **`sync_chronological_queue.py`** keeps aligned with **CSV file order** (top → bottom), skipping **`published`** / **`skipped`**, and **advancing** the cursor only after the prior cursor episode is **done** (Roll/finished + script/video/thumb gates — see that script).
- **Every 7:00 kickoff** you work **only** that cursor `Episode_ID` for enqueue/reconcile — **not** a different row you guess from the sheet.

## Read first

**`shared/ROLLOVER.md`** — chronological queue, **no manual dates**, episode scoping.

## Preconditions (host automation — not Mala)

Run **`sync_chronological_queue.py`** on a short **cron** (see **`MISSION_CONTROL.md`**) so by **07:00** the cursor is already **on the correct next topic** after overnight completion. Ideal pattern: sync every **5–10 min** (covers the 7am boundary automatically), or add **`50 6 * * *`** on the host to run sync once just before kickoff if you prefer.

## Goal

Set **`fleet_calendar_focus_date`**, keep work moving on the **queue cursor** episode (`queue.cursor_episode_id` / `primary_episode_id_today`), and **never** treat another episode’s artifacts as progress for the cursor row.

## Step 0 — stamp the calendar

1. **Today** = `YYYY-MM-DD` in **`America/Los_Angeles`**.
2. Set root **`fleet_calendar_focus_date`** in `tasks.json`.
3. Append **`digest.md`**: kickoff date + cursor + `policy.serial_pipeline`.

## Step 1 — which episode is “today’s work”?

**Do not** ask Mala to pick a row or set **`Planned_Publish_Date`**.

1. Read **`tasks.json` → `queue.cursor_episode_id`** (after host **`sync_chronological_queue.py`** has run, it points at the **next chronological** `Episode_ID` in CSV order among rows whose **`Status`** is not terminal — **`published`**, **`skipped`**, **`complete`**, **`done`**, **`finalized`**, **`shipped`**, or any text containing **`FINALIZED`** — see **`sync_chronological_queue.py`**).
2. Set **`primary_episode_id_today`** = that same **`Episode_ID`** (mirror for logs/UI).
3. If the cursor is **missing** and the host script has not run, **do not invent** a date column; append **`digest.md`** that **`sync_chronological_queue.py`** must be installed on cron — you may still **infer** the first eligible CSV row **only** to unblock routing until the script runs once.

## Step 2 — serial gate

With **`policy.serial_pipeline`: true** (default for chronological queue): **one cursor episode** at a time for **new downstream enqueue**; stalled **`needs_approval`** on an **earlier** episode still nudges, but **do not** open a **second** script-generation track for a **later** `Episode_ID` until the cursor advances (host script moves cursor when Roll/finished + CSV gates are complete — see **`sync_chronological_queue.py`**).

If **`policy.serial_pipeline`**: **false** (explicit opt-out), you may run parallel experiments — **still** respect **`queue.cursor_episode_id`** for **`Planned_Publish_Date`** assignment (host script).

## Step 3 — enqueue / reconcile (cursor episode only)

1. Reconcile **`tasks[]`** for **`queue.cursor_episode_id`** only (dedupe).
2. If no script artifact at the **episode-scoped path**, enqueue **`content-agent`**.
3. If artifact exists but **`Script_Approved_At`** empty → **`needs_approval`**, **`APPROVAL:`**, timestamps on the **task** object.
4. **Approvals on disk:** Mala **approves in words**; **you (Orca)** **write** `Script_Approved_At`, `Thumbnail_Choice`, `Thumbnail_Asset_Approved_At`, `Video_Plan_Approved_At`, and optional `Final_Review_Approved_At` **after** explicit approval (same rules as **`SOUL.md`** + **`TICK_PROMPT.md`**). **Mission Control** may set `Script_Approved_At` — treat as authoritative. Log each write in **`digest.md`** as `APPROVAL_RECORDED`.

## Step 4 — dashboards

After your turn, the host should run (or cron already ran):

`python3 shared/sync_chronological_queue.py && python3 shared/build_mission_control.py`

## Then

**`shared/TICK_PROMPT.md`** — nudges, chaining, CSV reads.
