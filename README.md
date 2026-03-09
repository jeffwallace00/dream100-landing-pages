# Prospect Funnel Builder (First 3 Rows)

`run_first3.py` processes only the first three prospects from `prospects.csv` and generates:

- `generated_pages/<prospect-slug>/index.html`
- `generated_pages/<prospect-slug>/research.json`
- `prospects_with_pages.csv` with `github_pages_url`

It now also deploys each generated page to GitHub Pages automatically when `GITHUB_TOKEN` is set.

## Run

```bash
python3 run_first3.py
```

## Required CSV headers

- `name`
- `website`

Supported aliases: `Name`, `Website`, `url`.

## GitHub deployment

Set a token with permissions to create repositories and manage pages:

```bash
export GITHUB_TOKEN=your_token_here
python3 run_first3.py
```

For each of the first three prospects, the script will:

1. Create or reuse a repository named `<prospect-slug>-funnel`
2. Upload generated `index.html`
3. Enable GitHub Pages from `main` branch root
4. Write the resulting GitHub Pages URL to `prospects_with_pages.csv`

If `GITHUB_TOKEN` is missing, `github_pages_url` will contain `PENDING_DEPLOYMENT/...` placeholders.
