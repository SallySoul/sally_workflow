# AGENTS.md

Guidance for AI coding agents (and humans) working in this repository.

## What this is

sally_workflow holds the workflow files that several research projects
share, and the tools that copy them into each project (README.md).
Projects hold rendered copies; a change made here reaches each project as
one PR containing only the sync output.

## Layout

- `manifest.json`: the components, each with the files it manages
  (`src` here, `dest` in the project, `render: false` for a verbatim
  copy) and the files `init` seeds (`seed`), and the default text of
  every example slot.
- `process/`: the process component, stored as a project holds it, with
  placeholders. Its writing and related-work templates and `tex-topic`
  skill are the tex component's in `manifest.json`; text about writing in
  the other files goes in `{{#components.tex}}` sections.
- `sync/`: `sync.py` (with `--init`, which makes a new project) and
  `ci.py` (vendored into projects as `tools/workflow/`), and the tests
  (`test_*.py`, with `helpers.py`; `test_init.py` is the G4 test).
- `bibtool/`: `bibtool.py`, `test_bibtool.py` and `fixtures/` (vendored
  as `tools/bibtool/`; `__init__.py` is not), and `workflow-plainnat.bst`.
  bibtool reads a project's settings from `workflow.json` at run time.
- `tex/`: the tex component, stored as a project holds it, with
  placeholders (`preamble/project.sty` becomes `preamble/<name>.sty`). Its
  project parts (`STYLE-project.md`, `WORKFLOW-project.md`,
  `preamble/<name>-local.sty`, `texlive-packages-project.txt`, shards and
  documents) are seeded in each project; their first versions are in
  `seed/`.
- `seed/`: the seeded files `init` writes, with placeholders and
  `{{#components.<c>}}` sections; the project owns them from then on.
- `example/`: `init`'s output for the name `example` and the owner
  `example-owner`, plus a stand-in for a project's code (`src/`, `tests/`,
  `scripts/`) and its two jobs in `workflow.json`. Its seeded files equal
  `init`'s (the tests compare them); the rest is sync output.
- `docs/ORIGINS.md`: every file in the repository and where it came from.

## Rules

1. **This repository is public.** Nothing in it comes from a private
   project unless it is workflow text: no project names in examples, no
   owner's name in author lines, no project vocabulary (grants, crates,
   clusters, results), no path to a project's own reports. Example
   wording goes in an example slot with a neutral default.
2. **Keep `docs/ORIGINS.md` current.** A file added, moved or taken from
   a project gets its row in the same change.
3. **Keep `example/` rendered.** After changing `process/`, `sync/`,
   `bibtool/`, `tex/` or `manifest.json`, commit the change, then run
   `python3 sync/sync.py --root example --from .` and commit the result.
   The lock must name a clean commit (`--check` fails on `-dirty`), so the
   example is rendered from the committed sources; the tests fail
   otherwise. A change under `seed/` goes into `example/`'s copy by hand
   in the same change.
4. **Standard library only**, and everything runs under macOS's
   `/usr/bin/python3` (3.9: no `tomllib`, no `match`, no `X | Y` types).
5. **Sync never writes outside the manifest's paths**, never edits inside
   a project's own file, and never commits or pushes. Keep it so.
6. A managed file that permits comments opens with a line naming
   sally_workflow and saying not to edit it in the project.
7. **`init` writes only new files and only the common CI jobs**: it
   refuses if a file it would write exists, and `ci.jobs` starts empty.
   Add no job templates (owner, 2026-12-12; whether a project's own jobs
   are offered to new projects is an open question of the shared-workflow
   proposal).

## Conventions

- Commit or push only when asked.
- **PR descriptions are short**, two or three lines: what the PR is, then
  the summary line of the unittest run. No tables or notes for the owner;
  what a later reader needs goes in the source (a comment, the README, or
  the proposal's Step notes in the project that tracks it).

## Checks

```sh
/usr/bin/python3 -m unittest discover -v
cd example && python3 tools/workflow/ci.py tex   # needs TeX Live 2025
```

Both pass before a PR is opened.
