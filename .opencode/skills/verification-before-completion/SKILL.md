---
name: verification-before-completion
description: Verify evidence before claiming work is complete, fixed, or passing. Use when reviewing a completion report, assessing validation results, or preparing a status handoff.
---

# Verification before completion

Adapted from Superpowers. See the included LICENSE.

1. **Scope the claim.** Identify the change, snapshot, and smallest check or direct inspection that supports the claim. During review, keep reviewed files read-only and limit writes to the authorized report. Run only safe, permitted checks.
2. **Inspect evidence.** Check the tested snapshot, scope, relevant inputs and configuration, and observed result, including failures and skips. Attribute external evidence to the runner and cite the original record. Report a pass on a specific snapshot only when the evidence covers that snapshot. An earlier result can inform the assessment when relevant inputs are unchanged. State which snapshot was actually tested.
3. **Rerun when warranted.** Run a focused check when relevant inputs changed, required evidence is missing, or independent execution would resolve a material uncertainty. Name the reason before rerunning. If the check is blocked, report what remains unverified and why.
4. **Record and report.** For each check you run, use one record with the tested snapshot, command, scope, outcome, and log link if available. Use the existing role note or task reply, or link to an equivalent log. State only what the evidence supports and link to that evidence in later reports.

For a regression test, an observed pass supports the current behavior. An observed failure for the expected reason before the fix followed by a pass after it also shows that the test catches the original defect. Cite the evidence for each snapshot.
