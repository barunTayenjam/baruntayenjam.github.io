# Plan 001 — Fresh-data CI: commit wall, sitemap lastmod, JSON-LD dateModified

**Audit HEAD:** `197fbab`
**Findings covered:** #1 (commit wall stale ~3 months), #3 (dateModified/lastmod hardcoded 2026-09-17)

## Why this matters

PRODUCT.md commits to "Honest data: the commit wall renders only real commits — no synthetic filler." The wall's source, `commits.json`, currently stops at 2026-09-16 while the repo has newer commits. Same staleness pattern in `sitemap.xml` lastmod and `index.html` JSON-LD `dateModified` — both frozen at 2026-09-17 even though `197fbab` landed later. Search engines and the wall itself degrade silently.

## Current state

### `scripts/fetch-commits.py`
- 104 lines, stdlib-only (`urllib.request`), writes `commits.json` (list of `{hash, date, repo, msg, add, del}`), hits both GitHub accounts (`baruntayenjam`, `barungrazitti`), LATEST_N=100, ~40 requests/run.
- Unauthenticated = 60 req/hr. Works locally today.

### `sitemap.xml`
- Hand-written, every `lastmod` literal `2026-09-17`, `changefreq monthly`, `priority` 1.0/0.8/0.8/0.8/0.6.

### `index.html` JSON-LD (three blocks)
```html
<script type="application/ld+json">
{"@context":"https://schema.org","@type":"ProfilePage","@id":"...#profile","url":"...","dateModified":"2026-09-17","mainEntity":...}
</script>
<script type="application/ld+json">
{"@context":"https://schema.org","@type":"WebSite","name":"Barun Tayenjam — Technical Lead","url":"...","dateModified":"2026-09-17"}
</script>
```
ProfilePage and WebSite blocks both hardcode `dateModified`. Person block has none.

### `.github/workflows/` (conventions to match)
- Three existing workflows: `minify.yml`, `og-image.yml`, `resume-pdf.yml`.
- Pattern: `actions/checkout@v7`, `actions/setup-node@v7` / `actions/setup-python@v7` (python `3.12`), scoped `permissions: contents: write`, `stefanzweifel/git-auto-commit-action@v7` with `commit_message` + `file_pattern`.
- Node version pinned to `"22"` in minify.yml.

## Plan

### Step 1 — script to refresh sitemap + JSON-LD dates

Create `scripts/refresh-dates.py`:
- Reads `git log -1 --format=%cI` for `index.html` and each `blog/*.html` → per-file ISO date.
- Updates `sitemap.xml`: parse with `xml.etree.ElementTree` (preserve `ns0` namespace — do NOT rewrite prefixes), set each url's `lastmod` to the matching file's last-commit date (map by path: `/` → index.html, `/blog/<name>.html` → blog/<name>.html, `/Barun-Tayenjam-Tech-Lead-Resume.pdf` → `build-resume.py`'s own last commit — same source the resume workflow uses).
- Updates `index.html`: regex-replace `"dateModified":"2026-09-17"` (exact string, both JSON-LD blocks) with `"dateModified":"<index.html last-commit ISO date>"`. Match on the literal current value, not a loose pattern — if the literal is not found twice, print a warning and exit non-zero rather than silently skipping.
- Idempotent: running twice with no upstream change produces zero diff.

Conventions to match: see `scripts/gen-og.py` for style (stdlib, `#!/usr/bin/env python3`, short docstring with `ponytail:` note if simplifying).

### Step 2 — scheduled workflow

Create `.github/workflows/fresh-data.yml`, matching existing workflow conventions exactly:

```yaml
name: Refresh Commit Data
on:
  schedule:
    - cron: "0 3 * * 1"   # weekly, Monday 03:00 UTC
  workflow_dispatch:

permissions:
  contents: write

jobs:
  refresh:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
        with:
          fetch-depth: 0        # needed for accurate git log dates
      - uses: actions/setup-python@v7
        with:
          python-version: "3.12"
      - name: Fetch commits
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        run: python scripts/fetch-commits.py
      - name: Refresh dates
        run: python scripts/refresh-dates.py
      - uses: stefanzweifel/git-auto-commit-action@v7
        with:
          commit_message: "chore: refresh commits.json + sitemap/JSON-LD dates"
          file_pattern: "commits.json sitemap.xml index.html"
```

Note on `fetch-commits.py`: currently unauthenticated. Optional improvement (not required): read `Authorization: Bearer $GITHUB_TOKEN` header if env var set, to lift the 60/hr rate cap. If you add this, keep the unauthenticated path as fallback and do not change output format.

### Step 3 — test coverage

Add `TestFreshDates` to `scripts/test_seo.py`:
- Assert no `dateModified` literal `"2026-09-17"` remains in `index.html` (this is a regression guard, not a date-format check — dates will legitimately vary).
- Assert every `sitemap.xml` `lastmod` is a valid ISO date (`\d{4}-\d{2}-\d{2}`).

Do not assert specific values — the point is freshness mechanics, not a pinned date.

## Hard boundaries

**In scope:** `scripts/refresh-dates.py` (new), `.github/workflows/fresh-data.yml` (new), `scripts/test_seo.py` (add class only), `commits.json` / `sitemap.xml` / `index.html` (regenerated values only, never hand-edited).

**Out of scope:** `fetch-commits.py` output schema, `llms.txt`, `content.json`, blog post HTML bodies, `og-image.yml`/`resume-pdf.yml`/`minify.yml`, `style.css`/`app.js`, design tokens. Do not touch `.commit-filter` or any JS — that is plan 003 territory.

## Done criteria

```
python3 scripts/refresh-dates.py && git diff --stat   # sitemap.xml + index.html changed, nothing else
python3 scripts/refresh-dates.py && git diff --stat   # second run: no diff (idempotence)
python3 scripts/test_seo.py                            # all existing + 2 new tests pass
python3 -c "import json;json.load(open('commits.json'))"  # valid JSON, list of 100
```

## Test plan

Run `python3 scripts/test_seo.py -v` after Step 3. Expected: 6 tests, all ok. If a new test fails on a file you did not intend to change, STOP and report — do not loosen the assertion.

## Maintenance note

The workflow writes `index.html`, which is also in `minify.yml`'s `paths: [app.js, style.css]` trigger — those paths won't match date-only changes, so no minify storm. If you later add more JSON-LD blocks with `dateModified`, extend `refresh-dates.py`'s regex list; the warning-on-mismatch exit guards against drift.

## Escape hatches

- If `git log -1 --format=%cI` returns a date newer than today (clock skew in CI), STOP and report.
- If `sitemap.xml` structure changes (new URLs, different namespace prefix), STOP and report — do not guess.
- If GitHub API rate-limits (HTTP 403) during local verification, wait for reset window or add a token; do not reduce LATEST_N to work around it.
