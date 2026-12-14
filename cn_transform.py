#!/usr/bin/env python3
"""Build .cn variant of qijiastone site:
- hardlink-mirror site/ -> cn-build/ (assets shared, no extra disk)
- replace WhatsApp floating button with WeChat QR modal button
- append ICP filing number to footer
- rewrite canonical/og:url/hreflang to qijiastone.cn
Source of truth (site/) stays untouched for Netlify deploys.
"""
import os, re, shutil, glob

SRC = os.path.join(os.path.dirname(__file__), "site")
DST = os.path.join(os.path.dirname(__file__), "cn-build")
ICP = "闽ICP备2026044801号-1"
ICP_URL = "https://beian.miit.gov.cn/"
COMPANY = "新柒佳石材（福建）实业有限公司"

WECHAT_SNIPPET = """<!-- ============================================================
     Qijia Stone .cn · 微信咨询组件（国内站专用，替代 WhatsApp）
     ============================================================ -->
<style>
  #qj-wx{position:fixed;right:20px;bottom:20px;z-index:2147483000;display:inline-flex;
    align-items:center;gap:10px;background:#07c160;color:#fff;text-decoration:none;
    font:600 14px/1 -apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif;
    padding:13px 18px;border-radius:999px;box-shadow:0 8px 26px rgba(0,0,0,.22);
    border:0;cursor:pointer;transition:transform .18s ease,box-shadow .18s ease;
    -webkit-tap-highlight-color:transparent}
  #qj-wx:hover{transform:translateY(-2px);box-shadow:0 12px 32px rgba(0,0,0,.28)}
  #qj-wx svg{flex:0 0 auto;display:block}
  #qj-wx-modal{position:fixed;inset:0;z-index:2147484000;display:none;align-items:center;
    justify-content:center;background:rgba(0,0,0,.55);padding:24px}
  #qj-wx-modal.on{display:flex}
  #qj-wx-card{position:relative;background:#fff;color:#222;border-radius:16px;
    padding:28px 28px 22px;max-width:320px;width:100%;text-align:center;
    font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif;
    box-shadow:0 18px 60px rgba(0,0,0,.35)}
  #qj-wx-card img{display:block;width:100%;max-width:240px;margin:16px auto 10px;border-radius:8px}
  #qj-wx-card h3{margin:0;font-size:17px;color:#111}
  #qj-wx-card p{margin:2px 0 0;font-size:13px;line-height:1.6;color:#666}
  #qj-wx-close{position:absolute;top:8px;right:8px;width:32px;height:32px;border:0;
    background:transparent;color:#999;font-size:22px;line-height:1;cursor:pointer}
  #qj-wx-close:hover{color:#333}
</style>
<button id="qj-wx" type="button" aria-label="微信扫码咨询">
  <svg viewBox="0 0 24 24" width="24" height="24" fill="currentColor" aria-hidden="true">
    <path d="M8.69 3C4.98 3 2 5.63 2 8.86c0 1.86 1 3.5 2.56 4.58l-.64 2.05 2.36-1.25c.77.22 1.57.35 2.41.35.18 0 .35 0 .52-.02a5.6 5.6 0 0 1-.24-1.63c0-3.35 3.06-6.06 6.83-6.06.24 0 .47.01.7.03C15.79 4.68 12.52 3 8.69 3zm-2.3 3.05a.92.92 0 1 1 0 1.84.92.92 0 0 1 0-1.84zm4.62 0a.92.92 0 1 1 0 1.84.92.92 0 0 1 0-1.84zM15.31 8.5c-3.28 0-5.94 2.27-5.94 5.06s2.66 5.06 5.94 5.06c.71 0 1.39-.11 2.02-.3l2.06 1.09-.55-1.78c1.36-.93 2.23-2.36 2.23-4.07 0-2.79-2.66-5.06-5.94-5.06h-.18zm-2.16 2.62a.8.8 0 1 1 0 1.6.8.8 0 0 1 0-1.6zm4.34 0a.8.8 0 1 1 0 1.6.8.8 0 0 1 0-1.6z"/>
  </svg>
  微信咨询
</button>
<div id="qj-wx-modal" role="dialog" aria-modal="true" aria-label="微信二维码">
  <div id="qj-wx-card">
    <button id="qj-wx-close" type="button" aria-label="关闭">&times;</button>
    <h3>微信扫码咨询</h3>
    <img src="/social/wechat-qr.jpg" alt="柒佳石材微信二维码" width="240" height="240">
    <p>扫码添加微信，获取报价与样品</p>
    <p>__COMPANY__</p>
  </div>
</div>
<script>
(function(){
  var btn=document.getElementById('qj-wx'),m=document.getElementById('qj-wx-modal'),
      x=document.getElementById('qj-wx-close');
  function open(){m.classList.add('on');}
  function close(){m.classList.remove('on');}
  btn.addEventListener('click',open);
  x.addEventListener('click',close);
  m.addEventListener('click',function(e){if(e.target===m)close();});
  document.addEventListener('keydown',function(e){if(e.key==='Escape')close();});
})();
</script>""".replace("__COMPANY__", COMPANY)

# WA snippet block: from its comment start to the </script> that follows the anchor
WA_BLOCK_RE = re.compile(
    r"<!-- =+\s*\n\s*Qijia Stone · WhatsApp.*?</script>", re.S)
ICP_SMALL_RE = re.compile(r"<small>© 2026 Qijia Stone \(Nan&#x27;an\) Co\., Ltd\.</small>")

# The export writes the attribute as `hrefLang` (capital L, Next.js style) and can
# order it before or after `href`, so match the whole <link> tag case-insensitively.
LINK_TAG_RE = re.compile(r"<link\b[^>]*>", re.I)
DOMAIN_RE = re.compile(r"(https://(?:www\.)?)qijiastone\.com", re.I)

def rewrite_alternates(html):
    """Point every alternate/hreflang <link> at the .cn domain."""
    hits = []

    def fix(m):
        tag = m.group(0)
        if "alternate" not in tag.lower() and "hreflang" not in tag.lower():
            return tag
        new = DOMAIN_RE.sub(r"\1qijiastone.cn", tag)
        if new != tag:
            hits.append(new)
        return new

    return LINK_TAG_RE.sub(fix, html), len(hits)

def transform(html, path):
    orig = html
    # 1. swap WhatsApp snippet for WeChat snippet
    html, n = WA_BLOCK_RE.subn(WECHAT_SNIPPET, html, count=1)
    if n == 0 and "qj-wa" in html:
        print(f"  WARN {path}: WA block not matched by regex")
        return None
    # 2. footer ICP line (replace copyright small with company + ICP)
    icp_small = (f'<small>© 2026 {COMPANY} · '
                 f'<a href="{ICP_URL}" target="_blank" rel="noopener noreferrer" '
                 f'style="color:inherit;text-decoration:none;border-bottom:1px solid #999">'
                 f'{ICP}</a></small>')
    html, n = ICP_SMALL_RE.subn(icp_small, html, count=1)
    if n == 0:
        print(f"  WARN {path}: copyright small not found, ICP not added")
    # 3. canonical / og:url -> .cn (keep any path)
    html = re.sub(r'(<link rel="canonical" href="https://(?:www\.)?)qijiastone\.com([^"]*")',
                  r"\1qijiastone.cn\2", html)
    html = re.sub(r'(<meta property="og:url" content="https://(?:www\.)?)qijiastone\.com([^"]*")',
                  r"\1qijiastone.cn\2", html)
    # 4. alternate/hreflang links -> .cn
    html, n = rewrite_alternates(html)
    if n == 0:
        print(f"  WARN {path}: no alternate/hreflang link found")
    return html

def main():
    if os.path.exists(DST):
        # remove previous build: only unlinks entries, real files stay in site/
        shutil.rmtree(DST)
    os.makedirs(DST)
    # hardlink mirror of everything
    for root, dirs, files in os.walk(SRC):
        rel = os.path.relpath(root, SRC)
        target_root = os.path.join(DST, rel) if rel != "." else DST
        for d in dirs:
            os.makedirs(os.path.join(target_root, d), exist_ok=True)
        for f in files:
            src_f = os.path.join(root, f)
            dst_f = os.path.join(target_root, f)
            if not os.path.exists(dst_f):
                try:
                    os.link(src_f, dst_f)
                except OSError:
                    shutil.copy2(src_f, dst_f)
    # transform all html files (skip wa-test.html)
    changed = 0
    for path in glob.glob(os.path.join(DST, "**", "*.html"), recursive=True):
        rel = os.path.relpath(path, DST)
        if rel.replace(os.sep, "/").endswith("wa-test.html"):
            continue
        with open(path, encoding="utf-8") as fh:
            html = fh.read()
        out = transform(html, rel)
        if out is None:
            continue
        # write via temp + replace so the hardlinked original inode (site/) is untouched
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write(out)
        os.replace(tmp, path)
        changed += 1
    print(f"transformed {changed} html files into {DST}")

if __name__ == "__main__":
    main()
