# Wave 1 Lane 06 — ElevenLabs Music V2 / 音频音乐通路端到端测绘

- 项目：`DAWN OF THE PLANET OF THE AGENTS` 生产侦察（trndsttr-media @ `/home/vgpnk/Projects/ytchan`）
- 日期：2026-12-17；本 lane **只读**，未调用任何付费生成、未修改仓库；临时文件仅在 `/fast/scratch/dawn/tmp/`
- 证据标签：**MEASURED**（实际执行命令 + exit code + 关键输出）、**SOURCE**（文件:行号 / 官方文档 URL）、**INFERENCE**（由已观测事实推导，未实测）

## 0. 生产决策摘要（TL;DR）

1. **模型**：唯一音乐模型 `elevenlabs-music-v2`（kind `audio_music`），`music_length_ms` 范围 **10000–300000 ms（10–300 s，最大 5 分钟/条）**，`max_prompt_length=2000`，`force_instrumental` 可选，**output format 未发布**，显示价 **$0.15/音频分钟**。`SOURCE`（live `opdomp_models` 详情 + public catalog）
2. **180 s 史诗 cue（任务要求的 prompt）**：`dryRun=true` 实测通过，精确 body：
   `{"model":"elevenlabs-music-v2","parameters":{"prompt":"cosmic awe, 2001-style orchestral organ and choir, tribal percussion, slow build, D minor, 72 bpm, cinematic hybrid score, no vocals","music_length_ms":180000,"force_instrumental":true}}`，route `/audio/music`，`uploads: []`，费用 **$0.45**。`MEASURED`（`opdomp_audio dryRun=true`）+ `INFERENCE`（费用=3 min × $0.15）
3. **没有付费实测过音乐**：实际返回容器/编码/采样率/声道/时长精度/任务耗时均未知；插件默认把下载文件按 `.mp3` 扩展名落盘且不对音频内容做 magic 嗅探，**必须先 `media probe` / `ffprobe` 验证真实格式**。`SOURCE` `docs/MODELS.md:201`、`src/tools/audio.ts:223-227`、`src/amr/assets.ts:262-318`
4. **Spotify OST 包**：`media release --platform spotify` 可本地构建 `audio/NN - Title.flac`（FLAC 44100 Hz / 24-bit / **stereo**）+ `covers/<slug>.jpg`（3000×3000）+ `release.json`/`release.csv`/`SHA256SUMS`；Spotify 仅分销商入驻（无上传 API）。`MEASURED`（单曲 smoke，exit 0）+ `SOURCE`
5. **YouTube 视频化**：音频不能直接上传；`media release --platform youtube` 或 `media render ... --platform youtube --cover ...` 将音频包成静止封面 MP4（H.264 yuv420p 1920×1080 / AAC 192k 48kHz / 时长=音频）；`media edit` 可用 `media-sfx` 把音乐混入现成剪好的 90 s 画面。`MEASURED` + `SOURCE`
6. **生成侧车缺口**：`opdomp_audio` 写 `<out>.generation.json`（kind `audio`、role `clip`、synthetic true），但 `audio.ts` 未把 prepared request 传给 job manager，**`music_length_ms` / `force_instrumental` 不会写进 sidecar.request.parameters**，只记录实测 `duration_seconds`。`SOURCE` `src/tools/audio.ts:297-312` + `src/jobs.ts:224-241` + `src/results.ts:149-215`

---

## 1. 模型目录与参数（Live AMR Catalog）

### 1.1 `opdomp_models` 实测

- `opdomp_models {kind:"music"}` → 仅 1 行：`id="elevenlabs-music-v2"`, `kind="audio_music"`, `name="ElevenLabs Music V2"`, `endpoints=["/api/v1/media/audio/music","/api/v1/media/audio/tasks/{taskId}"]`, `limits.max_prompt_length=2000`。`MEASURED`
- `opdomp_models {model:"elevenlabs-music-v2"}` 详情：
  - description / llmDescription：`Text-to-music generation for background scores and songs ($0.15/minute).`
  - endpoint `/api/v1/media/audio/music` 参数：
    - `model` required string const `elevenlabs-music-v2`（tool: `opdomp_audio` param `model`）
    - `parameters` required object（tool param `options`）
    - `parameters.prompt` required string minLength 1（`opdomp_audio` param `prompt`）
    - `parameters.music_length_ms` optional integer **minimum 10000 / maximum 300000**（tool param `musicLengthMs`）
    - `parameters.force_instrumental` optional boolean（tool param `instrumental`）
  - `voices: []`, `limits: {max_prompt_length: 2000}`, `capabilities: {}`
  - `SOURCE`（live `opdomp_models` tool 输出）；与 `docs/MODELS.md:193` 一致；文档确认该 schema 是 `environment_observed`，从未实际付费执行音乐生成（`docs/MODELS.md:181-203`）。
- `opdomp_models {kind:"music", source:"public"}` → `pricing: {unit:"per_audio_minute", display:"$0.15 / minute", tiers:[]}`, `entitled: true`, `voices_count: 0`。`MEASURED`
- 其他音频模型（对照，本 lane 不展开）：`byteplus-tts-2`（speech ≤1024）、`elevenlabs-v3`（speech ≤5000）、`elevenlabs-sound-v3`（sfx ≤450）；均共享 `GET /api/v1/media/audio/tasks/{taskId}`。`MEASURED`（`opdomp_models kind=audio`）
- 注意：`README.md:386` / 公开目录把音乐描述为“10–300 s, ≤2000 chars, output format unpublished”。`SOURCE`

### 1.2 路径/路由映射（SOURCE）

- `opdomp_audio` `kind` 枚举 `speech|music|sfx` → 内部 `audio_speech|audio_music|audio_sound_effects` → 相对 media base 的 `POST /audio/speech|/audio/music|/audio/sound-effects`；完整路径前缀为 `<AMR media base>/api/v1/media`（`src/amr/transport.ts:65-69`、`src/tools/audio.ts:13-17,99-100`、`src/amr/schema.ts:351-372`），故完整提交路由 `POST /api/v1/media/audio/music`，轮询 `GET /api/v1/media/audio/tasks/{taskId}`（`docs/MODELS.md:55-62`）。
- dryRun 返回的 `route` 字段是**相对路由** `/audio/music`（实测见 §2）。`MEASURED`
- 音乐 body 构造器把 `musicLengthMs`→`parameters.music_length_ms`，`instrumental`→`parameters.force_instrumental`；prompt 键是 `parameters.prompt`（speech/SFX 才是 `parameters.text`）。`SOURCE` `src/amr/schema.ts:336-349`
- 音乐没有发布 `seed`、`output_format`、`audio_params`、`language_code` 等字段；`format` 命名参数在 kind 检查阶段即被拒绝，`options` 里塞未发布字段被 schema 拒绝（实测见 §2）。`SOURCE` + `MEASURED`

---

## 2. `opdomp_audio` dryRun 实测记录（全部 free，无付费）

### 2.1 任务指定 180000 ms instrumental epic cue（通过）

调用参数：

```json
{
  "kind": "music",
  "model": "elevenlabs-music-v2",
  "prompt": "cosmic awe, 2001-style orchestral organ and choir, tribal percussion, slow build, D minor, 72 bpm, cinematic hybrid score, no vocals",
  "musicLengthMs": 180000,
  "instrumental": true,
  "dryRun": true
}
```

原始返回（节选，完整 JSON 结构如下）：`MEASURED`

```json
{
  "dryRun": true,
  "model": "elevenlabs-music-v2",
  "kind": "audio_music",
  "route": "/audio/music",
  "body": {
    "model": "elevenlabs-music-v2",
    "parameters": {
      "prompt": "cosmic awe, 2001-style orchestral organ and choir, tribal percussion, slow build, D minor, 72 bpm, cinematic hybrid score, no vocals",
      "music_length_ms": 180000,
      "force_instrumental": true
    }
  },
  "uploads": []
}
```

- prompt 长度 146 字符，远低于 2000 上限。`MEASURED`
- 费用：180 s = 3 min × $0.15 = **$0.45**。`INFERENCE`（按目录显示价线性计算）

### 2.2 边界与拒绝探针（全部 `dryRun=true`）

| 探针 | 观测结果（原文） | 证据 |
| --- | --- | --- |
| `musicLengthMs=10000`, instrumental=true | 通过；body `parameters.music_length_ms=10000` | `MEASURED` |
| `musicLengthMs=300000`, instrumental=true | 通过；body `parameters.music_length_ms=300000` | `MEASURED` |
| `musicLengthMs=180000`, instrumental=false | 通过；body `parameters.force_instrumental=false` | `MEASURED` |
| 省略 `musicLengthMs` 与 `instrumental` | 通过；body 仅 `{"model":"elevenlabs-music-v2","parameters":{"prompt":"..."}}` | `MEASURED` |
| `musicLengthMs=9000` | 拒绝：`AMR invalid_arguments: request does not satisfy the selected model's input schema`（未给出 min 提示文案） | `MEASURED` |
| `musicLengthMs=300001` | 拒绝：同上 `AMR invalid_arguments: request does not satisfy the selected model's input schema` | `MEASURED` |
| prompt 2001 个 `a` | 拒绝：`AMR invalid_arguments: empty prompt or model prompt limit exceeded` | `MEASURED`（与 `src/amr/schema.ts:362-364` 一致） |
| prompt 仅空白 `"   "` | 拒绝：`AMR invalid_arguments: empty prompt or model prompt limit exceeded` | `MEASURED` |
| 命名参数 `format:"wav"`（kind=music） | 拒绝：``AMR invalid_arguments: `format` applies to kinds "speech", "sfx" only.`` | `MEASURED`（`src/tools/audio.ts:180`） |
| `options:{"output_format":"mp3"}` | 拒绝：`AMR invalid_arguments: model does not publish parameters.output_format` | `MEASURED` |
| `out:"/fast/scratch/dawn/tmp/cue300.mp3"`（workspace 外） | 拒绝：`AMR invalid_arguments: out: path "/fast/scratch/dawn/tmp/cue300.mp3" resolves outside the workspace "/home/vgpnk/Projects/ytchan"; use a path inside the workspace, or set the user-level opdomp setting allowOutsideWorkspace` | `MEASURED`（`src/workspace.ts` + `src/tools/context.ts:228-232`） |

> 结论：**所有输出路径必须在会话 workspace `/home/vgpnk/Projects/ytchan` 内**（除非用户级 `allowOutsideWorkspace: true`）；若要把成品放到 `/fast/scratch/dawn/...`，先生成到 workspace 内再移动/复制，或由 pipeline 在 workspace 内读取。

---

## 3. 插件执行链：任务提交、轮询、输出路径/格式/侧车（SOURCE + MEASURED）

### 3.1 输出路径与默认文件名（SOURCE）

- `opdomp_audio` 先做真实 schema 预检前的本地预检：
  - `requestedFormat = (params.format ?? "mp3")…`；`ext = FORMAT_EXTENSIONS[token] ?? "mp3"`；音乐不允许 `format` 参数，所以实际 `ext` 恒为 `"mp3"`（`src/tools/audio.ts:180,223-224`）。
  - `out = await runtime.resolveOutputPath(ctx.cwd, params.out, params.kind, ext)`；若未传 `out`，默认 `${outputDir}/music-${epochMs}-${uuid8}.mp3`，默认 `outputDir = "out/opdomp"`（`src/settings.ts:64`、`src/tools/context.ts:228-232`、`src/tools/audio.ts:227`）。即默认落盘 `out/opdomp/music-<ms>-<8hex>.mp3`。
  - 显式 `out` 必须位于 workspace 内；dryRun 也走这条校验（实测见 §2 表格最后一行）。
  - `assertRequestProvenance({model,prompt,out})` 在付费前运行；若 prompt/model/文件名含安全规则禁止的内容（secrets/URL query 等）免费拒绝（`src/amr/sidecar.ts` 的 `assertSafeProvenance`、`src/tools/audio.ts:228`）。
  - **dryRun=true** 仅调用 `client.validate(request, mediaKind)`：读 catalog（可复用快照）、准备/校验 schema、返回 `{dryRun:true, model, kind, route, body, uploads}`；**不上传、不 POST、不写文件/目录/状态/任务**（`src/tools/audio.ts:267-288`、`src/amr/client.ts` `validate`；`docs/USAGE.md:269-271`）。

### 3.2 提交与任务轮询（SOURCE）

- 非 dryRun：
  1. `client.submitAudio(request)` → `POST /audio/music`（带 `model` + `parameters`）→ 接受 `202` 形状 `{task_id, status}`（`docs/MODELS.md:177-183`）；`identifier` 校验 task_id 为 `^[a-zA-Z0-9_-]{1,180}$`（`src/amr/client.ts:24-31,105-116`）。**单次提交，不自动重试付费 POST**（`CONTRACT.md:570-575`）。
  2. `runtime.state.record({providerTaskId: taskId, kind: "audio_music", model, status:"queued", startedAt})` 立即记录（`src/tools/audio.ts:295`）。
  3. 音乐**不内联**（`preferInline` 仅 speech 会置 true；`src/tools/audio.ts:233-248`），走 `runtime.jobs.startOrRun(...)`：
     - 若 host 提供 `ctx.startAsyncJob`：返回 **`AsyncJobReceiptDetails`**：`{jobId, providerTaskId, status, kind:"audio_music", model}`（`src/tools/audio.ts:315-334`、`docs/USAGE.md:340-344`）；后台 job 完成后结果包含 `{jobId, providerTaskId, kind, model, status:"succeeded", path, sidecar, bytes, durationSeconds?, note?}`（`src/jobs.ts:296-321`）。
     - 若 `startAsyncJob` 不可用或调用失败：回退 inline 轮询，返回 `MediaPathDetails` + `note`（`src/tools/audio.ts:335-345`、`src/jobs.ts:336-365`）。
  4. 轮询：`client.pollTask(providerTaskId, {kind:"audio_music"})` → **`GET /audio/tasks/{taskId}`**（完整 `/api/v1/media/audio/tasks/{taskId}`）；状态映射 `queued/pending/submitted→queued`、`running/processing/in_progress→running`、`succeeded/failed/error/cancelled/canceled/expired`；从 `row.assets[]` 收集 `{url, mime_type}`（`src/amr/client.ts:13-21,119-137`）。`docs/MODELS.md:177-183` 说明签名 URL 过期时重新查询同一 task。
     - 默认 `pollIntervalMs=2000`，指数 ×2 增长，单次等待上限 10 s（`MAX_POLL_DELAY_MS=10000`）；`maxPollMs=1800000`（30 分钟总截止）；瞬态轮询失败最多重试 `MAX_POLL_RETRIES=3`；超时报 `Polling timed out after …ms for task <id>`（`src/amr/polling.ts`、`src/jobs.ts:144-190`、`src/settings.ts:64-68`）。
     - `failed/canceled/expired` → 抛错 `"<status>: <error>"` 或 `"task <id> <status>"`（`src/jobs.ts:250-257`）。
  5. `succeeded` → `download(task, out)`：取唯一 `asset.url`，`api.signed(key, asset.url, {}, signal, store)` 直接下载（不转发 Authorization 到签名存储 URL；`CONTRACT.md:555-556`）；`save()` 写同目录临时文件后 hard-link 原子发布，拒绝覆盖已有文件。`src/amr/client.ts:186-211`、`src/amr/assets.ts:262-318`
     - 大小上限 `MAX_BYTES = 256 MiB`（`src/amr/assets.ts:140`）。
     - MIME：优先 `asset.mime_type`，其次响应 `Content-Type`，再次 `application/octet-stream`；必须匹配 `^(image|video|audio)/...` 或 `application/octet-stream` 或 model/zip 空间类；否则 `asset_error: missing, oversized or invalid media`（`src/amr/assets.ts:262-269`）。
     - **音频不做字节嗅探**：仅图片 sniff；非 spatial 音频在写盘后用 `ffprobe -show_entries format=duration`（10 s 超时）量 `durationSeconds`；**不会根据真实内容改扩展名**（`src/amr/assets.ts:244-260,294-317`）。因此 ElevenLabs 若实际返回非 MP3（或 WAV），文件仍会被命名成 `.mp3` 直到你用 ffprobe/media 发现。
  6. 状态/取消：`opdomp_status id=<jobId|providerTaskId>` 可查；音频无远程取消路由，`opdomp_cancel` 仅取消本地 job 且 `remoteCancelSupported:false`（`docs/USAGE.md` 取消章节、`CONTRACT.md:624`）。若 API 返回 `audio_outcome_unknown`，硬停止为 `outcome_unknown`，不重试/不换 key（`docs/MODELS.md:186-192`、`CONTRACT.md:572-575`）。

### 3.3 侧车 `<out>.generation.json`（SOURCE + 推断）

- 成功下载后 `writeSidecar(asset.path, buildGenerationManifest(...))` 尝试写 `${assetPath}.generation.json`；写失败不隐藏已付费资产，结果 `sidecar:null` + `note: "generation sidecar not written: …"`（`src/jobs.ts:218-251`、`src/amr/sidecar.ts:95-139`）。原子发布（唯一 `.tmp` + `link`），要求 asset 是 non-empty 普通文件且 `size === output.bytes`，拒绝覆盖已有 sidecar（`src/amr/sidecar.ts:120-139`）。
- 由 `src/jobs.ts:228-246` + `src/results.ts:149-215` + `src/amr/sidecar.ts:5-42` 得到的音频 sidecar 字段：
  - `schema_version:1`, `kind:"audio"`（`manifestKindFor("audio_music")→"audio"`）, `role:"clip"`（非 image/spatial 一律 `"clip"`）, `platform:null`, `provider:"amr"`, `model:"elevenlabs-music-v2"`
  - `request: {prompt, negative_prompt:null, width:null, height:null, duration_seconds:<下载后 ffprobe 实测值>, seed:null, references:[]}`
    - **缺口**：`audio.ts:297-312` 调用 `startOrRun`/`startOrRun` 参数里没有传 `request`；`client.download` 返回的 `AssetResult` 也不含 `request`，所以 `buildGenerationManifest` 的 `actual = params.request ?? asset.request ?? {}`，最终 **sidecar.request 不含 `parameters`**，`music_length_ms`/`force_instrumental` 不落盘。`SOURCE`
  - `provider_task_id: <taskId>`
  - `output: {name: basename(asset), sha256, bytes, width:null, height:null, duration_seconds:<实测>, postprocess:[]}`
  - `synthetic:true`, `started_at`/`finished_at` UTC ISO（去毫秒 Z）, `evidence:"empirically_tested"`（`results.ts` 写死）, `opdomp:{jobId?, tool:"opdomp_audio", transport:"native"}`
- 对下游的意义：`media metadata --generated <out>.generation.json` 只需要 `schema_version===1`、`synthetic` bool、`output.name` 非空即可通过；实测用相同形状的 sidecar 通过 Spotify/YouTube metadata（见 §5.5）。`MEASURED` + `SOURCE` `CONTRACT.md:513-544`

### 3.4 opdomp_pipeline 桥接（SOURCE）

- `opdomp_pipeline` 暴露 nine steps：`probe|plan|render|verify|loudness|metadata|release|upload|opentv`；调用 `.venv/bin/media` 无 shell，输出 `{step, exitCode, code?, argv, json?, stderr?}`。
- 音乐相关主要 step：
  - `release`：要求 `source`, `platform`, `out`；可选 `artist`, `background`（PATH 或 `"auto"`）, `coverDir`, `normalize`, `recursive`, `overwrite`；内部调用 `media release --source … --platform … --out … [--artist …] [--background …] [--cover-dir …] [--normalize] [--recursive] [--overwrite] --json`（`src/pipeline/index.ts:460-474`、`src/tools/pipeline.ts:574-595`）。
  - `render`：要求 `file`, `platform`, `out`；可选 `cover`, `frame`, `fit`, `normalize`, `overwrite`；`media render` **没有 `--json` flag**（输出本身就是 JSON manifest），pipeline 直接解析 stdout。
  - `metadata`：要求 `file`, `platform`, `title`；`generated[]` 映射 `--generated`，`out` 缺省 `${file}.metadata.json`；`media metadata` **没有 `--json` flag**（实测传 `--json` 报 `unrecognized arguments: --json`）。
  - `verify`/`loudness`/`plan`/`probe` 均带 `--json` 调用。
  - `upload`：`execute:true` 需 `ackDisclosure:true`；默认 dry run；live 永远要审批（`src/tools/pipeline.ts:661-702`）。

---

## 4. trndsttr-media（`media` CLI）音乐通路逐命令测绘

本地环境：`/home/vgpnk/Projects/ytchan/.venv/bin/media`（`media 0.1.0`），`ffmpeg`/`ffprobe` **n9.0.2**，Chromium 可用（`--background auto` compose 成功）。`MEASURED`

### 4.1 平台 profile 关键字段（SOURCE）

`platforms/spotify.json`（lines 29-40 等）：
- `music.role="distributor"`, `ingestion="distributor"`, `accepted_containers=["wav","flac"]`, `audio_codecs=["pcm_s24le","pcm_s16le","flac"]`, `sample_rate=44100`, `bit_depth=24`, **`channels=2`（当前要求 stereo）**, `loudness_lufs=-14`, `true_peak_dbtp=-1`, `cover={"width":3000,"height":3000,"formats":["jpg","png"],"max_bytes":null}`, `wrap=null`；顶层 `max_bytes:null`, `max_duration_seconds:null`, `metadata.*_max_chars:null`；`generation.disclosure={field:null,value:null,surface:"none",evidence:"unavailable"}`；`generation.targets.cover={3000x3000,jpg/png,max_bytes:null,api_field:null}`。
- 注：`tests/test_audio_channels.py` 断言当前 profile 必须 stereo、mono 计划被标 `audio_transcode`、render 输出 2 声道、verify 拒绝 mono FLAC；2026-12-12 的旧证据 `evidence/ost-release-2026-12-12.json` 记录 `channels:1`（旧 profile 时代产物），**现在会转 stereo**。`SOURCE` + `MEASURED`（tests 源码）

`platforms/youtube.json`（lines 32-41 等）：
- `music.role="wrap_video"`, `ingestion="upload"`, `accepted_containers=["mp4","mov"]`, `audio_codecs=["aac"]`, `sample_rate=48000`, `bit_depth=null`, `loudness_lufs=-14`, `true_peak_dbtp=-1`, `cover={"width":3840,"height":2160,"formats":["jpg","png"],"max_bytes":52428800}`, `wrap={"frame":"landscape","container":"mp4"}`。
- 顶层 `max_bytes=274877906944`（256 GiB）, `max_duration_seconds=43200`（12 h）, `profiles.landscape=1920x1080`（default_frame landscape）, metadata title 100 / description 5000 / tags 500；`generation.disclosure={field:"status.containsSyntheticMedia", value:true, surface:"api"}`；`generation.targets.cover=3840x2160 jpg/png ≤50 MiB, api_field:"thumbnails.set"`; `clip=1920x1080 16:9 max 43200 s`。
- 其他 profile：`vimeo`, `tiktok`, `x` 为 `wrap_video`；`pornhub` 为 `unsupported`（音频被拒 exit 2）。`SOURCE` `docs/FALLBACKS.md:365-370`、`docs/platforms/README.md`

### 4.2 `media probe` / `media plan`（MEASURED 示例：3 s 48 kHz stereo MP3 合成夹具）

- `media probe track.mp3 --json`（exit 0）：`codec_name=mp3`, `sample_rate=48000`, `channels=2`, `duration=3.0`, container `mp3`。
- `media plan track.mp3 --platform spotify --json`（exit 0）：
  - `action: "audio_transcode"`；`reasons`: codec mp3 不在 spotify music.audio_codecs；container mp3 不在 accepted_containers；sample rate 48000 != 44100；bit depth 32 != 24（如有 mono 还会出现 `channels 1 != spotify music.channels 2`，`tests/test_audio_channels.py`）。
  - `decisions.kind:"audio"`, `cover/target 3000x3000`, `sample_rate:44100`, `bit_depth:24`, `channels:2`, `loudness:{lufs:-14.0,true_peak:-1.0,lra:11.0}`；`skipped`: max_duration/max_bytes unknown(null)。
  - `--clip` / `--poster-at` 对音频交付物被拒：`--clip is not supported for audio deliverables` / `--poster-at is not supported for audio deliverables`（`src/trndsttr_media/media.py:352-366`；`tests/test_media.py:413-427`）。**要 90 s 卡点需在生成时指定 90000 ms，或先用 ffmpeg 裁剪，再喂给 release/render。**
- `media plan track.mp3 --platform youtube --json`（exit 0）：
  - `action:"transcode"`；`reasons:["audio-only input wrapped on a still cover image","cover 3840x2160 -> landscape 1920x1080 (contain)"]`（若传 `--cover` 为 3000x3000 也会触发 scale 含 cover 尺寸）。
  - `decisions.kind:"wrap"`, `wrap:true`, `frame:"landscape"`, `cover/target 1920x1080`, `scale:true`, `sample_rate:48000`, `loudness:{-14,-1,11}`；`expected:{width:1920,height:1080,video_codec:"h264",audio_codec:"aac",duration:3.0}`。
  - **易误读点**：wrap plan 的 `decisions.cover` 输出的是**成片画幅 1920×1080**，不是 `music.cover` 的 3840×2160；`render` manifest 的 `cover` 才记录输入封面真实尺寸（smoke2 实测 auto 封面 3840×2160，成片 1920×1080）。`MEASURED`
- 平台角色拒绝（SOURCE `media.py:532-570`、`tests/test_media.py`）：无 `music` block 且音频输入 → `input has no video stream`；`role="unsupported"` → `<id> does not accept music deliverables`；`role="distributor"` + 视频输入 → `<id> accepts audio deliverables, not video`；`role="wrap_video"` + 音频 → `decisions.kind="wrap"`。

### 4.3 `media render`（MEASURED + SOURCE）

- 命令：`media render INPUT --platform spotify --out OUT.flac [--cover IMAGE] [--normalize] [--overwrite]`；**无 `--json` flag**（实测加 `--json` 报 `unrecognized arguments: --json`，exit 2）；成功 stdout 即 JSON manifest，失败 exit 1 且不写 manifest；`--out` 容器必须 mapped（distributor 允许 `.flac/.wav`，wrap 允许 `.mp4/.m4v/.mov`）；音频交付物不允许 `--cover`（`--cover is only used for audio-only deliverables` 适用于 video），wrap 必须 `--cover`（`cover image not found` / `wrap render requires a cover image`）。`SOURCE` `src/trndsttr_media/media.py:936-1074`
- 音频渲染 ffmpeg 参数（SOURCE `media.py:711-743`，MEASURED smoke4 manifest）：
  - `-hide_banner -nostdin -nostats -v error -y -i <src> -map 0:a:0 -vn [ -af loudnorm=I=-14:TP=-1:LRA=11 ] -c:a flac -ar 44100 -ac 2 -sample_fmt s32 -f flac <out>`
  - WAV 路径 `-c:a pcm_s24le`；FLAC 且 bit_depth>16 追加 `-sample_fmt s32`（24-bit FLAC）。
  - 注意：输出 24-bit WAV 由 FFmpeg 写 `WAVE_FORMAT_EXTENSIBLE(0xFFFE)`，Spotify 要求 `WAVE_FORMAT_PCM(0x0001)`（`docs/TOPOLOGY.md:141`、`docs/platforms/spotify.md`），**Spotify 包默认选 FLAC**。
- 渲染后验证 checks（实测 smoke）：
  - Spotify FLAC：`duration`（±0.1 s）、`deliverable_audio_codec ("flac == flac")`、`deliverable_sample_rate ("44100 == 44100 Hz")`、`audio_stream`、`container`（flac in spotify music.accepted_containers）、`audio_codec`、`channels ("2 channels == spotify music.channels 2")`、`max_bytes` skipped、`max_duration` skipped；manifest `output.probe` 记录实测 stream（flac/44100/24-bit raw/stereo）与 size。
  - YouTube wrap MP4：`dimensions`（1920x1080 == planned）、`planned_video_codec h264`、`planned_audio_codec aac`、`duration`、`deliverable_sample_rate 48000`、`video_stream`、`container mp4`、`video_codec h264`、`pix_fmt yuv420p`、`audio_codec aac`、`max_bytes`、`max_duration`（均通过；smoke2 3 s 文件 134,227 bytes，check `3.0s <= 43200s`）。
- wrap ffmpeg 参数（SOURCE `media.py:744-785`）：`-loop 1 -framerate 30 -i cover -i audio -map 0:v:0 -map 1:a:0 -vf scale=out_range=tv[,geometry] -c:v libx264 -pix_fmt yuv420p -color_range tv -crf 20 -preset medium [-af loudnorm... -t <duration>] -c:a aac -b:a 192k -ar 48000 -shortest -map_metadata 1 -movflags +faststart -f mp4 <out>`。
- 每次 render 成功写 `<out>.manifest.json`（`kind:"media-render"`, `schema_version:1`, `platform`, `command:{program,args}`, `decisions`, `cover`（若传）, `output.probe`, `checks`, `normalize`（若启用）, `action`）；失败则不写。`MEASURED`（smoke4 manifest 节选见上文输出）
- **文档冲突实测消解（loudnorm + FLAC）**：
  - `docs/USAGE.md`/`src/tools/pipeline.ts` 声称 “FLAC plus loudnorm fails on ffmpeg 9, so a spotify release package cannot use it (`[flac] invalid block size: …`)”。
  - 本机 `ffmpeg n9.0.2` 实测：3 s stereo MP3、3 s mono MP3、**180 s stereo MP3** 走 `media render --platform spotify --normalize` 全部 **exit 0**；180 s 输出 10,113,316 bytes，ffprobe 为 flac/44100/2ch/24bit/180.000 s；`media release --platform spotify --background auto --normalize` exit 0；实测归一化后短样本 `media loudness` 达 integrated -14.0 LUFS / true peak -13.1 dBFS。`MEASURED`
  - 结论：至少在 3 s/180 s 单声道/立体声与当前 FFmpeg 上该失败**未复现**；但 `--normalize` 是**单遍动态 loudnorm**，会改变动态，且文档明确说 Spotify 播放端本就会归一到 -14 LUFS（专辑级），因此**默认建议交付未归一化母带、用 `media loudness` 计量**；若使用 `--normalize` 必须按实测 LUFS/TP 验收（不能假设精确命中）。

### 4.4 `media verify`（MEASURED + SOURCE）

- `media verify FILE --platform spotify --json`：对无视频流输入按 `audio_only` 校验（仅当 `music.role=="distributor"`；否则报错 `input has no video stream; this platform needs a rendered video (media render INPUT --platform ... --cover ART --out OUT.mp4)`）。`SOURCE` `cli.py:451-476`
- 实测 Spotify FLAC exit 0：checks = `audio_stream ok`, `container ok (flac in spotify music.accepted_containers ['flac','wav'])`, `audio_codec ok (flac in ...)`, `channels ok (2 channels == ...)`, `max_bytes skipped`, `max_duration skipped`。**verify 不检查 sample_rate/bit_depth/loudness**（这些只在 render 的 `_deliverable_checks`/loudness 中显示；`verify_probe` 源码仅列 container/audio_codec/channels/max_bytes/max_duration）。
- 实测 YouTube wrap MP4 exit 0：7 项全过（video_stream/container/video_codec/pix_fmt/audio_codec/max_bytes/max_duration）。
- `media verify` 无 `--overwrite`；`--json` 可用。

### 4.5 `media loudness` & `media metadata`（MEASURED + SOURCE）

- `media loudness FILE --json`（exit 0）：执行 `ffmpeg -hide_banner -nostdin -nostats -i FILE -map 0:a:0 -af ebur128=peak=true -f null -`，解析 Summary 返回 `{kind:"media-loudness", schema_version:1, input, filter, command, integrated_lufs, integrated_threshold_lufs, loudness_range_lu, lra_threshold_lufs, lra_low_lufs, lra_high_lufs, true_peak_dbfs, note:"measurement only; no platform loudness target is asserted"}`。`SOURCE` `media.py:1123-1149`；实测 3 s sine FLAC：integrated -22.4 LUFS / LRA 20.0 / true peak -21.5 dBFS。
- `media metadata FILE --platform P --title T [--description D] [--chapters FILE.json] [--tags FILE.json] [--generated MANIFEST]... --out FILE [--overwrite]`；**没有 `--json` flag**（实测 `--json` → argparse exit 2）。`SOURCE` `cli.py:131-139,504-516`；`media.py:1295-1345`
- 实测 Spotify FLAC + 伪造 opdomp 形状 sidecar（`kind:"audio", role:"clip", synthetic:true, output.name/bytes/sha256`）exit 0：
  `synthetic_media:{declared:true, field:null, value:null, surface:"none", assets:[{role:"clip",model:"elevenlabs-music-v2",sha256:"00"}], operator_required:"spotify has no documented synthetic-media disclosure control (unavailable); the operator must disclose AI-generated content manually (e.g. in the description) per https://support.spotify.com/us/artists/article/ai-credits"}`；不带 `--generated` 时 `synthetic_media:null`。
- 实测 YouTube wrap MP4 + 同 sidecar exit 0：
  `synthetic_media:{declared:true, field:"status.containsSyntheticMedia", value:true, surface:"api", assets:[...], operator_required:null}`；checks `synthetic_media ok detail "1 synthetic asset(s); api disclosure status.containsSyntheticMedia=true"`。
- 结论：**YouTube 生成音乐必须以 `media metadata --platform youtube --generated <opdomp cue sidecar>` 生成元数据 JSON**，再交给 `media upload api --metadata-file meta.json --synthetic-media true --ack-disclosure`（见 §6）。

### 4.6 `media release`（MEASURED + SOURCE）

命令：`media release --source DIR --platform ID --out DIR [--artist NAME] [--background PATH|auto] [--cover-dir DIR] [--normalize] [--recursive] [--overwrite] --json`（`--json` 可用）。`SOURCE` `cli.py:107-128,541-550`；`release.py:329-500`

- 发现与命名（SOURCE `release.py:123-140`、`music.py`、`docs/OST-RELEASE.md`）：
  - 直接子文件排序（相对路径 ascii 排序），后缀 `.mp3/.wav/.flac/.ogg/.m4a`；`--recursive` 递归（会重复收录子目录）。
  - 标题：优先 `format.tags.title`（ffprobe，小写键），否则文件名去后缀、`_`/`-`→空格、折叠空白、不改变大小写（保留 `Ol' Fan`）。**文件名已有 `01_` 前缀会产生 `01 - 01 dawn theme.flac` 双重编号（实测 smoke3）**——建议源文件不带数字前缀或写 title tag。
  - slug：NFKD 转 ASCII 小写，非 `[a-z0-9]` 连续折叠为 `-`（非 ASCII 可清空）。
  - 交付物路径：distributor → `audio/NN - Title.flac`；wrap → `video/NN - Title.mp4`（NN 两位，按排序）。
- 封面（SOURCE `release.py:222-255`）：
  - `--cover-dir` 下精确 `<slug>.jpg|jpeg|png` 命中即复制到包 `covers/<slug><ext>`（distributor）或作为 wrap 临时封面（wrap 包不含 covers 目录）；**缺任一封面且未给 `--background` 时整批报错**：实测 smoke2 报 `media: error: cover composition requires --background PATH or --background auto (or supply every cover with --cover-dir)`。
  - `--background auto`：FFmpeg lavfi 生成确定性 1920×1920 渐变 PNG → `compose.compose_cover` via Chromium 按平台 cover target 合成（Spotify 3000×3000，YouTube 3840×2160）→ 写 `<cover>.generation.json`（smoke4 实测 `covers/01-dawn-theme.jpg.generation.json` 出现；`--cover-dir` 复制时无 generation sidecar）。
  - `--background PATH`：用给定背景图，仅缺失 slug 的曲目走 compose。
- 输出包布局（实测）：
  - Spotify（smoke3/4）：`audio/01 - <title>.flac`、`audio/...flac.manifest.json`、`covers/<slug>.jpg`、`release.json`、`release.csv`、`SHA256SUMS`。
  - YouTube（smoke2）：`video/01 - <title>.mp4`、`video/...mp4.manifest.json`、`release.json`、`release.csv`、`SHA256SUMS`。
  - `release.json`：`kind:"media-release"`, `schema_version:1`, `platform`, `artist`, `source`, `out`, `normalize`, `tracks[{index,source,title,sha256,deliverable,ok,error?}]`, `checks[{music_role,audio_files,covers,deliverables}]`, `evidence:"empirically_tested"`。
  - `release.csv`：`file,title,artist,duration_seconds,isrc,upc,explicit,language,genre`；实测 `audio/01 - 01 dawn theme.flac,01 dawn theme,Tester,3.000,,,false,,`（ISRC/UPC/language/genre 空，explicit 默认 false，duration 来自 ffprobe；工具不生成 ISRC/UPC）。
  - `SHA256SUMS`：覆盖交付物 + `.manifest.json` + covers + release.csv/json（实测 smoke4 5 行）。
  - 退出码：0 全部 ok；1 至少一轨失败（继续跑并写 report，失败轨删交付物）；2 参数/预检错误。`SOURCE` `release.py`、`docs/FALLBACKS.md:412-423`
- 生成侧车：**`release` 不调用 `media metadata`，也不复制/产出 `<deliverable>.generation.json`**（只有 render 的 `.manifest.json` 与 compose 封面的 `.generation.json`）；opdomp 生成的音频 provenance sidecar 需自行与包一起保留，并在 YouTube 上传前单独跑 `media metadata --generated`。`SOURCE` `docs/USAGE.md:1008-1012`；`MEASURED`（smoke 目录清单）

---

## 5. 如何为 `DAWN OF THE PLANET OF THE AGENTS` 构建 OST 发布包

### 5.1 Spotify（distributor 包：3000×3000 cover + FLAC）

实跑命令模板（在 `/home/vgpnk/Projects/ytchan` 下；音乐文件从 workspace 内导入 source 目录）：

```bash
# 1) 生成音乐（opdomp_audio, kind=music, model=elevenlabs-music-v2, musicLengthMs=180000, instrumental=true,
#    out="work/dawn-music/cue01.mp3" 必须在 workspace 内；实际返回格式先 probe）
# 2) 检查真实格式与计划
.venv/bin/media probe work/dawn-music/cue01.mp3 --json
.venv/bin/media plan work/dawn-music/cue01.mp3 --platform spotify --json
# 3) 单曲或整包构建（给出每轨 3000x3000 封面目录，或 --background auto 合成）
.venv/bin/media release --source work/dawn-music --platform spotify --out out/ost-spotify \
  --artist "<artist>" --background auto --json
# 或指定封面：--cover-dir work/dawn-music/covers   （命名 <title-slug>.jpg|png，slug 由文件名/title 推导）
# 4) 验收
jq '{tracks: (.tracks|length), ok: ([.tracks[]|select(.ok)]|length)}' out/ost-spotify/release.json
(cd out/ost-spotify && sha256sum -c SHA256SUMS)
.venv/bin/media verify "out/ost-spotify/audio/01 - <Title>.flac" --platform spotify --json
.venv/bin/media loudness "out/ost-spotify/audio/01 - <Title>.flac" --json
# 5) 专辑封面（单张 3000x3000，供分销商 release artwork；package 的 covers/ 是逐轨封面）
.venv/bin/media compose cover --background work/dawn-art/album-bg.jpg \
  --title "DAWN OF THE PLANET OF THE AGENTS" --platform spotify --out out/ost-spotify/album-cover.jpg
```

- 实测（smoke4，3 s 合成 MP3，`--background auto --normalize`）：`media release --platform spotify` exit 0，tracks 1/1 ok，产出 `audio/01 - 01 dawn theme.flac`（flac 44100 Hz / 24-bit / 2ch）+ `covers/01-dawn-theme.jpg`（3000×3000）+ `release.json/release.csv/SHA256SUMS`；manifest `checks` 全过；归一化后 loudness -14.0 LUFS / TP -13.1 dBFS。`MEASURED`
- Spotify 技术约束（`SOURCE` `platforms/spotify.json`、`docs/platforms/spotify.md`、Spotify 官方页面已在 profile sources 引用）：
  - FLAC 为 strongly preferred，WAV 须 `WAVE_FORMAT_PCM 0x0001`（FFmpeg 24-bit WAV 是 0xFFFE，不可用）；44.1 kHz+、24-bit（native master）、**stereo 2ch**；本 profile 固定转 44100/24-bit/2ch。
  - Loudness：Spotify 播放时归一到 -14 LUFS（ITU 1770、专辑级），母带建议 -14 integrated LUFS、TP < -1 dBTP（若 > -14 LUFS 则 < -2 dBTP）；`--normalize` 可选、单遍动态，默认交付未归一化母带即可。
  - Cover：Spotify 要求 1:1、640–10000 px、sRGB 24bpp、TIFF/PNG/JPG 无损、不放大、无嵌入色彩配置/orientation；**3000×3000 是分销商惯例值**（在 Spotify 范围内的目标），profile 输出 jpg/png。
  - 无公开上传 API：`media upload api --platform spotify` → exit 3 `unavailable`（实测输出 `Spotify ingests music only through distributors and labels; there is no public audio upload API`）；webbridge/agent-browser/Android 对音频均 `operator_required`（无 ingest 输入）；`clients/distributor.py` 仅 operator handoff（CD Baby/DistroKid/RouteNote/TuneCore 等），永远 `operator_required`。
  - 发行人工步骤：分销商 portal 上传 FLACs + 3000×3000 封面 + `release.csv` 字段（artist/title/cover/audio/explicit/language/genre/release_date/territory/rights；ISRC/UPC 由分销商分配或自带，`music.isrc_valid`/`upc_valid` 校验）；AI 披露：Spotify 无 artist-facing 音频字段，AI credits 经分销商（beta，某些分销商，逐角色，仅移动端 Song credits/Now Playing）；Spotify 5 个工作日上架、建议发售日 ≥7 天前 pitch。**不得走 Spotify for Creators 播客**：2026-12-12 旧证据 21 集被自动下架（“Content that appears to be exclusively or primarily music is automatically taken down”）。
  - Spotify `max_bytes`/`max_duration_seconds` 为 `null`（未知，不是无限）；`metadata.title/description/tags` 上限 null。

### 5.2 YouTube（把音乐包成视频）

- 方式 A（整包/单曲静止封面 wrapped video）：
  ```bash
  .venv/bin/media release --source work/dawn-music --platform youtube --out out/ost-youtube \
    --artist "<artist>" --background auto --json     # 每轨一个 video/NN - Title.mp4
  # 或单条：
  .venv/bin/media render work/dawn-music/cue01.mp3 --platform youtube \
    --cover work/dawn-art/cover.jpg --out out/trailer-score.mp4 --normalize
  ```
  实测 smoke2：YouTube release 2/2 ok，输出 H.264 yuv420p 1920×1080 + AAC 48 kHz，30fps 静止封面循环 `-shortest` 与音频等长；verify exit 0（7 项全过，`max_duration 3.0s <= 43200s`，`max_bytes` 远小于 256 GiB）。`MEASURED`
- 方式 B（90 s 预告片已有画面，需要把 cue 混入/替换）：
  - `media edit` 支持 `--sfx`（`media-sfx` JSON：`{kind:"media-sfx", schema_version:1, source_gain_db, tracks:[{file, at, duration?, gain_db?, label?}]}`），用 ffmpeg `amix normalize=0` 混合，输出 H.264 + AAC 192k 48kHz stereo；每个 track `file` 必须是存在的文件（任意音频，无后缀白名单）；`edit` 对 distributor profile 拒绝（`_video_allowed_containers` 返回空），YouTube 可用。`SOURCE` `edit.py:308-357,578-665,685-689`
  - 或者先渲染无音轨/临时画面，再用 ffmpeg 自行 mux；但最终验证走 `media verify ... --platform youtube --json`。
- YouTube 元数据与披露（MEASURED + SOURCE）：
  ```bash
  .venv/bin/media metadata out/ost-youtube/video/01\ -\ Title.mp4 --platform youtube \
    --title "01 - Title" --generated work/dawn-music/cue01.mp3.generation.json \
    --out out/ost-youtube/metadata-01.json
  # 上传（先 dry-run 预览；live 需显式 --execute --yes 且 ack disclosure；本 lane 未执行 live）
  .venv/bin/media upload api --platform youtube --file out/ost-youtube/video/01\ -\ Title.mp4 \
    --title "01 - Title" --description "<album context>" --kind video \
    --privacy private --category-id 10 --synthetic-media true \
    --metadata-file out/ost-youtube/metadata-01.json --ack-disclosure
  ```
  - 实测 `media metadata`（YouTube + sidecar）exit 0，`synthetic_media.field="status.containsSyntheticMedia"`, `value:true`, `surface:"api"`, `operator_required:null`。
  - 实测无 token 的 upload dry run 返回 `code:"unavailable"`（缺 `YOUTUBE_ACCESS_TOKEN`，`token_env_present:false`），并带回 `synthetic_media.planned_api_payload.status.containsSyntheticMedia=true`；带 `--metadata-file` 时无 `--ack-disclosure` 会被 `disclosure_unacknowledged`（`upload.py:324-345` 源码；实测 dry-run 返回 `acknowledged:false/true` 字段）；YouTube API 必须显式 `--synthetic-media true|false`，缺失则 `disclosure_unacknowledged`（`upload.py:436-443`）。
  - 其他 surface：WebBridge/agent-browser `attach` 到 Studio 后由 operator 设标题/描述/受众/AI use（Attributes → “AI use” = Yes）并手动 Publish；Android `share` 仅 YouTube app（不发布）；`media upload api` 只给 upload receipt，不保证 processing/public。
  - 规则：音频不能作为视频上传；`media upload ... --kind audio` / `--kind auto`（无视频流）在 YouTube 上被拒 `invalid_arguments`，提示 `media render SONG --platform <id> --cover ART --out OUT.mp4`。`SOURCE` `upload.py:184-208`、`docs/platforms/youtube.md`、`docs/FALLBACKS.md:6.2`
  - YouTube 视频元数据：`categoryId` 默认 `"10"` (Music)；`privacy` 必须显式 `public|unlisted|private`（2026-11-02 起省略=public）；`publishAt` 仅 `private`；标题 ≤100 无 `<`/`>`，描述 ≤5000，tags ≤500 字符；`hasPaidProductPlacement` 显式 false（2026-11-16 起无默认）；`containsSyntheticMedia=true`；生成音频即使封面为本地合成也应设 true（因音频为合成内容）。`SOURCE` `platforms/youtube.json`、`docs/platforms/youtube.md`
  - 配额冲突（未 live 复测）：`docs/platforms/youtube.md` 记 `videos.insert` 走独立 Video Uploads bucket：1 unit/调用、默认 100 uploads/day（2026-06-01 granular buckets）；`docs/OST-RELEASE.md:9` 旧文写 1600 units/10000 → 约 6/day。生产上传前以当前 Google Cloud 项目配额为准（`INFERENCE`：平台文档更新更晚，可能已生效）。

---

## 6. 时长上限、cue 数量与成本（生产标定）

### 6.1 硬上限

- 单条音乐 cue：**min 10,000 ms / max 300,000 ms = 300 s = 5 min**（live schema；300001/9000 均被拒）。`MEASURED`
- prompt：≤2000 字符（2001 拒绝）。`MEASURED` + `SOURCE`
- 输出视频（YouTube wrap）时长上限：`max_duration_seconds=43200`（12 h），300 s cue 远低于；宽高 1920×1080；文件上限 256 GiB。`SOURCE` + `MEASURED`（verify check 输出）
- Spotify 无公开 max_bytes/max_duration（null = 未知）。`SOURCE`
- 异步轮询预算：默认 `maxPollMs=1,800,000`（30 min）/任务；超过会 `Polling timed out after …ms for task …`，可调高（schema 上限 86,400,000 ms）。`SOURCE`

### 6.2 cue 数量与费用估算（按 $0.15/音频分钟 = $0.0025/s；`INFERENCE`，无最低/取整规则发布）

| 目标长度 | 300 s/条（最大） cue 数 | 180 s/条（任务指定长度） cue 数 | 费用（线性 $0.15/min） |
| --- | --- | --- | --- |
| 90 s 预告片 | 1（可直接请求 `music_length_ms=90000`；若用 180 s 生成需外部裁剪） | 1（180 s 生成后裁 90 s） | 90 s: **$0.225**；180 s cue: **$0.45** |
| 180 分钟（3 h）长片/合集 | `ceil(10800/300)=36` 条 | `10800/180=60` 条 | **$27.00**（按总时长线性，与切分无关） |
| 180 小时 saga（字面 648,000 s） | `ceil(648000/300)=2160` 条 | `648000/180=3600` 条 | **$1,620.00** |
| 21 轨 OST ≈ 90 min（参考） | 18 条 ×300 s | 30 条 ×180 s | **$13.50** |

- 单条示例价：10 s = **$0.025**；180 s = **$0.45**；300 s = **$0.75**。`INFERENCE`（由 `$0.15/minute` 单价计算；未见按秒取整/最低消费条款，属未知）。
- 说明：`mission` 中“180h saga”若实为笔误“180m saga”，取 180 分钟行（36 条 / $27.00）；两解均已列。

### 6.3 90 s 预告片推荐流程

1. 直接请求 `music_length_ms=90000`（避免裁剪损失动态/结尾），prompt 可沿用 §2 史诗 cue 描述；费用 $0.225。`INFERENCE` + dryRun 已验证机制（90000 在 10000–300000 内，仅未单独 dryRun 90000，机制同 180000）。
2. 若要求 180 s 版本：生成 180000 ms（$0.45）后在 workspace 内用 ffmpeg `-t 90` 裁出 90 s 文件，再交给 `media render/release`（**media 的音频 plan/render 不支持 `--clip`**，必须外部裁）。`SOURCE` `media.py:352-366`
3. 只有音乐无画面：`media render cue.mp3 --platform youtube --cover cover.jpg --out trailer-score.mp4 --normalize`（或用 `media release --platform youtube` 批量）。
4. 已有 90 s 预告画面：用 `media edit trailer-video.mp4 --platform youtube --timeline ... --style ... --sfx music-mix.json --out final.mp4`；`music-mix.json` 的 `tracks[0] = {file:"<cue>", at:0, duration:90, gain_db:0}`，输出含 AAC 48 kHz 立体声混音。`SOURCE` `edit.py:308-357,578-665`
5. 元数据/披露：`media metadata --platform youtube --title ... --generated <cue sidecar> --out meta.json` → `media upload api --platform youtube ... --metadata-file meta.json --synthetic-media true --ack-disclosure`（或 WebBridge attach + Studio 手动设 AI use）。

---

## 7. 生产风险、坑与未解未知

1. **输出格式未知（最大风险）**：ElevenLabs Music V2 的 `output_format` 未发布，且插件**从未付费实测过音乐**（`docs/MODELS.md:201`）。`save()` 对音频不做 magic 嗅探，默认扩展名恒为 `.mp3`；若服务端实际返回 WAV/OGG/FLAC/其他，文件扩展名会撒谎。**拿到资产后第一步必须 `media probe`/`ffprobe -show_format` 验证真实 codec/container/sample_rate/channels/duration，再进入 render/release（media 按真实探测结果转码，没问题）。** `SOURCE` + `INFERENCE`
2. **sidecar 参数缺口**：`music_length_ms` 与 `force_instrumental` 未记录在 `<out>.generation.json` 的 `request.parameters`（`audio.ts` 未把 prepared request 传入 job 管理器），只记录实测 duration 与 prompt。**生产上须在外部 manifest/笔记中保存请求参数（如本报告 §2 body）以保证 provenance 完整。** `SOURCE`（代码路径）+ `INFERENCE`
3. **付费/配额未验证**：本 lane 严禁付费调用，因此模型 entitlement 在真实提交时是否触发 `429 tier_limit_exceeded`、`quota_exceeded`、`auth_failed` 或其他 gate 未实测；`docs/MODELS.md:191-198` 记录视频曾见 429，音频只有 `byteplus-tts-2` 一次成功实测。`INFERENCE`
4. **输出路径约束**：opdomp_audio `out` 与 `outputDir` 必须在会话 workspace（`/home/vgpnk/Projects/ytchan`）内；要送 `/fast/scratch/dawn/...` 需先落 workspace 再移动（或用户级 `allowOutsideWorkspace`）。`MEASURED`
5. **重复编号/标题**：`media release` 自动加 `NN - ` 前缀；源文件若已带 `01_` 会得 `01 - 01 ...`；`release.csv` 的 title 由文件名/标签推导且不改大小写，最终展示标题应在分销商/metadata 层修正。`MEASURED`
6. **Spotify stereo 要求变更**：当前 `music.channels=2`，2026-12-12 旧 OST 证据是 mono（旧 profile）；新包将由 `media render` `-ac 2` 强制 stereo，单声道源被转 stereo（非“恢复”，只是包装）。`MEASURED`（tests/profile）+ `SOURCE`
7. **文档冲突（FLAC + loudnorm）**：opdomp USAGE/pipeline tool 文案说 ffmpeg 9 FLAC+loudnorm 必炸；本机 n9.0.2 实测 3 s/180 s 均 exit 0。仍建议默认交付不归一化母带（Spotify 会归一化；单遍 loudnorm 动态失真），若归一化则实测验收。`MEASURED` + `SOURCE`
8. **YouTube 配额文档冲突**：1 unit/100 uploads/day（新）vs 1600 units/10k ~6/day（旧 OST 文档）；上线前核实。`SOURCE`
9. **YouTube API 上传限制**：`media upload api` 需要 `YOUTUBE_ACCESS_TOKEN`（`youtube.upload` scope；captions/playlist 需 `youtube.force-ssl` 或 youtubepartner），没 token 直接 `unavailable`；AI 披露双门：metadata-file 声明的 synthetic → `--ack-disclosure` 才能 live，且 `--synthetic-media` 必须显式；browser attach 后 operator 手动设 Studio “AI use”。`MEASURED`（无 token dry-run）+ `SOURCE`
10. **Spotify 不能上传/播客绕道失败**：分销商人工流程；2026-12-12 用 Spotify for Creators 播客路线发 21 集被自动下架；不得复刻。`SOURCE` `docs/platforms/spotify.md`、`evidence/ost-upload-2026-12-12.json`
11. **`media release` 不会把 `.generation.json` 打进包、也不会调用 metadata**：YouTube 上传前单独跑 `media metadata --generated <sidecar>`；Spotify 把 AI 披露交给分销商 AI credits/人工披露（`surface:"none"` → metadata 返回 `operator_required`）。`MEASURED` + `SOURCE`
12. **Wrap plan `decisions.cover` 字段语义**：显示成片 1920×1080 而非封面 3840×2160；读取 plan 的程序别混淆。`MEASURED`
13. **`media render`/`media metadata` 不接受 `--json`**：CLI 仍输出 JSON；`media release/plan/verify/loudness/probe` 接受 `--json`。脚本/流水线调用时勿盲加。`MEASURED`
14. **未实测项汇总**：真实音乐生成一次（任务耗时、返回 assets/mime_type、duration 精度、是否截断/超长、音频通道/采样率/码率、是否内置人声残留/force_instrumental 效果、prompt 贴合度）；`opdomp_pipeline upload --execute` live 上传；YouTube/Spotify 侧最终审校与发布。全部留待生产授权后验证。

---

## 8. 实测命令与关键输出清单（可复现）

| 操作 | 命令（cwd `/home/vgpnk/Projects/ytchan` 或工具调用） | 结果 |
| --- | --- | --- |
| 目录/详情 | `opdomp_models kind=music` / `model=elevenlabs-music-v2` / `kind=music source=public` | 1 个模型；range 10000–300000；≤2000；$0.15/min；entitled true |
| 180 s dryRun | `opdomp_audio kind=music model=elevenlabs-music-v2 prompt="cosmic awe, ..." musicLengthMs=180000 instrumental=true dryRun=true` | 返回精确 body（§2.1），route `/audio/music`，uploads [] |
| 边界 dryRun | 10000 / 300000 / 180000+instrumental=false / 省略可选字段 | 全通过 |
| 拒绝 dryRun | 9000 / 300001 / prompt 2001 / 空白 prompt / format=wav / options.output_format / workspace 外 out | 均返回 `AMR invalid_arguments: …`（原文见 §2.2） |
| 环境 | `ffmpeg -version` / `ffprobe -version` / `.venv/bin/media --version` | n9.0.2 / n9.0.2 / media 0.1.0 |
| 夹具 | `ffmpeg -f lavfi -i sine=... -ac 2 -c:a libmp3lame .../track.mp3` | 48 kHz stereo 3 s MP3 |
| plan | `.venv/bin/media plan track.mp3 --platform spotify --json` | exit 0，`audio_transcode` + reasons |
| plan | `.venv/bin/media plan track.mp3 --platform youtube --json` | exit 0，`transcode`，`decisions.kind=wrap`，1920×1080 h264/aac 48k |
| render | `.venv/bin/media render track.mp3 --platform spotify --out out.flac` | exit 0，flac 44.1k/24bit/stereo，checks 全过，manifest 写出 |
| render | `.venv/bin/media render track.mp3 --platform spotify --out out-norm.flac --normalize` | exit 0（3 s 与 180 s；180 s 输出 10,113,316 bytes flac/44.1k/2ch/24bit/180.0s） |
| render | `.venv/bin/media render track.mp3 --platform youtube --cover covers/track.jpg --out out.mp4` | exit 0，h264 1920×1080 yuv420p + aac 48k，checks 全过 |
| verify | `.venv/bin/media verify out.flac --platform spotify --json` | exit 0，6 checks ok（其中 max_bytes/max_duration skipped） |
| verify | `.venv/bin/media verify wrap.mp4 --platform youtube --json` | exit 0，7 checks ok（134,227 bytes；3.0 s ≤ 43200 s） |
| loudness | `.venv/bin/media loudness out.flac --json` | exit 0，-22.4 LUFS / LRA 20.0 / TP -21.5 dBFS（原样 sine）；normalized -14.0 / -13.1 |
| release spotify | `.venv/bin/media release --source src --platform spotify --out spotify-pkg --artist Tester --cover-dir covers --json` | exit 0，1/1 ok，文件清单见 §4.6 |
| release spotify auto+normalize | `.venv/bin/media release --source src --platform spotify --out spotify-pkg --artist Tester --background auto --normalize --json` | exit 0，1/1 ok，cover 3000×3000 + `.generation.json`，flac 24-bit/44.1k/2ch |
| release youtube auto | `.venv/bin/media release --source src --platform youtube --out youtube-pkg --artist Tester --background auto --normalize --json` | exit 0，2/2 ok，video/*.mp4 h264+aac 48k，covers 3840×2160（临时） |
| release 缺封面 | `--cover-dir` 仅覆盖部分曲目 | exit 2 `cover composition requires --background PATH or --background auto (or supply every cover with --cover-dir)` |
| metadata spotify | `.venv/bin/media metadata ...flac --platform spotify --title ... --generated cue.generation.json --out meta.json` | exit 0，synthetic_media surface none + `operator_required` |
| metadata youtube | `.venv/bin/media metadata ...mp4 --platform youtube --title ... --generated cue.generation.json --out meta.json` | exit 0，synthetic_media field `status.containsSyntheticMedia`=true |
| metadata 无 --json | 上述命令加 `--json` | exit 2 `unrecognized arguments: --json` |
| upload spotify api | `.venv/bin/media upload api --platform spotify --file ...flac` | exit 3 `unavailable`（distributor-only） |
| upload youtube dry-run | `.venv/bin/media upload api --platform youtube --file ...mp4 --title ... --metadata-file meta.json --synthetic-media true` | `unavailable`（`YOUTUBE_ACCESS_TOKEN` 未设）；返回 `planned_api_payload.status.containsSyntheticMedia=true`、`acknowledged:false` |
| 无付费说明 | 全程未调用非 dryRun 的 opdomp_* 生成工具；未编辑仓库；仅本报告 + `/fast/scratch/dawn/tmp/` 临时夹具 | — |

---

## 9. 主要引用（SOURCE）

- `/home/vgpnk/.omp/plugins/node_modules/opdomp/docs/MODELS.md:177-203`（音频 async 任务、music 参数/价格/output format 未发布、从未付费运行）、`:346`
- `.../opdomp/docs/USAGE.md:391-462`（opdomp_audio 参数映射、music/SFX 示例、background job）、`:975-1012`（Spotify 音乐发布/FLAC+loudnorm 文案）、`:269-271`（dryRun 语义）
- `.../opdomp/CONTRACT.md:513-544`（sidecar 结构）、`:570-575`（不重试付费 POST / outcome_unknown）、`:586-596`（workspace containment）、`:600-603`（默认 settings）
- `.../opdomp/README.md:386,602`（音频模型与 smoke 预算）
- `.../opdomp/src/tools/audio.ts:13-17,99-100,132-280,290-345`（参数、dryRun、提交、轮询 job、输出路径与扩展名）
- `.../opdomp/src/amr/schema.ts:336-382`（audioBody、audioPaths、prepare、prompt 限制）
- `.../opdomp/src/amr/client.ts:119-137,186-211`（audio poll/download）
- `.../opdomp/src/amr/assets.ts:140,244-318`（MAX_BYTES、probeDuration、save 无音频 sniff）
- `.../opdomp/src/amr/sidecar.ts:5-42,95-139`（generation manifest 结构、原子写）
- `.../opdomp/src/amr/polling.ts`（指数退避、10s 上限、MAX_POLL_RETRIES=3）
- `.../opdomp/src/jobs.ts:144-321`（pollAndDownload、sidecar、startOrRun）
- `.../opdomp/src/results.ts:149-215`（buildGenerationManifest 字段、role clip、evidence）
- `.../opdomp/src/settings.ts:64-68`（outputDir/pollIntervalMs/maxPollMs 默认）、`src/workspace.ts`（WorkspacePathError）
- `.../opdomp/src/pipeline/index.ts:417-530`（pipeline 桥各 step）、`src/tools/pipeline.ts:520-702`
- 仓库 `platforms/spotify.json`（distributor/44100/24bit/2ch/-14/-1/3000x3000/none disclosure）、`platforms/youtube.json`（wrap_video/1920x1080/AAC 48k/3840x2160 cover/43200s/status.containsSyntheticMedia）
- 仓库 `src/trndsttr_media/media.py:352-561,711-787,795-1010,1066-1149,1194-1345`（plan/render/verify/loudness/metadata）
- 仓库 `src/trndsttr_media/release.py:30,123-140,222-255,262-323,329-500`（发现、封面、CSV、build_release）
- 仓库 `src/trndsttr_media/music.py`（AUDIO_SUFFIXES、title/slug/loudness_filter）
- 仓库 `src/trndsttr_media/cli.py:107-139,264-276,451-550`（CLI 参数/verify/loudness/metadata/release；metadata/render 无 --json）
- 仓库 `src/trndsttr_media/edit.py:1-10,308-357,578-665,685-700,928-1001`（SFX amix、media-sfx 校验、非 distributor 视频）
- 仓库 `src/trndsttr_media/upload.py:143-208,300-470`（music gate、disclosure gate、YouTube API）
- 仓库 `docs/OST-RELEASE.md`、`docs/platforms/spotify.md`、`docs/platforms/youtube.md`、`docs/FALLBACKS.md:345-530`、`docs/TOPOLOGY.md:141`、`tests/test_audio_channels.py`、`evidence/ost-release-2026-12-12.json`、`evidence/ost-upload-2026-12-12.json`
- Spotify 官方引用（profile sources，accessed 2026-12-12）：`https://support.spotify.com/us/artists/article/getting-music-on-spotify`、`.../audio-file-formats`、`.../loudness-normalization`、`.../cover-art-requirements`、`.../ai-credits`
- YouTube 官方引用（profile sources，accessed 2026-12-09/12）：`https://developers.google.com/youtube/v3/docs/videos/insert`、`https://support.google.com/youtube/troubleshooter/2888402`、`https://support.google.com/youtube/answer/4603579`
