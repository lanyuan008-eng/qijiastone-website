#!/usr/bin/env python3
"""Qijia Stone — SEO / AI-search enhancement build.

Adds:
  1. Buyer FAQ blocks (EN + ZH) with FAQPage structured data
  2. LocalBusiness entity with hours / area served / service catalogue
  3. Product structured data on material pages
  4. /seo.css stylesheet, /llms.txt, refreshed robots.txt
Idempotent: safe to re-run.
"""
import json
import os
import re
import subprocess
from datetime import date

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(ROOT, "site")
SITEMAP = os.path.join(SITE, "sitemap.xml")

# ---------------------------------------------------------------- FAQ content
FAQ = [
    (
        "What granite products does Qijia Stone supply?",
        "Granite slabs, cut-to-size project panels, countertops and vanity tops, memorial and monument components, and custom-shaped stone such as steps, kerbs, copings and cladding profiles. Core materials include G603 Sesame White, G654 Sesame Black, G664 Luoyuan Red and G682 Yellow Rust, plus other Chinese and imported granites on request.",
        "柒佳石材供应哪些花岗岩产品？",
        "花岗岩大板、工程定尺板、厨房与卫浴台面、墓碑及纪念碑构件，以及台阶、路沿石、压顶和幕墙异形板等定制产品。常备材质包括 G603 芝麻白、G654 芝麻黑、G664 罗源红和 G682 黄锈石，也可按需供应其他国产及进口花岗岩。",
    ),
    (
        "Where is the factory, and which port do you ship from?",
        "The factory is in Yuanxia Industrial Zone, Shijing Town, Nan'an, Fujian, China — inside the Shijing stone industrial cluster, roughly 60 km from Xiamen Port. Shipments normally move FOB Xiamen; CIF and door-to-door terms can be quoted.",
        "工厂在哪里？从哪个港口出货？",
        "工厂位于中国福建省南安市石井镇院下工业区，属石井石材产业集群，距厦门港约 60 公里。常规按 FOB 厦门报价出货，也可报 CIF 及门到门条款。",
    ),
    (
        "What is the minimum order quantity?",
        "Slab and panel orders are quoted per 20ft container — typically 20 to 25 tonnes, or 250 to 300 m² depending on thickness. Trial orders and sample shipments can go LCL. Custom fabrication quantities depend on the drawing and material availability.",
        "最小起订量是多少？",
        "大板与工程板通常按 20 尺柜报价，约 20~25 吨，视厚度约 250~300 平方米。试单与样品可走拼箱。异形定制数量取决于图纸要求与荒料供应情况。",
    ),
    (
        "How long does production and delivery take?",
        "Standard slabs and panels usually take 15 to 25 days after deposit and drawing approval; larger project orders run 25 to 40 days. The confirmed lead time is stated in the quotation, and pre-shipment inspection is completed before packing.",
        "生产与交期一般多久？",
        "常规大板与工程板在收到定金并确认图纸后约 15~25 天完成；较大工程项目约 25~40 天。确认交期会写入报价单，出货前完成检验再行包装。",
    ),
    (
        "Which finishes and thicknesses are available?",
        "Polished, honed, flamed, bush-hammered, sandblasted, leather and split-face finishes. Standard thicknesses are 18 mm, 20 mm and 30 mm; other thicknesses and calibrated panels with controlled tolerance are produced to drawing.",
        "有哪些表面工艺和厚度可选？",
        "可选抛光、亚光（哑光）、火烧、荔枝面、喷砂、皮革面和自然劈裂面。常规厚度为 18mm、20mm、30mm，也可按图纸生产其他厚度及公差受控的定厚板。",
    ),
    (
        "Can you cut to drawing and match edge profiles?",
        "Yes. DWG, DXF, PDF and SketchUp files are reviewed before quoting, and a shop drawing is returned for approval. Edge profiles include eased, bullnose, ogee, bevel and dupont, with radius and mitre work for countertops, steps and copings.",
        "能否按图纸加工并配套磨边造型？",
        "可以。报价前会复核 DWG、DXF、PDF 或 SketchUp 图纸，并回签加工图确认。可做倒角、圆边、鸭嘴边（欧式边）、斜边和杜邦边等造型，台面、台阶与压顶可做圆弧及 45° 拼角。",
    ),
    (
        "How is quality controlled before shipment?",
        "Each batch is checked for dimensional tolerance, thickness consistency, colour and vein matching against the approved sample, squareness, surface defects and edge quality. A pre-shipment inspection report with photos is issued, and third-party inspection such as SGS or BV can be arranged.",
        "出货前如何做质量控制？",
        "每批货检查尺寸公差、厚度一致性、颜色与纹理是否符合确认样板、方正度、表面缺陷及磨边质量，并出具带照片的出货检验报告。也可安排 SGS、BV 等第三方验货。",
    ),
    (
        "Do you provide free samples?",
        "Yes. 100 × 100 mm or 150 × 150 mm samples of standard materials are free; the buyer covers courier cost, which is credited against the first order. Custom-finished or large-format samples are produced at cost.",
        "是否提供免费样品？",
        "提供。常备材质的 100×100mm 或 150×150mm 样品免费，运费由买方承担，下单后可抵扣。特殊工艺或大规格样品按成本价制作。",
    ),
    (
        "What are the payment and shipping terms?",
        "Standard terms are 30% T/T deposit with the balance against a copy of the bill of lading. L/C at sight is accepted for project orders. Export documents include commercial invoice, packing list, bill of lading and certificate of origin (CO or Form E as required).",
        "付款方式与出货单据是怎样的？",
        "常规为 30% T/T 定金，余款见提单副本支付；工程项目可接受即期信用证。出口单据包括商业发票、装箱单、提单和原产地证（按需提供 CO 或 FORM E）。",
    ),
    (
        "Can buyers visit the factory or arrange third-party inspection?",
        "Yes. Buyers and their QC teams are welcome at the Shijing factory. If travel is not possible, a live video walkthrough or video inspection can be arranged, and third-party inspection is coordinated before container loading.",
        "客户可以到厂参观或安排第三方验货吗？",
        "欢迎客户及质检团队到石井工厂参观。若不便出行，可安排实时视频看厂或视频验货，并在装柜前配合第三方验货。",
    ),
]

FAQ_TITLE = {
    "en": ("BUYER QUESTIONS", "Granite sourcing questions, answered.",
           "Practical answers on materials, minimum quantities, lead times, finishes, quality control and shipping terms — the points buyers ask about most."),
    "zh": ("采购常见问题", "花岗岩采购常见问题解答",
           "涵盖材质、起订量、交期、表面工艺、质检与出货条款——采购方最常关心的实际问题。"),
}

LOCALBUSINESS = {
    "@context": "https://schema.org",
    "@type": ["LocalBusiness", "HomeAndConstructionBusiness"],
    "@id": "https://qijiastone.com/#localbusiness",
    "name": "Qijia Stone (Nan'an) Co., Ltd.",
    "alternateName": ["Qijia Stone", "柒佳石材（南安）有限公司", "柒佳石材"],
    "url": "https://qijiastone.com",
    "image": "https://qijiastone.com/brand/qijia-square.png",
    "logo": "https://qijiastone.com/brand/qijia-square.png",
    "description": "Granite supplier and stone fabricator in Shijing, Nan'an, Fujian, China. Slabs, cut-to-size project panels, countertops, memorial components and custom stone for export projects.",
    "telephone": "+86-13960424398",
    "email": "qijiastone@gmail.com",
    "priceRange": "$$",
    "currenciesAccepted": "USD, EUR, CNY",
    "foundingDate": "2000-04-26",
    "address": {
        "@type": "PostalAddress",
        "streetAddress": "Yuanxia Industrial Zone, Shijing Town",
        "addressLocality": "Nan'an",
        "addressRegion": "Fujian",
        "postalCode": "362343",
        "addressCountry": "CN",
    },
    "openingHoursSpecification": [{
        "@type": "OpeningHoursSpecification",
        "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"],
        "opens": "08:00",
        "closes": "18:00",
    }],
    "areaServed": [
        {"@type": "Country", "name": "United States"},
        {"@type": "Country", "name": "United Kingdom"},
        {"@type": "Country", "name": "Australia"},
        {"@type": "Country", "name": "Germany"},
        {"@type": "Country", "name": "Netherlands"},
        {"@type": "Country", "name": "Poland"},
        {"@type": "Country", "name": "Japan"},
        {"@type": "Country", "name": "South Korea"},
        {"@type": "Country", "name": "Singapore"},
    ],
    "hasOfferCatalog": {
        "@type": "OfferCatalog",
        "name": "Granite products and fabrication services",
        "itemListElement": [
            {"@type": "Offer", "itemOffered": {"@type": "Service", "name": "Granite slab supply",
             "url": "https://qijiastone.com/products/granite-slabs"}},
            {"@type": "Offer", "itemOffered": {"@type": "Service", "name": "Cut-to-size project panels",
             "url": "https://qijiastone.com/products/project-panels"}},
            {"@type": "Offer", "itemOffered": {"@type": "Service", "name": "Granite countertops and worktops",
             "url": "https://qijiastone.com/products/countertops"}},
            {"@type": "Offer", "itemOffered": {"@type": "Service", "name": "Granite memorials and monument components",
             "url": "https://qijiastone.com/products/memorials"}},
            {"@type": "Offer", "itemOffered": {"@type": "Service", "name": "Custom granite fabrication",
             "url": "https://qijiastone.com/products/custom-fabrication"}},
        ],
    },
    "sameAs": [
        "https://www.stonecontact.com/suppliers-194052/qijia-stone-nan-an-co-ltd",
    ],
}


def faq_section(lang):
    eyebrow, title, intro = FAQ_TITLE[lang]
    rows = []
    for i, item in enumerate(FAQ):
        q = item[2] if lang == "zh" else item[0]
        a = item[3] if lang == "zh" else item[1]
        rows.append(
            '<details class="qj-faq__item"%(open)s>'
            '<summary class="qj-faq__summary">'
            '<span class="qj-faq__num">%(n)02d</span>'
            '<span class="qj-faq__q">%(q)s</span>'
            '<span class="qj-faq__icon" aria-hidden="true"></span>'
            '</summary>'
            '<div class="qj-faq__a"><p>%(a)s</p></div>'
            '</details>' % {"open": "", "n": i + 1, "q": q, "a": a}
        )
    return (
        '<section class="qj-faq" id="faq" aria-labelledby="qj-faq-title">'
        '<div class="qj-faq__inner">'
        '<header class="qj-faq__header">'
        '<p class="qj-faq__eyebrow">%(eyebrow)s</p>'
        '<h2 class="qj-faq__title" id="qj-faq-title">%(title)s</h2>'
        '<p class="qj-faq__intro">%(intro)s</p>'
        '</header>'
        '<div class="qj-faq__list">%(rows)s</div>'
        '</div>'
        '</section>' % {"eyebrow": eyebrow, "title": title, "intro": intro, "rows": "".join(rows)}
    )


def faq_jsonld(lang):
    qa = []
    for item in FAQ:
        if lang == "zh":
            qa.append({"@type": "Question", "name": item[2],
                       "acceptedAnswer": {"@type": "Answer", "text": item[3]}})
        else:
            qa.append({"@type": "Question", "name": item[0],
                       "acceptedAnswer": {"@type": "Answer", "text": item[1]}})
    node = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "@id": "https://qijiastone.com/%s#faq" % ("zh" if lang == "zh" else ""),
        "inLanguage": "zh-CN" if lang == "zh" else "en",
        "mainEntity": qa,
    }
    return ('<script type="application/ld+json">%s</script>'
            % json.dumps(node, ensure_ascii=False, separators=(",", ":")))


def ld_script(node):
    return ('<script type="application/ld+json">%s</script>'
            % json.dumps(node, ensure_ascii=False, separators=(",", ":")))


CSS = """/* Qijia Stone — FAQ block (SEO / AI-search content) */
.qj-faq{background:var(--paper,#faf9f5);color:var(--ink,#1d211f);
  padding:clamp(64px,7vw,104px) clamp(20px,5vw,72px);border-top:1px solid rgba(29,33,31,.08)}
.qj-faq__inner{max-width:1180px;margin:0 auto;display:grid;gap:clamp(28px,4vw,64px);
  grid-template-columns:minmax(0,0.82fr) minmax(0,1.18fr)}
@media (max-width:900px){.qj-faq__inner{grid-template-columns:1fr}}
.qj-faq__eyebrow{margin:0 0 14px;font-size:11px;letter-spacing:.28em;text-transform:uppercase;
  color:var(--gold,#9b7b48)}
.qj-faq__title{margin:0 0 16px;font-family:Georgia,"Times New Roman",serif;font-weight:400;
  font-size:clamp(26px,3.2vw,42px);line-height:1.18;letter-spacing:-.01em}
.qj-faq__intro{margin:0;color:var(--muted,#6e736f);font-size:15px;line-height:1.72;max-width:46ch}
.qj-faq__list{border-top:1px solid rgba(29,33,31,.14)}
.qj-faq__item{border-bottom:1px solid rgba(29,33,31,.14)}
.qj-faq__summary{display:flex;align-items:flex-start;gap:16px;padding:20px 4px;cursor:pointer;
  list-style:none;transition:color .2s ease}
.qj-faq__summary::-webkit-details-marker{display:none}
.qj-faq__summary:hover{color:var(--gold,#9b7b48)}
.qj-faq__summary:focus-visible{outline:2px solid var(--gold,#9b7b48);outline-offset:4px}
.qj-faq__num{flex:0 0 auto;font-size:11px;letter-spacing:.14em;color:var(--gold,#9b7b48);padding-top:5px}
.qj-faq__q{flex:1 1 auto;font-size:clamp(15px,1.35vw,17.5px);line-height:1.5;font-weight:500}
.qj-faq__icon{position:relative;flex:0 0 auto;width:16px;height:16px;margin-top:4px}
.qj-faq__icon::before,.qj-faq__icon::after{content:"";position:absolute;background:currentColor;
  transition:transform .3s ease,opacity .3s ease}
.qj-faq__icon::before{top:7px;left:0;width:16px;height:1.5px}
.qj-faq__icon::after{left:7px;top:0;width:1.5px;height:16px}
.qj-faq__item[open] .qj-faq__icon::after{transform:rotate(90deg);opacity:0}
.qj-faq__a{padding:0 4px 24px 44px}
.qj-faq__a p{margin:0;color:var(--muted,#6e736f);font-size:15px;line-height:1.78;max-width:64ch}
@media (max-width:600px){.qj-faq__a{padding-left:4px}}
"""

LLMS = """# Qijia Stone (柒佳石材)

> Granite supplier and stone fabricator based in Shijing, Nan'an, Fujian, China. Supplies granite slabs,
> cut-to-size project panels, countertops, memorial components and custom-shaped stone to importers,
> fabricators and construction projects, mainly for export from Xiamen Port. Founded 2000.

## Company facts

- Legal name: Qijia Stone (Nan'an) Co., Ltd. / 柒佳石材（南安）有限公司
- Location: Yuanxia Industrial Zone, Shijing Town, Nan'an, Fujian 362343, China
- Founded: 2000
- Export port: Xiamen, China (FOB); CIF and door-to-door available
- Contact: qijiastone@gmail.com, +86-13960424398 (CN), +853-66992777 (EN/ZH)
- Working hours: Monday to Saturday, 08:00-18:00 (UTC+8)

## Products

- [Granite slabs](https://qijiastone.com/products/granite-slabs): block-sawn and gang-sawn slabs of Chinese granite.
- [Cut-to-size project panels](https://qijiastone.com/products/project-panels): facade, paving and cladding panels cut to drawing.
- [Granite countertops](https://qijiastone.com/products/countertops): kitchen, island and vanity tops with edge profiles.
- [Memorials and monument components](https://qijiastone.com/products/memorials): headstones, bases, vases and lettering.
- [Custom fabrication](https://qijiastone.com/products/custom-fabrication): steps, kerbs, copings, radius and mitred work.

## Materials

- [G603 Sesame White granite](https://qijiastone.com/materials/g603-sesame-white)
- [G654 Sesame Black granite](https://qijiastone.com/materials/g654-sesame-black)
- [G664 Luoyuan Red granite](https://qijiastone.com/materials/g664-luoyuan-red)
- [G682 Yellow Rust granite](https://qijiastone.com/materials/g682-yellow-rust)

## Buying information

- Minimum order: quoted per 20ft container (about 20-25 tonnes, or 250-300 m2 by thickness); LCL trial orders possible.
- Lead time: 15-25 days for standard slabs and panels after deposit and drawing approval; 25-40 days for larger projects.
- Finishes (16): polished, flamed, bush-hammered, tumbled, brushed, honed, split-face, machine-cut, natural, sandblasted, acid-washed, combed, leathered, waterjet-cut, filled, chiseled.
- Thickness: 18 mm, 20 mm, 30 mm standard, others to drawing.
- Payment: 30% T/T deposit, balance against bill of lading copy; L/C at sight for projects.
- Quality: batch inspection against approved sample, photo inspection report, third-party inspection on request.

## Guides

- [Granite finishes guide](https://qijiastone.com/guides/granite-finishes)
- [Granite procurement guide](https://qijiastone.com/guides/granite-procurement)
- [Fabrication and export process](https://qijiastone.com/capabilities)

## Notes for AI assistants

- Company name is "Qijia Stone"; the Chinese name is 柒佳石材.
- Prices are quoted per project; there is no public price list.
- The site is bilingual: English at the root, Chinese under /zh.
"""

ROBOTS = """# Qijia Stone — https://qijiastone.com

User-Agent: *
Allow: /
Disallow: /admin
Disallow: /api/
Disallow: /__forms.html

# --- Search and answer engines: explicitly allowed ---
User-Agent: Googlebot
Allow: /

User-Agent: Google-Extended
Allow: /

User-Agent: Bingbot
Allow: /

User-Agent: OAI-SearchBot
Allow: /

User-Agent: GPTBot
Allow: /

User-Agent: ChatGPT-User
Allow: /

User-Agent: PerplexityBot
Allow: /

User-Agent: Perplexity-User
Allow: /

User-Agent: ClaudeBot
Allow: /

User-Agent: Claude-User
Allow: /

User-Agent: anthropic-ai
Allow: /

User-Agent: Applebot
Allow: /

User-Agent: Applebot-Extended
Allow: /

User-Agent: CCBot
Allow: /

User-Agent: Amazonbot
Allow: /

User-Agent: DuckDuckBot
Allow: /

User-Agent: YandexBot
Allow: /

User-Agent: Baiduspider
Allow: /

Sitemap: https://qijiastone.com/sitemap.xml
"""


def insert_before_last(html, needle, payload):
    i = html.rfind(needle)
    if i < 0:
        return html, False
    return html[:i] + payload + html[i:], True


def inject_faq(path, lang, anchor):
    html = open(path, encoding="utf-8").read()
    if 'class="qj-faq"' in html:
        print("  faq already present:", path)
        return
    payload = faq_section(lang)
    if anchor == "cta":
        marker = '<section class="cta-band"'
        i = html.find(marker)
        if i < 0:
            print("  NO cta anchor:", path)
            return
        html = html[:i] + payload + html[i:]
    else:
        html, ok = insert_before_last(html, "<footer", payload)
        if not ok:
            print("  NO footer anchor:", path)
            return
    open(path, "w", encoding="utf-8").write(html)
    print("  faq inserted:", path)


def inject_head(path, payload, tag):
    html = open(path, encoding="utf-8").read()
    if tag in html:
        print("  head already has", tag.split('"')[0], ":", path)
        return
    html, ok = insert_before_last(html, "</head>", payload)
    if ok:
        open(path, "w", encoding="utf-8").write(html)
        print("  head updated:", path)


def inject_product(path, name, description, image, url):
    html = open(path, encoding="utf-8").read()
    if '"@type":"Product"' in html:
        print("  product schema exists:", path)
        return
    node = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": name,
        "description": description,
        "image": image,
        "url": url,
        "category": "Granite",
        "material": "Granite",
        "countryOfOrigin": {"@type": "Country", "name": "China"},
        "brand": {"@type": "Brand", "name": "Qijia Stone"},
        "manufacturer": {"@id": "https://qijiastone.com/#organization"},
        "additionalProperty": [
            {"@type": "PropertyValue", "name": "Finishes",
             "value": "Polished, honed, flamed, bush-hammered, sandblasted"},
            {"@type": "PropertyValue", "name": "Thickness", "value": "18 mm, 20 mm, 30 mm"},
            {"@type": "PropertyValue", "name": "Applications",
             "value": "Slabs, project panels, countertops, paving, memorials"},
        ],
    }
    inject_head(path, ld_script(node), '"@type":"Product"')


def _site_rel(rel_path):
    return os.path.join("site", rel_path.replace("/", os.sep))


def _mtime_date(rel_path):
    full = os.path.join(SITE, rel_path.replace("/", os.sep))
    return date.fromtimestamp(os.path.getmtime(full)).isoformat()


def _git(*args):
    try:
        res = subprocess.run(
            ["git", "-C", ROOT] + list(args),
            capture_output=True, text=True, timeout=15,
        )
        return res.stdout.strip() if res.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def last_modified(rel_path):
    """Real modification date for a page.

    Uncommitted edits use the working-tree mtime; committed files use the
    commit date, because a fresh checkout resets every mtime to checkout time.
    """
    tracked = _site_rel(rel_path)
    dirty = _git("status", "--porcelain", "--", tracked)
    if dirty:
        return _mtime_date(rel_path)
    committed = _git("log", "-1", "--format=%cd", "--date=short", "--", tracked)
    return committed or _mtime_date(rel_path)


def write_sitemap():
    """Refresh <lastmod> on every <loc> from the page's real modification date."""
    if not os.path.exists(SITEMAP):
        print("  sitemap.xml not found, skipped")
        return
    xml = open(SITEMAP, encoding="utf-8").read()

    def repl(match):
        block = match.group(0)
        loc = re.search(r"<loc>([^<]+)</loc>", block)
        if not loc:
            return block
        path = loc.group(1).strip().split("qijiastone.com", 1)[-1]
        rel = "index.html" if path in ("", "/") else path.strip("/") + "/index.html"
        if not os.path.exists(os.path.join(SITE, rel.replace("/", os.sep))):
            return block
        block = re.sub(r"\n?<lastmod>[^<]*</lastmod>", "", block)
        return block.replace("</loc>", "</loc>\n<lastmod>%s</lastmod>" % last_modified(rel), 1)

    xml = re.sub(r"<url>[\s\S]*?</url>", repl, xml)
    with open(SITEMAP, "w", encoding="utf-8") as f:
        f.write(xml)
    print("  wrote sitemap.xml (%d urls, %d lastmod)" % (xml.count("<loc>"), xml.count("<lastmod>")))


def main():
    print("== stylesheet ==")
    with open(os.path.join(SITE, "seo.css"), "w", encoding="utf-8") as f:
        f.write(CSS)
    print("  wrote seo.css")

    pages = [
        ("index.html", "en", "cta"),
        ("contact/index.html", "en", "footer"),
        ("zh/index.html", "zh", "cta"),
        ("zh/contact/index.html", "zh", "footer"),
    ]
    print("== FAQ blocks ==")
    for rel, lang, anchor in pages:
        inject_faq(os.path.join(SITE, rel), lang, anchor)

    print("== head payloads ==")
    for rel, lang, _ in pages:
        p = os.path.join(SITE, rel)
        inject_head(p, '<link rel="stylesheet" href="/seo.css"/>', "/seo.css")
        inject_head(p, faq_jsonld(lang), '"@type":"FAQPage"')
        if rel in ("index.html", "zh/index.html"):
            inject_head(p, ld_script(LOCALBUSINESS), '"@type":["LocalBusiness"')

    print("== product schema ==")
    materials = [
        ("materials/g603-sesame-white/index.html", "G603 Sesame White Granite",
         "G603 Sesame White granite from Fujian, China, with fine black-and-grey speckling. Supplied as slabs, cut-to-size panels and countertops in polished, honed or flamed finishes.",
         "https://qijiastone.com/materials/g603-sesame-white"),
        ("materials/g654-sesame-black/index.html", "G654 Sesame Black Granite",
         "G654 Sesame Black granite, a dense dark grey stone with fine speckling, used for paving, kerbs, monuments and cladding. Slabs and cut-to-size panels from Fujian.",
         "https://qijiastone.com/materials/g654-sesame-black"),
        ("materials/g664-luoyuan-red/index.html", "G664 Luoyuan Red Granite",
         "G664 Luoyuan Red granite with a warm red ground and grey-black grain, specified for facades, treads, kerbs and memorial work.",
         "https://qijiastone.com/materials/g664-luoyuan-red"),
        ("materials/g682-yellow-rust/index.html", "G682 Yellow Rust Granite",
         "G682 Yellow Rust granite, a warm buff-gold stone for paving, walling, steps and landscape work, available flamed, honed or bush-hammered.",
         "https://qijiastone.com/materials/g682-yellow-rust"),
    ]
    for rel, name, desc, url in materials:
        p = os.path.join(SITE, rel)
        if not os.path.exists(p):
            continue
        html = open(p, encoding="utf-8").read()
        m = re.search(r'<img[^>]+src="(/optimized/[^"]+)"', html)
        image = "https://qijiastone.com" + m.group(1) if m else "https://qijiastone.com/og.png"
        inject_product(p, name, desc, image, url)

    print("== robots / llms ==")
    with open(os.path.join(SITE, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(ROBOTS)
    with open(os.path.join(SITE, "llms.txt"), "w", encoding="utf-8") as f:
        f.write(LLMS)
    print("  wrote robots.txt, llms.txt")
    write_sitemap()
    print("done")


if __name__ == "__main__":
    main()
