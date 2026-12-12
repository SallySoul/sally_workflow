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
  copy), and the default text of every example slot.
- `process/`: the process component, stored as a project holds it, with
  placeholders.
- `sync/`: `sync.py` and `ci.py` (vendored into projects as
  `tools/workflow/`), and the tests (`test_*.py`, with `helpers.py`).
- `bibtool/`: `bibtool.py`, `test_bibtool.py` and `fixtures/` (vendored
  as `tools/bibtool/`; `__init__.py` is not), and `workflow-plainnat.bst`.
  bibtool reads a project's settings from `workflow.json` at run time.
- `tex/`: the tex component, stored as a project holds it, with
  placeholders (`preamble/project.sty` becomes `preamble/<name>.sty`). Its
  project parts (`STYLE-project.md`, `WORKFLOW-project.md`,
  `preamble/<name>-local.sty`, `texlive-packages-project.txt`, shards and
  documents) are seeded in each project, never kept here.
- `example/`: a project after its first sync, with neutral names. Its
  seeded files are written by hand; the rest is sync output.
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
   otherwise.
4. **Standard library only**, and everything runs under macOS's
   `/usr/bin/python3` (3.9: no `tomllib`, no `match`, no `X | Y` types).
5. **Sync never writes outside the manifest's paths**, never edits inside
   a project's own file, and never commits or pushes. Keep it so.
6. A managed file that permits comments opens with a line naming
   sally_workflow and saying not to edit it in the project.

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
