# Career Canon

Career Canon is a faithful clone of Michael Kushman's public job-application
tracker with one additive view for compensation and work-mode figures.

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

## Local use

```bash
npm install
python3 -m pip install -r requirements-pdf.txt
npm run dev
```

## Validation

```bash
npm run build
npm test
npm run pdf
```
