# YouTube 上传/分享面（access 2026-12-09）

## 0. 结论与边界
- 唯一官方可编程上传：YouTube Data API v3 `videos.insert`（`documented`）。Android YouTube/Studio App、Studio Web 只有 UI；无公开 Android 上传 API/Intent（`unavailable`）。
- 本轮未上传、未提交表单、未读凭据；上传生命周期全部为 `documented`，无 `empirically_tested` 上传。`yt-dlp` 版本/`--help` 为 `environment_observed`。
- trndsttr：官方 API `adopt`；官方 API 的第三方 CLI 包装 `optional`；`yt-dlp`/`youtubei` 内部路径 `reject`。不猜测、不依赖 App/Studio 私有上传端点。

## 1. 五目标矩阵的 YouTube 行
CONTRACT.md 五目标：`youtube|vimeo|pornhub|tiktok|x`。本项只填 `youtube`：

```json
{
  "id": "youtube",
  "accepted_containers": ["mp4","mov","mpeg1","mpeg2","mpeg4","mpg","avi","wmv","mpegps","flv","3gpp","webm","dnxhr","prores","cineform","hevc"],
  "max_bytes": 274877906944,
  "max_duration_seconds": 43200,
  "metadata": {"title_max_chars": 100, "description_max_chars": 5000, "tags_max_chars": 500},
  "profiles": {
    "landscape": {"width": 1920, "height": 1080},
    "portrait": {"width": 1080, "height": 1920},
    "square": {"width": 1080, "height": 1080}
  },
  "default_frame": "landscape",
  "api": {"documented": true, "docs_url": "https://developers.google.com/youtube/v3/docs/videos/insert"},
  "notes": [
    "≤180s 且方形/竖屏 => Short",
    "音频文件不能单独作为视频上传",
    "100 uploads/day/project; 100/min/project",
    "默认账号 15min，手机验证后最长 12h",
    "privacyStatus 省略默认 public；创作者账号设置可能强制 private",
    "2026-11-02 起未验证 API 项目不再强制 private"
  ]
}
```

- `max_bytes` 为 256 GiB（API 文档）；Help 写作 256 GB（约 275 GB），单位表述有差异。
- `max_duration_seconds=43200` 来自 Help 的“256 GB 或 12h 取小”，不是 `videos.insert` reference 的字段；默认未验证账号仅 15min（900s）。
- Help 原表把 `HEVC/H.265` 列在“格式”项中；上表按原表保留，不把它当容器分类。
- 样本 141.568s、123,967,673B、H.264 High/yuv420p/30fps + AAC-LC/48k stereo（tower-plan `environment_observed`）已在原生 MP4 内，**无需转码**；仅容器不支持、>256GiB、>12h 或改画幅才转。
- 竖屏 141.568s 会因 ≤180s 自动成为 Short，不是普通视频；五目标矩阵若为 TikTok 渲染竖屏副本，YouTube 行必须接受这一语义差异。

## 2. Android 官方上传/分享面
- 上传：YouTube app → `Create` → `Video` → 选文件 → `NEXT` → 标题/隐私/受众 → 上传；Studio app → `Create` → 选文件 → 详情 → `Next` → 受众 → `Upload video`。
- 详情限制：标题 100 字符、描述 5,000 字符；缩略图、播放列表、位置、年龄限制；受众必须声明 made for kids；`Checks` 做版权/广告适用性检查。Studio app **不能** self-certify ratings。
- 账号限制：默认 15min；验证 Google 账号后可上传更长；最大 256GB 或 12h 取小；supervised accounts 可能不可上传。
- 分享：Help 57741 的 Android 面只记录 YouTube→外部分享链接（`Copy link`/分享到其他 App）。没有官方文档化的第三方 App→YouTube 上传 `ACTION_SEND`/Intent 契约 → 标 `unavailable`，不推测实际 Intent。

## 3. 官方 API 生命周期（exact）
启动 resumable 会话：

```http
POST https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status&notifySubscribers=false
Authorization: Bearer $ACCESS_TOKEN
Content-Type: application/json; charset=UTF-8
Content-Length: <metadata bytes>
X-Upload-Content-Length: <video bytes>
X-Upload-Content-Type: video/mp4

{"snippet":{"title":"...","description":"...","tags":["..."],"categoryId":"22"},
 "status":{"privacyStatus":"unlisted","selfDeclaredMadeForKids":false,"license":"youtube","embeddable":true}}
```

- 成功启动：`200 OK` + `Location: ...upload_id=...`；随后 `PUT <Location>`，首块 `Content-Range: bytes 0-524287/2000000`；非末块 `308 Resume Incomplete` + `Range`；末块返回 Video JSON，含 `id`。
- 状态/删除：`videos.list?part=status,processingDetails&id=VIDEO_ID`；`videos.delete?id=VIDEO_ID`。
- scopes：`https://www.googleapis.com/auth/youtube.upload`（最小）、`youtube`、`youtube.force-ssl`、`youtubepartner`。
- OAuth：官方示例用 Desktop app client；首次浏览器授权，缓存 token。官方示例走用户 OAuth，不是 service account。
- 配额：`videos.insert` 1 unit，独立 bucket，默认 `100/day`、`100/min/project`；其他端点合计 10,000 units/day。超过默认才需 audit/quota extension。
- 2026-11-02 起未验证 API 项目上传不再强制 private；默认配额内 public/unlisted 无需 audit。但省略 `privacyStatus` 默认 public，创作者账号设置仍可能强制 private。
- 合成媒体另写 `status.containsSyntheticMedia`；示例值 `selfDeclaredMadeForKids=false` 仅为占位，必须按实际受众声明。

## 4. CLI/uploader 对账
| 工具 | 证据/版本 | trndsttr |
|---|---|---|
| Google `upload_video.py`（youtube/api-samples） | Apache-2.0；Python 3.7+；`google-api-python-client`；官方 resumable 示例；repo pushed 2026-11-18 | `optional`/参考实现：`python3 upload_video.py --file=/fast/scratch/trndsttr-media/yt-probe.mp4 --title="..." --privacyStatus="unlisted"` |
| `porjo/youtubeuploader` | v1.25.5（2025-08-14），Apache-2.0，repo pushed 2026-11-20；官方 Data API | `optional`：`./youtubeuploader -filename ... -title ... -privacy unlisted -secrets client_secrets.json`；OAuth 用 Web client + `http://localhost:8080/oauth2callback` |
| `tokland/youtube-upload` | last push 2024-04-25；`oauth2client`；无 SPDX/LICENSE 元数据、无 release | `reject`：维护/依赖过时 |
| `yt-dlp` | 本地 `2026.08.19`；README 明言 downloader；`--help` 仅 4 处 upload 均为 upload-date 过滤；`_base.py` 用 `youtubei/v1/{ep}` | `reject`（上传）：无上传能力，YouTube 取流走内部 Innertube，不是官方文档 API |

`youtubeuploader` README 的 NOTE 1/2 已过时（见矛盾节），但代码是对官方 API 的包装；只作 ops/对照，不作为运行时依赖。官方 API 本身可直接用 Python stdlib/`curl` 实现，不必引入包装器。

## 5. API-first 回退
`videos.insert` → Kimi WebBridge（`https://studio.youtube.com/`：`CREATE` → `Upload videos` → `Details` → `Audience` → `Visibility` → `Checks` → `Save/Publish`；成功=Studio 内容表出现该视频且处理完成；Google 登录/2FA/手机验证/CAPTCHA 为人工边界）→ agent-browser（同 UI）→ Andypip/ADB（YouTube app `Create`→`Video`；无公开选择器）。
浏览器路径是 UI 自动化，不是 API，也不是文档保证；不猜测内部 endpoint。

## 6. 矛盾、层级与未测
- **配额旧说**：旧 1600 units/upload ≈6/day 已不适用；2026-06-01 起 granular bucket，`videos.insert` 1 unit、100/day、100/min（revision history）。
- **private 旧政**：2020-07-28 政策要求未验证项目上传 private；2026-11-02 正式反转。`youtubeuploader` README 与 issue [572902667](https://issuetracker.google.com/issues/572902667)（2026-10）早于反转，属历史矛盾；以 2026-11-02/2026-12-03 文档为准。
- **单位**：API 写 256 GiB；Help 写 256 GB（约 275 GB）；按 256 GiB 记录，12h 来自 Help。
- **默认 public vs 账号设置**：API 省略 `privacyStatus` 默认 public；revision history 明确“某些上传会因创作者账号设置默认 private”。
- **Shorts 阈值**：当前 Help 为 3 分钟；旧资料 60s 已过时。
- **层级**：15min 默认/12h 需手机验证；100/day 默认；supervised accounts 可能禁传；Studio app 不能 self-certify ratings。
- **未测**：无 upload/OAuth/form submit；所有上传结果未验证。`empirically_tested` 无；`environment_observed` 仅 `yt-dlp` 版本/help；`unavailable` 为 Android 上传 API/Intent、yt-dlp 上传、tokland 维护性。

## 7. 剪辑不能提供的组件
`OAuth 授权/手机验证`、`made-for-kids/COPPA 受众声明`、`合成媒体披露`、`版权许可选择与授权链`、`出镜人/音乐/肖像同意`、`隐私可见性决策`、`字幕翻译准确性`、`封面编辑选择`、`平台审核结果`。这些必须由请求方/运营/法务输入，转码/剪辑不能生成。

## 8. 主源（accessed 2026-12-09）
平台 3：
1. https://developers.google.com/youtube/v3/docs/videos/insert — “HTTP request”, “Quota impact”, “Authorization scopes”；Last updated 2026-12-03。
2. https://developers.google.com/youtube/data/revision_history — “November 2, 2026”, “June 1, 2026”；Last updated 2026-12-04。
3. https://support.google.com/youtube/answer/57407?co=GENIE.Platform%3DAndroid — “Use the YouTube app”, “Use the YouTube Studio app”, “Audience”, “Details”。

补充锚点：`https://support.google.com/youtube/answer/71673`（“Maximum upload size”）；`https://support.google.com/youtube/troubleshooter/2888402`（“Supported YouTube file formats”）；`https://support.google.com/youtube/answer/57741?co=GENIE.Platform%3DAndroid`（“Share YouTube videos”）。

工具 3：
4. https://developers.google.com/youtube/data/guides/uploading_a_video — “Requirements”, “Sample request”。
5. https://github.com/porjo/youtubeuploader — “Setup”, “Usage”, “NOTE 1/2”。
6. https://github.com/yt-dlp/yt-dlp/blob/master/yt_dlp/extractor/youtube/_base.py#L888 — `/youtubei/v1/{ep}`；README line 16 “downloader”。
