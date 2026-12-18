# Alcovia tool service

Python 3.11+ and Flask. From the project root:

```sh
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python run.py    # listens at http://127.0.0.1:5000
```

Run the tests: `.venv/bin/python -m pytest tests -q`.

## Endpoints

| Endpoint | What it is for |
|---|---|
| `GET /tools` | Lists all eight tools with a description and an argument schema each. This is what a model reads to decide which tool to call |
| `POST /tools/<name>` | Runs one tool. Body: `{"caller_id": "...", "role": "teen\|parent\|coach", "args": {...}}` |
| `POST /reset` | Restores the original data and deletes the action log. Meant for the test harness |

Every response is either `{"ok": true, "data": ...}` or
`{"ok": false, "error": {"code": ..., "message": ...}}`, where the code is one
of `forbidden`, `not_found`, `invalid_request`, `needs_clarification`.

## Who can see and do what

The calling app supplies the identity; this service checks that the
`caller_id` exists with that role, but does no password check of its own.

- **teen** — own records only.
- **parent** — only students linked to them, and the link must exist on both
  sides: the parent lists the student *and* the student lists the parent.
- **coach** — only students assigned to them, also checked on both sides.

A `student_id` outside this scope always returns `forbidden`, whether or not
that student exists. Requests must contain exactly `caller_id`, `role` and
`args`; unknown fields or arguments are refused with `invalid_request` rather
than ignored. No response ever contains staff notes, phone numbers, emails or
internal-only FAQs.

## Decisions forced by messy data

The service treats "now" as **2026-12-21 10:00 IST** (from `data/meta.json`)
and never reads the real clock, so "upcoming" and "past" mean the same thing
on every run, on every machine.

| In the data | Decision |
|---|---|
| S057 appears twice | Shown once |
| S006 is `scheduled` but its start has passed | Not "upcoming"; listed under "past" |
| Some starts are UTC (`...T06:00:00Z`), others IST | All times are converted to real moments before comparing, so `06:00Z` counts as `11:30+05:30` |
| Empty `summary_for_family` strings | Returned as `null`, not `""` |
| Progress dates mix `17/12/2026` with `2026-12-06` | Slash dates read day-first; entries sorted by real date |
| Log L010 stores the student as lowercase `st003` | The stored copy is corrected to `ST003`, but a caller sending `st003` is refused — the service never guesses which student was meant |
| ST011's name is `" aarav khanna"` | Stored as `aarav khanna`; name search ignores case and spaces |
| ST015 has no roadmap record | `not_found` — never another student's roadmap as a substitute |
| F002/F017 (rescheduling) and F003/F018 (refunds) contradict each other | The newer `updated_at` wins, so the 12-hour notice and the 14-day pro-rata refund are served; the stale answers never are |
| F020/F021 are marked `internal` | Never returned to any caller |
| Questions can be phrased many ways | A query matches on the exact question, the same keywords, or one of a few registered rewordings; anything else is `not_found`, never the closest guess |

## Action rules

The three action tools send nothing to anyone. Each accepted call is appended
to `actions_log.jsonl` before the change becomes visible to later calls.

| Tool | Rules |
|---|---|
| `reschedule_session` | Moves only a session that is `scheduled` and starts after "now". The new time must be later than "now", different from the current time, and carry a timezone (`+05:30` or `Z`); without a timezone the tool asks for clarification rather than assuming IST. The FAQ's "12 hours' notice, 3 per month" is information for families, not a rule the tool enforces |
| `escalate_to_coach` | Creates the task for the student's assigned coach, and only if both records agree on the assignment. No assigned coach → `not_found` and no task is created |
| `log_feedback` | Stores the text exactly as sent, one new record per call |

State lives in memory in one process. The action log sits at the repo root and
contains submitted text, so keep it private. A restart reloads the original
data; the log file is kept but never replayed.
