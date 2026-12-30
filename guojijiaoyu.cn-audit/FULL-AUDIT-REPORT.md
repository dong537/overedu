# guojijiaoyu.cn SEO 全站审计

审计日期为 2026-12-31。检查对象包括本地仓库 `site-demo`、现存静态构建目录 `out/`，以及正式域名和腾讯云回源地址。

## 执行摘要

**综合审计分数为 54/100。** 这是按 claude-seo 的分类权重、结合本次实际可验证证据得出的人工启发式评分，衡量当前源代码与线上可发现性。它不是 Google 排名分数，也不是搜索表现预测。正式域名目前无法打开，使可索引性成为当前最大阻断项。

生产域名 `https://guojijiaoyu.cn/` 的 HTTPS 请求被重置。HTTP 请求返回 302 并跳转到腾讯云 DNSPod 备案提示页。腾讯云回源地址 `https://124.223.86.157/overedu/` 返回 200，主要内容可以在不执行 JavaScript 时读取，且通过本次页面、sitemap 和 AI agent 页面检查。该回源页面的 canonical 指向不可访问的正式域名，因此回源可达不能替代正式域名上线可用。

| 分类 | 分数 | 权重 | 主要依据 |
| --- | ---: | ---: | --- |
| Technical SEO | 25 | 22% | 正式域名被阻断，canonical 目标不可达，部署版本标记与本地代码不一致 |
| Content Quality | 55 | 23% | 有来源化数据目录，记录详情页内容深度不均，维护主体与纠错信息缺失 |
| On-Page SEO | 62 | 20% | 页面元数据与规范 URL 生成齐全，线上 canonical 实际目标不可用 |
| Schema / Structured Data | 75 | 10% | 首页与回源页 JSON-LD 可解析，Dataset 范围、更新时间及文章面包屑有待修正 |
| Performance | 50 | 10% | 静态首屏与延迟脚本设计合理，线上静态资源没有有效缓存响应，PSI 不可测 |
| AI Search Readiness | 72 | 10% | 回源提供 robots、llms.txt、Markdown、90 项 sitemap 和无 JS 内容 |
| Images | 75 | 5% | 静态图片资源较轻，图像以内联 img 标签以外的方式呈现，无法据此验证 alt 覆盖 |

按权重加总为 54 分。正式域名不可达和当前部署 SHA 不匹配是最主要扣分依据。分类分数和全部证据见 `audit-data.json` 与 `findings/`。

## 关键发现

### 阻断级

1. **正式域名不可访问。** `fetch_page.py` 对 HTTPS 记录到远程连接重置。HTTP 入口跳转到 `https://dnspod.qcloud.com/static/webblock.html?d=guojijiaoyu.cn`，返回的是腾讯云备案提示内容。当前无法从正式域名抓取主页、robots.txt 或 sitemap。
2. **线上 canonical 指向阻断中的正式域名。** 回源首页 `https://124.223.86.157/overedu/` 返回 200，但 canonical 为 `https://guojijiaoyu.cn`。搜索爬虫无法从这个回源 URL 可靠抵达它声明的规范页面。
3. **代码、构建产物和服务器不是同一发布版本。** 当前本地 HEAD 是 `6797622d40bae7e7488b2d6e25cf7a7c9dfbb0ef`，本地既有 `out/release.json` 标记 `92d755000a6c83c45fe2b3188aca9df9b9cb1023`，腾讯云 `/overedu/release.json` 标记 `d074320de640030b7ec5480035ed68dad7f11eae`。不能把本地 `out/` 的 SEO 状态当成当前 HEAD 或线上发布状态。

### 已验证的优势

- 回源项目首页返回 200，约 814 个无 JavaScript 可读词，WebSite 与 Dataset 两个 JSON-LD 块可读取。
- 回源路径 `/overedu/robots.txt` 和 `/overedu/llms.txt` 可访问，`/overedu/index.md` 存在，未知页面返回 404。
- `/overedu/sitemap.xml` 返回 200，含 90 个 URL，包括主页、来源页和 88 条记录详情页。
- claude-seo `agentic_check.py` 对回源页面的检查显示正文无 JavaScript 可读取，robots、llms.txt、Markdown 和 HTTP 404 检查通过。WebMCP 类检查不是本目录站点的必需功能。
- `agent_ux_check.py` 在回源页面得到 97 分。其唯一报告的问题是一个无障碍树交互节点没有 accessible name。`analyze_visual.py` 观察到移动端没有横向滚动，触控目标通过，但首屏 CTA 不可见且 15px 基础字号被该工具标为不可读。
- 本地现有静态导出有 179 个 HTML 文件，标题、description、H1、canonical 与 `lang=zh-CN` 均存在，JSON-LD 解析错误为 0。该快照的 sitemap 有 90 项。由于 `out/release.json` 早于当前 HEAD，这些是现有导出快照的量化结果。

## 内容、信任和 AI 搜索

首页将 88 条目录样本标明为演示数据，并解释底层目录规模。全站还提供机构、项目、排名、来源、字段证据和机器可读文件。这些能支持信源目录定位。

88 个记录页在现存静态导出中的可见文本字符数最少 397、中位数 658、最多 9,808。25 页少于 500 个可见字符，64 页少于 1,000 个可见字符。字符数不等同字数或搜索排名阈值，这些数字只用于定位详情页内容可能偏薄的记录。字段级核验证据目前只覆盖 5 条记录，需明确说明证据覆盖率，不应让用户将 88 条都理解为完成字段级复核。

项目说明了一些来源范围与数据限制，但本次未在用户可见页面中找到可信维护主体、联系或纠错入口、隐私政策与服务条款。不要虚构维护资质、审核经历或更新时间。实际来源授权情况也应延续逐来源核验。

`llms.txt` 与 Markdown 文件对 agent 获取信息有帮助，但它们不能替代正式域名可访问性、规范 URL、真实正文、内部链接或搜索控制台数据。没有接入 Google Search Console、CrUX、GA4、Bing Webmaster 或 AI 引用数据，本报告不声称真实排名、收录、流量、Core Web Vitals field data 或 AI 引用率。

## 结构化数据与页面质量

- 首页 Dataset 设置 `numberOfItems=88`，描述和关键词覆盖多个数据类别，并同时列出服务机构文件。应将 88 明确绑定到演示样本范围，或拆分准确的数据集实体。
- 目录与记录详情的 JSON-LD `dateModified` 使用全目录 `preparedOn`。它不能证明单条记录在该日由来源更新或被复核。缺少单条真实时间时应省略这一日期。
- 文章 `BreadcrumbList` 的机构项和文章项目前都指向文章 canonical。第二层需要指向真实机构页面，或根据真实页面层级调整结构。
- Article publisher.logo 使用 `/zhidu/world.webp`。确认该文件确实是品牌标志后再保留 logo 语义。
- 本地生成内容中没有 HTML `<img>` 标签，所以仅凭 img 标签无法审计 alt。112 个静态图片资产约 3.4 MB，总体体积不大，最大单张约 192 KB。hero 和 CSS 图片需通过真实页面视觉与资源加载检查。

## 性能与可访问性

现有首页 HTML 约 35 KB，线上回源来源页约 188 KB。现有导出 JS 使用 defer，首屏图片有 preload 和高优先级配置。10,973 条商业机构索引的 gzip 文件约 353 KB，解压后约 2.56 MB，交互时加载并在全量记录上筛选，结果视图每次渲染 10 条。

腾讯云 `/overedu/` 回源检查显示静态 CSS、JS、图片与商业索引响应带 `Cache-Control: no-cache`，CSS/JS 未返回 gzip，而 HTML 有 gzip。构建脚本为部分静态 JS/CSS 添加版本参数，但线上没有利用缓存头。`next.config.ts` 的缓存路径包含 `/zhidu/*` 和 `/data/*`，实际公开发布路径为 `/overedu/`，这项配置与线上路径不匹配。PageSpeed Insights 请求因到 `www.googleapis.com` 连接超时而不可用，故本报告不提供虚构的 Lighthouse 或 CWV 分数。

## 方法与覆盖范围

运行 claude-seo runtime 2.5.0 doctor 后状态为 ready。实际运行了正式域名与腾讯云回源的 `fetch_page.py`、本地静态导出的 `render_page.py`、`sitemap_discovery.py`、`agentic_check.py`，并对回源运行 `agent_ux_check.py`、`analyze_visual.py`。另检查了 sitemap XML、robots、release marker、源代码生成逻辑、内容范围和本地 HTML 统计。

线上 HTTPS 域名因连接重置不可完整扫描。PageSpeed Insights 因 API 连接超时没有结果。当前没有 GSC、CrUX、分析系统和 Moz/Bing 等 backlink API 凭据。Common Crawl 最新检查未发现该域名记录，只能解释为该数据集没有返回域名指标，不能推断真实外链数量为零。未重建 `out/`，未运行构建、lint 或测试套件，也未修改应用代码。工作区已有的 6 个未跟踪采集脚本保留原样。
