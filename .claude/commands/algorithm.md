---
description: Write or update the explainer for one Subsystem
allowed-tools: Bash(git log *) Bash(git diff *) Bash(git ls-files *) Bash(/usr/bin/python3 *) Bash(uv run *) Bash(node .claude/pdf/build.js *) Read Edit Write Glob Grep
---
Write or update the explainer for one Subsystem in `process/06-algorithms/`. These are
for the user, about the Subsystems they want to understand; write one only
when asked.

$ARGUMENTS names the Subsystem, in the user's words. With no argument, list the
docs that exist, say which are stale, and stop.

1. Read `.claude/algorithm.md` (the prompt).
2. Find the Subsystem's edges: its inputs, its one main result, and the stages
   between. Read every source file the data passes through, and the results
   files for the runs that tested it, if there are any.
3. Show the user the plan before writing: the one-sentence `system` line, the
   stages in order, and the files it touches. **Wait for the user's go.**
4. Quote numbers from the results files where they have them. Any other
   number is a new measurement: propose it in the plan, and once the user
   agrees, run the code on the recorded run or the stored data. Keep throwaway scripts in the scratchpad, not in the
   repo.
5. Write the doc by applying the prompt. Make the pictures from real data.
6. Check the finished doc against the source and the prompt: every number,
   every stage's inputs and outputs, every record (one name, one definition,
   every mention linked, no link without a definition), the section order, the length
   against the soft limit of about 10 PDF pages, and no file name outside the
   last table and the opening sentences of the listings.
7. Build the PDF: `node .claude/pdf/build.js process/06-algorithms/<name>.md`
   (run `npm install` in `.claude/pdf/` once per clone). Look at its first
   pages: every diagram drawn, under its heading, readable, and no blank page.
   Count the pages against the soft limit.
8. Report what was written, any place the code and its comments or results
   files disagree, any bug found, and anything in the prompt that was
   unclear or got in the way. Do not commit.
