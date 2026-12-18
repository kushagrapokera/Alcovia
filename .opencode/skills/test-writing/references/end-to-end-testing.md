# End-to-end testing

Use the project's existing harness when the planned outcome depends on a complete user workflow. Seed a minimal isolated environment with synthetic state. Drive normal user entry points and assert the visible outcome or the promised externally observable state change.

Prefer accessible roles, labels, or established stable selectors. Wait for bounded observable conditions or supported synchronization primitives. Avoid fixed sleeps and shared mutable accounts. Clean up state and processes even after failures. Move assertions that a narrower test can adequately cover to that level. Adding automation frameworks requires authorization.
