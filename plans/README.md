# Plans index — baruntayenjam.github.io

**Audit HEAD:** `197fbab` — feat(seo): social meta on blog posts, llms.txt discovery, trim index description

Executor stamps each plan; if `git rev-parse --short HEAD` here differs materially from a plan's stamped commit, re-check drift before executing.

| # | Plan | Findings covered | Status | Executed by |
|---|------|------------------|--------|-------------|
| 001 | 001-fresh-data-ci.md | 1 (stale commit wall), 3 (stale dateModified/lastmod) | DONE | agent-1 |
| 002 | 002-wire-seo-tests-ci.md | 2 (SEO tests not in CI) | DONE | agent-2 |
| 003 | 003-ux-doc-fixes.md | 5 (commit filter stuck open), 8 (README/footer drift), 9 (theme-color in light mode) | DONE | agent-4 |
| 004 | 004-low-priority-hygiene.md | 4 (og-image fonts), 6 (ccar-f-prep left untouched), 7 (unpinned esbuild) | DONE | agent-3 |

## Execution summary (all at HEAD 197fbab)

All four plans executed, no commits/pushes made — changes sit uncommitted in the working tree for review.

### 001 — Fresh-data CI (fresh data + honest dates)
- scripts/refresh-dates.py (NEW): rewrites sitemap.xml lastmod + index.html JSON-LD dateModified from git last-commit dates; idempotent, exit-1 guard if dateModified pattern count changes.
- .github/workflows/fresh-data.yml (NEW): weekly cron "0 3 * * 1" + workflow_dispatch; runs scripts/fetch-commits.py then scripts/refresh-dates.py; git-auto-commits.
- scripts/test_seo.py: added TestFreshDates (stale-dateMod guard + lastmod ISO validation).
- index.html: both dateModified 2026-09-17 → 2026-11-25. sitemap.xml: all five lastmod → 2026-11-25.

### 002 — SEO tests in CI
- .github/workflows/seo.yml (NEW): push on index.html/blog/*.html/sitemap.xml/robots.txt/scripts/test_seo.py + workflow_dispatch; contents: read; python3 scripts/test_seo.py.

### 003 — UX/doc fixes
- app.js: applyTheme() now updates meta[name="theme-color"]; Escape/click-away now also closes .commit-filter.
- index.html: head inline script syncs theme-color on load; footer link "Tech Lead Notes" → "Portfolio".
- README.md: CI item corrected to resume .md → PDF rebuilt.

### 004 — Asset hygiene
- assets/fonts/ttf/Syne-ExtraBold.ttf + SpaceGrotesk-Regular.ttf (NEW): brand TTFs instanced from google/fonts variables, downloaded to 68K/86K, PIL-verified.
- scripts/gen-og.py: font() now tries brand TTFs first (DejaVu fallback unchanged).
- .github/workflows/minify.yml: esbuild pinned to @0.28.2 on both minify steps.
- ccar-f-prep: left untouched per decision.

## Verification results

- python3 scripts/test_seo.py -v → 6/6 OK
- python3 scripts/refresh-dates.py (run 2) → byte-identical, idempotent
- python3 scripts/gen-og.py → wrote og-image.png
- local http smoke test → index/app.min.js/style.min.css/commits.json/blog/sitemap/robots/llms/og-image all HTTP 200
- npx -y esbuild@0.28.2 → app.min.js 7.6KB, style.min.css 34.4KB

Nothing else was touched. ccar-f-prep remains unlinked and uncommitted as decided.
