# OpenDesign/OpenMotion 媒体生成切片侦察：motion-package、Hyperframes、inline-video、相关 Skills

- 侦察日期：2026-12-11
- 方式：只读阅读源码、官方文档、本地 `--help` 与确定性检查命令；**未运行 live generation，未访问或打印任何密钥，未提交任何变更**。
- 目标：为 `trndsttr-media` 的 AMR 媒体生成阶段判断：trailer / cover / video generation、timeline/motion、audio/music/voice/SFX 能否复用；是否应引入第二套 render 约定。
- 证据标签沿用 `docs/POSTURE.md:11-19`：`documented`（当前官方源码/文档支持，未执行）、`environment_observed`（本机可执行文件、包、只读命令返回的状态）、`empirically_tested`（实际执行并得到断言结果）、`unavailable`（无原生能力、缺本地前置条件或具体步骤被阻断）、`operator_required`（需要账户、权利、审批或发布确认）。

## 0. 结论先行

| 对象 | 类型 | 结论 | 是否引入第二套 render 约定 | 一句话理由 |
| --- | --- | --- | --- | --- |
| `packages/motion-package` 工具链 | library（本地 Node 工具） | **optional** | 否 | 它是可移植创作包/清单校验器，不是时间线、不是渲染器；对本仓库最多作为 plan 侧文档与证据清单格式。 |
| `product-story` 示例 | demo（recipe） | **reject**（作为基准/能力） | 否 | 明确标注 silent、plan-only、无可播放工程、无渲染验收；只能当写作样例。 |
| 根 `hyperframes.ts` + Hyperframes CLI | runtime library + 外部引擎 | **reject** 作为核心渲染器；**optional** 作为独立“作者化动效”外部生产者 | **是** | 需要 HTML/GSAP 工程、Chrome/Puppeteer、npm 运行时、pinned native 下载；与 FFmpeg/profile/manifest 单一 render 契约冲突。 |
| `inline-video.ts` | runtime library（宿主交付层） | **reject** | 否 | Codex MCP 16 MiB/8 MiB 内联播放专用；封面是首帧抓取，和工作轮次状态机绑定，不属于 CLI 交付契约。 |
| `openmotion_game_trailer` / `gameTrailerComposition` | runtime feature（游戏专用） | **reject** 作为依赖；**optional** 仅参考节奏结构 | **是（若使用）** | 只适用于已发布的可玩游戏；依赖无头 Chrome、Hyperframes、游戏工程与项目服务，不是通用 trailer 生成器。 |
| `opengame-template-cover` Skill | agent instructions + 辅助脚本 | **reject** 用于 AMR 视频封面；**optional** 仅参考安全区/QA 清单 | 否 | 面向 GameMasonry 的 3:4/16:9 商店封面，尺寸与安全区规则不是视频平台封面契约。 |
| OpenDesign/AMR 的 `music`/`speech`/`sound-effects` 能力 | agent instructions + 云端 HTTP 能力 | **optional** + **operator_required** | 否 | 可生成音乐/配音/音效，但需 Cloud Key 或 OpenDesign/AMR 登录、额度与花费授权；只能走直连 HTTPS，不能走 MCP。 |
| Hyperframes CLI 自带 `tts`/`transcribe`/`beats`/`audio`/`normalize-audio` | runtime CLI | **optional**（仅命令语义参考） | 否 | 本地 TTS/ASR/节拍/响度分析确实存在，但要引入 Hyperframes 运行时与模型；FFmpeg 已覆盖响度/静音检测。 |
| `scripts/verify-export.ts` 的深校验 | runtime script | **adopt（窄范围）** | 否 | `full-decode`、三次 seek、`unchanged-file` 三项是可移植的校验语义；不采用它的 MP4/H.264/AAC 硬编码与 Hyperframes 依赖。 |

**关于“第二套 render 约定”的明确回答：不要引入。**  
`trndsttr-media` 当前只有一条 render 契约：`media render` 以 FFmpeg 按平台 profile 产出文件并写 manifest（`src/trndsttr_media/media.py:536-633`）。Hyperframes 会新增另一条：HTML/GSAP composition → lint → Hyperframes CLI/Chrome → MP4，并以 `data-*` 属性、`snapshotExportExpectation`、`verifyExport` 形成独立语义（`hyperframes.ts:123-140`、`server.ts:189-241`）。两条契约的目标对象、输入格式、失败阶段和验证字段都不同；把它并入核心会让 `plan` 同时承担“平台交付 profile”和“HTML 合成规格”两种职责，直接违反 `docs/POSTURE.md:3` 的“tools adapt to our contract”。

**允许的唯一例外**：把 Hyperframes 当成 pipeline 之外的“作者化动效素材生产者”。它产出的 MP4 必须重新进入 `media probe → plan → verify`，不得新增 `media motion-render` 之类的第二出口；且必须是显式 operator 选择，不能自动安装/下载。

---

## 1. 证据口径与仓库边界

### 1.1 两个仓库不是同一个东西

| 仓库 | 本地路径 | HEAD | 版本/身份 | 命名模块是否存在 |
| --- | --- | --- | --- | --- |
| `nexu-io/opengame` | `/home/vgpnk/Projects/opengame` | `7b63a6b46` | `package.json:2-3` name `openmotion`，version `0.0.1` | **存在**：`hyperframes.ts`、`inline-video.ts`、`packages/motion-package`、`.agents/skills/*`、`skills/openmotion-*` |
| `nexu-io/open-design` | `/fast/scratch/opendesign/open-design` | `5898d2fe` | `package.json:2-3` name `open-design`，version `0.27.4` | **不存在**：`hyperframes.ts`、`inline-video.ts`、`packages/motion-package` 均无 |

以上 HEAD、路径、版本为 `environment_observed`；文件存在性由 `find`/`test -e` 读取，未执行写入。

**重要边界**：任务点名的四个对象实际都在 **opengame** 仓库，而不是 `open-design` 仓库。`open-design` 里接近的是 agent instructions / 模板，而不是这些运行时代码：

- `open-design/skills/motion-design/SKILL.md:1-40`：动效 craft 指导，明确“not a rendering template and does not create a project”（`SKILL.md:21-24`）。
- `open-design/design-templates/motion-frames/SKILL.md:1-50`：单帧循环 CSS 动效，定位为“poster frame that an exporter (HyperFrames, Lottie, etc.) can capture”（`SKILL.md:36-38`）。
- `open-design/design-templates/hyperframes/SKILL.md:1-60`：HyperFrames HTML 合成/渲染工作流说明，502 行；其中 `SKILL.md:36-60` 是 OpenDesign 内的 scaffold/渲染路径，属于 agent instructions，不是本报告要评估的运行时库。

**结论**：不要把 `open-design` 的版本号（0.27.4）和 `opengame` 的文档基线（`docs/hyperframes.md:3` 写“OpenDesign 0.6.2 候选版 / Hyperframes 0.9.7”）混用；三者是不同仓库/不同发布节奏。任何“OpenDesign 的 motion 能力”结论都必须先说明指的是哪一个仓库。

**媒体端点边界（避免与其他切片冲突）**：本报告第 5 节的 `/api/v1/media/*` 结论只适用于 opengame 的 `gateway/opendesign.ts`/`gateway/account.ts` provider 适配；不评估 `open-design` 0.27.4 的 `apps/daemon` 媒体路由（由其他切片覆盖），也不把本节的端点结论外推到那条产品线。`account` 是已登录的 OpenDesign 账户通道，底层使用 AMR/媒体服务；这不等于 AMR chat 本身能生成视频。本报告只评估 `openmotion-media` 的 capability 路径。

### 1.2 本次实际执行与未执行

**已执行（均为只读/无生成）**：

- `git -C /home/vgpnk/Projects/opengame rev-parse --short HEAD` → `7b63a6b46`；`origin` → `https://github.com/nexu-io/opengame`。
- `git -C /fast/scratch/opendesign/open-design rev-parse --short HEAD` → `5898d2fe`；`package.json` version → `0.27.4`。
- `node -e "require('./node_modules/hyperframes/package.json').version"` → `0.9.7`。
- `node -e "require('sharp').versions.sharp"` → `0.35.5`。
- `node -v` → `v24.23.0`；`ffmpeg -version` 首行 → `ffmpeg version n9.0.2`。
- `node packages/motion-package/cli.mjs check packages/motion-package/examples/product-story` → `ok: true`，`files: 12`，退出码 0。
- `node packages/motion-package/examples/product-story/scripts/plan.mjs packages/motion-package/examples/product-story/presets/product.json` → `status: plan-only`、`audio: silent`，退出码 0。
- `node node_modules/hyperframes/bin/hyperframes.mjs --help` 及 `help tts/transcribe/audio/beats/normalize-audio/render/lint` → 仅读取命令帮助，未渲染、未转写、未合成语音。

**未执行（因此相关行为标 `unavailable`）**：

- 未运行 `hyperframes render`、未启动 Studio、未启动 Chrome/Puppeteer。
- 未运行 `openmotion_game_trailer`、未录屏、未跑 `openmotion_create_project`。
- 未调用 OpenDesign Cloud/AMR 任何生成端点，未登录、未读取密钥、未产生费用。
- 未运行 `npm ci`、未下载任何 native runtime/model。
- 未运行完整测试套件；未做听感验收。

---

## 2. 四个指定区域

### 2.1 `packages/motion-package`

#### 分类

| 文件/目录 | 分类 | 说明 |
| --- | --- | --- |
| `index.mjs:1-151`、`cli.mjs:1-21`、`schema.json:1-72` | **library / 本地工具** | 只做 manifest/文件清单/哈希校验与打包；无依赖安装、无网络、无 Studio。 |
| `examples/product-story/*` | **demo / recipe** | 示例创作包；`MOTION.md:4` 明确“no animated project, video export or human visual acceptance”。 |
| `examples/product-story/SKILL.md` | **agent instructions** | 可选的任务说明，属于 demo 的一部分；不是生产 Skill 注册项。 |
| `README.md`、`docs/motion-package-spec.md` | 文档 | 规定契约与边界。 |
| `tests/motion-package.test.ts` | 测试 | 针对清单/打包/路径/哈希的单元测试；不证明渲染质量。 |

#### 契约与能力

- `packages/motion-package/package.json:2-8`：`@openmotion/motion-package`，`private: true`，`type: module`，Node `>=22.18.0`，导出 `./index.mjs` 与 `./schema.json`。
- `README.md:5`：只使用 Node 内置模块，**不安装依赖、不做 workspace linking、不发布 npm、不启动 Studio**。
- `README.md:13`：`pack` 只复制清单中声明并通过哈希验证的文件；拒绝已存在目标或目标位于源包内；检查/打包期间**不执行源代码、不跑 lifecycle hooks、不发网络请求**。
- `index.mjs:61-110`：`inspectPackage` 只校验声明与本地字节，**从不 import 包内代码或抓取 URL**；检查 manifest 形状、路径可移植性、symlink、大小写/NFC 冲突、角色、哈希、依赖声明。
- `index.mjs:112-126`：`lockPackage` 只刷新明确列出的文件哈希，只写 manifest，不是事务，不与外部编辑器协同。
- `index.mjs:128-151`：`packPackage` 保留已校验字节；用 `wx` 防止覆盖；失败时删除目标。
- `schema.json:4`：自述为 **“Portable creative context; not an executable timeline or npm manifest.”**
- `schema.json:7`：必需字段 `specVersion/name/version/description/license/licenseFile/motion/design/files`。
- `schema.json:44-62`：`files` 至少 3 项，每项 `path/role/sha256`；角色枚举含 `motion/design/skill/inputs/source/asset/material/script/preset/reference/preview/evidence/license/documentation/dependency`；`extensions` 是命名空间元数据，明确“Never changes core interpretation”。
- `docs/motion-package-spec.md:3`：这是分发契约，不是原生工程格式的替代。
- `docs/motion-package-spec.md:22`：**没有 Studio importer、自动 Skill 安装、marketplace、依赖安装器、Markdown-to-animation 编译器或跨引擎渲染保证**。
- `docs/motion-package-spec.md:76`：创作主体仍是 Markdown，**不是序列化时间线**。
- `docs/motion-package-spec.md:88`：帧计时必须声明帧率；秒必须标注；品牌身份、计时、源码是不同权威。
- `docs/motion-package-spec.md:118`：检查器不解析任意 Markdown 链接、不 lint `DESIGN.md`、不校验 `SKILL.md` frontmatter、不验证 input schema 语义、不检查依赖内部、不检测引用环、不执行许可证检查、不扫密钥、不沙箱脚本、不判断创意质量。
- `docs/motion-package-spec.md:149-151`：manifest 不注册模板、不增加 MCP 工具、不改变五条生产路由；示例是 recipe，不是动画工程或渲染基准。

#### 输入/输出

- 输入：一个包目录，含 `motion-package.json`、`MOTION.md`、`DESIGN.md`、`LICENSE`，可选 `SKILL.md`、`inputs.schema.json`、`elements/`、`materials/`、`presets/`、`scripts/`、`references/`、`previews/`、`evidence/`（`docs/motion-package-spec.md:26-41`）。
- 输出：
  - `check`：JSON `{ok, name, version, files, scope}`；失败退出码 1（`cli.mjs:12-20`）。
  - `lock`：只更新 manifest 中的 `sha256`，返回 `{name, version, files}`（`index.mjs:112-126`）。
  - `pack`：把已校验文件复制到新目录，返回 `{destination, name, version, files}`（`index.mjs:128-151`）。
- 示例 `scripts/plan.mjs:19-23` 输出 `status: plan-only`、`scenes[]`、`audio: "silent"`；只读本地 preset/sequence，不写文件、不下载（`SKILL.md:17`）。

#### 外部依赖

- 运行时：Node.js 内置模块；`package.json:7` 要求 `>=22.18.0`。
- 示例文档声称用 Node.js `26.11.1` 检查（`MOTION.md:4`、`examples/product-story/README.md:7`）；本机 Node `v24.23.0`，检查仍通过（`empirically_tested`）。
- 文档格式：`DESIGN.md` 的上游 `alpha` 规范、Agent Skills 规范，均为外部参考，不是本包实现的 parser（`docs/motion-package-spec.md:20`、`README.md:34-36`）。
- 无网络、无数据库、无渲染器、无 Chrome、无 FFmpeg。

#### 示例包的实际边界

- `motion-package.json:7-15` 声明 `motion: MOTION.md`、`design: DESIGN.md`（`design-md` / `alpha`）、`skill: SKILL.md`、`inputs: inputs.schema.json`、license `Apache-2.0`。
- `MOTION.md:24`：时序唯一来源是 `materials/sequence.json`（3 场景：0–3、3–8、8–12 秒）；`scripts/plan.mjs:19-23` 的输出是 plan，不是渲染格式。
- `MOTION.md:28`：0.4 秒 ease-out、每场至少 1.5 秒可读停留，是“authored decisions awaiting implementation and playback review”，不是已实现效果。
- `MOTION.md:30`：示例是 **silent**；旁白/音乐/音效需要已批准素材和新的计时决定；不得静默加音乐。
- `MOTION.md:36`：product/lesson preset 只是虚构输入替换，**不提供证明性画面，也不生成完整视频**。
- `SKILL.md:19`：若用户要求视频，应在用户选定的可编辑引擎中实现；本包不含动画工程；必须走宿主正常的 preview/export 流程。

#### 与 AMR 阶段的关系

- **可作为**：生成任务前的创作 brief/设计 token/输入约束/证据清单格式，尤其是 `MOTION.md` 的“Design / Brand / Story / Motion and sound / Invariants / Review”职责划分，以及 `files[].sha256` 的可移植清单。
- **不可作为**：时间线、渲染器、音轨生成器、封面生成器、平台交付 profile。
- **不能采用**：Node 运行时依赖。`trndsttr-media` 当前是 Python + FFmpeg 的零运行时依赖工具（`README.md:15`），为一个 Markdown 契约引入 Node 包管理器不符合收益。

**判定：optional（format/evidence only）**。若采用，只采用“文档结构 + 显式哈希清单”的思想；不要复制 `motion-package` 的 CLI 到 Python 管线，也不要把 `specVersion 0.2 draft` 当成稳定标准。

---

### 2.2 根 `hyperframes.ts`

#### 分类

**runtime library**：把 pinned Hyperframes npm 包、CLI、Studio 和导出期待值封装成 `opengame` 的进程内 API。它不是 agent instruction，也不是 demo。

#### 关键实现

| 位置 | 事实 |
| --- | --- |
| `hyperframes.ts:8` | `HYPERFRAMES_VERSION = '0.9.7'`，版本硬编码；`installed()` 要求精确匹配。 |
| `hyperframes.ts:10-13` | `nativeProjectConfig` 指向官方 schema 与 `compositions`/`components`/`assets` 路径；省略 registry 以使用 pinned CLI 的官方 catalog。 |
| `hyperframes.ts:26-35` | `runtimeEnv()` 注入 `HYPERFRAMES_NO_TELEMETRY=1`、`HYPERFRAMES_PREVIEW_HOST=127.0.0.1`、capture fix（`shared/hyperframes-capture-fix.mjs`）、Windows compile-cache 规避、`FFMPEG_PATH`/`FFPROBE_PATH` 映射。 |
| `hyperframes.ts:37-59` | `execute()`：spawn、进程组终止、120 秒默认超时、stdout 截断到 4 MiB、stderr 截断到 32 KiB、取消信号；超时抛 `COMMAND_TIMEOUT`。 |
| `hyperframes.ts:61-71` | `installed()` 检查 `node_modules/hyperframes/package.json` 版本、`gsap/dist/gsap.min.js`、`hyperframes/dist/studio/index.html`。 |
| `hyperframes.ts:73-106` | `ensureRuntime()`：若包内未安装，则在可写 data 目录用 **`npm ci --omit=dev --no-audit --no-fund`** 安装；用 lockfile SHA-256 前 16 位做目录键；`install.lock` 防并发；最长等待 240 秒；成功后写 `ready`。 |
| `hyperframes.ts:108-121` | `cliPath` 指向 `node_modules/hyperframes/bin/hyperframes.mjs`；`runHyperframes` 用 `process.execPath` 执行；`inspectProject` 支持 `info`/`lint`/`timeline`，`lint` 走 `scripts/lint-project.mjs`，其余走 `hyperframes <view> . --json`。 |
| `hyperframes.ts:123-140` | `snapshotExportExpectation()`：只读不可变快照的 `index.html`，用 `@hyperframes/core` 的 `parseHTMLContent`、`parseFps`、`fpsToNumber`；找 `data-composition-id` 根（优先 `data-root="true"`）；读取 `data-fps`、`data-width`、`data-height`、`data-duration`；`audio: 'optional'`；用 `validateExportExpectation` 校验。 |
| `hyperframes.ts:165-226` | `startStudio()`：`hyperframes preview <dir> --port ... --foreground --force-new --no-open --json`；60 秒启动超时；校验 `/__hyperframes_config` 的 `isHyperframes`、`projectDir`、`version`；只接受 localhost/127.0.0.1。 |

#### 输入/输出

- 输入：`runtimeRoot`（pinned 运行时目录）、`projectDirectory`（原生 Hyperframes 工程：HTML/CSS/JS/媒体/`hyperframes.json`）、`compositionPath`（默认 `index.html`）、可选的 Studio 端口/工作区目录。
- 输出：
  - `CommandResult`：`{code, signal?, stdout, stderr}`。
  - `inspectProject`：`{exitCode, result}`，其中 `info`/`timeline` 是 CLI JSON，`lint` 是 `{ok,errorCount,warningCount,infoCount,findings,filesScanned}`（`scripts/lint-project.mjs:18-21`）。
  - `snapshotExportExpectation`：`{width,height,duration,fps,audio:'optional'}`。
  - `startStudio`：`{url, projectDirectory, alive, close, openProject?}`。

#### 外部依赖

- Node.js `>=22.18.0`（`package.json:7`）；本机 `v24.23.0`（`environment_observed`）。
- pinned npm 包：`hyperframes@0.9.7`，`@hyperframes/core|parsers|player|sdk|shader-transitions|studio-server@0.9.7`，`gsap@3.15.0`（`package.json:64-81`）。
- 原生前置：
  - Chrome/Puppeteer（`puppeteer-core@25.16.0`，`package.json:79`；渲染帮助说明每个 worker 启动独立 Chrome，约 256 MB RAM）。
  - FFmpeg/FFprobe；`npm-runtime.mjs:35-38` 会设置 `HYPERFRAMES_FFMPEG_PATH`/`HYPERFRAMES_FFPROBE_PATH`/`HYPERFRAMES_BROWSER_PATH`。
  - pinned native runtime：`scripts/npm-runtime.mjs:139-160` 从 HTTPS 下载带 SHA-256 的 browser/media 归档并解压；`scripts/runtime-assets.mjs:16-24` 强制 HTTPS + pinned SHA-256。
- 可选 `sharp@0.35.5` 来自 `@hyperframes/studio-server` 的 optionalDependency（`package-lock.json:3439-3440`），不是 `opengame` 的直接依赖；封面 Skill 依赖它。

#### 限制与风险

- **运行期安装/下载**：`ensureRuntime()` 可能执行 `npm ci`；native runtime 准备会下载 Chrome/FFmpeg。对 `trndsttr-media` 的“无 Python 运行时依赖、FFmpeg 基线、直接 CLI/HTTP”契约是重大逆差。
- **精确版本耦合**：`installed()` 只接受 `0.9.7`；升级必须先复测原生 API、Studio manifests、生命周期输出和渲染链（`docs/hyperframes.md:45`）。
- **平台/浏览器依赖**：渲染不是纯 FFmpeg；需要 Chrome/Puppeteer（`docs/hyperframes.md:41`、`hyperframes --help render`）。
- **进程管理**：`execute()` 用进程组终止，Windows 走 `taskkill /t /f`；不是跨平台完全一致的行为。
- **Studio 不是必需**：`startStudio()` 是编辑器路径；导出/`inspectProject` 不依赖 Studio。但 `ensureRuntime()` 仍会准备 native runtime。

**判定：reject 作为核心渲染器；optional 作为外部作者化动效生产者。** 只有在一个独立的、明确标注“非 `media render`”的交付里才值得引入；默认不进入 AMR 媒体生成阶段。

---

### 2.3 `inline-video.ts`

#### 分类

**runtime library（宿主交付层）**：给聊天/Codex 播放最终 MP4、生成封面 data URL、维护“工作轮次”状态。不是生成器，也不是通用 CLI 输出层。

#### 关键实现

| 位置 | 事实 |
| --- | --- |
| `inline-video.ts:8-17` | 注释说明 Codex MCP stdio 会丢弃 >16 MiB 的消息行；base64 膨胀 4/3；所以 >8 MiB 的影片播放重编码预览，最多约 10.7 MiB 上线；验证过的导出不变。`inlineEmbedBytes = 8 * 1024 * 1024`。 |
| `inline-video.ts:18-23` | `previewVersion = 'h264-aac-v1'`；`previewBudgetMs = 45_000`；`pending` 去重；`sha()`。 |
| `inline-video.ts:25-36` | `inlinePlaybackBytes()`：文件必须是普通文件、非 symlink、非空；≤8 MiB 直接读并校验 SHA-256；否则走 `preparePreview()`，同 key 并发合并。 |
| `inline-video.ts:57-87` | `preparePreview()`：按 720p/CRF 28、540p/CRF 33、360p/CRF 38 逐级尝试；H.264 + AAC 96k、`+faststart`；总预算 45 秒；要求文件 ≤8 MiB 且 `decodable()`（ffprobe 有 video stream 且 duration>0）；编码后再次校验源文件哈希；缓存元数据 `{version, source, limit, preview}`。 |
| `inline-video.ts:89-103` | `WorkRound`：`id/projectId/title/mode/createdAt/updatedAt/versionId/versionNumber/revision/generation/state/error/jobId/previousJobId`；`mode: 'create' | 'modify'`；`state: 'authoring' | 'saved' | 'failed'`。 |
| `inline-video.ts:105-254` | `WorkRounds`：创建/读取/生成完成/导出/失败/编辑观察；用 `withProcessLock` + `atomicJson`；`generated()` 在已绑定 job 或 failed 时抛 `WORK_CLOSED`；`exported()` 记录 `exportRoute: 'mcp' | 'studio'`；`read()` 将 job 状态映射为 `queued/rendering/completed/unavailable`，并要求 verification `passed` + SHA-256 匹配才 `playable`。 |
| `inline-video.ts:256-279` | `read()`：job 必须属于本轮版本/revision；completed 时必须 `file.isFile()`、非 symlink、非空、有通过的技术校验、文件哈希等于报告 SHA-256，否则 `unavailable`。 |
| `inline-video.ts:281-288` | `videoFile()`：jobId 只允许 36 位 `[a-f0-9-]`；校验导出路径在 `exports/` 下，防路径穿越。 |
| `inline-video.ts:290-317` | `media()`：封面取 `view.playable ? view.jobId : view.previousJobId` 的已完成 job；校验来源文件哈希；ffmpeg `-frames:v 1 -vf scale=min(960\,iw):-2` 生成 JPEG；≤2 MiB 才转 `data:image/jpeg;base64,...`；视频转 `data:video/mp4;base64,...`（调用 `inlinePlaybackBytes`）。 |

#### 输入/输出

- 输入：已验证的导出文件路径、`sourceSha256`、缓存文件、cwd、limit；项目/工作轮次/版本/revision/job。
- 输出：`Buffer`（原始 MP4 或重编码预览）、`data:` URL、`WorkRound` 状态对象、媒体 `{video?, poster?}`。
- 失败：`INLINE_MEDIA_UNAVAILABLE`、`INLINE_MEDIA_CHANGED`、`WORK_CLOSED`、`WORK_VERSION_MISMATCH`、`INVALID_WORK_ID`、`INVALID_JOB_ID`、`EXPORT_NOT_FOUND`、`INVALID_EXPORT_PATH`。

#### 外部依赖

- FFmpeg/FFprobe（`verificationBinaries()`）。
- 文件系统、`WorkspaceStore`、`phase1-versions` 的 `atomicJson/jsonFile/fileHash`、进程锁。
- 宿主：Codex/MCP Apps 的 16 MiB 行限制（注释 `inline-video.ts:8-14`）。
- 无数据库、无网络、无 Chrome。

#### 与 trndsttr 的关系

- **重复但更弱**：`media render --poster-out --poster-at` 已经能从输出时间线任意秒抓图，并校验尺寸、写 SHA-256 到 manifest（`media.py:587-611`）。`inline-video.ts:303` 固定抓第一帧、缩到 960 宽、只输出 JPEG data URL；对平台封面交付不是升级。
- **不可移植**：8 MiB/16 MiB、`data:` URL、工作轮次状态机都是宿主协议，不是文件交付契约。
- **可借鉴**：`read()` 的“completed + verification passed + SHA-256 匹配才 playable”身份门；`trndsttr` 的 manifest 已有 SHA-256，但 `media verify` 目前不检查“文件在校验期间未变”。

**判定：reject。** 仅把“job/version/hash 绑定”作为设计参考；不要引入代码或 8 MiB 规则。

---

### 2.4 相关 `.agents/skills/*` 与 `skills/openmotion-*`

#### 分类总表

| 路径 | 分类 | 是否运行时代码 | 与 AMR 媒体生成的关系 |
| --- | --- | --- | --- |
| `.agents/skills/opengame-template-cover/SKILL.md` | agent instructions | 否 | 游戏模板商店封面的视觉标准、尺寸、安全区、IP 规则。 |
| `.agents/skills/opengame-template-cover/scripts/export-cover.mjs` | helper script | 是（本地 Node 脚本） | 用 `sharp` 做 WebP 导出、审计、QA contact sheet；不生成图像。 |
| `skills/openmotion/SKILL.md` | agent instructions | 否 | 总入口/路由；域 Skill 选择。 |
| `skills/openmotion-video/SKILL.md` + `references/*` | agent instructions | 否 | 视频创作/编辑/重建/模板化/交付的流程与声音规范。 |
| `skills/openmotion-media/SKILL.md` + `references/*` | agent instructions | 否 | 原子媒体能力（含 speech/music/sound-effects）与 provider 规则。 |
| `skills/openmotion-game/SKILL.md` + `references/*` | agent instructions | 否 | 游戏、封面捕获、trailer、音频。 |
| `skills/opengame/SKILL.md` | agent instructions | 否 | OpenGame 入口；提到 cover capture/trailers。 |
| `skills/opendesign/SKILL.md` | agent instructions | 否 | OpenDesign 四 Studio 路由（game/design/motion/media）。 |
| `skills/openmotion-design/SKILL.md` | agent instructions | 否 | Design Studio，非媒体生成。 |

#### `opengame-template-cover` 的具体内容

- `SKILL.md:9`：同时服务仓库模板 `templates/games/<id>/cover.webp` 与 CMS/CDN 独立 WebP。
- `SKILL.md:21-28`：`portrait` 原生 3:4，导出 900×1200（WebP q=90）；`landscape` 原生 16:9，导出 1280×720；标题安全区按方向不同。
- `SKILL.md:30-33`：像素级 UI 安全区：左上 `TOP赚钱`/featured pill、右上分享/Remix、底部 20% meta bar；这是 `GameMasonry.tsx` 的卡片布局，不是视频平台封面。
- `SKILL.md:35-49`：英文标题 2–4 词、材质匹配、IP/商标清洗；所有角色/道具必须原创。
- `SKILL.md:60-73`：用外部图像生成工具按原生比例生成；强制视觉 QA（拼写、可读性、安全区、IP、无中文）。
- `SKILL.md:75-99`：`export-cover.mjs:227-293` 的 `export`/`sheet` 用法；依赖 workspace `sharp`（`npm ci` 不加 `--omit=optional`）。
- `export-cover.mjs:23-26`：`portrait 900×1200`、`landscape 1280×720`。
- `export-cover.mjs:28-40`：`loadSharp()` 找不到时报错，提示 `npm ci` 不带 `--omit=optional`。
- `export-cover.mjs:227-293`：`runExport()` 用 `sharp(input).resize(width,height,{fit:'cover',position:'centre'}).webp({quality:90,effort:5})`；repo 模式写 `game.json.cover`，CMS 模式写 `--out`。
- `export-cover.mjs:155-225`：`audit` 检查模板封面尺寸/方向；`sheet` 生成 QA contact sheet。

**边界**：它不调用图像模型，不定义视频封面，不做平台上传。图像生成完全由 agent 选择的外部工具完成。对 `trndsttr-media` 来说，`sharp` 是新的 Node 依赖；现有 FFmpeg/ImageMagick 已能做缩放/裁剪/拼图（`docs/TOPOLOGY.md:60`）。

#### `openmotion-media` 的音频指令

- `SKILL.md:5-8`：原子能力列表包含 `native-audio`、`speech`、`music`、`sound-effects`、`asr-transcribe`；并明确“不是整片入口”。
- `SKILL.md:22`：凭证严格隔离；服务读取已保存的 workspace key 并注入认证；**不得读取 `secrets.json`、打印/记录 key、把 key 放进 prompt/参数、让用户粘贴 key**。
- `SKILL.md:26`：优先使用 Unified Capability Center 的 `capabilityId`；通过 `openmotion_capability_discover` → `openmotion_capability_run` 执行；`openmotion_job_manage` 跟踪；`openmotion_asset_manage` 查看 pinned version/provenance。
- `SKILL.md:30`：provider 选择顺序：**OpenDesign 可用时优先**；登录账户 `account` 第一，OpenDesign Cloud `opendesign` 第二；OpenDesign 不能做该类资产时才选其他 provider；用户点名的 provider/model 覆盖此顺序。
- `SKILL.md:32`：生成前需要花费授权；Studio/host 自带审批卡时可跳过重复文本确认；外部 MCP host 没有审批控件时，先说明资产清单（模态、数量/时长、provider/model）并询问。
- `SKILL.md:38-45`：新生成先读 planning/setup/jobs；提交后读 inspection；MCP-only 客户端读 `openmotion://workflow/media/start`。

#### `openmotion-video` 的声音规范

- `skills/openmotion-video/SKILL.md:22-28`：五个路由（director/production/template-to-video/recreate/video-to-template）；`production` 覆盖已有工程的局部编辑、音频替换、预览、故障排查、导出。
- `references/shared/sound.md:7-11`：声音制作与受限修改；生成模型不能保证精确时序时，先获得音频再剪辑编排；声音调整不得偷偷移动画面。
- `sound.md:15-17`：跨镜配乐默认同一音源连续区间，只裁头尾并淡入淡出；换镜保持音源时间/节拍/尾音连续；叙事换章或有意急停才中间剪接。
- `sound.md:27`：没有可靠音频感知能力时，交付可试听对比并标出限制；不能凭 RMS/峰值/声部数量宣称“更有情绪/更自然/听感提升”。
- `sound.md:42`：交付分别记录“时间对应已核对”和“正常速度声画体验已听看”；后者未完成时明确未验证。
- `sound.md:50-53`：TTS 时间元数据只有 `opendesign` Cloud Key 会写入 `job.result`（字符级 `alignment` 或句/词级 `sentences`）；`account`、`fal`、`wavespeed`、`atlascloud`、OpenAI 兼容接口都不保存时间戳；无时间戳通道应按句/拍分段生成，对每段跑 `ffprobe` + `ffmpeg -af silencedetect`；已有口播但缺时间轴时先走转写或导入 SRT/VTT，禁止把音频 base64 喂给文本视觉模型。
- `sound.md:57-60`：字幕写入可编辑原生字幕层；句级 `caption_add`；逐词高亮仅在严格匹配的词级时间戳 + 真实 `sourcePath` 时使用。

#### `openmotion-game` 的封面/预告片/音频

- `references/game-flow.md:54`：`openmotion_game_capture_cover` 只截游戏 canvas/`#game` 1280×720 到 `assets/cover.png`；`openmotion_game_update_meta` 强制 ≥960×540、16:9 ±5%。
- `references/game-flow.md:67-69`：trailer 仅在本地发布后、用户要求时调用；录 3 段 5 秒无头片段，构建可编辑 Motion 工程，导出无声 MP4；报告 `projectId`/`status`/`videoUrl`。
- `references/game-audio.md:5`：每个可玩游戏都需要响应式 SFX + 循环 BGM（除非明确要求静音）；通过 live capabilities 生成音乐/语音/签名 SFX；Web Audio 做即时 UI 微音效与离线兜底。
- `game-audio.md:9-16`：BGM `music`（`elevenlabs-music-v2`）、SFX `sound-effects`（`elevenlabs-sound-v3`，prompt ≤400 字符/硬上限 450，`duration_seconds` 0.5–30，`loop`，`prompt_influence` 0–1）、语音 `speech`（`elevenlabs-v3`、`byteplus-tts-2`）；只在 live discovery 返回时使用；不要从 vendor 名猜模式。
- `game-audio.md:32-38`：voiceBus -6 dBFS、sfxBus -10 到 -12、musicBus -18 到 -20，duck 约 6 dB，true peak ≤ -3 dBFS；headless playtest 不验证可听质量，最终报告要标“未验证听感”。

**判定（Skill 层）**：作为 agent instructions 可读、可借鉴；作为运行时库不成立。对 AMR 阶段，只有 `openmotion-media` 的 provider/花费/时序规则和 `sound.md:27,42` 的“时间证据 vs 听感证据”纪律值得采用。

---

## 3. Trailer / cover / video generation

### 3.1 Trailer：只有游戏 trailer，没有通用 trailer 生成器

#### 实现链

1. **入口**：`openmotion_game_trailer` 的 `start`/`status`；路由在 `game-projects.ts:2723`，HTTP 在 `game-projects.ts:2818`、`:2917`。
2. **前置**：游戏必须 `ready` 或 `published`；不能是 external；必须先通过 `validate`（`game-projects.ts:2175-2179`）。
3. **状态机**：`recording → composing → rendering → ready`，失败可到 `failed`；状态转换只允许单向或 running→failed（`game-projects.ts:1059-1061`）；持久化 `trailer/job.json`，带 `runId`/`ownerPid`，重启后可判断中断（`game-projects.ts:2145-2197`）。
4. **录制**：`recordTrailer()` 先检查本地 ffmpeg (`-version`)，不存在则报错且**不下载**（`game-projects.ts:2198-2203`）。`recordGameClips()` 用无头 Chrome 打开游戏，等待 `canvas`/`#game`，2 秒后开始；循环 3 次，每次最长 5 秒；优先 `page.screencast()` 录 WebM 30fps，再 ffmpeg 转 H.264/yuv420p/1280×720/`-t 5`/`-an`；不支持 screencast 时退化为真实页面截图序列（约 10fps）再编码（`game-projects.ts:2318-2357`）。
5. **合成**：`composeTrailer()` 通过 `Phase1Service.call('openmotion_create_project', {projectType:'natural_language', ...})` 创建可编辑 Motion 工程；导入 clips 到 `assets/gameplay-N.mp4`；封面优先用 `game.json.cover`，否则用第一段 clip 的 0.5 秒帧生成 `trailer/poster.png`；写入 `gameTrailerComposition()` 生成的 `index.html`、`compositions/title-card.html`、`compositions/end-card.html`、`trailer.json`（`game-projects.ts:2204-2229`）。
6. **渲染**：`renderTrailer()` 预检 pinned Hyperframes 0.9.7、GSAP、Studio dist、native export 能力；**不安装任何东西**；调用 `project.requestExport(revision, {phase1:true, audio:'silent', requestId})`；在 30 分钟循环里查 job，pending 时主动 `renderNext()`，completed 返回 `project.exportPath()`（`game-projects.ts:2230-2250`）。
7. **交付**：复制到 `trailer/trailer.mp4`，`videoUrl = /api/games/<id>/play/trailer/trailer.mp4`（`game-projects.ts:2191-2192`）。

#### 时间结构

`gameTrailerComposition()`（`game-projects.ts:1026-1052`）：

| clips | 每段时长 | 标题卡 | 片尾卡 | 总时长 |
| --- | --- | --- | --- | --- |
| 3 | 4.5 秒 | 3 秒 | 2.5 秒 | **19.0 秒** |
| 2 | 5 秒 | 3 秒 | 2.5 秒 | **15.5 秒** |

- 输出固定 1280×720、30fps；`data-fps="30"`（`game-projects.ts:1050`）。
- 标题卡 3 秒；片尾卡 2.5 秒，含 `Play now` + 标题 + 控制说明（`game-projects.ts:1047-1048`）。
- 封面图在 0–3 秒作为底层 `img#cover`；每个 gameplay 片段 `muted playsinline`，`object-fit:cover`（`game-projects.ts:1035`、`:1050`）。
- 配文取 genre label、描述前 100 字、multiplayer 文案（`game-projects.ts:1033`）。
- 画面用 GSAP `tl.fromTo`；`window.__timelines[id]` 注册；子 composition 通过 `data-composition-src="compositions/<id>.html"` 挂载（`game-projects.ts:1045`、`:1049`）。

#### 输入/输出

- 输入：`gameId`（ready/published、可本地录制、通过 validate）；可选 `action=start|status`。
- 中间产物：`trailer/job.json`、`trailer/clips/<runId>-N.mp4`、`trailer/poster.png`、可编辑 Motion 工程（projectId）。
- 输出：`trailer/trailer.mp4`；`GameTrailer` 状态对象含 `status/progress/clips/projectId/videoUrl/error`。

#### 外部依赖

- 无头 Chrome/Puppeteer（`puppeteer-core`；`game-projects.ts:2359` 起创建隔离浏览器/临时 room server）。
- FFmpeg（录制转码、封面抓帧）。
- Hyperframes 0.9.7 + GSAP + native export 组件（`game-projects.ts:2230-2237`）。
- `Phase1Service`/`WorkspaceStore`/`openmotion_create_project` 项目服务（`game-projects.ts:2205-2207`）。
- 不是通用模型：没有调用 text-to-video；片段来自真实游戏画面。

#### 对 AMR 的可用性

- **不可直接复用**：它要求一个可玩、已发布、可无头启动的 HTML 游戏；AMR 媒体生成阶段通常没有这个对象。
- **不可作为通用 trailer API**：`openmotion_game_trailer` 的 schema/路由与游戏 ID 绑定；没有“输入一组 clip/文案 → 输出 trailer”的公共接口。
- **可参考**：19 秒结构（3 秒标题 + 3×4.5 秒亮点 + 2.5 秒 CTA）、固定 30fps/1280×720、静音、封面 0.5 秒抓帧、状态机阶段命名。若未来需要 trailer，应在 `media plan` 中显式定义时长/镜头/音频策略，用 FFmpeg 渲染，不引入游戏服务。

**判定：reject 作为 pipeline 依赖；optional 仅参考节奏结构。**

### 3.2 Cover：四条不同路径，只有一条属于视频交付

| 路径 | 实现/位置 | 输入 | 输出 | 适用范围 | 判定 |
| --- | --- | --- | --- | --- | --- |
| 游戏 canvas 封面 | `openmotion_game_capture_cover`（`game-projects.ts:2291-2298`；`game-flow.md:54`） | 运行中的游戏、可选操作脚本、delay | `assets/cover.png` 1280×720，canvas/`#game` | 游戏卡片/商店 | reject 用于视频 |
| trailer 内封面 | `composeTrailer()`（`game-projects.ts:2216-2224`） | `game.json.cover` 或第一段 clip 0.5 秒帧 | 工程内 `assets/cover.*` | 游戏 trailer | reject 作为通用封面 |
| 最终视频海报 | `inline-video.ts:290-309` | 已完成导出的 MP4 + 验证 SHA-256 | 首帧 JPEG，宽 ≤960，≤2 MiB，data URL | Codex 聊天播放 | reject（重复且更弱） |
| 模板商店封面 | `.agents/skills/opengame-template-cover`（`SKILL.md:21-33`；`export-cover.mjs:227-293`） | 外部生成的图像 | 900×1200 或 1280×720 WebP q90 | GameMasonry 模板/CMS | reject 用于视频；optional 参考安全区 |

**现有 `trndsttr-media` 已覆盖的更好路径**：

- `media render --poster-out --poster-at` 从输出时间线的指定秒抓 PNG，并校验尺寸等于输出尺寸，manifest 记录 `poster.sha256` 与命令（`media.py:587-611`）。这比 `inline-video.ts` 固定首帧更通用。
- 平台封面约束已记录在 `docs/TOPOLOGY.md:37`（YouTube `thumbnails.set` JPEG/PNG ≤50 MB；Vimeo picture/frame time；TikTok 只能 `video_cover_timestamp_ms`；X 无 API 字段；Pornhub 640×360 或自动选帧）。封面应是“平台字段 + 输出帧/独立图”的问题，不是游戏模板 3:4/16:9 的问题。

**判定：不要引入 `opengame-template-cover` 的尺寸/安全区作为视频封面契约。** 若需要设计型封面，走 AMR 图像生成（按平台比例）→ FFmpeg/ImageMagick 缩放裁剪 → `media probe`/`media verify`；若需要帧封面，继续用 `media render --poster-out`。

### 3.3 “Video generation”在两条链上含义不同

| 含义 | 实现 | 输入 | 输出 | 是否生成模型 |
| --- | --- | --- | --- | --- |
| **作者化渲染** | Hyperframes CLI `render`；`server.ts:208-241` | 手写 HTML/CSS/JS + GSAP 工程 | MP4/WebM/MOV/GIF/HLS/PNG 序列 | 否；是浏览器渲染 |
| **模型生成** | `openmotion-media` 的 `image`/`video` 能力；OpenDesign Cloud `/api/v1/media/videos/tasks` | prompt、可选首帧、duration/resolution/ratio | 生成的视频资产 | 是；Seedance/Wan 等 |
| **游戏 trailer** | `openmotion_game_trailer` | 真实游戏 + 3 段录屏 | 可编辑工程 + 静音 MP4 | 否；是录屏 + 合成 |
| **motion-package** | `packages/motion-package` | 文档/输入 | 校验后的包 | 否；无渲染 |

- `openmotion_create_project(projectType:'natural_language')` 只创建空白工程并记录 requirements/metadata；实际内容由 agent 写文件（`motion-projects.ts:361-431`）。`completeGeneration()` 要求内容相对初始版本有变化，且 `info.duration > 0`、lint 通过（`motion-projects.ts:742-775`）。**它不是 text-to-video 模型。**
- 真正的模型生成在 `openmotion-media`：`capability-registry.ts:587-607` 的 `native-audio` 是带同步环境声/对白/配乐的视频生成；`vision`/`video` 能力在 registry 其他条目。具体模型/端点见第 4.2 节。

**结论**：如果 AMR 阶段需要“从文案生成视频”，应接 OpenDesign Cloud/AMR 的 media video 端点；不要接 Hyperframes。若需要“作者化动效/标题卡/图文动画”，Hyperframes 是候选，但属于第二条 render 契约，默认拒绝。

---

## 4. Timeline / motion

### 4.1 Hyperframes 的 composition 契约

- 一个 composition 是 HTML 文件，用 `data-*` 属性表达时间，用 GSAP timeline 驱动动画，用 CSS 表达外观（`open-design/design-templates/hyperframes/SKILL.md:34`；同样适用于 opengame 的 pinned 0.9.7）。
- 根节点属性：`data-composition-id`、`data-start`、`data-duration`、`data-width`、`data-height`、`data-fps`；可嵌套 `data-composition-src` 子 composition；片段用 `data-track-index`、`data-media-start`（`game-projects.ts:1034-1050`）。
- 动画：`gsap.timeline({paused:true})`，注册到 `window.__timelines[<id>]`（`game-projects.ts:1045`）。
- 引擎读取：`snapshotExportExpectation()` 用 `@hyperframes/core` 的 parser 读取根 composition、`data-fps`、宽高/时长；根优先 `data-root="true"`，否则第一个根（`hyperframes.ts:123-140`）。
- 检查：`inspectProject('info'|'lint'|'timeline')`（`hyperframes.ts:112-121`）；`lint` 通过 `scripts/lint-project.mjs` 调用 `@hyperframes/core/lint` 的 `lintProject(dir, undefined, {host:'studio'})`（`scripts/lint-project.mjs:5-10`）。
- 导出前必须 lint；普通 warning 不阻断，root composition 结构错误阻断（`docs/hyperframes.md:39`）。`server.ts:189-202` 在渲染前再次 lint，失败可尝试修复字体后重试一次；仍失败则 `EXPORT_LINT_FAILED`。

### 4.2 这不是 `trndsttr-media` 的 timeline

- `motion-package` 明确“not an executable timeline”（`schema.json:4`），`MOTION.md:1-40` 是 Markdown 创作文档（`docs/motion-package-spec.md:76`）。
- `trndsttr-media` 的 `plan` 是“平台交付 profile + 编辑决策”的 manifest，不是镜头时间线；`render` 是单文件 FFmpeg 变换（`media.py:272-360`、`:536-633`）。它没有“镜头/轨道/关键帧”的模型。
- Hyperframes timeline 需要“作者写 HTML/GSAP”，而 AMR 媒体生成阶段是“模型产出素材 + 组装/交付”。两者不是同一层：前者是创作工具，后者是资产生成/交付管线。

**判定**：不要把 Hyperframes 的 `data-*`/GSAP timeline 引入 `media plan`。如果未来要支持“作者化动效”，应作为独立的、显式的子项目，而不是扩展 `plan` 的 schema。

---

## 5. Audio / music / voice / SFX

### 5.1 先分清两套音频能力

| 能力层 | 提供者 | 有什么 | 没有什么 | 依赖 |
| --- | --- | --- | --- | --- |
| **引擎本地 CLI** | Hyperframes 0.9.7 | `tts`、`transcribe`、`beats`、`audio`、`normalize-audio` | 音乐生成、音效生成 | Node、模型/运行时、FFmpeg；本地引擎离线需模型文件，`heygen` 引擎需 API |
| **OpenDesign/AMR 云端** | `openmotion-media` 的 `speech`/`music`/`sound-effects`/`native-audio` | 语音、音乐、音效、带声视频 | 本地离线；精确时序（除 `opendesign` TTS 外） | Cloud Key 或 OpenDesign/AMR 登录、额度/花费授权、HTTPS |

#### Hyperframes 本地 CLI（`environment_observed`，通过 `hyperframes help` 读取）

- `hyperframes tts`：本地 Kokoro-82M；`-o/--output` 默认 `speech.wav`；`-v/--voice` 默认 `af_heart`，列出 12 个 voice（含 `zf_xiaobei` 中文）；`-s/--speed`；`-l/--lang`（`en-us/en-gb/es/fr-fr/hi/it/pt-br/ja/zh`）；`--list`；`--json`。需要本地 kokoro-onnx 运行时/模型（安装方式未验证）；未执行生成。
- `hyperframes transcribe`：`<input>` 音频/视频或 `.json/.srt/.vtt`；`--engine auto|parakeet|whisper|heygen`；Parakeet 需 `hyperframes models install parakeet`；Whisper 默认 `small.en`，可选 `tiny.en/base.en/small.en/medium.en/small/medium/large-v3`；`--to srt|vtt`；`--json`；`--runtime-install`/`--no-runtime-install`；`--optional`。输出词级时间戳/SRT/VTT。
- `hyperframes beats`：检测项目音乐轨或单个音频/视频的节拍，写 `beats/<audio>.json`。
- `hyperframes audio`：测量声音在时间上的落点、hits、loudness、silence、envelope；可选 `beats/downbeats/bpm/sections/describe`；`--read` 读整段为 voice/effect/music lines；`--json`。这是“音频分析”，不是生成。
- `hyperframes normalize-audio`：把某个 clip 的 `data-volume` 调到绝对 LUFS 目标或匹配另一个 clip；`--write` 持久化到 `index.html`。
- `hyperframes render`：支持 `--start/--end`，输出片段携带该 span 的音频（`hyperframes help render`）；但 `server.ts:210` 的封装只调用 `--format mp4`，`game-projects.ts:2239` 强制 `audio:'silent'`。

**对 trndsttr 的意义**：`media loudness` 已经用 `ebur128` 做 EBU R128（`cli.py:192-202`）；`ffmpeg silencedetect` 可做静音区间。`beats`/`audio` 的分析能力是额外的，但需要引入 Hyperframes 运行时；`tts`/`transcribe` 是 FFmpeg 的真实空白，但本地模型安装/语言覆盖/质量需要单独验证（本报告未做）。

#### OpenDesign/AMR 云端能力（`documented`）

| capabilityId | 状态 | 模型/参数 | 端点 | 备注 |
| --- | --- | --- | --- | --- |
| `music` | live | `text-to-audio`；例如 `elevenlabs-music-v2`；`music_length_ms`（whole-second `duration` 映射） | `/api/v1/media/audio/music` | 无需 voice；`instrumental, no vocals` 应在 prompt 中说明；时长范围以 live catalogue 为准。 |
| `speech` | live | `text-to-speech`；`elevenlabs-v3`、`byteplus-tts-2`；`parameters.voice` | `/api/v1/media/audio/speech` | 中文可用 `byteplus-tts-2` + `zh_female_vv_uranus_bigtts`（示例，不是默认）。 |
| `sound-effects` | live | `elevenlabs-sound-v3`、`elevenlabs-sound-effects-v3`、`fal-ai/elevenlabs/sound-effects/v2`；prompt ≤400 字符（硬上限 450）；`duration_seconds` 0.5–30、`loop`、`prompt_influence` 0–1 | `/api/v1/media/audio/sound-effects` | 只在 live discovery 返回时使用；不要用 speech 模型做 SFX。 |
| `native-audio` | live | `forceAudio` 视频模型：`doubao-seedance-2-5-260628`、`magi-2`、`doubao-seedance-2-5-flash-261115`、`wan-2.7` | `/api/v1/media/videos/tasks` | 生成“带同步环境声/对白/配乐”的视频，不是独立音轨。 |
| `asr-transcribe` | live | service `asr-transcribe` | 内部 service | 用于转写；不是生成。 |
| `voice-clone` / `voice-changer` / `dubbing` / `stems` | `coming_soon` | 仅 GUI，MCP false | 无 | 不要写成可用能力。 |

调用链（`providers/opendesign.md:15,19,99-105,113-123`）：

1. 发现：`GET /api/v1/media/models?include_audio=true`，返回 `{models:[{model,kind,capabilities}]}`；`audio_speech`/`audio_music`/`audio_sound_effects` 都归一为 `modality:"audio"`。
2. 提交：按类型 POST `/api/v1/media/audio/speech`、`/audio/music`、`/audio/sound-effects`（视频走 `/videos/tasks`），返回 HTTP 202 + `task_id`。
3. 轮询：`GET /api/v1/media/audio/tasks/{task_id}` 或 `/videos/tasks/{task_id}`；等待 `queued/pending/running/processing/submitted`。
4. 取回：音频取 `assets[].url`（无需 Cloud Authorization）；视频成功后再用带认证的 `/videos/tasks/{task_id}/content` 下载。
5. 只有本地 `completed` + 已导入资产才算可用；生成完成不等于已插入时间线。

证据：

- `shared/capability-registry.ts:711-757`：`music`、`sound-effects`、`speech` 的 id/status/channels/executor/models。
- `shared/capability-registry.ts:587-607`：`native-audio` 的 `forceAudio: true` 与模型列表。
- `shared/capability-registry.ts:759-771`：`asr-transcribe`。
- `shared/capability-registry.ts:772-826`：`voice-clone`/`voice-changer`/`dubbing`/`stems` 均为 `coming_soon`、`mcp:false`。
- `gateway/opendesign.ts:134-178`：Cloud 与 Account 共用的请求构建；音频分支选择 `/audio/speech`、`/audio/sound-effects`、`/audio/music`；音乐把 whole-second `duration` 映射为 `music_length_ms`（`:157-160`）。
- `gateway/account.ts:332-337`：Account 的内置音频模型 `elevenlabs-v3`、`byteplus-tts-2`、`elevenlabs-music-v2`；注释说明 catalogue 尚未列出但这些端点接受。
- `skills/openmotion-media/references/providers/opendesign.md:49-55`：speech 请求模板与中文 voice 示例。
- `providers/opendesign.md:73-85`：music 与 sound-effects 请求模板；SFX prompt 长度/参数。
- `providers/opendesign.md:99-105`：wire 路径表（image/video/speech/music/SFX/3D/3D world）。
- `providers/opendesign.md:113-123`：提交返回 202 + `task_id`；轮询 `queued/pending/running/processing/submitted`；成功后取资产；视频走 `/content`；只有本地 `completed` + imported asset 才算可用。
- `providers/opendesign.md:146`：speech 结果元数据（ElevenLabs `alignment`、BytePlus `sentences`）保存在 `job.result`，由 `status` 返回。
- `docs/generation-options.md:22-24`：Cloud/account 视频 `generate_audio` 默认（Seedance 2.5 默认开；Wan 2.7/Magi 2 始终开）；speech 两个模型/voices；music 只可选 whole-second duration，映射 `music_length_ms`。
- `docs/provider-settings.md:37-41`：`vela` CLI/`AMR_HOME` 登录与凭据；这不是生成 API，是账号连接器。
- `gateway/account.ts:516-519`：`AMR_HOME`、`OPEN_DESIGN_AMR_PROFILE` 等环境；`gateway/account.ts:1685`/`:1776` 轮询 `/api/v1/media/videos/tasks/...` 与 `/api/v1/media/audio/tasks/...`。

### 5.2 时序与字幕的硬规则

- **只有 `opendesign` Cloud Key 的 TTS 返回时间元数据**：字符级 `alignment` 或句/词级 `sentences`；`account`（已登录的 OpenDesign Plus 账户）、`fal`、`wavespeed`、`atlascloud`、OpenAI 兼容接口都不保存 `job.result` 时间戳（`sound.md:50`；`planning.md:15`）。
- 无时间戳通道：不要整篇合成一条长音频；按句/拍分段生成；每段用 `ffprobe` + `ffmpeg -af silencedetect` 复核有效发声起止（`sound.md:51`）。
- 已有长口播但缺时间轴：不要重新生成 TTS；先查转写模型或导入 SRT/VTT；不要把音频 base64 塞给文本视觉模型（`sound.md:53`）。
- 字幕写入可编辑字幕层（`caption_add`），不要烘焙进像素；`caption_add` 只做加法偏移，不支持裁切/变速（`sound.md:57-60`）。
- 听感与时间证据分开：没有可靠音频感知能力时，不能凭 RMS/峰值/声部数宣称“更好”；未正常速度听看就标未验证（`sound.md:27`、`:42`）。

### 5.3 对 AMR 阶段的建议

- **默认路径不要生成音频**：`trndsttr-media` 当前没有音频生成/ASR；保持 `media loudness` 作为唯一音频 QC。
- **需要生成时**：先明确资产清单（模态、数量/时长、provider/model），获得 operator 花费授权；直连 OpenDesign Cloud/AMR 的 `/api/v1/media/audio/*` 或 `/videos/tasks`；下载后用 `ffprobe`/`ffmpeg` 检查，再进入 `media probe → plan → render → verify`。不要通过 `openmotion_*` MCP 工具。
- **provider 选择**：OpenDesign 可用时优先 `account`（已登录 OpenDesign 账户/Plus）再 `opendesign`（Cloud Key）；OpenDesign 不能做该类资产时才选 BYOK；用户点名的 provider/model 覆盖顺序（`openmotion-media/SKILL.md:30`）。`sound-effects` 的 provider 顺序在 registry 是 `opendesign`/`account`/`fal`（`capability-registry.ts:736-742`），以 live discovery 为准。
- **TTS 时序**：若字幕/剪辑要跟逐句对齐，优先 `opendesign` 以取得 `job.result` 时间戳；否则分段生成 + `silencedetect`。不要把“有音轨”当成“时间对齐已核对”。
- **音乐**：`music_length_ms` 是时长，不是节拍/段落控制；不要承诺精确卡点。需要节拍时用 `ffmpeg` 分析或人工试听，不要引入 Hyperframes `beats` 作为核心依赖。
- **音效**：短、少、服务动作；不要把每个转场都加 whoosh（`sound.md:41` 的同一原则）。
- **响度**：游戏音频的 -6/-10~-12/-18~-20 dBFS 是游戏混音目标（`game-audio.md:34`），不是视频平台交付标准；视频交付仍以 `media loudness` 的 EBU R128 测量为准。

**判定：optional + operator_required。** 能力真实存在，但不是零依赖、零密钥、零花费的本地能力；对默认 AMR 媒体生成阶段不应默认开启。

---

## 6. 映射到现有 probe → plan → render → verify

### 6.1 阶段对照

| 阶段 | `trndsttr-media`（现状） | opengame/Hyperframes（对照） | 关键差异 | 复用结论 |
| --- | --- | --- | --- | --- |
| probe | `media probe`：`ffprobe -show_streams -show_format -of json`，`sanitize_probe`（`media.py:199-212`） | `inspectProject('info')` 读工程元数据；`verifyExport` 内再跑 ffprobe（`hyperframes.ts:112-121`；`verify-export.ts:87-97`） | 前者是源文件探测；后者是“工程 → 导出规格”，且 `info` 依赖 Hyperframes parser。 | 不替换。只可借鉴“先记录期望规格再渲染”的顺序。 |
| plan | `media plan`：平台 profile + frame/fit/clip/poster 决策；输出 `action/reasons/decisions/expected`（`media.py:272-360`） | `snapshotExportExpectation`：从 HTML 的 `data-*` 读 width/height/duration/fps；`lint` 做结构校验（`hyperframes.ts:123-140`；`server.ts:189-202`） | 前者是“交付契约 + 编辑决策”；后者是“创作工程的结构规格”。`plan` 没有镜头/轨道概念，Hyperframes 没有平台 profile。 | 不合并。不要把 `data-*` 写进 `plan` schema。 |
| render | `media render`：单文件 FFmpeg filter graph；输出 + poster + manifest；`action=passthrough/remux/transcode`（`media.py:536-633`） | Hyperframes CLI `render`：HTML/GSAP → Chrome → MP4/WebM/MOV/GIF/HLS；`server.ts:210` 固定 `--format mp4`；`game-projects.ts:2230-2250` trailer 走项目服务 | 输入对象、工具链、失败阶段、输出格式都不同。 | **拒绝第二套 render 契约**。 |
| verify | `media verify`：`verify_probe` 检查 video stream/container/codec/pix_fmt/audio codec/max bytes/max duration（`media.py:452-529`）；`render` 内还检查 planned dimensions/codec/duration（`:508-529`） | `verifyExport`：mp4 container、单 h264/yuv420p、尺寸、fps、audio policy（silent/required/optional）、duration、full-decode、三次 seek、sha256、unchanged-file（`verify-export.ts:99-153`）；`inline-video.ts:256-279` 再做 job/version/hash 门 | 后者更深，但硬编码 MP4/H.264/AAC；前者支持平台容器/编码矩阵。 | **adopt 窄范围**：full-decode、三次 seek、unchanged-file；不采用其格式硬编码。 |

### 6.2 具体差异与风险

1. **probe 的语义不同**
   - `trndsttr` 的 probe 是“输入文件是什么”，用于 plan 决策；它不读创作工程。
   - Hyperframes 的 `info` 是“这个工程会导出成什么”，依赖 `data-composition-id`/`data-fps` 等；没有工程就没有这个阶段。
   - 复用 `inspectProject` 会把 Python CLI 绑到 `@hyperframes/core` parser 和 HTML 结构上；不可取。

2. **plan 的职责不同**
   - `trndsttr` 的 plan 输出 `expected`（width/height/video_codec/audio_codec/duration）和 `decisions`（frame/fit/clip/poster），并明确“不猜裁剪、编辑切点、发布权利、受众声明”（`README.md:31`）。
   - Hyperframes 的 `snapshotExportExpectation` 只抽取播放规格，且 `audio: 'optional'` 是固定值；它不做平台合规、码率、大小、封面、章节、字幕。
   - 把两者合并会让 plan 同时承担“创作规格”和“交付 profile”，不可维护。

3. **render 的输入对象不同**
   - `media render` 接受任意源文件，输出平台 profile；可 passthrough/remux，不一定重编码。
   - Hyperframes 只接受 HTML composition；必须 Chrome/Puppeteer + GSAP + pinned runtime；输出 MP4/WebM/MOV/GIF/HLS，但 `server.ts:210` 只走 MP4；`verifyExport` 只接受 MP4/H.264/AAC。
   - 即使 Hyperframes 能输出 WebM/MOV，opengame 的封装/验证也不覆盖；把它接进来等于同时接两套格式语义。

4. **verify 的严格度不同**
   - `trndsttr` 当前 `media verify` 只做 `verify_probe`，**没有 full-decode、没有 seek、没有 unchanged-file**；`render` 内做 planned checks，但仍不解码全片。
   - `verifyExport` 的 `full-decode` 用 `ffmpeg -xerror -err_detect explode -f null -` 统计帧数；三次 seek 用 `framemd5`；`unchanged-file` 比较 size/mtime/inode；`sha256` 记录在报告（`verify-export.ts:121-153`）。
   - 这些检查对 MP4/H.264/AAC 平台 profile 是直接可用的；对 WebM/MOV/其他编码需要放宽/参数化。建议作为 `media verify --deep` 或 `media render --strict` 的可选增强，而不是替换 `verify_probe`。

5. **身份绑定**
   - `inline-video.ts:256-279` 要求 completed job + verification passed + 文件 SHA-256 匹配才 `playable`；这比 `media verify` 的“读一次 ffprobe”更强。
   - `trndsttr` 的 `render` manifest 已记录 input/output/poster SHA-256（`media.py:613-632`），但 `verify` 命令不比较“校验前后文件是否变化”。可借鉴 `unchanged-file`，把“验证的文件就是交付的文件”写进证据。

### 6.3 建议的最小改动（不引入第二套 render）

- **adopt（窄）**：在 `media verify` 增加可选 `--deep`：
  - `full-decode`：`ffmpeg -v error -xerror -err_detect explode -i FILE -map 0:v:0 -map 0:a? -f null -`，统计帧数/解码错误；
  - `seek-first/middle/last`：用 `-ss` + `-frames:v 1 -f framemd5`；
  - `unchanged-file`：验证前后 `size/mtime/inode` 与 SHA-256；
  - 仅对 MP4/H.264/AAC 或显式支持的 profile 启用；失败报告写清 `check/reason`。
- **不改**：`probe`/`plan`/`render` 的输入输出 schema；不引入 HTML/GSAP；不引入 Chrome；不引入 npm。
- **可选证据格式**：如果要把创作 brief 带进交付，采用 `motion-package` 的 `MOTION.md:1-40` + `files[].sha256` 结构作为旁路文档；不要让它成为 `plan` 的机器 schema。

---

## 7. 复用边界与判定矩阵

### 7.1 判定

| 对象 | 判定 | 采用范围 | 明确不做 |
| --- | --- | --- | --- |
| `packages/motion-package` 工具链 | **optional** | 只参考 `MOTION.md:1-40`/`DESIGN.md:1-50`/`files[].sha256` 的文档与清单结构；可在研究/交付旁路使用。 | 不把 Node 工具链加入 Python 包；不把 `specVersion 0.2 draft` 当稳定契约；不把 `pack`/`lock` 当渲染验收。 |
| `product-story` 示例 | **reject**（作为能力/基准） | 仅作为写作样例。 | 不声称它“生成视频”；不把 silent/plan-only 当交付。 |
| `hyperframes.ts` + Hyperframes CLI | **reject** 核心；**optional** 外部分离 | 仅当需要作者化 HTML/GSAP 动效，且 operator 明确选择；输出 MP4 后重新走 `media probe/plan/verify`。 | 不进入 `media render`；不自动 `npm ci`/下载 Chrome；不把 `data-*` 写入 `plan`；不共用 `verifyExport` 作为平台 verify。 |
| `inline-video.ts` | **reject** | 仅参考 job/version/hash 身份门。 | 不引入 8 MiB/16 MiB 规则；不用 data URL 作为交付；不复制 WorkRounds 状态机。 |
| `openmotion_game_trailer`/`gameTrailerComposition` | **reject** 依赖；**optional** 结构参考 | 仅参考 19 秒节奏、30fps/1280×720、静音、0.5 秒封面抓帧。 | 不作为通用 trailer API；不引入游戏服务/无头 Chrome。 |
| `opengame-template-cover` | **reject** 视频封面；**optional** 清单参考 | 仅参考安全区/QA/IP 清洗的检查项。 | 不使用 900×1200/1280×720 作为视频封面契约；不引入 `sharp`。 |
| OpenDesign/AMR `music`/`speech`/`sound-effects` | **optional + operator_required** | 只在需要生成音频时，直连 `/api/v1/media/audio/*`；先授权，后生成；下载后 ffprobe/ffmpeg 检查。 | 不走 MCP；不默认开启；不把生成结果直接当“已对齐/已听验”。 |
| Hyperframes 本地 `tts`/`transcribe`/`beats`/`audio`/`normalize-audio` | **optional**（命令参考） | 仅作为能力清单/参数参考；若采用需单独评估运行时/模型/语言覆盖。 | 不把 Hyperframes 作为音频依赖；不重复 `media loudness`。 |
| `verifyExport` 深校验 | **adopt（窄）** | `full-decode`、三次 seek、`unchanged-file` 作为可选深校验。 | 不采用其 MP4/H.264/AAC 硬编码；不采用其 Hyperframes job 模型。 |

### 7.2 明确不引入第二套 render 约定

**理由汇总**：

1. **输入对象冲突**：`media render` 接受任意源文件；Hyperframes 只接受 HTML/GSAP 工程。把后者塞进前者需要新增工程创建、文件写入、lint、资源导入，超出“媒体生成/交付”的范围。
2. **工具链冲突**：Hyperframes 需要 Node + npm + Chrome/Puppeteer + pinned native 下载；`trndsttr-media` 的默认路径是 Python + FFmpeg，且明确“无 Python 运行时依赖或模型/API key 即可 probe/plan/render”（`README.md:15`）。
3. **验证语义冲突**：`verifyExport` 硬编码 MP4/H.264/AAC；`trndsttr` 的平台 profile 覆盖 mp4/mov/webm/mpegts 等（`docs/TOPOLOGY.md:33`）。合并会缩窄平台支持。
4. **plan 职责冲突**：Hyperframes 的 `snapshotExportExpectation` 是“播放规格”；`trndsttr` 的 `plan` 是“平台交付 + 编辑决策”。两者合并会让 `plan` 同时承担创作与合规。
5. **失败阶段/证据冲突**：Hyperframes 的 lint/render/verify 失败码、job 模型、Studio 生命周期与本仓库的 `render` manifest/exit code 不一致；双栈会让证据不可比。

**如果未来仍要引入，最低门槛**：

- 作为独立子命令/独立交付类型，显式命名（例如“作者化动效”），不伪装成 `media render`。
- 固定版本（Hyperframes 0.9.7 + GSAP 3.15.0），离线安装，禁止运行时 `npm ci`/下载；提供 `doctor` 检查。
- 输出必须是平台可接受的容器/编码；产出后必须重新 `media probe`、`media plan`、`media verify`，不得直接复用 Hyperframes 的验证报告作为平台证据。
- 不引入 MCP；不引入 Studio；不把 8 MiB data URL 作为交付。
- 只在 operator 明确选择且理解“这是第二条工具链”时启用。

### 7.3 对 AMR 媒体生成阶段的落地建议

1. **生成层**：若需要图像/视频/语音/音乐/音效，走 OpenDesign Cloud/AMR 的 media HTTP 能力；不要走 Hyperframes，也不要把 `openmotion_create_project` 当生成器。
2. **组装层**：用 FFmpeg 做剪辑、拼接、响度、字幕、封面；`media plan` 记录编辑决策；`media render` 产出平台文件；`media verify` 做技术校验。
3. **封面**：优先 `media render --poster-out --poster-at`；需要设计型封面时，用 AMR 图像生成按平台比例出图，再用 FFmpeg/ImageMagick 校验尺寸。
4. **trailer**：如果确实需要 15–19 秒 promo，定义为一个独立的编辑任务（真实片段 + 标题/CTA），用 FFmpeg 渲染；不要依赖游戏 trailer 服务。
5. **证据**：沿用 `trndsttr` 的 manifest + SHA-256；可选吸收 `verifyExport` 的深校验；不要把“Hyperframes lint 通过”或“job completed”当作平台交付成功。

---

## 8. 未验证、不可用与需要 operator 的事项

### 8.1 `unavailable`（本次未做/无法从只读环境确认）

- **未运行 Hyperframes render/Studio**：`hyperframes render`、`preview`、`lint` 的真实输出、Chrome 启动、超时行为均未实测；仅阅读源码与 `--help`。
- **未运行 trailer**：`openmotion_game_trailer` 的录屏、状态机、MP4 输出未实测；仅源码/测试文件证据。
- **未运行 OpenDesign/AMR 生成**：speech/music/SFX/video 的实际质量、延迟、错误码、计费均未测试；未读取任何 key。
- **未安装/未验证本地 TTS/ASR 模型**：Kokoro/Parakeet/Whisper 模型未下载；语言覆盖、中文质量、速度未验证。
- **未做听感验收**：没有正常速度听看，不能声称任何音频“更好/更自然/更同步”。
- **未跑完整测试套件**：只跑了 `motion-package check` 与示例 `plan.mjs`；未跑 `tests/motion-package.test.ts`、`tests/game-projects.test.ts`、`tests/verify-export.test.ts` 等。
- **未验证跨平台**：Chrome/Puppeteer、进程组终止、Windows `taskkill`、macOS 行为均未实测。

### 8.2 `operator_required`

- OpenDesign Cloud Key 或 OpenDesign/AMR 登录会话；工作区/额度/付费计划。
- 生成花费授权（资产清单、数量/时长、provider/model）。
- 声音/音乐/形象的版权与授权；用户提供的素材权限。
- 平台发布授权、账号、2FA/CAPTCHA、受众/合成媒体声明等（与媒体生成分开）。
- 若引入 Hyperframes：Chrome/FFmpeg/Node 运行时安装、许可证/ notice、版本 pin 与升级复测。

### 8.3 需要在集成前复核的点

- `hyperframes.ts` 的 `ensureRuntime()` 是否允许在目标环境执行 `npm ci`；`npm-runtime.mjs:139-160` 的下载域名/代理/离线策略。
- `verifyExport` 的 `full-decode` 对长视频的耗时；是否需要采样/超时策略。
- `openmotion-media` 的 live catalogue 是否真的返回 `music`/`speech`/`sound-effects`；模型名与参数会变，不能硬编码。
- `account`（已登录账户，AMR 后端）与 `opendesign`（Cloud Key）的鉴权/计费差异；`account` 的内置音频模型是否仍可用。
- 平台封面字段：YouTube/Vimeo/TikTok/X/Pornhub 的具体约束以 `platforms/*.json` 为准，不要用游戏封面规则替代。

---

## 9. 证据索引

### 9.1 源码/文档（`documented`，均为只读）

**motion-package**

- `packages/motion-package/package.json:2-8`
- `packages/motion-package/README.md:3,5,13,22,24,26`
- `packages/motion-package/index.mjs:61-110,112-126,128-151`
- `packages/motion-package/schema.json:4,7,44-62`
- `packages/motion-package/examples/product-story/motion-package.json:7-15,29-96`
- `packages/motion-package/examples/product-story/MOTION.md:4,24,28,30,36`
- `packages/motion-package/examples/product-story/SKILL.md:17,19`
- `packages/motion-package/examples/product-story/scripts/plan.mjs:19-23`
- `docs/motion-package-spec.md:3,9-16,22,26-41,76-88,118,149-151`
- `tests/motion-package.test.ts:28,61,74,91,115,133,153,166`

**Hyperframes**

- `hyperframes.ts:8,10-13,26-35,37-59,61-71,73-106,108-121,123-140,165-226`
- `package.json:7,64-81`
- `scripts/lint-project.mjs:5-21`
- `scripts/verify-export.ts:16-21,24-33,51-154`
- `scripts/npm-runtime.mjs:35-38,139-160,172-180`
- `scripts/runtime-assets.mjs:16-24`
- `server.ts:156-241`（尤其 `:189-202` lint、`:210` render、`:228-240` verify）
- `workspace.ts:595-607`
- `shared/export-spec.ts:1-17`
- `docs/hyperframes.md:3,25-29,37-45`
- `docs/inline-video.md:3-13,25-35`

**trailer / cover / inline**

- `game-projects.ts:1026-1052,2145-2197,2198-2203,2204-2229,2230-2250,2291-2298,2318-2357`
- `inline-video.ts:8-36,57-103,105-254,256-288,290-317`
- `README.md:317`（opengame，19 秒 trailer）
- `docs/mcp-phase1-tools.md:392`
- `docs/opengame-architecture.md:82,86`
- `.agents/skills/opengame-template-cover/SKILL.md:9,21-33,35-49,60-73,75-99`
- `.agents/skills/opengame-template-cover/scripts/export-cover.mjs:23-40,155-293`
- `skills/opengame/SKILL.md:8,30-31`（cover capture / trailers 的入口）

**audio**

- `shared/capability-registry.ts:587-607,711-757,759-771,772-826`
- `gateway/opendesign.ts:134-178`
- `gateway/account.ts:332-337,516-519,1685,1776`
- `skills/openmotion-media/SKILL.md:5-8,22,26,30,38-45`
- `skills/openmotion-media/references/planning.md:15-16`
- `skills/openmotion-media/references/jobs.md:21-25`
- `skills/openmotion-media/references/providers/opendesign.md:7-9,19,49-55,73-85,99-105,113-123,146`
- `skills/openmotion-video/references/shared/sound.md:27,42,50-53,57-60`
- `skills/openmotion-video/references/director/sound-narrative.md:7-32`
- `skills/openmotion-game/references/game-flow.md:54,67-69`
- `skills/openmotion-game/references/game-audio.md:5,9-18,32-38`
- `docs/generation-options.md:22-24`
- `docs/provider-settings.md:37-41`

**trndsttr 对照**

- `README.md:3-9,15`
- `docs/POSTURE.md:3,7-9,11-19,23-42`
- `docs/TOPOLOGY.md:9-25,31-42,46-66`
- `src/trndsttr_media/cli.py:69-92,143-189,192-202`
- `src/trndsttr_media/media.py:199-212,272-360,452-529,536-633`

### 9.1.1 外部参考 URL（由源码/文档直接给出）

- Hyperframes 代码与包结构：<https://github.com/heygen-com/hyperframes>（`docs/hyperframes.md:45`）
- Hyperframes Composition 格式：<https://github.com/heygen-com/hyperframes/blob/main/skills/hyperframes/references/format.md>（`docs/hyperframes.md:45`）
- Hyperframes Studio CLI：<https://github.com/heygen-com/hyperframes/blob/main/packages/cli/src/commands/preview.ts>（`docs/hyperframes.md:45`）
- OpenDesign Cloud 控制台：<https://open-design.ai/cloud/dashboard>（`skills/openmotion-media/references/providers/opendesign.md:7`）
- OpenDesign Cloud API 文档（仅在 live schema 缺失/参数 400/422 时作为例外查询）：<https://open-design.ai/help/cloud-api>（`providers/opendesign.md:27`）
- OpenDesign Cloud 媒体契约的集成边界：`providers/opendesign.md:142-146`（该文件声明“没有公开的逐端点规范”，以上为提供的测试期契约）

### 9.2 本地执行（`environment_observed` / `empirically_tested`）

| 命令/检查 | 结果 | 标签 |
| --- | --- | --- |
| `git -C /home/vgpnk/Projects/opengame rev-parse --short HEAD` | `7b63a6b46` | `environment_observed` |
| `git -C /fast/scratch/opendesign/open-design rev-parse --short HEAD` | `5898d2fe` | `environment_observed` |
| `jq .version /fast/scratch/opendesign/open-design/package.json` | `0.27.4` | `environment_observed` |
| `node -e require('./node_modules/hyperframes/package.json').version` | `0.9.7` | `environment_observed` |
| `node -e require('sharp').versions.sharp` | `0.35.5` | `environment_observed` |
| `node -v` | `v24.23.0` | `environment_observed` |
| `ffmpeg -version` | `ffmpeg version n9.0.2` | `environment_observed` |
| `node packages/motion-package/cli.mjs check packages/motion-package/examples/product-story` | `{ok:true, files:12}`，exit 0 | `empirically_tested` |
| `node .../scripts/plan.mjs .../presets/product.json` | `status:"plan-only"`, `audio:"silent"`，exit 0 | `empirically_tested` |
| `node node_modules/hyperframes/bin/hyperframes.mjs --help` | 列出 `tts/transcribe/beats/audio/normalize-audio/render/lint/...` | `environment_observed` |
| `hyperframes help tts/transcribe/audio/beats/normalize-audio/render` | 读取参数/依赖/限制；未执行生成 | `environment_observed` |
| `test -e hyperframes.ts` 等在 `open-design` | 均不存在 | `environment_observed` |

### 9.3 变更与合规

- 本报告只读；**未修改** `/home/vgpnk/Projects/opengame` 或 `/fast/scratch/opendesign/open-design`。
- 未运行 live generation、未登录、未读取/打印密钥、未产生费用。
- 未执行 `npm ci`、未下载模型/浏览器。
- 未提交任何 Git 变更。
- 本次未安装/升级任何工具；因此没有 tool install/update 记录。

---

## 10. 一句话交付

**AMR 媒体生成阶段可以把 OpenDesign/AMR 当作“资产生成 provider”，把 FFmpeg 当作唯一的 render 契约；不要把 Hyperframes 作为第二套 render 栈，也不要把 `motion-package`、`inline-video`、游戏 trailer/cover 当作通用媒体能力。** 唯一值得直接吸收的是 `verifyExport` 的深校验语义（full-decode、三次 seek、unchanged-file），作为 `media verify` 的可选增强。
