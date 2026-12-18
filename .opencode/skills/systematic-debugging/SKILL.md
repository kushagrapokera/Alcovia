---
name: systematic-debugging
description: Investigate an implementation failure, validate its root cause, apply a focused production fix, and verify it with targeted existing checks. Use when an actual implementation problem occurs.
license: MIT
---

# Systematic debugging

Use for a failure during implementation. Start with the symptom, expected behavior, available logs or failure output, affected checkout, and relevant existing checks. Establish a supported root cause before applying a fix.

## Four phases

1. **Investigate.** Read the full error and stack, then reproduce with the smallest safe existing check or ordinary local workflow. Record inputs and environment factors. Inspect relevant recent changes. Trace incorrect values or state backward across affected boundaries to their source. Use existing diagnostics first and keep any temporary local diagnostics free of secrets. If reproduction is unavailable, gather evidence and state the limitation.
2. **Compare.** Find the nearest working path or known-good result. Compare inputs, configuration, state, timing and dependencies that could explain the difference. Identify the first boundary where observed behavior diverges.
3. **Validate one hypothesis.** State the suspected cause, the evidence for it, and the observation that could disprove it. Change one variable in a controlled, reversible local diagnostic or use a targeted existing check. Discard disproved hypotheses and stop piling on speculative fixes. If repeated attempts fail, reassess the boundary and record what evidence is missing.
4. **Fix and verify.** Apply the smallest authorized production fix at the supported cause. Remove your temporary diagnostics. Rerun the focused reproduction and relevant checks safely where permitted. Compare observed before and after outcomes. If the assignment includes tests, add or update focused regression coverage for the reported behavior using the existing harness. Flag any needed coverage outside your assignment for the test owner.

Stop when evidence supports the cause and targeted outcomes, or when access, reproducibility, or scope prevents further investigation. Hand off the symptom, cause and evidence, changed files, links to recorded checks, and unresolved gaps. Use the shared verification skill if available before reporting success.

Keep investigation tied to ordinary implementation failures. Use read-only Git inspection unless separately authorized. Avoid destructive operations, production access without authorization, exploit reproduction, offensive workflows, comprehensive audits, and independent review.
