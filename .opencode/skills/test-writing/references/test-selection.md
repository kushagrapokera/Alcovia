# Select a test for the planned scenario

- Start with the observable outcome. Pick the lowest boundary that can fail for the behavior the scenario describes. Use a unit test for isolated decisions or transformations, integration for a component interaction, smoke for initialization, and end to end for an outcome that depends on the whole workflow.
- Use functional and acceptance checks at whichever level can demonstrate the required behavior. Boundary and negative cases are input choices. A regression case belongs at the level where the reported defect manifests.
- Use API or contract tests when wire behavior or an interface guarantee matters, and generated inputs when a documented invariant warrants them. Add higher-level coverage only when it can catch a distinct failure.
- Treat the testing pyramid as guidance about feedback cost. Consider startup time, processes, I/O, network calls, credentials, and fixture maintenance. Use no fixed ratios, coverage targets, or case counts.
- Prefer the existing runner and locally available test tools. If a specialized capability is unavailable, use a sufficient existing approach or report the limitation and the proposed dependency.
