# Paper Rules (IF4020 Kriptografi, 2026/2027)

Version 2.0, 3 December 2026.

Short version: three papers, IEEE two-column format, 6 to 10 pages, English at
ASD-STE100 level, every number has evidence, code on GitHub.

This is a course paper, not a conference submission. The rules below are the
minimum that keeps the paper clear, checkable, and honest. Do not add process
that does not improve the paper.

---

## 1. Deliverables

- Three papers. Each paper has a PDF, a LaTeX source, and an experiment
  folder.
- Each paper is 6 to 10 pages.
- The title is registered by 15 December 2026, 23:59 WIB.
- The PDF is submitted by 20 December 2026.
- Full source code is not printed in the PDF. The paper gives a GitHub URL and
  a commit hash.

---

## 2. Format

- `\documentclass[10pt,conference]{IEEEtran}`. Two columns, Times 10 pt,
  single spacing.
- Footer: `Makalah IF4020 Kriptografi, Semester I Tahun 2026/2027`.
- Two emails in the author block: one `@std.stei.itb.ac.id` and one
  `@gmail.com`.
- Abstract: 150 to 250 words. No citation. No undefined acronym.
- Keywords: 4 to 6.
- Section order:
  1. Introduction
  2. Background
  3. Design and Implementation
  4. Results and Analysis
  5. Conclusion
- Related work is a subsection of Background. The threat model is a subsection
  of Design.
- Every table and figure has a caption that states the takeaway.
- The PERNYATAAN statement stays in Indonesian, verbatim, before the
  references or after them, as in the course template.

---

## 3. Language

Write in English. Follow the ASD-STE100 writing rules:

- One idea per sentence. Maximum 25 words in description, 20 in a step or a
  caption.
- Active voice. Name the actor.
- One word for one meaning. Pick "query" and keep it.
- Define each technical term at first use, in one short sentence.
- Expand each acronym at first use.
- No idioms, metaphors, or hype.
- No em dashes. Use a comma, a colon, or two sentences.

Use `shared/style/word-list.tsv` for word choice. The list is based on the
unslop project (https://github.com/theclaymethod/unslop). The scanners find
candidates. A human checks each one in context.

A classmate who took the same course must understand the abstract and the
introduction without another source. Ask one person to read them.

---

## 4. Evidence

- Every number in the abstract, results, and conclusion comes from a table, a
  figure, or a citation.
- Every comparison names the baseline, the metric, and the workload. "MLS was
  faster" is not allowed. "MLS reduced the p95 setup time from 1.8 s to 1.1 s
  at 64 members (Table II)" is allowed.
- Report the test setup: hardware, OS, library versions, and the number of
  runs.
- Report the median and the interquartile range for latency. Report the mean
  and the 95% confidence interval for throughput.
- Report one limitation or negative result. Do not hide it in the conclusion.
- Do not generalize past the tested versions and platforms.
- Do not invent a citation. Read the source first.
- For a published malware analysis, label the evidence. Say whether an
  independent researcher confirmed the technique or whether the vendor only
  claimed it. Do not run live malware to reproduce it.
- For a case study, separate the published result from your own measurement.
  The reader must know which number came from your machine.

---

## 5. Code and reproducibility

- Put the code in a public GitHub repository before submission.
- The README states: what the code does, how to install it, how to run the
  smoke test, how to run the full experiment, and the expected runtime.
- `make smoke` runs in under 60 seconds. `make bench` produces the numbers in
  the paper.
- Save raw output in `results/raw/` as CSV or JSON. Generate tables and
  figures from that output with a script. Do not edit a result by hand.
- Record the library versions and the random seed.
- Ethics: use only synthetic data and systems that you own. Paper 1 uses
  canary credentials in a virtual machine. Paper 3 uses synthetic phone
  numbers.

---

## 6. Figures

- Use vector TikZ for architecture and flow diagrams. Do not use a raster
  image for a text diagram.
- Font size in a figure is at least 7 pt at final size.
- One message per figure. The caption says what the figure shows and why it
  matters.
- Use the Okabe-Ito palette. Color is not the only channel.
- Axes have units. Error bars are defined in the caption.
- For a complex diagram, write a short brief first: message, components, flow,
  and what to leave out. This follows the PaperBanana method
  (arXiv:2601.23265). Keep the brief in `figures/`.

---

## 7. References

- IEEE numeric style, `\cite{}` only.
- Every entry has author, title, venue or publisher, year, and DOI or URL.
- A web reference has the full URL and the access time:
  "[Accessed: 3 December 2026, 14:05 WIB]".
- Use primary sources: standards, papers, source code, official
  documentation. Do not use Wikipedia or a blog for a technical claim.
- `make refs` checks that each URL returns HTTP 200 and each DOI resolves.

---

## 8. Before submission

- [ ] 6 to 10 pages.
- [ ] Both emails are present.
- [ ] Abstract is 150 to 250 words.
- [ ] Every number traces to a table, figure, or citation.
- [ ] `make lint` has no errors, or each remaining warning is explained.
- [ ] `make refs` passes.
- [ ] The GitHub URL and commit hash are in the paper.
- [ ] The PERNYATAAN is signed.
- [ ] One classmate read the abstract and the introduction.
- [ ] The PDF opens and the fonts are embedded.

---

## 9. Repository layout

```text
paper/
├── RULES.md
├── Makefile
├── shared/
│   ├── preamble.tex
│   ├── style/           # STE100 guide, word list, banned phrases
│   ├── tools/           # prose lint, reference check, format check
│   └── bib/             # shared BibTeX entries
├── papers/
│   ├── 01-browser-password-at-rest/
│   │   ├── main.tex
│   │   ├── metadata.tex
│   │   ├── sections/
│   │   ├── figures/
│   │   ├── refs.bib
│   │   └── PLAN.md
│   ├── 02-group-key-latency/
│   └── 03-private-fraud-lookup/
├── experiments/
│   ├── 01-browser-password-at-rest/
│   ├── 02-group-key-latency/
│   └── 03-private-fraud-lookup/
└── build/               # generated PDFs, not committed
```

Each experiment folder has `src/`, `data/`, `scripts/`, `results/raw/`,
`results/figures/`, and a `README.md`.

---

## 10. Change control

- These rules are versioned in this file.
- If a rule blocks a good paper, change the rule in a commit and say why.
- Do not add a rule that nobody can check.
