# IF4020 Papers: Workspace Guide

This folder holds three course papers for IF4020 Kriptografi, Semester I
2026/2027. Each paper has a LaTeX source, a short plan, and an experiment
folder.

The rules are in [`RULES.md`](RULES.md). Read that first.

---

## The three papers

| # | Folder | Short title |
|---|---|---|
| 1 | `papers/01-browser-password-at-rest` | Browser password stores against infostealers |
| 2 | `papers/02-group-key-latency` | Group key latency over narrowband links |
| 3 | `papers/03-private-fraud-lookup` | Private fraud lookup with keyword PIR |

Each folder has:

- `main.tex`: the IEEE conference source.
- `metadata.tex`: title, author, NIM, and the two email addresses.
- `sections/`: one file per section.
- `figures/`: TikZ figures and the figure brief.
- `refs.bib`: the references for that paper.
- `PLAN.md`: the research question, the experiment, the output, and the risks.

---

## Build

From this folder:

```bash
make p1        # build paper 1 to build/p1.pdf
make p2
make p3
make all       # all three
make lint      # prose check against RULES.md
make refs      # check that URLs and DOIs resolve
make check     # build, format check, lint, and refs
make clean
```

The build uses [Tectonic](https://tectonic-typesetting.github.io/). It
downloads the LaTeX packages on the first run and caches them. No full TeX
Live install is needed.

The first build will show `[TODO: ...]` markers in red. That is expected. Fill
the sections, then remove the markers.

---

## Fill the metadata first

Open `papers/<paper>/metadata.tex` and fill:

- `\AuthorName`
- `\AuthorNIM`
- `\AuthorEmailITB`
- `\AuthorEmailGmail`
- `\PaperGitHub`
- `\PaperCommit`

The two emails are a course requirement: one `@std.stei.itb.ac.id` address and
one `@gmail.com` address. The `check_paper.py` script fails if either one is
missing.

---

## Where the code goes

Each paper has an experiment folder:

```text
experiments/<paper>/
├── README.md
├── src/
├── data/
├── scripts/
├── results/
│   ├── raw/
│   └── figures/
└── tests/
```

The paper gives the GitHub URL and the commit hash. The code is not printed in
the PDF.

---

## Status

| Paper | Skeleton | Experiment | Draft |
|---|---|---|---|
| 1 | done | Edge original profile and 20-canary control done | 7-page paper + statement |
| 2 | done | not started | not started |
| 3 | done | not started | not started |

The next step for each paper is in its `PLAN.md`.

---

## Notes on the sources

- Language: ASD-STE100 writing rules, with the academic exceptions in
  `shared/style/ste100.md`.
- Word choice: the unslop project
  (https://github.com/theclaymethod/unslop), plus the house word list.
- Figures: vector TikZ. For a complex figure, write a brief first. The brief
  follows the PaperBanana method (arXiv:2601.23265): message, components,
  flow, reference style, and what to leave out.
- Format: the official IEEE conference template and the 2025-2026 papers in
  `index.md`. Those papers are 6 to 9 pages, with four to five sections and one
  experiment. This workspace targets the same level.
