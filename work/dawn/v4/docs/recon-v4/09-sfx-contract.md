# 09 · SFX 契约 — `elevenlabs-sound-v3` / `seed-audio-1.5` 与 v4 声音设计套件

日期：2026-12-18 · Lane：ReconSfx · 只读侦察（零付费生成、零上传；仅 `opdomp_models` schema 读取 + `opdomp_audio dryRun:true` + 本地 ffprobe/ffmpeg/fft 探针）。
证据标签：**MEASURED**（本 lane 实测）· **SOURCE**（文件/源码/前序 recon）· **INFERENCE**（判断）。临时目录：`/fast/scratch/dawn-v4/tmp/ReconSfx/`（未安装任何工具）。

---

## 0. 结论速览

| 项 | `elevenlabs-sound-v3`（生产唯一可用 SFX 模型） | `seed-audio-1.5` |
|---|---|---|
| 目录 kind / 路由 | `audio_sound_effects` / `/api/v1/media/audio/sound-effects` | `audio_generations` / `/api/v1/media/audio/generations` |
| 本工作区可用性 | **可用**（entitled=true；v3 已付费成功 7 次） | **opdomp_audio 不可调用**：3 种 kind dryRun 全部 `AMR model_not_found`；public 目录/定价无该行 |
| 时长 | provider 文档 **0.5–30 s**；AMR schema 无 min/max，dryRun 不校验（0.4 放行）；实测 1–30 s 精确（±20 ms） | **无时长参数**（schema 不发布 duration） |
| prompt 上限 | **450 码点**（`limits.max_prompt_length=450`）；实测超限拒绝 | **12000 字符**（schema `maxLength:12000`） |
| loop / influence / enableLogging | 有：`loop` bool、`promptInfluence`→`prompt_influence`（文档 0–1）、`enableLogging`→`enable_logging`（建议不传） | **均不发布** |
| format | schema 自由 string（无 enum）；实测 `wav_48000` 返回真 `pcm_s16le 48k stereo`（仅非 loop）；省略=mp3 44.1k stereo ~128k | enum `wav/mp3/ogg_opus/pcm`，默认 `wav`；另有 `audio_config`、参考图/音频/视频、`separate_audio`、`dubbing_video` |
| 价格 | public：`$0.000165 / credit`（`per_provider_credit`）；按 40 credits/s ⇒ ≈`$0.0066/s`（INFERENCE，AMR 换算未证实） | **未发布**（public pricing 无行；插件文档列为 help-only） |
| dryRun | 免费返回精确 route/body，`uploads:[]`；不校验数值范围/format enum；校验 prompt 长度/未知键/类型 | 三种 kind 全部失败，无法产出 body |

**核心判断**：v4 SFX 主线仍用 `elevenlabs-sound-v3`；`seed-audio-1.5` 目前是“目录可见 schema、opdomp_audio 不可达”的 help-only/kind 不匹配模型，不纳入 v4 生产路径（除非插件新增 `audio_generations` kind 映射）。38 Hz 心跳、精确音高锚、数字静音孔必须本地合成；其余质感/环境/非语言发声由模型承担。

---

## 1. `elevenlabs-sound-v3` 实测契约

### 1.1 Schema（`opdomp_models(model="elevenlabs-sound-v3")`，MEASURED）
- `limits: { max_prompt_length: 450 }`；`voices: []`；`capabilities: {}`。
- 参数映射：`prompt`→`parameters.text`（required, minLength 1）；`durationSeconds`→`parameters.duration_seconds`（`number|null`，无 min/max）；`loop`→`parameters.loop`（boolean）；`promptInfluence`→`parameters.prompt_influence`（`number|null`，无范围）；`format`→`parameters.output_format`（string，无 enum/default）；`enableLogging`→`parameters.enable_logging`（boolean）。
- **prompt 上限实测**：本 lane 传入 >450 字符 prompt → `AMR invalid_arguments: empty prompt or model prompt limit exceeded`；450/451 边界由 wave-1 recon 实测（450 过 / 451 拒，SOURCE `docs/recon/07-audio-sfx-mapping.md`）。

### 1.2 dryRun 实测（MEASURED，零付费）
命令/入参：`opdomp_audio(kind="sfx", model="elevenlabs-sound-v3", prompt="Massive cinematic sub-bass braam…", durationSeconds=6, loop=false, promptInfluence=0.6, format="wav_48000", enableLogging=false, dryRun=true)`
```json
{"dryRun":true,"model":"elevenlabs-sound-v3","kind":"audio_sound_effects","route":"/audio/sound-effects",
 "body":{"model":"elevenlabs-sound-v3","parameters":{"duration_seconds":6,"enable_logging":false,
 "text":"Massive cinematic sub-bass braam…","loop":false,"prompt_influence":0.6,"output_format":"wav_48000"}},"uploads":[]}
```
越界探针（MEASURED）：`durationSeconds=0.4, promptInfluence=1.5, format="bogus_format"` → **全部原样进入 body 并通过**，无本地范围/enum 校验：
`{"parameters":{"duration_seconds":0.4,"prompt_influence":1.5,"output_format":"bogus_format",…}}`。
→ 生产必须在调用层自己守住 `0.5≤duration≤30`、`0≤promptInfluence≤1`、format 只用已验证值。

### 1.3 参数事实与生产规则
| 参数 | 事实（证据） | v4 规则 |
|---|---|---|
| 时长 | 文档 0.5–30 s（SOURCE r07 ElevenLabs docs；两处文档 0.5–30 vs 0.1–30 取 0.5–30）；v3 付费实测 8/1/30/30/6/6/12 s 全部精确（MEASURED ffprobe）；v2 短请求 1.5→1.48、3.5→3.48（约 −20 ms，SOURCE r07） | 0.5–30；短 hit 预留 ≥0.05 s 裁切余量；循环用 15/30 s |
| prompt | 450 码点硬上限；中文/Unicode 按码点计（SOURCE schema.ts） | ≤440 留余量；禁止品牌名/2001 原片引用；写“no music, no voices” |
| loop | boolean；`loop:true` 的 v3 05/06 与 v2 07 接缝实测干净（见 §2.3）；`loop:false` 默认 | 环境/drone 用 `loop:true`；一次性 hit 用 `loop:false` |
| format | `wav_48000` 付费实测返回真 `pcm_s16le 48000 Hz 2ch WAV`（v3 01/02/07/09/10）；loop 用默认 mp3 44.1k stereo ~128k（provider 文档：WAV 48k 不支持 loop）；省略 format = mp3 | 非 loop 一律 `format:"wav_48000"`；loop **省略 format**；入混音统一转 48k s24le |
| promptInfluence | 文档 0–1、默认 0.3（SOURCE r07）；v3 付费使用 0.4–0.75 | foley/click 0.70–0.80；事件 0.55–0.60；ambience/loop 0.35–0.45 |
| enableLogging | schema 有 boolean；本 lane dryRun `false` 通过；SOURCE r07：provider 默认 true，`false`=零保留仅企业客户，可能 400；v3 付费调用全部未传 | **省略不传** |
| 输出/作业 | 异步 job receipt `{jobId,providerTaskId,status:"queued",kind:"audio_sound_effects",model}`；wall time 4–8 s（30 s loop 约 8 s）；sidecar 不记录 loop/duration/influence/format，必须外部 ledger（v3 用 `LEDGER.jsonl`） | 每条调用先 dryRun，再按 §5 流程执行并记 LEDGER |
| 价格 | public：`$0.000165/credit`；ElevenLabs 文档“指定 duration 时 40 credits/s” ⇒ `$0.0066/s`（30 s≈$0.198、6 s≈$0.040、1 s≈$0.007）；插件 README 估 auto-length 200 credits≈$0.033、上限≈$0.22；AMR 实际计费公式未在响应中返回（INFERENCE） | 预算按 `$0.0066/s` 上限估；v3 已用 93 s≈$0.61（INFERENCE，p-audio report） |

---

## 2. `seed-audio-1.5` 实测映射（为何不可用）

### 2.1 Schema（`opdomp_models(model="seed-audio-1.5")`，MEASURED）
- `kind: "audio_generations"`；名称 Doubao Seed Audio 1.5；描述：multimodal audio（text-to-audio、reference-based、stem separation、video dubbing）。
- 路由：`/api/v1/media/audio/generations`；参数：
  - `prompt` string 可选，`maxLength:12000`；`model` const。
  - `reference_image_asset_id`（1）、`reference_audio_asset_ids`（1–6）、`reference_speakers`（1–6）、`reference_video_asset_id`、`dubbing_video_asset_id`、`separate_audio_asset_id`。
  - `output_format` enum `["wav","mp3","ogg_opus","pcm"]`，default `wav`。
  - `audio_config`: `speech_rate` int −50..100（default 0）、`loudness_rate` −50..100、`pitch_rate` −12..12、`sample_rate` number。
  - `dubbing_config`: `target_language`（30 语言，required）、`dialogue_enhancement`（off/low/medium/high）、`glossaries`（≤20）、`custom_subtitle`（srt+url）、`speaker_num`、`trim_silence`。
  - `include`（≤8）、`parameters`（object，细节未展开）。
- `limits: {}`；`capabilities.modes: [text, reference_image, reference_audio, reference_video, separate_audio, dubbing_video]`；`max_input_images:1`；`max_voice_references:6`。
- **不发布**：`duration_seconds`、`loop`、`prompt_influence`、`enable_logging`；无 SFX 专用参数；无任何时长控制。

### 2.2 可用性实测（MEASURED）
| 探针 | 结果 |
|---|---|
| `opdomp_models(kind="audio", source="public")` | 仅 4 条：`byteplus-tts-2`、`elevenlabs-music-v2`、`elevenlabs-sound-v3`、`elevenlabs-v3`；**无 `seed-audio-1.5`、无定价** |
| `opdomp_audio(kind="sfx", model="seed-audio-1.5", dryRun=true)` | `AMR model_not_found: model unavailable for audio_sound_effects in this workspace` |
| `opdomp_audio(kind="music", model="seed-audio-1.5", dryRun=true)` | `AMR model_not_found: model unavailable for audio_music in this workspace` |
| `opdomp_audio(kind="speech", model="seed-audio-1.5", dryRun=true)` | `AMR model_not_found: model unavailable for audio_speech in this workspace` |
| 根因（SOURCE 插件源码） | `src/amr/schema.ts:359` 要求 `r.kind === kind`；`src/tools/audio.ts:19-23` 仅映射 `speech/music/sfx → audio_speech/audio_music/audio_sound_effects`；`seed-audio-1.5` kind 为 `audio_generations`，三条路都不可能匹配。`models.ts:187` 的 `kind="audio"` 过滤也只认 `AUDIO_KINDS` 三值。 |
| 文档对照（SOURCE） | 插件 `docs/CATALOG.md`、`WEB-SURFACE-MAPPING.md`（2026-12-17）将 `seed-audio-1.5` 列为 help-only：help 页 + `/api/v1/media/audio/generations`（未认证 POST 401），不在 entitled/public/router/pricing；但今日认证目录 `opdomp_models(model="seed-audio-1.5")` 已能返回 schema（kind 仍是 `audio_generations`）。 |

**结论**：v4 SFX 不依赖 `seed-audio-1.5`。若未来要用，需插件新增 `audio_generations` 路由/kind（或直接 HTTP 调用该端点，但不在当前 opdomp 工具面内），且它没有时长/循环/影响度控制，不适合精确对齐的 SFX 主路径；其 `separate_audio`/dubbing 能力可另行评估。

---

## 3. 现有 SFX 资产清单（只读实测）

### 3.1 v2 发布包 `out/dawn-of-the-planet-of-the-agents/assets/audio/`（6 条，均 `elevenlabs-sound-v3`，mp3 44.1k stereo）
| 文件 | 时长 s | 字节 | I LUFS / TP dBFS | 用途 / 实测备注 |
|---|---:|---:|---|---|
| `sfx-01-controller-awaken.mp3` | 6.000 | 97,009 | −22.3 / −10.7 | 40 Hz hum + 灯带 shimmer + 2 次伺服 click；v3 打印作 ring hum 复用（−8 dB） |
| `sfx-02-trigger-snap.mp3` | 1.480 | 24,702 | −27.4 / −3.5 | 干净扳机 snap；v3 取 `[0:0.45]` +4 dB 作 3 次点火 click |
| `sfx-04-monolith-drone-loop.mp3` | 15.000 | 241,205 | −21.5 / −6.0 | 35 Hz drone；FFT 峰值 27.7 Hz（SOURCE r07，prompt 要 35 Hz）；**接缝 jump/p99.9 = 2.76（点击风险，MEASURED）** |
| `sfx-05-warhorn-stinger.mp3` | 3.480 | 56,885 | −12.6 / −1.4 | 骨号 + 3 记战鼓；v3 仅取首击 `[0:0.45]` 作唯一鼓击 |
| `sfx-06-haptic-braam.mp3` | 6.000 | 97,009 | −12.9 / −1.4 | 3 次 throb + braam；FFT 峰值 35.2 Hz、3 s 后衰减至 −66 dB（SOURCE r07） |
| `sfx-07-forest-server-amb.mp3` | 15.000 | 241,205 | −39.6 / −20.3 | 雨林机房 loop；**接缝 jump/p99.9 = 0.01（无缝）**；过轻需 +15–20 dB |

（v2 编号缺 03、08；全部带 `.generation.json`，sidecar 记录 prompt/实测时长/sha256/bytes，不记录 loop/influence/format。）

### 3.2 v3 工作区 `work/dawn/v3/audio/`（7 条模型 SFX + 1 条本地心跳；与 `out/.../assets/v3/audio/` 逐字节相同，MEASURED sha256 对比 7/7 SAME）
| 文件 | 时长 s | 格式 / 字节 | I LUFS / TP | 请求参数（LEDGER） | 备注 |
|---|---:|---|---|---|---|
| `heartbeat-38hz-52to40.wav` | 120.000 | pcm_s16le 48k **mono** / 11,520,044 | −27.5 / −8.3 | **本地 synth**（r06，非模型；无 sidecar） | +`beats.json`（85 beats，52→40 bpm，末拍 115.0 s）；主主题权威源 |
| `sfx-v3-01-haptic-heartbeat.wav` | 8.000 | pcm_s16le 48k st / 1,536,078 | −15.6 / −1.0 | non-loop, infl 0.6, `wav_48000` | 模型心跳质感床；音高不可信，只能作层 |
| `sfx-v3-02-trigger-click-probe.wav` | 1.000 | pcm_s16le 48k st / 192,078 | −21.9 / −0.7 | non-loop, infl 0.75, `wav_48000` | 格式探针，扳机 click 可直接复用 |
| `sfx-v3-05-server-cathedral-amb.mp3` | 30.000 | mp3 44.1k st / 481,114 | −15.3 / −3.9 | loop=true, infl 0.4, format 省略 | **接缝 jump/p99.9 = 0.05（无缝）**；服务器圣殿床 |
| `sfx-v3-06-redwood-wind-loop.mp3` | 30.000 | mp3 44.1k st / 481,114 | **−38.1** / −24.1 | loop=true, infl 0.4, format 省略 | **接缝 jump/p99.9 = 0.28（无缝）**；过轻需 +15–20 dB |
| `sfx-v3-07-tribe-vocalization.wav` | 6.000 | pcm_s16le 48k st / 1,152,078 | −20.3 / −5.0 | non-loop, infl 0.6, `wav_48000` | N4 uproar / 部落 wides；非语言动物声 |
| `sfx-v3-09-digital-silence-tail.wav` | 6.000 | pcm_s16le 48k st / 1,152,078 | −18.4 / −5.5 | non-loop, infl 0.6, `wav_48000` | 关机尾音；**不可进入 1.5 s 真数字静音孔** |
| `sfx-v3-10-star-child-tone.wav` | 12.000 | pcm_s16le 48k st / 2,304,078 | **−27.7** / −16.7 | non-loop, infl 0.5, `wav_48000` | 文件名含已退役词；署名用 “Second Player tone”；过轻需 +10–15 dB |

- 其他：`LEDGER.jsonl`（39 行，含全部 SFX 请求参数）、`beats.json`、`stems/`（19 个 48k stereo s24le 转换件，含全部 SFX 与 heartbeat；`out/.../assets/v3/audio/stems/` 镜像）。`work/dawn/v4/audio` 目前为空（MEASURED）。
- v3 计划 10 条中 **#03 ring ignition、#04 monolith drone loop、#08 war horn 未生成**（r07 计划，实际复用 v2 sfx-01/04/05）；v3 总 SFX 时长 93 s，按 ≈$0.0066/s 估 ≈$0.61（INFERENCE）。
- 接缝实测命令（MEASURED）：ffmpeg 解码 48k mono f32 → `jump=|x[0]-x[-1]|` vs `np.percentile(|diff|,99.9)`；结果：sfx-04 `0.010068/0.003654=2.76`、sfx-07 `0.000136/0.020450=0.01`、v3-05 `0.002243/0.042793=0.05`、v3-06 `0.002254/0.008113=0.28`。

---

## 4. v4 Sound-Design Kit（建议规格；`sfx-v4-*` 新命名）

**分工原则**：精确音高/节拍/数字零 → 本地 synth；foley/复杂环境/非语言动物声/有机质感 → `elevenlabs-sound-v3`；需要“模型质感 + 精确低频/音高”的 → 混合（模型 + 本地层）。所有模型调用遵守 §1.3 规则（≤450 码点、0.5–30 s、infl 0–1、不传 enableLogging、非 loop 用 `wav_48000`、loop 省略 format、新文件名避免覆盖）。

| # | Cue | 来源 | v4 规格 / 请求参数 | 复用 vs 新建 | 成本估（$0.0066/s） |
|---|---|---|---|---|---:|
| 01 | **Heartbeat**（主主题） | **本地 synth（强制）** | 38 Hz lub-dub，dub +0.30 s/−5 dB，partials 76/114 Hz（0.22/0.10），70 Hz LP rumble；52→40 bpm；1.5 s 孔强制 `volume=0`；加手机层（2/3 次谐波 + 1–2 kHz skin click −30 dB，SOURCE r06：纯 38 Hz 经 HP150 掉 −22.3 LU） | 复用 `heartbeat-38hz-52to40.wav` + `work/dawn/v3/edit/synth.py`；v4 扩为每集/每 Age 生成器 | $0 |
| 01b | Haptic texture（可选层） | 模型（`sound-v3`） | 8 s，non-loop，infl 0.6，`wav_48000`；只作 motor/plastic 质感，不进 38 Hz 音高锚；混合时 HP/低电平 | 复用 `sfx-v3-01-haptic-heartbeat.wav` | 复用 $0 |
| 02 | **Trigger clicks**（lock / release / 预压） | 模型 + 本地裁切/瞬态层 | 3 条 0.8–1.0 s，non-loop，infl 0.70–0.75，`wav_48000`；prompt：dry studio foley, high detail, no music/voices/reverb；预压条写“tension damping before click, no snap” | 复用 `sfx-02[0:0.45]`、`sfx-v3-02`；新建 `sfx-v4-02a-lock.wav` / `02b-release.wav` / `02c-prebump.wav`（≈2.4 s） | ≈$0.016 |
| 03 | **Ring hum**（点火 + 稳态） | 混合：本地 synth 稳态 hum + 模型点火 | 模型：`sfx-v4-03a-ring-ignition.wav` 4 s，non-loop，infl 0.55，`wav_48000`（electrical thump + 环形 crystalline shimmer + capacitor whine 收束为 calm low hum）；本地：`sfx-v4-03b-ring-hum-loop.wav` 30 s 无缝（120 Hz 电 hum + D/A 玻璃 partials，整数周期或 0.5 s 交叉淡化） | 复用 `sfx-01-controller-awaken.mp3` 作点火/短 hum；新建点火 4 s + 本地 hum | 模型 ≈$0.026 |
| 04 | **War braam** | 混合：模型主体 + 本地 38 Hz 锚/单鼓击 | 模型：`sfx-v4-04-war-braam.wav` 6 s，non-loop，infl 0.55–0.60，`wav_48000`（distorted low brass-like braam + metallic shimmer + long dark reverb tail，不写精确 Hz）；叠本地 38 Hz sine（整数周期，−18 dBFS 起）；鼓击仅用 `sfx-05[0:0.45]` 一次（每 trailer 一击） | 复用 `sfx-06-haptic-braam.mp3`（实测 35.2 Hz）+ 本地 sub；新建 6 s（可备 2 条） | ≈$0.040/条 |
| 05 | **Forest / server ambience** | 模型 loop + 本地归一/接缝验证（可选本地 hum 层） | 2×30 s loop，`loop:true`，infl 0.35–0.45，**省略 format**（mp3 44.1k）；prompt 写 seamless loop/constant level/no music/no voices；生成后测接缝、响度归一、转 48k s24le；过轻 loop 加 +15–20 dB；长集可用 `stream_loop` + 0.5 s 交叉淡化 | 复用 `sfx-v3-05`（−15.3 LUFS，无缝）与 `sfx-v3-06`（−38.1，需 +18 dB）；新建 `sfx-v4-05a-forest-dawn-loop.mp3`、`05b-server-hall-loop.mp3`（60 s） | ≈$0.396 |
| 06 | **Tribal vocalization** | 模型（`sound-v3`） | 4 条 4–6 s，non-loop，infl 0.55–0.65，`wav_48000`；prompt 必含 “non-verbal animal vocals only, no human speech, no words, no music”；分 group roar / pant-hoots / chest-beat+breath / alarm-bark；禁 VO 声音与品牌/原片引用 | 复用 `sfx-v3-07-tribe-vocalization.wav`（6 s）；新建 `sfx-v4-06a…06d`（≈21 s） | ≈$0.139 |
| 07 | **Second Player / New Child tone**（旧称 star-child） | 混合：本地 synth 音高核心 + 模型 shimmer | 模型：`sfx-v4-07a-second-player-shimmer.wav` 12 s，non-loop，infl 0.50，`wav_48000`（glass-harmonica swell + shimmering high overtones + choir-like air without words + warm sub + long luminous fade；no percussion/melody/voices）；本地：`sfx-v4-07b-tone-core.wav` D/A 加法玻璃 partials 慢起长衰（确定性音高，可选 30 s loop） | 复用 `sfx-v3-10-star-child-tone.wav`（−27.7 LUFS，需 +10–15 dB，改署名 Second Player tone）；新建 12 s 模型 + 本地核心 | 模型 ≈$0.079 |
| + | 其他既有保留 | 模型/本地 | `sfx-v3-09` 关机尾音（6 s，复用）；`sfx-04` drone 修缝（0.5 s 交叉淡化，或本地 38 Hz sub38 30 s 整数周期无缝）；`sfx-05` 纯号角若需无鼓版本新建 5 s（infl 0.55，`wav_48000`） | 复用为主；纯号角可选 ≈$0.033 | 可选 ≈$0.033 |

**v4 套件模型成本**（INFERENCE，`$0.0066/s`）：全新建（02×3 + 03a + 04×2 + 05×2 + 06×4 + 07a + 纯号角）≈ 2.4+4+12+60+21+12+5 = **116.4 s ≈ $0.77**；若先复用 v3 05/06/07/10，仅补 triggers(2.4)+ring ignition(4)+braam(12)+纯号角(5)=**23.4 s ≈ $0.15**。

**本地 vs 模型判定摘要**
- **必须本地**：Heartbeat（38 Hz 精确 + 52→40 bpm 节拍 + 数字静音孔 + 手机谐波层）、38 Hz sub 锚、loop 接缝修复/交叉淡化、48k s24le 转码/响度归一、可选稳态 server/ring hum loop。
- **必须模型**：Trigger foley、非语言部落发声、复杂森林/服务器环境 loop、braam 的 brass/metal 质感、ring ignition shimmer、Second Player shimmer、关机 glitch 尾音。
- **混合**：War braam（模型主体 + 本地 38 Hz）、Ring hum（模型点火 + 本地稳态 hum）、Second Player tone（模型 shimmer + 本地音高核心）、Monolith drone（本地 38 Hz + 模型质感/修缝）。

---

## 5. 生产流程与护栏（可直接执行）

1. **调用前**：先 `opdomp_audio dryRun:true` 确认 body；自行校验 `0.5≤duration≤30`、prompt ≤450 码点、`0≤promptInfluence≤1`、format 仅 `wav_48000`（非 loop）或省略（loop）；不要传 `enableLogging`；`out` 必须在 workspace 内；目标文件/sidecar 已存在则换新名（不覆盖）。
2. **调用**：`kind:"sfx", model:"elevenlabs-sound-v3"`；异步 job receipt，4–8 s 完成；避免与音乐大批量并发（音乐曾 `server_busy`，SFX v3 7/7 成功）；遇到 402/quota 立即停，不重试。
3. **落盘**：保留 `<file>.generation.json`（注意 sidecar 不记录 loop/duration/influence/format），同时把完整请求参数追加到 `LEDGER.jsonl`（v3 已验证格式）。文件默认 0600，发布前 `chmod 644`。
4. **后处理**：ffprobe 校验真实时长/格式；非 loop 用 `wav_48000` 已实测为 48k s16 stereo；loop mp3 转 48k s24le；`ebur128` 测响度并按角色归一（事件 −6 dBFS peak 级；bed 约 −24 LUFS 或按混音增益，v3-06/sfx-07 需 +15–20 dB）；loop 测 `jump/p99.9`（<1 为通过，>1 用 0.5 s 等功率交叉淡化修复）；最终母带接口沿用 SOUND_BIBLE：mix −14±1 LUFS / ≤−1 dBTP（AAC 后复测），DX −16 LUFS，1.5 s 真数字零，单鼓击，B♭ 不解决。
5. **复现命令示例**（只读探针，本 lane 已运行）：
   - `ffprobe -v error -show_entries format=duration,bit_rate:stream=codec_name,sample_rate,channels -of default=nw=1:nk=1 <file>`
   - `ffmpeg -hide_banner -nostats -i <file> -af ebur128=peak=true -f null -`（取 I/TP）
   - 接缝：`ffmpeg -v error -i <loop> -ac 1 -ar 48000 -f f32le - | python3 -c "import sys,numpy as np; x=np.frombuffer(sys.stdin.buffer.read(),np.float32); d=np.abs(np.diff(x)); print(abs(x[0]-x[-1]), np.percentile(d,99.9))"`

---

## 6. 缺口与风险

1. **`seed-audio-1.5` 不可用（阻塞项，非本 lane 可修）**：opdomp_audio 只支持 `audio_speech/audio_music/audio_sound_effects` 三种 kind；该模型 kind=`audio_generations`，三种 kind dryRun 全部 `model_not_found`；public 目录/定价无行；且无 duration/loop/influence/enableLogging 参数。若 v4 需要其多模态/分离/配音能力，须先让插件/AMR 对齐 kind 或改走直接 HTTP，另行评估。
2. **`elevenlabs-sound-v3` 范围无服务端校验**：dryRun 放行 `duration=0.4/60`、`influence=1.5/2`、`format="bogus"`；付费才可能 400。必须调用层硬校验。
3. **精确音高不可托付模型**：实测要 35 Hz 得 27.7 Hz（v2 sfx-04）、要 30–40 Hz 得 35.2 Hz（sfx-06）；38 Hz 主题/低频锚一律本地 synth。
4. **响度离散大**：v2/v3 各 SFX 从 −12.6 到 −39.6 LUFS（差 27 LU）；v3-06（−38.1）、sfx-07（−39.6）、v3-10（−27.7，TP −16.7）必须逐条归一，不能直接入混音。
5. **loop 接缝**：v2 sfx-04 接缝比 2.76（点击风险，需修缝）；v3 05/06 与 v2 07 接缝干净（0.05/0.28/0.01）。`loop:true` 仍须逐条复测。
6. **sidecar 缺参数**：不记录 loop/duration/influence/format/enableLogging；审计必须依赖 `LEDGER.jsonl` 或外部 calls.json。
7. **价格不确定**：AMR 只公布 `$0.000165/credit`，credit/秒换算未在响应/账单验证；预算按 `$0.0066/s` 上限并留余量；`seed-audio-1.5` 价格完全未知。
8. **命名合规**：`sfx-v3-10-star-child-tone.wav` 含退役词，v4 新文件与署名统一用 “Second Player tone / New Child tone”，不复用旧词做公开文案。
9. **未验证听感**：本 lane 只做只读测量，未做听测；v3 05/06 的听感质量、部落发声是否出现人类语音、braam 质感需 v4 试听/人工 QC。

---

## 7. 给 v4 生产 wave 的可执行建议

1. **锁定唯一 SFX 生成模型**：`elevenlabs-sound-v3`；`seed-audio-1.5` 从 v4 SFX 计划移除，仅在插件支持 `audio_generations` 后重新评估。
2. **先零成本复用，再补缺口**：复用 `heartbeat-38hz-52to40.wav`+`synth.py`、`sfx-v3-01/02/05/06/07/09/10`、`sfx-01/02/05/06`；优先修 `sfx-04` 接缝（或本地 38 Hz sub38 替代）；补齐 v3 未产的 **ring ignition（4 s）** 与 **war braam（6 s）**、3 条 **trigger 变体**，必要时补纯号角 5 s（≈$0.15）。
3. **全量 v4 套件按 §4 表执行**（116.4 s≈$0.77），按“先短探针（trigger 0.8 s）→ 事件 → 30 s loop”顺序；每条先 dryRun，后付费，逐条记 LEDGER。
4. **本地层与模型层分离**：heartbeat/sub38/数字静音/接缝修复/转码归一全部本地；模型只交质感/环境/发声/click；braam、ring hum、Second Player tone 按 §4 混合。
5. **每 Age 资产库化**：180 h 按每集 30–50 条估算（SOURCE 180H_SAGA），把 7 类 kit 做成可复用库 + 变体池；对 ambience/drone 用 30 s loop + 本地无缝延展；对 vocalization/click 保留多条变体避免重复感。
6. **QC 闸门**：每条 SFX 过 ffprobe（时长/格式）、ebur128（角色电平）、loop 接缝比、数字静音孔 ≤−70 dBFS；最终混音按 SOUND_BIBLE §6（−14 LUFS / ≤−1 dBTP after AAC / DX −16 / 1.5 s 孔 / 单鼓击 / B♭ 不解决）。
