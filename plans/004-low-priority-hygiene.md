# Plan 004 — Low-priority hygiene: og-image fonts, ccar-f-prep orphan, pinned esbuild

**Audit HEAD:** `197fbab`
**Findings covered:** #4 (og-image renders in DejaVu, not brand fonts), #6 (`ccar-f-prep/` orphaned), #7 (unpinned `npx -y esbuild` in CI)

## Why this matters

- og-image.png is the only visual preview in social shares; it renders in DejaVu Sans, not Syne/Space Grotesk — brand mismatch between preview and site.
- `ccar-f-prep/` (3 HTML files — `guide.html`, `index.html`, `quiz.html`) is committed, live on Pages, recent commits (`57f4fed`, `6b32099`), but linked from nothing (index.html, sitemap.xml, llms.txt, robots.txt all have zero refs). Either it should ship as a linked feature or it should not be here.
- CI's minify workflow runs `npx -y esbuild` — latest version every run, no lockfile, no pin. A breaking esbuild release could alter minified output silently on a push.

## Current state

### Finding 4 — `scripts/gen-og.py`
PIL-only generator, loads only DejaVu TTFs:
```python
def font(sz, bold=True):
    for p in [
        "/usr/share/fonts/TTF/DejaVuSans%s.ttf" % ...
    ]:
```
Brand fonts live in `assets/fonts/*.woff2`. PIL (`ImageFont.truetype`) cannot read woff2. Solution: download TTFs (not woff2) from Google Fonts at build time, or commit static TTFs under `assets/fonts/` alongside woff2 (they're small; Syne 400/700/800 TTFs ~120KB total).

**Site fonts in use (from `style.css` @font-face):** Syne 600-800 (display), Instrument Serif 400/italic, Space Grotesk 300-700, JetBrains Mono 400-600. og-image only needs: Syne 800 (name, stat values), Space Grotesk 400 (subtitle, labels).

### Finding 6 — `ccar-f-prep/`
3 standalone HTML pages (study deck UI, quiz engine, guide). Recent, finished work. Zero inbound links. Has its own inline styles (separate visual language from portfolio: `--accent: #d97757`, different tokens).

### Finding 7 — `.github/workflows/minify.yml`
```yaml
- run: npx -y esbuild app.js --minify --format=esm --outfile=app.min.js
- run: npx -y esbuild style.css --minify --outfile=style.min.css
```

## Plan

### Step 1 — commit TTF variants of brand fonts for PIL

Download static TTFs (Syne 800, Space Grotesk 400) from Google Fonts:
```
https://fonts.google.com/download?family=Syne        # or grab from github.com/google/fonts (OFL)
https://fonts.google.com/download?family=Space%20Grotesk
```
Add to `assets/fonts/ttf/` (or use an existing `assets/fonts/` directory with a clear name).

Modify `scripts/gen-og.py` `font()` to look in `assets/fonts/ttf/` first (keep DejaVu fallback, which works in CI without extra setup).

```python
def font(sz, bold=True):
    # try brand fonts first (assets/fonts/ttf/syne-800.ttf, sgrotesk-400.ttf)
    # fallback: DejaVu paths (unchanged)
```

### Step 2 — decide ccar-f-prep: ship or archive

**Decision required from user before execution.** Do not decide for them.

Option A — Link as a project row item:
- Add a `row-item` in index.html's `#work` section:
```html
<a class="row-item" href="ccar-f-prep/index.html">
  <span class="ri-title">CCAR-F Study Deck</span>
  <span class="ri-stack">HTML · JS · Quiz Engine</span>
  <span class="ri-desc">Interactive study deck + adaptive quiz for CCAR-F exam prep — 60-item sampling, trap-answer practice.</span>
  <span class="ri-arrow" aria-hidden="true">↗</span>
</a>
```
- Add `ccar-f-prep/index.html` to sitemap.xml with `noindex` meta removed (currently has none — add `<meta name="robots" content="index">` implicitly by omission, just add sitemap entry).

Option B — Remove from repo and Pages (keeps git history if ever needed):
```
git rm -r ccar-f-prep/
```
- Confirm no external links point to it before removal (check GitHub commits referring to it — commits `57f4fed`, `6b32099` are the only ones; site files don't reference it).

### Step 3 — pin esbuild in minify workflow

`.github/workflows/minify.yml`:
```yaml
- run: npx -y esbuild@0.25.0 app.js --minify --format=esm --outfile=app.min.js
- run: npx -y esbuild@0.25.0 style.css --minify --outfile=style.min.css
```
Check current latest esbuild version at time of execution:
```
npm view esbuild version
```
Pin to that exact version. Add a `.github/dependabot.yml` or note in README to bump manually (repo has no Node package manifest — `npx` only — so Dependabot has nothing to track; a manual note is sufficient).

## Hard boundaries

**In scope:** `assets/fonts/ttf/*` (new), `scripts/gen-og.py` (font() only), `index.html` (#work section if Option A), `sitemap.xml` (if Option A), `.github/workflows/minify.yml` (version pin), `ccar-f-prep/` (Option B only).

**Out of scope:** `style.css` @font-face blocks (woff2 only — do not add ttf to CSS pipeline, they are for PIL only), `content.json`, `llms.txt`, `test_seo.py`, existing `og-image.yml` trigger paths, blog posts. Do not add `ccar-f-prep` to `llms.txt` without first linking from index.html — llms.txt is a discovery doc, not a first-class publisher.

## Done criteria

```
python3 scripts/gen-og.py        # og-image.png regenerated, no error
ls assets/fonts/ttf/             # ≥2 ttf files present
python3 scripts/test_seo.py      # 4+ tests OK (6 if plan 001 merged first)
# Step 3:
grep 'esbuild@' .github/workflows/minify.yml   # two pinned version strings, no bare 'esbuild'
# Option A:
grep ccar-f-prep index.html sitemap.xml       # both reference it
# Option B:
test ! -d ccar-f-prep                         # directory removed
```

## Test plan

`python3 scripts/gen-og.py` → writes og-image.png without error. Diff og-image.png before/after — text renders in Syne (visually distinct from DejaVu — rounder, tighter). Manual review: `open og-image.png` (macOS) or `xdg-open og-image.png` (Linux). CI runs `gen-og.py` in `og-image.yml` — verify same run passes (it runs on push of `scripts/gen-og.py`).

## Maintenance note

If brand fonts change (unlikely), re-download TTFs. If esbuild publishes a breaking major, workflow fails on minify run — safe failure mode (minified assets just don't regenerate until version is bumped).

## Escape hatches

- If Google Fonts download URLs do not yield direct TTF files at execution time, use the [google/fonts GitHub repo](https://github.com/google/fonts) raw URLs (OFL license permits redistribution in a repo).
- If `ccar-f-prep/` has inbound links from external sources (YouTube, LinkedIn — check before removing), choose Option A or leave untouched.
- If esbuild's minified output changes at the pinned version (introduced a regression), revert pin to the previously-known-good version rather than debugging the release.
