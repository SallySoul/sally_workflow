# sally_workflow

A shared research workflow, vendored into each project by a sync
command: proposals with gated implementation steps, the
`/implement-proposal` and `/tex-topic` skills for Claude Code, the
design-doc templates, a local CI runner, and bibtool, which fetches
bibliography entries into a project's one `.bib`. (The tex infrastructure
follows.)

A project holds ordinary committed copies of the files, so every session
and worktree sees them and nothing is installed. Two kinds of file:

- **Managed**: written by `tools/workflow/sync.py`, the same in every
  project apart from placeholders, never edited in a project.
- **Seeded**: the project's own (`AGENTS.md`, `CLAUDE.md`, `README.md`,
  `design_docs/README.md`, ...), which point to the managed ones. Sync
  never writes inside them.

## Layout

```text
manifest.json   components, the files each manages, and the example slots
process/        workflow/{AGENTS,README,design_docs}.md, the five
                design_docs/_*template.md, .claude/skills/{implement-proposal,tex-topic}
sync/           sync.py and ci.py (vendored as tools/workflow/), their tests
bibtool/        bibtool.py, its tests and fixtures (vendored as tools/bibtool/),
                and workflow-plainnat.bst (tex/bib/, if the project asks)
example/        a project after its first sync, used by the tests
docs/ORIGINS.md where every file came from
```

Files are stored as a project holds them, with placeholders filled from
the project's `workflow.json`: `{{name}}`, `{{owner}}`, `{{bib}}`,
`{{check_command}}`, `{{ex.<slot>}}` (example wording, with neutral
defaults in `manifest.json`), and `{{#legacy_before}}...{{/legacy_before}}`
for text shown only when the project sets that date (likewise
`{{#ex.<slot>}}...{{/ex.<slot>}}` for a slot whose default is empty, such
as `results_dir`). A slot starts its own line and its line ends after it,
so that a long project value leaves the text around it readable.

## In a project

`workflow.json` at the project root (see `example/workflow.json`):

```json
{
  "name": "example",
  "owner": "example-owner",
  "bib": "tex/bib/example.bib",
  "check_command": "python3 tools/workflow/ci.py",
  "legacy_before": "2026-01-01",
  "components": ["process"],
  "examples": { "design_kinds": "a solver, a mesh, a tool" },
  "ci": { "jobs": [
    { "name": "tests", "paths": ["."], "except": ["^design_docs/", "\\.md$"],
      "run": ["python3 -m unittest discover -s tests"] }
  ] }
}
```

`legacy_before`, `examples` and `bibtool` are optional. The `bibtool`
component's settings (all optional; bibtool's docstring, "Configuration",
has the details):

```json
"bibtool": {
  "user_agent": "example-bibtool/1 (Python urllib)",
  "gitlab_hosts": ["gitlab.example.org"],
  "corrections": "tex/bib/corrections.json",
  "bst": true
}
```

bibtool reads them from `workflow.json` at run time, with the `.bib` path
(`bib`), so changing one needs no sync. `corrections` names the project's
own table of fields a DOI record gets wrong (a JSON list of
`{"doi", "field", "fetched", "written", "source"}` rows), which sync never
writes. `bst: true` makes sync write `tex/bib/workflow-plainnat.bst`, a
`plainnat` that keeps titles' case and prints no URL beside a DOI. Then:

```sh
python3 tools/workflow/sync.py --from https://github.com/SallySoul/sally_workflow [--rev <commit>]
python3 tools/workflow/sync.py --check     # offline; CI's `workflow` job
python3 tools/workflow/ci.py [--all | --list | --status | JOB ...]
```

Sync renders every managed file, writes it and records the source commit
and each file's hash in `workflow.lock`. It refuses to overwrite a managed
file edited in the project (or a file it did not write) and prints the
diff; `--force` overwrites, for a project's first sync. It never commits
or pushes. `ci.py` runs the common `workflow` job and the project's jobs
that the branch's changes need; `--help` says more.

## Checks

```sh
/usr/bin/python3 -m unittest discover -v
```

After changing a file under `process/`, `sync/` or `bibtool/`, commit it, then
re-render the example from that clean commit and commit the result:

```sh
python3 sync/sync.py --root example --from .
```

## Licence

MIT; see [LICENSE](LICENSE). One file is not MIT:
`bibtool/workflow-plainnat.bst` (managed as `tex/bib/workflow-plainnat.bst`)
is a modified copy of TeX Live's `plainnat.bst` under the LaTeX Project
Public License; see [docs/ORIGINS.md](docs/ORIGINS.md).
