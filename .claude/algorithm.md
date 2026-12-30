Explain one Subsystem. The capital marks a meaning specific to these docs,
defined below. "Algorithm" keeps its ordinary meaning.

The reader is a knowledgeable software engineer. Don't explain common data
structures or algorithms (a linked list, a hash table, a bitmap) or common
mathematical operations.

Write it like a short conference paper: enough detail that a reader could
rebuild the method and predict its behaviour, and nothing below that. Leave
out what a competent reader would assume, what doesn't change the results,
and anything the code already records.

# What a Subsystem is

* A **Subsystem** is a set of methods, classes and data structures that work
  together toward one broad goal. It turns specific inputs into one main
  result: "Inputs: depth images and the robot's path. Outputs: a list of
  objects on the map", or "Inputs: donation records and the gift rule.
  Outputs: a retention table by gift size." Inputs may join at any stage.
* **The words are always "Inputs" and "Outputs"**, in headings, table
  columns, listings and the `system` line. Never "goes in", "comes out",
  "In" or "Out".
* It is made of one or more **stages**. Each stage has inputs and outputs,
  assumes things about its inputs, and uses one or more algorithms.
* **A Subsystem is one subpackage**: a folder of the package, with the
  code that turns those inputs into that result. It is a part of one
  package, not one of the packages of a larger project, and it need not run
  on its own: it may be a library or a tool run afterwards. A package
  usually holds several. Where the code is not yet in subpackages, where to
  draw the boundary is a judgment, but parts that share no data are always
  separate Subsystems, each with its own doc.

# What to include, in this order

1. **Title, version line and abstract.** The title names the Subsystem.
   Under it, one line in italics gives the version number and the date of
   the last update, the same as in the frontmatter, which the PDF does not
   show: *Version 3. Last updated 2026-12-22.* The abstract, one or two
   short paragraphs, gives in this order:
   * the overall purpose: what problem the Subsystem solves, and why
     the obvious approach is not enough;
   * an outline of the approach;
   * the inputs and outputs, at a high level: what each one is, which stage
     or system produces each input, and which consumes each output.

   No literature references here: a method is cited in the stage section
   that describes it. Limitations do not belong here either: they too go in
   the stage sections.
2. **The stages.** A diagram of the stages, then a table with one row per
   stage: its inputs, its outputs, and what it assumes about its inputs.
   The assumptions matter most: they are where interlocking parts break.
3. **One section per stage**, in the order the data flows, each with:
   * **The idea**, in a paragraph.
   * **The data structures**, each as a table (see *How to write it*),
     with a diagram if necessary. Remove unneeded detail. Say what is input
     and what is output.
   * **The specific algorithms**, without unnecessary detail, as
     pseudocode (see *Pseudocode* below), never as Python or any other
     programming language.
   * **Tunable constants**: only the constants that decide the outcome,
     each with its value and how it was chosen (measured, fitted to one run,
     a guess). The section and the table's first column both carry this
     name; not every constant is a threshold.
   * **What it gets wrong on its own**, with the reason.
4. **References**, if any: the literature the doc cites.
5. **Where it lives.** A table at the very end: stage, file, function.
   It lists every source file the Subsystem lives in, as paths from the
   repo root. One line under it names the `checked` commit, the one the doc
   was last compared against: "Checked against commit `85e52be`." File names
   appear only here and in the reference that ends each pseudocode listing's
   opening sentence.

There is no Results section. An explainer describes the algorithms; how
well the Subsystem did on a run is not part of it. A measurement appears only
where it explains a choice: how a Tunable constant was set, or why a
stage gets something wrong.

# How to write it

* **Register: a technical paper.** Third person, present tense, no "we"
  and no "you". Precise nouns, never "things" or "stuff". No
  conversational turns such as "in go", "out come" or "so".
* **No framework.** Describe the data and what is done to it (points,
  poses, records, amounts, dates, sets), not the framework's parts (nodes,
  topics and callbacks; widgets, reruns and caches). If the framework
  imposes a real constraint (data arrives late, out of order, at a fixed
  rate, or is a day old), state the constraint in plain terms.
* **Data structures before algorithms.** Every name the pseudocode uses
  (an input, an intermediate, an output, a field) is described first, under
  that exact name: what it holds,
  its shape and units, and what a missing or empty value means. Show
  real values from a run where possible. A diagram, where one is needed, is
  simplified, and a schematic is labelled as one. Neither names nor data are made up.
* **One format for every data structure: a table.** One row per field,
  with columns *Field*, *Kind* and *Holds*; no *Unit* column. *Kind* says
  whether the field is a scalar, a pair, a list (of what), an array (with
  its shape) or a boolean, and ends with its unit after a comma where it
  has one: "scalar, m", "array (4, 4), m and rotation". Each named structure opens with a label in bold on
  a line of its own, with its name as an anchor,
  `**Data structure: <a id="catalog" class="def">Catalog</a>**`, then a
  sentence saying what it is, its name in the code and whether it is input
  or output, then the table.
* **Every data structure a doc mentions is defined in that doc**, under
  its label, and every mention uses the label's exact spelling and
  capitalization (a plural adds only "s"). The label's spelling is the
  class's, where the code has a class (see the next rule). A structure whose fields the
  doc's algorithms read gets a table of those fields. One that is only
  mentioned gets the label and one sentence: what it is, which Subsystem
  produces it, and its name in the code; no table. A structure the code
  has no class for (a Depth Image is `depth_mm` and `intrinsics`, passed
  together) says so and names the values it travels as. The overview is
  exempt from the blocks, not from the spelling. A structure is never described in a sentence in one
  place and a table in another. Real values from a run follow the table.
* **A record has one name, one definition, and a link from every mention.**
  A *record* is anything with named fields: a class in the code, a
  dictionary or table row with a fixed shape, a record of an outside system.
  * **One spelling everywhere, and the code wins.** A record that is a class
    in the code is written with the class's exact name (`SoldSummary` in the
    code is SoldSummary in the doc, never "Sold Summary"). A record of an
    outside system keeps that system's name for it. A record with no name
    in the code gets one name here; say in the report that it has none, so
    that a class or `TypedDict` can be added. Never two names for one
    record.
  * **One definition.** The record's "Data structure:" label holds its
    name as an anchor: `**Data structure: <a id="soldsummary"
    class="def">SoldSummary</a>**`. The id is the name in lower case,
    spaces as hyphens.
  * **Every other mention is a link to it**, singular, plural or possessive:
    `[SoldSummary](#soldsummary)`, `[Order Lines](#order-line)`,
    `[Order Line](#order-line)'s`. Every mention, not only the first, in
    prose, tables and listings. The PDF stylesheet sets the definition and
    the links bold and underlined; do not add bold, `<u>` or backticks.
  * **Left plain:** headings, the text inside a diagram, the `system` line,
    and a stage whose name is the same words as a record.
  * **A record defined in another explainer** cannot be linked, since links
    between two PDFs do not work. It is defined again here, under its own
    label and anchor (every doc stands alone), and its mentions link to
    that.
* **Capitalize every defined term.** A noun that names something this doc
  or another explainer defines (a data structure, a stage, a term such as
  Sighting, Catalog, Proposer, Gate, Gift or Donor) is capitalized wherever it appears:
  title, headings, tables, captions and running prose. The lowercase word
  keeps its ordinary meaning: an object is a physical thing in the room,
  an Object an entry in the Catalog. States and verbs (promoted, dropped,
  joined) stay lowercase.
* **Code font for every name from the code.** A variable, field, function
  or class name is set in backticks every time it appears in the prose,
  not only the first. Two exceptions: inside pseudocode, names are italic
  and function names are upper case; and the name of a record is a link
  (see above), not code font.
* **American spelling** in prose: catalog, center, neighbor, meter. A name
  from the code keeps the code's spelling.
* **Name each input for what it is** (an image, a list of points, a pose,
  a list of gifts, a date range), never with an umbrella word such as "observations" or "data". When two
  inputs differ in kind, say so.
* **Plain reasons, not locations.** When a rule names a place or a number
  (an image edge, a margin, a cutoff date, a dollar amount), say first what it is for, then where.
* **Pictures the reader can read at a glance**, made from real data. Show
  the data the way the reader already sees it: a photograph with overlays
  and not a false-colour depth map, positions on the floor plan the reader
  knows, the chart or table as the page draws it. Every mark
  is explained in the caption.
* **Define each term once**, inline where it is first used, including in
  the abstract, in plain words, with its unit. Use the code's name for a thing only after saying what it
  is. Never explain a term by pointing at the code.
* **Mark what is known and how.** Measured on a run, checked by a test, read
  from the code, or inferred. A threshold fitted to a single run or a single year is
  labelled as such.
* **No history**, except a rejected design whose failure explains the
  present one, in a sentence or two in its stage. No dates, apart from the
  version line, and no feature, task or issue numbers; run and dataset names are fine.

# Pseudocode

Pseudocode is typeset Markdown that reads like the algorithm listing of a
paper, not like a program. It is never put in a code fence.

* **One listing per function.** It opens with a bold label: the word
  Algorithm, the listing's number in the doc, counting from 1 in the order
  the listings appear, and the function's name in upper case, underscores
  turned to hyphens (`drop_depth_steps` is **Algorithm 3.
  DROP-DEPTH-STEPS.**), followed on the same line by one sentence on
  what it does. The sentence ends with the file name and the line the
  function starts on, in parentheses and in code font, as of the `checked`
  commit: "Measure one Cluster (`proposer.py:269`)." Where the function is
  called, its name is written the same way, upper case and not italic:
  DROP-DEPTH-STEPS(*depth_mm*).
* **Listings are ruled off.** A horizontal rule (`---`, with a blank line
  before and after) separates each listing from the one before it in the
  same section; none before the first. The numbers do not start again in
  a new section.
* **Inputs and outputs next**, as a bulleted list: one **Inputs:** or
  **Outputs:** item per name, each with what it holds, its shape and its unit.
* **Steps as a numbered list.** A nested numbered list is the body of a
  loop or a condition; indentation is never made with spaces.
* **Bold for keywords**: **for each … do**, **if … then**, **drop … if**,
  **unless**, **keep only**.
* **Italics for every other name**: a variable, a field (*candidate.size_m*) or a
  coordinate (*x*, *y*, *z*). The names are those of the data-structure
  tables.
* **The code's own names.** A listing corresponds to one function in the
  code and carries that function's name, in upper case as above. Its
  inputs, outputs, intermediates and fields carry the names the code gives
  them, with the code's spelling (*nearest_mm*, *members*, *centre_x_m*). A name is never
  renamed, shortened or invented for the doc. A step the code does with no
  named variable is written in plain language, with no name.
* **Mathematical notation, not library calls.** ← for assignment, and
  ≤, ≥, −, ·, ×, √ and superscripts for arithmetic. An operation a library
  would do is stated as what it does: "the smallest reading in the 3×3
  window around the pixel", not a filter call.
* **Plain language for whole-collection steps** ("number the groups of
  occupied cells that touch, corners included"), with the known
  algorithm's name in parentheses where there is one.
* **Constants appear as values with units** (50 mm, 0.04 m), not as their
  names; the Tunable constants table gives each name.
* **A filter is one line per rule**, each with its constant, and a few
  words on what the rule is for where that is not obvious.

# Be accurate

* Every stage is checked against the source as it is now. Where the doc and
  the code disagree, the code is right, and the disagreement goes to the
  user.
* Constants match the source.
* A number from a run is quoted from the results files or the project's
  stored data, where they have it.
  Otherwise it is a new measurement: proposed in the plan, and run only once
  the user agrees. Say which run or script it comes from.
* A real bug found while writing is reported to the user, not written into
  the doc.
* Every stated reason ("so that", "because") is checked with a worked
  example in real numbers before it is written. A reason is never copied
  from a code comment: comments go wrong too. If the example contradicts
  the comment, the comment is reported to the user.

# Form

* About 10 pages as a PDF, as a soft limit. Explaining the data structures
  fully comes before staying under it. A doc that runs over is cut first
  (repetition and detail below the paper's level, never a data structure);
  if it is still well over, consider splitting it at a stage boundary into
  two Subsystems.
* Diagrams: Mermaid for stages and flows, an image in `img/` made from
  real data for anything spatial, a table for numeric grids. Never a
  fixed-width text diagram.
* Short paragraphs, one idea each. Tables for anything enumerable.
* **Compact tables.** A table is set tight: a rule under the header row
  and no line between the rows, with little padding. The PDF takes this
  from the PDF stylesheet (`.claude/pdf/markdown-pdf.css`), which also
  limits the size of diagrams and styles record names; do not undo it with HTML or inline
  styles in the doc. Keep each cell to a phrase, so a row stays one or
  two lines high; a cell that needs a sentence or more belongs in the
  prose under the table.
* The writing rules of `.claude/process.md` apply.

# The file

* `process/06-algorithms/<subsystem>.md`, named for what it does.
  Images go in `process/06-algorithms/img/`.
* Frontmatter, these three fields only: `system` (one line in double
  quotes, `"Inputs: …. Outputs: …."`), `version` (a whole number, 1 for a new doc, raised
  by 1 each time the doc is updated) and `last_update` (the date of that
  update, YYYY-MM-DD). No references of any kind: no literature, no commit.
* **Every doc stands alone.** A reader who opens only one explainer can
  follow it: terms and data structures from other Subsystems are defined
  again where this doc uses them, not left to a link. A stage or
  Subsystem from another doc, when named, gets one sentence where it
  first appears: what it does to produce this doc's input or consume its
  output, and the title of the doc that describes it, in italics.
* **Overview docs.** Several Subsystems that feed one another get one
  overview, named `<chain>-overview.md` so it reads as one:
  title, version line and abstract as above, a diagram of how they connect,
  and a table of the Subsystems with each one's inputs, outputs and doc,
  each doc named by its title in italics. Each Subsystem doc in turn names
  the overview by its title, in a sentence closing its abstract. References
  between docs are textual, never Markdown links. No
  stage detail and no references. It has no *Where it lives* table, so it is never stale; update it when a doc
  in its table is added, renamed or split.
* A doc is stale when `git diff` from its `checked` commit, over the files
  in its *Where it lives* table, shows a change in behaviour. Stale docs are
  reported, never rewritten unasked.
