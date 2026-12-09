## 域 7 侦察结果：TikTok Content Posting API 与 X API v2 媒体上传/发帖（官方文档）

证据等级说明：**documented** = 官方文档正文所述；**environment-observed** = 本次用 `curl` 直接观察到的 HTTP 行为（状态码/重定向）；**empirically-tested** = 无（本任务无凭据，且契约禁止真实发帖，故所有“能上传/能发帖”的能力最高只到 documented）；**unavailable** = 官方站点无此内容。

---

### 一、TikTok：两条发布路径与端点

| 能力/事实 | 来源 | 等级 | 与 FFmpeg 基线/本地契约的关系 |
|---|---|---|---|
| 直发（Direct Post）初始化：`POST https://open.tiktokapis.com/v2/post/publish/video/init/`，scope **`video.publish`** | https://developers.tiktok.com/doc/content-posting-api-reference-direct-post | documented | 我们是“本地渲染→直发”，走此端点；必须先调 creator_info |
| 草稿/收件箱（Upload）：`POST https://open.tiktokapis.com/v2/post/publish/inbox/video/init/`，scope **`video.upload`**，只把视频送进用户 inbox，由用户在 App 内完成编辑发布 | https://developers.tiktok.com/doc/content-posting-api-reference-upload-video | documented | 不是全自动；状态会停在 `SEND_TO_USER_INBOX`，工具必须把它当“成功投递”而非“已发布” |
| 直发前置：`POST https://open.tiktokapis.com/v2/post/publish/creator_info/query/`，scope `video.publish`，**每 token 20 次/分钟** | https://developers.tiktok.com/doc/content-posting-api-reference-query-creator-info | documented | 每次渲染发布页都必须重新查，不能缓存 |
| 照片发布统一端点：`POST /v2/post/publish/content/init/`，必填 `post_mode`（`DIRECT_POST`/`MEDIA_UPLOAD`）+ `media_type`（`PHOTO`），scope `video.publish` 或 `video.upload` | https://developers.tiktok.com/doc/content-posting-api-reference-photo-post | documented | 照片仅支持 PULL_FROM_URL（不能 FILE_UPLOAD），最多 35 张、标题 90 字符、描述 4000 字符 |
| 视频初始化响应给 `publish_id` + `upload_url`（仅 FILE_UPLOAD），**`upload_url` 有效期 1 小时** | https://developers.tiktok.com/doc/content-posting-api-reference-direct-post | documented | 大文件上传必须 1 小时内完成，否则 403 |
| 取消进行中的 PULL_FROM_URL：`POST /v2/post/publish/cancel/`（best-effort） | https://developers.tiktok.com/doc/content-posting-api-media-transfer-guide | documented | 可用于超时/用户取消 |

### 二、TikTok：FILE_UPLOAD / PULL_FROM_URL 与分片规则

| 能力/事实 | 来源 | 等级 | 关系 |
|---|---|---|---|
| `source` 二选一：`FILE_UPLOAD`（本地文件，服务端返回 upload_url）或 `PULL_FROM_URL`（TikTok 回源拉取） | https://developers.tiktok.com/doc/content-posting-api-reference-direct-post | documented | 本机工具用 FILE_UPLOAD；若已有 CDN 则用 PULL_FROM_URL（且禁止 FILE_UPLOAD 走服务器文件） |
| `total_chunk_count` 应等于 `video_size / chunk_size` **向下取整** | https://developers.tiktok.com/doc/content-posting-api-media-transfer-guide | documented | 分片数算错会 400（`Content-Range` 与实际进度不符报 416） |
| 每片 **≥5 MB 且 ≤64 MB**；最后一片可大于 `chunk_size`，**最大 128 MB** | 同上 | documented | 5 MB 下限意味着 <5 MB 视频必须整片上传 |
| 总大小 **<5 MB → 整片上传**（`chunk_size` = 文件字节数，`total_chunk_count`=1）；**>64 MB → 必须多片** | 同上 | documented | 我们的成片通常 >5 MB，需分片 |
| 分片数 **1–1000**；分片**必须顺序上传** | 同上 | documented | 不能并发乱序 |
| 上传请求：`PUT {upload_url}`，头 `Content-Type`（`video/mp4`/`video/quicktime`/`video/webm`）、`Content-Length`（本片字节）、`Content-Range: bytes {first}-{last}/{total}`，body 为二进制 | https://developers.tiktok.com/doc/content-posting-api-reference-direct-post | documented | 可直接用 `curl --data-binary @chunk`，无需 multipart |
| 分片响应：**206** 表示中间片成功、**201** 表示全部完成；400/403（upload_url 过期）/404/416/5xx（应重试本片）；响应头 `Content-Range: bytes 0-{uploaded}/{total}` | https://developers.tiktok.com/doc/content-posting-api-media-transfer-guide | documented | 可据此做断点续传校验 |
| PULL_FROM_URL 前置：URL 必须 https、**不得重定向**（3xx 视为无效）、下载任务 **1 小时**超时、TikTok 入口带宽可达 **100 Mbps** | 同上 | documented | 自建对象存储直链需支持 Range 且稳定 1 小时 |
| 官方提供**免校验测试 URL**（`https://sf16-va.tiktokcdn.com/obj/eden-va2/.../3min.mp4`）用于联调 PULL_FROM_URL | 同上（正文 callout 内链接） | documented | 仅测试用，不可用于生产 |
| 域名/URL 前缀所有权：在 TT4D「Manage URL properties」添加；域名可含子域（验证 `static.example.com` → `video.static.example.com` 也算），**URL Prefix = `https://` + host + path + `/`**，host 不得为 IP；未验证调用返回 403 `url_ownership_unverified` | 同上 | documented | 生产必须做 DNS 签名验证；这是硬门槛 |

### 三、TikTok：状态、限流、未审核限制

| 能力/事实 | 来源 | 等级 | 关系 |
|---|---|---|---|
| 状态查询 `POST /v2/post/publish/status/fetch/`，scope `video.upload`/`video.publish`，**30 次/分钟**；状态枚举 `PROCESSING_UPLOAD`、`PROCESSING_DOWNLOAD`、`SEND_TO_USER_INBOX`、`PUBLISH_COMPLETE`、`FAILED`；`publicaly_available_post_id` 仅在公开且过审后返回 | https://developers.tiktok.com/doc/content-posting-api-reference-get-video-status | documented | 轮询 or webhook；处理耗时参考：512 MB <30 s，1 GB ≈1 min，4 GB >2 min |
| Webhooks：`post.publish.failed`、`post.publish.complete`、`post.publish.inbox_delivered`、`post.publish.publicly_available`、`post.publish.no_longer_publicaly_available`（需在开发者后台配置回调） | 同上 | documented | 比轮询省配额，但需公网回调 |
| 初始化限流：**每 user access_token 6 次/分钟**（video/init 与 content/init 均同） | https://developers.tiktok.com/doc/content-posting-api-reference-direct-post ；…/content-posting-api-reference-photo-post | documented | 批量发布必须排队+退避 |
| 平台级限流文档只列了 `/v2/user/info/`、`/v2/video/query/`、`/v2/video/list/` 各 **600/分钟**（1 分钟滑动窗口，超限 429 `rate_limit_exceeded`）；Content Posting 未列全局值 | https://developers.tiktok.com/doc/tiktok-api-v2-rate-limit | documented | Content Posting 的实际应用级配额属未知（见缺口） |
| 未审核（unaudited）客户端：内容**只能 SELF_ONLY 观看**；**24 小时内最多 5 个用户**可发布，且这些账号发布时**必须是私密账号**；想公开需账号转公开后逐条改为“所有人” | https://developers.tiktok.com/doc/content-sharing-guidelines | documented | 这直接否定“装上就能公开发”的假设 |
| 未审核直发私密账号会被拦：错误 `unaudited_client_can_only_post_to_private_accounts`；`privacy_level` 不在 creator_info 返回集合内报 `privacy_level_option_mismatch` | https://developers.tiktok.com/doc/content-posting-api-reference-direct-post | documented | 必须用 creator_info 的 `privacy_level_options` 渲染，不得写死 |
| 审核后仍有上限：每个 client 有 24h 活跃创作者上限（按审核申请里的预估）；单创作者 **约 15 帖/天**（跨所有 API client 共享） | https://developers.tiktok.com/doc/content-sharing-guidelines | documented | 排产器需按天配额 |
| 其他直发错误：`spam_risk_too_many_posts`（该用户当日 API 发帖上限）、`spam_risk_user_banned_from_posting`、`reached_active_user_cap` | https://developers.tiktok.com/doc/content-posting-api-reference-direct-post | documented | 均不可盲目重试 |
| Upload 路径另有：`spam_risk_too_many_pending_share` —— **24 小时内最多 5 个待处理草稿** | https://developers.tiktok.com/doc/content-posting-api-reference-upload-video | documented | 草稿路径吞吐天生很低 |
| creator_info 关键字段：`privacy_level_options`（公开号：PUBLIC_TO_EVERYONE / MUTUAL_FOLLOW_FRIENDS / SELF_ONLY；私密号：FOLLOWER_OF_CREATOR / MUTUAL_FOLLOW_FRIENDS / SELF_ONLY）、`comment_disabled`、`duet_disabled`、`stitch_disabled`、`max_video_post_duration_sec`、头像 URL TTL 2 小时 | https://developers.tiktok.com/doc/content-posting-api-reference-query-creator-info | documented | 时长必须与 `max_video_post_duration_sec` 比对后再发 |

### 四、TikTok：UX/合规硬要求（官方“Content Sharing Guidelines”，即 UX guidelines）

来源统一为 https://developers.tiktok.com/doc/content-sharing-guidelines ，等级 documented：

- 上传页必须展示创作者昵称；creator_info 表示“当前不可发”时必须中止并提示稍后再试。
- 视频时长必须对照 `max_video_post_duration_sec` 校验。
- 必须允许用户填写标题；**隐私状态必须由用户从下拉手动选择，且不得有默认值**，选项严格来自 `privacy_level_options`。
- 评论/合拍/拼接：若 creator_info 标明被禁用，则置灰；**默认全部不勾选**；照片帖只展示“允许评论”。
- 发布前必须有同意声明：“By posting, you agree to TikTok's Music Usage Confirmation”；商业内容另加 Branded Content Policy 文案。
- 商业内容披露默认关闭；开启后必须二选一（Your Brand / Branded content）；**Branded content 不能设为 private**，需禁用“仅自己”或自动切公开。
- **禁止给内容加品牌水印/logo/推广文字**（违规可致内容删除或封号）。
- 必须展示待发内容预览；只有用户明确同意后才开始传输；需告知“发布后需数分钟处理才可见”。
- 必须轮询 status 或接 webhook，让用户看到状态。
- `client_secret` 不得泄露、不得嵌入开源项目。
- 传输方式选择：内容已在自有服务器 → 用 PULL_FROM_URL；在用户设备 → 用 FILE_UPLOAD；**已在服务器却用 FILE_UPLOAD 属违规导向**。
- 明令不接受：搬运其他平台内容的 app、仅供内部/自用的工具（“Not acceptable: A utility tool to help upload contents to the account(s) you or your team manages”）。→ 这对“公开 CLI 工具”定位是重大合规约束，需在仓库里明确写出。

### 五、TikTok：媒体约束（视频/图片）

来源 https://developers.tiktok.com/doc/content-posting-api-media-transfer-guide#video_restrictions ，等级 documented：

| 项 | 值 | 与 FFmpeg 的关系 |
|---|---|---|
| 容器 | MP4（推荐）、WebM、MOV | `-f mp4` 直出即合规 |
| 视频编码 | H.264（推荐）、H.265、VP8、VP9 | `libx264` 最稳 |
| 帧率 | **23–60 FPS** | 避免 120fps；23.976 亦在范围内 |
| 分辨率 | 宽高各 **360–4096 px** | 1080×1920 合规 |
| 时长 | API 最长 **10 分钟**；账号实际可发 3/5/10 分钟不等，用户可在 App 内裁剪 | 需按 creator_info 的 `max_video_post_duration_sec` 裁剪 |
| 大小 | **最大 4 GB** | 分片阈值 5 MB/64 MB 与 4 GB 上限共同决定分片数 |
| 图片 | WebP、JPEG，最大 1080p | 缩略图/封面走 PULL_FROM_URL |
| 音频编码/比特率/色度采样 | **文档未规定** | 缺口：只能用 H.264+AAC+yuv420p 的经验值，无官方保证 |

### 六、X（Twitter）API v2：媒体上传

| 能力/事实 | 来源 | 等级 | 关系 |
|---|---|---|---|
| 分片上传四步：`POST /2/media/upload/initialize` → `POST /2/media/upload/{id}/append` → `POST /2/media/upload/{id}/finalize` → `GET /2/media/upload?command=STATUS&media_id=...` | https://docs.x.com/x-api/media/quickstart/media-upload-chunked | documented | 视频必须走这条；简单上传只收图片/字幕 |
| **禁止**再向 `POST /2/media/upload` 发送 `command=INIT/APPEND/FINALIZE`（旧协议） | 同上 | documented | 老教程代码会直接失效 |
| initialize 必须发 **JSON**（`media_type`、`total_bytes`、`media_category`），返回 `data.id`、`media_key`、`expires_after_secs`（示例 86400） | 同上 | documented | media_id 24h 内需挂到帖子上 |
| `total_bytes` 上限 **17179869184（16 GiB）** | https://docs.x.com/x-api/media/initialize-media-upload | documented | 本地契约需在 ffmpeg 输出后先算 size |
| append 每片 **≤8 MB**（字幕 1 MB）；JSON base64 时 **≤4 MB**；**最多 10,000 片**（`segment_index` 0–9999） | https://docs.x.com/x-api/media/quickstart/media-upload-chunked ；https://docs.x.com/x-api/media/append-media-upload | documented | 4 MB 分片最稳（base64 膨胀约 1/3） |
| append 同时支持 multipart（`media=@chunk`）与 JSON（base64） | 同上 | documented | 走 multipart 可省 1/3 带宽 |
| finalize 后可返回 `processing_info`（`state: pending`、`check_after_secs`），需轮询 STATUS；状态 `pending → in_progress → succeeded/failed` | https://docs.x.com/x-api/media/quickstart/media-upload-chunked | documented | 轮询间隔用 `check_after_secs`，勿硬编码 |
| 一次性上传 `POST /2/media/upload`：`media`（base64 或 multipart 原始字节）+ `media_category`，仅图片/小文件 | https://docs.x.com/x-api/media/upload-media | documented | 图片封面可用 |
| `media_type` 枚举含 `video/mp4`、`video/webm`、`video/mp2t`、`video/quicktime`、`image/jpeg|png|gif|webp|bmp|pjpeg|tiff`、`text/srt`、`text/vtt` | https://docs.x.com/x-api/media/initialize-media-upload | documented | mp4 覆盖我们的需求 |
| `media_category` 枚举：`tweet_image`、`tweet_video`、`tweet_gif`、`amplify_video`、`dm_image`、`dm_video`、`dm_gif`、`subtitles` | 同上 | documented | 普通发帖用 `tweet_video` |
| 发帖 `POST https://api.x.com/2/tweets`，body `media: { media_ids: [...] }`（按数组顺序附加），`text` 在提供 media 时可空 | https://docs.x.com/x-api/posts/create-post | documented | 需先拿到 media_id |
| 一条帖子媒体上限：**20 张图 / 1 个 GIF / 1 个视频** | 同上 | documented | 视频帖只能单视频 |
| 上传成功≠能挂帖：`POST /2/tweets` 会按发帖人权益再校验一次，超时长返回 **403**，detail 为 `This user is not allowed to post a video longer than N minutes.` | https://docs.x.com/x-api/media/quickstart/best-practices | documented | 必须在发帖层处理 403，不能只看 finalize 成功 |
| 引用帖（`quote_tweet_id`）**仅 Enterprise**，自助按量付费层不可用 | https://docs.x.com/x-api/posts/create-post | documented | 工具若做引用转发需标 Enterprise 门槛 |

### 七、X：视频限制（纠正任务书中的“140s”）

来源 https://docs.x.com/x-api/media/introduction 与 https://docs.x.com/x-api/media/quickstart/best-practices ，等级 documented：

| 场景 | 默认账号 | X Premium/认证 |
|---|---|---|
| 帖子视频（`tweet_video`/`amplify_video`） | **20 分钟 / 512 MB** | **6 小时 / 16 GB** |
| 私信视频（`dm_video`） | **140 秒 / 512 MB** | **10 分钟 / 1 GB** |
| 最短时长 | **0.5 秒** | 同 |
| 图片 | 5 MB（JPG/PNG/GIF/WEBP） | 同 |
| GIF | 15 MB（分片）/ 5 MB（简单上传） | 同 |
| 字幕 | 1 MB（仅 SRT，单片 ≤1 MB） | 同 |

> **重要**：任务书里的 “140s” 是**私信**视频上限，不是帖子视频上限。帖子视频当前是 20 分钟（免费）/6 小时（Premium）。
> **文档冲突（不确定项）**：`docs.x.com/changelog` 2026-09-01 条目写“默认 20 分钟 / **8 GB**，Premium **125 分钟** / 16 GB”，与当前三处页面（512 MB、6 小时、361 分钟）不一致；只能以线上 403 文案实测，但本任务无凭据，故标记为未定。

视频编码规格（documented，来源 best-practices）：
- 编码 **H264 High Profile**；帧率 **30/60 FPS**，且 **≤60 FPS**。
- 尺寸 **32×32 – 1280×1024**；宽高比 **1:3 – 3:1**；像素比 **1:1**；像素格式**仅 YUV 4:2:0**。
- 音频 **AAC LC**（不支持 HE-AAC），**单声道或立体声**（不支持 5.1）。
- **不得有 open GOP**；**必须 progressive**。
- 推荐：720p（1280×720 / 720×1280 / 720×720），最低视频码率 5000 kbps、音频 128 kbps；1080p 播放仅订阅用户。
- 转成 ffmpeg 口径：`-c:v libx264 -profile:v high -pix_fmt yuv420p -r 30 -c:a aac -ac 2 -movflags +faststart`（faststart 非文档要求，属工程惯例）。
- **文档内部冲突（不确定项）**：同页推荐 720×1280 竖屏，但“Advanced”写尺寸上限 1280×1024，竖屏 1280 高已越界。需实机验证。

### 八、X：OAuth 2.0 scopes 与鉴权

来源 https://docs.x.com/resources/fundamentals/authentication/oauth-2-0/authorization-code ，等级 documented：

| scope | 含义 | 备注 |
|---|---|---|
| `tweet.read` | 读取可见帖子 | Create Post 端点声明需要 |
| `tweet.write` | 代为发帖/转发 | 发帖必需 |
| `users.read` | 读取账号信息 | Create Post 端点声明需要 |
| `offline.access` | 发放 refresh token，否则 access token 仅 **2 小时** | 定时发布必需 |
| `media` | 上传/访问媒体 | **官方明示：`media` 取代已弃用别名 `media.write`；既有 `media.write` token 继续可用** |

其他（documented）：
- 新建 app **只能用 OAuth 2.0**，OAuth 1.0a 对新 app 关闭，**计划 2027-03-31 退役**；老 app 可并存迁移。
- 授权码 + PKCE 与 refresh token 为支持的 grant；另有 OAuth1→OAuth2 token 交换 grant。
- 媒体端点鉴权标注为 `OAuth2UserToken / UserToken`（即 OAuth2 用户令牌，兼容 OAuth1 用户令牌）。

### 九、X：限流与计费/层级的发帖约束

| 能力/事实 | 来源 | 等级 | 关系 |
|---|---|---|---|
| `POST /2/tweets`：**Per App 10,000/24hrs**，**Per User 100/15min** | https://docs.x.com/x-api/fundamentals/rate-limits | documented | 单账号高频发帖会被 100/15min 卡住 |
| `POST /2/media/upload`：50,000/24hrs（app）、500/15min（user） | 同上 | documented | — |
| `initialize`/`append`/`finalize`：各 **180,000/24hrs（app）、1,875/15min（user）** | 同上 | documented | 分片多也不易触顶 |
| `GET /2/media/upload`（STATUS）：100,000/24hrs（app）、1,000/15min（user） | 同上 | documented | — |
| 计费模式：**按量付费（预付 credits）**，按 app 计量，**每月 300 万条帖子读取上限**，超出需 Enterprise | https://docs.x.com/x-api/fundamentals/post-cap | documented | 发帖侧成本未在文档中定价 |
| 计费“Tracked endpoints”只列读取类（lookup/search/stream/timelines/engagement/lists/spaces）；失败请求不计费；文档称单价随“read vs write”而异，具体价目指向 Developer Console | 同上 | documented | **写操作是否计费、单价多少 = 未知**（见缺口） |
| 自助层为按量付费；`quote_tweet_id` 仅 Enterprise | https://docs.x.com/x-api/posts/create-post | documented | 层级差异是功能性的，不只是配额 |

### 十、X：v1.1 分片上传弃用状态（任务书重点）

| 事实 | 来源 | 等级 |
|---|---|---|
| 2025-01-16 v2 媒体上传端点发布 | https://docs.x.com/changelog | documented |
| 2025-02-25 官方公告：**弃用 legacy v1.1 媒体上传端点**，自助层（Free/Basic/Pro）原定 **2025-03-31** | https://devcommunity.x.com/t/deprecating-the-v1-1-media-upload-endpoints/238196 | documented（X 官方开发者论坛） |
| 2025-03-24 延期至 **2025-04-30**，称“final deadline” | https://devcommunity.x.com/t/extended-deadline-for-v1-1-media-upload-endpoints/240122 | documented |
| 2025-04-30 再次延期：正文写 **2025-05-30**，同帖顶部更新写 **“v1.1 媒体上传端点将于 2025-06-09（周一）日落”**；同时宣布 `POST /2/media/upload` 的 `command` 参数弃用、该端点仅保留一次性图片/字幕上传 | https://devcommunity.x.com/t/media-upload-endpoints-update-and-extended-migration-deadline/241818 | documented（同一帖内日期自相矛盾，取“6/9 日落”为准） |
| 文档层面已下线：`https://developer.x.com/en/docs/x-api/v1/media/upload-media/api-reference/post-media-upload-init` 现 **307 → https://docs.x.com/overview**（v1.1 文档整体不再提供） | 本次 curl 实测 | environment-observed |
| 当前文档不再出现 `upload.twitter.com/1.1/media/upload.json`，只保留 v2 流程，并称 `command=INIT/APPEND/FINALIZE` 是“previous upload protocol” | https://docs.x.com/x-api/media/quickstart/media-upload-chunked | documented |

结论：**v1.1 分片上传已被官方宣布于 2025-06-09 日落，文档已下线**；仓库不应再实现它。

---

### 缺口（gaps / unknowns）

**TikTok**
1. **音频编码/码率/色度采样无官方规定**（限制表只列视频编码）。H.264+AAC+yuv420p 属工程经验，非文档保证。
2. **Content Posting 的应用级（app-level）总配额未公开**：官方限流页只列 3 个查询端点各 600/分钟；直发只有“每 token 6 次/分钟（init）”“20/分钟（creator_info）”“30/分钟（status）”。单 app 能并发多少创作者未知。
3. **审核（audit）流程与时长无公开 SLA**；审核通过后才解除“仅私密/SELF_ONLY + 5 用户/24h”。
4. **“未审核只能发私密账号”与“只能 SELF_ONLY”两条限制的准确叠加关系**：错误码 `unaudited_client_can_only_post_to_private_accounts` 指向账号须为私密，而文档又说内容只能 SELF_ONLY。两者是否同时强制，文档未给出判定顺序。
5. **最后一片上限 128 MB** 与“每片 ≤64 MB”的表述在原文中并列出现（“except for the final chunk, which can be greater than chunk_size (up to 128 MB)”），是否意味着最后一片允许 64–128 MB 未给示例；保守实现应按 ≤64 MB 切。
6. **直发体 `brand_content_toggle`/`brand_organic_toggle` 的必填性**：表格里前者 Required=`true`、后者该单元格为空（疑表格合并遗漏）；若真必填，则每次直发都要显式传两个布尔值。
7. **`disable_duet`/`disable_stitch`/`disable_comment`/`video_cover_timestamp_ms` 的必填标记在表格中缺失**（仅 `privacy_level`、`source`、`title` 有明确 true/false）。
8. **4 GB 上限是否同样适用于 PULL_FROM_URL**（限制表写在通用“Size restrictions”，未区分传输方式）。
9. **照片帖 `/v2/post/publish/content/init/` 的完整错误码表与 `post_mode=MEDIA_UPLOAD` 的 App 版本要求（≥31.8）之外的兼容矩阵**未细读（本次聚焦视频）。
10. 未做任何**实测**（无凭据；且契约禁止真实发布）。

**X**
1. **体积/时长文档自相矛盾**：页面写 512 MB / 20 分钟 / 6 小时（361 分钟），changelog（2026-09-01）写 8 GB / 20 分钟 / 125 分钟。需一次真实 403 文案或控制台配额页确认。
2. **尺寸上限冲突**：`32×32 – 1280×1024` 与推荐竖屏 `720×1280` 互斥（1280 高 > 1024）。竖屏 1080×1920 是否被接受无官方结论。
3. **写操作计费未知**：Usage & Billing 只列读取类计费端点，单价“read vs write 不同”但价目指向 Developer Console（需登录，未取）。
4. **`media` scope 与 `media.write` 的过渡期截止时间未公布**（仅说“现有 media.write token 继续可用”）。
5. **`POST /2/tweets` body 中 `media` 对象的完整子字段**（`media_ids`、`tagged_users` 等）在抓取的 HTML 中被折叠（“Show child attributes”），只从正文确认 `media.media_ids`。
6. **v1.1 端点日落后的实际返回码**（410 Gone / 404 / 仍可用）未实测；官方公告与第三方说法不一致，本次只取官方公告。
7. 未做任何**实测**（无凭据；禁止真实发帖）。

**跨域**
- 两端都**没有**“本地 ffmpeg 产物直接通过官方 API 发布”的可验证端到端证据；本报告所有“可发布”表述均为 documented，不是 empirically-tested。
- 本机环境：`ffmpeg n9.0.2`、`curl`、`jq` 存在（`/usr/bin/ffmpeg`、`/usr/bin/curl`、`~/.local/bin/jq`），node 走 fnm `v24.23.0`；本次未安装任何工具，未写任何项目文件（临时抓取仅在 `/fast/scratch/mediarecon/d7`、`d7x`）。
