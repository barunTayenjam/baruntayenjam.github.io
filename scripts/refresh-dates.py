#!/usr/bin/env python3
"""Refresh sitemap.xml lastmod and index.html JSON-LD dateModified from git dates.

For each source file (index.html, blog/*.html, resume PDF) computes
`git log -1 --format=%cI -- <path>` (YYYY-MM-DD) and writes it into:
- sitemap.xml: each <ns0:lastmod> matched by URL -> source path
- index.html: every "dateModified":"YYYY-MM-DD" (exactly 2 expected)

stdlib only. Idempotent: writes only when content changed.
"""
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SITEMAP_NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
DATE_RE = re.compile(r'"dateModified":"\d{4}-\d{2}-\d{2}"')

SOURCES = [
    "index.html",
    "blog/building-commit-galaxy.html",
    "blog/one-command-git-automation.html",
    "blog/automating-devops-toil.html",
    "Barun-Tayenjam-Tech-Lead-Resume.pdf",
]


def commit_date(path):
    out = subprocess.run(
        ["git", "log", "-1", "--format=%cI", "--", path],
        capture_output=True, text=True, check=True, cwd=ROOT,
    )
    return out.stdout.splitlines()[0][:10]


def loc_to_source(loc):
    from urllib.parse import urlparse
    path = urlparse(loc).path
    if path in ("", "/"):
        return "index.html"
    return path.lstrip("/")


def refresh_sitemap(dates):
    path = os.path.join(ROOT, "sitemap.xml")
    tree = ET.parse(path)
    root = tree.getroot()
    changed = False
    for url in root.iter(SITEMAP_NS + "url"):
        loc_el = url.find(SITEMAP_NS + "loc")
        source = loc_to_source(loc_el.text.strip())
        date = dates.get(source)
        if not date:
            print(f"warning: no commit date for {source} ({loc_el.text})",
                  file=sys.stderr)
            continue
        lastmod = url.find(SITEMAP_NS + "lastmod")
        if lastmod.text != date:
            lastmod.text = date
            changed = True
    if changed:
        tree.write(path, xml_declaration=True, encoding="utf-8")
        print(f"refreshed {path}")


def refresh_index(dates):
    path = os.path.join(ROOT, "index.html")
    date = dates["index.html"]
    with open(path, encoding="utf-8") as fh:
        html = fh.read()
    matches = DATE_RE.findall(html)
    if len(matches) != 2:
        print(f"warning: expected 2 dateModified literals in {path}, "
              f"found {len(matches)}", file=sys.stderr)
        sys.exit(1)
    new = DATE_RE.sub(f'"dateModified":"{date}"', html)
    if new != html:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(new)
        print(f"refreshed {path}")


def main():
    dates = {source: commit_date(source) for source in SOURCES}
    refresh_sitemap(dates)
    refresh_index(dates)


if __name__ == "__main__":
    main()
