# AI 搜索与 Agent Readiness

腾讯云 `/overedu/` 回源页面的 claude-seo agentic 检查结果如下。

- 主要正文无需 JavaScript 即可读取，检查计 814 个无 JS 词元。
- robots.txt 可用。
- llms.txt 可用且格式检查通过。
- `/overedu/index.md` 可访问，作为 Markdown 替代页通过检查。
- 未知 URL 返回真实 404。
- WebMCP 注释检查通过，站点 agent-card、API catalog 等特定协议端点为不适用。
- robots 没有单独命名 AI user-agent 组或 Content-Signal。该项属于可选偏好声明，不是 Google 排名信号。

正式域名被 DNSPod 提示页接管或 HTTPS 重置，因此这些回源能力目前无法通过用户正式 URL 提供。正式域名恢复后必须从正式域名重新验证。
