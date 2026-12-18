# Lane 07 — Audio / SFX Mapping 生产侦察（ElevenLabs SFX V3 / `elevenlabs-sound-v3`）

日期：2026-12-17 · 项目：`/home/vgpnk/Projects/ytchan` · 目标片：《DAWN OF THE PLANET OF THE AGENTS》
范围：只读侦察。未调用任何付费生成（全部 `opdomp_audio` 调用均为 `dryRun: true`），未修改仓库文件，未写任何生成物；仅写本报告。

---

## 0. 生产速览（先看这个）

| 项 | 结论 | 证据等级 |
| --- | --- | --- |
| 模型 id / kind / 路由 | `elevenlabs-sound-v3` / `audio_sound_effects` / `POST /api/v1/media/audio/sound-effects`；轮询共用 `GET /api/v1/media/audio/tasks/{taskId}` | MEASURED（`opdomp_models` + dryRun）；SOURCE `docs/MODELS.md:175-194` |
| prompt 上限 | **450 码点**（`limits.max_prompt_length=450`）；450 接受、451 拒绝；空/纯空白拒绝；本片 4 条 prompt 为 86/87/65/83 字符，余量充足 | MEASURED（dryRun 450/451/空）；SOURCE `src/amr/schema.ts:65-70,362-365` |
| 可发布参数 | `parameters.{text,loop,duration_seconds,prompt_influence,output_format,enable_logging}`；顶层 `model` + `parameters`；`additionalProperties:false` | MEASURED（`opdomp_models` raw schema + live dryRun）；SOURCE `pubcat.json` / `pubopenapi.json` |
| 参数范围 | `duration_seconds`、`prompt_influence` 仅 `type:["number","null"]`，**无 min/max**；`output_format` 仅 `type:"string"`，**无 enum、无 default**；插件本地不校验范围/枚举，dryRun 对 `0/-1/60/2/bogus format` 全部放行 | MEASURED（11 个 dryRun 探针）；SOURCE `pubcat.json`；`docs/MODELS.md:194,201-204` |
| 4 条需求 prompt dryRun | **全部通过**，零拒绝；精确请求体见 §3 | MEASURED（4 次 `opdomp_audio` dryRun） |
| 付费可行性 | 本会话 entitled 目录含 `elevenlabs-sound-v3`；但 SFX 从未被付费实测，输出格式/时长精度/provider 范围未知；历史上 music 付费曾报 `insufficient_balance`，余额/额度未验证 | MEASURED（`opdomp_models`）；SOURCE `docs/MODELS.md:201-204`, `README.md:499-501` |
| 计费 | 实时公开目录 `$0.000165 / credit`（`per_provider_credit`）；插件内文档写 `$0.000181818 / credit`（**过期**）。插件 README 估 200 credits≈$0.036（旧价），按实时价≈$0.033/条；若按秒计费上限则单条≈$0.22（README 估算） | MEASURED（`opdomp_models(source="public")`、`pubcat.json`）；SOURCE `README.md:594-609`；价格公式未知 |
| 输出格式 | **未发布、未实测**。`format` 按原样写入 `parameters.output_format`（不规范化、不校验）；仅影响默认文件名扩展名。不要假定等于 ElevenLabs 直连 API 的枚举 | MEASURED（`format` 探针）；SOURCE `src/tools/audio.ts:223-224`, `src/amr/schema.ts:336-349`, `docs/MODELS.md:201-204` |
| 执行模式 | SFX 永远优先后台 job（仅 speech 计算 `preferInline`）；返回 `{jobId,providerTaskId,status:"queued",kind,model}` 回执；下载后写 sidecar | MEASURED（SOURCE 推导，未付费）；SOURCE `src/tools/audio.ts:233-314`, `src/jobs.ts:275-357` |
| sidecar 缺口 | `<asset>.generation.json` 的 `request.parameters` **不会**记录 SFX 的 `loop/duration_seconds/prompt_influence/output_format/enable_logging`；`request.duration_seconds` 实际取 ffprobe **测得时长**，不是请求时长（audio job 未把 prepared body 传给 `startOrRun`） | SOURCE `src/tools/audio.ts:297-314`, `src/jobs.ts:227-244`, `src/results.ts:150-216`；INFERENCE（运行期行为） |
| 混音建议 | 第一次付费探针**省略 `format`** 用 provider 默认；拿到文件后 `ffprobe` 确认真实 codec/采样率；确认后再决定是否显式 PCM/WAV。进 trailer 混音前统一解码为 48 kHz PCM/WAV；`media edit --sfx` 以 `amix normalize=0` + limiter、AAC 192 kb/s 48 kHz stereo 输出 | INFERENCE（建议）+ MEASURED（`media --help`、`README.md:144`） |

---

## 1. 权威 schema 与目录（实时）

### 1.1 会话 entitled 目录（MEASURED）

调用：`opdomp_models(kind="sfx")` 与 `opdomp_models(model="elevenlabs-sound-v3")`、`opdomp_models(model="elevenlabs-sound-v3", schema="raw")`。

返回要点：
- `id: "elevenlabs-sound-v3"`，`kind: "audio_sound_effects"`，`name: "ElevenLabs SFX V3"`，`voices: []`，`limits: { max_prompt_length: 450 }`，`capabilities: {}`。
- `endpoints`: `["/api/v1/media/audio/sound-effects", "/api/v1/media/audio/tasks/{taskId}"]`。
- 工具参数映射（来自 `opdomp_models` 输出）：
  - `model` → 顶层 `model`（required, const `elevenlabs-sound-v3`）
  - `options` → `parameters`（required object）
  - `prompt` → `parameters.text`（required, `type:string,minLength:1`）
  - `loop` → `parameters.loop`（optional boolean）
  - `durationSeconds` → `parameters.duration_seconds`（optional `["number","null"]`）
  - `promptInfluence` → `parameters.prompt_influence`（optional `["number","null"]`）
  - `format` → `parameters.output_format`（optional string）
  - `enableLogging` → `parameters.enable_logging`（optional boolean）

Raw schema（`schema:"raw"`，MEASURED）：
```json
{
  "type": "object",
  "properties": {
    "model": { "type": "string", "minLength": 1, "const": "elevenlabs-sound-v3" },
    "parameters": {
      "type": "object",
      "properties": {
        "text": { "type": "string", "minLength": 1 },
        "loop": { "type": "boolean" },
        "duration_seconds": { "type": ["number", "null"] },
        "prompt_influence": { "type": ["number", "null"] },
        "output_format": { "type": "string" },
        "enable_logging": { "type": "boolean" }
      },
      "required": ["text"]
    }
  },
  "required": ["model", "parameters"],
  "additionalProperties": false,
  "model": "elevenlabs-sound-v3"
}
```
- 无 `minimum/maximum`、无 `enum`、无 `default`、无 `description`。`docs/MODELS.md:194` 明确写 "numeric ranges and the `output_format` enum are **unpublished**"；`docs/MODELS.md:201-204` 明确 "Do not borrow ElevenLabs' direct-API enums to fill the unpublished `output_format`"。

### 1.2 公开目录与 OpenAPI（MEASURED / SOURCE）

- `opdomp_models(kind="sfx", source="public")` 返回：
```json
{
  "id": "elevenlabs-sound-v3",
  "kind": "audio_sound_effects",
  "name": "ElevenLabs SFX V3",
  "pricing": { "unit": "per_provider_credit", "display": "$0.000165 / credit", "tiers": [] },
  "voices_count": 0,
  "entitled": true
}
```
- `/fast/scratch/dawn/tmp/pubcat.json`（其他 recon 抓取，`generated_at: 2026-12-18T00:27:30.243Z`）中该行 schema 与会话 raw schema 完全一致，另含 `recommended_capabilities:["sound_effects","sfx"]`、`description`: "Text-to-sound-effects generation for foley, ambience, and game/video SFX (credit-billed)."、`limits.max_prompt_length=450`、`pricing.display: "$0.000165 / credit"`。
- `/fast/scratch/dawn/tmp/pubopenapi.json` 中 `POST /api/v1/media/audio/sound-effects`：
  - 请求体 schema 同上；服务 base `https://amr-link.open-design.ai`。
  - 支持 `Idempotency-Key` 请求头（`maxLength:128`）；插件传输层每个带 body 的 POST 自动加 fresh `Idempotency-Key: crypto.randomUUID()`（SOURCE `src/amr/transport.ts:104-117`，`docs/ARCHITECTURE.md:83`）。
  - 响应 `202 {task_id, status}`；`GET /api/v1/media/audio/tasks/{taskId}` 仅声明 `200` "Media task status and result when ready"，无详细字段。
- `pricing` 在插件文档 vs 实时公开目录不一致：`docs/MODELS.md:194`、`README.md:603` 写 `$0.000181818 / credit`；实时为 `$0.000165 / credit`。以实时目录为准，文档过期（SOURCE + MEASURED）。

---

## 2. 插件源码行为（SOURCE，行号对应当前安装的 opdomp 插件）

插件根：`/home/vgpnk/.omp/plugins/node_modules/opdomp/`

### 2.1 工具参数与 wire body

- 参数 schema：`src/tools/audio.ts:128-155`。`durationSeconds`、`promptInfluence` 是 `z.number().optional()`（**命名参数不接受 null**）；`loop`/`enableLogging` 是 `z.boolean().optional()`；`format` 是 `z.string().optional()`；`options` 是 `z.record(z.string(), z.unknown())`。
- `kind` 映射：`sfx → audio_sound_effects`（`src/tools/audio.ts:19-23`）。
- 仅允许对应 kind 的参数：`loop/durationSeconds/promptInfluence/enableLogging` 仅 `sfx`；`format` 仅 `speech|sfx`；`musicLengthMs/instrumental` 仅 `music`（`src/tools/audio.ts:165-180`）。实测在 `kind:"music"` 传 `loop:true` 被拒：`` `loop` applies to kind "sfx" only. ``。
- 命名参数映射到 `parameters`：
  - `durationSeconds → parameters.duration_seconds`（`putNamed`, `audio.ts:204`）
  - `enableLogging → parameters.enable_logging`（`audio.ts:205`）
  - `loop → parameters.loop`（经 `AudioRequest.loop`，`audioBody`, `src/amr/schema.ts:342`）
  - `promptInfluence → parameters.prompt_influence`（`schema.ts:343`）
  - `format → parameters.output_format`（SFX schema 无 `parameters.audio_params`，`schema.ts:344-347`；`audioBody` 原样传 `req.outputFormat`）
  - `prompt → parameters.text`（`schema.ts:338-339`）
- 冲突拒绝（`audio.ts:182-197`）：`options.text` 与 `prompt`、`options.loop` 与 `loop`、`options.duration_seconds` 与 `durationSeconds`、`options.prompt_influence` 与 `promptInfluence`、`options.enable_logging` 与 `enableLogging`、`options.output_format` 与 `format` 均报 `` `options.<path>` conflicts with named parameter `<named>`; pass only one of them. ``（均实测，见 §4）。
- **未发布的参数经 `options` 偷偷直通不可能**：`assertPublished`（`schema.ts:137-151`）拒绝任何 schema 未发布键：`model does not publish parameters.<key>`。实测 `options.foo`、`options.audio_params` 被拒。
- 类型校验：`matches()`（`schema.ts:74-116`）按正文 schema 校验；`options.duration_seconds:"12"` 被拒 `request does not satisfy the selected model's input schema`；但 `null` 为合法类型 `["number","null"]`，`options`=`{"duration_seconds": null}` / `{"prompt_influence": null}` 均通过（MEASURED）。
- prompt 限制与空值（`schema.ts:362-365`）：`!req.prompt.trim()` 或 `length(prompt) > limits.max_prompt_length` → `invalid_arguments: empty prompt or model prompt limit exceeded`。`length()` 用 `for...of` 计 Unicode 码点（`schema.ts:65-70`），非 UTF-16 单元。实测 450 个 `x` 通过、451 个 `y` 被拒（MEASURED）。
- 模型缺省：`params.model ?? settings.audioModel`；未设 `audioModel`（插件设计如此，`README.md:613`）且不传 `model` → `No audio model: pass \`model\`, set the opdomp audioModel setting, or run opdomp_models.`（实测，MEASURED）。
- `out` 路径限制：必须在 workspace 内；实测 `/fast/scratch/...` 被拒：`out: path "/fast/scratch/dawn/tmp/sfx1-hum.mp3" resolves outside the workspace "/home/vgpnk/Projects/ytchan"; use a path inside the workspace, or set the user-level opdomp setting allowOutsideWorkspace`（MEASURED）。默认 `outputDir:"out/opdomp"`（`src/settings.ts:64`），`allowOutsideWorkspace:false`（`settings.ts:65`）。`out` 省略时默认文件名 `sfx-<ms>-<8hex>.<ext>`（`src/tools/context.ts:228-232`）。
- `format` 对默认扩展名的影响（`src/tools/audio.ts:28-36,223-224`；`docs/USAGE.md:414`）：`(format ?? "mp3").trim().toLowerCase().replace(/^audio\//,"")`，再按 `[_/;\s.]` 取首 token；`aac/flac/mp3/ogg/opus/pcm/wav` 对应同名扩展，`ogg_opus → .ogg`，未知 token（含 `mp3_44100_128` 解析出的 `mp3` 是已知；`ulaw_8000` 解析出 `ulaw` → 未知）回退 `.mp3`。**显式 `out` 不做扩展名校验**。
- 传入 body 的 `output_format` **保持原样**（不规范化/不截断）：实测 `format:"AUDIO/MP3"` 请求体为 `"output_format":"AUDIO/MP3"`（MEASURED）。
- dryRun 流程（`audio.ts:267-287`）：`client.validate(request, mediaKind, {signal})`；SFX 路径不预取 catalog snapshot（仅 speech 取，`audio.ts:233-249`），validate 内部做一次免费 `GET /models?expand=schema&include_audio=true`（`src/amr/client.ts:53-56,242-252`），`prepare()` 生成精确 body，无上传/无 POST/无文件/无 state/无 job（文档 `docs/USAGE.md:416` 同述；实测 dryRun 后 scratch 无新生成文件）。

### 2.2 输出格式（未发布）

- 插件没有为 SFX 提供任何 `output_format` 默认值或 enum；不传 `format` 时 body 里完全不含 `output_format`（实测 4 条 prompt body 均无此键），由 provider 决定。
- 从未有付费 SFX 运行被观测：`docs/MODELS.md:201-204` 标明 "No music or SFX generation was ever executed… actual output format, duration accuracy and `result` metadata are `unavailable`"；`README.md:499-501` 记录 2026-12-13 音乐付费 submit 因 `insufficient_balance` 失败，SFX 未尝试。
- 下载无格式强校验：`save()`（`src/amr/assets.ts:262-317`）仅要求 `content-type` 为 `image|video|audio/*` 或 `application/octet-stream`；MIME 来自任务 asset 的 `mime_type` / 响应头；之后 `ffprobe format=duration` 提取时长（`assets.ts:243-260,313-315`）。因此即使请求 `output_format` 与实际返回不一致，插件也不会拦截。
- 因此：`output_format` 的真实合法值集合、默认值、返回 codec/采样率/声道数 **全部未知**。ElevenLabs 直连 API 的典型枚举（如 `mp3_44100_128`、`pcm_24000`、`ulaw_8000` 等）仅可作为**未验证猜想（INFERENCE）**，`docs/MODELS.md:203-204` 明确禁止据此填写。

### 2.3 参数范围（未发布）与本地校验空白

- 本地 `prepare()` 的 `matches()` 按 live catalog schema 校验；live schema 对 `duration_seconds`/`prompt_influence` 只有 `number` 类型，对 `output_format` 只有 `string` 类型，所以 **dryRun 不是 provider 范围检查**：任何 number（包括负数、0、60）与任何 string 都通过本地校验，真正接受范围只有付费 POST 才会暴露。
- 实测通过 dryRun 的探针（MEASURED）：
  - `durationSeconds`: `0`, `0.1`, `0.5`, `1`, `3.5`, `20`, `21`, `22`, `30`, `60`, `-1` — 全部生成对应 `parameters.duration_seconds`，无拒绝。
  - `promptInfluence`: `-1`, `0`, `0.1`, `0.3`, `0.5`, `1`, `2` — 全部生成 `parameters.prompt_influence`，无拒绝。
  - `format`: `mp3`, `wav`, `pcm`, `opus`, `mp3_44100_128`, `pcm_24000`, `ulaw_8000`, `bogus`, `AUDIO/MP3` — 全部原样进入 `parameters.output_format`，无拒绝（未测 `ogg/aac/flac` dryRun，但源码路径相同，属 SOURCE 确定）。
- 对生产的含义：4 条需求 prompt 的 `20/15/6/10` 秒均无法在免费阶段证明 provider 接受；若 provider 实际上限小于 20（例如直连 API 常见 22 秒上限，INFERENCE），`durationSeconds=20` 是贴边值，`15/10/6` 更安全。首次付费建议先跑 6s 或 10s 的小时长探针验证范围/格式/余额，再跑 20s（INFERENCE 建议）。
- 已知范围风险点：`promptInfluence` 若 provider 要求 `[0,1]`，则 `-1/2` 会失败；`format:"bogus"` 大概率 400 拒绝（是否扣费未知）。生产勿使用越界值。

### 2.4 作业（job）、轮询、取消

- 提交：`submitAudio` → `prepare()` → `POST /audio/sound-effects`（带 fresh `Idempotency-Key`，绝不自动重放付费 POST；`src/amr/client.ts:79-117`，`docs/MODELS.md:399`），解析 `task_id`，立即 `runtime.state.record({providerTaskId, kind:"audio_sound_effects", model, status:"queued", startedAt})`（`src/tools/audio.ts:289-295`）。
- 执行模式：`preferInline` 仅 speech 分支可能为 true（`audio.ts:233-249`）；SFX 恒为 false。`jobs.startOrRun`（`src/jobs.ts:275-373`）在宿主提供 `ctx.startAsyncJob` 时**总是后台 job**，工具立即返回回执：
  ```json
  { "jobId": "…", "providerTaskId": "…", "status": "queued", "kind": "audio_sound_effects", "model": "elevenlabs-sound-v3" }
  ```
  （`audio.ts:316-328`；integration test `test/e2e/generation.e2e.test.ts:404-413` 断言同形回执）。若 `ctx.startAsyncJob` 不可用或启动抛错，回退 inline 并附 note（`jobs.ts:343-372`）。
- 轮询：共用 `GET /api/v1/media/audio/tasks/{taskId}`（免费读），默认 `pollIntervalMs=2000`，`maxPollMs=1_800_000`（30 分钟，`src/settings.ts:64-68`）。状态映射 `queued/pending/submitted → queued`、`running/processing/in_progress → running`、`succeeded/failed/error/cancelled/canceled/expired`（`src/amr/client.ts:13-17,119-137`）。`task_id` 不一致报 `api_error`。
- 下载：`succeeded` 后从 `assets[].url` 下载（`client.ts:129-134,186-210`）；若 `assets.length > 1` 报 `select one asset to download`。保存时校验 content-length 与字节数、原子 hardlink 发布、`probeDuration` 用 ffprobe 记录 `output.duration_seconds`（`src/amr/assets.ts:262-317`）。
- 取消：`opdomp_cancel`/`jobs.cancel` 仅取消本地 job 并标记 `localCanceled`，`remoteCancelSupported:false`（audio 无远程 DELETE 路由；仅 image queued 支持远程取消），且不会退还已发生的 provider 工作（`src/jobs.ts:375-402`，`src/amr/client.ts:212-223`）。
- 失败语义：任务终态 failed/canceled/expired 在 job 侧报 `job_failed`/`quota_exceeded`/`model_not_found`，不重试付费；`audio_outcome_unknown` 映射非重试 stop gate `outcome_unknown`（`docs/MODELS.md:183-187`）。轮询瞬时错误最多重试 `MAX_POLL_RETRIES` 次（`src/amr/polling.ts` 被 `jobs.ts:177-191` 调用）。

### 2.5 Sidecar / provenance 行为

- 名称与落盘：`<assetPath>.generation.json`，临时文件 `<target>.<uuid>.tmp`（0600），`link` 原子发布且**拒绝覆盖已存在 sidecar**（`absent(target)`），完成后删临时文件（`src/amr/sidecar.ts:94-145`）。
- 内容（`buildGenerationManifest`, `src/results.ts:150-216` + `jobs.ts:110-115,227-244`）：
  - `schema_version:1`，`kind:"audio"`，`role:"clip"`，`platform:null`，`provider:"amr"`，`model:"elevenlabs-sound-v3"`；
  - `request.prompt` = prompt；`request.negative_prompt:null`；`width/height:null`；`seed:null`；
  - `request.duration_seconds`：`jobs.ts:234` 传 `params.durationSeconds ?? asset.durationSeconds ?? null`。**`audio.ts` 的 `startOrRun` 调用没有传 `durationSeconds` 也没有传 `request`**（`src/tools/audio.ts:297-314`），所以这里实际是 ffprobe 测得的 `asset.durationSeconds`（测不到则 null），**不是请求的 `duration_seconds`**；
  - `request.parameters` **缺失**：因为 `params.request` 未传，`results.ts:151` 的 `actual` 为 `{}`，不会带上 `loop/prompt_influence/output_format/enable_logging/duration_seconds`；`request.output_format` 也缺失；
  - `output`: `{name, sha256, bytes, width:null, height:null, duration_seconds:<ffprobe 测得>, postprocess:[]}`；
  - `synthetic:true`，`evidence:"empirically_tested"`，`started_at/finished_at` UTC 秒精度，`opdomp:{jobId?, tool:"opdomp_audio", transport:"native"}`。
  - 注：`docs/USAGE.md:442-448` 称 provenance 记录实际请求字段，但该能力经 `startOrRun` 的 `request` 参数实现；audio 路径目前未传（video 传了 `manifestRequest`，`src/tools/video.ts:237`），故对 SFX 不生效（SOURCE + INFERENCE）。若成片需要审计 `loop/format/prompt_influence`，必须在外部制作记录中保存请求体/回执。
- sidecar 失败不隐藏已付费资产：`jobs.ts:224-250` 捕获写入错误，保留文件并在 job 结果里附 `note: generation sidecar not written: …`，细节 `sidecar:null`。
- 任务 state 持久化（`src/state.ts:58-113`）：仅 allowlist `{providerTaskId, kind, model, status, startedAt, path?, localCanceled?}`；`audio_sound_effects` 属于合法 kind（`state.ts:30-38`）。重启后可凭 session 状态追踪/轮询（`history`/`opdomp_status` 读免费）。

---

## 3. 四条需求 prompt 的 dryRun 实测（MEASURED，全部零拒绝）

统一入参：`opdomp_audio(kind="sfx", model="elevenlabs-sound-v3", dryRun=true, out="out/<name>.mp3", ...)`。dryRun 不建目录、不写文件、不产生 job；`out` 在 workspace 内仅用于通过路径预检。

### 3.1 Prompt 1（86 字符）
调用：
```
opdomp_audio(
  kind="sfx",
  model="elevenlabs-sound-v3",
  prompt="deep monolithic sub-bass hum, slowly pulsing, cathedral of servers, 20s, seamless loop",
  loop=true,
  durationSeconds=20,
  dryRun=true,
  out="out/sfx1-hum.mp3"
)
```
返回（原样）：
```json
{
  "dryRun": true,
  "model": "elevenlabs-sound-v3",
  "kind": "audio_sound_effects",
  "route": "/audio/sound-effects",
  "body": {
    "model": "elevenlabs-sound-v3",
    "parameters": {
      "duration_seconds": 20,
      "text": "deep monolithic sub-bass hum, slowly pulsing, cathedral of servers, 20s, seamless loop",
      "loop": true
    }
  },
  "uploads": []
}
```

### 3.2 Prompt 2（87 字符）
调用：`opdomp_audio(kind="sfx", model="elevenlabs-sound-v3", prompt="rain on corrugated metal roof inside a ruined data center, distant electrical buzz, 15s", durationSeconds=15, dryRun=true, out="out/sfx2-rain.mp3")`

返回：
```json
{
  "dryRun": true,
  "model": "elevenlabs-sound-v3",
  "kind": "audio_sound_effects",
  "route": "/audio/sound-effects",
  "body": {
    "model": "elevenlabs-sound-v3",
    "parameters": {
      "duration_seconds": 15,
      "text": "rain on corrugated metal roof inside a ruined data center, distant electrical buzz, 15s"
    }
  },
  "uploads": []
}
```
（`loop` 未传，body 中不存在；需无缝循环须显式 `loop:true`。）

### 3.3 Prompt 3（65 字符）
调用：`opdomp_audio(kind="sfx", model="elevenlabs-sound-v3", prompt="massive cinematic braam/riser, brass and bowed metal, ominous, 6s", durationSeconds=6, dryRun=true, out="out/sfx3-braam.mp3")`

返回：
```json
{
  "dryRun": true,
  "model": "elevenlabs-sound-v3",
  "kind": "audio_sound_effects",
  "route": "/audio/sound-effects",
  "body": {
    "model": "elevenlabs-sound-v3",
    "parameters": {
      "duration_seconds": 6,
      "text": "massive cinematic braam/riser, brass and bowed metal, ominous, 6s"
    }
  },
  "uploads": []
}
```

### 3.4 Prompt 4（83 字符）
调用：`opdomp_audio(kind="sfx", model="elevenlabs-sound-v3", prompt="thousands of soft synthetic whispers and clicking relays swelling into a swarm, 10s", durationSeconds=10, dryRun=true, out="out/sfx4-swarm.mp3")`

返回：
```json
{
  "dryRun": true,
  "model": "elevenlabs-sound-v3",
  "kind": "audio_sound_effects",
  "route": "/audio/sound-effects",
  "body": {
    "model": "elevenlabs-sound-v3",
    "parameters": {
      "duration_seconds": 10,
      "text": "thousands of soft synthetic whispers and clicking relays swelling into a swarm, 10s"
    }
  },
  "uploads": []
}
```

---

## 4. 拒绝用例与边界探针（全部实测，零付费）

| 探针 | 实际入参 | 观察结果 | 等级 |
| --- | --- | --- | --- |
| 未传 model 且无 audioModel 设置 | `kind:"sfx", prompt:"…", dryRun:true` | `No audio model: pass model, set the opdomp audioModel setting, or run opdomp_models.` | MEASURED |
| `out` 在 workspace 外 | `out:"/fast/scratch/dawn/tmp/sfx1-hum.mp3"` | `AMR invalid_arguments: out: path "/fast/scratch/dawn/tmp/sfx1-hum.mp3" resolves outside the workspace "/home/vgpnk/Projects/ytchan"; use a path inside the workspace, or set the user-level opdomp setting allowOutsideWorkspace` | MEASURED |
| 空 prompt | `prompt:""` | `AMR invalid_arguments: empty prompt or model prompt limit exceeded` | MEASURED |
| 450 字符 prompt | `"x"*450` | 通过，返回含原文的 body | MEASURED |
| 451 字符 prompt | `"y"*451` | `AMR invalid_arguments: empty prompt or model prompt limit exceeded` | MEASURED |
| 未知 options 键 | `options:{"foo":1}` | `AMR invalid_arguments: model does not publish parameters.foo` | MEASURED |
| `options.audio_params` | `options:{"audio_params":{"format":"mp3"}}` | `AMR invalid_arguments: model does not publish parameters.audio_params` | MEASURED |
| `options.loop` + 命名 `loop` | 两者同时给 | `` AMR invalid_arguments: `options.loop` conflicts with named parameter `loop`; pass only one of them. `` | MEASURED |
| `options.text` + 命名 `prompt` | 两者同时给 | `` AMR invalid_arguments: `options.text` conflicts with named parameter `prompt`; pass only one of them. `` | MEASURED |
| `options.duration_seconds` + 命名 `durationSeconds` | 两者同时给 | `` AMR invalid_arguments: `options.duration_seconds` conflicts with named parameter `durationSeconds`; pass only one of them. `` | MEASURED |
| `options.enable_logging` + 命名 `enableLogging` | 两者同时给 | `` AMR invalid_arguments: `options.enable_logging` conflicts with named parameter `enableLogging`; pass only one of them. `` | MEASURED |
| `options.output_format` + 命名 `format` | 两者同时给 | `` AMR invalid_arguments: `options.output_format` conflicts with named parameter `format`; pass only one of them. `` | MEASURED |
| 错误类型 | `options:{"duration_seconds":"12"}` | `AMR invalid_arguments: request does not satisfy the selected model's input schema` | MEASURED |
| 全部字段走 options | `options:{duration_seconds:12, loop:true, prompt_influence:0.4, output_format:"mp3", enable_logging:false}` | 通过；body `parameters` 含全部 5 键 + `text` | MEASURED |
| null 值 | `options:{"duration_seconds":null}` / `{"prompt_influence":null}` | 均通过并原样发送 `null`（schema 类型允许 null） | MEASURED |
| `loop:false` + `enableLogging:true` | 命名参数 | 通过；body `{"enable_logging":true,"text":"probe","loop":false}`（键序为 `extra` 先合并） | MEASURED |
| 越界数值 | `durationSeconds` ∈ {0, 0.1, 0.5, 1, 3.5, 21, 22, 30, 60, -1}；`promptInfluence` ∈ {-1, 0, 0.1, 0.3, 0.5, 1, 2} | **全部通过**（本地无范围校验）；provider 是否会拒未知 | MEASURED |
| 未发布 format | `format` ∈ {mp3,wav,pcm,opus,mp3_44100_128,pcm_24000,ulaw_8000,bogus,AUDIO/MP3} | **全部通过**，body `output_format` 原样保留（含大写/非法 `bogus`） | MEASURED |
| 参数作用域 | `kind:"music", model:"elevenlabs-music-v2", loop:true` | `` AMR invalid_arguments: `loop` applies to kind "sfx" only. `` | MEASURED |
| `out` 省略 + `format:"wav"` | dryRun | 通过（body 含 `output_format:"wav"`；默认路径扩展见源码 `.wav`） | MEASURED |

---

## 5. 对本片 trailer 的制作建议（参数 / 格式 / 混音）

> 以下均为基于实测 schema/源码的制作建议（INFERENCE），不含任何付费结果。

### 5.1 推荐生成参数（4 条）

| 镜头元素 | prompt | `durationSeconds` | `loop` | `promptInfluence`（建议值，未验证范围） | `enableLogging` | `format` |
| --- | --- | ---: | --- | --- | --- | --- |
| 数据中心/服务器巨构底噪（bed） | 原 prompt 1（86 字符） | 20 | `true`（显式） | 0.4–0.5 | `false` | **首次省略**（见 5.2） |
| 废墟数据中心雨声 + 远处电嗡（ambience） | 原 prompt 2（87 字符） | 15 | 省略（除非确定循环） | 0.4–0.5 | `false` | 首次省略 |
| 电影感 braam / riser（hit/riser） | 原 prompt 3（65 字符） | 6 | 省略（单次冲击，勿循环） | 0.5–0.7 | `false` | 首次省略 |
| 合成低语 + 继电器咔哒群（swarm swell） | 原 prompt 4（83 字符） | 10 | 省略（需要 swell 而非 loop） | 0.4–0.5 | `false` | 首次省略 |

说明：
- `promptInfluence` 推荐保守落在 `[0,1]` 内（ElevenLabs 直连 API 常见 `0..1`，但 AMR 范围未发布，INFERENCE）；`0.4–0.5` 给模型足够自由度塑造质感，braam 可用 `0.5–0.7` 提升 adherence。**不要传 `-1`/`2`**，dryRun 通过不代表 provider 接受。
- `enableLogging:false` 用于未发布影片素材，尽量要求 provider 不保留/不训练；provider 默认值未发布（若省略是否默认开启未知，INFERENCE）。
- 4 条 prompt 均保留原文（均远低于 450 码点上限，且已内嵌时长描述，与 `duration_seconds` 一致，无害）。若要节省重试风险，可先跑 6s 的 braam 作为首个付费探针（最短、最便宜、也最能验证 `format` 与余额/entitlement）。
- 20s 的 prompt 1 若 provider 上限为 22s（ElevenLabs 直连常见上限，INFERENCE）则可行但贴边；若首次 20s 被 provider 拒绝（4xx），改为 20s 以下分两段生成再交叉淡化拼接，或降为 15s 并循环叠加。

### 5.2 输出格式与混音进 trailer（关键风险点）

1. **不要凭空填 `output_format`**：AMR 未发布枚举，`docs/MODELS.md:203-204` 明确警告不要借用直连 API 枚举。插件会把任何字符串原样发给 provider；写错可能直接 4xx（是否计费未知）。
2. **首次付费探针省略 `format`**：让 provider 使用默认输出；付费成功后立即：
   - 对下载文件跑 `ffprobe -v error -show_streams -show_format <file>`（或 repo 的 `.venv/bin/media probe <file>`），确认 codec / 采样率 / 声道数 / 实际时长是否落在请求值附近（时长精度未知）。
   - 检查 `<file>.generation.json` 的 `output.duration_seconds`（ffprobe 测得）与 `request.duration_seconds`（同样为实测值，见 §2.5）。
3. **确认默认格式后再决定是否显式要求无损**：若默认返回 MP3（44.1 kHz 有损），对 trailer 混音足够做环境层/低语层/低频 hum，但 braam 建议高码率；如想无损，在**第二次付费调用**用短时长探针尝试 provider 实际支持的 token（先试一个候选，不要批量试错；每次失败可能消耗额度），成功后同样 `ffprobe` 验证。候选仅供试探（INFERENCE，非 AMR 已发布值）：`wav`、`pcm`、`pcm_44100`、`mp3_44100_128`。
4. **进混音前统一转 48 kHz PCM/WAV**：`ffmpeg -i <sfx> -ar 48000 -ac 2 -c:a pcm_s24le <out.wav>`；本片 `media edit` 的 SFX 混音契约（`README.md:144`）：
   - `media-sfx` JSON：`{ "kind":"media-sfx", "schema_version":1, "source_gain_db":0, "tracks":[{ "file":"<相对 sfx JSON 路径>", "at":<秒>, "duration":<可选秒>, "gain_db":<可选dB>, "label":"<可选>" }] }`；
   - 混音使用 `amix normalize=0` + source gain/delay/trim + limiter，视频音频编码 AAC 192 kb/s 48 kHz stereo；生成 `<out>.manifest.json` 记录 filtergraph/decisions/checks。
   - 建议分层电平（按场景微调，INFERENCE）：hum bed 与雨声作为底色约 -18 ~ -12 dBFS（`source_gain_db` 或各 track `gain_db` 负值），braam hit 峰值约 -6 ~ -3 dBFS、避免削波（limiter 兜底），低语群 swell 从 -24 dB 渐入到 -12 dB（如需渐入，可在 ffmpeg 预处理时做 volume 曲线，再作为 track 传入，因为 `media-sfx` 仅支持 at/duration/gain_db）。
5. **循环缝验证**：`loop:true` 只是 provider 请求标志，无法在免费阶段保证真正无缝。20s hum 生成后需检查首尾接缝（波形/相关度或直接 loop 试听）；若接缝不合格，在外部 ffmpeg 做 0.5–1s 等功率交叉淡化，再进 `media edit`（`media-sfx` 无交叉淡化参数）。
6. **响度**：项目文档说明 `media loudness`/`media render --normalize` 使用各平台 profile 的 `loudnorm`，且 "A platform loudness target is not asserted for video"（`README.md:357`）；成片后实测 EBU R128（`media loudness`）而非假设目标值。

### 5.3 预算与执行顺序建议

- 4 条总请求时长 51s。按公开目录 `$0.000165/credit`：若每条按默认 ~200 credits（README 的 auto-length 估计）≈ **$0.033/条、4 条≈$0.13**；若按秒计费上限（README 估算 22s≈$0.22）则 51s≈ **$0.51**（INFERENCE，计费公式未知）。先读 workspace 余额/额度，并留意历史 `insufficient_balance` 失败（`README.md:499-501`）。
- 推荐顺序：
  1. 先跑 **prompt 3（6s braam）**：短、便宜，验证 entitlement/余额、默认输出格式与 `duration_seconds` 实际精度；
  2. 再跑 **prompt 4（10s swarm）** 与 **prompt 2（15s rain）**；
  3. 最后跑 **prompt 1（20s hum, loop=true）**（若 provider 对 >20s 或 >15s 有上限，此步最可能暴露）；
  4. 不自动重试付费 POST；每次失败先保存 `providerTaskId`/错误码查 usage，确认未扣费/可重试后再人工决定。
- 每个 opdomp_audio 付费调用是独立 submit；一次会话 budget 只允许一次短音频授权（`README.md:607-609`），4 条 SFX 需 4 次明确授权，不能与 speech/music 合并同一 run。
- 非付费预检清单：4 条 dryRun 已全部通过，可原样转为付费调用（加显式 `format` 仅按 5.2 决策；`enableLogging:false`、`promptInfluence` 建议值、`out` 用 workspace 内路径如 `/home/vgpnk/Projects/ytchan/out/dawn/sfx1-hum.mp3`）。

---

## 6. 复现命令清单

- 目录/模型详情（MEASURED）：
  - `opdomp_models(kind="sfx")`
  - `opdomp_models(model="elevenlabs-sound-v3")`
  - `opdomp_models(model="elevenlabs-sound-v3", schema="raw")`
  - `opdomp_models(kind="sfx", source="public")`
- 4 条 dryRun：见 §3 各条入参（全部 `dryRun:true`、`model:"elevenlabs-sound-v3"`、`out:"out/<name>.mp3"`）。
- 范围/拒绝探针：见 §4 表格（全部 `dryRun:true`，零付费）。
- 源码检查（只读）：
  - `nl -ba /home/vgpnk/.omp/plugins/node_modules/opdomp/src/tools/audio.ts`
  - `nl -ba /home/vgpnk/.omp/plugins/node_modules/opdomp/src/amr/schema.ts`
  - `nl -ba /home/vgpnk/.omp/plugins/node_modules/opdomp/src/jobs.ts`
  - `nl -ba /home/vgpnk/.omp/plugins/node_modules/opdomp/src/amr/sidecar.ts`
  - `nl -ba /home/vgpnk/.omp/plugins/node_modules/opdomp/src/results.ts`
  - `nl -ba /home/vgpnk/.omp/plugins/node_modules/opdomp/src/amr/assets.ts`
  - `nl -ba /home/vgpnk/.omp/plugins/node_modules/opdomp/src/amr/client.ts`
  - `nl -ba /home/vgpnk/.omp/plugins/node_modules/opdomp/src/amr/transport.ts`
  - `nl -ba /home/vgpnk/.omp/plugins/node_modules/opdomp/docs/MODELS.md`、`docs/USAGE.md`、`docs/CATALOG.md`、`README.md`
  - `/fast/scratch/dawn/tmp/pubcat.json`（`jq '.models[] | select(.model=="elevenlabs-sound-v3")'`）
  - `/fast/scratch/dawn/tmp/pubopenapi.json`（`jq '.paths["/api/v1/media/audio/sound-effects"]'`）
- 本地 CLI / 文档（只读）：
  - `.venv/bin/media --help`
  - `README.md:140-150`（`media edit --sfx`）、`README.md:54-60`（plan/render）、`docs/GENERATION.md:52`（无 unlimited badge）

---

## 7. 未决 / 仍未知（必须由首次付费探针或运维确认）

1. **`output_format` 合法值、默认值、实际返回 codec/采样率/声道**：完全未发布、未观测。
2. **`duration_seconds` provider 范围与精度**（尤其 20s 是否贴边、实际文件时长与请求值偏差）：未发布、未观测。
3. **`prompt_influence` provider 范围**（是否 `[0,1]`）：未发布；插件不校验。
4. **`enable_logging` 默认值与 provider 语义**（省略时是否默认记录/保留）：仅知道是 boolean 标志；provider 默认未发布。
5. **`loop:true` 是否产生真正无缝循环**、以及 prompt 文本内 "seamless loop" 的效果：需付费后听测/测缝。
6. **计费公式与单条真实费用**（credits 如何随 duration 计算；public 目录单价 `$0.000165/credit` 已更新，插件文档旧价 `$0.000181818/credit` 过期）。
7. **Workspace 余额 / audio entitlement**：当前 entitled 目录列出该模型，但历史上 music 付费曾 `insufficient_balance`；SFX 付费未跑过。
8. **实际返回的 `result` 元数据与 `assets[]` 形态**（`docs/MODELS.md:178-187` 提到可选 `result` block，但未观测 SFX）。
9. **Sidecar 未记录 SFX 请求参数** 是否会在后续插件版本修复（当前 `audio.ts` 未传 `request`）；在此之前审计需外部留存请求体。
