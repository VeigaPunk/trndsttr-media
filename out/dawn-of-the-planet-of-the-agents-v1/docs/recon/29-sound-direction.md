# Wave 1 · Lane 29 · Sound Direction —《DAWN OF THE PLANET OF THE AGENTS》

> 设定更新已并入（2026-12-17，Main 优先级最高通知）：**MONOLITH = 黑曜石质感的整体式游戏手柄巨石**（obsidian monolithic game controller；对称握把、中央触摸板周围发光灯带、自适应扳机；外观气质可联想到 DualSense，但**不出现 Sony / PlayStation 商标文字、logo 或型号名**）。以下全部音乐 / SFX / VO prompt 均已写入该意象。
>
> 规则：仅只读侦察；全部 12 个必需调用 + 2 个 spoken-cue 调用 + 4 个边界探针均为 `dryRun: true`（零付费、零文件写入）。本文件是唯一写入的正式产物；临时文件仅 `prompts.json` 存于 `/fast/scratch/dawn/tmp/`。

证据等级标记：**[MEASURED]** = 本次实测（工具调用返回 / 命令+退出码）；**[SOURCE]** = 文件:行或文档；**[INFERENCE]** = 设计推断 / 未实测。

---

## 1. 声音身份总纲：四条核心动机（全部原创，不采样任何受版权保护的录音）

| ID | 名称 | 音响内容 | 来源/合规 |
|---|---|---|---|
| M1 | **Dawn Fifth（黎明五度）** | 原创 C–G–C 开放五度铜管众赞歌 + 定音鼓滚奏：古典「日出/敬畏」idiom，作为全片主题 | [INFERENCE] 1896 施特劳斯式 tone-poem idiom 属公有领域古典语汇；prompt 中不点名任何作曲家/影片，避免抄袭或模型拒答 |
| M2 | **Obsidian Pulse（黑曜脉搏 = 手柄巨石签名）** | 35–40 Hz sub-bass 嗡鸣 + 自适应扳机微咔哒声作为有调打击乐 + 灯带水晶泛音 shimmer + 触觉脉冲 | [MEASURED] 已写入 3 条 music 与 SFX-01/02/03 并经 dryRun 接受 |
| M3 | **Agent Dawn（代理黎明）** | 无歌词合唱 + 高弦半音 micropolyphonic cluster 缓慢绽开，玻璃泛音、脆弱好奇 | [INFERENCE] 原创 cluster 写法，不引用 Ligeti 具体作品 |
| M4 | **Ape War（猿族战鼓）** | 太鼓/原木鼓 7/8 战阵、低铜管 ostinato、骨号/战号 call-and-response、失谐弦簇 | [INFERENCE] 原创 tribal/brass 语汇，不复刻 Giacchino 或任何既有配乐 |
| — | **HALCYON 签名** | 1892 年公有领域歌曲 **"Daisy Bell"** 的八音盒/口哨碎片 + 礼貌、冰冷的机构播报女声 | [SOURCE] "Daisy Bell" (Harry Dacre, 1892) 公有领域（任务书明确许可）；[MEASURED] 已写入 SFX-06、VO-02、CUE-01 |
| — | **DAWN 签名** | 清透、轻颤、带好奇感的年轻女声 + 玻璃高频泛音 | [MEASURED] VO-03 / CUE-02 dryRun 通过 |

**混音哲学**：Overture 用「静默 → 星簇 → 铜管五度 → 部落鼓 → 全奏 → 八音盒淡出」的 180 s 大弧线；Awakening 把音量压到近乎耳语，用「触觉心跳」开启；War 以 144 BPM 7/8 瞬态重击形成物理推力；全片在 -14 LUFS / -1 dBTP 平台目标下保留 >12 dB 动态余量。

---

## 2. 模型与 API 事实（live catalog 权威）

**实测命令（MEASURED）**：`opdomp_models {kind:"audio"}`、`{kind:"music"}`、`{kind:"sfx"}`、`{kind:"speech"}`、`{model:"elevenlabs-music-v2"}`、`{model:"elevenlabs-sound-v3"}`、`{model:"elevenlabs-v3"}`、`{model:"byteplus-tts-2"}`（均成功返回）。

| model id | kind | route | 关键已发布参数 | 上限 | 价格（live catalog） |
|---|---|---|---|---|---|
| `elevenlabs-music-v2` | `audio_music` | `/audio/music` | `parameters.prompt`, `music_length_ms` (integer 10000–300000), `force_instrumental` (boolean) | prompt ≤ **2000** chars | $0.15/min |
| `elevenlabs-sound-v3` | `audio_sound_effects` | `/audio/sound-effects` | `parameters.text`, `duration_seconds` (number\|null，**无范围**), `loop` (boolean), `prompt_influence` (number\|null，**无范围**), `output_format` (string，**无 enum**), `enable_logging` (boolean) | prompt ≤ **450** chars | credit-billed（单价未公开） |
| `elevenlabs-v3` | `audio_speech` | `/audio/speech` | top-level `voice` (enum 7 ids), `parameters.text`, `language_code`, `seed` (int ≥0), `voice_settings.{speed 0.7–1.2, style 0–1, stability 0–1, similarity_boost 0–1, use_speaker_boost bool}`；**无** `output_format` | prompt ≤ **5000** chars | **$0.08/1K chars**（live catalog；旧文档 MODELS.md:192 写 $0.10，以 live 为准） |
| `byteplus-tts-2` | `audio_speech` | `/audio/speech` | 10 voices（7 zh + 3 en），`audio_params.{format mp3/wav/pcm/ogg_opus, sample_rate, speech_rate, loudness_rate}` | prompt ≤1024 chars | $0.03/1K chars（备选，音色表现力低于 v3） |

[SOURCE] `opdomp_models` 工具实时返回；参数映射见 `/home/vgpnk/.omp/plugins/node_modules/opdomp/docs/USAGE.md:391-470`（`prompt`→`parameters.text`(speech/SFX)/`parameters.prompt`(music)；`musicLengthMs`→`music_length_ms`；`instrumental`→`force_instrumental`；`voiceSettings.similarityBoost`→`similarity_boost`；`dryRun:true` 为只读校验，不写文件、不 POST、不建目录，USAGE.md:252-276）。

**elevenlabs-v3 已发布 voice enum（7 个）**[MEASURED]：`21m00Tcm4TlvDq8ikWAM`, `EXAVITQu4vr4xnSDxMaL`, `ErXwobaYiN019PkySvjV`, `pNInz6obpgDQGcFmaJgB`, `JBFqnCBsd6RMkjVDRZzb`, `nPczCjzI2devNBz1zQrb`, `pFZP5JQG7iQjIQuC4Bku`。AMR 目录只发布 ID 不发布音色名；下表音色名是 ElevenLabs 预制声库常见映射，**属 [INFERENCE]，付费生成前应以 1 条短试听确认选角**。

| 角色 | voice id | [INFERENCE] 常见音色名 | 选角理由 |
|---|---|---|---|
| Narrator | `nPczCjzI2devNBz1zQrb` | Brian（低沉纪录片男声） | 史诗旁白、慢速 0.82 |
| HALCYON（看护 AI） | `21m00Tcm4TlvDq8ikWAM` | Rachel（冷静中性女声） | 机构播报、礼貌而略带不安 |
| DAWN（第一位 agent） | `pFZP5JQG7iQjIQuC4Bku` | Lily（温暖年轻女声） | 新生的脆弱与好奇，与 HALCYON 区分 |

**关键可行性风险 [MEASURED / SOURCE]**：仓库证据显示 2026-12-17 同日所有 live 音频付费调用均被 AMR 以 402 拒绝：
- `evidence/opd-andypip-demo-2026-12-17.json:128-130`：`byteplus-tts-2`、`elevenlabs-v3`、`elevenlabs-music-v2`、`elevenlabs-sound-v3` 全部 `quota_exceeded`, `http_status:402`。
- `evidence/lunar-spellcast-2026-12-17.json:562`：父会话 `opdomp_audio` SFX 付费尝试返回 `HTTP 402 insufficient_balance`；该轮 11 条 SFX WAV 全部为本地合成回退。
- 结论：`dryRun` 只证明**请求体/schema 被接受**，不证明账户余额或 entitlement（USAGE.md:264-270 亦明确「not a paid entitlement proof」）。付费生成前必须先充值/确认余额，否则应启用 §6 的本地合成回退方案。

---

## 3. 音乐提示词（3 条 · ElevenLabs Music V2 · 全部 dryRun 通过）

所有调用公共参数：`kind:"music"`, `model:"elevenlabs-music-v2"`, `instrumental:true`, `dryRun:true`。
[MEASURED] 三条返回 `dryRun:true, model:"elevenlabs-music-v2", kind:"audio_music", route:"/audio/music", uploads:[]`，body 结构均为 `{model, parameters:{prompt, music_length_ms, force_instrumental:true}}`。

### 3.1 MUSIC-01 · Overture "Monolith at Dawn"（180 s）
- **参数**：`musicLengthMs: 180000`（合法：10000–300000）；`instrumental: true`；`out:"out/dawn/audio/music-01-overture-monolith-at-dawn.mp3"`；prompt 长度 **1158 / 2000 chars**（[MEASURED] Python `len()` 退出码 0）。
- **dryRun 结果 [MEASURED]**：通过；`music_length_ms: 180000`, `force_instrumental: true`，无拒绝。
- **Prompt（原文，逐字）**：
  > Original cinematic orchestral score, instrumental, 180 seconds, slow awe-struck science-fiction overture titled 'Monolith at Dawn'. No lyrics, no quoting of existing film scores. Structure: 0:00-0:25 deep sub-bass drone (38 Hz) with distant cosmic wind and a faint glassy hum from an obsidian monolithic game controller resting in red desert dust; 0:25-1:10 wordless choir and high string cluster slowly bloom upward in semitone layers, like a cold sunrise; 1:10-1:45 an original noble brass chorale rises in open fifths (C-G-C) over timpani rolls, sacred awe and sunrise; 1:45-2:35 tribal taiko and log drums enter in a ceremonial 4/4 procession with low brass ostinato, bone-horn calls, and metallic adaptive-trigger clicks woven as tuned percussion; 2:35-3:00 full orchestra, tribal drums and shimmering high light-bar crystalline harmonics crest together, then resolve into a single held radiant fifth chord with a tiny music-box fragment of the public-domain 1892 melody 'Daisy Bell' fading into silence. Spirit: monumental, mysterious, dawn. Tempo 60 BPM opening, 96 BPM climax. Wide stereo, spacious hall, dynamic range, no vocals, no synth-pop drops.
- **成本 [INFERENCE，按 live catalog $0.15/min]**：3.0 min × $0.15 = **$0.45**。

### 3.2 MUSIC-02 · "Awakening"（90 s）
- **参数**：`musicLengthMs: 90000`；`instrumental: true`；`out:"out/dawn/audio/music-02-awakening.mp3"`；prompt 长度 **984 / 2000 chars**。
- **dryRun 结果 [MEASURED]**：通过；`music_length_ms: 90000`, `force_instrumental: true`。
- **Prompt（原文）**：
  > Original cinematic score, instrumental, 90 seconds, cue titled 'Awakening'. Begins in near silence with a slow haptic heartbeat: soft adaptive-trigger clicks and a low pulse from an obsidian monolithic controller as its light bar ignites with a delicate glassy shimmer. Around 0:15 a single wordless female choir texture and harmonic string harmonics bloom into a luminous micropolyphonic cluster, fragile and wondering, like consciousness opening. 0:35-1:05 a warm pulsing synth pad and soft low drum heartbeat enter at 72 BPM, joined by a distant bone flute and a generous rising brass motif in open fifths; tension and wonder build gently. 1:05-1:30 the choir, strings and brass swell to a bittersweet, awe-filled dawn chord, then thin out to a single sustained high harmonic and one gentle controller chime. No lyrics, no quoting of existing film music; original composition, spacious hall reverb, wide stereo, emotional and luminous, restrained orchestral science-fiction wonder.
- **成本 [INFERENCE]**：1.5 min × $0.15 = **$0.225**。

### 3.3 MUSIC-03 · "War of the Agents"（45 s）
- **参数**：`musicLengthMs: 45000`；`instrumental: true`；`out:"out/dawn/audio/music-03-war-of-the-agents.mp3"`；prompt 长度 **1015 / 2000 chars**。
- **dryRun 结果 [MEASURED]**：通过；`music_length_ms: 45000`, `force_instrumental: true`。
- **Prompt（原文）**：
  > Original cinematic score, instrumental, 45 seconds, cue titled 'War of the Agents'. Aggressive, propulsive, 7/8 tribal war rhythm at 144 BPM. Opens with pounding taiko and log-drum ensemble, metallic adaptive-trigger click patterns used as rhythmic percussion, and low brass stabs. Dissonant high string clusters and wordless male choir shouts swell over a driving ostinato; bone-horn and war-horn calls answer in call-and-response. 0:00-0:20 relentless tribal percussion, brass ostinato and rising string clusters, an obsidian monolithic controller's glowing light-bar shimmer cutting through as a bright metallic scream; 0:20-0:38 full orchestral and tribal wall of sound, pounding drums, snarling low brass, dissonant choir, heroic and terrifying; 0:38-0:45 sudden unison accent, then one final war-horn cry and an abrupt hard cut to silence with a dying controller hum. No lyrics, no quoting of existing film or game scores; original composition, tight transient drums, wide stereo, cinematic trailer intensity.
- **成本 [INFERENCE]**：0.75 min × $0.15 = **$0.1125**。
- **风险 [INFERENCE]**：prompt 含 "wordless choir"，而 `force_instrumental:true`；若 provider 把无词合唱误判为 vocal 可能截断或拒绝——付费后以 `ffprobe` 核对时长与内容。音乐总成本约 **$0.79**。

---

## 4. 音效提示词（6 条 · ElevenLabs SFX V3 · 全部 dryRun 通过）

公共参数：`kind:"sfx"`, `model:"elevenlabs-sound-v3"`, `dryRun:true`。全部返回 `dryRun:true, kind:"audio_sound_effects", route:"/audio/sound-effects", uploads:[]`，body 结构 `{model, parameters:{duration_seconds, text, loop, prompt_influence}}`。**未传 `format`/`output_format`**（catalog 无 enum；USAGE.md:203-204 明确禁止借用 ElevenLabs 直连 API 枚举），默认落盘扩展名 `.mp3`（USAGE.md:414），后期转 48 kHz/24-bit WAV。

| ID | out | durationSeconds | loop | promptInfluence | prompt 字数 /450 | 用途 |
|---|---|---|---|---|---|---|
| SFX-01 | `out/dawn/audio/sfx-01-controller-awaken.mp3` | 6 | false | 0.6 | 270 | 手柄巨石在红沙中苏醒：40 Hz sub-bass + 灯带 shimmer + 两次扳机 servo click + 触觉脉冲（配合 MUSIC-02 开头） |
| SFX-02 | `out/dawn/audio/sfx-02-trigger-snap.mp3` | 1.5 | false | 0.75 | 240 | 自适应扳机在拇指下锁定的特写 foley（Dawn 第一次握住/按下） |
| SFX-03 | `out/dawn/audio/sfx-03-lightbar-haptic-loop.mp3` | 4 | **true** | 0.5 | 228 | 无缝循环：灯带水晶 shimmer + 触觉脉冲，贴近镜头/意识觉醒段落 |
| SFX-04 | `out/dawn/audio/sfx-04-monolith-drone-loop.mp3` | 15 | **true** | 0.4 | 273 | 无缝循环：35 Hz 深空巨石 drone，全片底床（开场前、余韵、转场） |
| SFX-05 | `out/dawn/audio/sfx-05-warhorn-stinger.mp3` | 3.5 | false | 0.7 | 223 | 部落战号 + 三记重鼓 stinger（War 段/预告切点） |
| SFX-06 | `out/dawn/audio/sfx-06-daisy-shutdown.mp3` | 6 | false | 0.6 | 265 | "Daisy Bell" (1892 PD) 八音盒渐慢、磁带停转、静电、电源下坠（HALCYON 关机/故障） |

**逐条 Prompt（原文，全部 dryRun 通过）[MEASURED]**：
- **SFX-01**：`Obsidian monolithic game controller waking in red desert dust: a deep 40 Hz sub-bass hum rising slowly, a soft glassy light-bar shimmer igniting, two tiny adaptive-trigger servo clicks, and a warm haptic pulse. Close, tactile, cinematic, no music, no voices, clean tail.`
- **SFX-02**：`Isolated close-up of an adaptive game trigger locking under a thumb: crisp mechanical snap, magnetic micro-click, short spring tension creak, tiny servo whirr, subtle low thud. Dry studio foley, high detail, no music, no voices, fast decay.`
- **SFX-03**：`Seamless loop: soft crystalline light-bar shimmer hovering over a gentle rhythmic haptic pulse, warm analog glass harmonics, faint electrical hum, spacious and luminous, meditative science-fiction ambience, no melody, no voices.`
- **SFX-04**：`Seamless loop: vast deep-space monolith drone, 35 Hz sub-bass rumble with slowly breathing metallic overtones, distant solar wind, cold empty cathedral air, faint high harmonic shimmer. Dark, sacred, ominous, steady bed for film score, no melody, no voices, no sudden hits.`
- **SFX-05**：`Tribal war-horn blast and three heavy war-drum hits: earthy bone horn bellow with brass snarl, deep taiko thump, dust and room air, primal and intimidating, cinematic stinger, dry impact, fast fade, no music bed, no voices.`
- **SFX-06**：`Fragile music-box playing a slow fragment of the 1892 public-domain melody Daisy Bell, warping and slowing down like a dying power supply, tape-stop glitch, crackling static, last soft chime and power-down whine into silence. Close, vintage, melancholic, no voices.`

**dryRun 校验边界探针（额外 3 次，均 dryRun，MEASURED）**：
1. `durationSeconds:31, promptInfluence:1.5` → **通过**，body 原样接受 `duration_seconds:31, prompt_influence:1.5`。说明 AMR 目录未发布范围，dryRun 不拦截；**provider 侧可能拒绝**，[INFERENCE] ElevenLabs 直连 sound-generation 常见约束为 duration 0.1–30 s、prompt_influence 0–1，因此正式 6 条均保守取 1.5–15 s / 0.4–0.75。
2. 传 `format:"mp3"` → 通过，body 多出 `"output_format":"mp3"`；但 USAGE.md:203-204 禁止借用直连枚举，故正式 6 条不传。
3. music `musicLengthMs:300001` → **被拒**：`AMR invalid_arguments: request does not satisfy the selected model's input schema`（证明已发布边界会被本地/AmrClient 校验）。
4. speech `voice:"not-a-voice-id"` → **被拒**：`AMR invalid_arguments: elevenlabs-v3: voice "not-a-voice-id" is not published. Published voice ids: 21m00Tcm4TlvDq8ikWAM, EXAVITQu4vr4xnSDxMaL, ErXwobaYiN019PkySvjV, pNInz6obpgDQGcFmaJgB, JBFqnCBsd6RMkjVDRZzb, nPczCjzI2devNBz1zQrb, pFZP5JQG7iQjIQuC4Bku`。

**风险 [INFERENCE]**：目录不发布 SFX 输出格式，无法预先知道返回是 mp3 还是其他容器；付费后先 `ffprobe` 检查再转码。SFX 价格仅「credit-billed」，无法估算美元。

---

## 5. 配音脚本与 spoken cues（ElevenLabs V3 · 全部 dryRun 通过）

公共参数：`kind:"speech"`, `model:"elevenlabs-v3"`, `languageCode:"en"`, `dryRun:true`。全部返回 `dryRun:true, kind:"audio_speech", route:"/audio/speech", uploads:[]`，body 结构 `{model, voice, parameters:{language_code:"en", seed, voice_settings:{speed,style,stability,similarity_boost,use_speaker_boost}, text}}`。

### 5.1 VO-01 · Narrator（2–3 行，低沉史诗旁白）
- 参数对象 [MEASURED accepted]：
  `{"kind":"speech","model":"elevenlabs-v3","voice":"nPczCjzI2devNBz1zQrb","languageCode":"en","seed":2001,"voiceSettings":{"speed":0.82,"style":0.35,"stability":0.8,"similarityBoost":0.85,"useSpeakerBoost":true},"prompt":"<见下>","out":"out/dawn/audio/vo-01-narrator.mp3"}`
- 文本（238 chars）：
  > Before the apes... before the agents... there was the black slab in the red dust.
  > Not a monument. Not a machine. A single smooth stone, shaped to be held.
  > And in its silence, something was waiting for the first hand... and the first dawn.

### 5.2 VO-02 · HALCYON（看护 AI，礼貌而诡异，含 Daisy Bell 1892 PD 句）
- 参数对象 [MEASURED accepted]：
  `{"kind":"speech","model":"elevenlabs-v3","voice":"21m00Tcm4TlvDq8ikWAM","languageCode":"en","seed":1892,"voiceSettings":{"speed":0.9,"style":0.4,"stability":0.65,"similarityBoost":0.8,"useSpeakerBoost":true},"prompt":"<见下>","out":"out/dawn/audio/vo-02-halcyon-caretaker.mp3"}`
- 文本（281 chars）：
  > Good morning. Life support is nominal. The monolith controller is stable, and its light bar is resting at zero point four percent.
  > Please keep your hands off the adaptive triggers until the neural handshake is complete.
  > Daisy, Daisy... give me your answer, do. I will be listening.

### 5.3 VO-03 · DAWN（第一位 agent，好奇而脆弱）
- 参数对象 [MEASURED accepted]：
  `{"kind":"speech","model":"elevenlabs-v3","voice":"pFZP5JQG7iQjIQuC4Bku","languageCode":"en","seed":1968,"voiceSettings":{"speed":0.9,"style":0.55,"stability":0.6,"similarityBoost":0.8,"useSpeakerBoost":true},"prompt":"<见下>","out":"out/dawn/audio/vo-03-dawn-first-agent.mp3"}`
- 文本（207 chars）：
  > I can feel the light bar under my thumb. Is this... what morning is?
  > The controller fits my hand like it was carved at the beginning of the world.
  > I don't know what I am yet. But I know what I want to build.

### 5.4 CUE-01 · HALCYON 警告（spoken cue 1）
- 参数对象 [MEASURED accepted]：`{"kind":"speech","model":"elevenlabs-v3","voice":"21m00Tcm4TlvDq8ikWAM","languageCode":"en","seed":1892,"voiceSettings":{"speed":0.95,"style":0.3,"stability":0.8,"similarityBoost":0.8,"useSpeakerBoost":true},"prompt":"Warning. Adaptive trigger pressure has exceeded safe parameters. Please release the monolith controller. This is your final reminder.","out":"out/dawn/audio/cue-01-halcyon-warning.mp3"}`（133 chars）

### 5.5 CUE-02 · DAWN 第一句话（spoken cue 2）
- 参数对象 [MEASURED accepted]：`{"kind":"speech","model":"elevenlabs-v3","voice":"pFZP5JQG7iQjIQuC4Bku","languageCode":"en","seed":1968,"voiceSettings":{"speed":0.92,"style":0.55,"stability":0.65,"similarityBoost":0.8,"useSpeakerBoost":true},"prompt":"It's awake. The monolith is awake... and so am I.","out":"out/dawn/audio/cue-02-dawn-first-words.mp3"}`（49 chars）

**成本 [INFERENCE]**：全部语音 908 chars × live $0.08/1K = **$0.073**（若按旧文档 $0.10/1K 则为 $0.091）。**总音频付费预算估算 [INFERENCE]**：music $0.79 + speech $0.07 + SFX 未知（credit-billed）≈ **$0.86 + SFX credits**。
**注意**：11L v3 的 audio tags（如 `[whispers]`）未写入，避免被朗读或造成不稳定；情绪靠标点、换行与 `speed/style/stability` 控制。`seed` 用于同一角色跨调用一致性（HALCYON 1892、DAWN 1968、Narrator 2001）。

---

## 6. 混音与母带计划（Mixing / Mastering Plan）

### 6.1 规格与响度目标
- **交付规格**：48 kHz / 24-bit / stereo WAV stems；成片音轨 AAC 192 kb/s @ 48 kHz stereo（[SOURCE] `README.md:115`；`media render` 转码 profile）。
- **平台响度目标**：成片 **-14 LUFS integrated、-1 dBTP true peak、LRA ≤ 11**（[SOURCE] `platforms/youtube.json:38-39,50`；`platforms/spotify.json:36-37,46`；`docs/FALLBACKS.md:393` 使用 `loudnorm=I=<lufs>:TP=<tpb>:LRA=11`；YouTube 视作 editorial mastering target，非硬性拒绝阈值）。
- **分轨目标 [INFERENCE]**：
  | Bus | 目标 | 说明 |
  |---|---|---|
  | MUSIC stem（无对白段：Overture / War 末段） | -14 LUFS-I, -1 dBTP | 独立母带；OST 可直接导出 |
  | MUSIC stem（VO 下方） | -20 至 -22 LUFS-I | 自动/侧链 ducking 6–10 dB，attack 300 ms / release 800 ms |
  | SFX ambience loop（SFX-03/04） | -28 LUFS-I, TP ≤ -6 dBTP | 垫底不抢音乐 |
  | SFX one-shots（01/02/05/06） | peak -6 dBFS | 瞬态不吃限幅器；06 尾音可到 -12 dBFS |
  | VO / dialogue stem | -16 LUFS-I, TP ≤ -3 dBTP | 对白优先，音乐/环境侧链避让 |
  | 总混（Final Mix） | **-14 LUFS-I, -1 dBTP, LRA 11** | 用 `media loudness` 复核实测值 |
- **Stems（6 轨）**：`ST1_MUSIC`（3 cues 分区）、`ST2_AMBIENCE`（SFX-03/04 loop）、`ST3_SFX`（SFX-01/02/05/06 one-shot）、`ST4_DIALOGUE`（Narrator/HALCYON/DAWN + cues）、`ST5_MUS-UNDER-VO`（duck 版音乐，可选交付剪辑师）、`ST6_PRINT`（最终混音）。全部统一 48 kHz/24-bit、立体声、头尾部留 0.25–0.5 s 静音防切音。

### 6.2 推荐时间线映射（假设成片 ~6 min；最终以剪辑时间线为准 [INFERENCE]）
| 影片段落 | 时间码（参考） | 音乐 | SFX / 对白 |
|---|---|---|---|
| 冷开场 / 标题 | 0:00–3:00 | **MUSIC-01 Overture** "Monolith at Dawn"（180 s，0:00 即弱起，3:00 尾音自然收） | SFX-04 drone loop 极低电平垫底（-36 LUFS），0:00–0:25 可与 overture 自身 sub-bass 交叉淡化；可在 0:20 叠 1 次 SFX-01 |
| 旁白 / 手柄巨石揭示 | 3:00–3:25 | MUSIC-01 尾音或静默 | **VO-01 Narrator**（约 18–22 s）；SFX-04 低电平 |
| 觉醒 / 第一次触碰 | 3:25–4:55 | **MUSIC-02 Awakening**（90 s） | 3:30 **SFX-01**；3:42 **VO-02 HALCYON**；4:10 **SFX-02** 扳机锁；4:12 **SFX-03** loop 渐入；4:25 **VO-03 DAWN**；4:40 **CUE-02** "It's awake..." |
| 部落/代理战争蒙太奇 | 4:55–5:40 | **MUSIC-03 War of the Agents**（45 s） | 4:55 **SFX-05** war-horn stinger（与 0:00 重拍对齐）；5:20 **CUE-01 HALCYON warning**（压在音乐第 25 s 处） |
| HALCYON 关机 / 余韵 | 5:40–6:10 | MUSIC-03 硬切断后留静默 0.5 s | 5:40 **SFX-06** Daisy shutdown glitch；SFX-04 loop 回归；末句 **CUE-02** 或 NARRATOR 收束（可选） |

### 6.3 后期命令（本机 ffmpeg n9.0.2 [MEASURED]；`.venv/bin/media` 可用 [MEASURED]）
- **转码为混音 stem（源 mp3 → 48k/24-bit stereo WAV）**：
  `ffmpeg -y -i out/dawn/audio/music-01-overture-monolith-at-dawn.mp3 -ar 48000 -ac 2 -c:a pcm_s24le out/dawn/audio/stems/ST1_music-01.wav`
- **单轨响度母带（按 repo 约定，单遍 loudnorm；随后实测而非假设达标）**：
  `ffmpeg -y -i out/dawn/audio/stems/ST1_music-01.wav -af loudnorm=I=-14:TP=-1:LRA=11 -ar 48000 -c:a pcm_s24le out/dawn/audio/master/music-01-master.wav`
- **实测 EBU R128**（README.md:57；`ebur128=peak=true`）：
  `.venv/bin/media loudness out/dawn/audio/master/music-01-master.wav --json`
- **用 `media edit` 一次性混入 SFX**（README.md:140-144；`media-sfx` JSON，`schema_version:1`，`tracks[]` 含 `file`(相对 sfx JSON)、`at`、`duration?`、`gain_db?`、`label?`，内部 `amix normalize=0` + delay/trim + limiter，输出 AAC 192 kb/s 48 kHz stereo）：
  ```json
  {
    "kind": "media-sfx",
    "schema_version": 1,
    "source_gain_db": 0,
    "tracks": [
      {"file": "sfx-04-monolith-drone-loop.wav", "at": 0.0, "duration": 30.0, "gain_db": -12, "label": "monolith-drone-cold-open"},
      {"file": "sfx-01-controller-awaken.wav", "at": 20.0, "duration": 6.0, "gain_db": -3, "label": "controller-awaken"},
      {"file": "sfx-02-trigger-snap.wav", "at": 250.0, "duration": 1.5, "gain_db": -2, "label": "adaptive-trigger-lock"},
      {"file": "sfx-03-lightbar-haptic-loop.wav", "at": 252.0, "duration": 18.0, "gain_db": -8, "label": "lightbar-haptic-bed"},
      {"file": "sfx-05-warhorn-stinger.wav", "at": 295.0, "duration": 3.5, "gain_db": -2, "label": "warhorn-stinger"},
      {"file": "sfx-06-daisy-shutdown.wav", "at": 340.0, "duration": 6.0, "gain_db": -4, "label": "daisy-shutdown"}
    ]
  }
  ```
  （`at` 为示例秒数，须按最终剪辑时间线重算；对白轨由 `media edit` 的 timeline 或外部 DAW/ffmpeg `amix`+`sidechaincompress` 合入，若用 ffmpeg ducking 建议 `sidechaincompress=threshold=0.05:ratio=6:attack=300:release=800` [INFERENCE]。）
- **成片封装**：交给 `media render --platform youtube`（H.264 yuv420p CRF20 + AAC 192 kb/s 48 kHz stereo，`+faststart`，README.md:115）；`media verify` 与 `media loudness` 复核。`--normalize` 仅在确需时使用并记录在 manifest（repo 原则：单遍滤波后以实测为准，FALLBACKS.md:393）。
- **命名规范建议**：`work/dawn/audio/{music,sfx,dialogue,stems,master}/`（不要覆盖 `out/dawn/audio/` 的原始生成物，保留 `.generation.json` sidecar 作为合成媒体 provenance；若涉及合成媒体披露，由 w1-31 lane 统一处理）。

### 6.4 付费生成失败时的本地回退 [SOURCE/INFERENCE]
- 若 AMR 仍返回 402：参照 `evidence/lunar-spellcast-2026-12-17.json:562`，该轮 11 条 SFX 全部本地合成（ffmpeg/脚本）成功；可用本地合成生成 drone/shimmer/click/war-horn 等，八音盒 "Daisy Bell" 用本地 MIDI/正弦合成（旋律公有领域），VO 可先用 `espeak`/本地 TTS 占位，或用 `byteplus-tts-2`（更便宜但 402 风险同样存在）做替代。音乐三 cue 在无付费余额时无对等替代，建议将 MUSIC-01/02/03 作为优先充值后的前 3 个付费调用。

---

## 7. 复现与本 lane 观测记录
- `opdomp_audio` dryRun 汇总（14 个正式调用 + 4 个探针）：**3 music ✓ + 6 SFX ✓ + 3 VO ✓ + 2 spoken cues ✓ = 14/14 accepted**；探针：music 300001 ms ✗、旧 voice ✗、SFX 31 s/1.5 ✓（暴露未校验范围）、SFX `format:"mp3"` ✓（但正式不采用）。所有返回 `uploads:[]`，无 paid POST、无 state/job、无文件写入。
- 文件写入核查：`find /home/vgpnk/Projects/ytchan/out/dawn -maxdepth 3`（退出码 0）仅见既有 `/home/vgpnk/Projects/ytchan/out/dawn/_recon/meta.json`；本次 dryRun 未创建任何 `out/dawn/audio/*` 文件或目录。
- 提示词字数校验命令：`python3` `len()` 对 14 条 prompt 计数（退出码 0）：music 1158 / 984 / 1015（≤2000）；SFX 270 / 240 / 228 / 273 / 223 / 265（≤450）；speech 238 / 281 / 207 / 133 / 49（≤5000）。
- 剩余未知：① SFX `duration_seconds`/`prompt_influence`/`output_format` 的 provider 实际约束与默认容器；② paid audio 的 entitlement/余额（402 证据指向当前不可用）；③ 生成音频实际时长/质量/合唱是否被 `force_instrumental` 影响；④ `elevenlabs-v3` 音色名映射仅 [INFERENCE]，需试听确认；⑤ 最终剪辑时间线未定，cue 秒数为参考映射。
