# OpenDesign 设计面与 HTML→PNG 侦察报告

- 日期：2026-12-11
- 侦察对象：`/fast/scratch/opendesign/open-design`（只读），版本 `0.27.4`（`package.json`）
- 上游：https://github.com/nexu-io/open-design （`README.md:18`），仓库许可证 Apache-2.0（`LICENSE:1-2`）
- 工作树：`/home/vgpnk/Projects/worktrees/ytchan-gen-recon`
- 边界：未读取、打印或转发任何密钥；未启动模型/媒体生成；未提交 git；留存的测试文件只在 `/fast/scratch/ytchan-gen/tmp/odrender/`
- POSTURE 标签：
  - `documented`：源码/文档直接写明（附 `path:line`）
  - `environment_observed`：本机静态观察（版本、二进制、字体；未运行该路径）
  - `empirically_tested`：我在本机实际执行并测量
  - `unavailable`：本次无法取得或未运行
  - `operator_required`：需要运营/授权决策，侦察不能替代
  - `INFERENCE`：显式标注的推断（不是事实，不替代上述五类证据）
- 读法：正文中每条事实都以五类标签之一开头；TL;DR 与各表内的事实均带源码路径或明确标注“实测”，实测细节见 §3.3 与 §7.2。

## 0. 结论（TL;DR）

| 对象 | 结论 | 理由（详见对应章节） |
| --- | --- | --- |
| design-templates 作为渲染引擎 | **reject** | 它们是 `SKILL.md` + `example.html` 的“提示词模板”，不是渲染器；`/api/design-templates` 只返回目录元数据，example 路由返回 HTML（`routes/static-resource.ts:548-570,922`）。 |
| design-templates 作为版面参考 | **optional** | `html-ppt` 及其 taste 变体提供 16:9、1920×1080 的成熟版式与 MIT 许可（`design-templates/html-ppt/assets/runtime.js:160-161,414`、`LICENSE:1-3`）；`magazine-poster` 是文字驱动海报（`design-templates/magazine-poster/SKILL.md:1-30`）。只借 CSS/结构，不跑其管线。 |
| design-systems 作为 token/风格源 | **optional** | 152 个包，`manifest.json` + `DESIGN.md` + `tokens.css`（`design-systems/README.md:3-20`，实测 152 个 manifest）。无 raster 预览，只有 HTML preview；实测 152/152 个 manifest 无 `license` 字段，且含 Apple/Binance 等品牌名 → 商标/许可需 `operator_required`。 |
| plugins（`open-design.json`/atoms/pipeline） | **reject**（作为渲染服务） | 插件是技能目录；`export` lane 只是 agent 用 `file-read/file-write/handoff` 转换格式（`plugins/spec/SPEC.md:96`），没有截图/栅格 atom。official image-templates 是生图提示词配方（`template.json:3,10,11`）。 |
| artifacts 的 lint / deliverable 校验 | **optional** | `lint-artifact.ts` 是无依赖的 grep 式 P0/P1/P2 检查，可在无头环境跑（`apps/daemon/src/lint-artifact.ts:1-18`）；但它不检查溢出/对比度。 |
| OpenDesign `/export/image` 等 HTTP/CLI 导出 | **reject**（用于无头 AMR 管线） | 视觉格式必须由桌面 Electron sidecar 渲染；Web/容器部署直接 501（`apps/daemon/src/import-export-routes.ts:1029-1103`；`apps/web/src/components/FileViewer.tsx:15824-15832`；`deploy/Dockerfile:1-46`）。 |
| 直接 HTML + headless Chromium + FFmpeg | **adopt** | 本机已具备 Chromium 155、Playwright 1.64、FFmpeg、Noto CJK；实测 1200×630@1x 43,909 B、@2x 2400×1260 91,883 B，约 0.31 s/张；1080×1920 用时 0.69 s（含启动）。 |
| 移植 OpenDesign 的截图策略代码 | **adopt（选择性）** | 冻结动画、首屏缩略图视口、空白帧检测、资源/字体等待、FFmpeg 首帧这些算法是上游为真实故障（空白帧、字体 tofu、竞态）设计的，且仓库为 Apache-2.0；按 NOTICE 保留归属即可。 |

## 1. 仓库事实

- `documented` 版本 0.27.4（`package.json`），Apache-2.0（`LICENSE:1-2`），上游 `nexu-io/open-design`（`README.md:18`）。
- `documented` 桌面端依赖 Electron `41.3.0`（`apps/desktop/package.json`）；根 `package.json` 的 dependencies/devDependencies 不含浏览器或图像库（`sharp` 只出现在 `pnpm.onlyBuiltDependencies` 允许列表，`package.json:62-70`）。`tools/release/package.json` 有 `playwright 1.60.0`（optionalDependencies）与 `sharp 0.35.3`，属于发布工具链。产品渲染只存在于桌面 Electron；资产烘焙脚本临时用系统 Chrome/puppeteer-core（`scripts/bake-plugin-previews.mjs:22-25`）。
- `documented` Docker 镜像只构建 daemon + web（`deploy/Dockerfile:38-40`），不含桌面端 → 容器部署天然没有截图渲染器。
- `documented` 仓库自带一份“用系统 Chrome + ffmpeg 烘焙预览”的脚本，明确把 headless 浏览器排除在依赖之外（`scripts/bake-plugin-previews.mjs:9-33,150-158`）。这说明 OpenDesign 自己给“资产烘焙”选的就是本地 headless 路线，而不是它的 Electron 导出。

## 2. design-templates

### 2.1 包契约与统计

- `documented` 目录语义：每个条目是“打包好的形状”，由 agent 渲染成项目产物；至少含 `SKILL.md`，通常含 `example.html`、`assets/`、`references/`（`design-templates/AGENTS.md:3-7`）。
- `documented` 新增模板必须写显式 `od.mode`，取值 `prototype | deck | template | image | video | audio`（`design-templates/AGENTS.md:28-30`）。
- `environment_observed` 实测 115 个模板目录，按顶层 `mode:` 统计：53 deck、50 prototype、2 template、2 video、1 image、1 audio；另有 6 个没有顶层 `od.mode`（`html-ppt-taste-*`、`web-prototype-taste-*`、`open-design-landing`），其中 4 个完全没有 `od:` 块，2 个有 `od:` 但未声明 `mode`。
- `documented` `html-ppt` 系列 deck 模板共用 1920×1080 舞台：`runtime.js` 把 mini-slide 固定为 1920×1080，缩放比也是 `clientWidth / 1920`（`design-templates/html-ppt/assets/runtime.js:160-161,294,414,650`）；`base.css` 的 `.slide` 是 `inset:0` 的全屏层（`design-templates/html-ppt/assets/base.css:47-58`）。
- `documented` `html-ppt` 自带 MIT 许可与上游来源（`design-templates/html-ppt/LICENSE:1-3`、`SKILL.md` 的 `od.upstream: https://github.com/lewislulu/html-ppt-skill`）；其余模板的许可需逐包确认。

### 2.2 运行时暴露

- `documented` 模板目录被当作“渲染目录”注册：`server.ts` 把 `design-templates` 加入 bundle roots（`apps/daemon/src/server.ts:1372-1379`）。
- `documented` `GET /api/design-templates` 返回与 `/api/skills` 同形的 `SkillSummary` 列表；`GET /api/design-templates/:id` 返回单个（`apps/daemon/src/routes/static-resource.ts:548-570`）。
- `documented` 预览是 HTML 服务，不是图片：`GET /api/skills/:id/example` 会按 `example.html` → `assets/template.html` → `assets/index.html` → `examples/*.html` 的回退链返回 HTML（`apps/daemon/src/routes/static-resource.ts:900-955`）。资产 URL 重写到 `/api/skills/<id>/...`，使 skills 与 design-templates 两套根目录共用（`design-templates/AGENTS.md:17-22`）。
- `documented` 前端把模板当作 live iframe 预览；预览烘焙脚本注释写明 gallery 每个 tile 都是一个 out-of-process document，GPU 开销大，因此另烘 webm + jpg（`scripts/bake-plugin-previews.mjs:3-9`）。**模板目录没有 PNG 导出端点**：产物要么是 HTML 页面，要么由 agent 生成文件后再走导出/截图。

### 2.3 与“文字密集 thumbnail/cover”相关度

- `documented` 唯一 `od.mode: image` 的模板是 `image-poster`，但它是**生图配方**：读 `imageModel`/`imageAspect`，拼 prompt，然后 `od media generate --surface image --model ... --aspect ...` 调上游模型（`design-templates/image-poster/SKILL.md:51-52,78-84,100`）。输出 PNG/JPEG 由 provider 产生，不是 HTML 排版。
  - `INFERENCE`：生图模型对长中文标题、多行排版和精确行距没有布局保证；用它做“文字密集封面”需要人工复核或二次排版，和“HTML 精确排版后截图”是两条不同路线。
- `documented` `magazine-poster` 是 `mode: prototype` 的单页、字体驱动海报，明确要求 dateline、超大 serif 标题、划线词、斜体强调、双栏正文、编号小节（`design-templates/magazine-poster/SKILL.md:1-30`）。它是**最好的可借鉴版式样本**，但产物是 HTML 页面，仍需外部截图。
- `documented` `motion-frames` 是 16:9 的动效海报/标题卡，CSS 动画循环（`design-templates/motion-frames/SKILL.md:1-35`），可作为“动态封面/片头”的版式参考。
- `documented` `html-ppt` 系列 deck 的 16:9 舞台 + 每页独立 `.slide` 正是封面/缩略图需要的结构；OpenDesign 的图片导出对 deck 走的就是“按 slide 截图”（`apps/desktop/src/main/deck-capture.ts:238-260,345-420`）。

### 2.4 判定

- **reject**：把 design-templates 当作可调用的封面渲染服务。它们没有渲染 API、没有尺寸参数、没有无头执行入口。
- **optional**：复制 `html-ppt` 的 16:9 版式（MIT，需保留版权声明）、`magazine-poster` 的文字层级、`motion-frames` 的动效结构，落到 AMR 自有的 HTML 模板里。

## 3. design-systems

### 3.1 包契约

- `documented` 每个子目录是便携设计系统包，最小形状为 `manifest.json` + `DESIGN.md` + `tokens.css`；`manifest.json` 管发现元数据/来源/声明路径，`DESIGN.md` 是给 agent 的规范散文，`tokens.css` 是编译后的语义 token 样式表（`design-systems/README.md:3-20`）。
- `documented` 富包文件可含 `USAGE.md`、`components.html`、`components.manifest.json`、`design-tokens.json`、`tailwind-v4.css`、`assets/`、`fonts/`、`preview/`、`source/`；这些是运行时输入而不仅是占位（`design-systems/README.md:62-90`，`docs/design-systems.md:56`）。
- `environment_observed` 实测 152 个 `manifest.json`、153 个目录（含 `_schema`），152 个带 `preview/`；README 写“151 packages”（`design-systems/README.md:7`），与实际差 1，引用时以实测为准。
- `documented` 清单 schema 固定：`schemaVersion: od-design-system-project/v1`、`id/name/category/description`、`source`、`files.design/tokens`（`design-systems/README.md:26-52`）。

### 3.2 运行时与预览

- `documented` 选中设计系统后，daemon 把 `tokens.css`、`USAGE.md`、`components.html`、组件清单等作为 prompt 资产注入（`apps/daemon/src/design-systems/index.ts:556-585`）；`buildDesignSystemSkillsMarkdown` 生成“如何用这套系统”的说明（`apps/daemon/src/design-systems/index.ts:1920-1940`）。
- `documented` 预览是 HTML：`GET /api/design-systems/:id/preview` 用 `renderDesignSystemPreview` 返回 `text/html`（`apps/daemon/src/routes/design-systems.ts:708-728`）；`/showcase` 返回打包的 HTML 或渲染结果（`:733-775`）。没有 PNG/JPEG 预览端点。
- `documented` 预览页按角色组织，例如 `default` 包含 colors/typography/spacing/buttons/inputs/app 六页（`design-systems/default/manifest.json:29-60`）。
- `documented` 资产/文件有读取与归档 API：`/api/design-systems/:id/files`、`/file`、`/archive`、`/static`（`/fast/scratch/opendesign/od-routes.tsv:41-49`）。

### 3.3 许可与品牌风险

- `environment_observed` 实测全部 152 个 `manifest.json`：`source.type` 全部为 `bundled`，`license` 字段存在数为 **0/152**；抽查 `apple`、`binance`、`default` 的 `source.origin` 均为 “OpenDesign curated bundled fixture”。
- `operator_required`：这些包是“品牌外观参考/整理”，不是明确授权的可再分发资产。用于 AMR 商业产出前必须逐包确认来源与商标使用；建议只用 `default` 这类中性系统，或自建 token，不直接复制 Apple/Binance 的视觉身份。
- `documented` 仓库代码 Apache-2.0（`LICENSE:1-2`）。`INFERENCE`：Apache-2.0 不会自动覆盖 `design-systems/` 下无 `license` 字段的第三方品牌内容；商用前需逐包确认（见 §9）。

### 3.4 判定

- **optional**：把 `tokens.css` 作为 CSS 变量底座，把 `DESIGN.md` 当作风格 brief；渲染仍走自己的 headless Chromium。
- **reject**：把 design-systems 当渲染器或封面模板库；它们不提供布局成品，也不产出图片。

## 4. artifacts / plugins

### 4.1 plugins

- `documented` 插件 = 可移植的 agent skill 目录（`SKILL.md`）+ 可选 `open-design.json`（市场元数据、inputs、preview、pipeline、capability）+ 可选 `template.json`（`plugins/README.md:5-12`）。
- `documented` 工作流 lane 与 `od.mode`：`create` 用 `media-image`/`media-video`/`media-audio` 等 atom；`export` lane 的 atom 只有 `file-read`、`file-write`、`handoff`、`diff-review`，**没有截图/栅格 atom**（`plugins/spec/SPEC.md:88-112`，尤其 `:96`）。
- `documented` official `image-templates` 的 `template.json` 是 prompt 配方：`surface: "image"`、`model: "gpt-image-2"`、`aspect: "1:1"`（`plugins/_official/image-templates/3d-stone-staircase-evolution-infographic/template.json:3,10,11`）；`open-design.json` 的 pipeline 只有 `image-generate` atom。它们不产出 HTML，也不截图。
- `documented` 视觉插件的预览契约要求 `example.html` + `od.preview.type: "html"`；海报图只能是次要（`plugins/spec/AGENT-DEVELOPMENT.md:43-44`）。
- `documented` 插件预览同样是 HTML，不是 PNG：`GET /api/plugins/:id/preview` 与 `/example/:name` 走沙箱化 HTML（srcdoc），资产走 `/api/plugins/:id/asset/*`；`Origin: null` 时只放行声明过的 bundled asset（`apps/daemon/src/routes/plugins/assets.ts:335-395`）。

### 4.2 artifacts（HTML 保存、lint、deliverable）

- `documented` `POST /api/artifacts/save` 接收 `{identifier,title,html}`，写入 `ARTIFACTS_DIR`，同时跑 `lintArtifact` 并把 findings 一起返回（`apps/daemon/src/routes/project/index.ts:5906-5927`）。
- `documented` `POST /api/artifacts/lint` 接收 `{html}`，返回 `{findings, agentMessage}`（`apps/daemon/src/routes/project/index.ts:5934-5955`）。
- `documented` linter 是 grep 式、故意不解析 HTML；P0 包括紫色/蓝青 trust 渐变、默认 indigo、emoji 图标、sans display、编造指标、lorem 填充，P1/P2 包括 all-caps 无字距、外链图片、raw hex、accent 过度、缺失 section anchor 等（`apps/daemon/src/lint-artifact.ts:1-18,120-520`）。
- `documented` deliverable 语法校验针对入口 HTML + 关联 JS/TS：最多 100 个文件、单文件 2 MiB、总计 8 MiB（`apps/daemon/src/artifacts/deliverable-syntax.ts:38-42`）。
- `documented` standalone HTML 打包器（用于自包含导出/冻结）限制：入口 2 MiB、一级候选 500、图节点 2500、单资产 50 MiB、输出 100 MiB（`apps/daemon/src/artifacts/standalone-html.ts:6-15`）。
- `unavailable`：linter 不做版面溢出、对比度、字号下限、安全区检查；文字密集封面必须补自己的几何校验（例如用浏览器 `getBoundingClientRect` + `scrollHeight` 检测越界）。

### 4.3 chat-artifacts：OpenDesign 面向消息卡片的自动封面系统

- `documented` 两类身份：`workspace_artifacts` 是可变的“最新文件”，`chat_artifact_snapshots` 是不可变的消息证据；封面与点击目标故意允许不一致（`apps/daemon/src/chat-artifacts/types.ts:1-10`）。
- `documented` 政策：image/sketch 存原始字节；html/prototype/slide/document 存“冻结的静态封面”；video/audio 不冻结（容量裁决），卡片显示 live 文件（`apps/daemon/src/chat-artifacts/policy.ts:1-30`）。
- `documented` HTML 封面的四步冻结：在一个窗口内读取入口与全部本地依赖并指纹化 → 内联成单个自包含文档 → 结束时复核窗口无漂移 → 用 `data:` URL 无 `baseHref` 渲染，因此渲染延迟也不会读到新版本（`apps/daemon/src/chat-artifacts/cover.ts:13-40`）。
- `documented` 预算：单个封面 20 s 外层守卫，桌面渲染器自带 8 s；每轮最多 8 个；渲染器是单窗口串行（`apps/daemon/src/chat-artifacts/cover.ts:83,90,181,196-200`）。
- `documented` 只有 `kind === 'html'` 才走浏览器封面；video 走首帧（`cover.ts:215-231`）。首帧用随包 FFmpeg，预算 10 s、每轮最多 4 帧、JPEG（`apps/daemon/src/chat-artifacts/video-cover.ts:40,50,57,63`）。
- `documented` 快照配额：单 blob 64 MiB、单封面 8 MiB、单项目 2 GiB、全数据根 8 GiB（`apps/daemon/src/chat-artifacts/quota.ts:23-26`）。
- `documented` 快照写入是“SQLite intent → 临时文件 → 原子安装 → ready”，失败绝不回退到“路径上现在的字节”（`apps/daemon/src/chat-artifacts/capture.ts:1-10`）。
- **结论**：这是一个与 run/消息/项目 DB 深度绑定的内部状态机，没有对外“给 HTML 出封面”的独立 API；外部无法直接调用。

## 5. HTML→PNG / export 实现

### 5.1 路由与请求/响应

所有路由注册在 `apps/daemon/src/import-export-routes.ts`。下表各行的路由、请求体、响应与错误码均为 `documented`（括号内为源码位置）：

| 路由 | 请求体（JSON） | 成功响应 | 关键前提 / 失败 |
| --- | --- | --- | --- |
| `POST /api/projects/:id/export/image`（`:1552-1559`） | `ExportRequest`：`fileName` 必填；`title`、`deck`、`imageFormat: png\|jpeg`、`width`、`height`、`versionId` 可选（`packages/contracts/src/api/export.ts:26-38`） | `image/png` 或 `image/jpeg` 原始字节，`Content-Disposition` 附件（`:1320-1350`） | 桌面 slide/artifact renderer 二者至少一个存在；否则 501（`:1029-1103`）。渲染失败 502。 |
| `POST /api/projects/:id/export/pdf-image`（`:1539-1546`） | 同上（`format` 固定 pdf） | `application/pdf`，每张 slide / 每个视口一页 | 同上。 |
| `POST /api/projects/:id/export/pptx`（`:1527-1537`） | 同上，另可 `editable: true` | `.pptx`；默认“每页一张截图”，editable 走 dom-to-pptx 原生形状 | 只接受 deck；普通页面返回 422（`:1240-1270`）。 |
| `POST /api/projects/:id/export/html`（`:1564-1571`） | `{fileName,title?,versionId?}`（`export.ts:42-49`） | 自包含 HTML（同项目 CSS/JS 内联；远程依赖保留并列 manifest） | **无头可用**，不需要桌面。 |
| `POST /api/projects/:id/export`（`:1578-1640`） | 通用 `ExportRequest` | 按 `format` 分派 | `html` 走无头打包；视觉格式走截图路径。 |
| `POST /api/projects/:id/export/pdf`（`:1479-1526`） | `{fileName,title,deck}` | 矢量 PDF（`printToPDF`） | 需要 `desktopPdfExporter`，否则 501；打包运行时丢 CJK 字形，所以 UI/CLI 已改走 `pdf-image`（`apps/daemon/src/export-cli-routing.ts:1-16`）。 |
| `GET /api/projects/:id/export/*splat?inline=1`（`:1641-…`） | 无 body | 内联了顶层 `<link rel=stylesheet>`/`<script src>` 的 HTML | 不内联 `<img src>`、CSS `url(...)`、`@import`、ES module、字体（`:1600-1640` 注释；`apps/daemon/src/inline-assets.ts` 文档）。 |
| `GET /api/projects/:id/export/manifest`（`:1454-1477`） | 无 | JSON 文件清单 | 需要项目读权限。 |

- `documented` 错误语义：`400 BAD_REQUEST`（校验）、`404 FILE_NOT_FOUND/PROJECT_NOT_FOUND`、`422 BAD_REQUEST`（非 deck、slide index 越界）、`501 UPSTREAM_UNAVAILABLE`（没有桌面渲染器）、`502 UPSTREAM_UNAVAILABLE`（renderer 抛错/返回空）（`import-export-routes.ts:1029-1103,1240-1270`）。
- `documented` CLI `od export <file> --project <id> --format html|pdf|image|pptx` 就是这套路由的薄封装；`pdf` 被路由到 `/export/pdf-image`，`image` 到 `/export/image`，`html` 到 `/export/html`（`apps/daemon/src/export-cli-routing.ts:12-16`；`apps/daemon/src/cli.ts:795-801,850-905`）。
- `documented` CLI 认证用 `OD_TOOL_TOKEN` → `Authorization: Bearer`（`apps/daemon/src/cli.ts:856-860`），并依赖 `OD_PROJECT_ID`/`--project`。

### 5.2 所需 project/artifact 状态与鉴权

- `documented` 必须有 daemon 项目行 + 项目工作区文件：`getProject(db, projectId)` 查 SQLite；`readProjectFile(PROJECTS_DIR, projectId, fileName, metadata)` 读文件（`import-export-routes.ts:1016-1019`；`apps/daemon/src/pdf-export.ts:62-96`）。导入型项目通过 `metadata.baseDir` 解析真实工作区（`pdf-export.ts:17-25`）。
- `documented` `versionId` 存在时从版本快照读源 HTML，否则读当前文件（`import-export-routes.ts:805-820`；`readProjectFileVersion`）。
- `documented` 鉴权两条路：Bearer run-scoped tool token（需 `project:export` capability，且 token 的项目必须匹配 URL）或浏览器 workspace 授权（`import-export-routes.ts:681-760`）。
- `documented` 渲染时的相对资源通过 `baseHref` 解析：普通导出指向 `…/api/projects/:id/raw/`（`pdf-export.ts:84-96`）；图片导出会为本次渲染铸造一个短 TTL 的 preview scope token（`import-export-routes.ts:1031-1037`，`SCREENSHOT_RENDER_PREVIEW_SCOPE_TTL_MS` 在 `:619`）。
- `documented` deck 判定信号：调用方显式 `deck: true|false` 优先；否则看 `.slide, [data-screen-label], .deck-slide, .ppt-slide` 的数量（`apps/desktop/src/main/deck-capture.ts:147-150,300-330`）。普通页面即使含 `.slide`（轮播/评价）也不该被误判，所以请求里的 `deck` 很关键。
- `documented` 封面快照还需要：run-terminal 钩子、`chat_artifact_snapshots` 行、blob store、项目配额；不是公开 API（`cover.ts:92-203`；`capture.ts:1-10`）。

### 5.3 渲染引擎（Electron 路径）

- `documented` 图片/PDF 导出：隐藏的 `BrowserWindow`（`show:false`，sandbox，contextIsolation），`loadURL('data:text/html;charset=utf-8,' + encodeURIComponent(doc))`，禁止 `window.open` 和 `will-navigate`，完成后销毁（`apps/desktop/src/main/artifact-export.ts:84-104`）。
- `documented` 文档注入：`<base href>`、`<title>`、deck PDF 的打印 CSS；用结构化标签查找，避免改写脚本字符串里的假标签（`artifact-export.ts:281-330`）。
- `documented` 等待：`waitForPrintableContent` 等待 `document.fonts.ready`、可见 `<img>`、CSS background-image，带 15 s 默认总预算和内页资源超时；`firstViewportOnly` 时只等首屏相交元素（`apps/desktop/src/main/pdf-export.ts:331,378-475`）。
- `documented` 冻结：注入 `FROZEN_MOTION_CSS`（`animation/transition/scroll-behavior: 0s !important`）和缩略图专用的 `cursor:none; caret-color:transparent`；并模拟 `prefers-reduced-motion`，尽量 `finish()` 动画，无限动画则 `pause()`（`apps/desktop/src/main/static-capture.ts:21-32,160-180`）。
- `documented` 截图：缩略图用 `webContents.capturePage({x:0,y:0,width,height})`，用 BGRA 位图是否含非透明像素判断“空白帧”，最多重试 2 次（`artifact-export.ts:139-177`；`static-capture.ts:182-190`）。
- `documented` deck 截图优先用 CDP `Page.captureScreenshot`（`scale:1`），避免 `capturePage` 拿到上一张 slide 的合成帧；CDP 不可用时回退 `capturePage`（`deck-capture.ts:1420-1450`）。
- `documented` 编码只有 PNG/JPEG：`nativeImage.toPNG()` / `toJPEG(92)`；WebP 被显式拒绝（`artifact-export.ts:266-278`；`packages/sidecar-proto/src/index.ts:385-391`）。deck 的 JPEG 质量是 82（`deck-capture.ts:413`）。
- `documented` 页面图片导出会先把窗口长到 `scrollHeight`，超过 20,000 px 直接报错（`artifact-export.ts:240-252`）；deck 多页导出默认把所有 slide 纵向拼成一张长图，除非显式给 `index`（`import-export-routes.ts:1147-1156`），拼接上限 30,000 px / 320 MiB，超限等比缩小而不是截断（`deck-capture.ts:1456-1460,1470-1500`）。
- `documented` deck 舞台未显式给尺寸时先测量作者舞台，合法范围 320–8192 px，测不到就回退 1920×1080（`deck-capture.ts:137-142,459-486`）。
- `documented` 视频：HyperFrames 由桌面端 `RENDER_FRAMES` 输出 PNG 帧，再由 daemon 用随包 FFmpeg 编码；组合尺寸上限 8192×8192、fps ≤ 240（`apps/daemon/src/media/index.ts:3885-3899,3963-4035,4038-4058`）。只有显式 `HYPERFRAMES_BROWSER_PATH` 才走本地 headless 逃生口，且绝不自动发现/下载浏览器（`media/index.ts:3885-3899,3963-3980`）。
- `documented` sidecar IPC 超时 600 s（`apps/daemon/src/sidecar/server.ts:144-146`）；封面外层 20 s，因此卡死时最多等 20 s（`cover.ts:83`）。
- `documented` PPTX：截图版由 `buildScreenshotPptx` 一页一图（`apps/daemon/src/deck-export.ts:159-175`）；editable 版用 vendored dom-to-pptx，并预取 `fonts.googleapis.com` 样式表（10 s 超时；用通用 UA 以拿到完整 TTF face）（`deck-capture.ts:65-110`）。`INFERENCE`：CJK 字体在可编辑 PPTX 中的可用性属于额外风险。

### 5.4 输出尺寸控制与硬限制

下表均为 `documented` 的代码常量与分支：

| 路径 | CSS 尺寸（逻辑 px） | 实际输出像素 | 限制/说明 |
| --- | --- | --- | --- |
| 首屏封面缩略图（chat card） | 固定 1440×900：chat 路径只设置 `captureMode/deck/format/imageFormat/title`，不传 `width/height`（`cover.ts:366-377`）；通用桌面导出可用 `width/height` 覆盖（`artifact-export.ts:37,79-80`） | CSS × 窗口 `devicePixelRatio` | 资源等待 5 s、总预算 8 s、空白重试 2 次（`:44,51,127-143`）；chat 封面固定 PNG（`cover.ts:370`）。 |
| 普通页面图片导出（旧 artifact exporter，仅在无 slide renderer 时） | 默认宽 1440、高 900 起，随后长到 `scrollHeight`（`artifact-export.ts:79-80,240-252`） | CSS × DPR | 高度上限 20,000 px（`:29,246-252`）。 |
| 普通页面图片导出（slide renderer page 模式，常规路径） | 视口 1440×1000（`deck-capture.ts:1509-1511`）；`capturePage` 滚屏拼接整页（`:1528-1573`） | CSS × DPR；拼接受 320 MiB RAM 预算约束 | PDF 走 `paginate` 每视口一页；image 走整页拼接。 |
| deck 单页导出 | 1920×1080 默认；未给尺寸时测量舞台，合法 320–8192（`deck-capture.ts:137-142,459-486`） | CSS × DPR（CDP `scale:1` 只抵消二次缩放） | 想拿单页必须传 `index`，否则默认 stitch 整副 deck（`import-export-routes.ts:1147-1156`）。 |
| deck 整副拼接 | 每页舞台 | 拼接后宽 × (页高×页数)，上限 30,000 px / 320 MiB，超限等比缩（`deck-capture.ts:1456-1460`） | 不适合做封面，适合“整副预览长图”。 |
| `pdf-image` 页面模式 | 视口 1440×1000（`deck-capture.ts:1509-1511`） | 每视口一页 | 长页面按视口分页，不拼接（`:1554-1563`）。 |
| HyperFrames 视频帧 | 组合 `data-width/height` ≤ 8192，fps ≤ 240（`media/index.ts:4048-4058`） | 帧 PNG，再由 FFmpeg 编码 | 需桌面帧渲染器或显式 `HYPERFRAMES_BROWSER_PATH`。 |

- `documented` **关键限制**：没有 `scale` / DPR 参数。输出像素 = CSS 尺寸 × 宿主窗口 DPR（`deck-capture.ts:1566-1569,1674-1682`）。同一份请求在 1x Linux 与 2x macOS 上会得到不同像素尺寸（例如 1920×1080 vs 3840×2160），这对需要固定平台规格（如 1280×720、1080×1080、1200×630）的 AMR 管线是硬伤。
- `documented` 默认封面是 16:10、deck 是 16:9；要方形/竖版必须显式传 `width/height`，且仍受 DPR 影响。
- `documented` 只支持 PNG/JPEG，不支持 WebP；JPEG 质量固定 92（导出）/82（deck）。

### 5.5 无头可用性（关键）

- `documented` `od export` 帮助原文：“Standalone HTML works in a headless daemon; visual formats require the desktop runtime's bundled Chromium.”（`apps/daemon/src/cli.ts:799-801`）。
- `documented` 没有 `desktopSlideRenderer` 时：图片/PDF/PPTX 返回 501，错误文案 “screenshot export is only available in the desktop runtime”（`import-export-routes.ts:1029-1103`）。`desktopArtifactExporter` 只在有桌面时作为旧版回退（`:1029-1096`）。
- `documented` 前端明确按 501 隐藏 PPTX 入口，注释写“headless / container deployments”（`apps/web/src/components/FileViewer.tsx:15824-15832`）。
- `documented` Docker 镜像只装 daemon+web，不装 Electron（`deploy/Dockerfile:1-46`）；Docker 部署用 `OD_API_TOKEN` 做浏览器 basic auth（`QUICKSTART.md:71`）。因此容器部署里 `/export/image` 不可用，只有 `/export/html` 可用。
- `documented` 桌面渲染器通过 sidecar IPC 调 `EXPORT_ARTIFACT` / `RENDER_SLIDES` / `RENDER_FRAMES`（`apps/daemon/src/sidecar/server.ts:132-146`），即必须有运行中的 OpenDesign 桌面进程。
- `unavailable`：本机没有运行 OpenDesign 桌面端，也没有启动 daemon，因此没有实测其真实渲染耗时/输出；上述为源码证据。按任务边界也不应启动整套产品。
- **结论**：OpenDesign 的 HTML→PNG 在“产品内”可用，在“无头/CI/服务器”不可用；该导出功能里唯一无头的产物是自包含 HTML（`/export/html`）。

## 6. 文字密集 thumbnail/cover 可复用性评估

### 6.1 OpenDesign 已经解决的、值得借鉴的点

- `documented` 首屏缩略图是独立模式：不测 `scrollHeight`、不扩窗、不拼接，成本与页面长度无关（`packages/sidecar-proto/src/index.ts:400-406`；`artifact-export.ts:108-116`）。
- `documented` 首屏资源只等与首屏相交的图片，避免长页面的折叠下方资源拖慢封面（`artifact-export.ts:132-138`；`pdf-export.ts:392-406`）。
- `documented` 动画冻结同时处理 CSS transition/animation、`scroll-behavior`、reduced-motion 和无限动画 pause（`static-capture.ts:21-32,160-180`）。
- `documented` 空白帧检测用 BGRA alpha 判断，透明帧重试，避免把“合成器还没出帧”当成成功（`static-capture.ts:182-190`；`artifact-export.ts:141-177`）。
- `documented` 封面冻结把 HTML 依赖图内联成自包含文档，从根上消除“渲染时读到新文件”的竞态（`cover.ts:13-40,336-342`）。
- `documented` 视频首帧用 FFmpeg，且预算/数量都有上限（`video-cover.ts:40-57,86-160`）。

### 6.2 真实限制（对文字密集封面尤其重要）

1. `documented` 像素尺寸不确定：CSS×DPR，无显式 scale（见 §5.4）。要固定输出必须自己在宿主强制 DPR 或后处理缩放；OpenDesign 没有这个旋钮。
2. `documented` 默认比例是 16:10（缩略图）/16:9（deck），不是社媒常见的 1:1、4:5、9:16；导出 API 可显式传宽高，但 chat 封面路径固定 1440×900，没有暴露尺寸旋钮（`cover.ts:366-377`）。
3. `documented` 字体等待只等 `document.fonts.ready`；如果某个 face 已注册但尚未触发加载，可能截到 fallback。OpenDesign 自己的预览烘焙脚本因此做了“先 `fonts.ready` → 强制 `load()` 所有未加载 face → 再 `fonts.ready`”的双 pass，并明确记录“CJK 模板曾烘出 tofu”（`scripts/bake-plugin-previews.mjs:47,560-590`）。产品导出路径没有这层强制加载。
4. `documented` linter 不解析 HTML，不检查文字溢出、安全区、行数、对比度（`lint-artifact.ts:11-13`）；文字密集封面必须另做几何断言。
5. `documented` 封面渲染器单窗口串行、每轮最多 8 张、单张 20 s 外层预算（`cover.ts:83,90,196-200`）；批量生成会排队。
6. `documented` 封面仅对 `kind === 'html'` 的 artifact 生效（`cover.ts:215-231`）；image/video 走不同路径。
7. `documented` 矢量 PDF 在打包运行时丢 CJK 字形，官方已改走栅格 `pdf-image`（`export-cli-routing.ts:1-16`）；如果 AMR 需要中文 PDF，必须用栅格路线或本地 Chromium。
8. `documented` 依赖 daemon 项目/鉴权/DB（§5.2），无法把“一个 HTML 字符串”直接 POST 成 PNG。

### 6.3 对 AMR 的适配结论

- **能力上可行**：`empirically_tested` 同一 Chromium 内核在本地已正确渲染中英混排、长标题换行（§7.2）；OpenDesign 用的是 Electron Chromium，原理上具备同样能力（`INFERENCE`，本次未实跑其桌面渲染器）。
- **工程上不划算**：为了拿一张封面，需要 OpenDesign 桌面进程 + 项目 + SQLite + token + sidecar IPC，且像素尺寸受宿主 DPR 影响；这些都是 AMR 媒体管线不需要的耦合。
- **正确复用方式**：把 OpenDesign 的“等待/冻结/空白检测/首屏裁剪/FFmpeg 首帧”算法移植到自己的 Playwright/Puppeteer worker，HTML/CSS 模板自持，尺寸与 DPR 由管线显式钉死。

## 7. 与本地 HTML+Chromium/FFmpeg 路径对比

### 7.1 本机环境（environment_observed）

| 工具 | 事实 |
| --- | --- |
| Chromium | `/usr/bin/chromium`，`Chromium 155.0.8059.84 Arch Linux` |
| Playwright | `playwright 1.64.0`（fnm 全局），浏览器缓存 `~/.cache/ms-playwright/chromium-1248`、`chromium_headless_shell-1248` |
| Node | fnm 默认 `v24.23.0`（`~/.local/share/fnm/aliases/default/bin`） |
| FFmpeg | `/usr/bin/ffmpeg` |
| 图像工具 | ImageMagick `magick`/`convert`、`rsvg-convert` |
| 中文字体 | Noto Sans CJK（HK/SC 等）已安装（`fc-list :lang=zh`） |
| OD 桌面端 | 未检出安装、未运行（无 desktop entry、无 `~/.config` 下的 OpenDesign 配置目录、进程列表中无 OpenDesign/Electron 应用；仅 1Password 的 Electron 崩溃处理器在跑） |

### 7.2 实测（empirically_tested）

测试文件：`/fast/scratch/ytchan-gen/tmp/odrender/cover.html`（1200×630 深色封面，中英混排、76px 中文标题、26px 副标题、等宽 meta 行）。

| 测试 | 命令要点 | 结果 |
| --- | --- | --- |
| Chromium 1x | `chromium --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=1 --window-size=1200,630 --screenshot=cover.png` | PNG 1200×630，43,909 B |
| Chromium 2x | 同上，`--force-device-scale-factor=2` | PNG 2400×1260，91,883 B |
| 连拍 3 次 | 同一 2x 命令循环 3 次 | 总耗时 0.939 s（≈0.31 s/张，含每次 Chromium 启动） |
| Playwright CLI | `playwright screenshot --viewport-size=1080,1920 --wait-for-timeout=300 … story.png` | PNG 1080×1920，50,342 B，总耗时 0.688 s（含启动与 300 ms 等待） |
| 中文正确性 | 直接查看 `cover.png`；`tesseract -l eng` OCR | 图像肉眼确认“把每一帧都 / 做成可交付的证据 / 文字密集封面…”字形正确；OCR 识别出 `AMR MEDIA`、`EP 014 2026-12-11 trndsttr`。`chi_sim` 语言包未安装，中文逐字 OCR 未做。 |
| 9:16 视口 | Playwright 1080×1920 | 输出精确 1080×1920。注意：测试页 body 固定 1200×630，因此本例只验证“视口尺寸可控”，未验证 9:16 版式自适应（内容仍停在顶部 630 px）。 |

说明：以上只是本地静态 HTML 渲染，不涉及模型生成、外部 API 或密钥。

### 7.3 对比表

| 维度 | OpenDesign Electron 导出 | 本地 headless Chromium + FFmpeg |
| --- | --- | --- |
| 运行依赖 | Electron 41.3.0 桌面进程 + sidecar IPC + daemon + 项目 DB | `chromium`（或 Playwright 自带 chromium）+ Node + FFmpeg |
| 无头可用 | **否**（501；Docker/CI 不可用） | **是** |
| 输出尺寸 | CSS × 宿主 DPR，无 scale 参数；跨机器不一致 | `--force-device-scale-factor` + viewport 精确钉死；实测 1200×630 / 2400×1260 / 1080×1920 |
| 速度 | `unavailable`（未跑）；代码预算：缩略图 8 s、封面 20 s、IPC 600 s | 实测 ≈0.31 s/张（1200×630、2x、3 连拍均值）、0.69 s/张（1080×1920 含启动） |
| 批量 | 单窗口串行，封面 8/轮 | 可多进程/常驻浏览器并发；无配额 |
| 格式 | PNG/JPEG（JPEG 92/82） | Chromium PNG；JPEG 可用 CDP/ImageMagick 转码 |
| 状态要求 | project + workspace 文件 + Bearer/workspace 授权 + baseHref | 仅文件系统 |
| 中文字体 | 等 `fonts.ready`，不强制加载未加载 face；有 tofu 风险 | 可显式 `document.fonts.load()` + `fonts.ready`，并安装 Noto CJK |
| 版面校验 | 无溢出/对比度检查 | 需自建；但可自由注入 JS 断言 |
| 维护 | 跟 upstream 版本、Electron、sidecar 协议绑定 | 自持一个 ~200 行 worker；Chromium 升级可控 |
| 许可 | Apache-2.0（可移植代码） | 同左；模板/设计系统另算 |

### 7.4 值得移植的具体部件（Apache-2.0）

下表代码位置为 `documented`；“用途”列是移植建议：

| 部件 | 来源 | 用途 |
| --- | --- | --- |
| `THUMBNAIL_VIEWPORT` 1440×900、5 s/8 s 预算、2 次空白重试 | `apps/desktop/src/main/artifact-export.ts:37,44,51,117-181` | 封面默认参数与失败语义 |
| `FROZEN_MOTION_CSS` / `STATIC_CAPTURE_CSS` / reduced-motion | `apps/desktop/src/main/static-capture.ts:21-32,160-180` | 冻结动画、隐藏光标/光标闪烁 |
| `bgraBitmapHasPaint` 空白判定 | `apps/desktop/src/main/static-capture.ts:182-190` | 透明帧重试 |
| `waitForPrintableContent` 的 fonts/images/CSS-bg + deadline | `apps/desktop/src/main/pdf-export.ts:378-475` | 资源等待 |
| 字体双 pass 强制加载 | `scripts/bake-plugin-previews.mjs:560-590` | CJK 防 tofu |
| 页面/拼接高度与 RAM 上限 | `apps/desktop/src/main/deck-capture.ts:1456-1460,1509-1514`；`artifact-export.ts:29` | 防止巨型输出 |
| FFmpeg 首帧/指定时间抽帧 | `apps/daemon/src/chat-artifacts/video-cover.ts:40-57,86-160` | 视频封面 |
| 自包含 HTML 打包限制 | `apps/daemon/src/artifacts/standalone-html.ts:6-15` | 若需离线 HTML 交付 |
| 免解析 linter 规则 | `apps/daemon/src/lint-artifact.ts:120-520` | 文字填充/假指标/配色俗套的静态门禁 |

移植要求：保留 Apache-2.0 许可与 NOTICE/归属；不要复制带独立许可的模板 CSS 时不看其许可证（`html-ppt` 是 MIT，image-templates 是 CC-BY-4.0，design-systems 多数未声明）。

## 8. adopt / optional / reject 明细

### adopt

1. `adopt` 本地 headless Chromium 渲染 worker（Playwright/Puppeteer），尺寸通过 viewport + `deviceScaleFactor` 显式固定；FFmpeg 负责视频首帧/编码。
2. `adopt` 上文 §7.4 的冻结/等待/空白检测/首帧算法（按 Apache-2.0 归属）。
3. `adopt` 自有 HTML 模板 + 自有 token；每张封面渲染前用 JS 断言检测文字溢出、安全区、最小字号。

### optional

1. `optional` `html-ppt` 的 16:9 版式与 `magazine-poster` 的文字层级作为 CSS 参考（遵守 MIT/来源标注）。
2. `optional` `design-systems` 的中性包（如 `default`）作为 token 起点；品牌包需 `operator_required` 法务确认。
3. `optional` `od lint` 的 P0/P1 规则移植为渲染前门禁（它不替代几何校验）。
4. `optional` OpenDesign `standalone-html` 打包器，若需要把封面 HTML 作为单文件归档（限制见 §4.2）。
5. `optional` 在运营者工作站运行 OpenDesign 桌面端、用 `od export --format image` 生成封面（`operator_required`，且无法进 CI）。

### reject

1. `reject` 把 `/export/image`、`/export/pdf-image`、`/export/pptx` 当无头服务调用：无桌面即 501。
2. `reject` 用 design-templates / design-systems / plugins 作为渲染引擎：它们只提供提示词、HTML 预览和 token，不产出 PNG。
3. `reject` 用 OpenDesign 的 chat-artifact 封面系统作为外部 API：与 run/DB/消息强绑定。
4. `reject` 依赖 OpenDesign 的 DPR 行为做固定尺寸交付：尺寸随宿主变化。
5. `reject` 用生图模型（image-poster/image-templates）做文字密集封面主路径：文字排版不可控（`INFERENCE`，但模板自身也要求“in-frame text 需用户明确要求”，`design-templates/image-poster/SKILL.md` Hard rules）。

## 9. 未决与 operator_required

1. `operator_required` design-systems 品牌包的许可/商标：152/152 个 manifest 无 `license` 字段，`source.origin` 只是 “OpenDesign curated bundled fixture”；商用前需逐包确认。
2. `operator_required` 是否允许在 CI/服务器安装 Chromium/Playwright 浏览器（体积、供应链政策）；本机已有 `/usr/bin/chromium`，但生产镜像是否预装需定。
3. `operator_required` 是否接受“本地渲染 + 后处理缩放”替代“原生固定像素”：Chromium 的 `deviceScaleFactor` 已能精确出图，但需要管线明确 DPR 策略（1x/2x）。
4. `operator_required` 若坚持走 OpenDesign 桌面导出，需确认桌面端授权、能否无人值守运行（Xvfb/显示服务器）、以及每轮 8 张封面的批量上限是否可接受。
5. `unavailable` OpenDesign 桌面渲染的真实延迟、失败率、CJK 字形在 1x/2x 下的实际表现：本次未启动产品，无法实测。

## 10. 证据索引

### 关键源码

- 导出路由：`apps/daemon/src/import-export-routes.ts:1454-1640`；501 分支 `:1029-1103`；image 的 index/stitch `:1147-1156`。
- 导出 CLI 路由：`apps/daemon/src/export-cli-routing.ts:1-16`；CLI 帮助/请求 `apps/daemon/src/cli.ts:795-801,850-905`。
- 导出契约：`packages/contracts/src/api/export.ts:10-50`。
- Electron 导出器：`apps/desktop/src/main/artifact-export.ts:29,37,44,51,79-80,84-104,117-181,240-278`。
- deck 渲染器：`apps/desktop/src/main/deck-capture.ts:137-150,238-260,300-330,345-420,442-486,1456-1514,1528-1572,1674-1682`。
- 等待/冻结/空白：`apps/desktop/src/main/pdf-export.ts:331,378-475`；`apps/desktop/src/main/static-capture.ts:21-32,160-190`。
- 封面冻结/预算：`apps/daemon/src/chat-artifacts/cover.ts:13-40,83,90,181,196-200,215-241,336-342`。
- 视频首帧：`apps/daemon/src/chat-artifacts/video-cover.ts:40-57,86-160`；配额 `apps/daemon/src/chat-artifacts/quota.ts:23-26`。
- HyperFrames：`apps/daemon/src/media/index.ts:3885-3899,3963-4035,4038-4058`。
- design-templates：`design-templates/AGENTS.md:3-7,17-30`；`apps/daemon/src/routes/static-resource.ts:548-570,900-955`。
- design-systems：`design-systems/README.md:3-20,62-90`；`apps/daemon/src/design-systems/index.ts:556-585,1920-1940`；`apps/daemon/src/routes/design-systems.ts:708-775`。
- plugins/artifacts：`plugins/README.md:5-12`；`plugins/spec/SPEC.md:88-112`；`apps/daemon/src/lint-artifact.ts:1-18,120-520`；`apps/daemon/src/artifacts/deliverable-syntax.ts:38-42`；`apps/daemon/src/routes/project/index.ts:5906-5955`。
- 预览烘焙（OD 自己的 headless 先例）：`scripts/bake-plugin-previews.mjs:9-33,79-90,150-158,560-590,689-690`。
- 部署限制：`deploy/Dockerfile:1-46`；`apps/web/src/components/FileViewer.tsx:15824-15832`；`QUICKSTART.md:71`。

### 本机证据

- 渲染输入：`/fast/scratch/ytchan-gen/tmp/odrender/cover.html`
- 输出：`cover.png`（1200×630，43,909 B）、`cover2x.png`（2400×1260，91,883 B）、`story.png`（1080×1920，50,342 B）
- 命令与耗时见 §7.2。

### 未覆盖

- `unavailable` 未实测 OpenDesign 桌面端完整导出（未检出安装、未启动）。
- `unavailable` 未逐包审计 152 个 design-systems 的来源/许可。
- `unavailable` 未做中文 OCR（`chi_sim` 未安装），中文正确性以肉眼查看 PNG + 字体安装事实为准。
- `unavailable` 未评估 OpenDesign 前端 Download 菜单的客户端 canvas 导出路径（与服务器管线无关）。
