# Performance 与资源交付

## 本地静态导出快照

- 622 个文件约 35.3 MB，其中 179 个 HTML。
- 首页 HTML 约 35 KB，来源页 HTML 约 188 KB。
- 首页共享 CSS/JS 约 342 KB 未压缩。页面脚本采用 defer，首屏 hero 图设置 preload 和高优先级。
- 商业目录索引 gzip 约 353 KB，原 JSON 约 2.56 MB。交互加载后在约 10,973 条记录范围执行筛选，每次渲染 10 条。
- `out/release.json` 标记为旧于当前 HEAD 的 SHA，以上导出数字只代表现存 `out/` 快照。

## 线上回源响应

- `https://124.223.86.157/overedu/` 的 HTML 有 gzip。
- CSS、JS 未观察到 gzip Content-Encoding。
- CSS、JS、图片与商业目录索引响应均为 `Cache-Control: no-cache`。
- `scripts/build-pages.py` 为部分 CSS/JS URL 附加内容版本参数，但缓存响应头未利用版本参数。
- `next.config.ts` 的缓存配置覆盖 `/zhidu/*` 和 `/data/*`，线上静态发布前缀是 `/overedu/`。

## 量测限制

PageSpeed Insights / Lighthouse API 请求因无法连接 `www.googleapis.com` 超时，没有返回指标。没有 CrUX 或 RUM field data。没有提供 LCP、INP、CLS 或 Lighthouse performance 分数。
