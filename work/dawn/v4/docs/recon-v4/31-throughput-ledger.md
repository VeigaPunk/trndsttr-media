# 31 — v4 吞吐与花费账本（Throughput & Spend Ledger）

Lane: `ReconThroughputLedger` · 2026-12-18 · READ-ONLY：未改 repo/out/work，未付费生成，未上传，未安装。
`opdomp_models` 调用 3 次（串行）：`source:"public"` 全量目录、`model:"doubao-seedance-2-6-261215"`、`model:"seed-audio-1.5"`。
证据标签：**MEASURED**（本轮实测/读 sidecar）· **SOURCE**（仓库文件/目录）· **INFERENCE**（基于实测的推算）。

## 0. 结论摘要（先给决策）

1. **历史视频吞吐（MEASURED）**：`kling-4.5-preview` 10 s 1080p 均 **22.8 s wall / 输出秒**（n=4，207–275 s）；`magi-2` 5 s 1080p **20.2 s/s**（105 s，n=1；跨项目语料 median 121 s/5 s = 24.2 s/s）；`doubao-seedance-2-5-260628` 12 s 1080p 有音 **10.5 s/s**（127 s，n=1，最快）。**视频并发历史安全上限 = 3**（3 条重叠无 429；未见 >3 实测）。
2. **音频并发（MEASURED）**：music 6 条同批突发 → **4/6 `failed: server_busy`**，2 条成功；随后逐条串行重提 17–28 s 全部成功 → **music 必须串行（并发 1）**。VO 5 条同秒提交 4 s 全成；SFX 7 条两批 4–29 s 全成。
3. **402 历史**：2026-12-17 与 2026-12-18 v3 均有 HTTP 402 `insufficient_balance`/`quota_exceeded` 记录（详见 §6）；v3 p-plates 被 402 拦住 12 个图像调用（估 $1.68）。**402 = 立即停付费提交，不重试/不换 key/不跨模型 fan-out**。
4. **新模型价格（SOURCE, 2026-12-18 目录）**：`doubao-seedance-2-6-261215` 原生 **4K**（4–30 s，30 图/10 视频/10 音频；token 计费 $3.2–12.8/M，1080p≈$0.622/s、4K≈$1.011/s，INFERENCE）；`seed-audio-1.5` $0.05–0.9/min；`seedream-5.5` $0.02–0.079/张；`gpt-image-2.6-flare/sunburst` $0.025/$0.045/$0.053；`nano-banana-3` 4K $0.113 / 8K $0.3402；`nano-banana-2` 4K $0.151；`nano-banana-2-lite` $0.034。
5. **v4 wave 推荐预算**（12 图 + 8 motion + audio/VO + poster/covers + 4K/8K 本地/生成）：**单次直出 ≈$44–46**；含 reroll（图×1.57、视频×2、音频×1.1）**≈$83–86**；建议授权 **$100**、硬上限 **$150**（含 Seedance 2.6 4K 重roll 或额外 8K upscale）。Wall-clock 单轮 **≈25–35 min**（关键路径视频 C=3 ≈10 min；v3 实测 25 个调用窗口 11 min 为锚点）。
6. **180h 全片（INFERENCE on MEASURED）**：推荐 4 模型 mix **$94.1k 单次直出 / $166k 两轮规划**；70/30 magi/kling blend **$79.0k 单次 / $158k R=2**；全 magi **$51.8k**；全 Kling **$142.4k**；全 Seedance 2.5 1080p **$368.5k**；Seedance 2.6 4K **≈$655k 单次**（token 换算未实测）。视频 wall-clock 在 C=3 下 **≈53.6 天（R=1）/ ≈107 天（R=2）**（mix）；Seedance 2.5 全量 26.3 天但贵 3.9 倍。本地 1080p 母版编码 ≈1.3 天（纯 x264）/ ≈8.7 天（v3 冷构建 1.16 s/s 单进程）；4K 本地 ≈4.9–6.0 天；8K 全片 ≈14.4 天+ 且需 ~11–15 TB，不可行。非视频 ≈$3.6–6.2k 单次。

## 1. 实测吞吐基线（MEASURED，sidecar `finished_at − started_at`）

### 1.1 视频（含下载，1 s 粒度）
| 模型 / 规格 | n | wall (s) | s wall / 输出秒 | MB/s | 来源文件 |
|---|---:|---:|---:|---:|---|
| `kling-4.5-preview` 10 s 1080p | 4 | 207, 215, 220, 275（均 229.3；中位 217.5） | **22.8**（20.6–27.4） | 0.85–3.90 | `out/...-v1/assets/video/shot-0{1,2,4}*.generation.json`; `work/dawn/v3/shots/v3-04-*.generation.json` |
| `magi-2` 5 s 1080p（强制音频） | 1 | 105 | **20.2** | 0.78 | `out/...-v1/assets/video/shot-03-halcyon-magi.mp4.generation.json` |
| `magi-2` 5 s / 4 s（r13 跨项目语料） | 63 / 32 | min/med/max 85/121/435；102/207/516 | 24.2 / 51.8（中位） | — | SOURCE `docs/recon-v2/13-opdomp-video-contract.md` |
| `doubao-seedance-2-5-260628` 12.064 s 1080p+audio | 1 | 127 | **10.5** | 2.38 | `work/dawn/v3/shots/v3-07-stargate-seedance.mp4.generation.json` |
| `happywan` 5 s（r13 语料） | 39 | 195/420/787 | ~84（中位） | — | SOURCE r13（其他项目/负载，规划留余量） |
| `doubao-seedance-2-6-261215`（新） | 0 | 未测；按 2.5 1080p 10.5 s/s、4K 取 15–30 s/s 估 | INFERENCE | — | 本轮 `opdomp_models` |
| Kling 30–45 s、wan/happywan-prime、Seedance 30 s | 0 | 未测；线性外推 22.8 s/s（45 s ≈17 min < 30 min `maxPollMs`） | INFERENCE | — | — |

### 1.2 图像（`started_at→finished_at`）
| 模型 / 规格 | n | wall (s) | 备注 |
|---|---:|---|---|
| `gpt-image-2.6-sunburst` 16:9 4K `quality:high` | 13 | 48,49,51,58,59,61,68,71,77,81,98,108,181（中位 68，均 77.7） | 输出 3840×2160，4.9–13.7 MB；含 v3 5 张（51–108 s） |
| `nano-banana-3` 2:3 8K | 2 | 74, 122 | 6656×9984，33.7–37.2 MB JPEG |
| `nano-banana-3` 16:9 4K | 1 | 69 | 5440×3060，11.5 MB |
| 失败样本（v3 p-plates） | 2 | 190 / 371 | `provider_deadline_exceeded`（saltflat-edgeon nb3 4K、korvus-head sunburst） |

### 1.3 音频 / VO / SFX / 3D
| 类型 / 模型 | n | wall (s) | 备注 |
|---|---:|---|---|
| music `elevenlabs-music-v2` 120 s | 4 | 17,17,18,18 | 0.15 s/s |
| music 300 s | 4 | 27,27,28,28 | 0.09 s/s；v3 6 条突发 4 条 `server_busy` |
| VO `elevenlabs-v3` | 19 | 4–8 | v3 5 条同秒提交均 4 s |
| SFX `elevenlabs-sound-v3` | 13 | 4–9（1 条 29 s：`sfx-v3-07-tribe-vocalization.wav`） | 1–30 s 时长；WAV 48k 需 `format:"wav_48000"` |
| 3D `tripo-3.0` | 1 task | 2 | 3 artifacts 同任务（8.1 MB GLB + 2 PNG） |

### 1.4 并发与失败实测（MEASURED）
- **视频 3 并发安全**：wave-1 2026-12-18 00:55:59–00:56:00Z 同时提交 2×kling(10 s)+1×magi(5 s) → 207/105/275 s 全部成功，无 429；v3 03:06:57Z 2 并发（kling+seedance）→ 215/127 s 成功。
- **图片 3–4 并发**：wave-1 00:49:20Z 4 张同批成功；v3 03:09:25Z 3 张 sunburst 同批成功（59/98/51 s）。但 v3 出现 2 次 `provider_deadline_exceeded`（190/371 s），且 402 在 4–5 s 内拒单。
- **音频**：music 6 并发突发 → 4 失败 `failed: server_busy`（remote `{status:"failed", assetCount:0, error:"server_busy"}`），2 成功；串行重提 4 条 17–28 s 全成。VO/SFX 批量安全（wave-1 同批 8 条音频成功；v3 5 VO + 7 SFX 均成功）。
- **全部付费类型同时**：wave-1 峰值 10（SOURCE r31）；v3 最后一个成功资产落地于 03:14:09Z（自 03:03:10Z 起 11 min），期间完成 5 图 + 2 视频 + 6 music + 7 SFX + 5 VO（随后 2 次图像 `provider_deadline_exceeded` + 402 拒单），总花费 ≈$14–20（p-audio ≈$4.23–6.78、p-video-a ≈$9.04、p-plates $0.265–0.431）。

## 2. 目录价格（SOURCE：`opdomp_models source:"public"` 2026-12-18；旧目录 `catalog/generation.json` 2026-12-11）

| 模型 | kind | 公开价格 | 本轮备注 |
|---|---|---|---|
| `gpt-image-2` | image | low $0.006 / med $0.053 / high $0.211 | 4× sunburst，不推荐 |
| `gpt-image-2.6-flare` / `sunburst` | image | low $0.025 / med $0.045 / high $0.053 | 4K 仅 16:9/9:16；16 refs ≤30 MiB |
| `nano-banana-3` | image | 1K $0.0336 / 2K $0.0504 / 4K $0.113 / 8K $0.3402 | 唯一 8K（14 比例）；refs ≤15 MiB |
| `nano-banana-2` / `2-lite` | image | 4K $0.151（1K 0.067/2K 0.101）；lite $0.034（1K only） | NB2 可 seed |
| `seedream-5.0-flash` / `5.0` / `5.0-pro` / `5.5` | image | $0.018 / $0.035 / $0.045–0.09 / $0.02–0.079 | 最高 2K–3K；5.0-flash 有 seed+negativePrompt |
| `kling-4.5-preview` | video | 1080p $0.2198/s · 480p $0.0588/s | ≤45 s；24 fps；帧角色仅 ff/lf |
| `magi-2` | video | $0.08/s（仅 1080p） | ≤10 s；强制音频；25 fps |
| `wan-2.7` | video | 1080p $0.15/s · 720p $0.10/s | ≤15 s；无 21:9 |
| `wan3.0-video` / `happywan` | video | 1080p $0.165025/s · 720p $0.082513 · 480p $0.041256 | ≤10 s |
| `wan3.0-video-prime` / `happywan-prime` | video | 1080p $0.28/s · 720p $0.14 · 480p $0.068 | ≤30 / 45 s |
| `doubao-seedance-2-5-260628` | video | $11.7/M tok（1080p 无视频输入）· $7/M（有视频输入）；720/480p $10.7/$6.4 | ≤30 s；1080p 上限 |
| `doubao-seedance-2-5-flash-261115` | video | $7/M · $4.3/M（≤720p） | 无 1080p |
| **`doubao-seedance-2-6-261215`** | video | $12.8/M（1080p 无视频输入）· $7.7/M（有视频输入）；720p $11.7/$7；**4K $5.2/$3.2** | **原生 4K**；4–30 s；30 图/10 视频/10 音频/50 总输入；无 seed/watermark 参数 |
| `elevenlabs-music-v2` | audio_music | $0.15/min | ≤300 s/次；无 seed/format |
| `elevenlabs-v3` | audio_speech | $0.08/1K chars（预算按 $0.10） | ≤5,000 chars；MP3 44.1k mono；5 个 cast voice 2026-12-31 过期 |
| `byteplus-tts-2` | audio_speech | $0.03/1K chars | ≤1,024 chars；10 voices（3 EN）；wav/48k |
| `elevenlabs-sound-v3` | audio_sfx | $0.000165/credit（40 cr/s ≈ $0.0066/s，INFERENCE） | ≤30 s（provider）；prompt ≤450 |
| **`seed-audio-1.5`** | audio_generations | default $0.15/min · separate_audio $0.05/min · dubbing_video $0.6/min · reference_video $0.9/min | 新模型：text/参考图/音频/视频、分轨、配音；wav/mp3/ogg_opus/pcm |
| `tripo-3.0` / `hy-3d-3.6` / `worldlabs-atlas` | 3d/world | $0.30 / $0.80 / $1.00 per task | atlasGenerate 需 contextFrames+targetCameras，否则 502 |

**token→$/s（INFERENCE，按 24 fps 公式 `W×H×24/1024` tok/s）**：1080p = 48,600 tok/s → Seedance 2.5 $0.5686/s（视频输入 $0.3402/s）；Seedance 2.6 1080p $0.6221/s（$0.3742/s）；Seedance 2.6 4K = 194,400 tok/s → **$1.0109/s（$0.6221/s）**（若 4K 为 30 fps 则 ×1.25 → $1.264/s）。2.5 的公式在 v3 实测 12 s 任务上无法用 sidecar 验证（sidecar/status 不暴露 usage/cost）。

## 3. v4 生产波预算与 wall-clock（INFERENCE on MEASURED）

### 3.1 12 张图像（照 v3 `p-plates-report.md` ready-to-run 精确清单）
| 批次 / 依赖 | 文件 | 模型/规格 | 单价 | 小计 |
|---|---|---|---:|---:|
| B1（先跑） | `korvus-head-v3.png`、`white-room-v3.png` | sunburst 16:9 4K high | $0.053 ×2 | $0.106 |
| B1 | `saltflat-edgeon-v3.jpg` | nb3 16:9 4K | $0.113 | $0.113 |
| B1 依赖 | `korvus-body-v3.png`（需 korvus-head）、`second-player-8k.jpg` | sunburst 4K high $0.053 + nb3 16:9 8K $0.3402 | — | $0.3932 |
| B1 依赖 | `saltflat-frontal-v3.jpg`（需 saltflat-edgeon） | nb3 16:9 4K | $0.113 | $0.113 |
| B2 | `migration-fog-bridge-v3.jpg` | nb3 16:9 4K | $0.113 | $0.113 |
| B2 | `bridge-ranks-8k.jpg`（21:9 8K）、`poster-bg-v3-8k.jpg`（2:3 8K） | nb3 8K | $0.3402 ×2 | $0.6804 |
| B2 | `twohander-ring-teal-v3.png`、`twohander-tower-v3.png`（需 korvus-head）、`keyart-01-v3-candidate.png` | sunburst 4K high | $0.053 ×3 | $0.159 |
| **合计** | 12 张：6 sunburst 4K + 3 nb3 4K + 3 nb3 8K | | | **$1.6776**（reroll ×1.57 = **$2.63**） |

- Wall-clock：C≤3、4 轮（B1 3 张 → 3 张 → B2 3 张 → 3 张），每轮 60–125 s → **≈4–8 min**（8K 74–122 s、sunburst 中位 68 s）。
- 备选：全 flare/sunburst 4K high 12×$0.053=$0.636；全 NB3 4K 12×$0.113=$1.356；全 NB3 8K 12×$0.3402=$4.08；previz 用 seedream-5.0-flash 2K 12×$0.018=$0.216 或 seedream-5.5 12×$0.02–0.079=$0.24–0.95（非 max-res）。
- 注意：`twohander-ring-crimson-v3.png` 由本地 `magick` 从 teal 派生（$0，见 p-plates report）；8K 输出 >15 MiB 不可作 NB3 参考图；v3 已观测 2 次 `provider_deadline_exceeded`。

### 3.2 8 个 motion shots（推荐 slate；价格见 §2，wall 用 §1 实测 s/s）
| # | shot（建议） | 模型/规格 | 时长 | 成本 | wall（估） |
|---:|---|---|---:|---:|---:|
| 1 | V3-01 reveal orbit（ff+lf） | `kling-4.5-preview` 1080p adaptive | 12 s | $2.64 | 274 s |
| 2 | V3-02 migration fog（first_frame+audio） | `doubao-seedance-2-5-260628` 1080p | 15 s | $8.53 | 158 s |
| 3 | V3-05 bridge war（image+video ref） | `doubao-seedance-2-5-260628` 1080p | 12 s | $6.82（有视频输入档 $4.08） | 126 s |
| 4 | V3-06 two-hander ring（ff+lf） | `kling-4.5-preview` 1080p adaptive | 8 s | $1.76 | 183 s |
| 5 | V3-08 second player（first_frame） | `kling-4.5-preview` 1080p | 12 s | $2.64 | 274 s |
| 6 | KORVUS / bridge-ranks motion | `kling-4.5-preview` 1080p | 10 s | $2.20 | 228 s |
| 7 | Silent Monolith 15 s teaser | `kling-4.5-preview` 1080p | 15 s | $3.30 | 342 s |
| 8 | 4K hero（原生 4K 探针） | `doubao-seedance-2-6-261215` **4K** | 10 s | $10.11（视频输入档 $6.22） | 150–300 s（未测，15–30 s/s） |
| | **合计（8 条）** | 57 s Kling + 27 s Seedance 2.5 + 10 s Seedance 2.6 4K | 94 s | **$37.99**（区间 $35.25–38.0） | Σ1786 s → C=3 **≈595 s ≈9.9 min** |

- 若不要原生 4K（第 8 条改 Kling 12 s $2.64）：合计 **$30.52**；reroll ×2 = **$61.0**。若只做 r28 剩余 5 条新镜（V3-01/02/05/06/08，其余复用 v3-04/07）：**$22.39**（有视频输入档 $19.65）。
- 全 1080p 且 8 条 reroll ×2：**$76.0**；加第 8 条 4K reroll：同 ×2 已含。
- 其他模型单条参考（10 s / 15 s）：`magi-2` 10 s $0.80 / ~202 s；`wan-2.7` 15 s $2.25 / ~342 s；`wan3.0-prime` 10 s $2.80 / ~228 s；`seedance-2.6` 1080p 12 s $7.46 / ~126 s（未测，按 2.5 10.5 s/s）；`seedance-2.6` 4K 10 s $10.11 / 150–300 s。
- 执行：dryRun → 检查 out/sidecar 不存在 → C≤3 分批（3+3+2，先 1080p 后 4K 探针）→ 每条立即写 `LEDGER.jsonl`（`providerTaskId` 不可重提）。

### 3.3 Audio / VO
| 项 | 数量/规格 | 单价 | 成本 | wall |
|---|---|---|---:|---:|
| Music（新 1×120 s + 4×300 s = 24 min） | `elevenlabs-music-v2` instrumental | $0.15/min | **$3.60**（若失败 music 计费最坏 +$2.55） | 串行 2×17–18 s + 4×27–28 s = **≈2.5 min** |
| VO 新台词（≈10 句 ≈1,500 chars） | `elevenlabs-v3` | $0.08/1K | **$0.12** | 4–8 s/条，可批量 ≈20 s |
| 角色声纹参考包（5 角色 ×1,500 chars = 7,500 chars） | `elevenlabs-v3`（2026-12-31 前必须锁） | $0.08/1K | **$0.60** | 5–10 条 ≈30 s |
| SFX（10×30 s = 300 s；或 v3 同规模 93 s） | `elevenlabs-sound-v3` | $0.0066/s（INFERENCE） | **$1.98**（93 s = $0.61） | 4–9 s/条，7–8 并发 ≈1 min |
| 备选：`seed-audio-1.5` text/separate_audio | 300 s | $0.15/min（separate $0.05/min） | $0.75（$0.25） | 未测；先单条 probe |
| 备选：`seed-audio-1.5` dubbing_video | 104 s 预告 / 语言 | $0.6/min | $1.04/语言 | 未测 |
| **Audio 小计** | | | **$4.23–6.30**（×1.1 reroll = $4.65–6.93） | 与图片并行，music 串行 2.5 min |

- 侧车缺口：v3 VO sidecar 不记 `voice/voiceSettings/seed/languageCode`（r05 MEASURED），必须另写 `manifest.json`；`voiceSettings` 只用 camelCase（snake_case 字段会被静默丢弃）。
- 声音过期：ElevenLabs Default voices（George/Lily/Sarah/Adam/Brian）**2026-12-31 过期**（距今 13 天）→ v4 波先锁台词 + 声纹包。

### 3.4 Poster / covers
- 若 `poster-bg-v3-8k.jpg` / `keyart-01-v3-candidate.png` 已含在 12 图内：本地 `Chromium + JetBrains Mono NL` 合成 **$0**；v3 已实测 4.1 s/3840 cover、8K 海报渲染 8.05 s/722 MB RSS（r20）；6 cards + 4 covers + poster + 4 OST covers ≈**2–4 min**，~150–250 MB。
- 若额外生成封面底图：`gpt-image-2.6-sunburst` 4K high $0.053（48–181 s）或 `nano-banana-3` 8K $0.3402（74–122 s）或 `seedream-5.5` 2K $0.02–0.079。v3 海报背景 D_4k=22.16 < 25（G5），**未过门不得宣称 8K**（需重测 `metrics.py`）。

### 3.5 4K / 8K upscales
| 路径 | 单价 | 实测/估算 wall | 备注 |
|---|---|---|---|
| NB3 edits `options:{task:"upscale"}` 4K→8K | $0.3402/张 | 75–125 s/张（INFERENCE；dryRun 已过） | 只对已过门 4K 图用；参考图 ≤15 MiB |
| 本地 4K→8K（Lanczos + ImageMagick/vips/Chromium） | $0 | 1–8 s/张（r20 8K 渲染 4–8 s，0.6–0.8 GB RSS） | 免费但无新细节，G5 可能不过 |
| 视频 1080p→4K（本地 Lanczos + x264 CRF16 slow） | $0（CPU） | 本轮实测 3.30 s/5 s = **0.66 s/s** → 104.2 s 预告 **69 s**；180h 单进程 **4.95 天**（x265 medium 3.99 s/5 s = 0.80 s/s → 6.0 天；r20 高负载 1.89 s/s → 14.2 天） | 32 线程当前负载；真实素材比特率更高 |
| 视频 4K 原生（Seedance 2.6） | $1.0109/s（$0.6221/s 有视频输入） | 未测（按 15–30 s/s：10 s = 150–300 s） | 80 s 预告 ≈$80.9；180h 单次 **≈$655k**（INFERENCE） |
| 视频 4K→8K（本地 Lanczos + x265 fast） | $0（CPU） | 本轮实测 3.83 s/2 s = **1.92 s/s** → 104.2 s 预告 **200 s**；180h 单进程 **14.4 天**（r20 6.3 s/s → 47 天）；RSS 4.5 GiB | 仅 hero 短片；180h 不可行 |

### 3.6 v4 wave 合计
| 项 | 单次直出 | 含 reroll | 说明 |
|---|---:|---:|---|
| 12 images | $1.68 | $2.63（×1.57） | ready-to-run 清单 |
| 8 motion shots | $37.99 | $75.98（×2） | 含 1 条 Seedance 2.6 4K；纯 1080p 版 $30.52/$61.04 |
| Audio/VO/SFX | $4.23–6.30 | $4.65–6.93（×1.1） | music 串行；声纹包 +$0.60 |
| Poster/covers（本地） | $0 | $0 | 底图已在 12 图内 |
| 4K/8K upscales（本地） | $0 | $0 | CPU ≈1–3 min（预告级） |
| **合计** | **$43.9–46.0** | **$83.3–85.5** | 建议授权 **$100**，硬上限 **$150** |
- Wall-clock：preflight dryRun ~1–2 min；图片 4–8 min（C≤3，可与音频并行）；视频 ≈10–11 min（C=3，3+3+2 批）；本地合成/upscale/剪辑/验证 5–8 min → **关键路径 ≈25–35 min 单轮**，加 reroll 轮 **≈45–60 min**。锚点：v3 实测 03:03:10→03:14:09Z 11 min 内完成 25 个调用（含 4 music 失败 + 2 图超时）。

## 4. 180h 全片账本（INFERENCE on MEASURED；S=648,000 s，15 Ages × 12 ep）

### 4.1 视频路由（单次直出，1080p 除标注）
| 路由 | $/s | 单次总价 | task-days | C=3 R=1 | C=3 R=2 | $/并发槽-天 |
|---|---:|---:|---:|---:|---:|---:|
| `magi-2` | 0.08 | $51,840 | 151.5 | 50.5 d | 101.0 d | $342 |
| 70/30 magi/kling blend（r31） | 0.1219 | $78,991 | 158.2 | 52.8 d | 105.5 d | $499 |
| **推荐 mix（addendum：kling+seedance+wan2.7+magi）** | 0.1453 | **$94,133**（两轮规划 **$166k**） | 160.9 | **53.6 d** | **107.3 d** | $585 |
| `wan-2.7` | 0.15 | $97,200 | 171.2* | 57.1 d | 114.1 d | $568 |
| `wan3.0-video` / `happywan` | 0.165025 | $106,936 | 171.2* | 57.1 d | 114.1 d | $625 |
| `kling-4.5-preview` | 0.2198 | $142,430 | 171.2 | 57.1 d | 114.1 d | $832 |
| `wan3.0-prime` / `happywan-prime` | 0.28 | $181,440 | 171.2* | 57.1 d | 114.1 d | $1,060 |
| `doubao-seedance-2-5-260628` 1080p | 0.5686 | $368,466 | 79.0 | 26.3 d | 52.6 d | $4,666 |
| `doubao-seedance-2-6-261215` 1080p | 0.6221（$0.3742 视频输入） | $403,108（$242,495） | 79.0* | 26.3 d | 52.6 d | $5,104 |
| `doubao-seedance-2-6-261215` **4K** | 1.0109（$0.6221） | **$655,050**（$403,108） | 150.0* | 50.0 d | 100.0 d | $4,367 |

`*` = 无该模型实测延迟，按 Seedance 2.5 10.5 s/s 或 Kling 22.8 s/s 外推；`happywan` r13 语料 median 84 s/s 会使 wall ×3.7，选它前必须实测。r31 的 reroll 敏感性：blend $124k（R=1.57）/ $158k（R=2）/ $237k（R=3）；addendum mix 严格 R=2 = $188k、R=3 = $282k。

### 4.2 非视频（180h 单次）
| 项 | 规格/数量 | 成本 |
|---|---|---:|
| 配乐 | 2,160 cues × 300 s = 10,800 min × $0.15/min | **$1,620**（串行生成 2,160×27.5 s ≈ **16.5 h** wall，可与视频并行） |
| TTS/VO | 3.47M chars（40% 对白 × 13.4 chars/s）→ 9M chars 上限；`elevenlabs-v3` $0.08/1K | **$278–720**（BytePlus $104–270；694–1,800 次调用 ≈1.2–3 h） |
| SFX | 64,800 s × $0.002–0.0066/s（或 seed-audio-1.5 $0.05/min） | **$130–428**（$54 备选） |
| 关键帧/首帧 | 64,800 张：flare high $0.053 / low $0.025 / seedream-5.0-flash $0.018 / NB3 4K $0.113 | **$1,166–3,434**（$7,322 若 NB3 4K） |
| Golden set | 14 张 NB3 4K | $1.58 |
| **非视频合计** | | **≈$3.6k–6.2k**（×1.1–1.57 reroll ≤$9.7k） |

- 全片 AMR 合计：mix **≈$98k 单次 / ≈$172k 两轮**；floor（全 magi）≈$55k；ceiling（Seedance 1080p R=3）≈$1.1M。单集（60 min）mix ≈$573 单次 / ≈$1.1k R=2（硬上限 $1,700）；单 12h Age ≈$6.3k 单次 / ≈$11.1k 两轮。

### 4.3 本地装配、编码、存储（MEASURED 基准）
- **纯编码**：本轮 32 线程实测 `testsrc2`：1080p x264 CRF16 slow 1.74 s/10 s = **0.174 s/s** → 180h 单进程 **1.3 天**；4K x264 CRF16 slow 3.24 s/5 s = **0.648 s/s** → **4.9 天**；4K x265 medium 3.99 s/5 s = **0.80 s/s** → **6.0 天**。
- **端到端装配**：v3 `build_v3.py` 冷构建 ≈3 min 产出 104.2 s + 51.0 s（含 Ken Burns/调色/minterpolate/音频 mix/两遍 loudnorm/x264 CRF16 slow）→ **1.16 s/s** → 180h 单进程 **8.7 天**；按每集拆分 + 4–8 路并行可压到 **≈1.5–3 天**（CPU 32 线程、内存 30 GiB 当前仅 4.8 GiB available，需控并发）。`media` CLI 单输入，无多 clip concat（r10）→ 180h 必须外部 FFmpeg/脚本 orchestrator（v3 `build_v3.py` 可作模板）。
- **4K 升采样/编码**：1080p→4K 0.66 s/s → 180h 单进程 **4.95 天**；4K→8K 1.92 s/s → **14.4 天** + RSS 4.5 GiB（r20 高负载 6.3 s/s → 47 天）。
- **存储**：1080p 8 Mbps = **648 GB**（12 Mbps = 972 GB）；4K 35 Mbps = **2.84 TB**（45 Mbps = 3.65 TB）；8K ≈4× = 11–15 TB；48k/24bit 立体声 WAV = 186.6 GB。工作区 ×3–5 → 1080p **2–5 TB**、4K ProRes **70–360 TB**。主机当前 `/home` 426 GB free、`/fast` 6.0 GB free（MEASURED 本轮）→ **180h 必须外接 NAS/云**；`/fast` 不放 >50 MB 文件（r32 规则）。
- **打包/验证**：v3 包 2.1 GB / 325 文件；`verify_dawn_v2.py` 14 项秒级；1 TB SHA256 约 13 min（r32 959 MB 0.74 s）。OpenTV export 会存两份 `final.mp4`（v3 104 s → 383 MB）→ 180h 避免或预算 2×。

## 5. 推荐并发与执行顺序

### 5.1 并发上限
| 类型 | 安全并发 | 证据 | 错误处理 |
|---|---:|---|---|
| Video | **≤3**（历史实测安全上限） | 3 并发 wave-1 无 429；v3 2 并发成功 | 429 `video_concurrency_limit_exceeded` → 读 `Retry-After`，降到 1，dryRun 后手动重提一次（新 out 或原空 out）；`tier_limit_exceeded`/402 → 停；无 remote cancel |
| Image | **≤3**（wave-1 曾 4 并发成功） | v3 3 并发 sunburst 成功；2 次 deadline（190/371 s） | 402/`quota_exceeded` 立即停；`job_failed` 不盲重提，先 `opdomp_status` |
| Music | **1（严格串行）** | 6 并发突发 4/6 `server_busy`；串行全成 | 失败后一次串行重提（新 `-r2` 名）并记 ledger；最坏计费 +$2.55 |
| VO / SFX | 4–8 并发安全 | wave-1 8 条同批成功；v3 5 VO 同秒 4 s 成功；7 SFX 成功 | 402 即停；SFX prompt ≤450 字符；duration 0.5–30 s、pI 0–1（schema 不拦） |
| 混合类型 | 视频 3 + 图片 3 + 音频 1–2 可并行 | wave-1 峰值 10 付费任务 | 401/403/402/`outcome_unknown` 全部停 |

### 5.2 v4 wave 推荐顺序
0. **Preflight**：确认 AMR 余额（v3 402 前车之鉴）；逐条 `dryRun:true`；确认 `out` 与 `.generation.json` 不存在；准备 `work/dawn/v4/`（或指定目录）ledger。
1. **Audio 先锁（独立、便宜、有 2026-12-31 截止）**：VO 新台词 + 5 角色声纹包（4–8 s/条，批量）→ SFX 批量（7–8 并发）→ music 逐条串行（120 s ×1、300 s ×4，≈2.5 min）。写外部 voice/settings/seed manifest。
2. **Images B1→B2（C≤3）**：`korvus-head` / `saltflat-edgeon` / `white-room` → `korvus-body` / `second-player-8k` / `saltflat-frontal` → `migration-fog-bridge` / `bridge-ranks-8k` / `twohander-ring-teal` / `twohander-tower` / `keyart-01-v3-candidate` / `poster-bg-v3-8k`；本地 `magick` 派生 crimson ring；过 G4/G5/G2 门后再进视频。
3. **Motion（C≤3，3+3+2 批）**：先 1080p（V3-01/02/05/06/08 + KORVUS + teaser），最后单独跑 Seedance 2.6 4K 探针并记录实际 latency/usage；每条提交后立即写 ledger（`providerTaskId`），会话保持到下载落地。
4. **本地合成与交付（$0）**：poster/covers/cards（Chromium JBM）→ 4K upscale（本地 Lanczos；如需 8K 图再 NB3 upscale）→ 剪辑/音频 mix/loudnorm → `media verify` / `media loudness` / `media metadata --generated` / upload dry-run。
5. **任何 402 / `tier_limit_exceeded` / `outcome_unknown` / 401/403**：立即停所有付费提交，不重试、不换 key、不换模型；把响应/taskId 记入 ledger 通知 Main。

### 5.3 180h 执行顺序（pilot-first，按 Age 分波）
1. **Wave 0 探针（≈$30）**：1×Seedance 30 s 1080p、1×Kling 30 s、1×wan-2.7 15 s（或新 Seedance 2.6 1080p/4K 单条）记录实际 usage tokens、30 s 延迟、4+ 并发是否被接受（仅在 operator 批准后）；重算 §4.1。
2. **Golden set 14 张（≈$1.6）+ 全 12 cues music（$9）+ animatic**（flare low / seedream flash，≈$22.5/ep）→ 60 min stills animatic，先过节奏门再付视频钱。
3. **Pilot Age I E01**（270 clips、3,600 s、≈$523 单次 / $1.1k R=2，23.3 task-hours → C=3 **7.8 h** R=1 / 15.5 h R=2）：Cue 1 先跑全链路（≈22 clips、≈$45），过 G6/画面门后再 Cues 2–12（每批 3 条，持久化 `providerTaskId`）。
4. **15 Ages × 12 h**：每个 Age ≈$6.3k 单次 / ≈$11.1k 两轮，C=3 约 3.9 天 R=1 / 7.8 天 R=2（视频）+ music 144 cues = $108（串行 ~66 min）+ VO/SFX + 本地装配；Age 间设 gate。合计 180h：C=3 视频 **53.6 天 R=1 / 107 天 R=2**（mix），远大于本地编码（数天），**视频 wall-clock 是唯一硬约束**。
5. **存储/装配**：每 Age 独立目录，1080p 母版 43–65 GB/Age，工作区按集清理；NAS 就绪前不要启动 180h 装配。

## 6. 历史 402 记录（SOURCE / MEASURED）
| 时间（UTC） | 场景 | 结果 | 来源 |
|---|---|---|---|
| 2026-12-17 01:06–01:49 | `opd-andypip-demo` 16 次调用（image/video/audio 全模型） | 16/16 上游 HTTP 402 `quota_exceeded`，无自动重试 | `evidence/opd-andypip-demo-2026-12-17.json` |
| 2026-12-17 02:59 | lunar 项目 audio 调用 | `AMR quota_exceeded: submission failed (HTTP 402) [insufficient_balance]`；充值后 Dawn wave-3 全部成功 | `docs/recon-v2/14-opdomp-audio-contract.md:71` |
| 2026-12-17 | `evidence/lunar-spellcast-2026-12-17.json` | 父会话 SFX 402 `insufficient_balance`（无 live SFX，全部本地合成） | `evidence/lunar-spellcast-2026-12-17.json:562` |
| 2026-12-18 03:1x–03:2x | v3 `p-plates`：`white-room-v3.png`、`second-player-8k.jpg` | 提交 4–5 s 即 `HTTP 402 [insufficient_balance]`（未建任务、未计费）；阻断 12 个 ready-to-run 图像调用（估 $1.68）；wave 总花费 ≈$14–20 | `reports/v3-lanes/p-plates-report.md` |
| 规则 | `docs/GENERATION.md:31`、r13/r14 契约 | 402 / `tier_limit_exceeded` / `insufficient_quota` / `quota_exceeded` / `insufficient_balance` → `quota_exceeded` stop gate；不重试、不换 key、不跨模型 fan-out、不复放 POST | SOURCE |

## 7. Gaps / risks / actionable recommendations
1. **余额是最脆风险**：v3 在 03:14Z 后 402；v4 付费前先确认余额/usage，分阶段提交（先 $1.68 图 + $4–6 音频，视频分批），任何 402 即停。
2. **Seedance 成本未闭环**：sidecar 与 `opdomp_status` 均无 usage/cost（v3 V3-07 $6.84 为 INFERENCE）；2.6 的 4K token 公式也未实测 → 首条 2.6 4K 跑完若可读 usage 立即校准；否则预算按 $1.01/s 上限。
3. **新模型延迟空白**：Seedance 2.6（尤其 4K）、Kling 30–45 s、wan/happywan-prime、Seedream 5.5/5.0-pro 均无 sidecar 延迟；v4 用 2.6 4K 单条探针，30–45 s 镜头按 ≥23 s/s 线性外推并留 30 min `maxPollMs` 余量。
4. **图像超时**：v3 2/17 `provider_deadline_exceeded`（190/371 s）→ 每次单发、记 providerTaskId、不盲重提；8K 输出 >15 MiB 不可作 NB3 参考；v3 8K 海报 D_4k 未过 G5（不得宣称 8K）。
5. **Voice 过期**：2026-12-31 前必须锁全部已定稿 VO + 声纹包（$0.60–0.75）；sidecar 不记 voice/settings/seed，必须外部 manifest。
6. **Music 并发**：必须串行；v3 失败 4 条若计费最坏 +$2.55。
7. **主机资源**：`/home` 426 GB free、`/fast` 6.0 GB free、RAM 4.8 GiB available、NVENC 不可用（r20）→ 所有母版落 `/home`/NAS，`/fast` 仅放报告与小临时文件；8K 编码串行（RSS 3.5–4.5 GiB）。
8. **180h 规划**：推荐 70/30 magi/kling 或 addendum mix，不选全 Seedance；若时间优先可在 pilot 探针确认 4–6 并发后重估（观测上限仍只有 3，不先验假设）；预算按 R=2 规划（mix $166k），并预留 music 串行 16.5 h 与本地装配 2–9 天。
9. **立即可做（$0）**：把本 ledger 的模型单价/latency 写入 `work/dawn/v4/LEDGER.jsonl` 模板；对 `poster-bg-v3-8k` 等候选跑 `gate_poster.py`/`metrics.py`；`media verify` 与 `verify_dawn_v2.py` 可在新资产落地后直接复用。

## 8. 证据命令与产物
- 本轮 `opdomp_models`（串行 3 次）：`source:"public"` 全量；`model:"doubao-seedance-2-6-261215"`；`model:"seed-audio-1.5"`（含 4K enum、30 图/10 视频/10 音频、价格档）。
- sidecar 延迟汇总（python3 + glob `work/dawn/v3/**/*.generation.json`、`out/dawn-of-the-planet-of-the-agents*/assets/**/*.generation.json`）：视频 6 条、图片 16 条、音频 30 条；结果见 §1。
- 本地编码基准（`/fast/scratch/dawn-v4/tmp/ReconThroughputLedger`，临时文件已删）：`ffmpeg -f lavfi -i testsrc2=size=1920x1080:rate=30:duration=10 -c:v libx264 -preset slow -crf 16` → 1.74 s；4K 5 s → 3.24 s（x264）/3.99 s（x265 medium CRF18）；1080p→4K Lanczos+x264 5 s → 3.30 s；4K→8K Lanczos+x265 fast 2 s → 3.83 s。
- 资源快照（本轮）：`nproc=32`；`free -h` 30 GiB total / 4.8 GiB available；`df -h /fast /home` → 6.0 GB / 426 GB free。
- 未安装任何工具/更新；未写 repo/out/work；仅本报告与空临时目录。
