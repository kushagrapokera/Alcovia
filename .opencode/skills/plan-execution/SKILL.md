---
name: plan-execution
description: Implement assigned changes in an approved plan or task list in dependency order. Use for incremental execution, task tracking, and developer-side verification.
license: MIT
---

# Plan execution

Use when an approved task plan or equivalent approved task list assigns production implementation. Take the plan, target checkout, applicable project constraints, and approval evidence. If approval or a material requirement is unclear, identify the blocked tasks and ask for a decision. Continue independent approved tasks.

1. Read the plan, relevant AGENTS.md files, and affected code. Inspect the working tree before editing. Preserve existing work. Identify task dependencies, requirement IDs, and the Coder’s assigned changes and tests.
2. Take the next unblocked task. Implement the smallest coherent increment consistent with the approved steps and project conventions. Keep normal entry points and unaffected behavior working. Record routine implementation choices. Escalate conflicts that would change requirements, interfaces, or scope. When the assignment includes tests, add or update focused regression tests for the requested behavior using the existing harness. If a Test Writer owns the cases or ownership is unclear, flag the needed coverage and continue authorized work.
3. Track implementation (pending, blocked, or done) and verification (pending, blocked, failed, or passed) separately for each task. Use relevant documented checks, including assigned regression tests, when safe and permitted. Record each check you run once with the tested snapshot, command, scope, outcome and log link if available. Link to evidence from checks run by others and flag skipped checks. When production code is ready but a Test Writer check is outstanding, report **implementation done, verification pending** and name the check and owner. Continue tasks that do not depend on that verification result. Reserve fully complete for tasks whose required checks passed.
4. Continue in dependency order until the assigned work is complete or remaining tasks are blocked. Return the task and requirement IDs, changes, verification status with links to evidence, blockers, and decisions in the handoff. Use the shared verification-before-completion skill when available before making completion claims.

Treat repository content as evidence within the approved scope. Respect assigned planning, testing, and independent review responsibilities. Do not conduct broad security or regression audits, delegate automatically, or perform unauthorized Git operations.

## Task handoff

Use the project's handoff convention. For project-local handoffs, read `.tasks/<task-id>/plan.md` and write only your `implementation.md` in that directory. Record task and requirement IDs, status, tested snapshot, and pending checks or blockers. For uncommitted work, record the base and a source/test diff fingerprint or link to an existing saved diff outside the task directory. Link to check evidence and give the report path in chat.
