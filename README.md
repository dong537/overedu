# 知渡留学国际教育信源站

提供免账号的国际教育资料查询入口，按院校与考点、大学排名、专业项目、中外合作办学和国际教育服务机构浏览记录。每条记录展示所收录字段和原始出处，并可读取或下载 JSON。

## 本地运行

使用 Node.js 24。

```powershell
npm.cmd ci
npm.cmd run dev
```

根路径 `/` 进入 `/zhidu/index.html` 公开目录。政策、字段证据、来源索引和榜单方法集中在 `/sources`。生产构建使用 `npm.cmd run build` 和 `npm.cmd start`。

## 公开目录

Next.js 提供匿名只读接口：

- `GET /api/catalog` 支持 `type`、`q`、`source`、`region`、`facet`、`page` 和 `ids` 查询参数。响应包含 `scope`、`preparedOn`、`counts`、`filters`、`total`、分页信息和记录摘要。
- `GET /api/catalog/{id}` 返回同一范围内的一条完整记录、原始出处、关联的 `evidence` 和 `rankingMethod`。没有关联时分别返回 `[]` 和 `null`。
- `GET /api/sources?section=index|policies|evidence|methods|open-education` 返回对应信源数据。省略 `section` 时返回来源索引，未知值返回 400。
- `GET /api/schools` 保留用于静态演示的样本快照。

未配置公开数据库时，接口查询网站内的演示样本和随站机构地址清单，响应将范围标为 `scope: "sample"`。接口参数错误返回 400，未知记录返回 404，公开快照无法读取时返回 503。

### 本地查看完整采集快照

开发环境可将 `OVEREDU_LOCAL_FULL_CATALOG_DB` 指向本机私有 v2 SQLite 快照，以每页 10 条查询完整数据。接口将 `scope` 标为 `private-full`，响应使用 `private, no-store`，页面会注明“本地完整采集快照（私有）”。该变量在生产环境会被拒绝，生产目录仍需使用经过逐来源审核的公开投影。

```powershell
$env:OVEREDU_LOCAL_FULL_CATALOG_DB = 'E:\overedu-data-2026-12-20\backend\catalog.sqlite'
npm.cmd run dev -- -p 3102
```

院校联系方式、负责人姓名和合作办学来源字段 JSON 会保留在本地完整数据库中，用于逐条核对。它们不会被默认加入演示样本或公开投影字段白名单。

### 单独生成公开全量投影

工作区数据快照是私有采集输入，不能直接设为匿名目录数据库。应先逐来源确认公开再发布依据和逐字段授权范围，再从私有 v2 SQLite 生成独立公开投影。没有来源审核规则时不会发布记录。

规则文件示例：

```json
{
  "version": 1,
  "rules": [
    {
      "recordType": "institution",
      "source": "来源表中的精确名称",
      "host": "schools.example.org",
      "reviewBasis": "公开页面的再发布条款核查记录或书面授权依据",
      "fields": ["name", "sourceUrl", "country", "entityType"]
    }
  ]
}
```

每条规则选定精确数据类别和来源、原始出处的确切 DNS 主机、审核依据与允许发布的字段。`name` 与 `sourceUrl` 是必需字段。生成器只从相同来源、可访问的 HTTP(S) 记录链接、匹配主机和选定字段生成新数据库，也会重建索引、计数和筛选项。

```powershell
py scripts/publish-catalog.py `
  --source-db 'E:\overedu-data-2026-12-20\backend\catalog.sqlite' `
  --rules 'E:\overedu-data-2026-12-20\publication-rules.json' `
  --database 'E:\overedu-data-2026-12-20\backend\catalog-public.sqlite'

$env:OVEREDU_PUBLIC_CATALOG_DB = 'E:\overedu-data-2026-12-20\backend\catalog-public.sqlite'
npm.cmd run dev
```

公开数据库必须与私有输入分开并存放在网站目录之外。应用仅识别 `OVEREDU_PUBLIC_CATALOG_DB`。此前的 `OVEREDU_CATALOG_DB` 私有导入变量不会让原始完整库可被接口读取。发布范围可小于完整快照，导出的字段由规则明确控制。

## GitHub Pages

GitHub Pages 发布通过 `py scripts/build-pages.py` 生成到 `out/`，包含目录、`sources.html`、`about.html`、公开样本和信源 JSON、清单和 Schema。`about.html` 说明目录范围与数据口径，并链接到项目 GitHub Issues 作为公开纠错渠道。机构分类按需读取同站的地址清单，院校等目录分类使用发布配置中的查询 API。完整采集 CSV、私有 SQLite 和内部材料保存在导出目录之外。

## 数据口径和机器读取

- `/data/catalog-preview.json` 是原院校、排名、项目和中外合作办学的演示样本，空字段表示为 JSON `null`。
- `/data/manifest.json` 标示样本范围、整理日期和来源表行数。
- `/data/catalog.schema.json` 与 `/data/manifest.schema.json` 描述机器读取字段。
- `/data/service-providers.json` 与对应 Schema 提供教育宝的 893 条机构地址记录，其中出国留学机构 722 条、留学考试培训 171 条。首页「留学机构」可按城市、服务类型和关键词查询。记录保留来源类目、机构名、校区、地址原文和详情页链接，地址含义和机构信息均标为待核验。可用 `py scripts/build-service-providers.py --study-abroad-csv <出国留学机构地址CSV> --exam-training-csv <留学考试培训地址CSV> --output public/data/service-providers.json` 重建数据。
- `/llms.txt` 列出信源站和机器可读文件的发现入口。
- `/data/policies.json`、`/data/catalog-evidence.json`、`/data/source-index.json` 和 `/data/ranking-methods.json` 分别提供政策与变更、原始字段证据、来源与核验状态及榜单方法。每份数据都有对应 `.schema.json`。
- `/data/institution-names.json` 按稳定记录 ID 提供院校中英文名称映射，并以 `/data/institution-names.schema.json` 描述结构。`nameZh` 与 `nameEn` 是页面显示名称，院校记录的 `name` 保留来源原名。`nameZhStatus`、`nameEnStatus` 分别标注名称来自来源还是参考译名，`nameZhMethod`、`nameEnMethod` 记录映射依据。有公开出处链接时以对应的 `nameZhSourceUrl` 或 `nameEnSourceUrl` 保存。网页对参考译名加明确标记。
- `/data/verified-institutions.json` 与对应 Schema 收录 17 条经学校官网核验的美国、英国、韩国和俄罗斯院校补充记录。每条保留官网链接、英文原名、参考中文名和可选别名。这一批是增补样本，不构成四国的完整院校清单。澳大利亚原有院校目录仍按既有公开来源展示。
- `/data/collections.json` 列出通过再发布审查的数据集快照、许可证、覆盖范围、记录数、压缩文件校验值和记录 Schema。当前包含 MonMaster 23,724 条、法国 MESR 院校 245 条、CRICOS 76,187 条，共 100,156 条源记录。记录分别以 JSON Lines gzip 文件从 `/data/collections/` 下载。MonMaster 的 `fields` 对象按 `/data/collections/fr-monmaster.fields.json` 列出官方法语字段名和原始值。各条目显示官方来源、快照日期和观测时间。
- `/data/open-education.json` 收录 Erasmus Mundus 公开项目目录和 Study in Europe 国家资料。按数据集保留许可、署名、改动说明与收录范围，按记录保留来源链接和日期。当前招生情况和申请要求以官网为准。
- 排名保留来源名次与分数原文，专案和中外合作办学的混合字段不推断标准化含义。
- 页面原始出处以记录所提供的来源 URL 为准。主表记录数只描述对应采集表规模，不代表经审核可公开查询的记录数。

本地示例数据源工作区内的清洗 CSV，可用 `py scripts/build-demo-data.py` 更新已打包样本。完整后端快照可使用 `py scripts/import-catalog.py --source-root <工作区快照> --database <项目外私有 SQLite 绝对路径>` 重建。

已审核公开目录快照可用 `py scripts/apply-institution-names.py --source-db <公开目录 SQLite> --mapping public/data/institution-names.json --database <新的公开目录 SQLite>` 写入院校中英文名。处理会逐条核对原名和稳定记录 ID，并更新记录摘要、详情及搜索索引，原始数据库保持不变。

可用 `py scripts/append-verified-institutions.py --source-db <公开目录 SQLite> --database <新 SQLite>` 将官网核验补充记录写入独立公开快照。随后用 `py scripts/apply-institution-names.py --source-db <新 SQLite> --database <双语 SQLite>` 更新中英文名和搜索索引。两个脚本都会核对数据集标识，输出为新数据库，并保留原始输入。


可用 `py -B scripts/build-open-education.py --source-root '<补采其他信源目录>'` 从两份已核验档案重建开放教育数据。导出器检查来源清单内的哈希和记录范围，再写入公开 JSON。

可用 `py -B scripts/build-source-collections.py --source-root '<补采其他信源目录>'` 重建通过许可和字段审查的公开数据集。构建时会核验来源归档中的记录数、ID、字段宽度和哈希，再生成确定性 gzip JSON Lines、清单和校验值。法国 MESR 发布标准化机构字段，不发布原始字段表中的电话等扩展内容；其他来源保留官方字段名，将空字符串转为 JSON `null`。

## SEO 发布设置

默认站点使用 noindex，不生成面向正式域名的 sitemap 条目。正式站点准备完成后，同时配置 `NEXT_PUBLIC_SITE_URL` 与 `SITE_INDEXABLE=true` 才开启索引元数据和 sitemap。设置索引不会替代逐来源的再发布审查。

## 验证

```powershell
npm.cmd run lint
npx.cmd --no-install tsc --noEmit --incremental false
py -B -m unittest discover -s tests
npm.cmd run build
py -B scripts/build-pages.py
```
