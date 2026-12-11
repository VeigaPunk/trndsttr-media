# AMR 媒体生成 · OpenDesign 视频线侦察：seedance / wan-happyhorse / magi-2

> **侦察对象**：`/fast/scratch/opendesign/open-design`（只读）。
> **基线**：`git rev-parse HEAD` = `5898d2fe6b4fe3696dac5b813a52a2ddeabbff45`，提交时间 `2026-12-10T05:32:17Z`（`environment_observed`）。
> **worker 边界**：worker 未执行任何 live generation，未访问或打印任何密钥，未安装/更新任何工具，未提交；下文主体网络请求体均为源码与测试源码中的**构造结果**。lead 的独立 live 证据只列于 §-1 与 sanitized evidence JSON。
> **证据标签**：`documented`（仓库源码/测试源码可证）· `environment_observed`（本次只读检视所得）· `empirically_tested`（本次实际运行所得）· `unavailable`（本次无法取得）· `operator_required`（需要账号/密钥/授权才能取得）。
> **worker 的源码侦察没有任何线上实测**；lead 随后在 §-1 补入原生目录、参考上传与两次视频提交结果。未实际观察的上游行为仍标 `unavailable` 或 `operator_required`。

---

## -1. Lead 补证：原生 AMR HTTP 已确认，Vela CLI 不是必需依赖

> 本节由 lead 在 worker 源码侦察后补入；证据优先级高于下文“Vela 没有 HTTP endpoint/必须 shell”的 daemon 内部视角。完整实现交接见英文 `wire.md`。

1. 官方文档 <https://open-design.ai/help/cloud-api/> 明确原生同源 API（`documented`）：`POST /api/v1/media/videos/tasks` → `GET /api/v1/media/videos/tasks/{task_id}` → `GET /api/v1/media/videos/tasks/{task_id}/content`，提交 HTTP 202 `{task_id,status}`，终态 `succeeded/failed/cancelled`。因此 trndsttr 应 **adopt Python stdlib direct native AMR HTTP**；下文 D 的 Vela CLI 只是 open-design daemon 的封装方式，不是外部 CLI 的强制依赖。
2. `GET https://amr-link.open-design.ai/api/v1/media/models?expand=schema` 于 2026-12-11 返回 HTTP 200（`environment_observed`）。`happywan` 与 `magi-2` 都是真实目录项，不再只是“源码没有 happywan / magi-2 仅 fixture”：happywan 支持 2–30s（另有 -1 sentinel）、480p/720p/1080p、最多 5 图 + 1 视频 + 1 音频；magi-2 支持 4/5s、仅 1080p、最多 5 图、原生同步音频且 `generate_audio` 只能为 true。逐字段见 `catalog/generation.json`。
3. 原生请求与 AIHubMix 不同（`documented + environment_observed`）：`{model,prompt,duration,resolution,ratio,images:[{asset_id,role:"first_frame"|"last_frame"|"reference"}],generate_audio,...}`。参考图必须先走 `/uploads` → PUT → `/commit`，**不是** data URL，也不是 `content[]` / `input.media+parameters`。
4. 参考上传已实测（`empirically_tested`）：POST `/uploads` 返回 201 `{asset_id,upload_url,upload_expires_in_seconds:300}`；PUT 200；POST `/uploads/{asset_id}/commit` 返回 200 `{status:"ready",kind:"image",...}`。见 `evidence/native-reference-upload-2026-12-11.json`。
5. 视频线上结果（`empirically_tested + operator_required`）：Seedance Flash 4s/480p 于 `2026-12-11T22:24:53.539818Z`、MAGI-2 4s/1080p 于 `2026-12-11T22:25:09.532642Z` 均在提交时返回 HTTP 429 `{error:"tier_limit_exceeded"}`，没有 task_id、没有生成产物。官方 MAGI concurrency 429 code `video_concurrency_limit_exceeded` 是另一错误，不得混淆。故原生生命周期为 documented，未声称视频完成实测。
6. `happywan-lite` 在 `/v1/models` 出现但不在本账号 native media catalog，wire/entitlement 不可推断；`wan-2.7` capabilities 的默认 resolution 返回异常 `"p"`，只能使用 input_schema 的 `720p|1080p`，不能发送该默认值（`environment_observed`）。

## 0. 结论先行

1. **这不是一个“视频 API”，而是四条互不相同的传输路径**（`documented`）：
   - **A. AIHubMix 统一 `/videos` + 家族感知请求体**：纯函数层 `buildVideoRequest()` 生成 seedance / wan / veo / generic 四种 body；**实际生产调用点只有聊天工具 `executeAIHubMixGenerateVideo()`**（`apps/daemon/src/byok-tools.ts:1423`，由 `apps/daemon/src/routes/chat.ts:2361` 以 `runVideo` 注入），由它 POST `https://aihubmix.com/v1/videos`。
   - **B. Volcengine Ark 原生 seedance**：`POST /api/v3/contents/generations/tasks`，body 只有 `{model, content[]}`，所有 `--duration/--ratio/--resolution` 都被**拼进 prompt 文本**（`apps/daemon/src/media/index.ts:1478-1619`）。
   - **C. AIHubMix 的 `od media generate` 路径**：`renderAIHubMixVideo()` 发送**扁平 body** `{model,prompt,size,seconds,input_reference}`，与 A 的家族感知 body **不一致**；仓库内找不到该 renderer 的视频测试（`apps/daemon/src/media/index.ts:3393-3536`；测试缺口见 §10）。
   - **D. Vela Cloud CLI**：open-design daemon 本身不直接发 HTTP，而是走 `vela video gen --no-wait --json` → `vela video get <id> --output <tmp>/result.mp4 --json` 子进程协议（`apps/daemon/src/media/vela.ts:644-810`）；Vela CLI 下方封装的**原生 AMR HTTP endpoint** 见 §-1，外部 CLI 可直接调用。
2. **家族判定**：`deriveVideoFamily()` 以 wire model 前缀路由：`doubao-seedance-`→`seedance`；`wan*`/`happyhorse*`→`wan`；`veo*`→`veo`；其余→`generic`；capability 上的显式 `family` 优先（`apps/daemon/src/media-adapters/video.ts:31-45`）。
3. **仓库里没有 `happywan` 这个字符串**；对应的模型 id 是 `happyhorse-1.0-i2v`（`environment_observed`：全仓 `rg -i happywan` 无命中；模型见 `apps/daemon/src/media-adapters/seed.ts:112-126`）。
4. **magi-2 不是静态注册模型**：它只出现在测试 fixture 中，作为 Vela 目录里动态出现的 `kind:"video"` 条目；目录源是 `vela media models --json`，本地 5 分钟 TTL 缓存，缓存未命中会强制刷新一次（`apps/daemon/src/media/vela.ts:652-665, 874-1005, 1013-1040`；fixture 见 `apps/daemon/tests/media/vela.test.ts:1015-1145`）。
5. **完整的异步生命周期在 daemon 层**：`POST /api/projects/:id/media/generate` 立即返回 `202 {taskId,status,startedAt}`；`POST /api/media/tasks/:id/wait` 长轮询（单次 ≤25s，`since`/`nextSince` 递增）；`GET /api/projects/:id/media/tasks` 列历史。**没有任何 cancel/delete 路由**（`apps/daemon/src/routes/media.ts:580-584, 1317, 1424-1515, 1517`）。
6. **视频失败不会自动重试**：`fetchImageGenerationWithResponseRetry()`（429/503 重试一次）只被图像 renderer 使用（`apps/daemon/src/media/index.ts:1175, 1775`）；四条视频路径都是 `fetch`/CLI 失败即抛。
7. **429 与配额的处理是“分类”而非“重试”**：错误消息保留上游状态（如 `aihubmix video submit 429: …`），由 contracts 的 `mediaFailureNextStep()` 解析状态并映射到 `retry-later` / `add-credit` / `sign-in` 等下一步（`packages/contracts/src/api/media.ts:67-90, 198-278`；`apps/daemon/src/media/task-error.ts:27-55`）。
8. **最大的工程风险**是 C 与 A 的请求体分叉：`od media generate --model aihubmix-*` 走扁平 body，而聊天工具走家族感知 body；前者对 seedance/wan 是否被网关接受，仓库内没有测试证据（`unavailable`）。
9. **AMR chat completions 本身不能生成视频**：AMR runtime 的 `isVelaChatCapableModelId()` 主动过滤掉 `seedance-*` / `doubao-seedance-*` / `veo-*` / `seedream-*` 等媒体模型，注释明确“AMR currently drives only chat completions”（`apps/daemon/src/runtimes/defs/amr.ts:106-123`）。视频可走 daemon 媒体面、Vela CLI，或 §-1 已证实的 native AMR media HTTP；不能把 chat 限制误读为 native media API 不存在。
10. **对 trndsttr-media 的最小可行路线（按 §-1 修正）**：优先直接调用原生 AMR `/api/v1/media/videos/tasks`，Python 仅需 `urllib.request`；Vela CLI/`subprocess` 是可选对照路径，不是必需。A/C 的 AIHubMix body 仅用于理解 provider 家族差异，不得误当 AMR native wire。

---

## 1. 侦察范围、文件与证据方法

### 1.1 逐文件证据来源（`environment_observed`）

| 文件 | 行数 | 本报告使用的内容 |
| --- | ---: | --- |
| `apps/daemon/src/media-adapters/video.ts` | 292 | 家族判定、duration/resolution/size 归一化、四种 body 构造、响应归一化 |
| `apps/daemon/src/media-adapters/types.ts` | 115 | `ModelCapability` / `VideoBuildInput` / `BuiltVideoRequest` 契约 |
| `apps/daemon/src/media-adapters/capabilities.ts` | 40 | capability registry、`aihubmix-` 前缀归一化 |
| `apps/daemon/src/media-adapters/seed.ts` | 127 | seedance / wan / sora / veo / happyhorse 的静态能力表 |
| `apps/daemon/src/media-adapters/index.ts` | 14 | 默认 registry `aihubmixMediaRegistry` |
| `apps/daemon/src/media/models.ts` | 273 | 静态 provider/model 目录、`VIDEO_LENGTHS_SEC`、`MEDIA_ASPECTS` |
| `apps/daemon/src/media/config.ts` | 543 | 每家 provider 的 env key / baseUrl / model 解析与优先级 |
| `apps/daemon/src/media/index.ts` | 4447 | `generateMedia` 分发、Volcengine 原生视频、AIHubMix 扁平视频、通用 length clamp |
| `apps/daemon/src/media/vela.ts` | 1072 | Vela 目录解析、`renderVelaVideo()`、错误结构化 |
| `apps/daemon/src/media/tasks.ts` | 422 | SQLite 任务表、状态机、重启对账 |
| `apps/daemon/src/media/task-store.ts` | 206 | 内存 live task、`since/nextSince` 快照、1h GC |
| `apps/daemon/src/media/task-error.ts` | 55 | 失败记录 → `nextStep` |
| `apps/daemon/src/routes/media.ts` | 1625 | 生成/等待/列表 HTTP 契约、202 响应、无 cancel |
| `apps/daemon/src/byok-tools.ts` | 1693 | 家族感知 AIHubMix 视频工具（真正的 `buildVideoRequest` 调用点） |
| `apps/daemon/src/integrations/aihubmix.ts` | 295 | base URL、`Bearer`+`APP-Code`、wire 名、duration 快照 |
| `apps/daemon/src/integrations/vela-command.ts` | 436 | `vela` 子进程、env、超时/终止 |
| `apps/daemon/src/runtimes/defs/amr.ts` | 705 | AMR runtime 定义、媒体模型过滤、env |
| `apps/daemon/tests/media-adapters.test.ts` | 379 | 四种 body 的精确断言 |
| `apps/daemon/tests/byok-tools.test.ts` | 1814（视频块约 950-1660） | 实际提交 body、轮询、下载、错误分支 |
| `apps/daemon/tests/media/vela.test.ts` | 1141 | Vela 视频提交/轮询/magi-2 动态目录 |
| `apps/daemon/tests/fixtures/fake-vela.mjs` | 796 | **只实现 ACP/登录/模型/计费；没有 `media`/`video` 子命令** |

### 1.2 方法

- 只读 `rg` / `sed` / `nl` 检视源码与测试；`git rev-parse` 记录基线。
- 未运行构建、测试、typecheck 或任何生成命令；因此纯函数 body 的证据来自“源码 + 测试断言”，不是本次运行结果。
- `fake-vela.mjs` 的检视结论：`rg -n "media|video|billing"` 只命中 `billing`，媒体测试通过 mock `runVelaCommand` 注入，不走 fake CLI（`documented`，`apps/daemon/tests/media/vela.test.ts:612-760`）。

---

## 2. 家族判定、wire model 与职责层

### 2.1 分层（`documented`）

| 层 | 位置 | 职责 | 是否发网络 |
| --- | --- | --- | --- |
| ① capability | `media-adapters/seed.ts` + `capabilities.ts` | 静态模型能力、`aihubmix-` 前缀剥离、registry 注入 | 否 |
| ② request builder | `media-adapters/video.ts` | 纯函数：家族判定、参数归一化、body 构造 | 否 |
| ③ transport | `byok-tools.ts` / `media/index.ts` / `media/vela.ts` | 提交、轮询、下载、CLI 子进程 | 是 |
| ④ daemon task | `routes/media.ts` + `task-store.ts` + `tasks.ts` | 202、长轮询、持久化、GC/重启对账 | 本地 |

### 2.2 家族路由表（`documented`）

| wire model 前缀 | family | 依据 |
| --- | --- | --- |
| `doubao-seedance-` | `seedance` | `apps/daemon/src/media-adapters/video.ts:34` |
| `wan*`、`happyhorse*` | `wan` | `apps/daemon/src/media-adapters/video.ts:38`；注释说明两者都被网关代理到 DashScope/wanx |
| `veo*` | `veo` | `apps/daemon/src/media-adapters/video.ts:43` |
| 其它（sora…） | `generic` | `apps/daemon/src/media-adapters/video.ts:44` |
| capability 显式 `family` | 覆盖上述判定 | `apps/daemon/src/media-adapters/video.ts:32` |

### 2.3 wire model 解析（`documented`）

- `resolveWireModel(cap, hasReference)`：有参考图且 `cap.apiModelI2V` 存在时用 i2v 变体，否则用 `apiModel`（`apps/daemon/src/media-adapters/video.ts:25-28`）。
- **seed 中没有任何条目声明 `apiModelI2V`**（`apps/daemon/src/media-adapters/seed.ts:13-127`），所以当前实际发送的就是模型自身名字；i2v/t2v 差异由模型名（如 `...-i2v`）表达。
- AIHubMix 目录 id 到 wire 名：`aihubmixWireModel()` 先查 3 条显式映射，再剥离 `aihubmix-` 前缀（`apps/daemon/src/integrations/aihubmix.ts:171-173`）。
- Vela 侧的 `wireModelForVela()`：如果别名层改过 wire 名就原样用；否则剥离 `vela/` 前缀（`apps/daemon/src/media/vela.ts:118-123`）。

### 2.4 三家族 × 传输矩阵（`documented`）

| 家族 | 静态/动态模型 | 可用传输 | 取消能力 | 备注 |
| --- | --- | --- | --- | --- |
| seedance | `doubao-seedance-2-0-260128`、`doubao-seedance-2-0-fast-260128`（`seed.ts:16-34`）；Vela 侧 `vela/doubao-seedance-2-*`（`models.ts:162-164`，仅静态 seed，实际以目录为准） | A（AIHubMix 家族体）、B（Ark 原生）、D（Vela CLI） | A/B：无 cancel，只能等终态；D：无 cancel，上游可返回 `cancelled` | A 与 B 的 body 完全不同（`content[]` 顶层参数 vs prompt 内 flags） |
| wan / happyhorse | `wan2.5-t2v-preview`、`wan2.5-i2v-preview`、`wan2.6-i2v`、`happyhorse-1.0-i2v`（`seed.ts:38-64, 118-126`）；Vela 侧 `vela/wan-2.7`（`models.ts:165`） | A（家族体）、C（扁平体，未测试）、D（Vela CLI） | 同左 | 仓库无 `happywan`；`happyhorse*` 在家族判定里归 `wan`，但在 `aihubmixVideoSeconds()` 里不归 `wan` |
| magi-2 | 静态注册无条目；worker 时仅见测试 fixture；lead 后续在 native live catalog 确认 | D（Vela CLI）或 §-1 native AMR HTTP | 无 cancel | native schema 已观察；本账号提交 429 tier_limit_exceeded |

---

## 3. 传输 A：AIHubMix `/videos`（家族感知 body）

### 3.1 Endpoint、认证与通用约定（`documented`）

| 项 | 值 | 依据 |
| --- | --- | --- |
| 默认 base URL | `https://aihubmix.com/v1` | `apps/daemon/src/integrations/aihubmix.ts:27`；`apps/daemon/src/media/models.ts:72` |
| 提交 | `POST {base}/videos` | `apps/daemon/src/media-adapters/video.ts:253-259`（`pathSuffix:'/videos'`）；`apps/daemon/src/byok-tools.ts:1525` |
| 轮询 | `GET {base}/videos/{id}` | `apps/daemon/src/byok-tools.ts:1553-1555` |
| 下载（无内联 URL） | `GET {base}/videos/{id}/content` | `apps/daemon/src/byok-tools.ts:1670-1676` |
| 认证头 | `authorization: Bearer <key>` | `apps/daemon/src/integrations/aihubmix.ts:34-39` |
| 归因头 | `APP-Code: DMCY9912`（源码硬编码的公开归因码，**不是凭据**） | `apps/daemon/src/integrations/aihubmix.ts:22, 38-40` |
| Content-Type | `application/json` | `apps/daemon/src/media-adapters/video.ts:257`；`apps/daemon/src/byok-tools.ts:1528` |
| key 解析 | env `OD_AIHUBMIX_API_KEY` / `AIHUBMIX_API_KEY` 优先，其次 `.od/media-config.json` | `apps/daemon/src/media/config.ts:105`；`apps/daemon/src/integrations/aihubmix.ts` 顶部注释 |
| 重定向 | 提交固定 `redirect:'error'`；资产下载由 `assertAndFetchExternalAsset()` 再校验并钉死 `redirect:'error'` | `apps/daemon/src/byok-tools.ts:1527, 1655-1657`；`apps/daemon/tests/aihubmix-asset-ssrf.test.ts:9-20` |

### 3.2 seedance 完整请求体（`documented`）

构造点：`buildVideoRequest()` 的 `family === 'seedance'` 分支（`apps/daemon/src/media-adapters/video.ts:184-197`）；`content` 构造在 `buildSeedanceContent()`（`video.ts:152-171`）。

**i2v（带首帧）示例**

```json
{
  "model": "doubao-seedance-2-0-260128",
  "prompt": "animate the panda",
  "duration": 8,
  "content": [
    { "type": "text", "text": "animate the panda" },
    {
      "type": "image_url",
      "image_url": { "url": "data:image/png;base64,<...>" },
      "role": "first_frame"
    }
  ],
  "resolution": "720p",
  "ratio": "16:9",
  "generate_audio": true,
  "seed": 42
}
```

**t2v**：`content` 只有 `[{type:"text",text:...}]`；`ratio/generate_audio/seed` 仅在调用方提供时出现（`video.ts:189-197`；测试 `apps/daemon/tests/media-adapters.test.ts:81-92`）。

**多参考图**：`extraImageRefs[]` 追加为 `{type:"image_url", image_url:{url}, role:"reference_image"}`（`apps/daemon/src/media-adapters/video.ts:162-169`）。但生产调用点 `executeAIHubMixGenerateVideo()` 只传 `imageRef`，不传 `extraImageRefs`（`apps/daemon/src/byok-tools.ts:1510-1516`），所以“多参考图”目前只在纯函数/测试层可用（`documented`）。

**字段规则**

| 字段 | 规则 | 依据 |
| --- | --- | --- |
| `duration` | 数字；`supportedDurations` 存在→最近值（平局取小）；否则 3–12 整数 clamp | `apps/daemon/src/media-adapters/video.ts:52-62` |
| `resolution` | 只发 token：`480p`/`720p`/`1080p`；像素串按短边映射；无输入→`720p` | `apps/daemon/src/media-adapters/video.ts:74-88` |
| `ratio` | 原样发调用方的 `aspectRatio`；不校验 | `apps/daemon/src/media-adapters/video.ts:195` |
| `generate_audio` | 仅 `typeof === 'boolean'` 时发 | `apps/daemon/src/media-adapters/video.ts:196` |
| `seed` | 仅 `typeof === 'number'` 时发 | `apps/daemon/src/media-adapters/video.ts:197` |
| `content[0]` | 永远是 text，即使 prompt 为空 | `video.ts:153` |
| 首帧 role | `first_frame` | `video.ts:156-160` |

**静态能力（`apps/daemon/src/media-adapters/seed.ts`）**

| 模型 id | caps | frame roles | aspect ratios | audio/seed | 行号 |
| --- | --- | --- | --- | --- | --- |
| `doubao-seedance-2-0-260128` | `t2v`,`i2v` | `first_frame`,`reference_image` | 16:9, 9:16, 1:1, 4:3, 3:4 | audio=true, seed=true | 16-25 |
| `doubao-seedance-2-0-fast-260128` | `t2v`,`i2v` | 同上 | 同上 | 未声明 | 27-34 |

注意：seed 没有声明 `supportedDurations` / `supportedSizes`，所以 seedance 的 duration 走 3–12 clamp，size 不走 supportedSizes 映射（`documented`）。

**实际聊天工具发送的实例**（测试断言，`apps/daemon/tests/byok-tools.test.ts:1005-1016`）：`duration:8, ratio:"16:9", resolution:"720p", content:[text]`，model 为 `doubao-seedance-2-0-fast-260128`（默认模型，`apps/daemon/src/byok-tools.ts:90`）。

### 3.3 wan / happyhorse 完整请求体（`documented`）

构造点：`family === 'wan'` 分支（`apps/daemon/src/media-adapters/video.ts:198-214`）。

**i2v 示例**

```json
{
  "model": "happyhorse-1.0-i2v",
  "input": {
    "prompt": "animate the panda",
    "media": [
      { "type": "first_frame", "url": "data:image/png;base64,<...>" }
    ]
  },
  "parameters": {
    "resolution": "720P",
    "duration": 5,
    "prompt_extend": true,
    "watermark": false,
    "aspect_ratio": "16:9",
    "seed": 42
  }
}
```

**t2v**：`input.media` 整个不出现（`video.ts:201-204`；测试 `apps/daemon/tests/media-adapters.test.ts:241-254`）。

**字段规则**

| 字段 | 规则 | 依据 |
| --- | --- | --- |
| `input.media` | 仅 `hasReference` 时出现；固定 `type:"first_frame"`；URL 是 data URL | `video.ts:201-204` |
| `parameters.resolution` | 复用 token 归一化后**大写**（`720P`） | `video.ts:207` |
| `parameters.duration` | 与 seedance 同一 `snapDuration` 结果 | `video.ts:208` |
| `parameters.prompt_extend` | 恒 `true` | `video.ts:209` |
| `parameters.watermark` | 恒 `false` | `video.ts:210` |
| `parameters.aspect_ratio` | 调用方提供才发 | `video.ts:212` |
| `parameters.seed` | 数字才发 | `video.ts:213` |

**静态能力（`apps/daemon/src/media-adapters/seed.ts`）**

| 模型 id | caps | durations | resolutions | frame roles | 行号 |
| --- | --- | --- | --- | --- | --- |
| `wan2.5-t2v-preview` | `t2v` | `[5,10]` | 480P/720P/1080P | — | 38-45 |
| `wan2.5-i2v-preview` | `i2v` | `[5,10]` | 同上 | `first_frame` | 47-55 |
| `wan2.6-i2v` | `i2v` | **未声明**（→3–12 clamp） | 同上 | `first_frame` | 57-64 |
| `happyhorse-1.0-i2v` | `i2v` | `[5]` | 同上 | `first_frame` | 118-126 |

**命名差异**：仓库没有 `happywan`；只有 `happyhorse-1.0-i2v`。`deriveVideoFamily()` 同时接受 `wan*` 和 `happyhorse*`（`documented`）。

**wan i2v 的 data URL 风险（源码注释，非实测）**：聊天工具在失败分支里提示“wanx-backed 模型可能要求公网可访问的图片 URL，而这里发的是 base64 data URL”（`apps/daemon/src/byok-tools.ts:1607-1617`）。这是作者注释中的推断，本次未验证（`unavailable`）。

### 3.4 AIHubMix 的 aspect / size / duration 映射（`documented`）

**聊天工具**：

| 输入 aspect | `size` | 依据 |
| --- | --- | --- |
| `16:9`（默认） | `1280x720` | `apps/daemon/src/byok-tools.ts:111-117, 1272-1274` |
| `9:16` | `720x1280` | 同上 |
| `1:1` | `1024x1024` | 同上 |
| `4:3` | `960x720` | 同上 |
| `3:4` | `720x960` | 同上 |

**`od media generate`（扁平路径）**：同样的映射表在 `apps/daemon/src/media/index.ts:3377-3391`，但该 renderer **只把它写进扁平 `size`**，不写 `ratio`。

**duration 快照**：`aihubmixVideoSeconds(wireModel, requested)`：

| wire 前缀 | 允许值 | 默认语义 |
| --- | --- | --- |
| `veo` | `[4,6,8]` | 最近值，平局取小 |
| `sora` | `[4,8,12]` | 同上 |
| `wan` | `[5,10]` | 同上 |
| 其它（seedance/doubao/未知） | 3–12 整数 clamp | 连续范围 |

依据：`apps/daemon/src/integrations/aihubmix.ts:185-204`。注意：**`happyhorse*` 不匹配 `wan` 前缀**，在该函数里会落到 3–12 的连续范围（`documented`；这是与 `buildVideoRequest()` 里 `happyhorse → wan` 家族判定不同的第二套规则）。聊天工具最终用 `buildVideoRequest()` 的 `snapDuration()`，不是这个函数；这个函数只服务扁平的 `renderAIHubMixVideo()`（`apps/daemon/src/media/index.ts:3406`）。

**聊天工具的输入 clamp**：`sanitizeVideoDuration()` 实际复用 SenseAudio 常量：4–15，默认 5（`apps/daemon/src/byok-tools.ts:146-148, 762-768`；调用点 `1512`）。这是命名/复用上的小瑕疵，但有效约束是 4–15（`documented`）。

### 3.5 AIHubMix 响应 shape（`documented`）

**提交响应**（`apps/daemon/src/byok-tools.ts:1535-1540`；`apps/daemon/src/media/index.ts:3433-3435`）：

```json
{ "id": "vid-abc" }
```

或

```json
{ "data": { "id": "vid-abc" } }
```

只读 `id` / `data.id`；缺失即 `aihubmix video response missing id`。

**轮询响应**（`apps/daemon/src/byok-tools.ts:1566-1600`；`apps/daemon/src/media/index.ts:3468-3489`）：

```json
{ "status": "in_progress" }
{ "status": "completed", "video_url": "https://…/done.mp4" }
{ "status": "succeeded" }
{ "status": "failed", "error": { "code": "...", "message": "..." } }
```

| 字段 | 读取位置 | 依据 |
| --- | --- | --- |
| `status` | `data.status` 或 `data.data.status` | `byok-tools.ts:1566`；`media/index.ts:3468` |
| 成功状态集 | `completed` / `succeeded` / `done` | `byok-tools.ts:1570-1571`；`media/index.ts:3473` |
| 失败状态集 | `failed` / `cancelled` / `error` | `byok-tools.ts:1596-1597`；`media/index.ts:3487` |
| 内联 URL | `video_url` → `url` → `output_url` → `data.video_url` → `data.url` → `data[0].url` | `byok-tools.ts:1575-1583`；`media/index.ts:3476-3483` |
| 错误原因 | `error.message` → `error` → `failure_reason` → `data.error.message` → `message` | `byok-tools.ts:1603-1606` |

纯函数层还声明了 `normalizeVideoResponse()`，支持 `task_id`、`unsigned_urls[0]` 等（`apps/daemon/src/media-adapters/video.ts:272-292`），但**生产代码没有调用它**（`environment_observed`：全仓 `rg normalizeVideoResponse` 只命中定义处）。

### 3.6 AIHubMix 轮询、超时与下载（`documented`）

| 项 | 聊天工具 | `od media generate` |
| --- | --- | --- |
| 轮询间隔 | `ctx.videoPollIntervalMs ?? 5000ms` | 固定 `4000ms` |
| 次数/上限 | 144 次 → 约 12 分钟 | 默认 12 分钟；env `OD_AIHUBMIX_VIDEO_MAX_POLL_MS`（≥60000 才生效） |
| 超时文案 | `aihubmix video timed out after 144 polls` | `aihubmix video did not finish in time (last status: …)` |
| 依据 | `byok-tools.ts:120-121, 1546-1549, 1634` | `media/index.ts:3440-3445, 3493` |

**下载策略**：

1. 有内联 URL：
   - 与 base URL **同源** → 带 `Bearer`+`APP-Code` 再取；
   - 第三方签名 CDN → **不带**任何认证头；
   - 两者都经 `assertAndFetchExternalAsset()`（SSRF 校验 + `redirect:'error'`）。
   - 补充：若跨源返回 401/403 且与 base 同注册域（最后两个 host label），聊天工具会再用 key 重试一次（`byok-tools.ts:1646-1669`）。
2. 无内联 URL → `GET {base}/videos/{id}/content`，带认证头（`byok-tools.ts:1670-1676`；`media/index.ts:3520-3526`）。
3. 0 字节视为失败（`byok-tools.ts:1684`；`media/index.ts:3528-3530`）。

### 3.7 AIHubMix 错误码 / 429 / 配额（`documented` 的消息形状，`unavailable` 的线上值）

- 所有失败都被压成**带状态码的普通 `Error` 字符串**：
  - `aihubmix video submit <status>: <body>`
  - `aihubmix video poll <status>: <body>`
  - `aihubmix video task <status>: <reason>`
  - `aihubmix video fetch <status>` / `aihubmix video content <status>`
  - 依据：`apps/daemon/src/media/index.ts:3426, 3460, 3489, 3517, 3524`；聊天工具同形 `byok-tools.ts:1533, 1565, 1601`。
- **没有 429 自动重试**；429 只会进入消息。`mediaFailureNextStep()` 用正则 `^[A-Za-z][\w .\/-]{0,32}?\s([1-5]\d\d):\s` 从这类消息里提取状态（`packages/contracts/src/api/media.ts:189-196`），429→`retry-later`（`media.ts:198-208`）。
- **配额**：AIHubMix / Ark 路径都没有把配额变成结构化 `code`；仓库里唯一明确的配额 code 是 `AMR_INSUFFICIENT_BALANCE → add-credit` 的映射（`packages/contracts/src/api/media.ts:174`），但 `rg` 未在 daemon 找到生产者（`environment_observed`）。因此“上游配额耗尽时具体返回什么”是 `unavailable`，需要真实账号才能确认。
- `Retry-After` 只在图像重试器里解析（`apps/daemon/src/media/image-generation-retry.ts:105-124`），视频路径不读取。

---

## 4. 传输 B：Volcengine Ark 原生 seedance

### 4.1 Endpoint 与认证（`documented`）

| 项 | 值 | 依据 |
| --- | --- | --- |
| 默认 base | `https://ark.cn-beijing.volces.com/api/v3` | `apps/daemon/src/media/index.ts:1484`；`apps/daemon/src/media/models.ts:36` |
| 提交 | `POST /contents/generations/tasks` | `apps/daemon/src/media/index.ts:1519` |
| 轮询 | `GET /contents/generations/tasks/{id}` | `apps/daemon/src/media/index.ts:1563` |
| 认证 | `authorization: Bearer <key>`；`content-type: application/json` | `apps/daemon/src/media/index.ts:1521-1524` |
| key env | `OD_VOLCENGINE_API_KEY` → `ARK_API_KEY` → `VOLCENGINE_API_KEY` | `apps/daemon/src/media/config.ts:83` |

### 4.2 完整请求体（`documented`）

**关键差异**：duration/ratio/resolution **不是顶层字段**，而是以 `--flag value` 后缀拼进 text content；且只在该 prompt 尚未包含对应 flag 时追加（`apps/daemon/src/media/index.ts:1486-1499`）。

```json
{
  "model": "doubao-seedance-2-0-260128",
  "content": [
    {
      "type": "text",
      "text": "A short cinematic clip. --resolution 720p --duration 8 --ratio 16:9"
    },
    {
      "type": "image_url",
      "image_url": { "url": "data:image/png;base64,<...>" }
    }
  ]
}
```

| 项 | 规则 | 依据 |
| --- | --- | --- |
| resolution | **硬编码 `720p`** | `apps/daemon/src/media/index.ts:1491` |
| duration | `ctx.length || 5`，且已被全局 bucket clamp | `apps/daemon/src/media/index.ts:1490`；`apps/daemon/src/media/index.ts:494-507` |
| ratio | `volcengineRatioFor()`：1:1/16:9/9:16/4:3/3:4 原样，其余→16:9 | `apps/daemon/src/media/index.ts:1610-1619` |
| 首帧 | `content[1] = {type:"image_url",image_url:{url:dataURL}}`，无 role 字段 | `apps/daemon/src/media/index.ts:1506-1512` |
| prompt 为空 | 用 `A short cinematic clip.` | `apps/daemon/src/media/index.ts:1492` |

### 4.3 响应与生命周期（`documented`）

- 提交响应：`{ "id": "<task-id>" }`（`apps/daemon/src/media/index.ts:1537-1538`）。
- 轮询响应：`{ "status": "succeeded", "content": { "video_url": "…" } }`；失败 `{ "status": "failed", "error": { "message": "…" } }`（`apps/daemon/src/media/index.ts:1585-1591`）。
- 成功/失败状态：`succeeded` / `failed` / `cancelled`；其它状态继续轮询（`apps/daemon/src/media/index.ts:1585-1592`）。
- 轮询间隔 4000ms；上限默认 12 分钟，env `OD_VOLCENGINE_VIDEO_MAX_POLL_MS`（≥60000）（`apps/daemon/src/media/index.ts:1543-1549`）。
- 成功后立即 `GET video_url` 拉字节；注释说明临时 URL 只有约 24h 有效期（`apps/daemon/src/media/index.ts:1470-1475, 1598-1601`）。
- 错误文案：`volcengine task create <status>: …`、`volcengine poll <status>: …`、`volcengine task <status>: …`、`volcengine video fetch <status>`（`apps/daemon/src/media/index.ts:1529, 1559, 1591, 1599`）。

---

## 5. 传输 C：AIHubMix 的 `od media generate` 扁平 body（重点风险）

### 5.1 实际请求（`documented`）

`renderAIHubMixVideo()`（`apps/daemon/src/media/index.ts:3393-3536`）：

```json
{
  "model": "doubao-seedance-2-0-260128",
  "prompt": "A short cinematic clip.",
  "size": "1280x720",
  "seconds": "8",
  "input_reference": "data:image/png;base64,<...>"
}
```

- `size` 由 `aihubmixVideoSizeFor(ctx.aspect)` 得到（`index.ts:3377-3391`）。
- `seconds` 是**字符串**，由 `aihubmixVideoSeconds(wireModel, ctx.length || 5)` 得到（`index.ts:3406`）。
- `input_reference` 只在 `ctx.imageRef?.dataUrl` 存在时出现（`index.ts:3414-3417`）。
- 没有 `content[]`、没有 `ratio`、没有 `resolution`、没有 `generate_audio`。

### 5.2 与传输 A 的差异（`documented`）

| 维度 | A：聊天工具（家族感知） | C：`od media generate` 扁平 |
| --- | --- | --- |
| seedance body | `content[]` + `duration` + `resolution` + `ratio` | `{size, seconds, input_reference}` |
| wan body | `{input:{prompt,media}, parameters}` | 同上扁平 |
| veo | `seconds` 数字 + `size` | `seconds` 字符串 + `size` |
| sora | `seconds` 字符串 + `size` + `input_reference` | 同形（恰好接近） |
| 参考图 | seedance 走 `content[].image_url`；wan 走 `input.media` | 一律 `input_reference` |
| 测试覆盖 | 有（`apps/daemon/tests/media-adapters.test.ts`、`byok-tools.test.ts`） | **未找到视频测试**（`environment_observed`：`apps/daemon/tests/media/aihubmix.test.ts` 只覆盖 image/gemini/tts） |

**结论**：C 对 seedance/wan 是否被 AIHubMix 接受，仓库没有测试证据；从注释看，C 是“统一 `/videos` API”的旧假设，而 A 是后来按家族修正的实现。**仅在明确使用 AIHubMix 时**以 A 为准、不要复用 C；trndsttr 的 AMR 目标则应使用 §-1 native API，与 A/C 都不同（`documented` 的代码差异 + `unavailable` 的线上行为）。

注意：C 的 `aihubmixVideoSeconds()` 对 `happyhorse*` 不匹配 `wan` 前缀，会走 3–12 连续范围，而不是 `[5,10]`；这与 C 的扁平 body 一起构成第二处不一致（`documented`，`apps/daemon/src/integrations/aihubmix.ts:185-204`）。

---

## 6. 传输 D：Vela Cloud CLI（magi-2 / `vela/*`）

### 6.1 为什么是 CLI 而不是 HTTP（`documented`）

- `renderVelaVideo()` 直接 spawn `vela`，没有拼任何 URL（`apps/daemon/src/media/vela.ts:644-810`）。
- `runVelaCommand()` 解析 AMR runtime 的二进制与 env，再 `execFile`（`apps/daemon/src/integrations/vela-command.ts:257-268`）。
- AMR runtime 定义：`bin: 'vela'`、`buildArgs: () => ['agent','run']`、ACP JSON-RPC（`apps/daemon/src/runtimes/defs/amr.ts:671-705`）。
- `vela` 所需 env（AMR chat 场景）：`VELA_RUNTIME_KEY`、`VELA_LINK_URL`、可选 `VELA_OPENCODE_BIN`（`apps/daemon/src/runtimes/defs/amr.ts:31-35`）。媒体命令额外注入 `VELA_INVOCATION_SOURCE=open-design` 与可选 `VELA_WORKSPACE_ID`（`apps/daemon/src/integrations/vela-command.ts:213-226`）。

> 对 trndsttr-media 的含义：如果目标环境已登录 Vela CLI，magi-2 可用子进程；worker 在仓库里找不到 direct client（`unavailable`，仅仓库内部视角）。§-1 已由官方 Cloud 文档和 native catalog 补证 direct HTTP，因此优先 stdlib native API。

### 6.2 模型目录发现（`documented`）

命令：`vela media models --json`（`apps/daemon/src/media/vela.ts:1027-1030`）。

响应 shape（解析逻辑 `vela.ts:874-1005`）：

```json
{
  "models": [
    {
      "model": "magi-2",
      "kind": "video",
      "display_name": "Magi-2",
      "description": "Dynamic video model",
      "capabilities": {
        "durations": { "values": [4, 8], "default": 4 },
        "ratios": { "values": ["21:9", "16:9"], "default": "21:9" },
        "resolutions": { "values": ["1080P"], "default": "1080P" },
        "max_input_images": 2,
        "audio": { "values": ["on", "off"], "default": "on" }
      }
    }
  ]
}
```

- `durations/ratios/resolutions` 接受两种形态：裸数组，或 `{values:[...], default:...}`；非法/空值归一为 `null`（`vela.ts:874-909`）。
- `max_input_images` 必须是 ≥0 的整数；`audio` 只用于判断“有音频能力”，不解析具体值（`vela.ts:969-976`）。
- `enabled === false` 的条目跳过（`vela.ts:911-946`）。
- 静态 `VIDEO_MODELS` 里 provider 为 `vela` 的条目用于补 id/label/hint/caps/default；动态模型生成 `vela/<wire>`，caps 默认 `['t2v','i2v']`（有 audio 则加 `'audio'`），`max_input_images === 0` 时移除 `i2v`（`vela.ts:911-1005`）。
- 缓存：按“凭据 revision + workspaceId”分桶，TTL 5 分钟；同 key 的并发请求合并；生成时若缓存里没有目标模型，会 `forceRefresh` 一次再查（`vela.ts:65-71, 652-665, 1013-1040`）。

**magi-2 的 fixture 值**（仅测试证据，`documented`；线上目录值 `unavailable`）：durations `[4,8]` 默认 4；ratios `["21:9","16:9"]` 默认 21:9；resolutions `["1080P"]`；`max_input_images:2`；audio on/off 默认 on（`apps/daemon/tests/media/vela.test.ts:1020-1048`）。

### 6.3 提交与轮询协议（`documented`）

**提交 argv**（`apps/daemon/src/media/vela.ts:737-751`）：

```text
vela video gen
  --model <wireModel>
  --prompt <prompt>
  [--ratio <published-ratio>]
  [--resolution <published-resolution>]
  [--duration <integer>]
  [--first-frame <staged-abs-path>]
  [--ref <staged-abs-path> ...]
  --no-wait
  --json
```

- `--ratio` 只在调用方**显式**给了 aspect 时才出现；否则省略，让服务端默认值生效（`vela.ts:680-689`；测试 `apps/daemon/tests/media/vela.test.ts:1114-1125`）。
- `--duration` 只在 `length != null` 时出现。
- `--resolution` 只在调用方给了 resolution 时出现，且必须是目录里的拼写（大小写不敏感匹配，发目录原拼写；`vela.ts:261-268, 702-715`）。
- 输入图先复制到临时目录（防止 CLI 原地降采样用户文件），第一张 → `--first-frame`，其余 → `--ref`（`vela.ts:153-166, 735-748`）。
- 输入图上限：目录 `max_input_images`，否则默认 `VELA_MAX_INPUT_IMAGES = 5`（`vela.ts:70, 673-678`）。
- 提交超时：330s（`vela.ts:66, 754`）。

**提交响应**：

```json
{ "task_id": "mt_magi2", "status": "queued" }
```

缺少 `task_id` → `Vela video gen response is missing task_id`（`vela.ts:756-758`）。

**轮询 argv**（`vela.ts:766-772`）：

```text
vela video get <taskId> --output <tmp>/result.mp4 --json
```

**轮询响应**：

```json
{ "task_id": "mt_magi2", "status": "running", "progress": 0.5 }
{ "task_id": "mt_magi2", "status": "succeeded" }
{ "task_id": "mt_magi2", "status": "failed", "error": { "code": "provider_rejected", "message": "unsafe reference" } }
```

- 必须返回同名 `task_id`，否则报 `unexpected task_id`（`vela.ts:773-779`）。
- `succeeded` 时从 `--output` 指向的文件读取非空字节；空文件/缺失都失败（`vela.ts:784-794`；`readNonEmptyOutput` 在 `vela.ts:132-143`）。
- `failed` / `cancelled` / `canceled` → `Vela video task ended with status …: <error>`；错误文本优先 `task.error` 字符串，否则 `JSON.stringify(error)`，否则 `no provider error was returned`（`vela.ts:390-400, 796-798`）。
- 其它状态 → `unsupported status`（`vela.ts:799-801`）。
- 轮询间隔默认 5s；单次命令超时 90s；总超时 15 分钟；env：`OD_VELA_VIDEO_POLL_INTERVAL_MS` / `OD_VELA_VIDEO_TIMEOUT_MS` / `OD_VELA_VIDEO_POLL_COMMAND_TIMEOUT_MS`（`vela.ts:66-69, 721-731`）。
- 结束后 `rm -rf` 临时目录（`vela.ts:807-809`）。

### 6.4 Vela 校验顺序与错误（`documented`）

1. `length` 必须是正整数（0/负数/小数都拒绝，`vela.ts:648-650`）。
2. 目录查找模型；缓存未命中→强制刷新一次；仍无 → `VelaMediaError(code:'MEDIA_MODEL_UNAVAILABLE', retryable:false)`，消息含 `no generation was submitted`（`vela.ts:652-668`）。
3. 输入图数量 ≤ `max_input_images`（`vela.ts:673-678`）。
4. 显式 aspect → 必须在目录 `ratios`（默认兜底集合 `16:9/9:16/1:1`，`vela.ts:71, 680-689`）。
5. 提供 `length` → 目录必须有 durations 且包含该值（`vela.ts:691-700`）。
6. 提供 resolution → 目录必须有 resolutions 且包含该值（`vela.ts:702-715`）。

**结构化错误的不对称（重要）**：`velaMediaErrorFromFailure()` 能从 CLI stdout 的 `{error:{code,message,retryable,subject}}` 还原 `VelaMediaError`（`vela.ts:609-641`），但**只在图像路径调用**（`vela.ts:316, 483, 510`）；视频路径的 `video gen` / `video get` 失败没有被包装，CLI 的 `error.code` 不会进入 media task 的 `code` 字段（`vela.ts:737-806`；`environment_observed`：`rg velaMediaErrorFromFailure` 仅这 3 个调用点）。因此视频失败通常以普通 `Error` 文本进入 `mediaTaskErrorFromFailure()`，`nextStep` 可能落到 `contact-support`，除非消息里另有可识别状态/关键词（`documented`）。

---

## 7. 异步任务生命周期（daemon HTTP + `od` CLI）

### 7.1 HTTP 契约（`documented`）

| 方法/路径 | 请求 | 响应 | 依据 |
| --- | --- | --- | --- |
| `POST /api/projects/:id/media/generate` | JSON body（见下） | `202 {taskId,status:"running",startedAt}` | `apps/daemon/src/routes/media.ts:580-584, 1317` |
| `POST /api/tools/media/generate` | 同上 + tool token 授权 | 同上 | `routes/media.ts:1362-1375` |
| `POST /api/media/tasks/:id/wait` | `{since?:number, timeoutMs?:number}` | `{taskId,status,startedAt,endedAt,progress,nextSince,file?,error?}` | `routes/media.ts:1424-1515`；`task-store.ts:180-194` |
| `GET /api/projects/:id/media/tasks` | `?includeDone=1` | `{tasks:[…]}`（新→旧，`sequence` 破平局） | `routes/media.ts:1517-1625` |

**生成 body 字段**（`routes/media.ts:430-510` 组装，`apps/daemon/src/cli.ts:2338-2359` 发送）：

```json
{
  "surface": "video",
  "model": "doubao-seedance-2-0-260128",
  "prompt": "…",
  "output": "clip.mp4",
  "aspect": "16:9",
  "quality": "…",
  "resolution": "1080p",
  "length": 8,
  "duration": 8,
  "voice": "…",
  "audioKind": "…",
  "language": "…",
  "loop": false,
  "promptInfluence": 0.3,
  "compositionDir": "…",
  "image": "ref.png",
  "images": ["ref.png", "ref2.png"]
}
```

视频实际消费：`surface/model/prompt/output/aspect/resolution/length/image/images`；`duration` 只在音频路径使用（`routes/media.ts:430-510`）。Vela 路径对 `length` **不做**全局 bucket clamp（`apps/daemon/src/media/index.ts:494-507`），交由目录校验。

**wait 语义**：

- 单次 `timeoutMs` 被 clamp 到 `[0, 25000]`；任务终态或 `progress.length > since` 立即返回（`routes/media.ts:1477-1500`）。
- 每次返回 `nextSince = progress.length`；调用方用它做增量轮询（`task-store.ts:180-194`）。
- 任务不存在 → `404 {error:"task not found"}`（`routes/media.ts:1465`）。

### 7.2 状态机与持久化（`documented`）

- 状态：`queued | running | done | failed | interrupted`（`apps/daemon/src/media/tasks.ts:4-8, 108-115`）。
- SQLite 表 `media_tasks`，含 `run_id/surface/model/progress_json/file_json/error_json/started_at/ended_at`（`tasks.ts:137-170`）。
- 内存 live task 承载 `waiters`，终态 1 小时后 GC；若属于仍活跃的 run，则推迟（`task-store.ts:47-50, 160-177`）。
- daemon 重启：所有 `queued/running` → `interrupted`，错误 `{message:'media task interrupted by daemon restart', status:5, code:'DAEMON_RESTART'}`；终态超过 TTL 的删除（`tasks.ts:290-315`）。

### 7.3 `od media generate` / `od media wait`（`documented`）

- `od media generate` POST 后若收到 `taskId`，先输出 `task <id> queued`，再在 **25s 预算**内轮询 `/wait`；仍在跑则 stdout 输出 `{taskId,status,nextSince,elapsed}` 并以 **exit 0** 交棒（`apps/daemon/src/cli.ts:2375-2385, 2485-2597`）。
- `od media wait <taskId> [--since n]` 预算 120s；仍跑 → exit 2（`cli.ts:2449-2468, 2597`）。
- 终态退出码：`done` → 0（若 `file.providerError` 则 5）；`failed` → `snap.error.status || 5`；`interrupted` → 同理；404 → 4；dispatcher 不可达 → 3；HTTP 非 2xx → 4（`cli.ts:2517-2580, 2370-2400`）。
- **没有 cancel**：路由表里没有 `DELETE /api/media/tasks/:id`；`od` 也没有 `media cancel`。取消只能由上游状态 `cancelled/canceled` 表达，或在客户端放弃轮询（daemon 侧任务继续跑）。（`environment_observed`：`od-routes.tsv` 媒体行与 `routes/media.ts` 均无 cancel 路由；`vela.ts:796`、`media/index.ts:3487` 只处理上游取消状态。）

### 7.4 媒体执行策略门（`documented`）

daemon 在生成前检查 run 的 `mediaExecution` 策略：`mode: enabled|disabled`、`allowedSurfaces`、`allowedModels`；拒绝码 `MEDIA_EXECUTION_DISABLED` / `MEDIA_SURFACE_DENIED` / `MEDIA_MODEL_DENIED`（`apps/daemon/src/media/policy.ts:15-91`；`routes/media.ts:262-280, 332`；contracts 映射 `packages/contracts/src/api/media.ts:158-162`）。对 trndsttr-media 的含义：即使模型可用，run 也可能被策略挡住，必须保留 403 分支。

---

## 8. 错误码、429 与配额：可操作映射

### 8.1 `nextStep` 词表（`documented`）

`MEDIA_FAILURE_NEXT_STEPS`（`packages/contracts/src/api/media.ts:67-90`）：
`revise-request` · `switch-model` · `open-settings` · `sign-in` · `add-credit` · `confirm-paid-resubmission` · `retry-later` · `update-app` · `unsupported` · `contact-support`。

分类优先级（`mediaFailureNextStep()`，`packages/contracts/src/api/media.ts:228-278`）：

1. code 精确映射（大小写不敏感只有 `image_generation_waiver_unavailable` 特例）；
2. `vela/*` 模型 + 401/403 → `sign-in`，其它 BYOK + 401/403 → `open-settings`；
3. HTTP 402 → `add-credit`；404 → `switch-model`；408/425/429/5xx → `retry-later`；
4. 从消息里提取 `<tag> <status>:` 或 `<tag> (fetch|download|submit|poll|content) <status>`；
5. `no … api key|credential` → `open-settings`；`did not finish in time` → `retry-later`；
6. `retryable === true` → `retry-later`；否则 `contact-support`。

### 8.2 代码 → nextStep（`documented`）

| code | nextStep | 生产者/依据 |
| --- | --- | --- |
| `safety_rejection` | `revise-request` | contracts 映射；视频侧未找到生产者 |
| `MEDIA_EXECUTION_DISABLED` / `MEDIA_SURFACE_DENIED` | `unsupported` | `media/policy.ts` |
| `MEDIA_MODEL_DENIED` / `MEDIA_MODEL_UNAVAILABLE` | `switch-model` | `media/policy.ts`；`media/vela.ts:666-668` |
| `STUB_PROVIDER_DISABLED` | `open-settings` | `media/index.ts` 的 stub gate |
| `MEDIA_DISPATCHER_UNREACHABLE` / `DAEMON_RESTART` / `RATE_LIMITED` / `UPSTREAM_UNAVAILABLE` | `retry-later` | contracts；`tasks.ts:305-309` |
| `MEDIA_CLI_INCOMPATIBLE` | `update-app` | `media/vela.ts:74-76, 614-625` |
| `AMR_INSUFFICIENT_BALANCE` | `add-credit` | contracts 映射；daemon 内未找到生产者（`environment_observed`） |
| `AMR_AUTH_REQUIRED` / `AGENT_AUTH_REQUIRED` | `sign-in` | contracts |

### 8.3 429 / 配额在四条视频路径上的实际行为（`documented`）

| 路径 | 429 处理 | 配额处理 | 证据 |
| --- | --- | --- | --- |
| A AIHubMix 聊天工具 | 不重试；`aihubmix video submit 429: …` → 分类 `retry-later` | 无结构化 code；依赖上游文本 | `byok-tools.ts:1531-1533` |
| B Ark 原生 | 不重试；`volcengine task create 429: …` → `retry-later` | 无结构化 code | `media/index.ts:1528-1529` |
| C AIHubMix 扁平 | 不重试；`aihubmix video submit 429: …` | 无 | `media/index.ts:3425-3427` |
| D Vela CLI | CLI 非零退出 → 普通 `Error`；视频路径不解析结构化 code | 若 CLI stdout 带 `AMR_INSUFFICIENT_BALANCE`，视频路径也不会提取（只有图像路径会） | `vela.ts:737-806` |

> **`unavailable`**：AIHubMix / Ark / Vela 在真实 429 或余额不足时返回的**具体 JSON body、header（含 `Retry-After`）、配额数值**。本次没有密钥、没有发起请求，无法观察。

---

## 9. 默认值与最大约束汇总

| 约束 | 值/规则 | 作用域 | 依据 |
| --- | --- | --- | --- |
| 视频 aspect 默认 | `16:9` | 所有 provider（`defaultAspectFor`） | `apps/daemon/src/media/index.ts:936-940` |
| `MEDIA_ASPECTS` | `1:1,16:9,9:16,4:3,3:4` | 目录/工具枚举 | `apps/daemon/src/media/models.ts:230` |
| 全局视频 length bucket | `[3,5,8,10,15,30]`，最近值（平局取小），带 warning | 非 vela 的 `generateMedia` | `models.ts:231`；`index.ts:297-326, 494-507` |
| vela length | 不做 bucket；正整数，随后按目录 durations 校验 | vela | `apps/daemon/src/media/index.ts:494-507`；`vela.ts:648-650, 691-700` |
| AIHubMix 默认时长 | 5s（聊天工具 clamp 4–15；扁平路径 `ctx.length || 5`） | AIHubMix | `byok-tools.ts:146-148, 762-768`；`media/index.ts:3406` |
| seedance duration | 无声明 → 3–12 clamp | AIHubMix seedance | `video.ts:55-57` |
| wan2.5 duration | 5/10 | AIHubMix wan | `seed.ts:43,53` |
| happyhorse duration | 5 | AIHubMix happyhorse | `seed.ts:124` |
| wan2.6 duration | 未声明 → 3–12 clamp | AIHubMix wan2.6 | `seed.ts:57-63` |
| veo duration | 4/6/8 | AIHubMix veo | `seed.ts:101,109`；`aihubmix.ts:189-190` |
| sora duration | 4/8/12，字符串发送 | AIHubMix generic | `seed.ts:75,85`；`video.ts:240` |
| Ark duration | `ctx.length || 5`（已 bucket） | Ark seedance | `media/index.ts:1490` |
| Ark resolution | 固定 `720p` | Ark seedance | `media/index.ts:1491` |
| Vela 总超时 | 15 min | vela | `vela.ts:69` |
| Vela 轮询 | 5s 间隔；单次 get 90s；提交 330s | vela | `vela.ts:66-69` |
| Vela 输入图上限 | 目录 `max_input_images`，否则 5 | vela | `vela.ts:70, 673-678` |
| AIHubMix 轮询 | 聊天 5s×144≈12min；扁平 4s、默认 12min | AIHubMix | `byok-tools.ts:120-121`；`media/index.ts:3440-3445` |
| Ark 轮询 | 4s；默认 12min | Ark | `media/index.ts:1543-1549` |
| 任务终态保留 | 1h | daemon | `task-store.ts:47-50` |

---

## 10. Unknown / unavailable / operator_required 清单

| # | 未知项 | 标签 | 说明/下一步 |
| --- | --- | --- | --- |
| 1 | AIHubMix 是否在生产环境接受 `happyhorse-1.0-i2v` 的 data URL 首帧 | `unavailable`（源码注释自述“可能要求公网 URL”） | 需要真实 key 做一次最小 i2v；注意计费 |
| 2 | `od media generate --model aihubmix-…` 的扁平 body 对 seedance/wan 是否有效 | `unavailable` | 仓库无该 renderer 的视频测试；建议直接用 A 的家族 body |
| 3 | magi-2 线上目录的真实 durations/ratios/resolutions/audio | `unavailable`（只有测试 fixture） | 需要 Vela 账号执行 `vela media models --json` |
| 4 | AIHubMix / Ark / Vela 的 429、余额不足具体响应与 `Retry-After` | `operator_required` | 需要账号与受控的一次失败请求 |
| 5 | `AMR_INSUFFICIENT_BALANCE` 由谁生产 | `unavailable` | contracts 有映射，daemon 内无生产者；可能来自 Vela CLI 输出，但视频路径不解析 code |
| 6 | `normalizeVideoResponse()` 是否有生产调用 | `documented`（无调用） | 全仓仅定义处命中；不要依赖它 |
| 7 | `extraImageRefs`（多参考图）在生产路径的覆盖 | `documented`（未使用） | 只有纯函数/测试支持；聊天工具与 renderer 都只传 1 张 |
| 8 | Vela 直连 HTTP 媒体 endpoint | `unavailable` | 仓库只实现 CLI；需 Vela 官方文档/账号 |
| 9 | 视频任务的取消 | `documented`（不存在） | 无 cancel 路由/CLI；只能等待或放弃轮询 |
| 10 | 真实 402/配额文案的 `nextStep` 是否如映射般工作 | `unavailable` | 映射逻辑 `documented`，触发条件未实测 |
| 11 | Ark 的临时 `video_url` 24h 有效期 | `documented`（源码注释） | 未独立验证；因此必须落盘 |

---

## 11. Python stdlib 最小实现建议

目标：不引入第三方依赖，能跑 seedance（AIHubMix 家族体）、wan/happyhorse（同）、magi-2（Vela CLI），并完整覆盖提交/轮询/下载/错误分类。**不要把 key 写进日志或异常文本。**

### 11.1 通用 HTTP 与 data URL

```python
import base64, json, mimetypes, os, subprocess, tempfile, time
import urllib.error, urllib.request

def request_bytes(url, *, method="GET", payload=None, headers=None, timeout=60):
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    h = {"content-type": "application/json"} if body is not None else {}
    h.update(headers or {})
    req = urllib.request.Request(url, data=body, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()  # 保留状态码，交给分类器

def data_url(path):
    mime = mimetypes.guess_type(path)[0] or "image/png"
    with open(path, "rb") as fh:
        return f"data:{mime};base64," + base64.b64encode(fh.read()).decode("ascii")
```

> 不要 `print(headers)`；`authorization` 与 `APP-Code` 只放在请求头里。

### 11.2 家族 body 构造（镜像 `video.ts`）

```python
def family_of(model):
    m = model.lower()
    if m.startswith("doubao-seedance-"): return "seedance"
    if m.startswith("wan") or m.startswith("happyhorse"): return "wan"
    if m.startswith("veo"): return "veo"
    return "generic"

def snap_duration(allowed, requested):
    req = requested if isinstance(requested, (int, float)) else 5
    if not allowed:
        return min(12, max(3, round(req)))
    return min(allowed, key=lambda v: (abs(v - req), v))

def resolution_token(resolution, size):
    tok = (resolution or "").strip().lower()
    if tok in ("480p", "720p", "1080p"): return tok
    raw = (size or resolution or "").strip().lower().replace("×", "x")
    if "x" in raw:
        try:
            a, b = (int(x) for x in raw.split("x", 1))
            short = min(a, b)
            return "480p" if short <= 480 else "720p" if short <= 720 else "1080p"
        except ValueError:
            pass
    return "720p"
```

**seedance**：

```python
def seedance_body(model, prompt, *, duration=5, ratio="16:9",
                  resolution=None, size=None, ref_png=None, extras=()):
    content = [{"type": "text", "text": prompt}]
    if ref_png:
        content.append({"type": "image_url",
                        "image_url": {"url": data_url(ref_png)},
                        "role": "first_frame"})
    for p in extras:
        content.append({"type": "image_url",
                        "image_url": {"url": data_url(p)},
                        "role": "reference_image"})
    body = {"model": model, "prompt": prompt,
            "duration": snap_duration(None, duration),  # 3..12
            "content": content,
            "resolution": resolution_token(resolution, size)}
    if ratio: body["ratio"] = ratio
    return body
```

**wan / happyhorse**（允许集按模型传；`wan2.5`/`happyhorse` 分别用 `[5,10]`/`[5]`）：

```python
def wan_body(model, prompt, *, allowed_durations, duration=5, ratio="16:9",
             resolution=None, size=None, ref_png=None):
    inp = {"prompt": prompt}
    if ref_png:
        inp["media"] = [{"type": "first_frame", "url": data_url(ref_png)}]
    params = {
        "resolution": resolution_token(resolution, size).upper(),
        "duration": snap_duration(allowed_durations, duration),
        "prompt_extend": True,
        "watermark": False,
    }
    if ratio: params["aspect_ratio"] = ratio
    return {"model": model, "input": inp, "parameters": params}
```

### 11.3 提交 / 轮询 / 下载

```python
BASE = "https://aihubmix.com/v1"
STATUS_DONE = {"completed", "succeeded", "done"}
STATUS_FAIL = {"failed", "cancelled", "error"}

def generate_aihubmix(body, api_key, *, poll_s=5, deadline_s=720):
    headers = {"authorization": f"Bearer {api_key}", "APP-Code": "DMCY9912"}
    status, raw = request_bytes(f"{BASE}/videos", method="POST",
                                payload=body, headers=headers)
    if status != 200:
        raise RuntimeError(f"aihubmix video submit {status}: {raw[:240]!r}")
    task_id = (json.loads(raw).get("id")
               or (json.loads(raw).get("data") or {}).get("id"))
    if not task_id:
        raise RuntimeError("aihubmix video response missing id")

    started = time.monotonic()
    direct = None
    while time.monotonic() - started < deadline_s:
        time.sleep(poll_s)
        status, raw = request_bytes(f"{BASE}/videos/{task_id}", headers=headers)
        if status != 200:
            raise RuntimeError(f"aihubmix video poll {status}: {raw[:240]!r}")
        data = json.loads(raw)
        st = data.get("status") or (data.get("data") or {}).get("status") or ""
        if st in STATUS_DONE:
            direct = (data.get("video_url") or data.get("url")
                      or data.get("output_url")
                      or (data.get("data") or {}).get("video_url")
                      or (data.get("data") or {}).get("url"))
            break
        if st in STATUS_FAIL:
            reason = ((data.get("error") or {}).get("message")
                      if isinstance(data.get("error"), dict) else data.get("error")) or st
            raise RuntimeError(f"aihubmix video task {st}: {reason}")
    else:
        raise RuntimeError("aihubmix video did not finish in time")

    if direct:
        same_origin = direct.startswith(BASE + "/")
        status, raw = request_bytes(direct, headers=headers if same_origin else {})
        if status != 200:
            raise RuntimeError(f"aihubmix video fetch {status}")
        return raw
    status, raw = request_bytes(f"{BASE}/videos/{task_id}/content", headers=headers)
    if status != 200:
        raise RuntimeError(f"aihubmix video content {status}")
    return raw
```

> 关键点：**提交 POST 绝不因网络异常重试**（可能已计费）；轮询 GET 可以容忍瞬时失败，但仓库实现是“失败即抛”，最小实现保持一致即可。

### 11.4 Vela / magi-2（CLI）

```python
def vela_json(args, timeout=330):
    proc = subprocess.run(["vela", *args], capture_output=True, text=True, timeout=timeout)
    if proc.returncode != 0:
        # stderr 可能含上游状态；不要把 env 或凭据拼进日志
        raise RuntimeError(f"vela {' '.join(args[:2])} failed: {proc.stderr.strip()[:300]}")
    return json.loads(proc.stdout)

def generate_vela(model, prompt, *, ratio=None, resolution=None, duration=None,
                  first_frame=None, refs=(), poll_s=5, deadline_s=900):
    models = vela_json(["media", "models", "--json"], timeout=30)["models"]
    entry = next((m for m in models
                  if m.get("model") == model and m.get("kind") == "video"
                  and m.get("enabled") is not False), None)
    if not entry:
        raise RuntimeError(f"unknown or unavailable video model: {model}")
    caps = entry.get("capabilities") or {}
    allowed_ratios = (caps.get("ratios") or {}).get("values") if isinstance(caps.get("ratios"), dict) else caps.get("ratios")
    allowed_res = (caps.get("resolutions") or {}).get("values") if isinstance(caps.get("resolutions"), dict) else caps.get("resolutions")
    allowed_dur = (caps.get("durations") or {}).get("values") if isinstance(caps.get("durations"), dict) else caps.get("durations")
    if ratio and allowed_ratios and ratio not in allowed_ratios:
        raise RuntimeError(f"unsupported ratio {ratio}; supported: {allowed_ratios}")
    if duration is not None and (not allowed_dur or duration not in allowed_dur):
        raise RuntimeError(f"unsupported duration {duration}; supported: {allowed_dur}")
    if resolution and (not allowed_res or resolution.upper() not in {r.upper() for r in allowed_res}):
        raise RuntimeError(f"unsupported resolution {resolution}; supported: {allowed_res}")

    with tempfile.TemporaryDirectory(prefix="vela-video-") as tmp:
        out = os.path.join(tmp, "result.mp4")
        args = ["video", "gen", "--model", model, "--prompt", prompt]
        if ratio: args += ["--ratio", ratio]
        if resolution: args += ["--resolution", resolution]
        if duration is not None: args += ["--duration", str(duration)]
        if first_frame: args += ["--first-frame", first_frame]
        for ref in refs: args += ["--ref", ref]
        args += ["--no-wait", "--json"]
        submitted = vela_json(args)
        task_id = submitted.get("task_id")
        if not task_id:
            raise RuntimeError("Vela video gen response is missing task_id")

        st = submitted.get("status") or "queued"
        started = time.monotonic()
        while time.monotonic() - started < deadline_s:
            time.sleep(poll_s)
            task = vela_json(["video", "get", task_id, "--output", out, "--json"], timeout=90)
            if task.get("task_id") != task_id:
                raise RuntimeError("Vela video get returned unexpected task_id")
            st = task.get("status")
            if st == "succeeded":
                with open(out, "rb") as fh:
                    return fh.read()
            if st in ("failed", "cancelled", "canceled"):
                err = task.get("error")
                if isinstance(err, dict):
                    err = err.get("message") or json.dumps(err, ensure_ascii=False)
                raise RuntimeError(f"Vela video task ended with status {st}: {err}")
            if st not in ("queued", "running"):
                raise RuntimeError(f"Vela video task returned unsupported status {st}")
        raise RuntimeError(f"Vela video task timed out; last status {st}")
```

> Vela 的 `media models` 响应里 `capabilities.durations` 可能是裸数组或 `{values,default}`，上面的取值要兼容两种；`audio` 目前不影响请求（renderer 从不发 `--generate-audio`）。`first_frame` / `refs` 必须由调用方先复制到临时目录（renderer 的 `stageInputImages()` 就是为了避免 CLI 原地改动用户文件，`vela.ts:153-166`）。

### 11.5 错误分类（与 contracts 对齐）

```python
def next_step(status=None, message="", od_owned=False, retryable=None):
    if status in (401, 403): return "sign-in" if od_owned else "open-settings"
    if status == 402: return "add-credit"
    if status == 404: return "switch-model"
    if status in (408, 425, 429) or (status or 0) >= 500: return "retry-later"
    low = message.lower()
    if "no " in low and ("api key" in low or "credential" in low): return "open-settings"
    if "did not finish in time" in low: return "retry-later"
    if retryable is True: return "retry-later"
    return "contact-support"
```

> 生产级实现应把 `MEDIA_MODEL_UNAVAILABLE → switch-model`、`MEDIA_CLI_INCOMPATIBLE → update-app` 等 code 映射放在状态判断之前（顺序见 §8.1）。

---

## 12. 对 trndsttr-media 的落地建议（按优先级）

1. **先选传输，再谈模型**（`documented`）：
   - 目标是本契约的 AMR → 一律优先 §-1 native `/api/v1/media/videos/tasks`，先读 expand=schema，Python stdlib 即可。
   - 仅有 AIHubMix key、要 seedance/wan → 才用 A 的家族 body（§3.2/§3.3），不要用 C 的扁平 body。
   - 仅有 Volcengine key、只要 seedance → B 更短（body 只有 `content[]`），但 duration/ratio 必须写进 prompt 文本。
   - 已有 Vela 登录且选择 CLI → D 是 optional；不是 magi-2 或 native AMR 的必需依赖。
2. **把“家族”做成显式路由，不要靠模型名猜两次**：仓库里已经出现两套规则（`deriveVideoFamily` vs `aihubmixVideoSeconds` 的 `wan` 前缀），happyhorse 在第二套里会落空。实现时应以 capability/family 字段为唯一事实源（`documented` 的差异，`video.ts:31-45` vs `aihubmix.ts:185-204`）。
3. **参考图位置是传输契约的一部分**：native AMR 统一先 upload/commit，再传 `images:[{asset_id,role}]`；只有 AIHubMix 才区分 seedance `content[].image_url`、wan `input.media[]`、generic `input_reference`。不要把 provider data URL 形状带进 native API（`documented`）。
4. **duration 的“默认值”不要自己发明**：native 以当前 input_schema 为准，不需要的字段省略，冲突时显式发送合法正整数；MAGI/HappyWan defaults 与 Wan 的异常 `"p"` 已在 §-1 记录。Vela/AIHubMix 的默认规则不能覆盖 native schema（`environment_observed`）。
5. **异步生命周期以 native task 为准**：提交后立即保存 `task_id`， poll 到 `succeeded/failed/cancelled`，视频从 `/content` 下载并保留总 deadline；daemon 的 `since/nextSince`、25s wait、1h GC 仅是 optional interop 模型（`documented`）。
6. **重试纪律**：提交 POST 不重试；轮询 GET 可重试；429 只做分类与退避建议，不自动二次计费（`documented`：视频路径无重试器）。
7. **安全**：资产 URL 必须 SSRF 校验 + `redirect:'error'`；同源才带 key；日志不打印 header/body/data URL（`documented`，`aihubmix-asset-ssrf.test.ts`）。
8. **能力发现**：AMR 用 `GET /api/v1/media/models?expand=schema`，`/v1/models` 只做 modalities 粗筛；Vela CLI `media models --json` 是 optional 对照。AIHubMix 目录只在明确使用该 provider 时读取；静态 seed 永远不是当前 native wire 的权威（`environment_observed`）。

---

## 13. 侦察记录（可复现）

### 13.1 本次执行的只读命令（`environment_observed`）

```text
git -C /fast/scratch/opendesign/open-design rev-parse HEAD
git -C /fast/scratch/opendesign/open-design log -1 --format='%H %cI %s'
wc -l apps/daemon/src/media-adapters/*.ts apps/daemon/src/media/*.ts ...
rg -n 'magi|happywan|buildVideoRequest|normalizeVideoResponse|/videos|video gen|video get' ...
nl -ba apps/daemon/src/media-adapters/video.ts | sed -n '...'
nl -ba apps/daemon/src/media/index.ts | sed -n '...'
nl -ba apps/daemon/src/media/vela.ts | sed -n '...'
```

- 未执行：`npm`/`pnpm`/`vitest`/构建/生成/网络请求。
- 未安装或更新任何工具（无安装记录需要报告）。
- 未读取 `.env`、`media-config.json` 或任何凭据文件；`aihubmixHeaders()` 的 `APP-Code` 值来自公开源码 `apps/daemon/src/integrations/aihubmix.ts:22`，不是密钥。

### 13.2 关键证据索引（路径:行号）

| 事实 | 路径:行号 |
| --- | --- |
| 家族判定 | `apps/daemon/src/media-adapters/video.ts:31-45` |
| duration 快照 | `apps/daemon/src/media-adapters/video.ts:52-62` |
| resolution token | `apps/daemon/src/media-adapters/video.ts:74-88` |
| seedance body | `apps/daemon/src/media-adapters/video.ts:184-197` |
| seedance content | `apps/daemon/src/media-adapters/video.ts:152-171` |
| wan body | `apps/daemon/src/media-adapters/video.ts:198-214` |
| 纯函数响应归一化（未用） | `apps/daemon/src/media-adapters/video.ts:272-292` |
| seedance/wan/happyhorse 能力 | `apps/daemon/src/media-adapters/seed.ts:13-64, 112-126` |
| AIHubMix headers / base / wire / seconds | `apps/daemon/src/integrations/aihubmix.ts:22-44, 171-204` |
| 聊天工具提交/轮询/下载 | `apps/daemon/src/byok-tools.ts:1423-1693` |
| Ark 原生 seedance | `apps/daemon/src/media/index.ts:1470-1619` |
| AIHubMix 扁平视频 | `apps/daemon/src/media/index.ts:3377-3536` |
| Vela 视频 renderer | `apps/daemon/src/media/vela.ts:644-810` |
| Vela 目录解析 | `apps/daemon/src/media/vela.ts:874-1005` |
| Vela 命令/env | `apps/daemon/src/integrations/vela-command.ts:213-268` |
| daemon 202 / wait / list | `apps/daemon/src/routes/media.ts:580-584, 1317, 1424-1515, 1517` |
| task 状态/重启对账 | `apps/daemon/src/media/tasks.ts:4-8, 290-315` |
| task store/GC/snapshot | `apps/daemon/src/media/task-store.ts:47-50, 160-194` |
| `nextStep` 词表/分类 | `packages/contracts/src/api/media.ts:67-90, 198-278` |
| AMR runtime / 媒体过滤 | `apps/daemon/src/runtimes/defs/amr.ts:31-35, 106-123, 671-705` |
| 精确 body 断言 | `apps/daemon/tests/media-adapters.test.ts:81-92, 200-280` |
| 实际 seedance 提交 | `apps/daemon/tests/byok-tools.test.ts:1005-1016` |
| wan i2v 实际提交 | `apps/daemon/tests/byok-tools.test.ts:1305-1335` |
| magi-2 动态目录 | `apps/daemon/tests/media/vela.test.ts:1015-1145` |

---

## 14. 一句话给 Main

**trndsttr 应采用 §-1 的官方 native AMR `/api/v1/media/videos/tasks`（所有 seedance/wan/happywan/magi-2 统一 submit→poll→content），而不是 AIHubMix body；Vela CLI 与 daemon 仅是 optional 封装。AIHubMix 的家族感知 `content[]`/`input.media+parameters` 与其扁平 body 分叉只用于 provider 研究；本工作区两次 native 视频提交均以 429 `tier_limit_exceeded` 拒绝，未创建任务，故不得声称视频生成已实测成功。**
