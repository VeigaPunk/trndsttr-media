# TikTok Content Posting API（只读研究 lane）

**读取日期 2026-12-09。** 标签口径：`documented`＝官方文档本次直读；`environment_observed`＝父级 tower-plan 样本参数/本次 HTTP 读取；`empirically_tested`＝无（无 app 凭据，未发任何 POST/PUT，未上传）；`unavailable`＝官方 API 无此能力。API 为 v2，各页 Last updated 2026-11-25～11-30。

## 1. 端点、scope、模式

| 目标 | 端点（POST） | scope | 关键差异 |
|---|---|---|---|
| 视频直发 | `/v2/post/publish/video/init/` | `video.publish` | 必带 `post_info`（标题/隐私/互动） |
| 视频草稿 | `/v2/post/publish/inbox/video/init/` | `video.upload` | body 仅 `source_info`；标题/隐私在 TikTok App 内完成 |
| 照片 | `/v2/post/publish/content/init/` | `video.publish` 或 `video.upload` | `media_type=PHOTO` + `post_mode=DIRECT_POST\|MEDIA_UPLOAD` |
| 创作者信息 | `/v2/post/publish/creator_info/query/` | `video.publish` | 20 req/min |
| 状态 | `/v2/post/publish/status/fetch/` | 两者 | 30 req/min |
| 取消 | `/v2/post/publish/cancel/` | 两者 | best-effort；final 状态不可取消 |

init 均限 **6 req/min/user access_token**。响应 `publish_id` ≤64 字符；`upload_url` ≤256 字符、**1 小时内有效**。

## 2. 精确请求

### 2.1 creator_info
```bash
curl -sS -X POST 'https://open.tiktokapis.com/v2/post/publish/creator_info/query/' \
 -H 'Authorization: Bearer {USER_ACCESS_TOKEN}' \
 -H 'Content-Type: application/json; charset=UTF-8'
```
`data`：`creator_avatar_url`(TTL 2h)、`creator_username`、`creator_nickname`、`privacy_level_options[]`、`comment_disabled`、`duet_disabled`、`stitch_disabled`、`max_video_post_duration_sec`（照片忽略后三项）。

### 2.2 视频 Direct Post + FILE_UPLOAD（样本 123,967,673 B）
```bash
curl -sS -X POST 'https://open.tiktokapis.com/v2/post/publish/video/init/' \
 -H 'Authorization: Bearer {USER_ACCESS_TOKEN}' \
 -H 'Content-Type: application/json; charset=UTF-8' \
 --data-raw '{
  "post_info": {
    "title": "141.568s test",
    "privacy_level": "SELF_ONLY",
    "disable_duet": false,
    "disable_comment": false,
    "disable_stitch": false,
    "video_cover_timestamp_ms": 0,
    "brand_content_toggle": false,
    "brand_organic_toggle": false,
    "is_aigc": false
  },
  "source_info": {
    "source": "FILE_UPLOAD",
    "video_size": 123967673,
    "chunk_size": 10000000,
    "total_chunk_count": 12
  }
}'
```
```bash
dd if=HM5EiroYW1MYwYj9.mp4 of=/fast/scratch/trndsttr-media/tiktok/c00.bin bs=10000000 skip=0 count=1 status=none
curl -sS -X PUT '{UPLOAD_URL}' -H 'Content-Type: video/mp4' \
 -H 'Content-Length: 10000000' \
 -H 'Content-Range: bytes 0-9999999/123967673' \
 --data-binary @/fast/scratch/trndsttr-media/tiktok/c00.bin
# 末块 skip=11，13,967,673 B
curl -sS -X PUT '{UPLOAD_URL}' -H 'Content-Type: video/mp4' \
 -H 'Content-Length: 13967673' \
 -H 'Content-Range: bytes 110000000-123967672/123967673' \
 --data-binary @/fast/scratch/trndsttr-media/tiktok/c11.bin
```
206＝还有块；201＝全部完成；403＝upload_url 过期；416＝Content-Range 不符。断点续传未文档化，只有顺序块与 5xx 重试。

### 2.3 PULL_FROM_URL
```json
{"post_info":{"title":"...","privacy_level":"SELF_ONLY","disable_duet":false,
 "disable_comment":false,"disable_stitch":false,
 "brand_content_toggle":false,"brand_organic_toggle":false},
 "source_info":{"source":"PULL_FROM_URL","video_url":"https://VIDEO_HOST/v.mp4"}}
```
HTTPS、不得 3xx、域名/URL 前缀须在 TT4D 验证；下载任务 **1h 超时**；入口带宽 100 Mbps；响应无 `upload_url`。

### 2.4 照片
```json
{"media_type":"PHOTO","post_mode":"DIRECT_POST",
 "post_info":{"title":"≤90","description":"≤4000","privacy_level":"SELF_ONLY",
  "disable_comment":false,"auto_add_music":false,
  "brand_content_toggle":false,"brand_organic_toggle":false},
 "source_info":{"source":"PULL_FROM_URL",
  "photo_images":["https://IMG_HOST/1.jpg","https://IMG_HOST/2.jpg"],
  "photo_cover_index":0},
 "is_aigc":false}
```
仅 `PULL_FROM_URL`；≤35 张；封面索引 **0 基**；JPEG/WebP，≤1080p，≤20MB/张。`MEDIA_UPLOAD` 同端点改 `post_mode`，`post_info` 只放 title/description；要求 TikTok App ≥31.8，否则 `app_version_check_failed`。

## 3. 语义与上限

- **chunk**：每块 5–64MB，末块可到 128MB；1–1000 块；必须顺序；`total_chunk_count = floor(video_size/chunk_size)`。样本 12 块＝11×10,000,000＋末块 13,967,673；若 `chunk_size=60000000` 则 2 块（60,000,000＋63,967,673）。勿用 ceil，否则尾块 <5MB。整文件 <5MB 必须单块；>64MB 必须多块。
- **视频限制**：MP4/MOV/WebM；H.264/H.265/VP8/VP9；23–60fps；360–4096px；init 最长 10min；≤4GB。**音频 codec 未列**。
- **隐私**：`privacy_level` 必须 ∈ `creator_info.privacy_level_options`。公开号返回 `PUBLIC_TO_EVERYONE`/`MUTUAL_FOLLOW_FRIENDS`/`SELF_ONLY`；私密号返回 `FOLLOWER_OF_CREATOR`/`MUTUAL_FOLLOW_FRIENDS`/`SELF_ONLY`。UX 要求手动下拉、**无默认值**。未审计：仅 `SELF_ONLY`、账号须私密、24h ≤5 用户；公开可见须审计。审计后仍有 24h active creator cap（按审计表）与 Direct Post 约 15 帖/天/创作者（因人而异，跨所有 client 共享）；inbox 同时 ≤5 个 pending share/24h。
- **字段上限**：视频 `title` 2200 UTF-16；照片 `title` 90 / `description` 4000；`video_cover_timestamp_ms` 非法则回退首帧；`is_aigc` 视频在 `post_info` 内、照片在 body 顶层；`brand_content_toggle`/`brand_organic_toggle` 文档 Required=true，但官方示例全部省略，必须显式传 bool（未实测）。
- **status**：`PROCESSING_UPLOAD` / `PROCESSING_DOWNLOAD` / `SEND_TO_USER_INBOX` / `PUBLISH_COMPLETE` / `FAILED`（`fail_reason` 如 `file_format_check_failed`、`duration_check_failed`、`frame_rate_check_failed`、`picture_size_check_failed`、`video_pull_failed`、`photo_pull_failed`）。公开帖审核完成后才返回 `publically_available_post_id`。

## 4. 五目标映射与编辑边界

五目标清单本 lane 未下发；下表只填 TikTok 列，父级按同一组件轴并入其余四列。

| 组件 | TikTok 供给 | 编辑能否供给 |
|---|---|---|
| 容器/视频 | 样本 1920×1080 H.264 High yuv420p 30fps，141.568s，118.2MiB，全部在限内 | 能；无需重编码 |
| 音频 | AAC-LC stereo 48kHz；API 未枚举音频 codec | 能，但不能声称文档保证 |
| 封面 | `video_cover_timestamp_ms` / `photo_cover_index` | 能选帧 |
| 标题/描述 | 视频 2200；照片 90＋4000 | 能写文本 |
| 字幕/alt-text | 无字段 | 不能 |
| 隐私/受众 | `privacy_level` 运行时选 | 不能（须用户当场选） |
| 商业披露 | `brand_*_toggle`＋UX 声明 | 不能（法律声明） |
| 音乐/原创/AIGC | Music Usage Confirmation、`is_aigc` | 不能（权利/真实性声明） |
| 账号/互动权限 | `creator_info` 返回 | 不能（运行时读取） |
| 审核/删除 | 审核；仅 cancel 进行中任务 | 不能 |

编辑只能给字节、尺寸、封面帧；**不能**提供：明示同意、受众/隐私选择、商业内容披露、音乐授权、原创/权利声明、AIGC 真实性、账号身份、互动开关默认值、预览确认、无水印承诺。照片无 `FILE_UPLOAD`，本地照片必须先放已验证域名——这是官方 API 硬边界。

## 5. 矛盾、tier 限制、未知

1. 端点 enum 含 `FOLLOWER_OF_CREATOR`，但公开号 `creator_info` 不返回；以 `creator_info` 为准，勿硬编码四项。
2. photo 页 scope 写 `video.publish` 或 `video.upload`；`creator_info` 页 scope 仅 `video.publish`；`MEDIA_UPLOAD` 是否必须调用 `creator_info` 未写明 → 未知。
3. 错误码 `unaudited_client_can_only_post_to_private_accounts`（账号级）与指南“仅 SELF_ONLY”（内容级）措辞不一；按最严格（账号私密）理解，实际 gate 未测。
4. `brand_*_toggle` Required=true 与示例省略矛盾；照抄示例可能 `invalid_param`，未测。
5. 示例 host 有 `open-upload.tiktokapis.com` 与 `upload.us.tiktokapis.com`；必须原样使用返回的 `upload_url`。
6. init 上限 10min，但 `max_video_post_duration_sec` 可能为 3/5/10min 档；以 creator 值为准。
7. 照片最少张数、视频 aspect ratio 硬限制、音频 codec 均未文档化 → 未知；勿断言 16:9 会被裁切。
8. 未审计 5 用户/24h、审计后约 15 帖/天、inbox 5 pending 均为 tier/账号相关；审计表决定 active creator cap。
9. UI 回退未探索：`https://www.tiktok.com/tiktokstudio/upload` 本次 GET 返回 200（`environment_observed`），未登录、未开表单、未上传；控件/成功条件/CAPTCHA 边界未验证，不能当 API 保证。
10. 无删除已发布帖的文档端点；cancel 只对进行中 pull 有效，`publish_not_cancellable` 表示已 final。Webhook 仅见提及，未展开。

## 6. 主源（官方，2026-12-09 读取）

1. https://developers.tiktok.com/docs/en/content-posting-api-reference-direct-post （2026-11-25）§Initialize the posting request / §Body / §Error codes / §Send Video to TikTok Servers
2. https://developers.tiktok.com/docs/en/content-posting-api-media-transfer-guide （2026-11-26）§Work with chunks / §Chunk restrictions / §Pull from URL / §Video restrictions / §Image restrictions
3. https://developers.tiktok.com/docs/en/content-posting-api-reference-photo-post （2026-11-25）§Body / §Post Info Object / §Source Info Object / §Error codes

补充同域官方页：`/docs/en/content-posting-api-reference-query-creator-info`（§Response、§Error Codes）；`/docs/en/content-posting-api-reference-upload-video`（§Body）；`/docs/en/content-sharing-guidelines`（§Direct Post API - Developer Guidelines、§Required UX Implementation）。
