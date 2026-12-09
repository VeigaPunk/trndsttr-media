# YouTube Data API v3 `videos.insert` 只读调研（访问日 2026-12-09）

**证据标签**：`documented` 为官方文档；`environment_observed` 为本轮抓取（insert 页 200、YouTube 专用 resumable 指南 404、Discovery `revision=20261208`）；`empirically_tested`：无，未调用 API、未上传、未提交表单；`unavailable`：YouTube 专用 raw resumable 页、频道日上传上限数值、insert 页的 codec/container 清单。

## 1. 五目标映射与可落库字段

五目标为 `youtube|vimeo|pornhub|tiktok|x`（`/fast/scratch/trndsttr-media/CONTRACT.md`），本项只负责 `youtube`。当前文档版本：YouTube Data API **v3**，insert 页 `Last updated 2026-12-03 UTC`，Discovery revision `20261208`。

可写入 `platforms/youtube.json` 的确定值：

```json
{
  "id": "youtube",
  "api": {"documented": true, "docs_url": "https://developers.google.com/youtube/data/reference/rest/v3/videos/insert"},
  "max_bytes": 274877906944,
  "max_duration_seconds": 43200,
  "metadata": {"title_max_chars": 100, "description_max_chars": 5000, "tags_max_chars": 500}
}
```

`max_bytes` 来自 insert 页/Discovery 的 `256 GiB`；`max_duration_seconds=43200` 来自 YouTube Help 的“256 GB 或 12 小时，以较少者为准”，并非 insert 页字段。`accepted_containers`、`video_codecs`、`audio_codecs` 在本页没有规定，不得臆造；API 只声明 MIME `video/*`、`application/octet-stream`。insert 页不强制任何分辨率/宽高比，不应把本地 `1920x1080` 建议当成平台硬拒绝。

## 2. 精确 resumable 调用

文档给出的上传 URI：`POST https://youtube.googleapis.com/upload/youtube/v3/videos`。Google 通用 resumable 协议在其后加 `uploadType=resumable`；Discovery 另声明 `mediaUpload.protocols.resumable.path = /resumable/upload/youtube/v3/videos`（同一 host）。以下为可直接交给 CLI 的形态，未执行：

```bash
ACCESS_TOKEN=...   # 仅环境变量，不写盘
curl -sS -D yt-init.headers \
  -X POST 'https://youtube.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status' \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H 'Content-Type: application/json; charset=UTF-8' \
  -H 'X-Upload-Content-Type: video/mp4' \
  -H 'X-Upload-Content-Length: 123967673' \
  --data-binary @video.json

LOCATION=$(grep -i '^Location:' yt-init.headers | cut -d' ' -f2 | tr -d '\r')
curl -sS -D yt-put.headers -X PUT \
  -H 'Content-Type: video/mp4' \
  --upload-file HM5EiroYW1MYwYj9.mp4 \
  "$LOCATION" -o yt-video.json
```

- 输入工件：`video.json`（Video 资源子集）+ 源 MP4（本机样本 123967673 B）。
- 输出工件：`yt-init.headers` 的 `Location` 会话 URI；`yt-video.json` 最终 Video 资源（含 `id`）。
- 预期：init `200 OK`、空 body、有 `Location`；最终 PUT `200`/`201`、JSON 有 `id`。
- 断点续传：空 PUT + `Content-Range: bytes */123967673`；`308 Resume Incomplete` 读 `Range`，无 `Range` 表示 0 字节；`404` 表示 session 过期；`5xx` 按官方 sample 重试（`500,502,503,504`，指数退避，`MAX_RETRIES=10`）。
- 分块：官方 YouTube sample 要求 chunk 为 `256 KB` 正整数倍，最后一块除外；单请求可用 `chunksize=-1`。
- 会话 URI 有效期：通用协议文档写“1 周”；YouTube 专用页已 404，此值按通用协议标注。
- 未先建立 session 的直接媒体 PUT：`501 notImplemented`。不要猜 Studio 内部端点。

## 3. 元数据与 `part`

- 请求 body 为 `Video`；**body 里出现的每个 part 必须同时出现在 `part` 查询参数**。
- 可写 parts：`brandPartner`、`localizations`、`paidProductPlacementDetails`、`recordingDetails`、`snippet`、`status`。
- `part` 可接受：`brandPartner, contentDetails, id, liveStreamingDetails, localizations, paidProductPlacementDetails, player, recordingDetails, snippet, statistics, status`；传 `fileDetails`、`processingDetails`、`suggestions`、`topicDetails` 返回 `400 unexpectedPart`。
- `snippet.title`：最多 100 字符，不允许 `<`、`>`；省略时取 `Slug` header 或 `"unknown"`。
- `snippet.description`：最多 5,000 **字符**（当前页原文；旧资料常写 bytes）。
- `snippet.tags`：总长最多 500 字符，按过滤前计算；超长/单字符 ASCII/重复 tag 会被静默丢弃，不报错。
- `snippet.categoryId`：省略时用默认分类；可用 `videoCategories.list` 取合法 ID。
- `snippet.defaultLanguage`：设置 `localizations` 时必填；否则 `400 defaultLanguageNotSet`。
- `status.privacyStatus`：`public|unlisted|private`，**省略默认 `public`**；测试工具必须显式写 `unlisted/private`。
- `status.publishAt`：仅当 `privacyStatus=private` 且视频从未发布；过去时间立即发布。
- `status.license`：`youtube|creativeCommon`；`status.embeddable` 上传默认 `true`；`status.selfDeclaredMadeForKids` 为写入的受众声明。
- `status.containsSyntheticMedia`：写入 A/S 内容披露，回显于写响应，**`videos.list` 不返回**。
- `notifySubscribers`：query 参数，默认 `true`。

## 4. 授权 scope 与配额

- `videos.insert` 接受任一：`https://www.googleapis.com/auth/youtube.upload`、`.../youtube`、`.../youtube.force-ssl`、`.../youtubepartner`。
- `youtube.upload` 是最窄 scope；官方上传 sample 只请求它。`youtubepartner` 仅限 CMS/内容合作伙伴。
- API key 不能上传；必须 OAuth 2.0 用户授权。

**2026-12 现行配额（重要变化）**：

- insert 页：专用 **Video Uploads quota bucket**，**1 unit/次**，默认 **100 次/日**、**100 次/分钟/项目**。
- Quota Calculator 页：`videos.insert` **100 次/日**；其他端点共享 **10,000 units/日**；每日配额在太平洋时间午夜重置。
- 旧资料广泛流传的 **1600 units/次已不在当前页面**（本轮对三页 grep 均为 0），不得沿用。
- 需要超过默认额度才做 Compliance Audit；默认额度内上传 public/unlisted **不需要** Audit。
- 频道自身每日上传上限独立于 Cloud 项目配额，数值官方未公布；触发时 `400 uploadLimitExceeded`。
- 配套但不在 insert 内：`thumbnails.set` 50 units、`captions.insert` 400 units、`videos.update` 50 units，均从 10,000 units 池扣。

## 5. 错误（method-specific）

- `400 badRequest/badRequest`：无有效媒体内容（metadata-only 请求即此错）。
- `400`：`defaultLanguageNotSet`、`invalidCategoryId`、`invalidDescription`、`invalidPublishAt`、`invalidRecordingDetails`、`invalidTags`、`invalidTitle`、`invalidVideoMetadata`、`uploadLimitExceeded`。
- `403 forbidden`：未正确授权上传，或频道安全原因暂停上传；`forbiddenLicenseSetting`；`forbiddenPrivacySetting`。
- `501 notImplemented`：无 upload session 的直接媒体上传。
- `413 uploadTooLarge`：超过 256 GiB。
- 通用：`401 loginRequired/authTokenExpired/invalidCredentials`；`403 quotaExceeded/rateLimitExceeded`；`503 backendError`。

## 6. 上传完成 ≠ 处理完成

- 最终 PUT 的 `200/201` + Video JSON `id` 只证明**上传会话完成**。`part` 在 insert 时不能请求 `processingDetails`，处理状态必须另调：
  `GET https://youtube.googleapis.com/youtube/v3/videos?part=status,processingDetails&id=VIDEO_ID`（上传者 OAuth；`processingDetails` 仅视频所有者可读，且文档明确其 `processingProgress` 设计为轮询）。
- `status.uploadStatus`：`uploaded | processed | failed | rejected | deleted`。
  - `failed` 时看 `status.failureReason`：`conversion|invalidFile|emptyFile|tooSmall|codec|uploadAborted`。
  - `rejected` 时看 `status.rejectionReason`：`copyright|inappropriate|duplicate|termsOfUse|uploaderAccountSuspended|length|claim|uploaderAccountClosed|trademark|legal`。
- `processingDetails.processingStatus`：`processing|succeeded|failed|terminated`；`processingFailureReason`：`uploadFailed|transcodeFailed|streamingFailed|other`。
- 两个 status 字段不是同一枚举；不要把 `uploadStatus=processed` 直接当成 `processingStatus=succeeded`，也不要把最终 HTTP 200 当成可播放/已发布。公开视频仍需外部播放页或 Studio 的独立观察，本轮未做。

## 7. 编辑无法提供的组件（`operator_required`）

| 组件 | 原因 |
|---|---|
| OAuth 同意、频道授权 | 用户登录/scope 授权，编辑无法代签 |
| `privacyStatus`、`publishAt`、`notifySubscribers` | 发布决策与受众选择 |
| `selfDeclaredMadeForKids` | 儿童受众法律声明，不能由 FFmpeg 推断 |
| `containsSyntheticMedia` | A/S 内容披露，需创作者/权利方确认 |
| `status.license`、音乐/肖像/素材权利 | 权利与许可，编辑不能授予 |
| 频道验证（>15 分钟）、日上传上限、配额 Audit | 账号/项目级 gate |
| 封面、字幕 | 不在 insert；需 `thumbnails.set`、`captions.insert` 独立调用 |
| 审核/拒绝结果 | 平台侧 moderation，编辑不可控 |

## 8. 矛盾、tier 限制与缺口

1. **1600 → 1 unit**：当前页为专用 bucket 1 unit/次；旧数字已过时。
2. **100/分钟**只出现在 insert 页；Quota Calculator 只列 100/日，二者需并列记录。
3. **256 GiB**（API，274877906944 B）vs Help Center **“256 GB 或 12 小时”**；单位与上限口径不同。
4. **未验证项目不再强制 private**：当前 insert 页、上传指南、Audit 页均明确“public/unlisted within default quota 不需 Audit”；这是对旧行为的政策反转，未做上传实测。
5. 文档上传路径 `/upload/...` 与 Discovery `/resumable/upload/...` 并存；均官方，未实测哪条优先。
6. 最终 `200/201` 来自 Google 通用 resumable 文档，YouTube 页未单独写状态码。
7. YouTube 专用 resumable 指南 `https://developers.google.com/youtube/v3/guides/using_resumable_uploads` 现为 **404**；raw header 细节取自 Google Drive 的通用 “Perform a resumable upload” 页及 YouTube sample 注释。
8. 频道每日上传上限数值未公布；OAuth app 验证/测试用户上限不在上述 YouTube 页面范围内。
9. `containsSyntheticMedia` 写入后无法经 `videos.list` 复核。
10. insert 页无 codec/container/分辨率硬约束；不得把“推荐上传设置”写成 API 拒绝条件。

**Fallback**：官方 API 优先；UI 仅官方入口 `https://studio.youtube.com/`，控件需实测，成功条件为 Studio 内容列表出现该 `id` 且 API `videos.list` 可见；登录/2FA/CAPTCHA 边界为 `operator_required`。WebBridge/agent-browser/ADB 路径不是官方 API，无 live upload 保证；禁止依赖任何 Studio 内部上传端点。

## 9. 来源（均于 2026-12-09 访问）

**主源（3）**

1. `https://developers.google.com/youtube/data/reference/rest/v3/videos/insert` — 节：HTTP request、Query parameters、Request body、Authorization scopes、Quota impact。
2. `https://developers.google.com/youtube/data/reference/rest/v3/errors#videos_youtube.videos.insert` — 节：videos.insert。
3. `https://developers.google.com/youtube/data/guides/uploading_a_video` — 节：Requirements、Sample request、Sample code（`resumable_upload`、`initialize_upload`）、`--privacyStatus`。

**支持页（官方）**

- `https://developers.google.com/youtube/v3/determine_quota_cost` — 节：Quota costs / 开头默认配额说明。
- `https://developers.google.com/youtube/v3/guides/quota_and_compliance_audits` — 节：开头、Begin an audit。
- `https://developers.google.com/workspace/drive/api/guides/manage-uploads#resumable` — 节：Perform a resumable upload（通用协议；非 YouTube 专用）。
- `https://www.googleapis.com/discovery/v1/apis/youtube/v3/rest` — `resources.videos.methods.insert.mediaUpload`、`revision=20261208`。
- `https://support.google.com/youtube/answer/71673` — 节：Maximum upload size（256 GB/12h；15 分钟需验证）。
- `https://support.google.com/youtube/answer/57407` — 节：How many videos you can upload per day（数值未公布）。
