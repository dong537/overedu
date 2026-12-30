# Sitemap 与索引范围

- 回源 `/overedu/sitemap.xml` 返回 200，有 90 个 URL：主页、来源页、88 条记录详情页。
- 本地静态导出 sitemap 也是 90 项，没有重复 URL，所列 URL 均可映射到导出文件。
- 文章索引文件存在，但机构组和文章数均为 0，所以当前部署没有文章详情页进入 sitemap。
- 静态导出另外有 88 个 `out/zhidu/records/` 记录副本。它们 canonical 回指根路径 `/records/{id}.html`，未进入 sitemap，属非规范冗余路径。
- 线上正式域名 sitemap 无法验证，因为正式域名 HTTPS 连接失败，HTTP 又落入备案提示页。回源 sitemap 的 URL 本身已使用正式域名，因此在 canonical 目标恢复以前不能确认 URL 可抓取。
