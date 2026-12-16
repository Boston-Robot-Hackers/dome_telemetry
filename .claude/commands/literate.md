---
description: Write the missing literate docs and update the stale ones, on demand
allowed-tools: Bash(git log *) Bash(git diff *) Bash(git ls-files *) Read Edit Write Glob Grep
---
Bring the literate docs in `process/01-literate/` up to date. Run this when a
feature closes, before handing the code to someone, or when asked. It is never
part of `/checkpoint`.

$ARGUMENTS may name one module or doc; then do only that one.

1. Read `.claude/literate.md` (the prompt) and the list in CLAUDE.md of
   modules that get no literate doc, if there is one.
2. Read the `covers` list in every doc's frontmatter. It is the only record of
   what a doc covers; a mention in the text does not count. If docs have no
   `covers`, propose the lists and have the user approve them first.
3. List the **problems in the lists**: a path that does not exist, or a module
   that two docs cover.
4. List the **missing docs**: source modules that are in no `covers` list and
   not on the no-doc list. Tests and empty `__init__` files never count.
5. List the **stale docs**: a covered file has a commit on or after the doc's
   `generated` date, or an uncommitted change, that the doc does not reflect.
   Read the diff. Changes to the `Version`, `Created` and `Updated` header
   lines alone do not count.
6. Show the three lists and what you intend to write. **Wait for the user's
   go** unless they already named the module.
7. For each doc, apply the prompt to the current source. Set `generated` to
   today, and raise `version` if the text changed.
8. Check each finished doc against its source and the prompt: quoted code,
   numbers, names, length, and no history.
9. Report what was written, and any bug or any comment that disagrees with the
   code. Do not touch a doc that is not stale. Do not commit; the next
   `/checkpoint` carries the docs with everything else.

If the user asks for the PDF, follow `.claude/literate_pdf.md`.
