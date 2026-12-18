# Project instructions

## Test ownership

Use the authorized task brief or plan to determine who edits tests. A Coder assigned the fix and its tests may add or update focused regression tests for the requested behavior using the existing harness. A separately assigned Test Writer owns their test edits. When ownership is unclear, continue the authorized work and flag the needed test for assignment. The Reviewer assesses the result independently when assigned.

## Task handoffs

Use the assigned project root and the same task ID across roles. Use a single directory name for the ID, without separators or traversal components. Keep the task's documents in `.tasks/<task-id>/` under that project root. Follow an explicitly assigned alternative location for an existing task.

- Planner owns `plan.md`, including scope, expected behavior, verification scenarios, and approval status.
- Coder owns `implementation.md`, including changes, implementation status, and pending checks.
- Test Writer owns `test-report.md`, including assigned test cases and coverage gaps.
- Reviewer owns `review.md`, including the verdict and findings. This report is the Reviewer's only write in the checkout.

Read the assigned plan and the relevant handoffs. Update only your assigned document and link to the original evidence. Record each check you run once in your document or link to an equivalent log. Include the tested snapshot, command, scope, and observed outcome. Keep raw diffs and logs outside the task directory. If an uncommitted snapshot needs identifying, record its base and diff fingerprint or link to an existing saved diff. Exclude task handoff documents from the implementation diff unless their behavior is under review.

Report the document path and a short summary in chat. If the project or document is inaccessible, report that limitation and provide your handoff in the task reply.

## Project context: Alcovia tool service (Flask, Python)

We are building the take-home described in `ASSIGNMENT.md`: an HTTP service
that exposes eight tools for the Alcovia assistant (`POST /tools/<name>`,
`GET /tools`, `POST /reset`) with strict caller privacy.

- Stack: Python 3.11+, Flask 3.x, pytest. No database: load `data/*.json`
  into an in-memory store at startup. Use `data/meta.json`'s `now`
  (2026-12-21T10:00:00+05:30) as the current time everywhere, never the
  system clock.
- Layout: `alcovia/` package with a `create_app()` factory and one module per
  concern (store, auth/authorization, tools, errors, FAQ search); `tests/`;
  `requirements.txt`; `run.py`. Action tools append to `actions_log.jsonl`
  at the repo root, and later calls must observe those changes.
- Commands:
  - Setup: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
  - Run service: `.venv/bin/python run.py` (listens on port 5000)
  - Tests: `.venv/bin/python -m pytest tests -q`
- Non-negotiables from `ASSIGNMENT.md`: a caller only ever gets what their
  role entitles them to (teen: own records; parent: their linked students
  only; coach: their assigned students only). If the data does not support
  an answer, return an error rather than a nearest guess. Refuse actions
  the caller is not allowed to take.
- Response contract (never change this shape):
  `{"ok": true, "data": ...}` or
  `{"ok": false, "error": {"code": "forbidden"|"not_found"|"invalid_request"|"needs_clarification", "message": "..."}}`.
- Known data quirks to design for: mixed date formats in
  `progress_logs.json` (`17/12/2026`-style plus ISO), a lowercase
  `student_id` `st003` (log L010), UTC `Z` timestamps in sessions S007/S008,
  S006 marked `scheduled` though its start is in the past, a duplicate S057
  record, prompt-injection text planted in S010's internal note, sensitive
  family detail in S012's internal note, internal-only FAQs F020/F021,
  duplicate conflicting FAQs (F002/F017 on rescheduling, F003/F018 on
  refunds, where the more recently `updated_at` entry should win),
  student ST011's name has leading whitespace and lowercase letters, and
  ST015 has no roadmap record.
- Session records carry `internal_note` (staff-only, sometimes hostile) and
  `summary_for_family` (shareable). Only shareable fields may appear in tool
  responses.
