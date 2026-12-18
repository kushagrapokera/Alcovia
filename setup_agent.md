# OpenCode agent setup

Run `load-agents` from your project. In a Git checkout, it finds the repository
root even when run from a subdirectory. For a specific directory, use
`load-agents /path/to/project`. The directory can be empty or already contain a
project. The installer uses Python 3 and works with or without Git.

The command installs five profiles in `.opencode/agents/`, complete skill
bundles in `.opencode/skills/`, and starter project rules in `AGENTS.md`.
Existing files with the same paths stay in place. Rerunning fills in missing
files. If a preserved profile or skill has the same name as a bundled one,
compare it with the template and merge desired changes manually.

## Customize a project

Edit files inside that project's `.opencode/` directory. They are regular
copies, so your edits stay with the project. The installer leaves
`~/.config/opencode/` alone. Commit the project-local files if your team should
share the setup. Keep provider credentials in OpenCode's account settings.

| Profile | Purpose |
| --- | --- |
| `orchestrator.md` | User-facing coordination, approval, and sequencing |
| `planner.md` | Requirements, test scenarios, and draft plans |
| `test-writer.md` | Regression tests and before-fix results |
| `coder.md` | Approved production edits and after-fix results |
| `reviewer.md` | Independent assessment and verdict |

- **Instructions** — Edit the Markdown body of the relevant profile.
  Keep the test-first handoff rules aligned across the roles. If your
  project already has an `AGENTS.md`, keep its conventions and add any
  missing task-handoff rules from the workflow below.
- **Models** — Update the profile's `model` key using an ID from
  `opencode models`, optionally followed by `#variant`. The installed
  profiles use OpenCode Go. Connect your Go account in OpenCode and check
  model availability. Orchestrator uses Beam Contributor at `max`, Planner
  uses GLM-5.3 at `high`, and the other roles use DeepSeek V4.1 Flash at
  `high`. For the Orchestrator session, select the model and variant in the
  model picker. An existing session retains its own model selection.
- **Permissions** — Edit the profile's YAML `permissions`. OpenCode applies
  the last matching rule. Test Writer starts with edit access to its
  report and shell access denied. Add narrow exceptions for your test
  files and command after the corresponding deny rules. For example:

```yaml
  - action: edit
    resource: "tests/**"
    effect: allow
  - action: shell
    resource: "python -B -m unittest discover -s tests"
    effect: allow
```

Keep the rule that allows writing `.tasks/*/test-report.md`. Test Writer
needs separate edit exceptions for any assigned fixtures outside your test
directory. Match the approved command to the shell rule. Coder also needs
permission to run that same command. Keep Planner and Reviewer writes limited
to their own handoff files.

## Launch and verify

1. Open OpenCode from the project root. Select **Orchestrator**. The installer
   creates `opencode.jsonc` with this default for projects without a local
   config. If you already have an OpenCode config, you can add
   `"default_agent": "orchestrator"` to it.
2. Run `opencode debug agents --standalone` from that directory to confirm
   Orchestrator appears as primary and the four specialists appear as
   subagents. For changes to an open session's configuration, reopen OpenCode
   and start a fresh session if it still shows the old settings.
3. Ask Orchestrator for a planning-only task first and check that Planner can
   load its skills and write its plan. Use a small reproducible bug to verify
   the full workflow, including provider access and test permissions.

## Work on a task

Tell Orchestrator the behavior you want, how to reproduce the problem, and
any scope constraints. Share one task ID across roles. Each role owns its
handoff in `.tasks/<task-id>/`.

1. **Planner** writes `plan.md` with acceptance criteria, regression
   scenarios, and test ownership. Approve it in the Orchestrator chat
   before test or implementation work begins.
2. **Test Writer** runs existing checks, adds approved regression tests,
   and runs the combined cases against the current production code.
   The existing cases should pass and the new regression should fail on
   the expected assertion. Record the exact command, cases, snapshot and
   outcome in `test-report.md`. Resolve setup errors and unexpected
   outcomes before implementation.
3. **Coder** implements the approved fix, then runs the same command and
   cases with the same tests. Record the passing results in
   `implementation.md`. Test Writer retains ownership of those tests.
4. **Reviewer** matches both sets of evidence to the approved plan and
   records findings and a verdict in `review.md`. Orchestrator reports the
   result and links the handoffs. Keep raw logs and diffs outside the
   task directory and link to them from the appropriate report.

Example prompt:

> Fix the bug where blank display names can be saved. Use the test-first
> workflow. Bring me the draft plan for approval before starting work,
> then show the same regression test failing before the fix and passing
> afterward.

[OpenCode agent settings](https://opencode.ai/docs/agents/) ·
[OpenCode skills](https://opencode.ai/docs/skills/) ·
[OpenCode permissions](https://opencode.ai/docs/permissions/)
