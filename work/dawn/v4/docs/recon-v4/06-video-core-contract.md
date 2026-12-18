# 06 — Video core contract（kling-4.5-preview / wan-2.7 / magi-2 / wan3.0-video-prime）

Lane ReconVideoCore · 2026-12-18 · READ-ONLY · 0 paid calls / 0 uploads / 0 installs · 4× `opdomp_models`（串行）+ 25× `opdomp_video dryRun:true`（串行）· scratch 仅用于本报告。证据标签：MEASURED / SOURCE / INFERENCE。

## 1. Findings first（核心结论）

1. **四个模型的当前 entitled schema 与 v2 recon 基本一致，没有新增能力或字段**；但存在 3 处 schema 文案漂移（见 §2.3），选型必须按枚举/能力表而不是 description 文案。
2. **最大时长**：`kling-4.5-preview` 45 s（唯一支持 45 s 的模型）；`wan3.0-video-prime` 30 s（另有 `-1` auto）；`wan-2.7` 15 s；`magi-2` 枚举 4–10 s（description 仍写 “4–5s”，且线上只实测过 5 s）。**45 s 只有 kling 通过 dryRun**，其余三者均拒绝。
3. **21:9**：`magi-2`、`wan3.0-video-prime` 可显式 21:9（wan3p 即使带 FLF 也通过）；`kling-4.5-preview` **带 frame 时拒绝 21:9**（只能 text-only 21:9，或给 21:9 裁切 first_frame + adaptive，或后期 letterbox）；`wan-2.7` 没有 21:9 枚举，直接拒绝。
4. **first_frame / 比例约束**：四者都支持 `first_frame`。kling 与 wan-2.7 在带 frame 时必须 `adaptive` 或省略 ratio（固定比例被 schema 拒绝）；magi-2 与 wan3p 允许固定比例 + frame。kling 的 image role **必填**且只允许 `first_frame`/`last_frame`；wan-2.7 只允许 `first_frame`/`reference`，没有 `last_frame`。
5. **adaptive**：kling / wan-2.7 / wan3p 支持；**magi-2 不支持**（`unsupported model option`）。
6. **音频行为**：kling 不发布 `generate_audio`（传 `true` 被拒），但**实际输出带非静音 AAC 44.1 kHz 立体声**（mean −21.3…−25.2 dB），必须 `-an`/`-map 0:v`；magi-2 `generate_audio` 枚举只有 `[true]`（false 被拒），输出同样是 AAC 44.1 kHz 非静音（mean −27.1 dB）；wan-2.7 完全不发布音频参数/音频引用；wan3p 发布 `generate_audio` 布尔 + ≤1 audioReference，dryRun 开关均通过，但**无本地输出可测**。
7. **帧率**：kling 实测 24 fps；magi-2 实测 **25 fps**（需 conform 到 24p）；wan-2.7 / wan3p 仓库与 scratch 无任何付费输出，帧率/延迟/画质均未实测。
8. **参考输入**：kling ≤2 图（仅帧角色，`allow_standalone_last_frame:true`）；wan-2.7 ≤1 图（无 standalone LF 概念）；magi-2 ≤10 图（三种角色）；wan3p ≤5 图 + ≤1 视频 + ≤1 音频，**总输入 ≤5**（6 输入实测拒绝），`allow_standalone_last_frame:false`（但 dryRun 不拦，见 §3.3）。
9. **当前工作区可直接用作参考的 v4 素材**：`out/dawn-of-the-planet-of-the-agents/assets/images/` 只剩 `character-dawn-v2-4k.png`(10.2 MB)、`keyart-01-v2-4k.png`(13.9 MB)、`monolith1-plate-v2-4k.png`(6.1 MB) 和超限的 `poster-bg-v2-8k.jpg`(33.7 MB > 30 MiB)；`halcyon-eye-v2-4k.png`、`monolith-edgeon-saltflat-4k.png` 等现在在 `out/dawn-of-the-planet-of-the-agents-v1/assets/images/`。v3 新 plate 在 `out/dawn-of-the-planet-of-the-agents/assets/v3/plates/`（5 张 3840×2160 PNG，4.9–13.7 MB，均合规）。

## 2. 当前 catalog 契约（MEASURED：`opdomp_models model:"<id>"`，4 次串行）

调用（按顺序）：`kling-4.5-preview` → `wan-2.7` → `magi-2` → `wan3.0-video-prime`。

### 2.1 时长 / 分辨率 / 比例 / 音频 / 价格

| 模型 | duration 枚举与默认 | max | resolution（默认） | ratio 枚举（默认） | generate_audio | 价格（SOURCE：recon-v2/03 §4 公共 catalog） |
|---|---|---|---|---|---|---|
| `kling-4.5-preview` | 3–45 连续整数，default 10 | **45 s** | `1080p`,`480p`（default 1080p） | `16:9`,`9:16`,`1:1`,`21:9`,`4:3`,`3:4`,`adaptive`（default 16:9） | 不发布（传 true 拒绝） | $0.2198/s @1080p；480p $0.0588/s |
| `wan-2.7` | `[5,2,3,4,6..15]`，default 5 | **15 s** | `720p`,`1080p`（capabilities default 720p；endpoint 无 default） | `16:9`,`9:16`,`1:1`,`4:3`,`3:4`,`adaptive`（default 16:9，**无 21:9**） | 不发布（传 true 拒绝） | $0.15/s @1080p；720p $0.10/s（schema description 自述 `$0.10–$0.15/s`） |
| `magi-2` | `[5,4,6,7,8,9,10]`，default 5 | **10 s**（description 写 4–5s） | 仅 `1080p`（default 1080p） | `16:9`,`4:3`,`1:1`,`3:4`,`9:16`,`21:9`（default 16:9，**无 adaptive**） | 枚举 `[true]`，default true（false 拒绝） | $0.08/s（schema description 自述） |
| `wan3.0-video-prime` | `[5,-1,2..30]`，endpoint default **-1**，capabilities default **5** | **30 s**（+`-1` auto） | `480p`,`720p`,`1080p`（capabilities default 480p；endpoint 无 default） | `adaptive`,`21:9`,`16:9`,`4:3`,`1:1`,`3:4`,`9:16`（capabilities default adaptive） | 布尔，无默认字段 | $0.28/s @1080p（SOURCE 旧 catalog；本次受 4 次调用上限未重读 public pricing） |

### 2.2 参考输入 / 角色 / 文件限制 / 其它参数

| 模型 | images（maxItems / role / 必填? / standalone LF） | videos / audios | max_total_inputs | 文件限制 | 其它参数 |
|---|---|---|---|---|---|
| `kling-4.5-preview` | 2 / `first_frame`,`last_frame` / **role 必填** / `true` | 无（`frame_inputs_only:true`） | 2 | image ≤31,457,280 B，仅 `image/jpeg`,`image/png` | `watermark` bool；`supports_watermark:true`；无 seed/negative prompt |
| `wan-2.7` | 1 / `first_frame`,`reference` / role 可选 / 无 last_frame | 无 | 未发布 | image ≤31,457,280 B，`webp/jpeg/png` | 无 watermark/generate_audio/seed |
| `magi-2` | 10 / `first_frame`,`last_frame`,`reference` / role 可选 | 无 | 10 | image ≤31,457,280 B，`webp/jpeg/png` | 仅 `generate_audio`；无 watermark |
| `wan3.0-video-prime` | 5 / `first_frame`,`last_frame`,`reference` / role 可选 / **caps `false`** | videos ≤1（mp4/mov ≤200 MiB）；audios ≤1（wav/mp3 ≤15 MiB） | **5**（含视频/音频） | image ≤31,457,280 B，`jpeg/png/webp/bmp` | `omniReferenceTaskType` enum `auto|reference|edit|extend`；`generateAudio` bool；`watermark` bool；`supports_watermark:true`；`concurrency_slot_ttl_seconds:1800` |

补充（MEASURED）：kling 与 wan3p 的 `capabilities.concurrency_slot_ttl_seconds` 均为 1800；wan-2.7 与 magi-2 未发布该字段。四者均无 `seed`、`negative_prompt`。

### 2.3 Schema 文案漂移（MEASURED，选型时按枚举/能力表）

- `magi-2.description` 写 “(4–5s, up to 10 reference images, $0.08/s)”，但 duration 枚举是 `4..10`；线上 5 s 已实测，10 s 仅 dryRun 通过。
- `wan3.0-video-prime`：endpoint `duration.default = -1`，capabilities `durations.default = 5`；endpoint 未给 `resolution.default`，capabilities 给 `480p`；`generate_audio` 无 default。**调用时必须显式传 duration/resolution/aspectRatio。**
- `wan-2.7`：endpoint 未给 `resolution.default`，capabilities 给 `720p`；**必须显式传 `1080p`**。description 自述 2–15 s、1 reference image、$0.10–$0.15/s，与枚举一致。
- `kling-4.5-preview` 的 ratio description 与 `wan-2.7` 的 ratio description 都写 “When images includes a first_frame or last_frame, omit ratio or set it to adaptive”；magi-2/wan3p 无此条件。

## 3. dryRun 实测（25 次，全部 `dryRun:true`，MEASURED）

公共参数：`out` 使用 `work/dawn/v4/shots/dryrun-*.mp4`（不存在的路径，仅用于通过 workspace 校验；dryRun 后 `ls work/dawn/v4/shots/` 为空，未写任何文件）；参考图取 `out/dawn-of-the-planet-of-the-agents/assets/images/` 下的 `monolith1-plate-v2-4k.png`、`keyart-01-v2-4k.png`、`character-dawn-v2-4k.png`；视频参考 `work/dawn/segments/09_bridge.mp4`（18,492,896 B）；音频参考 `out/dawn-of-the-planet-of-the-agents/assets/audio/sfx-04-monolith-drone-loop.mp3`（241,205 B）。

### 3.1 逐项结果

| # | 模型 | 参数要点 | 结果（verbatim） |
|---|---|---|---|
| K1 | kling | 45s, 1080p, adaptive, first_frame+last_frame, watermark false | **PASS**；body: images[first_frame,last_frame], duration 45, ratio adaptive, resolution 1080p, watermark false |
| K2 | kling | 45s, 1080p, **21:9**, first_frame | **REFUSE** `AMR invalid_arguments: request does not satisfy the selected model's input schema` |
| K3 | kling | 45s, 1080p, **21:9**, text-only | **PASS**；body: duration 45, ratio 21:9, resolution 1080p, watermark false, uploads [] |
| K4 | kling | **46s**, 1080p, 16:9, text-only | **REFUSE** `AMR invalid_arguments: unsupported model option` |
| K5 | kling | 45s, 1080p, adaptive, **standalone last_frame** | **PASS**（caps `allow_standalone_last_frame:true`） |
| K6 | kling | 10s, 1080p, adaptive, first_frame, **generateAudio:true** | **REFUSE** `AMR invalid_arguments: model does not publish generate_audio` |
| W1 | wan-2.7 | 15s, 1080p, adaptive, first_frame | **PASS**；body: images[first_frame], duration 15, ratio adaptive, resolution 1080p |
| W2 | wan-2.7 | 10s, 1080p, **21:9**, text-only | **REFUSE** `AMR invalid_arguments: unsupported model option` |
| W3 | wan-2.7 | **45s**, 1080p, 16:9, text-only | **REFUSE** `AMR invalid_arguments: unsupported model option` |
| W4 | wan-2.7 | 5s, 1080p, 16:9, **generateAudio:true** | **REFUSE** `AMR invalid_arguments: model does not publish generate_audio` |
| W5 | wan-2.7 | 5s, 1080p, adaptive, **last_frame** | **REFUSE** `AMR invalid_arguments: model does not publish image role last_frame` |
| W6 | wan-2.7 | 10s, 1080p, **16:9**, first_frame | **REFUSE** `AMR invalid_arguments: request does not satisfy the selected model's input schema` |
| W7 | wan-2.7 | 10s, 1080p, 16:9, **reference** role | **PASS**；body: images[reference], ratio 16:9 |
| M1 | magi-2 | 10s, 1080p, **21:9**, first_frame+2 reference, generateAudio true | **PASS**；body: images[first_frame,reference,reference], duration 10, ratio 21:9, resolution 1080p, generate_audio true |
| M2 | magi-2 | 5s, 1080p, **adaptive** | **REFUSE** `AMR invalid_arguments: unsupported model option` |
| M3 | magi-2 | **45s**, 1080p, 16:9, generateAudio true | **REFUSE** `AMR invalid_arguments: unsupported model option` |
| M4 | magi-2 | 5s, 1080p, 16:9, **generateAudio:false** | **REFUSE** `AMR invalid_arguments: request does not satisfy the selected model's input schema` |
| M5 | magi-2 | 10s, 1080p, 21:9, **first_frame+last_frame**, generateAudio true | **PASS** |
| P1 | wan3p | 30s, 1080p, **21:9**, first_frame+last_frame+reference + videoRef + audioRef, generateAudio true, watermark false, omni reference | **PASS**；body: images 3, videos 1, audios 1, duration 30, ratio 21:9, resolution 1080p, generate_audio true, omni_reference_task_type reference, watermark false；uploads 5 |
| P2 | wan3p | **-1** auto, 1080p, **adaptive**, first_frame, generateAudio false, watermark false | **PASS**；body: duration -1, ratio adaptive, resolution 1080p, generate_audio false |
| P3 | wan3p | **45s**, 1080p, 16:9 | **REFUSE** `AMR invalid_arguments: unsupported model option` |
| P4 | wan3p | **31s**, 1080p, 16:9 | **REFUSE** `AMR invalid_arguments: unsupported model option` |
| P5 | wan3p | 10s, 1080p, adaptive, **standalone last_frame** | **PASS（但 caps 为 false，见 §3.3）** |
| P6 | wan3p | 30s, 1080p, **adaptive**, first_frame, generateAudio true, watermark false | **PASS** |
| P7 | wan3p | 10s, 1080p, 16:9, **5 images + 1 audio = 6 inputs** | **REFUSE** `AMR invalid_arguments: too many reference inputs` |

### 3.2 关键通过/拒绝结论

- **21:9**：kling 带 first_frame 拒绝（K2），text-only 通过（K3）；wan-2.7 拒绝（W2）；magi-2 通过（M1/M5）；wan3p 通过（P1）。
- **first_frame**：四者都通过（K1/K5、W1、M1/M5、P1/P2/P6）；kling/wan-2.7 带 first_frame 时固定比例被拒（K2/W6），wan-2.7 `reference` 角色可用固定 16:9（W7）。
- **45s**：仅 kling 通过（K1/K3/K5）；wan-2.7（W3）、magi-2（M3）、wan3p（P3）均 `unsupported model option`；wan3p 31 s 也拒绝（P4），边界确认为 30 s。
- **adaptive**：kling（K1/K5）、wan-2.7（W1）、wan3p（P2/P6）通过；magi-2 拒绝（M2）。

### 3.3 dryRun 已知盲区（MEASURED + SOURCE recon-v2/13）

- **不执行 `allow_standalone_last_frame` 能力检查**：wan3p P5 通过，但 capabilities 明确 `allow_standalone_last_frame:false`；**禁止依赖 wan3p 单独 last_frame**，必须与 first_frame 成对或改用 reference。
- dryRun 只验证 schema / 枚举 / 文件大小 / workspace 路径 / 输入总数 / ratio-frame 条件；**不验证**像素尺寸、真实上传、并发/配额、付费可用性，也**不检查** `out` 是否已存在（覆盖检查必须自己 `test ! -e`）。
- `out` 和所有参考路径必须位于 workspace `/home/vgpnk/Projects/ytchan` 内（旧 recon 已实测 `/fast/scratch` 路径被拒）；8K poster 超 30 MiB 的拒绝也是旧实测（`poster-bg-v2-8k.jpg` 33,715,313 B，本次未重复提交）。

## 4. 本地 sidecar / ffprobe 交叉核对（MEASURED）

### 4.1 out 与 work 的 v3 文件一致

`sha256sum out/dawn-of-the-planet-of-the-agents/assets/v3/shots/* work/dawn/v3/shots/*`：v3-04 视频 `020a04fa46dcc52ee47dba587c16752b1a7c92e15f8331740cfbbc806f2ad5a3`、v3-07 视频 `27c32581b904a5f2fea76c69ccb2d13cc8c439b0e1b2d15fd81f54e9599cf49b`、两个 sidecar 与 `LEDGER.jsonl` 在两处完全同 hash（`out/.../assets/v3/shots/` 与 `work/dawn/v3/shots/` 是同一份副本）。

### 4.2 现有付费输出（4 个 kling + 1 个 magi-2）

| 文件 | 模型 | ffprobe（MEASURED） | 音频（volumedetect） | wall-clock（sidecar） | bytes / sha256 前缀 |
|---|---|---|---|---|---|
| `assets/v3/shots/v3-04-halcyon-kling.mp4` | kling-4.5-preview | h264 Main yuv420p 1920×1080 **24 fps**, 241 frames, 10.041667 s, video 6.67 Mb/s；AAC LC 44.1k stereo 128k | mean **−25.2 dB**, max −12.9 dB（非静音 scratch） | 03:06:57→03:10:32 = **215 s** | 8,547,002 B / `020a04fa46dc` |
| `assets/video/shot-02-reveal-kling.mp4` | kling-4.5-preview | 1920×1080 24 fps 10.041667 s, 13.7 Mb/s；AAC 44.1k stereo | mean −24.7 dB, max −11.4 dB | 00:56:00→00:59:27 = **207 s** | 17,233,372 B |
| `assets/video/shot-04-bridge-kling.mp4` | kling-4.5-preview | 1920×1080 24 fps 10.041667 s, 24.6 Mb/s；AAC 44.1k stereo | mean −21.3 dB, max −5.2 dB | 00:55:59→01:00:34 = **275 s** | 30,844,067 B |
| `out/...-v1/assets/video/shot-01-monolith-push-kling.mp4` | kling-4.5-preview | 1920×1080 24 fps 10.041667 s, 31.2 Mb/s；AAC 44.1k stereo | mean −24.5 dB, max −10.8 dB | 00:40:58→00:44:38 = **220 s** | 39,203,095 B |
| `out/...-v1/assets/video/shot-03-halcyon-magi.mp4` | magi-2 | h264 High yuv420p 1920×1080 **25 fps**, 130 frames, **5.2 s**, 6.08 Mb/s；AAC LC 44.1k stereo 128k | mean **−27.1 dB**, max −8.9 dB（非静音） | 00:56:00→00:57:45 = **105 s** | 4,039,342 B |

（参考，非本 lane 四模型：`v3-07-stargate-seedance.mp4` 为 HEVC 24 fps 12.064 s + AAC 32 kHz，mean −27.4 dB / max −5.1 dB，wall 127 s。）

- **kling 10 s @1080p 实测 wall-clock 207–275 s（mean 228.5 s，约 22.9 s/输出秒）**；45 s 无付费样本，按线性外推约 17 min（INFERENCE），仍小于默认 30 min `maxPollMs`，但高负载下有超时风险。
- **magi-2 5 s @1080p 实测 105 s（20.2 s/输出秒）**；10 s 无付费样本；旧 corpus（recon-v2/13）4–5 s 为 85–516 s、median 121–207 s。
- **wan-2.7 / wan3p 在 out、work、`/fast/scratch/dawn*` 及 `/fast/scratch` 全盘 sidecar 扫描中均无任何付费输出**（`find ... '*.generation.json'` → 0 命中），故其 fps、码率、原生音频、wall-clock 全部未实测。
- **sidecar 缺口（MEASURED）**：reference 的 `role` 不写入 sidecar（v3-04 sidecar 只有 `halcyon-eye-v2-4k.png` 的 sha，role 只在 `work/dawn/v3/shots/LEDGER.jsonl` 里为 `first_frame`）；`output.width/height` 恒为 `null`；未传 ratio 时 `aspect_ratio` 缺失/`null`；duration 取自 ffprobe。**v4 必须继续用 LEDGER 记录 roles + 用 ffprobe 验规格。**
- v3-04 的参考图 `halcyon-eye-v2-4k.png` 当前不在 `out/dawn-of-the-planet-of-the-agents/assets/images/`（只在 `-v1/assets/images/` 和 `-v1/deliverables/stills/`）；v4 复用该图时注意路径与 8.2 MB 体积。

## 5. Gaps / risks

1. **dryRun ≠ live**：wan3p standalone last_frame 的 dryRun 假阳性（P5）；magi-2 10 s 仅 dryRun 通过（线上仅 5 s 实测）；wan3p `-1` auto 的最终时长/计费未验证；wan2.7/wan3p 全部 live 规格未验证。
2. **默认值陷阱**：wan-2.7 默认 720p；wan3p capabilities 默认 480p、duration 默认 5（endpoint 写 -1）；magi-2 默认 16:9 且无 adaptive；不显式传 `1080p` / ratio / duration 会得到非预期规格。
3. **kling 21:9 只能绕行**：带 frame 固定 21:9/16:9 均被 schema 拒绝；若必须 21:9，要么喂 21:9 裁切 first_frame 并用 `adaptive`（输出跟随首帧比例，旧 recon 推断、本次未付费验证），要么保持 16:9 1080p 后期 letterbox，要么用 wan3p/magi-2。45 s 长镜头存在主体漂移/变形风险，旧 v2 已见 shot-02 跨场景 last_frame 导致 morph；v4 应让 first/last frame 同场景同光源。
4. **音频后处理**：kling 与 magi-2 输出都带非静音 AAC scratch track，所有剪辑/母版必须显式 `-an` 或 `-map 0:v`；magi-2 25 fps 需 `fps=24` 或 retime；kling 码率波动大（6.7–31.2 Mb/s）且 v3-04 为 H.264 Main，与旧 High profile 不同，交付前统一转码/校验。
5. **成本与并发**：kling 45 s ≈ $9.89（$0.2198/s）；wan3p 30 s ≈ $8.40（$0.28/s，旧 catalog 价，需在付费前核对当前 public pricing）；magi-2 10 s $0.80；wan-2.7 15 s $2.25（1080p）/$1.50（720p）。已观测 ≥3 并发任务无 429（旧 recon），但 45 s kling / 30 s wan3p 的队列时间未知；保持 ≤3 in-flight，429 停波并遵循 `Retry-After`。
6. **上传/路径**：参考文件必须 ≤30 MiB（图）/≤200 MiB（视频）/≤15 MiB（音频）且位于 workspace；`work/dawn/trailer_mix.wav`（25.3 MB）不能作为音频参考，需先压缩/截取。

## 6. v4 决策矩阵（actionable recommendations）

| v4 镜头类型 | 首选模型 | 关键参数 | 成本（1080p） | 备选 / 避免 |
|---|---|---|---|---|
| Hero 环绕 / first+last frame 揭示 / 10–45 s 长镜头（含 21:9 首帧裁切或后期 letterbox） | **`kling-4.5-preview`** | 10–20 s（上限 45），`1080p`，`adaptive`，FLF 或 standalone last_frame，`watermark:false`，图 ≤30 MiB；不要传固定 ratio + frame | $0.2198/s；20 s≈$4.40，45 s≈$9.89 | 需要显式 21:9 或原生音频时改 `wan3.0-video-prime`；magi-2 仅做 5–10 s 预演 |
| 21:9 scope / 多模态参考（图+视频+音频）/ 原生音频 / extend·edit | **`wan3.0-video-prime`** | 2–30 s（显式 duration；`-1` auto 已 dryRun 通过），`1080p`，`21:9` 或 `adaptive`，`generateAudio:true|false`，`watermark:false`，≤5 总输入（≤5 图 + ≤1 视频 + ≤1 音频），`omniReferenceTaskType:"reference"|"edit"|"extend"` | $0.28/s；30 s≈$8.40 | 必须 >30 s 且 21:9 → 同级 `happywan-prime`（旧 recon，本 lane 未重测）；禁止 standalone last_frame |
| 快速 previz / A-B / 插入镜头 / HALCYON macro（≤10 s） | **`magi-2`** | 4–10 s（线上先按 5 s 试；10 s 需先付费单测），`1080p`，固定 `21:9`/`16:9`（无 adaptive），`generateAudio:true`，≤10 图 | $0.08/s；5 s=$0.40，10 s=$0.80 | 25 fps→24p conform；必须 `-an` 剥离 AAC；不可用于 >10 s 或 adaptive |
| 对白 / 中景（16:9、无原生音频、无需 last_frame、可接受 15 s 上限） | **`wan-2.7`** | 2–15 s，**显式 `1080p`**，带 first_frame 用 `adaptive`（固定比例被拒）或 `reference` 角色 + 固定 16:9，1 图 | $0.15/s；15 s=$2.25（720p $0.10/s） | 无 21:9/音频/FLF；线上质量与延迟未测，仅作成本优化备选；否则 wan3p/kling |
| 纯文本抽象段（Stargate / slit-scan 等，无参考图） | **`kling-4.5-preview`** 或 **`magi-2`** | kling 45 s 1080p 21:9 text-only dryRun 通过（但无参考图的 live 可用性未验证）；magi-2 10 s 21:9 text-only | kling 45 s≈$9.89；magi-2 10 s=$0.80 | 需原生音频/低成本批量时用 wan3p/magi-2；最终字形/文字必须后期合成，不入模 |

### 6.1 可复制调用骨架（全部字段均经当前 schema/dryRun 验证；付费前先 `dryRun:true`）

```json
// A. kling-4.5-preview: hero FLF（注意：不要传 21:9/16:9；21:9 需用 21:9 首帧或后期裁切）
{"model":"kling-4.5-preview","prompt":"…","durationSeconds":20,"resolution":"1080p","aspectRatio":"adaptive","watermark":false,
 "references":[{"file":"out/dawn-of-the-planet-of-the-agents/assets/images/monolith1-plate-v2-4k.png","role":"first_frame"},
               {"file":"out/dawn-of-the-planet-of-the-agents/assets/images/keyart-01-v2-4k.png","role":"last_frame"}],
 "out":"work/dawn/v4/shots/<id>-kling.mp4","dryRun":true}
```
```json
// B. wan3.0-video-prime: 21:9 + FLF + 1 video + 1 audio（总输入 5；显式 1080p/duration）
{"model":"wan3.0-video-prime","prompt":"…","durationSeconds":30,"resolution":"1080p","aspectRatio":"21:9","generateAudio":true,"watermark":false,
 "omniReferenceTaskType":"reference",
 "references":[{"file":"out/dawn-of-the-planet-of-the-agents/assets/images/monolith1-plate-v2-4k.png","role":"first_frame"},
               {"file":"out/dawn-of-the-planet-of-the-agents/assets/images/keyart-01-v2-4k.png","role":"last_frame"},
               {"file":"out/dawn-of-the-planet-of-the-agents/assets/images/character-dawn-v2-4k.png","role":"reference"}],
 "videoReferences":["work/dawn/segments/09_bridge.mp4"],
 "audioReferences":["out/dawn-of-the-planet-of-the-agents/assets/audio/sfx-04-monolith-drone-loop.mp3"],
 "out":"work/dawn/v4/shots/<id>-wan3p.mp4","dryRun":true}
```
```json
// C. magi-2: 21:9 插入/macro/previz（固定比例；generateAudio 必须 true）
{"model":"magi-2","prompt":"…","durationSeconds":5,"resolution":"1080p","aspectRatio":"21:9","generateAudio":true,
 "references":[{"file":"out/dawn-of-the-planet-of-the-agents/assets/images/monolith1-plate-v2-4k.png","role":"first_frame"}],
 "out":"work/dawn/v4/shots/<id>-magi.mp4","dryRun":true}
```
```json
// D. wan-2.7: 15s 1080p 对白/中景（first_frame 必须 adaptive；无音频/无 last_frame）
{"model":"wan-2.7","prompt":"…","durationSeconds":15,"resolution":"1080p","aspectRatio":"adaptive",
 "references":[{"file":"out/dawn-of-the-planet-of-the-agents/assets/images/character-dawn-v2-4k.png","role":"first_frame"}],
 "out":"work/dawn/v4/shots/<id>-wan27.mp4","dryRun":true}
```

### 6.2 v4 执行建议

1. **先 dryRun，再 `test ! -e <out> && test ! -e <out>.generation.json`，再一次付费提交**；每次提交立即在 v4 LEDGER 写入 `model/duration/resolution/aspect_ratio/generate_audio/roles/providerTaskId/out`。sidecar 不存 roles，LEDGER 必须存。
2. **每镜头类型锁模型**：hero/orbit → kling；21:9/音频/视频延续 → wan3p；5–10 s 快测/插入 → magi-2；仅当 16:9/≤15 s/无音频/无 FLF 时用 wan-2.7。禁止用 wan3p standalone last_frame；禁止给 kling/wan-2.7 带 frame 的固定比例；禁止给 wan-2.7 传 21:9（无此枚举），禁止给 magi-2 传 adaptive（无此枚举）；magi-2 用固定比例，wan-2.7 带 first_frame 时用 adaptive、用 reference 时可用固定 16:9。
3. **全部显式 1080p**（wan-2.7/wan3p 默认非 1080p），显式 duration（wan3p 默认有 `-1`/5 歧义）；kling 45 s 仅在真正需要连续长镜头且接受漂移风险时用，常规 hero 控制在 10–20 s。
4. **后处理固定动作**：kling/magi-2 一律 `-map 0:v` / `-an` 丢弃 scratch AAC；magi-2 `fps=24` conform；统一转 1920×1080 H.264 High yuv420p 24 fps 后再进 v4 剪辑/母版；4K 交付仅走后期 upscale（无原生 4K 视频模型）。
5. **预算与并发**：按 §5.5 价格估算；单波保持 ≤3 in-flight（旧实测安全值），任何 429/`outcome_unknown`/402 立即停波，不重试付费 POST；45 s kling 与 30 s wan3p 首次上线先跑 1 条测 wall-clock，再批量。
6. **待补实测（v4 开始前或首波）**：wan3p 30 s 1080p 21:9 的实际输出（fps/码率/原生音频/延迟/费用）；wan-2.7 15 s 1080p 的质量/延迟；magi-2 10 s live 接受度；kling 45 s live 漂移与 wall-clock；kling text-only 21:9 的 server 端可用性。以上在本 lane 均未付费验证。

Installs/updates：无。Free calls：`opdomp_models` ×4（串行）、`opdomp_video dryRun:true` ×25（串行）；付费调用/上传 0。
