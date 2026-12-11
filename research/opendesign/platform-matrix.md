# OpenDesign 侦察：AMR 媒体生成 × 五平台交付矩阵

- **日期**：2026-12-11
- **范围**：YouTube、Vimeo、TikTok、X、Pornhub 的 source / cover / clip / captions / metadata / verify 六个交付面；AI 内容披露字段或 Web control；AMR 模型类型适配建议。
- **方法**：读取工作树的 `platforms/*.json` 与 `docs/platforms/*.md`，再于 2026-12-11 重新抓取官方文档补证。**没有运行任何 live generation、上传、平台 API 调用或 AMR 调用。**
- **边界**：不修改 `platforms/*.json`，不提交，不访问或打印任何密钥。本文件是唯一写入。
- **标签**：`documented`（官方页面明确写出，未执行）、`environment_observed`（本机文件/源码/路由被读到）、`empirically_tested`（本报告 0 项）、`unavailable`（无官方原生能力或未文档化）、`operator_required`（需账户、审核、2FA、UI 操作或人工确认）。推断一律另标 **`[推断]`**，不冒充实测。

## 0. 裁决摘要

| 平台 | 采用 verdict | 核心理由 | 不能自动化的部分 |
| --- | --- | --- | --- |
| **YouTube** | **采用（API 全链路）** | `videos.insert` + `thumbnails.set` + `captions.insert` + `videos.list` 都有官方字段；`status.containsSyntheticMedia` 可直接写入 | OAuth 授权、配额、频道验证（>15 分钟/自定义封面资格）、年龄限制等 Studio-only 设置 |
| **Vimeo** | **条件采用** | tus/post/pull 上传、封面、WebVTT 字幕、元数据 API 完整 | API app 的 upload access、Free 账户支持票；AI 披露只有 Web checkbox，无已文档化 API 字段 |
| **TikTok** | **条件采用（只走 inbox draft 或私有 Direct Post）** | 上传/状态/`is_aigc` 有原生字段 | 未审计 Direct Post 只能 `SELF_ONLY`；公开 Direct Post 的审核用途与本工具不符；公开发布需 operator 在 App 完成 |
| **X** | **采用（短片 + 文本）** | v2 chunked media + `POST /2/tweets`；`made_with_ai` 有原生字段；SRT 字幕可上传 | 无封面/标题/描述/标签/章节；时长与字节上限取决于发帖账号的 Premium 状态 |
| **Pornhub** | **不采用 API；只保留 operator Web 路线** | 无公开官方上传 API；只有登录后的 Web uploader，且需 verified creator | 身份/年龄/同意/业务验证、审核、封面人工审核、发布确认全部 `operator_required` |

**一句话**：YouTube 与 X 可以进入 AMR→平台的原生 API 流水线；Vimeo 可以，但 AI 披露要落到 operator UI；TikTok 只能把 AMR 产物作为 inbox 草稿或私有帖；Pornhub 不应被设计成自动发布目标。

## 1. 证据口径与已知冲突

### 1.1 本报告如何标注

- **2026-12-11 抓取**的官方页面：标 `documented`，并在来源表中给出 URL 与访问日期。
- **仅来自工作树**的 `platforms/*.json` / `docs/platforms/*.md`：标 `environment_observed`，并注明其内嵌的官方 URL 与 2026-12-09 访问日期；这类是“转引”，不是本报告重新抓取。
- **本机源码**（OpenDesign 模型注册表、路由）：标 `environment_observed`；只证明代码里存在该类型/路由，不证明某个账号在运行时可用。
- **`[推断]`**：设计建议、模型适配、工程后果。不是平台事实，也不是 wire 实测。

### 1.2 必须先记住的冲突

| 平台 | 冲突 | 本报告处理 |
| --- | --- | --- |
| YouTube | API 说 256 GiB；Help 说 256 GB 或 12 小时，取更小者 | 字节用 API 的 256 GiB；时长用 12 h，并注明未验证账号默认 15 分钟 |
| Vimeo | 上传指南说 API 上限 300 GB；Help 建议文件小于 200 GB | 硬上限写 300 GB；200 GB 只作为成功建议 |
| Vimeo | 文本轨指南说“chapters 不能通过 API 上传”；API reference 另有 chapters resource | 把 chapters 标为“独立 resource，未 live test”，不把它当字幕轨 |
| TikTok | Web 帮助说 30 分钟/<10 GB；Creator Academy 说 60 分钟/30 GB | 采用更保守的 Web Help 值；运行时要读上传控件报错 |
| X | Advanced 说尺寸 32×32–1280×1024；同页又说订阅用户可 1080p、推荐 720×1280 | 不把 1080×1920 当已证明可用；默认给 1280×720/720×1280 |
| Pornhub | 标题 65 vs 100；分类 4 vs 8；最大文件 10 GB vs 50 GB | JSON 取保守值（65/10 GB）；分类按 ≤4 使用；运行时读 live uploader |
| Pornhub | `platforms/pornhub.json` 的 codec 列表为空；当前 How To Upload 页面说 H.264/H.265 “preferable” | 报告当前页面证据；不修改 JSON，也不把“偏好”写成硬拒绝 |

## 2. 五平台总矩阵（速览）

> 每格末尾是来源编号；来源表见第 9 节。数值单位与限定词以对应平台章节为准。

| 平台 | source | cover | clip | captions | metadata | verify |
| --- | --- | --- | --- | --- | --- | --- |
| **YouTube** | 本地文件 `videos.insert`，可恢复上传；无 URL pull。[S1] | 16:9 建议 3840×2160（最小宽 640）；Shorts 9:16 建议 2160×3840（最小高 640）；JPG/PNG；API ≤50 MiB，Movies 2 MiB。[S3][S4] | 256 GiB / 12 h；未验证账号 15 min；MP4/MOV/WebM 等；H.264 建议；方/竖 ≤3 min 自动归为 Shorts。[S1][S5][S6] | 独立 `captions.insert`，≤20 MiB，必须带 timing；SRT/WebVTT/TTML/SCC 等；需 `youtube.force-ssl` 或 `youtubepartner`。[S8][S26] | title 100、description 5000、tags 500 字符；privacy 默认 public；publishAt；madeForKids；`containsSyntheticMedia`。[S2][S7] | `status.uploadStatus` + `processingDetails.processingStatus` + `status.privacyStatus`；公开页用 API key 复核。[S2] |
| **Vimeo** | tus / post / pull 三种；300 GB、24 h。[S9] | API 接受 JPEG/PNG；UI 还接受 JPG/JPEG/GIF/BMP/TIFF/PNG（不支持 animated GIF）；建议与视频同尺寸；字节上限未文档化 → `unavailable`。[S10][S12] | MP4/MOV 首选；任意宽高比会正确显示；H.264 ≤4K、H.265 ≤8K；24 h。[S9][S13] | WebVTT only；type=subtitles/captions/descriptions/metadata；每语言一条 active；字节上限未文档化。[S11] | name 128、description 5000；privacy/content_rating/license/locale；tags 独立方法。[S9][S26] | `upload.status=complete`；`transcode.status=complete` + `status=available`；`privacy.view=anybody`。[S27] |
| **TikTok** | `FILE_UPLOAD` 或 `PULL_FROM_URL`；分片 5–64 MB；≤4 GB。[S16][S17] | **API 只能选帧**：`video_cover_timestamp_ms`；无图片字节/格式/尺寸；Web Studio 可选封面图，但无公开数值规格。[S16][S18] | API：360–4096 px/边、23–60 fps、≤10 min、≤4 GB；Web：720×1280+、≤30 min、<10 GB；App：≤60 min。[S17][S18][S26] | 无字幕/章节字段 → `unavailable`。[S16] | `post_info.title` ≤2200 UTF-16；privacy 必填；disable_*；brand_*；`is_aigc`；无 description/tags/category/schedule。[S16] | `status/fetch`：`PUBLISH_COMPLETE` 或 `FAILED`；公开可见要看 `publicaly_available_post_id` / webhook。[S26] |
| **X** | v2 chunked：initialize → append（≤8 MB/段）→ finalize；无 pull。[S20] | **无字段 → `unavailable`**。[S21][S26] | 1:3–3:1；≤60 fps；默认 20 min/512 MB，Premium 6 h/16 GB；推荐 1280×720 / 720×1280；尺寸上限存在冲突。[S20] | SRT only，≤1 MB；`media_category=subtitles`，再 `POST /2/media/subtitles`；`language_code` 匹配 `^[A-Z]{2}$`；无章节。[S20][S21] | 正文 280 weighted；`made_with_ai`；`paid_partnership`；无 title/description/tags/category。[S21] | `processing_info.state=succeeded`；`POST /2/tweets` 201；app-only GET 复核 attachments。[S26][S27] |
| **Pornhub** | 登录 Web uploader 选本地文件；无官方 API；URL upload 仅 Playbook 提及，无协议/认证/超时 → `unavailable`。[S22][S26] | 640×360 px；文字/logo/水印 ≤1/3；无边框；必须表现视频中出现的动作；格式/字节未文档化。[S23] | AVI/WMV/MP4/MPG/MOV；最小 11 MB；最大 10 GB vs 50 GB 冲突；16:9；30–60 fps；1920×1080 推荐；无最大时长文档。[S22][S24] | 无创建者字幕上传；Closed Captioning 是平台策展分类 → `unavailable`。[S25][S26] | title 65 vs 100；categories 4 vs 8；tags 2–16 且提交后不可改；description 长度未文档化；performers ≤7。[S22][S26] | “uploaded successfully” 通知 → Video Manager 出现且转码完成 → 公开页 live；HTTP 200 不算公开成功。[S22][S27] |

## 3. 平台逐项映射

### 3.1 YouTube

**访问与生命周期**：`videos.insert` 是媒体上传，必须用 `/upload` URI；元数据-only 请求会 400。可写 parts 为 `brandPartner, localizations, paidProductPlacementDetails, recordingDetails, snippet, status`。[S1] `videos.insert` 使用独立 Video Uploads 配额桶（1 unit/call；默认 100 次/天、100 次/分钟/项目）。[S1] OAuth scope 可用 `youtube.upload`；字幕要 `youtube.force-ssl` 或 `youtubepartner`。[S1][S8]

| 交付面 | 原生字段 / 端点 | 文档化约束 | 证据 | AMR 适配（推断） |
| --- | --- | --- | --- | --- |
| **source** | `POST https://youtube.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=...` | 本地文件；`video/*` 或 `application/octet-stream`；最大 256 GiB；无 URL pull 字段。[S1] | S1 · documented · 2026-12-11 | AMR 产物落盘后走 resumable PUT；不能把 AMR URL 直接交给 YouTube。 |
| **cover** | `POST https://youtube.googleapis.com/upload/youtube/v3/thumbnails/set?videoId=` | ≤50 MiB（Movies 2 MiB；最小 4 bytes）；`image/jpeg`、`image/png`、`application/octet-stream`；Shorts 必须等 `processingStatus=succeeded` 后再调用。[S3] | S3 · documented · 2026-12-11 | 用 image t2i 生成 16:9（长视频）或 9:16（Shorts）母版，再缩放到平台建议尺寸；不要直接生成 50 MiB 以上。 |
| **cover（尺寸建议）** | 同上 | 视频封面建议 3840×2160、16:9、最小宽 640；Shorts 建议 2160×3840、9:16、最小高 640；JPG/PNG；Desktop 50 MB、Mobile 视频 50 MB/播客 10 MB。[S4] | S4 · documented · 2026-12-11 | `[推断]` 16:9 母版可覆盖长视频；9:16 母版覆盖 Shorts；1280×720 也可用，但 3840×2160 是官方建议。 |
| **clip** | `videos.insert` 的媒体部分 | 256 GiB；Help 说 256 GB 或 12 h 取小；未验证账号默认 15 min；容器 MP4/MOV/MPEG/MPG/MPEGPS/AVI/WMV/FLV/3GP/WebM；推荐 H.264 High、4:2:0、closed GOP、BT.709 SDR。[S1][S5][S26] | S1/S5 · documented · 2026-12-11；容器/编码细节为 S26 转引（2026-12-09） | `[推断]` video t2v/i2v 输出多段 5–30 s，再拼接/转码到目标时长；Shorts 需方/竖 ≤3 min。 |
| **clip（Shorts）** | 无 API flag，自动分类 | 方或竖、≤3 min 自动成为 Shorts；>1 min 且有 active copyright claim 会被全球 block。[S6] | S6 · documented · 2026-12-11 | `[推断]` 9:16、≤3 min 的 AMR 片段可直接进入 Shorts；不要依赖 API 标记。 |
| **captions** | `POST https://youtube.googleapis.com/upload/youtube/v3/captions` | ≤20 MiB；必须含 timing；`snippet.videoId/language/name`（name ≤150 UTF-8 bytes）；MIME `text/xml`、`application/octet-stream`、`*/*`；scope 仅 `youtubepartner` 或 `youtube.force-ssl`。[S8] | S8 · documented · 2026-12-11 | `[推断]` 原生生成 API 没有专用定时 ASR 工件；理解模型可辅助转写草稿/QA，但定时 SRT/WebVTT 必须由外部 ASR 或人工确认并本地校验。 |
| **captions（格式）** | 同上 | Help 列 SRT、SBV/SUB、WebVTT、TTML/DFXP、SCC、SAMI 等；`captions.insert` 的 MIME 列表比 Help 更宽。[S26] | S26 · 2026-12-09 转引 | `[推断]` 工程上优先 WebVTT/SRT；其它格式未在本机验证。 |
| **chapters** | 无独立资源 | 章节是 `snippet.description` 里从 `00:00` 开始的时间戳文本。[S2] | S2 · documented · 2026-12-11 | `[推断]` 由文本层生成 description；不属于视频编码。 |
| **metadata** | `snippet.title` / `description` / `tags[]` / `categoryId` / `defaultLanguage`；`status.*` | title ≤100（禁 `<` `>`）；description ≤5000（禁 `<` `>`）；tags 总长 ≤500 字符（含分隔符；含空格 tag 额外 +2；>100 字符、单字符 Latin、重复项会被静默丢弃）；category 省略用默认；`defaultLanguage` 在设置 localizations 时必填。[S2] | S2 · documented · 2026-12-11 | `[推断]` 标题/描述/标签可由文本模型生成；AMR 媒体注册表本身没有文本模型类型。 |
| **metadata（发布）** | `status.privacyStatus`、`status.publishAt`、`status.selfDeclaredMadeForKids`、`status.license`、`paidProductPlacementDetails.hasPaidProductPlacement` | privacy 省略 → **public**；publishAt 只能用于 private 且从未发布过的视频；madeForKids 省略不覆盖；paid placement 自 2026-11-16 起不再默认 false，需显式 `false`；license 为 `youtube` 或 `creativeCommon`。[S2][S26] | S2 · documented · 2026-12-11；paid placement 日期为 S26 转引 | `[推断]` 发布策略必须显式写 privacy；不能依赖默认值。 |
| **AI 披露** | `status.containsSyntheticMedia` | 可在 `videos.insert`/`videos.update` 写入，表示视频含现实感的 Altered or Synthetic (A/S) 内容；写入响应会回显，但 `videos.list` **不返回**该字段。[S2] | S2 · documented · 2026-12-11 | `[推断]` 生成式画面/声音默认按 A/S 处理；写入后只能靠 Studio/operator 复核，不能靠 list 读回。 |
| **AI 披露（策略/UI）** | Studio → Attributes → “AI use” → Yes/No | 要求披露：让真实人物说/做未发生的事、篡改真实事件/地点、生成现实感场景、AI 音乐作为视频主要焦点；非现实或 minor edits 不要求；YouTube 可能依据 C2PA/内部检测自动加标。[S7] | S7 · documented · 2026-12-11 | `[推断]` AMR 生成的写实人物/场景、AI 音乐应默认触发披露；纯风格化动画可评估为不需要。 |
| **verify** | `videos.list?part=status,processingDetails`；公开查询用 API key | `uploadStatus` 为 uploaded/processed/failed/rejected/deleted；`processingStatus` 为 processing/succeeded/failed/terminated；`privacyStatus` 是公开性的平台事实；HTTP 201 只是上传回执。[S2][S27] | S2 · documented · 2026-12-11；分层定义为 S27 | `[推断]` Success 分三层：Transferred / Processed / Public；`containsSyntheticMedia` 不在 list 里，披露状态另走 operator。 |

**YouTube 关键 caveat**：自定义封面资格在 Help 中写为“account is verified”，API 文档没有承诺所有账号可用；这是 `operator_required`，不是编码问题。[S4] 另：`status.privacyStatus` 省略会 public，这是 2026-11-02 revision 后的行为；不要沿用旧的“默认 private”假设。[S2][S26]

### 3.2 Vimeo

**访问**：API app 需要 upload access；token 需要 `upload` + `edit` scopes；Vimeo Free 订阅者还要通过 support ticket 申请 API upload access。[S9] 上传有三种：tus（推荐）、post、pull；创建 placeholder 后即使没有字节也会保留，所以只在文件就绪时创建。[S9]

| 交付面 | 原生字段 / 端点 | 文档化约束 | 证据 | AMR 适配（推断） |
| --- | --- | --- | --- | --- |
| **source** | `POST https://api.vimeo.com/me/videos` + tus PATCH `upload.upload_link`；或 `upload.approach` 为 post 或 pull | 300 GB、24 h；tus 用 `Upload-Offset`/`Upload-Length`；pull 需要公开可访问 URL，presigned URL 至少 6 h 有效、≤16384 字符；重定向只能同 host。[S9] | S9 · documented · 2026-12-11 | AMR 产物本地文件走 tus；若 AMR 产出可公开 URL，可评估 pull，但要先有 URL 托管与有效期。 |
| **cover** | `POST {pictures_uri}` → `PUT {link}` → `PATCH active=true`；或 `POST /videos/{id}/pictures {"time":s,"active":true}` | API PUT 的 Content-Type 为 `image/jpeg` 或 `image/png`；一个视频可有多张，只有一张 active；也可从视频帧生成。[S10] | S10 · documented · 2026-12-11 | `[推断]` image t2i/i2i 生成 16:9 封面；若要精确匹配视频，先 probe 尺寸再渲染。 |
| **cover（尺寸/格式/字节）** | 同上 + UI | UI 支持 JPG/JPEG/GIF/BMP/TIFF/PNG；animated GIF 不支持；建议上传与视频完全相同的尺寸（例：1280×720 → 1280×720）；至少 80% 图像 alpha >250（Google 视频索引不允许透明缩略图）。**没有文档化字节上限** → `unavailable`。[S12] | S12 · documented · 2026-12-11 | `[推断]` 以视频同尺寸 PNG/JPEG 生成；不要把“无文档上限”当成无限，运行时以 PUT 的错误为准。 |
| **clip** | tus/post/pull 的媒体 | MP4/MOV 首选；不支持则 **Invalid File**；所有视频转 square pixels；任意宽高比会正确显示；API 最大 300 GB、24 h；Help 建议 <200 GB；推荐 H.264 High（≤4K）、H.265（≤8K）、ProRes 422 HQ，AAC-LC 48 kHz。[S9][S13][S26] | S9/S13 · documented · 2026-12-11；编码推荐为 S26 转引 | `[推断]` video t2v/i2v 输出通常 720p–1080p，需要再编码到 H.264/AAC；Vimeo 会转码，但仍应给足码率。 |
| **captions** | `POST {texttracks_uri}` `{type, language, name}` → `PUT {link}` → `PATCH active=true` | **WebVTT only**；type 为 subtitles / captions / descriptions / metadata；每语言只能一条 active；格式不识别返回 `400 Invalid Caption File`；**字节上限未文档化** → `unavailable`。[S11] | S11 · documented · 2026-12-11 | `[推断]` 外部 ASR/人工产出并确认 WebVTT；AMR 的 speech 是 TTS，理解模型只能辅助 QA/草稿，不能自动保证时间轴。 |
| **chapters** | `POST /videos/{video_id}/chapters` `{title, timecode}` | 独立 chapters resource（upload scope）；文本轨指南明确说不能通过 text track 上传 chapters；Help 说最多 80 章、标题 ≤50 字符、每秒最多 1 个、只在 Vimeo player/embeds 显示。[S26] | S26 · 2026-12-09 转引，未 live test | `[推断]` 章节是文本层，不是字幕；若需要，单独构造 JSON。 |
| **metadata** | `POST /me/videos` 或 `PATCH /videos/{id}` | `name` ≤128（默认 Untitled）；`description` ≤5000；`privacy.view` 为 anybody / unlisted / nobody / password / disable / team；`password` ≤32；`content_rating` 数组；`license` CC 值；`locale`；`review_page.active`；`hide_from_vimeo`。[S9][S26] | S9 · documented · 2026-12-11；字段表为 S26 转引 | `[推断]` 标题/描述/隐私可由文本层生成；tags 走独立方法。 |
| **AI 披露** | **无已文档化 API 字段**；Web UI checkbox | UI：视频设置 → Content → 勾选 **“Includes AI-generated content that appears real”**，再选 **Audio** / **Visuals** / 两者；可在上传时或之后设置；标签出现在视频页与 embed（若隐藏标题则 embed 不显示）。[S15] | S15 · documented · 2026-12-11 | `[推断]` API 上传后必须由 operator 进 UI 勾选；不能声称 PATCH 能写这个状态。 |
| **AI 披露（策略）** | 同上 | 要求披露现实感合成/改写：真实人物说/做未发生的事、篡改真实事件/地点、生成现实感场景；不要求明显非现实/动画或纯 production assistance；未披露可能被 Vimeo 主动加标或移除。[S14] | S14 · documented · 2026-12-11 | `[推断]` AMR 写实人物/场景默认按需披露处理；风格化动画可评估豁免。 |
| **verify** | `GET /videos/{id}?fields=upload.status,transcode.status,status,privacy.view` | 传输完成：`upload.status=complete` 或 tus HEAD `Upload-Offset == Upload-Length`；处理完成：`transcode.status=complete` **且** `status=available`；公开：`privacy.view=anybody`。[S27] | S27 · 2026-12-09 转引 | `[推断]` 进度条结束不等于处理完成；必须读 transcode/status。 |

**Vimeo 关键 caveat**：封面字节上限、文本轨字节上限都没有在已读官方页面给出；按 `unavailable` 处理，不能推导为“无限制”。[S10][S11][S12] AI 披露字段在 API 文档中未找到；按 `unavailable` 处理，Web UI 是唯一已文档化 control。[S15]

### 3.3 TikTok

**访问裁决**：Direct Post 技术上可在未审计时使用，但所有内容 `SELF_ONLY`；最多 5 个 posting users/24 h，且 posting account 必须是 private，否则 init 返回 `403 unaudited_client_can_only_post_to_private_accounts`。[S16][S26] 内容共享指南把“utility tool to help upload contents to the account(s) you or your team manages”和 internal/private-use 列为不可接受的 audit 用途；因此本 CLI 的公开 Direct Post 应标 `unavailable`。[S26] 诚实路线是 **Upload to inbox**（scope `video.upload`），由创建者在 App 完成 caption/cover/privacy 并发布，`operator_required`。[S26]

| 交付面 | 原生字段 / 端点 | 文档化约束 | 证据 | AMR 适配（推断） |
| --- | --- | --- | --- | --- |
| **source** | `POST /v2/post/publish/video/init/` 或 `/inbox/video/init/`；`source_info.source` 为 FILE_UPLOAD 或 PULL_FROM_URL | FILE_UPLOAD：5–64 MB/片，最后一片可到 128 MB，1–1000 片，顺序上传；<5 MB 整文件；>64 MB 必须分片。PULL_FROM_URL：需验证 domain/URL prefix、https、无 3xx、1 h 下载超时。[S17] | S17 · documented · 2026-12-11 | AMR 产物本地文件走 FILE_UPLOAD；PULL_FROM_URL 需要先把产物放到已验证域名。 |
| **cover** | `post_info.video_cover_timestamp_ms` | int32 毫秒；不设置或非法 → 视频第一帧；**没有 cover 图片上传字段**（无格式/尺寸/字节）。[S16] | S16 · documented · 2026-12-11 | `[推断]` 用视频帧选择；若必须自定义封面图，只能走 Web/App 的 operator UI，且无公开数值规格。 |
| **cover（Web）** | TikTok Studio → Upload → Cover | Web 上传页可“Select a cover image”；但 Help 未给尺寸/格式/字节。[S18] | S18 · documented · 2026-12-11 | `[推断]` 封面图规格按 `unavailable`；不要引用第三方 1080×1920 当作官方要求。 |
| **clip（API）** | `source_info.video_size/chunk_size/total_chunk_count` | MP4（推荐）/WebM/MOV；H.264（推荐）/H.265/VP8/VP9；23–60 fps；每边 360–4096 px；≤10 min；≤4 GB；音频 codec 未文档化。[S17] | S17 · documented · 2026-12-11 | `[推断]` video t2v/i2v 输出 9:16、≥360 px/边、23–60 fps，再按 ≤10 min/≤4 GB 切片或拼接。 |
| **clip（Web/App）** | Web Studio / App upload | Web：MP4/WebM、720×1280+、≤30 min、<10 GB；App：≤60 min（App 内录制 ≤10 min）。[S18][S26] | S18 · documented · 2026-12-11；App 为 S26 转引 | `[推断]` Web 面优先 1080×1920；App 面时长更宽，但本工具不自动化 App。 |
| **captions** | 无字段 | Direct Post 的 `post_info` 没有 subtitle/caption 字段；也没有章节字段 → `unavailable`。[S16] | S16 · documented · 2026-12-11 | `[推断]` 字幕只能由 App/Web 的编辑流程由 operator 添加；不要假设 API 可写。 |
| **metadata** | `post_info.title` / `privacy_level` / `disable_duet` / `disable_stitch` / `disable_comment` / `brand_content_toggle` / `brand_organic_toggle` / `is_aigc` | title 是 caption（含 hashtags/mentions），≤2200 UTF-16 runes；privacy 必填且必须匹配 `privacy_level_options`；brand_content_toggle 必填；没有 description/tags/category/schedule 字段。[S16] | S16 · documented · 2026-12-11 | `[推断]` 元数据由文本层生成；hashtags 直接拼进 title；没有独立 tag 列表。 |
| **AI 披露** | `post_info.is_aigc` | bool；设为 true 时视频描述带 **“Creator labeled as AI-generated”** 标签。[S16] | S16 · documented · 2026-12-11 | `[推断]` AMR 生成的写实内容应显式传 `true`；不要依赖未设置的默认值。 |
| **AI 披露（策略/UI）** | App 的 “AI-generated content” 设置；C2PA 自动标签 | 要求 label 所有含现实感图像/音频/视频的 AI 内容；可用 AIGC 标签、caption、sticker 或 description 披露；TikTok 可依据 C2PA/自身效果自动加标，且自动标签不可移除。[S19] | S19 · documented · 2026-12-11 | `[推断]` API 的 `is_aigc` 是最干净的披露路径；Web/App 需 operator 确认。 |
| **verify** | `POST /v2/post/publish/status/fetch/` | `PROCESSING_UPLOAD`/`PROCESSING_DOWNLOAD` → `PUBLISH_COMPLETE` 或 `FAILED` + `fail_reason`；公开可见还要 `publicaly_available_post_id`（官方拼写）或 webhook `post.publish.publicly_available`。[S26] | S26 · 2026-12-09 转引 | `[推断]` `PUBLISH_COMPLETE` 不等于 public；inbox draft 还要创建者在 App 发布。 |

**TikTok 关键 caveat**：Web 面的“720×1280 or higher”没有写方向；1920×1080 横屏是否通过未测试，因此渲染 1080×1920 是工程选择，不是平台硬规则。[S18][S26] API 音频 codec 未文档化，`audio_codecs` 为空表示 unknown，不是 none。[S17][S26]

### 3.4 X

**访问**：OAuth 2.0 user token（PKCE）或 OAuth 1.0a user context；`POST /2/tweets` 需要 `tweet.read tweet.write users.read`；media 端点在其 OpenAPI security 中列了 `media` scope。[S21][S26] v2 chunked 流程是 initialize → append → finalize → STATUS → `POST /2/tweets`；`command=INIT/APPEND/FINALIZE` 是旧协议，不要用。[S26]

| 交付面 | 原生字段 / 端点 | 文档化约束 | 证据 | AMR 适配（推断） |
| --- | --- | --- | --- | --- |
| **source** | `POST /2/media/upload/initialize` → `/{id}/append` → `/{id}/finalize` | initialize 传 `media_type`、`total_bytes`、`media_category=tweet_video`；append 每段 ≤8 MB（base64 JSON ≤4 MB），index 0–9999；无 pull 字段。[S20] | S20 · documented · 2026-12-11 | AMR 产物本地文件分片上传；不能把 AMR URL 直接交给 X。 |
| **cover** | 无字段 | `CreatePostsRequest` 未见 cover/thumbnail 字段 → `unavailable`。[S21][S26] | S21 · documented · 2026-12-11；S26 转引 | `[推断]` 不要为 X 生成“封面”交付件；只能依赖视频首帧/播放器表现。 |
| **clip** | `media_category=tweet_video` | MP4/MOV/WebM/MPEGTS；H.264 推荐；≤60 fps；aspect 1:3–3:1；PAR 1:1；YUV 4:2:0；AAC-LC、mono/stereo；尺寸 32×32–1280×1024（与 1080p 说法冲突）；默认 20 min/512 MB，Premium 6 h/16 GB；推荐 1280×720/720×1280/720×720。[S20] | S20 · documented · 2026-12-11 | `[推断]` video t2v/i2v 输出 16:9 或 9:16，优先 1280×720/720×1280；不要默认 1080×1920 可通过。 |
| **captions** | `media_category=subtitles` → `POST /2/media/subtitles` | SRT only；≤1 MB；1 MB segment；`subtitles.language_code` 必须匹配 `^[A-Z]{2}$`；`media_category` 为 TweetVideo/AmplifyVideo。[S20][S21] | S20/S21 · documented · 2026-12-11 | `[推断]` 外部生成带 timing 的 SRT；理解模型可辅助 QA，但不是专用定时 ASR 工件。 |
| **chapters** | 无 | 无章节字段 → `unavailable`。[S26] | S26 · 2026-12-09 转引 | `[推断]` 不生成章节交付件。 |
| **metadata** | `text`、`made_with_ai`、`paid_partnership`、`reply_settings`、`nullcast`、`community_id`、`for_super_followers_only`、`geo`、`poll` | text 280 weighted（NFC；emoji/CJK 计 2；URL 计 23）；`made_with_ai` 为 bool：“Disclose that the tweet contains AI-generated media”；`paid_partnership` 为 bool；无 title/description/tags/category。[S21] | S21 · documented · 2026-12-11 | `[推断]` 正文可由文本层生成；标签只能作为正文内 hashtag，不是独立字段。 |
| **AI 披露** | `made_with_ai` | bool；CreatePostsRequest 字段；描述为披露“contains AI-generated media”。[S21] | S21 · documented · 2026-12-11 | `[推断]` 生成式视频/音频默认传 true；否则为 false。 |
| **verify** | `processing_info.state`；`POST /2/tweets`；app-only GET | `pending/in_progress/succeeded/failed`，按 `check_after_secs` 轮询；finalize 成功不等于 post 成功；`POST /2/tweets` 201 + id；公开性用 app-only `GET /2/tweets/{id}` 检查 attachments.media_keys。[S26][S27] | S26/S27 · 2026-12-09 转引 | `[推断]` 三层：Transferred / Processed / Post accepted；公开性还受 protected/nullcast 等影响。 |

**X 关键 caveat**：`max_bytes` / `max_duration_seconds` 在 `platforms/x.json` 为 `null`，因为上限取决于发帖账号的 Premium/verified 状态，不是 developer plan。[S20][S26] 尺寸冲突未解决：1920×1080 与 1080×1920 都未证明可上传；保守使用 1280×720/720×1280。[S20]

### 3.5 Pornhub

**访问裁决**：没有公开官方上传 API；`platforms/pornhub.json` 的 `api.documented=false`，`docs_url` 指向官方 Web 上传帮助，而不是 API。[S26] 只有登录后的 Web uploader；需要 verified creator；身份、年龄、同意、业务验证全部 `operator_required`。[S22][S26]

| 交付面 | 原生字段 / 端点 | 文档化约束 | 证据 | AMR 适配（推断） |
| --- | --- | --- | --- | --- |
| **source** | Web uploader 的 file picker / drag-and-drop | 选本地文件；URL upload 只在 Playbook §2.1 被提到，没有协议、认证、大小、超时说明 → `unavailable`，不得推断 endpoint。[S26] | S26 · 2026-12-09 转引 | `[推断]` AMR 产物只能由 operator 手动选文件上传；不做自动 endpoint。 |
| **cover** | 上传页/Video Manager 的 “Upload Custom Thumbnail” | 图片必须是 **640×360 px**；文字/logo/水印 ≤1/3；不允许边框（2022-05 起）；不允许虚假 UI/play button；缩略图动作必须出现在视频中；封面单独审核，可能视频上线后 24–48 h 才通过。[S23] | S23 · documented · 2026-12-11 | `[推断]` image t2i 生成 16:9 母版后精确缩放到 640×360；不要生成带边框/假 play button 的图。 |
| **cover（格式/字节）** | 同上 | 官方页面只给 640×360 px；**格式与字节上限未文档化** → `unavailable`。[S23] | S23 · documented · 2026-12-11 | `[推断]` 用 JPEG/PNG 小文件是工程选择，不是官方承诺；运行时以 uploader 报错为准。 |
| **clip** | Web uploader | AVI/WMV/MP4/MPG/MOV；最小 11 MB；最大 10 GB（How To Upload）vs 50 GB（Video Specs）；30–60 fps；bitrate min 1500 kb/s、推荐 8000 kb/s；16:9；1920×1080 推荐；H.264/H.265 “preferable”；**最大时长未文档化**。Shorties 是 9:16 的单独 surface（S26），不是主上传的 16:9 规格。[S22][S24][S26] | S22/S24 · documented · 2026-12-11；Shorties 为 S26 转引 | `[推断]` video t2v/i2v 输出 16:9、1080p、H.264，再控制到 ≥11 MB；不要依赖 10 GB/50 GB 中任一个作为硬保证。 |
| **captions** | 无创建者上传 | Closed Captioning 是平台策展分类；没有创建者字幕上传说明 → `unavailable`。[S25][S26] | S26 · 2026-12-09 转引 | `[推断]` 不生成字幕交付件；若有字幕需求，只能评估平台侧策展，不能承诺。 |
| **chapters** | Action Tags | Action Tags 由系统生成/在 Video Manager 操作；没有可编辑 chapter 字段。[S26] | S26 · 2026-12-09 转引 | `[推断]` 不生成章节交付件。 |
| **metadata** | Web form：title、description、categories、tags、pornstar tags、performers、visibility、schedule、Sponsored content | title 65（Playbook/How to Format）vs 100（Video Titles）；description 可编辑但长度未文档化；categories 4 vs 8；tags 2–16 且提交后不可改（更正只能邮件 Model Support）；pornstar tags ≤4；performers ≤7；visibility Public/Unlisted/Private；schedule 不早于 12 h、不晚于 3 个月；Sponsored content 是付费披露，不是 AI 披露。[S22][S26] | S22 · documented · 2026-12-11；冲突/上限为 S26 转引 | `[推断]` 标题/标签/分类由文本层生成，但必须人工核对 banned-word 与画面一致性；tags 提交后不可改，先审后传。 |
| **AI 披露** | **无专门字段** | 公开上传页列出的字段中没有 AI disclosure；Community Guidelines 明确适用于 AI-generated content，并禁止未经同意的 likeness/deepfake、真实感篡改语音/行为等；披露只能通过标题/描述文字，且不是原生字段。[S25][S22] | S25/S22 · documented · 2026-12-11 | `[推断]` 按 `unavailable` 处理原生字段；合规判断与文字披露 `operator_required`，不能声称有 checkbox。 |
| **verify** | Web UI | “your video has been uploaded successfully” 通知；Video Manager 出现且转码完成（24–48 h，SD 先于 HD）；公开页 `view_video.php?viewkey=` 在审核后 live；HTTP 200 不算公开成功（Unlisted 也 200）。[S22][S27] | S22 · documented · 2026-12-11；分层为 S27 转引 | `[推断]` 三层：Transferred / Processed / Public；没有 API 轮询，只能 operator 读 UI。 |

**Pornhub 关键 caveat**：`platforms/pornhub.json` 的 `video_codecs: []` 与当前 How To Upload 页面“H.264/H.265 preferable”不一致；本报告记录当前页面证据，但不修改 JSON。[S22][S26] 最大文件 10 GB vs 50 GB、标题 65 vs 100、分类 4 vs 8 都未解决；工程上取保守值并在运行时读 uploader。[S22][S24][S26]

## 4. 横向矩阵：cover（尺寸/格式/字节）

| 平台 | 尺寸 | 宽高比 | 格式 | 字节上限 | 证据 |
| --- | --- | --- | --- | --- | --- |
| **YouTube** | 视频封面建议 3840×2160（最小宽 640）；Shorts 建议 2160×3840（最小高 640） | 16:9（视频）；9:16（Shorts） | JPG/PNG；API MIME `image/jpeg`/`image/png`/`application/octet-stream` | API ≤50 MiB；Movies 2 MiB；min 4 bytes；Desktop 50 MB | S3/S4 · documented · 2026-12-11 |
| **Vimeo** | 建议与视频完全相同（例 1280×720） | 跟随视频；任意比例 | API：JPEG/PNG；UI：JPG/JPEG/GIF/BMP/TIFF/PNG；不支持 animated GIF | **未文档化 → `unavailable`** | S10/S12 · documented · 2026-12-11 |
| **TikTok** | **无图片尺寸**；API 只选帧（ms） | API 无；Web cover 无公开比例 | API 无图片格式；Web 可选 cover image，但格式未文档化 | API 无字节字段；Web 未文档化 | S16/S18 · documented · 2026-12-11 |
| **X** | 无 cover 字段 | — | — | — | S21/S26 · documented · 2026-12-11 |
| **Pornhub** | **640×360 px** | 16:9 | **未文档化 → `unavailable`** | **未文档化 → `unavailable`** | S23 · documented · 2026-12-11 |

**结论**：只有 YouTube、Vimeo、Pornhub 有可上传的封面图路径；TikTok 是“选帧”而不是“传图”；X 没有封面。Pornhub 的 640×360 是唯一一个精确到像素的硬要求。

## 5. 横向矩阵：clip（容器/编码/宽高比/时长/分辨率/字节）

| 平台 | 容器 | 视频编码 | 宽高比 | 分辨率 | 时长 | 字节 |
| --- | --- | --- | --- | --- | --- | --- |
| **YouTube** | MP4、MOV、MPEG、MPG、MPEGPS、AVI、WMV、FLV、3GP、WebM | H.264 推荐；也列 HEVC、MPEG-1/2、ProRes、DNxHR、CineForm | 无公开硬 gate；16:9 长视频建议、方/竖 Shorts | 无公开硬上限；方/竖 ≤3 min 自动 Shorts | 12 h 或 256 GB 取小；未验证 15 min | 256 GiB（API） |
| **Vimeo** | MP4、MOV 首选；其它可能接受 | H.264 ≤4K、H.265 ≤8K、ProRes 422 HQ | 任意；正确显示 | 推荐 1080p 10–20 Mbps（S26） | 24 h | 300 GB（API）；Help 建议 <200 GB |
| **TikTok API** | MP4（推荐）、MOV、WebM | H.264（推荐）、H.265、VP8、VP9 | 无比例规则；每边 360–4096 px | 每边 360–4096 px；23–60 fps | ≤10 min（creator 上限可能更低） | ≤4 GB |
| **TikTok Web** | MP4、WebM | 未文档化 | “720×1280 or higher”；方向未写 | ≥720×1280 | ≤30 min | <10 GB |
| **TikTok App** | 未文档化 | 未文档化 | 未文档化 | 未文档化 | ≤60 min（App 录制 ≤10 min） | 未文档化 |
| **X** | MP4、MOV、WebM、MPEGTS | H.264 推荐 | 1:3–3:1（must）；16:9/1:1 推荐 | 32×32–1280×1024（与 1080p 说法冲突）；推荐 1280×720/720×1280 | 默认 20 min；Premium 6 h | 默认 512 MB；Premium 16 GB |
| **Pornhub** | AVI、WMV、MP4、MPG、MOV | H.264/H.265 “preferable” | 16:9 | 1920×1080 推荐 | 未文档化 | min 11 MB；10 GB vs 50 GB |

**结论**：AMR 视频模型常见的 5–30 s、720p 输出不能直接满足任何平台的“长视频”上限；工程上必须做多段拼接、重编码和字节/时长校验。TikTok 与 X 的时长/字节上限是账号或 surface 相关，`null` 不代表无限。

## 6. 横向矩阵：captions

| 平台 | 原生表示 | 格式 | 大小/时序限制 | 端点/字段 | 证据 |
| --- | --- | --- | --- | --- | --- |
| **YouTube** | 独立 caption track，每语言一条 | SRT、SBV/SUB、WebVTT、TTML/DFXP、SCC、SAMI 等 | ≤20 MiB；必须含 timing；name ≤150 UTF-8 bytes | `captions.insert`（multipart；`snippet.videoId/language/name`） | S8/S26 · documented · 2026-12-11 |
| **Vimeo** | 独立 text track | **WebVTT only** | 字节上限未文档化；每语言一条 active | `POST {texttracks_uri}` → `PUT {link}` → `PATCH active=true`；type=subtitles/captions/descriptions/metadata | S11 · documented · 2026-12-11 |
| **TikTok** | **无** | — | — | `post_info` 无 subtitle/caption | S16 · documented · 2026-12-11 |
| **X** | 独立 subtitle media | **SRT only** | ≤1 MB；1 MB segment；`language_code ^[A-Z]{2}$` | `media_category=subtitles` → `POST /2/media/subtitles` | S20/S21 · documented · 2026-12-11 |
| **Pornhub** | **无创建者上传** | — | — | Closed Captioning 平台策展 | S25/S26 · documented · 2026-12-09 转引 |

**结论**：YouTube、Vimeo、X 有原生字幕路径；TikTok、Pornhub 没有。AMR 的 `speech` 模型是 TTS（生成语音），不是 ASR（转写/对齐），因此不能把“有 speech 模型”当成“能生成字幕”。

## 7. 横向矩阵：metadata

| 平台 | 标题/正文 | 描述 | 标签/分类 | 其他 | 证据 |
| --- | --- | --- | --- | --- | --- |
| **YouTube** | title ≤100 | description ≤5000 | tags 总长 ≤500 字符；categoryId | privacy、publishAt、madeForKids、license、paid placement、containsSyntheticMedia | S2 · documented · 2026-12-11 |
| **Vimeo** | name ≤128 | description ≤5000 | tags 独立方法；无 category 字段 | privacy、content_rating、license、locale、review_page、hide_from_vimeo | S9/S26 · documented · 2026-12-11 |
| **TikTok** | title/caption ≤2200 UTF-16（含 hashtags/mentions） | 无独立 description | 无独立 tag/category；hashtags 在 caption 内 | privacy（必填）、disable_duet/stitch/comment、brand_content_toggle/brand_organic_toggle、is_aigc | S16 · documented · 2026-12-11 |
| **X** | text 280 weighted | 无 | 无 | made_with_ai、paid_partnership、reply_settings、nullcast、community_id、geo、poll | S21 · documented · 2026-12-11 |
| **Pornhub** | title 65 vs 100 | 有，长度未文档化 | categories 4 vs 8；tags 2–16（提交后不可改）；pornstar tags ≤4 | performers ≤7；visibility；schedule；Sponsored content | S22/S26 · documented · 2026-12-11 |

**结论**：YouTube/Vimeo 的元数据面最宽；TikTok 把“描述/标签”压进 caption；X 只有正文；Pornhub 的标签提交后不可逆、分类数量有冲突，必须先人工核对。

## 8. AI 内容披露矩阵

| 平台 | 原生字段 / Web control | 值/行为 | 读回/verify | 策略要求 | 证据 |
| --- | --- | --- | --- | --- | --- |
| **YouTube** | `status.containsSyntheticMedia`；Studio “AI use” | bool；写入 `videos.insert`/`videos.update`；写响应回显，**`videos.list` 不返回** | API 不能 list 读回；Studio/operator 复核 | 现实感 A/S 内容、AI 音乐作为主焦点等需披露；C2PA/内部检测可自动加标 | S2/S7 · documented · 2026-12-11 |
| **Vimeo** | Web checkbox：**“Includes AI-generated content that appears real”** + Audio/Visuals | 无已文档化 API 字段；UI 可上传时或之后设置 | 无 API 字段；只能 UI/页面标签复核 | 现实感合成/改写需披露；明显非现实/动画/纯 production assistance 可豁免；未披露可能被主动加标 | S14/S15 · documented · 2026-12-11 |
| **TikTok** | `post_info.is_aigc`；App “AI-generated content” | bool；true → 描述带 “Creator labeled as AI-generated” | status fetch 不返回该字段；App/描述复核 | 现实感 AI 图像/音频/视频需 label；可用标签、caption、sticker、description；C2PA 可自动加标且不可移除 | S16/S19 · documented · 2026-12-11 |
| **X** | `made_with_ai` | bool；CreatePostsRequest 描述为 “Disclose that the tweet contains AI-generated media” | 未见读回字段；以 Post 正文/UI 复核 | 本报告未读取 X 的独立 AI 政策页；不评价其政策细节 | S21 · documented · 2026-12-11 |
| **Pornhub** | **无专门字段** | 无 checkbox/字段；只能标题/描述文字 | 无 API；UI 人工复核 | Community Guidelines 适用于 AI-generated content；禁止未经同意的 likeness/deepfake、真实感篡改语音/行为等 | S25/S22 · documented · 2026-12-11 |

**结论**：五个平台里只有 YouTube、TikTok、X 有可写的原生 AI 披露字段；Vimeo 只有 Web control；Pornhub 没有原生字段。任何“Pornhub 有 AI checkbox”或“Vimeo API 可写 AI 标签”的说法都是发明。

## 9. 来源表

> 访问日期是本报告实际读取页面的日期。标 “repo 转引” 的条目来自工作树 JSON/MD 内嵌的官方 URL 与 2026-12-09 访问记录，本报告未重新抓取该 URL。

| ID | URL | 访问日期 | 用途 | 标签 |
| --- | --- | --- | --- | --- |
| S1 | https://developers.google.com/youtube/v3/docs/videos/insert | 2026-12-11 | `videos.insert` 的 256 GiB、MIME、writable parts、quota、scopes | documented |
| S2 | https://developers.google.com/youtube/v3/docs/videos | 2026-12-11 | Video resource：title/description/tags/category/status/containsSyntheticMedia/contentDetails | documented |
| S3 | https://developers.google.com/youtube/v3/docs/thumbnails/set | 2026-12-11 | 封面 50 MiB、Movies 2 MiB、MIME、Shorts 处理顺序、scopes | documented |
| S4 | https://support.google.com/youtube/answer/72431?hl=en | 2026-12-11 | 封面尺寸建议、最小宽/高、JPG/PNG、Desktop/Mobile 字节、资格 | documented |
| S5 | https://support.google.com/youtube/answer/71673?hl=en | 2026-12-11 | 15 min 默认、256 GB/12 h 取小 | documented |
| S6 | https://support.google.com/youtube/answer/15424877?hl=en | 2026-12-11 | 3 min Shorts、方/竖分类、>1 min claim block | documented |
| S7 | https://support.google.com/youtube/answer/14328491?hl=en | 2026-12-11 | GenAI 披露策略、Studio “AI use”、自动标签 | documented |
| S8 | https://developers.google.com/youtube/v3/docs/captions/insert | 2026-12-11 | 字幕 20 MiB、timing、snippet、scopes | documented |
| S9 | https://developer.vimeo.com/api/upload/videos | 2026-12-11 | 300 GB/24 h、tus/post/pull、scopes、metadata | documented |
| S10 | https://developer.vimeo.com/api/upload/thumbnails | 2026-12-11 | 封面资源、PUT JPEG/PNG、active、帧生成 | documented |
| S11 | https://developer.vimeo.com/api/upload/texttracks | 2026-12-11 | WebVTT only、text track types、active、错误 | documented |
| S12 | https://help.vimeo.com/hc/en-us/articles/12426471350289-How-to-change-the-thumbnail-image-for-my-video | 2026-12-11 | UI 封面格式、同尺寸建议、alpha 要求 | documented |
| S13 | https://help.vimeo.com/hc/en-us/articles/12426058107409-About-preparing-video-file-for-upload | 2026-12-11 | MP4/MOV 首选、任意比例、<200 GB 建议、24 h | documented |
| S14 | https://help.vimeo.com/hc/en-us/articles/25551485186833-About-disclosing-videos-as-AI-generated-or-AI-enhanced | 2026-12-11 | Vimeo AI 披露策略 | documented |
| S15 | https://help.vimeo.com/hc/en-us/articles/40699250643345-How-to-label-my-videos-to-indicate-they-contain-AI-generated-or-AI-enhanced-content | 2026-12-11 | Vimeo Web checkbox、Audio/Visuals、标签位置 | documented |
| S16 | https://developers.tiktok.com/doc/content-posting-api-reference-direct-post | 2026-12-11 | Direct Post `post_info`、`is_aigc`、cover timestamp、privacy、scopes | documented |
| S17 | https://developers.tiktok.com/doc/content-posting-api-media-transfer-guide | 2026-12-11 | FILE_UPLOAD/PULL_FROM_URL、分片、video restrictions | documented |
| S18 | https://www.tiktok.com/support/faq_detail?id=7581820704895703564 | 2026-12-11 | Web Studio 上传限制、Cover 选择 | documented |
| S19 | https://www.tiktok.com/support/faq_detail?id=7636670084747893268 | 2026-12-11 | TikTok AIGC 定义、标签、App 设置、C2PA | documented |
| S20 | https://docs.x.com/x-api/media/quickstart/best-practices | 2026-12-11 | X 视频/字幕/图片限制、推荐规格、size/duration | documented |
| S21 | https://docs.x.com/x-api/posts/create-post | 2026-12-11 | CreatePostsRequest：`made_with_ai`、`paid_partnership`、text、无 cover 字段 | documented |
| S22 | https://help.pornhub.com/hc/en-us/articles/4419870696083-How-To-Upload-Videos | 2026-12-11 | Pornhub 上传流程、11 MB/10 GB、16:9、1080p、H.264/H.265、8 categories、Sponsored content、schedule | documented |
| S23 | https://help.pornhub.com/hc/en-us/articles/4419860087955-How-to-Add-a-Custom-Thumbnail | 2026-12-11 | Pornhub 封面 640×360、1/3 规则、无边框、审核 | documented |
| S24 | https://help.pornhub.com/hc/en-us/articles/4419859542419-Video-Specs | 2026-12-11 | Pornhub 50 GB、30–60 fps、16:9、1080p | documented |
| S25 | https://help.pornhub.lifestyle/hc/en-us/articles/4419900587155-Community-Guidelines | 2026-12-11 | Pornhub AI-generated content 政策、同意/likeness 限制 | documented |
| S26 | `platforms/*.json`（工作树；内嵌官方 URL 与 2026-12-09 访问记录） | 2026-12-09（转引） | 平台 profile、冲突、surface、success 分层、Pornhub Playbook/验证细节 | environment_observed |
| S27 | `docs/platforms/*.md`（工作树） | 2026-12-09（转引） | 每平台 lifecycle、deliverables、success evidence、fallback | environment_observed |
| S28 | `/fast/scratch/opendesign/open-design/apps/daemon/src/media/models.ts` | 2026-12-11 | AMR 媒体模型注册表：image/video/audio、caps、aspects、lengths | environment_observed |
| S29 | `/fast/scratch/opendesign/open-design/apps/daemon/src/routes/vela.ts:1218` | 2026-12-11 | `/api/amr/models` 实时模型目录路由 | environment_observed |
| S30 | `/fast/scratch/opendesign/open-design/PRIVACY.md:122`、`CHANGELOG.md:19` | 2026-12-11 | AMR 是 OpenDesign 官方 first-party 模型服务；0.9.0 内置 | environment_observed |

### 9.1 工作树精确引用

| 文件 | 关键行 | 用途 |
| --- | --- | --- |
| `platforms/youtube.json` | `:21-22` max_bytes/max_duration；`:35` disclosures；`:42` 256 GiB/12 h/15 min | 复核 YouTube profile |
| `platforms/vimeo.json` | `:17-18` 300 GB/24 h；`:35` WebVTT | 复核 Vimeo profile |
| `platforms/tiktok.json` | `:17-18` 4 GB/600 s；`:28-30` API/Web/App surfaces；`:38` Direct Post 字段与 cover 语义 | 复核 TikTok surface 差异 |
| `platforms/x.json` | `:17-18` null 上限；`:29` Premium 相关限制；`:34` 无 cover/title/desc 字段 | 复核 X null 的含义 |
| `platforms/pornhub.json` | `:23-24` 10 GB/null duration；`:32` `api.documented=false`；`:37` 10 vs 50 GB；`:40` 640×360；`:43` 无字幕 | 复核 Pornhub 冲突 |
| `docs/POSTURE.md` | “Evidence labels” 表 | 本报告标签定义 |
| `docs/platforms/README.md` | “Reading rules” | null/GB/三层状态口径 |

## 10. AMR 模型类型适配建议（全部为 `[推断]`，未 wire 实测）

> AMR 是 OpenDesign 的官方 first-party 模型服务[S30]。静态注册表把媒体分成 `image` / `video` / `audio`，audio 再分 `music` / `speech` / `sfx`（`apps/daemon/src/media/models.ts:8-9`）。可用的实时模型以 `/api/amr/models` 为准[S29]；本节的 id 只是注册表示例，不代表当前账号/工作区 entitlement。

| 平台 | cover 生成 | clip 生成 | 音频 | captions | 适配理由 |
| --- | --- | --- | --- | --- | --- |
| **YouTube** | image t2i/i2i，16:9 或 9:16 | video t2v/i2v，16:9 或 9:16；多段拼接 | music + speech + sfx | **QA 可选**：理解模型；定时轨需外部 ASR/人工确认 | 长视频/Shorts 双形态；AI 音乐若成为主焦点会触发披露 |
| **Vimeo** | image t2i/i2i，16:9 | video t2v/i2v，16:9 | music + speech | **QA 可选**；WebVTT 需外部生成并确认 | API 接受任意比例，但 16:9 最稳 |
| **TikTok** | image t2i/i2i，9:16 | video t2v/i2v，9:16；≤10 min/≤4 GB | music + speech + sfx | **QA 可选**；平台无字幕字段 | 原生 `is_aigc` 可直接披露 |
| **X** | **不需要**（无 cover 字段） | video t2v/i2v，16:9/9:16/1:1；≤20 min 默认 | music + speech | **QA 可选**；SRT 需外部生成并确认 | 正文 280；`made_with_ai` 可披露 |
| **Pornhub** | image t2i/i2i，16:9 母版 → 精确 640×360 | video t2v/i2v，16:9、1080p | music + speech | **QA 可选**；无创建者字幕上传 | 只能 operator Web 上传；无 AI 字段 |

### 10.1 注册表里可用的示例 id（`environment_observed`，非 entitlement）

- **image**：`vela/gpt-image-2`、`vela/nano-banana-2`、`vela/seedream-5.0`（caps `t2i`/`i2i`）。来源：`models.ts:87` [S28]。
- **video**：`vela/doubao-seedance-2-0-260128`、`doubao-seedance-2-0-260128`（`t2v`/`i2v`/`audio`）、`openrouter/google/veo-3.1`（`t2v`/`i2v`/`audio`）、`sora-2`（`t2v`）。来源：`models.ts:161` [S28]。
- **music**：`suno-v5`、`lyria-2`；**speech**：`elevenlabs-v3`、`minimax-tts`；**sfx**：`elevenlabs-sfx`。来源：`models.ts:206` [S28]。
- **aspects**：`MEDIA_ASPECTS = ['1:1','16:9','9:16','4:3','3:4']`；**video lengths**：`[3,5,8,10,15,30]` 秒；**audio durations**：`[5,10,15,30,60,120]` 秒。来源：`models.ts:230-232` [S28]。

### 10.2 工程后果（`[推断]`）

1. **时长不匹配**：video 模型注册表的可选长度是 3–30 s，而 YouTube 12 h、Vimeo 24 h、TikTok 10 min、X 20 min、Pornhub 无上限。任何“生成一条完整视频”都需要多段生成 + 拼接 + 重编码。
2. **封面不是所有平台都需要**：X 无 cover 字段；TikTok API 只能选帧；给这两个平台生成“封面图”是无效交付。
3. **生成与理解必须分开**：`speech` 是 TTS，不是 ASR；`/v1/models` 中的音频/视频理解模型可辅助字幕草稿与 QA，但不能被当作已验证的定时 ASR 工件。字幕仍需外部转写/对齐或人工确认，并做本地时间轴校验。
4. **写实内容默认触发披露**：YouTube `containsSyntheticMedia`、TikTok `is_aigc`、X `made_with_ai` 都应作为生成配置的显式字段，而不是事后补。
5. **Pornhub 不应进入自动发布链**：无 API、需 verified creator、封面/内容人工审核、tags 不可改；只能把 AMR 产物交给 operator。

## 11. 采用 verdict 与集成门禁

| 平台 | verdict | 必须满足的门禁 | 失败时 |
| --- | --- | --- | --- |
| **YouTube** | **采用** | OAuth scope；`privacyStatus` 显式；配额；>15 min/自定义封面需频道验证；Shorts 封面等 processing succeeded | 失败/拒绝读 `status.failureReason`/`rejectionReason`；不要用 201 当公开成功 |
| **Vimeo** | **条件采用** | API app upload access；`upload`+`edit` scopes；Free 账户 support ticket；AI 披露由 operator 在 UI 勾选 | 上传成功但未披露 → 标 `operator_required`；不要声称 API 可写 |
| **TikTok** | **条件采用：inbox draft / 私有 Direct Post** | 未审计 Direct Post 只能 `SELF_ONLY`；posting account 必须 private；5 users/24 h；公开 Direct Post 的 audit 用途不成立 | 公开发布 → `operator_required`；不要把 `PUBLISH_COMPLETE` 当公开 |
| **X** | **采用（短片+文本）** | OAuth user token；Premium/verified 决定 20 min/512 MB 或 6 h/16 GB；SRT ≤1 MB；无 cover/title/desc | 403 “not allowed to post longer than N minutes” 是账号权限，不是重试能解决 |
| **Pornhub** | **不采用 API** | verified creator；身份/年龄/同意/业务验证；Web uploader；人工审核 | 任何自动提交都越权；只能 `operator_required` |

## 12. 未决项与不得发明清单

| 项 | 状态 | 说明 |
| --- | --- | --- |
| YouTube 自定义封面资格 | `operator_required` | Help 说需 verified account；API 文档未承诺所有账号可用。[S4] |
| YouTube `containsSyntheticMedia` 读回 | `unavailable` | `videos.list` 不返回；只能写响应/Studio 复核。[S2] |
| Vimeo 封面字节上限 | `unavailable` | 官方页面未给；不要写成“无限制”。[S10][S12] |
| Vimeo 文本轨字节上限 | `unavailable` | 官方页面未给；不要写成“无限制”。[S11] |
| Vimeo AI 披露 API 字段 | `unavailable` | 已核 API 文档未找到；Web checkbox 是唯一已文档化 control。[S15] |
| TikTok 封面图数值规格 | `unavailable` | API 只选帧；Web 可选图但 Help 未给尺寸/格式/字节。[S16][S18] |
| TikTok API 音频 codec | `unavailable` | Media Transfer Guide 未列；`audio_codecs: []` 表示 unknown，不是 none。[S17] |
| TikTok Direct Post 公开 | `unavailable` | 未审计 SELF_ONLY；audit 用途与本工具不符；公开需 operator。[S26] |
| X 封面/标题/描述/标签/章节 | `unavailable` | CreatePostsRequest 无这些字段。[S21] |
| X 1080p 尺寸 | `unavailable` | 32×32–1280×1024 与 1080p 说法冲突；未 live test。[S20] |
| Pornhub 上传 API | `unavailable` | 无公开官方 API；只有 Web uploader。[S26] |
| Pornhub 字幕 | `unavailable` | 无创建者上传；Closed Captioning 平台策展。[S25][S26] |
| Pornhub AI 披露字段 | `unavailable` | 无专门字段；只能文字披露 + 政策合规，`operator_required`。[S22][S25] |
| Pornhub 缩略图格式/字节 | `unavailable` | 只文档化 640×360 px。[S23] |
| 所有平台的 wire 实测 | `empirically_tested` = 0 | 本报告没有运行 live generation/upload/API；任何“能发”都只是文档+代码证据。 |

## 13. 结论

1. **YouTube 是唯一可以覆盖 source→cover→clip→captions→metadata→verify 全链路的平台**，且 AI 披露有原生 bool 字段；代价是 OAuth、配额、频道验证与 Studio-only 设置。
2. **Vimeo 的媒体 API 很完整，但 AI 披露卡在 Web UI**；如果产品要求“无 operator 的 AI 披露”，Vimeo 只能标 `operator_required`。
3. **TikTok 的 honest route 是 inbox draft**；Direct Post 的公开能力在 audit 前不可用，且 audit 很可能拒绝“utility uploader”用途。`is_aigc` 是它最有价值的原生字段。
4. **X 是短片+文本平台**：没有封面/标题/描述/标签/章节；字幕 SRT ≤1 MB；时长/字节取决于发帖账号的 Premium 状态。不要把 `max_bytes: null` 当无限。
5. **Pornhub 不是 API 目标**：没有公开官方上传 API、没有创建者字幕、没有 AI 披露字段；640×360 封面是唯一精确规格。任何自动化都必须停在 operator 的浏览器会话里。

---

**写入声明**：本文件是本次任务唯一写入；`platforms/*.json` 未修改；未提交；未读取或打印任何密钥；未运行 live generation 或平台 API 调用。
