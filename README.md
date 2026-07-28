# Career Canon

Career Canon is the analytical companion to Michael Kushman's verified
job-application ledger.

It reads the public ledger from
`mike-kushman/job-hunt-tracker` through a same-origin data adapter and turns the
same evidence into:

- salary-range comparisons with transparent parsing coverage;
- application cadence and current-status figures;
- work-mode comparisons that keep unknown values visible;
- a searchable, filterable copy of every canonical row; and
- a print-ready analytical PDF.

The original `data.json` remains the only source of truth during the transition.
Career Canon does not write back to it or infer missing facts.

## Run locally

```bash
npm install
npm run dev
```

## Validate

```bash
npm run build
npm test
npm run pdf
```

`LEDGER_SOURCE_URL` may point the adapter at a different compatible ledger.
