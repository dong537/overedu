# 机构文章发布流程

发布工具通过每位同事当前进程的 fine-grained personal access token 使用 GitHub API，直接向 `dong537/overedu` 的 `master` 分支原子添加文章和图片。工具在写入前核验当前 GitHub 账号、仓库身份、推送权限、远端机构目录文件和发布分支。文章及图片作为同一 Git commit 的新增文件提交，服务端部署由公开的 GitHub Actions 工作流运行。

## 当前仓库权限限制

GitHub fine-grained personal access token 不能以个人仓库的普通 repository collaborator 或 outside collaborator 身份向该个人仓库贡献。发布工具会在提交前确认 GitHub API 身份和目标仓库权限。协作者 token 在当前仓库所有权结构下会被拒绝，并提示实际原因。要启用每位同事自带的 fine-grained token，仓库管理员需要先将仓库迁移到 GitHub Organization，并确保投稿同事是该组织成员，再更新 CLI 的固定目标仓库。仓库所有者不能读取、复制或代管同事 token。

fine-grained token 只选择目标仓库，权限只需 `Contents: Read and write` 与 GitHub 固定要求的 `Metadata: Read`。投稿工具不调用 Issue、Actions、Administration 或其他写入权限。

## 权威机构目录和绑定

院校通过公开生产目录 API 搜索，地址由 `OVEREDU_CATALOG_API` 指定，当前默认值是 `https://124.223.86.157/overedu/api/catalog`。工具只接受 `scope=published`、预期数据集标识、连续且完整的分页结果，并对名称别名与地区进行精确匹配。当前生产 API 报告 3,567 条院校目录记录。地区是公开目录中的国家、地区、省或城市字段。无地区或多候选记录会返回权威候选并拒绝写入。

其他机构匹配使用已提交的仓库权威文件，包括 17 条官网核验机构、893 条教育宝服务机构、10,973 条商业机构来源记录和对应的稳定记录 ID。商业文章按来源记录 ID 绑定，避免同名机构组下串文。未核验的院校演示样本不作为 live 投稿目录。

每篇文章携带投稿时从目录读取的只读机构快照。CI 针对完整院校目录 ID 请求生产详情接口核对快照，并通过仓库版本核对其他机构目录。详情页按稳定机构 ID 展示文章。

## 文件结构和正文格式

文章以 UTF-8 JSON 存在 `content/institution-articles/<institutionId>/<slug>.json`。schema 位于 `public/data/institution-article.schema.json`。正文按段落纯文本解释，多行文本以空行分段；静态页面对正文、标题、作者、图片说明作 HTML 转义。HTML 和 Markdown 标记会按普通文本显示。

图片存入 `public/zhidu/images/institution-articles/<institutionId>/<slug>/<序号>.<扩展名>`。只支持 PNG、JPEG 和静态 WebP，单张最多 2 MiB，每篇最多三张。发布工具校验文件签名、尺寸、格式结构和 PNG 像素数据，并将图片引用和文章文件写入一个 GitHub commit。草稿图片必须与 JSON 草稿放在同一个文件夹，使用单层安全文件名。

给发布工具的 JSON 草稿示例

```json
{
  "title": "International admissions update",
  "body": "First paragraph.\n\nSecond paragraph.",
  "author": "Editorial desk",
  "institutionName": "Massachusetts Institute of Technology",
  "region": ["美国"],
  "images": [
    {
      "file": "campus.png",
      "alt": "Campus building"
    }
  ]
}
```

## 同事本机发布

先将草稿和图片放在单独目录。把下面的命令保存成 PowerShell 脚本在 `site-demo` 工作目录运行。Token 通过 SecureString 读取，只在当前进程临时设置，不放进命令行参数、文件、浏览器或服务器。每位同事都自行创建、保管和撤销自己的 token。

```powershell
$token = Read-Host 'GitHub fine-grained token' -AsSecureString
$env:GH_TOKEN = [System.Net.NetworkCredential]::new('', $token).Password
try {
  py -3.13 scripts/publish-institution-article.py publish C:\path\to\draft.json
  if ($LASTEXITCODE -ne 0) { throw '机构匹配、发布确认或 GitHub 发布失败' }
} finally {
  Remove-Item Env:GH_TOKEN -ErrorAction SilentlyContinue
  $token.Dispose()
}
```

`publish` 首先只读匹配权威目录，并打印唯一匹配机构的稳定 ID、来源、地区和生成的文章路径。发布 CLI 要求同事核对后在交互终端明确输入 `PUBLISH`，未输入时不会读取 token 或访问 GitHub。名称有多个匹配或地区不足时，工具显示候选并停止。补全精确地区或稳定 ID 后重新核对。确认后，GitHub API 根据 token 返回的当前登录账号和仓库 `push` 权限进行预检。

发布提交成功后，Actions 会校验文章 schema、机构引用、图片资源和静态构建，再部署到腾讯云现有发布目录并通过原子符号链接切换。失败会保留上一个版本或执行回滚。通过发布 SHA 查看部署状态

```powershell
py -3.13 scripts/publish-institution-article.py status <40位GitHub提交SHA>
```

Actions 状态查询只读公开工作流信息，不需要 token。正式域名 `https://guojijiaoyu.cn/` 当前 TLS 握手失败，线上验证在修复域名证书和路由后才能确认。已核实的 API/静态站点回源地址是 `https://124.223.86.157/overedu/`。

## GitHub Actions 部署配置

`.github/workflows/publish.yml` 在 `master` 推送时运行发布校验，在指向 `master` 的拉取请求上只运行校验。工作流运行 Python 3.13 单元测试、lint、TypeScript 检查、Next.js 构建、文章机构快照校验和静态导出。文章及图片路径包含在触发范围内。完整发布校验通过后，工作流才会通过服务器受限 SSH 命令部署。

仓库管理员需要在 GitHub 仓库的 Actions secrets 中配置以下值。

- `OVEREDU_DEPLOY_KEY` 保存专用于部署的 SSH 私钥。对应服务器公钥必须绑定到受限命令 `deploy-overedu.py`，只允许 `deploy <完整提交 SHA>` 和 `rollback <完整提交 SHA>`。
- `OVEREDU_DEPLOY_KNOWN_HOSTS` 保存通过可信渠道确认的 `124.223.86.157` SSH 主机公钥行。工作流启用严格主机校验，不在运行时通过 `ssh-keyscan` 自动信任主机。

这两个 secret 只供 Actions 服务器部署步骤使用，不用于同事本机的 GitHub token。工作流不保存或读取任何同事的 `GH_TOKEN`。服务器上的受限 SSH 用户应使用 `ubuntu`，部署 helper 必须预先安装，并且 `/var/www/overedu/current` 必须是指向 `/var/www/overedu/releases/` 中有效目录的符号链接。当前工作区无法读取服务器配置，因此首次运行前仍需管理员确认这一前置状态。

部署后，工作流必须通过 `https://124.223.86.157/overedu/` 验证发布标记、文章索引、机构绑定、文章页面和图片。IP 验证失败会请求服务器恢复上一版本并令工作流失败。正式域名 `https://guojijiaoyu.cn/overedu/` 单独检查并写入工作流摘要。当前该域名 TLS 握手失败时，摘要只确认 IP 上的静态发布，不表示正式域名已经上线。

## 运行测试和构建

```powershell
py -3.13 -m unittest discover -s tests -v
npx --no-install tsc --noEmit --incremental false
npm run lint
npm run build
py -3.13 scripts/build-pages.py
```

本地构建只写 `out/`。不含仓库 token，也不触碰线上服务器。
