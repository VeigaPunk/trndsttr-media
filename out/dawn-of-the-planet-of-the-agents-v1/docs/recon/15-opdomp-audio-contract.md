# Lane 15 — opdomp 音频实现契约（speech / music / sfx）深度阅读 + dryRun 实测

日期：2026-12-17。范围：只读源码/文档 + 免费 `opdomp_models` / `opdomp_audio {dryRun:true}` 实测；**零付费调用、零仓库修改**。临时 ffmpeg 合成测试仅在 `/fast/scratch/dawn/tmp/` 且已删除。
源码根：`/home/vgpnk/.omp/plugins/node_modules/opdomp/`（v0.1.0，`package.json:3`）。
本会话 `opdomp_models`、`opdomp_audio` 工具**可用并已实际调用**（见下）。

证据分级：**MEASURED**（命令/dryRun 实测 + 退出码/输出）、**SOURCE**（`file:line`）、**INFERENCE**（代码推导，未经付费实测）。

---

## 0. 先看结论（生产直接可用）

1. **三条音频路由共用任务态**：提交 `POST /api/v1/media/audio/{speech|music|sound-effects}` 均返回 `202 {task_id}`（非同步二进制返回），轮询统一走 `GET /api/v1/media/audio/tasks/{taskId}`，产物在 `assets[].url`（签名 URL，客户端匿名下载）。`[SOURCE: docs/MODELS.md:175-185; src/amr/client.ts:116-133; src/amr/schema.ts:351]`
2. **语音（speech）永远内联执行，music/sfx 走后台异步 job**：`preferInline = [...prompt].length <= promptLimit`，而 `promptLimit` 就是该模型 `limits.max_prompt_length`，`prepare()` 又拒绝超长 prompt —— 所以**一切合法 speech 调用都 preferInline=true**，即使宿主支持 `ctx.startAsyncJob` 也直接在本次工具调用里同步轮询到完成（最长 `maxPollMs=1800000` ms = 30 分钟）。music/sfx 则 `preferInline=false`，宿主有 `startAsyncJob` 时立刻返回 job receipt，否则回退内联并附 note。`[SOURCE: src/tools/audio.ts:233-249, 295-341; src/jobs.ts:274-370; src/settings.ts:64-68; src/amr/polling.ts:3-16]`
3. **侧车 `<out>.generation.json` 契约对音频很"薄"**：`kind:"audio"`、**`role:"clip"`**（不是 `"audio"`），`request` 只记录 `prompt`，`duration_seconds/seed` 在 request 中恒为 `null`；用户传的 `musicLengthMs=180000`、`format`、`seed`、`voice` **都不会写入侧车**；`output.duration_seconds` 由 `ffprobe` 实测填入；`evidence` 硬编码 `"empirically_tested"`。`opdomp` 块为 `{jobId?(仅异步), tool:"opdomp_audio", transport:"native"}`。`[SOURCE: src/tools/audio.ts:295-315; src/jobs.ts:222-243; src/results.ts:149-211; src/amr/sidecar.ts:73-120; test/e2e/live.e2e.test.ts:273]`
4. **`audio_outcome_unknown` 是硬停机门**：`httpError()` 把响应体 error code `audio_outcome_unknown` 映射为 `AmrError("outcome_unknown", …, retryable=false)`，**不重放 POST、不轮换 key、不自动重提**；要求回查原 task 与 workspace 用量后再决定。`[SOURCE: src/amr/errors.ts:44-50; src/amr/auth.ts:48-50 (仅 auth_failed/402 轮换 key); test/amr/errors.test.ts:19-28; CONTRACT.md:572-575; docs/USAGE.md:205-209]`
5. **输出格式坑**：`format` 只允许 `speech`/`sfx`（music 传 `format` 直接拒）；`elevenlabs-v3` 无 `output_format` 字段，传 `format` 被拒；`elevenlabs-sound-v3` 的 `output_format` 是**无 enum 的自由 string**，任意字符串（如 `flac`、`audio/wav`）都能过 dryRun 并被原样发上线——且 `audio/wav` 前缀**不会**在 wire 上去掉，只会让默认文件名变成 `.wav`。music/v3/sfx 的真实容器**从未被实测过**（见 §7）。`[MEASURED 见 §3; SOURCE: src/tools/audio.ts:181, 230-232; src/amr/schema.ts:336-349]`
6. **不覆盖已有文件**：`out` 或其 `.generation.json` 已存在 → 在提交前就 `asset_error`（`refusing to overwrite an existing file`），不会扣费；默认 `out` 省略时生成 `outputDir/<kind>-<epochMs>-<8hex>.<ext>`（默认 `out/opdomp/`）。`[SOURCE: src/amr/assets.ts:7-38; src/tools/context.ts:228-233; src/settings.ts:64; src/amr/client.ts:79-113]`
7. **下载仅接受单 asset**：任务 `assets.length > 1` → `invalid("select one asset to download")`，音频无多产物选择。`[SOURCE: src/amr/client.ts:184-190]`
8. **跨 lane 风险提示**：lane 05 报告记录 2026-12-17 当日 `byteplus-tts-2` 与 `elevenlabs-v3` 的真实调用均因 `402 quota_exceeded` 失败（`evidence/opd-andypip-demo-2026-12-17.json`）。本条为 `[SOURCE: 05-audio-speech.md §0]`，本 lane 未发起付费验证。配额未恢复前，所有音频方案需预备 fallback（本地 TTS/替代额度）。

---

## 1. 工具入参与 wire 映射（`opdomp_audio`）

源码：`src/tools/audio.ts`（341 行）与 `src/amr/schema.ts` 的 `audioBody()`。

| 入参 | 适用范围（`requireKind` 校验） | wire 位置 | 备注 |
|---|---|---|---|
| `kind` | 必填 | 选路：`speech→/audio/speech`，`music→/audio/music`，`sfx→/audio/sound-effects`；内部 `AudioRequest.kind`：`audio_speech`/`audio_music`/`audio_sound_effects` | `[SOURCE audio.ts:19-23, 120-126]` |
| `model` | 全 | 顶层 `model` | 缺省回退设置 `audioModel`；无默认值，缺则报错 `No audio model: pass model, set the opdomp audioModel setting, or run opdomp_models.` `[SOURCE audio.ts:225-228]` |
| `prompt` | 全 | `parameters.text`（speech/sfx）或 `parameters.prompt`（music） | 覆盖 `options` 里同名键（`audioBody` 最后写入 `[input]`）；但 `options.text`/`options.prompt` 会先被 `refuseCollision` 拒绝 `[SOURCE schema.ts:339; audio.ts:184]` |
| `voice` | 仅 speech | 顶层 `voice` | 须在发布的 `voice` enum 中；缺失且 schema required → 拒绝；错误信息列出**全部**合法 id `[SOURCE audio.ts:105-115, 240-249]` |
| `sampleRate` | 仅 speech | `parameters.audio_params.sample_rate` | byteplus 枚举 `8000,16000,22050,24000,32000,44100,48000` `[MEASURED opdomp_models]` |
| `speechRate` | 仅 speech | `parameters.audio_params.speech_rate` | byteplus `-50..100` |
| `loudnessRate` | 仅 speech | `parameters.audio_params.loudness_rate` | byteplus `-50..100` |
| `languageCode` | 仅 speech | `parameters.language_code` | elevenlabs-v3：string minLength 2，无 enum |
| `seed` | 仅 speech | `parameters.seed` | elevenlabs-v3：integer ≥0；且 `prepare` 要求 schema 顶层 `properties.seed` 存在（v3 schema 未发布顶层 seed，但 `parameters.seed` 合法；dryRun 已通过）`[MEASURED §3.2]` |
| `voiceSettings.{speed,style,stability,similarityBoost,useSpeakerBoost}` | 仅 speech | `parameters.voice_settings.{speed,style,stability,similarity_boost,use_speaker_boost}` | v3 范围：speed `0.7..1.2`；style/stability/similarity_boost `0..1` `[MEASURED 1.5 被拒]` |
| `musicLengthMs` | 仅 music | `parameters.music_length_ms` | **整数**，实时 schema `minimum:10000, maximum:300000`（10s–300s）`[MEASURED opdomp_models; 301000 被拒]` |
| `instrumental` | 仅 music | `parameters.force_instrumental` | boolean |
| `loop` | 仅 sfx | `parameters.loop` | boolean |
| `durationSeconds` | 仅 sfx | `parameters.duration_seconds` | live schema `type:["number","null"]`，**无上下限** |
| `promptInfluence` | 仅 sfx | `parameters.prompt_influence` | `type:["number","null"]`，**无上下限** |
| `enableLogging` | 仅 sfx | `parameters.enable_logging` | boolean |
| `format` | 仅 speech/sfx（music 拒） | byteplus：`parameters.audio_params.format`（因 schema 有 `audio_params`）；sfx：`parameters.output_format` | 原样发送 `params.format`（`audio/wav` 也原样发）；**仅影响默认文件名扩展名**：strip `audio/` 前缀、小写、按 `[_/;\s.]` 取首 token 查表 `{aac,flac,mp3,ogg,opus,pcm,wav}`，未知回退 `.mp3`；`ogg_opus→.ogg` `[MEASURED §3; SOURCE audio.ts:230-232; schema.ts:343-346]` |
| `options` | 全 | 递归合并进 `parameters`（蛇形 provider 属性） | 与命名参数任一叶子冲突即 `invalid_arguments`；仅接受 schema 发布字段（`assertPublished` + `matches`） `[SOURCE audio.ts:183-227; schema.ts:358-388]` |
| `dryRun` | 全 | — | 免费：仅读 catalog + validate，返回 `{dryRun:true, model, kind, route, body, uploads}`，不写文件/状态/job；approval 降为 `read` `[SOURCE audio.ts:268-286; context.ts:33-38]` |
| `out` | 全 | 输出路径（须在工作区内，`allowOutsideWorkspace:true` 才可越界） | 不覆盖；下载前再次做 workspace containment 检查 `[SOURCE context.ts:228-233; CONTRACT.md:589-595]` |

其他前置拒绝：
- `assertRequestProvenance({model, prompt, out})` 在提交前运行：prompt / 文件名 / model 含 Bearer、`op://`、`sk-…`、带 query 的 URL → 免费拒绝。
- `preflightOutput` 在 `submit` 里先于任何网络（除 catalog）执行：`out` 或 `out.generation.json` 已存在即拒。
- schema 校验 `prepare()`：`prompt` 非空且码点数 ≤ `limits.max_prompt_length`，否则 `AMR invalid_arguments: empty prompt or model prompt limit exceeded`；未知/越界/必填缺失 → `AMR invalid_arguments: request does not satisfy the selected model's input schema`。

---

## 2. 实时 catalog 权威数据（`opdomp_models`，2026-12-17 本会话实测）

调用：`opdomp_models {kind:"audio"}` 与 `opdomp_models {model:"<id>"}`（均成功，无付费）。`[MEASURED]`

| 模型 id | kind | max_prompt_length | 关键参数 | 价格（live 描述） | 其他 |
|---|---|---|---|---|---|
| `byteplus-tts-2`（"BytePlus Seed Speech"） | `audio_speech` | **1024** | `voice` enum 10 个；`audio_params.format` enum `mp3\|wav\|pcm\|ogg_opus`（默认 `mp3`）；`sample_rate` 7 档；`speech_rate`/`loudness_rate` -50..100 | `$0.03 / 1K characters` | endpoints `/audio/speech`, `/audio/tasks/{taskId}`；`capabilities:{}` |
| `elevenlabs-v3`（"ElevenLabs V3"） | `audio_speech` | **5000** | `voice` enum 7 个；`language_code`(minLen 2)；`seed`≥0；`voice_settings` 5 项（speed 0.7–1.2，其余 0–1）；**无 `output_format`/`audio_params`** | live 描述 `$0.08 / 1K characters`（**MODELS.md:192 写 $0.10/1K，已过时**） | `capabilities:{}` |
| `elevenlabs-music-v2`（"ElevenLabs Music V2"） | `audio_music` | **2000** | `prompt`；`music_length_ms` int 10000..300000；`force_instrumental` bool；**无格式字段** | `$0.15 / minute` | `capabilities:{}` |
| `elevenlabs-sound-v3`（"ElevenLabs SFX V3"） | `audio_sound_effects` | **450** | `text`；`loop` bool；`duration_seconds` number\|null（无界）；`prompt_influence` number\|null（无界）；`output_format` **string 无 enum**；`enable_logging` bool | `$0.000181818 / provider credit` | `capabilities:{}` |

- `byteplus-tts-2` 10 个 voice id：`zh_female_vv_uranus_bigtts`, `zh_male_m191_uranus_bigtts`, `zh_female_xiaohe_uranus_bigtts`, `zh_female_xiaoxue_uranus_bigtts`, `zh_female_liuchangnv_uranus_bigtts`, `zh_female_tianmeitaozi_uranus_bigtts`, `zh_female_yuanqi_uranus_bigtts`, `en_female_stokie_uranus_bigtts`, `en_male_tim_uranus_bigtts`, `en_female_jenny_uranus_bigtts`。`[MEASURED]`
- `elevenlabs-v3` 7 个 voice id：`21m00Tcm4TlvDq8ikWAM`, `EXAVITQu4vr4xnSDxMaL`, `ErXwobaYiN019PkySvjV`, `pNInz6obpgDQGcFmaJgB`, `JBFqnCBsd6RMkjVDRZzb`, `nPczCjzI2devNBz1zQrb`, `pFZP5JQG7iQjIQuC4Bku`。`[MEASURED]`
- 四个音频模型 `enabled` 均未发布（归一为 `null`），`capabilities:{}` → catalog 无法预测 entitlement。`[SOURCE docs/MODELS.md:207-218]`

---

## 3. 实测 dryRun 与免费拒绝（全部 `dryRun:true`，无付费）

### 3.1 语音 · `byteplus-tts-2` 旁白（wav 48k）
调用：
```json
{"kind":"speech","model":"byteplus-tts-2","prompt":"In the beginning, there was only silence, and then the first machine opened its eyes.","voice":"en_male_tim_uranus_bigtts","sampleRate":48000,"format":"wav","out":"out/opdomp/vo-narrator-01.wav","dryRun":true}
```
返回 `[MEASURED]`：
```json
{"dryRun":true,"model":"byteplus-tts-2","kind":"audio_speech","route":"/audio/speech",
 "body":{"model":"byteplus-tts-2","voice":"en_male_tim_uranus_bigtts",
   "parameters":{"audio_params":{"sample_rate":48000,"format":"wav"},
                 "text":"In the beginning, there was only silence, and then the first machine opened its eyes."}},
 "uploads":[]}
```
- `format:"ogg_opus"` dryRun 通过，默认文件名扩展名 `.ogg`（token 切分 `ogg_opus`→`ogg`）。`[MEASURED + SOURCE audio.ts:230-232]`
- `format:"flac"` → `AMR invalid_arguments: request does not satisfy the selected model's input schema`（byteplus 只认 4 值 enum）。`[MEASURED]`

### 3.2 语音 · `elevenlabs-v3`（voiceSettings + languageCode + seed）
调用：
```json
{"kind":"speech","model":"elevenlabs-v3","prompt":"In the beginning, there was only silence, and then the first machine opened its eyes.","voice":"JBFqnCBsd6RMkjVDRZzb","languageCode":"en","voiceSettings":{"stability":0.5,"similarityBoost":0.8,"style":0.3},"seed":42,"out":"out/opdomp/vo-narrator-el.mp3","dryRun":true}
```
返回 `[MEASURED]`：
```json
{"dryRun":true,"model":"elevenlabs-v3","kind":"audio_speech","route":"/audio/speech",
 "body":{"model":"elevenlabs-v3","voice":"JBFqnCBsd6RMkjVDRZzb",
   "parameters":{"language_code":"en","seed":42,
     "voice_settings":{"style":0.3,"stability":0.5,"similarity_boost":0.8},
     "text":"In the beginning, there was only silence, and then the first machine opened its eyes."}},
 "uploads":[]}
```
拒绝实测：
- 未知 voice → `AMR invalid_arguments: elevenlabs-v3: voice "not-a-voice" is not published. Published voice ids: 21m00Tcm4TlvDq8ikWAM, EXAVITQu4vr4xnSDxMaL, ErXwobaYiN019PkySvjV, pNInz6obpgDQGcFmaJgB, JBFqnCBsd6RMkjVDRZzb, nPczCjzI2devNBz1zQrb, pFZP5JQG7iQjIQuC4Bku` `[MEASURED]`
- 缺 voice → `AMR invalid_arguments: elevenlabs-v3: a voice is required. Published voice ids: …`（同上 7 个）`[MEASURED]`
- `format:"mp3"` → `AMR invalid_arguments: model does not publish parameters.output_format` `[MEASURED]`
- `voiceSettings.speed:1.5` → `AMR invalid_arguments: request does not satisfy the selected model's input schema` `[MEASURED]`

### 3.3 音乐 · `elevenlabs-music-v2` 180s 器乐 cue
调用：
```json
{"kind":"music","model":"elevenlabs-music-v2","prompt":"Slow, awe-struck orchestral cue: low brass and timpani swell under a shimmering high string cluster, 90 BPM, mysterious and vast, no drums after the opening, building to a quiet sustained chord; purely instrumental, cinematic, 180 seconds.","musicLengthMs":180000,"instrumental":true,"out":"out/opdomp/cue-dawn-180s.mp3","dryRun":true}
```
返回 `[MEASURED]`：
```json
{"dryRun":true,"model":"elevenlabs-music-v2","kind":"audio_music","route":"/audio/music",
 "body":{"model":"elevenlabs-music-v2","parameters":{"prompt":"Slow, awe-struck orchestral cue: …","music_length_ms":180000,"force_instrumental":true}},
 "uploads":[]}
```
拒绝实测：
- `format:"mp3"` → `` AMR invalid_arguments: `format` applies to kinds "speech", "sfx" only. `` `[MEASURED]`
- `musicLengthMs:301000` → `AMR invalid_arguments: request does not satisfy the selected model's input schema`（上限 300000）`[MEASURED]`
- 注意：**没有 `format` 字段可控输出容器**；`out` 写 `.mp3` 只是命名，真实字节格式未验证（见 §7）。

### 3.4 音效 · `elevenlabs-sound-v3`
调用 A（默认格式 + loop）：
```json
{"kind":"sfx","model":"elevenlabs-sound-v3","prompt":"Deep resonant monolith hum with slow sub-bass swell and faint glassy overtones, seamless loop.","durationSeconds":12,"loop":true,"out":"out/opdomp/sfx-monolith-hum.mp3","dryRun":true}
```
返回 `[MEASURED]`：`body.parameters = {"duration_seconds":12,"text":"Deep resonant monolith hum …","loop":true}`。
调用 B（`format:"wav"` + promptInfluence）：
```json
{"kind":"sfx","model":"elevenlabs-sound-v3","prompt":"Sharp ape war cry, short, dry, close-mic.","durationSeconds":3,"promptInfluence":0.6,"format":"wav","out":"out/opdomp/sfx-ape-cry.wav","dryRun":true}
```
返回 `[MEASURED]`：`body.parameters = {"duration_seconds":3,"text":"Sharp ape war cry, short, dry, close-mic.","prompt_influence":0.6,"output_format":"wav"}`。
危险边界实测 `[MEASURED]`：
- `format:"flac"` → dryRun **通过**，wire `output_format:"flac"`（schema 无 enum，本地不拦；provider 是否接受未知）。
- `format:"audio/wav"` → dryRun 通过，wire 原样 `output_format:"audio/wav"`（**prefix 不去掉**），只有默认文件名取 token 成 `.wav`。→ **不要传 `audio/` 前缀或自造串**；要么省略让 provider 默认，要么传朴素 token（如 `wav`/`mp3`），并在下载后 `ffprobe` 验证真实容器。
- `format:"mp3_44100_128"` → dryRun 通过，wire 原样 `output_format:"mp3_44100_128"`，默认扩展名 `.mp3`（符合 ElevenLabs 直连 API 风格，但官方文档未发布 enum，`docs/MODELS.md:201-204` 明确警告不要借用直连 enum）。

---

## 4. 执行流：inline vs async、轮询、失败与取消

### 4.1 提交流程（`client.submit` / `submitAudio`）`[SOURCE: src/amr/client.ts:79-113; src/amr/assets.ts:7-38]`
1. `checkSecret(JSON.stringify(req), key)`；`preflightOutput(out)`（workspace containment + 不覆盖，零请求直接拒）。
2. `prepare(rows, req, kind)`：按 catalog `id & kind & enabled!==false` 找行；校验 prompt 非空/不超 `limits.max_prompt_length`；路由必须被 `endpoints[]` 发布；`audioBody()` 构造 body；`assertPublished(schema, body)` + `matches(schema, body)`。
3. `prepareOutput(out)`：`mkdir -p` 父目录（校验成功后才建目录）。
4. `api.json POST` 带 `Authorization: Bearer <key>`、`Content-Type: application/json`、`Idempotency-Key: <random UUID>`（每次 POST 新 UUID，客户端**不重试 POST**，所以不存在复用）。
5. 202 → `{task_id}`（`identifier()` 校验 `/^[a-zA-Z0-9_-]{1,180}$/` 且不含 key）；立即 `runtime.state.record({providerTaskId, kind: mediaKind, model, status:"queued", startedAt})` 持久化，再 `startOrRun()`。
6. 网络错误/超时在 submit 上 `retryable=false`；401/403/402 通过 `withAuth` 走宿主 key 轮换（`tier_limit_exceeded` 除外，永不轮换、不 fan-out）；`audio_outcome_unknown` 直接 `outcome_unknown` 硬停。

### 4.2 `startOrRun()` 分支 `[SOURCE: src/jobs.ts:274-370]`
- **preferInline=true（所有合法 speech）**：跳过 `startAsyncJob`，调用 `pollAndDownload()` 阻塞到结束；返回 `MediaPathDetails`（文本：`Saved audio_speech to … | Sidecar: … | Model: … | Task: … | Size: … | Duration: …s`）。
- **preferInline=false（music / sfx；以及 catalog 读失败时 >1024 码点的 v3 speech）**：
  - 宿主 `ctx.startAsyncJob` 存在 → 注册后台 job，返回 `AsyncJobReceiptDetails = {jobId, providerTaskId, status, kind, model}`（文本为 JSON）。继续轮询/下载/侧车在后台，完成结果由宿主任务通知（含 `path, sidecar, bytes, durationSeconds?`）。session 重启后可用 `opdomp_status {id:"<providerTaskId|jobId>", kind:"audio_music"…}` 恢复轮询。
  - `startAsyncJob` 抛错 → 回退内联轮询并附 note；宿主无 `startAsyncJob` → 内联并附 `Ran inline because ctx.startAsyncJob is unavailable in this session.`。

### 4.3 轮询与下载 `[SOURCE: src/jobs.ts:123-260; src/amr/polling.ts; src/settings.ts:66-68]`
- 间隔：初始 `pollIntervalMs=2000`，每次 ×2，**封顶 10 s**（2s→4s→8s→10s…）；总 deadline `maxPollMs=1800000`（30 分钟）；单请求超时 `requestTimeoutMs=30000`。
- 瞬时轮询错误（rate limit / 5xx / 网络，`retryable=true`）最多连续重试 `MAX_POLL_RETRIES=3` 次；非瞬时（auth/配額/4xx）直接抛。**paid POST 永不重放**。
- 状态映射：`queued/pending/submitted→queued`；`running/processing/in_progress→running`；`succeeded/failed/error→failed`…；未知字符串 → `"unknown"`（`pollAndDownload` 里仅 `succeeded`/`failed`/`canceled`/`expired` 终止，其它继续轮询直到 deadline）。
- `succeeded` → `client.download(task, out)`：要求 `task.assets.length === 1`；音频走 `api.signed(key, asset.url, …)`（无 Authorization header，不跟随重定向）；`save()` 流式落盘到 `.tmp` 后 `link()` 原子发布（不覆盖）；校验 `content-length` 与大小（≤256MiB）；音频不做魔数嗅探（仅 image 做）；随后 `ffprobe -show_entries format=duration` 取实测时长（10s 超时，缺失则 undefined）。
- 成功后先 `state.updateStatus(succeeded, path)`，再写侧车 `<out>.generation.json`；侧车写失败不掩盖已付费产物：`sidecar:null` + note，不重提。
- 终止失败：`failed/canceled/expired` → `Error("<status>: <error>" 或 "task <id> <status>")`，更新 state；不会删除 playout 文件（未写）。
- 超时：`Error("Polling timed out after <maxPollMs>ms for task <id>")`；**注意**：本地超时后远端任务可能仍成功并计费，此时可用 `opdomp_status` 继续免费轮询，但工具不会自动恢复下载（需重跑或 `opdomp_asset` / 人工处理）。
- 取消（`opdomp_cancel`）：音频**只取消本地**（abort host job / 标 canceled），`remoteCancelSupported:false`，远端任务继续。`[SOURCE: src/jobs.ts:372-402; docs/USAGE.md:571-579, 1050]`

### 4.4 `audio_outcome_unknown` 门禁语义 `[SOURCE: src/amr/errors.ts:44-50; docs/USAGE.md:205-209, 699-704; CONTRACT.md:572-575; test/amr/errors.test.ts:19-28]`
- 触发条件：响应 HTTP 非 2xx 且响应体 `error`/`code` 的 code/type 恰为字符串 `audio_outcome_unknown`（任何 HTTP 状态，含 503；`errorCode()` 正则 `/^[A-Za-z][A-Za-z0-9_.-]{0,79}$/` 且不含 key）。
- 结果：`AmrError{code:"outcome_unknown", bodyCode:"audio_outcome_unknown", status, retryable:false}`，message：`AMR outcome_unknown: the provider could not confirm the outcome; check the original task and workspace usage before submitting again (HTTP …) [audio_outcome_unknown]`。
- 行为：不重试 POST、不轮换 key（`isAuthError` 只看 `auth_failed` 与 `status===402 && code==="quota_exceeded"`）、不 fan-out 到别模型；无自动 task id（响应未给 task_id），需人工检查 workspace usage/原任务后再决定，绝不可"换个 key 再提一次"。
- 相关门禁：`tier_limit_exceeded` 映射为 `quota_exceeded` 且保留 `bodyCode`（`retryable=false`；`withAuth` 显式排除轮换）→ 停，不换 key。

---

## 5. 侧车 schema（音频实况）`[SOURCE: src/amr/sidecar.ts:1-120; src/results.ts:149-211; src/jobs.ts:222-243; test/e2e/live.e2e.test.ts:273-276]`

音频调用（`src/tools/audio.ts:295-315`）**没有**向 `startOrRun()` 传 `request`、`seed`、`durationSeconds`、`references`，因此实际生成：

```jsonc
{
  "schema_version": 1,
  "kind": "audio",                 // manifestKindFor(audio_*) → "audio"
  "role": "clip",                 // 注意：不是 "audio"；jobs.ts:227 image→cover, spatial→kind, 其余→clip
  "platform": null,
  "provider": "amr",
  "model": "elevenlabs-music-v2",
  "request": {
    "prompt": "<原 prompt>",
    "negative_prompt": null,
    "width": null, "height": null,
    "duration_seconds": null,      // 请求的 music_length_ms=180000 不会写入！
    "seed": null,                  // speech seed 传了也不会写入
    "references": []               // 无 parameters/output_format/voice 字段
  },
  "provider_task_id": "<task_id>",
  "output": {
    "name": "cue-dawn-180s.mp3",   // basename(assetPath)
    "sha256": "…", "bytes": 123456,
    "width": null, "height": null,
    "duration_seconds": 180.04,    // ffprobe 实测（可能为 null 若 ffprobe 失败）
    "postprocess": []
  },
  "synthetic": true,
  "started_at": "2026-…Z", "finished_at": "2026-…Z",
  "evidence": "empirically_tested", // results.ts 硬编码，非实际证据等级
  "opdomp": {
    "jobId": "job-…",              // 仅异步 job 有；内联 speech 无此键
    "tool": "opdomp_audio",
    "transport": "native"
  }
}
```
- 文件位置：`<assetPath>.generation.json`（如 `out/x.mp3.generation.json`），UTF-8、2 空格缩进、末尾 `\n`；临时文件 + hard link 原子发布，已存在即拒；写前对整份 record 跑 `assertSafeProvenance`（禁 key 名与 Bearer/op:// /sk- 值）。
- 下游契约（`trndsttr-media`）：`media metadata --generated` 只要求 `schema_version===1`、`synthetic` bool、`output.name` 非空；`role==="clip"` 不会误选为 cover（cover 需 `role:"cover"`）；未知键（`opdomp`）容忍。`[SOURCE: /home/vgpnk/Projects/ytchan/src/trndsttr_media/media.py:1193-1203, 1217-1226; CONTRACT.md:513-520]`
- **生产影响**：侧车不记录 voice、format、请求时长、seed、prompt 的模型参数。要保留这些 provenance（例如"180s 请求 vs 实测时长"、voice id 审计），必须由调用方在外部调度记录中自行保存原始请求 JSON。`[INFERENCE，直接由上述源码路径得出]`

---

## 6. 三条生产调用（精确参数，可直接执行；当前均为 dryRun 验证过的写法）

> 均为付费调用（`dryRun` 省略/false 时 approval 为 `generationApproval` → `write` + `override:true`）。调用前确认无同名输出文件（不覆盖）。

### 6.1 旁白 VO 一句（推荐 `byteplus-tts-2`，可拿 WAV；备选 `elevenlabs-v3`）
```json
{
  "kind": "speech",
  "model": "byteplus-tts-2",
  "prompt": "In the beginning, there was only silence, and then the first machine opened its eyes.",
  "voice": "en_male_tim_uranus_bigtts",
  "sampleRate": 48000,
  "format": "wav",
  "speechRate": 0,
  "loudnessRate": 0,
  "out": "out/audio/gen/vo-narrator-01.wav"
}
```
- 行为：`preferInline=true` → **内联同步**轮询到完成，返回 `MediaPathDetails{mediaPath, kind:"audio_speech", model, taskId, sidecar, bytes, sha256, mime, durationSeconds}`；`durationSeconds` 来自 ffprobe。
- 成本：≤1024 码点（含此句 84 字符）；约 $0.03/1K 字符 ≈ $0.0025。`speechRate`/`loudnessRate` 可省（默认由 provider 决定）。
- 备选 `elevenlabs-v3`（≥5000 码点、更表现力、不能选 wav）：
```json
{
  "kind": "speech", "model": "elevenlabs-v3",
  "prompt": "In the beginning, there was only silence, and then the first machine opened its eyes.",
  "voice": "JBFqnCBsd6RMkjVDRZzb", "languageCode": "en",
  "voiceSettings": {"stability": 0.5, "style": 0.3, "similarityBoost": 0.8},
  "seed": 42, "out": "out/audio/gen/vo-narrator-01-el.mp3"
}
```
（不传 `format`；约 $0.08/1K 字符按 live 描述。）

### 6.2 180s 器乐 cue（`elevenlabs-music-v2`）
```json
{
  "kind": "music",
  "model": "elevenlabs-music-v2",
  "prompt": "Slow, awe-struck orchestral cue: low brass and timpani swell under a shimmering high string cluster, 90 BPM, mysterious and vast, no drums after the opening, building to a quiet sustained chord; purely instrumental, cinematic, 180 seconds.",
  "musicLengthMs": 180000,
  "instrumental": true,
  "out": "out/audio/gen/cue-dawn-180s.mp3"
}
```
- 行为：`preferInline=false` → **异步 job receipt** `{jobId, providerTaskId, status:"queued", kind:"audio_music", model}`；轮询用宿主 job 通知或 `opdomp_status {id:"<providerTaskId>", kind:"audio_music"}`；完成后文件与侧车出现在 `out`；下载后务必 `ffprobe` 验证真实容器/时长（容器未经实测）。
- 成本：$0.15/min → 3 min ≈ $0.45（实际按 provider 计费口径，未知舍入）。
- 约束：prompt ≤2000 码点；`musicLengthMs` 必须 int ∈ [10000, 300000]；不能传 `format`。

### 6.3 四个 SFX（`elevenlabs-sound-v3`，每个独立调用；均异步 job）
```json
{"kind":"sfx","model":"elevenlabs-sound-v3","prompt":"Deep resonant monolith hum with slow sub-bass swell and faint glassy overtones, seamless loop.","durationSeconds":12,"loop":true,"out":"out/audio/gen/sfx-monolith-hum.mp3"}
```
```json
{"kind":"sfx","model":"elevenlabs-sound-v3","prompt":"Sharp ape war cry, short, dry, close-mic.","durationSeconds":3,"promptInfluence":0.6,"out":"out/audio/gen/sfx-ape-cry.mp3"}
```
```json
{"kind":"sfx","model":"elevenlabs-sound-v3","prompt":"Rising klaxon alarm from a deep-space control console, mechanical and cold, with subtle metallic echo.","durationSeconds":2,"out":"out/audio/gen/sfx-klaxon.mp3"}
```
```json
{"kind":"sfx","model":"elevenlabs-sound-v3","prompt":"Heavy pneumatic hatch opening with a hydraulic hiss and low metal clunk.","durationSeconds":2.5,"out":"out/audio/gen/sfx-hatch.mp3"}
```
- 每个 prompt 必须 ≤450 码点（上述均远低于）；`durationSeconds` 无 schema 上下限；`loop` 仅第 1 条；`promptInfluence` 仅第 2 条（0–1 无校验，建议 0..1 保守）。
- 每个调用返回独立 `AsyncJobReceiptDetails`，各自轮询/落地/侧车；`opdomp_cancel` 仅本地取消。
- 不要传 `format`（enum 未发布）；默认输出，后续统一 ffmpeg 转码（§7）。成本按 credit 计费，未知具体单价折算。

---

## 7. 格式兼容性与 ffmpeg 混音指南

### 7.1 各模型输出容器现状
| 来源 | 官方/实测格式 | 证据 |
|---|---|---|
| `byteplus-tts-2` | `mp3`（默认）/`wav`/`pcm`(裸 PCM 无头)/`ogg_opus`(存 `.ogg`)；付费实测曾得 mono 24 kHz MP3 2.040s / 16,365 bytes | `[SOURCE docs/MODELS.md:191, 196-199; MEASURED schema/dryRun]` |
| `elevenlabs-v3` | 无格式参数；容器未实测；按默认 `out` 扩展名 `.mp3` 命名，真实字节须 ffprobe | `[SOURCE schema; INFERENCE 容器]` |
| `elevenlabs-music-v2` | 无格式字段；容器**从未实际生成过**；按 `.mp3` 命名，真实字节须 ffprobe | `[SOURCE docs/MODELS.md:193, 201-204]` |
| `elevenlabs-sound-v3` | `output_format` 无 enum、未实测；默认省略；按 `.mp3` 命名，真实字节须 ffprobe | `[SOURCE docs/MODELS.md:194, 201-204]` |

- 统一原则：**生成时不要依赖扩展名判断格式**；下载后立刻 `ffprobe -v error -show_entries format=format_name,duration -show_entries stream=codec_name,sample_rate,channels -of json <file>`，再转码到统一中间格式（48 kHz 立体声 WAV `pcm_s16le`/`pcm_s24le`）后才混音。
- 避免 `pcm`/`ogg_opus` 作为混音直接输入（裸 PCM 需 `-f s16le -ar <sample_rate> -ac 1`；opus 在部分下游 `media` 包/平台有兼容风险）；WAV/MP3 最稳。
- `byteplus` 建议直接 `format:"wav"` + `sampleRate:48000`（省一次转码；仍是 mono，混音前 `pan` 成立体声或直接 amix 自动上混）。
- 本机工具实测：`/usr/bin/ffmpeg`、`/usr/bin/ffprobe`，`ffmpeg version n9.0.2`。`[MEASURED: which/ffmpeg -version exit 0]`

### 7.2 推荐混音管线（已用合成 sine 文件端到端实测退出码 0）
1. 先统一转码（示例；所有 stem 转 48k stereo WAV）：
```sh
mkdir -p out/audio/work
for f in out/audio/gen/*; do
  case "$f" in *.generation.json) continue;; esac
  ffmpeg -hide_banner -loglevel error -y -i "$f" -ar 48000 -ac 2 -c:a pcm_s24le "out/audio/work/$(basename "${f%.*}").wav"
done
```
2. 混音：VO 居中 + 音乐床压低 + 4 个 SFX 按时点 `adelay` 插入；单遍 `loudnorm`（若做发行级响度，改用两遍 loudnorm 或 `media loudness` 步骤）：
```sh
ffmpeg -hide_banner -loglevel error -y \
  -i out/audio/work/vo-narrator-01.wav \
  -i out/audio/work/cue-dawn-180s.wav \
  -i out/audio/work/sfx-monolith-hum.wav \
  -i out/audio/work/sfx-ape-cry.wav \
  -i out/audio/work/sfx-klaxon.wav \
  -i out/audio/work/sfx-hatch.wav \
  -filter_complex "[1:a]volume=0.18[bed];[2:a]volume=0.35,adelay=0|0[sfx1];[3:a]volume=0.5,adelay=32000|32000[sfx2];[4:a]volume=0.5,adelay=95000|95000[sfx3];[5:a]volume=0.45,adelay=150000|150000[sfx4];[0:a][bed][sfx1][sfx2][sfx3][sfx4]amix=inputs=6:duration=longest:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11[a]" \
  -map "[a]" -ar 48000 -c:a pcm_s16le out/audio/work/mix.wav
```
- 实测命令（合成 sine 替代，3 输入 amix + pan + adelay + loudnorm）退出码 `0`；输出 `pcm_s16le, 48000 Hz, stereo, wav, duration 3.5s`；输入 mp3 探测为 `format_name=mp3`。`[MEASURED 命令见本 lane 执行记录，退出码 0]`
- 注意：`adelay` 的 `ms|ms` 是每声道（输入必须已是立体声，先用步骤 1 的 48k stereo WAV）；单声道输入用 `adelay=ms:all=1`。`amix` 用 `normalize=0` 以免自动压掉音量；`loudnorm` 单遍是动态模式，若交付给平台/发行包，优先 `media loudness` 或两遍 loudnorm。
- 若后续做音乐发行包（Spotify 等 FLAC），参考 USAGE 提示：`FLAC + loudnorm` 在 ffmpeg 9 上会失败，发行包勿用 loudnorm 归一（`docs/USAGE.md:980-985`）。
- 侧车与最终混音：`opdomp_audio` 侧车对应的是每个**生成 stem**（`kind:"audio", role:"clip"`），不覆盖 ffmpeg 派生 `mix.wav`；`media metadata --generated` 可喂入生成的 stem 侧车；`media loudness` / `probe` / `render` 可对最终文件运行（`opdomp_pipeline` 工具或 `.venv/bin/media`）。

---

## 8. 边界/陷阱清单（生产必读）

1. **speech 内联阻塞**：合法 speech 永不返回 job receipt，而是在工具调用中一直轮询；`opdomp_cancel` 对正在内联的调用无法通过 provider task id 取消（无 tracked job）；如需超长语音，只能拆句多次调用（并保持每次 prompt ≤ 模型上限）。`[SOURCE audio.ts:248; jobs.ts:274-370; INFERENCE]`
2. **文件名扩展名 vs 真实格式脱节**：`format` 在 `out` 省略时决定默认扩展名，但 `format:"audio/wav"` 之类会原样上 wire；显式 `out` 完全绕过扩展名推断。一律 ffprobe 验证。
3. **默认输出命名**：`out/opdomp/<kind>-<epochMs>-<8hex>.<ext>`（如 `speech-…wav`、`music-…mp3`、`sfx-…mp3`）；生产建议显式 `out` 到受控目录，避免随机名。
4. **不覆盖**：重复运行同一 `out` 会在提交前报 `asset_error: refusing to overwrite an existing file`（但注意：提交前预检不建目录；若上一次失败留下文件/侧车，需人工处理）。
5. **多 asset 拒下载**：provider 若返回 >1 asset，`client.download` 直接 `invalid("select one asset to download")`；音频无 index 选择路径。`[SOURCE client.ts:184-190]`
6. **侧车 request 信息缺失**：请求时长/format/seed/voice 均不入侧车（§5）；外部必须另存调用参数。
7. **`evidence` 恒为 `empirically_tested`**：仅为 schema 字面值，不代表真实实测过。音乐/SFX 实际历史从未成功生成（文档明言），不要把它当作已验证信号。
8. **`tier_limit_exceeded`**：`quota_exceeded` 且 `bodyCode:"tier_limit_exceeded"`；非 auth 失败，不轮换 key、不换模型重试，保留 task id 上报。
9. **catalog 不可用时的 speech**：`client.catalog()` 失败被吞掉，`publishedCatalog=undefined`，`assertPublishedVoice` 早退；随后 `submit` 内部 `prepare()` 会重新拉 catalog（`reusableRows` 无快照则 `catalog()`），仍会在付费 POST 前因 schema 失败拒绝；但错误信息是通用 schema 文案而非 voice 列表。`[SOURCE audio.ts:241-247; client.ts:97-101]`
10. **`dryRun` 也校验 voice/format/range**：可零成本预演生产参数；`dryRun` approval=`read`，付费调用 approval=`generationApproval`（`write` + `override:true` + reason）。

---

## 9. 本项目其余相关接点（快速索引）

- `opdomp_status {id, kind?:"audio_speech"|"audio_music"|"audio_sound_effects", model?, remote?}`：免费远端轮询，返回 `{id, providerTaskId, kind, stateEntry, localJob, remote:{id,status,assetCount,error?}, note?}`；可恢复无本地 job 的 task 状态；`stateEntry` 来自 session state（`io.opdomp.media.state`）。`[SOURCE src/tools/status.ts:29-77; docs/USAGE.md:560-579]`
- `opdomp_cancel {id, kind?}`：音频只本地取消（`remoteCancelSupported:false`）。`[SOURCE jobs.ts:372-402]`
- `opdomp_upload {file}`：可把 WAV/MPEG 音频作为参考资产提交（用于视频 `audioReferences`，不用于音频生成本身——音频三路由无参考音频输入）。`[SOURCE docs/USAGE.md:355, 553-560]`
- `opdomp_models {model:"<id>"}` / `/opdomp voices <id>`：权威 schema 与 voice enum 枚举。
- settings：`audioModel`（无默认，必须显式传 model 或预配置）、`outputDir`（默认 `out/opdomp`）、`pollIntervalMs`（2000，250–30000，上限 10s）、`requestTimeoutMs`（30000）、`maxPollMs`（1800000，最大 86400000）。`[SOURCE src/settings.ts:64-68, 129-130; docs/USAGE.md:93-102]`
- pipeline 衔接：`media loudness --file <final>`、`media probe`、`media metadata --generated <sidecar>`、`media release --source <dir>` 对音频文件均可消费（本 lane 未跑 CLI；归 lane 11/17/31 核实）。

---

## 10. 未解/未知（诚实列出）

| 项 | 状态 | 说明 |
|---|---|---|
| `current omp session` 里 music/sfx 是否真走 `ctx.startAsyncJob` | 未实测（INFERENCE） | 代码逻辑清晰；需要一次真实（付费）music/sfx 调用来观察返回 job receipt vs inline note。 |
| `elevenlabs-music-v2` / `elevenlabs-v3` / `elevenlabs-sound-v3` 下载文件的真实容器与编码 | 未知 | 文档明言 music/SFX 从未执行；byteplus 仅 2026-12-11 一次 MP3 记录；必须下载后 ffprobe。 |
| `elevenlabs-sound-v3` `output_format` 合法值、`duration_seconds`/`prompt_influence` 上下限 | 未知 | live schema 未发布 enum/边界（`docs/MODELS.md:194, 201-204`）。传 `flac` 等值本地 dryRun 通过但 provider 行为未知。 |
| 音频生成当前是否被 402 quota 阻塞 | 由 lane 05 记录为阻塞（2026-12-17） | 本 lane 未做付费调用；见 `/fast/scratch/dawn/recon/wave1/05-audio-speech.md` §0。 |
| provider 对 music 实际输出时长 vs `music_length_ms` 的精度 | 未知 | 侧车 `output.duration_seconds` 是 ffprobe 实测，需真实生成验证。 |
| 音频任务返回多 asset 的可能性 | 未知 | 客户端直接拒绝 >1，无回退逻辑。 |
| AMR 音频 GET 失败时 `audio_outcome_unknown` 是否只在 submit 出现 | 代码对所有非 2xx 响应统一映射 | `httpError` 不区分 GET/POST；轮询 GET 也带 `submit=false`，但 bodyCode 检查先于一切，因此 GET 报该 code 同样变 `outcome_unknown`。`[SOURCE errors.ts:44-50]` |

---

## 附：本 lane 实际执行过的命令/dryRun 一览（零付费）

- 读源码/文档：`src/tools/audio.ts`、`src/jobs.ts`、`src/amr/{schema,client,assets,sidecar,errors,polling,auth,transport,types}.ts`、`src/{results,settings}.ts`、`src/tools/{context,status}.ts`、`docs/{USAGE,MODELS,CATALOG,SURFACES}.md`、`CONTRACT.md`、`test/extension/tool-audio.test.ts`、`test/e2e/live.e2e.test.ts`。
- 免费工具调用：`opdomp_models {kind:"audio"}` ×1；`opdomp_models {model:"<4 audio ids>"}` ×4；`opdomp_audio` dryRun ×13（含 4 条成功 body、7 条拒绝：bad voice / missing voice / v3 format / music format / music 301000 / byteplus flac / v3 speed 1.5；sfx flac/audio\/wav/mp3_44100_128 通过 dryRun）。
- 本机检查：`which ffmpeg ffprobe`、`ffmpeg -version`（n9.0.2），合成 sine 混音命令 exit 0，`ffprobe` 验证输出 48k stereo wav / mp3；临时文件已 `rm`。
- 未执行：任何 `dryRun` 以外的 `opdomp_audio`、任何付费提交、任何仓库文件改动。
