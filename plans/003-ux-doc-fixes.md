# Plan 003 — Small UX/doc fixes

**Audit HEAD:** `197fbab`
**Findings covered:** #5 (commit filter stuck open), #8 (README/footer copy drift), #9 (theme-color meta stale in light mode)

## Why this matters

These are all tiny, disjoint, cheap fixes:
- `.commit-filter` `<details>` stays open when user clicks outside or presses Escape — unlike `.nav-menu` which handles both (app.js:301-310).
- README's CI list says "blog .md changed → PDF rebuilt" — false; `resume-pdf.yml` triggers on `build-resume.py` + `Barun-Tayenjam-Tech-Lead-Resume.md`, not blog posts.
- Footer's "Tech Lead Notes" link points to the homepage itself — vestigial from the site's previous brand.
- `theme-color` meta (`#050a0c`) never updates when the user toggles themes — mobile browser chrome stays dark even in light mode.

## Current state

### `app.js` lines 301-310 (copy this pattern, exact)
```js
/* ── 10. close mobile menu: link tap, Escape, outside click ── */
$$('.nav-menu .m-links a').forEach(a => a.addEventListener('click', () => {
  const d = a.closest('details'); if (d) d.removeAttribute('open');
}));
addEventListener('keydown', e => {
  if (e.key === 'Escape') $$('.nav-menu[open]').forEach(d => d.removeAttribute('open'));
});
addEventListener('click', e => {
  $$('.nav-menu[open]').forEach(d => { if (!d.contains(e.target)) d.removeAttribute('open'); });
});
```
`.commit-filter` (app.js:203-206) gets no close handlers.

### `app.js` theme toggle (lines 289-299)
```js
/* ── 9. theme toggle ──────────────────────────────────── */
const tbtn = $('#themeBtn');
function applyTheme(t) {
  document.documentElement.setAttribute('data-theme', t);
  ...
}
if (tbtn) { ... tbtn.addEventListener('click', () => applyTheme(...)); }
```
Never touches `theme-color` meta tag (`<meta name="theme-color" content="#050a0c">` at index.html:6).

### `index.html` lines 6, 358
- Line 6: `<meta name="theme-color" content="#050a0c">`
- Line 358: `<p>Marketo API · Zoho Deluge · Google Apps Script · DevOps · AI · <a href="https://baruntayenjam.github.io/" style="color:var(--acc)">Tech Lead Notes</a></p>`

### `README.md` lines 37-45
CI list item 3: "blog .md changed → PDF rebuilt" (incorrect).

## Plan

### Step 1 — close `.commit-filter` on click-away + Escape

In `app.js`, extend the existing EventTarget listeners in section 10 to also target `.commit-filter`:

```js
$$('.nav-menu .m-links a').forEach(a => a.addEventListener('click', () => {
  const d = a.closest('details'); if (d) d.removeAttribute('open');
}));
$$('.commit-filter .cf-opt').forEach(b => b.addEventListener('click', () => {
  const d = b.closest('details'); if (d) d.removeAttribute('open');
}));
addEventListener('keydown', e => {
  if (e.key === 'Escape') {
    $$('.nav-menu[open], .commit-filter[open]').forEach(d => d.removeAttribute('open'));
  }
});
addEventListener('click', e => {
  $$('.nav-menu[open], .commit-filter[open]').forEach(d => { if (!d.contains(e.target)) d.removeAttribute('open'); });
});
```

Style notes: `app.js` uses const `$`/`$$`, no frameworks, single IIFE, kebab section comments (`/* ── 10. ... ── */`). Match exactly.

### Step 2 — update `theme-color` on theme toggle

In `applyTheme(t)`, add:

```js
document.documentElement.setAttribute('data-theme', t);
const meta = document.querySelector('meta[name="theme-color"]');
if (meta) meta.setAttribute('content', t === 'light' ? '#f2f6f5' : '#050a0c');
if (tbtn) tbtn.textContent = ...;
```

Values come from `style.css` light theme `--bg:#f2f6f5` and dark `--bg:#050a0c` (css:432-438). Set it once at module load too so the initial state matches, or rely on `applyTheme` running at load — actually applyTheme is only called on click; the inline head script sets `data-theme` but not the meta. Add this to the head inline script as well:

```js
<script>(function(){...document.documentElement.setAttribute('data-theme',t);
  var meta=document.querySelector('meta[name="theme-color"]');if(meta)meta.setAttribute('content',t==='light'?'#f2f6f5':'#050a0c');...})();</script>
```

### Step 3 — copy fixes

README.md: change CI line 44 "- blog .md changed → PDF rebuilt" to "- resume .md changed → PDF rebuilt (Barun-Tayenjam-Tech-Lead-Resume.md)" — accurately reflect `resume-pdf.yml`.

index.html line 358: change footer link text from "Tech Lead Notes" to "Portfolio" and keep `href="https://baruntayenjam.github.io/"`. (Or remove the link — changing text is the minimal safe edit.)

## Hard boundaries

**In scope:** `app.js` sections 9-10 only; `index.html` line 6 meta + line 358 footer link text; `README.md` line 44 CI list item.

**Out of scope:** any design token, color, layout, nav structure, `.commit-filter` HTML structure, `style.css` except no changes at all. Do not add features — these are copy/behavior parity fixes only.

## Done criteria

```
python3 scripts/test_seo.py   # unchanged: 4 tests OK
# manual:
# - open index.html, open commit filter dropdown, click outside -> closes
# - press Escape with filter open -> closes
# - toggle theme -> mobile chrome color shifts dark<->light (verify on device or by reading meta attr after click)
```

Manual checks: filter close via click-away is DOM-observable (`details[open]` attribute gone). Theme-color: click toggle, inspect `meta[name="theme-color"]` content attribute changes to `#f2f6f5` (light) / `#050a0c` (dark). Press Escape with `.commit-filter[open]` → attribute removed.

No test framework exists for DOM here; these are verified by inspection + manual browser check. If you have Playwright available later, add 3 small tests to `scripts/test_seo.py` — but that is optional, not required.

## Test plan

Local: `python3 scripts/test_seo.py -v` → 4 OK. Manual DOM checks as above on `index.html` loaded in any browser (works file:// since app.js is module — serve via `python3 -m http.server 8000` per README to avoid module CORS).

## Maintenance note

Future additions of any `<details>` dropdown should reuse section 10's pattern instead of writing new listeners. `applyTheme` is the single place theme state is applied — keep the meta-tag update there so both paths (toggle + initial) stay in sync.

## Escape hatches

None. If `meta[name="theme-color"]` selector changes, update both locations (head inline script + `applyTheme`).
