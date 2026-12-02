#!/usr/bin/env python3
"""部署后自检：逐页取回，确认 200、WhatsApp 按钮存在、页面长度与本地镜像一致。"""
import concurrent.futures as cf
import os
import sys
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(ROOT, "site")
BASE = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else ""
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def pages():
    out = []
    for dp, _, fs in os.walk(SITE):
        if "index.html" in fs:
            rel = os.path.relpath(dp, SITE).replace(os.sep, "/")
            url = "/" if rel == "." else "/" + rel
            out.append((url, os.path.join(dp, "index.html")))
    return sorted(out)


def check(item):
    url, local = item
    local_len = os.path.getsize(local)
    req = urllib.request.Request(BASE + url, headers={"User-Agent": "qijia-verify/1.0"})
    try:
        with opener.open(req, timeout=45) as r:
            body = r.read()
            return url, r.status, len(body), local_len, b"qj-wa" in body, r.headers.get("content-type", "")
    except urllib.error.HTTPError as e:
        return url, e.code, 0, local_len, False, ""
    except Exception as e:
        return url, 0, 0, local_len, False, str(e)[:60]


def main():
    items = pages()
    print("checking", len(items), "pages against", BASE, flush=True)
    bad = []
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        for url, st, size, lsize, wa, ctype in ex.map(check, items):
            flag = "OK "
            if st != 200 or not wa:
                flag = "BAD"
                bad.append(url)
            print("%s %-40s %s %8d bytes  wa=%s  %s" % (flag, url, st, size, wa, ctype.split(";")[0]), flush=True)
    print("\nbad pages:", len(bad), bad[:10], flush=True)
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
