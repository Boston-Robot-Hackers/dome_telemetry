---
description: Run tests, update docs, commit and push
allowed-tools: Bash(git add *) Bash(git commit *) Bash(git push *) Bash(git diff *) Bash(git ls-files *) Bash(uv run pytest *) Bash(uv run ruff *) Bash(make *) Read Edit Write Glob
---
Run a full checkpoint in this order:

- Run all tests: `uv run pytest`
- Run `uv run ruff check` and `uv run ruff format --check` on changed `.py` files
  only (staged, unstaged, and untracked — never the whole repo); fix any
  violations before continuing
- Update current.md's `## Open` section following `.claude/process.md`'s
  *current.md* rules: replace the `### Status when we left off` subsection with this
  session's, fold the previous one's still-open items into the grouped lists,
  move completed items to `process/02-doc/history.md` and durable facts to
  `process/02-doc/notes.md`; keep the file within its size budget
- If any `.py` file changed, read `.claude/style_guide.md` and review the changed
  code against its judgment rules (design, error handling, naming semantics).
  With no code changes, skip this and do not read the style guide
- List the literate docs that are stale (a source module they cover has changed
  since the doc's `generated` date), leaving out any module CLAUDE.md says gets
  no literate doc. Do **not** regenerate them: that is `/literate`'s job, run
  on demand
- If CLAUDE.md says this repo is part of a larger project, run the backlog
  command it names and report its `CHECK` lines and any items marked `[new]`.
  Propose rank-file changes (a closed item's block to delete, a `Now` line
  that this session made out of date); change the file only with the user's
  approval, per `.claude/process.md`'s *larger projects*
- If the project has a `CHANGELOG.txt`, propose one line for what is being
  pushed, per `.claude/process.md`'s *Changelog* rule, or say why none is
  needed; wait for the user to approve or rewrite it, then add it
- Create a commit (no need for a pull request)
- Push to github