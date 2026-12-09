# X 视频字幕/封面：API 与 Web 支持边界（访问 2026-12-09；OpenAPI `2.175`）

标签约定：`documented`＝官方文档/OpenAPI 明示；`unavailable`＝无公开端点或字段；`empirically_tested`＝本次 **0**（未上传、未提交表单、未登录）。论坛报告只作矛盾线索，不算官方能力。

## 1. 结论

| 能力 | 官方 API | Web/客户端 | 标签 |
|---|---|---|---|
| 上传并关联 SRT 字幕 | `POST /2/media/subtitles`；SRT 先按 `media_category=subtitles` 上传 | x.com 发帖框“Upload caption file (.srt)”；Media Studio“Subtitles”页；帮助中心明确 **web only** | `documented` |
| 删除字幕 | `DELETE /2/media/subtitles` | Media Studio 可管理/替换 | `documented` |
| 自定义封面/缩略图 | `POST /2/media/metadata` 的 `metadata.preview_image`（仅有 schema，无字段说明/示例） | Media Studio“Select thumbnail / Change thumbnail”；X iOS 2026-07 起原生支持 | `documented` schema；可用性未验证 |
| 读取封面图 | `GET /2/media` 的 `preview_image_url` | 播放器/帖子显示 | `documented` |
| 读取字幕列表 | 无 | Media Studio 显示语言 | `unavailable` |
| 专用缩略图上传端点 | 无 | UI 内选择帧或上传图片 | `unavailable` |

## 2. 精确调用

### 2.1 SRT 字幕（两步）

```bash
SRT_BYTES=$(stat -c%s captions.srt)

# 1) INIT：字幕文件本身也是 media
curl -sS -X POST https://api.x.com/2/media/upload/initialize \
  -H "Authorization: Bearer $X_USER_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"media_type\":\"text/srt\",\"total_bytes\":$SRT_BYTES,\"media_category\":\"subtitles\"}"
# 取 data.id -> $SRT_ID

curl -sS -X POST "https://api.x.com/2/media/upload/$SRT_ID/append" \
  -H "Authorization: Bearer $X_USER_ACCESS_TOKEN" \
  -F "segment_index=0" -F "media=@captions.srt"

curl -sS -X POST "https://api.x.com/2/media/upload/$SRT_ID/finalize" \
  -H "Authorization: Bearer $X_USER_ACCESS_TOKEN"
# 若返回 processing_info，轮询 GET /2/media/upload?command=STATUS&media_id=$SRT_ID

# 2) 关联到视频 media
curl -sS -X POST https://api.x.com/2/media/subtitles \
  -H "Authorization: Bearer $X_USER_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"id":"<VIDEO_MEDIA_ID>","media_category":"TweetVideo","subtitles":{"id":"<SRT_MEDIA_ID>","language_code":"EN","display_name":"English"}}'
```

- `subtitles` 是**单个对象**，不是数组；字段为 `id`（字幕 media id）、`language_code`、`display_name`。
- `media_category` 在关联端点是 CamelCase：`TweetVideo` / `AmplifyVideo`；上传端点却是 `tweet_video` / `subtitles`。**大小写陷阱**。
- 删除请求体：`{"id":"<VIDEO_MEDIA_ID>","media_category":"TweetVideo","language_code":"EN"}`；注意 `DELETE` 的 `media_category` 在文档中无 enum，CamelCase 是按 create 推断，未验证。
- v1 旧路径 `https://upload.twitter.com/1.1/media/subtitles/create.json` 的 payload 是 `subtitle_info.subtitles[]`；v2 已改为上述对象，迁移时不可照搬。
- 字幕挂在 **media** 上，不是单条 post；v1 文档明确“发帖前/后都可关联”，v2 文档未复述。Media Studio 帮助称字幕设置会对共用该媒体的所有帖子回溯生效（UI 文档，非 API 保证）。

### 2.2 缩略图/封面

```bash
# 先上传图片，media_category 必须用小写 tweet_image
curl -sS -X POST https://api.x.com/2/media/upload \
  -H "Authorization: Bearer $X_USER_ACCESS_TOKEN" \
  -F "media=@poster.jpg" -F "media_category=tweet_image"
# 取 data.id -> $IMAGE_MEDIA_ID

curl -sS -X POST https://api.x.com/2/media/metadata \
  -H "Authorization: Bearer $X_USER_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"id":"<VIDEO_MEDIA_ID>","metadata":{"preview_image":{"media_key":{"media":<IMAGE_MEDIA_ID>,"media_category":"TweetImage"}}}}'
```

- `preview_image.media_key` 官方 schema 仅 `type: object`，无属性定义；上例的 `media`/`media_category` 来自 2025-06 论坛报告及 X 员工回复（改用 `TweetImage`），**不是官方示例**。
- 该报告先传字符串 `media` 得到 “string found, number expected”，改数字后又得到 “BadRequest: Invalid Media”；员工只建议把 `media_category` 从 `PreviewImage` 改为 `TweetImage`，**线程未确认成功**。故不要把 `preview_image` 当稳定能力；若一次性账号仍失败，结论是 `defer`，不要逆向 Media Studio 私有接口。
- 图片约束按 `tweet_image`：JPG/PNG/GIF/WEBP，≤5 MB；封面建议与视频同宽高比（Media Studio 帮助警告不同尺寸可能导致播放异常）。Ads 视频卡另用 `poster_media_key`/图片 `media_id`，仅广告卡片，不是自然帖封面。
- 上传返回 `expires_after_secs`（示例 86400）；先传后立即关联，不要长期保存 media id。
- 回读可用 `GET /2/media?media_keys=13_<id>&media.fields=preview_image_url`，但默认自动帧也可能有 URL，**不能单独证明自定义封面生效**；最终以播放器显示为准。

## 3. 鉴权、配额、计费

- 鉴权：OAuth2 user token，scope `media`；或 OAuth1 `UserToken`。仅 user context，无 app-only。
- 速率（官方 Rate Limits，Media 8 endpoints）：`POST/DELETE /2/media/subtitles` 10,000/24h、100/15min；`POST /2/media/metadata` 50,000/24h、500/15min；`POST /2/media/upload` 50,000/24h、500/15min；init/append/finalize 180,000/24h、1,875/15min。
- 计费：pay-per-use credits，无订阅；`Media Metadata` **$0.005/request**；字幕端点页面也归入 “Media Metadata” 估价，但价格表未单列字幕，**字幕是否单独计费未明示**。
- 无公开 audit/allowlist 门槛；视频时长/大小由**上传账号的 X Premium/verified** 决定，不由开发者套餐决定。字幕 1 MB、封面 5 MB 与 Premium 无关。
- `POST /2/media/upload/initialize` 的 `media_type` enum 包含 `text/vtt`，但 Best practices 明确字幕“SRT only”；应发 `text/srt`，不要依赖 VTT。

## 4. 矛盾与未知（必须写入 catalog notes）

1. **单/多字幕轨**：v2 `subtitles` 是单对象，但描述写 “subtitle tracks”；v1 的 `subtitles[]` 在 2023 年传两条返回 `400`、`code 214 Too many resources already created`；Media Studio 帮助明确“only support one subtitle file uploaded per video”。API 多语言多轨未验证，按单轨设计。
2. **语言码**：schema 说 BCP47，却用 `^[A-Z]{2}$`（只允许两个大写字母）；v1 示例又用 `en`/`es`。`EN` 符合当前 schema，但 `pt-BR` 不符合。
3. **Casing**：上传 `tweet_video` / `subtitles`，关联 `TweetVideo` / `AmplifyVideo`；`preview_image` 员工建议 `TweetImage`。
4. **`preview_image` 类型**：schema 是 `media_key: object`；论坛要求 `media_key.media` 为 number，字符串被拒；数字又报 Invalid Media。官方无示例、无 DELETE、无“替换/重置”语义。
5. **视频尺寸**：Best practices “Advanced” 写最大 `1280x1024`，却同时推荐 `720x1280` 竖屏并允许 Premium 1080p；该 1280x1024 不可当硬上限。
6. **Media Studio 与 API 限制不同**：Media Studio 视频 8 GB、图片 20 MB；API 视频默认 512 MB / Premium 16 GB、图片 5 MB。不要混用。
7. **文档版本漂移**：主站 OpenAPI `2.175`，Enterprise 镜像同一路径为 `2.166`；企业页示例可能滞后。
8. **UI 与 API 不同步**：字幕上传 UI 明确 web-only；缩略图 UI 已扩到 iOS（X Creators 2026-07-21），但 API 文档未同步说明封面字段，不能把 UI 能力当 API 契约。

## 5. 五目标交付映射

五目标 id：`youtube|vimeo|pornhub|tiktok|x`。X 行可直接落 `platforms/x.json`：

- `accepted_containers`: `mp4`、`mov`（API `media_type` 另列 `video/webm`、`video/mp2t`，但推荐 MP4/MOV）
- `video_codecs`: `h264`；`audio_codecs`: `aac`
- `max_bytes`: 默认 `536870912`；Premium/verified `17179869184`
- `max_duration_seconds`: 默认 `1200`；Premium/verified `21600`
- `profiles`: landscape `1280x720`、portrait `720x1280`、square `720x720`；`default_frame: landscape`
- `metadata`: `title_max_chars: 280`（post 文本；视频 title/description 无公开上限，填 `null`）、`description_max_chars: null`、`tags_max_chars: null`
- `api.documented: true`；notes 写入第 4 节全部矛盾。

**交付组件（X 槽位）**：容器/视频/音频流；封面图（JPEG/PNG，≤5 MB，同宽高比）；字幕 SRT（≤1 MB，单轨）；`alt_text`（≤1000 字符）；`allow_download_status`；`sensitive_media_warning`、`audience_policy`、`geo_restrictions`（后三者 OpenAPI 仅无属性 `object`，字段形状未公开，不可猜）；帖子文本 280 字符；平台审核；权利/同意。

**编辑不能提供的组件**：出演者/同意书与授权、受众声明（成人/敏感/年龄分级）、音乐/素材/商标/肖像权许可、账号登录/2FA/CAPTCHA、平台审核结果、API 凭据、真实发布成功。编辑只能生成 SRT、封面帧/图片、转码与校验，不能生成这些合规事实。

## 6. 回退路径与边界

`官方 API → Kimi WebBridge 本地 HTTP CLI → agent-browser CLI → Andypip/ADB`。X 官方 UI 入口：`https://x.com/compose/post`、`https://studio.x.com/`；控件需实测：发帖框 “Upload caption file (.srt)”、Media Studio “Subtitles” tab、“Select thumbnail / Change thumbnail”（上传图片或选帧）。成功条件：UI 显示字幕语言/封面预览，发布后播放器实际显示。登录、2FA、CAPTCHA 是人工边界；浏览器自动化不是 API 保证，也**不得依赖 Media Studio 私有上传接口**。本报告未执行任何表单提交或上传探针。

## 7. 主源与辅助证据（均 2026-12-09 读取）

**主源（3）**
1. https://docs.x.com/x-api/media/create-media-subtitles — `post /2/media/subtitles`；`CreateMediaSubtitlesRequest`、`CreateMediaSubtitlesSubtitles`。
2. https://docs.x.com/x-api/media/create-media-metadata — `post /2/media/metadata`；`CreateMediaMetadataMetadataPreviewImage`。
3. https://docs.x.com/x-api/media/quickstart/best-practices — “Media categories”“Size and duration limits”“Video specifications and recommendations”。

**辅助**
- https://docs.x.com/x-api/fundamentals/rate-limits — “Media (8 endpoints)”。
- https://docs.x.com/x-api/getting-started/pricing — “Write operations”。
- https://help.x.com/en/using-x/upload-caption-srt-file — “Currently this feature is available on web only.”
- https://help.x.com/en/using-x/media-studio-faqs — “Can I change thumbnails…”“Can I upload multiple subtitles per video?”“Subtitles”。
- https://docs.x.com/x-api/fundamentals/data-dictionary/reference — Media object `preview_image_url`。
- https://devcommunity.x.com/t/uploading-preview-image-for-video-not-working/243898 — 2025-07-18 员工回复 `TweetImage`；线程未确认成功。
- https://devcommunity.x.com/t/more-enhancements-to-media-upload-x-api-v2-new-subscription-user-field-for-creators/236054 — 2025-02-07 v2 字幕端点公告。
- https://devcommunity.x.com/t/uploading-more-than-one-subtitle-for-a-video/194914 — 2023 单轨限制的 400/code 214 报告。
- https://x.com/XCreators/status/2079626925291532484（2026-07-21，iOS 缩略图）；https://x.com/XCreators/status/2123886395911745683（2026-11-20，缩略图/字幕 UI）— 官方账号产品状态，不是 API 文档。

**Trndsttr 判定**：字幕 API `adopt`（原生、文档完整，按单轨/SRT 约束接线）；封面 `defer`（字段存在但语义/成功路径未证实，禁止客户端补丁或私有接口逆向）；Web UI 仅作人工/浏览器回退，不当作 API。
