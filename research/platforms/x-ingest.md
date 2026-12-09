# X 媒体上传官方要求（trndsttr-media / X 分支）

访问日期 **2026-12-09**。当前文档 OpenAPI `info.version: 2.175`。标签：`documented` 官方文档；`environment_observed` 本机只读；`empirically_tested` 本地实际执行；`unavailable` 官方文档/环境不可得。本卡**未上传、未发帖、未提交表单、未探测私有端点**，仅使用 `api.x.com/2` 公开路径。

## 1. 账号层级与鉴权 `[documented]`

- 视频额度跟随**认证用户**的 X Premium/verified（`feature/long_video_upload`），**不看开发者 API 套餐**；上传限制与发帖限制分别执行。
- 当前官方定价为 pay-per-use credits，页面称 **no subscriptions**，未列 Free/Basic/Pro；读取上限 3M Post reads/月，超出走 Enterprise。价格页列 `Content: Manage`、`Media Metadata` 各 **$0.005/request**；上传四端点未单列，账单以 Developer Console 为准。
- 上传鉴权：OAuth 2.0 **user token**，scope `media`；也接受 OAuth 1.0a `UserToken`；无 app-only。`POST /2/tweets` 另需 `tweet.read`、`tweet.write`、`users.read`。
- 速率（Per App / Per User）：initialize/append/finalize `180,000/24h` / `1,875/15min`；simple upload `50,000/24h` / `500/15min`；metadata `50,000/24h` / `500/15min`；subtitles `10,000/24h` / `100/15min`。

## 2. 视频硬限制 `[documented]`

| 项目 | 默认（无 Premium） | X Premium / verified |
|---|---|---|
| Post 视频 | 0.5s–20min；512MB | 0.5s–6h；16GB |
| DM 视频 | 140s；512MB | 10min；1GB |

- 容器 `media_type` 枚举：`video/mp4`、`video/webm`、`video/mp2t`、`video/quicktime`；推荐 MP4 + **H.264 High Profile**。
- 硬约束：YUV 4:2:0、progressive、closed GOP、像素宽高比 1:1、≤60fps；推荐 30/60fps。音频 AAC-LC、mono/stereo；禁用 HE-AAC、5.1。推荐视频 ≥5,000kbps、音频 ≥128kbps。
- 宽高比：推荐 16:9 横/竖、1:1；允许 **1:3–3:1**。分辨率：推荐 1280×720、720×1280、720×720；Premium 可 1080p；但 Advanced 写 **32×32–1280×1024**，与 720×1280、1080p 冲突（见 §6）。
- 每条 Post 最多 20 张图、1 个 GIF 或 1 个视频。

## 3. 原生生命周期与字段 `[documented]`

1. **INIT** `POST https://api.x.com/2/media/upload/initialize`
```json
{"media_type":"video/mp4","total_bytes":123967673,"media_category":"tweet_video"}
```
返回 `data.id`、`media_key`、`expires_after_secs`（示例 86400）。`total_bytes` schema 上限 17,179,869,184（16GB），实际额度在 init/finalize 再校验。
2. **APPEND** `POST /2/media/upload/{id}/append`，multipart：`segment_index=0`、`media=@chunk0.mp4`。原始分片 ≤8MB；JSON base64 分片 ≤4MB；单会话 ≤10,000 段。失败分片可用同一 `segment_index` 重传，会话有效期内即“续传”。
3. **FINALIZE** `POST /2/media/upload/{id}/finalize`；若返回 `processing_info`，轮询 `GET /2/media/upload?media_id={id}&command=STATUS`（`command` 可省），状态 `pending → in_progress → succeeded/failed`。
4. **发帖** `POST https://api.x.com/2/tweets`
```json
{"text":"...","media":{"media_ids":["{video_id}"],"preview_media_id":"{thumb_id}"}}
```
视频超时长返回 **403**：`This user is not allowed to post a video longer than N minutes.` 上传成功不等于发帖成功。
5. **删除**：无公开的上传取消/媒体删除端点；未用会话按 `expires_after_secs` 过期；删除字幕用 `DELETE /2/media/subtitles`。

## 4. 字幕、封面、元数据 `[documented]`

- 字幕文件：`media_category=subtitles`，**SRT、≤1MB**，分片 ≤1MB；先 INIT/APPEND/FINALIZE 得字幕 `media_id`，再：
```json
POST /2/media/subtitles
{"id":"<video_id>","media_category":"TweetVideo",
 "subtitles":{"id":"<srt_id>","language_code":"EN","display_name":"English"}}
```
`media_category` 仅 `TweetVideo` / `AmplifyVideo`；删除 body 为 `{id,media_category,language_code}`。
- 封面：发帖字段 `media.preview_media_id`，文档定义为“asset 用作 preview image 的 media id”。官方**未给封面宽高比、分辨率、最小尺寸**，也无独立 thumbnail 端点；图片限制继承 `tweet_image`：≤5MB，JPG/PNG/GIF/WEBP。上传图片再填 id 为 `[INFERENCE]`，未实测。
- 元数据：`POST /2/media/metadata`，`alt_text.text` **≤1000 字符**；官方数据字典称 alt text 目前**仅图片**，视频无障碍用字幕。可配 `allow_download_status.allow_download`、`sensitive_media_warning`、`content_expiration.timestamp_sec`。

## 5. 本机样本与五目标映射

`empirically_tested`（仅本地 `ffprobe`，无网络）：`141.568000s`、`123967673 bytes`、h264/High、1920×1080、yuv420p、30/1、AAC-LC、48000Hz、2ch、7,005,406 bit/s。时长/大小/帧率/编码/音频合规；1920×1080 与 `1280×1024` 上限冲突。默认账号稳妥输出 1280×720；Premium/verified 可原生 1080p；其余无需重编码。

五目标交付映射（X 列）：
1. **母版**：保留 1080p；平台变体按账号层级 720p/1080p。
2. **平台封装**：MP4 + H.264 High + yuv420p + AAC-LC + 30/60fps；文档未要求 faststart，勿臆造。
3. **字幕**：独立 SRT ≤1MB，按 `subtitles` 上传后关联。
4. **封面/元数据**：`preview_media_id` + ≤5MB 图片；`alt_text` 仅图片。
5. **发布合规**：`media_ids`、`preview_media_id`、`made_with_ai`、`paid_partnership`；受众与审核归平台。

**编辑不能提供**：同意/授权（被摄者、未成年人、音乐/素材许可）、受众声明（公开/受限/广告受众）、权利链、账号所有权/2FA/Premium 状态、平台审核结果；须发布者/人工提供。

## 6. 矛盾、缺口与风险

- **时长/大小**：当前表 20min/512MB、Premium 6h/16GB；2026-09-01 changelog 写默认 **8GB**、Premium **125min**/16GB；X Help 搜索摘要写 Premium **4h**，但 `help.x.com` 直读 **403 Cloudflare**，原文 `unavailable`。
- **分辨率**：Advanced `max 1280×1024` 与推荐 `720×1280`、Premium 1080p 自相矛盾；“1080p 是否被默认账号接受”未实测。
- **字幕**：best-practices 写 **SRT only**，initialize `media_type` 枚举却含 `text/vtt`；保守用 SRT。
- **alt_text**：metadata schema 允许任意 media，数据字典称仅图片；按“仅图片”实现。
- **language_code**：描述 BCP47，pattern 却 `^[A-Z]{2}$`；`EN` 稳妥，完整 BCP47 不可保证。
- **封面**：`preview_media_id` 仅一句描述，无示例/尺寸；属 documented 但行为未实测，需 disposable 账号验证。
- **UI fallback**：官方入口 `https://x.com/compose/post`；登录/2FA/CAPTCHA 为人工边界。Kimi WebBridge → agent-browser → Andypip/ADB 仅为浏览器自动化，不是 API 保证，也不得视为私有端点。

## 来源（均 2026-12-09 核验）

主来源：
1. https://docs.x.com/x-api/media/quickstart/best-practices — `## Size and duration limits`、`## Video specifications and recommendations`、`### Advanced`
2. https://docs.x.com/x-api/media/quickstart/media-upload-chunked — `## Step 1`–`## Step 4`、`## Media categories`
3. https://docs.x.com/x-api/posts/create-post — `CreatePostsMedia`（`preview_media_id`）

补充官方页：
4. https://docs.x.com/x-api/media/create-media-subtitles — `CreateMediaSubtitlesSubtitles`
5. https://docs.x.com/x-api/fundamentals/rate-limits — `Media (8 endpoints)`
6. https://docs.x.com/x-api/getting-started/pricing — `How it works`
7. https://docs.x.com/x-api/fundamentals/data-dictionary — Media `alt_text`（“only be added to images”）

本卡仅覆盖 X 子域，供 parent 合并；未验证整波。
