# Prospect Funnel Builder (First 3 Rows)

This repository now includes `run_first3.py`, which processes only the first three prospects from `prospects.csv` and generates:

- `generated_pages/<prospect-slug>/index.html` (single-file landing page draft)
- `generated_pages/<prospect-slug>/research.json` (scraped intelligence summary)
- `prospects_with_pages.csv` (copied first-3 rows with `github_pages_url` placeholder)

## Run

```bash
python3 run_first3.py
```

## Expected CSV headers

Use at least these columns:

- `name`
- `website`

Alternative header aliases supported: `Name`, `Website`, `url`.

## Notes

- The script performs homepage scraping only (best effort) and infers voice/offer/audience from visible copy.
- GitHub repo creation and GitHub Pages deployment are marked as placeholders (`PENDING_DEPLOYMENT/...`) and should be completed in an authenticated environment.
