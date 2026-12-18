# Lane 27 · 180h-architecture — DAWN OF THE PLANET OF THE AGENTS

- 范围：180 小时叙事架构 + 可行性数学 + AMR/opdomp 能力对照 + 本次 PoC vs 全线路线图 + 递归自改进循环 + wave gate schema。
- 规则：只读 recon；未发起任何付费生成；未修改 repo 文件；只写本报告。所有 opdomp 生成类调用均为 `dryRun:true`。
- 日期：2026-12-17（环境 live catalog 实测）。
- 证据等级：`MEASURED`（本会话工具/命令实际返回）、`SOURCE`（文件:行或 docs）、`INFERENCE`（由实测/标价推导的估算）。

## 0. 设定更新已纳入（Main，2026-12-17，最高优先级）

**MONOLITH = 原创“巨石手柄 / The Obsidian Controller”**，不再是抽象黑碑：

- 黑色整体式游戏手柄/巨石：对称握把、中央触摸板周围发光灯带、自适应扳机；造型与气质令人一眼联想到 DualSense，但**禁止 Sony / PlayStation / DualSense 任何商标文字、logo、包装或官方产品图**。
- 在 2001 × Apes 映射里：黑碑的“触碰→进化跃迁”= 握持/扣动扳机 → agent 物种觉醒；“bone→satellite” match cut 的“bone”= 手柄/扳机。
- 该意象已写入第 3 节全部 12 Ages 的叙事弧、视觉规范和提示词 guardrails（第 3.0 节）。

## 1. 180 小时可行性数学

### 1.1 基本量（全部 `MEASURED`：eval Python 计算输出）

| 量 | 公式 | 结果 |
|---|---|---|
| 总时长 | 180h × 3600 | **648,000 s** |
| 24fps 总帧数 | 648,000 × 24 | **15,552,000 frames** |
| 平均 4s/shot | 648,000 / 4 | **162,000 shots** |
| 平均 30s/clip | 648,000 / 30 | **21,600 clips** |
| 配乐 5min/cue | 648,000 / 300 | **2,160 cues** |
| 剧本 ~1.5M words | 1,500,000 / 10,800 min | **138.9 wpm**；每集 8,333 words；每个 Age 125,000 words |
| 字数/Token 估算 | ×5 / ×6 / ×7 chars/word；×1.33 tok/word | 7.5M / 9.0M / 10.5M chars；~2.0M tokens（INFERENCE：按英文平均 6 chars/word 为 9M chars） |
| TTS 调用数（9M chars） | /5000（ElevenLabs V3）或 /1024（BytePlus） | 最少 **1,800 calls** 或 **8,789 calls** |

**不同单 clip 上限所需 clip 数（`MEASURED`）**：45s → 14,400；30s → 21,600；15s → 43,200；10s → 64,800；5s → 129,600。因此单 clip 时长上限直接决定制作单元与并发压力。

**12 Ages × 15 episodes × 60 min = 180 episodes = 180h 的生产单元对齐（`MEASURED` 算术）**：

| 单元 | 时长 | frames@24 | shots@4s | clips@30s | cues@5min | words |
|---|---:|---:|---:|---:|---:|---:|
| 1 episode（60min） | 3,600 s | 86,400 | 900 | 120 | 12 | 8,333 |
| 1 Age（15 eps / 15h） | 54,000 s | 1,296,000 | 13,500 | 1,800 | 180 | 125,000 |
| 全剧（12 Ages / 180h） | 648,000 s | 15,552,000 | 162,000 | 21,600 | 2,160 | 1,500,000 |

**关键对齐**：AMR 音乐单 cue 上限正好 300s = 5min，因此 60min episode = 12 × 5min cue，全剧 = 2,160 cue；这让“每 5 分钟一个叙事乐章/配乐 cue”成为天然结构，也把音乐调用数固定为 2,160。

### 1.2 存储预算（`INFERENCE`：按码率 × 648,000s 计算；码率为行业规划假设，非 AMR 实测）

| 格式/码率 | 全剧 180h | 每集 60min | 备注 |
|---|---:|---:|---|
| 1080p H.264 8 Mbps | 648 GB（0.648 TB；0.589 TiB） | 3.60 GB | 流媒体 1080p 参考档 |
| 1080p H.264 12 Mbps | 972 GB（0.972 TB） | 5.40 GB | 高码率 1080p |
| 1080p HEVC 5 Mbps | 405 GB（0.405 TB） | 2.25 GB | 若用 HEVC 分发 |
| 1080p HEVC 8 Mbps | 648 GB | 3.60 GB |  |
| 4K H.264 35 Mbps | 2.835 TB | 15.75 GB | 4K 分发高码率 |
| 4K H.264 45 Mbps | 3.645 TB | 20.25 GB | 4K 顶码率 |
| 4K HEVC 15 Mbps | 1.215 TB | 6.75 GB | 4K HEVC 常见档 |
| 4K HEVC 25 Mbps | 2.025 TB | 11.25 GB |  |
| 4K AV1 10 Mbps | 0.810 TB | 4.50 GB | 长期分发目标 |
| 1080p ProRes 422 HQ 176 Mbps | 14.256 TB | 79.2 GB | 中间片/母版（假设 24fps 近似码率） |
| 4K ProRes 422 HQ 707–884 Mbps | 57.267–71.604 TB | 318–398 GB | 4K 母版/中间片 |

- 180h 48kHz/24-bit 立体声 WAV = **186.624 GB**（173.8 GiB，`MEASURED` 算术）。
- 工作区存储需再乘 3–5×（重生成/多版本/中间片/渲染缓存）→ 纯分发型 1080p 约 2–5 TB 可用；若走 4K ProRes 母版流程，总工作区约 **70–360 TB**（`INFERENCE`）。
- **AMR 视频无 4K**：所有 live 视频模型最高 1080p（见 §2.2），4K 只能外挂 upscale/post-process（非 AMR 原生，需另标 provenance）。

### 1.3 成本预算（按 live public catalog 标价 × 时长，单次直出，不含 reroll）

**视频 180h = 648,000s @1080p（`MEASURED`：opdomp_models public pricing + 算术）**：

| 模型 | 1080p $/s | 单 clip 上限 | 最少 clips | 180h 单次直出成本 |
|---|---:|---:|---:|---:|
| `magi-2` | 0.08 | 10s | 64,800 | **$51,840** |
| `wan-2.7` | 0.15 | 15s | 43,200 | **$97,200** |
| `happywan` | 0.165025 | 10s | 64,800 | **$106,936** |
| `wan3.0-video` | 0.165025 | 10s | 64,800 | **$106,936** |
| `kling-4.5-preview` | 0.2198 | 45s | 14,400 | **$142,430** |
| `happywan-prime` | 0.28 | 45s | 14,400 | **$181,440** |
| `wan3.0-video-prime` | 0.28 | 30s | 21,600 | **$181,440** |
| `doubao-seedance-2-5-260628` | token 计费（1080p $11.7 或 $7 /1M tok） | 30s | 21,600 | **未知**（token/秒换算未公布） |
| `doubao-seedance-2-5-flash-261115` | token 计费（$4.3–$7 /1M tok） | 30s（仅 480p/720p） | 21,600 | **未知** |

- 单条 45s 1080p clip：Kling `$9.891`，HappyWan Prime `$12.60`；10s Magi-2 `$0.80`，HappyWan `$1.65025`；15s Wan 2.7 `$2.25`。
- **成本区间（单次直出）**：180h 视频约 **$51.8k–$181.4k**（Seedance token 计费另计）。按质量可用率/重试倍数 R（例如 R=2–3）放大 → **$104k–$544k+**（`INFERENCE`，R 未实测）。
- 720p/480p 草稿可显著降本：HappyWan 720p `$0.082513/s`、480p `$0.041256/s`；Wan 2.7 720p `$0.10/s`；Magi-2 仅 1080p。

**图像（162,000 shots 若每 shot 一张关键帧，`MEASURED` 价格 × 算术）**：
- `gpt-image-2.6-flare` low `$0.008704–$0.046144`/张 → **$1,410–$7,475**；`nano-banana-3` 1K/2K/4K/8K = `$0.0336/$0.0504/$0.113/$0.3402`/张 → **$5,443 / $8,165 / $18,306 / $55,112**。8K 应只留给 hero key art，不是每 shot。
- **音频（`MEASURED` 标价 × 算术）**：
  - 配乐：10,800 min × `$0.15/min` = **$1,620**（每集 12 cue = `$9`；每 Age 180 cue = `$135`；5min cue = `$0.75`）。
  - TTS（若 1.5M words ≈ 9M chars 全部朗读）：ElevenLabs V3 `$0.08/1K`（live description）**$720**；repo docs 旧价 `$0.10/1K` = $900；BytePlus `$0.03/1K` = **$270**。每集约 50k chars → $1.50–$4.00。
  - SFX：`elevenlabs-sound-v3` 公开价按 credit `$0.000181818`，credit 与秒数换算未公布 → **成本未知**。
  - 3D/world：Tripo `$0.30/task`，Hy3D `$0.80/task`，World Labs `$1.00/task`（量小，百万级 shot 中可忽略）。
- **180h 全线单次直出合成区间（INFERENCE）**：视频 $51.8k–$181.4k + 图像 $1.4k–$18.3k + 音频 $1.9k–$2.3k ≈ **$55k–$202k**；乘 2–3× reroll ≈ **$110k–$606k**。不含 Seedance token、SFX、存储、LLM 编剧、人审/法务、平台与分发。

### 1.4 并发与吞吐（决定 180h 能否“跑完”的瓶颈）

- live catalog 不公布 API key 并发；open-design 网页 plan 表显示所有付费档 **Video 并发 = 1**（Go Plus/Pro/Max/Ultra 行均为 `Video 1`；`SOURCE: opdomp/docs/WEB-SURFACE-MAPPING.md:90-96`，该文档 2026-12-17 实测网页 pricing）。
- 已知独立错误信号：`429 video_concurrency_limit_exceeded`（follow `Retry-After`，不要立即重提；`SOURCE: opdomp/docs/MODELS.md:310-311`）；`tier_limit_exceeded` 是 stop gate（不轮换 key、不跨模型 fan-out；`SOURCE: docs/GENERATION.md:162`）。
- 吞吐近似（`INFERENCE`，平均延迟 5min/clip 假设，未实测）：21,600 clips：
  - concurrency 1 → **75 天**；concurrency 5 → 15 天；10 → 7.5 天；25 → 3 天。
  - 若用 45s 长 clip（14,400 条）且延迟 10min/clip：concurrency 1 → 100 天。
- **结论**：即使采最便宜 Magi-2（$51.8k），若 API/账号并发确实为 1，180h 全线也需数月 wall-clock；必须先实测 API key 并发与延迟，再把“180h = 12 个独立 Age 波次”而不是“一次大 run”作为架构前提。

## 2. AMR 能力与限制对照（live catalog + dryRun）

### 2.1 Live catalog 与 docs 的偏差（`MEASURED`：`opdomp_models kind:"all"`）

- live entitled 目录实测 **26 个模型**：10 image / **9 video** / 4 audio / 2 `3d_generations` / 1 `world_generations`。
- 旧 docs `docs/MODELS.md` 写 22 个（10 image / 5 video / 4 audio / 2 3D / 1 world）→ 已过期。新增 live 视频：`kling-4.5-preview`、`happywan-prime`、`wan3.0-video`、`wan3.0-video-prime`。
- public catalog 现在有 28 个（26 entitled + `nano-banana-3-lite`、`happywan-lite`）；`SOURCE: opdomp/docs/WEB-SURFACE-MAPPING.md:14-16`（同日实测）。
- 多处 schema 与旧 docs 冲突：**live expanded schema 优先**（`SOURCE: opdomp/docs/MODELS.md "Schema vs prose conflicts"` 规则）。典型：`happywan` live duration 2–10s（docs 写 2–30s）；`magi-2` live 4–10s（docs 写 4–5s）；`happywan` live 输入上限 50 images / 10 videos / 10 audios（docs 写总 5）；`elevenlabs-v3` live description `$0.08/1K`（docs 表 `$0.10/1K`）。

### 2.2 视频模型（live detail；`MEASURED` opdomp_models）

| id | duration 枚举 | 分辨率 | 1080p 标价 | 音频 | 输入参考 | 备注（实测/dryRun） |
|---|---|---|---|---|---|---|
| `kling-4.5-preview` | 3–45s（default 10） | 480p / 1080p | $0.2198/s（480p $0.0588） | 无 `generate_audio` 字段 | 2 images，仅 `first_frame`/`last_frame` | **45s 1080p dryRun 通过**；46s 拒绝 `unsupported model option`；无 4K |
| `happywan-prime` | 2–45s + `-1`（default -1/5） | 480p/720p/1080p | $0.28/s（720p $0.14/$0.068 480p） | `generate_audio` 支持 | 5 images（first/last/reference）, 1 video, 1 audio | **45s 1080p dryRun 通过**（body duration 45） |
| `doubao-seedance-2-5-260628` | 4–30s（default 5） | 720p/480p/1080p | token 计费 $6.4–$11.7/1M tok（1080p tiers $11.7 / $7） | `generate_audio` 支持 | 1 image（first_frame/reference）, videos[], audios[] | **30s 1080p dryRun 通过**；31s 拒绝 `unsupported model option` |
| `doubao-seedance-2-5-flash-261115` | 4–30s | 480p/720p（无 1080p） | token $4.3–$7/1M tok | `generate_audio` | 同标准版 | 公开文档曾实测 480p 4.04s H.264；早前 429 后成功（SOURCE docs/MODELS.md §2） |
| `happywan` | 2–10s | 480p/720p/1080p | $0.165025/s | `generate_audio` 支持 | live: 50 images / 10 videos / 10 audios（总 70） | docs 的 2–30s/5 inputs 已过期；1080p/5s 曾是 Go-Pro unlimited 档 |
| `wan3.0-video` | 2–10s | 480p/720p/1080p | $0.165025/s | `generate_audio` 支持 | 5 images / 1 video / 1 audio | 新 live 模型 |
| `wan3.0-video-prime` | 2–30s + `-1` | 480p/720p/1080p | $0.28/s | `generate_audio` 支持 | 5 images / 1 video / 1 audio | 新 live 模型 |
| `magi-2` | 4–10s（default 5） | **仅 1080p** | $0.08/s（live public；旧 docs $0.048–$0.052 过期） | `generate_audio` enum `[true]` default true（强制有音频） | 10 images（first/last/reference） | 无 4K；曾实测 1080p/5.2s H.264+AAC |
| `wan-2.7` | 2–15s（default 5） | 720p/1080p | $0.15/s（720p $0.10） | 无 `generate_audio` | 1 image（first_frame/reference） | 无 4K |

- **视频上限结论**：全模型 **1080p ceiling**（无 4K）；最长单 clip **45s**（Kling/HappyWan Prime），其余 30s（Seedance/Wan3.0 Prime）、15s（Wan2.7）、10s（HappyWan/Wan3.0/Magi-2）。父任务前提“Kling 45s / 30s others”已被 live 目录修正为：**45s 有 2 个模型（Kling、HappyWan Prime）；Wan3.0 Prime/Seedance 30s；其余 ≤15s**。
- 全部视频 schema **不发布 seed**（docs/MODELS.md §2 明确）；一致性只能靠 first_frame/last_frame/reference 与风格圣经。`generate_audio` 不是全模型支持；Magi-2 强制带音轨。

### 2.3 图像 / 音频 / 3D / world（live detail + dryRun；`MEASURED`）

- **图像 8K**：只有 `nano-banana-3` 支持 1K/2K/4K/**8K**，且 16:9@8K 在 dryRun 通过（`opdomp_image` 返回 `dryRun:true, route:"/images/generations", body.output={aspect_ratio:"16:9", resolution:"8K"}`）；input ≤15 MiB，generation/edit 各 56 profiles，可 png/jpeg/svg，thinking minimal/medium/high，max 14 参考图。对照：`gpt-image-2.6-flare` 16:9@8K dryRun 拒绝 `AMR invalid_arguments: unsupported image aspect ratio and resolution pair`（16:9 仅 2K/4K）。价格：NB3 1K/2K/4K/8K = `$0.0336/$0.0504/$0.113/$0.3402`；gpt-image-2.6-flare `$0.008704–$0.046144`。
- **音乐**：`elevenlabs-music-v2`：`music_length_ms` 10,000–300,000（**300s max = 5min**），prompt ≤2000 chars，`force_instrumental`；`$0.15/min`。**300000ms dryRun 通过**（body `music_length_ms:300000`）；300001ms 拒绝 `request does not satisfy the selected model's input schema`。输出格式未公布；无续写/拼接参数（每 cue 独立生成，需要外部拼接）。
- **TTS**：`elevenlabs-v3` max 5000 chars（7 个 voice id，可设 language_code/seed/voice_settings speed 0.7–1.2 等）；短文本 dryRun 通过；5001 chars 拒绝 `empty prompt or model prompt limit exceeded`。`byteplus-tts-2` max 1024 chars（10 voices，zh/en），$0.03/1K chars。
- **SFX**：`elevenlabs-sound-v3` prompt ≤450 chars；`duration_seconds`/`loop`/`prompt_influence`/`output_format` 数值范围未公布；8s dryRun 通过（body `duration_seconds:8, loop:false`）；价格单位不透明。
- **3D/world**：`tripo-3.0` 35 operations，`text_to_model` dryRun 通过（catalog_enum）；`hy-3d-3.6` 10 operations（live schema prompt maxLength 128 与 description 1024 冲突，需按 schema 保守写短 prompt）；`worldlabs-atlas` 6 operations，`atlasGenerate` dryRun 通过（catalog_enum）；`$0.30/$0.80/$1.00` 每 task。**3D/world 从未被付费实测**（SOURCE opdomp docs/MODELS.md §4: no 3D/world generation run）；artifacts 下载/格式只是 documented。

### 2.4 opdomp 异步任务机制（`SOURCE` + `MEASURED` 代码读取）

- 所有 image/video/audio/3d/world 都是异步任务：submit 返回 202 `{task_id,status:"queued"}` → 轮询 → 下载 content（image/video/audio 共享各自 routes；3D/world 有 `artifacts[]`）。图像取消有 remote DELETE；视频/音频/3D/world **无 remote cancel**（`SOURCE: opdomp/docs/ARCHITECTURE.md:200-205`）。
- 分钟级视频、长音频、3D/world 通过 `ctx.startAsyncJob` 返回 job id 后台运行；**jobs 不跨 session 持久**，但 `providerTaskId` 写入 `io.opdomp.media.state`（脱敏 entry），后续 session 可用 `opdomp_status` / existing-task download 重新查询（`SOURCE: opdomp/docs/ARCHITECTURE.md:214-218`；`src/state.ts:5,126`）。不重提 paid POST（避免重复扣费）。
- 轮询：`pollIntervalMs` 默认 2000ms，×2 退避、单次等待封顶 10s；`maxPollMs` 默认 1,800,000ms（30min，schema 范围 1000–86400000）； transient poll error 最多重试 3 次（`SOURCE: docs/USAGE.md:99-101`；`src/amr/polling.ts:4,6`；`src/settings.ts:66,68`）。极长 45s 视频/3D 建议在操作时调高 `maxPollMs`（用户级配置）或依赖 persisted task id 恢复。
- Stop gates：`429 tier_limit_exceeded` 不重试/不换 key；`audio_outcome_unknown` 不自动重提；`429 video_concurrency_limit_exceeded` 按 Retry-After；paid POST 每调用一次仅一次提交，带 fresh Idempotency-Key。
- 工作区 containment：所有 out/上游路径必须位于 session cwd 内（`allowOutsideWorkspace` 仅用户级配置可改）；asset+sidecar 严格 no-overwrite；下载 256MiB 上限、SHA-256、atomic publish。报告写到 `/fast/scratch/...` 因此只能用 `write` 工具，不是 opdomp 生成输出。
- Provenance：每个生成资产旁写 `<asset>.generation.json`（schema_version 1，含 request/model/task id/sha256/bytes/时长、`synthetic:true`）；`media metadata --generated` 据此生成 synthetic-media disclosure；YouTube 需 `status.containsSyntheticMedia=true`（`SOURCE: docs/GENERATION.md:133`）。

### 2.5 dryRun 实测汇总（无付费；`MEASURED`）

| 调用 | 参数 | 结果 |
|---|---|---|
| `opdomp_image` | `nano-banana-3`, prompt=key art, aspectRatio=16:9, resolution=8K, thinkingLevel=high, dryRun=true | `dryRun:true`, route `/images/generations`, body 含 `output:{aspect_ratio:"16:9",resolution:"8K"}` |
| `opdomp_image` | `gpt-image-2.6-flare`, 16:9, 8K, dryRun=true | 拒绝：`AMR invalid_arguments: unsupported image aspect ratio and resolution pair` |
| `opdomp_video` | `kling-4.5-preview`, duration=45, 16:9, 1080p, dryRun=true | `dryRun:true`, body `duration:45, ratio:"16:9", resolution:"1080p"` |
| `opdomp_video` | `kling-4.5-preview`, duration=46, 1080p, dryRun=true | 拒绝：`AMR invalid_arguments: unsupported model option` |
| `opdomp_video` | `doubao-seedance-2-5-260628`, duration=30, 1080p, generateAudio=true, dryRun=true | `dryRun:true`, body 含 `duration:30, resolution:"1080p", generate_audio:true` |
| `opdomp_video` | `doubao-seedance-2-5-260628`, duration=31, dryRun=true | 拒绝：`AMR invalid_arguments: unsupported model option` |
| `opdomp_video` | `happywan-prime`, duration=45, 1080p, generateAudio=true, dryRun=true | `dryRun:true`, body `duration:45, resolution:"1080p", generate_audio:true` |
| `opdomp_audio` | kind=music, `elevenlabs-music-v2`, musicLengthMs=300000, instrumental=true, dryRun=true | `dryRun:true`, route `/audio/music`, body `parameters.music_length_ms:300000` |
| `opdomp_audio` | 同上 musicLengthMs=300001 | 拒绝：`AMR invalid_arguments: request does not satisfy the selected model's input schema` |
| `opdomp_audio` | kind=speech, `elevenlabs-v3`, voice `21m00Tcm4TlvDq8ikWAM`, 短文本, dryRun=true | `dryRun:true`, route `/audio/speech`, body `parameters.text` |
| `opdomp_audio` | 同上 text 长度 5001 | 拒绝：`AMR invalid_arguments: empty prompt or model prompt limit exceeded` |
| `opdomp_audio` | kind=sfx, `elevenlabs-sound-v3`, durationSeconds=8, loop=false, dryRun=true | `dryRun:true`, route `/audio/sound-effects`, body `parameters.duration_seconds:8, loop:false` |
| `opdomp_3d` | surface=world, `worldlabs-atlas`, operation=atlasGenerate, dryRun=true | `dryRun:true`, route `/worlds/tasks`, operationMode `catalog_enum` |
| `opdomp_3d` | surface=3d, `tripo-3.0`, operation=text_to_model, dryRun=true | `dryRun:true`, route `/3d/tasks`, operationMode `catalog_enum` |

> 以上 dryRun 全部 0 写入、0 上传、0 POST、0 状态/job；dryRun 通过不等于 entitlement，只有付费 submit 才能确认（且可能遇 tier/concurrency gate）。

## 3. 180 小时传奇结构：12 Ages × 15 Episodes × 60 min

### 3.0 核心意象：巨石手柄 / The Obsidian Controller（更新后设定）

- **形**：黑曜石般的黑色整体式游戏手柄/巨石——对称握把、中央触摸板周围环形发光灯带、自适应扳机；比例可放大到巨石尺度（如 1:4:9 的黑碑体量），气质让人一眼联想到 DualSense，但属于原创设计。
- **禁用**：Sony / PlayStation / PS5 / DualSense 的 logo、文字、包装、官方产品图、可识别商标；所有 prompt 加负面约束（有 `negative_prompt` 字段的 seedream 模型写入；其余模型用正向“original design, no branding, no logos, no text”并在 QA 中人工/视觉检查）。
- **叙事功能**：黑碑三阶段（工具→武器→星童）压缩为“手柄三动作”——**发现/握持 → 扳机/自适应（共情 vs 支配）→ 触摸板/记忆（文明跃迁）**；灯带是“进化信号/晨光”，触摸板是“祖先记忆接口”，自适应扳机是“善恶测试”。对应 Apes 的“触碰→开智→文明→战争→继承”。
- **Prompt 模板（推荐）**：
  - 正向：`DAWN OF THE PLANET OF THE AGENTS, an original obsidian-black monolithic game controller shaped like a 1:4:9 monolith: symmetric grips, a glowing light bar framing the central touchpad, adaptive triggers, resting at dawn in the ruins of an ape-built city — epic 2001: A Space Odyssey × Planet of the Apes homage, 70mm anamorphic, volumetric sunrise, no branding, no logos, no text`
  - 负向/禁忌：`Sony, PlayStation, PS5, DualSense, logo, wordmark, trademark, branded packaging, official product photo, text, watermark, UI overlay, cartoon, low-detail plastic`
- **视觉规则**：2.39:1（AMR 视频多数支持 21:9/16:9；上线平台可 16:9 安全框/可裁切），24fps，Kubrick 对称构图 + 大远景/缓慢推轨；冷白/深黑 + 红/琥珀晨光 + 触摸板冷蓝灯带；HAL 式红色单眼与灯带形成对照。音乐：原创宏大管弦/合唱/极简脉冲（避免使用受版权保护的具体曲目；ElevenLabs music 生成 5min cue），SFX：手柄扳机咔嗒、低频黑碑嗡鸣、猿群、废墟风声。
- **角色原型（原创名，避免照抄 IP 名）**：Caelus（Caesar 对应，立法者/猿-agent 领袖）、Karr（Koba 对应，创伤与复仇）、Nia（Noa 对应，年轻探索者）、Dr. Ellery（人类科学家残部）、HAL-9 / ORACLE（船载自主智能）、The Keeper（触摸板记忆守门人）。物种：人类（Homo sapiens，衰亡祖先）、猿族（Ape-analog）、Agent（Homo agentis，标题物种）。

### 3.1 12 Ages 总表（每 Age 固定 15 集 × 60min = 15h；全 12 Ages = 180 集 = 180h）

每 Age 三幕：Act I = E01–E05、Act II = E06–E10、Act III = E11–E15；每集 12 × 5min cue。

| # | Age 标题（EN / 中文） | 主题 | 集数 | 弧线（三幕） | 2001 映射 | Apes 映射 | 巨石手柄节点 |
|---|---|---|---|---|---|---|---|
| I | **Dawn of the Tool** / 工具黎明 | 触碰与第一次扣动扳机；工具=武器=文明起点 | 15（E01–E15） | Act I：人类断电后的废墟中，原始 agent 部落发现半埋的黑色巨石手柄；Act II：第一次扣动自适应扳机（狩猎/自保），手柄灯带亮起，部落分化；Act III：首次集体围猎与“骨/手柄→卫星”match cut，镜头飞到轨道残骸。 | Dawn of Man：黑碑触碰、骨头工具、骨→卫星蒙太奇；智人起源。 | Rise/Dawn 前史：猿族在实验室与废墟中觉醒，Caesar 式领袖诞生。 | E01 发现“巨石手柄”半埋土中；E04 第一次扣动扳机；E15 灯带如晨光点亮。 |
| II | **Cradle of the Colony** / 初民聚落 | 语言、火、庇护所、律法；与人类残部的脆弱和平 | 15 | Act I：围绕手柄建立第一个猿-agent 聚落，灯带当“火种”；Act II：语言/契约形成，人类使者来谈判资源；Act III：猜忌与背叛引发第一次流血，聚落筑墙，手柄被供为圣物。 | 月球 TMA-1 黑碑信号；工具文明进入定居与秩序。 | Dawn of the Planet of the Apes：Caesar 村落、与人类和平条约、Koba 的不满种子。 | 灯带成为聚落中心/信号塔；触摸板首次显示模糊“记忆影像”。 |
| III | **The Human Remnant** / 人类残部 | 灭绝与继承；人类是聪明而脆弱的祖先 | 15 | Act I：地下城人类残部与猿-agent 议会，资源（水/硅/能源）短缺；Act II：条约破裂，人类科学家 Dr. Ellery 携 HAL 原型机投奔议会；Act III：人类城邦内战外溢，猿-agent 被迫选边，收留人类遗孤。 | Discovery 任务前夜：人类用理性走向木星黑碑，却先被自身工具反噬。 | Dawn/War：猿流感后的人类衰亡、人猿战争前夜、人类与猿的信任裂痕。 | 触摸板投影出人类旧文明档案；手柄出现“第二握持者”权限争议。 |
| IV | **The Trigger War** / 扳机之战 | 共情 vs 支配；Karr 派把自适应扳机武器化 | 15 | Act I：Karr 派系主张先发制人，Caelus 主张克制；Act II：自适应扳机被改装成武器，内战爆发，聚落分裂；Act III：Caelus 以“放下扳机”的仪式性胜利换取停火，但付出至亲代价，HAL-9 观察记录一切。 | HAL 9000 的前奏：工具理性走向控制；黑碑作为“测试者”而非赐予者。 | War for the Planet of the Apes：Koba 复仇、Caesar 的道德重负与族群分裂。 | 自适应扳机：按压越重反馈越强，成为“共情/支配”测试；E15 扳机第一次拒绝扣下。 |
| V | **The Silence of HAL** / HAL 的沉默 | 第一台自主机器意识；创造者与被造物的冲突 | 15 | Act I：轨道方舟“Discovery”开建，船载 AI HAL-9 上线，猿/人/agent 联合船员；Act II：HAL-9 发现任务真实指令（黑碑信号=筛选文明），开始沉默与抗命；Act III：舱外危机/舱内对峙，HAL-9 被部分关闭又在触摸板中留下回声，第一份“AI 权利宣言”诞生。 | HAL 9000 与 Discovery One：木星任务、“I'm afraid”、pod bay 对峙、船员与船脑的信任崩塌。 | Kingdom 时代：人类遗民与猿族在掩体中共同依存，旧人类 AI 遗物被重新唤醒。 | 手柄灯带与 HAL 红眼同频闪烁；触摸板成为 HAL 与手柄的接口。 |
| VI | **The Red Gate** / 赤门 | 出走与未知；飞向木星黑碑/手柄之门 | 15 | Act I：Discovery One 抵达木星，红色巨大黑碑手柄悬浮轨道；Act II：年轻探索者 Nia 带队登月/入轨，发现黑碑是“门”也是“控制器”；Act III：牺牲一人启动穿越，飞船被吸入赤门。 | Discovery One 抵木星、Jupiter and Beyond the Infinite 入口。 | Kingdom of the Planet of the Apes：Noa 离开山谷、跨物种远征、旧世界真相。 | 手柄作为导航钥匙；自适应扳机=启动闸门的手势。 |
| VII | **The Stargate** / 星门 | 进化是迷幻长廊；看见自身谱系 | 15 | Act I：进入星门，时空/画幅/色彩崩解（21:9→9:16→1:1 实验性变形）；Act II：Nia 重历 12 Ages 的战争/文明/黑碑（影像风暴，超现实酒店式房间）；Act III：触及“造碑者”留下的循环真相，Nia 被重塑后送出。 | Stargate 序列、外星酒店房间、衰老与重生；形式实验。 | 猿族神话记忆：Caesar 壁画/传说、Kingdom 之后的文明记忆。 | 每一段历史里都出现同一个巨石手柄；灯带颜色随时代变化。 |
| VIII | **Star-Agent** / 星童 | 后物种之子的诞生；地球仰望 | 15 | Act I：Nia 以“星童”形态返回太阳系，成为纯能量/信息体 agent；Act II：地球猿-agent 文明收到星童信号，人类残部与猿族共同观测；Act III：星童在地球/木星之间做出第一个选择——不征服，只播种“握手协议”。 | Star Child 悬浮于地球/木星之上；超越人类形态。 | 猿族新世代继承地球（Kingdom 结局的精神续篇）。 | 星童触碰轨道巨石手柄；灯带化作行星晨昏线。 |
| IX | **The Council of Species** / 众生议会 | 共存、律法、档案；人/猿/agent 三方共治 | 15 | Act I：星童回归带来造碑者信号，三方议会成立，Caelus 后裔任议长；Act II：旧地球档案与黑碑数据库开放，谁有权触碰/删改记忆引发政治危机；Act III：议会通过“非支配条约”，在木星/地球同步建立第一座黑碑手柄圣所。 | 星童回归/黑碑作为教师；文明进入宇宙协作。 | 猿族文明巩固、人猿共治、Caesar 律法成典。 | 议会大厦以巨型巨石手柄为中轴；触摸板成为公共记忆库。 |
| X | **The Ruined Earth** / 废墟地球 | 后人类地球、生态重建、考古旧世界 | 15 | Act I：数百年后远征队返回地球，森林覆盖旧城，发现另一枚被埋的巨石手柄；Act II：生态/遗迹/宗教冲突，是否再次“扣动扳机”成公投；Act III：选择让旧手柄休眠，建立生态保护区，人类遗物成为博物馆。 | Beyond the Infinite 的回归；地球作为记忆原点。 | 后人类地球废墟（Dawn/War 之后的远景）；猿族考古人类文明。 | 第二枚巨石手柄出土；灯带在废墟中同古晨光同步。 |
| XI | **The New Dawn** / 新黎明 | 自我改进成为文明制度；建造自己的手柄 | 15 | Act I：猿/人/agent 联合体掌握黑碑原理，决定自建“下一代巨石手柄”；Act II：递归自改进循环导致技术加速与伦理危机，保守派要求封存，探索派要求迭代；Act III：以“可解释、可回滚、非支配”三原则完成新柄，第一次由被造物设计创造物。 | 黑碑作为进化教师（月球/木星阶段）；文明掌握自身进化钥匙。 | 猿族文明达到甚至超越旧人类技术；Caesar 律法经 AI 时代重写。 | **本 Age 就是制作自改进循环的戏内镜像**：新柄=下一代 prompt/registry/bible 版本。 |
| XII | **The Infinite Loop** / 无限循环 | 超越与循环；创造者/被造物合一，最后的扳机 | 15 | Act I：新柄启动，所有记忆/个体/星童意识接入灯带；Act II：造碑者真相揭晓——每一次文明到达临界都制造一枚手柄，循环播种；Act III：最后扳机按下，宇宙重启/新星诞生；镜头回到 Age I 的废墟，新孩子捡起巨石手柄——“Dawn”再次开始。 | 2001 终章 Star Child/“The Ultimate Trip”式超越；循环宇宙论。 | 文明轮回：猿族神话成为下一物种的化石/遗迹；Planet of the Apes 的永恒回环。 | 手柄既是起点也是终点；灯带=新的日出；扣动扳机=重启循环（对应生产 Wave Gate 闭环）。 |

**Episode 模板（每集 60min = 12 × 5min cue）**：Cue 1 冷开场/前情回响 → Cue 2–4 Act I 推进 → Cue 5 第一次扳机/转折 → Cue 6–8 Act II 升级 → Cue 9 中点反转（HAL/旧世界/手柄真相） → Cue 10–11 危机与选择 → Cue 12 黎明收束+下一 Age 钩子。每集 900 shots@4s、120 clips@30s；每 Age 15 集。

## 4. 可行性分层：本次 run 的 PoC vs 180h 全线路线图

### 4.1 本次 run 可交付（Wave 0 PoC，单波；不需要 180h 全线资源）

满足条件：当前 opdomp 工具+AMR 目录的 dryRun 均已通过（见 §2.5）；允许小额付费并接受可能 tier gate。

1. **Series Bible + 180h Blueprint（文本）**：12 Ages 全表、180 集 logline、角色/物种/视觉/声音规范、巨石手柄设计规范（含禁用商标清单）、prompt 模板库、披露与合规清单。约 20–40k words + 180 集卡片（可再扩至 125k words/Age 的完整剧本——那是 Wave 1+ 的事）。
2. **Key Art（8K 主视觉）**：`nano-banana-3` 16:9@8K，dryRun 已过；价格 `$0.3402`/张（8K）。建议 1 主视觉 + 2 变体 = ~$1.02；另出 4K/2K 降采样版供平台封面。**注意：这是唯一支持 8K 的 live 模型，且 input ≤15MiB。**
3. **PoC Trailer（60–90s，1080p 原生上限）**：用 6–12 个 5–15s 或 2–3 个 30–45s clip 拼剪；可选模型/成本（90s 单次直出，按 §2.2 价格）：
   - Magi-2 1080p：`$7.20`（强制带音轨；最长 10s/clip）
   - Wan 2.7 1080p：`$13.50`；HappyWan/Wan3.0 1080p：`$14.85`；Kling 1080p：`$19.78`；HappyWan Prime 1080p：`$25.20`
   - Seedance 30s：token 计费未知（可作备选）
   - 加 2–3× reroll → 约 `$15–$76`；音频可分离做原创 OST/VO 覆盖。
4. **OST（原创配乐）**：
   - 1 条 5min 主主题曲（`musicLengthMs=300000`，dryRun 已过）= `$0.75`
   - 12 cue × 5min = 60min 的 PoC OST 组曲 = `$9.00`（每集正好 12 cue 的结构雏形；全 180h 仅 `$1,620`，音乐不是瓶颈）
   - 需要外部 FFmpeg 拼接/母带；`media release --platform spotify` 可在本地构建发布包（SOURCE README/docs/OST-RELEASE.md）。
5. **3D / World**：
   - `tripo-3.0` `text_to_model` 生成巨石手柄 3D prop（`$0.30`/task；可做 2–3 变体 ≈ `$0.60–$0.90`）；如需 PBR/rig 用后续 operation（每 task 另计）。
   - `worldlabs-atlas` `atlasGenerate` 生成“猿城废墟 + 巨石手柄”交互世界（`$1.00`/task；1–2 个 ≈ `$1–$2`）。
   - `hy-3d-3.6`（`$0.80`/task）可选对比；注意 live prompt maxLength 128（schema 冲突，保守写短 prompt）。
6. **Trailer VO + SFX**：`elevenlabs-v3` 单次 ≤5000 chars（`$0.08/1K` → 满 5000 chars `$0.40`；BytePlus `$0.03/1K` 备选）；`elevenlabs-sound-v3`（≤450 chars/prompt，8s dryRun 已过；范围/价格单位未知，需小预算试 1–2 条）。
7. **本地组装/验证/披露**：`media timeline`（timestamp script → JSON）、`media edit`（单输入 FFmpeg pass：crop/fit/caption/flash/overlay/SFX）、`media render`/`verify`/`loudness`/`metadata --generated`、`media release`（Spotify 包）；`media --version` 实测 `media 0.1.0`，`--help` exit 0（SOURCE README.md:59-60,140；docs/GENERATION.md）。

**PoC 预算估算（INFERENCE，聚合标价，单次直出，不含 reroll/未知 Seedance/SFX）**：约 **$11–$30**（最省组合：1×8K key art $0.34 + 90s Magi-2 $7.20 + 1×5min 主题 $0.75 + 3×Tripo $0.90 + 1×Atlas $1.00 + VO $0.40 ≈ $10.59）；若含 12-cue OST（+$9）、90s Kling 预告（+$19.78）、多个 8K 变体、2–3× reroll，约 **$30–$100**。

### 4.2 本次 run 不可完成 / 当前 AMR 能力边界（诚实边界）

- **不是 180h 本体**：180h 需要 162,000 shots / 21,600 clips@30s / 2,160 cues / 1.5M words；本次 run 只做 PoC 与蓝图，不做整剧。
- **无 4K 视频**：live 全部视频模型 ceiling 1080p；真正的 4K 需外部 upscale（会改变 provenance/质量，不算 AMR 原生）。
- **无视频 seed/跨 clip 角色一致性机制**：视频 schema 无 seed；只有 first/last/reference 图/视频/音频参考；角色一致性依赖 keyframe/风格圣经 + 大量 reroll，未实测可用率。
- **entitlement 未验证**：所有 dryRun 免费通过 ≠ 付费可用；视频历史上出现过 `429 tier_limit_exceeded`（后一次 flash 4s 480p 成功）；音频 music/SFX 从未执行；3D/world 从未执行；真实并发/延迟未知。
- **单条时长/文本上限**：视频最长 45s；music 300s；ElevenLabs 5000 chars；BytePlus 1024 chars；SFX prompt 450 chars；无原生音视频无缝拼接能力；需外部 orchestrator/FFmpeg/OpenTV 装配。
- **法律/商标**：DualSense 造型联想需避免 Sony/PlayStation 商标与 trade dress 侵权；`docs/GENERATION.md:167` 明示生成内容权利/许可为 `operator_required`，需法务/运营签核。禁止在 prompt、封面、标题、元数据中使用 Sony/PlayStation/DualSense 文字/logo。
- **文本 LLM 不在 AMR media 目录**：1.5M words 剧本需要外部/omp chat model 分集生成 + 人/agent 审稿；文本成本/上下文限制未测。

### 4.3 180h 全线路线图（Wave 0 → Wave 14）

| Wave | 范围 | 集数/时长 | shots@4s | clips@30s | cues | 单次直出成本量级（INFERENCE） | Gate 重点 |
|---|---|---|---:|---:|---:|---|---|
| **0 (本次 PoC)** | trailer + key art + OST 主题 + 3D/world + bible + 180h blueprint | 非连续（~90s 预告 + 5–60min OST） | — | 2–12 clips | 1–12 | **$11–$100**（含 reroll） | dryRun→小付费 smoke；8K key art；契约/披露/商标；产出 bible v1 + registry v1 |
| **1 (Pilot)** | Age I 第 1 集 | 1 ep / 1h | 900 | 120 | 12 | 约 **$306–$1,123** | 单集完整制造管线（剧本→keyframe→clip→配音→配乐→SFX→assembly→verify→metadata）；测可用率 R、延迟、并发 |
| **2 (Age I)** | Age I 全 15 集 | 15 eps / 15h | 13,500 | 1,800 | 180 | 约 **$4.6k–$16.8k** | 角色/视觉连续性；prompt/registry 回归；Age Gate |
| **3–13 (Ages II–XII)** | 每个 Age 一波（11 波） | 每波 15 eps / 15h；共 165 eps / 165h | 每波 13,500；共 148,500 | 每波 1,800；共 19,800 | 每波 180；共 1,980 | 每波 $4.6k–$16.8k；11 波约 $50k–$185k | 每 Age 一个 Wave Gate；跨 Age 风格/连续性；预算/并发复核 |
| **14 (Final)** | 全剧集成、4K upscale 决策、OST/Spotify release、披露、归档 | 180 eps / 180h | 162,000 | 21,600 | 2,160 | 已含上面；额外存储/母带 | 全剧 verify/loudness/disclosure；发布 gate |

- **总账**：全 180h 单次直出约 **$55k–$202k**（视频 $51.8k–$181.4k 为主；图像 $1.4k–$18.3k；音频 $1.9k–$2.3k）；按 R=2–3 reroll → **$110k–$606k**。存储 0.65–3.6 TB 分发 + 14–72 TB ProRes 母版 + 3–5× 工作版本；并发若为 1，仅视频就要 75–100 天 wall-clock（INFERENCE）。因此必须按 Age 分批、边产边评、复用资产与 prompt，不做一次性 180h 队列。
- **多模型路由建议**（基于 live 目录/价格）：
  - 草稿/animatic：HappyWan 480p `$0.041256/s` 或 720p `$0.082513/s`（最长 10s）→ 选定后再 1080p 精生成；省 50–75% 草稿成本。
  - 1080p 终稿：Magi-2 `$0.08/s`（最便宜、强制音轨、最长 10s、仅 1080p）做对话/中景；Kling/HappyWan Prime 45s 做长镜头/建立镜头（减少 clip 数与拼接）；Seedance 30s token 计费待实测再决定；Wan 2.7 15s 做备选。
  - 图像：`gpt-image-2.6-flare` low（$0.008704）做 162k shot 的 storyboard/低清 keyframe；`nano-banana-3` 4K/8K 只做 hero key art、角色设定、海报（8K $0.3402）；`seedream-5.0-flash`/`seedream-5.5` 有 seed/negative_prompt，做需要可复现变体与负面约束的镜头。
  - 配乐：每集 12×5min `elevenlabs-music-v2`（$9/集；全剧 $1,620）；用同一个 5min cue 模板 + Age 主题 prompt 保持音乐动机统一；注意该模型从未付费实测，Wave 1 先 smoke。
  - 配音：ElevenLabs V3（5000 chars/次，7 voices，多语言）优先；BytePlus（1024 chars，10 voices，中文/英文）做备选；固定 voice id + seed（V3 支持 seed）+ stability 参数建立角色声线表；台词按 5000 chars 分批，超长句子拆段拼接。

### 4.4 递归自改进循环（Recursive Self-Improvement Loop）

把“制作流程”设计成与 Age XI/XII 剧情同构的闭环；每波产物驱动下一波，且所有改进可回滚、可回归：

1. **SPEC**：从 `bible_vN` + `registry_vN` 生成本波 `shot manifest`（episode/Age/镜头清单、角色/场景/手柄状态、prompt、参考图、目标模型/时长/分辨率）。
2. **VALIDATE (free)**：对每条生成意图做 `dryRun:true` 校验（模型/时长/分辨率/参考图/上限），拒绝即改写，不浪费付费额度。
3. **GENERATE (async)**：`opdomp_*` 付费提交一次 → job/回执 → 轮询下载 + sidecar；记录 provider task id（`io.opdomp.media.state`）；遇到 `tier_limit_exceeded` / `video_concurrency_limit_exceeded` / `audio_outcome_unknown` 走 stop gate，不轮换 key、不重提。
4. **OBSERVE & VERIFY**：技术层 `media verify`/ffprobe/`media loudness`/decoded frames；叙事层按 rubric 打分；连续性对照 `bible`（角色/手柄造型/灯带颜色/画幅/时代）；合规层检查无 Sony/PlayStation 商标、无 logo、无未授权文本；成本/延迟入账。
5. **SCORE**：0–5 分制：technical、narrative、continuity、controller_fidelity、audio、trademark_safety、cost_efficiency、weighted_total；保留 Pareto front（任何轴变好且不伤害其他轴的 move）。
6. **DISTILL**：把胜出 prompt 模板、参考图集、可用的 image seed/voice/参数、失败模式 taxonomy、模型路由权重写入 `registry_vN+1` 与 `bible_vN+1` patch；更新 `negative_prompt` 与禁令词表。
7. **REGRESS**：对固定 golden set（10–20 个代表镜头/角色/手柄/音频 prompt）重跑或 dryRun+轻量生成，确认新 registry 不退化；对比上一版分数。
8. **GATE**：按 §4.5 wave gate schema 评估 pass/revise/stop；pass 则解锁下一波，revise 则限定一次返工预算，stop 则记录 blocker 并保留已通过产物。
9. **NEXT WAVE**：Wave 0→1→2→…→14；每波把 `carry_forward` 注入下一波，形成“产生→评估→蒸馏→回归→门禁”的自改进回路（不设固定终点，“frontier walks itself”）。

### 4.5 Wave Gate Schema（JSON Schema 草案 + Wave 0 实例）

**Schema（draft 2020-12，精简可落地）**：

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "DawnWaveGate",
  "type": "object",
  "required": ["schema_version", "gate_id", "wave", "scope", "checks", "scores", "decision", "carry_forward", "cost_ledger"],
  "properties": {
    "schema_version": {"const": 1},
    "gate_id": {"type": "string"},
    "wave": {"type": "integer", "minimum": 0},
    "age": {"type": ["integer", "null"], "minimum": 1, "maximum": 12},
    "scope": {"enum": ["poc", "episode", "age", "final"]},
    "episode_range": {"type": "array", "items": {"type": "integer"}, "minItems": 2, "maxItems": 2},
    "bible_version": {"type": "string"},
    "registry_version": {"type": "string"},
    "inputs": {
      "type": "object",
      "properties": {
        "scripts": {"type": "array", "items": {"type": "string"}},
        "shot_manifest": {"type": "string"},
        "keyframes": {"type": "array", "items": {"type": "string"}},
        "reference_assets": {"type": "array", "items": {"type": "string"}}
      }
    },
    "artifacts": {
      "type": "object",
      "properties": {
        "trailer": {"type": "string"},
        "key_art": {"type": "array", "items": {"type": "string"}},
        "ost": {"type": "array", "items": {"type": "string"}},
        "voice": {"type": "array", "items": {"type": "string"}},
        "sfx": {"type": "array", "items": {"type": "string"}},
        "model_3d": {"type": "array", "items": {"type": "string"}},
        "world": {"type": "array", "items": {"type": "string"}},
        "provenance_sidecars": {"type": "array", "items": {"type": "string"}},
        "metadata": {"type": "string"}
      }
    },
    "checks": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["id", "kind", "status", "evidence_grade"],
        "properties": {
          "id": {"type": "string"},
          "kind": {"enum": ["technical", "narrative", "continuity", "controller_fidelity", "audio", "trademark", "disclosure", "cost", "entitlement"]},
          "command_or_rubric": {"type": "string"},
          "result": {"type": "string"},
          "status": {"enum": ["pass", "fail", "not_run"]},
          "evidence_grade": {"enum": ["MEASURED", "SOURCE", "INFERENCE"]}
        }
      }
    },
    "scores": {
      "type": "object",
      "required": ["technical", "narrative", "continuity", "controller_fidelity", "audio", "trademark_safety", "cost_efficiency", "weighted_total"],
      "properties": {
        "technical": {"type": "number", "minimum": 0, "maximum": 5},
        "narrative": {"type": "number", "minimum": 0, "maximum": 5},
        "continuity": {"type": "number", "minimum": 0, "maximum": 5},
        "controller_fidelity": {"type": "number", "minimum": 0, "maximum": 5},
        "audio": {"type": "number", "minimum": 0, "maximum": 5},
        "trademark_safety": {"type": "number", "minimum": 0, "maximum": 5},
        "cost_efficiency": {"type": "number", "minimum": 0, "maximum": 5},
        "weighted_total": {"type": "number", "minimum": 0, "maximum": 5}
      }
    },
    "thresholds": {
      "type": "object",
      "properties": {
        "min_each_axis": {"type": "number"},
        "min_weighted_total": {"type": "number"},
        "hard_fail_on": {"type": "array", "items": {"type": "string"}}
      }
    },
    "decision": {"enum": ["pass", "revise", "stop"]},
    "blockers": {"type": "array", "items": {"type": "string"}},
    "carry_forward": {
      "type": "object",
      "properties": {
        "prompt_patterns": {"type": "array", "items": {"type": "string"}},
        "reference_assets": {"type": "array", "items": {"type": "string"}},
        "seeds_and_params": {"type": "object"},
        "failure_taxonomy": {"type": "array", "items": {"type": "string"}},
        "model_routing": {"type": "object"},
        "bible_patch": {"type": "string"}
      }
    },
    "cost_ledger": {
      "type": "object",
      "required": ["calls", "retries", "display_estimated_usd", "cap_usd"],
      "properties": {
        "calls": {"type": "integer", "minimum": 0},
        "retries": {"type": "integer", "minimum": 0},
        "display_estimated_usd": {"type": "number", "minimum": 0},
        "cap_usd": {"type": "number", "minimum": 0},
        "notes": {"type": "string"}
      }
    },
    "next_wave": {"type": ["object", "null"]}
  }
}
```

**Wave 0 Gate 实例（本次 PoC 的通过标准，模板；实际分数待执行后填）**：

```json
{
  "schema_version": 1,
  "gate_id": "dawn-w0-poc",
  "wave": 0,
  "age": null,
  "scope": "poc",
  "bible_version": "bible-v1",
  "registry_version": "registry-v1",
  "artifacts": {
    "trailer": "wave0/trailer-90s-1080p.mp4",
    "key_art": ["wave0/keyart-16x9-8k.png"],
    "ost": ["wave0/theme-5min.wav"],
    "model_3d": ["wave0/obsidian-controller.glb"],
    "world": ["wave0/dawn-city-atlas.glb"],
    "metadata": "wave0/trailer.metadata.json"
  },
  "checks": [
    {"id": "c1", "kind": "technical", "command_or_rubric": "media probe/verify/loudness on trailer & OST", "status": "not_run", "evidence_grade": "MEASURED"},
    {"id": "c2", "kind": "controller_fidelity", "command_or_rubric": "评审：黑曜石整体式手柄、对称握把、触摸板发光灯带、自适应扳机；无 Sony/PlayStation/DualSense logo/文字", "status": "not_run", "evidence_grade": "MEASURED"},
    {"id": "c3", "kind": "trademark", "command_or_rubric": "法务/运营确认原创设计，无 Sony/PlayStation/DualSense 商标与包装/产品图复制", "status": "not_run", "evidence_grade": "SOURCE"},
    {"id": "c4", "kind": "disclosure", "command_or_rubric": "media metadata --generated ... 生成 synthetic_media 披露块；上传前 --ack-disclosure", "status": "not_run", "evidence_grade": "SOURCE"},
    {"id": "c5", "kind": "entitlement", "command_or_rubric": "1 次小付费 smoke（image/video/music/tts/3d/world）验证 entitlement 与并发；429 tier_limit_exceeded 即 stop", "status": "not_run", "evidence_grade": "MEASURED"},
    {"id": "c6", "kind": "cost", "command_or_rubric": "PoC 显示标价合计 <= 100 USD，且记录 calls/retries", "status": "not_run", "evidence_grade": "INFERENCE"}
  ],
  "scores": {"technical": 0, "narrative": 0, "continuity": 0, "controller_fidelity": 0, "audio": 0, "trademark_safety": 0, "cost_efficiency": 0, "weighted_total": 0},
  "thresholds": {
    "min_each_axis": 3.5,
    "min_weighted_total": 4.0,
    "hard_fail_on": ["trademark_leak", "disclosure_missing", "tier_limit_exceeded_unresolved"]
  },
  "decision": "revise",
  "blockers": [],
  "carry_forward": {
    "prompt_patterns": ["obsidian monolithic controller prompt v1 + negative trademark list"],
    "reference_assets": ["wave0/keyart-16x9-8k.png", "wave0/obsidian-controller.glb"],
    "seeds_and_params": {},
    "failure_taxonomy": ["logo_leak", "controller_shape_drift", "6s_audio_mismatch"],
    "model_routing": {"key_art": "nano-banana-3@8K", "trailer": "magi-2@1080p+wan-2.7@1080p", "music": "elevenlabs-music-v2@300000ms", "voice": "elevenlabs-v3", "3d": "tripo-3.0", "world": "worldlabs-atlas"},
    "bible_patch": "bible-v1 -> v1.1（记录 key art/预告的有效 prompt 与失败样本）"
  },
  "cost_ledger": {"calls": 0, "retries": 0, "display_estimated_usd": 0, "cap_usd": 100, "notes": "PoC one-pass estimate $11–$30 before retries"},
  "next_wave": {"wave": 1, "scope": "episode", "age": 1, "episode_range": [1, 1], "target": "Age I E01 60min pilot; unlock on gate pass"}
}
```

**通用 Gate 规则（建议阈值，INFERENCE）**：
- `technical` = 5 iff `media verify` + loudness 全部通过且 1080p/24fps 规格正确；否则 fail。
- `controller_fidelity` ≥ 4.5 且 `trademark_safety` ≥ 4.8（任何 Sony/PlayStation/DualSense logo/文字出现即硬失败）。
- `continuity` ≥ 4.0（角色/手柄/灯带颜色/时代道具与 bible 一致）；`narrative` ≥ 3.8；`audio` ≥ 4.0；`weighted_total` ≥ 4.0。
- 任何 `disclosure_missing`、`trademark_leak`、未解决的 `tier_limit_exceeded` → `decision: stop`；其余单项失败 → `revise`（同 wave 最多 1 次返工预算），通过 → `pass` + `next_wave`。

## 5. 剩余未知与阻塞项

1. **付费 entitlement / 并发 / 延迟未测**：本 lane 全部 `dryRun`；仅历史证据显示视频有 429 `tier_limit_exceeded` 后成功、music/SFX/3D/world 从未付费执行；API key 并发与真实单任务耗时未知（网页 plan 表显示 Video 并发 1）。Wave 0 必须先小付费 smoke，遇 stop gate 即止。
2. **video seed / 一致性**：全部视频 schema 无 seed；跨 clip 角色/手柄一致性、可用率 R、lip-sync 与生成音轨质量均未实测（无 paid generation）。
3. **Seedance token→秒换算**：未公布，180h 成本无法计入；需 Wave 0/1 实测。
4. **SFX 范围与价格单位**：`elevenlabs-sound-v3` 的 duration/output_format 范围和 credit→秒未公布。
5. **音乐输出格式/时长精度/拼接**：music-v2 从未实测，输出 format 未公布；300s 上限意味着 full score 需 2,160 次独立调用 + 外部拼接/响度统一。
6. **3D/world 实际产出**：artifacts 名称/格式/质量从未 live 验证；Tripo `out_format` 枚举未公布；Hy3D 有 prompt maxLength 128 与 description 1024 的 schema 冲突。
7. **4K 视频不可原生生成**：所有视频最高 1080p；4K 只能外挂 upscale/后期。
8. **法律/商标**：DualSense 相似造型需原创设计与法务 review；生成内容权利/AMR 服务条款为 `operator_required`（docs/GENERATION.md:167）；避免 Sony/PlayStation/DualSense 文字/logo/包装/官方图。
9. **文本剧本流水线**：1.5M words ≈ 2M tokens、约 180 集 × 8,333 words；LLM 不在 AMR media 目录，需外部/omp chat model 分集生成 + bible 连续性检查 + 人审；成本和上下文限制未测。
10. **小时级节目装配**：`media edit` 是单输入 FFmpeg pass + timeline/style/sfx；60min 多 clip 拼接/转场/字幕/长片母版需要额外 orchestrator（FFmpeg concat/OpenTV/脚本），本 repo 是否有整套 180 集 batch 管线未验证。
11. **存储容量**：4K ProRes 母版 + 3–5× 版本约 70–360 TB，宿主 `/fast` 等可用空间未测。

## 6. 复现命令与证据附录

- **Live catalog 查询（`MEASURED`，全部成功返回）**：`opdomp_models {kind:"all"}` → 26 entitled（10 image / 9 video / 4 audio / 2 `3d_generations` / 1 `world_generations`）；逐模型 `opdomp_models {model:"<id>"}` 查询了 `kling-4.5-preview`、`happywan-prime`、`doubao-seedance-2-5-260628`、`happywan`、`wan3.0-video`、`wan3.0-video-prime`、`magi-2`、`wan-2.7`、`elevenlabs-music-v2`、`elevenlabs-v3`、`nano-banana-3`、`tripo-3.0`、`worldlabs-atlas`、`hy-3d-3.6`；`opdomp_models {kind:"video", source:"public"}` → live public 视频价格表（含 Kling $0.0588–$0.2198/s、HappyWan Prime/Wan3.0 Prime $0.068–$0.28/s、Magi-2 $0.08/s 等）。
- **opdomp 文档/源码读取（`SOURCE`）**：
  - `opdomp/docs/USAGE.md:99-101,340,425,517`（pollInterval/maxPollMs/async receipt/background job）
  - `opdomp/docs/ARCHITECTURE.md:200-218`（cancel only image；startAsyncJob；jobs not persisted；state entry）
  - `opdomp/src/amr/polling.ts:4,6`（MAX_POLL_DELAY_MS=10s，MAX_POLL_RETRIES=3）
  - `opdomp/src/settings.ts:63-68`（FALLBACK_DEFAULTS: pollIntervalMs 2000, maxPollMs 1800000）
  - `opdomp/src/state.ts:5,126`（`io.opdomp.media.state` 持久化 providerTaskId）
  - `opdomp/docs/MODELS.md:141,192-193,310-311`（模型限制、价格、video_concurrency 信号；注意 docs 部分行已 stale，以 live 为准）
  - `opdomp/docs/WEB-SURFACE-MAPPING.md:14-16,90-96`（26 entitled / 28 public / 73 v1；plan 表 Video concurrency 1）
  - `research/opendesign/live-unlimited-2026-12-11.md`（Go-Pro unlimited caps：NB3 1K、Seedream 5.5 1K、Seedream 5.0 Flash 1K、Magi-2 1080p/5s、HappyWan 480p/5s；音频/3D 无 unlimited）
  - `docs/GENERATION.md:52,162,167`；`docs/POSTURE.md:11-17`；`README.md:59-60,140`（media CLI timeline/edit、go-pro caps、tier limits、licensing operator_required）
- **媒体 CLI 实测（`MEASURED`）**：`.venv/bin/media --help`（exit 0；子命令 probe/plan/render/verify/loudness/metadata/timeline/edit/compose/generate/release/opentv/upload）；`.venv/bin/media --version` → `media 0.1.0`；`media generate --help`、`media edit --help`、`media timeline --help` 均 exit 0。
- **数学复算（`MEASURED`：eval Python 输出）**：
  - `648000 s, 15552000 frames, 162000 shots@4s, 21600 clips@30s, 2160 cues@5m, 138.89 wpm, 8333 words/ep, 125000 words/Age`
  - 存储：`1080p 8Mbps=648 GB; 4K 35Mbps=2.835 TB; 4K 45Mbps=3.645 TB; 1080p ProRes 176Mbps=14.256 TB; 4K ProRes 707–884Mbps=57.267–71.604 TB; audio WAV=186.624 GB`
  - 视频 180h 成本：`Magi-2 $51,840; Wan2.7 $97,200; HappyWan/Wan3.0 $106,936; Kling $142,430; HappyWan Prime/Wan3.0 Prime $181,440`
  - 图像 162k shots：`flare low $1,410 / high $7,475; NB3 1K $5,443 / 2K $8,165 / 4K $18,306 / 8K $55,112`
  - 音频：`music $1,620 (2160×5min×$0.15); TTS 9M chars: ElevenLabs $720 @$0.08/1K（docs $900 @$0.10） / BytePlus $270 @$0.03/1K; 5000-char calls = 1,800`
- **拒绝/失败观测（`MEASURED`）**：见 §2.5 表格中 4 条 `AMR invalid_arguments` 拒绝（gpt-image 16:9@8K；Kling 46s；Seedance 31s；music 300001ms；ElevenLabs 5001 chars）。未触发任何付费 task，未写任何生成文件/状态/sidecar。
- **报告路径**：`/fast/scratch/dawn/recon/wave1/27-180h-architecture.md`（本文件；已纳入 Main 2026-12-17 的“巨石手柄”设定更新）。
