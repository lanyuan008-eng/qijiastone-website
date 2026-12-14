#!/usr/bin/env python3
"""Deploy output/static-mirror/site to the EXISTING Netlify production site."""
import concurrent.futures as cf
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request

import sitemap_build

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE_DIR = os.path.join(ROOT, "site")
TOKEN = open("/tmp/nf_token").read().strip()
SITE_ID = "08012e91-7975-4017-994a-0bc3b0a980ee"
API = "https://api.netlify.com/api/v1"
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def call(method, path, payload=None, raw=None, content_type="application/json"):
    data = raw if raw is not None else (
        json.dumps(payload).encode() if payload is not None else None)
    req = urllib.request.Request(API + path, data=data, method=method)
    req.add_header("Authorization", "Bearer " + TOKEN)
    if data is not None:
        req.add_header("Content-Type", content_type)
    try:
        with opener.open(req, timeout=300) as r:
            body = r.read()
            return r.status, json.loads(body or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def walk():
    files, digest = {}, {}
    for base, _, names in os.walk(SITE_DIR):
        for n in names:
            full = os.path.join(base, n)
            rel = os.path.relpath(full, SITE_DIR).replace(os.sep, "/")
            files[rel] = full
            with open(full, "rb") as f:
                digest[rel] = hashlib.sha1(f.read()).hexdigest()
    return files, digest


def main():
    # lastmod must ship with the deploy it describes: refresh before the digest walk.
    print("== sitemap ==", flush=True)
    sitemap_changed, _rows = sitemap_build.write()
    if sitemap_changed:
        print("  NOTE: site/sitemap.xml was stale and has been refreshed — "
              "commit it so the repo matches production", flush=True)

    files, digest = walk()
    print("local files:", len(files), flush=True)

    st, dep = call("POST", "/sites/%s/deploys" % SITE_ID, {"files": digest})
    if st >= 300:
        print("create deploy failed", st, dep, flush=True)
        return 1
    did = dep["id"]
    required = dep.get("required") or []
    print("deploy", did, "required:", len(required), flush=True)

    by_sha = {}
    for rel, h in digest.items():
        by_sha.setdefault(h, []).append(rel)

    todo = []
    for sha in required:
        lst = by_sha.get(sha)
        if lst:
            todo.append(lst[0])
    print("to upload:", len(todo), flush=True)

    def upload(rel):
        with open(files[rel], "rb") as f:
            data = f.read()
        st2, _ = call("PUT", "/deploys/%s/files/%s" % (did, rel), raw=data,
                      content_type="application/octet-stream")
        return rel, st2

    ok = fail = 0
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        for rel, st2 in ex.map(upload, todo):
            if st2 < 300:
                ok += 1
            else:
                fail += 1
                print("  FAIL", rel, st2, flush=True)
    print("uploaded ok=%d fail=%d" % (ok, fail), flush=True)
    print("deploy id:", did)
    print("url: https://%s--%s.netlify.app" % (did[:8], "qijiastone-static"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
