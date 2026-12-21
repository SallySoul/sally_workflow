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
| `process/design_docs/_writing-template.md` | SALTAR `design_docs/_writing-template.md`; the step numbering by `tex/WORKFLOW.md` stage (no step 6; hand-over is step 7) from ernst's copy; new (2026-12-14): the short form's figures and teaser (§5) |
| `process/design_docs/_related-work-template.md` | SALTAR `design_docs/_related-work-template.md`; the "Related" line, "states no result of ours", "we do or plan" and "GitHub or an allowed GitLab host" from ernst's copy; new (2026-12-14): the short form's figures (§5) |
| `process/.claude/skills/implement-proposal/SKILL.md` | SALTAR `.claude/skills/implement-proposal/SKILL.md`; from ernst's copy, made generic: the "Decision log" wording and the sentence that "tick the step" and "Decisions table" mean whichever the proposal has; the brief's authorization to run `ci.py --status`; "do not take the `local-ci` commit status as the result"; the invariant question and the traced tolerance in the independent read; "never start two step sessions at once"; the component-invariant rule; checks that need another machine are handed to the owner, not reported as passed |
| `process/.claude/skills/tex-topic/SKILL.md` | SALTAR `.claude/skills/tex-topic/SKILL.md`; new: it reads the tex companions if they exist; new (2026-12-14): the short form's figures and teaser |

Owner decision, 2026-12-12: the managed files keep the union of ernst's
and SALTAR's safeguards, written generically; wording-only differences
stay SALTAR's.

New (2026-12-20): `_writing-template.md`, `_related-work-template.md` and
the `tex-topic` skill are managed by the tex component, and the other
process files' text about writing renders only with it.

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
| `sync/ci.py` | New; its interface, job selection, logs, summary line and `--status` follow ernst `scripts/ci.sh`, without that script's jobs; the common `tex` job runs the commands of both projects' `tex` jobs |
| `sync/__init__.py`, `sync/helpers.py`, `sync/test_sync.py`, `sync/test_ci.py`, `sync/test_init.py` | New |

## bibtool component (`bibtool/`)

Taken on 2026-12-12 from SALTAR `8ee6c85` and ernst `c3091ff`
(`tools/bibtool/`, `tex/bib/`).

| File | Origin |
|---|---|
| `bibtool/bibtool.py` | SALTAR `tools/bibtool/bibtool.py` (a superset of ernst's: the corrections, `@inbook` to `@incollection`, repeated-series, venue-case, series-form and split-initial conversions, and software entries without `howpublished`); ernst's MPCDF GitLab host became configuration. New: the managed-file line, the "Configuration" section and its code (`workflow.json`'s `bib` and `bibtool` read at run time), the corrections table read from a project file instead of the `CORRECTIONS` dict (whose SALTAR rows stay in SALTAR), the neutral default user agent; the pointer to the projects' `latex-foundation.md` removed. New on 2026-12-13 (a project's accepted proposal for citing web sources, step 1): the `webpage` and `talk` manual kinds, `--notes`, the url check's Internet Archive fallback and `--owner-checked`, `check`'s rules for them and for software notes, `add` and `refresh` checking the file they write, and the unknown-host advice. New on 2026-12-13 (step 2): `--tag` (release tags, GitHub and GitLab), the `Cargo.toml` authors reader (`cargo_authors`, `--cargo-toml`) between `CITATION.cff` and the forge owner, the `Version <tag>, commit <sha>, <date>` note and its `check` rule, and `TAG=` in the crates.io advice |
| `bibtool/test_bibtool.py` | SALTAR `tools/bibtool/test_bibtool.py`; ernst's `test_mpcdf_user_namespace` (as `test_configured_host_user_namespace`) and its `gitlab.example.org` case of `test_unknown_host_refused`; new: the managed-file line, the load by path, `ConfigTest` and `ProjectConfigTest`; on 2026-12-13, `WebSourceTest`, `UnknownHostTest` and the no-network guard; on 2026-12-13 (step 2), `TagTest` and `CargoTomlTest` |
| `bibtool/fixtures/*` | SALTAR and ernst `tools/bibtool/fixtures/` (identical in both): public responses saved as fetched, so without the managed-file line |
| `bibtool/fixtures/github-*-gfx-rs-wgpu*.json`, `github-user-gfx-rs.json`, `github-*-lokathor-bytemuck*.json`, `gitlab-*-tspiteri-rug*.json`, `cargo-*.toml` | New (2026-12-13): GitHub's REST answers for gfx-rs/wgpu at tag v31.0.1 and Lokathor/bytemuck at tag v1.25.2, gitlab.com's for tspiteri/rug at tag v1.30.0, and the `Cargo.toml` files at those commits (`cargo-wgpu.toml` is `wgpu/Cargo.toml`), saved as fetched with bibtool's default user agent |
| `bibtool/fixtures/doi-keinert2014enhanced.bib`, `csl-keinert2014enhanced.json` | New (2026-12-13): doi.org's answers for 10.2312/stag.20141233 (DataCite's BibTeX and CSL JSON, through data.crosscite.org), saved as fetched with bibtool's default user agent |
| `bibtool/fixtures/github-*-googleapis-google-cloud-go*.json`, `github-user-googleapis.json` | New (2026-12-13): GitHub's REST answers for googleapis/google-cloud-go at tag storage/v1.30.0 (a tag with `/`, requested unencoded), saved as fetched with bibtool's default user agent |
| `bibtool/fixtures/wayback-available-*.json` | New (2026-12-13): the Internet Archive's availability API answers, saved as fetched with bibtool's default user agent |
| `bibtool/workflow-plainnat.bst` | SALTAR `tex/bib/saltar-plainnat.bst` (TeX Live 2025 `plainnat.bst` with three changes), renamed, its header and change markers neutral. Licensed under the LPPL, as its header says, not MIT |
| `bibtool/__init__.py` | New (empty; lets `unittest discover` find the tests here; not vendored) |

## tex component (`tex/`)

Taken on 2026-12-12 from SALTAR `5415b44` and ernst `c3091ff` (`tex/`).
The two copies were the same apart from the project's name, the
bibliography style, the guides and two comments of the `.sty`; SALTAR's
is the base, and where they differ beyond vocabulary the managed file
keeps the union of both projects' safeguards (owner decision, 2026-12-12).
In every file: the managed-file line is new; the project's name, `.bib`
and bibliography style became `{{name}}`, `{{bib_stem}}` and
`{{bib_style}}`; references to either project's design proposals
(`latex-foundation.md`, `voronoi-mesh-writing.md`, ...) were removed;
project vocabulary became example slots; project-only text moved to the
projects' seeded companions (`tex/STYLE-project.md`,
`tex/WORKFLOW-project.md`), which stay in the projects.

| File | Origin |
|---|---|
| `tex/Makefile` | SALTAR `tex/Makefile`; `GITLAB_HOSTS` became the configured hosts; the TeX Live year's note and error no longer name a hosted CI; `arxiv-smoke`'s comment names `{{name}}-local.sty`; `all-shards` uses `{{bib_style}}` (ernst's `plainnat` when `bibtool.bst` is not set); new (2026-12-13): `bib-add`'s web page, talk, notes and owner-checked options, the `BIB` comment, `selftest/bib-manual-webpage`; `TAG=` and `CARGO_TOML=` (step 2) |
| `tex/latexmkrc` | SALTAR `tex/latexmkrc`, with its `BSTINPUTS` line (ernst's has none) for `workflow-plainnat` |
| `tex/overfull.awk` | SALTAR and ernst `tex/overfull.awk`; the paragraph marker's length is computed from the name (both copies cut at character 12, right only for a five-letter name) |
| `tex/.chktexrc`, `tex/CLAUDE.md` | SALTAR and ernst (identical) |
| `tex/texlive-packages.txt` | SALTAR and ernst (identical but for the name); the header no longer names a hosted CI or its installer, says the list is managed, and sends a project-only package to the seeded `texlive-packages-project.txt` |
| `tex/preamble/project.sty` (as `tex/preamble/{{name}}.sty`) | SALTAR `tex/preamble/saltar.sty`; its comments point to `tex/AGENTS.md`; new: loads the project's seeded `preamble/{{name}}-local.sty` if present (named for the project, so a stray `local.sty` on the TeX search path is never loaded) |
| `tex/preamble/shard-driver.tex` | SALTAR and ernst `tex/preamble/shard-driver.tex`, with `{{bib_style}}` |
| `tex/selftest/**` | SALTAR and ernst `tex/selftest/` (identical but for the name); the `figureplaceholder` fixture's opening comment is a line shorter, so that with the managed-file line its macro stays on line 13; new (2026-12-13): `bib/manual-webpage-bad.bib`; new (2026-12-14): `docs/teaser/` |
| `tex/AGENTS.md` | SALTAR `tex/AGENTS.md` (ernst's lacks its `@inbook`, repeated-series, split-initial and venue-case conversions and the corrections table); the 4a settings (corrections table, GitLab hosts, `.bst`) now name `workflow.json`, and the case rules are restated as `bibtool.py`'s docstring gives them; "CI" describes the common `tex` job, and SALTAR's hosted-CI notes (installer, cache, required checks) are gone (no GitHub workflow is managed); the label example reads `example:sec:<section>`; new: the lines on `{{name}}-local.sty`, `texlive-packages-project.txt`, the companions and the managed files, "TeX Live packages", and the sentence for `plainnat` when `bibtool.bst` is not set; new (2026-12-13): the web page, talk and Shadertoy manual entries, the url check's archive fallback, what is committed, the new `check` rules, "Trying an entry"; `TAG=`, `Cargo.toml` authors and the tagged note (step 2); new (2026-12-14): figures in a short form, where figures live, and the `acmart` teaser in `main.tex` |
| `tex/STYLE.md` | SALTAR and ernst `tex/STYLE.md`; SALTAR's "Terms and notation" became a pointer to `tex/STYLE-project.md`; the chktex idioms' examples became slots (`caps_word`, `two_names`, `paren_word`), their bullets reworded to read whole around them; new (2026-12-14): a short form's figure shows nothing the long form does not state (§7) |
| `tex/REFERENCES.md` | SALTAR `tex/REFERENCES.md`; ernst's wrapping of one sentence; the opening no longer names the project it came from; the software bullet names the configured GitLab hosts and gives SALTAR's moved-repository example as the `moved_repository` slot (a bare example in parentheses; empty by default); new (2026-12-13): what stands in for an abstract, the video line, the §3 rows from iquilezles.org to the Internet Archive, the web-source bullet and hand-over item; software's README at the pinned tag, `TAG=` and `Cargo.toml` authors in the software bullet (step 2); HAL as a source of abstracts (§1, §3; owner, 2026-12-13) |
| `tex/WORKFLOW.md` | SALTAR and ernst `tex/WORKFLOW.md`, merged: SALTAR's general figure-vocabulary rule (its examples the `figure_marks` slot), widen-the-annotation rule, related-work short form (the `audience` slot) and hand-over items; ernst's "with the literature it rests on", "literature review", the independent read's design-doc claim, the PR's local-CI summary, the related-work search bullets (run the search, group by technique, software's annotation, search log), "a source `bibtool` cannot add" for every topic, the related-work long form's contents, and the `tex` job and legacy-proposal sentences of "Every stage"; the `parts` slot; new: the pointer to `tex/WORKFLOW-project.md`, "One topic first" recording in `tex/STYLE-project.md`, and the known open items without their project links; new (2026-12-14): figures in a short form (stage 4), the teaser, and the short form's first caption stating the figure vocabulary |

## Seeded files (`seed/`)

What `sync.py --init` writes once into a new project (step 6). Each was
`example/`'s hand-written seeded file before step 6, with the project's
name, `.bib` and bibliography style made placeholders.

| File | Origin |
|---|---|
| `seed/AGENTS.md` | `example/AGENTS.md`; the pointer line's "(how to work here, pull requests, managed files)" and "what is <name>'s own" follow SALTAR's and ernst's root `AGENTS.md`; the stand-in code's lines removed; the layout's tex, bibtool and managed-file lines follow the components; new: the sentence on the project's own CI jobs |
| `seed/CLAUDE.md`, `seed/design_docs/README.md`, `seed/design_docs/reports/README.md`, `seed/design_docs/{proposals,decisions,archive}/.gitkeep`, `seed/prompts/.gitkeep`, `seed/bib/corrections.json` | `example/`'s copies, unchanged |
| `seed/README.md` | `example/README.md`, without the sentence on the example project; new: the paragraph on the project's own CI jobs |
| `seed/gitignore` (as `.gitignore`) | `example/.gitignore`; the `/.claude/worktrees/` line from SALTAR's `.gitignore` |
| `seed/design_docs/architecture.md` | New (replaces `example/`'s description of its stand-in code) |
| `seed/bib/project.bib` (as the project's `bib`) | `example/tex/bib/example.bib`, shown only with the tex component (its template shards cite it) |
| `seed/tex/STYLE-project.md`, `seed/tex/WORKFLOW-project.md`, `seed/tex/preamble/project-local.sty` | `example/`'s companions |
| `seed/tex/shards/*/long.tex`, `seed/tex/docs/*/main.tex` | `example/`'s template shards and documents; new (2026-12-14): the commented teaser in `example-acm/main.tex` |

## Example project (`example/`)

| File | Origin |
|---|---|
| `example/AGENTS.md`, `CLAUDE.md`, `README.md`, `.gitignore` | Seeded by `init` from `seed/` (written by hand before step 6) |
| `example/workflow.json` | Written by `init`, then the two project jobs added by hand |
| `example/tex/bib/example.bib` | Seeded by `init`; first written by `bibtool add` from the saved fixture `doi-shewchuk1997.bib` (offline), not by hand |
| `example/tex/bib/corrections.json` | Seeded by `init` (an empty corrections table) |
| `example/design_docs/README.md`, `design_docs/reports/README.md`, `design_docs/architecture.md` | Seeded by `init`; the indexes' table headings follow SALTAR's and ernst's indexes |
| `example/design_docs/{proposals,decisions,archive}/.gitkeep`, `example/prompts/.gitkeep` | Seeded by `init` |
| `example/src/__init__.py`, `src/greet.py`, `tests/__init__.py`, `tests/test_greet.py`, `scripts/greet.sh` | New (a stand-in for a project's code, so its CI jobs have something to run) |
| `example/tex/shards/example/long.tex`, `tex/shards/example-crossref/long.tex` | Seeded by `init` (templates); first written for step 5a: the comments follow SALTAR's and ernst's templates; the text is new and cites only `example.bib` |
| `example/tex/STYLE-project.md`, `tex/WORKFLOW-project.md`, `tex/preamble/example-local.sty` | Seeded by `init` (companions); first written by hand for step 5a: one term, one figure-vocabulary rule and the `\orient` operator the example shard uses |
| `example/tex/docs/example-article/main.tex`, `tex/docs/example-acm/main.tex` | Seeded by `init` (templates); first taken from SALTAR `tex/docs/example-*/main.tex`, the project name replaced |
| `example/workflow.lock` | Sync output |
| `example/workflow/*.md`, `design_docs/_*template.md`, `.claude/skills/*/SKILL.md`, `tools/workflow/sync.py`, `tools/workflow/ci.py`, `tools/bibtool/**`, `tex/bib/workflow-plainnat.bst`, and in `tex/` the guides, `CLAUDE.md`, `Makefile`, `latexmkrc`, `.chktexrc`, `overfull.awk`, `texlive-packages.txt`, `preamble/` and `selftest/` | Sync output, rendered from `process/`, `sync/`, `bibtool/` and `tex/` |

## Private content

Checked on 2026-12-12 over every file above (`git grep -i` for the
projects' names, the owner's name, the lab, the grant, project
vocabulary and report paths), and by the test
`test_rendered_example_names_no_private_project` for `example/` and
`G4Test.test_the_files_take_the_projects_names` for a project `init` makes:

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
