---
allowed-tools: Read Write Glob
---
Create a new feature and its matching task file for: $ARGUMENTS

1. Read `process/02-doc/spec.md`. If the request contradicts or isn't covered by
   the spec, stop and say so instead of creating files.
2. Scan `process/03-features/{notdone,done,deferred}/` for existing `FNN-*.md`
   files and `process/04-tasks/{notdone,done,deferred}/` for `TFNN-*.md` files.
   Take the highest `NN` found across both, add 1, zero-pad to two digits. Start
   at `01` if none exist.
3. Pick a short kebab-case slug from the request.
4. Copy `process/03-features/template.md` to
   `process/03-features/notdone/FNN-<slug>.md`. Fill in the feature number,
   priority, description, and demo steps — do not leave template placeholders
   unfilled. Set `Tasks File Created: yes`.
5. Copy `process/04-tasks/template.md` to
   `process/04-tasks/notdone/TFNN-<slug>.md`. Break the
   feature into concrete, testable steps per `.claude/process.md`'s tasks rules:
   every step says what its test will check where feasible (record why when
   not); the tests are written once, in a dedicated test-writing task, after
   the behaviour has settled; and never include a "regenerate literate docs"
   task.

**Process gate:** After both files are created, stop and present the plan. Do
not write any code or content until the user gives explicit approval to
proceed.
