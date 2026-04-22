# Calendar rollover + chronological queue — policy

## Mala’s only required inputs

- **Approvals and creative feedback:** **`yes` / `no` / change notes`** via Discord / CSV approval columns / notes — **nothing else** is required for the fleet to move (no manual **`Planned_Publish_Date`** entry, no “pick today’s topic”).

## What never resets

- **CSV approval cells** (`Script_Approved_At`, `Video_Plan_Approved_At`, `Thumbnail_Choice`, optional `Final_Review_Approved_At`) — **never** cleared by automation. Empty ⇒ still waiting on **Mala’s approval** to be **recorded by Orca** (or Mission Control for script), not “Mala must type in Excel.”
- **Artifacts on disk** — never deleted by rollover. **Always** scope paths to **`Episode_ID`** (see **`TICK_PROMPT.md`**).

## What the fleet maintains (no Mala)

### Chronological order

- **Source order:** the physical row order of **`SocialMedia/SocialMediaTracker.csv`** (top → bottom).
- **Skip finished rows:** **`Status`** `published` or **`skipped`** (case-insensitive) are excluded from the active chain.

### `tasks.json` → `queue`

| Field | Meaning |
|--------|---------|
| **`cursor_episode_id`** | The **`Episode_ID`** currently owning production focus. |
| **`next_planned_publish_date`** | Next **auto-assigned** slot (`YYYY-MM-DD`, `America/Los_Angeles`). Initialized to **today** on first run. |
| **`slot_spacing_days`** | Days added after each assignment (default **1**). |

### Automatic `Planned_Publish_Date` + `Status`

- **`sync_chronological_queue.py`** (host cron) writes **`Planned_Publish_Date`** the first time an episode is **picked up** (≥1 row exists in **`tasks[]`** for that **`Episode_ID`**) and the CSV date cell is still empty. It uses **`next_planned_publish_date`**, then increments by **`slot_spacing_days`**.
- It may set **`Status`** to **`in_progress`** when pickup happens (unless already `blocked` / terminal states).

**Mala does not edit dates** for the fleet to operate.

### Advancing the cursor

- When the cursor episode is **done** (script + video plan + thumb gates filled in CSV **and** Roll/finished work **`succeeded`** in **`tasks.json`** per **`sync_chronological_queue.py`**), the script advances **`cursor_episode_id`** to the **next eligible row in file order**.

## Day boundary

- **`fleet_calendar_focus_date`** updates at **07:00** kickoff — **audit / digest only**; it does **not** cancel open approvals.
- **`orca-tick-30m`** continues **30-minute** `APPROVAL:` nudges until Mala clears gates.

## `primary_episode_id_today`

- Mirrors **`queue.cursor_episode_id`** for readability in digests and mission control — **not** a second source of truth.

## Flags in `tasks.json` (root)

| Field | Meaning |
|--------|---------|
| `fleet_calendar_focus_date` | LA “today” string at kickoff. |
| `policy.serial_pipeline` | Default **true** with chronological cursor; set **false** only if you explicitly want parallel creative tracks. |
| `queue` | Cursor + publish slot machine (see above). |
