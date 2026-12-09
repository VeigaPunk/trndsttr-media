# X 创建帖与视频媒体 API 核查

**访问日期：2026-12-09。** 图例：`documented`=官方页面明确；`environment_observed`=本次只读 HTTP/本机观察；`empirically_tested`=未执行；`unavailable`=官方路径不存在/已下线。本次未向 `api.x.com` 发认证请求，未上传、未发帖、未提交表单，`empirically_tested=0`。

## 1. 当前创建帖端点

`POST https://api.x.com/2/tweets`；OpenAPI 版本 `2.175`；成功 `201`，响应核心为 `data.id`、`data.text`。

```bash
curl -X POST "https://api.x.com/2/tweets" \
  -H "Authorization: Bearer $X_USER_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"text":"示例","media":{"media_ids":["1880028106020515840"]}}'
```

认证：OAuth 2.0 user context，scopes `tweet.read tweet.write users.read`；刷新令牌另需 `offline.access`。OAuth 1.0a user token 也被 `UserToken` 接受；app-only bearer 不在创建帖的安全方案内。媒体端点当前 scope 写作 **`media`**（不是 `media.write`）。

主要字段（`CreatePostsRequest`，`additionalProperties:false`）：

| 字段 | 约束/语义 |
|---|---|
| `text` | 无媒体时必填；默认最多 280 weighted；X Premium 25,000；NFC/UTF-8 |
| `media.media_ids` | 1–20 个数字 ID；官方称最多 20 图、1 GIF 或 1 视频 |
| `media.preview_media_id` | 选择预览图所用的媒体 ID |
| `media.title` / `description` | 视频/Amplify 卡片标题、描述 |
| `reply.in_reply_to_tweet_id` | 回复目标 ID；`exclude_reply_user_ids` 可排除用户 |
| `reply_settings` | `following｜mentionedUsers｜subscribers｜verified` |
| `poll.options` | 2–4 项，每项 1–25 字符 |
| `poll.duration_minutes` | 5–10080 分钟 |
| `quote_tweet_id` | **Enterprise 专属**；自助 pay-per-use 不可用 |
| `community_id` | 1–19 位数字；发到 Community，成员资格/错误语义未文档化 |
| `for_super_followers_only` / `share_with_followers` / `nullcast` | 受众/时间线控制；`nullcast` 不进入公共时间线 |
| `paid_partnership` / `made_with_ai` | 付费合作、AI 生成媒体披露布尔值 |

计数规则（官方 `Counting Characters`）：拉丁字符权重 1；CJK、emoji、默认其他 Unicode 权重 2，所以默认账号纯中文上限约 **140 字**；URL 一律 23 字符；媒体在官方客户端计 0。Premium 的 25,000 是否按同一权重计算，官方未说明。

文档还明确两处“兼容但丢弃”：
- `poll.reply_settings` 被接受但**不传给后端**；
- `reply.auto_populate_reply_metadata` 被接受但**被丢弃**。

`CreatePostsRequest` 无 `scheduled_at`、无 idempotency key；API 端没有原生定时发布字段。严格 schema 下未知字段会被拒绝；重试创建可能重复发帖 `[INFERENCE]`。

## 2. 视频媒体：v2 分步上传

视频必须走 chunked，不能用一次性的 `POST /2/media/upload`。

```bash
# INIT
curl -X POST "https://api.x.com/2/media/upload/initialize" \
  -H "Authorization: Bearer $X_USER_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"media_type":"video/mp4","total_bytes":123967673,"media_category":"tweet_video"}'
# => data.id, data.media_key（示例 13_1880028106020515840）, expires_after_secs（示例 86400）

# APPEND：每个分片一次；multipart 最大 8 MB，JSON/base64 建议 <=4 MB；segment_index 0..9999
curl -X POST "https://api.x.com/2/media/upload/$MEDIA_ID/append" \
  -H "Authorization: Bearer $X_USER_ACCESS_TOKEN" \
  -F "segment_index=0" -F "media=@chunk0.mp4"

# FINALIZE
curl -X POST "https://api.x.com/2/media/upload/$MEDIA_ID/finalize" \
  -H "Authorization: Bearer $X_USER_ACCESS_TOKEN"

# STATUS：finalize 返回 processing_info 时轮询；command=STATUS 在 quickstart 使用，reference 称可省略
curl "https://api.x.com/2/media/upload?command=STATUS&media_id=$MEDIA_ID" \
  -H "Authorization: Bearer $X_USER_ACCESS_TOKEN"
```

语义：`processing_info.state` 为 `pending → in_progress → succeeded|failed`；只有 `succeeded` 才能挂帖，`failed` 不可用。`check_after_secs` 控制轮询间隔。分片失败可重发同一 `segment_index`；没有独立“恢复”端点，`media_id` 就是会话句柄。`media_key`（形如 `13_<id>`）用于查询/扩展字段；**创建帖只接受 `media_ids`，不要把 `media_key` 填进去**。

上限：单会话最多 10,000 段；`total_bytes` 最大 16 GiB；`media_type` 枚举含 `video/mp4`、`video/webm`、`video/mp2t`、`video/quicktime`；`media_category` 用 `tweet_video`（普通帖）或 `amplify_video`（广告）。字幕文件用 `subtitles`，单段 1 MB。

挂载后仍可能被创建帖拒绝：`403`，`detail` 形如 `This user is not allowed to post a video longer than 20 minutes.`。上传成功不等于可发帖。

## 3. v1.1 与 v2 当前状态

| | v1.1 | v2（当前） |
|---|---|---|
| 端点 | 历史 `POST https://upload.twitter.com/1.1/media/upload.json`，`command=INIT/APPEND/FINALIZE/STATUS` | `POST /2/media/upload/initialize`、`/{id}/append`、`/{id}/finalize`、`GET /2/media/upload?command=STATUS` |
| 文档 | 旧文档 URL 现重定向至 `https://docs.x.com/overview`（`environment_observed`） | 官方 quickstart/reference 为现行 |
| 状态 | 官方论坛公告：**2025-06-09 sunset**；`unavailable`，不应依赖 | `documented` |
| 一次性上传 | 旧 `media/upload` | `POST /2/media/upload` 仅图片/小文件；视频必须 chunked |

官方明确：不要把 `command=INIT/APPEND/FINALIZE` 再发给 `POST /2/media/upload`；那是旧协议。第三方称 v1.1 在 2026 年仍可用，但非官方、本次未测，不构成依赖理由。

## 4. 计费、配额、速率

X API 当前为 **pay-per-usage**，无订阅制。`Post: Create` **$0.015/请求**；**含 URL 的帖 $0.20/请求**；`summoned` $0.010。媒体上传端点未在价格表列单价；仅 `Media Metadata` 标 $0.005/请求，不能推断上传免费。

免费额度：首次购买后 $20 信用；首次自动充值匹配最高 $50；均 3 个月过期。pay-per-use 每月最多 **300 万 Post reads**，超出需 Enterprise。

速率：`POST /2/tweets` 为 **10,000/24h per app、100/15min per user**；`DELETE /2/tweets/:id` 50/15min per user；媒体 INIT/APPEND/FINALIZE 为 180,000/24h per app、**1,875/15min per user**；简单上传 50,000/24h、500/15min；状态查询 100,000/24h、1,000/15min。超限 `429`，读 `x-rate-limit-*`。

## 5. 五目标交付映射

五目标为 `youtube|vimeo|pornhub|tiktok|x`；本卡只覆盖 **x**。

| 交付组件 | X 原生落点 | 编辑能否提供 |
|---|---|---|
| 容器/流 | MP4；H.264 High；AAC-LC；YUV 4:2:0；30/60 fps；像素宽高比 1:1；画面比例 1:3–3:1；progressive、无 open GOP | 能转码/裁剪 |
| 时长/大小 | 默认 0.5 秒–20 分钟、512 MB；Premium/verified 6 小时、16 GB（见矛盾） | 能剪切/降码率，但应由平台约束驱动 |
| 封面 | `media.preview_media_id` | 能选图；视频封面效果未实测 |
| 字幕 | SRT ≤1 MB；先传 `subtitles`，再 `POST /2/media/subtitles` 关联；`language_code` schema 为 `^[A-Z]{2}$` | 能生成 SRT；区域化 BCP47 与两位大写 schema 冲突 |
| 可访问性 | `POST /2/media/metadata`，`metadata.alt_text.text` ≤1000 | 能写替代文本 |
| 文本/元数据 | 280/25k 字符；投票；回复设置；Community；标题/描述 | 能写，但投票选项、社区选择需人 |
| 隐私/受众 | 无逐帖 “private” 字段；`for_super_followers_only`、`nullcast`、`reply_settings`；账号级 protected | 不能替人决定受众 |
| 权利/合规 | `paid_partnership`、`made_with_ai`、`found_media_origin`（provider/id）；无 license/consent 字段 | 不能 |

编辑不能供应：出镜人/音乐/素材的 **consent 与 rights**、账号授权、Community 成员资格、受众声明、付费合作真实性、AI 生成披露真实性、敏感媒体分类、投票/编辑取舍、年龄与法律合规。`media.metadata.audience_policy`、`sensitive_media_warning`、`geo_restrictions` 虽为对象字段，但 schema 未定义具体子字段，不能当作可用的受众/审核 API。

任务样本（父级已记录，`environment_observed`，本次未复测）：1920×1080、H.264 High、yuv420p、30 fps、AAC-LC 48 kHz stereo、141.568 s、123,967,673 B。按时长/大小/编码低于默认 20 分钟/512 MB；但分辨率与 Best practices 的 “32×32 至 1280×1024” 冲突，不能先断言接受或拒绝，也不应据此先转码。只读校验命令（未运行）：

```bash
ffprobe -v error -show_entries stream=codec_name,profile,width,height,pix_fmt,r_frame_rate,channels,sample_rate \
  -show_entries format=duration,size,bit_rate -of json INPUT
```

## 6. 回调/浏览器回退

官方 API → Kimi WebBridge 本地 HTTP CLI → `agent-browser` CLI → Andypip/ADB。UI 入口：`https://x.com/compose/post`；需人工登录/2FA/CAPTCHA，控件（文本区、媒体文件 input、Post 按钮）与成功条件（跳转 `/<user>/status/<id>` 或 “Your post was sent”）**未实测**；浏览器路径不是非官方 API，也不能绕过验证。

## 7. 矛盾与未决

- **视频上限三套数字**：创建帖/媒体文档：默认 20 分钟/512 MB，Premium 6 小时/16 GB；官方 changelog（2026-09-01）：默认 20 分钟/**8 GB**，Premium **125 分钟**/16 GB；X Help `About X Premium`：Premium 视频 **约 3 小时/8 GB（1080p）**。三者冲突，不能把任一当硬上限；创建帖页的 512 MB/20 分钟最保守。
- **分辨率**：Best practices 同一页一边推荐 1280×720、称订阅者可上传 1080p，一边写 “Advanced dimensions 32×32–1280×1024”。1920×1080 是否原生接受：`unavailable`（未实测）。
- **scope**：当前 OpenAPI 写 `media`；旧教程/第三方常写 `media.write`。以当前官方 `media` 为准。
- **引用帖**：创建页警告 `quote_tweet_id` 仅 Enterprise；changelog（2026-04-16）称 Quote-Posts 已从所有自助层移除。自助层 `unavailable`。
- **Premium 文本**：API schema 说 “At most 280 unless X Premium”；Help 说 25,000。CJK 默认仅 140；Premium 的加权计数未说明。
- **字幕格式**：Best practices/媒体介绍称 SRT only；INIT 的 `media_type` 枚举却含 `text/vtt`。VTT 是否可用于视频字幕：未决。
- **状态示例 ID**：reference 示例用 `3_1895000000000000000`，INIT 返回纯数字 ID；以 INIT 返回值为准。
- **Community**：`community_id` 字段存在，但发帖资格、是否支持媒体/投票、错误码均无官方说明。
- **媒体删除**：官方 Media 端点清单无删除上传媒体；只有 `DELETE /2/tweets/:id`（50/15min user）。上传会话按 `expires_after_secs` 过期，示例 86400 秒，不是固定承诺。
- **上传计费**：价格表未列上传端点单价，不能声称免费。
- **无原生定时/幂等**：创建请求无 `scheduled_at`、无 idempotency key；重试存在重复发帖风险 `[INFERENCE]`。

## 8. 官方来源（均 2026-12-09 访问）

核心：
1. `https://docs.x.com/x-api/posts/create-post` — “Media attachments”“OpenAPI `POST /2/tweets`”“CreatePostsRequest/Poll/Reply”。
2. `https://docs.x.com/x-api/media/quickstart/media-upload-chunked` — “Step 1–5”“Media categories”。
3. `https://docs.x.com/x-api/media/quickstart/best-practices` — “Size and duration limits”“Video specifications and recommendations”。

矛盾/补充：
- `https://docs.x.com/changelog` — “Sep 1, 2026 / Media upload and Post-create size and duration limits”；“Apr 16, 2026 / X API pricing update”。
- `https://docs.x.com/x-api/getting-started/pricing` — “Write operations”“Credit balance”。
- `https://docs.x.com/fundamentals/counting-characters` — “Character weights”“URL handling”。
- `https://help.x.com/en/using-x/x-premium` — “Longer posts”“Longer video uploads”。
- `https://devcommunity.x.com/t/media-upload-endpoints-update-and-extended-migration-deadline/241818` — “Update: … sunset on Monday, June 9, 2025”。
- `https://docs.x.com/x-api/fundamentals/rate-limits` — “Manage posts”“Media”。
- `https://docs.x.com/x-api/media/create-media-metadata`、`https://docs.x.com/x-api/media/create-media-subtitles` — `alt_text`/`subtitles` schema。
