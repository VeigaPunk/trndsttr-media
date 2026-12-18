# 12 — 本地 `media` CLI 端到端拓扑与最大分辨率差距（DAWN v4 recon）

- 范围：`/home/vgpnk/Projects/ytchan/src/trndsttr_media` 与 `.venv/bin/media`（`media 0.1.0`，Python 3.11+，无第三方运行时依赖）。只读仓库/out/work；实测输出均在 `/fast/scratch/dawn-v4/tmp/ReconPipelineCLI/`；未安装任何工具（本机已有 `ffmpeg n9.0.2`、`ffprobe`、`Chromium 155.0.8059.84`、`adb`、fnm PATH 中的 `agent-browser`）。
- 证据标签：**[MEASURED]** 本机实测；**[SOURCE]** 代码/`--help`/profile 读取；**[INFERENCE]** 推断未实测。

## 0. 核心结论（findings first）

1. **CLI 是为 1080p 社交平台交付设计的证据分级工具链，不是 4K/HDR/10-bit/高码率母版工具。** 6 个 profile 的 `profiles.{landscape,portrait,square}` 全为 1080p 级（1920×1080 / 1080×1920 / 1080×1080）；`plan` 把 3840×2160 判为几何不符并 `transcode` 到 1920×1080，`render` 实测输出 1920×1080 [MEASURED]。
2. **转码路径硬编码**（`src/trndsttr_media/media.py:21-24,711-786`）：`libx264`、`yuv420p`、`-color_range tv`、`CRF 20`、`preset medium`、AAC `192k`/`48000`、`+faststart`；无 CRF/preset/bitrate/codec/level/GOP/10-bit/HDR/tonemap 参数。`edit` 复用同一组常量并再加 `-ac 2`；`render` 的 wrap 不加 `-ac`。
3. **`verify` 不检查分辨率/帧率/码率/色彩/音频参数**（仅 container、video codec、h264 `pix_fmt==yuv420p`、audio codec、music channels、max_bytes、max_duration；`media.py:796-870`）。实测 4K 文件 `verify --platform youtube` 返回 `ok:true`；10-bit HEVC 也 `ok:true` [MEASURED]。
4. **4K 可绕过 profile 限制但仍是 8-bit H.264**：`TRNDSTTR_MEDIA_PLATFORMS=<dir>` 自定义 profile 目录可定义 `youtube4k`（`profiles.landscape=3840x2160`），`plan/render/verify` 实测可用；`render --clip` 转码实测输出 3840×2160 H.264 High L5.1、24.3 Mb/s（测试图案）[MEASURED]。上传 `--platform` 仍固定 6 个标准 id，但 upload 不校验分辨率。
5. **`media generate` 选最小分辨率而非最大**（`clients/amr.py:273-276,308-310` 用 `min(resolutions, key=_resolution)`）：image 先按最小同比例分辨率生成，再在 `generate.py` 用 FFmpeg scale+crop 拉到平台 cover 尺寸（如 YouTube 3840×2160）；video 只传 aspect 并选最小分辨率，不传平台 clip 尺寸。[SOURCE]
6. **Spotify FLAC + `--normalize` 在本机 FFmpeg 9.0.2 上失败**：`[flac] invalid block size: 88184` / `ffmpeg exited 234`；`media render ... --normalize --out *.flac` 与 `media release --platform spotify --normalize` 均失败（后者 exit 1、track ok=false）。WAV+normalize 可跑但 `pcm_s24le` 头是 `0xFFFE`（Spotify 规则拒绝）；AAC wrap +normalize 实测成功。[MEASURED]
7. **`media metadata --generated` 未调用 `generated_cover` 校验**：实测传入 100×100 的假 YouTube cover manifest 仍 exit 0；`generated_cover` 只在 `compose.py:429` 内部使用。metadata 也不校验 manifest 的 `platform` 字段。[MEASURED][SOURCE]
8. **当前 v3 交付物缺 render manifest**：`out/.../deliverables/*/video/*.mp4` 旁没有 `.manifest.json`（release/v3 的 track 有 manifest），v4 应逐件走 `media render` 或等效 manifest 链。

## 1. 拓扑与模块（verb → 模块/产物）

| Verb | 模块/函数 | 输入/输出 | 副作用与产物 |
| --- | --- | --- | --- |
| `probe` | `media.probe`/`sanitize_probe` | ffprobe `-show_streams -show_format` → JSON/文本 | 字段白名单 `_STREAM_FIELDS`（codec/width/height/pix_fmt/color_range/space/transfer/primaries/profile/rates/sample_rate/channels/bit_rate… + rotation/attached_pic）；**无 level、tags、chapters、HDR mastering/light-level** |
| `plan` | `media.plan_media` + `platforms.load_platform` | 输入媒体 + `--platform/--frame/--fit/--clip/--poster-at/--cover` → JSON plan | 无写入；video 判 `passthrough`/`remux`/`transcode`；audio 判 `audio_passthrough`/`audio_transcode` 或 `wrap`；`max_bytes` 超限仅对非转码给 warning；`max_duration` 超限直接报错 |
| `render` | `media.render`/`build_render_args` | `--out/--poster-out/--overwrite/--normalize/--cover` | 临时文件原子替换；仅 checks 全过才写 `<out>.manifest.json`（`kind: media-render`）；视频 passthrough/remux 用 `-c copy`，转码 libx264 CRF20 medium；音频始终重编码为 `pcm_s24le`(wav)/`flac`，虽标为 `audio_passthrough`；wrap 循环封面 30fps + AAC 192k/48k |
| `verify` | `media.verify_probe`（CLI 层判断 audio-only） | 文件 + profile → checks/exit 0\|1 | 只读；见 §0.3 检查项；audio-only 仅 distributor profile 接受 |
| `loudness` | `media.loudness`/`parse_ebur128_summary` | 首个音轨 `ebur128=peak=true` | 只读 JSON：integrated/threshold/LRA/true_peak_dbfs（`-inf`→null）；无平台目标断言、无多音轨 |
| `metadata` | `media.build_metadata` + `validate_chapters/tags` | title/description/chapters.json/tags.json/`--generated`(可重复) → JSON | title 非空/长度；description/tags 长度；tags 长度为 `len(",".join(tags))`；chapters 首项必须 `00:00`、严格递增、<总时长；synthetic_media 声明按 profile 的 `generation.disclosure` 生成；**不做容器内嵌章节** |
| `timeline` | `timeline.parse_script`/`validate_timeline` | 脚本字符串（3–4 位紧凑 `[M]M:SS` 或 `MM:SS`/`HH:MM:SS`）→ `media-timeline` JSON | 首时间戳=trim start；末空标签=end sentinel 或 `--clip-end`；labeled→cues，内部无标签→markers；chapters 从 `00:00` 起严格递增；strict 缺尾边界 exit 2；`--out` 原子写 |
| `edit` | `edit.edit_media` + `validate_style/validate_sfx` | input + timeline/style/sfx/crop/clip → `media-edit` manifest | 单次 FFmpeg filtergraph：crop→`scale=out_range=tv`→geometry；drawtext（`textfile=`+`expansion=none`）captions/flash；overlay 30fps 循环；SFX `amix normalize=0`+adelay+alimiter；视频 libx264 yuv420p CRF20 medium；AAC 192k/48k/-ac 2；仅 `.mp4/.mov`；distributor audio profile 拒绝 |
| `compose cover` | `compose.compose_cover` | background + title/subtitle + 模板（`title-band` 默认/`lower-third`/.html）→ cover + `.generation.json` | 无网 Chromium headless 截屏目标尺寸（YouTube 3840×2160、Spotify 3000×3000、TikTok/X 1080×1920、Vimeo 1920×1080、Pornhub 640×360；注意 Pornhub formats 为空不校验）；FFmpeg 转 jpg/png（`-map_metadata -1`）；背景 `.generation.json` sha 匹配则继承 `synthetic`；否则 `synthetic:false` |
| `generate` | `generate.py` + `clients/amr.py` | `models`/`image`/`video` | 需 `AMR_API_KEY`（缺失 exit 3）；image 支持 `--platform/--ref/--seed/--role cover`，规范化到平台 cover 尺寸/格式/字节上限并写 sidecar；video `--duration` 必须正整数秒，保留原始 provider clip，只传 aspect；无 dryRun/分辨率/负向 prompt 选项 |
| `release` | `release.build_release` + `compose` + `media.render` | `--source DIR` 音频 → 目录包 | 音频后缀 `.mp3/.wav/.flac/.ogg/.m4a`；title=tag 或文件名；cover 来自 `--cover-dir/<slug>.jpg\|png` 否则 `compose cover`（需 `--background PATH\|auto`，auto=1920×1920 lavfi gradient）；distributor 输出 `audio/NN - Title.flac` + `covers/`；wrap_video 输出 `video/NN - Title.mp4`；写 `release.json`、`release.csv`、`SHA256SUMS`；永不自动上传；单 track 失败继续，任一失败 exit 1 |
| `opentv` | `opentv.py` | `inspect/extract/plan/render/verify/metadata/release/export` | 目录或 `.opentv.zip`；安全路径/符号链接/重复项校验，50k entries/4 GiB 展开/32 MiB 元数据；`--asset` 支持相对路径/id/name/文件名；plan/render/verify/metadata/release 委托 media；export 接受 MP4（或工程再导出），输出 folder 或 `.opentv.zip`（强制 ≤512 MiB 导入上限） |
| `upload` | `upload.py` + `clients/*` | `api/webbridge/agent-browser/android` → stdout JSON | 默认 dry-run，`--execute --yes` 才执行；API 仅 Vimeo tus 与 YouTube resumable 实现；tiktok/x/pornhub/spotify 返回 `unavailable` exit 3；`--metadata-file` 只读取并校验 `synthetic_media`；`--ack-disclosure` 只记录确认，不写平台字段；永不发布 |

## 2. 平台 profile 矩阵（`platforms/*.json`）[SOURCE]

| id | profiles | 容器/视频/音频 codec | 限额 | music 角色/目标 | cover 目标 |
| --- | --- | --- | --- | --- | --- |
| youtube | 1920×1080 / 1080×1920 / 1080×1080 | mp4/mov/webm/avi…；h264/hevc/prores/dnxhd…；aac/opus/mp2/ac3 | 256 GiB；12 h | wrap_video；cover 3840×2160，wrap landscape→1920×1080，AAC 48k | 3840×2160 jpg/png ≤50 MiB |
| vimeo | 同上 | mp4/mov；h264/hevc/prores；aac | 300 GB；24 h | wrap_video；cover 1920×1080 | 1920×1080 jpg/png |
| tiktok | 同上 | mp4/webm/mov；h264/hevc/vp8/vp9 | 4 GB；600 s | wrap_video；cover 1080×1920，wrap portrait→1080×1920 | 1080×1920 jpg |
| x | 同上 | mp4/mov/webm/ts；h264；aac | null/null（账号权益） | wrap_video；cover 1280×720，wrap landscape→profiles 1920×1080 | 1080×1920 jpg/png ≤5 MB |
| pornhub | 同上 | avi/wmv/mp4/mpg/mov；codec 空（未知） | 10 GB（help 另有 50 GB 冲突）；duration null | unsupported | 640×360（formats 空） |
| spotify | 3000×3000（square only） | wav/flac；pcm_s24le/pcm_s16le/flac | null/null | distributor：44100 Hz / 24-bit / 2ch / -14 LUFS / -1 dBTP；cover 3000×3000 | 3000×3000 jpg/png |

## 3. 实测证据 [MEASURED]（命令均在 `/home/vgpnk/Projects/ytchan`，输出在 scratch）

- **4K 降级**：`media plan $S/test-4k.mp4 --platform youtube --json` → `action=transcode`, `reasons=["geometry 3840x2160 -> landscape 1920x1080 (contain)"]`；`media render ... --platform youtube --out $S/out-youtube.mp4` → `exit=0`，cmd 含 `-vf scale=out_range=tv,scale=1920:1080:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=...`，输出 1920×1080 h264 High L4.0 yuv420p（测试图案 video bit_rate 3,342,320；不能代表正片码率）。
- **verify 不查分辨率**：`media verify $S/test-4k.mp4 --platform youtube --json` → `ok:true`；`media verify out/.../shots/v3-07-stargate-seedance.mp4 --platform youtube --json`（HEVC Main 10 yuv420p10le）→ `ok:true`。
- **10-bit HEVC**：`media probe` 报告 `hevc 1920x1080 yuv420p10le color_range=tv color_space=bt709 color_transfer=bt709`；`plan --platform youtube|vimeo` → `passthrough`；`plan --platform x` → `transcode`（`video codec hevc not in x` + portrait）；`media render ... --platform vimeo --clip 0:1` → `transcode`，输出 h264 yuv420p 1920×1080。
- **HDR 通道**：lavfi 生成 HEVC Main 10 yuv420p10le `color_space=bt2020nc`；`plan --platform youtube` → passthrough；`render --platform x --frame landscape` → 转码 cmd 仅 `-vf scale=out_range=tv`，输出 h264 High yuv420p `color_space=bt2020nc`（无 transfer/primaries、无 tonemap、10-bit 丢弃）。
- **自定义 4K profile**：`TRNDSTTR_MEDIA_PLATFORMS=$S/platforms4k media plan $S/test-4k.mp4 --platform youtube4k` → `passthrough` 3840×2160；`... render --clip 0:0.5 --platform youtube4k` → `exit=0`，3840×2160 h264 High L5.1 yuv420p，video bit_rate 24,308,096、AAC 48k 137,656（耗时 1.04 s，2 s 测试素材）。
- **Spotify 音频**：`plan $S/test-audio.wav --platform spotify`（48k/s16/mono）→ `audio_transcode`；`render ... --out $S/out-spotify.flac` → `exit=0`，cmd `-c:a flac -ar 44100 -ac 2 -sample_fmt s32`，输出 44100 Hz/24-bit/2ch；`render --normalize --out *.flac` → `media: error: ffmpeg exited 234`（stderr `[flac] invalid block size: 88184`）；`render --normalize --out *.wav` → exit 0，但 WAV `fmt` format tag=`0xfffe`；`release --source ... --platform spotify --normalize` → `exit=1`，`tracks[0].ok=false, error="ffmpeg exited 234"`；不 normalize 的 release → `exit=0`，`tracks[0].ok=true`。
- **wrap**：`media render $S/test-audio.wav --platform youtube --cover $S/test-bg.png` → cover 实测 3840×2160，但输出 1920×1080 h264 yuv420p（30fps loop）+ AAC 48k **1 ch**；checks 通过（wrap 不查 channels）；`--normalize` wrap 实测 exit 0。
- **compose cover**：`media compose cover --background $S/test-bg.png --title ... --platform youtube --out $S/cover-youtube.jpg` → exit 0，3840×2160 mjpeg yuvj444p 154,651 bytes，Chromium 155.0.8059.84；spotify cover → 3000×3000 jpg 134,043 bytes。
- **edit**：`media edit $S/test-4k.mp4 --platform youtube --clip 0:1 --frame square --fit cover --crop 0:0:1920:1080 --poster-at 0.5 --poster-out ...` → exit 0，输出 1080×1080 h264 yuv420p + AAC 48k 2ch，manifest `media-edit`，cmd 含 `libx264 -crf 20 -preset medium -c:a aac -b:a 192k -ar 48000 -ac 2`。
- **metadata**：`metadata ... --platform youtube --generated $S/fake-cover.generation.json`（假 cover 100×100）→ exit 0，仅写 `synthetic_media`（1 asset）与长度 checks；`--platform youtube` 下跨平台 manifest 也不拒绝。
- **timeline**：脚本 `923 lunar spell cast 1017 allience approval 1100` → trim 563..660（97 s），cues 0/54 s，chapters `00:00 lunar spell cast`、`00:54 allience approval`，exit 0。
- **opentv**：`inspect out/.../dawn-trailer-v3.opentv.zip` → 1 canvas/1 editor node，`finalVideo=assets/videos/final.mp4`；`plan --platform youtube` → passthrough 104.2 s；`verify --platform youtube` → ok；`export $S/out-youtube.mp4 --out $S/export-test.opentv.zip --name "Export Test"` → 5 files、`project.id=Export-Test`、aspect 16:9。
- **release youtube wrap**：`media release --source $S/rel-src --platform youtube --out $S/rel-out/youtube --background auto` → exit 0，`video/01 - Test Track.mp4` 1920×1080 + AAC 48k 1ch（mono 源未强制 stereo）。
- **upload**：`upload api --platform vimeo --file ... --title ... --privacy unlisted --json` → dry_run exit 0，4 个请求；`upload api --platform youtube` 无 token → `code=unavailable` exit 3；`--platform tiktok` → `unavailable` exit 3；`--metadata-file`（synthetic）+ `--execute --yes` 无 `--ack-disclosure` → `disclosure_unacknowledged` exit 3；`upload webbridge attach --platform youtube` dry-run → entry `https://studio.youtube.com/`，exit 0。
- **generate**：`media generate models`（无 `AMR_API_KEY`）→ `media: error: AMR auth_failed: AMR_API_KEY is not set` exit 3。
- **loudness**：v3 master 1080p → `-14.0 LUFS` / LRA `7.9` / true peak `-2.5 dBFS`；v3 OST mp3 → `-11.4 LUFS` / true peak `-0.4 dBFS`；v3 release FLAC（300.024 s, 44.1k/24-bit/2ch, 49,599,914 bytes）probe 正常。
- **v3 资产基线**：`trailer-v3-master-1080p30.mp4` 1920×1080 h264 yuv420p 30fps, video bit_rate 14,475,400，AAC 48k stereo 242,345；同 v3 deliverable 目录无 `*.manifest.json`。

## 4. 最大分辨率 / 180h 交付缺口与风险

1. **无 4K/2K/HDR profile**：默认 6 个 profile 均 1080p；`plan/render/edit` 会把任何非 1080p 源强行缩到 profile 尺寸（`contain` 默认还会加黑边）。180h 正片若用默认 profile 全线降为 1080p 8-bit 4:2:0。
2. **render 无可调编码/码率策略**：无法设 CRF、preset、码率上限/下限、H.264 High/L4.x 强制、closed GOP、min-keyint、tune、10-bit、HDR（bt2020/PQ/HLG）、HEVC/AV1/ProRes/DNxHR；无 `zscale`/`tonemap`，HDR→SDR 转码会直接 8-bit 转换且缺色彩元数据 [MEASURED+INFERENCE]。
3. **verify 覆盖不足**：缺 dimensions/fps/bit_rate/color_transfer/primaries/pix_fmt(H.265)/音频采样率/声道/码率/profile/level 检查；4K 与 10-bit 源可无警告通过，不能作为 max-res QC 门禁；需配合 raw ffprobe 扩展检查。
4. **probe 字段裁剪**：无 `level`、`tags`、`chapters`、HDR mastering-display/content-light side data；HDR QC 需直接调用 `ffprobe -show_streams -show_frames` 或扩字段。
5. **generate 选 min resolution**：`clients/amr.py:276/310` 取目录中最小分辨率，image 后续在 `generate.py` 放大到平台 cover 尺寸；video 忽略平台 clip 目标分辨率、只传 aspect；对 4K 母版是质量瓶颈，且 CLI 无 dryRun/分辨率/负向 prompt 入口。
6. **Spotify FLAC+loudnorm 在 FFmpeg 9.0.2 失败**：`release --normalize` 与 `render --normalize` FLAC 均失败；WAV+normalize 输出 0xFFFE 不满足 Spotify `0x0001` 规则。当前可用策略：省略 `--normalize`（Spotify 播放端归一化）或外部两阶段处理。
7. **metadata 的 generated cover 校验未接线**：`generated_cover` 仅 compose 使用；metadata 接受错尺寸/跨平台 cover manifest；tags 长度按逗号拼接计，未按 YouTube 空格标签 +2 规则；metadata 不写 MP4 chapters；title 不拒绝 `<`/`>`（YouTube upload 客户端才拒绝）。
8. **upload API 覆盖有限**：YouTube 仅 `--title/--description/--privacy/--category-id/--synthetic-media`，无 tags/publishAt/madeForKids/thumbnail/captions/playlist；Vimeo 无 picture/chapters/text-track 设置；`--metadata-file` 只读 synthetic_media；WebBridge/Android 停在 attach/share，不发布。
9. **wrap 尺寸/声道不一致**：YouTube music.cover=3840×2160 但 wrap 用 profiles landscape=1920×1080（实测降采样）；x cover=1280×720 但 profiles landscape=1920×1080（上采样到 1920×1080）；`render` wrap 不强制 stereo（单声道源输出 1ch）。
10. **容器/音频输出面窄**：`render` 仅能写 mp4/mov（m4v→mp4）和 wav/flac；虽然 profile 接受 webm 等，但 `_renderable_containers` 与 `_MUXERS` 交集排除 webm/mkv；音频 `audio_passthrough` 标签实际仍重编码（wav→wav 也重编码 pcm_s24le）。
11. **OpenTV 缺口**：`opentv render` 无 `--cover`/`--normalize`，无法渲染 audio→wrap；archive 的 plan/verify/metadata 走默认 TMPDIR（需显式 `TMPDIR=/fast/scratch/...`）；export 的 `editorTimeline.resolution` 硬编码 `1080p if max>=1920 else 720p`（4K 也标 1080p）；`.opentv.zip` 强制 ≤512 MiB 导入上限、只接受 MP4。
12. **180h 时长/体积**：YouTube `max_duration_seconds=43200`（12h）、Vimeo 86400（24h）、TikTok 600s；`plan`/`render` 超限直接拒绝；upload 客户端再限 YouTube 256 GiB / Vimeo 300 GB（Vimeo help 建议 <200 GB）。180h 必须拆分为 ≤12h/24h 的集/段并逐段上传；x 的限额依赖账号权益，CLI 不检查。
13. **release 细节**：distributor 固定输出 `.flac`（即使 profile accepted 含 wav）；title 截断 120 字符，未校验各平台 metadata 字符限制；包内无 AI 披露字段（仅 release.json/csv 本地信息）；无上传。

## 5. v4 可执行工作流（按领域，均可用现有 CLI）

**5.1 4K / 高保真母版**
```sh
S=/fast/scratch/dawn-v4/tmp/prod
# 方式A：已有 4K/HEVC/10-bit 源，仅需按 4K profile 做 passthrough 与校验
mkdir -p "$S/platforms4k"
jq '.id="youtube4k" | .profiles.landscape={width:3840,height:2160}
    | .profiles.portrait={width:2160,height:3840} | .profiles.square={width:2160,height:2160}' \
   platforms/youtube.json > "$S/platforms4k/youtube4k.json"
TRNDSTTR_MEDIA_PLATFORMS="$S/platforms4k" .venv/bin/media plan master-4k.mp4 --platform youtube4k --json
TRNDSTTR_MEDIA_PLATFORMS="$S/platforms4k" .venv/bin/media render master-4k.mp4 --platform youtube4k --out out/yt-4k.mp4
TRNDSTTR_MEDIA_PLATFORMS="$S/platforms4k" .venv/bin/media verify out/yt-4k.mp4 --platform youtube4k --json
```
- [INFERENCE] 若源已是 HEVC 10-bit/HDR 且希望原样交付：passthrough 路径不重编码；若需转码到 H.264 1080p 海外兼容版，先用 `media render --platform youtube`（默认 1080p）或直接用 FFmpeg 做 4K HEVC 10-bit/HDR 母版（`libx265 -pix_fmt yuv420p10le` + `zscale`/PQ/HLG 标签），再用 `media probe`/raw ffprobe 做色彩 QC、`media verify --platform youtube` 做容器/codec 门禁。
- 注意：自定义 profile 需按目标平台复制（youtube/vimeo 可用 HEVC；x/tiktok 不接受 HEVC，详见 profiles）。

**5.2 1080p YouTube/Vimeo 成片**
```sh
.venv/bin/media probe source.mp4 --json
.venv/bin/media plan source.mp4 --platform youtube --json
.venv/bin/media render source.mp4 --platform youtube --out out/yt.mp4 --overwrite
.venv/bin/media verify out/yt.mp4 --platform youtube --json
.venv/bin/media loudness out/yt.mp4 --json
.venv/bin/media metadata out/yt.mp4 --platform youtube --title "..." --description "..." \
  --chapters out/chapters.json --tags out/tags.json --generated out/cover.jpg.generation.json \
  --out out/yt.metadata.json --overwrite
```
- 若源为 1080p H.264 yuv420p，`plan` 可 `passthrough`（`-c copy`）；若源为 HEVC 10-bit 1080p，YouTube/Vimeo 也 passthrough，但需认识到 1080p 之外不会自动保留 4K。

**5.3 竖屏 TikTok / X**
```sh
.venv/bin/media render source.mp4 --platform tiktok --frame portrait --fit cover \
  --clip 0:60 --poster-at 5 --poster-out out/tt-poster.png --out out/tt.mp4 --overwrite
.venv/bin/media verify out/tt.mp4 --platform tiktok --json
.venv/bin/media edit source.mp4 --platform tiktok --timeline out/timeline.json \
  --style out/style.json --sfx out/sfx.json --frame portrait --fit cover \
  --out out/tt-edit.mp4 --overwrite
```
- 注意 `--clip` 强制转码（必然 libx264 CRF20 medium 8-bit）；4K 源会按 profile 降到 1080×1920；X API 上传未实现（`unavailable`），需浏览器/Android handoff。

**5.4 Spotify / OST（distributor 包）**
```sh
.venv/bin/media release --source work/dawn/v4/audio --platform spotify \
  --out out/dawn-of-the-planet-of-the-agents/release/spotify-v4 \
  --artist "The Sound Lane" --background auto --overwrite
# 逐轨验证（可选，但建议自动跑）
.venv/bin/media verify "out/.../release/spotify-v4/audio/01 - Track.flac" --platform spotify --json
```
- 不要加 `--normalize`（本机 FFmpeg 9 FLAC+loudnorm 失败）；如需 -14 LUFS 母版，先 `media render --platform spotify --normalize --out tmp.wav`（注意 0xFFFE）外部转 16-bit PCM 或改用 AAC wrap 验证；Spotify 播放端本身归一化到 -14 LUFS。

**5.5 音乐 wrap 视频（YouTube/Vimeo）**
```sh
.venv/bin/media release --source work/dawn/v4/audio --platform youtube \
  --out out/.../release/youtube-v4 --artist "The Sound Lane" --background auto --overwrite
# 单曲
.venv/bin/media render "01 - Track.mp3" --platform vimeo \
  --cover out/cover-vimeo.jpg --normalize --out out/track-vimeo.mp4 --overwrite
```
- 已知限制：YouTube 封面 3840×2160、wrap 输出 1920×1080；单声道源不加 `-ac 2`。

**5.6 Covers**
```sh
.venv/bin/media compose cover --background out/bg-4k.png --title "DAWN" \
  --subtitle "180-hour saga" --platform youtube --out out/cover-youtube.jpg --json
```
- 若背景是 AI 生成图，确保同目录存在 `<background>.generation.json` 且 sha256 匹配，否则 composed cover 的 `synthetic` 为 false。

**5.7 OpenTV 包装/交付**
```sh
export TMPDIR=/fast/scratch/dawn-v4/tmp/prod/tmp
.venv/bin/media opentv inspect project.opentv.zip --json
.venv/bin/media opentv plan project.opentv.zip --platform youtube --json
.venv/bin/media opentv render project.opentv.zip --asset assets/videos/final.mp4 \
  --platform youtube --out out/yt-opentv.mp4 --overwrite
.venv/bin/media opentv export out/yt-opentv.mp4 --out out/project.opentv.zip \
  --name "DAWN v4" --kind video --overwrite --json
```
- 音频资产 wrap 需改用 `media render --platform youtube --cover ...`（opentv render 无 --cover）；`.opentv.zip` 单包 ≤512 MiB，超长/4K 母版优先输出工程 folder 或分段。

**5.8 上传与合成媒体披露**
```sh
# 先 dry-run；确认后再 --execute --yes
.venv/bin/media upload api --platform youtube --file out/yt.mp4 --title "..." \
  --description "..." --privacy unlisted --synthetic-media true \
  --metadata-file out/yt.metadata.json --check-status --json
# 若 metadata 声明 synthetic：live 前必须加 --ack-disclosure
.venv/bin/media upload webbridge status --platform youtube --json
.venv/bin/media upload agent-browser attach --platform youtube --file out/yt.mp4 --json
```
- YouTube API 记 `--synthetic-media true|false` 必填；`--ack-disclosure` 仅确认，不代替 Studio 的 "AI use"；TikTok/X/Pornhub/Spotify API 均 `unavailable`；X/TikTok 走 WebBridge/agent-browser/Android handoff。

**5.9 180h 长片拆分策略（[INFERENCE]）**
- 按单集/单段 ≤12 h（YouTube）且 <200 GB（Vimeo 建议）切分；每段 `media render`/verify/metadata 独立产物 + 独立 manifest；剧集元数据（章节/描述/tags）由 `media timeline` → `media metadata` 批量生成；总集清单用 release 风格的 SHA256SUMS 汇总。

## 6. 建议的 CLI 改造（v4 生产前，按收益排序）

1. 给 `media.py` 增加可配置编码参数/新 profile 字段：`codec`（libx264/libx265/svt-av1/prores_ks）、`pix_fmt`、`crf`/`preset`/`bitrate`、`profile`/`level`、HDR/色彩元数据与 `zscale+tonemap`；新增 4K/2K/HDR profile 或 `--max-res` 模式；避免默认把 4K 降到 1080p。
2. 扩展 `verify_probe`：加入 dimensions、fps、bit_rate、color_transfer/primaries、HDR side data、非 h264 的 pix_fmt、音频 sample_rate/channels/bitrate、h264 profile/level；扩展 `probe` 输出 level/tags/chapters/mastering side data。
3. 修复 Spotify normalize 路径（FLAC+loudnorm FFmpeg 9 兼容：两阶段或先 WAV 16-bit `0x0001`/重新 mux）；在 release 中记录协商结果。
4. 把 `generated_cover` 接入 `metadata --generated`，并校验 manifest `platform`/sha/dims/bytes；修正 YouTube tags 计数规则（空格标签 +2）；为 YouTube upload 增加 tags/publishAt/captions/thumbnail 参数，Vimeo 增加 picture/chapters/text track。
5. 修复 `clients/amr.py` 的 `min(resolutions)` → 显式/最大分辨率，并让 `generate video` 传平台 clip 分辨率；CLI 增加 `--resolution/--aspect/--dry-run/--negative-prompt`。
6. 修正 wrap 目标尺寸：使用 `music.cover`/`wrap` 自身尺寸而非 profiles 固定值（YouTube 4K cover、x 1280×720），并在需要 stereo 时加 `-ac 2`；明确 audio_passthrough 实际重编码语义或增加真 copy。
7. 扩展 `render` 容器支持（webm/mkv）与视频/音频输出 codec 选择；为 OpenTV `render` 增加 `--cover`/`--normalize`，export 分辨率标记支持 4K/8K 与 MKV/MOV；为 archive 操作显式使用输出目录 temp 并文档化 `TMPDIR`。
8. 为 v4 所有 deliverables 生成并强制校验 `.manifest.json`；提供 180h 分段脚本/清单（duration/bytes 门禁、SHA256SUMS、批量 upload dry-run 报告）。

## 7. 环境/约束记录

- 未安装或更新任何工具；只读仓库/`out`/`work`；临时产物均在 `/fast/scratch/dawn-v4/tmp/ReconPipelineCLI/`。
- 未调用任何付费生成、未执行任何真实上传（仅 dry-run 与本地 FFmpeg/Chromium 测试）。`AMR_API_KEY`、`VIMEO_ACCESS_TOKEN`、`YOUTUBE_ACCESS_TOKEN` 在本次环境均未设置。
- 未实测：AMR 真实生成分辨率行为（代码 [SOURCE] 显示 min）、真实平台上传/转码、WebBridge daemon/ADB 实际设备、`media generate` 在 4K 目标下的实际输出（需密钥与计费）。所有 profile/平台限制以 `platforms/*.json` 与 `docs/platforms/*.md` 为 SOURCE。
