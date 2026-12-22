# Qijia Stone 官网源码仓库

柒佳石材官方网站的完整静态站点备份与构建脚本。

## 站点

| 域名 | 地区 | 托管 | 语言 | 说明 |
|---|---|---|---|---|
| qijiastone.com | 海外 | Netlify | 英文 | WhatsApp 咨询按钮 |
| qijiastone.cn | 中国 | 阿里云 ECS | 中文（默认） | 微信咨询按钮 + ICP 备案号 |

## 目录结构

```
site/            # 主站源码（英文站，Netlify 部署源；纯静态 HTML/CSS/JS + 图片）
cn-build/        # 国内站构建产物（由 cn_transform.py 从 site/ 生成，勿手改）
cn_transform.py  # 国内站构建脚本：换微信按钮、加 ICP 备案号、canonical 改 .cn
seo_build.py     # SEO 增强构建脚本：FAQ 区块、结构化数据、llms.txt、robots.txt
sitemap_build.py # sitemap.xml lastmod 生成器：按页面文案/图片的真实变更日期刷新
deploy.py        # Netlify 全量部署脚本
deploy_prod.py   # Netlify 增量部署脚本（先刷新 sitemap lastmod，再 digest 比对 + 429 重试）
mirror.py        # 原始站点抓取脚本（从线上镜像生成 site/）
verify.py        # 站点校验脚本
```

## 站点特点

- 纯静态站点：Next.js 页面已剥离 hydration 脚本，避免动态脚本删除注入的咨询按钮
- 图片轮播：原生 JS 组件 `site/photo-journal.js`，24 张厂区照片自动生成 webp 缩略图（`site/about-gallery/thumbs/`）
- SEO：FAQPage / LocalBusiness / Product 结构化数据、hreflang 多语言、sitemap.xml、llms.txt、放行 AI 爬虫的 robots.txt、IndexNow 推送
- 国内合规：ICP 备案号 闽ICP备2026044801号-1（页脚悬挂），微信二维码咨询替代 WhatsApp
- 统计：`site/` 36 个内容页 `<head>` 内加载 GA4（`G-VZKY2QVG3R`）与 `site/analytics.js`，事件 `whatsapp_click`、`generate_lead`（询价表单通过校验并提交）、`email_click`、`phone_click`；不涉及可见样式，`cn-build/` 目前未加（重跑 `cn_transform.py` 会从 site/ 继承）

## 部署

**海外站（Netlify）**：
```bash
python deploy_prod.py   # 需要 Netlify auth token
```

`deploy_prod.py` 部署前会先跑 `sitemap_build.write()`，把 `site/sitemap.xml` 的 `lastmod` 按页面
文案/图片的真实变更日期刷新，所以 sitemap 不会因为只改了样式而停留旧日期，也不会漏掉内容更新。
刷新后如果 sitemap 有变化，脚本会提示提交——请把 `site/sitemap.xml` 一并提交，保持仓库与线上一致。

lastmod 的口径：只认页面正文文案与内容图片的变化；`<script>`、`<style>`、`/visual.css` 链接、
`loading` 等属性、`<header>`/`<footer>` 通用区块（导航、页脚通知、备案号）都不计入。
单独查看每条 URL 的旧值→新值：`python sitemap_build.py`。

**国内站（阿里云 ECS）**：
```bash
python cn_transform.py  # 重新生成 cn-build/
# 然后将 cn-build/ 下的 HTML 同步到服务器 /var/www/qijiastone/
```

nginx 配置见服务器 `/etc/nginx/conf.d/qijia.conf`（含中文默认跳转 map）。
服务器 IP、SSH 凭据等基础设施信息不在此仓库中，请通过安全渠道单独保管。

## 注意

- 图片素材总量约 600MB，克隆时请使用 `git clone` 完整拉取。
- ICP 备案号为法定公开信息（网站页脚依法悬挂），脚本中的备案号仅用于生成页脚，不含任何私密凭据。
