# image-wire — OpenDesign 三家族图像生成 wire 侦察

**侦察对象**：`/fast/scratch/opendesign/open-design`（只读），git HEAD `5898d2fe`，提交时间 `2026-12-10T05:32:17Z`，工作树干净。
**报告落点**：`/home/vgpnk/Projects/worktrees/ytchan-gen-recon/research/opendesign/image-wire.md`（本仓库 HEAD `eb40e50`）。
**边界**：未运行任何 live generation，未读取/打印任何 AMR/API key，未登录 Vela，未调用任何 provider/AMR API，未运行测试，未提交。除源码阅读、仓库测试断言和本机只读 CLI `--help` 外，本会话还读取了官方 OpenDesign Cloud API 文档 `https://open-design.ai/help/cloud-api/`（公开页，2026-12-11）以及工作树内另一 lane 的 `catalog/generation.json` / `research/opendesign/wire.md`（AMR native catalog，2026-12-11）；这些是**交叉证据**，会在正文中单独标注。

---

## 0. 证据标签与结论先行

### 0.1 标签口径

| 标签 | 本报告中的含义 |
|---|---|
| `documented（源码）` | 在 open-design 仓库源码/测试中可直接复核；给出 `path:line`。这是“源码证据”，**不是**对上游 API 的实测。 |
| `documented（仓库内注释）` | 源码注释引用了上游文档/实测结论（例如 SenseAudio 文档、Vela 错误语义）；未在本会话独立验证。 |
| `documented（官方文档）` | 官方 OpenDesign Cloud API 文档 `https://open-design.ai/help/cloud-api/`；本会话读取，但未调用 API。 |
| `documented（peer artifact）` | 同工作树另一 lane 的 `catalog/generation.json` / `research/opendesign/wire.md`；引用时注明其证据等级，本 agent 未复现。 |
| `environment_observed` | 本机只读观测：仓库 HEAD、文件存在性、`vela --version` / `vela ... --help` 输出。 |
| `empirically_tested` | **本 agent 没有**对任何图像 provider/AMR API 发起真实请求，因此不把本报告的任何事实标成自己的 `empirically_tested`；引用 peer 的实测时会注明 “by that lane”。 |
| `unavailable` | 本报告没有取得的事实，例如 native AMR 的 `PUT upload_url` 签名细节、签名 URL 有效期、真实 provider 是否接受某 body。 |
| `operator_required` | 需要账户、密钥、登录态或产品决策才能确认，例如 AMR 额度、模型 entitlement、是否允许绕过 daemon 直调 `vela` 或用 native API。 |

### 0.2 结论先行

1. **`apps/daemon/src/media-adapters/` 与图像三家族无关。** `types.ts:27` 的 `MediaFamily` 只有 `seedance | wan | veo | generic`，`seed.ts:128-242` 只有视频模型，`index.ts:3-7` 只导出这些；`grep -n "gpt-image\|nano-banana\|seedream" apps/daemon/src/media-adapters/*.ts` 为空。图像 wire 全部在单体文件 `apps/daemon/src/media/index.ts`（4447 行）以及 `media/vela.ts`、`integrations/aihubmix.ts` 中，**没有 capability registry / adapter 抽象**。
2. 三家族在源码里各有 **多条互不一致的实现路径**：
   - gpt-image：OpenAI BYOK、`custom-image` 代理、AIHubMix、ImageRouter、Vela Cloud；
   - nano-banana：Google 直连、AIHubMix Gemini-native、Vela Cloud（另有 OpenRouter 的 Gemini image 路径）；
   - seedream：Volcengine Ark（seedream-3/seededit）、SenseAudio（seedream-5）、Vela Cloud（seedream-5.0/5.5）。
3. **只看 open-design 源码，AMR 图像走 Vela Cloud（`vela/*`）CLI；但官方 Cloud API 另行提供 native HTTP，backend 首选后者。** OpenDesign 对 AMR runtime 的默认图像模型硬编码为 `vela/gpt-image-2`（`apps/daemon/src/prompts/system.ts:572-582`），图像模型默认项也是 `vela/gpt-image-2`（`apps/daemon/src/media/models.ts:88`）。AMR chat 的模型选择器明确过滤掉 `gpt-image-*`/`nano-banana-*`/`seedream-*`（`apps/daemon/src/runtimes/defs/amr.ts:105-118`），说明 AMR runtime 本身不生成图，图像由独立的 media dispatcher 完成。**但**官方文档 `https://open-design.ai/help/cloud-api/` 给出的 native AMR HTTP（§0.3/§7.2）不依赖 daemon，是 trndsttr-media 的更短路径。
4. **daemon 的 Vela 路径不是 HTTP，是本地 CLI 子进程。** `renderVelaImage` 调用 `vela image gen|edit ... --json`，从临时输出文件取字节（`media/vela.ts:405-541`）。daemon 源码只能从错误信息里看到 Vela 服务端的 `/api/v1/media/images/tasks/mit_...`（`vela.ts:104-111`），没有请求 schema；但**官方 Cloud API 文档**已经把 native HTTP 的请求/轮询/下载/上传 schema 写清楚了（§7.2）。因此“schema unavailable”只适用于 daemon 源码内部的 CLI 封装，不适用于 AMR 产品 API。
5. **参考图支持严重不对称。** 目录里部分 gpt-image/seedream 条目声称 `i2i`，但对应的直连 renderer（`renderOpenAIImage`、`renderVolcengineImage`、`renderNanoBananaImage`）完全不读 `ctx.imageRef`；daemon 里真正发送参考图的图像路径只有 `custom-image`、SenseAudio、Vela、MiniMax。native AMR（§7.2）则通过 committed `asset_id[]` 支持 edit，是另一套机制。详见 §6.2。
6. **daemon 里只有两条图像路径带自动重试**：`custom-image`（`media/index.ts:1175-1185`）和 Nano Banana（`media/index.ts:1775-1785`），且只对 429/503 重试一次，遵守 `Retry-After`，上限 60 秒（`media/image-generation-retry.ts:81-175`）。OpenAI、Volcengine、SenseAudio、AIHubMix、ImageRouter、OpenRouter 都没有自动重试；429/503 会直接变成错误串，交给 `nextStep` 分类。native AMR 是 async task，不是这条重试逻辑。
7. **所有 provider 调用在 OpenDesign 进程内都是同步等待**（HTTP 或 CLI 子进程）；异步的是 OpenDesign 自己的任务层：`POST /api/projects/:id/media/generate` 返回 `202 {taskId,...}`，后台继续跑 provider，`POST /api/media/tasks/:id/wait` 轮询（`routes/media.ts:310-612`、`1424-1515`）。Vela CLI 默认等待；daemon 给它的超时是 330 秒（`vela.ts:63`、`477`），失败时可用 `vela image get <task_id> --wait` 续接（`vela.ts:479-511`）。

### 0.3 重要更正：原生 AMR HTTP 是 backend 首选，daemon 的 Vela CLI 只是另一条实现

本报告最初只依据 open-design 源码，会得出“Vela 只能走 CLI、上游 HTTP schema unavailable”的结论。读取官方 Cloud API 文档和同工作树另一 lane 的 native catalog 后，这个结论需要限定：

- **官方文档**：`https://open-design.ai/help/cloud-api/`（`documented（官方文档）`，本会话 2026-12-11 读取）明确给出原生 AMR Cloud API：
  - `GET /api/v1/media/models`（可带 `include_audio=true`）读取当前 workspace 的模型、`output_profiles`、`legacy_aliases`、`parameters`；
  - `POST /api/v1/media/images/generations` 与 `POST /api/v1/media/images/edits` 提交图像任务；
  - `GET /api/v1/media/images/tasks/{task_id}` 轮询；
  - 编辑参考图先 `POST /api/v1/media/uploads` → `PUT upload_url` → `POST /api/v1/media/uploads/{asset_id}/commit`，再把 committed `asset_id` 放进 `images`；
  - 成功任务从 `assets[n].url` 下载（签名 URL，过期后重新查询任务取新 URL）。
  - 认证：`Authorization: Bearer $OPENDESIGN_API_KEY`；提交带 `Idempotency-Key`；提交返回 HTTP `202 {task_id,...}`；状态为 `succeeded | failed | cancelled`。
  - 根 URL：`https://amr-link.open-design.ai`；文档中的图片路径为 `/api/v1/media/images/...`，不是 daemon 的 `vela/*` 目录。
- **同工作树 peer 产物**：`catalog/generation.json`（`environment_observed（工作树内 peer 产物，2026-12-11；本 agent 未复现其 live 探测）`）记录 17 个 `/v1` image/video-output 条目（15 个带 native schema，2 个明确标记 native absence），并给出 protocol verdict：「adopt direct native AMR HTTP from Python stdlib」；其 warning 明确说 daemon 的 AIHubMix `/v1/images/generations`、`/v1/videos` wire **不是** native AMR media API。`research/opendesign/wire.md`（同一 worktree 的另一 lane）进一步记录了 live 202/poll/download 与 reference upload 证据（`empirically_tested` by that lane；本 agent 未复现）。
- **open-design 源码**：`apps/daemon/src/media/vela.ts:405-541` 的 Vela 路径是 `vela image gen|edit` CLI 子进程；daemon 不使用本节的原生 HTTP。`apps/daemon/src/media-adapters/*` 是视频/AIHubMix 风格的 adapter，**不是** native AMR API。

因此，后端路径选择应改为：

1. **有 OpenDesign Cloud API key** → 原生 AMR HTTP（§7.2）。不依赖 Node、daemon、`vela` CLI，最贴合 trndsttr-media 的 Python stdlib 约束。
2. **只有 OpenDesign daemon / `vela` 登录** → daemon/CLI（§7.3），这是源码内部路径，不是产品 API。
3. **只有 BYOK provider key** → 直连 provider（§7.4），不走 AMR 账单。

后文的 §2-§5 描述的是 **daemon 的 provider wire**（OpenAI/Google/Volcengine/SenseAudio/AIHubMix/ImageRouter/OpenRouter）和 daemon 的 Vela CLI 实现；它们与 native AMR HTTP 的字段映射不同，不能混用。特别是：native AMR 用 `output:{aspect_ratio,resolution}` + committed asset IDs；daemon 的 OpenAI/Volcengine/SenseAudio wire 用像素 `size` + data URL，两者不是同一协议。

---

## 1. 源码地图

| 文件 | 角色 | 关键行 |
|---|---|---|
| `apps/daemon/src/media-adapters/types.ts` | 视频 family/capability 类型；`MediaFamily` 只有 4 个视频族 | `27`；`84-115` 是 `VideoBuildInput`/`BuiltVideoRequest` |
| `apps/daemon/src/media-adapters/seed.ts` | 视频模型种子（seedance/wan/sora/veo/happyhorse） | `128-242` |
| `apps/daemon/src/media-adapters/index.ts` | 只导出视频 registry | `3-7` |
| `apps/daemon/src/media-adapters/capabilities.ts` | 视频 capability registry | `1-40` |
| `apps/daemon/src/media/models.ts` | 图像/视频/音频模型目录、provider 默认 base URL、产品别名 | providers `33-85`；`IMAGE_MODELS 87-159`；别名 `234-247` |
| `apps/daemon/src/media/index.ts` | 图像 renderers + 调度器（monolith） | 调度 `351-922`；OpenAI `978-1061`；ImageRouter `1063-1096`；custom `1133-1193`；Volcengine `1622-1672`；Nano Banana `1750-1850`；OpenRouter `1890-1998`；SenseAudio `3148-3233`；AIHubMix `3245-3339` |
| `apps/daemon/src/media/vela.ts` | Vela Cloud 图像/视频 CLI 包装、catalogue、错误解码 | 图像 `405-541`；catalogue `303-319`、`911-1045`；错误 `549-642` |
| `apps/daemon/src/media/config.ts` | provider 凭据、base URL、模型别名 | env keys `71-108`；解析 `356-375`；别名 `236-244` |
| `apps/daemon/src/media/image-generation-retry.ts` | 付费图像 POST 的窄重试 | `81-175` |
| `apps/daemon/src/media/amr-image-staging.ts` | AMR **聊天附件**暂存，不是生成参考图 | `40-76`；调用点 `server.ts:11953-11956` |
| `apps/daemon/src/integrations/aihubmix.ts` | AIHubMix header/协议分类/Gemini 图像 helper | `62-75`、`93-158`、`289-295` |
| `packages/contracts/src/api/media.ts` | 媒体失败分类（`nextStep`） | `154-208`、`228-257` |
| `apps/daemon/src/routes/media.ts` | HTTP 任务层 | `310-612`、`1317-1380`、`1424-1515` |
| `apps/daemon/src/cli.ts` | `od media generate` / `wait` | `2280-2387`、`2485-2595` |
| `apps/daemon/src/runtimes/defs/amr.ts` | AMR runtime 定义；媒体模型过滤 | `105-118`、`671-705` |
| `apps/web/src/media/models.ts` | 前端模型目录 + Vela 参数矩阵 | `328-430`、`803-856` |

`environment_observed`：上述文件均存在；`apps/daemon/src/media-adapters/` 仅 5 个 `.ts`（`capabilities.ts/index.ts/seed.ts/types.ts/video.ts`）。

---

## 2. 家族 A：gpt-image

> **层说明**：native AMR 的 gpt-image 走 §7.2（模型 `gpt-image-2`、`gpt-image-2.6-flare`、`gpt-image-2.6-sunburst`，`output` + `202 task_id`）。本节以下全部是 **daemon 的 provider wire**（OpenAI BYOK / custom / AIHubMix / ImageRouter / Vela CLI），不要把两套字段混用。

### 2.1 路径 A1 — OpenAI BYOK 直连（provider `openai`）

**入口与默认值**
- `renderOpenAIImage`：`apps/daemon/src/media/index.ts:978-1061`。
- 没有 key 时的错误：`apps/daemon/src/media/index.ts:975-981`（`no OpenAI credential — … OPENAI_API_KEY`）。
- 默认 base URL：`https://api.openai.com/v1`（`index.ts:982`）；provider 目录同值（`models.ts:34`）。
- 环境变量优先级：`OD_OPENAI_API_KEY` → `OPENAI_API_KEY` → `AZURE_API_KEY` → `AZURE_OPENAI_API_KEY`（`config.ts:77-82`）。
- 凭据解析顺序：env → stored `media-config.json` → 仅 OpenAI 的 `~/.codex/auth.json` 中的 `OPENAI_API_KEY`（`config.ts:296-308`、`356-375`）。

**URL**
- `buildOpenAIImageUrl`（`index.ts:1308-1321`）在 `buildOpenAICompatibleGenerationUrl`（`1296-1306`）基础上拼 `/images/generations`：
  - base 以 `/images/generations` 结尾 → 原样使用；
  - base 以 `/images/edits` 结尾 → 改回 `/images/generations`（`normalizeOpenAICompatiblePath`，`1277-1294`）；
  - 否则追加 `/images/generations`。
- Azure 检测：`*.azure.com` 或路径含 `/openai/deployments/`（`1264-1269`）；Azure 自动补 `api-version=2024-02-01`（`1317-1319`、`957`）。

**完整请求 JSON（源码默认值）**（`index.ts:986-1008`）

```json
{
  "prompt": "<ctx.prompt，空则 'A high-quality reference image.'>",
  "n": 1,
  "size": "<openaiSizeFor(ctx.model, ctx.aspect)>",
  "model": "<ctx.wireModel>",
  "quality": "high"
}
```

- `model`：Azure 分支**不发送**（部署名在 URL 里，`index.ts:991-997`）；非 Azure 发 `ctx.wireModel`（别名后的 wire 名）。
- `quality`：`ctx.model` 以 `dall-e-` 开头时为 `dall-e-3 ? "hd" : "standard"`；否则 `"high"`（`1002-1008`）。
- `response_format`：仅 DALL·E 发送 `"b64_json"`（`1002-1003`）；**gpt-image-* 不发送**。
- 没有 `aspect_ratio`、`seed`、`negative_prompt`、`background`、`output_format`、`user`。
- Headers：`authorization: Bearer <key>`、`content-type: application/json`；Azure 额外发 `api-key: <key>`（`1010-1020`）。
- 超时：10 分钟 headers/body（`958-963`），请求级 `AbortSignal.timeout(600000)`（`1028`）。

**尺寸映射**（`openaiSizeFor`，`index.ts:1339-1357`）

| aspect | gpt-image-* | dall-e-3 | dall-e-2 / 其他 |
|---|---|---|---|
| `1:1` / 未指定 | `1024x1024` | `1024x1024` | `1024x1024` |
| `16:9` | `1792x1024` | `1792x1024` | `1024x1024` |
| `9:16` | `1024x1792` | `1024x1792` | `1024x1024` |
| `4:3` | `1408x1056` | `1024x1024` | `1024x1024` |
| `3:4` | `1056x1408` | `1024x1024` | `1024x1024` |

**同步/异步**：同步 POST，一次响应拿图；无轮询。

**成功响应与下载**（`index.ts:1030-1053`）
- 非 2xx：`throw new Error("openai <status>: <body 截断 240>")`；Azure 前缀 `azure-openai`。
- 非 JSON：`openai non-JSON response: <200>`。
- 取 `data.data[0]`；缺失：`openai response had no data[0]`。
- 优先 `entry.b64_json` → `Buffer.from(b64, "base64")`（**不去 `data:` 前缀**）。
- 否则 `entry.url` → 普通 `fetch(url)`；失败 `openai image fetch <status>`。
- 两者都没有：`openai response had neither b64_json nor url`。
- 输出扩展名固定 `.png`（`suggestedExt: '.png'`，`1059`）。

**参考图**：**不读取** `ctx.imageRef`/`ctx.imageRefs`。`grep -n "imageRef" media/index.ts` 在 `978-1061` 范围内无命中。目录声明 `caps: ['t2i','i2i','inpaint']`（`models.ts:97-100`）与实际 renderer 冲突，见 §6.2。

**错误/限流信号**：没有自动重试；429/503 直接成为 `openai 429: ...` / `openai 503: ...`。`packages/contracts/src/api/media.ts:189-208` 的 `TAGGED_STATUS_RE` 能识别这个形状，映射见 §5.5。

---

### 2.2 路径 A2 — `custom-image` 代理（OpenAI-compatible）

**何时走这条**（`index.ts:615-629`、`1195-1203`）
- 用户选 `custom-image` 模型；或
- 用户选 `openai` provider 的模型，但 `custom-image` 槽同时配置了 `baseUrl` 和 `model`，且 `model === ctx.model || model === ctx.wireModel`。此时 `providerId` 被改写为 `custom-image`。

**默认值/必填**
- `baseUrl` 必填，否则 `index.ts:1134-1138` 报错。
- `model` 必填（`credentials.model` 或 `ctx.wireModel !== 'custom-image'`），否则 `1140-1148`。
- API key 可选；有则 `Bearer`，无则只发 `content-type`（`1150-1155`）。

**请求 JSON**（`index.ts:1156-1173`）

无参考图（发 `/images/generations`）：

```json
{
  "prompt": "...",
  "model": "<wireModel>",
  "n": 1,
  "size": "<openaiSizeFor('gpt-image-1', ctx.aspect)>"
}
```

有参考图（发 `/images/edits`）：

```json
{
  "prompt": "...",
  "model": "<wireModel>",
  "n": 1,
  "size": "<openaiSizeFor('gpt-image-1', ctx.aspect)>",
  "response_format": "b64_json",
  "images": [{ "image_url": "data:image/png;base64,<...>" }]
}
```

- 注意：`response_format` 只在 `!wireModel.startsWith('gpt-image-')` 时发送（`1164-1170`）；gpt-image-* 的 edits 不发送它。
- `images` 是** JSON 数组**，不是 OpenAI 官方 edits 的 multipart `image` 文件字段；这是仓库为兼容网关定义的形状。
- 参考图来源：`ctx.imageRef`（第一张），`resolveProjectImage` 生成 data URL（`index.ts:241-295`）。
- 重试：使用 `fetchImageGenerationWithResponseRetry`（`1175-1185`），429/503 一次，详见 §5.5。
- 响应：`parseOpenAICompatibleJson` + `bytesFromOpenAICompatibleData`（`1205-1235`）；b64 分支会**去掉第一个逗号前的 data URL 前缀**（`1221-1224`），这一点与 A1 不同。
- 错误串：`custom image <status>: ...`、`custom image non-JSON response`、`custom image response had no data[0]`、`custom image media fetch <status>`、`custom image response had neither b64_json nor url`（`1205-1235`）。

**测试证据**（`documented（源码测试）`）
- `apps/daemon/tests/media/openai-compatible-providers.test.ts:97-145`：无 key、无 `response_format`、body 精确为 `{prompt,model,n,size}`。
- 同文件 `386-443`：有参考图时走 `/images/edits`，body 含 `images[0].image_url`，`response_format: "b64_json"`（wireModel 为 `acme-image-edit-model`，非 gpt-image）。
- 同文件 `532-570`：`gpt-image-2` 的 OpenAI BYOK 路径 body 带 `model`，且 URL 仍是 `https://api.openai.com/v1/images/generations`。

---

### 2.3 路径 A3 — AIHubMix

**目录/前缀**
- provider `aihubmix` 默认 base：`https://aihubmix.com/v1`（`models.ts:78`、`integrations/aihubmix.ts:27`）。
- catalogue id 以 `aihubmix-` 前缀注册；`aihubmixWireModel()` 去前缀（`integrations/aihubmix.ts:165-173`）。
- 环境变量：`OD_AIHUBMIX_API_KEY` → `AIHUBMIX_API_KEY`（`config.ts:105`）。

**分支**
- `renderAIHubMixImage`（`media/index.ts:3245-3308`）：
  - `classifyAIHubMixModel(wireModel) === 'gemini'` → Gemini-native helper（`3257-3259`）；
  - 否则 OpenAI `/images/generations`。
- `classifyAIHubMixModel`：`gemini*`/`imagen*`（排除 `-nothink`/`-search`/embedding）→ `gemini`；`claude*` → `anthropic`；其余 `openai`（`integrations/aihubmix.ts:62-75`）。图像路径只会用到 `gemini`/`openai`。

**OpenAI 分支请求 JSON**（`media/index.ts:3261-3274`）

```json
{
  "model": "<去 aihubmix- 前缀的 wireModel>",
  "prompt": "...",
  "n": 1,
  "size": "<openaiSizeFor(wireModel, ctx.aspect)>",
  "quality": "high"
}
```

- `dall-e-*` 时：`response_format: "b64_json"`，`quality: "hd"|"standard"`（`3269-3271`）。
- Headers：`content-type: application/json` + `aihubmixHeaders(key)`；后者固定 `authorization: Bearer <key>`，并在配置了 `APP-Code` 时加该 header（`integrations/aihubmix.ts:34-42`）。**本报告不复述 `APP-Code` 值。**
- 响应：`data[0].b64_json`（直接 base64，不剥前缀）或 `data[0].url`；URL 下载走 `assertAndFetchExternalAsset`（SSRF 防护，`media/index.ts:3296-3299`）。
- 错误串：`aihubmix <status>: ...`、`aihubmix non-JSON response`、`aihubmix response had no data[0]`、`aihubmix image fetch <status>`、`aihubmix response had neither b64_json nor url`。
- 自动重试：**无**。

**Gemini-native 分支请求 JSON**（共享 helper `aihubmixGeminiImageBytes`，`integrations/aihubmix.ts:122-158`）

```json
{
  "contents": [
    { "role": "user", "parts": [{ "text": "<prompt>" }] }
  ],
  "generationConfig": {
    "responseModalities": ["TEXT", "IMAGE"],
    "imageConfig": { "aspectRatio": "<ctx.aspect 或 '1:1'>" }
  }
}
```

- Endpoint：`<origin>/gemini/v1beta/models/<encodeURIComponent(wireModel)>:generateContent`（`aihubmix.ts:93-98`）。
- Headers：`content-type: application/json`、`x-goog-api-key: <key>`、`APP-Code`（`127-134`）。
- 响应：`candidates[0].content.parts[].inlineData.data`（也接受 `inline_data.data`），失败：`aihubmix image (gemini) <status>: ...` 或 `... had no inline image data: ...`（`143-158`）。
- `renderAIHubMixGeminiImage` 不做重试（`media/index.ts:3314-3339`）。
- 测试：`apps/daemon/tests/media/aihubmix.test.ts:206-243` 断言 URL、`x-goog-api-key`、`aspectRatio`、`responseModalities`。

---

### 2.4 路径 A4 — ImageRouter

- 目录：`openai/gpt-image-2`、`openai/gpt-image-1.5` 等（`models.ts:122-124`）；默认 base `https://api.imagerouter.io/v1/openai`（`models.ts:40`）。
- `renderImageRouterImage`：`media/index.ts:1063-1096`。
- URL：`buildOpenAIImageUrl(baseUrl, false)` → `https://api.imagerouter.io/v1/openai/images/generations`。
- Body（`1072-1079`）：

```json
{
  "prompt": "...",
  "model": "<credentials.model 或 ctx.wireModel>",
  "quality": "auto",
  "size": "<imageRouterSizeFor(ctx.aspect,'image')>",
  "response_format": "b64_json",
  "output_format": "png"
}
```

- 尺寸：`16:9 → 1024x576`、`9:16 → 576x1024`、`4:3 → 1024x768`、`3:4 → 768x1024`、默认 `1024x1024`（`1237-1250`）。
- 响应：`data[0].b64_json`（剥 data URL 前缀）或 `url` 普通 fetch（`bytesFromOpenAICompatibleData`，`1217-1235`）。
- 错误：`imagerouter image <status>: ...`；无自动重试。
- 参考图：不发送。

---

### 2.5 路径 A5 — Vela Cloud（AMR 托管路径）

**这是 AMR 账单/额度下的 gpt-image。** 目录 id：`vela/gpt-image-2`（默认）、`vela/gpt-image-2.6-flare`、`vela/gpt-image-2.6-sunburst`（`models.ts:88,94,95`）。

**调用方式**
- `generateMedia` 分支：`def.provider === 'vela' && surface === 'image'` → `renderVelaImage`（`media/index.ts:630-637`）。
- `renderVelaImage`（`media/vela.ts:405-541`）先做 `wireModelForVela`：别名未改时去掉 `vela/` 前缀（`118-123`）。
- 参数验证：
  - 最多 5 张参考图（`VELA_MAX_INPUT_IMAGES=5`，`70`；`assertInputImageCount`，`145-151`）。
  - `edits = imageRefs.length > 0`，决定 CLI 子命令 `image edit` 还是 `image gen`（`411`、`456`）。
  - 需要 catalogue 的条件：显式 aspect、请求 resolution/quality、edits、或动态模型（`419-431`）。未在 catalogue 的模型直接报错（`427-431`）。
  - edits 时校验 `capabilities.edits !== false`、`max_input_images`（`432-441`）。
- Catalogue 读取：`vela media models --json`，超时 30 秒（`63-64`、`303-319`）。
- Profile 选择：`selectImageOutputProfile`（`330-388`）；未显式 aspect/resolution 时，若模型发布了默认 profile 则用它，否则不发任何输出 flags（`338-347`）。
- `--quality` 只在用户明确请求时发送，且必须是 catalogue 发布的 tier；否则报错（`278-297`、`449-451`）。

**实际 CLI 参数**（`media/vela.ts:456-472`）

```text
vela image gen  --model <wireModel> --prompt <prompt> [--aspect-ratio A --resolution R] [--quality Q] --output <tmp/result.bin> --json
vela image edit --model <wireModel> --prompt <prompt> --image <staged-1> [--image <staged-n> ...] [--aspect-ratio A --resolution R] [--quality Q] --output <tmp/result.bin> --json
```

- 参考图会先复制到临时目录再传给 CLI，避免 CLI 原地缩放破坏项目文件（`153-167`）。
- 超时 330 秒（`63`、`477`）。
- 如果 CLI 退出非零，先用 stdout 里的 `{error:{code,message,retryable,subject}}` 解析（`479-484`、`609-642`）；若 stderr 匹配 `perform media request GET /api/v1/media/images/tasks/(mit_...)`，则用 `vela image get <task_id> --wait --output ... --json` 续接，不重新 `gen`（`104-111`、`486-511`）。
- 成功响应（stdout JSON）：`{ "asset_id": "...", "status": "ready", "kind": "image", "mime_type": "image/png" }`（`513-528`）。字节从 `--output` 文件读，空文件报错（`132-143`）。
- 扩展名按 mime：`image/jpeg → .jpg`、`image/webp → .webp`、`image/png → .png`，其他 mime 报错（`125-130`）。

**本地 CLI 观测**（`environment_observed`，`vela 0.1.8`，`/home/vgpnk/.local/bin/vela`）
- `vela image gen --help` 确认 flags：`--model`、`--prompt`、`--aspect-ratio`、`--resolution`、`--quality`、`--size`（legacy，互斥）、`--output`、`--out-dir`、`--no-wait`、`--json`。
- `vela image edit --help` 确认 `--image` 可重复 1-5 次；`--no-wait` 也存在。
- `vela image get --help` 确认 `<task_id>` + `--wait` + `--output/--out-dir` + `--json`。
- `vela media models --help` 确认只有 `--json`。
- 这与 `media/vela.ts` 实际使用的 flags 兼容；daemon 不传 `--no-wait`（默认等待），也不使用 legacy `--size`。

**unavailable**：`vela image gen` 真实成功 JSON 的全部字段、上游 HTTP 请求体、账号 entitlement，本会话未调用（未登录、未生成）。源码解析器只要求 `asset_id/status/kind/mime_type`，其余字段被忽略。

---

## 3. 家族 B：nano-banana

> **层说明**：native AMR 的 nano-banana 走 §7.2（`nano-banana-2` / `nano-banana-2-lite`，committed `asset_id[]` 做 edit）。本节以下全部是 **daemon/provider wire**（Google 直连 / AIHubMix / Vela CLI / OpenRouter）。

先明确命名，避免把三条路径混为一谈：

| 路径 | 目录 id / label | wire model |
|---|---|---|
| Google 直连（provider `nanobanana`） | `gemini-3.1-flash-image-preview` / label `nano-banana-2`（`models.ts:120`） | 同名，默认 `gemini-3.1-flash-image-preview`（`index.ts:197`） |
| Vela Cloud | `vela/nano-banana-2`、`vela/nano-banana-2-lite`（`models.ts:89-90`） | `nano-banana-2` / `nano-banana-2-lite` |
| AIHubMix | 动态 catalogue `aihubmix-gemini-*` / `aihubmix-imagen-*` | 去前缀后的 `gemini-*` / `imagen-*` |
| OpenRouter | `openrouter/google/gemini-2.5-flash-image`（`models.ts:126`） | `google/gemini-2.5-flash-image` |

产品别名 `nano-banana`、`nano-banana-2` 都指向 `vela/nano-banana-2`（`models.ts:238-240`）；`nano-banana-2-lite` 指向 `vela/nano-banana-2-lite`（`models.ts:238-240`）。`media-contract.ts:293-298` 明确要求：除非用户点名本地 Google provider，否则不要用直连 Nano Banana 替代 Cloud。

### 3.1 路径 B1 — Google Gemini 直连（provider `nanobanana`）

**入口**：`renderNanoBananaImage`（`media/index.ts:1750-1802`）。
**常量**：
- 默认 base `https://generativelanguage.googleapis.com`（`index.ts:194`、`models.ts:39`）。
- 默认 wire model `gemini-3.1-flash-image-preview`（`index.ts:197`）。
- 默认 `imageSize = "1K"`（`index.ts:198`）。
- 环境变量：`OD_NANOBANANA_API_KEY` → `GOOGLE_API_KEY` → `GEMINI_API_KEY`（`config.ts:89`）。
- 没有 key：`no Nano Banana API key — … OD_NANOBANANA_API_KEY`（`index.ts:1752-1756`）。

**Endpoint**（`index.ts:1776`）

```text
POST {base}/v1beta/models/{encodeURIComponent(wireModel)}:generateContent
```

**请求 JSON**（`index.ts:1760-1773`）

```json
{
  "contents": [
    { "parts": [{ "text": "<prompt>" }] }
  ],
  "generationConfig": {
    "responseModalities": ["IMAGE"],
    "imageConfig": {
      "aspectRatio": "<nanoBananaAspectFor(ctx.aspect)>",
      "imageSize": "1K"
    }
  }
}
```

- **没有 `role: "user"`**；这是与 AIHubMix helper 的差异之一。
- `aspectRatio` 允许 `1:1 / 16:9 / 9:16 / 4:3 / 3:4`，其他回退 `1:1`（`1825-1836`）。
- `imageSize` 固定 `1K`，不读 `ctx.resolution`。
- 没有参考图字段；`ctx.imageRef` 在此 renderer 未被读取。
- Headers（`nanoBananaHeaders`，`1804-1823`）：
  - 若 base 的 hostname **恰好** 是 `generativelanguage.googleapis.com`：`x-goog-api-key: <key>`，**不发** `authorization`；
  - 否则：`authorization: Bearer <key>`。
- 自动重试：是。`fetchImageGenerationWithResponseRetry`（`1775-1785`），429/503 一次；summary 回调 providerId `nanobanana`。
- 响应：
  - 非 2xx：`nano-banana image <status>: <body 240>`；
  - 非 JSON：`nano-banana image non-JSON: <200>`；
  - 取 `candidates[].content.parts[].inlineData.data`（`inlineImageBytesFromGenerateContent`，`1838-1849`）；缺失：`nano-banana image response missing candidates[].content.parts[].inlineData.data`。
  - 扩展名由字节 magic 嗅探 `.jpg/.png/.webp`（`sniffImageExt`，`1852-1870`）。
- 测试：`apps/daemon/tests/media/nanobanana.test.ts:51-115` 断言完整 body 精确等于上面的形状（没有 `role`）、Bearer 自定义网关；`117-156` 断言官方 host 用 `x-goog-api-key` 且无 `authorization`；`158-226` 断言 429 重试 summary；`228-258` 断言 429 最终错误。

### 3.2 路径 B2 — AIHubMix Gemini-native

见 §2.3 的 Gemini 分支。与 B1 的差异：

| 字段 | B1 Google 直连 | B2 AIHubMix Gemini |
|---|---|---|
| endpoint | `{base}/v1beta/models/...:generateContent` | `<origin>/gemini/v1beta/models/...:generateContent` |
| auth | 官方 host: `x-goog-api-key`；否则 Bearer | 始终 `x-goog-api-key` + `APP-Code` |
| `contents[0].role` | 不发送 | `"user"` |
| `responseModalities` | `["IMAGE"]` | `["TEXT", "IMAGE"]` |
| `imageConfig.imageSize` | `"1K"` | 不发送 |
| 重试 | 429/503 一次 | 无 |
| 错误前缀 | `nano-banana image ...` | `aihubmix image (gemini) ...` |

两者都从 `inlineData.data`（AIHubMix 还接受 `inline_data.data`）取图。没有实测证明两个网关对这些差异的容忍度；`documented（源码）` 只能证明 OpenDesign 这样发。

### 3.3 路径 B3 — Vela Cloud

`vela/nano-banana-2` / `vela/nano-banana-2-lite` 走 §2.5 的同一 `renderVelaImage`：
- `image gen`（无参考图）/ `image edit`（有参考图，1-5 张）；
- aspect/resolution 必须来自 `vela media models --json` 的 `profiles.generations` / `profiles.edits`；
- 没有 JSON body 直接可见；上游 wire `unavailable`；
- 响应是本地 `--output` 文件 + `{asset_id,status,kind,mime_type}`；
- 失败 code 透传（`safety_rejection` 等）。

测试：`apps/daemon/tests/media/vela.test.ts:268-292`（5 张图 → `image edit`，`--image` 绝对路径、同一临时目录）；`294-314`（`nano-banana` 别名 → `nano-banana-2`，16:9 → 2K）；`345-354`（6 张图在 spawn 前拒绝）。

`environment_observed` / `documented（源码）`：`apps/daemon/tests/fixtures/fake-vela.mjs` **不覆盖 media**——它只处理 `--version`、`login`、`models`、`billing summary`、`agent run`（`727-739`、`746-760`），全文件没有 `media`/`image` 分支（`grep -n "media" ...` 命中 0）。媒体测试改用 `vi.mock('../../src/integrations/vela-command.js')` 提供 `runVelaCommand`（`apps/daemon/tests/media/vela.test.ts:6-16`），因此 Vela 图像 CLI 的真实 stdout/catalogue 形状只有 mock 级验证，没有 fixture 级验证。

### 3.4 路径 B4 — OpenRouter（相关但非同一模型）

`openrouter/google/gemini-2.5-flash-image` 走 `/chat/completions`，不是 `generateContent`：
- `renderOpenRouterImage`：`media/index.ts:1890-1998`。
- Endpoint：`{base}/chat/completions`，默认 `https://openrouter.ai/api/v1`（`1899`、`1937`）。
- Body（`1917-1935`）：

```json
{
  "model": "google/gemini-2.5-flash-image",
  "messages": [{ "role": "user", "content": "<prompt>" }],
  "modalities": ["image", "text"],
  "stream": false,
  "image_config": { "aspect_ratio": "<openRouterAspectFor(ctx.aspect)>", "image_size": "1K" }
}
```

- `modalities`：wireModel 含 `gemini` → `["image","text"]`，否则 `["image"]`（`1913-1915`）。
- Headers 额外带 `HTTP-Referer: https://opendesign.dev`、`X-Title: OpenDesign`（`1942-1943`）。
- 响应：`choices[0].message.images[0].image_url.url`，支持 `data:image/...;base64,`、http URL、裸 base64 三种（`1961-1991`）。
- 错误：`openrouter image <status>...`、`openrouter image non-JSON...`、`openrouter image response contained no images...`、`openrouter image response missing image_url.url...`、`openrouter image download <status>`。
- 参考图：不发送。
- 自动重试：无。

---

## 4. 家族 C：seedream

> **层说明**：native AMR 的 seedream 走 §7.2（`seedream-5.0`、`5.0-flash`、`5.0-pro`、`5.5`，`output` + `202 task_id`）。本节以下全部是 **daemon/provider wire**（Volcengine / SenseAudio / Vela CLI），不是 native AMR 协议。

seedream 在源码里有三个互不相同的 wire：

| 路径 | 模型 id | endpoint | 形状 |
|---|---|---|---|
| Volcengine Ark | `doubao-seedream-3-0-t2i-250415`、`doubao-seededit-3-0-i2i-250628` | `{base}/images/generations` | OpenAI 兼容 |
| SenseAudio | `doubao-seedream-5-0-260128`（还有 `senseaudio-image-*`） | `{base}/v1/image/sync` | 私有 `{model,prompt,size,reference?}` |
| Vela Cloud | `vela/seedream-5.0`、`-flash`、`-pro`、`vela/seedream-5.5` | `vela image gen/edit` | CLI + `--output` 文件 |

### 4.1 路径 C1 — Volcengine Ark（seedream-3 / seededit-3）

**入口**：`renderVolcengineImage`（`media/index.ts:1622-1672`）。
**默认 base**：`https://ark.cn-beijing.volces.com/api/v3`（`1626`、`models.ts:36`）。
**环境变量**：`OD_VOLCENGINE_API_KEY` → `ARK_API_KEY` → `VOLCENGINE_API_KEY`（`config.ts:83`）。
**缺失 key**：`no Volcengine Ark API key — … ARK_API_KEY`（`1623-1625`）。

**Endpoint**

```text
POST https://ark.cn-beijing.volces.com/api/v3/images/generations
```

**请求 JSON**（`index.ts:1628-1636`）

```json
{
  "model": "<ctx.wireModel>",
  "prompt": "<ctx.prompt 或 'A high-quality reference image.'>",
  "response_format": "b64_json",
  "size": "<openaiSizeFor(ctx.model, ctx.aspect)>"
}
```

- `size` 用 **catalog id** `ctx.model` 进入 `openaiSizeFor`；`doubao-*` 不匹配 `gpt-image-` 或 `dall-e-3`，所以**永远回退 `1024x1024`**（`1339-1357`，尤其 `1356`）。`ctx.aspect` 对 seedream-3 实际无效。
- 没有 `aspect_ratio`、`quality`、`n`、`seed`、`watermark`。
- 没有参考图字段；`seededit-3.0-i2i` 的 `i2i` 声明（`models.ts:104`）未被 renderer 实现。`ctx.imageRef` 在此 renderer 不被读取。
- Headers：`authorization: Bearer <key>`、`content-type: application/json`（`1639-1642`）。
- 同步 POST，无重试。
- 响应：`data[0].b64_json`（直接 base64，不剥前缀）或 `data[0].url` 普通 fetch；错误：
  - `volcengine image <status>: <240>`
  - `volcengine image non-JSON: <200>`
  - `volcengine image response had no data[0]`
  - `volcengine image fetch <status>`
  - `volcengine image response missing b64_json/url`
  （`1645-1666`）
- 输出扩展名固定 `.png`（`1670`）。

### 4.2 路径 C2 — SenseAudio（seedream-5.0）

**入口**：`renderSenseAudioImage`（`media/index.ts:3148-3233`）。
**目录**：`doubao-seedream-5-0-260128` 的 label 是 `seedream-5.0`，provider `senseaudio`，caps `t2i/i2i`（`models.ts:108`）。
**默认 base**：`https://api.senseaudio.cn`（`models.ts:68`；renderer 用 `SENSEAUDIO_DEFAULT_BASE_URL`，`3154`）。
**环境变量**：`OD_SENSEAUDIO_API_KEY` → `SENSEAUDIO_API_KEY`（`config.ts:104`）。
**缺失 key**：`no SenseAudio API key — … OD_SENSEAUDIO_API_KEY`（`3149-3152`）。

**Endpoint**：`POST {base}/v1/image/sync`（`3181`）。
**同步**：是；源码注释明确说默认用 `/sync`，`/async + /pending` 是未来选项（`3115-3133`）。

**请求 JSON**（`index.ts:3169-3179`）

```json
{
  "model": "<ctx.wireModel>",
  "prompt": "<prompt，最多 2000 字符>",
  "size": "<senseAudioImageSize(ctx.aspect)>",
  "reference": "data:image/...;base64,<...>"
}
```

- `reference` 仅在 `ctx.imageRef?.dataUrl` 存在时发送；即使有 reference 也仍然发送 `size`（`3174-3179`）。
- prompt 超过 2000 字符会被截断到 2000（`3135`、`3162-3165`）。
- 尺寸（`senseAudioImageSize`，`3140-3146`）：

| aspect | size |
|---|---|
| `16:9` | `1280x720` |
| `9:16` | `720x1280` |
| `4:3` | `1024x768` |
| `3:4` | `768x1024` |
| `1:1`/未指定 | `1024x1024` |

- Headers：`authorization: Bearer <key>`、`content-type: application/json`（`3183-3186`）。
- 无自动重试。
- 响应（`3189-3226`）：
  - HTTP 非 2xx → `senseaudio image <status>: <240>`；
  - 非 JSON → `senseaudio image non-JSON: <200>`；
  - 逻辑失败：`base_resp.status_code !== 0` → `senseaudio image api error <code>: <msg>`；或 `error_message` → `senseaudio image api error: <msg>`；
  - 成功：顶层 `{ "url": "https://..." }`；缺失 `senseaudio image response missing url`；
  - URL 下载用 `assertAndFetchExternalAsset`（DNS 解析 + 拒绝 loopback/RFC1918/metadata + `redirect:'error'`，`3215-3223`）；失败 `senseaudio image fetch <status>`；空字节 `senseaudio image fetch returned zero bytes`。
- 输出扩展名固定 `.png`（`3231`）。
- 测试：`apps/daemon/tests/media/senseaudio-image.test.ts:68-117` 断言精确 body `{model,prompt,size}`；`119-148` 断言 16:9 → `1280x720`；`150-175` 断言默认 base；`222-305` 断言错误/缺 url。

**注意**：`byok-tools.ts` 的 chat `generate_image` 工具也直连同一个 `/v1/image/sync`（`byok-tools.ts:593-700`），但 body 固定 `{model,prompt,size}`、**不发送 reference**（`665-670`），尺寸表相同（`byok-tools.ts:169-175`）。这是与 media renderer 的第二条路径，见 §7。

### 4.3 路径 C3 — Vela Cloud（seedream-5.0/5.5）

`vela/seedream-5.0`、`vela/seedream-5.0-flash`、`vela/seedream-5.0-pro`、`vela/seedream-5.5`（`models.ts:91-93,96`）全部走 §2.5 的 `renderVelaImage`：
- 每次请求先读 `vela media models --json`，按 `kind: "image"` 找 `model === wireModel`；
- 生成用 `profiles.generations`，编辑用 `profiles.edits`；
- `aspect_ratio`/`resolution` 必须成对出现，且来自 catalogue；
- 参考图 1-5 张，`edits` 为 false 或超过 `max_input_images` 直接拒绝；
- `--quality` 只有模型发布 quality 时才允许；
- 成功从 `--output` 文件读字节，mime 决定扩展名；
- 失败 code/subject/retryable 透传；`safety_rejection` 是内容审核。

**前端参数矩阵**（`apps/web/src/media/models.ts:803-856`，`documented（源码）`，与实时 catalogue 可能漂移）：

| 模型 | aspects | resolutions | qualities | default |
|---|---|---|---|---|
| `vela/gpt-image-2` | 1:1, 4:3, 3:4, 16:9, 9:16 | 1K, 2K；16:9/9:16 仅 2K | low/medium/high | 1:1 / 1K / low |
| `vela/nano-banana-2` | 1:1, 16:9, 9:16, 4:3, 3:4 | 1K, 2K | — | 1:1 / 2K |
| `vela/nano-banana-2-lite` | 同上 | 1K | — | 1:1 / 1K |
| `vela/seedream-5.0` | 1:1, 16:9, 9:16, 4:3, 3:4 | 2K | — | 1:1 / 2K |
| `vela/seedream-5.0-pro` | 同上 | 1K, 2K；16:9/9:16/4:3/3:4 仅 2K | — | 1:1 / 2K |
| `vela/seedream-5.5` | 1:1 | 1K, 2K | — | 1:1 / 2K |

**重要**：前端矩阵只是 UI 提示；dispatcher 的真实约束来自每次 `vela media models --json`（`vela.ts:299-318`）。不要把这张表硬编码进后端而不读 catalogue。

### 4.4 路径 C4 — AIHubMix 动态 seedream（推断）

AIHubMix 的图像 catalogue 是动态的（`GET /api/v1/models?type=image_generation`，`integrations/aihubmix.ts:204-221`；路由 `routes/media.ts:757-808`）。如果 catalogue 返回 seedream 类模型：
- `classifyAIHubMixModel` 只有 `gemini*`/`imagen*`/`claude*` 特殊；seedream 会落入 `openai`（`aihubmix.ts:62-75`）；
- 走 `/v1/images/generations`，body `{model, prompt, n:1, size, quality:'high'}`（`media/index.ts:3263-3274`）；
- `size` 由 `openaiSizeFor(wireModel, aspect)` 决定；seedream 名不匹配 gpt-image/dall-e，回退 `1024x1024`；
- 这**不是** seedream 专用实现，是否被 AIHubMix 接受 `unavailable`；本报告不把它当作可用路径。

---

## 5. 横切对照

### 5.1 Endpoint / body / 同步性 总表

| 路径 | Endpoint | Body 关键字段 | 同步? | 自动重试 | 参考图 |
|---|---|---|---|---|---|
| OpenAI gpt-image | `POST {base}/images/generations` | `prompt,n,size,model,quality` | 同步 | 否 | 否 |
| custom-image | `POST {base}/images/generations` 或 `/images/edits` | `prompt,model,n,size,[response_format],images[]` | 同步 | 429/503 一次 | 是（JSON `images[].image_url`） |
| AIHubMix OpenAI | `POST {origin}/v1/images/generations` | `model,prompt,n,size,quality` (+dall-e `response_format`) | 同步 | 否 | 否 |
| AIHubMix Gemini | `POST {origin}/gemini/v1beta/models/{m}:generateContent` | `contents[].parts[].text,generationConfig.responseModalities,imageConfig.aspectRatio` | 同步 | 否 | 否 |
| ImageRouter | `POST {base}/images/generations` | `prompt,model,quality:auto,size,response_format,output_format` | 同步 | 否 | 否 |
| Nano Banana 直连 | `POST {base}/v1beta/models/{m}:generateContent` | `contents[].parts[].text,responseModalities:[IMAGE],imageConfig{aspectRatio,imageSize:1K}` | 同步 | 429/503 一次 | 否 |
| Volcengine seedream | `POST {base}/images/generations` | `model,prompt,response_format,size` | 同步 | 否 | 否 |
| SenseAudio seedream-5 | `POST {base}/v1/image/sync` | `model,prompt,size,[reference]` | 同步 | 否 | 是（`reference` data URL） |
| Vela gpt-image/nano/seedream | `vela image gen\|edit ... --json` | CLI flags，无 JSON body | CLI 阻塞 | 续接 `image get`（非重试） | 是（1-5 张） |
| OpenRouter Gemini image | `POST {base}/chat/completions` | `model,messages,modalities,image_config` | 同步 | 否 | 否 |

### 5.2 尺寸/aspect 映射

| 家族/路径 | 1:1 | 16:9 | 9:16 | 4:3 | 3:4 | 其他 |
|---|---|---|---|---|---|---|
| OpenAI/custom/AIHubMix gpt-image | 1024² | 1792×1024 | 1024×1792 | 1408×1056 | 1056×1408 | 1024² |
| ImageRouter gpt-image | 1024² | 1024×576 | 576×1024 | 1024×768 | 768×1024 | 1024² |
| Nano Banana 直连 | `1:1` | `16:9` | `9:16` | `4:3` | `3:4` | `1:1`（ratio 字段，固定 imageSize 1K） |
| Volcengine seedream | 1024² | 1024² | 1024² | 1024² | 1024² | 1024²（aspect 被忽略） |
| SenseAudio seedream-5 | 1024² | 1280×720 | 720×1280 | 1024×768 | 768×1024 | 1024² |
| Vela Cloud | catalogue profile | catalogue profile | catalogue profile | catalogue profile | catalogue profile | catalogue profile；无 profile 则不发 flags |
| OpenRouter Gemini image | `openRouterAspectFor` + 1K | 同左 | 同左 | 同左 | 同左 | 函数回退 16:9（`2237-2251`）；但 `generateMedia` 的图像默认 aspect 是 1:1，正常路径为 1:1 |

- OpenDesign 图像默认 aspect 是 `1:1`（`media/index.ts:936-940`）；CLI 文档只列 5 个 aspect（`models.ts:230`、`media-contract.ts:262`）。
- Vela 的 `aspect_ratio` 与 `resolution` 是一对，CLI 帮助也写明 `--aspect-ratio` 需要 `--resolution`（`environment_observed`；`vela image gen --help`）。`renderVelaImage` 不单独发送 aspect（`330-388`）。

### 5.3 参考图输入

- 统一入口：`resolveProjectImage`（`media/index.ts:241-295`）：
  - 只接受项目目录内路径；`..`/绝对路径逃逸会被拒绝（`245-252`）；
  - 最大 16 MiB（`266-271`）；
  - 扩展名白名单 `.png/.jpg/.jpeg/.webp/.gif`（`276-287`）；
  - 生成 `data:${mime};base64,...`（`288-294`）。
- `generateMedia` 解析 `image`（第一张）与 `images`（可重复），去重后放入 `ctx.imageRef`/`ctx.imageRefs`（`527-545`）。
- CLI 的 `--image` 可重复；`body.image = images[0]` 且 `body.images = images`（`cli.ts:2319-2344`）；Vela 超过 5 张在 CLI 层直接 exit 2（`2320-2323`）。
- Vela renderer 额外做一次 5 张上限检查，并把每张复制到临时目录（`vela.ts:145-167`）。
- `media/amr-image-staging.ts` 是 AMR **聊天图片附件**的暂存（`.amr-attachments`，24 小时清理），用于 `server.ts:11953-11956` 的 AMR run 输入，**不是** `--image` 生成参考图。两者不要混淆。其安全测试见 `apps/daemon/tests/amr-image-staging.test.ts:14`（拒绝 upload symlink 逃逸到 upload root 之外）。

### 5.4 成功响应与 URL/base64 下载

| 路径 | 成功形状 | 取字节 |
|---|---|---|
| OpenAI | `{data:[{b64_json? , url?}]}` | `b64_json` 直接 decode（不剥前缀）；否则普通 fetch `url` |
| custom-image/ImageRouter | 同上 | b64 先剥 `data:...,` 前缀；否则普通 fetch |
| AIHubMix OpenAI | 同上 | b64 直接 decode；url 走 `assertAndFetchExternalAsset` |
| AIHubMix Gemini | `{candidates:[{content:{parts:[{inlineData:{data}}]}}]}` | `inlineData.data`（或 `inline_data.data`） |
| Nano Banana 直连 | 同上 | `candidates[].content.parts[].inlineData.data` |
| Volcengine | `{data:[{b64_json? , url?}]}` | b64 直接 decode；否则普通 fetch |
| SenseAudio | `{url, base_resp?}` | 顶层 `url` → `assertAndFetchExternalAsset` |
| Vela | stdout `{asset_id,status,kind,mime_type}` + 输出文件 | 读 `--output` 文件；空文件报错 |
| OpenRouter | `{choices:[{message:{images:[{image_url:{url}}]}}]}` | data URL/HTTP URL/裸 base64 三种 |

**b64 前缀不一致**（重要）：`bytesFromOpenAICompatibleData` 会剥 `data:image/...;base64,`（`media/index.ts:1220-1224`）；OpenAI、Volcengine、AIHubMix OpenAI 分支是直接 `Buffer.from(b64_json,'base64')`（`1044-1045`、`1658-1659`、`3294-3295`），不剥。如果这些网关返回 data URL 形式的 `b64_json`，后三条会解码出错误字节。后端应统一先剥前缀再 decode。

### 5.5 错误、限流、失败分类

**provider 层错误串**（全部是 `Error.message`，没有结构化 code，除非 Vela）：

| 路径 | 错误模板 | 自动重试 |
|---|---|---|
| OpenAI | `openai <status>: <body>` / `azure-openai <status>: ...`；`openai non-JSON response: ...`；`openai response had no data[0]`；`openai image fetch <status>`；`openai response had neither b64_json nor url` | 否 |
| custom-image | `custom image <status>: ...`；`custom image non-JSON response...`；`custom image response had no data[0]`；`custom image media fetch <status>` | 429/503 一次 |
| AIHubMix | `aihubmix <status>: ...`；`aihubmix non-JSON response...`；`aihubmix response had no data[0]`；`aihubmix image fetch <status>`；`aihubmix image (gemini) <status>`；`... no inline image data` | 否 |
| ImageRouter | `imagerouter image <status>: ...`；`... non-JSON`；`... no data[0]`；`... media fetch <status>` | 否 |
| Nano Banana | `nano-banana image <status>: ...`；`nano-banana image non-JSON...`；`... missing candidates[].content.parts[].inlineData.data` | 429/503 一次 |
| Volcengine | `volcengine image <status>: ...`；`... non-JSON`；`... no data[0]`；`... fetch <status>`；`... missing b64_json/url` | 否 |
| SenseAudio | `senseaudio image <status>: ...`；`... non-JSON`；`senseaudio image api error <code>: <msg>`；`... error_message`；`... missing url`；`... fetch <status>`；`... zero bytes` | 否 |
| Vela | stdout `{error:{code,message,retryable,subject}}`；`MEDIA_CLI_INCOMPATIBLE`；`MEDIA_MODEL_UNAVAILABLE`；`safety_rejection` | 续接 `image get`（poll 失败时） |
| OpenRouter | `openrouter image <status>...`；`... non-JSON...`；`... no images...`；`... missing image_url.url...`；`... download <status>` | 否 |

**重试实现细节**（`media/image-generation-retry.ts`）：
- 只对 HTTP 429/503 重试（`81`、`177-181`）；网络 rejection 明确**不重试**，因为付费请求可能已被接受（`1-3`）。
- 最多一次重试（`151-168`）；第一次响应 body 会被 `cancel()`（`155-159`）。
- `Retry-After`：纯秒数 → 秒×1000；HTTP-date → `date - now`，过去则 0；其他格式忽略（`183-200`）。
- 如果 `Retry-After > 60_000ms`，跳过重试，返回第一次响应（`142-145`）。
- 否则延迟 `Retry-After` 或默认 `1000 + [0,250)ms`（`100-101`、`148-150`）。
- `summary` 字段：`attemptCount/retryCount/initialResponseStatus/responseStatus/retryReason/retryAfterMs/retryDelayMs/retryFinalResult`（`83-92`）；只有 `custom-image` 和 `nanobanana` 把 summary 传回 `onProviderRequestSettled`（`1175-1185`、`1775-1785`）。

**失败分类 `nextStep`**（`packages/contracts/src/api/media.ts`）：
- 先看 code：`safety_rejection → revise-request`；`MEDIA_EXECUTION_DISABLED`/`MEDIA_SURFACE_DENIED → unsupported`；`MEDIA_MODEL_DENIED`/`MEDIA_MODEL_UNAVAILABLE → switch-model`；`STUB_PROVIDER_DISABLED → open-settings`；`MEDIA_DISPATCHER_UNREACHABLE`/`DAEMON_RESTART`/`RATE_LIMITED`/`UPSTREAM_UNAVAILABLE → retry-later`；`MEDIA_CLI_INCOMPATIBLE → update-app`；`AMR_INSUFFICIENT_BALANCE → add-credit`；`AMR_AUTH_REQUIRED`/`AGENT_AUTH_REQUIRED → sign-in`；`image_generation_waiver_unavailable → confirm-paid-resubmission`（`154-178`、`230-234`）。
- 再看 status：401/403 → vela 模型 `sign-in`，否则 `open-settings`；402 → `add-credit`；404 → `switch-model`；408/425/429 → `retry-later`；5xx → `retry-later`（`198-208`、`236-242`）。
- 再看 message 里的 tagged/bare status（`189-191`、`244-250`）；`no ... api key/credential` → `open-settings`；`did not finish in time` → `retry-later`（`193-196`、`251-252`）。
- 最后 `retryable === true → retry-later`，否则 `contact-support`（`255-256`）。
- 任务层把 `nextStep` 写进持久化错误（`media/task-error.ts:27-54`）；CLI 失败时也输出同样结构（`cli.ts:2392-2405`）。

**Vela 结构化错误**（`media/vela.ts:549-642`）：
- `safety_rejection` 是稳定 code；`subject` 可选 `prompt | input_image | output_image`。
- `VelaMediaError` 携带 `code`、`subject`、`retryable`；未知 code 不会被提升为安全拒绝（注释 `600-608`）。
- `MEDIA_CLI_INCOMPATIBLE` 来自 CLI 输出 `unknown command "media|image|video" for "vela"`（`76-77`、`614-621`）。
- 视频模型不在 catalogue：`MEDIA_MODEL_UNAVAILABLE`（`666-668`）；图像模型不在 catalogue 是普通 `Error`（`427-431`），这两者 code 不同，后端要注意。

**OpenDesign CLI 退出码**（`cli.ts:2485-2595`）：
- generate：dispatcher 不可达 `3`；HTTP 失败/无 taskId `4`；25 秒内未完成 → 输出 `{taskId,status,nextSince,elapsed}` 并 `exit 0`（成功 handoff）；done 且有 `providerError` → `5`；done 正常 → `0`；failed → `snap.error.status || 5`（注意：可能是 400/401/429 等，不一定是 5）。
- wait：still running `2`；done `0`；failed/interrupted `snap.error.status || 5`；404 `4`。
- 这与 help 文本的“5 = failed”不完全一致；后端应以输出 JSON 的 `status`/`error.nextStep` 为准，退出码只作辅助。

### 5.6 同步/异步语义

- **provider 调用本身**：全部同步（一次 POST 拿结果；Vela CLI 默认阻塞等待）。
- **OpenDesign 任务层**：`POST /api/projects/:id/media/generate` 立即返回 `202 {taskId,status,startedAt}`（`routes/media.ts:580-584`），`generateMedia` 在后台继续（`451-578`）；客户端用 `POST /api/media/tasks/:id/wait` 拿快照（`routes/media.ts:1424-1515`），快照字段 `{taskId,status,startedAt,endedAt,progress,nextSince,file?,error?}`（`media/task-store.ts:180-194`）。
- **CLI**：`od media generate` 最多轮询 25 秒；未完成则输出 handoff 并 exit 0；`od media wait` 默认 120 秒预算，未完成 exit 2（`cli.ts:2485-2595`）。`od media generate` 的 provider 调用在 daemon 进程里跑，不在 CLI 进程里；CLI 只是 HTTP 客户端。
- **Vela CLI**：`vela image gen` 默认等待；`--no-wait` 可立即返回任务，但 daemon 不使用（`vela.ts:456-478`）。失败后的 `image get --wait` 续接是 daemon 自己的恢复逻辑。

---

## 6. 冲突与未知项（按影响排序）

### 6.1 `media-adapters` 没有图像抽象
`apps/daemon/src/media-adapters/types.ts:27` 的 `MediaFamily` 没有 image；`seed.ts:128-242` 全是视频；`index.ts:3-7` 只导出视频。三家族的 wire 逻辑散落在 `media/index.ts`。如果 trndsttr-media 想复用“adapter”模式，需要自己新建图像抽象，不能从这四个文件继承。

### 6.2 目录 caps 与 renderer 实际能力冲突（i2i）
- `gpt-image-2/1.5/1/mini` 标 `['t2i','i2i','inpaint']`（`models.ts:97-100`），但 `renderOpenAIImage` 只发 `/images/generations`，不读 `imageRef`（`index.ts:978-1061`）。只有 `custom-image` 覆盖路径才发参考图。
- `doubao-seededit-3-0-i2i-250628` 标 `['i2i']`（`models.ts:104`），但 `renderVolcengineImage` 只发 text-only generations（`index.ts:1628-1636`）。
- 直连 Nano Banana 标 `t2i`（`models.ts:120`），不读参考图；Vela 的 `vela/nano-banana-2` 才支持 edit。
- 结论：**不要把目录 caps 当作 wire 能力**；以 renderer 是否读取 `imageRef` 为准。

### 6.3 gpt-image 尺寸冲突
- `openaiSizeFor` 对 gpt-image-* 发 `1792x1024` / `1024x1792` / `1408x1056` / `1056x1408`（`index.ts:1339-1349`），注释说 gpt-image-1.5/2 支持到 4096、故意选具体尺寸（`1340-1342`）。
- `integrations/aihubmix.ts:284-295` 的注释说默认 gpt-image-1 只接受 `1024x1024 / 1536x1024 / 1024x1536`，并给出 `AIHUBMIX_IMAGE_ASPECT_TO_SIZE`：`16:9 → 1536x1024`、`9:16 → 1024x1536`。
- 两条路径对同一 `gpt-image-1` 发不同尺寸；哪个会被 OpenAI/AIHubMix 接受，`unavailable`（未实测）。如果后端接 gpt-image-1，建议用 1536×1024 系列；接 gpt-image-2 可用 1792×1024，但需自己验证。
- **注意层**：以上像素尺寸只属于 daemon 的 BYOK renderer；native AMR（§7.2）用的是 `output:{aspect_ratio,resolution}`，resolution 是 `1K/2K/3K/4K`，不是像素值，不能把两套映射混用。

### 6.4 nano-banana body 三处差异
- B1：无 `role`、`responseModalities:["IMAGE"]`、`imageSize:"1K"`、官方 host 用 `x-goog-api-key`（`index.ts:1760-1823`）。
- B2：`role:"user"`、`["TEXT","IMAGE"]`、无 `imageSize`、始终 `x-goog-api-key`（`aihubmix.ts:135-141`）。
- B4 OpenRouter：`/chat/completions`，`image_config` 而非 `generationConfig`（`index.ts:1917-1935`）。
- 仓库测试只分别断言各自形状，没有跨网关兼容性证据（`tests/media/nanobanana.test.ts`、`tests/media/aihubmix.test.ts`）。后端按目标网关逐字复制，不要“统一”。

### 6.5 daemon 的 Vela CLI 与 native AMR HTTP 不是同一条 wire
- daemon 源码的唯一线索是错误 stderr 的 `/api/v1/media/images/tasks/mit_...`（`vela.ts:104-111`）和 `vela image get`；daemon 本身没有请求体/鉴权/轮询 schema，确实是 `unavailable（daemon 源码内）`。
- 但**官方 Cloud API 文档**已经给出 native HTTP：`POST /api/v1/media/images/generations|edits`、`GET /api/v1/media/images/tasks/{task_id}`、`POST /api/v1/media/uploads...`、`Authorization: Bearer $OPENDESIGN_API_KEY`、`Idempotency-Key`（`documented（官方文档）`：`https://open-design.ai/help/cloud-api/` 的 “Generate and edit images” 段）。同工作树 `research/opendesign/wire.md` 另有 live 202/poll/download 证据（by that lane）。
- 因此“后端只能用 CLI”是**错的**；只有“复刻 daemon 内部实现”才需要 CLI。native HTTP 的字段与 daemon 完全不同：`output:{aspect_ratio,resolution}` vs 像素 `size`；committed `asset_id[]` vs data URL/本地文件；`202 task_id` + poll vs daemon 的同步 renderer。
- 唯一仍未文档化的是 `PUT upload_url` 的确切签名 header、签名 URL 的有效期、429/并发重试细节；见 §6.16。

### 6.6 seedream 命名四义
- `vela/seedream-5.0`（`models.ts:91`）：Cloud 托管；
- `doubao-seedream-5-0-260128` provider `senseaudio`，label `seedream-5.0`（`models.ts:108`）：SenseAudio 网关的 ByteDance 模型；
- `doubao-seedream-3-0-t2i-250415` provider `volcengine`，label `seedream-3.0`（`models.ts:103`）：Volcengine Ark；
- prompt template 里的 `"model": "seedream-5-pro"`（`prompt-templates/image/profile-avatar-seedream-high-fashion-dreamy-portrait.json:14`、`social-media-post-seedream-squishcraft-kids-clay-ad.json:14`）：**不是任何注册 id**；最接近的是 `vela/seedream-5.0-pro`。`system.ts:2071-2076` 只把模板的 `gpt-image-2` 映射成 `vela/gpt-image-2`，不会映射 `seedream-5-pro`，所以模板建议的模型在 AMR 下是无效 id。后端必须用自己的显式映射，不要沿用模板字段。

### 6.7 seedream-3 固定 1024 与 aspect 失效
`openaiSizeFor(ctx.model, ctx.aspect)` 对 `doubao-seedream-3-0-t2i-250415` 走到最后一行 `return '1024x1024'`（`index.ts:1356`）。所以 `--aspect 16:9` 对 Volcengine seedream 不产生任何效果；这不是“provider 不支持”，而是 dispatcher 没有映射。若后端需要 16:9，必须换 SenseAudio/Vela，或自己实现 Volcengine 的 size 映射（但上游是否接受需验证）。

### 6.8 Vela quality 默认值：UI 与 dispatcher 不同
- UI 矩阵说 `vela/gpt-image-2` 的 `defaultQuality: 'low'`（`apps/web/src/media/models.ts:817`），测试 fixture 的 quality default 也是 `low`（`tests/media/vela.test.ts:114`）。
- 但 `renderVelaImage` 在用户未请求 quality 时**不发送 `--quality`**（`vela.ts:278-297`、`449-451`），并明确注释“省略才是模型自己的默认价”（`25-35`）。
- 两者不一定矛盾（UI 的 low 可能只是展示默认），但如果后端自己补 `--quality low`，就会改变计费路径。建议：没请求就不发。

### 6.9 重试不对称
只有 `custom-image` 和 `nanobanana` 用重试 helper（`grep fetchImageGenerationWithResponseRetry` 命中 `index.ts:1175`、`1775`）。OpenAI、Volcengine、SenseAudio、AIHubMix、ImageRouter、OpenRouter 都直接把 429/503 抛给上层；`nextStep` 会给 `retry-later`，但不会自动再发。后端若统一重试，必须自己实现，并遵守“网络失败不重试”的付费安全规则（`image-generation-retry.ts:1-3`）。

### 6.10 b64 data URL 前缀处理不一致
见 §5.4。统一 decode 函数应先 `split(",",1)[-1]`；但不要因此假设 provider 一定返回前缀。

### 6.11 custom-image 的 edits 用 JSON 而非 multipart
`body.images = [{image_url: dataUrl}]`（`index.ts:1171`）不是 OpenAI 官方 `/images/edits` 的 multipart `image` 字段。官方 OpenAI edits 在本仓库没有实现；如果后端要直连官方 OpenAI 编辑接口，需要自己写 multipart，`unavailable`。

### 6.12 gpt-image 成功响应默认格式未知
`renderOpenAIImage` 对 gpt-image-* 不发送 `response_format`（`index.ts:1002-1008`），但解析时同时接受 `b64_json` 和 `url`（`1041-1053`）。gpt-image-2 API 默认返回什么、是否一定含 `data[0]`，`unavailable`（未实测）。

### 6.13 OpenAI base URL 不能从 env 覆盖
`resolveProviderConfig` 只从 stored config 取 `baseUrl`（`config.ts:368-374`），env 只覆盖 `apiKey`。Azure/代理用户必须写 `media-config.json`，不能只设 env。后端若复用该逻辑要注意。

### 6.14 AMR chat 不生成图
`isVelaChatCapableModelId` 过滤 `gpt-image-*`、`nano-banana-*`、`seedream-*`、`seedance-*`、`veo-*`、`imagen-*`（`amr.ts:105-118`），注释说“AMR 目前只驱动 chat completions，等 AMR 有 first-class 图像/视频执行时再移除”。AMR runtime 的 `supportsImagePaths: true`（`amr.ts:692`）只表示聊天附件路径，不是生成参考图。图像生成走 native AMR HTTP（§7.2）或 daemon/CLI（§7.3）；AMR chat 本身不生成图。

### 6.15 本地 Vela 版本与源码假设
`environment_observed`：`vela 0.1.8`，`vela image/gen/edit/get`、`vela media models` 都存在，flags 与 `media/vela.ts` 兼容。但源码的 `MEDIA_CLI_INCOMPATIBLE` 说明不同版本可能没有 media 命令（`vela.ts:74-77`）。如果选择 §7.3 的 fallback，后端应把 `vela --version` 和 `vela media models --json` 作为启动自检；版本阈值 `unavailable`（源码没有给最低版本号）。

### 6.16 其它 `unavailable` / `operator_required`
- **native AMR 的细节缺口**：`PUT upload_url` 的精确签名 header、签名 `assets[].url` 的有效期、图像任务的 429/并发上限/重试语义，官方文档没有逐项写死。peer `research/opendesign/wire.md` 实测的是 `PUT` 只带匹配的 `Content-Type`、不带 AMR Authorization，返回 200；本 agent 未复现。`Idempotency-Key` 的复用语义是“同一 body 重试复用，新任务用新 key”（`documented`）。
- **native AMR 与 daemon 的默认值冲突**：官方文档说 `gpt-image-2` 默认 `16:9 / 2K`、`quality=low`；daemon 的 `openaiSizeFor` 默认 `1024²`、`quality=high`（`index.ts:986-1008`、`1339-1357`）。两者是不同协议/不同产品层，后端用 native API 时必须按 native 文档/default，不要沿用 daemon 的默认值。
- **peer catalog 与官方 prose 的冲突**：`catalog/generation.json` 记录 `gpt-image-2.6-*` 的 `quality.values` 为 `high|low|medium`、default `low`，而官方文档表格写 `auto|low|medium|high|xhigh|max`、default `medium`；`catalog/generation.json` 的 `scope_notes` 明确说“schema defaults that conflict with official prose are retained explicitly; use current `input_schema` and explicit valid values rather than merging defaults”。后端应在启动时 `GET /api/v1/media/models?expand=schema` 读取当前 `input_schema`，显式传值，不依赖默认。
- **native AMR 的模型集合**：官方文档图像表列了 `gpt-image-2`、`gpt-image-2.6-flare/sunburst`、`nano-banana-2/2-lite`、`seedream-5.0/5.0-flash/5.0-pro/5.5`；peer catalog 还出现 `nano-banana-3`（及 `nano-banana-3-lite` 不在 account native catalog）。`nano-banana-3` 的 native 可用性/端点属于 `operator_required`，不要从 v2 推断。
- 各 BYOK provider 对上述 body 的实际接受度（尤其 gpt-image 尺寸、Nano Banana 是否要求 `role`、seedream size）；这些是 daemon provider wire 的未测项。
- AMR 账号对各模型的 entitlement/价格；native API 的 `GET /api/v1/media/models` 是权威，免费/付费 workspace 的实际列表可能不同。
- OpenDesign daemon 的 `isLocalSameOrigin` 对独立后端是否放行（`routes/media.ts:1318-1323` 只允许本地 UI/CLI；独立后端需要 CLI 或 tool token，`/api/tools/media/generate` 走 Bearer，`routes/media.ts:1362-1380`）；如果走 native HTTP，这条不适用。
- Vela `--quality` 对 `gpt-image-2` 的实际计费差异（源码只说“priced differently”，没有价格表）；native API 的 `quality` 计费同样需要账号/文档确认。

---

## 7. Backend 可直接实现的最小 stdlib 流程

目标仓库是 Python 3.11、**零依赖**（`pyproject.toml` `dependencies = []`）。以下只使用 `subprocess/json/base64/urllib/tempfile/shutil/time/email.utils`。

### 7.1 先选路径

| 场景 | 推荐路径 | 理由 |
|---|---|---|
| trndsttr-media 要用 **AMR 账户/额度**生成图，且有 OpenDesign Cloud API key | **原生 AMR HTTP（§7.2）** | 官方文档 + peer catalog；纯 stdlib、无 daemon/Node/`vela` 依赖；async `202 task_id` + poll + signed URL |
| 已有 OpenDesign 项目与 daemon | `od media generate` + `od media wait`（§7.3 的 daemon 变体） | 产品契约明确要求，处理项目路径、策略、任务、快照（`media-contract.ts:287-319`）；不是轻量 substrate |
| 无 API key、但本机有 `vela` 登录 | `vela media models --json` + `vela image gen/edit`（§7.3） | 源码内部机制，不是对外产品契约，需 operator 认可 |
| 有 BYOK key、不要求 AMR 账单 | 直连 OpenAI/Google/Volcengine/SenseAudio（§7.4） | 各自 body 见 §2-§4；必须自己处理重试/错误 |
| 只想拿 Vela/AMR 上游 HTTP | **可行（§7.2）** | 官方 Cloud API 文档已给出 schema；不需要从 daemon 源码反推 |

**建议**：如果 trndsttr-media 有 `OPENDESIGN_API_KEY`（或 AMR 的等价 key），**优先实现原生 AMR HTTP**；这是最短、最符合“零依赖 stdlib”约束的路径。只有拿不到 key、但本机已有 OpenDesign daemon/`vela` 登录时，才退回 §7.3 的 CLI 子进程；两者不要混用。

### 7.2 原生 AMR Cloud API 最小流程（stdlib，backend 首选）

**证据与边界**：官方文档 `https://open-design.ai/help/cloud-api/` 的 “Generate and edit images” 段（`documented（官方文档）`，本会话读取）；同工作树 `catalog/generation.json`（`documented（peer artifact）`，含 expanded schema）与 `research/opendesign/wire.md`（by another lane，含 live 202/poll/download 与 reference upload 证据）。本 agent **没有**发任何 AMR API 请求，所有 live 细节均为 peer 证据，不是本报告实测。

**根、认证、幂等**

- Base：`https://amr-link.open-design.ai`
- 模型发现：`GET /api/v1/media/models`（可带 `include_audio=true`；peer 用 `?expand=schema` 取每模型 `input_schema`）。
- 提交：`POST /api/v1/media/images/generations` 或 `/edits`。
- 轮询：`GET /api/v1/media/images/tasks/{task_id}`。
- 上传：`POST /api/v1/media/uploads` → `PUT {upload_url}` → `POST /api/v1/media/uploads/{asset_id}/commit`。
- Headers：`Authorization: Bearer $OPENDESIGN_API_KEY`、`Content-Type: application/json`、**每次新任务一个** `Idempotency-Key`；同一 body 的不确定重试必须复用同一个 key（`documented`）。不要把 key 写进 manifest/日志，也不要把 `Authorization` 转发给 `assets[].url` 或 `upload_url` 的其它 origin。
- 单请求 payload 上限 50 MiB（官方文档 “Request with images exceeds the size limit”）；native edits 用 committed `asset_id`，不要把大图 base64 塞进 `images`，否则既超限又重复计费。

**提交 body（generation）**

```json
{
  "model": "gpt-image-2.6-flare",
  "prompt": "Minimal geometric thumbnail, no text",
  "output": { "aspect_ratio": "1:1", "resolution": "1K" },
  "quality": "low",
  "complexity": "low",
  "output_format": "png",
  "n": 1
}
```

**提交 body（edit）**

```json
{
  "model": "seedream-5.5",
  "prompt": "Replace the background with studio white",
  "images": ["ma_committed_asset_id"],
  "output": { "aspect_ratio": "9:16", "resolution": "1.5K" },
  "output_format": "png"
}
```

- `images` 是 **committed asset IDs**（字符串数组），不是 data URL、不是本地路径；1 到该模型的 `max_input_images`。
- `output` 与 legacy `size` **互斥**；优先 `output`，且 aspect/resolution 必须精确命中 `output_profiles`。`size` 只是 `1K/1.5K/2K/3K/4K` 的旧别名。
- 任务异步：提交返回 HTTP `202 {"task_id":"mit_…","status":"queued"}`；轮询到 `succeeded | failed | cancelled`。成功任务的 `assets[]` 形如：

```json
{
  "task_id": "mit_…",
  "status": "succeeded",
  "assets": [
    {
      "asset_id": "ma_…",
      "kind": "image",
      "mime_type": "image/png",
      "size_bytes": 782132,
      "url": "<signed-url>"
    }
  ]
}
```

- 下载 `assets[0..n-1].url`；`n > 1` 只对 `gpt-image-2.6-*`（`n` 1–10）。签名 URL 会过期，过期后重新 `GET` 同一 task 取新 URL；不要把 AMR Authorization 发给签名 URL。
- 编辑参考图准备：
  1. `POST /api/v1/media/uploads` body `{"mime_type":"image/png","size_bytes":782132}` → **201** `{asset_id, upload_url, upload_expires_in_seconds:300}`；
  2. `PUT upload_url`，body 为原始字节，`Content-Type` 与 `mime_type` 一致，**不带** AMR Authorization；
  3. `POST /api/v1/media/uploads/{asset_id}/commit` body `{}` → **200** `{asset_id,status:"ready",kind:"image",mime_type,size_bytes,url,url_expires_in_seconds:300,...}`；
  4. 把 `asset_id` 放进 edits 的 `images`。
- `mask_asset_id` / `markup_asset_id` 仅 `gpt-image-2.6-flare|sunburst` 的 edits 支持。

**模型矩阵（官方文档图像表，`documented`）**

| 模型 | max inputs | 默认 output | 发布 profile（摘要） | 关键参数 |
|---|---|---|---|---|
| `gpt-image-2` | 10 | 16:9 / 2K | 1K/2K/3K/4K；2K 含 21:9/9:21，4K 仅 16:9/9:16 | `quality=high\|low\|medium`（default low）；`output_format=png\|jpeg` |
| `gpt-image-2.6-flare` | 16 | 1:1 / 1K | 1K 含 4:5（gen only）；2K 含 21:9/9:21；3K 4:3/3:4；4K 16:9/9:16 | `quality`（官方 prose：auto/low/medium/high/xhigh/max，default medium；peer schema 冲突，见 §6.16）、`output_format=png\|jpeg\|webp\|gif`、`background`、`complexity`、`moderation`、`n=1..10`、GIF `frame_count/frame_duration_ms`、edits `mask/markup` |
| `gpt-image-2.6-sunburst` | 16 | 1:1 / 1K | 同 flare | 同 flare |
| `nano-banana-2` | 14 | 1:1 / 2K | 1K/2K/4K × 1:1,3:2,2:3,3:4,4:3,4:5,5:4,9:16,16:9,21:9 | `seed`、`thinking_level=minimal\|high`、`web_search`、`image_search`、`temperature`、`top_p` |
| `nano-banana-2-lite` | 14 | 1:1 / 1K | 1K × 1:1,3:2,2:3,3:4,4:3,4:5,5:4,9:16,16:9,21:9,4:1,1:4,8:1,1:8 | `seed`、`thinking_level=minimal\|high` |
| `seedream-5.0` | 10 | 1:1 / 2K | 2K/3K × 1:1,4:3,3:4,16:9,9:16,3:2,2:3,21:9 | `output_format=jpeg\|png`（default jpeg） |
| `seedream-5.0-flash` | 10 | 1:1 / 2K | 1K/1.5K/2K × 1:1,4:3,3:4,16:9,9:16,3:2,2:3,21:9 | `output_format`、`seed`、`negative_prompt`、`optimize_prompt`、`watermark` |
| `seedream-5.0-pro` | 10 | 1:1 / 2K | 1K 仅 1:1；1.5K 1:1,4:3,3:4,16:9,9:16；2K 再加 3:2,2:3,21:9 | `output_format`、`prompt_optimization_mode=standard\|fast` |
| `seedream-5.5` | 10 | 1:1 / 1K | 1K/1.5K/2K × 1:1,4:3,3:4,16:9,9:16,3:2,2:3,21:9 | `output_format=png\|jpeg`、`background`、`seed`、`optimize_prompt`（default true）、`watermark` |

- `nano-banana-3` 在 peer catalog 出现，但不在官方图像表；native 可用性/端点 `operator_required`，不要从 v2 推断。
- 默认值不要盲信：官方 prose 与 live `input_schema` 在 `gpt-image-2.6-*` 的 quality 上有冲突（§6.16）。启动时先 `GET /api/v1/media/models?expand=schema`，用当前 schema 校验；显式传 `quality`/`output_format`，不要依赖默认。

**错误与重试**

- `400 invalid_request`：不支持的字段、越界值、`size`+`output` 同时出现、`background:"transparent"` + `output_format:"jpeg"` 等组合（`documented`）。不要重试 4xx，修 body。
- `429 tier_limit_exceeded`：peer 在视频提交观察到（plan/entitlement），图片任务可能同类；这是 `operator_required`，不要自动换付费模型重提。
- 401/403：key/workspace 不对；402：额度；这些状态码在官方图像段没有逐项列出，属于 `unavailable`，按响应 body 原样报错。
- **建议的重试规则**：只对 429/5xx、且 **同一个 `Idempotency-Key` + 同一 body** 重试；网络结果不确定时先 `GET task` 查是否已创建，再决定是否重提。4xx 不重试。该规则是 `[INFERENCE]` 的工程建议，不是官方逐字条款；官方明确“同一 key/body 重试”（`documented`）。

**stdlib 参考实现（只使用标准库）**

```python
from __future__ import annotations

import json
import mimetypes
import shutil
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path
from typing import Any

AMR_BASE = "https://amr-link.open-design.ai"


def _request(
    method: str,
    url: str,
    *,
    key: str | None = None,
    body: dict | None = None,
    extra_headers: dict[str, str] | None = None,
    timeout: float = 120.0,
) -> tuple[int, dict[str, str], bytes]:
    headers = {"Accept": "application/json"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    headers.update(extra_headers or {})
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, dict(response.headers), response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers), exc.read()


def list_models(key: str) -> list[dict[str, Any]]:
    status, _headers, payload = _request("GET", f"{AMR_BASE}/api/v1/media/models", key=key)
    if status != 200:
        raise RuntimeError(f"AMR models {status}: {payload[:300]!r}")
    data = json.loads(payload)
    if isinstance(data, dict):
        models = data.get("models") or data.get("data")
    else:
        models = data
    if not isinstance(models, list):
        raise RuntimeError("AMR models response missing models[]/data[]")
    return [m for m in models if isinstance(m, dict)]


def submit_image(
    key: str,
    *,
    model: str,
    prompt: str,
    output: dict[str, str],
    images: list[str] | None = None,
    params: dict[str, Any] | None = None,
    idempotency_key: str | None = None,
) -> str:
    payload: dict[str, Any] = {"model": model, "prompt": prompt, "output": output}
    if images:
        payload["images"] = images
    payload.update(params or {})
    path = "edits" if images else "generations"
    status, _headers, body = _request(
        "POST",
        f"{AMR_BASE}/api/v1/media/images/{path}",
        key=key,
        body=payload,
        extra_headers={"Idempotency-Key": idempotency_key or uuid.uuid4().hex},
    )
    if status != 202:
        raise RuntimeError(f"AMR submit {status}: {body[:300]!r}")
    task = json.loads(body)
    task_id = task.get("task_id")
    if not isinstance(task_id, str) or not task_id:
        raise RuntimeError(f"AMR submit missing task_id: {task!r}")
    return task_id


def wait_image(key: str, task_id: str, *, timeout_s: float = 600.0) -> dict[str, Any]:
    deadline = time.monotonic() + timeout_s
    task_id_q = urllib.parse.quote(task_id, safe="")
    while time.monotonic() < deadline:
        status, _headers, body = _request(
            "GET", f"{AMR_BASE}/api/v1/media/images/tasks/{task_id_q}", key=key
        )
        if status != 200:
            raise RuntimeError(f"AMR task {status}: {body[:300]!r}")
        task = json.loads(body)
        state = task.get("status")
        if state in ("succeeded", "failed", "cancelled"):
            return task
        time.sleep(2.0)
    raise TimeoutError(f"AMR image task {task_id} did not finish in {timeout_s}s")


def download_asset(url: str, output: Path) -> None:
    # 签名 URL：不要带 AMR Authorization，避免把 key 发给别的 origin。
    request = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(request, timeout=120) as response, output.open("wb") as handle:
        shutil.copyfileobj(response, handle)


def commit_reference(key: str, path: Path) -> str:
    mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    status, _headers, body = _request(
        "POST",
        f"{AMR_BASE}/api/v1/media/uploads",
        key=key,
        body={"mime_type": mime, "size_bytes": path.stat().st_size},
    )
    if status != 201:
        raise RuntimeError(f"AMR upload init {status}: {body[:300]!r}")
    init = json.loads(body)
    asset_id, upload_url = init.get("asset_id"), init.get("upload_url")
    if not asset_id or not upload_url:
        raise RuntimeError(f"AMR upload init missing fields: {init!r}")
    request = urllib.request.Request(
        upload_url, data=path.read_bytes(), method="PUT", headers={"Content-Type": mime}
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        if response.status not in (200, 201, 204):
            raise RuntimeError(f"AMR upload PUT {response.status}")
    status, _headers, body = _request(
        "POST",
        f"{AMR_BASE}/api/v1/media/uploads/{urllib.parse.quote(asset_id, safe='')}/commit",
        key=key,
        body={},
    )
    if status != 200:
        raise RuntimeError(f"AMR upload commit {status}: {body[:300]!r}")
    committed = json.loads(body)
    if committed.get("status") != "ready":
        raise RuntimeError(f"AMR upload not ready: {committed!r}")
    return asset_id
```

**最小调用顺序**：

1. `models = list_models(key)`；按 `id` 选模型，读它的 `output_profiles` / `parameters`；
2. 有参考图 → `commit_reference()`，拿到 1..max 个 `asset_id`；
3. `submit_image(..., output={...}, params={...})` 拿 `task_id`；
4. `wait_image()` 到 `succeeded`；
5. 对每个 `assets[i].url` `download_asset()`；文件名用 `mime_type` 映射；
6. `failed/cancelled` 时把 `task.error`（如果返回）原样保留，不重提；`429 tier_limit_exceeded` 停下等 operator/额度。

---

### 7.3 `vela` CLI 最小流程（AMR 托管，stdlib）

以下仅在**拿不到 native AMR API key**、但本机已有 OpenDesign daemon / `vela` 登录时使用；它是 daemon 内部路径的复刻，不是 OpenDesign 对外产品契约。核心步骤与源码 `renderVelaImage` 一一对应：

1. **探测**：`vela --version`；`vela media models --json`（30 秒超时）。
2. **选模型**：在 `models[]` 中找 `kind == "image"`、`enabled != false`、`model == wireModel`。
3. **选 profile**：
   - 有参考图 → `capabilities.profiles.edits`；否则 `generations`；
   - `profiles[]` 每项 `{aspect_ratio, resolution}`；`default` 是 `{aspect_ratio, resolution}`；
   - 未显式 aspect/resolution：用 catalogue default；不要自己发明。
4. **校验**：
   - 参考图 1-5 张（`capabilities.max_input_images` 可能更小）；
   - `capabilities.edits === false` 时拒绝 edit；
   - `quality` 必须在 `capabilities.quality.values` 中（如果模型有 quality）。
5. **准备参考图**：复制到临时目录，绝不把项目原文件交给 CLI（它可能原地缩放）。
6. **执行**：
   - 无参考图：`vela image gen`
   - 有参考图：`vela image edit` + 每张 `--image`
   - 统一 `--model --prompt --output <tmp> --json`；有 profile 时加 `--aspect-ratio A --resolution R`；有 quality 时加 `--quality Q`。
   - 超时 330 秒。
7. **解析**：
   - `proc.stdout` 取最后一行 JSON（CLI 可能先打印日志）；
   - 成功要求 `status == "ready"`、`kind == "image"`、`mime_type` 以 `image/` 开头、`asset_id` 非空；
   - 读取 `--output` 文件，空文件报错。
8. **失败**：
   - 如果 stdout JSON 有 `error.code`：直接映射 code（`safety_rejection` 等）；
   - 否则若 stderr 匹配 `perform media request GET /api/v1/media/images/tasks/(mit_[A-Za-z0-9_-]+)`：用 `vela image get <id> --wait --output <tmp> --json` 续接；
   - 其它：保留 stderr 截断，报 `transport_error`。

```python
from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Sequence

TASK_ID_RE = re.compile(r"perform media request GET /api/v1/media/images/tasks/(mit_[A-Za-z0-9_-]+)")


def _run(argv: Sequence[str], timeout: float) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        list(argv), capture_output=True, text=True, timeout=timeout, check=False
    )


def _last_json(stdout: str) -> dict[str, Any]:
    lines = [line.strip() for line in stdout.splitlines() if line.strip()]
    for line in reversed(lines):
        try:
            value = json.loads(line)
        except ValueError:
            continue
        if isinstance(value, dict):
            return value
    raise RuntimeError("vela printed no JSON object")


def vela_catalogue(timeout: float = 30.0) -> list[dict[str, Any]]:
    proc = _run(["vela", "media", "models", "--json"], timeout)
    if proc.returncode != 0:
        raise RuntimeError(f"vela media models failed: {proc.stderr.strip()[:300]}")
    payload = _last_json(proc.stdout)
    models = payload.get("models")
    if not isinstance(models, list):
        raise RuntimeError("vela catalogue missing models[]")
    return [m for m in models if isinstance(m, dict)]


def _profile(
    entry: dict[str, Any], *, edits: bool, aspect: str | None, resolution: str | None
) -> tuple[str, str] | None:
    caps = entry.get("capabilities") or {}
    profiles = (caps.get("profiles") or {}).get("edits" if edits else "generations") or {}
    items = [p for p in profiles.get("profiles", []) if isinstance(p, dict)]
    if not items:
        return None
    default = profiles.get("default") or {}
    default_aspect = default.get("aspect_ratio")
    default_res = default.get("resolution")

    if aspect is None and resolution is None:
        # 对齐 selectImageOutputProfile：内部默认 aspect 是 1:1；
        # 没发布 1:1 时用 catalogue default/aspects[0]，再优先 default resolution。
        target = "1:1"
        if not any(p.get("aspect_ratio") == target for p in items):
            target = default_aspect if isinstance(default_aspect, str) else items[0].get("aspect_ratio")
        matching = [p for p in items if p.get("aspect_ratio") == target]
        if not matching:
            return None
        pick = next((p for p in matching if p.get("resolution") == default_res), matching[0])
    else:
        matching = [
            p for p in items
            if (aspect is None or p.get("aspect_ratio") == aspect)
            and (resolution is None or p.get("resolution") == resolution)
        ]
        if not matching:
            return None
        if resolution is None:
            pick = next((p for p in matching if p.get("resolution") == default_res), matching[0])
        elif aspect is None:
            pick = next((p for p in matching if p.get("aspect_ratio") == default_aspect), matching[0])
        else:
            pick = matching[0]
    a, r = pick.get("aspect_ratio"), pick.get("resolution")
    return (a, r) if isinstance(a, str) and isinstance(r, str) else None


def vela_image(
    *,
    model: str,
    prompt: str,
    output: Path,
    aspect: str | None = None,
    resolution: str | None = None,
    quality: str | None = None,
    images: Sequence[Path] = (),
    timeout: float = 330.0,
    force_profile: bool = False,
) -> tuple[bytes, str]:
    catalogue = vela_catalogue()
    entry = next(
        (m for m in catalogue if m.get("model") == model and m.get("kind") == "image" and m.get("enabled") is not False),
        None,
    )
    if entry is None:
        raise RuntimeError(f"image model not in published catalogue: {model}")
    edits = len(images) > 0
    caps = entry.get("capabilities") or {}
    if edits and caps.get("edits") is False:
        raise RuntimeError(f"model {model} does not support image editing")
    limit = caps.get("max_input_images")
    if edits and isinstance(limit, int) and len(images) > limit:
        raise RuntimeError(f"model {model} accepts at most {limit} input image(s)")
    if len(images) > 5:
        raise RuntimeError("Vela media accepts at most 5 input images")
    # 源码对“静态模型 + 未限定 aspect/resolution + 非 edit”省略所有输出 flags
    # （vela.ts:419-423）；这里默认同样省略，避免把未限定的价格决策改成固定 tier。
    # 动态 catalogue 模型需要逐字复刻时，传 force_profile=True。
    needs_profile = force_profile or edits or aspect is not None or resolution is not None
    prof = _profile(entry, edits=edits, aspect=aspect, resolution=resolution) if needs_profile else None
    if (aspect or resolution) and prof is None:
        raise RuntimeError(f"profile {aspect}/{resolution} is not published for {model}")
    qualities = ((caps.get("quality") or {}).get("values") or [])
    if quality and quality not in qualities:
        raise RuntimeError(f"quality {quality} is not published for {model}")

    with tempfile.TemporaryDirectory(prefix="vela-image-") as tmp:
        tmpdir = Path(tmp)
        staged: list[Path] = []
        for index, src in enumerate(images, 1):
            dst = tmpdir / f"input-{index}{src.suffix.lower()}"
            shutil.copyfile(src, dst)
            staged.append(dst)
        out = tmpdir / "result.bin"
        argv = [
            "vela", "image", "edit" if edits else "gen",
            "--model", model,
            "--prompt", prompt,
            "--output", str(out),
            "--json",
        ]
        for image in staged:
            argv += ["--image", str(image)]
        if prof:
            argv += ["--aspect-ratio", prof[0], "--resolution", prof[1]]
        if quality:
            argv += ["--quality", quality]

        proc = _run(argv, timeout)
        stdout = proc.stdout
        if proc.returncode != 0:
            try:
                error = _last_json(stdout).get("error") or {}
            except RuntimeError:
                error = {}
            code = error.get("code") if isinstance(error, dict) else None
            if code:
                raise RuntimeError(f"vela image failed ({code}): {error.get('message', '')}")
            match = TASK_ID_RE.search(proc.stderr)
            if not match:
                raise RuntimeError(f"vela image failed: {proc.stderr.strip()[:300]}")
            recovery = _run(
                ["vela", "image", "get", match.group(1), "--wait", "--output", str(out), "--json"],
                timeout,
            )
            if recovery.returncode != 0:
                try:
                    recovery_error = _last_json(recovery.stdout).get("error") or {}
                except RuntimeError:
                    recovery_error = {}
                code = recovery_error.get("code") if isinstance(recovery_error, dict) else None
                if code:
                    raise RuntimeError(
                        f"vela image get failed ({code}): {recovery_error.get('message', '')}"
                    )
                raise RuntimeError(f"vela image get failed: {recovery.stderr.strip()[:300]}")
            stdout = recovery.stdout

        asset = _last_json(stdout)
        if asset.get("status") != "ready":
            raise RuntimeError(f"vela image status {asset.get('status')!r}")
        if asset.get("kind") != "image":
            raise RuntimeError(f"vela image kind {asset.get('kind')!r}")
        mime = asset.get("mime_type")
        if not isinstance(mime, str) or not mime.startswith("image/"):
            raise RuntimeError(f"vela image mime_type {mime!r}")
        data = out.read_bytes()
        if not data:
            raise RuntimeError("vela wrote an empty output file")
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(data)
        return data, mime
```

**必须遵守的边界**：
- 不记录 `vela` 的登录 token；CLI 自己管理 profile。
- 不把用户项目里的原图直接作为 `--image`；先复制（源码 `vela.ts:153-167` 的理由是 CLI 会原地缩放）。
- 不自行补 `--quality`；未请求就不发。
- 330 秒是源码值；更长的模型需要外层排队，不要无限等。
- `vela image get` 的 task id 只从 stderr 的固定 pattern 提取，不猜测其它字符串。

### 7.4 直连 BYOK 最小流程（stdlib）

如果后端选择直连，按家族分派。以下代码只展示一条通用的最小骨架；具体 body 按 §2-§4 填。

```python
import base64
import json
import random
import time
import urllib.error
import urllib.request
from email.utils import parsedate_to_datetime

def _request(
    url: str, headers: dict[str, str], body: dict | None, timeout: float
) -> tuple[int, dict[str, str], bytes]:
    data = None if body is None else json.dumps(body).encode("utf-8")
    request = urllib.request.Request(url, data=data, method="POST")
    for key, value in headers.items():
        request.add_header(key, value)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, dict(response.headers), response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers), exc.read()

def _retry_after_ms(headers: dict[str, str]) -> int | None:
    raw = headers.get("Retry-After") or headers.get("retry-after")
    if not raw:
        return None
    raw = raw.strip()
    if raw.isdigit():
        return int(raw) * 1000
    try:
        when = parsedate_to_datetime(raw)
    except (TypeError, ValueError):
        return None
    return max(0, int(when.timestamp() * 1000 - time.time() * 1000))

def post_json_retry(
    url: str, headers: dict[str, str], body: dict, timeout: float = 600.0
) -> tuple[int, bytes]:
    status, response_headers, payload = _request(url, headers, body, timeout)
    if status not in (429, 503):
        return status, payload
    delay_ms = _retry_after_ms(response_headers)
    if delay_ms is not None and delay_ms > 60_000:
        return status, payload  # 超过 60s 预算：不重试，交回调用方
    if delay_ms is None:
        delay_ms = 1_000 + random.randint(0, 249)
    time.sleep(delay_ms / 1000)
    status, _headers, payload = _request(url, headers, body, timeout)
    return status, payload
```

`_request` 把 `HTTPError` 当作普通响应返回，因此 429/503 可以重试；`urllib.error.URLError` / 超时不会被捕获，会直接抛出，**不重试**（付费请求可能已被接受）。后端应复制 `image-generation-retry.ts` 的规则：
- 仅 429/503；
- 最多一次；
- `Retry-After` 秒数/HTTP-date；>60s 跳过；
- 默认 1s + 0–250ms 抖动；
- 网络异常（`URLError`/超时）**不重试**，因为请求可能已被计费。

**家族分派表**：

| family | URL | headers | body 构造 | 响应 decode |
|---|---|---|---|---|
| `openai-gpt-image` | `{base}/images/generations` | `authorization: Bearer {key}`, `content-type` | `prompt,n=1,size,model,quality`；dall-e 加 `response_format:"b64_json"` | `data[0].b64_json` 或 `url` |
| `openai-edits`（仅 custom 网关） | `{base}/images/edits` | 同上 | `prompt,model,n=1,size,[response_format],images:[{image_url:dataUrl}]` | 同上 |
| `google-nano-banana` | `{base}/v1beta/models/{model}:generateContent` | 官方 host: `x-goog-api-key`；否则 `authorization: Bearer` | `contents:[{parts:[{text}]}]`；`generationConfig.responseModalities=["IMAGE"]`；`imageConfig{aspectRatio,imageSize:"1K"}` | `candidates[].content.parts[].inlineData.data` |
| `aihubmix-gemini` | `{origin}/gemini/v1beta/models/{model}:generateContent` | `x-goog-api-key` + `APP-Code` | `contents:[{role:"user",parts:[{text}]}]`；`responseModalities=["TEXT","IMAGE"]`；`imageConfig.aspectRatio` | 同上（也接受 `inline_data`） |
| `aihubmix-openai` | `{origin}/v1/images/generations` | `authorization` + `APP-Code` | `model,prompt,n=1,size,quality` | `data[0].b64_json` 或 `url` |
| `volcengine-seedream` | `{base}/images/generations` | `authorization` | `model,prompt,response_format:"b64_json",size` | `data[0].b64_json` 或 `url` |
| `senseaudio-seedream` | `{base}/v1/image/sync` | `authorization` | `model,prompt,size,[reference]` | 顶层 `url`，再下载 |
| `imagerouter` | `{base}/images/generations` | `authorization` | `prompt,model,quality:"auto",size,response_format:"b64_json",output_format:"png"` | `data[0].b64_json`（剥前缀）或 `url` |
| `openrouter-gemini` | `{base}/chat/completions` | `authorization`, `HTTP-Referer`, `X-Title` | `model,messages,modalities,stream:false,image_config` | `choices[0].message.images[0].image_url.url`（data URL/HTTP/裸 base64） |

**decode 统一函数**：

```python
def decode_b64(value: str) -> bytes:
    if "," in value and value.lstrip().startswith("data:"):
        value = value.split(",", 1)[1]
    return base64.b64decode(value, validate=False)
```

**URL 下载**：必须只接受 `https://`，并做 SSRF 防护（拒绝 loopback、RFC1918、link-local、metadata 169.254.169.254；跟随重定向会绕过校验，应 `redirect: error` 等价处理）。源码在 `SenseAudio`/`AIHubMix` 用 `assertAndFetchExternalAsset`（`media/index.ts:3215-3223`、`3297-3299`；实现位于 `apps/daemon/src/connectionTest.ts`，本报告未展开）。

**密钥来源**（仅 env 名，不打印值）：
- OpenAI：`OD_OPENAI_API_KEY` / `OPENAI_API_KEY` / `AZURE_API_KEY` / `AZURE_OPENAI_API_KEY`（`config.ts:77-82`）
- Volcengine：`OD_VOLCENGINE_API_KEY` / `ARK_API_KEY` / `VOLCENGINE_API_KEY`（`config.ts:83`）
- Nano Banana：`OD_NANOBANANA_API_KEY` / `GOOGLE_API_KEY` / `GEMINI_API_KEY`（`config.ts:89`）
- SenseAudio：`OD_SENSEAUDIO_API_KEY` / `SENSEAUDIO_API_KEY`（`config.ts:104`）
- AIHubMix：`OD_AIHUBMIX_API_KEY` / `AIHUBMIX_API_KEY`（`config.ts:105`）
- ImageRouter：`OD_IMAGEROUTER_API_KEY` / `IMAGEROUTER_API_KEY`（`config.ts:90`）
- OpenRouter：`OD_OPENROUTER_API_KEY` / `OPENROUTER_API_KEY`（`config.ts:91`）

### 7.5 最小验收（不触网，不生成）

用仓库测试的断言作为 fixture，后端在实现时至少复制这几条：
1. Nano Banana 自定义网关 body 精确为 `{contents:[{parts:[{text}]}],generationConfig:{responseModalities:["IMAGE"],imageConfig:{aspectRatio,imageSize:"1K"}}}`，且自定义网关用 Bearer、官方 host 用 `x-goog-api-key`（`tests/media/nanobanana.test.ts:51-156`）。
2. custom-image 无参考图 body 精确为 `{prompt,model,n:1,size}`，有参考图时 URL 变 `/images/edits` 且 body 含 `images[0].image_url`（`tests/media/openai-compatible-providers.test.ts:97-145,386-443`）。
3. SenseAudio body 精确为 `{model,prompt,size}`，16:9 → `1280x720`（`tests/media/senseaudio-image.test.ts:68-148`）。
4. AIHubMix 去前缀、Gemini 分支 URL/`x-goog-api-key`/`aspectRatio`（`tests/media/aihubmix.test.ts:150-243`）。
5. Vela CLI args：`image gen|edit`、`--model` 去 `vela/`、5 张 `--image`、6 张在 spawn 前拒绝（`tests/media/vela.test.ts:192-354`）。
6. 重试：429 + `Retry-After: 0` 只发两次，summary 精确（`tests/media/nanobanana.test.ts:158-226`）；HTTP-date/过去时间/超 60s 的行为见 `tests/media/image-generation-retry.test.ts`。
7. **native AMR（§7.2）**：用本地 HTTP stub 模拟 `GET /api/v1/media/models`，断言代码只选 `kind=image` 且 profile 精确匹配；不调用真实服务。
8. **native AMR submit/poll/download**：stub 第一次 `POST .../generations` 返回 `202 {"task_id":"mit_test","status":"queued"}`，轮询先 `running` 后 `succeeded` + `assets:[{url:"https://signed.example/x.png",mime_type:"image/png"}]`；断言请求带 `Authorization` 与 `Idempotency-Key`，下载请求**不带** `Authorization`，且 `output` 与 `size` 不同时出现。
9. **native AMR edit/upload**：stub `POST /api/v1/media/uploads` 返回 `201 {asset_id,upload_url,...}`，`PUT` 返回 200，`POST .../commit` 返回 `200 {status:"ready"}`；断言 edits body 的 `images` 是 committed `asset_id` 字符串数组，不是 data URL。

这些是**仓库断言 + 本地 stub**，不是 live provider/AMR 验证；后端实现后应先跑本地 fixture（stdout 不打印 key），再由 operator 决定是否做一次真实、可计费的最小请求。

---

## 8. 证据索引（便于复核）

| 事实 | 来源 |
|---|---|
| 图像三家族不在 media-adapters | `apps/daemon/src/media-adapters/types.ts:27`、`seed.ts:128-242`、`index.ts:3-7` |
| 默认图像模型 `vela/gpt-image-2` | `apps/daemon/src/media/models.ts:88`；`apps/daemon/src/prompts/system.ts:572-582` |
| AMR chat 过滤媒体模型 | `apps/daemon/src/runtimes/defs/amr.ts:105-118` |
| OpenAI body/URL/response | `apps/daemon/src/media/index.ts:978-1061`、`1308-1357` |
| custom-image body/edits/retry | `apps/daemon/src/media/index.ts:1133-1235` |
| AIHubMix OpenAI/Gemini | `apps/daemon/src/media/index.ts:3245-3339`；`integrations/aihubmix.ts:62-158` |
| ImageRouter body/size | `apps/daemon/src/media/index.ts:1063-1096`、`1237-1250` |
| Nano Banana 直连 body/auth/retry | `apps/daemon/src/media/index.ts:1750-1850` |
| OpenRouter image | `apps/daemon/src/media/index.ts:1890-1998` |
| Volcengine seedream | `apps/daemon/src/media/index.ts:1622-1672`、`1339-1357` |
| SenseAudio seedream-5 | `apps/daemon/src/media/index.ts:3115-3233` |
| Vela image CLI/catalogue/error | `apps/daemon/src/media/vela.ts:303-319`、`405-541`、`549-642`、`911-1045` |
| 重试规则 | `apps/daemon/src/media/image-generation-retry.ts:1-209` |
| 失败分类 `nextStep` | `packages/contracts/src/api/media.ts:154-257`；`apps/daemon/src/media/task-error.ts:27-54` |
| HTTP 任务层 | `apps/daemon/src/routes/media.ts:310-612`、`1317-1380`、`1424-1515`；`media/task-store.ts:180-194` |
| CLI generate/wait 退出码 | `apps/daemon/src/cli.ts:2280-2387`、`2485-2595` |
| 参考图解析/上限 | `apps/daemon/src/media/index.ts:241-295`、`527-545`；`cli.ts:2319-2344` |
| Vela 参考图暂存 | `apps/daemon/src/media/vela.ts:145-167` |
| AMR 聊天附件暂存（非生成） | `apps/daemon/src/media/amr-image-staging.ts:40-76`；`server.ts:11953-11956` |
| 前端 Vela 参数矩阵 | `apps/web/src/media/models.ts:803-856` |
| 原生 AMR Cloud API 文档（认证/提交/轮询/下载/上传/模型表/参数/400） | `https://open-design.ai/help/cloud-api/` 的 “Generate and edit images” 段（`documented（官方文档）`，2026-12-11 读取） |
| 原生 AMR expanded schema / 17 总条目（15 native + 2 absence）/ peer verdict | `/home/vgpnk/Projects/worktrees/ytchan-gen-recon/catalog/generation.json`（`environment_observed（peer artifact）`；本 agent 未复现 live 探测） |
| 原生 AMR live 202/poll/download 与 reference upload 证据 | `/home/vgpnk/Projects/worktrees/ytchan-gen-recon/research/opendesign/wire.md`（by another lane；其标注 `empirically_tested`，本 agent 未复现） |
| 本地 Vela 0.1.8/CLI flags | `environment_observed`：`vela --version`、`vela image gen|edit|get --help`、`vela media models --help` |
| 测试断言 | `apps/daemon/tests/media/{nanobanana,openai-compatible-providers,senseaudio-image,aihubmix,vela}.test.ts`、`tests/media/image-generation-retry.test.ts`、`tests/media-generate-multi-image.test.ts`、`tests/media/models.test.ts` |

---

## 9. 未做与限制

- **未调用 AMR/OpenDesign API，也未运行 `vela media models --json`**（会触网/依赖登录态）。`§7.2` 的 native AMR 流程依据官方文档和 peer 产物；peer `research/opendesign/wire.md` 的 live 202/poll/download/upload 证据是**另一个 lane 的实测**，本报告没有复现，不能算本 agent 的 `empirically_tested`。
- 未运行任何 provider 请求；`§2-§5` 的“成功响应”是 daemon renderer 的解析契约，不是实测返回。
- 未验证 `vela 0.1.8` 的 JSON 字段是否与源码解析器完全一致；只验证了命令/flag 存在。若真实 CLI 输出不同，以 `vela.ts:513-528` 的解析器要求为准。
- 未验证 native AMR 的 `PUT upload_url` 签名 header、签名 URL 有效期、图像任务 429/并发上限；官方文档只写了主流程和 `400 invalid_request`。
- 未验证官方文档 prose 与 live `input_schema` 的冲突项（尤其 `gpt-image-2.6-*` 的 quality 枚举/default）；报告保留冲突，不替读者选边。后端的正确做法是启动时读 `?expand=schema` 并显式传值。
- 未展开 `assertAndFetchExternalAsset` 的 SSRF 实现细节；只确认调用点（`media/index.ts:3215-3223`、`3297-3299`）。
- 未验证 OpenAI 官方 `/images/edits` 的 multipart 形状；仓库只实现了 custom 网关的 JSON `images` 形状。
- 未验证 gpt-image 尺寸 `1792x1024/1408x1056` 在 gpt-image-1 上是否 400；源码内部注释与 `openaiSizeFor` 已互相矛盾，需单独实测或按账号模型选择尺寸。
- 未提交、未修改 open-design；只写了本文件（`research/opendesign/image-wire.md`）。工作树中 `catalog/generation.json`、`research/opendesign/wire.md` 等是其它 lane 的产物，本报告只读引用。
