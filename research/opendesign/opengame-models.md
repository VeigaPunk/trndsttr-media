# `@openmotion/multimodal-models` 侦察报告（trndsttr-media · AMR 媒体生成阶段）

- **侦察对象**：`/home/vgpnk/Projects/opengame/packages/multimodal-models`（下称 `mm`）。
- **只读源**：`/home/vgpnk/Projects/opengame`（下称 `opengame`）、`/fast/scratch/opendesign/open-design`（下称 `open-design`）。
- **目标工作树**：`/home/vgpnk/Projects/worktrees/ytchan-gen-recon`；本文件是唯一写入。
- **快照**：`mm/data/index.json` `generatedAt=2026-11-23T12:30:54.579Z`，`syncScope=flagship`；curated 生成器日期 `2026-11-23T00:00:00.000Z`。今天 2026-12-11，快照约 18 天旧。
- **证据标签**（按 `docs/POSTURE.md`）：`documented` 当前源码/官方来源；`environment_observed` 本地文件/命令/只读请求返回的状态；`empirically_tested` 本会话执行的具名本地断言；`unavailable` 本包无此能力或本地缺少前置；`operator_required` 需要账号/权利/授权判断。推断一律显式标 `[INFERENCE]`。
- **总判决**：**optional（只读数据/参数参考）**。它不是 provider 客户端，不发起任何生成请求；不能作为 AMR 契约。作为运行时依赖对 Python 项目 **reject**；作为离线模型目录与参数词表 **optional**。pipeline 逐阶段：`source optional / cover optional / clip optional / captions reject / metadata reject / verify reject`。

---

## 0. 方法与边界

本报告只做静态阅读、本地 JSON 统计和**本地纯函数**执行；没有访问任何 provider、没有读取或打印密钥、没有运行 live generation、没有提交。

本会话的可执行断言仅两类（其余为静态源码阅读，标 `documented`）：

1. 用 `jq` 读取 `mm/data/providers/*.json` 与 `mm/data/index.json`（`environment_observed`）。
2. 用 fnm 的 Node 24.23.0 执行 `node --experimental-strip-types` 调用 `loadRegistry()`、`getEndpoint()`、`validateModelParameters()`、`toOpenMotionGenerationOptions()`、`buildCuratedShard()`（`empirically_tested`，无网络、无密钥、无生成）。命令与输出见 §8.3。

未做的事：未运行 `npm test`/`tsc`/`sync`（会触碰完整检查或写数据）；未调用 `https://amr-api.open-design.ai`；未验证模型计费、账号权限与真实可用性（`operator_required`）。

---

## 1. 包身份与依赖

| 属性 | 值 | 标签 | 证据 |
| --- | --- | --- | --- |
| 包名 / 版本 | `@openmotion/multimodal-models` / `0.1.0` | documented | `opengame/packages/multimodal-models/package.json:2-3` |
| 发布状态 | `private: true`，不是 npm 公开包 | documented | 同上 `:4` |
| 模块格式 | ESM (`"type": "module"`)，导出 `./src/*.ts` 源码而非构建产物 | documented | 同上 `:5,8-16` |
| 许可 | `Apache-2.0`；仓库根 `LICENSE` 同为 Apache-2.0 | documented + environment_observed | `mm/package.json:7`；`opengame/LICENSE` 第 1-3 行 |
| 运行时依赖 | 无 `dependencies`、无 `devDependencies`；仅脚本 | documented | `mm/package.json:1-24` |
| 运行方式 | `node --experimental-strip-types`（不编译、不打包） | documented | `mm/package.json:18-22` |
| Node 要求 | 根工作区 `engines.node >= 22.18.0`；本机 `v24.23.0` | documented + environment_observed | `opengame/package.json` engines；`node --version` |
| 对外 API | `schema`、`normalize`、`query`、`sources`、`curated`、`data/index.json`、根入口 | documented | `mm/package.json:8-16` |

### 1.1 它是什么

- **静态模型注册表 + TypeScript 类型契约 + 参数归一化/校验 + OpenMotion `GenerationOptions` 桥**。README 自述为 "standalone, zero-dependency, live-syncable multimodal AI model database and TypeScript contract"。`[documented]`（`mm/README.md:3`）
- 数据以 **JSON shard** 持久化：`data/index.json` 是 manifest/聚合统计，`data/providers/*.json` 是按来源分片。`[documented]`（`mm/src/sync.ts:149-181`）
- 同步只需只读 `GET` 公开目录；唯一可选密钥是 Replicate 的 `REPLICATE_API_TOKEN`。`[documented]`（`mm/README.md:104`；`mm/src/sources.ts:748`）

### 1.2 它不是什么（关键边界）

| 不是 | 证据 | 标签 |
| --- | --- | --- |
| 不是生成客户端：没有 `generate`/`submit`/`poll`/`download` 函数 | `src/index.ts:1-6` 只导出 schema/normalize/curated/sources/query/sync；`src/query.ts` 无网络调用 | documented |
| 不是 provider adapter：`ProviderProtocol` 只是分类枚举，包内无实现 | `src/schema.ts:279-296`；全包 `fetch(` 仅出现在 `src/sources.ts` 的同步路径 | documented |
| 不读取/持有密钥：`authEnv` 是字符串元数据，不是读取逻辑 | `src/schema.ts:306`；`src/curated.ts:42` | documented |
| 不是 AMR schema 的权威：OpenDesign 端点参数由本仓库 UI 层派生 | `src/curated.ts:319-337`；`gateway/opendesign.ts:20` TODO | documented |
| 不是 understanding/ASR 目录 | `src/sources.ts:508-509` 只保留 image/video/audio 输出；`src/normalize.ts:679` 排除 `to-text/caption/ocr/...` | documented |

> `[INFERENCE]` 该包的 "live-syncable" 只对 `fal`、`atlascloud`、`models-dev`、`openrouter`、`replicate`（可选 token）成立；**OpenDesign 没有同步器**。见 §3.5。

---

## 2. API 形状

### 2.1 读取与查询（纯本地）

| API | 输入 | 输出 | 网络/副作用 | 证据 |
| --- | --- | --- | --- | --- |
| `loadRegistry({dataDir?, forceReload?})` | 可选数据目录；默认包内 `data/` | `MultimodalRegistry` | 读 JSON；有进程内缓存 | `src/query.ts:74-93` |
| `createRegistryFromShards(shards, meta?)` | shard 数组 | `MultimodalRegistry` | 纯函数，浏览器可用 | `src/query.ts:34-69` |
| `listEndpoints(filter?)` | modality/task/provider/family/creator/schemaQuality/detailedSchemaOnly/capabilities/param/query | `ModelEndpointEntry[]` | 纯函数 | `src/query.ts:99-160` |
| `getEndpoint(idOrAlias)` | 完整 `provider:endpointId`、canonical id、裸 endpointId | 最匹配端点或 `undefined` | 纯函数 | `src/query.ts:208-231` |
| `getCanonicalModel(idOrAlias)` | canonical id / display name / endpoint alias | `CanonicalModelRecord` | 纯函数 | `src/query.ts:233-245` |
| `searchModels(query, opts?)` | token 搜索 + modality/limit/canonical | 端点或 canonical 记录 | 纯函数 | `src/query.ts:247-291` |
| `validateModelParameters(endpointOrId, input, {strictUnknown?})` | canonical `StandardParameterKey` 或 wire key | `{valid, issues, defaults, resolvedPayload}` | 纯函数 | `src/query.ts:329-501` |
| `compareModels(ids)` / `formatComparisonMarkdown` | 2+ 端点/canonical | 行矩阵 / Markdown | 纯函数 | `src/query.ts:538-613` |
| `toOpenMotionGenerationOptions(endpoint)` | 单个端点 | `{delivery: 'provider' 或 'prompt', fields: GenerationOption[]}` | 纯函数 | `src/query.ts:618-705` |
| `runSync({scope, outputDir?, fetcher?, sources?, dryRun?})` | 同步范围/输出目录/注入 fetcher | manifest + shards + reports；非 dry-run 写 `data/` | **唯一内置的同步编排入口**（单个 `syncXxxSource` 也可直接调用） | `src/sync.ts:74-184` |

注册表结构：`providers`、`endpoints`、`canonicalModels`、`sources`、`stats`（`src/schema.ts:414-423`）。端点主键固定为 `<provider>:<endpointId>`（`src/schema.ts:311-312`）。

### 2.2 参数校验的真实语义

`validateModelParameters` 做四类事（`src/query.ts:352-493`）：

1. **键翻译**：若输入是 wire key 直接保留；否则通过 `standardParameterMap` 把 canonical key 翻成 wire key（`:352-375`）。
2. **未知字段**：默认**透传**到 `resolvedPayload`；只有 `strictUnknown: true` 才报 `unknown_parameter`（`:366-374`）。这意味着它**不是严格 schema 守门员**。
3. **约束检查**：required、type、enum、min/max、minItems/maxItems、minLength/maxLength、跨字段 `requires`（`:377-493`）。
4. **默认值**：`defaults` 单独返回，不注入 `resolvedPayload`（`:345-350`）。

### 2.3 OpenMotion 桥的真实语义

`toOpenMotionGenerationOptions` 跳过 `prompt`、array/object、以及 `inputImage/endImage/maskImage/inputVideo/inputAudio`（`src/query.ts:621-625`）；`delivery: 'prompt'` 仅在 provider 是 `codex` 或 tag 含 `prompt-delivery` 时出现（`:701-702`）。其余情况一律 `delivery: 'provider'`。它输出的是 **UI 控件描述**，不是请求体。

### 2.4 CLI

`stats`、`list`、`search`、`inspect`、`compare`、`validate`（`src/cli.ts:21-31,44+`）。没有生成、上传、轮询、产物下载命令。`[documented]`

---

## 3. 数据面（持久化快照）

### 3.1 总量

以 `mm/data/index.json` 的 `stats` 为准，并用 `jq` 复核一致：

| 指标 | 值 | 标签 |
| --- | --- | --- |
| endpoints | **738** | environment_observed |
| canonical models | **241** | environment_observed |
| 有详细参数 schema | **213** | environment_observed |
| image / video / audio / 3D 端点 | **361 / 270 / 103 / 4** | environment_observed |
| schema 质量 | `openapi-live` 188；`verified-curated` 25；`catalog-metadata` 525 | environment_observed |
| providers | **51**：curated 11、fal 1、atlascloud 1、openrouter 1、models-dev 37 | environment_observed |
| pricing 非空 | 285（curated **0**） | environment_observed |
| docsUrl 非空 | 725 | environment_observed |
| status | active 707；deprecated 31 | environment_observed |

按 modality 的详细 schema 分布：image 101/361、video 98/270、audio **10/103**、3D 4/4。`[environment_observed]`（`jq -s` 聚合）

> 含义：**audio 的详细 schema 覆盖极薄**，且 100 个 audio 端点是 `text-to-music`，其中 93 个只有 `catalog-metadata`。`[environment_observed]`

### 3.2 task 覆盖：schema 声明 27 个，数据只出现 17 个

`MULTIMODAL_TASKS` 声明 27 个任务（`src/schema.ts:30-62`；本会话用 `MULTIMODAL_TASKS.length` 复核为 27）。持久化数据中实际出现的 `tasks[]` 计数（同一端点可多任务）：

| task | 端点数 | 标签 |
| --- | --- | --- |
| text-to-image | 278 | environment_observed |
| text-to-video | 123 | environment_observed |
| image-to-video | 106 | environment_observed |
| text-to-music | 100 | environment_observed |
| image-edit | 93 | environment_observed |
| image-to-image | 80 | environment_observed |
| reference-to-video | 39 | environment_observed |
| first-last-frame-to-video | 7 | environment_observed |
| video-to-video | 7 | environment_observed |
| video-edit | 6 | environment_observed |
| layerize | 5 | environment_observed |
| inpainting | 3 | environment_observed |
| text-to-speech | 3 | environment_observed |
| video-extend | 3 | environment_observed |
| image-to-3d | 2 | environment_observed |
| remove-background | 2 | environment_observed |
| text-to-3d | 2 | environment_observed |

**0 端点的 task**（schema 有枚举，数据无）：`speech-to-text`、`text-to-sfx`、`voice-clone`、`voice-changer`、`audio-to-audio`、`stem-separation`、`lip-sync`、`upscale`、`relight`、`outpainting`。`[environment_observed + empirically_tested]`（`listEndpoints({task})` 分别为 0）

> 重要：**不能把 `MULTIMODAL_TASKS` 的枚举当作能力声明**。`speech-to-text` 与 `text-to-sfx` 在 schema 里存在，但数据里没有任何端点。

### 3.3 OpenDesign curated 端点：持久化 10 个，生成器 13 个

`data/providers/curated.json` 的 10 个 `opendesign:*` 端点（`jq` 输出）：

| endpoint | modality | primaryTask | 参数（wire key） | 参数数 |
| --- | --- | --- | --- | --- |
| `opendesign:gpt-image-2.6-flare` | image | text-to-image | prompt, quality, background, images | 4 |
| `opendesign:gpt-image-2.6-sunburst` | image | text-to-image | 同上 | 4 |
| `opendesign:seedream-5.5` | image | text-to-image | prompt, size, images | 3 |
| `opendesign:seedream-5.0-flash` | image | text-to-image | 同上 | 3 |
| `opendesign:doubao-seedance-2-5-260628` | video | text-to-video | prompt, ratio, resolution, duration, generate_audio, images | 6 |
| `opendesign:doubao-seedance-2-5-flash-261115` | video | text-to-video | 同上 | 6 |
| `opendesign:wan-2.7` | video | text-to-video | prompt, ratio, resolution, duration | 4 |
| `opendesign:elevenlabs-v3` | audio | text-to-speech | prompt, voice | 2 |
| `opendesign:byteplus-tts-2` | audio | text-to-speech | prompt, voice | 2 |
| `opendesign:elevenlabs-music-v2` | audio | text-to-music | prompt, duration | 2 |

`[environment_observed]`（`mm/data/providers/curated.json`）

源码生成器 `buildCuratedShard()` 生成 **28** 个 curated 端点，其中 `opendesign` **13** 个：比持久化多 `magi-2`（video）、`elevenlabs-sound-v3`、`elevenlabs-sound-effects-v3`（audio SFX）。`[empirically_tested]`（§8.3 命令 2）

- 这 13 个模型的源清单在 `shared/opendesign-models.ts:7-22`；4 个视频能力在 `shared/video-features.ts:24-57`。
- 生成器对每个模型用 `generationOptions(syntheticModel)` 派生参数（`src/curated.ts:319-337`），因此 **registry 的 OpenDesign 参数不是从 AMR 拉取的官方 schema**，而是 OpenMotion UI 选项的镜像。`[documented]`
- 生成器的 task 归类只区分 `model.mode === 'text-to-audio' → text-to-music`、否则 `text-to-speech`（`src/curated.ts:364-368`）；因此 `elevenlabs-sound-v3` / `elevenlabs-sound-effects-v3` 即使被生成，也会被标成 `text-to-music`，参数却是 SFX 的 `duration_seconds/loop/prompt_influence`（`shared/generation-options.ts:579-583`）。`[documented + empirically_tested]`

### 3.4 快照漂移与数据质量

| 问题 | 事实 | 标签 | 影响 |
| --- | --- | --- | --- |
| curated 快照落后于生成器 | 持久化 25 端点 / opendesign 10；生成器 28 / 13 | empirically_tested | `loadRegistry()` 看不到 `magi-2` 与两个 SFX 模型 |
| `supportsLiveSchema: true` 对 opendesign 未实现 | `curated.ts:43` 声明 true；`sources.ts` 只有 fal/atlascloud/models-dev/openrouter/replicate 五个同步器，`sync.ts:103-108` 也不含 opendesign | documented | 不要期待自动刷新 OpenDesign 目录 |
| 测试不抓 curated 漂移 | `tests/multimodal-models.test.ts:188-215` 只对生成器与 shared 清单做断言；`:296-380` 只断言 `>=100`/`>=50` 与少数旗舰模型 | documented | 25 vs 28 不会让测试失败 |
| models-dev 分类粗糙 | 78 个 audio 端点全部没有详细 schema；其中 50 个 displayName 含 `omni/audio/tts/voice/speech`，仍被默认标成 `text-to-music` 或 `text-to-speech` | environment_observed | 不能把 models.dev 的 audio 条目当能力真值 |
| AC 分类默认值 | `sources.ts:513-517` 在分类失败时按输出模态兜底：audio → `text-to-speech`，video → `text-to-video`，image → `text-to-image` | documented | 目录条目可能比真实能力更宽 |
| 无 pricing（curated） | curated 25 端点 `pricing` 全为空 | environment_observed | 不能据此做成本决策 |

### 3.5 数据来源与同步形状

| source | URL | 认证 | 端点/详细 | 状态 | 证据 |
| --- | --- | --- | --- | --- | --- |
| curated | 本地生成 | 无 | 25 / 25 | ok | `src/sync.ts:89-101`；`data/sources-report.json` |
| fal | `https://api.fal.ai/v1/models?...&expand=openapi-3.0` | 无 | 68 / 68 | partial（429） | `src/sources.ts:129-160`；报告 note |
| atlascloud | `https://api.atlascloud.ai/api/v1/models` | 无 | 282 / 120 | ok | `src/sources.ts:321-379` |
| models-dev | `https://models.dev/api.json` | 无 | 344 / 0 | ok | `src/sources.ts:490-509` |
| openrouter | `https://openrouter.ai/api/v1/models` | 无 | 19 / 0 | ok | `src/sources.ts:617-670` |
| replicate | Cog OpenAPI | `REPLICATE_API_TOKEN` | 0 / 0 | skipped | `src/sources.ts:748`；`README.md:104` |

`runSync` 写盘前把每个 shard 控制在 950 KiB（`src/sync.ts:24`），必要时截断描述（`:34-60`），最终写 `data/providers/*.json`、`data/index.json`、`data/sources-report.json`（`:159-181`）。`[documented]`

### 3.6 按能力的 provider 清单（只统计有详细 schema 的端点）

"详细"= `schemaQuality ∈ {openapi-live, verified-curated}`；`modelsdev-*` 是聚合网关 ID，不是原始厂商。`[environment_observed]`（`jq -s` 聚合）

| 能力 | 有详细 schema 的 provider | 详细端点 | 全部端点 | 备注 |
| --- | --- | --- | --- | --- |
| image 生成/编辑 | atlascloud, bfl, bytedance, codex, fal, google, ideogram, openai, opendesign, recraft（10） | 101 | 361 | 其余 image 端点来自 modelsdev-*（37 个聚合 provider）与 openrouter，全部只有目录元数据 |
| video 生成/编辑 | atlascloud, bytedance, fal, google, kling, openai, opendesign（7） | 98 | 270 | 覆盖 t2v/i2v/first-last-frame/reference/v2v/video-edit |
| music | atlascloud, opendesign, suno（3） | 7 | 100 | 24 个 provider 有 music 目录条目，但多数无 schema |
| voice / TTS | elevenlabs, opendesign（2） | 3 | 3 | `elevenlabs:eleven_v3` + 两个 `opendesign` TTS |
| SFX | 无（0） | 0 | 0 | 生成器另有 2 个 OpenDesign SFX，但未落盘且 task 错标 |
| understanding（图/视频/音频） | 无（0） | 0 | 0 | 设计上排除 text 输出，见 `sources.ts:508-509` |
| 3D | atlascloud（1） | 4 | 4 | 仅 `hunyuan3d-pro/rapid` 的 `text-to-3d` / `image-to-3d` 变体 |

> 这张表回答"providers 是谁"：**image/video 有多个真实 provider；music 的详细 schema 只有 3 个；voice 只有 2 个；SFX 与 understanding 是 0。** `[environment_observed]`

---

## 4. AMR / OpenDesign 路由关系

这一节区分三个容易混淆的层。**它们不是同一个东西。**

### 4.1 三层对照

| 层 | 位置 | 作用 | 与 `mm` 的关系 | 证据 |
| --- | --- | --- | --- | --- |
| OpenDesign **媒体 HTTP API（AMR）** | `https://amr-api.open-design.ai` | 模型目录、图片/视频/音频生成、资产上传 | `mm` 只把 `opendesign` 当作一个 provider 标签；无 HTTP 实现 | `opengame/gateway/opendesign.ts:19-21` |
| OpenDesign **daemon `/api/amr/*`** | `open-design/apps/daemon/src/routes/vela.ts` | **agent runtime 模型**目录（`vela model preset/list`），不是媒体 | 与 `mm` 无关 | `routes/vela.ts:1218-1252`；`runtimes/defs/amr.ts:577-606` |
| `@openmotion/multimodal-models` | `opengame/packages/multimodal-models` | 静态模型注册表 + 参数契约 | 自身 | `mm/README.md:3` |

> `[INFERENCE]` 名称歧义来源：opengame 把 OpenDesign 媒体主机命名为 `amr-api`；OpenDesign daemon 又把 agent 模型路由命名为 `/api/amr/models`。两者都叫 AMR，但一个是媒体 API 主机，一个是 agent runtime。不要把 `/api/amr/models` 当媒体目录。

> **Lead 补证（2026-12-11，`environment_observed`）**：本契约的官方 Cloud 文档与本机 live schema 使用 `https://amr-link.open-design.ai`，不是 opengame 默认的 `amr-api` 主机；两者路径都呈 `/api/v1/media/*`，但主机/凭证作用域不得互换。`GET https://amr-link.open-design.ai/api/v1/media/models?expand=schema` 返回 HTTP 200 和每模型 `endpoints/input_schema/capabilities/limits`。因此下文的 `expand=schema` “未提供”仅指 **opengame gateway 客户端尚未实现**，不是 AMR 服务端能力缺失。

### 4.2 AMR 媒体 API 的真实形状（opengame 调用侧）

| 操作 | 方法 + 路径 | 请求体/响应 | 证据 |
| --- | --- | --- | --- |
| 列模型 | `GET /api/v1/media/models?include_audio=true` | `{models:[{model,kind,enabled,...}]}`；媒体过滤接受 `image`/`video`/`audio`/`audio_speech`/`audio_music`/`audio_sound_effects`；3D 另筛 `3d_generations`/`world_generations` | `gateway/opendesign.ts:20-21,36-65,89-108` |
| 图片生成 | `POST /api/v1/media/images/generations` | `{model,prompt,output:{aspect_ratio,resolution},...}` | `gateway/opendesign.ts:166-172,182-192` |
| 图片编辑 | `POST /api/v1/media/images/edits` | 同上 + `images:[asset_id]` | 同上 |
| 视频任务 | `POST /api/v1/media/videos/tasks` | `{model,prompt,ratio,resolution,duration,generate_audio,images:[{asset_id,role:'first_frame'}]}` | `gateway/opendesign.ts:174-178` |
| 语音 | `POST /api/v1/media/audio/speech` | `{model,voice,parameters:{text,...}}` | `gateway/opendesign.ts:145-149` |
| 音效 | `POST /api/v1/media/audio/sound-effects` | `{model,parameters:{text,...}}` | `gateway/opendesign.ts:151-155` |
| 音乐 | `POST /api/v1/media/audio/music` | `{model,parameters:{prompt,music_length_ms,...}}`；秒→毫秒 | `gateway/opendesign.ts:157-164` |
| 资产上传 | `POST /api/v1/media/uploads` → `PUT upload_url` → `POST /api/v1/media/uploads/{asset_id}/commit` | 三步式；Bearer 只在 create/commit | `gateway/opendesign.ts:194-263` |

认证/幂等：`Authorization: Bearer <key>`（`gateway/opendesign.ts:276`）；`Idempotency-Key`；生产主机额外 `X-Source-Product: openmotion`、`X-OpenMotion-Job-Id`（`:26-31`）。`[documented]`

**opengame gateway 尚未提供的能力**：`expand=schema` 的全量参数发现仍是 TODO（`gateway/opendesign.ts:20`），所以该客户端当前只能拿目录行，不能拿完整参数 schema。`[documented + unavailable]`；AMR 服务端本身已返回 expand=schema，见上方 Lead 补证。

### 4.3 `mm` 与 AMR 的实际代码关系

| 关系 | 结论 | 证据 |
| --- | --- | --- |
| OpenDesign 仓库是否 import `mm` | **否**，在 `*.ts`/`*.json` 中 `grep -rn "multimodal-models"` 0 命中 | `open-design`（排除 `node_modules`） |
| opengame gateway 是否用 `mm` 生成 OpenDesign 请求 | **否**；`resolveRegistryGenerationOptions` 对 `opendesign`/`account` 直接 `return undefined`，只有其他 provider 才尝试 registry 桥 | `gateway/service.ts:159-173` |
| `mm` 的 `opendesign` curated 端点是否来自 AMR | **否**；来自 `shared/opendesign-models.ts` + `shared/generation-options.ts` 的 UI 选项 | `src/curated.ts:283-323` |
| 两套模型 ID 是否一致 | 前缀不同：`mm` 用 `opendesign:<裸 model id>`；OpenDesign 静态目录用 `vela/<id>` | `curated.json`；`open-design/apps/daemon/src/media/models.ts:87-96,161-165` |

> 结论：**代码层零共享**。`mm` 只能在"模型 ID/能力/参数的离线对照"层面参考；它不是 AMR 的客户端、不是 AMR 的 schema 源、也不是 OpenDesign daemon 的数据源。`[documented]`

### 4.4 OpenDesign daemon 侧（对照）

- 媒体目录：`GET /api/media/models`，返回静态 `IMAGE_MODELS`/`VIDEO_MODELS`/`AUDIO_MODELS_BY_KIND`；`?cloud=true` 时才走 `fetchVelaMediaCatalogue`。`[documented]`（`open-design/apps/daemon/src/routes/media.ts:691-722`）
- 静态目录的 audio 分类只有 `music/speech/sfx`，模型例：`elevenlabs-v3`、`elevenlabs-sfx`；与 `mm` 的 13 个 OpenDesign 模型清单**不是同一集合**。`[documented]`（`open-design/apps/daemon/src/media/models.ts:206-228`）
- 实际生成走 `vela` CLI：`vela media models --json`、`vela image/video ... --json`，不是直接 HTTP。`[documented]`（`open-design/apps/daemon/src/media/vela.ts:311-318`；`media/vela.ts` 的 `runVelaCommand`）
- `/api/amr/models` 是 agent 模型：`fetchVelaPresetModels` 调用 `vela model preset --format json`，`fetchVelaRemoteModelsWithRetry` 调用 `vela model list --all --format json`。`[documented]`（`open-design/apps/daemon/src/runtimes/defs/amr.ts:577-606`）

---

## 5. Pipeline 映射（trndsttr-media）

trndsttr 的 verdict 定义：`adopt` 是采用为依赖/基线；`optional` 是 niche 适用时使用、不是依赖；`reject` 是已有工具覆盖或结构不契合（`ytchan-gen-recon/docs/TOOLING.md:5`）。pipeline 阶段锚点：`--clip`（`src/trndsttr_media/media.py:260-268`）、`verify_probe`（`media.py:452+`）、`build_metadata`（`media.py:758+`）、平台 cover/captions 表（`docs/TOPOLOGY.md:37-38`）。

### 5.1 总表

| 阶段 | verdict | `mm` 能提供的 | 不能提供 / 阻断 | 证据 |
| --- | --- | --- | --- | --- |
| **source**（素材获取/生成） | **optional** | 738 端点离线目录；213 个有详细参数；canonical 参数词表；`validateModelParameters` 规则可参考 | 无生成 HTTP；OpenDesign 只 10 个可见端点且参数 2-6 个；快照旧 18 天；真实可用性需 AMR live 目录 | §2、§3.1、§4.2 |
| **cover**（封面） | **optional** | 4 个 image OpenDesign 端点；`quality/background/images` 或 `size/images` 参数；`aspectRatio` 词表 | registry 的 image 端点**没有 `aspect_ratio` 参数**；不生成图；封面仍应走本地 ImageMagick/libvips（工具表中为 optional）；生成式封面需另写 AMR `/images/generations` | `curated.json`；`docs/TOOLING.md:27-28` |
| **clip**（片段） | **optional** | 3 个持久化 video 端点（+1 个仅生成器可见）；ratio/resolution/duration/generate_audio 参数；duration 范围 | 不做裁剪/编码；生成式 clip 需 AMR `/videos/tasks`；本地 `--clip` 仍是 FFmpeg | `curated.json`；`media.py:260-268` |
| **captions**（字幕） | **reject** | 无 | 0 个 `speech-to-text` 端点；无 understanding/ASR；不读字幕文件；`caption` 被分类器排除 | `listEndpoints({task:'speech-to-text'})=0`；`sources.ts:508-509`；`normalize.ts:679` |
| **metadata**（平台元数据） | **reject** | 只有模型级 `description/tags/pricing`，没有平台字段 | 平台标题/描述/标签限制来自 trndsttr 的 `platforms/` profiles；`mm` 不生成也不校验 | `media.py:758+`；`platforms/*.json` |
| **verify**（本地校验） | **reject** | `validateModelParameters` 只校验**请求参数** | 不读媒体文件、不跑 ffprobe、不校验 codec/时长/解码 | `src/query.ts:329-501`；`media.py:452+` |

### 5.2 逐阶段说明

#### source — optional

可复用点：

1. **离线候选模型目录**：`listEndpoints({modality, task, detailedSchemaOnly:true})` 可筛出 image 101、video 98 个有详细 schema 的端点（`environment_observed`）。
2. **能力字段**：`supportsNativeAudio`、`supportsFirstLastFrame`、`duration`、`aspectRatios`、`resolutions` 等（`src/schema.ts:242-269`），可作为"这个模型能否做竖屏/带音频/首尾帧"的离线索引。
3. **参数词表**：`STANDARD_PARAMETER_KEYS`（`src/schema.ts:81-161`）与 `mapWireKeyToStandard`（`src/normalize.ts:17-182`）可作为 Python 侧自建参数模型的参考，但**不需要 import**。

不可复用点：

- 它不会"获取素材"或"生成素材"；source 的真实执行仍需 AMR HTTP 或现有 FFmpeg/下载链路。
- OpenDesign 的 10 个端点参数是 UI 派生（§3.3），不是 AMR 官方 schema；真实参数以 `GET /api/v1/media/models?include_audio=true` + 各生成端点的实际接受字段为准（`expand=schema` 仍 TODO）。
- 快照 18 天旧且 curated 漂移（`magi-2` 不可见），不能当"当前可用模型"清单。

**结论**：把它当"离线模型/参数索引"是 optional；当"source 生成器"是 reject。

#### cover — optional

- 持久化数据中的封面候选：`gpt-image-2.6-flare`、`gpt-image-2.6-sunburst`（4 参数：`prompt/quality/background/images`）、`seedream-5.5`、`seedream-5.0-flash`（3 参数：`prompt/size/images`）。`[environment_observed]`
- 关键限制：这两个家族在 registry 里**没有 `aspect_ratio` 参数**；封面的比例/分辨率实际由 AMR 的 `output:{aspect_ratio,resolution}` 决定（`gateway/opendesign.ts:182-192`）。因此 registry 不能替代 AMR 的封面比例契约。
- 但 trndsttr 的 cover 阶段已有两条本地路径：帧抓取 + ImageMagick/libvips（`docs/TOPOLOGY.md:37,60`；`docs/TOOLING.md:27-28` 把两者列为 optional，不是 adopt）。生成式封面是**新增能力**，不是 registry 的替代。
- 真正生成封面需要 AMR `/api/v1/media/images/generations`（`gateway/opendesign.ts:166-172`）与 API key；`mm` 不提供客户端。
- `[INFERENCE]` 若封面只用本地合成，`mm` 没有增量价值；若要做"AI 生成封面"，`mm` 只节省"选哪个模型/比例"的调研时间。

**结论**：optional；不阻断现有 cover 流程。

#### clip — optional

- trndsttr 的 `clip` 是**本地时间窗裁剪**（`media.py:260-268`；`cli.py:56-57`），与生成模型无关；这一层继续用 FFmpeg，`mm` 无贡献。
- 若目标是"生成式 clip"（text/image → video），持久化数据有 3 个 OpenDesign 视频端点：`doubao-seedance-2-5-260628`、`doubao-seedance-2-5-flash-261115`（6 参数：`prompt/ratio/resolution/duration/generate_audio/images`）、`wan-2.7`（4 参数：`prompt/ratio/resolution/duration`）；生成器另有 `magi-2`（5 参数：`prompt/ratio/resolution/duration/images`）。duration 范围由 `shared/video-features.ts:24-57` 提供（`[documented]`）。
- 仍需 AMR `/videos/tasks`（`gateway/opendesign.ts:174-178`）与 key；`mm` 不执行。
- 注意：`magi-2` 在持久化 registry 中 `getEndpoint('opendesign:magi-2') === undefined`（`[empirically_tested]`），不能假设它可用。

**结论**：optional；本地 clip 路径不受影响，生成式 clip 需另建客户端。

#### captions — reject

- `speech-to-text` 只在 `MULTIMODAL_TASKS` 枚举中出现（`src/schema.ts:52`），**数据 0 端点**（`[empirically_tested]`）。
- models-dev 同步明确只保留 `image/video/audio` 输出（`src/sources.ts:507-509`）；分类器明确排除 `to-text/llm/chat/embedding/rerank/training/detection/segmentation/ocr/caption`（`src/normalize.ts:679`）。因此 ASR/图像理解/视频理解**在设计上就不收录**。
- `mm` 不读 SRT/VTT、不做强制对齐、不做字幕烧录。
- trndsttr 的替代路径是 whisper.cpp 类本地 ASR（`research/tools/whisper-cpp.md` 已评估，当前标记 `unavailable(模型缺失)`，需另备 ggml 模型）与平台原生 captions（`docs/TOPOLOGY.md:38`）；`mm` 对这两条都没有增量。

**结论**：reject。captions 不应等待或依赖此包。

#### metadata — reject

- `ModelPricing`、`description`、`tags`、`docsUrl` 是**模型目录元数据**（`src/schema.ts:222-232,310-351`），不是平台发布元数据。
- trndsttr 的 metadata 是平台标题/描述/标签/隐私等，受 `platforms/*.json` 的 `metadata` 限制（`src/trndsttr_media/platforms.py:67-71`；`media.py:758+`）。
- `mm` 没有 title/description/tags 的平台约束，也没有发布语义。

**结论**：reject。不要在 metadata 阶段引入此包。

#### verify — reject（但可作生成请求预检的参考）

- `validateModelParameters` 的输入是"模型参数对象"，输出是 `{valid, issues, defaults, resolvedPayload}`（`src/query.ts:329-501`）；它不接触文件系统、不执行 ffprobe、不验证容器/编码/时长/解码。
- trndsttr 的 verify 是 `verify_probe`（`media.py:452+`），基于 ffprobe 的流/时长/解码断言；两者不在同一层。
- 唯一可迁移的是**参数预检规则**（type/enum/min/max/required/cross-field `requires`），可在 source/clip 生成前使用；这属于 source 的子步骤，不属于 verify。

**结论**：reject（作为 verify）；规则可作为 source/clip 的 optional 预检参考。

### 5.3 附加能力（voice / music / SFX / understanding）

| 能力 | 持久化可用 | 说明 | 标签 |
| --- | --- | --- | --- |
| voice / TTS | 3 个端点（`opendesign:elevenlabs-v3`、`opendesign:byteplus-tts-2`、`elevenlabs:eleven_v3`） | 两个 OpenDesign 端点只有 `prompt/voice`；`elevenlabs:eleven_v3` 有 stability/similarityBoost/speed/outputFormat（`curated.ts:771-795`） | environment_observed + documented |
| music | 2 个 curated（`opendesign:elevenlabs-music-v2`、`suno:chirp-v4`）+ 大量目录条目 | `opendesign` music 只有 `prompt/duration`；Suno 有 lyrics/instrumental/vocalGender | documented |
| SFX | **0 个持久化端点** | 生成器有 `elevenlabs-sound-v3`/`elevenlabs-sound-effects-v3`，但未落盘；且 task 会被标成 `text-to-music` | empirically_tested + documented |
| understanding | **0** | 无 image/video/audio understanding task；`caption` 被排除 | documented + environment_observed |

---

## 6. 复用 verdict

| 复用方式 | verdict | 理由 | 前置/备注 |
| --- | --- | --- | --- |
| Python 直接 `import` 该包 | **reject** | ESM + Node 22.18 + `.ts` 源码；trndsttr 是 Python 3.11+，无 Node 运行时依赖 | 引入 Node sidecar 得不偿失 |
| 用 Node CLI 做子进程查询 | **optional（不推荐）** | 每次 `node --experimental-strip-types` 启动；路径/版本耦合；只读结果可缓存 | 需 fnm Node ≥22.18 |
| 只读 `data/index.json` + `data/providers/*.json` | **optional（推荐）** | 纯 JSON、零依赖、Python `json` 即可；可只取 curated/fal/atlascloud | 固定 `generatedAt`；只读 |
| 把 `opendesign` curated 当 AMR 契约 | **reject** | 参数由 UI 层派生；opengame gateway 未接 `expand=schema`；10 vs 13 漂移 | 运行时以 AMR live expand=schema 为准 |
| 把 `mm` 当生成客户端 | **reject** | 无 generate/submit/poll/download；无认证 | 需另写 AMR HTTP 或复用 opengame gateway |
| 复用 `STANDARD_PARAMETER_KEYS` 词表 | **optional** | 词表稳定、跨 provider，适合 Python 自建参数模型 | 复制而非依赖；锁版本 |
| 作为模型选择/能力索引 | **optional** | 738 端点、213 详细；可筛 image/video/audio/3D | 只用 `openapi-live`/`verified-curated` |
| 作为 captions/metadata/verify 依赖 | **reject** | 无 ASR、无平台元数据、无文件校验 | 见 §5 |

### 6.1 推荐的集成路径（如果要用）

1. **只读 JSON**：在 trndsttr 里增加一个可选的 `catalog` 读取器，读 `data/index.json` 与 `data/providers/curated.json`；不安装 npm、不启动 Node。
2. **过滤质量**：只接受 `schemaQuality ∈ {openapi-live, verified-curated}` 的端点（213 个），忽略 525 个 `catalog-metadata`。
3. **AMR 运行时覆盖**：真实生成前，用 `GET https://amr-api.open-design.ai/api/v1/media/models?include_audio=true` 获取当前目录（Bearer key，`operator_required`）；`mm` 只作离线种子。
4. **生成实现**：单独实现 AMR HTTP（图片 `output:{aspect_ratio,resolution}`、视频 `images:[{asset_id,role:'first_frame'}]`、音频按 speech/sfx/music 三分支；三步上传），不要从 `mm` 推导请求体。
5. **参数预检**：只对 `openapi-live`/`verified-curated` 端点复刻 `validateModelParameters` 的规则；对 OpenDesign 端点不要用（参数不全）。
6. **版本记录**：在 manifest 里记录 `data/index.json.generatedAt` 与 `CURATED_SYNC_DATE`，避免把 18 天旧快照当当前状态。

---

## 7. 风险、缺口与未确认

| 项 | 状态 | 标签 | 说明 |
| --- | --- | --- | --- |
| 快照陈旧 | 18 天 | environment_observed | `generatedAt=2026-11-23`，今天 2026-12-11 |
| curated 漂移 | 25 vs 28 | empirically_tested | `loadRegistry()` 看不到 `magi-2` 与两个 SFX |
| opengame gateway 的 live schema 接入 | 未提供 | unavailable | `gateway/opendesign.ts:20` 仍是 TODO；AMR 原生 expand=schema 已由 lead 只读实测 HTTP 200 |
| OpenDesign 目录/计费/权限 | 未验证 | operator_required | 需 API key 与账号；本报告未访问 |
| 数据再分发许可 | 未声明 | operator_required | `fal/atlascloud/models.dev/OpenRouter` 数据的上游许可未在本包声明；`mm/package.json:7` 只声明代码 Apache-2.0 |
| understanding/ASR | 无 | unavailable | 0 端点；设计上排除 text 输出 |
| SFX | 持久化 0 | unavailable | 生成器有 2 个但未落盘，且 task 错标 |
| 生成能力 | 无 | unavailable | 包内无 HTTP 生成/轮询/下载 |
| `strictUnknown` 默认宽松 | 设计如此 | documented | 未知字段会透传（`query.ts:366-374`），不能当严格守门员 |
| 测试覆盖 | 不抓 curated 漂移 | documented | `tests:188-215,296-380` |

### 7.1 不要据此包推断的事

- 不要因为 `MULTIMODAL_TASKS` 有 `speech-to-text`/`text-to-sfx`/`voice-clone` 就认为可用；数据 0 端点。
- 不要因为 `supportsLiveSchema: true` 就认为 OpenDesign 会自动同步；没有 `opendesign` 同步器。
- 不要因为 `opendesign` curated 有 10 个端点就认为 AMR 只有 10 个模型；AMR 的真实目录需要 API key 查询。
- 不要把 `models.dev` 的 audio 条目当 ASR/TTS/SFX 能力真值；分类是启发式兜底。
- 不要把 `mm` 的 `validateModelParameters` 当媒体文件校验；它只校验请求参数。

---

## 8. 证据索引

### 8.1 `opengame/packages/multimodal-models`

| 主题 | 路径:行号 |
| --- | --- |
| 包身份/许可/导出 | `package.json:2-24` |
| 自述 | `README.md:3-17` |
| 模态/任务枚举 | `src/schema.ts:12-18,30-62` |
| 标准参数键 | `src/schema.ts:81-161` |
| ProviderProtocol | `src/schema.ts:279-296` |
| 端点/能力/注册表类型 | `src/schema.ts:310-351,414-423` |
| 加载/创建 registry | `src/query.ts:34-93` |
| 过滤/查找 | `src/query.ts:99-160,208-231` |
| 参数校验 | `src/query.ts:329-501` |
| 对比 | `src/query.ts:538-602` |
| OpenMotion 桥 | `src/query.ts:618-705` |
| wire→standard 映射 | `src/normalize.ts:17-182` |
| task 分类/排除 caption | `src/normalize.ts:672-679` |
| curated providers | `src/curated.ts:34-140` |
| OpenDesign 端点生成 | `src/curated.ts:280-412` |
| TTS / music 一手端点 | `src/curated.ts:771-815` |
| curated shard 构建 | `src/curated.ts:818-827` |
| 同步流程/写盘/950KiB | `src/sync.ts:24,74-184` |
| 同步源实现 | `src/sources.ts:129,321,490,508-517,617,748` |
| curated 测试 | `tests/multimodal-models.test.ts:188-215,296-380` |

### 8.2 `opengame` / `open-design`

| 主题 | 路径:行号 |
| --- | --- |
| AMR 媒体主机/目录路径/TODO | `opengame/gateway/opendesign.ts:19-21` |
| AMR 目录解析 | `opengame/gateway/opendesign.ts:36-65,89-108` |
| AMR 生成请求 | `opengame/gateway/opendesign.ts:134-179,182-192` |
| 三步上传 | `opengame/gateway/opendesign.ts:194-263` |
| Bearer/幂等头 | `opengame/gateway/opendesign.ts:26-31,276` |
| registry 桥（跳过 opendesign） | `opengame/gateway/service.ts:159-173` |
| OpenDesign 模型清单 | `opengame/shared/opendesign-models.ts:7-22,26-32` |
| OpenDesign 视频能力 | `opengame/shared/video-features.ts:24-57` |
| AMR 语音/音乐/SFX 选项 | `opengame/shared/generation-options.ts:579-583,633-643` |
| SFX 分类 | `opengame/shared/audio-kind.ts:10-18` |
| trndsttr verdict 定义 | `ytchan-gen-recon/docs/TOOLING.md:5` |
| trndsttr clip | `ytchan-gen-recon/src/trndsttr_media/media.py:260-268` |
| trndsttr verify | `ytchan-gen-recon/src/trndsttr_media/media.py:452+` |
| trndsttr metadata | `ytchan-gen-recon/src/trndsttr_media/media.py:758+` |
| trndsttr 平台 cover/captions | `ytchan-gen-recon/docs/TOPOLOGY.md:37-38` |
| OpenDesign daemon 媒体目录 | `open-design/apps/daemon/src/routes/media.ts:691-722` |
| OpenDesign daemon AMR（agent） | `open-design/apps/daemon/src/routes/vela.ts:1218-1252` |
| agent 模型 probe | `open-design/apps/daemon/src/runtimes/defs/amr.ts:577-606` |
| OpenDesign 静态媒体目录 | `open-design/apps/daemon/src/media/models.ts:33-60,87-159,161-204,206-228` |
| vela CLI 调用 | `open-design/apps/daemon/src/media/vela.ts:311-318` |

### 8.3 本会话实测命令与断言

环境：`export PATH="$HOME/.local/share/fnm/aliases/default/bin:$PATH"`；`node v24.23.0`；`TMPDIR=/fast/scratch/ytchan-gen/tmp`。

**命令 1（加载与查询）**

```bash
cd /home/vgpnk/Projects/opengame
TMPDIR=/fast/scratch/ytchan-gen/tmp node --experimental-strip-types -e "
import('./packages/multimodal-models/src/query.ts').then(q=>{
  const r=q.loadRegistry();
  console.log(JSON.stringify(r.stats));
  const ep=q.getEndpoint('opendesign:doubao-seedance-2-5-260628');
  console.log('EP', ep.id, ep.parameters.length, ep.parameters.map(p=>p.key).join(','));
  console.log('VALID', JSON.stringify(q.validateModelParameters(ep,{prompt:'x',aspectRatio:'16:9',duration:10,generateAudio:true})));
  console.log('OPTS', JSON.stringify(q.toOpenMotionGenerationOptions(ep)));
});"
```

断言结果：

- `stats`：`totalEndpoints=738`、`totalCanonicalModels=241`、`withDetailedSchema=213`、`byModality={image:361,video:270,audio:103,3d:4}`。
- `opendesign:doubao-seedance-2-5-260628`：6 个参数 `prompt,ratio,resolution,duration,generate_audio,images`。
- `validateModelParameters`：`valid=true`；`defaults={ratio:'16:9',resolution:'720p',duration:5,generate_audio:true}`；`resolvedPayload={prompt:'x',ratio:'16:9',duration:10,generate_audio:true}`。
- `toOpenMotionGenerationOptions`：`delivery='provider'`；字段含 `ratio`(presentation=ratio, primary)、`resolution`(primary)、`duration`(number, 4–30) 等。

**命令 2（生成器 vs 持久化）**

```bash
cd /home/vgpnk/Projects/opengame
TMPDIR=/fast/scratch/ytchan-gen/tmp node --experimental-strip-types -e "
import('./packages/multimodal-models/src/curated.ts').then(c=>{
  const s=c.buildCuratedShard();
  console.log('COUNT', s.endpoints.length);
  console.log(s.endpoints.filter(e=>e.provider==='opendesign').map(e=>e.id).join('\n'));
});"
```

断言结果：`COUNT 28`；`opendesign` 13 个，额外包含 `magi-2`、`elevenlabs-sound-v3`、`elevenlabs-sound-effects-v3`。

**命令 3（缺失/零覆盖）**

```bash
cd /home/vgpnk/Projects/opengame
TMPDIR=/fast/scratch/ytchan-gen/tmp node --experimental-strip-types -e "
import('./packages/multimodal-models/src/query.ts').then(q=>{
  const r=q.loadRegistry();
  for (const id of ['opendesign:magi-2','opendesign:elevenlabs-sound-v3','opendesign:elevenlabs-sound-effects-v3','opendesign:elevenlabs-music-v2'])
    console.log(id, '=>', q.getEndpoint(id)?.id ?? 'undefined');
  for (const t of ['speech-to-text','text-to-sfx','voice-clone','text-to-music','text-to-speech','lip-sync'])
    console.log('task', t, q.listEndpoints({task:t}).length);
  console.log('opendesign audio:', q.listEndpoints({provider:'opendesign', modality:'audio'}).map(e=>e.id).join(','));
});"
```

断言结果：

- `opendesign:magi-2` / `elevenlabs-sound-v3` / `elevenlabs-sound-effects-v3` → `undefined`；`elevenlabs-music-v2` → 自身。
- `speech-to-text=0`、`text-to-sfx=0`、`voice-clone=0`、`text-to-music=100`、`text-to-speech=3`、`lip-sync=0`。
- `opendesign` audio：`byteplus-tts-2`、`elevenlabs-music-v2`、`elevenlabs-v3`。

**命令 4（TTS 桥）**

```bash
cd /home/vgpnk/Projects/opengame
TMPDIR=/fast/scratch/ytchan-gen/tmp node --experimental-strip-types -e "
import('./packages/multimodal-models/src/query.ts').then(q=>{
  const ep=q.getEndpoint('opendesign:elevenlabs-v3');
  console.log(JSON.stringify(q.toOpenMotionGenerationOptions(ep)));
  console.log(JSON.stringify(q.validateModelParameters(ep,{prompt:'hello',voice:'abc'})));
});"
```

断言结果：voice 字段为 6 个 choice（Rachel/George/Sarah/Adam/Brian/Lily）+ `allowCustom:true`；`validate` 返回 `valid=true`，`resolvedPayload` 原样接受 `voice:'abc'`。

> 以上均为本地纯函数，无网络、无密钥、无生成；不构成对 AMR API 可用性的验证。

---

## 9. Machine-friendly appendix（TSV）

### 9.1 能力覆盖

```tsv
capability	modality	endpoints_total	endpoints_detailed	available	for_trndsttr	evidence
image.generate	image	361	101	yes	optional	schema.ts:30-62; index stats
video.generate	video	270	98	yes	optional	schema.ts:30-62; index stats
audio.tts	audio	3	3	yes	optional	schema.ts:51-52; curated.json
audio.music	audio	100	7	yes	optional	schema.ts:55; curated.json
audio.sfx	audio	0	0	no	unavailable	listEndpoints(text-to-sfx)=0
audio.stt	audio	0	0	no	reject	listEndpoints(speech-to-text)=0
audio.voice_clone	audio	0	0	no	unavailable	listEndpoints(voice-clone)=0
understanding.image	-	0	0	no	reject	sources.ts:508-509; normalize.ts:679
understanding.video	-	0	0	no	reject	sources.ts:508-509; normalize.ts:679
understanding.audio	-	0	0	no	reject	sources.ts:508-509; normalize.ts:679
3d.generate	3d	4	4	yes	reject (out of scope)	index stats; atlascloud only
```

### 9.2 OpenDesign curated 端点（persisted vs generator）

```tsv
endpoint_id	modality	primary_task	params	persisted	generator	schema_quality
opendesign:gpt-image-2.6-flare	image	text-to-image	4	yes	yes	verified-curated
opendesign:gpt-image-2.6-sunburst	image	text-to-image	4	yes	yes	verified-curated
opendesign:seedream-5.5	image	text-to-image	3	yes	yes	verified-curated
opendesign:seedream-5.0-flash	image	text-to-image	3	yes	yes	verified-curated
opendesign:doubao-seedance-2-5-260628	video	text-to-video	6	yes	yes	verified-curated
opendesign:doubao-seedance-2-5-flash-261115	video	text-to-video	6	yes	yes	verified-curated
opendesign:wan-2.7	video	text-to-video	4	yes	yes	verified-curated
opendesign:magi-2	video	text-to-video	5	no	yes	verified-curated
opendesign:elevenlabs-v3	audio	text-to-speech	2	yes	yes	verified-curated
opendesign:byteplus-tts-2	audio	text-to-speech	2	yes	yes	verified-curated
opendesign:elevenlabs-music-v2	audio	text-to-music	2	yes	yes	verified-curated
opendesign:elevenlabs-sound-v3	audio	text-to-music (mislabeled; SFX)	4	no	yes	verified-curated
opendesign:elevenlabs-sound-effects-v3	audio	text-to-music (mislabeled; SFX)	4	no	yes	verified-curated
```

### 9.3 Pipeline 映射

```tsv
stage	verdict	registry_role	blocking_gap	evidence
source	optional	offline model/param index	no generation; OpenDesign curated thin; snapshot stale	query.ts:124-160; curated.json
cover	optional	candidate image models + aspect constraints	no image generation; ImageMagick/libvips are optional in TOOLING	curated.json; TOPOLOGY.md:37; TOOLING.md:27-28
clip	optional	candidate video models + duration/resolution	no clipping/encoding; AMR client absent	media.py:260-268; gateway/opendesign.ts:174-178
captions	reject	none	0 ASR endpoints; no understanding	query.ts; sources.ts:508-509; normalize.ts:679
metadata	reject	none	model metadata only; platform limits live in platforms/	media.py:758+; platforms.py:67-71
verify	reject	none (param validation is not file validation)	no ffprobe/media inspection	query.ts:329-501; media.py:452+
```

### 9.4 复用选项

```tsv
option	verdict	runtime	reason	prerequisite
read_json_snapshot	optional	python	zero deps; JSON only	lock generatedAt
import_ts_package	reject	python	ESM/Node22/TS source; no Python runtime	would need Node sidecar
node_cli_subprocess	optional (not recommended)	python+node	startup/path coupling; cacheable	remote Node >=22.18
treat_as_amr_contract	reject	any	UI-derived params; expand=schema TODO	use live AMR catalogue
treat_as_generation_client	reject	any	no generate/submit/poll/download	implement AMR HTTP
reuse_standard_keys	optional	python	stable cross-provider vocabulary	copy + pin version
use_as_captions_dependency	reject	any	no ASR/understanding	use whisper.cpp (model required) / platform captions
use_as_metadata_dependency	reject	any	no platform fields	use platforms/ profiles
use_as_verify_dependency	reject	any	no media inspection	use ffprobe
```

### 9.5 标签使用说明（不是精确计数）

```tsv
label	used_for	examples
documented	source/README/official code paths	package.json, query.ts, gateway/opendesign.ts
environment_observed	local jq/node/file reads	738 endpoints; 10 vs 13; 0 STT
empirically_tested	local pure-function runs	loadRegistry; validate; buildCuratedShard (no network, no keys)
unavailable	missing capability in this package	STT/SFX/voice-clone/understanding/generation/live schema
operator_required	account/rights decisions	AMR key and availability; data redistribution licence
```

---

## 10. 最终建议（一句话版）

**不要把 `@openmotion/multimodal-models` 接进 trndsttr 的运行时依赖链。** 如果只需要"离线看看有哪些模型、参数大概长什么样"，只读 `data/index.json` + `data/providers/curated.json`（optional）即可；真正生成必须走 AMR HTTP（`https://amr-api.open-design.ai/api/v1/media/*`）并承担 `operator_required` 的账号/计费/许可判断。captions、metadata、verify 三个阶段与它无关，继续用现有本地工具与平台 profile。
