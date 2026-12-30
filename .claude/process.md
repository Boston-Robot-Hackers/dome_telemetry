# General
* No code without a task; no task without a feature; no feature contradicting the spec.
* After creating a feature + task file, stop and present the plan — no code until approved.
* **Agree the output before building it.** For anything a person reads (a page, a report, an email, a chart), first make a prototype by hand from real data, and change it with the user until they say it is settled. Only then write the feature's code and its tests. Wording and layout change several times once they are seen; code and tests written before that are rewritten each time.
* An unapproved feature parked after that stop does not block unrelated work elsewhere in the project — it just sits in `notdone/` until it's explicitly picked up.
* Don't close a feature until its full test suite exists and passes.
* Exception: simple bug fixes/refactors (no spec/behavior change) skip the feature/task pair — log as a chore.
* Any bug fix or regression gets a test.
* Switching between task/feature/chore: stop and ask permission first.
* **Spend tokens on purpose.** Read the part of a file you need, not the whole file; filter or trim command output before printing it.
* Fix visible, low-risk follow-on inconsistencies from a change in the same pass — an unfilled template placeholder, a stale cross-reference, mismatched numbering — rather than pausing to ask permission for each one separately.

# decisions for the user
* **Every decision asked of the user has an id**: `D` and a number (`D13`), wherever it is asked. The user answers and asks by id ("D13: a").
* **One list a repo: `process/02-doc/decisions.md`**, tracked in git. It holds only the questions that apply to this repo. A question about another repo goes in that repo's list; one that spans repos goes in the lead repo's.
* **Open questions first, oldest first**, in a table: id, date asked, question, repo, recommended, blocks. **Answered ones below**, in number order: id, question, repo, recommended, the answer and its date. A question moves down when it is answered. Nothing is deleted.
* **Ids are the repo's own, from `D1`**, and never reused. The next is one more than the highest in the list. A decision in another repo's list is named with its repo: "dome2 D5".
* Add a question to the list when it is asked, in chat or anywhere else. When the answer comes, record it in the list and in the feature or task file it settles.
* Put the id first: "**D13.** Fit a start pose for `hard01` and re-score?" A message that asks two things carries two ids.
* Every decision carries a recommendation with its reason, or the words "no recommendation".
* **Every open question says what it blocks**: what cannot go ahead until the answer comes, or "Nothing".
* `current.md` does not repeat the open questions; it points to the list.
* **A decision that needs more than a line gets a note**: `process/07-runs/decisions-<date>.md` (gitignored), sent to the user, with definitions, measurements, and each decision with its options. The list's row points to it. A note stands on its own: precise, technical language (steps, thresholds, units, class and file names); every project term defined where first used; nothing that leans on the chat.

# current.md
* `process/02-doc/current.md` is read at every session start, so its size costs every session. Budget: **about 6 KB / 120 lines**.
* It holds only `## Open`. The first subsection is `### Status when we left off (YYYY-MM-DD)`: the latest session's handoff, replaced each checkpoint. The SessionStart hook prints only that subsection.
* After it, grouped lists of what is still open, one or two lines per item, e.g. `### Next`, `### Waiting on people`, `### Decisions pending`, `### Chores`, `### Blocked`, `### Open issues`.
* `### Next` opens with one line saying what the user has approved to start, naming each item by its ID: `**Approved to start: TF47.3 only.** The rest is a proposed order.` Never refer to an item by its position in the list ("only 2 has a go"). If nothing is approved, say so.
* `### Next` is grouped by what each item waits on, not numbered: **Approved**, **Ready, not approved**, **Waiting on something** (each item names what it waits on). Priority is the rank file's job, not this list's.
* Done → `history.md` (newest first). Durable facts (how things work, hazards, commands, architecture) → `notes.md`. Detail lives in feature, task and issue files; current.md points to them.
* Hazards that must be known before *any* edit go in CLAUDE.md, which is always loaded, not in current.md or notes.md.

# chores
* One running file, `process/04-tasks/chores.md`: `- [ ] <what and why>` → `- [x]` when applied.

# larger projects
* A *larger project* is several repos that make one product, each with its own `process/` folder and its own feature and issue numbers. One of them is the **lead repo**. CLAUDE.md in every repo of the project says so, and names the lead repo, the **rank file** and the **backlog command**. A repo whose CLAUDE.md says none of this is not part of one, and this section does not apply to it.
* **The rank file** is in the lead repo and kept by hand: the user's priority list of future features, at most ten, the first item first. One `### <ID>` block per feature with four lines (`Kind`, `What`, `Why`, `Now`) and a blank line between blocks. `Why` is the reason for the item's place, so it changes when the reason does.
* **The backlog command** prints the ranked features as a numbered table, then every other open feature in every repo, then a `CHECK` section. It only reads; nothing it prints is stored, so the list cannot go stale.
* A feature's project-wide ID is `<repo>/<FNN>`. Numbering stays per repo.
* **Issues are never ranked.** They are technical debt: each repo lists its own open issues in its `current.md`, and the backlog command does not print them. An issue in the rank file, or an eleventh block, is a `CHECK` line.
* **The rank file is the only ranking across repos.** A repo's `current.md` lists what is open in that repo, unordered, and points to the rank file for the order of features.
* **Only the user ranks.** Propose a change to the rank file and wait; never reorder it unasked. When a ranked feature closes, propose deleting its block.
* An unranked feature marked `[new]` became open after the rank file last changed. Point these out, so the user can rank them or leave them.
* A feature that spans repos is filed in the lead repo.
* `/start` shows the ranked table. `/close-feature` and `/checkpoint` run the backlog command and report its `CHECK` lines.

# features
* `FNN-<slug>.md` in `process/03-features/{notdone,done,deferred}/`; a mini-spec — scope/intent, not task detail.
* **Numbering is per repo, consecutive from `01`.** The next `NN` is one past the highest feature number in this repo's `process/03-features/` (all three folders), with no gaps. Other repos' numbers don't matter, even for cross-package work. A feature imported from another repo is renumbered into this sequence; its file gets a banner mapping old → new numbers, and its historical body keeps the old ones. Issue numbers follow the same rule.
* `Tasks File Created: yes` only once a matching `process/04-tasks/TFNN-*.md` exists. `template.md` shows the format.
* `Date Created:` in the header, absolute ISO `YYYY-MM-DD`, set when the file is first written and never changed afterwards — not even when the feature moves between `notdone`/`done`/`deferred`.

# tasks
* Full task list before any design/code. `TFNN-<slug>.md` (`NN` matches the feature) in `process/04-tasks/{notdone,done,deferred}/`; `template.md` shows the format.
* **Status lives in one table at the top** (`## Status`: step, title, status), not in each step, so the open steps can be read without reading the file. Results of runs and measurements longer than a few lines go in `process/04-tasks/results/TFNN-results.md`, under the step's heading; the task file keeps the description.
* Each step is numbered `TFNN.N`, matching the file's own `TFNN` (e.g. `TF03.0`, `TF03.1`, ...), starting at `.0` — not a bare `T0N`.
* `Date Created:` in the header, absolute ISO `YYYY-MM-DD`, set when the file is first written and never changed afterwards. It is the task file's own creation date, which may be later than its feature's.
* Every step says what its test will check, where a test is feasible (else record why). **The tests themselves are written once, in the feature's dedicated test-writing task, after the behaviour has settled** — not step by step while the design is still moving, when each change of mind means correcting them. A step may still be checked by running it. Exception: a bug fix or regression gets its test with the fix.
* Task lists must never include a "regenerate literate docs" task — literate docs are refreshed later, with `/literate`, not as part of a feature's task list.
* Last task done → move the task file to `done/`, set the feature's Done/Tests Written/Test Passing to yes, move the feature file to `done/`.
* A repo-wide convention change (a new required header field, a renumbering scheme) applies retroactively to `done/`-archived feature and task files too, not just active `notdone/` ones, so the whole history stays on one convention.

# issues
* `process/05-issues/{open,closed,deferred}/`, numbered, follow the template.
* New → `open/`; resolved or absorbed into a feature/task → `closed/`; explicitly deferred → `deferred/`.

# writing .md files
* Applies to `process/03-features/`, `process/04-tasks/`, `process/05-issues/`, and any hand-written doc — not `process/01-literate/` (own prompt in `literate.md`).
* Blank line between paragraphs, always. Short paragraphs; bullets for anything enumerable; **bold** for key decisions; *italics* for emphasis or naming a pattern. Several short, headed subsections beat one block.
* Applies every time a file is rewritten, not just on first authoring.
* Applies everywhere I write markdown in this project, even if this project's own copy of `.claude/` predates or omits a rule the canonical `j3` kit has since gained — a stale local copy is not license to write worse markdown.

# agent model selection
* Default subagent dispatch to haiku; upgrade only when the task needs judgment, not just data-gathering.
* **haiku** — file/log discovery, "where is X defined", dependency-closure scans, counting, formatting. Use the `explorer` agent (`.claude/agents/explorer.md`).
* **sonnet** — analysis, code review, writing, moderate reasoning, synthesis across subagent findings. Use the `reviewer` agent (`.claude/agents/reviewer.md`).
* **opus** — hard but contained reasoning: novel debugging, deep review of one tricky module. Use the `reviewer` agent with `model: opus`.
* **fable** (Fable 5.2) — the top tier: architecture decisions, cross-cutting design tradeoffs, anything with broad or hard-to-reverse consequences. Use the `architect` agent (`.claude/agents/architect.md`).

# bootstrap
* `.claude/bootstrap.md` is the scaffold spec. Run `/bootstrap` to bootstrap a new project — don't follow it ad hoc from a mention in conversation.
* Never copy `settings.local.json` when copying `.claude/` into a new project — it's machine-local and gitignored, and its permission entries (paths, per-machine allowances) don't generalize.
* If a project's `.claude/` predates the canonical `j3` kit's current state, flag it as stale and offer to sync, rather than silently working from the old copy.

# github
* Literate docs: apply `.claude/literate.md`'s prompt to a source module (Python, JavaScript, or other), save as `process/01-literate/<module>.md`.
* **Literate docs are regenerated on demand, with `/literate`, never as part of a commit.** A module under work changes many times before it settles, and each change would rewrite its doc. Run `/literate` when a feature closes, before handing the code to someone, or when asked. `/checkpoint` only lists the docs that are stale.
* CLAUDE.md may list modules that get no literate doc (throwaway or local-only tools, for example). A module on that list is never reported as stale.
* Run tests before committing/pushing.
* File headers stamp themselves: `.githooks/pre-commit` sets `Version`/`Created`/`Updated` on every staged `.py`. Never hand-edit those three fields — see the file-header rule in `.claude/style_guide.md`.
* The hook is only active once per clone: `git config core.hooksPath .githooks`. Without it headers silently stop updating, so check it after cloning.
* **No pull requests.** Single-developer repo: run the tests, commit, push. No review branch, no PR.
* That sequence belongs to `/checkpoint`, which runs tests and ruff, updates `current.md`, lists stale literate docs, then commits and pushes. Prefer it over doing the steps by hand.
* Commit or push only when asked, with a good message.
* **Changelog** (projects with a `CHANGELOG.txt`): before every checkpoint or push, propose one line (newest first, `YYYY-MM-DD  one sentence`), or say why none is needed. The user approves or rewrites it. Nothing goes in the file without that approval. Unattended scheduled jobs are exempt. CLAUDE.md says who the sentence is written for.
