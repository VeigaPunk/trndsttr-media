# X（Twitter）发布面 · 只读侦察

访问日期 **2026-12-09**。范围：X 官方 Help Center 与 X API v2.175；未上传、未提交表单、未调用私有 GraphQL/内部端点。证据标签：`documented` / `environment_observed` / `empirically_tested` / `unavailable`；本项**无 `empirically_tested`**。

## 1. 官方入口

| 面 | 入口 | 说明 |
|---|---|---|
| 原生 Web | `x.com` 的 Post compose | 官方步骤见 How to Post；官方未给出 `x.com/compose/post` 深链，故不把该深链写入 catalog |
| X Pro | `https://pro.x.com/` | 官方 How to use X Pro |
| Media Studio | `https://studio.x.com` | 仅 verified subscribers 可用 |
| API | `https://api.x.com/2/...` | OAuth2 user token；发帖 scope：`tweet.read tweet.write users.read`；媒体端点 scope：`media` |

浏览器面只能作为 UI fallback，需人工登录/2FA/CAPTCHA，不得当作 API 或文档化保证。

## 2. 上传生命周期（`documented`）

官方 v2 chunked flow：

```http
POST /2/media/upload/initialize
{"media_type":"video/mp4","total_bytes":123967673,"media_category":"tweet_video"}

POST /2/media/upload/{id}/append      -F segment_index=0 -F media=@chunk0.mp4
POST /2/media/upload/{id}/finalize
GET  /2/media/upload?command=STATUS&media_id={id}
```

- 返回 `data.id`、`media_key`、`expires_after_secs`（示例 86400）；媒体处理态：`pending → in_progress → succeeded | failed`。
- 每段 ≤8 MB（`subtitles` 为 1 MB；JSON/base64 时段 ≤4 MB）；最多 10,000 段；可暂停/续传/重试单段。
- 上传成功不等于可发布：`POST /2/tweets` 会按**发帖用户**的 Premium/verified 状态再次校验，超限返回 `403`。
- 速率（user token）：`POST /2/tweets` 100/15min；`initialize/append/finalize` 各 1,875/15min；`POST /2/media/metadata` 500/15min；`POST /2/media/subtitles` 100/15min。
- 发帖：

```json
POST /2/tweets
{"text":"...","media":{"media_ids":["<video_id>"],"preview_media_id":"<image_id>"}}
```

`preview_media_id` 官方语义是“用作 preview image 的 media id”，即最接近自定义封面的 API 路径；未实测。`quote_tweet_id` 需 Enterprise。

## 3. 文本 / 字幕 / 替代文本（`documented`）

- 文本：默认 **280** 字符；Premium 最高 **4,000**；Media Studio 仅 **280**。媒体不计字符。
- 图片 alt：`POST /2/media/metadata`

```json
{"id":"<image_id>","metadata":{"alt_text":{"text":"..."}}}
```

`text` 上限 **1,000** 字符。官方帮助明确：**视频不能加 image description/alt text**。
- 字幕：上传 SRT 时 `media_category=subtitles`，再关联到视频：

```http
POST /2/media/upload
-F media=@captions.srt -F media_category=subtitles

POST /2/media/subtitles
{"id":"<video_id>","media_category":"TweetVideo",
 "subtitles":{"id":"<srt_id>","language_code":"EN","display_name":"English"}}
```

注意 `media_category` 大小写：上传枚举是 `subtitles`，关联接口枚举是 `TweetVideo`。SRT 上限 1 MB；严格时间码格式；官方称**一视频仅一条字幕轨**；仅当字幕语言匹配观看者设备/X 语言时显示。原生 Web composer 的 “Upload caption file (.srt)” 官方注明 **web only**；Media Studio 走 Subtitles 标签；自动字幕由 Microsoft Azure 语音转文本生成。

## 4. 裁剪 / 缩略图 / 编辑边界

- Web 官方 FAQ：视频最小 32×32；最大 1920×1200 与 1200×1900；宽高比 **1:2.39–2.39:1**；≤**40 fps**；≤**25 Mbps**。
- API best practices：宽高比 **1:3–3:1**；尺寸 32×32–**1280×1024**；≤**60 fps**；H.264 High Profile、YUV 4:2:0、AAC-LC、progressive、closed GOP、最低 5 Mbps；1080p 播放仅订阅者。
- 照片裁剪/滤镜/贴纸仅 iOS/Android App；视频 trim 仅移动 App；**Media Studio 明确声明不具备媒体编辑能力**（LiveCut 只能对片段生成副本）。原生 Web composer 没有文档化的裁剪/trim，故裁剪、补边、转码应由本地 FFmpeg 完成。
- 缩略图：Media Studio 可选视频帧或上传自定义图，要求与视频同宽高比；**Safari 不支持上传自定义缩略图**。原生 Web composer 无文档化自定义封面。API 用 `preview_media_id`，但需先上传图片并取得 media id。
- 编辑**不能**提供：同意/授权（X 无 consent 字段）、版权/音乐/肖像许可、受众声明。X 的声明字段是 `paid_partnership`、`made_with_ai`、`nullcast`、`for_super_followers_only`、`reply_settings`；`geo_restrictions`/`audience_policy` 在 schema 中只是无属性说明的 object，**不得猜内部键**。X 文档未发现 “made for kids” 类字段。

## 5. 调度状态

- **X Pro**：官方支持 schedule；在 **Scheduled** 列查看/编辑/删除；不支持定时 DM。
- **Media Studio**：每账号一次只能调度一条；调度后**不能编辑**，只能删除重建；在 x.com 改期会生成较低质量媒体副本并丢失 Media Studio 元数据；上限 **1,000 条 draft 或 scheduled**。
- **Ads**：另有 Promoted-only 的 scheduled posts。
- **原生 x.com composer**：官方 Using X 索引未列该主题，未找到官方步骤页；第三方指南的日历图标/Unsent 路径不采用，标为 `unavailable`（仅指“官方文档未覆盖”）。
- **API**：`CreatePostsRequest` 无 `scheduled_at`，未检索到 v2 调度端点；只能在客户端 cron/队列到点调用 `POST /2/tweets`。平台侧只有媒体处理态，不是调度态。
- 删除：`DELETE /2/media/subtitles` 存在；Media Studio 删除已发布媒体会导致帖子播放报错。

## 6. 限额矛盾与层级（必须记录）

| 项 | 官方说法（互相不一致） |
|---|---|
| 非 Premium 时长 | Web 帮助：**140 s**；API v2：**20 min** |
| Premium 时长 | Web：**4 h**；API：**6 h**；Media Studio：**约 3 h** |
| Premium 大小 | Web/API：**16 GB**；Media Studio：**8 GB** |
| 1080p 窗口 | Media Studio：≤2 h；Web 同页又称 “<4 h 1080p”，但 2–4 h 必须 720p，实际 1080p 仅 <2 h |
| 分辨率/帧率 | Web：1920×1200、40 fps；API：1280×1024、60 fps（1080p 为订阅者例外） |
| 媒体数量 | Web composer：最多 4 个媒体项；API：最多 20 张照片、1 GIF 或 1 视频 |
| 字幕语言 | 文档称 BCP47，但 schema 是 `^[A-Z]{2}$`（只接受 `EN`，`en-US` 可能被拒） |
| SRT 定义 | 官方写成 “Secure Reliable Transport”，实际是 **SubRip Subtitle**，文档笔误 |

`environment_observed`：本机 `xurl` 未安装；官方示例可用 `curl` 等价执行。以上 API 版本为 OpenAPI `2.175`；帮助页更新时间 2026-11-19/20。

## 7. 样例映射（derived，未实测）

父级样本：141.568 s、123,967,673 B、1920×1080、H.264 High、yuv420p、30 fps、AAC-LC stereo 48 kHz、约 7.0 Mbps。

- **141.568 s 超过非 Premium 140 s 上限 1.568 s**；按帮助页，非 Premium 会在上传/发帖环节被拒或引导升级。API 文档的 20 min 默认值与帮助页冲突，不能作为免 Premium 依据。
- Premium：2 分 21 秒 <2 h 的 1080p 窗口，118 MiB <16 GB，30 fps/7 Mbps/codec 均符合，**按文档可原样上传**；但 1080p 播放仅订阅者，非 Premium 应交付 1280×720。
- 非 Premium：精确剪到 ≤140.000 s，并用 720p profile；不要仅因“平台会转码”而盲目重编码。实际非 Premium 1080p 是否被拒/降采样未文档化。

## 8. 五目标交付映射

五目标平台：`youtube` / `vimeo` / `pornhub` / `tiktok` / `x`；本报告只填 **x 列**，父级合并。

建议 `platforms/x.json` 取值：

```json
{
  "accepted_containers": ["mp4","mov"],
  "video_codecs": ["h264"],
  "audio_codecs": ["aac"],
  "max_bytes": 536870912,
  "max_duration_seconds": 140,
  "profiles": {
    "landscape": {"width":1920,"height":1080},
    "portrait":  {"width":1080,"height":1920},
    "square":    {"width":1080,"height":1080}
  },
  "api": {"documented": true,
          "docs_url": "https://docs.x.com/x-api/media/introduction"}
}
```

`notes` 必须写：Premium 16 GB/4 h（Web）/6 h（API）、Media Studio 8 GB/3 h、1080p 需 Premium、Web composer 仅 4 媒体项、API 20 照片、title/description 元数据长度未知故填 `null`、发帖文本 280/4,000。

五个组件中，**编辑不能供给**：同意/释放书、版权与音乐/肖像许可、受众声明（`paid_partnership`/`made_with_ai`/`nullcast` 等是声明而非证明）、账号授权与 CAPTCHA、平台侧审核。字幕翻译准确性与缩略图选择也需人工确认，不能由 FFmpeg 自动“合规”。

## 9. 未测与风险

- 未执行任何 live upload/表单提交；所有上传成功均非 `empirically_tested`。
- 原生 composer 调度、`preview_media_id` 实际封面效果、非 Premium 1080p 行为、`audience_policy` 可用键均未知。
- 三套官方限额（Web/API/Media Studio）不统一；集成时按账号 tier 先探测，默认采用最保守的 140 s/512 MB，Premium 再放宽。

## 官方来源（均于 2026-12-09 核对）

1. `https://help.x.com/en/using-x/x-videos` — §“To upload and post a video via the web”；§“What are the limitations on video resolutions and aspect ratios…?”；§“Closed captions and subtitles”。
2. `https://help.x.com/en/using-x/media-studio-faqs` — §“Library upload specifications → Video”；§“Can I change thumbnails…?”；§“Posting and scheduling Posts”；§“Subtitles”。
3. `https://docs.x.com/x-api/media/introduction` — §“Size and duration limits”；同节说明 attach 时二次校验。
4. 精确字段核对：`https://docs.x.com/x-api/media/quickstart/media-upload-chunked` §Step 1–4；`https://docs.x.com/x-api/posts/create-post` §“Media attachments”/`CreatePostsRequest`；`https://docs.x.com/x-api/media/create-media-subtitles` schema；`https://docs.x.com/x-api/media/create-media-metadata` schema。
