# Smoke testing

Use the existing harness to import, initialize, or start the relevant component with minimal test configuration. Bound startup time and use a readiness signal. Check one representative essential operation where the plan requires it, such as a health response, a basic API request, loading a small local model and checking basic inference, or a short workflow sanity check.

Assert the actual readiness or response contract. Use disposable resources, terminate processes during cleanup, and avoid broad functional checks, network calls to production, and expensive workloads.
