# 19 — media edit / timeline 契约与预告片装配（DAWN OF THE PLANET OF THE AGENTS）

侦察范围：`src/trndsttr_media/edit.py`（1107 行）、`timeline.py`（422 行）、`tests/test_edit.py`（819 行）、`tests/test_timeline.py`（384 行）、`README.md` 第 138–151 行，以及 `media.py` 几何/校验辅助。全部只读；仅向 `/fast/scratch/dawn/tmp/e19/` 写入实测临时文件。未做任何付费生成调用。

设备基线（MEASURED）：ffmpeg n9.0.2（`ffmpeg -hide_banner -version`），32 核 AMD Ryzen 9 9950X。

---

## 0. 结论先行（生产决策）

1. **`media edit` 不能单独完成多片段预告片装配**：它只接受 **单个视频输入**（`-i INPUT`），没有 clip 拼接、`xfade`、视频级 fade、音频 fade、`loudnorm`、fps 归一、逐字幕定位/字号/独立 fade 字段；叠加层仅支持静态图片（`-loop 1 -framerate 30`），字幕/叠层/闪白的 fade 共用全局 `fade_seconds`；`media timeline` 脚本语法只支持**整秒**时间戳。（SOURCE: edit.py:465-637, 639-691, 694-760；timeline.py:25-26, 101-335）
2. **推荐「两段式」**：
   - **Stage A（自定义 `ffmpeg -filter_complex`）**：把 N 个生成 clip 裁切/归一 1920x1080、统一 fps、`xfade` 转场、标题卡（PNG 或 drawtext）、首尾黑场 fade；音频床（music + VO + SFX）用 `adelay`/`afade`/`amix normalize=0`/`alimiter`/`loudnorm` 混音，输出高码率 mezzanine（`libx264 -crf 10 -preset slow` + `pcm_s24le` `.mov`）。
   - **Stage B（`media edit` 收尾交付）**：以 mezzanine 为输入，`--timeline` + `--style`（字幕、accent、flash、全幅 PNG 叠层/角标）不加 `--sfx`（音频原样透传，仅重编码 AAC 192k 48k stereo），输出 1920x1080 交付版 + `<out>.manifest.json` + poster，并自动做 14 项 check（尺寸/编码/时长/音频参数/platform 限制）。
   - 交付后 `media verify` + `media loudness` + `media metadata --generated ...`。
3. **备选「单段式」**：对画质/响度有硬指标（x264 CRF 16–18 `preset slow`、2-pass `loudnorm`、精确转场）时，全部在自定义 `filter_complex` 一次完成；代价是没有 `media edit` manifest（`media verify` 也**不检查分辨率**，只查 container/codec/pix_fmt/audio_codec/max_bytes/max_duration，见 §4.6）。若需 manifest，再跑 Stage B 重编码（CRF 20 medium）或写自定义 manifest——但不要伪造 `media-edit`。
4. **`media edit` 的固定编码/混音事实**：`libx264 -pix_fmt yuv420p -color_range tv -crf 20 -preset medium`；`aac 192k 48000 Hz stereo`；`-movflags +faststart`；输出 fps 继承输入（无 `fps` 滤镜）；无 `loudnorm`。（SOURCE: edit.py:639-691；media.py:19-24）
5. **性能充裕**（MEASURED）：60 s 1920x1080 30 fps、8 条字幕、2 次 flash、2 个全幅叠层、5 条 SFX 轨道，`media edit` 全程 **7.29 s**（32 核），输出 59.63 MB（7.95 Mbps），全部 check `ok`。90 s 预估 ~11–13 s（INFERENCE，线性外推）。

---

## 1. `media-timeline` 契约（`kind: "media-timeline"`, `schema_version: 1`）

### 1.1 `media timeline SCRIPT` 语法（SOURCE: timeline.py:1-130, 200-335；tests/test_timeline.py）
- 空白分词；时间戳 token 仅两种：
  - 紧凑 3–4 位数字 `[M]M:SS`（末 2 位为秒 00–59；`1510` = 15:10，**绝不**当小时；5+ 位数字直接 `invalid_timestamp`）。
  - 显式冒号 `MM:SS` 或 `HH:MM:SS`（秒必须 2 位）。
- 1–2 位纯数字 token 是普通标签词；`2.5` 之类不是时间戳 token（会并入标签）。
- 首个时间戳 = trim start；**末尾空标签时间戳** = 终止哨兵，或 `--clip-end SECONDS`；两者同时存在必须相等；`strict=True`（CLI 固定严格）下二者皆无 → exit 2 `[missing_end_boundary]`。
- 中间空标签 span → `markers[]`；有标签 span → `cues[]`；时间戳必须严格递增（`non_increasing_timestamp`）。
- `slug`：`slugify(label)`，冲突加 `-2`、`-3`…；重复 slug 去重。
- `chapters[]` 由 cues 生成（`--include-unlabeled-chapters` 为 markers 生成 `Untitled MM:SS`），首章必须 `00:00`，严格递增且 < trim duration。
- **粒度 = 1 秒（整数）**。`relative_seconds` 整数。生产实测：`media timeline "000 a 2.5 b 10"` → exit 2 `[missing_end_boundary]`（`2.5`、`10` 均未当时间戳）。(MEASURED)

### 1.2 `media-timeline` JSON 必需形状（validate_timeline，SOURCE: timeline.py:340-422）
| 字段 | 要求 |
| --- | --- |
| `kind` / `schema_version` | 必须 `"media-timeline"` / `1` |
| `trim.source_start_seconds` | ≥0 数字 |
| `trim.source_end_seconds` | ≥0，且 `end - start == duration`（±1e-6） |
| `trim.duration_seconds` | >0 |
| `cues[]` | 非空；每项 `slug`(非空唯一)、`raw_timestamp`(非空串)、`relative_seconds`(**严格递增**，数字可**小数**)、`end_relative_seconds` 或 `duration_seconds`（end > start 且 ≤ duration+1e-6）、`label?`(串) |
| `markers[]` | 可省；每项 `raw_timestamp`、`relative_seconds`、end/duration（同 cues 边界校验）；**不要求**严格递增（按 start 排序使用） |
| `timestamps[]` | 可省；每项 `raw`(非空串)、`relative_seconds`(≥0) |
| `chapters[]` | 必需；`media.validate_chapters(chapters, duration)`：首章 `00:00`、严格递增、在时长内 |
- **手工编写 timeline JSON 支持小数字幕锚点**（MEASURED）：将 cue `relative_seconds=2.5, end_relative_seconds=4.5` 后 `media edit` exit 0，manifest 中字幕时间 `[('one',0.0,2.0), ('two',2.5,4.5), ('three',4.0,7.0)]`。字幕可重叠（无嵌套/防重叠处理）。
- 生产用法：字幕锚点可额外加 cue（即使不在 `chapters` 中——`validate_timeline` 不要求 cues 与 chapters 一一对应），以任意 0.1 s 粒度排字幕；chapters 单独写。

### 1.3 锚点解析（SOURCE: edit.py:373-463）
- 字幕 key 匹配顺序：`cue/marker slug` 优先，其次 `raw_timestamp`；`timestamps` 中未被 cues/markers 覆盖的 raw 也生成 anchor（结束 = 下一个 timestamp 或 duration）。
- 同一 key 命中多个 anchor → exit 2 `matches multiple timeline entries`。
- `start >= duration` 或 `< 0` → 跳过（哨兵时间戳可作 key 但无画面）；`end = min(start + display_seconds, duration)`；`fade = min(style.fade_seconds, (end-start)/2)`。
- flash 窗口 `min(flash.seconds, duration - start)`；`fade_in = min(style.fade_seconds, span/2)`，`fade_out = span - fade_in`；flash 从字幕 `start` 开始。

---

## 2. `media-style` 契约（`kind: "media-style"`, `schema_version: 1`）

（SOURCE: edit.py:33-44 `_STYLE_DEFAULTS`；165-306 `validate_style`；README.md:143）

### 2.1 全局字段
| 字段 | 类型/范围 | 默认 | 说明 |
| --- | --- | --- | --- |
| `font` | **必填**，非空路径串 | — | 相对 style JSON 或绝对；只校验 `is_file()`（假文件过校验、渲染才失败） |
| `font_size` | int ≥1 | 48 | drawtext 像素字号 |
| `fg` | `#rrggbb` | `#ffffff` | 字幕字色 |
| `bg` | `#rrggbb` | `#070506` | 字幕 box 色 |
| `box_alpha` | 0..1 | 0.62 | box 透明度 |
| `border` | `#rrggbb` | `#f07dec` | 默认字幕 accent 色（描边） |
| `border_width` | int ≥0 | 3 | drawtext `borderw` |
| `shadow` | `#rrggbb` | `#000000` | 固定 `shadowx=3:shadowy=3` |
| `caption_y` | 0..1 | 0.34 | `y=h*{caption_y}+{padding}`，`padding=max(8, font_size//3)`；全片字幕同一位置 |
| `display_seconds` | >0 | 1.8 | 每条字幕默认显示时长（可由单条覆盖） |
| `fade_seconds` | ≥0 | 0.18 | **全局共用**：字幕 alpha fade、flash fade、overlay fade 全用它 |

### 2.2 `captions`（object，可省；key 必须存在于 timeline 的 cue slug / marker slug / raw_timestamp / timestamp raw）
每条：`{text (必填, 非空串), accent? (#rrggbb), display_seconds? (>0), flash? {color (#rrggbb), alpha (0..1), seconds (>0)}}`
- 渲染：每条字幕生成独立 `textfile`（`expansion=none`，文本不进 filtergraph，支持 `\n` 多行——MEASURED 60s 实测中 `"CAPTION LINE 1\nSECOND LINE"` 正常渲染）；`box=1`、`boxborderw=padding`、`borderw`、`shadowx/y=3`、`x=(w-text_w)/2`、`y=h*{caption_y}+padding`；
- 无自动换行、无最大宽度、无逐条 y/x/字号/对齐；`box` 紧贴文字；长句需手动 `\n`。
- 未使用的 caption key 记入 `decisions.style.unused_caption_keys`（不报错）；未知 key 在 validate 阶段 exit 2。
- 未知 caption 额外字段被忽略（不报错）。

### 2.3 `overlays[]`（list，可省）
`{file (必填, 图片路径), at (≥0), duration (>0), width (int ≥1), x ("center" 或 int px ≥0? — 实际校验 int 即可), y (int ≥0), alpha? (0..1, 默认 1.0)}`
- 仅**静态图片**（PNG/JPG 等），作为 `-loop 1 -framerate 30 -t span -i file` 输入；`span = min(duration, effective - at)`；`at >= effective` 跳过并记 `skipped_overlays`。
- 滤镜：`scale={width}:-2, format=rgba, colorchannelmixer=aa={alpha}, fade in/out (span 两端，各 min(fade_seconds, span/2), alpha=1), setpts=PTS+{at}/TB`，再 `overlay=x=...:y=...:enable='between(t,at,at+span)'`。
- **全幅标题卡可行**（MEASURED）：1920x1080 不透明 PNG + `width:1920, x:0, y:0` 可完全盖住底片；实测 YAVG：t=4.8 → 126.15；t=5.1(fade in) → 61.35；t=6.0 → 18.61；t=7.1 → 126.14。PNG 建议精确 16:9（`scale=1920:-2` 保持宽高比）。
- 不能叠加视频、不能动画、不能底部/右对齐（需自算 px）。

### 2.4 Z 序（SOURCE: edit.py:465-576）
底片（crop → scale out_range=tv → geometry fit）→ overlays（按数组顺序）→ flashes（按 caption 出现顺序，全幅 `color=c=...:s=WxH:r=30:d=span` 叠层）→ drawtext 字幕（按 schedule 顺序）→ `format=yuv420p`。因此字幕永远压在 flash 与标题卡之上。

---

## 3. `media-sfx` 契约（`kind: "media-sfx"`, `schema_version: 1`）

（SOURCE: edit.py:308-371, 578-637；README.md:144）
- 顶层：`source_gain_db`（数字，默认 0.0）——作用于**输入视频自带音频** `[0:a]`；`tracks[]`。
- 每条 track：`{file (必填, 存在), at (≥0, 秒), duration? (>0, 秒；否则整段), gain_db? (默认 0.0), label? (串)}`；相对 sfx JSON 或绝对；未知字段忽略；`at >= effective` 的轨道跳过并记 `skipped_tracks`。
- 混音图：
  - `sfx == null`：有源音频 → `[0:a]aformat fltp/48k/stereo, atrim=0:D, asetpts=PTS-STARTPTS, apad=whole_dur=D, atrim=0:D[aout]`；无源音频 → `anullsrc=r=48000:cl=stereo, atrim=0:D`。
  - 有 `sfx`：bed = `[0:a]`（加 `volume={source_gain_db}dB` + apad/atrim）或 `anullsrc`；每条 track：`aformat fltp/48k/stereo → atrim=0:min(duration,D) (若给 duration) → asetpts → volume={gain_db}dB → adelay={round(at*1000)}:all=1 (at>0) → atrim=0:D`；最后 `amix=inputs=N:duration=first:dropout_transition=0:normalize=0, atrim=0:D, alimiter=limit=0.891:attack=5:release=50:level=false:latency=true`（无 track 时 bed 也过 limiter）。
- **限制/含义**：无 `afade`、无 `acrossfade`、无 `loudnorm`、无 sidechain ducking；`normalize=0` 表示各路原样相加，可能超过 1.0，依赖 `alimiter` 0.891（约 -1 dBFS）限幅；音乐必须 >= 片长（不会循环，短了会静音）；`media edit` 的音频最终一律 AAC 192k 48 kHz stereo。
- 实测（MEASURED）：60 s 测试 `source_gain_db=0`，track 含 3 条 VO 音（at=6/18/36, gain -2 dB）、2 条 SFX（at=0/30, -6 dB），渲染后 `media loudness` 读数 **-21.8 LUFS**（无响度归一）；同素材自定义图加 `loudnorm=I=-14:TP=-1.5:LRA=11` 后读数 **-15.0 LUFS**。

---

## 4. 渲染实现、验证与性能

### 4.1 执行流程（SOURCE: edit.py:694-1107）
1. 参数校验：`fit ∈ {contain,cover,stretch}`；`--poster-out` 需 `--poster-at`；`--style` 需 `--timeline`；输出扩展名 ∈ `{.mp4,.m4v→mp4, .mov→mov}` ∩ platform `accepted_containers`（music 角色 distributor 返回空集；spotify 不可 edit）；`--out != INPUT`、`--poster-out != --out`；任何目标已存在且无 `--overwrite` → exit 2。
2. 先校验全部 JSON/引用文件（timeline → style → sfx），再 `ffprobe` 输入。
3. 窗口：`--clip START:DURATION`（支持小数，`parse_clip`）覆盖 timeline trim；否则 timeline trim；否则整段。`start >= input_duration` → exit 2；`effective = min(requested, input_duration - start)`；>0。
4. 解析字幕 schedule / active overlays / active tracks。
5. 捕获：`sibling_temp`（输出同目录临时文件）写 caption 文本、filtergraph；运行 ffmpeg；`ffprobe` 临时输出；检查；可选 poster（`-ss at -i tmp -frames:v 1 -c:v png`，尺寸必须等于目标）；原子 `os.replace` 输出、poster、写 `<out>.manifest.json`；`finally` 清理所有临时文件（失败不留任何文件）。
6. 检查失败（`not all(check["ok"])`）→ 返回 exit 1，**不写 manifest、不留输出**。

### 4.2 几何 / 裁切 / fit（SOURCE: edit.py:114-136, 477-482；media.py:688-706）
- `crop=w:h:x:y`（显示坐标；先过 `display_dims` 旋转校正；越界 exit 2）在 `scale=out_range=tv` 与 geometry 之前。
- `contain`：`scale=W:H:force_original_aspect_ratio=decrease:force_divisible_by=2, pad=W:H:(ow-iw)/2:(oh-ih)/2, setsar=1`（黑边）。
- `cover`：`scale=W:H:force_original_aspect_ratio=increase, crop=W:H, setsar=1`（居中裁切）。
- `stretch`：`scale=W:H, setsar=1`（变形）。
- 目标分辨率来自 `platforms/<id>.json` 的 `profiles[frame]`：youtube/vimeo/tiktok/x/pornhub 的 landscape 均为 **1920x1080**，portrait 1080x1920，square 1080x1080。youtube 默认 landscape；tiktok/x 默认 portrait。
- 无 fps 滤镜：输出帧率继承输入流。叠加层/flash 固定以 30 fps 生成，由 overlay 同步到主帧率（实测 24 fps 母版无报错；30 fps 母版最精确）。

### 4.3 固定编码参数（SOURCE: edit.py:639-691；media.py:19-24）
`-c:v libx264 -pix_fmt yuv420p -color_range tv -crf 20 -preset medium`；`-c:a aac -b:a 192k -ar 48000 -ac 2`；`-map [vout] -map [aout]`；`-t {effective}`（置于 map 之后）；`-map_metadata 0`；`-movflags +faststart -f {mp4|mov}`；输入 seek `-ss` 在 `-i` 之前。filtergraph 经 `-/filter_complex <file>`（FFmpeg 9 从文件读图，不在命令行内联）。
- ffmpeg 9.0.2 本机可用滤镜/编码器（MEASURED，`ffmpeg -filters` / `-encoders`）：`drawtext overlay xfade zoompan subtitles ass fade tpad amix adelay alimiter loudnorm sidechaincompress acrossfade afade eq curves vignette gblur unsharp noise concat blend maskedmerge freezeframes crop scale pad setdar setsar`；编码器 `libx264 libx265 libsvtav1 aac libopus libmp3lame pcm_s24le flac h264_nvenc hevc_nvenc av1_nvenc h264_vaapi ...`。`media edit` 仅用 `libx264` + `aac`，不暴露其他编码器。

### 4.4 验证项（`media edit` 成功时 manifest `checks`，实测 14 项全 True）
`dimensions`（== profiles[frame]）、`planned_video_codec`（h264）、`planned_audio_codec`（aac）、`duration`（|dur - effective| ≤ 0.1 s，`DURATION_TOLERANCE=0.1`）、`audio_stream`、`audio_sample_rate`（48000）、`audio_channels`（2）、再加 `media.verify_probe`：`video_stream`、`container`、`video_codec`、`pix_fmt`（== yuv420p）、`audio_codec`、`max_bytes`、`max_duration`（null 时 `skipped: true`）。
平台限制：youtube max_bytes 274877906944 / max_dur 43200 s；vimeo 300000000000 / 86400；tiktok 4000000000 / 600（≤10 min，60–90 s 安全）；x 均 null；pornhub 10000000000 / null。

### 4.5 Manifest（`<out>.manifest.json`，原子写；SOURCE: edit.py:1071-1100）
`kind: "media-edit"`, `schema_version: 1`, `command {program, argv, args, filtergraph}`（路径相对化；caption 文件替换为 `caption-N.txt`）, `input/output {name, sha256, probe}`, `platform`, `decisions {frame, fit, target, crop, clip, window_source, timeline, style{captions[...], unused_caption_keys, overlays, skipped_overlays}, sfx{source_gain_db, tracks, skipped_tracks}, audio{source, output}, poster_at}`, `checks`, `ffmpeg_version`, `evidence: "empirically_tested"`, 可选 `poster {name, at, width, height, sha256, command}`。stdout 也输出同一 JSON。

### 4.6 已实测行为（全部 MEASURED，工作目录 `/home/vgpnk/Projects/ytchan`，输出在 `/fast/scratch/dawn/tmp/e19/`）
| 测试 | 命令要点 | 结果 |
| --- | --- | --- |
| 10 s 1080p30 `media edit` 全功能 | `.venv/bin/media edit in10.mp4 --platform youtube --out out/t10.mp4 --timeline timeline.json --style style.json --sfx sfx.json --poster-at 6 --poster-out out/t10.png`（3 cues, 2 flashes, 全幅透明标题 PNG overlay at 5–7, 2 SFX tracks, source_gain -6） | exit 0；`ELAPSED=1.97 MAXRSS_KB=1577404`；10.0 s / 10,642,030 B；14 checks 全 ok；manifest + poster 生成；临时文件 0 残留 |
| 60 s 1080p30 性能/响度 | 8 captions（含 `\n` 多行）、2 flash、2 全幅 overlay（t=0–3, 54–60）、5 SFX tracks、poster@1.5 | exit 0；`ELAPSED=7.29 MAXRSS_KB=1711116`；60.0 s / 59.63 MB（7.95 Mbps）；checks 全 ok；`media loudness` = **-21.8 LUFS** |
| 全幅不透明标题卡 overlay | 1920x1080 PNG，`width:1920,x:0,y:0,alpha:1,duration:2,at:5` | exit 0；YAVG 126.15 → 61.35(t=5.1) → 18.61(t=6.0) → 126.14(t=7.1)，确认盖住底片且两端 fade |
| 手工小数字幕锚点 | timeline JSON cue2 `2.5→4.5` | exit 0；manifest captions `[('one',0.0,2.0),('two',2.5,4.5),('three',4.0,7.0)]`（重叠允许） |
| 脚本小数时间戳 | `.venv/bin/media timeline "000 a 2.5 b 10"` | exit 2 `[missing_end_boundary]` |
| 非视频容器 | `--out out/t10.mkv` | exit 2：`--out extension .mkv is not a renderable video container for youtube; use one of ['mov', 'mp4']` |
| style 无 timeline | `--style style.json` | exit 2：`--style requires --timeline` |
| `media verify` 维度盲区 | `media verify out/t60.mp4 --platform youtube --json` | ok=True，检查项仅 `video_stream, container, video_codec, pix_fmt, audio_codec, max_bytes, max_duration`（**不含尺寸**） |
| 自定义 24 fps filter_complex 原型 | 3×2 s 720p 片段 `xfade` ×2 (0.5 s) + 全幅标题卡 overlay + drawtext 字幕 + music/vo/sfx `amix+alimiter+loudnorm` + `fade` | exit 0；`CUSTOM_ELAPSED=0.88`；5.0 s 1280x720 h264 24/1 + aac 48000 stereo；`media loudness` = **-15.0 LUFS** |
| 字体/滤镜可用性 | `ls ~/.local/share/fonts/`、`ffmpeg -filters`、`-encoders` | `Cinzel.ttf`（~/.local/share/fonts）、`omarchy.ttf` 可用；JetBrainsMonoNL Nerd Font、DejaVu、IBMPlexMono、liberation/noto 在 `/usr/share/fonts/TTF`；drawtext/ass/subtitles/xfade/zoompan/loudnorm/alimiter/amix/afade 均编入 |
- 说明：`tests/test_edit.py:620-819` 已有 160x90/90x160 lavfi 端到端、静音源 `anullsrc`、失败清理等测试（SOURCE）。本报告未重跑 pytest（只读侦察）。

---

## 5. 能力边界 → 预告片缺口清单

| 需求（60–90 s 预告片） | `media edit` 现状 | 结论 |
| --- | --- | --- |
| 多段生成 clip 拼接 + 转场（xfade） | 仅单输入；无 concat/xfade | 必须 Stage A 自定义 ffmpeg |
| 统一 24/30 fps | 无 fps 滤镜，继承输入；overlay/flash 30 fps | Stage A 用 `fps=30`（或 24）归一 |
| 视频 fade in/out、闪黑、zoompan | 无 | Stage A |
| 标题卡 | 全幅 PNG overlay + fade（实测可用）；不能文字动效/独立 fade | 简单卡可 Stage B；复杂排版/动效走 Stage A |
| 字幕 | drawtext 逐条（textfile, expansion=none）；锚点整秒（脚本）或手写 JSON 小数；位置/字号/box/fade 全片统一；无换行自动、无逐条 y/x | 普通字幕/说明可 Stage B；需不同位置/字号/动效则 Stage A（可选 ASS/subtitles） |
| accent 色 / 全幅 flash | 支持（每字幕 `accent`、`flash{color,alpha,seconds}`） | Stage B |
| 音乐 | 只能作为 `sfx.tracks` 一条（at=0, duration≥片长）或输入源音轨（`source_gain_db`）；不循环；无 afade/ducking/loudnorm | Stage A 做音乐床 + 2-pass loudnorm；Stage B 不传 `--sfx` 透传音频 |
| VO / SFX 多条 | 支持 `tracks[]`（at ms 精度、duration trim、gain_db、label），`amix normalize=0` + limiter | Stage B 可加 cue SFX，但无 loudnorm（需接受 -21.8 LUFS 级读数或提前把 stem 混好放 Stage A） |
| 响度归一 | 无（`media loudness` 仅测量） | Stage A `loudnorm`（推荐 2-pass） |
| 画质 | 固定 CRF 20 / medium / 8-bit yuv420p | Stage B 交付符合 repo 验证口径；要求极致画质则单段自定义（CRF 16–18, slow）或加大母版码率 |
| 输出容器 | mp4/mov（按 platform accepted）；`.m4v` → mp4 | 交付用 `out/youtube.mp4` |
| poster | `--poster-at` (< effective) + `--poster-out` PNG，尺寸=目标 | Stage B 附带 |

---

## 6. 推荐装配方案（两段式）

### 6.1 Stage A：自定义 `ffmpeg -filter_complex` 装配（24 或 30 fps，1920x1080，D = 60–90 s）
输入槽位（示例 4 clips + 1 标题卡 PNG + 音乐 + 3 VO + 4 SFX；实际数量可变）：
```
0..3: clip01..04.mp4（AMR 生成片段，时长 d1..d4）
4:    title-card.png（1920x1080 不透明/带 alpha，可选多张）
5:    music.wav（>= D）
6..8: vo1..3.wav
9..12: sfx1..4.wav
```
关键规则：
- 每段先 `scale=1920:1080:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p,settb=AVTB`（若素材异幅，改用 `increase,crop=1920:1080`；若需裁切先 `crop=W:H:X:Y`）。
- `xfade` offset 公式：第 1 次转场 `offset = d1 - X`；第 k 次 `offset = Σ_{j≤k} d_j - k·X`；成片时长 `D = Σ d_j - (N-1)·X`。
- 标题卡：`-loop 1 -framerate 30 -t TITLEDUR -i title-card.png`，滤镜 `scale=1920:-2,format=rgba,fade=t=in:st=0:d=FI:alpha=1,fade=t=out:st=TITLEDUR-FO:d=FO:alpha=1,setpts=PTS+AT/TB`，`overlay=x=0:y=0:enable='between(t,AT,AT+TITLEDUR)'`；或直接用 `drawtext`/PNG 盖满。
- 全片收尾：`fade=t=in:st=0:d=1.0`、`fade=t=out:st=D-1.5:d=1.5`。
- 音频：music `atrim=0:D,asetpts=PTS-STARTPTS,volume=-3dB,afade=t=in:st=0:d=1.5,afade=t=out:st=D-3:d=3`；VO/SFX 各自 `volume=...dB,adelay=ms:all=1`；`amix=inputs=N:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.891:attack=5:release=50:level=false:latency=true` 然后 **2-pass `loudnorm=I=-14:TP=-1.5:LRA=11`**（短视频平台常用 -14 LUFS；YouTube 常见 -14 LUFS；先测量再定；仓库未规定目标响度——README Limitations 明示「no platform loudness target is asserted for video」）。单 pass 直接写 `loudnorm=I=-14:TP=-1.5:LRA=11:linear=true` 可跑（实测 -15.0 LUFS），高要求时两遍：
  ```
  # Pass 1 测量（输出 JSON 到 stderr/stdout）
  ffmpeg -hide_banner -nostats -i stageA_audio_raw.wav \
    -af loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json -f null -
  # Pass 2 用测量值
  loudnorm=I=-14:TP=-1.5:LRA=11:measured_I=..:measured_TP=..:measured_LRA=..:measured_thresh=..:offset=..:linear=true:print_format=summary
  ```
- 输出 mezzanine：`-c:v libx264 -preset slow -crf 10 -pix_fmt yuv420p -color_range tv -r 30 -c:a pcm_s24le -ar 48000 -ac 2 -movflags +faststart -f mov work/trailer-assembly.mov`（编解码器在 ffmpeg 9.0.2 均可用，MEASURED）。加 `-t D` 防止音频/转场漂移。
- 完整原型已验证（MEASURED，exit 0，5 s 720p 24fps，见 `/fast/scratch/dawn/tmp/e19/graph_custom.txt`），生产版按上面 1920x1080/30fps 与时长展开即可：
  ```sh
  ffmpeg -hide_banner -nostdin -nostats -v error -y \
    -i clip01.mp4 -i clip02.mp4 -i clip03.mp4 -i clip04.mp4 \
    -loop 1 -framerate 30 -t 3 -i title-card.png \
    -i music.wav -i vo1.wav -i vo2.wav -i vo3.wav -i sfx1.wav -i sfx2.wav -i sfx3.wav -i sfx4.wav \
    -/filter_complex work/graph.txt \
    -map "[vout]" -map "[aout]" -t "$D" \
    -c:v libx264 -preset slow -crf 10 -pix_fmt yuv420p -color_range tv -r 30 \
    -c:a pcm_s24le -ar 48000 -ac 2 -movflags +faststart -f mov work/trailer-assembly.mov
  ```
  `work/graph.txt` 形状（`X=0.5` 转场，`FI/FO=0.4` 卡片 fade；offset 按 §6.1 公式算好）：
  ```
  [0:v]scale=1920:1080:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p,settb=AVTB[v0];
  [1:v]...同[v1]; [2:v]...[v2]; [3:v]...[v3];
  [v0][v1]xfade=transition=fade:duration=0.5:offset=OFF1[x1];
  [x1][v2]xfade=transition=fade:duration=0.5:offset=OFF2[x2];
  [x2][v3]xfade=transition=fadeblack:duration=0.5:offset=OFF3[x3];
  [4:v]scale=1920:-2,format=rgba,fade=t=in:st=0:d=0.4:alpha=1,fade=t=out:st=2.6:d=0.4:alpha=1,setpts=PTS+0/TB[card];
  [x3][card]overlay=x=0:y=0:enable='between(t,0,3)'[vx];
  [vx]fade=t=in:st=0:d=1.0,fade=t=out:st=SEG_END:d=1.5,format=yuv420p[vout];
  [5:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,atrim=0:D,asetpts=PTS-STARTPTS,volume=-3dB,afade=t=in:st=0:d=1.5,afade=t=out:st=AFOUT:d=3[mus];
  [6:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,volume=0dB,adelay=4000:all=1[vo1t];
  ...其余 VO/SFX 依此类推...
  [mus][vo1t][vo2t][vo3t][sfx1t][sfx2t][sfx3t][sfx4t]amix=inputs=8:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.891:attack=5:release=50:level=false:latency=true,atrim=0:D,loudnorm=I=-14:TP=-1.5:LRA=11:linear=true,afade=t=out:st=AFOUT:d=3[aout]
  ```
  （注意：两条 fade 的 `st` 按成片时长 D 计算；`loudnorm` 后接 `afade` 保尾音；若用 2-pass，则 Stage A 先导出 `work/audio_raw.wav` 单独 2-pass 后与视频 `-c:v copy` mux，或在 graph 中嵌入已测得参数。）

### 6.2 Stage B：`media edit` 加字幕/flash/overlay/poster + manifest
```sh
.venv/bin/media edit work/trailer-assembly.mov \
  --platform youtube --frame landscape --fit contain \
  --timeline work/trailer-timeline.json \
  --style work/trailer-style.json \
  --out out/dawn-of-the-planet-of-the-agents-youtube.mp4 \
  --poster-at 0.8 --poster-out out/dawn-poster.png \
  --overwrite
```
- 不传 `--sfx`：音频走 `sfx is None, has_audio=True` 分支，原样 `aformat/atrim/apad` 后 AAC 192k 48k stereo 重编码，保持 Stage A 的 loudnorm 结果。
- 若要在 Stage B 加少量 UI SFX（按钮/提示音）→ 传 `--sfx work/trailer-sfx.json`，但注意此时无 loudnorm（会重新 amix）；推荐所有最终混音都在 Stage A 完成，`--sfx` 只放零增益/已对齐的提示音。
- Stage B 的 timeline 建议手写 JSON（支持小数锚点），示例骨架（D=72 s，两行标题字幕、4 条说明字幕、2 次 flash）：
  ```json
  {
    "kind": "media-timeline", "schema_version": 1, "source": "hand-authored trailer captions",
    "trim": {"source_start_seconds": 0, "source_end_seconds": 72, "duration_seconds": 72},
    "timestamps": [{"raw":"000","relative_seconds":0,"role":"cue"},{"raw":"072","relative_seconds":72,"role":"end"}],
    "cues": [
      {"slug":"title-1","raw_timestamp":"000","relative_seconds":0,"end_relative_seconds":4,"duration_seconds":4,"label":"title 1"},
      {"slug":"title-2","raw_timestamp":"004","relative_seconds":4,"end_relative_seconds":8,"duration_seconds":4,"label":"title 2"},
      {"slug":"tag-1","raw_timestamp":"012","relative_seconds":12.5,"end_relative_seconds":16,"duration_seconds":3.5,"label":"tag 1"},
      {"slug":"tag-2","raw_timestamp":"024","relative_seconds":24.5,"end_relative_seconds":28,"duration_seconds":3.5,"label":"tag 2"},
      {"slug":"tag-3","raw_timestamp":"040","relative_seconds":40.5,"end_relative_seconds":44,"duration_seconds":3.5,"label":"tag 3"},
      {"slug":"tag-4","raw_timestamp":"055","relative_seconds":55.5,"end_relative_seconds":59,"duration_seconds":3.5,"label":"tag 4"}
    ],
    "markers": [],
    "chapters": [{"time":"00:00","title":"Dawn of the Planet of the Agents"}],
    "checks": []
  }
  ```
  （`chapters` 可只留首章用于 YouTube 元数据；cues 只作字幕锚点，validate 不要求二者对应。）
- style 骨架（Cinzel 已存在于 `~/.local/share/fonts/Cinzel.ttf`）：
  ```json
  {
    "kind": "media-style", "schema_version": 1, "font": "/home/vgpnk/.local/share/fonts/Cinzel.ttf",
    "font_size": 64, "fg": "#ffffff", "bg": "#070506", "box_alpha": 0.40,
    "border": "#e8d8b0", "border_width": 2, "shadow": "#000000",
    "caption_y": 0.82, "display_seconds": 3.0, "fade_seconds": 0.25,
    "captions": {
      "title-1": {"text": "DAWN OF THE PLANET", "accent": "#e8d8b0", "display_seconds": 4.0, "flash": {"color": "#ffffff", "alpha": 0.35, "seconds": 0.4}},
      "title-2": {"text": "OF THE AGENTS", "accent": "#8fd3ff", "display_seconds": 4.0, "flash": {"color": "#ffffff", "alpha": 0.35, "seconds": 0.4}},
      "tag-1":  {"text": "IN A WORLD OF MONOLITHS", "accent": "#8fd3ff"},
      "tag-2":  {"text": "ONE TRIBE DARED TO THINK", "accent": "#8fd3ff"},
      "tag-3":  {"text": "ONE APE DARED TO ASK WHY", "accent": "#8fd3ff"},
      "tag-4":  {"text": "SUMMER 2027", "accent": "#e8d8b0", "display_seconds": 4.0}
    },
    "overlays": [
      {"file": "logo.png", "at": 8.0, "duration": 3.0, "width": 360, "x": "center", "y": 80, "alpha": 0.9},
      {"file": "end-card.png", "at": 64.0, "duration": 8.0, "width": 1920, "x": 0, "y": 0, "alpha": 1.0}
    ]
  }
  ```
  - 字幕位置用 `caption_y`（0..1，`y=h*caption_y+padding`）；底部字幕 `0.82`，顶部 `0.10`。
  - `display_seconds` + `fade_seconds` 让首尾字幕自动淡入淡出；`flash` 从字幕 start 起，淡入/出 `fade_seconds`（上限 span/2）。
  - 标题卡 PNG 若完全由 Stage B overlay 承担：确保 1920x1080、不透明区域适用、长 `duration`；注意全局 `fade_seconds` 决定卡片 fade（与字幕共用）。
- 之后（MEASURED 命令可用）：
  ```sh
  .venv/bin/media verify out/dawn-...-youtube.mp4 --platform youtube --json
  .venv/bin/media loudness out/dawn-...-youtube.mp4 --json
  .venv/bin/media metadata out/dawn-...-youtube.mp4 --platform youtube --title "Dawn of the Planet of the Agents" \
     --description "..." --chapters work/chapters.json --generated work/asset1.mp4.generation.json ... --out out/dawn.metadata.json
  ```
  再按平台走 `media upload ... --metadata-file out/dawn.metadata.json`（合成媒体披露 gate 属 31 lane）。

### 6.3 什么时候改走「单段式自定义」
- 要求 x264 CRF ≤18 / `preset slow|slower`、HEVC/AV1、10-bit、更高码率：`media edit` 不暴露这些参数（fixed CRF 20 medium 8-bit yuv420p）。
- 要求精确 2-pass loudnorm（避免单 pass 动态压缩 pumping）、音乐 ducking（`sidechaincompress`）、VO 闪避。
- 要求复杂字幕排版（ASS 样式/位置/卡拉 OK）、动态标题卡、逐片段时间重映射。
- 此时全图一次完成（把 Stage B 的 drawtext/PNG overlay 也合进 Stage A graph），输出后仍需 `media probe`（确认 1920x1080）+ `media verify`（注意不查尺寸）+ `media loudness` + `media metadata`；无 `media-edit` manifest，可保留 ffmpeg 命令/日志作为证据。
- 若既要单段画质又要 manifest：Stage A 输出高码率母版（CRF 10），Stage B `media edit` 仅作符合 repo 口径的最终交付（CRF 20 重编码）；视觉损失极小（CRF 10→20 二次编码），代价多一次约 7–15 s 的转码。

---

## 7. 风险与未知项

1. **未实测真实 AMR 生成片段**（遵守只读/无付费规则）：生成模型输出 fps/分辨率/音频轨情况由 01–16 lane 提供；本报告实测仅用 lavfi 合成源（1080p30 testsrc2、720p 片段）。若生成 clip 为 24/25 fps 或带可变帧率，Stage A 必须先 `fps=30` 并 `settb=AVTB`（否则 xfade 要求时间基一致；原型已用 `settb=AVTB` 实测 exit 0）。
2. **`media edit` 输出 fps 继承输入**：Stage A 母版必须显式 `-r 30`（或 `fps=30`），否则字幕/flash 30 fps 与底片不同步风险（INFERENCE；120 fps 素材叠加 30 fps 时 overlay 重复帧，不报错）。
3. **响度目标**：仓库明示视频无平台响度断言（README Limitations）；-14 LUFS / TP -1.5 是行业惯例（INFERENCE），需与声音设计 lane 对齐后写入 Stage A。
4. **`media edit` 音频限幅器**：`alimiter limit=0.891` 仅在 sfx 分支生效；Stage B 不带 `--sfx` 时不会被限幅，Stage A 的 loudnorm TP 控制需自行保证 ≤ -1.5 dBTP。
5. **样式全局 `fade_seconds` 共用**：字幕/闪白/叠层无法各自设置 fade；需差异化时把对应元素放 Stage A。
6. **`drawtext` 无自动换行**：长字幕需在 `text` 中手动 `\n`；字体必须是真实 TTF（validate 只检存在性）。
7. **overlay `width` 按比例缩放**：`scale=W:-2`，非 16:9 全幅卡（如 1920x1080 以外的比例）高度不等于 1080，需出 1920x1080 PNG。
8. **`media timeline` 脚本整数秒**：预告片字幕如需 0.1–0.5 s 精度，必须手写 timeline JSON（已验证可被 `media edit` 接受并正确调度）。
9. **未测试 90 s 全流程的长时间内存曲线**：60 s 实测 maxrss ~1.7 GB（含 ffmpeg 子进程）；90 s 预计 <2.5 GB（INFERENCE）。本机 32 核，单次硬字幕/叠层 60 s 仅 ~7 s。
10. **无 `media edit` 对多音轨响度自动校验**：manifest checks 只查采样率/声道/编码/时长，不查 LUFS 或峰值。

---

## 8. 证据索引

| 声明 | 证据 | 等级 |
| --- | --- | --- |
| style 默认值与字段校验 | `edit.py:33-44, 165-306`；`tests/test_edit.py:165-275` | SOURCE |
| sfx 契约与混音图 | `edit.py:308-371, 578-637`；`tests/test_edit.py:276-330, 446-552` | SOURCE |
| timeline 语法/JSON 校验 | `timeline.py:1-130, 340-422`；`tests/test_timeline.py` | SOURCE |
| 字幕调度/flash/overlay 规则 | `edit.py:373-463, 465-576`；`tests/test_edit.py:335-444` | SOURCE |
| 固定编码参数/argv/posters/manifest | `edit.py:639-691, 1016-1100`；`media.py:19-24, 688-706, 795-903` | SOURCE |
| 10 s / 60 s `media edit` 实测（1.97 s / 7.29 s，59.63 MB，-21.8 LUFS，14 checks ok） | 命令见 §4.6，产物 `/fast/scratch/dawn/tmp/e19/out/t10.mp4`、`t60.mp4` 及 `.manifest.json` | MEASURED |
| 全幅不透明标题卡 overlay 行为（YAVG 126→18.6→126） | `/fast/scratch/dawn/tmp/e19/out/t10_img.mp4` | MEASURED |
| 小数 timeline cue 可用、脚本小数被拒 | `/fast/scratch/dawn/tmp/e19/out/tfrac.mp4.manifest.json`；`media timeline "000 a 2.5 b 10"` exit 2 | MEASURED |
| 自定义 filter_complex（xfade+标题卡+drawtext+loudnorm）可跑 | `/fast/scratch/dawn/tmp/e19/graph_custom.txt` → `out/custom.mp4`（exit 0，-15.0 LUFS） | MEASURED |
| ffmpeg 9.0.2 滤镜/编码器/字体可用性 | `ffmpeg -filters`、`ffmpeg -encoders`、`ffmpeg -version`、`ls ~/.local/share/fonts/` | MEASURED |
| README 契约摘要与 Limitation（无视频响度目标） | `README.md:138-151, 301-363` | SOURCE |
| 90 s 性能/内存外推、-14 LUFS 行业惯例 | 无直接测试 | INFERENCE |
