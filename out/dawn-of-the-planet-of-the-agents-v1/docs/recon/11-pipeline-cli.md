# 11-pipeline-cli — `.venv/bin/media` CLI 与 `opdomp_pipeline` 桥接全量测绘

Wave 1 / 2026-12-17 / repo `/home/vgpnk/Projects/ytchan` / read-only（未改 repo、未做付费生成、未做 live upload）。

## 0. 环境与总览（证据等级逐项标注）

- `MEASURED` `.venv/bin/media --version` → `media 0.1.0`, exit 0；`ffmpeg -version` 首行 `ffmpeg version n9.0.2`；`compose` 记录 `Chromium 155.0.8059.84 Arch Linux`。
- `SOURCE` 顶层命令（`src/trndsttr_media/cli.py:683-697`）：`probe`, `plan`, `render`, `verify`, `loudness`, `metadata`, `timeline`, `edit`, `compose`, `generate`, `release`, `opentv`, `upload`。
- `SOURCE` 退出码约定：CLI 内 `MediaError`/`PlatformError` 默认 exit 2（`cli.py:699-716`；`MediaError` 可带 `exit_code=1` 如 ffmpeg/chromium 失败）；verify 失败 exit 1；upload 映射 `0 ok / 1 failed / 2 invalid_arguments / 3 stopped(operator_required/unavailable/disclosure_unacknowledged 等)`（`src/trndsttr_media/clients/common.py:16-20,83-92`）；`opdomp` 桥接沿用 `0 ok / 1 failed / 2 invalid_arguments / 3 stopped`（`/home/vgpnk/.omp/plugins/node_modules/opdomp/src/pipeline/index.ts:210-219`）。
- `SOURCE` 各命令读写边界见 `docs/TOOLING.md` 的 "Files each command writes" 表；`probe/plan/verify/loudness` 只写 stdout，`render/metadata/compose/release` 写文件，`upload` 默认 dry-run 发 0 字节，`opentv` 永不 upload。

### 1. 命令族逐项能力与关键实现参数

| 命令 | 核心形态 | 关键实现/约束 | 证据 |
|---|---|---|---|
| `probe INPUT [--json]` | 调 `ffprobe`，输出消毒后的 streams/format（含 `container`, `duration`, `size`, 视频宽高/pix_fmt/帧率、音频 codec/采样率/声道） | 无写入；`--ffprobe` 可覆盖二进制 | `SOURCE` `media.py:216-229,356-374`；`MEASURED` 见下 |
| `plan INPUT --platform ID [--cover] [--frame landscape|portrait|square] [--fit contain|cover|stretch] [--clip START:DUR] [--poster-at SEC] [--json]` | 只读决策：`passthrough / remux / transcode / audio_passthrough / audio_transcode`；wrap 类输入 action=`transcode` 且 `decisions.kind=wrap` | 视频 profile 仅 1080p 档（youtube landscape 1920x1080 / portrait 1080x1920 / square 1080x1080）；不检查 `--cover` 是否存在（仅 plan 已知 wrap 目标）；`--clip` 对音频交付报错 exit 2 | `SOURCE` `media.py:532-686,352-530`；`MEASURED` 见 §2 |
| `render INPUT --platform ID --out FILE [--cover IMG] [--frame] [--fit] [--clip] [--poster-at SEC] [--poster-out PNG] [--overwrite] [--normalize]` | 调 ffmpeg 到 sibling temp → probe → `_plan_checks + _deliverable_checks + verify_probe` 全过才原子替换输出并写 `<out>.manifest.json`；失败不写 manifest | 视频转码固定 `libx264 -crf 20 -preset medium -pix_fmt yuv420p -color_range tv` + `aac 192k 48kHz` + `+faststart`；duration 容差 `0.1s`；`--out` 扩展名必须是平台可渲染容器；`--normalize` 仅音乐交付，视频报错 exit 2；`--poster-out` 必须配 `--poster-at`，poster 尺寸必须等于输出尺寸；已存在输出无 `--overwrite` 报错 exit 2 | `SOURCE` `media.py:19-27,688-787,936-1074`；`MEASURED` §2 |
| `verify INPUT --platform ID [--json]` | 检查：video_stream（或 distributor 音频的 audio_stream）、container、video_codec、h264 pix_fmt=yuv420p、audio_codec、（音频音乐）channels、max_bytes、max_duration；未知约束记 `skipped:true` 永不算失败 | 图像文件不能拿 `verify` 验（container/codec 必失败 exit 1）；无视频流喂非 distributor 平台直接报错 exit 2 | `SOURCE` `media.py:795-868`、`cli.py:451-470`；`MEASURED` §2 |
| `loudness INPUT [--json]` | `ffmpeg -map 0:a:0 -af ebur128=peak=true -f null -`，解析 Summary：integrated_lufs / LRA / true_peak_dbfs 等 | 纯测量不断言目标；无音轨报错 exit 2 | `SOURCE` `media.py:1082-1147`；`MEASURED` §2 |
| `metadata INPUT --platform ID --title T --description D --chapters FILE --tags FILE --generated MANIFEST(repeatable) --out FILE [--overwrite]` | 校验 title/description/tags 字符数（tags 按逗号拼接总长）、章节（首章必须 00:00、严格递增、< 输入时长）、`--generated` 清单 schema；输出 `kind:media-metadata`，含 `synthetic_media` 声明与 checks；同时把 JSON 打到 stdout | 无 `--visibility/--privacy` 参数；拒绝覆盖已有 `--out`（需 `--overwrite`）；`--generated` 只做 `_manifest_output` 形状与 `synthetic` 判定 + 平台 `generation.disclosure`（**不**调用 `generated_cover` 重验封面尺寸/字节） | `SOURCE` `media.py:1149-1344`、`cli.py:491-516`；`MEASURED` §2 |
| `compose cover --background BG --title T [--subtitle S] [--template title-band|lower-third|PATH.html] --platform ID --out FILE.jpg|png [--chromium] [--json]` | 本地 Chromium headless（CSP 禁脚本/网络，host 映射 NOTFOUND）截图 → ffmpeg 归一 → 调 `generated_cover` 校验平台 cover 目标尺寸/格式/字节 → 原子写输出 + `<out>.generation.json`；**无 `--overwrite`**，存在即报错 exit 2 | 平台 cover 目标：youtube 3840x2160 jpg/png ≤52,428,800B；spotify 3000x3000 jpg/png；模板 `title-band` 参数 `title_width:0.86,title_size:0.11,min_title_size:0.05,max_lines:3`，`lower-third` `title_width:0.80,title_size:0.085,min_title_size:0.045,max_lines:3`；若背景旁有 `<bg>.generation.json` 且 sha256 匹配则继承 `synthetic:true` 并记录背景 provenance，否则 `synthetic:false` | `SOURCE` `compose.py:85-120,243-264,299-444`、`templates/covers/*.html`；`MEASURED` §2 |
| `release --source DIR --platform ID --out DIR [--artist] [--background PATH|auto] [--cover-dir DIR] [--normalize] [--recursive] [--overwrite] [--json]` | 发现音频（直接子项，`.mp3/.wav/.flac/.ogg/.m4a`，`--recursive` 含子目录，按相对路径排序）；标题取 tag 否则文件名；封面 `<cover-dir>/<slug>.jpg|jpeg|png` 否则用 `--background`（PATH 或 `auto` 生成确定性 1920x1920 lavfi gradients）compose 平台封面；逐曲调 `media.render`；写 deliverables + covers + `release.json` + `release.csv` + `SHA256SUMS` | distributor 输出 `audio/NN - Title.flac`（默认 FLAC，因 24-bit WAV 是 WAVE_FORMAT_EXTENSIBLE，Spotify WAV 规则拒绝）；wrap_video 输出 `video/NN - Title.mp4`；曲目失败不中断，final exit 1 且 report 仍写出；composing 时无 `--background` 或 `--cover-dir` 覆盖全部曲目 → 报错 exit 2；不支持平台（如 pornhub）exit 2 | `SOURCE` `release.py:123-175,222-260,329-472`、`cli.py:534-566`；`MEASURED` §2 |
| `upload {api|webbridge|agent-browser|android} ...` | 默认 dry-run（不发请求/不启浏览器）；live 必须 `--execute --yes`；`--metadata-file` 的 `synthetic_media.declared=true` 时 live 无 `--ack-disclosure` 预先拒绝 exit 3；`--ack-disclosure` 只是确认，不写平台字段 | `api` 仅 vimeo tus 与 youtube videos.insert 实现；youtube 还需 `--synthetic-media true|false`（CLI 本身要求显式，即使 metadata 已声明）；youtube `--title` 禁止 `< >` 且默认 categoryId=10、privacyStatus 默认 `private`（实测 dry-run payload）；`webbridge/agent-browser` 只有 `status/inspect/attach`，`android` 只有 `status/share`，attach/share 都停在文件输入/分享，不断言发布；spotify 音频在 api 为 `unavailable` exit 3，在 browser/android 为 `operator_required` exit 3 并给出 `media release` hint | `SOURCE` `upload.py:1-679`、`clients/common.py:1-240`；`MEASURED` §2 |
| `opentv {inspect|extract|plan|render|verify|metadata|release|export}` | 读 OpenTV 项目文件夹或 `.opentv.zip`（安全路径、不信任压缩包）；`plan/render/verify/metadata` 默认资产为 `finalVideo`，可用 `--asset` 选项目内资产；`release` 默认全部音频资产，无音频资产报错 exit 2；`export INPUT.mp4|项目|zip --out DIR|.zip` 生成可导入 OpenTV 项目（folder 会把 final.mp4 复制两份：`final.mp4` 与 `assets/videos/final.mp4`） | `opentv plan/render` 参数集**没有 `--cover`**（音频 wrap 走顶层 `media render` 或 `opentv release`）；`opentv metadata` 有 `--generated/--tags/--chapters/--asset`；`export` 仅接受 `.mp4` 最终视频；`extract` 目标非空需 `--overwrite` | `SOURCE` `opentv.py:642-775,1137-1235`、`cli.py:143-214,583-653`；`MEASURED` §2 |
| `generate image|video|models` | AMR 原生生成（唯一需要 `AMR_API_KEY` 的命令；付费，本次**未调用**） | 写出 `<asset>.generation.json`（`provider:amr`, `synthetic:true`）；`generate image --platform youtube` 会 ffmpeg scale+crop 到 3840x2160 并检查 max_bytes；详见 `docs/GENERATION.md` | `SOURCE` `generate.py:1-224`、`docs/GENERATION.md`；未实测（read-only lane） |

## 2. 本 lane 实测记录（均对既有 `out/lunar-spellcast` 文件或 `/fast/scratch/dawn/tmp` 临时输出）

### 2.1 既有 YouTube 视频：probe / plan / verify / loudness
```sh
cd /home/vgpnk/Projects/ytchan
V=out/lunar-spellcast/deliverables/youtube/video/lunar-spellcast-youtube.mp4
.venv/bin/media probe "$V" --json
# exit 0 → container=mp4, duration=347.0, size=323024579
#   video: h264 1920x1080 yuv420p avg_frame_rate=10400/347 (~29.97fps)
#   audio: aac 48000 Hz 2ch
.venv/bin/media plan "$V" --platform youtube --json
# exit 0 → action="passthrough", reasons=["codecs, pixel format, container and geometry already accepted; no clip"],
#   decisions.frame=landscape target=1920x1080 fit=contain clip=null,
#   expected={width:1920,height:1080,video_codec:h264,audio_codec:aac,duration:347.0}; warnings=[], skipped=[]
.venv/bin/media verify "$V" --platform youtube --json
# exit 0 → ok=true；7 checks 全 PASS：video_stream/container(mp4)/video_codec(h264)/pix_fmt(yuv420p)/
#   audio_codec(aac)/max_bytes(323024579<=274877906944)/max_duration(347.0<=43200)
.venv/bin/media loudness "$V" --json
# exit 0（~1.0s）→ integrated_lufs=-22.9, loudness_range_lu=22.4, true_peak_dbfs=-1.8
```
`MEASURED`。注意：现有 lunar YouTube deliverable 本身是 1080p h264/aac/mp4，因此 plan 直接 passthrough，不重编码。

### 2.2 1080p trailer 的 clip 转码/海报/verify
```sh
.venv/bin/media plan "$V" --platform youtube --clip 5:2 --poster-at 1 --json
# exit 0 → action="transcode", reasons=["clip start=5s duration=2s requires re-encode"],
#   decisions.clip={start:5,duration:2}, poster_at=1, expected.duration=2.0
.venv/bin/media render "$V" --platform youtube --clip 5:2 --poster-at 1 \
  --poster-out /fast/scratch/dawn/tmp/trailer-poster.png \
  --out /fast/scratch/dawn/tmp/trailer-2s.mp4
# exit 0（~2.32s）→ trailer-2s.mp4 1,982,310 bytes + trailer-2s.mp4.manifest.json + trailer-poster.png
#   manifest: kind=media-render, action=transcode, 11 checks 全 ok（dimensions/planned codecs/duration/
#   video_stream/container/video_codec/pix_fmt/audio_codec/max_bytes/max_duration），poster 尺寸=1920x1080
.venv/bin/media verify /fast/scratch/dawn/tmp/trailer-2s.mp4 --platform youtube --json
# exit 0 → ok=true, 7 checks 全 PASS
```
`MEASURED`。负例（均 `MEASURED`）：
- `.venv/bin/media render "$V" --platform youtube --normalize --out .../nope.mp4` → exit 2，stderr `media: error: --normalize is only supported for music deliverables`
- `.venv/bin/media render "$V" --platform youtube --poster-out .../p.png --out .../nope2.mp4` → exit 2，`media: error: --poster-out requires --poster-at`
- 输出已存在且无 `--overwrite` → exit 2（`refusing to overwrite existing ...; pass --overwrite`）`SOURCE cli/media.py:959-961`
- `.venv/bin/media verify out/lunar-spellcast/deliverables/youtube/cover/youtube-cover.jpg --platform youtube --json` → exit 1，`ok:false`（container=image2 不在 youtube accepted_containers；video_codec=mjpeg 不在列表）→ **不要用 `verify` 验封面图，封面校验在 `compose cover` 内部 `generated_cover` 完成**（`MEASURED` + `SOURCE media.py:1243-1293, compose.py:429`）
- `.venv/bin/media plan out/lunar-spellcast/assets/sfx/cue-0923-lunar-spell-cast.wav --platform youtube --json` → exit 0，`action="transcode"`, `decisions.kind="wrap"`, `reasons=["audio-only input wrapped on a still cover image","cover 3840x2160 -> landscape 1920x1080 (contain)"]`（plan 不要求已经给 `--cover`）；但 `render` 对 wrap 强制要求 `--cover`（`SOURCE media.py:1005-1006`）。

### 2.3 3840x2160 YouTube cover（精确命令已实测）
```sh
cd /home/vgpnk/Projects/ytchan
.venv/bin/media compose cover \
  --background out/lunar-spellcast/assets/images/lunar-cover-youtube.png \
  --title 'DAWN OF THE PLANET OF THE AGENTS' \
  --subtitle '2001 x Dawn of the Planet of the Apes' \
  --template title-band --platform youtube \
  --out /fast/scratch/dawn/tmp/dawn-youtube-cover.jpg --json
# exit 0（~4.1s）→ output 3840x2160, 348403 bytes, model="title-band", provider="local-compose",
#   synthetic=true（继承背景 sidecar sha256 匹配）, postprocess 含
#   "chromium screenshot 3840x2160 dpr1 template=title-band (Chromium 155.0.8059.84 Arch Linux)" 与 "ffmpeg convert jpeg"
#   旁产 dawn-youtube-cover.jpg.generation.json；probe 显示 mjpeg 3840x2160 yuvj444p
```
`MEASURED`（背景用的是已有 lunar 生成背景图作为实证替身；新片背景需先用 `media generate image --model <model> --platform youtube --prompt "..." --out <bg>.png` 生成，本次 read-only 未调用付费生成；命令形态见 `docs/GENERATION.md`）。
- `MEASURED` 重复运行同命令 → exit 2，`media: error: refusing to overwrite existing output: dawn-youtube-cover.jpg`（`compose` 无 `--overwrite`）。
- `SOURCE` 若背景旁无 `.generation.json` 或 sha256 不匹配：无旁车 → `synthetic:false`；有旁车但不匹配 → 报错（`compose.py:351-365`）。
- `SOURCE` 标题过长（在 `max_lines=3` 下缩到 `min_title_size` 仍超行）→ `title too long for template` exit 2（`compose.py:221-241`）；32 字符标题实测一次通过。

### 2.4 metadata + `--generated` sidecars（实测）
```sh
.venv/bin/media metadata "$V" --platform youtube \
  --title 'DAWN OF THE PLANET OF THE AGENTS' \
  --description 'Dawn of the Planet of the Agents.' \
  --chapters out/lunar-spellcast/assets/chapters.json \
  --tags out/lunar-spellcast/assets/tags-youtube.json \
  --generated out/lunar-spellcast/deliverables/youtube/cover/youtube-cover.jpg.generation.json \
  --generated out/lunar-spellcast/assets/images/lunar-cover-youtube.png.generation.json \
  --out /fast/scratch/dawn/tmp/dawn-youtube.metadata.json
# exit 0 → title="DAWN OF THE PLANET OF THE AGENTS"; chapters=7; tags=20;
#   checks: title 32<=100, description 33<=5000, tags 272<=500, synthetic_media ok (2 synthetic assets);
#   synthetic_media={declared:true, field:"status.containsSyntheticMedia", value:true, surface:"api",
#     assets:[cover/title-band sha256..., cover/gpt-image-2.6-flare sha256...], operator_required:null}
```
`MEASURED`。负例：无 `--overwrite` 覆盖已有输出 → exit 2；101 字符 title → exit 2 `title is 100 chars...`（实际报 `title is 101 chars; youtube title_max_chars is 100`）；未知 platform → exit 2 列出可用平台。`--chapters`/`--tags` 都是 JSON 文件路径（不是命令行内联），`--tags` 需 JSON string 数组，`--generated` 可重复。`SOURCE` 任何 `synthetic:true` 清单会触发平台 `generation.disclosure`；平台缺 disclosure 块则报错；`surface:"web"` 平台会写入 `operator_required` 提示；`surface:"api"` 平台 `operator_required:null`（`media.py:1206-1240`）。`SOURCE` metadata 不校验 `<` / `>`（`media.py:1295-1344`），但 YouTube upload API 会拒绝（实测见 §2.6）。

### 2.5 Spotify release package（实测，含 `--normalize` 实测反例澄清）
```sh
mkdir -p /fast/scratch/dawn/tmp/songs
cp out/lunar-spellcast/assets/sfx/bed-lunar-drone.wav /fast/scratch/dawn/tmp/songs/dawn-theme.wav
.venv/bin/media plan /fast/scratch/dawn/tmp/songs/dawn-theme.wav --platform spotify --json
# exit 0 → action="audio_transcode", reasons=["sample rate 48000 != spotify music.sample_rate 44100",
#   "bit depth 16 != spotify music.bit_depth 24"], decisions.kind=audio, cover/target=3000x3000,
#   sample_rate=44100, bit_depth=24, channels=2, loudness={lufs:-14,true_peak:-1,lra:11}
.venv/bin/media release --source /fast/scratch/dawn/tmp/songs --platform spotify \
  --out /fast/scratch/dawn/tmp/spotify-release --artist 'DAWN' --background auto --json
# exit 0（~2.4s）→ tracks[0] ok, deliverable="audio/01 - dawn theme.flac" (44,251,652 B) + .manifest.json,
#   covers/dawn-theme.jpg (152,414 B, 3000x3000) + .generation.json, release.csv, release.json, SHA256SUMS
#   release.csv: file,title,artist,duration_seconds,isrc,upc,explicit,language,genre
#   → audio/01 - dawn theme.flac,dawn theme,DAWN,347.000,,,false,,
(cd /fast/scratch/dawn/tmp/spotify-release && sha256sum -c SHA256SUMS)
# exit 0 → 5 个文件全 OK
.venv/bin/media release ... --out .../spotify-release-norm --artist 'DAWN' --background auto --normalize --json
# exit 0（~7.5s）→ 同样 1/1 曲目 ok；flac 54,459,331 B；manifest.normalize={lufs:-14,true_peak:-1}
.venv/bin/media loudness .../spotify-release/audio/'01 - dawn theme.flac' --json
# exit 0 → integrated_lufs=-42.5, LRA=5.3, true_peak_dbfs=-30.0（未 normalize 源）
.venv/bin/media loudness .../spotify-release-norm/audio/'01 - dawn theme.flac' --json
# exit 0 → integrated_lufs=-14.0, LRA=5.3, true_peak_dbfs=-1.5（loudnorm 生效）
.venv/bin/media verify .../spotify-release/audio/'01 - dawn theme.flac' --platform spotify --json
# exit 0 → ok=true；audio_stream/container(flac in [flac,wav])/audio_codec(flac)/channels(2)/max_bytes(skip)/max_duration(skip)
```
`MEASURED`。
- **重要纠偏**：opdomp 插件 `opdomp_pipeline` 参数描述写着“FLAC plus loudnorm fails on ffmpeg 9, so a spotify release package cannot use it”（`/home/vgpnk/.omp/plugins/node_modules/opdomp/src/tools/pipeline.ts` `normalize` 字段描述），但本机实测 ffmpeg n9.0.2 下 `release --platform spotify --normalize` 与 `render ... --platform spotify --normalize --out x.flac` 均 **exit 0** 且输出经 `media loudness` 实测 -14.0 LUFS / -1.5 dBFS。生产上可放心用 `--normalize`，但应在交付前 `media loudness` 复测（单遍 loudnorm 不等同目标精确达标）。
- `SOURCE` distributor 选 FLAC 而非 WAV：FFmpeg 写 24-bit WAV 为 `WAVE_FORMAT_EXTENSIBLE`，Spotify WAV 规则拒绝（`platforms/spotify.json` music.notes；`release.py:8-13`）；plan 的 `audio_transcode` 把 48k/16-bit 转 44.1k/24-bit FLAC（`media.py:711-737`）。
- `SOURCE` release 不读取 generation sidecar，`release.json` 无 `synthetic_media` 字段（`release.py:412-451`）；Spotify profile 的 `generation.disclosure.surface="none"`，AI 披露只能通过发行商的 AI credits 流程（`platforms/spotify.json` generation.disclosure.notes）。
- `MEASURED` 负例：`release --source .../songs --platform pornhub --out ...` → exit 2 `pornhub does not accept music deliverables`；`plan "$V" --platform spotify --json` → exit 2 `spotify accepts audio deliverables, not video`；`verify "$V" --platform spotify --json` → exit 1（container/audio_codec 失败）。
- `MEASURED` 另一路径：`opentv release` 对无音频资产的 OpenTV 项目 → exit 2 `no audio assets found in OpenTV project dawn-opentv; pass --asset NAME ...`。

### 2.6 Upload dry-run 与披露门（实测）
```sh
M=out/lunar-spellcast/deliverables/youtube/metadata/youtube.metadata.json
V=out/lunar-spellcast/deliverables/youtube/video/lunar-spellcast-youtube.mp4
YOUTUBE_ACCESS_TOKEN=dummy .venv/bin/media upload api --platform youtube --file "$V" \
  --title 'DAWN OF THE PLANET OF THE AGENTS' --metadata-file "$M" --synthetic-media true --check-status
# exit 0 → success=true, code="dry_run", message="no request sent; rerun with --execute --yes to upload;
#   add --ack-disclosure to acknowledge the synthetic-media operator step";
#   metadata={snippet:{title:..., categoryId:"10"}, status:{privacyStatus:"private",
#   selfDeclaredMadeForKids:false, containsSyntheticMedia:true}};
#   request={POST https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status,
#   chunk_bytes:8388608, Authorization "Bearer <from $YOUTUBE_ACCESS_TOKEN>"};
#   synthetic_media={declared:true, platform:"youtube", field:"status.containsSyntheticMedia", value:true,
#   surface:"api", acknowledged:false, evidence:"operator_required", operator_step:"In YouTube Studio, open
#   Attributes and set 'AI use' to 'Yes'..."}
env -u YOUTUBE_ACCESS_TOKEN .venv/bin/media upload api --platform youtube --file "$V" --title DAWN --synthetic-media true
# exit 3 → code="unavailable", token_env_present=false（token 检查先于 dry-run → 无 token 得不到 dry_run）
YOUTUBE_ACCESS_TOKEN=dummy .venv/bin/media upload api --platform youtube --file "$V" --title DAWN \
  --metadata-file "$M" --synthetic-media true --execute --yes
# exit 3 → code="disclosure_unacknowledged"（在 handler/网络之前拒绝，无请求发出）
YOUTUBE_ACCESS_TOKEN=dummy .venv/bin/media upload api --platform youtube --file "$V" --title DAWN --metadata-file "$M"
# exit 3 → code="disclosure_unacknowledged"：YouTube 要求显式 --synthetic-media，CLI 自身不会从 metadata 自动补
YOUTUBE_ACCESS_TOKEN=dummy .venv/bin/media upload api --platform youtube --file "$V" --title 'A < B > C' --synthetic-media true
# exit 2 → code="invalid_arguments", "title must not contain '<' or '>'"
env -u VIMEO_ACCESS_TOKEN .venv/bin/media upload api --platform vimeo --file "$V" --title DAWN --privacy unlisted
# exit 0（无 token 也允许 dry-run）→ code="dry_run"; requests=[GET /oauth/verify, POST /me/videos, PATCH {upload.upload_link}, HEAD {upload.upload_link}]
.venv/bin/media upload api --platform spotify --file "$V" --title DAWN
# exit 3 → code="unavailable"（distributor-only，提示 media release）
.venv/bin/media upload webbridge attach --platform youtube --file "$V" --metadata-file "$M"
# exit 0 → code="dry_run", entry_url="https://studio.youtube.com/", steps=[find_tab或navigate, snapshot+probe, upload(...)],
#   handoff_required="operator reviews ... never clicks publish and does not assert publication",
#   synthetic_media 完整回显 + 提示 add --ack-disclosure
.venv/bin/media upload api --platform youtube --file out/lunar-spellcast/assets/sfx/cue-0923-lunar-spell-cast.wav --title x --kind audio
# exit 2 → "youtube has no audio-only upload input; publish audio as a video wrapped on a still cover"
.venv/bin/media upload webbridge attach --platform spotify --file <flac>
# exit 3 → code="operator_required"（distributor-only，release_hint="media release --source DIR --platform spotify --out DIR"）
```
`MEASURED`。另外 `SOURCE upload.py:324-344`：`--metadata-file` 若声明 `synthetic_media` 且 `--execute` 无 `--ack-disclosure` → 拒绝 exit 3；`--ack-disclosure` 只记录 acknowledgement 并附 `operator_step`，不写平台字段。

### 2.7 OpenTV 实测（用 scratch 导出的临时项目）
```sh
.venv/bin/media opentv export /fast/scratch/dawn/tmp/trailer-2s.mp4 \
  --out /fast/scratch/dawn/tmp/dawn-opentv --name 'DAWN OF THE PLANET OF THE AGENTS' \
  --project-id dawn-of-the-agents --kind video --json
# exit 0 → format=folder, project={id:dawn-of-the-agents, name:..., kind:video, aspectRatio:"16:9", schemaVersion:1},
#   files=[assets-index.json, assets/videos/final.mp4, canvases/canvas-1.canvas.json, final.mp4, project.json]
.venv/bin/media opentv inspect /fast/scratch/dawn/tmp/dawn-opentv --json   # exit 0; finalVideo=assets/videos/final.mp4; outputVideos 2 项
.venv/bin/media opentv plan    ... --platform youtube --json               # exit 0; passthrough (1920x1080 h264/aac)
.venv/bin/media opentv verify  ... --platform youtube --json               # exit 0; ok=true 7 checks
.venv/bin/media opentv metadata ... --platform youtube --title 'DAWN OF THE PLANET OF THE AGENTS' \
  --generated /fast/scratch/dawn/tmp/dawn-youtube-cover.jpg.generation.json \
  --out /fast/scratch/dawn/tmp/opentv-metadata.json                       # exit 0; synthetic_media declared
.venv/bin/media opentv render ... --platform vimeo --out .../opentv-render.mp4 --json
# exit 0 → passthrough, render manifest 写出 opentv-render.mp4.manifest.json
.venv/bin/media opentv release ... --platform spotify --out .../opentv-release
# exit 2 → no audio assets found ...（项目仅视频资产）
.venv/bin/media opentv export .../trailer-2s.mp4 --out .../dawn-opentv.opentv.zip --name DAWN --json
# exit 0 → format=zip；随后 opentv inspect 该 zip exit 0 → source.type=zip, finalVideo=assets/videos/final.mp4
```
`MEASURED`。`SOURCE` `opentv plan/render` 帮助无 `--cover` 参数（`cli.py:163-177,216-225`）；`opentv metadata` 默认最后视频，`opentv release` 默认所有音频资产且同名 basename 冲突报错（`opentv.py:732-775`）；`opentv export` 输入最终视频必须是 `.mp4`（`opentv.py:1173-1182`）；folder 输出实测同时存在 `final.mp4` 与 `assets/videos/final.mp4`，各 1,982,310 bytes（同源复制，`MEASURED` `find` 输出）。

## 3. `opdomp_pipeline` 桥接步骤参数 ↔ CLI 精确映射（实测 + 源码）

`SOURCE` 工具位置：`/home/vgpnk/.omp/plugins/node_modules/opdomp/src/tools/pipeline.ts:487-714`（schema + execute 分支）；argv 构造在 `src/pipeline/index.ts:421-915`。`SOURCE` 路径必须在 workspace 内（`resolveWorkspacePath`，`src/tools/pipeline.ts:497-503`），结果上限 64 KiB 截断（`src/tools/pipeline.ts:60`）；环境变量只继承 allowlist（`PATH/HOME/TMPDIR/...`），只有 api upload 额外注入所选平台的 token env（`src/pipeline/index.ts:110-117,307-320`）；media 解析顺序 `mediaBin` 设置 → PATH `media` → `/home/vgpnk/Projects/ytchan/.venv/bin/media` → `uv run --project /home/vgpnk/Projects/ytchan media`（`src/pipeline/index.ts:212,263-281`）。

| `step` | 必填参数 | 可选参数（工具名 → CLI flag） | 生成的 CLI argv（相对路径会先解析为绝对路径；metadata 的 title/description 用 `--flag=value` 形式，防 `-` 开头值被 argparse 误判） | 审批档位 (`tools/pipeline.ts:104-124`) |
|---|---|---|---|---|
| `probe` | `file` | `timeoutMs` | `<media> probe <abs file> --json` | read |
| `plan` | `file`, `platform` | `cover, frame, fit, clip, posterAt` | `<media> plan <file> --platform <p> [--cover <abs>] [--frame <...>] [--fit <...>] [--clip START:DUR] [--poster-at N] --json` | read |
| `render` | `file`, `platform`, `out` | `cover, frame, fit, clip, posterAt, posterOut, normalize, overwrite` | `<media> render <file> --platform <p> --out <abs> <geometry flags...> [--poster-out <abs>] [--normalize] [--overwrite]` | write |
| `verify` | `file`, `platform` | — | `<media> verify <file> --platform <p> --json` | read |
| `loudness` | `file` | — | `<media> loudness <file> --json` | read |
| `metadata` | `file`, `platform`, `title` | `generated[]`（→ 重复 `--generated <abs>`；默认 `[]`）, `out`（默认 `${file}.metadata.json`）, `description`, `keywords[]`（写临时 `tags.json` → `--tags`）, `chapters[{time,title}]`（写临时 `chapters.json` → `--chapters`）, `overwrite`；`visibility` **任何值都会本地拒绝 exit 2**（`pipeline/index.ts:518-527`：`media metadata does not accept visibility; configure privacy on the upload transport`） | `<media> metadata <file> --platform <p> --title=<T> [--description=<D>] [--generated <abs>]... --out <abs> [--overwrite] [--tags <tmp>/tags.json] [--chapters <tmp>/chapters.json]` | write |
| `release` | `source`, `platform`, `out` | `artist, background`（`"auto"` 原样传，否则解析 workspace 路径）, `coverDir, normalize, recursive, overwrite` | `<media> release --source <abs dir> --platform <p> --out <abs dir> [--artist=<A>] [--background <abs|auto>] [--cover-dir <abs>] [--normalize] [--recursive] [--overwrite] --json` | write |
| `opentv` | `opentvAction` ∈ inspect/extract/plan/render/verify/metadata/release/export；`source`（project 路径或 export 的 MP4 输入） | 按 action 白名单（`pipeline/index.ts:542-581`）：plan/render 用 `platform, asset, frame, fit, clip, posterAt, out, posterOut, overwrite`；verify 用 `platform, asset`；metadata 用 `platform, asset, title, description, generated, keywords, chapters, out, overwrite`；release 用 `platform, out, asset, artist, background, coverDir, normalize, recursive, overwrite`；export 用 `out, name, description, projectId, kind, aspectRatio, asset, overwrite`；inspect/extract 用 `out, overwrite` | e.g. `<media> opentv metadata <source> --platform <p> [--asset <rel>] --title=<T> [--description=<D>] [--generated <abs>]... --out <abs> [--overwrite] [--tags ...] [--chapters ...] --json`；`<media> opentv export <source> --out <abs> [--name=<...>] [--description=<...>] [--project-id=<...>] [--kind <...>] [--aspect-ratio <...>] [--asset=<...>] [--overwrite] --json` | inspect/plan/verify=read；其余 write；**永不 upload**；`execute/ackDisclosure/non-webbridge transport` 直接拒绝 exit 2（`tools/pipeline.ts:151-163`） |
| `upload` | `file`, `metadataFile`（transfer 类必填，`pipeline/index.ts:828-830`）；`platform`（由 schema/step 给定，非空字符串检查在 facade）；api 还需 `title` | `transport` 默认 `webbridge`；`uploadAction` 默认浏览器 `attach`/android `share`/api 无；`entryUrl, selector, session, daemonUrl, package, anyApp, device, kind(auto|video|audio), ackDisclosure, execute, syntheticMedia, privacy, description, categoryId, tokenEnv, checkStatus, uploadAction, timeoutMs`。surface-only 参数跨 surface 直接 exit 2 本地拒绝（如 `syntheticMedia` 只允许 `api`，`pipeline/index.ts:726-744,810-818`）；metadata 文件 `synthetic_media.declared=true` 时自动补 `--synthetic-media true`，显式 `false` 冲突拒绝 exit 2（`pipeline/index.ts:768-777,865-873`）；`execute:true` 且 `ackDisclosure!==true` → 本地 `exit 3 disclosure_unacknowledged`（`tools/pipeline.ts:651-653`；`pipeline/index.ts:874-877`） | e.g. `<media> upload webbridge attach --platform youtube --file <abs> --metadata-file <abs> [--ack-disclosure] [--kind ...]`；`<media> upload api --platform youtube --file <abs> --metadata-file <abs> --title=<T> [--description=<D>] [--privacy ...] [--synthetic-media true] [--category-id ...] [--check-status] [--kind ...]`；仅 live 才追加 `--execute --yes` | live upload=强制 prompt（即使 yolo）；dry-run upload 及其他全部=write（`tools/pipeline.ts:109-124`） |

### 3.1 桥接实测输出
- `opdomp_pipeline probe` 对 `out/lunar-spellcast/deliverables/youtube/video/lunar-spellcast-youtube.mp4` → exitCode 0，argv `["/home/vgpnk/Projects/ytchan/.venv/bin/media","probe","/home/vgpnk/Projects/ytchan/out/...","--json"]`，JSON 与直接 CLI 相同。`MEASURED`
- `opdomp_pipeline plan`（platform=youtube）→ exitCode 0，argv 多 `--platform youtube`，结果 `action: passthrough`。`MEASURED`
- `opdomp_pipeline verify`（platform=youtube）→ exitCode 0，argv `verify ... --platform youtube --json`，`ok:true`。`MEASURED`
- `opdomp_pipeline loudness` → exitCode 0，argv `loudness ... --json`，`integrated_lufs:-22.9`。`MEASURED`
- `opdomp_pipeline upload`（platform=youtube, transport=webbridge, uploadAction=attach, file, metadataFile，不带 execute）→ exitCode 0，code `dry_run`，argv `media upload webbridge attach --platform youtube --file <abs> --metadata-file <abs>`（未传 `--ack-disclosure`），结果含 `kind_source:"probe"`、`handoffRequired`、`synthetic_media`。`MEASURED`
- 同一上传参数多传 `syntheticMedia:true`（webbridge）→ exitCode 2，code `invalid_arguments`，argv `[]`，`syntheticMedia (--synthetic-media) applies to the api upload surface only, not webbridge`。`MEASURED`
- `opdomp_pipeline upload`（platform=youtube, transport=api, file, metadataFile, title, syntheticMedia:true，无 execute）→ exitCode 3，code `unavailable`，argv 实际生成 `media upload api --platform youtube --file <abs> --metadata-file <abs> --title=DAWN OF THE PLANET OF THE AGENTS --synthetic-media true`；原因 `environment variable YOUTUBE_ACCESS_TOKEN is not set; nothing was sent`（插件进程 env 中没有 token；`MEASURED`）。
- `opdomp_pipeline upload`（execute:true 且 ackDisclosure 未设）在 host 直接触发审批拒绝：`Tool "opdomp_pipeline" requires approval but no interactive UI available`（未 spawn CLI，未发任何请求；`MEASURED`）。这与源码“live upload 强制 prompt”一致。
- `SOURCE` `pipeline/index.ts:486-510`: metadata 的 `--keywords`/`--chapters` 写到 `mkdtemp(join(tmpdir(),"opdomp-media-"))` 下 `mode:0o600` 的临时 JSON，运行完 finally 删除；不要对这两个临时路径做持久化假设。
- `SOURCE` `pipeline/index.ts:520-527`: `visibility` 在 `opdomp_pipeline` 任何 step（包括 metadata）传入即本地拒绝 exit 2，不会传 CLI；隐私参数走 `upload` 的 `privacy`。

## 4. 生产命令序列（The Dawn of the Planet of the Agents）

以下把 `REPO=/home/vgpnk/Projects/ytchan`、`MEDIA=$REPO/.venv/bin/media`、`OUT=$REPO/out/dawn`（`out/` 在 `.gitignore`，本次未写入 repo，全部实测在 `/fast/scratch/dawn/tmp` 完成）。未执行 `generate`（付费）与任何 live upload。

### 4.1 3840x2160 YouTube cover（从生成背景合成标题）
```sh
# 0) 生成背景（付费，需 AMR_API_KEY；本次未跑；模型从 opdomp_models 选可用 image 模型）
$MEDIA generate image --model <image-model-id> --platform youtube \
  --prompt "<cinematic Dawn of the Planet of the Agents background, no text>" \
  --out "$OUT/assets/dawn-bg-youtube.png"
# → dawn-bg-youtube.png + dawn-bg-youtube.png.generation.json (synthetic:true, 3840x2160)

# 1) 合成 3840x2160 标题封面（本地 Chromium+ffmpeg，实测 exit 0）
$MEDIA compose cover \
  --background "$OUT/assets/dawn-bg-youtube.png" \
  --title 'DAWN OF THE PLANET OF THE AGENTS' \
  --subtitle 'A 2001 x Planet of the Apes Odyssey' \
  --template title-band --platform youtube \
  --out "$OUT/deliverables/youtube/cover/dawn-cover.jpg" --json
# → dawn-cover.jpg (3840x2160, jpg, ≤50MiB 由 generated_cover 校验) + dawn-cover.jpg.generation.json
# 注意：无 --overwrite；已存在则删/换路径后再跑，否则 exit 2
```
`MEASURED`（用现有 3840x2160 背景实测 exit 0、3840x2160、348403B、Chromium 155 sidecar；标题 32 chars 契合 `title-band` 3 行上限）。

### 4.2 1080p trailer：plan → render → verify
```sh
# 源可用生成 clip（$MEDIA generate video ... --platform youtube --duration N --out raw.mp4，付费未跑）
# 或已有原片；下面以 1920x1080 h264/aac 源为例
$MEDIA plan "$SRC" --platform youtube --json
$MEDIA render "$SRC" --platform youtube \
  --frame landscape --fit contain \
  --clip 0:90 --poster-at 5 --poster-out "$OUT/deliverables/youtube/trailer-poster.png" \
  --overwrite \
  --out "$OUT/deliverables/youtube/trailer-1080p.mp4"
# → trailer-1080p.mp4 + trailer-1080p.mp4.manifest.json + trailer-poster.png（全过校验才会落盘）
$MEDIA verify "$OUT/deliverables/youtube/trailer-1080p.mp4" --platform youtube --json
# → exit 0 需 ok=true；另外建议 ffmpeg -v error -i ... -f null - 做全量解码
```
`MEASURED`（等价 2s clip 实测：plan exit 0 transcode；render exit 0 2.32s；verify exit 0；manifest 11 checks 全 ok）。转码参数固定 CRF 20 / medium / libx264 yuv420p tv range / AAC 192k 48kHz / faststart；YouTube profile 最高档 1920x1080（要 4K 输出无现成 profile，需新 profile 或另议）。

### 4.3 metadata（挂 `--generated` sidecars）
```sh
$MEDIA metadata "$OUT/deliverables/youtube/trailer-1080p.mp4" --platform youtube \
  --title 'DAWN OF THE PLANET OF THE AGENTS' \
  --description '...' \
  --chapters "$OUT/assets/chapters.json" \
  --tags "$OUT/assets/tags-youtube.json" \
  --generated "$OUT/deliverables/youtube/cover/dawn-cover.jpg.generation.json" \
  --generated "$OUT/assets/dawn-bg-youtube.png.generation.json" \
  --out "$OUT/deliverables/youtube/dawn.metadata.json" --overwrite
```
`MEASURED` exit 0；校验 `title<=100`、`description<=5000`、`tags` 逗号拼接 `<=500`、章节首 00:00 严格递增且 `<` 输入时长、整体产出 `synthetic_media` 声明（youtube `status.containsSyntheticMedia=true`）。注意：metadata 自身不校验 `<>`，但 YouTube API upload 会拒绝（实测 exit 2）；不要在标题/描述里用 `< >`。

### 4.4 Spotify release package（从生成音乐）
```sh
# 生成音乐（付费未跑；输出放 $OUT/music/*.wav|flac，若有 sidecar 一并留档）
# $MEDIA generate ... / 或 opdomp_audio -> $OUT/music/dawn-theme.wav
$MEDIA release --source "$OUT/music" --platform spotify \
  --out "$OUT/release/spotify-dawn" --artist 'DAWN' \
  --background auto --normalize --json
# → audio/NN - <Title>.flac (+ .manifest.json), covers/<slug>.jpg (+ .generation.json, 3000x3000),
#   release.csv, release.json, SHA256SUMS
(cd "$OUT/release/spotify-dawn" && sha256sum -c SHA256SUMS)
$MEDIA verify "$OUT/release/spotify-dawn/audio/NN - <Title>.flac" --platform spotify --json
$MEDIA loudness "$OUT/release/spotify-dawn/audio/NN - <Title>.flac" --json
```
`MEASURED` exit 0（无/有 `--normalize` 均 exit 0；loudness 从 -42.5 → -14.0 LUFS, TP -30.0 → -1.5 dBFS；SHA256SUMS 5/5 OK）。若要真实生成封面背景，可把 `--background auto` 换成 `--background <bg.png>` 或 `--cover-dir <dir>`（`<slug>.jpg|png` 优先）。Spotify 交付只是发行商包，`media upload` 不会上传 Spotify 音频（实测 api exit 3 / browser exit 3）。

### 4.5 OpenTV 与上传 dry-run 对应命令
```sh
# OpenTV：从 MP4 导出项目（folder 或 .opentv.zip）
$MEDIA opentv export "$SRC" --out "$OUT/opentv/dawn.opentv.zip" \
  --name 'DAWN OF THE PLANET OF THE AGENTS' --project-id dawn-of-the-planet-of-the-agents --kind video --json
$MEDIA opentv inspect "$OUT/opentv/dawn.opentv.zip" --json
$MEDIA opentv plan "$OUT/opentv/dawn.opentv.zip" --platform youtube --json
$MEDIA opentv render "$OUT/opentv/dawn.opentv.zip" --platform youtube --out "$OUT/deliverables/youtube/dawn-1080p.mp4" --json
$MEDIA opentv verify "$OUT/opentv/dawn.opentv.zip" --platform youtube --json
$MEDIA opentv metadata "$OUT/opentv/dawn.opentv.zip" --platform youtube --title 'DAWN OF THE PLANET OF THE AGENTS' --generated <cover.jpg.generation.json> --out "$OUT/.../dawn.metadata.json" --json
$MEDIA opentv release "$OUT/opentv/dawn.opentv.zip" --platform spotify --out "$OUT/release/opentv" --artist 'DAWN' --background auto --json
# 上传 dry-run（不执行）
$MEDIA upload api --platform youtube --file "$OUT/deliverables/youtube/trailer-1080p.mp4" \
  --title 'DAWN OF THE PLANET OF THE AGENTS' --metadata-file "$OUT/.../dawn.metadata.json" \
  --synthetic-media true --check-status
$MEDIA upload webbridge attach --platform youtube --file "$OUT/deliverables/youtube/trailer-1080p.mp4" \
  --metadata-file "$OUT/.../dawn.metadata.json"
```
`MEASURED`（OpenTV 全链路与 upload dry-run 均实测模式一致）。live 上传前需自行设 `YOUTUBE_ACCESS_TOKEN` / 在浏览器会话完成，且 `--execute --yes` + `--ack-disclosure` + 平台 UI 的 synthetic 披露操作。

## 5. 关键 gotchas / 拒绝行为速查

1. `MEASURED` `media verify` 只面向平台视频/音频交付；封面图片 `verify` 必 exit 1（image2/mjpeg 不在 youtube accepted list）。封面尺寸/字节校验只在 `compose cover` 的 `generated_cover`（`compose.py:429`）；`metadata --generated` 不复查封面规格（`media.py:1295-1344`，[INFERENCE] 若需尺寸合规必须依赖 compose/generated_cover 的检查或手工核验）。
2. `MEASURED` `compose cover` 无覆盖开关，输出或 sidecar 存在即 exit 2；生产脚本应先删旧产物或使用新文件名。
3. `MEASURED` `metadata` / `render` 均拒绝覆盖已有 `--out`（需 `--overwrite`，exit 2）；`render` 失败不写 manifest 也不留交付物（临时文件清理，`media.py:1020-1074`）；`--out` 扩展名必须属于平台可渲染容器（youtube mp4/mov；spotify flac/wav）。
4. `MEASURED` `--normalize` 只允许音乐交付（视频/wrap? wrap 允许 normalize，见 `media.py:744-757`；纯视频输入 exit 2）；`--poster-out` 必须 `--poster-at`（exit 2）；`--poster-at` 必须 `<` 输出时长（plan 阶段 exit 2）。
5. `MEASURED` YouTube API 上传 CLI 要求显式 `--synthetic-media true|false`（即使 `--metadata-file` 已声明）；opdomp bridge 会从 metadata 自动补 `true`，但 CLI 直调不会。标题/描述禁 `< >`（upload exit 2）；默认 privacyStatus 实测为 `private`（`upload.py` `clients/youtube.py` 默认；生产要显式 `--privacy public|unlisted|private`）。
6. `MEASURED` YouTube API dry-run 需 token env 存在（设占位值可 dry-run；无 token 返回 `unavailable` exit 3）；vimeo api dry-run 无 token 也 exit 0。`--execute` 无 `--ack-disclosure` 或 `--ack-disclosure` 未与 `--execute --yes` 配套时，前者 exit 3 `disclosure_unacknowledged`，后者 `require_confirmation` exit 2 `invalid_arguments`。
7. `MEASURED` `upload webbridge/agent-browser attach` dry-run exit 0 但只生成计划，不发文件；`status` 只读；`--execute/--yes` 只允许 `attach`（其他 action 传则 exit 2，`upload.py:480-487`）。`upload api --platform spotify` exit 3 unavailable；`webbridge spotify --kind audio` exit 3 operator_required；`youtube --kind audio` exit 2 并给 wrap 提示。
8. `MEASURED` Spotify release 在 ffmpeg n9.0.2 下 `--normalize` + FLAC **可以成功**（与 opdomp 插件参数描述“FLAC plus loudnorm fails on ffmpeg 9”矛盾）；实测 -14.0 LUFS / -1.5 dBFS；单遍 loudnorm 不是精确认证，交付前仍 `media loudness` 复测。
9. `MEASURED` release 源 48kHz/16-bit WAV → spotify 44.1kHz/24-bit FLAC（plan reason sample_rate/bit_depth 不匹配）；`release.csv` 的 title 取 tag 否则文件名（`dawn-theme.wav` → `"dawn theme"`，slug `dawn-theme`）；ISRC/UPC 取 tags 且校验失败会清空（`SOURCE release.py:262-283`）。
10. `MEASURED` release 不会消费 generation sidecar、`release.json` 无 `synthetic_media`；Spotify profile 无平台披露字段（surface none），披露依赖发行商 AI credits。
11. `MEASURED` 桥接 `syntheticMedia` 只允许 `transport=api`；传 webbridge 直接 exit 2 本地拒绝。桥接 upload metadataFile 声明了 `synthetic_media.declared=true` 且显式 `syntheticMedia:false` 会本地 exit 2（`SOURCE pipeline/index.ts:865-873`）；`metadata` step 的 `visibility` 任何传入都 exit 2；`execute:true` 需宿主交互审批（无人机界面直接被 host 拒绝）。
12. `SOURCE` 桥接路径必须落在 workspace 内（`resolveWorkspacePath`），所以跨目录生产交付（如 `/fast/scratch`）必须直调 `.venv/bin/media` 或把文件放 workspace/`out/` 下；桥接子进程 env 仅 allowlist，不继承通用 secret（只对 api upload 注入平台 token env）。
13. `MEASURED` `opentv release` 只认项目内音频资产（无音频 exit 2）；`opentv plan/render` 无 `--cover`（wrap 音频需顶层 `media render` 或 `opentv release`）；`opentv export` 源必须是最终 `.mp4`（不支持 mov），folder 导出会把 final video 复制两份。
14. `MEASURED` 未知 platform 报错 exit 2 并列出 `pornhub, spotify, tiktok, vimeo, x, youtube`；`plan`/`verify` 对音频/视频/平台角色不匹配会在进入计算前 exit 2 或 verify exit 1（如 spotify 视频 verify exit 1）。

## 6. 未验证 / 剩余未知

- 未执行任何付费 AMR 生成（`media generate` / `opdomp_image|video|audio` 均未调用）；cover 合成使用既有 lunar 背景图实测，trailer 使用既有 lunar 视频 clip 实测；真实新片素材需生成后按 §4 命令重放。
- 未做 live upload（按 read-only 规则）；YouTube API 真实传输/processing/隐私、Vimeo tus 真实分块、WebBridge/agent-browser/Android 真机 attach 均未验证；只验证 dry-run JSON 与本地门禁/审批拒绝。
- OpenTV 测试项目是由 `opentv export` 从 2s MP4 生成的最小 1-canvas 项目；未验证真实多 canvas/多资产或含音频 OpenTV 项目的 `opentv release`（只验证了无音频拒绝 exit 2）。
- `metadata --generated` 是否应额外校验封面尺寸目前代码未做（只有 compose 内部 `generated_cover` 做），生产上若直接手工传 sidecar 需另行校验（[INFERENCE] 风险）。
- 未测 4K 输出 profile（当前 `platforms/*.json` 无 3840x2160 视频 profile；YouTube cover 是 4K，但视频交付 profile 最高 1920x1080）。
- opdomp 插件 `normalize` 参数描述与实测 ffmpeg 9 FLAC+loudnorm 冲突：本机实测通过，未在其他 ffmpeg 构建/长音频/异常输入上复测（[INFERENCE] 可能源于旧版本 ffmpeg 或特定 filter graph 组合）。
