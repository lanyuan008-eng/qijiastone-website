#!/usr/bin/env python3
"""把 qijiastone.com 镜像成纯静态站，并注入 WhatsApp 入口。

输出目录：output/static-mirror/site
"""
import concurrent.futures as cf
import json
import os
import re
import sys
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE_DIR = os.path.join(ROOT, "site")
SNIPPET = open(os.path.join(ROOT, "..", "whatsapp-cta", "netlify-snippet.html"), encoding="utf-8").read()

opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
BASE = "https://qijiastone.com"


def get(url, timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (mirror)"})
    return opener.open(req, timeout=timeout).read()


def save(path, data, binary=False):
    full = os.path.join(SITE_DIR, path)
    os.makedirs(os.path.dirname(full) or SITE_DIR, exist_ok=True)
    mode = "wb" if binary else "w"
    with open(full, mode, **({} if binary else {"encoding": "utf-8"})) as f:
        f.write(data)


def mirror_page(path):
    url = BASE + path
    html = get(url).decode("utf-8", "ignore")
    if "qj-wa" not in html:
        html = html.replace("</body>", SNIPPET + "\n</body>", 1)
    rel = "index.html" if path in ("", "/") else path.strip("/") + "/index.html"
    save(rel, html)
    return path, len(html)


def mirror_asset(p):
    path = p if p.startswith("/") else "/" + p
    data = get(BASE + path)
    save(path.lstrip("/"), data, binary=True)
    return path, len(data)


def main():
    pages = re.findall(r"<loc>(.*?)</loc>", get(BASE + "/sitemap.xml").decode())
    pages = [u.replace(BASE, "") or "/" for u in pages]
    print("pages:", len(pages), flush=True)

    with cf.ThreadPoolExecutor(max_workers=6) as ex:
        for p, n in ex.map(mirror_page, pages):
            print("  page", p, n, flush=True)

    for f in ("robots.txt", "sitemap.xml"):
        try:
            save(f, get(BASE + "/" + f).decode("utf-8", "ignore"))
            print("  meta", f, flush=True)
        except Exception as e:
            print("  meta FAIL", f, e, flush=True)

    assets = [f["path"] for f in json.load(open("/tmp/files.json"))]
    print("assets:", len(assets), flush=True)
    done = 0
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(mirror_asset, a) for a in assets]
        for fu in cf.as_completed(futs):
            done += 1
            if done % 100 == 0:
                print("  assets %d/%d" % (done, len(assets)), flush=True)
            try:
                fu.result()
            except Exception as e:
                print("  asset FAIL", e, flush=True)

    total = sum(os.path.getsize(os.path.join(dp, f))
                for dp, _, fs in os.walk(SITE_DIR) for f in fs)
    print("DONE files=%d total=%.1f MB" % (
        sum(len(fs) for _, _, fs in os.walk(SITE_DIR)), total / 1048576), flush=True)


if __name__ == "__main__":
    sys.exit(main())
