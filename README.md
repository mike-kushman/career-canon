# Career Canon

Career Canon is a faithful clone of Michael Kushman's public job-application
tracker with one additive view for compensation and work-mode figures.

Public site:
[`mike-kushman.github.io/career-canon`](https://mike-kushman.github.io/career-canon/)

Combined PDF:
[`Job_Hunt_Ledger.pdf`](https://mike-kushman.github.io/career-canon/Job_Hunt_Ledger.pdf)

The original tracker experience is preserved:

- the compact dark interface and seven canonical counters;
- Overview, Every application, Replies & decisions, and Glossary;
- the full date-grouped ledger with notes and glossary tooltips; and
- hourly refresh from the verified public ledger.

The added **Salary & work mode** tab derives transparent comparisons only from
values already written in the ledger. It does not infer missing salaries,
convert equity or bonuses to cash, or assign a composite fit score.

The downloadable PDF starts with every unchanged page of the public
`Job_Hunt_Ledger.pdf`, then appends compensation coverage, work-mode,
distribution, and salary-range figures.

The original
[`mike-kushman/job-hunt-tracker`](https://github.com/mike-kushman/job-hunt-tracker)
remains the canonical data source during the transition.

The site is static and hosted only with GitHub Pages. It reads the canonical
ledger directly from the public GitHub repository.

## Local use

```bash
python3 -m pip install -r requirements-pdf.txt
npm run serve
```

## Validation

```bash
npm test
npm run pdf
```
