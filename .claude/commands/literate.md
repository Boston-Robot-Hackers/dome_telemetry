---
description: Regenerate the literate docs that are stale, on demand
allowed-tools: Bash(git log *) Bash(git diff *) Bash(git ls-files *) Read Edit Write Glob Grep
---
Bring the literate docs in `process/01-literate/` up to date. Run this when a
feature closes, before handing the code to someone, or when asked. It is never
part of `/checkpoint`.

$ARGUMENTS may name one module or doc; then do only that one.

1. Read `.claude/literate.md` (the prompt) and the list in CLAUDE.md of
   modules that get no literate doc, if there is one.
2. Find the stale docs: a doc is stale when a source module it covers has a
   commit, or an uncommitted change, later than the doc's `generated` date in
   its frontmatter. Each doc names the modules it covers.
3. Find covered-but-undocumented modules: source modules that are not on the
   no-doc list and that no doc covers.
4. Show both lists and what you intend to regenerate. **Wait for the user's
   go** unless they already named the module.
5. For each one, apply the prompt to the current source, write the doc, bump
   its `version` and set `generated` to today.
6. Do not touch a doc whose modules have not changed. Do not commit; the next
   `/checkpoint` carries the docs with everything else.
