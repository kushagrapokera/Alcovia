# Property-based testing

Adapted from [Trail of Bits Property-Based Testing](https://github.com/trailofbits/skills/blob/149d7b21f4067765b82e67029730b42d228ef4b4/plugins/property-based-testing/skills/property-based-testing/SKILL.md). This adaptation is licensed under [CC BY-SA 4.0](../LICENSE-CC-BY-SA-4.0). It limits the method to approved test scenarios and existing test seams.

Use an existing generator library when the planned contract supports a meaningful property over a range of inputs. Choose an invariant, an independent reference result, a serialization round trip, idempotence, or an algebraic relation. Compare semantic equivalence when a transformation normalizes values. An easily verified result may need more than one assertion, such as ordering and preservation of elements.

Generate within the actual domain. Build preconditions into the strategy, include relevant boundaries, and test invalid domains separately when required. Avoid comparing two expressions that share the same defect or filters that prevent meaningful cases from running. Use bounded case counts and sizes. Preserve the smallest failing example and record the seed, replay token or equivalent if available. Keep an explicit regression example when useful.

When no meaningful property or existing test seam is available, use concrete cases or report the limitation. Seek authorization before introducing a library and leave production changes to the implementer.
