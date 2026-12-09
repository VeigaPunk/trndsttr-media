# TikTok 视频摄取规格（Web / App vs Content Posting API）

调研日期 2026-12-09；只读检索。未登录、未上传、未提交表单。标注：documented=官方页面原文；environment_observed=本次页面读取/跳转；empirically_tested=无（未做任何上传）；unavailable=官方未公布。

## 1. 四通道速览

| 通道 | 容器/编码 | 时长 | 大小 | 分辨率/画幅 | 帧率 |
|---|---|---|---|---|---|
| App 内录制 | 未公布 | 最长 10 分钟 | 未公布 | 未公布 | 未公布 |
| App 内上传 | 未公布 | 最长 60 分钟 | 未公布 | 未公布 | 未公布 |
| Web（TikTok Studio） | MP4 或 WebM | 最长 30 分钟 | <10 GB | ≥720x1280 | 未公布 |
| Content Posting API | MP4 / QuickTime / WebM；H.264（推荐）、H.265、VP8、VP9 | ≤10 分钟（账号实际为 3/5/10 分钟，Direct Post 以 creator_info 为准） | ≤4 GB | 每边 360–4096 px | 23–60 fps |

App 录制/上传时长来自帮助中心 Camera tools「Video length」；Web 四项来自帮助中心「Creator tools on TikTok」→「Upload」；API 全部来自 Media Transfer Guide「Video restrictions」。

## 2. 官方口径的关键区分

- **Web 与 API 不是一套限制**：Web 是 30 分钟 / 10 GB / MP4+WebM / 720x1280；API 是 10 分钟 / 4 GB / MP4+QuickTime+WebM / 每边 360–4096 px / 23–60 fps。不能用 Web 数字校验 API，反之亦然。
- **App 上传是第三套**：帮助中心只写 60 分钟，没有容器、编码、大小、分辨率、帧率口径；不要拿第三方“72 MB/287 MB”当官方值。
- **画幅比无硬性官方限制**：所查帮助中心与 API 页面均未给 aspect ratio。Web 的 720x1280 下限隐含竖屏；API 只约束像素边长。9:16 / 1080x1920 是行业默认，不是这两页的强制项。
- **未公布项**：API 的音频编码、最低时长、码率；Web 的编码/帧率/码率；App 上传的格式与大小。API 的 fail_reason 有 `file_format_check_failed`、`duration_check_failed`、`frame_rate_check_failed`、`picture_size_check_failed`，说明服务端会校验，但阈值只以上表为准。

## 3. Content Posting API 生命周期（documented）

- **Direct Post**：`POST https://open.tiktokapis.com/v2/post/publish/video/init/`，scope `video.publish`，直接发布；返回 `publish_id` 与 `upload_url`。
- **草稿上传**：`POST https://open.tiktokapis.com/v2/post/publish/inbox/video/init/`，scope `video.upload`，用户收到 inbox 通知后自行编辑发布。
- **传输方式**：`source=FILE_UPLOAD` 或 `PULL_FROM_URL`。
- **分片规则**：`total_chunk_count = floor(video_size/chunk_size)`；每片 5–64 MB，末片可大于 `chunk_size`（至多 128 MB）；总大小 <5 MB 必须整片；>64 MB 必须多片；1–1000 片；必须顺序上传。
- **PUT 上传**：使用返回的完整 `upload_url`（含 query）；请求头 `Content-Type: video/mp4 | video/quicktime | video/webm`、`Content-Length`、`Content-Range: bytes {first}-{last}/{total}`。201=全部完成，206=还有分片；响应头 `Content-Range: bytes 0-{UPLOADED_BYTES}/{TOTAL}` 可判断续传位置；`upload_url` 1 小时内有效。
- **状态/收尾**：`POST /v2/post/publish/status/fetch/`（30 次/分钟）；webhooks：`post.publish.complete`、`post.publish.failed`、`post.publish.inbox_delivered`、`post.publish.publicly_available`、`post.publish.no_longer_publicaly_available`；取消 `POST /v2/post/publish/cancel/`（尽力而为）。失败原因含 `internal`、`video_pull_failed`、`publish_cancelled`、`auth_removed`、`spam_risk_too_many_posts`。公开帖需过审后才返回 `post_id`，审核通常 1 分钟内、偶发数小时。
- **PULL_FROM_URL**：域名或 URL prefix 必须先在开发者后台验证所有权；仅 https；不得 3xx 重定向；下载任务 1 小时超时；入口带宽约 100 Mbps。
- **元数据**：`title` ≤2200 UTF-16 runes；`privacy_level` 必须取自 `creator_info/query/` 的 `privacy_level_options`；`video_cover_timestamp_ms`（默认首帧）；`disable_duet`、`disable_stitch`、`disable_comment`；`brand_content_toggle`、`brand_organic_toggle`；`is_aigc`。
- **文案/权利**：无独立字幕文件字段，`title` 即帖子文案；Content Sharing Guidelines 禁止水印/品牌叠加，商业内容需对应 brand toggle。
- **审核/配额**：未审核 client 只能 `SELF_ONLY`，24 小时内最多 5 个用户发帖；审核后仍有 creator cap 与约 15 posts/day/creator；init 接口 6 次/分钟/用户，creator_info 20 次/分钟；上传端点 24 小时内最多 5 个 pending shares；429 为限流。
- **照片**：仅 `/v2/post/publish/content/init/`、`PULL_FROM_URL`；最多 35 张；WebP/JPEG；每张 ≤1080p、≤20 MB；`title` ≤90、`description` ≤4000 UTF-16 runes。

## 4. 样例文件适配（父级观测，未由本 scout 复测）

样例：1920x1080、H.264 High、yuv420p、30 fps、AAC-LC 48 kHz 立体声、141.568 s、123,967,673 bytes。

- **API**：全项合规——H.264；30 fps∈[23,60]；1920/1080∈[360,4096]；141.6 s<180 s；约 118.2 MiB<4 GB。无需转码；容器若已是 MP4 可直接传。分片示例：`chunk_size=10000000` → `total_chunk_count=12`，末片 13,967,673 bytes。
- **Web**：MP4、<30 分钟、<10 GB 合规；但 1080（高）<1280，不满足文档的 720x1280 下限（是否强制执行未测）。走 UI 需补成 1080x1920（pad 或裁剪），或改走 API。
- **App**：141.6 s<60 分钟，时长合规；格式/大小官方无口径。

## 5. 摄取侧处理建议

- API 优先：原生接受则不重编码；仅当容器不在 mp4/quicktime/webm 时 remux。
- Web UI 兜底才做竖屏归一化；>30 分钟才切片。
- H.264 High/yuv420p/AAC-LC 是安全组合，但官方只把 H.264 标为推荐，未要求 profile/level/pix_fmt/音频编码。
- 预检用 `ffprobe` 读 `width,height,r_frame_rate,duration,format_name`，不要为 API 重编码。

## 6. UI 兜底路径

- 官方入口：`https://www.tiktok.com/tiktokstudio/upload`；本次只读访问被重定向到登录页（environment_observed）。App 路径为「Add post + → Upload」。
- 需实测的控件：文件选择/拖拽区、时长与大小提示、封面、隐私、Duet/Stitch/Comment。
- 成功条件：Studio 内容列表或个人主页出现该帖子，而非 HTTP 200 或进度 100%。登录与 CAPTCHA 是人工边界。

## 7. 来源（官方，2026-12-09 读取）

1. Media Transfer Guide —「File upload」「Work with chunks」「Pull from URL」「Video restrictions」：https://developers.tiktok.com/docs/en/content-posting-api-media-transfer-guide#video_restrictions
2. Direct Post —「Initialize the posting request」「Send Video to TikTok Servers」「Error codes」：https://developers.tiktok.com/docs/en/content-posting-api-reference-direct-post
3. TikTok Help Center（同一站点两页）：
   - 「Creator tools on TikTok」→「Upload」（Web）：https://www.tiktok.com/support/faq_detail?id=7581820704895703564
   - 「Camera tools」→「Video length」（App）：https://www.tiktok.com/support/faq_detail?id=7581821547946580492

## 8. 未知与风险

- 本次无 empirically_tested；4 GB/10 分钟等均为文档值。
- App 60 分钟上传可能是灰度；Web 30 分钟与 App 60 分钟官方口径不一致。
- API 是否接受 1920x1080 横屏：文档只限像素、未限画幅；UI 可能加黑边，需实测。
- 移动端文件大小、音频编码、最低时长无官方来源。
- 区域/账号等级可能影响 `max_video_post_duration_sec` 与 Web 上传 UI。
