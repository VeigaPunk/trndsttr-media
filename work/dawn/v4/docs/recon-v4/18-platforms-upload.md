# r18 — 平台 profile、上传表面与 180h/4K 交付审计（DAWN v4 recon）

日期：2026-12-18。范围：`platforms/*.json`（6 个）、`media upload` 四表面、OpenTV export、metadata/disclosure、WebBridge/agent-browser/ADB/API token 门禁；只做只读/ dry-run 探测，无付费调用、无 live upload、无 repo/out/work 修改。临时探针仅在 `/fast/scratch/dawn-v4/tmp/platforms-upload/`（26,294 B）。标签：MEASURED / SOURCE / INFERENCE。

## 0. 结论（findings first）

1. **当前没有任何一面能直接发布，全部被 operator-gate。** MEASURED：`YOUTUBE_ACCESS_TOKEN`、`VIMEO_ACCESS_TOKEN` 等上传 token 环境变量均未设置；Kimi WebBridge daemon 进程不存在（127.0.0.1:10086 connection refused）；agent-browser 0.38.2 可用但隔离会话未登录；ADB 无设备；`andypip`、`xurl` 未安装。当前只有 dry-run（exit 0）或 stop gate（exit 3）。
2. **存在已实证的 live 发布路径，全部是 operator 在真实 Chrome 中用 WebBridge 直驱完成**（2026-12-12 OST：Vimeo 21/21、X 21/21、TikTok 20/21 校验通过；YouTube 0/21 因 “Daily upload limit reached”；2026-12-17 lunar：YouTube/Vimeo/TikTok/X 均公开可见且匿名直链验证；Pornhub `operator_required`；Spotify `operator_required`）。`media upload webbridge/agent-browser/android` 本身只 attach/share，**从不点击 Publish**（SOURCE: `upload.py`、`docs/FALLBACKS.md`、`evidence/lunar-publish-*.json`）。
3. **平台 JSON 仍停留在“1080p 渲染 profile”，没有 4K profile/target**：`profiles` 只有 1920×1080/1080×1920/1080×1080。MEASURED：对 3840×2160 探针执行 `media plan --platform youtube|vimeo|pornhub` → `action=transcode`、目标 1920×1080；tiktok/x → 目标 1080×1920。`media verify` 不检查分辨率（4K 探针 `ok:true`），`media upload api/webbridge` 上传 4K 文件也不在本地拒绝尺寸；**4K 交付必须外部 upscale/编码，不能走 `media plan/render`（会降回 1080p）**。AMR 视频模型原生上限 1080p（SOURCE: bible §9.2、180H addendum §4.1），4K 只能后期 upscale 且不得宣称 native 4K。
4. **OpenTV 只适合 trailer 级本地归档，不能装 12h/24h 影片或高码率 4K**：MEASURED `MAX_IMPORT_ARCHIVE_BYTES=512 MiB`、解包上限 4 GiB/50,000 项；export 固定写两份相同视频（`final.mp4` + `assets/videos/final.mp4`），当前 v3 trailer zip = 383,428,733 B（已是 512 MiB 的 73%）。另 MEASURED 4K 探针 export 后 `editorTimeline.resolution` 仍硬编码 `"1080p"`（宽高 3840×2160 正确，但 timeline 标签错误）。OpenTV **从不 upload**，是本地交接格式。
5. **12h/clip 分段是唯一的 180h 可行性骨架**（15 Ages × 12 episodes × 60 min = 180 集 = 648,000 s）：YouTube 15×12h（恰卡 43,200 s 上限）；Vimeo 7×24h+1×12h；X Premium 30×6h；TikTok API 1,080×10min；Pornhub 未纳入且当前账号无资格；Spotify 15 卷×144 cues 仅 distributor；OpenTV 不可用。
6. **已发现 profile/CLI/文档漂移**（不修 repo，仅记录）：TikTok/X/YouTube 的 disclosure UI 位置与实际 live 观测不一致（见 §5）；`docs/VERIFICATION.md` 顶部仍称“只有两条 2026-12-09 YouTube live uploads”，与后文/证据里的 OST 21×3 平台与 lunar 4 平台公开矛盾；TikTok top-level `max_duration_seconds=600` 只代表 API，web/app surface 不参与 `media verify`；X top-level `max_bytes/max_duration=null`，verify 跳过，CLI 不拦截 512MB/20min default 限制；Pornhub `min 11MB` 未编码，小于 11MB 也会 verify ok。

## 1. 本次非变更探测（MEASURED）

环境与门禁：
```text
curl -sS --max-time 2 http://127.0.0.1:10086/status
  → curl: (7) Failed to connect to 127.0.0.1:10086 (exit 7)
~/.kimi-webbridge/bin/kimi-webbridge 存在；daemon.pid=307565 无对应进程；daemon.log 末行 2026-12-18 01:43:00 [ws] extension disconnected
media upload webbridge status --platform youtube --json → exit 3, unavailable, "WebBridge daemon unreachable: [Errno 111] Connection refused", hint "~/.kimi-webbridge/bin/kimi-webbridge start"
env 检查（只查名字，不打印值）：YOUTUBE_ACCESS_TOKEN=UNSET, VIMEO_ACCESS_TOKEN=UNSET, X_ACCESS_TOKEN=UNSET, X_USER_TOKEN=UNSET, TIKTOK_ACCESS_TOKEN=UNSET, SPOTIFY_ACCESS_TOKEN=UNSET, PORNHUB_TOKEN=UNSET
which media agent-browser adb andypip xurl：agent-browser=/run/user/1000/fnm_multishells/.../bin/agent-browser；adb=/usr/bin/adb；andypip/xurl 不在 PATH；/usr/bin/chromium 存在；node v24.23.0 (fnm)
adb devices → List of devices attached（空）；media upload android status --json → exit 3, operator_required, "no ready device", andypip.available=false
```
上传 CLI 与 dry-run：
```text
media upload agent-browser status --platform youtube|vimeo|tiktok|x --json
  → 4/4 exit 0 ready, version "agent-browser 0.38.2"；youtube entry_read.first_line "# Faça login"（未登录）；vimeo "# Upload your videos to Vimeo"；tiktok/x 0 chars（JS 页）
media upload api --platform vimeo --file .../dawn-trailer-v3-vimeo.mp4 --title test --metadata-file ...vimeo.metadata.json --ack-disclosure --json
  → exit 0 dry_run; token_env=VIMEO_ACCESS_TOKEN; token_env_present=false; file 191,812,834 B
media upload api --platform youtube --file .../dawn-trailer-v3-1080p.mp4 --title "DAWN test" --metadata-file ...youtube.metadata.json --synthetic-media true --ack-disclosure --privacy private --json
  → exit 3 unavailable; "environment variable YOUTUBE_ACCESS_TOKEN is not set; nothing was sent"; token_env_present=false
media upload webbridge attach --platform tiktok --file .../dawn-trailer-v3-1080x1920.mp4 --metadata-file ...tiktok.metadata.json --ack-disclosure --json
  → exit 0 dry_run（不联系 daemon）; synthetic_media.declared=true, acknowledged=true, planned_api_payload={"post_info":{"is_aigc":true}}
```
Profile 与既有 v3 交付物：
```text
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -c "from trndsttr_media.platforms import load_platform, list_platforms; ..."
  → 6/6 load_platform 通过：pornhub, spotify, tiktok, vimeo, x, youtube
git log -3 -- platforms/ → 6e02c5b 2026-12-16 21:59 media: enforce Spotify stereo channel compliance（6 个文件 mtime 2026-12-12/16）
media verify --platform P --json（v3 trailer）→ youtube/vimeo/tiktok/x/pornhub 全部 exit 0 ok:true（pornhub 用 youtube 1080p 文件，duration 检查 skipped）
```
v3 交付物实测：YouTube/Vimeo MP4 = 1920×1080, 30 fps, 104.2 s, 191,812,834 B；TikTok/X MP4 = 1080×1920, 30 fps, 51.0 s, 57,288,720 B；covers = youtube 3840×2160 2,346,225 B / vimeo 1920×1080 695,505 B / tiktok+x 1080×1920 436,455 B；stills 7 张 3840×2160 PNG（4.9–13.9 MB）+ 2 张 1920×1080 JPG；poster 6656×9984（14.87 MB）+ web 2000×3000（1.30 MB）。4 个 metadata 各含 19 个 synthetic assets、`synthetic_media.declared:true`、chapters=6（youtube/vimeo）、tags=20；YouTube title 70/100、desc 1634/5000；Vimeo 97/128、desc 1634/5000；TikTok 275/2200；X 252/280 weighted。`release/spotify-v3` 4 FLAC（flac/s32/44100/2ch，300.024 s）+ 4 张 3000×3000 cover + `release.csv`，checks 4/4 verified；`release/youtube-v3` 4 wrap MP4（h264 1920×1080，300.024 s），4/4 verified。

OpenTV 与 4K 探针：
```text
media opentv inspect out/.../opentv/dawn-trailer-v3.opentv.zip --json
  → exit 0; project.id=dawn-trailer-v3, assetCount=1, missingAssets=[], finalVideo=assets/videos/final.mp4, outputVideos=["assets/videos/final.mp4","final.mp4"]
# 探针：ffmpeg lavfi color=black 3840x2160 30fps 1s → probe4k.mp4 (26,294 B)
media plan probe4k.mp4 --platform youtube|vimeo|pornhub → action=transcode, reasons=["geometry 3840x2160 -> landscape 1920x1080 (contain)"], scale=true
media plan probe4k.mp4 --platform tiktok|x → action=transcode → portrait 1080x1920 (contain)
media verify --platform youtube probe4k.mp4 → ok:true（checks 无尺寸项）
media upload api --platform vimeo --file probe4k.mp4 --title t --json → exit 0 dry_run（upload surface 不拒 4K）
media opentv export probe4k.mp4 --out probe4k.opentv.zip --overwrite --json → ok:true, files 5, video 3840×2160 1.0s；zip 内两份视频；canvas.editorTimeline.resolution="1080p"
```

## 2. 平台 profile 审计表（SOURCE: platforms/*.json；MEASURED: load_platform 校验）

| 平台 | 顶层上限（容器/大小/时长） | 编码/规格 | profiles（宽×高） | cover target（formats/max_bytes/api） | metadata 上限 | disclosure profile |
|---|---|---|---|---|---|---|
| youtube | mp4,mov,mpeg,mpg,avi,wmv,flv,3gp,webm；274,877,906,944 B（256 GiB）；43,200 s（12 h） | h264/hevc/mpeg1/2/prores/dnxhd/cfhd；aac/opus/mp2/ac3；verify 要求 h264 yuv420p | 1920×1080 / 1080×1920 / 1080×1080；default landscape | 3840×2160 jpg/png ≤52,428,800 B；`thumbnails.set` | title 100 / desc 5000 / tags 500 | `status.containsSyntheticMedia=true`，surface=api |
| vimeo | mp4,mov；300,000,000,000 B（300 GB，help 建议 <200 GB）；86,400 s（24 h） | h264/hevc/prores；aac；verify 要求 h264 yuv420p | 同上；default landscape | 1920×1080 jpg/png，max_bytes=null；`POST /videos/{id}/pictures`→PUT→PATCH active | title 128 / desc 5000 / tags null | `Includes AI-generated content that appears real`=true，surface=web |
| tiktok | mp4,webm,mov；4,000,000,000 B；600 s（API）；`surfaces`: web_studio 10 GB/1800 s，app 3600 s，API 360–4096 px、23–60 fps | h264/hevc/vp8/vp9；audio_codecs=[] | 同上；default portrait | 1080×1920 jpg（[INFERENCE]），max_bytes=null；API 仅 `video_cover_timestamp_ms`，无封面字节上传 | caption 2200 / desc null / tags null | `post_info.is_aigc=true`，surface=api |
| x | mp4,mov,webm,mpegts；max_bytes=null；max_duration=null（账号 Premium 决定） | h264；aac；verify 要求 yuv420p | 同上；default portrait | 1080×1920 jpg/png ≤5,000,000 B；`POST /2/media/metadata metadata.preview_image.media_key`（schema stub） | post text 280 weighted / desc null / tags null | `made_with_ai=true`，surface=api |
| pornhub | avi,wmv,mp4,mpg,mov；10,000,000,000 B（保守；新 help 写 50 GB）；max_duration=null；min 11 MB（notes，未编码） | video_codecs=[]；audio_codecs=[]（未文档化） | 同上；default landscape | 640×360，formats=[]，max_bytes=null；仅 web 上传器 | title 65（冲突 100）/ desc null / tags null | `AI-generated content self-declaration (upload form)` = `fully or partially AI-generated`，surface=web |
| spotify | wav,flac；max_bytes=null；max_duration=null；distributor-only | audio pcm_s24le/pcm_s16le/flac；44.1 kHz / 24-bit / 2ch（music block） | 仅 square 3000×3000；default square | 3000×3000 jpg/png，max_bytes=null；无 Spotify api_field（随 distributor 包） | title/desc/tags null | field=null, value=null, surface=none, evidence=unavailable（AI credits 走 distributor） |

补充 SOURCE：
- 每个 profile 都有 `music` block：youtube/vimeo/tiktok/x = `wrap_video`（youtube cover 3840×2160 ≤50 MiB；x cover 1280×720；tiktok portrait 1080×1920；vimeo 1920×1080）；spotify=`distributor`（FLAC 首选，WAV 必须 0x0001 非 EXTENSIBLE，−14 LUFS / −1 dBTP 为编辑目标，cover 640–10000 px 1:1 sRGB 无 ICC，本包固定 3000×3000）；pornhub=`unsupported`。
- `api.documented`：youtube/vimeo/tiktok/x=true，pornhub/spotify=false。`docs/platforms/README.md`：profiles 是渲染选项，不是平台上限制；`default_frame` 是编辑选择。

## 3. 上传表面与门禁（MEASURED + SOURCE）

| 表面 | 实现命令 | 实测/证据 | 能做什么、不能做什么 |
|---|---|---|---|
| Native API | `media upload api --platform vimeo\|youtube` | Vimeo dry-run exit 0（token absent）；YouTube exit 3 unavailable（token absent）；tiktok/x/pornhub/spotify → exit 3 `unavailable` | Vimeo tus 已实现（placeholder→PATCH 1 MiB→HEAD 校验；仅 loopback fake 测过，无 live API 上传）；YouTube resumable `videos.insert` 8 MiB/chunk 已实现（未对 Google 实跑）。均只到 transfer/upload receipt，不发布。**不内置 `media verify` 预检**（只查 Vimeo 300GB / YouTube 256GiB 大小，不查时长/分辨率）。 |
| Kimi WebBridge | `media upload webbridge status\|inspect\|attach` | 当前 exit 3 unavailable（daemon down，extension disconnected）；dry-run attach exit 0 且不联系 daemon | 只做 `upload(selector, files)` 设文件；`inspect` 只读 DOM probe；不点击 Create/Publish、不填字段。live 发布证据使用的 `navigate/fill/mouse_click/evaluate/cdp` 是 WebBridge 直接 HTTP 命令，不是本 CLI 子命令。需要 operator 启动 `~/.kimi-webbridge/bin/kimi-webbridge`、Chrome extension 重连并登录。 |
| agent-browser | `media upload agent-browser status\|inspect\|attach [--headed --executable-path /usr/bin/chromium]` | 4/4 status exit 0 ready；version 0.38.2；youtube 页面 “# Faça login”（未登录） | 隔离 session，不带 profile/cookie；登录靠 `--headed` 手动（operator_required）；只 attach 不发布；`status` 仅 HTTP read 不启动浏览器。 |
| Android/ADB | `media upload android status\|share` | 当前 exit 3 operator_required（no ready device）；adb 可用；andypip 不可用；`adb devices` 空 | 只 push + MediaStore content:// + ACTION_SEND；不发布；`--any-app` 打开 resolver；无音频 share（invalid_arguments）。历史证据：只有 YouTube 装过 emulator，TikTok/X/Vimeo 未装；SEND handler 状态曾有不一致记录。 |
| OpenTV | `media opentv inspect\|extract\|plan\|render\|verify\|metadata\|release\|export` | inspect v3 zip exit 0；4K probe export ok 但 resolution 标签=1080p | 纯本地项目互操作/归档；**永不 upload**；export 复制视频两次；zip >512 MiB 直接报错；不支持 180h/12h 长片。 |
| 外部工具 | xurl / distributor portal | xurl 未安装（安装候选：fnm npm `@xdevplatform/xurl` 或 `go install`，禁止 curl\|bash）；Spotify distributor portal 仅 operator | xurl 可手驱 X API v2；Spotify 无公开音频 API，只有 distributor。 |

历史 live 发布事实（SOURCE：`evidence/ost-upload-2026-12-12.json`、`evidence/lunar-publish-*.json`、`evidence/ytchan-surface-proof-2026-12-17.json`）：
- 2026-12-12：WebBridge 直驱真实 Chrome，Vimeo 21/21、X 21/21、TikTok 20/21 匿名校验公开；YouTube 两条 lane 均遇到 “Daily upload limit reached”，0/21 发布；Spotify Creators 21 集被自动审核下架（音乐为主，非 distributor 音乐目录交付）。
- 2026-12-17 lunar 347 s：YouTube（Public，公开页 AI badge + “Made with AI”，匿名 watch/oEmbed/RSS 200）、Vimeo（Public，AI Audio+Visuals 持久化，API metadata.ai_content）、TikTok（Everyone，720×1280 public transcode，ShowAIGC=true，AI label）、X（720×1280 fallback 315 MB，Made with AI disclosure，匿名 HTTP 200）全部 verified_public；Pornhub 无上传表单（年龄/法律 modal 未点；登录账号无 Model/Content Partner 资格，`.disabledUploads`；0 个 `input[type=file]`；匿名 `/upload` 301→`/login`）。
- 2026-12-17 surface-proof（8 s）：4 平台再次公开；Pornhub、Spotify 同样 operator_required。
- **结论**：可发布 = 通过 operator 的已登录 Chrome + WebBridge 直驱（平台 UI 的 Publish 点击），或未来 operator 提供 API token 后跑 Vimeo/YouTube API（仍只 receipt，不点发布）。当前 CLI 自身只能 attach/manifest/receipt；Disclosure 写入除 YouTube `--synthetic-media` 外全部手动 UI。

## 4. 全平台交付矩阵：180h 正片 + 4K trailer/covers/stills

### 4.1 180h 正片（15 Ages × 12 episodes × 60 min = 180 集 = 648,000 s；SOURCE: 180H_SAGA_V2_ADDENDUM）

| 平台 | 分段方案 | 技术目标（SOURCE profile + 计算） | cover / metadata / disclosure | 发布路线 | 可行性与风险 |
|---|---|---|---|---|---|
| YouTube | **15 × 12 h**（每 Age 1 上传；恰 43,200 s）+ 可选 180 × 1 h + Shorts | 16:9 1920×1080 或 4K upscale，H.264 yuv420p / AAC 48 kHz；8 Mbps 12h=43.2 GB（@12 Mbps 64.8 GB）≪256 GiB；首播用 `publishAt`（必须 private） | cover 3840×2160 JPEG/PNG ≤50 MiB；title ≤100，desc ≤5000（含章节时间戳），tags ≤500；`status.containsSyntheticMedia=true`，madeForKids=false，privacy 显式发送；age restriction 仅 Studio | API（需 `youtube.upload` OAuth；dry-run 当前 exit 3）或 Studio WebBridge；章节/字幕/playlist 需额外 scope 或手工 | 主发行。账号须验证（否则默认 15 min）；2026-12-12 实测单日 21 条触发 daily upload limit，需按天错峰（100 uploads/day API 配额之外还有频道日限）；4K 需外部 upscale |
| Vimeo | **7 × 24 h + 1 × 12 h = 8 段**（每 2 Ages 一段，尾段 Age XV） | 1920×1080（或 4K H.264 ≤4K/H.265 ≤8K）MP4/MOV，AAC-LC 48 kHz；8 Mbps 24h=86.4 GB <200 GB 建议 <300 GB 硬限；24h=86,400 s | cover 1920×1080（4K 视频建议 3840×2160，profile 仅 1080p target）；title ≤128，desc ≤5000；WebVTT 字幕；章节可 API（≤80，≤50 字）；AI checkbox 手动 | API tus（需 upload+edit token + upload access，当前无 token）或 WebBridge；发布后需手动勾 AI | 高码率档案/官网 embed；API 尚无 live 验证（仅 loopback fake）；21/21 条 OST 曾用 WebBridge 发布；无 publishAt API |
| X | **Premium 30 × 6 h**（每 Age 2 条，E06/E07 分界）；default 账号只能 540 × 20 min（不可行作正片） | H.264 + AAC-LC，≤60 fps，1:3–3:1；Premium 6h=21,600 s/16 GB → 码率须 ≤**5.93 Mbps**（含音频）；default 20min/512 MB；推荐 1280×720/720×1280，1080p 仅订阅用户（文档冲突） | 无 title/desc/chapter/cover API；Post 文本 280 weighted；无 cover 上传控件（实测自动取帧），SRT 字幕可单独传；`made_with_ai=true`（API）或 composer Content Disclosures→Made with AI | API v2 未实现（xurl 未装）；WebBridge composer（实测 720p fallback 315 MB <512MB 成功） | 高度依赖账号 Premium；当前 profile 不编码 512MB/20min 与 16GB/6h，verify 不拦；180h 需 30 次 6h 发布，且无章节/封面 |
| TikTok | **1,080 × 10 min**（API 上限 600 s；每集 6 条）；web 可 360 × 30 min；app 180 × 60 min | API mp4/mov/webm，H.264/H.265/VP8/VP9，23–60 fps，边 360–4096 px，≤4 GB/600 s；web Studio 30 min/<10 GB（Creator Academy 称 60 min/30 GB、4K/2K，冲突）；竖版 1080×1920 优先 | cover 1080×1920 jpg（API 只能选帧，web/app 可传封面）；caption ≤2200（hashtags 内嵌）；无章节/字幕；AI Studio web 开关 `[data-e2e="aigc_container"]` 或 `post_info.is_aigc=true` | API Direct Post 未审计仅 SELF_ONLY（不适合公开）；inbox 5 条/24h；WebBridge Studio 手动（21/21 OST 实测公开） | 仅 discovery 切片，不做 180h 长片；API 每天约 15 条/creator → 1080 条约 72 天+；公开 transcoded 720×1280；Music Usage Confirmation 等 operator 同意 |
| Pornhub | **不纳入**（当前账号无资格）；若未来纳入只能 15×12h，且 12h@8Mbps=43.2GB | 仅 web；min 11 MB；max 10 GB（保守）/50 GB（新 help）；无时长上限；12h 在 10 GB 口径下须 ≤1.85 Mbps；4K optimum/1080p recommended，16:9，30–60 fps，≥8 Mbps 推荐 | custom thumb 仅 640×360 且须取自带内帧/片场照片（独立生成封面有审核风险）；title 65（保守）/100；tags 2–16 不可改；categories ≤4；无 captions/chapters；AI self-declaration 在表单 | WebBridge/web 上传器，verified creator（Model/Content Partner Program） | 2026-12-17 实测账号被年龄/法律 modal + 资格门禁挡住，0 file input；审核 24h、转码 24–48h、调度 ≥12h≤3月；音乐 release 不支持 |
| Spotify | **15 卷 × 144 cues**（每卷 12h=144×5min，共 2,160 cues）或按发行商限制拆专辑 | 无音频上传 API；distributor 交付 FLAC（首选）/WAV 44.1 kHz/24-bit stereo，−14 LUFS/−1 dBTP，LRA≈11；每 cue 300 s | 每 track/卷 cover 3000×3000 jpg/png，sRGB 无 ICC；`release.csv`（含 isrc/upc 留空待发行商分配）；platform 无 disclosure 字段，AI credits 走 distributor | `media release --platform spotify` 生成本地包；operator 在 distributor portal 上传；上线约 5 工作日 | distributor-only；不能由 CLI/浏览器上传音频；现有 v3 只有 4×300 s 曲目包，180h 需 2,160 cues（当前缺失 2,156） |
| OpenTV | 仅短片级；180h 不可 | 导出项目是 MP4 的双拷贝 zip；zip >512 MiB（导入上限）拒绝；解包上限 4 GiB/50,000 entries | 项目 canvas 的 resolution 字段对 ≥1920 统一写 "1080p"（4K 也如此）；无 disclosure 字段 | 本地 export/inspect；不 upload | 180h / 12h Age 均无法装入；当前 104.2 s v3 zip 383 MB 已接近上限，4K 高码率 trailer 约 460–590 MB/份×2 必超 |

### 4.2 4K trailer / 4K covers / 4K stills 矩阵

前提（SOURCE / MEASURED）：**当前 v3 trailer 只有 1920×1080（104.2 s，191,812,834 B）；不存在 4K trailer 成品**。4K 需从 1080p master 后期 upscale（不得称 native 4K；derived lineage 记 upscale）。粗略大小（INFERENCE，按 bible 4K H.264 档）：35 Mbps ×104.2 s ≈ 456 MB，45 Mbps ≈ 586 MB。4K covers/stills 已有：YouTube cover 3840×2160；7 张 stills 3840×2160；poster 6656×9984。

| 交付物 | YouTube | Vimeo | TikTok | X | Pornhub | Spotify / 其他 |
|---|---|---|---|---|---|---|
| **4K trailer** | 3840×2160 16:9 H.264 yuv420p/AAC 48k MP4（≤12h/256GiB）；thumbnail 用 3840×2160（已有 v3 YT cover）；AI use=Yes + `containsSyntheticMedia=true` | 3840×2160 MP4/MOV，H.264 High ≤4K（或 H.265 ≤8K），AAC-LC 48k；≤24h/300GB；cover 建议 3840×2160（profile target 1920×1080 仅 warning）；AI checkbox 手动 | 竖版优先 1080×1920（当前 v3 本次）；4K 竖版 2160×3840 理论 ≤4096 边/≤4GB/≤600s API，web Studio 文档称支持 4K/2K 但实测转码 720×1280；API 仅帧封面，Studio 可传 1080×1920 cover；AI 开关 | **不交 4K**：文档上限 1280×1024 与 1080p 订阅冲突，4K 无文档；交 720×1280（实测可发）或 1080×1920；default ≤512 MB/20min，Premium ≤16GB/6h；无封面控件，无 title/desc；AI Made with AI | 4K optimum、16:9、MP4/MOV，30–60 fps，≥8 Mbps；min 11 MB、max 10/50 GB；custom thumb 必须 640×360 取自带内帧；AI 表单自声明 | Spotify 无视频目录；Spotify for Artists “Upload Video” 仅 landscape 16:9 >30s <20min <50GB ≥1920×1080（特定地区/艺人；非 profile 能力）。OpenTV export 可装 4K 但会多份拷贝；若单份 >255 MB zip 将触 512 MiB 限制 |
| **4K covers** | 3840×2160 JPEG/PNG ≤50 MiB（现有 2.35 MB PASS） | 建议 3840×2160（视频同尺寸；现有 1920×1080 仅匹配 1080p 视频）；API picture 上传 jpg/png | 1080×1920 jpg（不是 4K；API 无图片上传，Studio 封面） | 1080×1920 jpg/png ≤5 MB（现有 436 KB PASS）；composer 无独立封面上传，自动取帧 | 640×360，必须来自成片帧/片场，不得独立生成 | Spotify 3000×3000 jpg/png（现有 4/4 封面 PASS）；OpenTV 不带 cover |
| **4K stills**（7×3840×2160 + 6656×9984 poster） | Data API 无照片/社区贴上传接口；仅作 press kit/Drive/缩略图源（单张 4.9–13.9 MB） | 无照片帖；可作 cover/缩略图源 | photo post 仅 web 或验证域名 PULL_FROM_URL；需 AI 开关；非 CLI 路径 | tweet_image ≤5 MB/张（API 最多 20 图，web 4 图）；7 张中仅 monolith1-plate 4.92 MB <5 MB，其余须转 JPEG 压到 <5 MB 并带 `made_with_ai=true` | 不可作 custom thumb（必须成片帧） | Spotify 仅 3000×3000 1:1 cover；journal/press 走本地包/Drive；所有图需带 `.generation.json` synthetic:true 与 derived lineage |

## 5. 缺口、风险与漂移

1. **Disclosure UI 漂移**（MEASURED vs SOURCE）：live 证据 2026-12-17 确认 YouTube AI use 在 `Details → Show more → #altered-content`（profile/CLI 写 “Attributes”）；Vimeo `Content → Includes AI-generated content…` + Audio/Visuals（一致）；TikTok **Studio web** 有 `[data-e2e="aigc_container"]` 开关（profile notes/CLI 写 “no web Studio toggle documented / app only”）；X composer 有 `Content Disclosures → Made with AI`（profile notes/CLI 写 “No documented UI toggle”）；Pornhub 表单自声明字段因资格门禁尚未观测到实体控件。
2. **CLI 预检缺失**：`media upload` 不调用 `media verify`；浏览器/Android 路径只查 kind/music gate；`media verify` 不查分辨率、TikTok web surface、X 账号档位（512 MB/20min vs 16 GB/6h）、Pornhub min 11 MB，也不校章节 ≥10 s（r29 已记录）；上传前必须人工跑 `media verify --platform` + 平台档位检查。
3. **4K 路径缺失**：profiles 无 4K 目标，`media plan/render` 会降采样；4K trailer 需外部 ffmpeg/上采样并补 profile 或独立交付脚本；OpenTV 4K `editorTimeline.resolution` 误标 1080p，且双拷贝令 4K zip 极易超 512 MiB；OpenTV 解包上限 4 GiB 对 4K/长片同样吃紧。
4. **视频模型原生上限 1080p**：AMR 无 native 4K（bible §9.2 / addendum §4.1），4K trailer/stills 的 provenance 必须注明 upscale/derived，不可写 “native 4K/IMAX/70mm”。
5. **YouTube 频道日限与配额**：2026-12-12 实测 21 条尝试触发 daily upload limit（0 发布）；15×12h + 180×1h + Shorts 需按天错峰并预留频道验证；API 默认 daily 100 uploads 是 project 配额，不等于频道限额。
6. **X 默认档位陷阱**：默认 512 MB/20 min，4K/高码率 1080p 文件容易超 512 MB（716 MB 1080×1920 已被实测拒绝 → 315 MB 720×1280 通过）；Premium 6h/16GB 需确认账号订阅。
7. **Pornhub 不可用**：当前登录账号无上传资格且年龄/法律门禁未过，无 API；即使未来获得资格，10/50 GB 冲突与 12h 码率约束使 180h 不现实；音乐不支持。
8. **Spotify 无上传面**：distributor-only；`release` 只构建本地包；AI credits 依赖 distributor；v3 package `release.csv` 的 isrc/upc 仍空（待发行商分配）。
9. **文档不一致**：`docs/VERIFICATION.md` 顶部“只有两条 live uploads”过时（实际有 OST Vimeo/TikTok/X 21 条级与 lunar 4 平台公开）；`platforms/*.json` 的 disclosure notes 与 live UI 观察不一致；`platforms/spotify.json` `generation.disclosure.surface=none` 时 `build_disclosure` 要求 field/value 均为 null（已实现）。
10. **WebBridge 依赖用户真实窗口**：当前 daemon down + extension disconnected；live 发布需 operator 启动 daemon、保持 Chrome 登录态并授权；CLI 只 attach，发布点击/披露填写是 operator 或外部直驱 WebBridge 脚本（须遵守不 patch DOM、不伪造状态）。

## 6. 面向 v4 生产波的可执行建议

1. **先补发布前 gate（不改 profile 语义）**：在 upload 入口前强制跑 `media verify --platform <id>`；对 TikTok 区分 surface、对 X 校验账号档位（默认 512MB/20min vs Premium 16GB/6h）、对 Pornhub 校验 min 11MB；对 4K 增加显式 `--allow-upscale-4k` 交付标签（记录 derived lineage，不改 profile 默认 1080p）。
2. **4K trailer 交付**: 在 `work/dawn/` 由 1080p v3 master 外部 upscale 出 3840×2160 H.264 yuv420p + AAC 48k（建议 35–40 Mbps，控制在 <512MB 以兼容 X default 的保险线，尽管 X 不交付 4K 本身）；先跑 YouTube/Vimeo verify（现有 verify 不检尺寸，需人工 ffprobe 3840×2160）；同时更新 Vimeo cover 至 3840×2160（若 4K 视频上 Vimeo）；TikTok/X 继续交 1080×1920/720×1280 竖版，Pornhub 交 640×360 帧派生 thumb。
3. **4K stills/covers**: 保持 7 张 3840×2160 PNG + poster 6656×9984 作 press/Drive/OpenTV 资产；X 图帖需逐张 JPEG 压至 ≤5 MB 并带 `made_with_ai`；所有 stills 的 `.generation.json` / derived lineage 标 synthetic:true，任何 upscale 显式标注。
4. **180h 发行**: 按 15×12h YouTube、8 段 Vimeo、30×6h X（确认 Premium）、1,080×10min TikTok discovery、15 卷×144 cues Spotify distributor 建 manifest；先做 pilot E01 的端到端 verify+metadata+dry-run；YouTube 发布按天错峰（避开 21 条日限），TikTok 仅发精选钩子并预留 72 天+ 排期。
5. **operator runbook**: 启动 `~/.kimi-webbridge/bin/kimi-webbridge` 并重连 extension；逐平台在已登录 Chrome 里走 WebBridge（当前 CLI 可先做 `webbridge attach` 与 `inspect`，Publish 前手动核对 disclosure 控件）；API 路线申请 `YOUTUBE_ACCESS_TOKEN`（`youtube.upload`，需 captions/playlist 再加 `youtube.force-ssl`）和 `VIMEO_ACCESS_TOKEN`（`upload`+`edit`，需 API upload access）；任何 token 只走环境变量，不落盘/不进命令行。
6. **OpenTV**: 仅对 ≤约 250 MB 的单份 trailer 做 `.opentv.zip` export（v3 383 MB 已安全）；4K/high-bitrate 改导出 folder 或先修复 zip 双拷贝/上限问题；不要把 12h/24h 正片放进 OpenTV。
7. **下一步验证（operator 批准后）**：用一条 Vimeo API dry-run→真实测试（要求 token + upload access）验证 tus/scope/status 全链路；用 YouTube API 一条私有不公开测试验证 12h 边界/`containsSyntheticMedia`；用 X Premium 账号确认 6h/16GB 档位；如要继续 Pornhub，需 operator 先完成年龄/资格门禁并读取 live uploader 的 10 vs 50 GB、65 vs 100 字、AI 自声明控件。
