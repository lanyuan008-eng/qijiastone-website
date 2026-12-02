#!/usr/bin/env python3
"""把 output/static-mirror/site 部到一个新的 Netlify 站点（不动现网）。"""
import concurrent.futures as cf
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE_DIR = os.path.join(ROOT, "site")
TOKEN = open("/tmp/nf_token").read().strip()
API = "https://api.netlify.com/api/v1"
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def call(method, path, payload=None, raw=None, content_type="application/json"):
    data = raw if raw is not None else (json.dumps(payload).encode() if payload is not None else None)
    req = urllib.request.Request(API + path, data=data, method=method)
    req.add_header("Authorization", "Bearer " + TOKEN)
    if data is not None:
        req.add_header("Content-Type", content_type)
    try:
        with opener.open(req, timeout=180) as r:
            body = r.read()
            return r.status, json.loads(body or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def sha1(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def walk():
    out = {}
    for dp, _, fs in os.walk(SITE_DIR):
        for f in fs:
            full = os.path.join(dp, f)
            rel = os.path.relpath(full, SITE_DIR).replace(os.sep, "/")
            out[rel] = full
    return out


def main():
    files = walk()
    print("local files:", len(files), flush=True)
    digest = {rel: sha1(full) for rel, full in files.items()}

    name = sys.argv[1] if len(sys.argv) > 1 else "qijiastone-static"
    status, hits = call("GET", "/sites?name=%s&per_page=10" % name)
    site = next((x for x in (hits or []) if x.get("name") == name), None) if status == 200 else None
    if site:
        print("reuse site", site["id"], flush=True)
    else:
        status, site = call("POST", "/sites", {"name": name, "account_slug": "lanyuan008"})
        print("create site ->", status, site.get("id"), site.get("ssl_url"), flush=True)
        if status >= 300:
            print(site)
            return 1
    if not site.get("id"):
        print("no site id", site)
        return 1
    site_id = site["id"]
    print("site id:", site_id, "url:", site.get("ssl_url") or site.get("url"), flush=True)

    status, dep = call("POST", "/sites/%s/deploys" % site_id, {"files": digest})
    print("create deploy ->", status, flush=True)
    if status >= 300:
        print(dep)
        return 1
    did = dep["id"]
    required = dep.get("required") or []
    print("deploy", did, "required:", len(required), flush=True)

    # required 里给的是 sha1，需要反查本地路径
    by_sha = {}
    for rel, full in files.items():
        by_sha.setdefault(digest[rel], []).append((rel, full))

    # 兜底：required 若已经是路径则直接用
    if required and required[0] not in by_sha:
        todo = [(r.lstrip("/"), files.get(r.lstrip("/"))) for r in required]
    else:
        todo = [by_sha[s][0] for s in required if s in by_sha]

    def upload(item):
        rel, full = item
        with open(full, "rb") as f:
            data = f.read()
        st, _ = call("PUT", "/deploys/%s/files/%s" % (did, rel),
                     raw=data, content_type="application/octet-stream")
        return rel, st

    ok = fail = 0
    with cf.ThreadPoolExecutor(max_workers=6) as ex:
        for i, (rel, st) in enumerate(ex.map(upload, todo), 1):
            if st < 300:
                ok += 1
            else:
                fail += 1
                print("  upload FAIL", rel, st, flush=True)
            if i % 50 == 0:
                print("  uploaded %d/%d" % (i, len(todo)), flush=True)
    print("upload ok=%d fail=%d" % (ok, fail), flush=True)
    print("preview:", "https://%s--%s.netlify.app" % (did[:8], name), flush=True)
    json.dump({"site_id": site_id, "deploy_id": did}, open("/tmp/newsite.json", "w"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
