# 知渡留学 · 国际教育信源平台

运行 `npm ci` 和 `npm run dev` 后打开网站根路径进入知渡留学。生产环境使用 `npm run build` 和 `npm start`。

- 首页位于 `/zhidu/index.html`，学校查询位于 `/zhidu/index.html#view=schools`。
- 学校模块从 Next.js 只读接口 `/api/schools` 获取 overedu 数据，原始数据目录保留在 `/?type=all`。原有查询链接仍可访问。
- 前端位于 `public/zhidu/`。学员账号、消息、预约、评价、机构入驻和店铺编辑仅在本机模拟，请使用虚构信息。
- 使用 `python3 scripts/build-pages.py` 生成可部署的 `out/` 静态站点。GitHub Pages 发布该目录时，由站内相对路径 `data/catalog-preview.json` 提供学校数据。更新样本后要重新生成静态站。
- 机构、服务和顾问信息整理自教育宝公开页面，来源记录在数据条目中。图片来源见 photos.txt、school-photos.txt 和 portraits.json。部分资料为演示示例，需核实后再作商业使用。

## 国际教育数据目录 Demo

基于四张清洗主表制作的本地可交互样例，支持院校与考点、大学排名、专业项目和中外合作办学记录浏览。详情展示来源链接，可复制或下载单条 JSON，也可下载整份演示样本。

## 本地运行

```powershell
npm install
npm run dev
```

在浏览器打开 `http://localhost:3000`。

## 重新生成演示数据

工作区根目录必须包含 `all_institutions.csv`、`all_rankings.csv`、`compassedu_majors_clean.csv`、`crs_detail_clean.csv` 和 `_clean_summary.json`。在 Windows 运行：

```powershell
py scripts/build-demo-data.py
```

脚本会从各类数据中抽取有来源链接的样本，并同时更新 `src/data/catalog-preview.json`、`public/data/catalog-preview.json` 和 `public/data/manifest.json`。构建网站不要求原始 CSV 在部署环境中存在，已生成的样本 JSON 是页面读取的数据源。

## 数据口径

- 页面展示的清洗主表总行数来自 `_clean_summary.json`。
- 页面搜索、来源与地区筛选、分页、记录详情只覆盖 `catalog-preview.json` 中的演示样本。
- 空值保持为 JSON `null`。专业项目中的混合概况字段保留为 `*Raw`，避免把未拆分的方向、开学时间、学制或学费解释成独立标准字段。
- 排名中的 `rank` 与 `score` 只在可安全转成单值时提供数字，`rankRaw` 与 `scoreRaw` 始终保留来源原文，例如并列符号和排名区间。
- 联系电话和邮箱未放入演示样本。来源数据再发布许可尚未逐一核对，当前样本仅用于本地 Demo。

## 机器可读文件

- `/data/manifest.json` 提供样本总览、来源表行数和样本条数。
- `/data/catalog-preview.json` 提供记录对象、稳定 ID、原字段来源和明确的空值。
- `/data/catalog.schema.json` 描述目录 JSON 的字段类型。
- `/data/manifest.schema.json` 描述数据清单 JSON 的字段类型。
- `/llms.txt` 列出页面与实际存在的数据文件，不构成索引或 AI 引用保证。

## SEO 配置

Demo 默认输出 `noindex`，没有正式域名时不生成 canonical、带域名的 sitemap 或带绝对地址的 JSON-LD 链接。只有正式站点准备完成后，同时设置 `NEXT_PUBLIC_SITE_URL` 和 `SITE_INDEXABLE=true`，页面才输出正式 canonical、可索引声明与 sitemap。部署前还需逐来源核对数据再发布许可。

当前项目读取清洗文件目录中的 CSV 快照，不会在线抓取或自动更新外部来源。

## 验证命令

```powershell
npm run lint
npx tsc --noEmit
npm run build
```

架构、数据流和页面验收记录见 [docs/demo-plan.md](docs/demo-plan.md)。
