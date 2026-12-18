# Lane 05 — Audio / Speech 生产侦察（elevenlabs-v3 × byteplus-tts-2）

日期：2026-12-17。范围：只读侦察 + 免费 dryRun；**零付费调用、零仓库修改**。
工具实测环境：本会话 `opdomp_models` / `opdomp_audio` 均可用（已实际调用）。插件源码/文档：`/home/vgpnk/.omp/plugins/node_modules/opdomp/`。仓库：`/home/vgpnk/Projects/ytchan`。

---

## 0. 生产阻塞项（先看这个）

| 结论 | 证据 | 分级 |
|---|---|---|
| **今日（2026-12-17）两个语音模型在 AMR 上都因 402 quota_exceeded 失败**：`byteplus-tts-2`（job `dbfd58ed0f3d4b34b1b358329e33b23b`, run `mr-018`, 01:44:58Z→01:46:03Z）与 `elevenlabs-v3`（job `7b2ba556405743729fac973922dcb038`, run `mr-019`, 01:46:03Z→01:47:11Z），`asset_id: null`。 | `evidence/opd-andypip-demo-2026-12-17.json`（jq 读取 model==elevenlabs-v3/byteplus-tts-2 对象） | MEASURED（仓库内证据） |
| 仓库 CLI `.venv/bin/media generate` **只有 image / video 两种 kind**（`media generate --help` 输出：`models / image / video`），**没有 audio/speech 子命令**。语音只能走 `opdomp_audio` 工具或直连 AMR `/api/v1/media/audio/speech`。 | `.venv/bin/media generate --help`（exit 0） | MEASURED |
| 仓库现有文档明确写 "Native audio and 3D entries (`elevenlabs-v3`, …) have no unlimited badge and were not run." | `docs/GENERATION.md:52`、`docs/VERIFICATION.md:120`、`research/opendesign/live-unlimited-2026-12-11.md:31` | SOURCE |
| 没有任何付费语音调用成功留下的真实音频样本（仅 2026-12-11 一条 byteplus 18 字符短英文 MP3 记录：24 kHz mono 2.040 s / 16,365 bytes，见 `docs/MODELS.md:196-199`，该 evidence 文件未在本次核实）；ElevenLabs v3 至今 `environment_observed` 而非 `empirically_tested`。 | `docs/MODELS.md:191-199` | SOURCE |

> 生产决策含义：在 quota 恢复前，语音轨**无法真实下单**；下面的 schema/dryRun 结论可用于提前搭好管线与参数，但须准备兜底（本地 TTS / 字幕 / 或申请额度）。

---

## 1. 两个模型的权威 schema（来自 `opdomp_models` 实时调用）

### 1.1 `elevenlabs-v3`（`audio_speech`，名称 "ElevenLabs V3"）
- 描述文：`Expressive, high-naturalness multilingual text-to-speech synthesis ($0.08/1K characters).`（注意：与下面价格不一致）
- Endpoint：`POST /api/v1/media/audio/speech`（工具内部 route 简写 `/audio/speech`）
- 必需：`model` (const `elevenlabs-v3`)、`voice` (enum)、`parameters` (object)、`parameters.text` (string, minLength 1)
- 可选 `parameters` 字段：
  - `language_code`: string, **minLength 2**（无 enum；非 ISO 枚举校验）
  - `seed`: integer, minimum 0
  - `voice_settings.speed`: number **0.7..1.2**
  - `voice_settings.style`: number **0..1**
  - `voice_settings.stability`: number **0..1**
  - `voice_settings.similarity_boost`: number **0..1**
  - `voice_settings.use_speaker_boost`: boolean
- `limits.max_prompt_length`: **5000**（字符/码点）
- `capabilities`: `{}`（空）
- **没有发布 `output_format` / `audio_params`**（因此工具层拒绝传 `format`）。
- 7 个合法 voice id（catalog 顺序）：
  1. `21m00Tcm4TlvDq8ikWAM`
  2. `EXAVITQu4vr4xnSDxMaL`
  3. `ErXwobaYiN019PkySvjV`
  4. `pNInz6obpgDQGcFmaJgB`
  5. `JBFqnCBsd6RMkjVDRZzb`
  6. `nPczCjzI2devNBz1zQrb`
  7. `pFZP5JQG7iQjIQuC4Bku`
- 价格不一致：
  - `opdomp_models` description：$0.08 / 1K chars
  - `test-fixtures/public-media-catalog.json` `pricing.display`：`$0.1 / 1K characters`（unit `per_1000_characters`）
  - `docs/MODELS.md:192`：$0.10 / 1K characters
  → 保守按 **$0.10/1K** 预算。
- 分级：MEASURED（`opdomp_models {model:"elevenlabs-v3"}` 实时返回）+ SOURCE（fixture/MODELS.md）。

### 1.2 `byteplus-tts-2`（`audio_speech`，名称 "BytePlus Seed Speech"）
- 描述文：`Low-cost, fast multilingual text-to-speech synthesis ($0.03/1K characters).`
- Endpoint：`POST /api/v1/media/audio/speech`
- 必需：`model` (const `byteplus-tts-2`)、`voice` (enum)、`parameters` (object)、`parameters.text` (string, minLength 1)
- 可选 `parameters.audio_params`（object，default mp3）：
  - `format`: enum `mp3 | wav | pcm | ogg_opus`，default `mp3`
  - `sample_rate`: enum **8000, 16000, 22050, 24000, 32000, 44100, 48000**
  - `speech_rate`: integer **-50..100**
  - `loudness_rate`: integer **-50..100**
- **不发布** `language_code`、`seed`、`voice_settings`、`output_format`（实测 `languageCode:"en"` 被拒绝，见 §4）。
- `limits.max_prompt_length`: **1024**
- 10 个合法 voice id：
  - 中文 7：`zh_female_vv_uranus_bigtts`, `zh_male_m191_uranus_bigtts`, `zh_female_xiaohe_uranus_bigtts`, `zh_female_xiaoxue_uranus_bigtts`, `zh_female_liuchangnv_uranus_bigtts`, `zh_female_tianmeitaozi_uranus_bigtts`, `zh_female_yuanqi_uranus_bigtts`
  - 英文 3：`en_female_stokie_uranus_bigtts`, `en_male_tim_uranus_bigtts`, `en_female_jenny_uranus_bigtts`
- 价格：$0.03 / 1K characters（description 与 fixture 一致）。
- 分级：MEASURED（`opdomp_models {model:"byteplus-tts-2"}`）+ SOURCE。

---

## 2. 关键调用陷阱（这次实测最有价值的发现）

### 2.1 `voiceSettings` 必须用 camelCase：`similarityBoost` / `useSpeakerBoost`
- `opdomp_audio` 的 Zod 参数定义只接受 `speed`, `style`, `stability`, `similarityBoost`, `useSpeakerBoost`（`src/tools/audio.ts:131-144`）；传入 snake_case `similarity_boost` / `use_speaker_boost` 会被 **静默丢弃**（Zod 默认 strip，不报错）。
- 实测：传入 `{stability:0.35, similarity_boost:0.8, style:0.6, use_speaker_boost:true, speed:0.95}` 时 dryRun body 只剩 `{speed:0.95, style:0.6, stability:0.35}`。
- 实测：传入 `{stability:0.35, similarityBoost:0.8, style:0.6, useSpeakerBoost:true, speed:0.95}` 时 body 正确得到 `{speed:0.95, style:0.6, stability:0.35, similarity_boost:0.8, use_speaker_boost:true}`。
- 或者用 `options.voice_settings` 以 snake_case 直接透传（也实测通过）；但 named 与 `options` 同时给同一 leaf 会被拒绝：`` `options.voice_settings.stability` conflicts with named parameter `voiceSettings.stability`; pass only one of them. ``
- 注意：lane 任务里给的 voiceSettings 就是 snake_case 形式；**生产调用必须改写为 camelCase named keys 或走 `options.voice_settings`**，否则 similarity_boost 和 use_speaker_boost 会无声丢失。
- 分级：MEASURED（dryRun 返回体）+ SOURCE（`src/tools/audio.ts:139-144, 205-216`、`docs/USAGE.md` 表格）。

### 2.2 角色/范围校验的报错粒度粗
- `voiceSettings.speed: 1.5`、`similarityBoost: 1.5`、`languageCode: "e"`（长度<2）统一报：`AMR invalid_arguments: request does not satisfy the selected model's input schema`（不指明具体字段）。
- 分级：MEASURED。

### 2.3 ElevenLabs 不接受 `format`
- 传 `format:"mp3"` 报：`AMR invalid_arguments: model does not publish parameters.output_format`（exit 错误）。schema 无 `output_format`/`audio_params`，`audioBody` 会把它放到 `parameters.output_format` 后被 `assertPublished` 拒绝（`src/amr/schema.ts:344-347`）。
- 输出格式行为：catalog 未发布；插件 e2e fake 期望 `mime: "audio/mpeg"`（`test/e2e/tool-audio.e2e.test.ts:122`）；默认输出路径扩展名在工具层按 `params.format ?? "mp3"` 推导为 `.mp3`（`src/tools/audio.ts:222-225`）。真实 provider 的 mime/采样率**未知**（INFERENCE：ElevenLabs 默认 MP3）。
- 分级：MEASURED（拒绝信息）+ SOURCE（源码/测试）+ INFERENCE（真实 mime）。

### 2.4 BytePlus 不接受 `languageCode` / `seed` / `voice_settings`
- `languageCode:"en"` 报：`AMR invalid_arguments: model does not publish parameters.language_code`。
- 语言只能通过选择 `zh_*` / `en_*` voice id 控制，无显式 language 参数。
- 分级：MEASURED + SOURCE。

### 2.5 Prompt 超限与空 prompt
- 超限（实测：byteplus 1030 个字符 > 1024）报：`AMR invalid_arguments: empty prompt or model prompt limit exceeded`（`src/amr/schema.ts:364-366`）。
- 长度按 `[...prompt].length`（码点）计算对 inline 阈值判定（`src/tools/audio.ts:240`），`prepare` 内 `length(req.prompt)` 校验上限。
- 分级：MEASURED + SOURCE。

---

## 3. 2 句电影旁白 dryRun 实测（精确请求体）

测试台词（112 字符，UTF-8 112 bytes）：
`Before the first word, there was the monolith. It stood silent under the cold stars, waiting for a mind to wake.`

### 3.1 三个 ElevenLabs voice + 规定 voiceSettings（camelCase 修正版）
工具调用参数（三者相同，仅 voice 不同）：
```json
{
  "kind": "speech",
  "model": "elevenlabs-v3",
  "prompt": "Before the first word, there was the monolith. It stood silent under the cold stars, waiting for a mind to wake.",
  "voice": "<VOICE>",
  "voiceSettings": {"stability": 0.35, "similarityBoost": 0.8, "style": 0.6, "useSpeakerBoost": true, "speed": 0.95},
  "dryRun": true
}
```
三个 voice（`pNInz6obpgDQGcFmaJgB`、`nPczCjzI2devNBz1zQrb`、`21m00Tcm4TlvDq8ikWAM`）均 exit 0，返回相同结构 body（route `/audio/speech`，uploads `[]`）：
```json
{
  "model": "elevenlabs-v3",
  "voice": "<VOICE>",
  "parameters": {
    "voice_settings": {
      "speed": 0.95,
      "style": 0.6,
      "stability": 0.35,
      "similarity_boost": 0.8,
      "use_speaker_boost": true
    },
    "text": "Before the first word, there was the monolith. It stood silent under the cold stars, waiting for a mind to wake."
  }
}
```
加上 `languageCode:"en"` 与 `seed:7`（另一次 dryRun，voice `JBFqnCBsd6RMkjVDRZzb`）得到：
```json
{
  "model": "elevenlabs-v3",
  "voice": "JBFqnCBsd6RMkjVDRZzb",
  "parameters": {
    "language_code": "en",
    "seed": 7,
    "voice_settings": {"speed": 0.95, "style": 0.6, "stability": 0.35, "similarity_boost": 0.8, "use_speaker_boost": true},
    "text": "Before the first word, there was the monolith. It stood silent under the cold stars, waiting for a mind to wake."
  }
}
```
- 成本估算：112/1000 × $0.10 ≈ **$0.0112**（按描述 $0.08 则 $0.0090）。
- 分级：MEASURED（dryRun 输出，exit 0）。

### 3.2 原始 snake_case voiceSettings 的 dryRun（复现 lane 要求）
调用 `voiceSettings: {stability:0.35, similarity_boost:0.8, style:0.6, use_speaker_boost:true, speed:0.95}`：
- 对 `pNInz6obpgDQGcFmaJgB`、`nPczCjzI2devNBz1zQrb`、`21m00Tcm4TlvDq8ikWAM`（以及对 `JBFqnCBsd6RMkjVDRZzb`）全部 exit 0，但 body 的 `voice_settings` **只有** `{"speed":0.95,"style":0.6,"stability":0.35}` — `similarity_boost` 与 `use_speaker_boost` 被静默丢弃。
- 分级：MEASURED。

### 3.3 BytePlus dryRun
- 调用：`voice:"en_male_tim_uranus_bigtts"`, `format:"mp3"`, `sampleRate:24000`, `speechRate:0`, `loudnessRate:0`, `dryRun:true` → exit 0：
```json
{
  "model": "byteplus-tts-2",
  "voice": "en_male_tim_uranus_bigtts",
  "parameters": {
    "audio_params": {"sample_rate": 24000, "speech_rate": 0, "loudness_rate": 0, "format": "mp3"},
    "text": "Before the first word, there was the monolith. It stood silent under the cold stars, waiting for a mind to wake."
  }
}
```
- 另一条：`voice:"en_female_jenny_uranus_bigtts"`, `format:"wav"`, `sampleRate:44100`, `speechRate:-15`, `loudnessRate:5` → 正确映射 `audio_params: {sample_rate:44100, speech_rate:-15, loudness_rate:5, format:"wav"}`；默认输出扩展名将按 format 变为 `.wav`（`src/tools/audio.ts:222-225`；e2e 测试 `test/e2e/tool-audio.e2e.test.ts:170-215` 验证）。
- `voice:"zh_female_vv_uranus_bigtts"`, `format:"ogg_opus"` → `audio_params:{format:"ogg_opus"}`，默认扩展名 `.ogg`。
- 成本估算：112/1000 × $0.03 ≈ **$0.0034**。
- 分级：MEASURED（dryRun 输出，exit 0）+ SOURCE。

---

## 4. 拒绝用例汇总（全部实测，零付费）

| 调用 | 返回错误（原文） | 分级 |
|---|---|---|
| EL `voice:"not_a_real_voice"` | `AMR invalid_arguments: elevenlabs-v3: voice "not_a_real_voice" is not published. Published voice ids: 21m00Tcm4TlvDq8ikWAM, EXAVITQu4vr4xnSDxMaL, ErXwobaYiN019PkySvjV, pNInz6obpgDQGcFmaJgB, JBFqnCBsd6RMkjVDRZzb, nPczCjzI2devNBz1zQrb, pFZP5JQG7iQjIQuC4Bku` | MEASURED |
| EL 缺 voice | `AMR invalid_arguments: elevenlabs-v3: a voice is required. Published voice ids: …（同上7个）` | MEASURED |
| byteplus 缺 voice | `AMR invalid_arguments: byteplus-tts-2: a voice is required. Published voice ids: zh_female_vv_uranus_bigtts, zh_male_m191_uranus_bigtts, zh_female_xiaohe_uranus_bigtts, zh_female_xiaoxue_uranus_bigtts, zh_female_liuchangnv_uranus_bigtts, zh_female_tianmeitaozi_uranus_bigtts, zh_female_yuanqi_uranus_bigtts, en_female_stokie_uranus_bigtts, en_male_tim_uranus_bigtts, en_female_jenny_uranus_bigtts` | MEASURED |
| EL `format:"mp3"` | `AMR invalid_arguments: model does not publish parameters.output_format` | MEASURED |
| byteplus `languageCode:"en"` | `AMR invalid_arguments: model does not publish parameters.language_code` | MEASURED |
| EL `voiceSettings.speed:1.5` | `AMR invalid_arguments: request does not satisfy the selected model's input schema` | MEASURED |
| EL `voiceSettings.similarityBoost:1.5` | `AMR invalid_arguments: request does not satisfy the selected model's input schema` | MEASURED |
| EL `languageCode:"e"` | `AMR invalid_arguments: request does not satisfy the selected model's input schema` | MEASURED |
| byteplus prompt 1030 字符 | `AMR invalid_arguments: empty prompt or model prompt limit exceeded` | MEASURED |
| EL named `voiceSettings.stability` + `options.voice_settings.stability` | `` AMR invalid_arguments: `options.voice_settings.stability` conflicts with named parameter `voiceSettings.stability`; pass only one of them. `` | MEASURED |

---

## 5. 输出/文件/血缘行为（源码 + 测试）

- Speech 请求体结构：`{model, voice?, parameters:{text, ...}}`（`src/amr/schema.ts:331-350`）。`voice` 在顶层，不在 `parameters` 内。
- 短语音（`prompt 码点数 ≤ max_prompt_length`）优先 inline 执行，否则后台 job；两个模型的上限（1024 / 5000）都在 inline 路径内（`src/tools/audio.ts:232-242, 246`；`docs/USAGE.md` 同节）。因此 112 字符旁白是 inline 返回 `mediaPath/mime/sidecar`。
- 默认输出路径：按 `format ?? "mp3"` 的扩展名（`audio/vnd…` 前缀剥除，未知 token 回落 `.mp3`；`ogg_opus→.ogg`），写入 workspace `outputDir`；no-overwrite 规则适用（`docs/USAGE.md`、`src/tools/audio.ts:222-225`）。
- 生成后写 `<asset>.generation.json` sidecar（`buildGenerationManifest`，`src/results.ts:134-206`）：`kind:"audio"`, `provider:"amr"`, `model`, `request.prompt`, `request.seed`（若任务结果里有）、`request.output_format`（仅当实际请求含它——所以 EL 无、byteplus 走 `parameters.audio_params.format` 时 request 顶层实际没有 `output_format`，见 `src/amr/schema.ts:344-345` 放进 audio_params，**不会**出现在 manifest.request.output_format；整个实际请求会作为 `parameters` 记录），`output.{name,sha256,bytes,width,height,duration_seconds,postprocess}`, `synthetic:true`, `evidence:"empirically_tested"`, `opdomp.tool:"opdomp_audio"`, `transport:"native"`。`seed` 不作为独立 sidecar 字段（只可能在 manifest `request.seed` 里，来自 `params.seed ?? actual.seed`）。
- 分级：SOURCE（源码/文档/测试）。

---

## 6. 音色能力与选角判断（2001 HAL / 全知旁白 vs 年轻 agent）

**事实层（SOURCE / MEASURED）：**
- Catalog 只给 voice id，**不提供**音色名、性别、语言、风格描述或试听样本（`opdomp_models` 返回 `voices` + `capabilities:{}`）。
- 仓库研究文档记录 OpenDesign 前端对 `opendesign:elevenlabs-v3` 的 `voice` 字段给出 6 个 choice 名称：**Rachel / George / Sarah / Adam / Brian / Lily** + `allowCustom:true`（`research/opendesign/opengame-models.md:528`，来自本地纯函数断言，注明"不构成对 AMR API 可用性的验证"）。7 个 AMR id 与这 6 个名称的对应关系文档中**不存在**。
- 按 ElevenLabs 公开默认 voice library 的常识映射（**INFERENCE，未在本次实测验证，且当前 402 无法实测试听**）：
  - `21m00Tcm4TlvDq8ikWAM` = Rachel（女声，冷静清晰美音）
  - `EXAVITQu4vr4xnSDxMaL` = Sarah/Bella（女声，柔和）
  - `ErXwobaYiN019PkySvjV` = Antoni（男声，温暖清晰）
  - `pNInz6obpgDQGcFmaJgB` = Adam（男声，低沉叙事/旁白感）
  - `JBFqnCBsd6RMkjVDRZzb` = George（男声，成熟沉稳）
  - `nPczCjzI2devNBz1zQrb` = Brian（男声，深沉共鸣/权威）
  - `pFZP5JQG7iQjIQuC4Bku` = Lily（女声，英式明亮）
- BytePlus 10 个 id 无任何名称/性别元数据，仅从命名可推断：7 个 `zh_female_*`、1 个 `zh_male_m191`，英文 3 个：`en_male_tim_uranus_bigtts`（男）、`en_female_stokie_uranus_bigtts`（女）、`en_female_jenny_uranus_bigtts`（女）。音色质量/口音未知。
- 分级：名称存在性 SOURCE；id→名称及音色特征 INFERENCE；byteplus 性别推断 INFERENCE。

**建议（INFERENCE，须在 quotas 恢复后试听验证）：**
- **2001 式 HAL / 全知冷峻旁白**：`elevenlabs-v3` 优先试 `nPczCjzI2devNBz1zQrb`（Brian，最低沉权威）、次选 `pNInz6obpgDQGcFmaJgB`（Adam，叙事男声）、三选 `JBFqnCBsd6RMkjVDRZzb`（George，成熟稳）。配合 `voiceSettings {stability:0.35, similarityBoost:0.8, style:0.6, useSpeakerBoost:true, speed:0.95}` + `languageCode:"en"` + 固定 `seed`；`style:0.6` 偏表现力，若希望 HAL 式无情绪平稳，可把 `style` 降到 0.2–0.3、`stability` 升到 0.5–0.7（INFERENCE，未实测）。
- **年轻 agent 角色**：`elevenlabs-v3` 声库在该 7 个 id 内没有明确"年轻"标签；可试 `ErXwobaYiN019PkySvjV`（Antoni，较轻男声）或女性 `EXAVITQu4vr4xnSDxMaL` / `pFZP5JQG7iQjIQuC4Bku`，并提高 `speed`（1.05–1.12，上限 1.2）降低 `stability`（0.25–0.35）。**真正的年龄感差异无法在当前 schema 下保证**；`byteplus-tts-2` 英文只有 3 个 voice（1 男 2 女），无风格参数，适合做低成本占位/对白草稿，不适合做差异化主角音色。
- **成本权衡**：同一 112 字符台词，EL ≈ $0.0112 vs byteplus ≈ $0.0034（约 3.3×）；EL 上限 5000 字符适合整段旁白，byteplus 1024 字符只够短句。两者在当前 quota 状态下均不可用（402）。

---

## 7. 复现命令（本次实际运行）

- `opdomp_models {model:"elevenlabs-v3"}` → 返回 §1.1 schema。
- `opdomp_models {model:"byteplus-tts-2"}` → 返回 §1.2 schema。
- `opdomp_audio {kind:"speech", model:"elevenlabs-v3", prompt:"Before the first word, …", voice:"pNInz6obpgDQGcFmaJgB"|"nPczCjzI2devNBz1zQrb"|"21m00Tcm4TlvDq8ikWAM", voiceSettings:{stability:0.35, similarityBoost:0.8, style:0.6, useSpeakerBoost:true, speed:0.95}, dryRun:true}` → exit 0，见 §3.1。
- 同上但 `voiceSettings` 用 snake_case `similarity_boost`/`use_speaker_boost` → exit 0 但字段被丢弃，见 §2.1。
- `opdomp_audio {kind:"speech", model:"byteplus-tts-2", prompt:同上, voice:"en_male_tim_uranus_bigtts", format:"mp3", sampleRate:24000, speechRate:0, loudnessRate:0, dryRun:true}` → exit 0，见 §3.3。
- 拒绝用例：见 §4 表。
- 仓库读取：`sed -n 1,420p /home/vgpnk/.omp/plugins/node_modules/opdomp/src/tools/audio.ts`；`sed -n 280,400p .../src/amr/schema.ts`；`sed -n 1,380p .../test/e2e/tool-audio.e2e.test.ts`；`jq` 读取 `evidence/opd-andypip-demo-2026-12-17.json` 与 `test-fixtures/public-media-catalog.json`；`.venv/bin/media generate --help`（exit 0，仅 image/video）。
- 零付费调用：所有 `opdomp_audio` 调用均 `dryRun:true`；未调用 `opdomp_image/video/3d/pipeline`；未修改仓库文件。

---

## 8. 未决 / 未知项
1. **Quota 状态**（402 今日两次）何时恢复：未知，阻塞真实试听与输出 mime/采样率实测。
2. **ElevenLabs 真实输出容器/采样率/码率**：schema 未发布；只能按 `.mp3`/`audio/mpeg` 预期（INFERENCE）。
3. **每个 voice id 的真实音色/性别/口音**：catalog 无元数据；只有 6 个名称存在于前端研究文档，id→名称映射未验证。
4. **`audio_outcome_unknown`**：文档称若出现该错误可能已计费，需先查原 task 再用 `opdomp_status`（`docs/MODELS.md:182-188`）；本次无付费调用未触发。
5. **`media` CLI 无 audio 子命令**：若制作流程统一走 `media` CLI，需要主 agent 决定是否用 `opdomp_audio` 作为语音生成的唯一入口。
