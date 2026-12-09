# Plan 002 — Wire `scripts/test_seo.py` into CI

**Audit HEAD:** `197fbab`
**Finding covered:** #2 (SEO tests pass locally but never run on push)

## Why this matters

The site's SEO/AEO surface (sitemap canonicals, BlogPosting JSON-LD with 8 required fields per post, OG/Twitter meta, llms.txt discovery) is covered by `scripts/test_seo.py` — 4 unit tests, all passing (`python3 scripts/test_seo.py -v` → OK at HEAD). Nothing runs them in CI. A canonical/headline regression deploys silently.

## Current state

- `scripts/test_seo.py`: stdlib `unittest`, 4 classes (`TestSitemapCanonicals`, `TestBlogPostingSchema`, `TestSocialMeta`, `TestLlmsDiscovery`), 0.006s runtime, no network, no external deps.
- `.github/workflows/minify.yml`: Python isn't used; setup-node only. Follow the `resume-pdf.yml`/`og-image.yml` pattern (`actions/setup-python@v7`, `python-version: "3.12"`).
- No workflow references `test_seo.py` anywhere.

## Plan

### Step 1 — add CI job

Create `.github/workflows/seo.yml`:

```yaml
name: SEO Checks
on:
  push:
    paths: ["index.html", "blog/*.html", "sitemap.xml", "robots.txt", "scripts/test_seo.py"]
  workflow_dispatch:

permissions:
  contents: read

jobs:
  seo:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-python@v7
        with:
          python-version: "3.12"
      - run: python scripts/test_seo.py
```

Conventions: match `og-image.yml` naming (`jobs: gen:` analog → `jobs: seo:`), same checkout/setup-python majors (`v7`), `workflow_dispatch:` present, `permissions` scoped minimal (contents: read — no writes here). `on.push.paths` glob pattern `blog/*.html` — GitHub Actions supports globs in `paths`.

### Step 2 — keep tests cheap

Do not modify `scripts/test_seo.py`. It runs purely against the working tree files — no deployed site, no network. If future needs want deployed-site checks, that is a separate (and more complex) job; do not fold Playwright/curl here.

## Hard boundaries

**In scope:** `.github/workflows/seo.yml` (new).

**Out of scope:** `scripts/test_seo.py` edits, `index.html`/`sitemap.xml` content, any test besides the existing 4. Do not add network calls, browser launchers, or `--cov`.

## Done criteria

```
ls .github/workflows/seo.yml   # exists
python3 scripts/test_seo.py    # 4 tests, OK, unchanged behavior
```

Verify locally before committing. Push workflow to CI; confirm green run on next push matching the `paths` filter.

## Test plan

Local: `python3 scripts/test_seo.py -v` → 4 tests OK (already verified at HEAD). CI: push a trivial whitespace change to `index.html` → workflow triggers, `python scripts/test_seo.py` exits 0.

## Maintenance note

If `blog/*.html` count grows or a post drops a required field, CI fails at the right level (unit test). The `paths` filter above intentionally lists exactly the files that can break these 4 tests — touching only `app.js`/`style.css`/`content.json` will not trigger it, which matches the convention of scoped workflows in this repo.

## Escape hatches

None — this is a read-only job against local files. If the checkout is missing `scripts/test_seo.py` (it isn't), CI reports a missing-file error; fix the path, don't weaken the job.
