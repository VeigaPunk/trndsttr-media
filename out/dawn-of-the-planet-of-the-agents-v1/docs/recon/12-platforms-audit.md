# Lane 12 — Platforms / 平台画像审计（youtube × vimeo × tiktok × x × pornhub × spotify）

日期：2026-12-17。范围：`/home/vgpnk/Projects/ytchan/platforms/*.json` 六份 profile 全字段 + `media` CLI 实测行为 + `docs/platforms/*.md` 交叉核对。只读侦察：零付费生成、零仓库文件修改；唯一临时测试物在 `/fast/scratch/dawn/tmp/plat/`。opdomp 工具在本会话可用；`opdomp_pipeline` 只是透传 `media` CLI（SOURCE `docs/USAGE.md:618,679-683`），平台真相以仓库 `platforms/*.json` + `.venv/bin/media` 为准。

证据分级：`MEASURED` = 本地命令实际运行（给命令+exit code+观察值）；`SOURCE` = 仓库文件:行/JSON 路径/插件文档；`INFERENCE` = 推算。

---

## 0. 生产阻塞项速览（先看）

| 结论 | 证据 | 分级 |
|---|---|---|
| 六份 profile 全部合法 JSON；`platforms.py` schema 校验通过（`media plan/verify/metadata/release` 均能加载全部 6 个 id）。 | `jq -e . platforms/*.json` exit 0 ×6；`media plan --platform <id>` 正常输出 | MEASURED |
| CLI 原生 API 上传**只有 Vimeo 实现了**（dry_run exit 0）；YouTube 有 `clients/youtube.py` 但需 `YOUTUBE_ACCESS_TOKEN`；tiktok/x/pornhub/spotify `upload api` 一律 exit 3 `unavailable`。 | `.venv/bin/media upload api --platform …` 六平台实跑（见 §5） | MEASURED |
| YouTube API dry_run 强制披露：无 `--synthetic-media` 时即便有 token 也 exit 3 `disclosure_unacknowledged`；传 `--synthetic-media true` 后 body 为 `status.containsSyntheticMedia: true`（且默认 `privacyStatus: private`，与 profile note 的“省略即 public”警告相反）。 | `YOUTUBE_ACCESS_TOKEN=dummy .venv/bin/media upload api --platform youtube …`（见 §5） | MEASURED |
| 180h（648,000s）电影：YouTube 最少 **15 段 × 12h**（纯时长约束，非字节）；Vimeo 最少 **8 段**（7×24h + 1×12h）；TikTok 需 **1080 段(API)/360 段(web)/180 段(app)**；X 需 **540 段(默认) / 30 段(Premium)**；Pornhub 无时长上限但受 10GB(保守) 限制，8 Mbps 下 **65 段**；Spotify **不能托管电影/视频**（纯音频发行商包）。 | jq 提取 + Python 精确计算（见 §3） | MEASURED(字段) + INFERENCE(段数计算) |
| TikTok 公开 Direct Post 不可用（未过审 client 只能 `SELF_ONLY`；个人上传器不符合审计资格），诚实自动路线是 Upload to inbox（24h 最多 5 条）+ App 内发布。 | `platforms/tiktok.json` notes；`docs/platforms/tiktok.md:18-46`；`upload api` exit 3 | SOURCE + MEASURED |
| X 的 `max_bytes`/`max_duration_seconds` 为 `null`（随发帖账号 Premium 状态变：默认 20min/512MB，Premium 6h/16GB）；`media verify` 因此跳过这两项检查，不会替你拦截超限。 | `.venv/bin/media verify --platform x --json …` 输出 `skipped: max_bytes, max_duration`；`platforms/x.json` notes | MEASURED + SOURCE |
| Pornhub 无公开 API、仅登录网页上传；profile 记录 `title 65 vs 100`、`10GB vs 50GB`、`tags 2–16 且提交后不可改`、最小文件 11MB（`media verify` 不检查最小字节）。音乐 `role=unsupported`，`media release` 实测 exit 2。 | `platforms/pornhub.json` notes；`media release --platform pornhub` exit 2 | SOURCE + MEASURED |
| Spotify `role=distributor`：无公开音频上传 API，`release` 本地生成 FLAC 包（3000×3000 JPG/PNG + `release.csv`/`release.json`/`SHA256SUMS`，实测 exit 0）；AI 披露 `surface=none`，`metadata --generated` 输出 `operator_required` 人工披露提示。 | `platforms/spotify.json`；`media release --platform spotify`；`media metadata --generated` | MEASURED + SOURCE |

---

## 1. 六平台字段全量提取（jq）

提取命令（exit 0）：`cd /home/vgpnk/Projects/ytchan/platforms && jq -s -r '…' *.json`。以下所有数值均来自 JSON 原值。

### 1.1 视频容量 / 容器 / 编码 / 帧画像

| 平台 | `max_bytes` | `max_duration_seconds` | `accepted_containers` | `video_codecs` | `audio_codecs` | `profiles` (W×H) | `default_frame` | `api.documented` |
|---|---|---|---|---|---|---|---|---|
| **youtube** | `274877906944`（256 GiB；notes：help 写 256 GB 或 12h 取小） | `43200`（12h） | mp4, mov, mpeg, mpg, mpegps, avi, wmv, flv, 3gp, webm | h264, hevc, mpeg1video, mpeg2video, prores, dnxhd, cfhd | aac, opus, mp2, ac3 | landscape 1920×1080; portrait 1080×1920; square 1080×1080 | landscape | true（videos.insert） |
| **vimeo** | `300000000000`（300 GB 十进制；notes：help 建议 <200 GB 更稳） | `86400`（24h） | mp4, mov（preferred，非穷尽拒绝表） | h264, hevc, prores | aac | 同上三帧 | landscape | true（tus） |
| **tiktok** | `4000000000`（4 GB 十进制，API 顶层） | `600`（10min，API 顶层） | mp4, webm, mov | h264, hevc, vp8, vp9 | `[]`（undocumented，非 none） | 同上三帧 | **portrait** | true（Direct Post） |
| **x** | `null`（账号相关：默认 512MB，Premium 16GB） | `null`（账号相关：默认 20min，Premium 6h；最短 0.5s） | mp4, mov, webm, mpegts | h264（仅推荐项，其他编码未知） | aac | 同上三帧 | **portrait** | true（v2 chunked） |
| **pornhub** | `10000000000`（10 GB 十进制保守值；notes 冲突 50GB） | `null`（未记载上限） | avi, wmv, mp4, mpg, mov | `[]`（未点名编码） | `[]`（未点名编码） | 同上三帧 | landscape | **false**（仅网页上传） |
| **spotify** | `null`（未记载上限） | `null`（未记载上限） | wav, flac | `[]` | pcm_s24le, pcm_s16le, flac | **仅 square 3000×3000** | square | **false**（distributor） |

补充（SOURCE `platforms/tiktok.json` `surfaces`）：

| TikTok surface | 容器 | `max_bytes` | `max_duration_seconds` | 帧限制 | fps |
|---|---|---|---|---|---|
| `api` | mp4, mov, webm | 4,000,000,000 | 600 | 360–4096 px/边（min 360×360） | 23–60 |
| `web_studio` | mp4, webm | 10,000,000,000（"less than 10GB"） | 1800（30min） | min 720×1280 | — |
| `app` | 未记载 | null | 3600（60min；应用内录制 10min） | — | — |

### 1.2 `generation.targets`（cover / clip）

| 平台 | cover W×H | cover formats | cover `max_bytes` | cover `api_field` | clip W×H / aspect / `max_seconds` |
|---|---|---|---|---|---|
| **youtube** | 3840×2160 | jpg, png | 52,428,800（50 MiB；Movies 2 MiB） | `thumbnails.set` | 1920×1080 / 16:9 / 43200 |
| **vimeo** | 1920×1080 | jpg, png | null | `POST /videos/{id}/pictures -> PUT {link} -> PATCH active=true` | 1920×1080 / 16:9 / 86400 |
| **tiktok** | 1080×1920 | jpg（`[INFERENCE]` 源自图片帖规则） | null | **null**（API 只有 `video_cover_timestamp_ms` 选帧，不能传图） | 1080×1920 / 9:16 / 600 |
| **x** | 1080×1920 | jpg, png | 5,000,000 | `POST /2/media/metadata metadata.preview_image.media_key`（schema stub，未验证可用） | 1080×1920 / 9:16 / null |
| **pornhub** | 640×360 | `[]`（undocumented） | null | null | 1920×1080 / 16:9 / null |
| **spotify** | 3000×3000 | jpg, png（Spotify 也收 TIFF，compose 不发） | null | null（文件放进 distributor 包） | 3000×3000 / 1:1 / null（evidence `unavailable`） |

关键细节：
- YouTube cover notes 明说 Help（2026-12-11）：普通视频 3840×2160，**Shorts 为 2160×3840**；但 profile 只存了一个 3840×2160 目标，`compose_cover` 固定读取该目标（SOURCE `src/trndsttr_media/compose.py:299-313`）。做竖版 Shorts 时封面尺寸会与 Help 的 Shorts 规格不一致——需人工处理或改进 profile/compose（当前未改）。`[SOURCE]`
- Pornhub 自定义缩略图必须是**视频中的一帧或片场照**，独立生成封面有审核风险；缩略图单独审核 24–48h。`[SOURCE: platforms/pornhub.json generation.targets.cover.notes]`
- X cover 只是 metadata schema stub，尺寸为 `[INFERENCE]` 跟随 9:16 clip；`CreatePostsRequest` 本身没有 cover/thumbnail 字段（SOURCE `docs/platforms/x.md:28,98-103`）。
- Spotify 3000×3000 是 distributor 惯例，Spotify 文档范围是 1:1、640–10000 px、sRGB、24bpp、TIFF/PNG/JPG lossless、无 upscaling/无嵌入色彩配置。`[SOURCE: platforms/spotify.json]`

### 1.3 标题 / 描述 / 标签 / 章节 / 字幕

| 平台 | `title_max_chars` | `description_max_chars` | `tags_max_chars` | 章节（chapters） | 字幕（captions） |
|---|---|---|---|---|---|
| **youtube** | 100（禁 `<` `>`） | 5000（禁 `<` `>`） | 500（含分隔符合计；带空格 tag 每个 +2；>100 字符/单字母拉丁/重复被静默丢弃） | 写进 `snippet.description` 的时间戳，从 `00:00` 开始；无独立资源 | `captions.insert` ≤20 MiB，需带时间轴，SRT/SBV/SUB/WebVTT/TTML/SCC 等，需 `youtube.force-ssl` 或 `youtubepartner` scope |
| **vimeo** | 128（`name`） | 5000 | null（有独立的 tags 引用方法，未读路径） | 独立资源 `POST /videos/{id}/chapters {title,timecode}`；≤80 章、标题 ≤50 字符、每秒最多 1 章；仅 Vimeo 播放器/嵌入显示；**未实测** | WebVTT，每语言 1 条 active；`type` = subtitles/captions/descriptions/metadata |
| **tiktok** | 2200（`post_info.title`=caption 含 #hashtag/@mention，UTF-16 runes） | null | null（无独立 tag 字段，hashtag 放 caption） | 无（unavailable） | 无（unavailable） |
| **x** | 280（Post 文本加权字符：NFC、emoji/CJK 计 2、URL 计 23；Premium API 上限未写明） | null | null | 无（unavailable） | SRT 侧车：以 `media_category=subtitles` 上传 ≤1MB，再 `POST /2/media/subtitles`（`language_code` 须 `^[A-Z]{2}$`） |
| **pornhub** | 65（保守值；notes 冲突 100，实时 UI 计数器为准）；违禁词扫描 | null（字段存在，长度未记载） | null（JSON 未编码；notes：**min 2 / max 16 且提交后不可编辑**） | 无（Action Tags 系统生成） | 无（平台策展 Closed Captioning） |
| **spotify** | null | null | null | 无 | 无（音频路径无这些字段） |

实测校验（MEASURED，见 §5）：`media metadata` 对 pornhub 65 通过 / 66 exit 2；youtube 100 通过 / 101 exit 2；x 280 通过 / 281 exit 2；tiktok 2200 通过；spotify null 不强制（提示 `unknown (null), not enforced`）。`media metadata` 的 tags 长度规则是 `len(",".join(tags))`（SOURCE `media.py:1323`）。

### 1.4 Generation disclosure（`generation.disclosure`）

| 平台 | `field` | `value` | `surface` | `evidence` | 实测 / 操作含义 |
|---|---|---|---|---|---|
| **youtube** | `status.containsSyntheticMedia` | `true` | `api` | documented | CLI `upload api --platform youtube --synthetic-media true` 实测 dry_run body 含 `"containsSyntheticMedia": true`；无该 flag 时 exit 3 `disclosure_unacknowledged`。写入响应回显，但 `videos.list` **读不回**。Studio 对应 Attributes → "AI use"。任何生成资产被使用即置 true（保守）。 |
| **vimeo** | `"Includes AI-generated content that appears real"` | `true` | `web` | documented | 只能在网页 Video settings → Content 手动勾选（Audio/Visuals）；API 只读 `metadata.ai_content`，PATCH 无 AI 字段。`metadata --generated` 会写 `operator_required` 提示。 |
| **tiktok** | `post_info.is_aigc` | `true` | `api` | documented | Direct Post init body 可选 bool；Upload-to-inbox 路径无 `post_info`，需创作者在 App：More options → AI-generated content（无网页 Studio 开关记录）。 |
| **x** | `made_with_ai` | `true` | `api` | documented | 在 `POST /2/tweets` body，按 Post 不按媒体；`POST /2/media/metadata` 无 AI 字段；无 UI 开关文档，必须在 Post 文本也声明。 |
| **pornhub** | `"AI-generated content self-declaration (upload form)"` | `"fully or partially AI-generated"` | `web` | documented | Aylo DSA 风险评估（2026-04）要求上传时自声明；表单具体标签/选项值未公布，登录后上传页读实时文案。仅 AI 内容的账号须带 "AI" badge。 |
| **spotify** | `null` | `null` | `none` | `unavailable` | 无 Spotify 侧音频 AI 声明字段；AI credits 由 distributor 在交付时添加（beta，按角色，移动端 song credits/Now Playing）。`media metadata --generated` 实测输出 `operator_required` 文案并指向 `support.spotify.com/us/artists/article/ai-credits`。 |

`media metadata --generated <sidecar>` 实测：YouTube 输出 `synthetic_media: {declared:true, field:"status.containsSyntheticMedia", value:true, surface:"api", assets:[…]}`；Spotify 输出 `surface:"none", operator_required:"spotify has no documented synthetic-media disclosure control (unavailable); the operator must disclose AI-generated content manually …"`。`[MEASURED]`

### 1.5 Music（`music` block）角色与要求

| 平台 | `role` / `ingestion` | 容器 / 音频编码 | `sample_rate` / `bit_depth` / `channels` | `loudness_lufs` / `true_peak_dbtp` | `cover`（W×H, formats, max_bytes） | `wrap` | 备注 |
|---|---|---|---|---|---|---|---|
| **youtube** | `wrap_video` / `upload` | mp4, mov / aac | 48000 / null / null | -14 / -1（编辑目标，可选 loudnorm，非平台拒绝线） | 3840×2160, jpg/png, 52428800 | landscape / mp4 | 音频文件不能直接上传（videos.insert 是 `video/*`）；每 track 一条独立视频；YouTube Music 音频目录只走 DDEX/distributor；`categoryId "10"`（Music）；`privacyStatus` 必显式传 |
| **vimeo** | `wrap_video` / `upload` | mp4, mov / aac | 48000 / null / null | null / null（Vimeo 不发布目标） | 1920×1080, jpg/png, null | landscape / mp4 | 每 track 封装成 still-cover MP4；封面是独立 picture resource，烧进第 0 帧不等于 active thumbnail；tus 流程与普通视频相同 |
| **tiktok** | `wrap_video` / `upload` | mp4 / aac | 48000 / null / null | null / null | 1080×1920, jpg/png, null | portrait / mp4 | 不接受 audio-only；封面必须烧进第 0 帧（API 只认 `video_cover_timestamp_ms`）；公开 Direct Post 不可用（未过审限制+SELF_ONLY）；inbox draft 需 App 内补 caption/cover/privacy/sound + Music Usage Confirmation（`operator_required`） |
| **x** | `wrap_video` / `upload` | mp4, mov / aac | 48000 / null / null | null / null | 1280×720, jpg/png, null（wrap 用静帧，不是单独上传） | landscape / mp4 | audio-only 无 media 对象；wrap 1280×720 H.264+AAC-LC；需 user-context token（OAuth2 `media` 或 UserToken），app-only bearer 不行 |
| **pornhub** | `unsupported` / `none` | `[]` / `[]` | null | null | null | null | 无音频/音乐发行；`media release --platform pornhub` 实测 exit 2 `pornhub does not accept music deliverables`；`media plan` audio 也 exit 2 同信息 |
| **spotify** | `distributor` / `distributor` | wav, flac / pcm_s24le, pcm_s16le, flac | 44100 / 24 / 2 | -14 / -1（播放归一化到 -14 LUFS；loudnorm 可选） | 3000×3000, jpg/png, null | null | 无公开上传 API；`media release` 生成 distributor 包：FLAC（默认，因 ffmpeg WAV 写成 0xFFFE 被 profile WAV 规则拒绝）+ 3000×3000 封面 + `release.csv`/`release.json`/`SHA256SUMS`；44.1k/24bit/2ch 输入才 `audio_passthrough` |

---

## 2. 各平台要点 / 文档冲突（SOURCE）

1. **YouTube**（`platforms/youtube.json`; `docs/platforms/youtube.md:7-35`）
   - 账号级限制：未验证账号默认 15 分钟上传上限（notes 指明 account-dependent，未编码为硬上限）；`videos.insert` 有独立 Video Uploads 配额桶，默认 100 次/天、100 次/分钟；其他方法共用 general bucket。`[SOURCE]`
   - `status.privacyStatus` 省略会按 2026-11-02 revision history 默认 public；仓库 CLI `build_metadata` 默认 `private`（实测 dry_run body `"privacyStatus": "private"`），安全但需注意语义。`[SOURCE + MEASURED]`
   - 年龄限制 `contentDetails.contentRating.ytAgeRestricted` 不是 `videos.insert` 可写 part，只能在 Studio 设。`[SOURCE youtube.md:35]`
   - Shorts 自动分类（square/vertical 且 ≤3min）；>1min 且被版权主张会全球屏蔽；没有 API flag。
   - 文档与插件文档冲突：opdomp `docs/USAGE.md` 表称“CLI 不发送 containsSyntheticMedia”，但本仓库 `clients/youtube.py:216` 实测确实发送；以仓库实测为准。`[MEASURED + SOURCE opdomp docs/USAGE.md:790-799]`
2. **Vimeo**（`platforms/vimeo.json`; `docs/platforms/vimeo.md:23-32,108-109`）
   - chapters 资源 `POST /videos/{id}/chapters` 文档存在但标注未实测；文本轨 `type=chapters` 不支持。
   - 配额表（Free 500MB/week、5GB total、10/day）可能过时且未编码为媒体规则；但 Free 账号需向 support 申请 API upload access，长期 180h 发行必然需要付费计划。`[SOURCE]`
   - `privacy.view` 支持 anybody/unlisted/nobody/password/disable/team；`contacts`/`users` 已废弃；部分值 Free 不可用。
3. **TikTok**（`platforms/tiktok.json`; `docs/platforms/tiktok.md:18-62`）
   - 三套 surface 限制不同，不能拿一套校验另一套；顶层值=API。
   - Direct Post 在未过审 client 下只能 `SELF_ONLY`，最多 5 个 posting users/24h，且 posting account 必须 private；个人上传工具不符合 audit 资格；公开 Direct Post 视为不可用。
   - 诚实路线：Upload to inbox（`video.upload`），最多 5 条/24h 待分享，App 内完成 caption/cover/privacy/sound 并同意 Music Usage Confirmation。
   - 传输分块：5–64MB（末块 ≤128MB），1–1000 块；<5MB 整传；>64MB 必须分块。
   - 音频编码未文档化 → profile `audio_codecs: []`（未知非 none），`media verify` 跳过 audio_codec 检查。
4. **X**（`platforms/x.json`; `docs/platforms/x.md:20-42,75-84`）
   - 限制随**发帖用户**的 Premium/verified 状态，不随 developer API 计划；`POST /2/tweets` 会二次检查，finalize 成功仍可能 403 `This user is not allowed to post a video longer than N minutes.`
   - 维度冲突：Advanced 页写 32×32–1280×1024，同页又说订阅用户可 1080p 并推荐 720×1280 竖版；profile 的 1080×1920/1920×1080 未测试，文档安全推荐是 1280×720/720×1280/720×720。
   - 编码硬约束：≤60 fps、aspect 1:3–3:1、PAR 1:1、YUV 4:2:0、progressive、no open GOP、AAC-LC（不能 HE-AAC）、mono/stereo。
   - 无 title/description/tags/category/chapter/cover/privacy/schedule 字段；每条 Post 1 个视频；文本 280 加权字符。
   - 分块：每段 ≤8MB（base64 JSON ≤4MB）、≤10,000 段；media expires 86400s；`POST /2/media/subtitles` SRT ≤1MB。
   - 上传路线：官方 CLI `xurl`（host 未安装），或自写 curl；`media upload api` 不支持 X。
5. **Pornhub**（`platforms/pornhub.json`; `docs/platforms/pornhub.md:41-49,62,81-104`）
   - 无公开官方上传 API；登录网页上传器；需 verified creator（年龄/身份/同意/商业验证、表演者文件、人工审核）。
   - 冲突：title 65（2026-11-28）vs 100（2026-12-06），profile 取 65；max file size 10GB（2026-12-07）vs 50GB（2026-12-09），profile 取 10GB 保守；tags 2–16 且不可编辑；≤4 pornstar tags；≤7 co-performers（各需 ID+release）。
   - 最小文件 11MB；无最大时长文档；格式 AVI/WMV/MP4/MPG/MOV，最佳 30–60fps，码率最低 1500 kb/s、建议 8000 kb/s，1080p 推荐/4K 最优；编码未点名。
   - 自定义缩略图 640×360，文字/logo/水印 ≤1/3 图像，无边框/欺骗 UI，画面动作必须出现在视频中；审核 24–48h。
   - 生命周期：上传→违禁词扫描/CSAM/非自愿扫描→人工审核→通常 24h 发布；转码 24–48h（先 SD 后 HD）。
   - 内容适配：这是成人平台；本项目为 2001×Apes 科幻方向，profile 未记载非成人内容禁令，但受众/策展明显错配。`[INFERENCE]`
6. **Spotify**（`platforms/spotify.json`; `docs/platforms/spotify.md:5-13,28-37,120-135`）
   - 无公开音频上传 API（Web API 唯一上传 scope `ugc-image-upload` 只用于播放列表封面）。
   - Spotify for Artists 视频上传是**另一个 surface**：landscape 16:9、>30s、<20min、<50GB、≥1920×1080，仅部分国家/合资格艺人；不能投递音频目录，也未编码成 profile 的视频目标。
   - `media release` 实测产出：`audio/01 - dawn test.flac` + `covers/dawn-test.jpg`（file/ffprobe 实测 **JPEG 3000×3000**）+ `release.csv`（列 `file,title,artist,duration_seconds,isrc,upc,explicit,language,genre`，本工具不分配 ISRC/UPC）+ `release.json`（无顶层 `ok` 字段，exit code 0 表成功，checks 全 ok）+ `SHA256SUMS`。
   - 单曲 44.1k/24bit/2ch WAV 才 passthrough（实测 `media plan --platform spotify audio.wav` → `action: audio_passthrough`）。

---

## 3. 180 小时电影（H = 648,000 s）逐平台处置

计算源：`platforms/*.json` 的 `max_duration_seconds` / `max_bytes` + Shell/Python 精确算术（MEASURED 字段 + INFERENCE 计算结果）。基准码率：建议 8 Mbps（1080p H.264 适中），下限 1.5 Mbps，Pornhub 推荐 8000 kb/s；180h 总量：**1.5 Mbps → 121.5 GB（113.16 GiB）；8 Mbps → 648 GB（603.50 GiB）；12 Mbps → 972 GB；50 Mbps → 4,050 GB**。

| 平台 | 单文件时长上限 | 单文件字节上限 | 最少分段数（按限制更紧者） | 单段最大时长（实际） | 满上限时码率天花板 | 硬阻塞 / 处置结论 |
|---|---|---|---|---|---|---|
| **YouTube** | 43,200s (12h) | 274,877,906,944 B (256 GiB) | **15 段** = 15×12h（恰好整除；字节不约束：8 Mbps 下每段 43.2 GB、全片 648 GB 分散在各段） | 12h | 50.90 Mbps（按 256 GiB）/ 47.41 Mbps（按 256 GB 十进制） | 可用但需账号验证解除 15min 默认上限；15 次 videos.insert 在 100 次/天配额内；需标题/描述/标签/章节手工规划；发布列表/播放列表串联。**推荐 180h 首发主平台（之一）**。 |
| **Vimeo** | 86,400s (24h) | 300,000,000,000 B (300 GB) | **8 段** = 7×24h + 1×12h | 24h | 27.78 Mbps（硬上限）；建议 <200GB 文件 → 18.52 Mbps | 可行但需付费账户（Free 配额/API 申请不支持）；8 段 @8Mbps 每段 86.4GB。**推荐作为高码率/长片存档平台**。 |
| **TikTok** | API 600s；web 1800s；app 3600s | API 4GB；web <10GB；app null | **1080 段**（API）/ **360 段**（web）/ **180 段**（app） | 10min / 30min / 60min | API 53.33 Mbps；web 44.44 Mbps（字节不抑制 1080p） | **硬阻塞：不适合 180h 长片**。1080 段按 ~15 条/天需 ≥72 天；无章节/字幕；竖屏 9:16；公开 Direct Post 不可用；inbox 5 条/24h。**只做 trailer/竖版切片**。 |
| **X** | 默认 1200s (20min)；Premium 21,600s (6h) | 默认 512,000,000 B；Premium 16,000,000,000 B | **540 段**（默认）/ **30 段**（Premium） | 20min / 6h | 默认 3.41 Mbps；Premium 5.93 Mbps | **硬阻塞（长片）**：Premium 6h 段受 16GB 限制只能 ≤5.93 Mbps（1080p 紧张），默认 540 段不可行；无标题/描述/章节/封面；1 video/Post；需 Premium 与 user-context token/xurl。**只做短 teaser**。 |
| **Pornhub** | `null`（无上限文档） | 10 GB 保守（冲突：较新页面 50 GB） | 无时长限制；按字节：**@8 Mbps**：10GB → **65 段**（2.78h/段），50GB → 13 段（13.89h/段）；**@1.5 Mbps**：10GB → **13 段**（14.81h/段），50GB → 3 段（74.07h/段） | 见左（时长不设限，只看字节） | 10GB 下：8Mbps → 2.78h/段；1.5Mbps → 14.81h/段 | 非通用长片宿主：无 API（仅登录网页上传）、verified creator + 人工审核 24h + 转码 24–48h、标题 65/标签不可改/最小 11MB/缩略图 640×360 必须来自视频帧；内容受众错配。**不做 180h，也不建议做 trailer**。 |
| **Spotify** | `null`（未记载） | `null`（未记载） | **N/A** | N/A | N/A | **硬阻塞：不能承载电影/视频**。`role=distributor` 只有逐曲音频发行：180h 连续 WAV（44.1k/24bit stereo）≈ **171.46 GB**（44100×3×2 B/s × 648000s），且无公开上传 API、无章节/视频字段。只有 OST 拆轨后走 `media release` 做 distributor 包。 |

结论一句话：180h 在现有 6 平台中**只有 YouTube（15 段×12h）和 Vimeo（8 段×≤24h）是现实可行的长片路径**；Pornhub 理论上可切 13–65 段但产品/流程错配且无 API；TikTok/X 仅能做切片；Spotify 完全不能承载视频。

---

## 4. 本片 Trailer 生产目标建议（DAWN OF THE PLANET OF THE AGENTS）

前提：trailer 预计 2–3 分钟（120s @8 Mbps = 120 MB，全部视频平台时长/字节均远低于上限；Pornhub 需 >11MB 才满足最小字节）。生成资产必须按 §1.4 披露。

| 平台 | 是否生产 | 目标规格（trailer） | Cover | 披露 | 上传路线 | 理由 / 注意 |
|---|---|---|---|---|---|---|
| **YouTube** | **必做（主发布，landscape）** | 1920×1080 16:9, MP4, H.264 yuv420p closed GOP + AAC-LC 48kHz, ≤12h / ≤256GiB | 3840×2160 jpg/png ≤50 MiB（`thumbnails.set`） | `status.containsSyntheticMedia: true`（api；CLI 需 `--synthetic-media true`） | `media upload api --platform youtube --synthetic-media true`（需 `YOUTUBE_ACCESS_TOKEN`；当前未设 → exit 3），或 WebBridge 浏览器交接 | 受众最广、长片容量 15×12h 可扩展；标题≤100、描述≤5000、标签≤500；版本可选竖版 Shorts（1080×1920，≤3min；注意 Shorts 封面 Help 要求 2160×3840，与 profile 3840×2160 不一致） |
| **Vimeo** | **必做（高码率/专业版）** | 1920×1080 16:9, MP4/MOV, H.264/HEVC/ProRes + AAC 48kHz | 1920×1080 jpg/png（无字节上限文档） | 网页手动勾选 "Includes AI-generated content that appears real"（web；API 只读） | `media upload api --platform vimeo --title …`（**CLI 原生实现**，实测 dry_run exit 0；需 `VIMEO_ACCESS_TOKEN` + upload/edit scope）；或网页上传 | 24h/300GB 可承载完整 180h 8 段；描述≤5000、章节≤80（≤50字符/标题，未实测）；付费计划/API 权限需 operator |
| **TikTok** | **必做（仅竖版短切，不做 180h）** | 1080×1920 9:16, MP4 (H.264/HEVC), 23–60fps, ≤10min/4GB（API）或 ≤30min/<10GB（web） | 1080×1920 jpg；API 只能选帧（`video_cover_timestamp_ms`），自定义封面网页/App 专属；wrap 时把封面烧进第 0 帧 | Direct Post: `post_info.is_aigc: true`（api）；inbox/App: More options → AI-generated content | 推荐网页 TikTok Studio 或 Upload to inbox（`media upload api` 实测 exit 3 unavailable；公开 Direct Post 不可用） | 竖版 feed 引流；caption≤2200 UTF-16；无章节/字幕；注意水印/品牌字不得由 client 添加；Music Usage Confirmation 留给 operator |
| **X** | **做（teaser，短于 20min）** | 竖版 1080×1920（profile 默认）或文档安全 720×1280 / 1280×720；H.264 High + AAC-LC, yuv420p, progressive, ≤60fps, aspect 1:3–3:1；默认账号 ≤20min/512MB（Premium ≤6h/16GB） | 1080×1920 jpg/png ≤5,000,000 B（`preview_image` schema stub 未验证）；或首发帧 | `made_with_ai: true` 在 `POST /2/tweets`（api）；无 UI 开关 → 文案同时注明 | CLI 不实现；用 `xurl`（未安装）或自写 v2 chunked + `POST /2/tweets`；需 OAuth2 user token（`media` scope）/UserToken + Premium 才长于 20min | 扩散用 short teaser；正文≤280 加权字符且是唯一文本载体；无章节/标签/标题字段；1 video/Post；非 Premium 上限 20min/512MB（512,000,000 B） |
| **Pornhub** | **不做**（除非策略明确要求） | 若硬做：1920×1080 16:9 MP4/MOV, 30–60fps, ≥1.5 Mbps（推荐 8 Mbps）, >11MB，无时长上限/10GB(保守) | 640×360，必须取视频帧或片场照；单独审核 24–48h | 上传表单自声明 "fully or partially AI-generated"（web，标签未公布） | 仅登录网页上传（verified creator）；`media upload api` exit 3 unavailable | 无公开 API、人工审核、标题 65 冲突、标签不可改、音乐 unsupported；2001×Apes 科幻内容与成人平台受众错配，投入产出差 |
| **Spotify** | **不做 trailer**（另做 OST 专辑包） | 不能上传视频/音频 API；OST 走 `media release --source <dir> --platform spotify --out <dir>`：FLAC（首选）/WAV 44.1kHz 24-bit stereo，每 track 一文件 | 3000×3000 jpg/png（Spotify 接受范围 640–10000、1:1、sRGB、24bpp、无 profile/方向元数据、不 upscaling） | `surface:none`；无 Spotify 侧字段，distributor 收集 AI credits，`metadata --generated` 写 `operator_required` | 无上传 API；distributor portal 交付（登录/协议 operator） | 音乐目录只接受 distributor 交付；Spotify for Artists 视频是另一 surface（16:9 >30s <20min <50GB ≥1080p）且不在本 profile 目标 |

**Trailer 最小可执行产物组合（建议）**：
1. `youtube`: landscape 1920×1080 MP4（H.264 High closed GOP + AAC-LC 48kHz）+ 3840×2160 封面；
2. `vimeo`: 1920×1080 MP4（可与 YouTube 同一文件；封面 1920×1080）；
3. `tiktok`: 1080×1920 9:16 MP4（API ≤10min/4GB，web ≤30min/<10GB；API 封面仅选帧）；
4. `x`: 1080×1920 或 720×1280 MP4（≤20min；≤512MB=512,000,000 B 默认账号）；
5. 可选 `youtube` 竖版 Shorts 1080×1920（≤3min）。
所有生成资产随后用 `media metadata --generated <sidecar> --platform <id>` 产出各自平台的 `synthetic_media` 声明，并按 §1.4 在 API/网页设置披露。

---

## 5. 本次实测命令与观察（MEASURED）

测试素材（`/fast/scratch/dawn/tmp/plat/`）：`landscape.mp4` 1920×1080 2s H.264+AAC；`portrait.mp4` 1080×1920 2s；`audio.wav` 44.1k/24-bit stereo 2s；`over601.mp4` 160×284 601s 1fps。

| 命令（工作目录 `/home/vgpnk/Projects/ytchan`） | exit | 关键输出 |
|---|---|---|
| `jq -e . platforms/*.json`（6 个文件） | 0 ×6 | 全部 valid JSON |
| `.venv/bin/media verify --platform <p> --json …/landscape.mp4`（p=youtube,vimeo,tiktok,x,pornhub) | 0 ×5 | `ok:true`；tiktok skip `audio_codec`；x skip `max_bytes,max_duration`；pornhub skip `video_codec,audio_codec,max_duration` |
| 同上 portrait.mp4 | 0 ×5 | 同上（portrait 也过 verify；verify 不检查 frame 朝向） |
| `.venv/bin/media verify --platform spotify --json …/landscape.mp4` | **1** | `ok:false`：container `mp4 in ['flac','wav']`、audio_codec `aac in ['flac','pcm_s16le','pcm_s24le']` |
| `.venv/bin/media verify --platform spotify --json …/audio.wav` | 0 | `ok:true`；checks 全过，`max_bytes`/`max_duration` skipped（null） |
| `.venv/bin/media verify --platform <video p> --json …/audio.wav`（5 个视频平台） | **2** | `media: error: input has no video stream; this platform needs a rendered video (media render INPUT --platform <p> --cover ART --out OUT.mp4)` |
| `.venv/bin/media verify --platform tiktok --json …/over601.mp4` | **1** | `ok:false`：`max_duration` detail `601.0s <= 600s` |
| `.venv/bin/media plan --platform <p> --json …/landscape.mp4` | 0 | youtube/vimeo/pornhub → `action: passthrough`；tiktok/x → `action: transcode`, reason `geometry 1920x1080 -> portrait 1080x1920 (contain)` |
| `.venv/bin/media plan --platform spotify --json …/audio.wav` | 0 | `action: audio_passthrough`, target 3000×3000, sample_rate 44100, bit_depth 24, channels 2, loudness `{lufs:-14,true_peak:-1,lra:11}` |
| `.venv/bin/media plan --platform tiktok --json …/over601.mp4` | **2** | `media: error: effective duration 601s exceeds tiktok max_duration_seconds 600` |
| `.venv/bin/media plan --platform spotify --json …/landscape.mp4` | **2** | `media: error: spotify accepts audio deliverables, not video` |
| `.venv/bin/media plan --platform pornhub --json …/audio.wav` | **2** | `media: error: pornhub does not accept music deliverables` |
| `.venv/bin/media metadata --platform pornhub --title "$(65×A)" --out … landscape.mp4` | 0 | 生成成功；66 字符 → **exit 2** `title is 66 chars; pornhub title_max_chars is 65` |
| `.venv/bin/media metadata --platform youtube --title "$(100×A)" …` | 0 | `checks[0]: 100 <= 100 chars`；101 字符 → **exit 2** `title is 101 chars; youtube title_max_chars is 100` |
| `.venv/bin/media metadata --platform x --title "$(280×A)" …` | 0 | 通过；281 字符 → **exit 2** `title is 281 chars; x title_max_chars is 280` |
| `.venv/bin/media metadata --platform tiktok --title Dawn --description x … portrait.mp4` | 0 | `limits: {title_max_chars:2200, description_max_chars:null, tags_max_chars:null}`；title 4<=2200；description 1 chars unknown(null) not enforced |
| `.venv/bin/media metadata --platform spotify --title "Dawn OST" … audio.wav` | 0 | `limits` 全 null；title check `8 chars; title_max_chars unknown (null), not enforced` |
| `media metadata --platform youtube --generated fake.manifest.json … landscape.mp4` | 0 | `synthetic_media: {declared:true, field:"status.containsSyntheticMedia", value:true, surface:"api", assets:[{role:"cover",…}]}`；check `1 synthetic asset(s); api disclosure status.containsSyntheticMedia=true` |
| `media metadata --platform spotify --generated fake.manifest.json … audio.wav` | 0 | `synthetic_media.surface:"none"`, `operator_required:"spotify has no documented synthetic-media disclosure control (unavailable); the operator must disclose AI-generated content manually (e.g. in the description) per https://support.spotify.com/us/artists/article/ai-credits"` |
| `.venv/bin/media release --source …/audiodir --platform spotify --out …/rel-spotify --artist Dawn --background auto --json` | 0 | `release.json` checks 全 ok（`music.role=distributor ingestion=distributor deliverable=flac`，`1/1 deliverable(s) verified`），track `audio/01 - dawn test.flac`；`release.csv` 含 9 列；产出 `covers/dawn-test.jpg`（`file`：JPEG 3000×3000）、`SHA256SUMS`；`release.json` 无顶层 `ok` 字段 |
| `.venv/bin/media release --source …/audiodir --platform youtube --out …/rel-yt --artist Dawn --background auto --json` | 0 | 生成 `video/01 - dawn test.mp4`（wrap MP4），checks 全 ok |
| `.venv/bin/media release --source …/audiodir --platform pornhub --out … --json` | **2** | `media: error: pornhub does not accept music deliverables` |
| `.venv/bin/media upload api --platform youtube --file …/landscape.mp4 --title "Dawn trailer" --json`（无 token） | **3** | `unavailable`: `environment variable YOUTUBE_ACCESS_TOKEN is not set; nothing was sent` |
| `YOUTUBE_ACCESS_TOKEN=dummy … upload api --platform youtube … --title "Dawn trailer" --json`（无 `--synthetic-media`） | **3** | `disclosure_unacknowledged`: `YouTube needs an explicit containsSyntheticMedia declaration; pass --synthetic-media true|false …`, field `status.containsSyntheticMedia` |
| `YOUTUBE_ACCESS_TOKEN=dummy … upload api --platform youtube … --title "Dawn trailer" --synthetic-media true --json` | 0 | `dry_run`；`metadata: {"snippet":{"title":"Dawn trailer","categoryId":"10"},"status":{"privacyStatus":"private","selfDeclaredMadeForKids":false,"containsSyntheticMedia":true}}`；request `POST https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status` |
| `.venv/bin/media upload api --platform vimeo --file …/landscape.mp4 --title test --json` | 0 | `dry_run`: `no request sent; rerun with --execute --yes to upload`；无 `--title` 时 exit 2 `a title is required (--title or metadata name)` |
| `.venv/bin/media upload api --platform tiktok/x/pornhub/spotify --file …/landscape.mp4 --title test --json` | **3 ×4** | `success:false, code:"unavailable"`（tiktok: Content Posting API 未本地实现；x: v2 chunked 未本地实现，建议 xurl；pornhub: no public upload API，用 browser flow；spotify: distributor only，提示用 `media release`） |
| `.venv/bin/media upload api --platform spotify --file …/audio.wav --title test --json` | **3** | 同上 Spotify `unavailable`（在读文件前即拒绝） |
| `jq` 检查 `evidence/lunar-publish-2026-12-17.json` | 0 | `.platforms`: youtube/vimeo/tiktok/x 为 `verified_public`；`evidence/lunar-verify-pornhub-2026-12-17.json` 中 pornhub `operator_required`（历史证据，非本 lane 运行） |

---

## 6. 剩余未知 / 冲突清单（不可忽略）

1. **YouTube**：未验证频道 15 分钟默认上限未编码（account-dependent）；Shorts 封面 2160×3840 与 profile `generation.targets.cover` 3840×2160 不一致；`containsSyntheticMedia` 不能通过 `videos.list` 读回；age restriction 只能 Studio 设；`thumbnails.set` 自定义缩略图可能需要频道功能资格（`[INFERENCE]` 未复核）。
2. **Vimeo**：chapters 资源未实测；Free/付费存储配额表可能过时（notes 标 research-lane claim）；thumbnail 无字节上限文档（null）；`privacy.view` 部分值 Free 不可用。
3. **TikTok**：音频编码未文档化（`audio_codecs: []`）；custom cover 文件格式/字节未文档化（jpg 为 INFERENCE）；web "720x1280 or higher" 是否接受 landscape 未测试（profile 建议竖版）；Direct Post 实际时长上限由 `creator_info.max_video_post_duration_sec` 返回（常见 3/5/10min）；未过审 Direct Post 公开不可用。
4. **X**：`max_bytes`/`max_duration_seconds` null（按账号 Premium），`verify` 不拦截；1080×1920/1920×1080 与文档 32×32–1280×1024 冲突未实测；`preview_image` 仅 OpenAPI schema stub，可用性未测试；Premium 文本上限未在文档给出；`xurl` 主机未安装。
5. **Pornhub**：title 65 vs 100；max_bytes 10GB vs 50GB；tags 上限 2–16 不可改；自定义缩略图仅 640×360、格式/字节未文档化；最小 11MB（profile 无字段，verify 不检查）；无最大时长文档；无 API；仅网页 operator 流程 + 人工审核。
6. **Spotify**：`max_bytes`/`max_duration_seconds` 为 null（未知非无限）；metadata 限制全 null（由 distributor 表单决定）；AI 披露 `surface=none`（无 Spotify 字段，distributor AI credits beta/部分 distributor/按角色）；3000×3000 是惯例不是 Spotify 文档精确值；`release.json` 无顶层 `ok` 字段（exit code 为准）；Spotify for Artists 视频 surface 未编码进 profile。
7. **跨平台**：`media verify` 只校验 profile 已编码的硬约束；账号级限制（YouTube 15min 默认、Vimeo 配额、X Premium、TikTok creator max/审核、Pornhub 最小字节/审核、Spotify distributor）都需 operator 在运行时确认。六平台 `media upload api` 仅 Vimeo 完全实现；YouTube token-gated；其余浏览器/Android 交接由 operator 登录/2FA/同意/披露。
