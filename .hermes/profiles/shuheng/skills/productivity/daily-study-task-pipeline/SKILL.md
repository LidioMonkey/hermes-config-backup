---
name: daily-study-task-pipeline
description: Two-stage daily study task pipeline for考研 — cron asks for progress at 22:00, user replies, then generates next day's tasks with specific exercises/pages, writes to CalDAV for phone sync.
---

# Daily Study Task Pipeline (考研日任务生成+CalDAV同步)

## Trigger
Used when setting up a recurring daily study task system for a 考研 student, with:
- Specific textbooks/exercise books per subject
- Weekly plan baseline (Mon-Sun)
- Daily progress feedback → rolling adjustment
- CalDAV two-way sync (phone calendar + todos)

## Architecture

```
cron (22:00) → Ask user today's progress
                    ↓ user replies
         Generate tomorrow's tasks (subject+exercise+page specific)
                    ↓
         Write VTODO + VEVENT to Radicale CalDAV
                    ↓
         Auto-syncs to phone
```

## Step-by-step

### Step 1: Collect user's material database
Get the user's full list of:
- Textbooks, exercise books per subject
- Teachers/courses they follow
- Current progress % per subject
- Weak points per subject

Store in Obsidian vault (or equivalent knowledge base) at `/data/obsidian-vault/备考规划/Lidio-考研资料库索引.md`.

Also save to memory for quick cron prompt injection.

### Step 2: Create weekly plan baseline
Generate a weekly plan file (Mon-Sun) at `/data/obsidian-vault/备考规划/周计划-YYYY-WNN-基准.md` containing:
- Weekly goals per subject (target % increase)
- Daily benchmark tasks with specific page/exercise numbers
- Priority markers (★ must-do / ☆ optional / 🧹 cleanup)
- Rolling adjustment rules (e.g., unfinished ★ tasks roll to next day)
- Daily completion checklist table

### Step 3: Set up two-stage cron
Do NOT create a single cron that generates tasks autonomously — that can't factor in real progress.

**Stage 1 cron** (22:00 daily): Ask user about today's progress
```
Prompt: Friendly check-in, ask what was completed/didn't do/stuck points
Format: 5 lines max with emoji
```

**Stage 2** (user replies): Manually trigger (or have a mechanism to detect user reply), then:
- Read today's actual progress from user message
- Compare against weekly plan baseline
- Roll unfinished items forward
- Generate tomorrow's task with specific: subject, teacher, book, page range, exercise numbers, estimated hours
- Format as compact list with priority markers

### Step 4: Write to CalDAV (Radicale)
After generating tomorrow's tasks, write them to Radicale at `/var/lib/radicale/collections/collection-root/<user>/`:

**VTODO (待办)** — one per task item:
```ics
BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Hermes//MDoctor CalDAV//CN
BEGIN:VTODO
CREATED:YYYYMMDDTHHMMSSZ
DESCRIPTION:<task description with details>
DTSTAMP:YYYYMMDDTHHMMSSZ
DUE;VALUE=DATE:YYYYMMDD
PRIORITY:5
STATUS:NEEDS-ACTION
SUMMARY:<short task title>
UID:<uuid>@hyh36.xyz
END:VTODO
END:VCALENDAR
```

**VEVENT (日历事件)** — one per study block with time range:
```ics
BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Hermes//Study Plan//CN
BEGIN:VTIMEZONE
TZID:Asia/Shanghai
BEGIN:STANDARD
DTSTART:20000101T000000
RRULE:FREQ=YEARLY;BYMONTH=1
TZNAME:CST
TZOFFSETFROM:+0800
TZOFFSETTO:+0800
END:STANDARD
END:VTIMEZONE
BEGIN:VEVENT
UID:<uuid>@hyh36.xyz
DTSTART;TZID=Asia/Shanghai:YYYYMMDDTHHMMSS
DTEND;TZID=Asia/Shanghai:YYYYMMDDTHHMMSS
CREATED:YYYYMMDDTHHMMSSZ
DESCRIPTION:<details>
DTSTAMP:YYYYMMDDTHHMMSSZ
SUMMARY:<title>
END:VEVENT
END:VCALENDAR
```

File naming convention:
- Todos: `todo-<uid>@hyh36.xyz.ics`
- Events: `<uuid>@hyh36.xyz.ics`

Save to: `/var/lib/radicale/collections/collection-root/mdoctor/<date>/` for todos, or a calendar collection UUID directory for events.

### Step 5: Handle user's fixed schedule
Before Step 3, ask user for their fixed weekly schedule (class times, gym, sleep/meals) and either:
- Store in memory for cron prompt context
- Or write into calendar as recurring events in Radicale

This prevents task collision with fixed commitments.

## Materials info structure (cron prompt must include)

```
## User's material database (inject into both cron prompts)
- Math: Teacher X Book Y (progress Z%)
- 408 DS: Teacher A Book B (progress C%)
- 408 CO: Teacher D Book E (progress F%)
- English: Book G, App H (status)
- Politics: Book I (status 0%)
- Unstarted materials: [...]
- Priority weights: Math X% / 408 Y% / English Z% / Politics W%
- Weak points per subject
```

## Cron files created
Two cron jobs needed:
1. `晚间进度询问` — runs 0 22 * * * (asks about today)
2. (No second cron — user reply triggers Stage 2 manually)

## Fixed daily schedule (for this user)
```
08:00 起床 / 早餐
09:00-12:00 上午学习 (3h) ← 数学主攻
12:00-14:00 午餐+午休
14:00-18:00 下午学习 (4h) ← 408主攻
18:00-20:00 健身+晚餐 (四分化健身，约1h训练)
20:00-22:00 晚间学习 (2h) ← 英语+政治+复盘
22:00-23:00 睡前自由
23:00 睡觉
```
Time-slot-to-subject mapping:
- **Morning (09-12)** → Math (hardest cognitive load first)
- **Afternoon (14-18)** → 408 (DS, CO, OS, CN — rotate subjects)
- **Evening (20-22)** → English + Politics + Daily recap

## Carry-over task insertion logic
When user reports unfinished tasks from today, insert them at the start of the matching time slot with a `【补】` prefix:
- Math unfinished → insert at 09:00 in morning block
- 408 unfinished → insert at 14:00 in afternoon block
- English/politics unfinished → insert at 20:00 in evening block

If multiple carry-overs exist for same slot, stack them consecutively and adjust subsequent task start times.

## Scripts provided in this skill
Two Python scripts live at `~/.hermes/profiles/shuheng/scripts/`:

1. **`generate_and_sync.py`** — generates tomorrow's tasks from today's feedback JSON
   Usage: `python3 generate_and_sync.py '<today_feedback_json>' <YYYYMMDD>`
   Output: JSON with `tasks` (with time slots) and `todos` arrays

2. **`lijing_sync_v2.py`** — writes task arrays as VEVENT+VTODO .ics files directly to Radicale storage
   Usage: `python3 lijing_sync_v2.py <YYYYMMDD> '<task_json>'`
   Writes to: `/var/lib/radicale/collections/collection-root/mdoctor/`

The HTTP PUT method to Radicale may fail with "Access to the requested resource forbidden" — direct file write is more reliable. Must set file ownership to `radicale:radicale` after writing. Must clear `.Radicale.cache/sync-token/` files after writing so Radicale re-reads them on next sync.

### Script dependency
- `pip install icalendar` (for .ics generation)

## Pitfalls
- ❌ DON'T put task generation in a single autonomous cron — it can't adjust for real feedback
- ❌ DON'T expose CalDAV file paths, agent profile names, or Radicale internals to user
- ❌ DON'T give user all 7 days at once — only next day's tasks
- ✅ DO keep underlying weekly plan file for baseline reference
- ✅ DO roll unfinished items forward (don't just skip them)
- ✅ DO include specific page/exercise numbers, not vague "review chapter X"
- ⚠️ CalDAV .ics files need proper permissions (radicale:radicale user/group)
- ⚠️ VTODO vs VEVENT: Todos are for task lists, Events are for calendar time blocks. Phone calendar apps may treat them differently — iOS Reminders vs Calendar app.

## Verification
- After creating cron, check: `cronjob action=list` to confirm it's scheduled
- After user replies, verify .ics files appear in Radicale collection directory
- Check phone sync: open phone calendar app and verify tasks/events appear