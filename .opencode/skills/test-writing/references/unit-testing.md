# Unit testing

Arrange the smallest valid fixture, call the public function or component, and assert the observable result. Follow the project's equivalent of Arrange–Act–Assert. Name cases by the condition and outcome. Assert specific values, state changes, or error types and stable error fields. Check interactions when the interaction itself is the documented behavior.

Parameterize cases that share a setup and assertion. For a documented limit, use the boundary and relevant inputs on either side. For rejection, isolate the invalid field and check any promised absence of side effects. For exceptions, keep the action under the exception assertion narrow so fixture failures cannot satisfy it.

Use fresh state, controlled time or seeds, and deterministic local fixtures. Prefer real cheap dependencies, then a lightweight fake or stub at a boundary. For a bug regression, use the smallest input that triggers the reported symptom and assert the corrected outcome from the requirement.
