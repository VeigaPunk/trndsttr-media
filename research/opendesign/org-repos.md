# nexu-io 组织仓库清单与 AMR 媒体生成相关性侦察

- 工作树：`/home/vgpnk/Projects/worktrees/ytchan-gen-recon`
- 目标文件：`research/opendesign/org-repos.md`
- 访问窗口：2026-12-11T22:23Z ~ 2026-12-11T22:30Z（UTC；枚举在 22:23–22:25Z，补充核对至 22:30Z）
- 枚举对象：GitHub 组织 `nexu-io`（官方组织页 <https://github.com/nexu-io>）
- 结论先行：**公开可见仓库共 26 个**；与 AMR 媒体生成最直接相关的是 `open-design`（adopt），其次是 `openmotion`、`html-video`、`opengame`、`motion-anything`、`od-platform`、`open-design-agent-plugins`（optional）。**没有公开的视频发布仓库**（基于本次 26 个公开仓库的 API/README 描述）；本次枚举中平台发布适配器最集中的是 `opengame`，面向游戏平台而非视频平台。**没有公开的 Vela/模型路由源码仓库**：`nexu-io/vela` 返回 404，Vela 以 npm 包 `@powerformer/vela-cli`（UNLICENSED）二进制形式分发。

---

> **Lead 补证**：本报告的“adopt open-design”是采用其公开源码/证据，不是要求运行 daemon。官方 <https://open-design.ai/help/cloud-api/> 另行公开 `https://amr-link.open-design.ai/api/v1/media/*`（`documented`），lead 已完成图像生成与参考上传 live probe（`empirically_tested`）；trndsttr 应优先 direct native AMR HTTP。daemon `/api/amr/models` 是聊天/理解模型目录，不是图像/视频生成目录（`environment_observed`）；媒体生成参数以 native `GET /api/v1/media/models?expand=schema` 为准。

## 0. POSTURE 词表与本文用法

| 标签 | 含义 | 本文中的典型来源 |
| --- | --- | --- |
| `documented` | 官方文档、官方 API 元数据、仓库内源码/README 可直接读出的事实 | GitHub REST API 返回值、README、源码行 |
| `environment_observed` | 在本机环境实际观察到的现象（非官方声明） | 本机文件系统、已存在的只读 checkout |
| `empirically_tested` | 实际执行命令并得到结果 | 本次未做构建/生成/发布实测；无此类事实断言（只读 API/HTTP 查询归入 `documented` 的观测） |
| `unavailable` | 官方来源存在但当前不可访问，或数据不存在 | 仓库 404、私有仓库不可见 |
| `operator_required` | 需要操作者授权、登录、付费或提供私有访问才能继续 | 私有 Vela 源码、AMR 凭据、私有仓库清单 |

约定：

- GitHub API 的 `pushed_at`、`updated_at`、`published_at` 均为 UTC；本文统一按 UTC 写。
- 表格中的“裁决”是本报告基于官方数据的**分析**，不是 nexu-io 或 OpenDesign 的官方声明。
- 未运行任何 live generation、未构建仓库、未 clone、未读取任何密钥。

---

## 1. 枚举口径、分页与覆盖范围

### 1.1 实际使用的官方端点

```text
GET https://api.github.com/orgs/nexu-io
GET https://api.github.com/orgs/nexu-io/repos?per_page=100&page=1
GET https://api.github.com/orgs/nexu-io/repos?per_page=100&page=2
GET https://api.github.com/orgs/nexu-io/repos?per_page=100&type=all
GET https://api.github.com/search/repositories?q=org%3Anexu-io&per_page=100
```

`gh api` 使用本机已登录的 GitHub 账号（账号名不在此展开，未读取或输出 token）。所有请求均为只读。

### 1.2 分页与计数结果（`documented`，均为 2026-12-11T22:23Z 左右）

| 查询 | 结果 |
| --- | --- |
| `GET /orgs/nexu-io` | `public_repos = 26`；`created_at = 2026-02-24T11:02:54Z`；`updated_at = 2026-08-17T09:51:59Z`；`blog = https://open-design.ai`；`followers = 2262` |
| `GET /orgs/nexu-io/repos?per_page=100&page=1` | 26 条 |
| `GET /orgs/nexu-io/repos?per_page=100&page=2` | 0 条 |
| `GET /orgs/nexu-io/repos?per_page=100&type=all` | 26 条 |
| `GET /search/repositories?q=org%3Anexu-io` | `total_count = 26` |

因此本次公开仓库清单在“每页 100、第 1 页”内完整返回，**没有因分页截断**；第 2 页为空，搜索 API 的总数也一致为 26。

### 1.3 枚举范围的边界

- 上述 26 个是**公开仓库**。`GET /orgs/nexu-io` 返回的 `total_private_repos` 为 `null`（`documented`），说明当前凭据看不到私有仓库统计；`GET /orgs/nexu-io/members/<本机账号>` 返回 **404**（`documented`），说明本机账号不是该组织的公开成员。若组织存在私有/内部仓库，本清单无法枚举，属于 `unavailable`；需要组织成员权限才能补齐，属于 `operator_required`。
- 组织页与 API 一致：26 个公开仓库；未发现 GitHub 组织层面额外暴露的仓库入口。
- 本报告不把 “仓库被 README 引用” 当作 “仓库存在”：第 7 节单列了引用但公开 API 不可见的名字。

---

## 2. 全量仓库清单（26/26）

### 2.1 裁决定义

- **adopt**：本轮 AMR 媒体生成阶段应直接以其为接口/模型目录/行为的事实来源，或直接纳入对接基线。
- **optional**：有可复用能力或证据价值，但非本轮必需，或需满足条件（实验性、平台不匹配、体量过大、仅作参考实现）。
- **reject**：与媒体生成、发布、渲染、模型路由无直接关系，或仅为组织/营销/贡献流程。

> 表中的“用途”来自仓库描述、README 或源码；“最近可见状态”来自 GitHub API；裁决是分析结论。

| # | 仓库 | 用途（官方数据归纳） | 最近可见状态（UTC） | POSTURE | 裁决 | 理由 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | [open-design](https://github.com/nexu-io/open-design) | OpenDesign 主仓：本地优先的协作式 AI 设计工作区；daemon 暴露 AMR、媒体模型目录、媒体生成、导出等 HTTP 路由 | `pushed_at 2026-12-11T18:15:26Z`；Release `open-design-v0.27.4`（2026-12-09T12:30:01Z）；Apache-2.0；约 111,965 stars | `documented` | **adopt** | 本次抽读中，`open-design` 直接暴露 `/api/amr/models`、`/api/media/models`、`/api/media/providers/vela/models`、`/api/tools/media/generate`；其余仓库未见等价路由（未逐仓全文检索）。是 AMR 媒体接口与模型目录的第一手公开来源。见 3.1 |
| 2 | [openmotion](https://github.com/nexu-io/openmotion) | 全栈 agentic 视频工作室：参考视频重制、HTML/CSS 时间线、MP4 导出；Model Gateway 接图/视频/音乐/语音 | `pushed_at 2026-12-11T10:04:22Z`；Release `v0.2.1`（2026-11-21T10:30:45Z）；另有测试 tag `v0.6.8-test.21`；Apache-2.0；约 19,639 stars | `documented` | **optional** | 有成熟的 Model Gateway、Chromium+FFmpeg 渲染与 export verifier，可作参考实现；但其默认接入是 Cloud MCP/Studio，且发布仅“手动上传”，与本项目 no-MCP、FFmpeg-first 的姿势需裁剪。见 3.2 |
| 3 | [html-video](https://github.com/nexu-io/html-video) | HTML→MP4 的编程式视频 meta-layer；HyperFrames 引擎已接线，Remotion/Motion Canvas/Manim 为路线图 | `pushed_at 2026-11-17T06:20:16Z`；无 Release、无 tag；Apache-2.0；约 5,020 stars | `documented` | **optional** | 若 AMR 阶段需要“HTML/CSS 动画 → 本地 MP4”，其 adapter 契约（`render(input, ctx)`）和 headless Chromium+ffmpeg 链路有参考价值；否则不是模型生成层。见 3.3 |
| 4 | [opengame](https://github.com/nexu-io/opengame) | Super Game Agent：游戏生成、试玩、打包与多平台发布；内置多模态 Model Gateway | `pushed_at 2026-12-11T17:26:49Z`；无 Release、无 tag；Apache-2.0；约 6,703 stars | `documented` | **optional** | 公开仓库中平台发布适配器最集中的仓库，但目标是 TapTap/微信/抖音/QQ/小红书/Telegram/itch.io 等**游戏平台**及 9 个广告网络，不是视频发布；其 `gateway/catalog.ts` 的模型清单可作旁证。见 3.4 |
| 5 | [motion-anything](https://github.com/nexu-io/motion-anything) | 本地优先的 chat-native 动效引擎；403 个 motion recipes，导出 JSON/CSS/React/Lottie/MP4/GIF | `pushed_at 2026-11-17T06:21:31Z`；Release `v0.1.0`（2026-07-06T14:59:04Z）；Apache-2.0；约 1,177 stars | `documented` | **optional** | 动效素材/recipe 与 WebCodecs MP4 导出可参考；不含媒体模型路由、不含平台发布。见 3.5 |
| 6 | [codex-slides](https://github.com/nexu-io/codex-slides) | Codex 内的 AI 幻灯片工作室：image-native 页面、并行渲染、导出 PPTX/PDF | `pushed_at 2026-07-21T08:59:12Z`；Release `v0.2.1`（2026-07-13T08:06:38Z）；MIT；约 1,015 stars | `documented` | **reject** | 产物是演示文稿，不是视频/媒体流水线；其 image-native 渲染与导出对视频生成无直接复用价值。见 3.5 |
| 7 | [od-platform](https://github.com/nexu-io/od-platform) | **实验性** OpenDesign 平台试点：shell、contracts、shell SDK、gateway、部署配置，供 openX 产品应用挂载 | `pushed_at 2026-12-11T15:55:04Z`；tag `v0.1.0-alpha.2`；Apache-2.0；约 1 star | `documented` | **optional** | README 明确“不是官方入口、API 会变”；gateway/contracts 可作为平台边界参考，但不能作为稳定媒体接口。见 3.6 |
| 8 | [od-harness](https://github.com/nexu-io/od-harness) | 共享 OpenDesign lint 规则（Oxlint）、presets、文件大小预算、baseline ratchet、可复用 CI gates | `pushed_at 2026-12-10T06:16:56Z`；tags `v2`、`v1`、`v0.7.0-alpha.2`；npm `@opendesignai/harness` 的 `alpha` dist-tag 为 `0.7.0-alpha.2`；Apache-2.0 | `documented` | **reject** | 纯工程治理/CI 工具，与媒体生成、发布、渲染无关。见 3.6 |
| 9 | [open-design-agent-plugins](https://github.com/nexu-io/open-design-agent-plugins) | OpenDesign 的 Codex 插件分发仓（无 MCP server）：Codex → 本地 open-design MCP → daemon → bundled Vela CLI → 远端 Vela/AMR | `pushed_at 2026-08-24T03:00:15Z`；无 Release/tag；Apache-2.0；插件版本 `0.5.3` | `documented` | **optional** | 是 AMR 登录/Cloud 默认流程（`agent: "amr"`）的公开证据；但本项目的 HTTP/API 对接不需要引入 MCP 插件链。见 3.6 |
| 10 | [design](https://github.com/nexu-io/design) | Nexu 的 React/TypeScript UI 组件库、design tokens、Storybook、Electron demo | `pushed_at 2026-04-30T12:39:44Z`；tag `prototype-v1`；无 SPDX license；约 14 stars | `documented` | **reject** | UI 组件与设计 token，不是媒体生成/路由/发布。 |
| 11 | [nexu](https://github.com/nexu-io/nexu) | OpenClaw 桌面客户端，把 Agent 接到微信/飞书/Slack/Discord；BYOK、本地优先 | **`archived = true`**；`pushed_at 2026-04-26T13:40:30Z`；Release `v0.1.12`（2026-04-13T23:11:25Z）；MIT；约 3,297 stars | `documented` | **reject** | 已归档的 IM 客户端；与 AMR 媒体生成无关。 |
| 12 | [nexu-site](https://github.com/nexu-io/nexu-site) | Astro landing 站点：package 名为 `nexu-landing-local`，页面标题为 `Fleet`（仓库无 README） | `pushed_at 2026-04-27T12:29:11Z`；无 Release/tag；无 license；约 2 stars | `documented` | **reject** | 站点代码，不是媒体能力。 |
| 13 | [monet](https://github.com/nexu-io/monet) | Electron-first 本地 AI agent 桌面脚手架：Electron + Next.js 静态导出 + Hono controller + SQLite/Drizzle | `pushed_at 2026-04-29T07:54:50Z`；无 Release/tag；无 SPDX license；约 1 star | `documented` | **reject** | 早期脚手架，`agent-core`/`providers`/`tools` 仍为预留边界；无媒体生成实现。 |
| 14 | [agentic-design](https://github.com/nexu-io/agentic-design) | 早期 Open Design 的 landing/docs 仓库（README 自述为 chat-native agentic design workspace） | `pushed_at 2026-04-29T06:41:32Z`；无 Release/tag；MIT；仅约 14 KB | `documented` | **reject** | 已被 `open-design` 取代的历史/说明仓；无实现可复用。 |
| 15 | [looper](https://github.com/nexu-io/looper) | 自主 AI 开发团队：planner → reviewer ↔ fixer → worker，在 GitHub/Forgejo 上循环产出 PR | `pushed_at 2026-12-05T13:58:52Z`；tags `v0.17.4`、`v0.17.3`、`v0.17.2`；MIT；约 160 stars | `documented` | **reject** | 开发流程自动化，不是媒体流水线。 |
| 16 | [harness-engineering-guide](https://github.com/nexu-io/harness-engineering-guide) | Harness Engineering 的开放指南：概念、教程、论文、工具 | `pushed_at 2026-04-19T12:30:39Z`；无 Release/tag；MIT；约 727 stars | `documented` | **reject** | 文档站，与媒体生成/发布无关。 |
| 17 | [auto-github-contributor](https://github.com/nexu-io/auto-github-contributor) | Claude Code skill + slash command：发现 OSS 快速贡献点、TDD 修复、开 PR | `pushed_at 2026-04-24T12:49:31Z`；无 Release/tag；MIT；约 139 stars | `documented` | **reject** | 贡献流程自动化。 |
| 18 | [od-contribute](https://github.com/nexu-io/od-contribute) | Open Design 一键贡献 skill，面向非程序员开 PR/issue | `pushed_at 2026-05-29T06:31:48Z`；无 Release/tag；Apache-2.0；约 3 stars | `documented` | **reject** | 贡献流程。 |
| 19 | [open-design-contributor-card](https://github.com/nexu-io/open-design-contributor-card) | Cloudflare Worker + D1 + R2：贡献者评分、等级、卡片资产与评论 | `pushed_at 2026-06-13T14:26:40Z`；无 Release/tag；无 SPDX license；约 2 stars | `documented` | **reject** | 社区运营基础设施。 |
| 20 | [open-design-bot-sandbox](https://github.com/nexu-io/open-design-bot-sandbox) | 贡献者识别 bot 的内部测试沙盒 | **`archived = true`**；`pushed_at 2026-06-10T09:57:32Z`；无 Release/tag；约 5 stars | `documented` | **reject** | 已归档的内部测试仓。 |
| 21 | [.github](https://github.com/nexu-io/.github) | 组织级 profile README（`profile/README.md`），展示 OpenDesign/OpenGame/OpenMotion 等 | `pushed_at 2026-12-11T07:40:42Z`；无 Release/tag；约 3 stars | `documented` | **reject** | 组织展示仓，无产品能力。 |
| 22 | [awesome-nano-banana-3-prompts](https://github.com/nexu-io/awesome-nano-banana-3-prompts) | Nano Banana 3 图像提示词库：113 个模板、10 项能力，声称同步 banana3.live 的 34,000+ prompts | `pushed_at 2026-12-06T13:06:26Z`；无 Release/tag；license 为 `NOASSERTION`；约 13 stars | `documented` | **optional** | 如果 AMR/媒体阶段要生成图像，可作 prompt 参考；但不含模型调用或渲染代码。 |
| 23 | [banana3-live](https://github.com/nexu-io/banana3-live) | banana3.live 的 Astro 提示词画廊/SEO 站（无 README） | `pushed_at 2026-12-05T09:42:49Z`；无 Release/tag；无 SPDX license；约 0 stars | `documented` | **reject** | 站点前端，不是媒体生成服务。 |
| 24 | [feishu-cli](https://github.com/nexu-io/feishu-cli) | “Free feishu-cli for nexu desktop skills” | `pushed_at 2026-03-13T17:00:50Z`；无 Release/tag；无 SPDX license；仓库仅含 `README.md`（约 0 KB） | `documented` | **reject** | 空壳/占位仓库，无实现。 |
| 25 | [roast-skill](https://github.com/nexu-io/roast-skill) | AI 锐评生成器 skill：输入推特链接/公开数据，输出 8 维度锐评报告 | `pushed_at 2026-04-09T15:57:16Z`；无 Release/tag；MIT；约 9 stars | `documented` | **reject** | 娱乐/内容生成 skill，与媒体流水线无关。 |
| 26 | [sbti-skill](https://github.com/nexu-io/sbti-skill) | SBTI 赛博人格测试 skill（30 题、27 种人格） | `pushed_at 2026-04-10T08:08:37Z`；无 Release/tag；MIT；约 33 stars | `documented` | **reject** | 娱乐 skill。 |

**计数**：adopt 1、optional 7、reject 18，合计 26。

---

## 3. 重点仓库细读

### 3.1 `open-design`：AMR/媒体路由的第一手公开来源（adopt）

官方仓库：<https://github.com/nexu-io/open-design>；本机只读源码：`/fast/scratch/opendesign/open-design`。

**为什么它最相关**

1. daemon 直接暴露 AMR 模型目录：
   - `apps/daemon/src/routes/vela.ts:1218` 定义 `GET /api/amr/models`（`documented`）。
   - 路由表中的对应行：`/fast/scratch/opendesign/od-routes.tsv:3`（`GET /api/amr/models` → `routes/vela.ts:1218`）。
2. 媒体模型目录与 Vela 媒体目录：
   - `apps/daemon/src/routes/media.ts:691` `GET /api/media/models`；
   - `apps/daemon/src/routes/media.ts:724` `GET /api/media/providers/vela/models`；
   - `apps/daemon/src/routes/media.ts:757` `GET /api/media/providers/aihubmix/models`；
   - `apps/daemon/src/routes/media.ts:810` / `:821` `GET|PUT /api/media/config`；
   - `apps/daemon/src/routes/media.ts:833` `GET /api/media/providers/elevenlabs/voices`；
   - `apps/daemon/src/routes/media.ts:1317` `POST /api/projects/:id/media/generate`；
   - `apps/daemon/src/routes/media.ts:1362` `POST /api/tools/media/generate`（`documented`，行号取自源码与 `od-routes.tsv`）。
3. 图像/视频能力在 README 中明确列出：
   - `README.md:208` “Images — `gpt-image-2`, ImageRouter, custom API”；
   - `README.md:222-224` “Video & HyperFrames”，并点名 **Seedance 2.0**、**Veo 3 / Sora 2 / Kling 2**、**Suno v5 / Lyria 2**（`documented`）。
4. 文档承认“模型路由应在外层”：
   - `docs/external-media-orchestration.md:8-9`：外部服务拥有 caller auth、admission、templates、fanout、retries、accounting、webhooks、**provider credentials、budgets、model routing、provider rate limits**；
   - 同文件 `:13-16`：`mediaExecution` 只控制 OpenDesign 自有媒体生成，覆盖 token-gated `/api/tools/media/generate` 等；
   - 同文件 `:25`：“OpenDesign should not grow a generic provider router...”（`documented`）。
5. 早期 spec 的“非目标”与现状并存：
   - `docs/spec.md:111-113` 写有 “We do not ship a model router.”（`documented`）。这与当前 daemon 暴露 AMR/Vela 媒体目录并不矛盾到“router”一词的全部含义，但说明 OpenDesign 官方并不承诺做一个通用模型路由器；媒体路由/目录是对接面，不是通用路由产品。

**可采纳面**

- 把 `open-design` 当作 **HTTP 契约与模型目录事实源**：`/api/amr/models`、`/api/media/models`、`/api/media/providers/vela/models`、`/api/tools/media/generate`。
- 不引入其 Electron/Next.js/MCP/agent runtime；只取接口与模型元数据。
- 许可证：Apache-2.0（API 返回 `.license.spdx_id = Apache-2.0`，`documented`）。

**风险/限制**

- 仓库体量：API `size = 3,663,662`（KB，约 3.5 GiB 量级，含历史/LFS 资产）；不适合整仓 vendor。
- 官方 README 明确 Linux 无预构建产物：`README.md:266` “No prebuilt Linux artifact is currently published... tracked in #4368”（`documented`）。
- `/api/*` 是本地 daemon 接口，不是公开 SaaS 的稳定 OpenAPI；跨版本行为需实测。
- 当前仓库最新的公开 Release 为 `open-design-v0.27.4`（2026-12-09T12:30:01Z，6 个 asset），而 `pushed_at` 是 2026-12-11T18:15:26Z（`documented`）。

### 3.2 `openmotion`：视频生成/渲染的参考实现（optional）

官方仓库：<https://github.com/nexu-io/openmotion>；README 快照：`/fast/scratch/ytchan-gen/readmes/openmotion.md`（raw 抓取，`documented`；下文 README 行号均指该快照）。

**能力**

- `openmotion.md:42`：参考视频拆解、用 HTML/CSS 重建镜头、Studio 编辑、同项目导出 MP4。
- `openmotion.md:45`：图像/视频/音乐/语音分别点名 **GPT Image 2.6**、**Seedance 2.5**、**Suno**、**Eleven v4**。
- `openmotion.md:443`：BYOK，Studio 的 **Model Gateway** 负责图像/视频/音乐/语音生成；`openmotion.md:445` 列出 fal.ai 目录中的 GPT Image 2.6、Nano Banana 2.1、FLUX.3、Seedance 2.5、Kling 4.0、Wan 3.0、Eleven v4。
- `openmotion.md:673`：`Selected project version -> HTML render engine + Chromium -> FFmpeg / FFprobe`。
- `openmotion.md:702` / `:715` / `:718`：渲染与媒体依赖 Chromium/Puppeteer/FFmpeg/FFprobe；Gateway 设计文档 `docs/product/media-generation-design.md`；导出校验器 `scripts/verify-export.ts`。
- `openmotion.md:731`：**导出 MP4 后手动上传**（“export an MP4 for manual upload”）——没有平台发布 API（`documented`）。

**为什么是 optional 而非 adopt**

- 默认连接是 **Cloud MCP**（`openmotion.md:80`，OAuth 2.1；本地源码安装为 legacy/optional，`openmotion.md:90-100`），与本项目“No MCP、直接 CLI/官方 HTTP API”的姿势冲突。
- 全栈 Studio 体量大（API `size ≈ 1,005,340` KB），复用成本高；但其 **Gateway/provider adapter**、**export verifier**、**媒体资产版本模型** 值得按需阅读。
- Release `v0.2.1`（2026-11-21）与 `pushed_at 2026-12-11` 说明仍在快速迭代（`documented`）。

### 3.3 `html-video`：HTML→MP4 渲染层（optional）

官方仓库：<https://github.com/nexu-io/html-video>；README 快照：`/fast/scratch/ytchan-gen/readmes/html-video.md`（下文行号均指该快照）。

- `html-video.md:74-75`：引擎表明确 **Hyperframes 已 shipped**（默认引擎，headless Chromium + ffmpeg），**Remotion 仅 planned**。
- `html-video.md:81`：统一 adapter 契约 `render(input, ctx)`；新增引擎即被所有模板/agent 复用。
- `html-video.md:85`：状态声明“pluggable-engine 架构就位，Hyperframes 已接线并能渲染真实 MP4”；Remotion/Motion Canvas/Manim 适配器未建。
- `html-video.md:94`：本地 MP4、无云渲染、无 per-clip fee；`html-video.md:100` Apache-2.0。
- `html-video.md:124-128`：Hyperframes 逐帧录制 → webm → ffmpeg libx264 → concat；可选 MiniMax 音乐+旁白。
- `html-video.md:168`：需要 Playwright Chromium 或系统 Chromium。

**相关性**：如果 AMR 的输出形态包含“HTML 动画/数据卡片/模板化短视频”，这是公开仓库中最贴近的本地渲染链路；否则它只是渲染器，不是模型生成或发布。无 Release/tag，最后 push 2026-11-17（`documented`）。

### 3.4 `opengame`：发布适配器最多，但面向游戏（optional）

官方仓库：<https://github.com/nexu-io/opengame>；本机只读：`/home/vgpnk/Projects/opengame`。

> 行号基准：README 引用基于访问时抓取的 `main` 快照 `/fast/scratch/ytchan-gen/readmes/opengame.md`（525 行）。本机 checkout 的 README 在侦察期间已变为 526 行（`diff` 确认不同），因此本节不复用本机 checkout 的 README 行号；`gateway/*.ts` 的行号仍取自本机 checkout。

- `/fast/scratch/ytchan-gen/readmes/opengame.md:37`：发布到 **9 个游戏平台**（TapTap、CrazyGames、WeChat/Douyin/QQ Mini Games、Xiaohongshu、Telegram、itch.io），并为 **9 个广告网络** 导出 9:16 playable ads。
- `/fast/scratch/ytchan-gen/readmes/opengame.md:282`：**Model Gateway** 把多模态生成接入游戏项目；`/fast/scratch/ytchan-gen/readmes/opengame.md:306` 指向 `gateway/catalog.ts` 与 `docs/model-gateway.md`。
- `/fast/scratch/ytchan-gen/readmes/opengame.md:322-330`：发布面板逐项列出 TapTap（官方 `@taptap/cli`，登录链接、建游戏、H5 zip、图标/宣传图/截图）、微信小游戏、CrazyGames、小红书、抖音互动空间、抖音小游戏、QQ 小游戏、itch.io、Telegram。
- `/fast/scratch/ytchan-gen/readmes/opengame.md:432`：`gateway/service.ts`、`gateway/catalog.ts`、`docs/assets.md` 是 Multimodal Gateway 的源码/文档入口。
- `gateway/catalog.ts:11-27` 的内置模型清单（`documented`）：Codex Image、Nano Banana 2、**Seedance 2.0**、**Suno v4**、FLUX Schnell、Wan 2.2、Kokoro、ElevenLabs SFX v2、ElevenLabs Voice、BytePlus Voice、ElevenLabs Music。
- 发布实现文件（本机 checkout，`environment_observed`）：`gateway/game-publish-bundler.ts`、`gateway/web-publish.ts`、`gateway/web-publish-ops.ts`、`gateway/web-publish-bundle.ts`、`gateway/wechat-minigame.ts`、`gateway/wechat-ci-worker.ts`。
- 无 GitHub Release/tag；`pushed_at 2026-12-11T17:26:49Z`；Apache-2.0（`documented`）。

**结论**：它证明 nexu-io 具备“打包 + 平台预检 + 登录/上传”的发布工程模式，但平台是游戏/广告，不是 YouTube/TikTok 等视频平台；对 trndsttr-media 只能借鉴“发布状态机/预检/证据”思路，不能直接复用平台适配器。

### 3.5 `motion-anything` 与 `codex-slides`

**`motion-anything`**（<https://github.com/nexu-io/motion-anything>，Apache-2.0，Release `v0.1.0` 2026-07-06）：

- `motion-anything.md:5`：本地优先、chat-native 动效引擎；403 recipes；导出 JSON/CSS/React/Lottie/MP4/GIF/portable skills。
- `motion-anything.md:138`：视频编辑器使用 in-browser WebCodecs 导出 MP4；`motion-anything.md:249-251` 明确各产物格式；`motion-anything.md:262` `app/video/` 是 canvas compositor。
- 不含模型供应商路由，也不含平台发布；对“动效素材/导出格式”有参考价值（`documented`；快照 `/fast/scratch/ytchan-gen/readmes/motion-anything.md`）。

**`codex-slides`**（<https://github.com/nexu-io/codex-slides>，MIT，Release `v0.2.1` 2026-07-13）：

- `codex-slides.md:13-14`：幻灯片并行渲染，产出 PPTX/PDF；
- `codex-slides.md:116-118`：image-native，PPTX 内是整页图片而非可编辑形状；
- `codex-slides.md:152`：导出 PDF/PPTX（快照 `/fast/scratch/ytchan-gen/readmes/codex-slides.md`）。
- 与视频/媒体生成管线无关，故 reject（`documented`）。

### 3.6 `od-platform`、`od-harness`、`open-design-agent-plugins`、`design`

- **`od-platform`**（<https://github.com/nexu-io/od-platform>）：README 顶部 `[!WARNING]` 明确“Experimental，不是官方 OpenDesign 入口，API/包/布局会无预警变化”；当前是 shell/contracts/shell SDK/gateway 的 B0/B2a 骨架，contract 为 `0.1.0-alpha.2`。最新提交 `2026-12-11T15:55:01Z` “feat(gateway): add scoped online release guard controller (#241)”（`documented`）。可作为“平台 gateway 边界”参考，但不是媒体接口（optional）。
- **`od-harness`**（<https://github.com/nexu-io/od-harness>）：为 od-platform/openmotion/opengame 提供 `od/*` lint 规则、presets、size budget、ratchet、reusable `harness-gates` workflow；README 说明 alpha `0.7.0-alpha.2`，npm `@opendesignai/harness` 的 `alpha` dist-tag 为 `0.7.0-alpha.2`（`documented`）。纯 CI/工程治理（reject）。
- **`open-design-agent-plugins`**（<https://github.com/nexu-io/open-design-agent-plugins>）：`/fast/scratch/ytchan-gen/readmes/open-design-agent-plugins.md:27-28` 给出链路 `Codex plugin -> local open-design MCP -> local OpenDesign daemon -> bundled Vela CLI -> remote Vela / AMR service`；同快照 `:33-34` 说明默认 Cloud workflow 使用 `agent: "amr"`；`:54` 再次写 “Cloud runtime: remote Vela/AMR via OpenDesign's bundled Vela CLI”；插件版本 `0.5.3`，最低 OpenDesign `0.17.0`（`documented`）。它是 AMR 登录/Cloud 流程的公开证据，但接 MCP 不是本项目所需（optional）。
- **`design`**（<https://github.com/nexu-io/design>）：`nexu-design` pnpm workspace（`packages/ui-web`、`packages/tokens`、Storybook、Electron demo），与媒体无关（reject）。

---

## 4. 模型路由：公开仓库里没有 Vela 源码

这是本次侦察最重要的“缺口”结论。

### 4.1 公开证据

1. **`nexu-io/vela` 不存在于公开 org**（`documented`，`unavailable`）：
   - `GET https://api.github.com/repos/nexu-io/vela` → **404**；
   - `GIT_TERMINAL_PROMPT=0 git ls-remote https://github.com/nexu-io/vela.git` → `remote: Repository not found.` / `fatal: repository ... not found`；
   - 但 open-design 的变更 spec 明确引用该仓库：`specs/change/20260618-stability-performance-3408/amr-latency-session-reuse-prompt-cache.md:15` 写有 “vela repo `git@github.com:nexu-io/vela.git`”（`documented`）。
   - 结论：Vela 源码要么是私有仓库，要么已迁移/删除；公开 API 无法区分，需组织权限（`operator_required`）。
2. **Vela 以 npm 二进制分发**（`documented`）：
   - `@powerformer/vela-cli`：`dist-tags.latest = 0.1.15`，`modified = 2026-12-11T10:37:46Z`，`license = UNLICENSED`，96 个版本，`repository = null`；官方 registry：<https://registry.npmjs.org/@powerformer%2Fvela-cli>，页面：<https://www.npmjs.com/package/@powerformer/vela-cli>。
   - `opengame` 固定依赖 `@powerformer/vela-cli: 0.1.12`：`/home/vgpnk/Projects/opengame/package.json:105`，锁文件 `package-lock.json:5694-5708`（含 linux-x64/darwin/win32 子包），其中 `package-lock.json:5701` 声明 `"bin": {"vela": "bin/vela.cjs"}`，`environment_observed`。
   - 这解释了 `open-design-agent-plugins` README 的 “bundled Vela CLI”：**模型/云端接入以闭源二进制形式随产品分发，公开仓库里没有可审计源码**。
3. **“模型路由”在 OpenDesign 文档中的定位**（`documented`）：
   - `docs/external-media-orchestration.md:8-9` 把 **model routing** 明确划给外部服务；
   - `:13-16` 说明 OpenDesign 自有媒体生成受 `mediaExecution` 控制；
   - `:25` 明确不希望 OpenDesign 长成通用 provider router；
   - `docs/spec.md:111-113` 更直接：“We do not ship a model router.”
   - 因此，把 OpenDesign 当作“通用模型路由器”会误读其设计；它提供的是 **AMR/Vela 媒体目录与生成接口**，路由策略（provider 选择、预算、重试）在外层服务。
4. **公开 org 中与模型目录最接近的实现**：
   - `open-design`：`/api/amr/models`、`/api/media/models`、`/api/media/providers/vela/models`；
   - `opengame`：`gateway/catalog.ts:11-27` 的内置模型表 + `gateway/model-catalog.ts`、`gateway/model-metadata.ts`；
   - `openmotion`：README 的 Model Gateway/provider adapter（`src/services/opendesign-adapter.ts`，`docs/product/media-generation-design.md`）。
   - 未发现独立的公开 “model-router” 仓库。

### 4.2 对 AMR 媒体阶段的含义

- 若目标是调用 AMR/OpenDesign Cloud 的媒体模型，**公开仓库证据在 `open-design` daemon，正式直接调用面在官方 native AMR media HTTP**，不是某个公开 router 仓库；不要求部署 daemon。
- 若目标是理解/替换路由策略，**公开 org 没有源码**；只能通过 `@powerformer/vela-cli` 二进制行为、OpenDesign 的 AMR 路由输出与文档反推。任何“Vela 内部如何选模型”的断言都应标 `unavailable`，不得写成事实。
- `@powerformer/vela-cli` 是 **UNLICENSED**，不是 Apache/MIT；若考虑再分发或嵌入，必须先解决许可证问题（`operator_required`）。

---

## 5. 媒体 / 渲染 / 发布能力矩阵（按仓库）

| 能力 | 公开仓库与落点 | 证据 | 结论 |
| --- | --- | --- | --- |
| AMR 模型目录 | `open-design`：`apps/daemon/src/routes/vela.ts:1218` | `GET /api/amr/models` | 公开接口事实源（adopt） |
| 媒体模型目录 | `open-design`：`apps/daemon/src/routes/media.ts:691`、`:724`、`:757` | `/api/media/models`、`/api/media/providers/vela/models`、`/api/media/providers/aihubmix/models` | 公开接口事实源（adopt） |
| 媒体生成 | `open-design`：`apps/daemon/src/routes/media.ts:1317`、`:1362` | `/api/projects/:id/media/generate`、`/api/tools/media/generate` | 公开接口事实源（adopt） |
| 多模态 provider 适配 | `openmotion`：`src/services/opendesign-adapter.ts`、`docs/product/media-generation-design.md`；`opengame`：`gateway/service.ts`、`gateway/catalog.ts` | `/fast/scratch/ytchan-gen/readmes/openmotion.md:715`、`/fast/scratch/ytchan-gen/readmes/opengame.md:432` | 参考实现（optional） |
| 视频渲染（HTML→MP4） | `html-video`：Hyperframes adapter；`openmotion`：Chromium+FFmpeg；`motion-anything`：WebCodecs | `/fast/scratch/ytchan-gen/readmes/html-video.md:74-85`、`/fast/scratch/ytchan-gen/readmes/openmotion.md:673`、`/fast/scratch/ytchan-gen/readmes/motion-anything.md:249-251` | 可选渲染链路（optional） |
| 视频导出/校验 | `openmotion`：`scripts/verify-export.ts`；`open-design`：`/api/projects/:id/export/*` | `/fast/scratch/ytchan-gen/readmes/openmotion.md:702`、`:718`；`od-routes.tsv:128-129`、`:291-296` | 可参考（optional） |
| 视频平台发布 | 本次枚举**未发现** | `/fast/scratch/ytchan-gen/readmes/openmotion.md:731` 明确“export an MP4 for manual upload” | 无公开视频发布仓库（`unavailable`） |
| 游戏平台发布 | `opengame`：`gateway/game-publish-bundler.ts`、`web-publish*.ts`、`wechat-*` | `/fast/scratch/ytchan-gen/readmes/opengame.md:322-330` | 游戏专用（optional，不可直接复用） |
| 插件/技能发布 | `open-design`：`/api/projects/:id/plugins/publish-github`（`od-routes.tsv:313`）、`plugins/spec/PUBLISHING-REGISTRIES.md` | 路由表与 `open-design/README.md:519` | 不是媒体发布（reject） |

---

## 6. 与 trndsttr-media 的采纳建议

### 6.1 建议清单

1. **adopt `open-design` 的公开源码证据，并优先官方 native AMR HTTP**（`documented`）：
   - 生成以官方 `/api/v1/media/models?expand=schema` 与 native images/videos/tasks 为准；
   - daemon `/api/amr/models` 只用于聊天/理解模型；`/api/media/models`、`/api/media/providers/vela/models` 是已有 daemon 环境的可选 interop；
   - `/api/tools/media/generate` 是 run-scoped tool-token lane，不作为外部 CLI 依赖；
   - 不引入其 MCP/agent runtime/Electron。
2. **optional 参考 `openmotion`**：
   - `docs/product/media-generation-design.md` 的 Gateway 设计、`src/services/opendesign-adapter.ts` 的 OpenDesign 适配、`scripts/verify-export.ts` 的导出校验；
   - 不建议整仓引入；其 Cloud MCP 默认路径与本项目“No MCP”冲突。
3. **optional 参考 `html-video`**：仅当 AMR 产物需要 HTML/CSS 动效转 MP4 时，复用其 `render(input, ctx)` 适配器思路与 Hyperframes+ffmpeg 链路；否则不引入。
4. **optional 参考 `opengame` 的发布工程**：只借鉴“预检 → 打包 → 登录/授权 → 上传 → 远端状态验证”的状态机与证据记录；不要把游戏平台适配器当视频发布 API。
5. **optional 参考 `od-platform` 的 gateway/contracts**：仅作为平台边界概念参考；README 已标 experimental，不能当稳定契约。
6. **optional 参考 `open-design-agent-plugins`**：理解 `agent: "amr"`、Vela 登录与 Cloud 默认流程；本项目不需要其 MCP 插件链。
7. **optional 使用 `awesome-nano-banana-3-prompts`**：仅作为图像 prompt 模板参考；注意 license 为 `NOASSERTION`，商用前需核对。
8. **reject 其余 18 个**：组织/营销/贡献/娱乐/CI/UI/游戏生成（除发布参考）/幻灯片等，均不构成本轮媒体生成与发布的直接依赖。

### 6.2 不建议做的事

- 不要把 `docs/spec.md:113` 的 “We do not ship a model router” 当成“OpenDesign 没有模型路由”；它描述的是产品边界（不做通用 router），而 AMR/Vela 媒体目录确实存在。两者要分开表述。
- 不要把 `@powerformer/vela-cli` 当作开源依赖；它 `UNLICENSED`、无 repository 字段、只有 npm 二进制。
- 不要把 `openmotion` 的“导出 MP4”误读成“已支持平台上传”；README 明确是手动上传。
- 不要把 `opengame` 的 TapTap/微信/抖音发布适配器复用到视频平台；平台协议、包格式、审核模型都不同。

---

## 7. 被引用但公开不可见、或已改名的仓库

| 名字 | 公开状态 | 证据与解释 | POSTURE |
| --- | --- | --- | --- |
| `nexu-io/html-anything` | **301 重定向到 `nexu-io/openmotion`** | `GET https://api.github.com/repos/nexu-io/html-anything` → `301`，`Location: https://api.github.com/repositories/1235403234`；该 id 解析为 `full_name = nexu-io/openmotion`。open-design 插件示例仍把它写作 upstream：`plugins/_official/examples/article-magazine/SKILL.md:26` 等 | `documented` |
| `nexu-io/vela` | **404 / 不可见** | API 404；`git ls-remote` 报 `Repository not found`；open-design spec `:15` 仍引用 `git@github.com:nexu-io/vela.git` | `unavailable`（源码）；`operator_required`（若需访问） |
| `nexu-io/od` | **不是 Git 仓库** | open-design 中的 `nexu-io/od` 全部是容器镜像路径 `ghcr.io/nexu-io/od`：`deploy/README.md:30-35`、`charts/open-design/README.md:61`、`CONTRIBUTING.md:92`、`QUICKSTART.md:145` | `documented` |
| `nexu-io/maintainers` | **不是仓库，是 GitHub team mention** | `TRANSLATIONS.md:808` “Tag `@nexu-io/maintainers` in your PR” | `documented` |
| `nexu-io/agent-pr-explore` | **404 / 不可见** | open-design `mocks/README.md:109`、`:333`、`:338` 称其为“separate repo”并给出 URL；API 404 | `unavailable`；`operator_required`（若需 trace harvester） |
| `nexu-io/example-plugin` | **仅测试 fixture 中出现** | `apps/web/tests/components/assistant-message-tool-status.test.tsx:907`、`:916-917` 作为模拟 GitHub URL；不是产品仓库 | `documented` |

**含义**：公开 org 清单（26 个）不能覆盖 OpenDesign 的全部代码面；至少 Vela 源码、trace harvester 在公开 API 中不可见。若 AMR 阶段需要审计路由实现，必须向组织申请权限或从二进制行为反推（`operator_required`）。

---

## 8. 未验证与缺口（明确声明）

1. **未构建、未运行**：没有执行任何仓库的 `npm install`、构建、测试或 live generation；所有能力结论来自 README/源码静态阅读与官方 API。
2. **未 clone**：除本机已存在的只读 checkout（`/fast/scratch/opendesign/open-design`、`/home/vgpnk/Projects/opengame`）外，未 clone 任何仓库；`openmotion`/`html-video`/`motion-anything`/`codex-slides` 仅抓取 raw README/package.json。
3. **私有仓库不可见**：`total_private_repos = null`、非组织成员（membership 404），无法确认是否存在私有媒体/路由仓库。
4. **Release 资产未逐一检查**：只读取了 release 名称、时间与 asset 数量；没有下载/校验安装包。
5. **模型路由内部行为未验证**：Vela 源码不可见，`@powerformer/vela-cli` 仅为 npm 元数据；其 provider 选择、预算、重试逻辑均未实测。
6. **平台发布未实测**：`opengame` 的 TapTap/微信/抖音等发布流程仅为 README 描述；本报告未运行其 CLI 或上传。
7. **README 与实现可能漂移**：例如 `docs/spec.md:113` 的 “no model router” 与当前 AMR 路由并存；`openmotion` README 的 `desktop-v*` 发布说明未在 API tags 中看到对应 tag（API 只返回 5 个 tag），未进一步核实；`opengame` 本机 checkout 的 README 在侦察期间从 525 行变为 526 行，故其 README 行号引用固定到访问时抓取的快照。

---

## 附录 A：26 个公开仓库名（按 API 返回顺序）

```text
nexu
feishu-cli
design
roast-skill
sbti-skill
looper
harness-engineering-guide
nexu-site
monet
auto-github-contributor
open-design
agentic-design
.github
open-design-bot-sandbox
openmotion
html-video
open-design-contributor-card
od-contribute
motion-anything
codex-slides
open-design-agent-plugins
opengame
od-platform
od-harness
awesome-nano-banana-3-prompts
banana3-live
```

## 附录 B：访问记录（UTC）

| 时间 | 动作 | 结果 |
| --- | --- | --- |
| 2026-12-11T22:23:37Z | `date -u` 记录当前 UTC | 访问窗口开始 |
| 2026-12-11T22:23Z 左右 | `GET /orgs/nexu-io` | `public_repos = 26`，组织创建于 2026-02-24 |
| 2026-12-11T22:23Z 左右 | `GET /orgs/nexu-io/repos?per_page=100&page=1` | 26 条 |
| 2026-12-11T22:23Z 左右 | `GET /orgs/nexu-io/repos?per_page=100&page=2` | 0 条 |
| 2026-12-11T22:23Z 左右 | `GET /search/repositories?q=org%3Anexu-io` | `total_count = 26` |
| 2026-12-11T22:24Z 左右 | `GET /repos/nexu-io/vela`、`git ls-remote` | 404 / `Repository not found` |
| 2026-12-11T22:24Z 左右 | `GET registry.npmjs.org/@powerformer%2Fvela-cli` | `latest = 0.1.15`，`UNLICENSED`，96 versions |
| 2026-12-11T22:25:20Z | 枚举阶段最后一次 UTC 记录 | 枚举窗口结束 |
| 2026-12-11T22:29:56Z | 报告内数与引用核对 | 补充核对结束；未进行构建/生成/发布实测 |

**未使用**：任何 AMR 密钥、GitHub token 明文、live generation、仓库写入（仅写本文件）。
