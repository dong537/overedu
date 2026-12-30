# Schema 与结构化数据

## 已验证

- 本地静态导出中 179 个 HTML 文件都带有可解析 JSON-LD，解析错误为 0。
- 腾讯云回源首页响应含两个 JSON-LD 块，包含 WebSite 和 Dataset。
- 站点生成过程覆盖 WebSite、Dataset、WebPage、CollectionPage、BreadcrumbList、Organization 与 Article 等类型。

## Findings

### High  首页 Dataset 计数和范围可能歧义

`scripts/build-pages.py` 首页 Dataset 的 `numberOfItems` 是目录记录数 88，而描述和关键词提及多个数据类型，distribution 同时提供额外服务机构文件。明确 88 仅指演示样本，或为不同数据下载建立独立 Dataset。

### Medium  目录日期不能作为单记录更新时间

首页和记录详情 schema 的 `dateModified` 来自统一的 `catalog.preparedOn`。没有真实来源更新时间或复核时间时省略，不要暗示为每条记录核验过。

### Medium  Article 面包屑机构层级链接错误

`scripts/institution_articles.py` 生成的 `BreadcrumbList` position 2 与 position 3 都将 `item` 设为文章 canonical。机构项应使用真实机构页地址，或按照可见层级重构。

### Low  publisher.logo 的语义需确认

publisher.logo 指向 `/zhidu/world.webp`。只有该资产确为品牌 logo 时使用 `logo`。如它只是装饰图或社交预览图，应改用真实 logo 或移除属性。

### Low  单条记录 Dataset 类型应和实体页面语义匹配

记录页由 WebPage mainEntity 指向 Dataset。当前单页涵盖多种记录类型，需抽样评估是否应根据实体采用 EducationalOrganization、CollegeOrUniversity、CreativeWork 等更合适实体类型。不要仅为富结果添加不符合内容的 schema。
