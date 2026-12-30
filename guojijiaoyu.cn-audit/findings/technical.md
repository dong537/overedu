# Technical SEO

## P0 现网规范域名不可用

- HTTPS `https://guojijiaoyu.cn/` 的 claude-seo fetch 返回连接重置。
- HTTP `http://guojijiaoyu.cn/` 返回 302，并最终返回腾讯云 DNSPod 备案提示页面。
- `https://124.223.86.157/overedu/` 返回项目页 200，但 canonical 指向 `https://guojijiaoyu.cn`。
- 回源 `/overedu/robots.txt` 声明 `https://guojijiaoyu.cn/sitemap.xml`。正确回源 sitemap 路径 `/overedu/sitemap.xml` 返回 90 项 XML。

## P0 发布 SHA 不一致

- 当前本地 HEAD 为 `6797622d40bae7e7488b2d6e25cf7a7c9dfbb0ef`。
- 现存 `out/release.json` 为 `92d755000a6c83c45fe2b3188aca9df9b9cb1023`。
- 线上 `/overedu/release.json` 为 `d074320de640030b7ec5480035ed68dad7f11eae`。
- 因此现存静态导出统计不是当前源码或当前线上部署的完整版本验证。

## 验证范围

正式域名 robots、正式 sitemap、状态码、canonical 跟随和搜索抓取无法完成。回源页面 robots、sitemap 与页面检查通过。未重建静态产物，未运行构建或测试。
