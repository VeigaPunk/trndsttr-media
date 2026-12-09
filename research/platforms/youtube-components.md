# YouTube 槽报告（五目标之 1/5，2026-12-09）

五目标为 `youtube|vimeo|pornhub|tiktok|x`；本叶只覆盖 **youtube**。官方无上传 CLI，走 YouTube Data API v3 + OAuth 2.0 Bearer。父 catalog 可直接落：`metadata.title_max_chars=100`、`description_max_chars=5000`、`tags_max_chars=500`；`max_bytes=274877906944`（256 GiB）；`max_duration_seconds=43200`（verified；unverified 900）；`profiles.landscape=1920x1080`；`api.documented=true`。缩略图、字幕、章节、隐私、受众、许可、分类、播放列表属于 ingest 扩展，不应塞入 `notes` 自由文本。

## 1. 交付组件与编辑边界

| 组件 | 官方原生入口 | 编辑可提供 | 编辑不能提供 |
|---|---|---|---|
| 视频流 | `videos.insert`，resumable；256 GiB；`video/*`、`application/octet-stream` | H.264/AAC MP4，1920x1080，141.568s，123967673B；无需重编码 | 频道所有权、Google 账号验证、OAuth 同意 |
| 封面 | `thumbnails.set`；JPEG/PNG；50 MiB（Movies 2 MiB） | 16:9 图，推荐 3840x2160，最低宽 640 | 账号验证、每日缩略图配额、审核结果 |
| 字幕 | `captions.insert`；20 MiB；`youtube.force-ssl` | SRT/SBV/VTT 等带时间码文本；多语言；草稿 | 翻译/听障准确性责任、自动同步 |
| 元数据 | `snippet`/`status`；标题/简介/标签/分类/章节 | 标题、简介、标签、分类 ID、描述内章节 | 可点击链接资格、Title Test 状态 |
| 声明/权限 | `status.privacyStatus`、`publishAt`、`license`、`selfDeclaredMadeForKids`、播放列表 | 上述字段值 | COPPA 受众判定、版权/肖像/音乐授权、consent/release、Content ID 状态、私有视频邀请、年龄限制 |

## 2. 关键原生调用（官方端点；本叶未执行）

```http
POST https://youtube.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status&notifySubscribers=false
Authorization: Bearer $TOKEN
Content-Type: application/json; charset=UTF-8
X-Upload-Content-Type: video/mp4
X-Upload-Content-Length: 123967673

{"snippet":{"title":"...","description":"00:00 开场\n00:35 主题\n01:10 结论","tags":["..."],"categoryId":"22","defaultLanguage":"zh-Hans"},"status":{"privacyStatus":"private","license":"youtube","embeddable":true,"publicStatsViewable":true,"selfDeclaredMadeForKids":false,"containsSyntheticMedia":false}}
```

```http
PUT <Location>
Authorization: Bearer $TOKEN
Content-Type: video/mp4
Content-Length: 123967673
```
`201 Created` 返回 video resource；中断返回 `308 Resume Incomplete` + `Range`；会话过期 `404`，需重新开始。分块上传每块须为 256 KB 倍数（末块除外）。

```http
POST https://youtube.googleapis.com/upload/youtube/v3/thumbnails/set?videoId=VIDEO_ID
Authorization: Bearer $TOKEN
Content-Type: image/jpeg
<raw binary>
```

```http
POST https://youtube.googleapis.com/upload/youtube/v3/captions?part=snippet
Content-Type: multipart/related; boundary=BOUNDARY
# metadata: {"snippet":{"videoId":"VIDEO_ID","language":"zh-Hans","name":"简体中文","isDraft":false}}
# media: text/vtt；必须含时间码
```

```http
POST https://youtube.googleapis.com/youtube/v3/playlists?part=snippet,status
{"snippet":{"title":"...","description":"..."},"status":{"privacyStatus":"public"}}

POST https://youtube.googleapis.com/youtube/v3/playlistItems?part=snippet
{"snippet":{"playlistId":"PL...","resourceId":{"kind":"youtube#video","videoId":"VIDEO_ID"},"position":0}}
```

```http
GET https://youtube.googleapis.com/youtube/v3/videoCategories?part=snippet&regionCode=US&key=$API_KEY
GET https://youtube.googleapis.com/youtube/v3/videos?part=status,processingDetails&id=VIDEO_ID
PUT https://youtube.googleapis.com/youtube/v3/videos?part=snippet,status
DELETE https://youtube.googleapis.com/youtube/v3/videos?id=VIDEO_ID
```

## 3. 硬限制与字段语义

- **上传**：API 最大 `256 GiB`；Help 为 **12 小时或 256 GB，取较小者**，未验证账号默认 **15 分钟**。`videos.insert` 省略 `privacyStatus` 当前文档默认 **public**；未验证 API project 也不强制 private。`notifySubscribers` 默认 `true`，测试须显式 `false`。
- **标题/简介/标签**：`snippet.title` 最长 100 字符，禁止 `<`、`>`；`description` 最长 5000 字符，同样禁止 `<`、`>`；`tags` 总长 500 字符（**计入分隔空格与含空格标签的引号 2 字符**），超过 100 字符的标签、单字符 ASCII/Latin-1、重复项会被**静默丢弃**。简介内 URL 可点击需频道验证/Advanced Features。
- **`videos.update` 破坏性**：省略 `snippet.description`、`snippet.tags` 会清空；省略 `status.license` 重置为 `youtube`；省略 `status.embeddable`、`publicStatsViewable` 重置为 `false`。更新 `snippet` 时 `title` 与 `categoryId` 都必填；Title Test 进行中禁止改标题。应发送完整状态，勿做“只带一个字段”的 patch。
- **章节**：不是独立 API 字段，只解析简介文本；首个时间戳必须 `00:00`，至少 3 个升序时间戳，每章至少 10 秒。示例：`00:00 开场 / 00:35 主题 / 01:10 结论`。可能要求 Advanced Features；频道有 strikes 或内容不适宜时不可用；自动章节默认开启，手写章节覆盖自动章节。
- **缩略图**：当前 API 上限 **50 MiB**（Movies 类别 **2 MiB**），最小 4 bytes；`image/jpeg`、`image/png`。旧资料常写 2 MB，已不适用于普通视频。自定义缩略图要求账号已验证；每日次数限制无公开数值，按国家/频道历史浮动。Shorts 须等 `processingDetails.processingStatus=succeeded` 后再调用，否则可能不生效。`snippet.thumbnails` 只读；`hasCustomThumbnail` 仅上传者可见。
- **字幕**：API 上限 20 MiB；20–100 MiB 返回 `503 backendError`，超过 100 MiB 返回 `413 uploadTooLarge`。`snippet.name` 最长 150 UTF-8 bytes；`language` 用 BCP-47；`isDraft=true` 对观众隐藏。`sync` 已废弃，API 不再自动同步，文件必须自带时间码。Studio 支持 SRT/SBV/VTT/TTML/SCC 等，但 `captions.insert` 页未逐项枚举 API 白名单。
- **隐私**：`public|private|unlisted`。`publishAt` 仅在 `private` 且视频从未发布时可设；过去时间立即发布；更新时必须同时把 `privacyStatus` 设为 `private`。私有视频“邀请共享”只在 Studio 文档中，Data API 参考无对应字段；`unlisted` 任何人凭链接可看、可转发，且可被加入公开播放列表而扩散。
- **许可**：`status.license` 仅 `youtube|creativeCommon`，默认 `youtube`；CC 选项实际是 **CC BY 4.0**，要求全部内容可许可；存在 Content ID claim 时不能设 CC。该字段只表达许可声明，不代表拥有版权。
- **分类**：`snippet.categoryId`；用 `videoCategories.list`（API key 即可，1 unit；`regionCode` 为 ISO 3166-1 alpha-2，或 `id`，二者只能一个）。分类 ID 随地区变化；`videos.update` 更新 snippet 时必填，`videos.insert` 省略则用默认分类。Education 的 Type/Problems/Academic system 等细分字段未出现在 Data API 参考中。
- **播放列表**：`playlists.insert` 的 `snippet.title` 必填，省略隐私默认 `private`；标题 1–150 字符、简介 5000 字符、不能含 HTML。`playlistItems.insert` 需 `snippet.playlistId` + `snippet.resourceId{kind:"youtube#video",videoId}`；`position` 仅手动排序时有效；`contentDetails.note/startAt/endAt` 等被忽略，须后续 `update`。播放列表最大条数未在本次官方页给出。
- **Made for kids**：`status.selfDeclaredMadeForKids` 在 insert/update 可写；`status.madeForKids` 只读；读取用 `videos.list?part=status`。这是 COPPA 法定受众声明，不是普通标签；设错可能有法律/账号后果。设为 kids 会关闭评论、个性化广告、Save to playlist 等。YouTube 可用机器学习覆盖设置，错误/滥用时甚至不可改回，只能申诉。
- **配额/层级**：`videos.insert` 为独立桶，**1 unit/次，100 次/日、100 次/分/project**；其余端点共用 **10,000 units/日**。`thumbnails.set=50`、`captions.insert=400`、`playlists.insert=50`、`playlistItems.insert=50`、`videos.update=50`、`videos.delete=50`、`videoCategories.list=1`。扩配额需 compliance audit；默认配额内上传 public/unlisted 不要求 audit。单一 `youtube.force-ssl` 可覆盖全部；`youtube.upload` 可覆盖上传+封面，但不覆盖字幕。

## 4. 五目标映射与不可由编辑提供

YouTube 槽交付 = **视频母版 + 封面字节 + 字幕文件 + 标题/简介/标签/分类 + 描述内章节 + 隐私/受众/许可/播放列表字段**。其余四目标另叶。编辑/渲染可生成前三类与文本，但**不能生成**：频道所有权与 OAuth 授权、Google 账号/手机验证、COPPA 受众判定与法律责任、版权/音乐/肖像授权及 consent/release、Content ID 状态、缩略图人工审核与每日配额、私有视频邀请（仅 Studio UI）、年龄限制（`contentDetails` 不在可写 parts）、YouTube 的 moderation/rejection 结果。任何“上传成功”必须由平台返回 video id 且 processing 成功，不能以本地 HTTP 200 代替。

## 5. 矛盾、未知与风险

**矛盾**：
1. Made-for-kids：Help `9527654` 仍称 API 受众工具 “near future”，但 API 参考已列 `selfDeclaredMadeForKids` 可写；写行为未实测。
2. 隐私默认：当前 `videos.insert` 页称省略 `privacyStatus` 默认 public；旧教程/旧版本常称 private。
3. 缩略图：旧限 2 MB；当前 API 为 50 MiB，仅 Movies 2 MiB；Help 称桌面 50 MB。
4. 配额：旧教程常写 `videos.insert=1600 units`；当前 quota 页（2026-12-03）为独立桶 1 unit、100/日。
5. 字幕：`sync` 已废弃；旧教程的 API 自动同步不再成立。

**未知/层级**：每日缩略图具体上限；播放列表最大条数；章节最大数量；resumable session 精确寿命；`selfDeclaredMadeForKids` 写入是否所有频道都生效；`captions.insert` 的 API 格式白名单；OAuth 应用验证状态；50 MiB 缩略图是否为全量/分阶段；分类 ID 地区差异。

**集成风险**：`videos.update` 会清空省略字段并重置 license/embeddable；私有视频无法通过 API 邀请观看；`notifySubscribers` 默认 true 可能误发通知；标题含 `<`/`>` 被拒；标签静默丢弃；kids 误设法律风险；CC 许可受 Content ID 限制；封面需验证账号且可能被拒；简介改动可能破坏章节解析。

## 6. 来源（access 2026-12-09）

- `videos.insert`：https://developers.google.com/youtube/data/reference/rest/v3/videos/insert.md.txt（Quota impact；HTTP request；Request body）
- `Video` 资源：https://developers.google.com/youtube/data/reference/rest/v3/videos.md.txt（`snippet.title/description/tags`；`status.privacyStatus/publishAt/license/selfDeclaredMadeForKids`）
- `thumbnails.set`：https://developers.google.com/youtube/data/reference/rest/v3/thumbnails/set.md.txt（Uploaded files must meet…；Shorts）
- `captions.insert`：https://developers.google.com/youtube/data/reference/rest/v3/captions/insert.md.txt（Maximum file size；snippet fields；sync deprecated）
- 章节：https://support.google.com/youtube/answer/9884579（To add your own video chapters；automatic chapters）
- 缩略图：https://support.google.com/youtube/answer/72431（Custom thumbnail best practices；limits；verified account）
- 受众/COPPA：https://support.google.com/youtube/answer/9527654（Set your channel or video’s audience；what happens）
- 许可：https://support.google.com/youtube/answer/2797468（License types；CC BY；Content ID note）
- 配额：https://developers.google.com/youtube/data/determine_quota_cost（Quota costs；default allocation）
- 上传生命周期：https://developers.google.com/youtube/data/guides/using_resumable_upload_protocol.md.txt（Step 1–4.3）
- 播放列表：https://developers.google.com/youtube/data/reference/rest/v3/playlists/insert.md.txt；https://developers.google.com/youtube/data/reference/rest/v3/playlistItems/insert.md.txt
- 分类：https://developers.google.com/youtube/data/reference/rest/v3/videoCategories/list.md.txt
- 更新/删除/状态：https://developers.google.com/youtube/data/reference/rest/v3/videos/update.md.txt；https://developers.google.com/youtube/data/reference/rest/v3/videos/delete.md.txt；https://developers.google.com/youtube/data/reference/rest/v3/videos/list.md.txt
- MFK 读取：https://developers.google.com/youtube/data/guides/made_for_kids_status.md.txt

**证据标签**：上述均为 `documented`（本会话读取官方页）；`empirically_tested`：无（未上传、未提交表单、未测 OAuth）；`environment_observed`：无新增；`unavailable`：无可用频道凭据，故 API 实测、私有邀请、年龄限制、审核结果均未验证。仅使用官方端点，未猜测 Studio 内部 API；未尝试绕过登录/验证码。
