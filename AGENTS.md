# Career Canon maintenance contract

Career Canon is a faithful extension of
`mike-kushman/job-hunt-tracker`, not a redesign.

## UI and UX

- Preserve the original compact dark interface, typography, spacing, palette,
  scoreboard, date-grouped tables, notes, glossary, tooltips, accessibility,
  keyboard behavior, and hourly refresh.
- Preserve the original tab order and content:
  Overview, Every application, Replies & decisions, Glossary.
- New decision aids belong only in the additive **Salary & work mode** tab,
  using the original page's existing cards, bars, labels, and semantic colors.
- Do not add a hero, alternate navigation, dashboard shell, new design system,
  composite fit score, or inferred ledger facts.
- Keep `public/index.html` and `public/tracker.html` byte-identical.
- Keep `vendor/tracker.html` as the untouched baseline used for parity checks.

## Data

- During the transition, the public `job-hunt-tracker/data.json` remains the
  source of truth. Career Canon reads it directly from
  `raw.githubusercontent.com/mike-kushman/job-hunt-tracker/main/data.json` and
  does not write back.
- Salary and work-mode figures must be derived only from explicit row values.
  Missing values remain visible. Do not convert equity, bonuses, hourly pay,
  non-USD salaries, or qualitative compensation into invented cash figures.

## Hosting

- Host and publish with GitHub Pages only.
- Do not add ChatGPT Sites, Cloudflare, Vercel, Netlify, or another hosting
  provider.
- Keep the deployable static artifact entirely inside `public/`.

## PDF

- The upstream `Job_Hunt_Ledger.pdf` is the immutable first part of the
  combined PDF.
- Visual aids may be appended after the original final page. Never restyle,
  remove, reorder, or re-pagination the original pages.
- Keep both `/Job_Hunt_Ledger.pdf` and `/Career_Canon.pdf` available and
  byte-identical.

## Validation

Before publishing:

```bash
npm run pdf
npm test
```

Also verify that the original PDF pages raster-match the upstream PDF and that
the two public PDF filenames are identical.
