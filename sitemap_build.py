#!/usr/bin/env python3
"""Refresh <lastmod> in site/sitemap.xml from real content changes.

What counts as a content change
-------------------------------
The page's copy and its content images. Everything else is ignored on purpose:

  * <script> / <style> blocks — interaction, JSON-LD, analytics
  * <header> / <footer> — shared boilerplate (nav, footer notice, ICP line)
  * attributes on surviving markup — injected <script> tags, the /visual.css
    <link>, loading/decoding hints, data-original-src fallbacks
  * <html lang="...">

So a stylesheet release, a phone-layout fix, a lazy-loading fix or a footer
notice does not bump 36 URLs to the same day. Adding a section, a paragraph, a
spec line or a photo does.

Date source
-----------
The newest commit whose page signature differs from its parent's signature.
Uncommitted content edits in the working tree use the file's mtime instead, so a
deploy made before the commit still ships honest dates.

The sitemap is written atomically (temp + os.replace): site/sitemap.xml is
hardlinked into cn-build/sitemap.xml by cn_transform.py, and an in-place write
would silently edit the domestic build too.

Run directly for a per-URL report:  python3 sitemap_build.py
"""
import hashlib
import os
import re
import subprocess
import tempfile
from datetime import date

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(ROOT, "site")
SITEMAP = os.path.join(SITE, "sitemap.xml")

SCRIPT_OR_STYLE_RE = re.compile(r"<(script|style)\b[^>]*>.*?</\1>", re.S | re.I)
LD_JSON_RE = re.compile(r'<script type="application/ld\+json">[\s\S]*?</script>', re.I)
HEADER_RE = re.compile(r"<header\b.*?</header>", re.S | re.I)
FOOTER_RE = re.compile(r"<footer\b.*?</footer>", re.S | re.I)
TAG_RE = re.compile(r"<[^>]+>")
IMG_RE = re.compile(r"<img\b[^>]*>", re.I)
SRC_RE = re.compile(r'\ssrc="([^"]*)"', re.I)
ALT_RE = re.compile(r'\salt="([^"]*)"', re.I)
WS_RE = re.compile(r"\s+")


def signature(html):
    """Fingerprint of the copy, content images and structured data on a page."""
    structured = LD_JSON_RE.findall(html)
    body = LD_JSON_RE.sub("", html)
    body = SCRIPT_OR_STYLE_RE.sub("", body)
    body = HEADER_RE.sub("", body)
    body = FOOTER_RE.sub("", body)
    images = []
    for tag in IMG_RE.findall(body):
        src = SRC_RE.search(tag)
        alt = ALT_RE.search(tag)
        images.append("%s|%s" % (src.group(1) if src else "", alt.group(1) if alt else ""))
    text = WS_RE.sub(" ", TAG_RE.sub(" ", body)).strip()
    digest = hashlib.sha1()
    digest.update(text.encode("utf-8"))
    digest.update(b"\x00")
    digest.update("\n".join(images).encode("utf-8"))
    digest.update(b"\x00")
    digest.update(WS_RE.sub(" ", " ".join(structured)).encode("utf-8"))
    return digest.hexdigest()


def git(*args):
    try:
        res = subprocess.run(["git", "-C", ROOT] + list(args),
                             capture_output=True, text=True, timeout=30)
        return res.stdout if res.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def url_to_rel(url):
    path = url.split("qijiastone.com", 1)[-1]
    if path in ("", "/"):
        return "site/index.html"
    return "site" + path.rstrip("/") + "/index.html"


def content_date(rel_path):
    """Newest date on which this page's copy/images changed."""
    full = os.path.join(ROOT, rel_path)
    if not os.path.exists(full):
        return None
    head_sig = git("rev-parse", "--verify", "-q", "HEAD")
    if not head_sig:
        return date.fromtimestamp(os.path.getmtime(full)).isoformat()

    head_html = git("show", "HEAD:" + rel_path)
    if head_html:
        with open(full, encoding="utf-8") as fh:
            working_sig = signature(fh.read())
        if working_sig != signature(head_html):
            return date.fromtimestamp(os.path.getmtime(full)).isoformat()

    log = git("log", "--format=%H|%cd|%s", "--date=short", "--", rel_path)
    commits = [line.split("|", 2) for line in log.strip().splitlines() if line.strip()]
    for i, (sha, committed, _subject) in enumerate(commits):
        blob = git("show", "%s:%s" % (sha, rel_path))
        if not blob:
            continue
        if i + 1 >= len(commits):
            return committed
        parent = git("show", "%s:%s" % (commits[i + 1][0], rel_path))
        if not parent or signature(parent) != signature(blob):
            return committed
    return date.fromtimestamp(os.path.getmtime(full)).isoformat()


URL_BLOCK_RE = re.compile(r"<url>[\s\S]*?</url>")
LOC_RE = re.compile(r"<loc>([^<]+)</loc>")
LASTMOD_RE = re.compile(r"<lastmod>[^<]*</lastmod>")


def write(sitemap=SITEMAP, verbose=False):
    """Rewrite every <lastmod>; returns (changed, rows)."""
    if not os.path.exists(sitemap):
        print("  sitemap.xml not found, skipped")
        return False, []

    with open(sitemap, encoding="utf-8") as fh:
        xml = fh.read()
    rows = []

    def repl(match):
        block = match.group(0)
        loc = LOC_RE.search(block)
        if not loc:
            return block
        url = loc.group(1).strip()
        rel = url_to_rel(url)
        day = content_date(rel)
        if day is None:
            print("  missing page for %s, left unchanged" % url)
            return block
        old = LASTMOD_RE.search(block)
        rows.append((url, old.group(0)[9:-10] if old else None, day))
        if old:
            return block.replace(old.group(0), "<lastmod>%s</lastmod>" % day, 1)
        return block.replace(loc.group(0), loc.group(0) + "\n<lastmod>%s</lastmod>" % day, 1)

    xml = URL_BLOCK_RE.sub(repl, xml)

    if verbose:
        for url, old, new in rows:
            mark = "=" if old == new else "~"
            print("  %s %-52s %s -> %s" % (mark, url.replace("https://qijiastone.com", ""), old, new))

    current = open(sitemap, encoding="utf-8").read()
    if current == xml:
        print("  sitemap.xml already current (%d urls)" % len(rows))
        return False, rows

    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(sitemap), prefix=".sitemap-")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(xml)
    os.chmod(tmp, 0o644)
    os.replace(tmp, sitemap)
    changed = sum(1 for _u, old, new in rows if old != new)
    print("  wrote sitemap.xml (%d urls, %d lastmod updated)" % (len(rows), changed))
    return True, rows


if __name__ == "__main__":
    write(verbose=True)
