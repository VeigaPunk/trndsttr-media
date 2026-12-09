# TikTok Content Posting API — 发布、状态、Webhook、scope、限额（只读侦察）

读取日期：2026-12-09。API 版本：v2；相关官方页 Last updated 2026-11-25～11-30。
标签：`documented`＝官方文档直读；`environment_observed`＝本次只读 HTTP 观察；`empirically_tested`＝无；`unavailable`＝未取得或文档未给出。
边界：无 app 凭据，未发任何 POST/PUT，未上传/发布，未登录开发者后台，未配置 webhook；因此状态机与 webhook 均为文档证据，不是实测。

## 1. 两种发布模式与 scope

| 模式 | 端点（POST） | scope | 行为 |
|---|---|---|---|
| 视频直发 Direct Post | `/v2/post/publish/video/init/` | `video.publish` | 直接发到作者主页；body 必须含 `post_info` |
| 视频草稿 Upload | `/v2/post/publish/inbox/video/init/` | `video.upload` | 送入作者收件箱，用户在 TikTok App 内编辑并发布；body 仅 `source_info` |
| 照片 | `/v2/post/publish/content/init/` | `DIRECT_POST` 需 `video.publish`；`MEDIA_UPLOAD` 需 `video.upload` | `media_type=PHOTO`，`post_mode` 二选一 |
| 创作者信息 | `/v2/post/publish/creator_info/query/` | `video.publish` | Direct Post 渲染发布页前必须调用；20 req/min |
| 状态 | `/v2/post/publish/status/fetch/` | `video.upload` 或 `video.publish` | 轮询发布结果；30 req/min |
| 取消 | `/v2/post/publish/cancel/` | `video.upload` 或 `video.publish` | 对进行中的下载 best-effort；final 状态报 `publish_not_cancellable` |

`video.publish` 的官方定义是 “Directly post content to a user's TikTok profile.”；`video.upload` 是 “Share content to creator's account as a draft to further edit and post in TikTok.”（Scopes Reference，video 行）。App 必须先获批 scope，用户还必须通过 OAuth 授权；获批不等于拿到用户授权，用户可只授予子集并随时撤销（Scopes Overview §User authorization）。Direct Post 还必须在 app 后台启用 Direct Post 配置（Get Started - Direct Post §Prerequisites）。`creator_info/query/` 的 scope 只有 `video.publish`；只有 `video.upload` 授权的 token 不能按文档调用它。

## 2. 发布/init 字段

`/v2/post/publish/video/init/`（scope `video.publish`，6 req/min/user token）的 `post_info`：

| 字段 | 约束 |
|---|---|
| `privacy_level` | 必填；`PUBLIC_TO_EVERYONE` / `MUTUAL_FOLLOW_FRIENDS` / `FOLLOWER_OF_CREATOR` / `SELF_ONLY`；必须匹配 `creator_info` 返回的 `privacy_level_options` |
| `title` | ≤2200 UTF-16 runes；省略则无 caption；# 与 @ 会被识别 |
| `disable_duet` / `disable_comment` / `disable_stitch` | bool；私密账号或作者设置为“No one”时服务端会强制禁用 |
| `video_cover_timestamp_ms` | int32；非法或省略则用首帧 |
| `brand_content_toggle` / `brand_organic_toggle` | bool；文档表标 Required=true，但官方示例全部省略，存在矛盾；未实测 |
| `is_aigc` | bool；为 true 时视频描述带 AI-generated 标签 |

`source_info`：`FILE_UPLOAD` 需 `video_size`、`chunk_size`、`total_chunk_count`；`PULL_FROM_URL` 需 `video_url`（HTTPS、不得 3xx、域名或 URL 前缀须在 TT4D 验证；下载任务 1 小时超时）。成功响应：`publish_id` ≤64 字符；`upload_url` ≤256 字符，仅 `FILE_UPLOAD` 返回，1 小时内有效。

Direct Post 渲染前必须调 `creator_info/query/`，其响应含 `creator_avatar_url`（TTL 2 小时）、`creator_username`、`creator_nickname`、`privacy_level_options`、`comment_disabled`、`duet_disabled`、`stitch_disabled`、`max_video_post_duration_sec`；发布页必须用这些值渲染。Content Posting API 文档字段表没有字幕、alt-text 或章节字段；字幕只能烧录进视频或由用户在 TikTok App 内添加。

Upload 端点 `/v2/post/publish/inbox/video/init/`（scope `video.upload`，6 req/min）的 body 只有 `source_info`，没有 `post_info`；标题/隐私/互动由用户在 TikTok App 内完成。照片的 `MEDIA_UPLOAD` 可在 `post_info` 带 `title`/`description`，但视频草稿端点文档不支持这些字段。

传输与媒体限制（Media Transfer Guide §Chunk restrictions、§Video restrictions）：

- 分块：每块 5–64 MB，最后一块可到 128 MB；1–1000 块；必须顺序上传；总大小 <5 MB 必须单块，>64 MB 必须多块；`total_chunk_count = floor(video_size / chunk_size)`。
- 样本 123,967,673 B、`chunk_size=10,000,000` → 12 块（11×10,000,000 + 末块 13,967,673）；PUT 返回 206＝还有块，201＝全部完成，403＝`upload_url` 过期，416＝`Content-Range` 不符。
- 视频：MP4/MOV/WebM；H.264/H.265/VP8/VP9；23–60 fps；360–4096 px；init 最长 10 分钟；≤4 GB。账号实际上限还要看 `creator_info.max_video_post_duration_sec`（常见 3/5/10 分钟档）。音频 codec 未枚举。
- 样本 1920×1080 H.264 30 fps、141.568 s、123,967,673 B 全部落在文档限制内，无需转码；`FILE_UPLOAD` 只需按上述规则分块。音频为 AAC-LC stereo 48 kHz，但文档未列音频 codec，不能据此声明官方保证。

## 3. Status fetch：字段与状态

```bash
curl -sS -X POST 'https://open.tiktokapis.com/v2/post/publish/status/fetch/' \
 -H 'Authorization: Bearer {USER_ACCESS_TOKEN}' \
 -H 'Content-Type: application/json; charset=UTF-8' \
 --data '{"publish_id":"v_pub_file~v2-1.123456789"}'
```

`data` 字段：

| 字段 | 类型/值 | 语义 |
|---|---|---|
| `status` | enum | 见下 |
| `fail_reason` | string | `FAILED` 时给出；见 fail reasons |
| `publicaly_available_post_id` | list\<int64\> | 官方原文拼写（少一个 l）；只有“公开发布且审核通过”才有 `post_id` |
| `uploaded_bytes` | int64 | `FILE_UPLOAD` 已上传字节，1-indexed |
| `downloaded_bytes` | int64 | `PULL_FROM_URL` 已下载字节，1-indexed |

状态枚举（Get Post Status §Nested data struct）：

- `PROCESSING_UPLOAD`：仅 `FILE_UPLOAD`，上传处理中。
- `PROCESSING_DOWNLOAD`：仅 `PULL_FROM_URL`，TikTok 正在拉取 URL。
- `SEND_TO_USER_INBOX`：仅 Upload 模式，已发收件箱通知，等用户去 App 完成。
- `PUBLISH_COMPLETE`：Direct Post 表示已发布；Upload 表示用户已点收件箱并完成发布。
- `FAILED`：整个流程失败，读 `fail_reason`。

文档给的是枚举集合，不是严格状态转移图；[推断] `PROCESSING_*` 之后可能直接 `PUBLISH_COMPLETE`/`FAILED`。公开帖还要过审核，审核期间不返回 `post_id`；官方给的参考耗时：512 MB <30 s、1 GB 约 1 分钟、4 GB >2 分钟；审核通常 <1 分钟，但可能数小时。

`fail_reason` 文档值：`file_format_check_failed`、`duration_check_failed`、`frame_rate_check_failed`、`picture_size_check_failed`、`internal`、`video_pull_failed`、`photo_pull_failed`、`publish_cancelled`、`auth_removed`、`spam_risk_too_many_posts`、`spam_risk_user_banned_from_posting`、`spam_risk_text`、`spam_risk`。其中 `internal`、`video_pull_failed` 等可重试；`auth_removed`、`spam_risk_*` 文档明确不要重试。

状态端点错误码：400 `invalid_publish_id`、`token_not_authorized_for_specified_publish_id`；401 `access_token_invalid`、`scope_not_authorized`；429 `rate_limit_exceeded`；5xx `internal_error`。

## 4. Webhook

配置与投递（Webhooks Overview §Requirements and Limitations；Events §Webhook Structure）：

- 在 Developer Portal 为 app 配置 HTTPS callback URL；配置后默认订阅所有事件。
- 必须立即返回 200；失败会以指数退避重试，最长 72 小时；采用 “at-least once”，同一事件可能重复，消费端必须幂等。
- 信封字段：`client_key`、`event`、`create_time`（UTC epoch 秒）、`user_openid`、`content`。`content` 是“序列化后的 JSON 字符串”，需要二次解析。

签名（Webhooks Verification §Verify Message Signature）：请求头 `TikTok-Signature: t=1633174587,s=...`；取 `t` 与原始 body，计算 `HMAC-SHA256(client_secret, f"{t}.{raw_body}")` 的 hex，与 `s` 比较；再检查 `t` 与当前时间差是否可接受。必须用原始 body，不能先反序列化再拼。

内容发布事件（Get Post Status §Content Posting webhooks）：

| 事件 | `content` 字段 | 语义 |
|---|---|---|
| `post.publish.failed` | `publish_id`, `reason`, `publish_type` | 发布失败；`reason` 是枚举字符串 |
| `post.publish.complete` | `publish_id`, `publish_type` | 发布完成；Upload 场景用户可能从一个 `publish_id` 创建多条帖子，事件可能多次触发 |
| `post.publish.inbox_delivered` | `publish_id`, `publish_type` | 收件箱通知已送达；`publish_type` 只能是 `INBOX_SHARE` |
| `post.publish.publicly_available` | `publish_id`, `post_id`, `publish_type` | 帖子已公开可见；非公开帖不会触发，除非用户之后转公开 |
| `post.publish.no_longer_publicaly_available` | `publish_id`, `post_id`, `publish_type` | 帖子不再公开；事件名保留官方拼写 `publicaly` |

注意：`publish_type` 的取值文档只明确了 Upload 场景的 `INBOX_SHARE`；Direct Post 对应值未在该页枚举，属未知，不要硬编码猜测。通用 Events 页另有 Video Kit 的 `video.publish.completed`，不要与 Content Posting 的 `post.publish.complete` 混用。事件顺序、重复窗口、`publish_id` 状态保留时长均未在文档中给出。

## 5. 请求限额与每日配额

| 项 | 限额 | 依据 |
|---|---|---|
| Direct Post init | 6 req/min/user access_token | Direct Post §Request |
| Upload init | 6 req/min/user access_token | Upload §Initialize Video Upload |
| 照片 init | 6 req/min/user access_token | Photo §Request |
| `creator_info/query/` | 20 req/min/user access_token | Query Creator Info §Request |
| `status/fetch/` | 30 req/min/user access_token | Get Post Status §Fetch Status endpoint |
| `cancel/` | 文档未给每分钟限额 | Media Transfer Guide §Cancel |

通用规则：请求速率按 1 分钟滑动窗口计算，超限返回 HTTP 429 + `rate_limit_exceeded`；各 API 分别限额（Rate Limits §Rate Limits）。但该页默认表只列了 `/v2/user/info/`、`/v2/video/query/`、`/v2/video/list/` 的 600，Content Posting 的限额写在各自端点页。6 req/min 是“每个 user token、每个端点”还是跨 direct/inbox/photo 共享，文档未写明，属未知。

每日/产品配额（Content Sharing Guidelines §Direct Post API - Developer Guidelines；Upload §Error codes）：

- 未审计 Direct Post：24 小时内最多 5 个用户发布；这些账号在发布时必须为私密账号；内容只能是 `SELF_ONLY`。
- 已审计 Direct Post：每个 API client 有 24 小时 active creator cap，按审计申请表里的 usage estimate 定；每个创作者约 15 帖/天（官方写“typically around 15”，因人而异），且跨所有 API client 共享。
- Upload 收件箱：任意 24 小时内最多 5 个 pending shares；超限 403 `spam_risk_too_many_pending_share`。
- 其他：`spam_risk_too_many_posts`（该用户 24h API 发帖上限）、`reached_active_user_cap`（client 的日活发布用户配额，`creator_info` 里以 HTTP 200 + 该 code 返回）。

## 6. 审计/未审计限制

Direct Post 的官方规则（Content Sharing Guidelines §Direct Post API - Developer Guidelines）：

- 未审计 client 的所有内容限制为私密观看；即使调用 init 时传公开隐私，也不会公开。
- 未审计 client 只能发 `SELF_ONLY`；账号必须在发布时是私密账号；公开账号在 `/publish/video/init/` 会被 403 `unaudited_client_can_only_post_to_private_accounts` 拦截。
- 想事后公开：账号所有者先把账号改为公开，再逐条把帖子隐私改为 “Everyone”；API 不能替用户完成。
- 审计后仍有 creator cap 和 per-creator posting cap（见上），不是“审计即无限”。
- Intended use 明确排除：把其他平台内容任意搬运到 TikTok 的 app；仅服务自己/团队账号的工具（“utility tool to help upload contents to the account(s) you or your team manages”）。这对个人自动化上传器的审计风险是文档级风险，不是实现细节。
- 必需 UX：渲染发布页时调 `creator_info` 并显示昵称；隐私选项只能来自 `privacy_level_options`，必须用户手动选择且无默认值；Comment/Duet/Stitch 默认不勾选，作者禁用时置灰；商业内容披露默认关闭；发布前展示 Music Usage Confirmation 同意声明；展示预览；不得加自家水印/推广；必须轮询状态或处理 webhook。

Upload 端点页与 Get Started - Upload 页未出现上述“未审计只能私密/5 用户”条款；这两条明确写在 Direct Post 指南和 Direct Post 错误码中。不能据此推断 Upload 免审计；只能记录为“文档未声明”，实际以 app 审核结果为准。审计申请页 `https://developers.tiktok.com/application/content-posting-api` 本次返回 HTTP 401（需登录），审计周期未文档化，`unavailable`。

## 7. 未测、矛盾与风险

- 未持有 app 凭据，未实际调用 init/status，也未接收 webhook；所有状态、错误码、重试行为均为 `documented`，不是 `empirically_tested`。
- `brand_content_toggle` / `brand_organic_toggle` 在字段表标 Required=true，但官方 direct-post 示例省略；实际是否必填未知。
- `publish_type` 的 Direct Post 取值未在该页枚举；不要按第三方示例写 `DIRECT_POST`/`DIRECT_PUBLISH`。
- `publicaly_available_post_id` 与 `post.publish.no_longer_publicaly_available` 的拼写是官方原文，解析时不要“修正”，否则字段/事件匹配失败。
- 6 req/min 是否跨 init 端点共享未知；高并发发布应自行串行化并留 429 退避。
- Upload 是否受未审计限制，文档没有正面说明；若产品依赖草稿流，需要向 TikTok 确认，不能把 Direct Post 条款直接套用或直接忽略。
- 照片 `FOLLOWER_OF_CREATOR` 只在私密账号的 `privacy_level_options` 出现；不要硬编码四种隐私值，始终以 `creator_info` 为准。
- UI 回退：官方入口 `https://www.tiktok.com/tiktokstudio/upload` 本次 GET 返回 200（`environment_observed`），未登录、未开表单、未上传；控件、成功条件和 CAPTCHA/登录边界未验证，不能当作 API 保证。

置信度：端点、字段、状态枚举、webhook 名称、限额数字为高（官方页直读）；Upload 是否受未审计限制为中（文档未正面写）；Direct Post 的 `publish_type` 取值、共享限速、`publish_id` 状态保留期为低/未知。

## 8. 官方来源（2026-12-09 读取）

1. https://developers.tiktok.com/docs/en/content-posting-api-reference-direct-post — §Initialize the posting request、§Request、§Response、§Error codes。
2. https://developers.tiktok.com/docs/en/content-posting-api-reference-get-video-status — §Content Status Overview、§Fetch Status endpoint、§Nested data struct、§Content Posting webhooks、§Fail reasons。
3. https://developers.tiktok.com/docs/en/content-posting-api-reference-upload-video — §Initialize Video Upload、§Error codes。
4. https://developers.tiktok.com/docs/en/content-posting-api-reference-query-creator-info — §Overview、§Request、§Response、§Error Codes。
5. https://developers.tiktok.com/docs/en/content-posting-api-media-transfer-guide — §Work with chunks、§Chunk restrictions、§Pull from URL、§Cancel、§Video restrictions。
6. https://developers.tiktok.com/docs/en/tiktok-api-scopes — video 行 `video.publish` / `video.upload`；https://developers.tiktok.com/docs/en/scopes-overview — §User authorization。
7. https://developers.tiktok.com/docs/en/content-sharing-guidelines — §Direct Post API - Developer Guidelines、§Intended Use、§Required UX Implementation in Your App。
8. https://developers.tiktok.com/docs/en/webhooks-overview — §Requirements and Limitations；https://developers.tiktok.com/docs/en/webhooks-events — §Webhook Structure、§Event types；https://developers.tiktok.com/docs/en/webhooks-verification — §Verify Message Signature。
9. https://developers.tiktok.com/docs/en/tiktok-api-v2-rate-limit — §Rate Limits；https://developers.tiktok.com/docs/en/content-posting-api-get-started — §Prerequisites（Direct Post 配置）。

报告路径：`/fast/scratch/trndsttr-media/wave-platforms/tiktok-status.txt`。
