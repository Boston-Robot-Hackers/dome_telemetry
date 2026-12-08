---
description: Orient for this session — read context, summarize open work, wait for approval
allowed-tools: Read Glob Grep Bash(make *)
---
To orient for this session do every step listed here:

1. Read `process/02-doc/current.md`. The SessionStart hook has already printed
   its `### Status when we left off` subsection: if that is in context and complete, find
   the second `### ` heading with Grep and read from there on. If it is missing
   or cut short, read the whole file. `.claude/process.md` is already loaded
   through CLAUDE.md; read it only if it is not in context.
2. Do **not** read `.claude/style_guide.md` or `process/02-doc/notes.md` now.
   Read the style guide before writing or reviewing code, and `notes.md` when
   a task touches what it covers.
3. If CLAUDE.md says this repo is part of a larger project, run the backlog
   command it names (`.claude/process.md`, *larger projects*). Show the ranked
   table, any `CHECK` lines and any items marked `[new]`. Do not print the
   rest of the unranked list.
4. If current.md clearly states what is in progress and what the next task is,
   summarize it and stop — skip steps 5 and 6.
5. Otherwise, list files in process/03-features/notdone/ and read each one.
6. List files in process/04-tasks/notdone/ and read each one.
7. Summarize: open features, next tasks, what was in progress.

**Process gate:** After the summary, stop. Do not write any code or content until the user has given explicit approval to proceed.
