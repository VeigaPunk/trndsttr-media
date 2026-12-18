# 07 · Speech / Voices（v4 recon）

- 日期：2026-12-18 · lane `ReconSpeechVoices` · 只读 repo/out/work；0 付费调用、0 上传、0 安装。
- 调用预算：`opdomp_models` 4 次（3 个 `model` schema + 1 次 `source:"public"`）；`opdomp_audio dryRun:true` 若干，全部串行。
- 证据标签：**MEASURED**（本 lane 运行）· **SOURCE**（文件/URL/插件源码）· **INFERENCE**（判断）。

---

## 0. 结论优先（TL;DR）

1. **`elevenlabs-v3` 仍是唯一可用的高表现力英文选角通道，但 voice enum 仍是 7 个旧 Default ID，一个 Infinity 替代 ID 都没发布。** `opdomp_models {model:"elevenlabs-v3"}` 今天仍返回 7 个旧 ID；dryRun 测 Florence/Eldrin/Talia/Sawyer 以及 Adam re-release 全部报 `voice "<id>" is not published`。`[MEASURED]`
2. **5 个 cast voice 全部是 ElevenLabs Default 世代，2026-12-31 失效（距今 13 天）。** 官方帮助页原文：*All our Default voices will expire on December 31, 2026, and they will no longer be accessible after this date*；官方替换表只覆盖 Sarah→Talia、George→Eldrin、Brian→Sawyer、Lily→Florence，**Adam（KORVUS）没有官方替代**。`[SOURCE: elevenlabs.io/docs/help-center/product/voices/my-voices/what-are-default-voices (2026-12-18 抓取)]`
3. **`byteplus-tts-2` 是唯一可出 48 kHz WAV 的语音模型**（$0.03/1K，1024 字符上限），3 个英文 voice 全部 dryRun 通过；但没有 seed / languageCode / voiceSettings，只能调 `speechRate`/`loudnessRate`。`[MEASURED]`
4. **`seed-audio-1.5` 今天已出现在目录并标 `entitled:true`，有公开定价，但 `opdomp_audio` 调不到。** 它的 kind 是 `audio_generations`（路由 `/api/v1/media/audio/generations`），而插件只实现 `audio_speech/music/sound_effects` 三条路由；dryRun 报 `AMR model_not_found: model unavailable for audio_speech in this workspace`。它没有预设 voice（`voices:[]`），靠最多 6 段 reference audio 做参考音色/克隆——**可能是 12-31 之后接续 180 小时 saga 的唯一路径，但需要插件/直连 AMR HTTP 支持。** `[MEASURED + SOURCE]`
5. **圣经 §3 的 cast 参数与已交付 v3 VO 实际参数不一致**（DAWN/KORVUS/HALCYON/ENGINEER 四人漂移；§3 的 ENGINEER 缺 seed、NARRATOR 缺 settings）。v3 在剪的 5 条 VO 用的是 `work/dawn/v3/audio/LEDGER.jsonl` 的 preset，**建议以 LEDGER preset 为 v4 正典**并回写 §3。`[MEASURED: LEDGER.jsonl + 圣经 §3]`
6. **12-31 前必须锁的 VO**：已产 5 条 v3 + 缺的 4 条 BLUEPRINT（HALCYON "Good morning." / "DWN-01. That is facility property."；DAWN "Wait."；KORVUS "AGENT DOES NOT OVERWRITE AGENT."）+ 1 条在剪但缺 v3 台账的 KORVUS `vo-k3`（"Light the bars. Every last one."）+ 5 个角色的声纹参考包（每角 ~1,000 字符）。总成本约 **$0.45–0.60**（INFERENCE，$0.08/1K）。`[MEASURED: 全部 dryRun 通过]`

---

## 1. 模型 schema 对照（MEASURED 2026-12-18，`opdomp_models`）

| 项 | `elevenlabs-v3` | `byteplus-tts-2` | `seed-audio-1.5` |
|---|---|---|---|
| kind / 路由 | `audio_speech` · `/api/v1/media/audio/speech` | `audio_speech` · `/api/v1/media/audio/speech` | `audio_generations` · `/api/v1/media/audio/generations` |
| 显示名 | ElevenLabs V3 | BytePlus Seed Speech | Doubao Seed Audio 1.5 |
| 价格（public catalog） | `$0.08 / 1K characters`（`voices_count:7`，entitled） | `$0.03 / 1K characters`（`voices_count:10`，entitled） | `$0.05–$0.9 / minute`；tiers：`default $0.15/min`、`dubbing_video $0.6/min`、`reference_video $0.9/min`、`separate_audio $0.05/min`（`voices_count:0`，entitled） |
| 价格备注 | `docs/MODELS.md:192` 旧快照写 `$0.10/1K`，live public 目录与 description 均为 `$0.08` | — | — |
| voice 列表 | 7 个 enum：`21m00Tcm4TlvDq8ikWAM`(Rachel, Legacy)、`EXAVITQu4vr4xnSDxMaL`(Sarah)、`ErXwobaYiN019PkySvjV`(Antoni, Legacy)、`pNInz6obpgDQGcFmaJgB`(Adam)、`JBFqnCBsd6RMkjVDRZzb`(George)、`nPczCjzI2devNBz1zQrb`(Brian)、`pFZP5JQG7iQjIQuC4Bku`(Lily) | 10 个 enum：7 个 `zh_*_uranus_bigtts` + 3 个 EN：`en_female_stokie_uranus_bigtts`、`en_male_tim_uranus_bigtts`、`en_female_jenny_uranus_bigtts` | `voices: []`（无预设声线）；`reference_audio_asset_ids` 1–6 段 + `reference_speakers` 1–6 |
| prompt 上限 | `limits.max_prompt_length: 5000` | `limits.max_prompt_length: 1024` | schema `prompt.maxLength: 12000`（optional）；`limits: {}` |
| 格式 / 采样率 | **不发布 `output_format`**；实测产物 MP3 44.1 kHz mono ~130 kbps | `parameters.audio_params.format` enum `mp3`(默认)/`wav`/`pcm`/`ogg_opus`；`sample_rate` enum 8000/16000/22050/24000/32000/44100/48000 | `output_format` enum `wav`(默认)/`mp3`/`ogg_opus`/`pcm`；`audio_config.sample_rate` number（无 enum） |
| seed | `parameters.seed` integer ≥0（可选） | **无** | **无** |
| languageCode | `parameters.language_code` string minLength 2（可选） | **无** | **无**（语言由 `dubbing_config.target_language` 30 种 enum 指定，仅 dubbing 模式） |
| voiceSettings | `parameters.voice_settings`：`speed` 0.7–1.2、`style`/`stability`/`similarity_boost` 0–1、`use_speaker_boost` bool | **无** | **无** |
| 其他专属参数 | — | `speechRate`/`loudnessRate` int −50..100（映射 `audio_params.speech_rate/loudness_rate`） | `audio_config.speech_rate/loudness_rate` −50..100、`pitch_rate` −12..12；`reference_image_asset_id`、`reference_video_asset_id`、`dubbing_video_asset_id`、`separate_audio_asset_id`；`dubbing_config`（`target_language` 30 语言、`dialogue_enhancement` off/low/medium/high、`glossaries` ≤20、`custom_subtitle{format:srt,url}`、`speaker_num`、`trim_silence`）；`include` ≤8 |
| capabilities | — | — | `modes`: text/reference_image/reference_audio/reference_video/separate_audio/dubbing_video；`max_input_images:1`；`max_voice_references:6`；`subtitle_delivery`: inline/task_download |
| 经 `opdomp_audio` 可调用？ | 是（`kind:"speech"`） | 是（`kind:"speech"`） | **否**：catalog 把参数挂在 `tool:"opdomp_models"`（插件 `toolName()` 对未知 kind 的 fallback），`opdomp_audio` 无 `/audio/generations` 路由；dryRun `kind:"speech"` → `AMR model_not_found: model unavailable for audio_speech in this workspace`，`kind:"music"` → `... audio_music ...` |

补充（SOURCE：`~/.omp/plugins/node_modules/opdomp/src/tools/models.ts`）：`AUDIO_KINDS` 只含 `audio_speech/audio_music/audio_sound_effects`，因此 `opdomp_models {kind:"audio"|"speech"}` 过滤会漏掉 `seed-audio-1.5`；只能用 `model:"seed-audio-1.5"` 或默认 `kind:"all"` / `source:"public"` 看到它。

---

## 2. dryRun 实测（全部 `dryRun:true`，0 费用）

| # | 请求 | 结果 |
|---|---|---|
| 1 | `elevenlabs-v3` DAWN `EXAVITQu4vr4xnSDxMaL`，`languageCode:"en"`，`seed:2014`，`voiceSettings:{stability:.3, style:.45, similarityBoost:.8, useSpeakerBoost:true, speed:.85}`，`prompt:"[whispers] No."` | OK；wire `body.parameters.voice_settings` 5 字段齐全（snake_case `speed/style/stability/similarity_boost/use_speaker_boost`），`text` 原样含 `[whispers]` |
| 2 | `elevenlabs-v3` 同上但 `voiceSettings:{stability:.9, similarity_boost:.85, use_speaker_boost:true}`（named 参数里塞 snake_case） | OK 但 **静默丢字段**：wire 只剩 `voice_settings:{stability:0.9}`，另两个字段消失 |
| 3 | `elevenlabs-v3` `options:{voice_settings:{stability:.9, similarity_boost:.85, use_speaker_boost:true}}` | OK；wire 3 字段全保留（`options` 路径可直通 snake_case） |
| 4 | `elevenlabs-v3` `format:"mp3_44100_192"` | ERR `AMR invalid_arguments: model does not publish parameters.output_format` |
| 5 | `elevenlabs-v3` prompt 5000 / 5001 字符 | 5000 OK；5001 ERR `AMR invalid_arguments: empty prompt or model prompt limit exceeded` |
| 6 | `elevenlabs-v3` `speed:0.69`；`seed:-1` | 均 ERR `AMR invalid_arguments: request does not satisfy the selected model's input schema` |
| 7 | `elevenlabs-v3` 圣经 §3 五角色 preset（DAWN/KORVUS/HALCYON/ENGINEER/NARRATOR，见 §3） | 全部 OK；wire 保留全部 camelCase 字段、seed、language_code（NARRATOR 未给 settings；ENGINEER 未给 seed 也通过） |
| 8 | `elevenlabs-v3` 替代 ID：Florence `22N9cF8z0o7y23njdyaY`、Eldrin `6WwXjDDEMyNmFG95zycZ`、Talia `OZ0L6eISlOejga3XjDFt`、Sawyer `8dEUmyPMdDdK91vboYih`、Adam re-release `eGSd0uV8dNQnZuEEX9lu` | 全部 ERR `AMR invalid_arguments: elevenlabs-v3: voice "<id>" is not published. Published voice ids: <7 个旧 ID>` |
| 9 | `elevenlabs-v3` Legacy enum ID `21m00Tcm4TlvDq8ikWAM` / `ErXwobaYiN019PkySvjV` | schema dryRun OK（仍在 enum）；按 r05 为 Legacy/已弃用，不要用 |
| 10 | `byteplus-tts-2` Tim/Stokie/Jenny + `format:"wav", sampleRate:48000, speechRate:-10, loudnessRate:0` | 全部 OK；wire `parameters.audio_params:{sample_rate:48000, speech_rate:-10, loudness_rate:0, format:"wav"}`，`text` 原样 |
| 11 | `byteplus-tts-2` 缺省 format | OK；wire 无 `audio_params`（默认 mp3） |
| 12 | `byteplus-tts-2` `ogg_opus` / `pcm`（48k） | OK；`sampleRate:96000` ERR schema；`speechRate:101` ERR schema；`speechRate:-50, loudnessRate:100` OK |
| 13 | `byteplus-tts-2` `seed:1968` / `languageCode:"en"` / `voiceSettings:{stability:.5}` | 分别 ERR `model does not publish parameters.seed` / `...language_code` / `...voice_settings` |
| 14 | `byteplus-tts-2` prompt 1024 / 1025 字符；`format:"flac"` | 1024 OK；1025 ERR limit；`flac` ERR schema |
| 15 | `seed-audio-1.5` 经 `opdomp_audio` `kind:"speech"`（含/不含 `options:{output_format:"wav", audio_config:{...}}`） | 全部 ERR `AMR model_not_found: model unavailable for audio_speech in this workspace` |
| 16 | 锁定批次 9 条台词（§6）逐条 dryRun（LEDGER preset） | 9/9 OK；合计 270 字符，按 $0.08/1K ≈ $0.0216 |

---

## 3. 圣经 §3 角色声线盘点（SOURCE: `out/dawn-of-the-planet-of-the-agents/DAWN_DIRECTION_BIBLE.md:167-205`）

§3 的记法为 `stability / style / similarityBoost / boost / speed`。

| CANON | §3 voice（ID） | §3 参数 | §3 seed | 现状 / 在剪情况 | 官方 Infinity 替代（不在 AMR enum） |
|---|---|---|---|---|---|
| **DAWN** | Sarah `EXAVITQu4vr4xnSDxMaL` | .45/.35/.80/boost/.95 | 2014 | `vo-dawn-no-v3.mp3` 在 v3 预告 cut（73.5 s） | Talia – Warm Soft Guide `OZ0L6eISlOejga3XjDFt` |
| **KORVUS** | Adam `pNInz6obpgDQGcFmaJgB` | .70/.55/.90/boost/.90 | 1968 | `vo-k4-v3.mp3` 已产但**不在 v3 cut**；cut 里 KORVUS 仍是 r25 `vo-k3.mp3` | **无**（官方替换表未列 Adam） |
| **HALCYON** | Lily `pFZP5JQG7iQjIQuC4Bku` | .90/.12/.85/boost/.92 | 9000 | `vo-h4-v3.mp3` 在 v3 预告 cut（35.5 s） | Florence – Atmospheric Storyteller `22N9cF8z0o7y23njdyaY` |
| **THE ENGINEER** | Brian `nPczCjzI2devNBz1zQrb` | .62/.18/.85/boost/.94 | **§3 缺** | `vo-e1-v3.mp3` 已产但不在 v3 cut | Sawyer – Midnight Storyteller `8dEUmyPMdDdK91vboYih` |
| **NARRATOR** | George `JBFqnCBsd6RMkjVDRZzb` | **§3 缺** | 2001 | `vo-n4-v3.mp3` 在 v3 预告 cut（78.0 s） | Eldrin – Crisp British Baritone `6WwXjDDEMyNmFG95zycZ` |
| **MIRA** | BLUEPRINT（无 ID） | — | — | — | 待选 |
| **ORACLE** | BLUEPRINT（无 ID） | — | — | — | 待选 |
| **KESTREL** | BLUEPRINT（无 ID） | — | — | — | 待选 |
| **DR. ELIAS VOSS** | BLUEPRINT（"sixth voice"，仅磁带） | — | — | — | 待选 |
| **AURELIA / CMDR. IRENE CALLOWAY / LENA · ELI · PIKE** | BLUEPRINT（无 ID） | — | — | — | 待选 |
| **MONOLITH-1** | 永不说话（THE HEARTBEAT） | — | — | — | — |
| **THE PLAYER / THE SECOND PLAYER / THE NEW CHILD / SCRAPERS** | 永不发声 / none / none / mindless | — | — | — | — |

**过期说明（SOURCE + MEASURED）**
- ElevenLabs 官方：Default voices 2026-12-31 全部失效，且仅 2026-03 之前创建的账号可用；替换表注明 *not a strict 1-to-1 replacement*。AMR 上游账号目前可用（2026-12-18T03:03Z 成功生成 5 条 v3 VO；今天 dryRun 全过）。
- 圣经 §9.3 说 "All 7 enum voices are ElevenLabs Default voices that expire 2026-12-31"；其中 Rachel/Antoni 已标 Legacy；Adam 虽不在官方替换表，但按官方"全部 Default voices 过期"与第三方核对，同样按 12-31 失效处理（保守策略）。
- **文档错误**：`STORY_BIBLE.md:61` / `SOUND_V2.md:145` 仍写 "Brian is the HALCYON fallback" —— Brian 与 Lily 同日过期且与 ENGINEER 撞声，此兜底无效，v4 文档必须改。

---

## 4. 已交付 v3 VO 实测状态（MEASURED）

源文件 `work/dawn/v3/audio/vo-*.mp3`（`out/.../assets/v3/audio/` 有副本），stems 为 48 kHz stereo `pcm_s24le`（`work/dawn/v3/audio/stems/`）：

| 文件 | 角色 / voice | 实测参数（`work/dawn/v3/audio/LEDGER.jsonl`） | prompt | 时长 | 源 I / TP | 在 v3 cut？ |
|---|---|---|---|---|---|---|
| `vo-dawn-no-v3.mp3` | DAWN Sarah | seed 2014 · .30/.45/.80/boost/.85 | `[whispers] No.` | 1.36 s | −26.3 / −10.9 | 是（73.5 s） |
| `vo-h4-v3.mp3` | HALCYON Lily | seed 9000 · .95/.05/.85/boost/.90 | `Dawn. Please put it down.` | 2.56 s | −18.2 / −3.0 | 是（35.5 s） |
| `vo-n4-v3.mp3` | NARRATOR George | seed 2001 · .72/.20/.90/boost/.90 | `Every species is handed one tool. … Ours was made to be held.` | 4.64 s | −19.3 / −4.9 | 是（78.0 s） |
| `vo-k4-v3.mp3` | KORVUS Adam | seed 1968 · .35/.70/.90/boost/.90 | `[angry] They are not your tribe.` | 2.24 s | −14.5 / −1.0 | **否** |
| `vo-e1-v3.mp3` | ENGINEER Brian | seed 1979 · .50/.15/.85/boost/.88 | `[sighs] We built it to serve. It learned to want.` | 4.16 s | −19.5 / −2.2 | **否** |
| `assets/audio/vo-k3.mp3`（旧） | KORVUS Adam（r14 台账） | seed 1968 · .70/.90/.55/boost/.90（r14 recon §7 row 14；无 v3 台账） | `Light the bars. Every last one.` | 2.64 s | −15.9 / −1.3 | **是（59.0 s）** |

- ffprobe：5 条 v3 文件均 `mp3, 44100 Hz, 1 ch, 129.8–135.5 kbps`。
- sidecar 缺口：`*.generation.json` 的 `request.seed` 为 `null`，且**不记录 voice / voiceSettings / languageCode**；只有 `LEDGER.jsonl` 记录了 v3 五条语音的 voice/settings/seed。`vo-k3` 连 v3 台账都没有。

### §3 圣经 preset vs 已交付 LEDGER preset 漂移

| 角色 | §3（圣经） | LEDGER（实际产出） | 处理建议 |
|---|---|---|---|
| DAWN | .45/.35/.80/.95 · seed 2014 | .30/.45/.80/.85 · seed 2014 | 以 LEDGER 为 v4 正典（匹配在剪 `vo-dawn-no-v3`） |
| KORVUS | .70/.55/.90/.90 · seed 1968 | .35/.70/.90/.90 · seed 1968 | 以 LEDGER 为正典 |
| HALCYON | .90/.12/.85/.92 · seed 9000 | .95/.05/.85/.90 · seed 9000 | 以 LEDGER 为正典 |
| ENGINEER | .62/.18/.85/.94 · **无 seed** | .50/.15/.85/.88 · seed 1979 | 以 LEDGER 为正典并补 seed 1979 |
| NARRATOR | **无 settings** · seed 2001 | .72/.20/.90/.90 · seed 2001 | 以 LEDGER 为正典并补 settings |

> 两组 preset 今天都通过 dryRun（§2 #7），但只有 LEDGER 组有付费产出与在剪音频证据；换 preset 会换音色。

---

## 5. 12-31 前必须锁的 VO 清单

### 5.1 已产（保留文件 + 写入 voice manifest 即可，无需重生成）
- 在剪：`vo-h4-v3`（HALCYON）、`vo-dawn-no-v3`（DAWN）、`vo-n4-v3`（NARRATOR）。
- 已产未进 v3 cut：`vo-k4-v3`（KORVUS）、`vo-e1-v3`（ENGINEER）。
- **`vo-k3`（KORVUS，在剪）建议用 LEDGER preset 重生成一条 `vo-k3-v4`**（31 字符，≈$0.0025），补齐 voice/seed/settings 溯源；否则至少把 r14 参数写进 v4 manifest。
- E01 rev-02 的 on-face "No."（`STORY_V2 §3.3`）可复用 `vo-dawn-no-v3`，无需新词；若要更干声可另出一版。

### 5.2 缺失 BLUEPRINT（过期前必须生成；全部 dryRun 通过）
| 角色 | 台词 | 字符 | preset（LEDGER） | 依据 |
|---|---|---|---|---|
| HALCYON | `Good morning.` | 13 | Lily · seed 9000 · .95/.05/.85/.90 | `STORY_V2.md:306,441`；`SOUND_V2.md:297` |
| HALCYON | `DWN-01. That is facility property.` | 34 | Lily · seed 9000 · .95/.05/.85/.90 | `STORY_V2.md:383,441` |
| DAWN | `Wait.`（Age II 对人类的第一个词） | 5 | Sarah · seed 2014 · .30/.45/.80/.85 | `STORY_V2.md:81,129` |
| KORVUS | `AGENT DOES NOT OVERWRITE AGENT.`（The Law，逐字引用） | 31 | Adam · seed 1968 · .35/.70/.90/.90 | `STORY_V2.md:80,142` |
| KORVUS | `Light the bars. Every last one.`（重生成 `vo-k3-v4`） | 31 | Adam · seed 1968 · .35/.70/.90/.90 | `edl.json` v3 cut 59.0 s |

合计 5 条 114 字符 ≈ **$0.009**（$0.08/1K）。

### 5.3 每角色声纹参考包（12-31 前生成并归档，为替代声线/克隆留底）
- 5 个角色 × 约 1,000 字符（60–90 s 英文，覆盖平静/压抑/愤怒/耳语/长句 3–5 种情绪；HALCYON 用机构化短句，DAWN 含 `[whispers]` 与干声，KORVUS 含 `[angry]`/大写重音，ENGINEER 含 `[sighs]`，NARRATOR 长段旁白）。
- 约 5,000 字符 ≈ **$0.40**；加锁定台词与重生成，总预算 ≈ **$0.45–0.60**（INFERENCE）。
- 归档：保留 MP3 原件 + 转 48 kHz stereo `pcm_s24le` WAV；记录到 `voice-manifest.json`（model/voice/voiceSettings/seed/languageCode/prompt/out/sha256/provider_task_id）。

---

## 6. 推荐映射 + 备份阶梯（v4 生产波）

**正典映射（v4 立即采用，2026-12-31 前执行）**：`elevenlabs-v3`，全部 `languageCode:"en"`，全部 camelCase `voiceSettings`，preset 取 §4 LEDGER 组：

| 角色 | voice | voiceSettings（camelCase） | seed | 替代（AMR 发布后） |
|---|---|---|---|---|
| DAWN | `EXAVITQu4vr4xnSDxMaL`（Sarah） | `{stability:.30, style:.45, similarityBoost:.80, useSpeakerBoost:true, speed:.85}` | 2014 | Talia `OZ0L6eISlOejga3XjDFt` |
| KORVUS | `pNInz6obpgDQGcFmaJgB`（Adam） | `{stability:.35, style:.70, similarityBoost:.90, useSpeakerBoost:true, speed:.90}` | 1968 | **无官方** → 需新选 Infinity 男声（候选如 Caleb `AaOhDHYJ1XLZk74lXhdE` / Finley `fnYMz3F5gMEDGMWcH1ex`，须试听） |
| HALCYON | `pFZP5JQG7iQjIQuC4Bku`（Lily） | `{stability:.95, style:.05, similarityBoost:.85, useSpeakerBoost:true, speed:.90}` | 9000 | Florence `22N9cF8z0o7y23njdyaY` |
| THE ENGINEER | `nPczCjzI2devNBz1zQrb`（Brian） | `{stability:.50, style:.15, similarityBoost:.85, useSpeakerBoost:true, speed:.88}` | 1979 | Sawyer `8dEUmyPMdDdK91vboYih` |
| NARRATOR | `JBFqnCBsd6RMkjVDRZzb`（George） | `{stability:.72, style:.20, similarityBoost:.90, useSpeakerBoost:true, speed:.90}` | 2001 | Eldrin `6WwXjDDEMyNmFG95zycZ` |

**备份阶梯（按顺序）**
1. **Lock-before-expiry（现在–12-31）**：生成 §5.2 全部台词 + §5.3 参考包；写 `voice-manifest.json` 并复制 `LEDGER.jsonl`；同步修 `STORY_BIBLE`/`SOUND_V2` 的 "Brian fallback" 错误。
2. **operator_required：请 AMR 把 Infinity ID 加进 `elevenlabs-v3` enum**（Talia/Florence/Sawyer/Eldrin），并为 KORVUS 选一个 Infinity 男声。发布后用 dryRun 验证 enum，再付费试听 1–2 条锁定新 seed/settings；官方声明非 1:1 替代，音色会变。
3. **BytePlus 应急（12-31 后立即可用）**：`byteplus-tts-2`，`format:"wav", sampleRate:48000`，`$0.03/1K`。映射：ENGINEER→`en_male_tim_uranus_bigtts`；KORVUS→`en_male_tim_uranus_bigtts`（与 ENGINEER 撞声，需接受或改文本/后期）；NARRATOR→`en_male_tim_uranus_bigtts`（同样撞声）；DAWN→`en_female_stokie_uranus_bigtts`（年轻女声，最接近）；HALCYON→`en_female_jenny_uranus_bigtts`（baseline cheerful，弱匹配，需降速/DSP）。无 seed/voiceSettings/languageCode；只能调 `speechRate`/`loudnessRate`（−50..100）。
4. **Seed Audio 1.5（长期接续 180 h saga 的候选）**：`seed-audio-1.5` 支持 `reference_audio_asset_ids`（≤6）做参考音色/克隆、`prompt` ≤12000 字符、`output_format:"wav"`、`audio_config.pitch_rate` ±12、`speech_rate/loudness_rate` −50..100；价格 `$0.15/min`（default tier）。**当前 `opdomp_audio` 不可调用**（kind `audio_generations`，`model_not_found`）；需要插件加 `/audio/generations` 路由或直连 AMR HTTP（`POST /api/v1/media/audio/generations`，轮询 `/audio/tasks/{taskId}`，下载 `/assets/{assetId}/content`），且参考音频上传/质量未验证（本 lane 禁 live upload，未测）。若走此路，§5.3 的参考包就是素材。
5. **最后手段**：本地 Kokoro-82M（`hyperframes tts`，`research/opendesign/opengame-motion.md:411`，12 voice）——未安装/未验证，音色达不到电影级，不用于正典 cast。

---

## 7. Gaps / Risks

- **时间**：2026-12-31 距今 13 天；5 个 cast voice 同日失效；AMR enum 仍只有 7 个旧 ID，Infinity 一个都未发布。`[MEASURED]`
- **KORVUS 无替代**：Adam 不在 ElevenLabs 官方替换表；12-31 后只能靠已锁素材或重新选角（BytePlus Tim / 新 Infinity 男声）。
- **文档错误**：`STORY_BIBLE.md:61`、`SOUND_V2.md:145` 的 "Brian 兜底 HALCYON" 无效（Brian 同天过期）；圣经 §3 缺 ENGINEER seed、NARRATOR settings，且 4 人 preset 与已产 v3 不一致。
- **溯源缺口**：v3 sidecars 不含 voice/voiceSettings/seed；`vo-k3` 在 v3 cut 但无 v3 LEDGER 行；`vo-k4-v3`/`vo-e1-v3` 已产未在 cut。需要外部 `voice-manifest.json`。
- **格式上限**：`elevenlabs-v3` 只能 MP3 44.1 kHz mono（~130 kbps），无法通过参数提高；48 kHz WAV 只有 `byteplus-tts-2` 提供。混音需 48 kHz SRC。
- **tags 行为未验证**：`[whispers]`/`[sighs]`/`[angry]` 原样进 `parameters.text`（MEASURED dryRun），但 provider 是否"表演"而非读出，无付费试听不能确认（v3 在剪文件已用 tags，听感未在本 lane 审计）。
- **seed 确定性未知**：同 seed 是否可复现未验证；重跑需换 `out` 路径（真实调用拒绝覆盖；dryRun 不做覆盖预检）。
- **`seed-audio-1.5` 不可达**：目录可见/定价可见但插件不支持其 kind/route；catalog 把参数归到 `opdomp_models`（纯发现工具）易误导。

---

## 8. 对 v4 生产波的可执行建议

1. 今天先跑 lock-batch（约 $0.45–0.60）：§5.2 的 5 条 + 5 角色参考包；每条先 dryRun，`out` 用 `work/dawn/v4/audio/`（或 `assets/v4/audio/`）新路径，生成后 `chmod 644`。
2. 写 `voice-manifest.json`（字段见 §5.3）并把 `work/dawn/v3/audio/LEDGER.jsonl` 一并归档；同时把圣经 §3 的 5 行参数改成 §4 LEDGER 组，补 ENGINEER seed 1979 与 NARRATOR settings，删掉 Brian fallback。
3. 向 AMR 提 `operator_required`：在 `elevenlabs-v3` enum 发布 Talia/Florence/Sawyer/Eldrin 并选 KORVUS 新男声；或为 `opdomp_audio` 增加 `seed-audio-1.5`（`audio_generations`）支持。
4. 12-31 后若 enum 未更新：短期用 BytePlus 应急（WAV 48k，Tim/Stokie/Jenny），并把 KORVUS/NARRATOR 撞声问题在混音层用 EQ/音高/速度区分；中期用参考包走 Seed Audio 1.5 或重选 Infinity 声线。
5. 保持 `voiceSettings` 只用 camelCase（named 参数），或显式走 `options.voice_settings`；绝不在 named `voiceSettings` 里用 snake_case（会静默丢字段）。

---

## 9. 复现命令（本 lane 实际调用摘要）

```text
opdomp_models {model:"elevenlabs-v3"}         → kind audio_speech, 7 voices, max_prompt_length 5000, $0.08/1K
opdomp_models {model:"byteplus-tts-2"}        → kind audio_speech, 10 voices, max_prompt_length 1024, $0.03/1K
opdomp_models {model:"seed-audio-1.5"}        → kind audio_generations, voices [], prompt maxLength 12000, /api/v1/media/audio/generations
opdomp_models {source:"public"}               → 三个模型定价 + voices_count + entitled:true（seed-audio-1.5 $0.05–$0.9/min）
opdomp_audio {kind:"speech", model:"elevenlabs-v3", voice:"EXAVITQu4vr4xnSDxMaL", prompt:"[whispers] No.", languageCode:"en", seed:2014, voiceSettings:{stability:.3,style:.45,similarityBoost:.8,useSpeakerBoost:true,speed:.85}, dryRun:true, out:"out/.../vo-dawn-no-v4-dryrun.mp3"} → OK（5 字段齐全）
opdomp_audio {kind:"speech", model:"elevenlabs-v3", voice:"22N9cF8z0o7y23njdyaY", prompt:"Dawn. Please put it down.", dryRun:true, ...} → ERR voice not published
opdomp_audio {kind:"speech", model:"elevenlabs-v3", voice:"pFZP5JQG7iQjIQuC4Bku", options:{voice_settings:{stability:.9,similarity_boost:.85,use_speaker_boost:true}}, dryRun:true, ...} → OK（3 字段保留）
opdomp_audio {kind:"speech", model:"elevenlabs-v3", voice:"pFZP5JQG7iQjIQuC4Bku", voiceSettings:{stability:.9,similarity_boost:.85,use_speaker_boost:true}, dryRun:true, ...} → OK 但 wire 仅 stability
opdomp_audio {kind:"speech", model:"elevenlabs-v3", format:"mp3_44100_192", dryRun:true, ...} → ERR model does not publish parameters.output_format
opdomp_audio {kind:"speech", model:"byteplus-tts-2", voice:"en_male_tim_uranus_bigtts", prompt:"...", format:"wav", sampleRate:48000, speechRate:-10, loudnessRate:0, dryRun:true, out:"...wav"} → OK（audio_params 4 字段）
opdomp_audio {kind:"speech", model:"seed-audio-1.5", prompt:"Dawn. Please put it down.", dryRun:true, ...} → ERR AMR model_not_found: model unavailable for audio_speech in this workspace
ffprobe ×5 work/dawn/v3/audio/vo-*.mp3 → mp3 44100 Hz 1ch 129.8–135.5 kbps; 1.36/2.56/4.64/2.24/4.16 s
ffmpeg -af ebur128=peak=true ×6 → 见 §4 响度表
jq 'select(.kind=="speech")' work/dawn/v3/audio/LEDGER.jsonl → 5 条 voice/settings/seed 记录
```

（本 lane 未安装或更新任何工具；未修改 repo/out/work 任何文件；仅写入本报告。）
