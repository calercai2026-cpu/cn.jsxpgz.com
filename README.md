# 鑫普干燥中文站（cn.jsxpgz.com）

江苏鑫普干燥设备有限公司的中文官网，静态生成 + 轻量管理后台。面向国内搜索与 AI 搜索（AI 摘录 / 引用型问答）场景。

本仓库是**独立项目**：代码、内容、管理后台、构建脚本全部独立编写，仅复用老站 `www.jsxpdrying.com` 的图片素材，不引用英文站 `jsxpgz.com`、pbootCMS 老站或任何兄弟项目的代码与路径。

## 目录结构

```
src/                    站点生成器（Python）
  build.py              构建入口：读 src/content/ → 输出 docs/
  lib.py                HTML 渲染、SEO 标签、JSON-LD
  pages.py              页面路由（产品 / 案例 / 资讯 / 关于）
  pages_content.py      各页面正文文案
  content/              内容源（全站唯一数据源）
    site.json           站点信息：域名、导航、联系方式、备案
    cases.json          物料案例页（按物料分类的案例矩阵）
    products.json       产品页及其技术参数表
    news.json           资讯 / 公司动态
    pages.json          单页（简介、资质、历程等）
    media.json          图片登记表（路径、尺寸、说明）
  static/               site.css / site.js
docs/                   构建产物（部署目录，已入库）
  assets/img/           图片文件（真实文件，非 base64 内联）
tools/                  构建与校验工具链
  check_site.py         全站验收（链接 / 图 / alt 一致性 / 乱码 / JSON-LD）
  check_compliance.py   广告法与素材合规扫描
  check_image_alts.py   alt 与事实档案一致性校验
  check_mojibake.py     乱码扫描
  diag.py               图片引用与尺寸诊断
  apply_image_facts.py  按事实档案重写 alt 并重选图集
  unique_sheet.py       按内容哈希去重生成看图板
  push_via_api.py       通过 GitHub API 逐文件同步到远端
  reference/
    image-facts.txt     图片 alt 事实档案（唯一来源）
    verified-specs.txt  技术参数出处清单
admin/                  管理后台（Node + Express + sharp）
DEPLOY.md               部署说明（GitHub Pages / 自有服务器）
```

## 常用命令

```powershell
# 构建
python src/build.py

# 验收（链接 / 图片 / alt / 乱码 / 结构化数据）
python tools/check_site.py

# 合规扫描
python tools/check_compliance.py

# 启动管理后台（默认 http://127.0.0.1:8181）
cd admin; npm.cmd install; npm.cmd start
```

管理后台提供：文章与资讯增删改、产品参数表编辑、图集选图与 alt 维护、图片上传替换、发布预览。写操作会落到 `src/content/` 与 `docs/assets/img/`，再由 `src/build.py` 重新生成 `docs/`。

## 推送通道说明（GitHub）

当前 GitHub 连接的权限边界，决定了同步方式：

- `create_or_update_file`（Contents 写）可用，但 **content 参数只接受文本**：连接器内部自己做 base64 编码，传 base64 会被二次编码存成文本，传二进制原文会被 UTF-8 重编码破坏。`tools/probe_binary.py` 用实测确认了这一点（对比远端 blob 字节数）。
- `push_files`（Git Data API）返回 403：GitHub 限制 App 必须有 Administration 写权限才能调用 Git Data API。
- `.github/workflows/` 下的文件返回 403：GitHub 禁止 App 通过 Contents API 改工作流文件。
- 因此**图片与字体（322 个文件）只能走 `git push`**；文本文件可用 `tools/push_via_api.py` 逐个推送。

配套工具：

| 工具 | 用途 |
| --- | --- |
| `tools/push_via_api.py` | 逐文件把文本文件同步到远端（带限流退避与 409 回退） |
| `tools/verify_remote.py` | 用 blob SHA 逐文件比对远端与本地，列出缺失与不一致 |
| `tools/scan_push_types.py` | 统计本地文本 / 二进制分布，并列出远端现状 |
| `tools/probe_binary.py` | 实测连接器对二进制内容的存储行为 |
| `tools/remote_delete.py` | 删除远端指定文件（清理试水残留） |

`git push` 的凭据走环境变量：仓库内已配置 `credential.helper`，从 `GITHUB_TOKEN` 环境变量取令牌，不写盘、不进命令行。

## 发布方式

**GitHub Pages（试水）**：`docs/` 已入库且使用相对路径，可直接用 "Deploy from a branch"（`main` / `docs`）发布，无需构建流水线。`.github/workflows/pages.yml` 是可选的 CI 发布方案；当前 GitHub App 权限不含工作流文件写入，该文件需由仓库管理员在网页端添加，或改用分支发布。

**自有服务器（正式）**：见 `DEPLOY.md`，用 rsync 同步 `docs/` 到站点根目录，由 Nginx 提供静态服务并做 gzip 与缓存头配置。

## 内容与合规约定

- 所有技术参数、性能指标、资质与联系方式均来自老站或英文站已核实页面，出处记录在 `tools/reference/verified-specs.txt`；无出处的内容不写入正文。
- 图片 alt 以 `tools/reference/image-facts.txt` 为唯一来源，按画面内容人工核对后写入；同一画面在所有页面共用同一句 alt。
- 物料页只使用画面上确为该类设备的照片，宁可少图也不混搭不对口设备。
- 全站不使用绝对化用语，不做无依据的竞品比较，不含医疗或功效类表述。
- 正文字体使用思源黑体 / 思源宋体等可商用字体，详见 `docs/assets/fonts/`。

## 联系

江苏鑫普干燥设备有限公司 · 苏ICP备2023017035号-2（主站 `www.jsxpdrying.com` 备案号）
新站 `cn.jsxpgz.com` 备案申请中，备案完成后需更新 `src/content/site.json` 中的备案字段。
