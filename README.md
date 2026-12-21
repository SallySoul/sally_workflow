# sally_workflow

A shared research workflow, vendored into each project by a sync
command: proposals with gated implementation steps, the
`/implement-proposal` and `/tex-topic` skills for Claude Code, the
design-doc templates, a local CI runner, bibtool, which fetches
bibliography entries into a project's one `.bib`, and the `tex/` build:
LaTeX shards checked in isolation, their guides and their CI job.

A project holds ordinary committed copies of the files, so every session
and worktree sees them and nothing is installed. `init` makes a new
project in one command. Two kinds of file:

- **Managed**: written by `tools/workflow/sync.py`, the same in every
  project apart from placeholders, never edited in a project.
- **Seeded**: the project's own (`AGENTS.md`, `CLAUDE.md`, `README.md`,
  `design_docs/README.md`, `tex/STYLE-project.md`,
  `tex/WORKFLOW-project.md`, `tex/preamble/<name>-local.sty`,
  `tex/texlive-packages-project.txt`, the shards and documents, ...), which point to the managed ones or are read by them.
  `init` writes their first version from `seed/`; sync never writes
  inside them.

## Layout

```text
manifest.json   components, the files each manages, and the example slots
process/        workflow/{AGENTS,README,design_docs}.md, the five
                design_docs/_*template.md, .claude/skills/{implement-proposal,tex-topic};
                the writing and related-work templates and tex-topic go only
                to projects with the tex component
sync/           sync.py and ci.py (vendored as tools/workflow/), their tests
bibtool/        bibtool.py, its tests and fixtures (vendored as tools/bibtool/),
                and workflow-plainnat.bst (tex/bib/, if the project asks)
tex/            the tex build (Makefile, latexmkrc, overfull.awk, .chktexrc,
                texlive-packages.txt, preamble/, selftest/) and its guides
                (AGENTS, STYLE, REFERENCES, WORKFLOW)
seed/           the seeded files init writes (manifest.json's "seed" lists)
example/        init's output for the name `example`, plus a stand-in for
                code (src/, tests/, scripts/) and its two CI jobs; the tests
                build it
docs/ORIGINS.md where every file came from
```

Files are stored as a project holds them, with placeholders filled from
the project's `workflow.json`: `{{name}}`, `{{owner}}`, `{{bib}}`,
`{{check_command}}`, `{{ex.<slot>}}` (example wording, with neutral
defaults in `manifest.json`), and `{{#legacy_before}}...{{/legacy_before}}`
for text shown only when the project sets that date (likewise
`{{#ex.<slot>}}...{{/ex.<slot>}}` for a slot whose default is empty, such
as `results_dir`; `{{#components.<c>}}...{{/components.<c>}}` for text
shown only to projects with component `<c>`). A slot starts its own line
and its line ends after it, so that a long project value leaves the text around it readable. Three
values are derived: `{{bib_stem}}` (the `.bib`'s name, as `\bibliography`
takes it), `{{bib_style}}` (`workflow-plainnat` if `bibtool.bst` is set,
else `plainnat`) and the section `{{#bibtool.bst}}`. A destination may
hold a placeholder (`tex/preamble/{{name}}.sty`). Only lower-case names
are placeholders and an unknown one is an error, so LaTeX's own braces
(`{{A}}`, `{{\x}}`) pass through and none is ever filled silently; the
tests check that each rendered LaTeX, Make, awk and Perl file is its
source with only these values put in.

## A new project

In an empty git repository:

```sh
git clone https://github.com/SallySoul/sally_workflow
mkdir demo && cd demo && git init
python3 ../sally_workflow/sync/sync.py --init --from ../sally_workflow --name demo --owner <owner>
python3 tools/workflow/ci.py --all
```

`--init` asks for the settings it is not given (in a terminal), checks
them as sync does, writes `workflow.json` and the seeded files, syncs and
prints the checks to run; it commits nothing. Its defaults: every
component (`--components process,bibtool,tex`), the `check_command`
`python3 tools/workflow/ci.py`, and with bibtool `--bib
tex/bib/<name>.bib`, a user agent, an empty corrections table beside the
`.bib` and, with tex, `bst`. `--example SLOT=TEXT` sets an example slot.
With the tex component it seeds the companions, the template shards and
documents of `tex/`, and a `.bib` holding the one entry they cite. The
project starts with no CI jobs of its own (`"ci": {"jobs": []}`), so
`ci.py` runs the common jobs; the project adds its own as below. The
project is `example/` with other names (`sync/test_init.py` checks both,
and that `ci.py --all` passes in a new project).

## In a project

`workflow.json` at the project root (see `example/workflow.json`):

```json
{
  "name": "example",
  "owner": "example-owner",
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

`legacy_before`, `examples` and `bibtool` are optional; so is `bib` (the
one bibliography), except with the `bibtool` component. The `tex`
component needs `bibtool`, a `name` of lower-case letters (it names LaTeX
macros) and `bib` at `tex/bib/<stem>.bib`; its project parts are seeded
files the managed guides point to: `tex/STYLE-project.md` (terms and
notation) and `tex/WORKFLOW-project.md` (figure vocabulary, open items,
background a stage must read), both optional, and the shards, documents
and templates under `tex/shards/` and `tex/docs/`. The `bibtool`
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
or pushes. A project syncs with its own copy of `sync.py`; if that copy is
too old for the source (it stops at an `unknown placeholder` and writes
nothing), run the source's from the project's root:
`python3 <sally_workflow>/sync/sync.py --from <sally_workflow>`.
`ci.py` runs the common jobs and the project's jobs that the branch's changes need; `--help` says more. The common jobs are `workflow`
(`sync.py --check`, on every change), `tex` with the `tex` component
(bibtool's tests, `make -C tex check selftest`, `make -C tex
arxiv-smoke`, when `tex/`, `tools/bibtool/` or the `.bib` change), and
`bibtool` with the `bibtool` component but not `tex` (bibtool's tests and
`bibtool.py check`). A project job may not take a common job's name.

## Checks

```sh
/usr/bin/python3 -m unittest discover -v
cd example && python3 tools/workflow/ci.py tex    # TeX Live 2025
```

The tests' `--all` runs of `example/` and of a project made by `init`
build their tex documents when TeX Live 2025 is on `PATH`, and are skipped
otherwise, saying so. After changing a file under `process/`, `sync/`,
`bibtool/` or `tex/`, commit it, then re-render the example from that
clean commit and commit the result:

```sh
python3 sync/sync.py --root example --from .
```

Sync never writes a seeded file, so a change under `seed/` is made to
`example/`'s copy too, by hand; `sync/test_init.py` compares them.

## Licence

MIT; see [LICENSE](LICENSE). One file is not MIT:
`bibtool/workflow-plainnat.bst` (managed as `tex/bib/workflow-plainnat.bst`)
is a modified copy of TeX Live's `plainnat.bst` under the LaTeX Project
Public License; see [docs/ORIGINS.md](docs/ORIGINS.md).
