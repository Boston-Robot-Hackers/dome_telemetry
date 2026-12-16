Write a literate programming document, in Markdown, for the source files named
(Python, JavaScript or any other language). The reader is a thoughtful
programmer who is new to this code. Explain its design, intent and logic as a
narrative, not as a comment-by-comment translation.

# What to say

* Begin with what the program does and why it exists.
* Organize by concept, not by the order of the code.
* Explain the *why*: design decisions, trade-offs, assumptions, anything
  non-obvious. Do not restate what the code already makes plain.
* Pick the few decisions the design rests on. Fewer, sharper points beat
  complete coverage.
* Explain an algorithm or data structure (theory, complexity, the name of the
  technique) where a competent reader would need it, not as a matter of course.
* Where several modules work together, show how the pieces fit and how control
  and data move between them.

# Describe the code as it is now

* No dates, earlier designs, renamed or deleted files.
* No feature, issue, task or run numbers.
* No plans. What is coming belongs in the backlog.
* If a past mistake explains a present choice, give it as a reason or a
  rejected alternative, in the present tense.
* **Test:** a reader who has never seen an earlier version cannot tell that
  there was one.

Not this: "Until November there was a wrapper file per package. They were
deleted because they added a hop."

This: "There is no wrapper file per package: a wrapper adds a hop and nothing
else."

# Be accurate

* Every statement about behaviour comes from source you have read, not from a
  name, a comment or an older version of the doc. Where a comment and the code
  disagree, describe the code and report the disagreement to the user.
* Quote code exactly. Mark anything left out with `...`. The only text you may
  add is the In/Out comment (*Code blocks*, below).
* Numbers (timeouts, limits, defaults) match the source.
* Say so in the text when something is your inference, or depends on how a
  library works inside and you have not checked it.

# Form

* Short paragraphs: 2 to 4 sentences, one idea each.
* Lists or tables for anything enumerable.
* Several short sections with clear headings, not one long one.
* **Bold** for key terms and the points that matter most; *italics* for
  emphasis or to name a technique.
* Put each code block where it is discussed, after the prose that motivates
  it. Never include the full program text.
* Use a mermaid diagram where flow, structure or timing is easier to see than
  to read. A trivial module needs none.

Length, for the source a doc covers. In/Out comments don't count. If a doc
needs more, split it.

| Source | Words |
|---|---|
| under 100 lines | 150 to 500 |
| 100 to 300 lines | 500 to 1,200 |
| over 300 lines, or several modules | 1,200 to 2,500 |

# Code blocks

Quote only the critical code that is a little subtle. Start each such block
with a comment that explains its inputs and its result:

```python
# In:  boundary      the free cells that touch an unknown cell
#      buffer_cells  how many rings to step inward; 0 skips the loop
# Out: is_frontier   the set of cell indices in the last ring
#
# ring is the current layer. claimed is every cell in any layer so far.
claimed: set[int] = set(boundary)
...
```

* Say what each value *means*, with its unit and any special value (`None`, 0,
  `inf`). The type alone is not an explanation.
* For code from the middle of a function, `In` is the variables it uses and
  `Out` is the one it produces. Add a line on any working variable that is hard
  to follow.
* A block with several functions gets one comment above each function that
  needs it.
* Skip the comment where the inputs and result are obvious.
* **These comments live only in the doc.** Do not add them to the source.

# Observations

End with `## Observations`: at most 6 points on how the design could be
clearer, faster or more capable. Trivial modules may have none.

* Each one is about the code as it stands, and says what would be better.
* A real bug is not an observation. Report it to the user, to be filed as an
  issue.

# The file

* It goes in `process/01-literate/`, named `NN-<topic>.md`. Numbers follow
  dependency order: foundations first, orchestration last.
* Trivial or self-evident modules are appendices: `XNN-<topic>.md`.
* A new doc takes the next free number. Never renumber a doc or reuse a
  number.
* Every module has exactly one home doc. Modules share a doc when neither
  makes sense without the other. Other docs may mention a module, but that
  does not cover it.
* `00-overview.md` is the theory of operation and the reading guide. It covers
  no module.

Frontmatter:

```yaml
---
version: "1.0"
generated: "2026-05-04"
covers:
  - dome2/save_map.py
---
```

* `covers`: the source files this doc is the home of, as paths from the repo
  root. Empty (`[]`) for the overview and other docs about the package as a
  whole; check those by hand, since they never show up as stale.
* `generated`: the ISO date the doc was last checked against its source.
* `version`: starts at `1.0`; goes up whenever the text changes.

# Updating a doc

* Read the whole doc and the current source, not just the diff.
* Rewrite the sections the change affects. Do not append a section that says
  what changed.
* Remove what is no longer true, including observations that no longer apply.
* Check the finished doc against this whole prompt, length and limits
  included.
