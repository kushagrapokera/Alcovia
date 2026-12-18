---
name: logging-and-reliability
description: Implement proportionate logging, input and configuration validation, failure handling, bounded retries, and resource cleanup in an approved production change.
license: MIT
---

# Logging and reliability

Use when a change introduces or modifies a failure boundary, external dependency, configuration value, or resource lifecycle. Inspect the approved behavior and existing logging, configuration, and error conventions first.

1. Identify observable failure modes and recovery expectations. Validate data at ingress and parse configuration with explicit defaults and clear startup errors for invalid required values. Use the project's configuration and secret mechanisms.
2. Use existing error types and logging facilities. Catch failures where the code can recover, translate them to the public contract, or add useful context. Preserve the underlying cause where supported. Use debug for diagnostics, info for significant normal events, warn for degraded or recoverable events, and error for failed operations requiring attention. Follow local conventions and avoid logging one failure at every layer.
3. Prefer structured events where supported. Include bounded, useful context such as operation, correlation ID, outcome, or error category. Redact before emission. Exclude credentials, raw sensitive inputs and outputs, and unnecessary personal data. Apply the same rule to exception details and ML or LLM payloads.
4. Give external calls explicit deadlines or timeouts where applicable. Retry only eligible transient failures under a bounded attempt and time budget. Use backoff and jitter when appropriate, respect cancellation and applicable retry hints, and retry writes only when idempotency or deduplication is established. Surface terminal failures consistently.
5. Release resources on success, failure, and cancellation using the project's cleanup patterns. Preserve consistent state after partial failure and use the established transaction or compensation mechanism where relevant.
6. Check the intended failure path with safe existing checks and inspect actual output where practical. Stop when the scoped behavior and useful signals are supported by evidence. Report any unverified paths and missing coverage to the appropriate owner.

Keep changes proportional. Reuse existing instrumentation and avoid introducing monitoring infrastructure or broad incident response work. Work within the approved scope. Add or update focused regression tests only when the assignment includes those tests. Leave separately assigned tests and independent review to their owners.
