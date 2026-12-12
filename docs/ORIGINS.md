# Origins

Every file in this repository and where it came from (shared-workflow
proposal, §6). "SALTAR" and "ernst" are the two projects the workflow was
first written in; a path names the file at each one's `origin/main` on
2026-12-12 (SALTAR `97fd59e`, ernst `78c678f`). "New" means written for
this repository.

## Repository files

| File | Origin |
|---|---|
| `LICENSE` | New (MIT, created with the repository by the owner) |
| `README.md` | New |
| `AGENTS.md` | New |
| `.gitignore` | New |
| `manifest.json` | New |
| `docs/ORIGINS.md` | New |

## Process component (`process/`)

| File | Origin |
|---|---|
| `process/workflow/AGENTS.md` | SALTAR `AGENTS.md`, "How to work here" and the PR and commit rules of "Conventions"; the `On Hold` status and the legacy-proposal sentence from ernst `AGENTS.md` ("How to work here", item 4); rule 7 (managed files) and the reports-index clause of rule 4 new |
| `process/workflow/README.md` | SALTAR `README.md` (the loop, kinds of proposal, inside a proposal, gates, commands, where things are); the `On Hold` sentence, the legacy-proposal note and the gate item "what could not run on this machine" from ernst `README.md`; the project's own paragraphs and rows removed; the `tools/workflow/` and `workflow.json` rows and "Checks" new |
| `process/workflow/design_docs.md` | SALTAR `design_docs/README.md` (statuses, the Status-column rule, the choice of template, ADR naming); the `On Hold` status and the "Decision log" wording from ernst `design_docs/README.md`; the findings-report rule from SALTAR `design_docs/reports/README.md` ("Related work"); the "Reports" opening new |
| `process/design_docs/_template.md` | SALTAR `design_docs/_template.md`; from ernst's copy: `On Hold`, the "Decision log" comment, "Give the commands and the tolerances", the owner reading a figure, table or rendered docs rather than only a diff, and "a check that could not run here and why" in Step notes |
| `process/design_docs/_investigation-template.md` | SALTAR `design_docs/_investigation-template.md`; from ernst's copy: the Related line (with the original request), "the work it unblocks", "a proposal's step", and the kept-measurement sentence (shown only when the `results_dir` slot is set); SALTAR's "the roadmap item" in Related and Question became the `investigation_source` slot |
| `process/design_docs/_plan-template.md` | SALTAR `design_docs/_plan-template.md`; from ernst's copy: `On Hold`, "figure or table" at the gate, and "a check that could not run here and why" in Step notes |
| `process/design_docs/_writing-template.md` | SALTAR `design_docs/_writing-template.md`; the step numbering by `tex/WORKFLOW.md` stage (no step 6; hand-over is step 7) from ernst's copy |
| `process/design_docs/_related-work-template.md` | SALTAR `design_docs/_related-work-template.md`; the "Related" line, "states no result of ours", "we do or plan" and "GitHub or an allowed GitLab host" from ernst's copy |
| `process/.claude/skills/implement-proposal/SKILL.md` | SALTAR `.claude/skills/implement-proposal/SKILL.md`; from ernst's copy, made generic: the "Decision log" wording and the sentence that "tick the step" and "Decisions table" mean whichever the proposal has; the brief's authorization to run `ci.py --status`; "do not take the `local-ci` commit status as the result"; the invariant question and the traced tolerance in the independent read; "never start two step sessions at once"; the component-invariant rule; checks that need another machine are handed to the owner, not reported as passed |
| `process/.claude/skills/tex-topic/SKILL.md` | SALTAR `.claude/skills/tex-topic/SKILL.md` |

Owner decision, 2026-12-12: the managed files keep the union of ernst's
and SALTAR's safeguards, written generically; wording-only differences
stay SALTAR's.

In every process file, project vocabulary became a placeholder
(`{{name}}`, `{{owner}}`, `{{bib}}`, `{{check_command}}`) or an example
slot with a neutral default (`manifest.json`, `examples`; a slot whose
default is empty marks optional text, `{{#ex.<slot>}}...{{/ex.<slot>}}`),
placed at the start of its own line so that a long value keeps the lines
around it readable; the legacy-proposal sentences render only when `legacy_before` is set; the
managed-file line is new; and references to `AGENTS.md`, "Conventions"
now name `workflow/AGENTS.md`, "Pull requests".

## Tools (`sync/`)

| File | Origin |
|---|---|
| `sync/sync.py` | New |
| `sync/ci.py` | New; its interface, job selection, logs, summary line and `--status` follow ernst `scripts/ci.sh`, without that script's jobs |
| `sync/__init__.py`, `sync/helpers.py`, `sync/test_sync.py`, `sync/test_ci.py` | New |

## bibtool component (`bibtool/`)

Taken on 2026-12-12 from SALTAR `8ee6c85` and ernst `c3091ff`
(`tools/bibtool/`, `tex/bib/`).

| File | Origin |
|---|---|
| `bibtool/bibtool.py` | SALTAR `tools/bibtool/bibtool.py` (a superset of ernst's: the corrections, `@inbook` to `@incollection`, repeated-series, venue-case, series-form and split-initial conversions, and software entries without `howpublished`); ernst's MPCDF GitLab host became configuration. New: the managed-file line, the "Configuration" section and its code (`workflow.json`'s `bib` and `bibtool` read at run time), the corrections table read from a project file instead of the `CORRECTIONS` dict (whose SALTAR rows stay in SALTAR), the neutral default user agent; the pointer to the projects' `latex-foundation.md` removed |
| `bibtool/test_bibtool.py` | SALTAR `tools/bibtool/test_bibtool.py`; ernst's `test_mpcdf_user_namespace` (as `test_configured_host_user_namespace`) and its `gitlab.example.org` case of `test_unknown_host_refused`; new: the managed-file line, the load by path, `ConfigTest` and `ProjectConfigTest` |
| `bibtool/fixtures/*` | SALTAR and ernst `tools/bibtool/fixtures/` (identical in both): public responses saved as fetched, so without the managed-file line |
| `bibtool/workflow-plainnat.bst` | SALTAR `tex/bib/saltar-plainnat.bst` (TeX Live 2025 `plainnat.bst` with three changes), renamed, its header and change markers neutral. Licensed under the LPPL, as its header says, not MIT |
| `bibtool/__init__.py` | New (empty; lets `unittest discover` find the tests here; not vendored) |

## Example project (`example/`)

| File | Origin |
|---|---|
| `example/AGENTS.md`, `CLAUDE.md`, `README.md`, `.gitignore`, `workflow.json` | New (seeded files, written by hand) |
| `example/tex/bib/example.bib` | Written by `bibtool add` from the saved fixture `doi-shewchuk1997.bib` (offline), not by hand |
| `example/tex/bib/corrections.json` | New (an empty corrections table) |
| `example/design_docs/README.md`, `design_docs/reports/README.md`, `design_docs/architecture.md` | New (seeded files); their table headings follow SALTAR's and ernst's indexes |
| `example/design_docs/{proposals,decisions,archive}/.gitkeep`, `example/prompts/.gitkeep` | New |
| `example/src/__init__.py`, `src/greet.py`, `tests/__init__.py`, `tests/test_greet.py`, `scripts/greet.sh` | New (a stand-in for a project's code, so its CI jobs have something to run) |
| `example/workflow.lock` | Sync output |
| `example/workflow/*.md`, `design_docs/_*template.md`, `.claude/skills/*/SKILL.md`, `tools/workflow/sync.py`, `tools/workflow/ci.py`, `tools/bibtool/**`, `tex/bib/workflow-plainnat.bst` | Sync output, rendered from `process/`, `sync/` and `bibtool/` |

## Private content

Checked on 2026-12-12 over every file above (`git grep -i` for the
projects' names, the owner's name, the lab, the grant, project
vocabulary and report paths), and by the test
`test_rendered_example_names_no_private_project` for `example/`:

- No project name appears in any example; the example project is
  `example`, owned by `example-owner`.
- No template author line holds the owner's name: it is `{{owner}}`. The
  owner's GitHub name appears once, in `LICENSE`, which the owner wrote.
- No SALTAR grant vocabulary (grant, NSF, deliverables, aims, the
  proposal report, the lab's papers) and no ernst project vocabulary
  (crates, schemes, simulations, `results/`, the cluster).
- No path under `design_docs/reports/` other than the index
  `design_docs/reports/README.md`, which the Decisions table makes common,
  and the generic `design_docs/reports/<topic>.md` of the related-work
  template.
