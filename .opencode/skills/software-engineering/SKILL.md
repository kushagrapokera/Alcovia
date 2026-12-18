---
name: software-engineering
description: Apply maintainable engineering practices while implementing approved production changes. Use for decisions about repository structure, code boundaries, interfaces, readability, and documentation.
---

# Software engineering

Use during an assigned production change. Start from the approved behavior, relevant project instructions, and the nearest working examples.

- Put files where callers and maintainers expect them. Keep responsibilities cohesive and separate I/O, orchestration, and decisions when the existing architecture or change warrants it. Split unrelated responsibilities when they obstruct understanding or reuse.
- Reuse an existing component when its actual contract fits. Consolidate duplicated behavior when callers share the same rule and can evolve together. Apply DRY, KISS, YAGNI, SOLID, and separation of concerns in proportion to the problems they solve. Add an abstraction or dependency only for a demonstrated need.
- Preserve public, data, and configuration contracts unless an approved change requires otherwise. Follow normal entry points and account for existing callers and stored data. Use the project's type system and data models to encode invariants, and validate untrusted input at established boundaries.
- Prefer descriptive domain names and readable control flow. Document non-obvious invariants, compatibility choices, and public behavior where consumers look for it. Use the existing decision-record convention when a durable architectural choice warrants one.
- For data or ML code, respect schema, artifact, and model interface versions. Keep transformations and runtime I/O separable where it helps correctness or reproducibility.

Check the relevant callers and existing verification for your own change as you work. Stop once the approved behavior and necessary documentation are implemented. Report relevant compatibility decisions or blockers in the normal handoff. Add or update focused regression tests for the requested behavior only when the assignment includes those tests. Leave separately assigned tests to their owner. Avoid unrelated restructuring, independent review, and unauthorized Git operations.
