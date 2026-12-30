# 机构文章发布流程

发布工具通过每位同事当前进程的个人 GitHub 凭证使用 GitHub API，直接向 `dong537/overedu` 的 `master` 分支原子添加文章和图片。仓库所有者使用 fine-grained PAT，普通协作者使用 classic PAT。工具在写入前核验当前 GitHub 账号、仓库身份、推送权限、远端机构目录文件和发布分支。文章及图片作为同一 Git commit 的新增文件提交，服务端部署由公开的 GitHub Actions 工作流运行。

## 仓库所有者与普通协作者的凭证

GitHub 不允许个人仓库的普通协作者用 fine-grained PAT 推送到仓库。仓库所有者继续使用只授权 `dong537/overedu`、权限为 `Contents: Read and write` 与 GitHub 固定要求的 `Metadata: Read` 的 fine-grained PAT。

普通协作者先接受 `dong537/overedu` 的 GitHub collaborator 邀请，并确认账号拥有仓库 push 权限。然后在 GitHub 的 Developer settings 创建 classic PAT，只选择 `public_repo` scope。脚本会读取 GitHub 返回的 `X-OAuth-Scopes`，只接受 scope 恰好为 `public_repo` 的 token，并核实认证账号对 `dong537/overedu` 有 push 权限。classic PAT 的 GitHub 授权范围覆盖该账号能够写入的所有公开仓库，不能在 token 设置中仅限 `overedu`。发布工具自身只会向固定仓库 `dong537/overedu` 的 `master` 分支原子添加经过校验的文章与图片，不接受用户指定其他仓库或分支。

每位同事在自己的电脑上创建、保管和轮换个人 token。不要把 token 发给仓库管理员、AI 或聊天，不要写入文章、命令参数、仓库、日志、数据库、服务器、Actions secrets 或浏览器存储。不要把 Actions 部署密钥交给同事。投稿工具仅使用当前进程的 `GH_TOKEN` 环境变量。

## 权威机构目录和绑定

院校通过公开生产目录 API 搜索，地址由 `OVEREDU_CATALOG_API` 指定，当前默认值是 `https://124.223.86.157/overedu/api/catalog`。工具只接受 `scope=published`、预期数据集标识、连续且完整的分页结果，并对名称别名与地区进行精确匹配。当前生产 API 报告 3,567 条院校目录记录。地区是公开目录中的国家、地区、省或城市字段。无地区或多候选记录会返回权威候选并拒绝写入。

其他机构匹配使用已提交的仓库权威文件，包括 17 条官网核验机构、893 条教育宝服务机构、10,973 条商业机构来源记录和对应的稳定记录 ID。商业文章按来源记录 ID 绑定，避免同名机构组下串文。未核验的院校演示样本不作为 live 投稿目录。

每篇文章携带投稿时从目录读取的只读机构快照。CI 针对完整院校目录 ID 请求生产详情接口核对快照，并通过仓库版本核对其他机构目录。详情页按稳定机构 ID 展示文章。

## AI 内容分类、文件结构和正文格式

执行发布任务的 AI 根据标题和正文主体目的完成分类，并将结果写入草稿 `category` 字段。发布 CLI 不调用外部模型，负责校验分类、绑定权威机构并将文章路由到 `content/articles/<category>/<institutionId>/<slug>.json`。分类规则如下。

- `merchant`（商家文章）用于机构或服务商的业务介绍、服务范围、课程项目、价格、活动和客户案例。目标机构必须是权威目录中的商业机构或服务机构。
- `science`（科普文章）用于解释国际教育概念、政策规则、升学路径、院校项目和数据知识，重点是提供可核验的信息。
- `consultation`（咨询文章）用于申请规划、个案答疑、材料准备、选校建议和具体问题的解决步骤。
- 文章同时包含多种内容时，按主要目的选择一类。机构类型不能替代文章分类。若标题和正文无法支持唯一判断，AI 应先向投稿人询问，不得猜测后发布。

机构关联仍需由权威目录按名称和地区唯一匹配。CLI 会校验分类枚举，商家文章的机构类型，以及机构、文章和图片引用。分类目录中的文件路径由已校验的分类、稳定机构 ID 和安全 slug 生成。

文章 schema 位于 `public/data/institution-article.schema.json`。正文按段落纯文本解释，多行文本以空行分段；静态页面对正文、标题、作者、图片说明作 HTML 转义。HTML 和 Markdown 标记会按普通文本显示。现有 schemaVersion 1 文章继续从 `content/institution-articles/<institutionId>/<slug>.json` 读取。

新分类文章图片存入 `public/zhidu/images/articles/<category>/<institutionId>/<slug>/<序号>.<扩展名>`。旧文章继续使用 `public/zhidu/images/institution-articles/<institutionId>/<slug>/`。只支持 PNG、JPEG 和静态 WebP，单张最多 2 MiB，每篇最多三张。发布工具校验文件签名、尺寸、格式结构和 PNG 像素数据，并将图片引用和文章文件写入一个 GitHub commit。草稿图片必须与 JSON 草稿放在同一个文件夹，使用单层安全文件名。

给发布工具的 JSON 草稿示例

```json
{
  "title": "International admissions update",
  "body": "First paragraph.\n\nSecond paragraph.",
  "author": "Editorial desk",
  "category": "science",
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

AI 依据文章内容填写分类：例如商家服务介绍选 `merchant`，国际教育知识解读选 `science`，申请规划或个案答疑选 `consultation`。用户可以明确指定分类。三类在机构详情页文章列表显示对应中文标签，静态文章页按分类目录导出。

## AI 与同事本机发布

AI 可以先根据正文、标题、机构名和地区生成 UTF-8 JSON 草稿，并把图片放在草稿同一目录。调用 `match` 检查机构后，用户明确要求发布时，AI 在本机调用 `publish --confirm-publish --wait-for-deployment`。该参数只跳过终端输入，不跳过机构唯一匹配、文章和图片校验、GitHub 当前账号和仓库 push 权限核验。缺少地区、机构重名或没有匹配结果时，CLI 会停止并返回候选信息，不会写入仓库。

运行 AI 的工具进程必须能继承同事本机的 `GH_TOKEN`。仓库所有者输入 fine-grained PAT，普通协作者输入仅含 `public_repo` scope 的 classic PAT。可在启动 AI 工具的 PowerShell 进程中使用 SecureString 临时注入，然后让 AI 调用 CLI。Token 不放进 prompt、命令参数、草稿或文件，也不上传到服务器。每位同事自行创建、保管和撤销自己的 token。

```powershell
$token = Read-Host 'GitHub fine-grained token' -AsSecureString
$env:GH_TOKEN = [System.Net.NetworkCredential]::new('', $token).Password
try {
  py -3.13 scripts/publish-institution-article.py match C:\path\to\draft.json
  if ($LASTEXITCODE -ne 0) { throw '机构匹配失败' }
  py -3.13 scripts/publish-institution-article.py publish C:\path\to\draft.json --confirm-publish --wait-for-deployment
  if ($LASTEXITCODE -ne 0) { throw 'GitHub 写入、自动部署或线上校验失败。查看 CLI JSON 中的 commit 和 deployment 状态' }
} finally {
  Remove-Item Env:GH_TOKEN -ErrorAction SilentlyContinue
  $token.Dispose()
}
```

`match` 只读匹配权威目录。没有传 `--confirm-publish` 时，`publish` 仍要求在终端输入 `PUBLISH`。AI 在得到用户发布授权后才传入 `--confirm-publish`。上传前 GitHub API 会根据 token 核对当前登录账号、固定仓库身份、classic PAT scope 和 `push` 权限。文章与图片在一个原子提交内写入 `master`，随后由 GitHub Actions 校验和部署。

`--wait-for-deployment` 最多等待 900 秒，可用 `--deployment-timeout 1..3600` 调整。CLI 仅在 Actions 成功且线上发布标记、文章、机构绑定及图片检查全部通过时返回 `published_online`。部署失败或线上未验证会返回非零退出码及 commit SHA。超时会返回 `deployment_timeout` 和最后观察到的状态，文章提交仍留在仓库，可以用 SHA 继续查状态。提交成功后 Actions 会校验 schema、机构引用、图片资源和静态构建，再部署到腾讯云现有发布目录并通过原子符号链接切换。失败时工作流会保留或恢复上一个版本。

不等待时，CLI 返回 commit SHA 和待部署状态。之后可以用发布 SHA 查看部署状态。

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
