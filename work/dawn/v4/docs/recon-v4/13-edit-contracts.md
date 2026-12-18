# 13 — media edit / timeline / media-style / media-sfx 契约与平台矩阵（DAWN v4 recon）

- Lane: ReconEditContracts · 2026-12-18。仓库/out/work 只读；仅写本报告与 `/fast/scratch/dawn-v4/tmp/ReconEditContracts/` 下的合成样例。未安装/更新工具，0 次 opdomp 调用，0 付费生成，0 上传。
- 环境 [MEASURED]：`ffmpeg n9.0.2`（`pacman -Q ffmpeg` → `ffmpeg 2:9.0.2-2`）、`ffprobe n9.0.2`、`.venv/bin/media` → `media 0.1.0`、Python `3.15.0`、32 CPU、30 GiB RAM；`/fast` 仅余 ~5.7 GiB。
- 代码范围 [SOURCE]：`src/trndsttr_media/edit.py`（1107 行；`validate_style`/`validate_sfx`/`resolve_caption_schedule`/`build_filtergraph`/`edit_media`）、`timeline.py`（422 行）、`platforms.py`（319 行）、`media.py`、`cli.py`；测试 `tests/test_edit.py`（819 行）、`tests/test_timeline.py`（384 行）、`tests/test_platforms.py`（546 行）；现有 v2 style `out/dawn-of-the-planet-of-the-agents/assets/style.json`；现有 v3 人工 ffmpeg 链 `work/dawn/v3/edit/build_v3.py`、`audio_mix.sh`、`gates.py`。
- 术语：`media-style` / `media-sfx` **不是** CLI 子命令，而是 `media edit --style` / `--sfx` 消费的 JSON 契约（kind 分别为 `media-style` / `media-sfx`，schema_version 1）；`media timeline` 是唯一能生成 timelines 的子命令。

## 0. 结论先行（v4 生产决策）

1. **`media edit` 仍是单输入一次 FFmpeg 通过**：无 concat/xfade、逐镜头裁切、zoompan、分级、fps 归一、响度归一；只做「裁切→fit→overlay→flash→drawtext→yuv420p」单画面链与固定编码（libx264 CRF 20 medium 8-bit + AAC 192k 48k stereo + faststart）。多镜头 4K/21:9/9:16 母版仍需人工 ffmpeg（沿用 v3 `build_v3.py`/`audio_mix.sh` 思路）。 [SOURCE]
2. **平台 profiles 只有 1920×1080 / 1080×1920 / 1080×1080**；没有 4K、21:9 或 2.39:1。`media edit` 目标尺寸永远来自 `platforms/<id>.json` 的 `profiles[frame]`，无 `--width/--height` 参数。4K/21:9 若要用 `media edit`，必须用 `TRNDSTTR_MEDIA_PLATFORMS=<dir>` 提供自定义 platform JSON，且**整个平台目录被替换**（默认 6 个平台不再可见）。实测自定义 `dawn4k`（3840×2160）与 `dawn21x9`（2560×1080）均可渲染并通过全部 14 项 check；但 `font_size`/overlay `width` 等是固定像素，4K 下必须手工 ×2。 [MEASURED + SOURCE]
3. **9:16 原生可用**：`--platform tiktok --frame portrait`（或 x / youtube portrait，均为 1080×1920）。`--fit cover` 中心裁切、`--fit contain` 加黑边、`--crop X:Y:W:H --fit contain` 精确裁出 9:16 窗口（实测 `--crop 656:0:608:1080` → 1080×1920，全 check ok）。注意 `--crop` 语法是 **X:Y:W:H**，不是 FFmpeg 的 w:h:x:y；写反会 exit 2。 [MEASURED]
4. **21:9 三条路线**：(a) 21:9 源 → 16:9 平台 `--fit contain`（实测 1920×822 有效画面 + 上下黑边，cropdetect `crop=1920:822:0:128`）或 `--fit cover`（居中裁切，丢两侧 ~24%）；(b) 16:9 源做 2.39:1「masked in post」：`--crop 0:138:1920:804 --fit contain`（1920×804 = 2.388:1，cropdetect `crop=1920:804:0:138`）；(c) 自定义 21:9 profile（如 `landscape: 2560×1080` 或 `3440×1440`，profile 名只能是 `landscape|portrait|square`，键名 `21:9` 被拒）。真正 21:9 母版/分级/10-bit 仍需人工 ffmpeg。 [MEASURED + SOURCE]
5. **字体最大的坑：`media edit` 只检查 `font` 文件存在，不校验字体内容/家族；FFmpeg 9.0.2 drawtext 对无效字体静默回退到默认字体并返回 0**。实测把 `fake-font.ttf`（内容 `not a font`）和缺失路径直接交给 drawtext，输出 PNG 像素 md5 完全相同；`media edit` 配 fake font 仍 exit 0、生成输出和 manifest，且 manifest `fontfile` 仍写着 fake 路径。DejaVu 字体也被正常接受。品牌 G3 门禁必须在 `media edit` 之外做白名单/sha256/fc-scan + 渲染像素检查。 [MEASURED]
6. **JetBrains Mono NL 可用且完整**：`ttf-jetbrains-mono-nerd 3.5.1-2` 提供 16 个 `/usr/share/fonts/TTF/JetBrainsMonoNLNerdFontMono-*.ttf`（Thin…ExtraBold + Italic）；`fc-scan` family=`JetBrainsMonoNL Nerd Font Mono,JetBrainsMonoNL NFM`，fontversion `150994`（≈2.304）。style 可用绝对路径或相对 style JSON 目录的路径（实测相对 `jbmono-regular.ttf` 解析为绝对路径）；传 CSS 家族名会被当作路径报 `style font not found`。 [MEASURED + SOURCE]
7. **`media timeline` 脚本只支持整数秒，小数 token 不会报错而是被吞进 label**：`media timeline "000 cold open 002.5 title card 005"` → exit 0，唯一 cue label 变为 `cold open 002.5 title card`（trim 0..5 s），slug `cold-open-002-5-title-card`。需要小数锚点（节拍锁定字幕/卡片）必须手写 `media-timeline` JSON；`validate_timeline` 接受小数 `relative_seconds`（实测 0.35/1.25 → manifest captions 0.35–1.15、1.25–1.95）。 [MEASURED + SOURCE]
8. **音频混音固定且不归一**：仅当传 `--sfx` 才走 `amix normalize=0` + `alimiter=limit=0.891`（约 -1 dBFS 采样峰值，非 true-peak）；无 `loudnorm`、无 afade/acrossfade/循环/ducking/静音窗。实测 2 s 合成成片 `media loudness` = `-21.3 LUFS, LRA 0.0, true_peak -16.8 dBFS`（仅测量，不归一）；最终 −14 LUFS / TP ≤ −1 dBTP（AAC 之后）必须人工 ffmpeg 两遍 linear loudnorm（v3 `audio_mix.sh` 模式）。 [MEASURED + SOURCE]
9. **`media verify` 不查尺寸**：实测把 3840×2160 4K 文件、2560×1080 21:9 文件拿 `media verify --platform youtube --json` 均 `ok:true`（仅 7 项：video_stream/container/video_codec/pix_fmt/audio_codec/max_bytes/max_duration）。尺寸门禁只能靠 `media edit` 的 `dimensions` check、`media probe` 或 ffprobe。 [MEASURED + SOURCE]
10. **输出契约稳定**：`<out>.manifest.json` 与 stdout JSON 逐字节同构（实测 `diff` IDENTICAL）；poster 为 PNG 且尺寸必须等于输出目标（实测 1920×1080、3840×2160）；失败不留输出/manifest/临时文件；退出码 2=参数/校验，1=ffmpeg/验证失败。 [MEASURED + SOURCE]

## 1. 实现契约摘要

### 1.1 `media timeline`（kind=`media-timeline`, schema_version=1） [SOURCE]
- 语法：空白分词；时间戳 token 为紧凑 3–4 位 `[M]M:SS`（`1510`=15:10，绝不按小时）或显式 `MM:SS`/`HH:MM:SS`（秒 2 位）；1–2 位纯数字是普通 label 词；5+ 位纯数字 `invalid_timestamp`；含 `.`/非数字字符的 token 不是时间戳（会被并入 label 词）。时间戳严格递增；首个时间戳=trim start；末尾空 label 时间戳=终止哨兵，或 `--clip-end SECONDS`（两者并存须相等；严格模式缺终点 exit 2 `[missing_end_boundary]`）。
- 产出：`trim{source_start_seconds,source_end_seconds,duration_seconds,...}`；有标签 span→`cues[]`（`slug=slugify(label)`，冲突加 `-2/-3`；`relative_seconds` 为整数，可带 `ready` 边界）；无标签内部 span→`markers[]`（`unlabeled-<raw>`）；`chapters[]` 来自 cues（`--include-unlabeled-chapters` 时为 markers 生成 `Untitled MM:SS`），必须从 `00:00` 起、严格递增、小于 duration（`media.validate_chapters`）。
- 校验 `validate_timeline`：kind/schema_version；trim 三值一致（`end-start==duration` ±1e-6）；`cues` 非空、slug 唯一、`relative_seconds` 严格递增（数字，允许小数）、每项 `end_relative_seconds` 或 `duration_seconds` 且 end>start 且 ≤duration；`markers` 可选（不要求有序）、`timestamps` 可选、`chapters` 必需且合规；cues 与 chapters 不要求一一对应。
- `--out` 原子写且无 `--overwrite` 拒绝覆盖；stdout 始终输出完整 JSON。

### 1.2 `media-style`（kind=`media-style`, schema_version=1） [SOURCE]
- 必填 `font`：非空路径，相对 style JSON 目录或绝对，`resolve()` 后只判 `is_file()`。
- 默认值：`font_size=48`、`fg=#ffffff`、`bg=#070506`、`box_alpha=0.62`、`border=#f07dec`（默认洋红，Dawn 必须覆盖）、`border_width=3`、`shadow=#000000`、`caption_y=0.34`、`display_seconds=1.8`、`fade_seconds=0.18`；颜色只接受 `#rrggbb`；数值/整数类型严格（bool 拒绝）；fade_seconds 为字幕/flash/overlay 全局共用。
- `captions{key:{text, accent?, display_seconds?, flash?{color,alpha,seconds}}}`：key 必须命中 timeline 的 cue slug / marker slug / raw_timestamp / timestamp raw，否则 exit 2；同 key 命中多个 anchor 在 schedule 阶段 exit 2；`text` 非空；未知字段忽略。渲染用独立 `textfile=` + `expansion=none`（文本不进 filtergraph），`box=1`、`boxborderw=max(8,font_size//3)`、`borderw`、`shadowx=shadowy=3`、`x=(w-text_w)/2`、`y=h*caption_y+padding`；无自动换行、无逐条位置/字号/对齐/字体权重。
- `overlays[]{file, at, duration, width, x, y, alpha?}`：仅静态图；相对 style 目录；`x` 为 `"center"` 或整数（可为负），`y` 非负 int，`alpha` 0..1 默认 1；`scale=width:-2`（保持宽高比，无高度字段）；`span=min(duration,effective-at)`，`at>=effective` 跳过并进 `skipped_overlays`；fade in/out 各 `min(fade_seconds, span/2)`；overlay 输入以 `-loop 1 -framerate 30 -t span` 读入。
- 调度：cue/marker 按 start 排序；未被 cue/marker 覆盖的 `timestamps` 也作 anchor（end=下一个 timestamp 或 duration）；start<0 或 >=duration 跳过；end=min(start+display,duration)；字幕 fade=min(fade_seconds,(end-start)/2)；flash 从字幕 start 起，span=min(flash.seconds,duration-start)，fade_in=min(fade_seconds,span/2)。Z 序：底片（crop→`scale=out_range=tv`→geometry fit）→overlays（数组序）→flashes（字幕序）→drawtext 字幕（schedule 序）→`format=yuv420p`。

### 1.3 `media-sfx`（kind=`media-sfx`, schema_version=1） [SOURCE]
- 顶层 `source_gain_db`（数字默认 0，仅作用于输入自带音轨）与必填 `tracks[]`（可为空）；每条 `{file, at, duration?, gain_db?, label?}`，file 相对 sfx JSON 目录或绝对且必须存在，`at>=0`，`duration>0`，`gain_db` 数字，`label` 字符串；`at>=effective` 跳过并记 `skipped_tracks`（记 `file_raw`，同名文件会重复出现——实测 `tail.wav` 出现两次）。
- 音频图：传 `--sfx` 时，bed=`[0:a] aformat(fltp/48000/stereo) → atrim 0:D → asetpts → volume=source_gain_db dB（非 0 时）→ apad=whole_dur=D → atrim 0:D`；源无音轨用 `anullsrc=r=48000:cl=stereo,atrim=0:D` 作 bed；每条 track=`aformat → atrim(min(duration,D))? → asetpts → volume=gain_db dB → adelay=round(at*1000):all=1（at>0）→ atrim 0:D`；混合 `amix=inputs=N:duration=first:dropout_transition=0:normalize=0, atrim=0:D, alimiter=limit=0.891:attack=5:release=50:level=false:latency=true`；即使 tracks 为空也过 limiter。不传 `--sfx` 时只有 bed（有源音 `aformat/atrim/asetpts/apad/atrim`，无源音 `anullsrc`），**不过 limiter、不归一**。
- 输出音频固定 `aac -b:a 192k -ar 48000 -ac 2`。无 per-track fade、无循环、无 ducking/sidechain、无 mid-track mute、无 loudnorm。

### 1.4 `media edit` 管线、输出与 manifest [SOURCE + MEASURED]
- 参数校验顺序：`fit∈{contain,cover,stretch}`；`--poster-out` 需 `--poster-at`；`--style` 需 `--timeline`；`--out` 后缀 `.mp4/.m4v→mp4/.mov→mov` ∩ platform `accepted_containers`（music distributor 返回空集→spotify 拒绝，实测 `use one of none`）；`--out != INPUT`、`--poster-out != --out`；任何目标存在且无 `--overwrite` 拒绝；crop 先按 `display_dims`（旋转校正）校验边界；随后验证 timeline→style→sfx 全部引用文件，再 ffprobe 输入。
- 窗口：`--clip START:DURATION` 覆盖 timeline trim；否则 timeline trim；否则整段输入；`start>=input_duration` exit 2；`effective=min(requested, input_duration-start)`，必须 >0；`--poster-at` 必须 `< effective`（等于也拒）。
- 几何：`crop`（可选）→ `scale=out_range=tv` → `contain`: `scale=W:H:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=W:H:(ow-iw)/2:(oh-ih)/2,setsar=1`；`cover`: `scale=...increase,crop=W:H,setsar=1`；`stretch`: `scale=W:H,setsar=1`。`geometry_filter` 未指定 scale flags（默认 bicubic）。无 fps 滤镜，输出帧率继承输入（实测 24 fps 输入→输出 `avg_frame_rate/r_frame_rate=24/1`，overlay/flash 仍按 30 fps 生成）。
- 编码参数固定：`-c:v libx264 -pix_fmt yuv420p -color_range tv -crf 20 -preset medium`；`-c:a aac -b:a 192k -ar 48000 -ac 2`；`-map [vout] -map [aout] -t D -map_metadata 0 -movflags +faststart -f mp4|mov`；filtergraph 通过 `-/filter_complex <tempfile>` 传给 ffmpeg（FFmpeg 9 语法）——无 CRF/preset/编码器/10-bit/色彩空间/primaries/HDR 选项。
- 验证：临时输出 ffprobe 后执行 14 项 check：`dimensions`（==profiles[frame]）、`planned_video_codec`（h264）、`planned_audio_codec`（aac）、`duration`（±0.1 s）、`audio_stream`、`audio_sample_rate`（48000）、`audio_channels`（2）、再加 `verify_probe`：`video_stream`、`container`、`video_codec`、`pix_fmt`（h264 必须 yuv420p）、`audio_codec`、`max_bytes`、`max_duration`（null 时 `skipped:true`）。任一项 false → exit 1，stdout 输出失败报告（keys：`checks,decisions,kind,ok,platform,schema_version`），不写 manifest、不留输出/临时文件。
- poster：由已渲染临时输出抽取：`ffmpeg -ss <poster_at> -i <tmp> -map 0:v:0 -frames:v 1 -update 1 -f image2 -c:v png <tmp.png>`；验证 PNG 尺寸 == 目标尺寸；总是 PNG 编码（与传入后缀无关，务必用 `.png`）；manifest `.poster{name,at,width,height,sha256,command}`。
- manifest：`<out>.manifest.json`（`output_path.name + ".manifest.json"`）原子写；keys：`kind, schema_version, command{program,argv,args,filtergraph}, input{name,sha256,probe}, output{name,sha256,probe}, platform, decisions{frame,fit,target,crop,clip,window_source,timeline,style{captions,unused_caption_keys,overlays,skipped_overlays},sfx{source_gain_db,tracks,skipped_tracks},audio{source,output},poster_at}, checks, ffmpeg_version, evidence:"empirically_tested", poster?`；argv/filtergraph 路径相对化，caption 临时文件替换为 `caption-N.txt`。

### 1.5 平台 profiles 矩阵（`platforms/*.json`，schema_version 1） [SOURCE]
| id | profiles (landscape/portrait/square) | default_frame | accepted_containers | video/audio codecs | max_bytes / max_duration | gen cover / clip | music |
|---|---|---|---|---|---|---|---|
| youtube | 1920×1080 / 1080×1920 / 1080×1080 | landscape | mp4,mov,mpeg,mpg,mpegps,avi,wmv,flv,3gp,webm | h264,hevc,mpeg1video,mpeg2video,prores,dnxhd,cfhd / aac,opus,mp2,ac3 | 274877906944 / 43200 s | cover 3840×2160 jpg/png ≤50 MiB / clip 1920×1080 16:9 | wrap_video |
| vimeo | 同左 | landscape | mp4,mov | h264,hevc,prores / aac | 300000000000 / 86400 s | cover 1920×1080 / clip 1920×1080 16:9 | wrap_video |
| tiktok | 同左 | portrait | mp4,webm,mov | h264,hevc,vp8,vp9 / **[]（未知，audio_codec check 跳过）** | 4000000000 / 600 s | cover 1080×1920 jpg / clip 1080×1920 9:16 | wrap_video (portrait) |
| x | 同左 | portrait | mp4,mov,webm,mpegts | h264 / aac | null / null | cover 1080×1920 jpg/png ≤5 MB / clip 1080×1920 9:16 | wrap_video (landscape) |
| pornhub | 同左 | landscape | avi,wmv,mp4,mpg,mov | **[] / []（未知，codec check 跳过）** | 10000000000 / null | cover 640×360 / clip 1920×1080 16:9 | unsupported |
| spotify | 仅 square 3000×3000 | square | wav,flac | [] / pcm_s24le,pcm_s16le,flac | null / null | cover 3000×3000 jpg/png / clip 3000×3000 1:1 | distributor（`media edit` 拒绝视频） |

- 校验规则：`profiles` 非空、frame 名只能是 `landscape|portrait|square`、宽高必须正偶数、`default_frame` 必须在 profiles 中；`TRNDSTTR_MEDIA_PLATFORMS` 可整体替换平台目录。metadata 上限：youtube 100/5000/500，vimeo 128/5000/null，tiktok 2200/null/null，x 280/null/null，pornhub 65/null/null。

## 2. 实测证据（全部 MEASURED，样例在 `/fast/scratch/dawn-v4/tmp/ReconEditContracts/`）

| # | 命令要点（仓库根目录，`.venv/bin/media`） | 观察结果 |
|---|---|---|
| 1 | `media timeline "000 cold open 001 title card 002" --out timeline.json` | rc 0；trim 0–2 s；cues `cold-open` 0–1、`title-card` 1–2；chapters `00:00 cold open`,`00:01 title card` |
| 2 | `media timeline "000 cold open 002.5 title card 005" --out timeline-frac.json` | rc 0；`002.5` 未当时间戳，label=`cold open 002.5 title card`，slug=`cold-open-002-5-title-card`，trim 0–5 s |
| 3 | `media edit in-1080p30.mp4 --platform youtube --timeline timeline.json --style style/style.json --sfx sfx/sfx.json --poster-at 0.8 --poster-out out/poster-1080.png --out out/edit-1080.mp4` | rc 0，wall≈0.90 s；输出 2,009,124 B，2.0 s，1920×1080，30/1，h264 yuv420p，AAC 48 kHz 2ch（输入音轨是 1ch，被升成 stereo）；14/14 checks ok；poster PNG 1920×1080 rgb24 `sha256=7dd8e9…`；stdout 与 `<out>.manifest.json` `diff`=IDENTICAL；overlay at 5s 进 `skipped_overlays`，track at 5s 进 `skipped_tracks`；font 相对路径解析为 `/usr/share/fonts/TTF/JetBrainsMonoNLNerdFontMono-Regular.ttf` |
| 4 | 同 #3 的 manifest | filtergraph：`scale=out_range=tv,scale=1920:1080:...decrease:force_divisible_by=2,pad...`；overlay `scale=200:-2`+`overlay=x=(W-w)/2:y=40:enable='between(t,0.25,0.75)'`；flash `color=c=0x27d9c9:s=1920x1080:r=30:d=0.25`；drawtext `fontsize=40…y=h*0.75+13`；音频 `[0:a]…volume=-4dB,apad…[bed]` + `[2:a]atrim=0:0.3…adelay=200:all=1` + `[3:a]…adelay=1100:all=1` + `amix=inputs=3:duration=first:normalize=0,…alimiter=limit=0.891…` |
| 5 | 手写小数 timeline JSON（cue1 0.35–1.0、cue2 1.25–1.8）再 edit | rc 0；manifest captions：`cold-open` 0.35–1.15、`title-card` 1.25–1.95（display 0.8/0.7，被 2 s 片长裁剪） |
| 6 | `media edit in-1080p30.mp4 --platform tiktok --frame portrait --fit cover --clip 0:1` | rc 0，wall≈0.57 s；1080×1920，文件 404,107 B，14/14 checks ok；`--fit contain` 亦 rc 0（带黑边）；`--crop 656:0:608:1080 --fit contain` rc 0，1080×1920 checks ok；误写 `--crop 608:1080:656:0` → rc 2 `invalid --crop ...: W and H must be positive`（证明是 X:Y:W:H） |
| 7 | `media edit in-24fps.mp4 --platform youtube --fit contain --clip 0:1 --timeline … --style …` | rc 0；输出 1920×1080 `avg_frame_rate=24/1, r_frame_rate=24/1`；captions `cold-open` 0–0.8；确认无 fps 归一、帧率继承输入 |
| 8 | 21:9 源（1260×540）→ `--platform youtube --fit contain` vs `--fit cover`（各 `--clip 0:1`） | 两者均 rc 0、1920×1080；contain filtergraph=`…decrease…pad…`，cropdetect=`crop=1920:822:0:128`（上下各约 128 px 黑边）；cover filtergraph=`…increase,crop=1920:1080`（裁两侧） |
| 9 | 16:9 源 + `--crop 0:138:1920:804 --fit contain`（2.39:1 mask） | rc 0；输出 1920×1080；cropdetect=`crop=1920:804:0:138`（上下各 138 px 黑边，有效 1920×804=2.388:1） |
| 10 | `TRNDSTTR_MEDIA_PLATFORMS=platforms media edit in-1080p30.mp4 --platform dawn4k --frame landscape --fit cover --clip 0:1 --timeline … --style … --poster-at 0.4 --poster-out poster-4k.png --out edit-4k.mp4` | rc 0，wall≈1.27 s；输出 3840×2160，文件 2,018,825 B（测试图内容，视频 ~15.97 Mbps），14/14 checks ok；poster PNG 3840×2160，1,047,502 B；filtergraph flash `s=3840x2160:r=30`，但 `[1:v]scale=200:-2`、`fontsize=40`、`boxborderw=13`、`y=40` **未随 4K 放大**；`caption_y=0.75` 以 `h*0.75` 比例缩放 |
| 11 | `TRNDSTTR_MEDIA_PLATFORMS=platforms media edit in-21x9.mp4 --platform dawn21x9 --frame landscape --fit contain --clip 0:1` | rc 0；输出 2560×1080，694,276 B，14/14 checks ok；平台 JSON 仅需 `schema_version/id/profiles/default_frame/accepted_containers/video_codecs/audio_codecs/max_bytes/max_duration_seconds/metadata` 等字段可被 `validate_platform` 接受 |
| 12 | `media verify out/edit-4k.mp4 --platform youtube --json`、`media verify out/edit-21x9.mp4 --platform youtube --json` | 均 `ok:true`，仅 7 项 check（无 dimensions）；同样 `edit-1080.mp4` 也是 7 项 |
| 13 | 无音轨 `silent-360p.mp4` + `--sfx sfx.json --clip 0:1` | rc 0；`decisions.audio.source=false`；filtergraph=`anullsrc=r=48000:cl=stereo,atrim=0:1,…[bed]; [bed][t0]amix=inputs=2:duration=first:…normalize=0,…alimiter…`；两条 `at>=1` 轨道均跳过且 `skipped_tracks=["tail.wav","tail.wav"]` |
| 14 | `media loudness out/edit-1080.mp4 --json` | `integrated_lufs:-21.3, loudness_range_lu:0.0, true_peak_dbfs:-16.8, note:"measurement only; no platform loudness target is asserted"` |
| 15 | poster 烘焙验证：`poster-050.png`（t=0.5，overlay 活跃） vs `poster-1080.png`（t=0.8） | 两 PNG sha 不同；像素 (960,90)：t=0.5 为 `20add2`（青色 overlay 混合），t=0.8 为 `0000fc` → poster 从已渲染成片抽取，overlay/caption/flash 已烘焙 |
| 16 | 字体实测：直接 `ffmpeg drawtext=fontfile=…` | `JetBrainsMonoNLNerdFontMono-Bold.ttf`/`-Regular.ttf` 各自渲染成功且像素 md5 不同（`cf62b1…`/`a3aadf…`）；`fake-font.ttf` 与不存在路径同样 rc 0、像素 md5 完全相同（`0d835e…`）=静默回退；DejaVu 合法字体被 `media edit` 接受（rc 0，fontfile 写 DejaVu）。style.font 写 `"JetBrainsMonoNL Nerd Font Mono"` → rc 2 `style font not found` |
| 17 | 失败路径 | 无 `--overwrite` 重跑 → rc 2 `refusing to overwrite existing ...`；spotify → rc 2 `... for spotify; use one of none`；`.mkv` → rc 2 `use one of ['mov', 'mp4']`；`--style` 无 timeline → rc 2；`--poster-out` 无 `--poster-at` → rc 2；`--poster-at 1.5 --clip 0:1` → rc 2 `beyond output duration 1s`；自定义 max_duration=0.5 的 `dawnmax` 渲染 1 s → rc 1，stdout `{ok:false,kind:"media-edit",checks:[... max_duration false]}`，无 mp4/manifest/临时文件（仅我的 stdout/stderr 重定向文件）；自定义目录替换后 `--platform youtube` → rc 2 `unknown platform 'youtube'; available: dawn21x9, dawn4k`；坏 profile key `21:9` → rc 2 `profiles.21:9: unknown frame (expected one of landscape, portrait, square)`；`--frame widescreen` argparse rc 2 |
| 18 | v3 现有人工母版对照（ffprobe） | `work/dawn/v3/edit/trailer-v3-master-1080p30.mp4`: 104.2 s, 191,812,834 B, 14.73 Mbps, h264 1920×1080 30/1 + AAC 48k st；vertical: 51.0 s, 57,288,720 B, 8.99 Mbps, 1080×1920 30/1；`work/dawn/trailer-master-v2.mp4`: 88 s, 91,958,008 B, 8.36 Mbps |

## 3. 4K master / 21:9 / 9:16 cut 的构建路径

### 3.1 9:16（1080×1920，TikTok/X/YouTube Shorts） [MEASURED + SOURCE]
- 原生：`media edit --platform tiktok --frame portrait --fit cover`（中心裁切）或 `--fit contain`（黑边）或 `--crop X:Y:W:H --fit contain`（自选 9:16 窗口，实测 `656:0:608:1080`）。`media edit` 可用 `--platform youtube --frame portrait` 产出 1080×1920 副本。
- 独立 9:16 剪辑（不同镜头时序、51 s 竖版、每镜不同 crop/zoompan、竖版独立混音）：`media edit` 单输入、单 `--crop`、无 concat/xfade，做不了；沿用 v3 `build_v3.py` 的 `VCUT` + 人工 ffmpeg 竖版音频重母带，再用 `media edit` 做字体/闪白/overlay 收尾（或在人工 ffmpeg 中直接完成）。
- 4K 9:16（2160×3840）：可自定义 platform `portrait: 2160×3840`（我建立的 `dawn4k.json` 已含），但同样受固定 CRF 20 / 8-bit / 像素字号不缩放限制；真正 4K 竖版母版需人工 ffmpeg + 2× 卡片/字体资产。

### 3.2 4K master（3840×2160；注意 Direction Bible：AMR 视频原生上限 1080p，不宣称 native 4K，4K 是本地后期放大/派生） [MEASURED + SOURCE + INFERENCE]
- 仅用 `media edit`：在临时目录放自定义 platform JSON（`id` 必须等于文件名、`landscape: {"width":3840,"height":2160}`，其余字段照 `platforms/*.json`），设 `TRNDSTTR_MEDIA_PLATFORMS=<dir>`（该目录要包含所有还需要用的平台或每次切换 env）；`media edit --platform dawn4k --frame landscape` 实测产出 3840×2160、14/14 checks、4K poster。**限制**：输入 1080p 被 ffmpeg 默认 bicubic `scale` 放大；固定 `libx264 -crf 20 -preset medium -pix_fmt yuv420p` + AAC 192k；style 像素量（`font_size`、`boxborderw`、`borderw`、shadow 3 px、overlay `width`、overlay `y`）不会自动 ×2，必须手工把 4K style 的字体 40→80~92、border/shadow ×2、overlay width ×2，并准备 3840×2160（或 2× 宽度）PNG 全幅卡片；flash 自动 `s=3840x2160`（实测）；`caption_y` 按输出高度比例（`y=h*caption_y+padding`）。
- 推荐：真正 4K 母版走人工 ffmpeg（lanczos/zscale 放大、`haldclut` 分级如 Bible `format=rgb48le→haldclut→yuv420p10le`、`libx264 -crf 12~16 -preset slow` 或 x265/AV1/10-bit、按需 ProRes mezzanine）；若必须附带 `media-edit` manifest，再用自定义 4K profile 对人工母版做一次 CRF 20 medium 交付副本（接受二次编码），或用人工 ffmpeg 输出 + `media probe`/ffprobe 尺寸/码率证据（不可伪造 `media-edit` manifest）。
- YouTube 封面 3840×2160 与 4K 成片分离：`media edit --poster-out` 尺寸=成片尺寸（4K profile 才出 3840×2160 PNG）；也可用 `media compose cover`（需 JetBrains 模板）或独立 ffmpeg 抽帧/合成。

### 3.3 21:9 / 2.39:1 [MEASURED + SOURCE + INFERENCE]
- 没有平台 profile；`media edit --frame` 仅三个 key。21:9 源（wan3.0-video-prime / happywan-prime 产出）进 16:9 平台：`contain` 得 1920×822 有效画面 + 上下黑边（实测）；`cover` 填满但裁掉两侧 ~24%；若只想要 2.39:1 遮幅感，对 16:9 源做 `--crop 0:138:1920:804 --fit contain`（实测 cropdetect `crop=1920:804:0:138`）。
- 独立 21:9 文件：自定义 platform `landscape: 2560×1080`（2.37:1，实测 rc 0、14/14 checks）或 `3440×1440`（2.389:1）；亦可用 2584×1080 精确 2.39:1（宽高须正偶数）。全幅卡片/字幕必须按目标比例与分辨率重做（`scale=width:-2` 只锁宽度，16:9 卡片在 21:9 画布会上下溢出被裁）；style 像素量按 2560×1080 重设。
- 21:9 真正的 10-bit 分级母版、ProRes/HEVC/AV1、21:9 竖版/trailer 重剪：人工 ffmpeg。

### 3.4 必须人工 ffmpeg 的区域（`media edit` 能力边界） [SOURCE]
1. 多镜头装配：concat/xfade/转场、逐镜头 crop/reframe、still→zoompan、黑场/标题卡段、按 EDL 重定时（9:16 独立剪辑）。
2. 分级/画质：`haldclut`、10-bit、HDR、色彩 primaries/transfer 控制、非 bicubic 放大、x265/AV1/ProRes、CRF/preset/码率可调。
3. fps：无 `fps` 滤镜；VFR/24p/25p/混合源需人工 `fps=30`（或 24）+ `settb=AVTB`；`media edit` 仅继承输入 fps。
4. 音频：音乐床 fades/mute 窗口/loop/acrossfade、ducking/sidechain、stem 预混、2-pass linear loudnorm、4× 过采样 true-peak limiter、精确 −14 LUFS/TP ≤ −1 dBTP（AAC 后）、静音洞（≤−70 dBFS ≥1.5 s）——都用人工 ffmpeg（v3 `audio_mix.sh` 已实现 4× 192 kHz limiter + 2-pass loudnorm + splice）。
5. 复杂排版：ASS/subtitles 样式、逐字幕位置/字号/颜色/权重、自动换行/平衡断行、独立 fade、逐字/动画标题、卡拉 OK；`media edit` 只有全局一套 style + 全局 `fade_seconds` + drawtext 无换行。
6. 视频/动画 overlay、带高度约束或按高度缩放的 overlay、逐元素 fade；`media edit` overlay 仅静态图且只按 `width` 缩放。
7. 非 16:9/9:16/1:1 目标（4K/21:9/4:3）的卡片、字幕字号、overlay 像素资产重制。
8. 平台字幕 sidecar（SRT/VTT）与独立封面：`media edit` 只烧录，不产出 sidecar；poster 只等于成片尺寸，不等于 `generation.targets.cover`（youtube 3840×2160、tiktok/x 1080×1920、vimeo 1920×1080、pornhub 640×360）。

## 4. 缺口与风险（按严重度）

1. **字体静默回退（G3 品牌）**：`validate_style` 只查 `is_file()`；FFmpeg 对无效/损坏/非字体文件静默回退并 rc 0，无 warning（`-v error`）；任何 TTF 都能过。必须外置白名单 + sha256 + `fc-scan` 校验，并在渲染帧做像素/字形检查。16 个 JetBrainsMonoNLNerdFontMono 文件路径固定，不要用 `JetBrainsMonoNLNerdFont`（非 Mono）或 Propo 变体。
2. **分辨率/字号单位不一致**：`caption_y` 是比例，但 `font_size`、`boxborderw`、`borderw`、shadow、overlay `width`/`y` 是绝对像素；4K/21:9 改 profile 后不重设 style 会出现字体/角标过小。无自动换行，长句会溢出（r10 实测 1080 竖版 32 字符 @56 px 触边；JetBrains Mono 每字 0.6em，建议竖版行宽 ≤28 字符、横版 56 px ≤51 字符）。[SOURCE + 既有 MEASURED，本轮未重复像素测量]
3. **timeline 脚本小数陷阱**：小数 timestamp 不报错而并入 label（有合法结束 token 时），会静默生成错误 cue/章节；需要亚秒锚点请手写 timeline JSON 或后续修 parser（本轮只读不改）。
4. **`media verify` 尺寸盲区**：对 4K/21:9 文件 `verify youtube` 仍 `ok:true`；任何跨分辨率交付必须并跑 `media probe --json` 或自定义 platform profile 的 `edit` check。
5. **4K/21:9 无官方 profile 且 env 覆盖是整目录替换**：误设 `TRNDSTTR_MEDIA_PLATFORMS` 会让 `youtube` 等找不到；自定义 profile 必须复制完整字段并 self-consistent（`id`==文件名），frame key 只能是三个标准名。
6. **音频固定链路**：`media edit` 输出始终 AAC 192k/48k/2ch；仅 `--sfx` 时 limiter 生效且是 0.891 采样峰值 limiter（非真峰过采样）；无 loudnorm/ducking/afade；单声道源被 `aformat stereo` 自动升为 2ch（实际 pan/电平策略未显式控制，v3 用 `pan=stereo|c0=c0|c1=c0` 显式复制，[INFERENCE] 自动上混可能不等同此意图）。最终响度必须在成片 AAC 上两遍 loudnorm + 4× limiter。
7. **VFR/非 30 fps 源**：无 fps 归一；overlay/flash 固定 30 fps 生成；VFR/24p 源需先人工 conform，否则字幕/闪白同步与平台帧率预期有风险。
8. **输出容器/编码受限**：仅 `.mp4/.m4v/.mov` + libx264/AAC；平台虽接受 webm/avi 等，`media edit` 无法写；spotify 直接拒绝视频。无 HEVC/AV1/ProRes/10-bit/HDR 输出。
9. **metadata/色彩 tag**：只设 `-color_range tv` 与 `-pix_fmt yuv420p`，不设 `-colorspace/-color_primaries/-color_trc`；`-map_metadata 0` 复制源 metadata；平台 BT.709 建议与 HDR 不覆盖。
10. **poster/封面差异**：`--poster-out` 总是 PNG 且尺寸=成片尺寸；不能直接满足 YouTube 3840×2160 封面或 TikTok jpg 要求；poster 会带烘焙字幕/overlay/flash（抽取时避开 caption fade/out 与 flash 窗口）。
11. **`skipped_tracks` 仅记 `file_raw`**：同名 track 重复跳过会输出重复字符串（实测 `["tail.wav","tail.wav"]`），日志定位弱。
12. **无字幕 sidecar / 无章节自动映射**：`media edit` 只烧录；timeline 的 `chapters` 需 `jq '.chapters'` 抽出列表再传 `media metadata --chapters`（metadata 期望 list）。

## 5. 对 v4 生产波的可执行建议

1. **两段式/三段式保持不变**：人工 ffmpeg EDL 装配母版（画面/分级/fps/转场）→ 人工 ffmpeg 音频 stem 混音 + 2-pass loudnorm + 4× limiter（v3 `audio_mix.sh`/`gates.py` 为基础）→ `media edit` 仅做 JetBrains 字幕/flash/PNG overlay/单次 SFX cue 收尾并写 manifest + poster；若需不同分辨率/比例（4K/21:9/9:16），先各自人工渲母版或用自定义 profile 渲交付副本。
2. **字体门禁前置**：在 style 生成与渲染前校验 `font` resolve 后属于 `/usr/share/fonts/TTF/JetBrainsMonoNLNerdFontMono-*.ttf` 白名单（或记录 sha256 + `fc-scan` family==`JetBrainsMonoNL Nerd Font Mono`），并核对 manifest `command.filtergraph` 的 `fontfile`；对成片关键帧做字形/像素门禁（Chromium measureText 1920 px 规则用于卡片；ffmpeg drawtext 帧可做模板匹配/OCR 仅作辅助）。绝对不要用默认 style（洋红 border/box）直接渲 Dawn 成片；从 `out/dawn-of-the-planet-of-the-agents/assets/style.json`（fg #f0ebdf, bg #030509, border #27d9c9）扩展。
3. **9:16**：竖版用 `--platform tiktok --frame portrait --fit cover`（或 `--crop X:Y:W:H` 指定每镜构图，注意 X:Y:W:H）；字体 40–48 px、`caption_y≈0.72`、行宽 ≤28 字符（显式 `\n`），overlay/卡片用 1080×1920 JetBrains 预渲染 PNG；竖版独立时间线与混音走人工 ffmpeg（v3 `build_v3.py` VCUT），随后 `media edit` 仅做字体/闪白/Cue SFX。
4. **4K master**：确认 Direction Bible 的「不宣称 native 4K」口径。若交付物必须有 3840×2160 文件：人工 ffmpeg 从 1080p/4K plates 做 lanczos/zscale 放大 + `haldclut` 分级（Bible 命令）+ 10-bit 或 x264 CRF 12–16 slow / x265；卡片按 3840×2160 用 JetBrains ExtraLight/ExtraBold 重渲染（字体 px ×2，T1 44→88 px）。若需要 `media-edit` manifest：用自定义 4K profile 目录（复制全部需要的平台 JSON + `landscape 3840×2160`，设 `TRNDSTTR_MEDIA_PLATFORMS`）对母版做一次 4K 交付渲染，style 全像素值 ×2（font_size ~92、overlay width ×2、y ×2、border/shadow ×2），并用 `media probe`/manifest `dimensions` check 门禁（不要只信 `media verify`）。
5. **21:9**：若 21:9 仅作为 16:9 内容的遮幅：`--crop 0:138:1920:804 --fit contain`（2.39:1）+ 16:9 成片；若交付独立 21:9：自定义 profile `landscape 2560×1080`（或 `3440×1440`/`2584×1080`），资产按 21:9 重渲染（全幅卡片按目标比例出图，避免 `scale=width:-2` 高度溢出）；21:9 镜头仅使用 21:9 生成模型源，或从 16:9 中心裁切并在 EDL 记录；不要指望平台 profile 自动支持。
6. **响度/门禁**：所有最终成片在 AAC 编码后做 2-pass linear loudnorm → 目标 −14±1 LUFS、TP ≤ −1 dBTP、LRA ≤11（对白 stem −16±1 LUFS）；若用 `media edit` 重编码音频，必须在其输出后再做一次 finalize（`-c:v copy`），并用 `media loudness` + `ffmpeg ebur128=peak=true` 读数入库；竖版单独重混而非复用横版（v3 已有独立 vertical audio 链）。
7. **机器门禁**：`media edit` 后检查 manifest `checks` 全 true、`decisions.target==期望尺寸`、`poster` 尺寸、`command.filtergraph` 中 `fontfile` 与 overlay/flash/drawtext 文本；独立 `media verify` 只作平台约束（container/codec/max_bytes/max_duration），补 `media probe`/ffprobe 尺寸检查。
8. **未来仓库改进建议（本轮只读未改）**：`validate_style` 加字体白名单/hash 或至少 magic/`fc-scan` 校验；`verify_probe` 加可选尺寸检查；`timeline` 解析小数时间戳并拒绝未知时间 token；style 增加相对字号/overlay 高度或按分辨率缩放；可选暴露 CRF/preset/编码器与 loudnorm；自定义平台支持与内置平台合并或 `profiles` 继承；poster 支持 JPEG/cover 尺寸或平台 cover 目标。

## 6. 证据索引

| 声明 | 证据位置 | 等级 |
|---|---|---|
| timeline 语法/校验、style/sfx 校验、filtergraph、edit 流程、manifest、checks | `src/trndsttr_media/timeline.py:1-422`、`edit.py:1-1107`、`media.py:19-24,200-330,688-720,796-930`、`cli.py:243-421` | SOURCE |
| 平台 profiles/限制/覆盖 env/校验 | `platforms/{youtube,vimeo,tiktok,x,pornhub,spotify}.json`、`platforms.py:1-319`、`tests/test_platforms.py` | SOURCE |
| 上述 18 项实测命令/输出 | `/fast/scratch/dawn-v4/tmp/ReconEditContracts/` 中 `out/*.manifest.json`、`out/*.json`、`out/*.log`、`timeline*.json`、`platforms/*.json`；报告表格已摘录关键输出 | MEASURED |
| v3 人工母版与 loudness 链 | `work/dawn/v3/edit/{build_v3.py,audio_mix.sh,gates.py,edl.json}`、`work/dawn/v3/edit/trailer-v3-*.mp4` 的 ffprobe | SOURCE + MEASURED |
| 4K 需人工放大/不宣称 native 4K、2.39:1 mask、字体一family/16文件/0.6em、−14 LUFS/TP≤−1/4×limiter | `work/dawn/drive-v2/core/DAWN_DIRECTION_BIBLE.md` §4/§6/§11.2 | SOURCE |
| 4K 文件体积/长片耗时外推、色彩 tag 影响、自动上混听感 | 未做长片 4K 渲染与主观听测 | INFERENCE |
