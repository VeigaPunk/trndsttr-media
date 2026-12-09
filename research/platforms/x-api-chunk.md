# X 分块媒体上传侦察（五目标中的 `x` 列）

访问日期 **2026-12-09**。下列全部为 **documented**（本会话 `curl` 读取 docs.x.com，HTTP 200）；未执行上传、OAuth 授权、表单提交或 UI 探测，因此没有任何 **empirically_tested** 结论。

## 1. 生命周期与精确字段

```text
POST https://api.x.com/2/media/upload/initialize        # INIT，JSON body，非 multipart
{"media_type":"video/mp4","total_bytes":123967673,"media_category":"tweet_video"}
→ data.{id, media_key, expires_after_secs}；示例 media_key "13_1880028106020515840"、expires_after_secs 86400

POST https://api.x.com/2/media/upload/{id}/append       # APPEND
-F segment_index=0 -F media=@chunk0.mp4                 # 或 JSON {"media":"<base64>","segment_index":0}
→ data.expires_at（epoch 秒）

POST https://api.x.com/2/media/upload/{id}/finalize     # FINALIZE，无 body
→ data.{id, media_key, size, expires_after_secs,
        processing_info{state, check_after_secs}, image{w,h,image_type}, video{video_type}}

GET https://api.x.com/2/media/upload?command=STATUS&media_id={id}   # STATUS
```

`command` 可省略（"Always STATUS; can be left out"），`media_id` 必填 query。段序号 `segment_index` 0–9999（≤10,000 段）；multipart 每段 ≤8 MB，JSON/base64 每段 ≤4 MB。挂载：`POST /2/tweets` body `{"text":"...","media":{"media_ids":["<id>"]}}`，按顺序挂载，每帖 ≤20 图 / 1 GIF / 1 视频。

官方明确：**不得**再把 `command=INIT|APPEND|FINALIZE` 发到 `POST /2/media/upload`——"Those command-style parameters were the previous upload protocol."

## 2. media_id 过期与异步处理

- `expires_after_secs` / `expires_at` 的 schema 描述仅为 "Seconds until the upload session expires"；chunked 示例值 86400。DM 集成指南明确 "Media is available for 24 hours after upload"、"less than 24 hours old"。Post 媒体没有同等的规范性 24h 文字，也未说明从 INIT 还是 FINALIZE 起算 → **不确定**。
- 状态机：`pending → in_progress → succeeded | failed`；按 `check_after_secs` 轮询，STATUS 额外给 `progress_percent`。无 `processing_info` 即已可用；`failed` 表示媒体不可用。
- v2 schema 没有 v1.1 的 `processing_info.error{code,name,message}`，也无错误码表 → 失败原因不可精确判别。
- 未文档化：重发同一 `segment_index` 是否覆盖/幂等、单会话最长处理时间、并发会话上限、failed 后能否复用 media_id。

## 3. media_category 语义

enum：`tweet_image|tweet_gif|tweet_video|amplify_video|dm_image|dm_gif|dm_video|subtitles`；省略时按 content-type 推断为 Post 媒体（`tweet_image|tweet_video|tweet_gif`）。`tweet_video`=普通帖，`amplify_video`=Ads creative，两者 Post 上限相同；选错类别的典型后果是上传成功、发帖失败。`tweet_gif` 的分块上传才启用异步处理，>5 MB 必须分块，上限 15 MB。`subtitles` 仅 SRT、≤1 MB、段 ≤1 MB，需先作为独立媒体上传，再由 `POST /2/media/subtitles` 关联；该 endpoint 的 `media_category` enum 是 `TweetVideo|AmplifyVideo`（PascalCase），与 INIT 小写 enum 不一致。`dm_*` 不可用于 Post。

## 4. 限额与视频规格（live 页）

默认账号 0.5 s–20 min、512 MB；Premium/verified 0.5 s–6 h（403 文案写 361 min）、16 GB；INIT `total_bytes` 最大 `17179869184`；超限在 initialize 或 finalize 失败，发帖时再次校验，超长返回 403 `This user is not allowed to post a video longer than N minutes.`

推荐/约束：H264 High、≤60 fps、32x32–1280x1024、PAR 1:1、aspect 1:3–3:1、yuv420p 4:2:0、AAC-LC mono/stereo、progressive、closed GOP；推荐 1280x720 / 720x1280 / 720x720，视频 ≥5,000 kbps、音频 ≥128 kbps。

## 5. 原生元数据：媒体级与帖子级

媒体级 `POST /2/media/metadata`：

```json
{"id":"<media_id>","metadata":{"alt_text":{"text":"..."},
 "allow_download_status":{"allow_download":true}}}
```

`alt_text.text` maxLength **1000**；`allow_download` 为 bool；另有 `content_expiration.timestamp_sec`、`domain_restrictions.whitelist`；INIT 还接受 `additional_owners`（授权用户 id）与 `shared`（bool）。`audience_policy`、`geo_restrictions`、`sensitive_media_warning` 仅声明为 `object`、无字段 schema，**不可依赖**。无文档化 `DELETE /2/media/{id}`，会话只能等过期。

帖子级（`POST /2/tweets` 的 `media` 对象）：`title`、`description`（video 与 Amplify 卡片渲染；schema 无 maxLength，长度未知）、`preview_media_id`（原生封面）、`tagged_user_ids`（≤10）、`embeddable`（true 时资产 URL 不过期且允许站外 syndicated playback）、`call_to_actions`；顶层 `paid_partnership`（bool）、`reply_settings`（`following|mentionedUsers|subscribers|verified`）、`geo.place_id`。读取用 `GET /2/media/{media_key}`，media.fields 含 `alt_text`、`duration_ms`、`width`、`height`、`preview_image_url`、`variants`。

## 6. 认证、速率、计费

OAuth 2.0 user context scope `media`（"replaces deprecated alias `media.write`; existing `media.write` tokens continue to work"），也接受 OAuth 1.0a `UserToken`；app-only Bearer 不可用。速率（"Media (8 endpoints)"，列名 Per App | Per User）：initialize/append/finalize `180,000/24hrs | 1,875/15min`；GET status `100,000/24hrs | 1,000/15min`；metadata `50,000/24hrs | 500/15min`；subtitles `10,000/24hrs | 100/15min`（两列窗口不同，语义按页首 per-app/per-user 定义，存疑）。计费页仅列 "Media Metadata $0.005 per request"，上传端点未单列价格。

## 7. 五目标交付映射（`youtube|vimeo|pornhub|tiktok|x`，仅填 `x`）

1. **容器/流**：`video/mp4`（推荐 H264 High + AAC-LC、yuv420p）；INIT 也接受 `video/webm`、`video/mp2t`、`video/quicktime`。
2. **时长/大小/画幅**：0.5 s–20 min / 512 MB，≤1280x1024、≤60 fps。
3. **封面/字幕**：`preview_media_id`（需先上传预览图，尺寸/顺序未文档化）+ SRT ≤1 MB。
4. **元数据/隐私/权利**：`alt_text`、`allow_download`、`title/description`、`tagged_user_ids`、`embeddable`、`paid_partnership`、`reply_settings`。
5. **生命周期**：INIT→APPEND→FINALIZE→STATUS→`POST /2/tweets`；24 h 过期；异步 `processing_info`。

**编辑（FFmpeg/文本）无法提供**：同意/授权（无字段）；受众与可见性声明（无 per-post audience/privacy，只有 `reply_settings` 与账号级保护）；权利/许可/地域（仅 `embeddable`、`paid_partnership` 两个 bool）；敏感内容分级（`sensitive_media_warning` 无字段）；字幕文本/翻译与封面图内容（只能封装/引用）；合规与未成年人受众声明（无字段）。

## 8. 矛盾、版本不确定与缺口

- changelog **2026-09-01** 条写默认 20 min/**8 GB**、Premium **125 min**/16 GB，与 live 页 512 MB/6 h（361 min）冲突，未说明谁废止 → 目录取保守 `536870912` bytes / `1200` s，并保留冲突备注。
- best-practices 同页 "Subscribed users can upload a 1080p video" 与 "Dimensions ... 1280x1024" 自相矛盾（1920x1080 超限）。
- INIT OpenAPI schema **无 `required` 字段**，指南却把 `media_type`/`total_bytes`/`media_category` 当必填。
- INIT `media_type` 允许 `text/vtt`、`model/gltf-binary`、`model/vnd.usdz+zip`，但无对应流程；subtitles 页只允许 SRT。
- v1.1 媒体上传参考页已 404/重定向到 `docs.x.com/overview`；about-x-api 仅称 "Some media upload endpoints" 仍可用 → 旧协议文档 **unavailable**。
- **unavailable**：`processing_info.error` 明细、DELETE media、per-post audience/privacy、上传计费、任何 live 验证。
- 回退路径（未实测）：官方入口 `https://x.com/compose/post`；控件需实测（Add photos or video / ALT / 字幕入口）；成功条件=发布后 permalink 可见；边界=登录态、2FA/CAPTCHA。顺序：官方 API → Kimi WebBridge 本地 HTTP CLI → agent-browser CLI → Andypip/ADB；后三者非官方 API、无保证。

## 9. 来源（本会话读取）

- https://docs.x.com/x-api/media/quickstart/media-upload-chunked — Step 1–4、Media categories
- https://docs.x.com/x-api/media/introduction — Size and duration limits、Posting
- https://docs.x.com/x-api/media/quickstart/best-practices — Video specifications、Media categories
- https://docs.x.com/x-api/media/create-media-metadata — `POST /2/media/metadata` schema
- https://docs.x.com/x-api/media/create-media-subtitles — `POST /2/media/subtitles` schema
- https://docs.x.com/x-api/fundamentals/rate-limits — "Media (8 endpoints)"
- https://docs.x.com/x-api/direct-messages/manage/integrate — Media attachments（24 h）
- https://docs.x.com/x-api/posts/create-post — `media.title/description/preview_media_id/embeddable`
- https://docs.x.com/changelog — Sep 1, 2026 条
- https://docs.x.com/fundamentals/authentication/oauth-2-0/authorization-code — scope `media`
