## 结论先行：三个与任务假设冲突的官方事实

| # | 任务假设 | 当前官方事实（2026-12-09 抓取） | 来源 |
|---|---|---|---|
| 1 | 2020-07-28 后创建的未审计项目，API 上传被强制 private 直到通过审计 | **该政策已于 2026-11-02 正式撤销**。未验证项目上传不再被限制为 private；省略 `status.privacyStatus` 时默认 `public`。审计现在只用于**申请超过默认配额** | [revision_history](https://developers.google.com/youtube/v3/revision_history)（2026-11-02 条）、[quota_and_compliance_audits](https://developers.google.com/youtube/v3/guides/quota_and_compliance_audits) |
| 2 | `thumbnails.set` 上限 2 MB | 上限已提升为 **50 MiB**（2026-09-14 变更）；**2 MiB 仅适用于 Movies 分类视频**，最小 4 字节 | [thumbnails/set](https://developers.google.com/youtube/v3/docs/thumbnails/set)、[revision_history](https://developers.google.com/youtube/v3/revision_history)（2026-09-14 条） |
| 3 | `videos.insert` 配额 1600 units | 改为**独立 "Video Uploads" bucket**：每次 **1 unit**，默认 **100 次/天 + 100 次/分钟**；2025-12-04 由 ~1600 降为 ~100 的文档变更 | [videos/insert](https://developers.google.com/youtube/v3/docs/videos/insert)、[determine_quota_cost](https://developers.google.com/youtube/v3/determine_quota_cost)、[revision_history](https://developers.google.com/youtube/v3/revision_history)（2025-12-04 条） |
| 4 | description 5000 **bytes** | 文档写的是 **5,000 characters**（字符），不是字节；且禁止 `<` `>` | [videos 资源](https://developers.google.com/youtube/v3/docs/videos#snippet.description) |

证据等级：以上全部为 **documented**（官方文档原文）。本次未做任何带凭据的 API 调用，也没有任何"上传成功/设缩略图成功"的实测声明。

---

## 一、`videos.insert` 与 resumable 上传协议

| 能力/事实 | 来源 URL | 证据等级 | 与 FFmpeg 基线/本地契约的关系 |
|---|---|---|---|
| 方法：`POST https://youtube.googleapis.com/upload/youtube/v3/videos`；元数据 URI `POST https://youtube.googleapis.com/youtube/v3/videos` | https://developers.google.com/youtube/v3/docs/videos/insert | documented | CLI 必须走 `/upload` 前缀；纯 JSON 请求会 400 |
| **必须**走 media upload；纯元数据请求返回 **400 badRequest** | 同上 | documented | 不允许"先建空视频再传文件" |
| 最大文件 **256 GiB（约 275 GB）**；MIME 仅 `video/*`、`application/octet-stream` | 同上 | documented | FFmpeg 直出 MP4（H.264/AAC）在容器层即可提交；API 文档未列 codec 白名单，故不做 codec 预检 |
| `part` 必填；可写 parts：`brandPartner`、`localizations`、`paidProductPlacementDetails`、`recordingDetails`、`snippet`、`status`；传 `fileDetails`/`processingDetails`/`suggestions`/`topicDetails` 返回 **400 unexpectedPart** | 同上 | documented | CLI 构造 part 时只能取白名单子集 |
| 请求体里的每个 part 必须同时出现在 `part` 查询参数 | 同上 | documented | 否则 400 |
| `notifySubscribers` 默认 `true` | 同上 | documented | 批量上传需显式 `false` |
| 未指定 `snippet.title` 时取 `Slug` 头或 `"unknown"`；未指定 `snippet.categoryId` 用默认分类；未指定 `status.privacyStatus` 默认 `public` | 同上 | documented | 不建议依赖默认值（标题会是 unknown） |
| Resumable 第一步：`POST https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=PARTS`，头：`Authorization`、`Content-Length`、`Content-Type: application/json; charset=UTF-8`、`X-Upload-Content-Length`、`X-Upload-Content-Type` | https://developers.google.com/youtube/v3/guides/using_resumable_upload_protocol | documented | 与 `youtube.googleapis.com` 两种 host 均有文档；实现二选一 |
| 成功返回 **200 OK** + **`Location`** 头 = session URI（含 `upload_id`） | 同上 | documented | 必须持久化该 URI 才能断点续传 |
| 第二步：`PUT UPLOAD_URL`，二进制体，`Content-Length`、`Content-Type` 与首步一致 | 同上 | documented | — |
| 成功返回 **201 Created** + video 资源 | 同上 | documented | — |
| 断点查询：空 `PUT`，`Content-Range: bytes */CONTENT_LENGTH`；未完成返回 **308 Resume Incomplete** + `Range: bytes=0-999999`（0 基、含首尾） | 同上 | documented | 308 不是错误，必须按 Range 续传 |
| 续传：`PUT`，`Content-Range: bytes FIRST_BYTE-LAST_BYTE/TOTAL_CONTENT_LENGTH`；**不允许非连续块**，越界/重叠则"剩余内容全部不上传" | 同上 | documented | 续传起点必须 = Range 末字节 + 1 |
| 分块上传：块大小必须是 **256 KB 的倍数**，除最后一块外每块大小一致；文档明确说分块"很少必要且被劝阻" | 同上 | documented | 除非要进度条，直接单次 PUT |
| 5xx（500/502/503/504）或连接中断 → 指数退避后续传；session URI 过期 → **404**，需重新开始；有 `Retry-After` 则按其等待 | 同上 | documented | CLI 需区分 404-重启 与 5xx-续传 |
| 会话有效期：文档仅说"finite lifetime and eventually expires"，**无具体秒数** | 同上 | documented（缺失） | 见缺口 |

---

## 二、配额（默认 10,000 units/day，但已分桶）

| 能力/事实 | 来源 URL | 证据等级 | 与 FFmpeg 基线/本地契约的关系 |
|---|---|---|---|
| 默认分配：`search.list` **100 次/天**、`videos.insert` **100 次/天**、**其余所有端点合计 10,000 units/天** | https://developers.google.com/youtube/v3/determine_quota_cost | documented | 不能再按"1600 units/上传"做预算模型 |
| 两个独立 bucket：`search.list` 与 `videos.insert`，各 1 unit/次、默认 100/天 | 同上 | documented | 二者不消耗 10,000 池 |
| 无效请求也至少计 1 unit；分页每取一页都计费；每日配额**太平洋时间午夜**重置 | 同上 | documented | 重试/轮询要计入成本 |
| `videos.insert` = **1 unit**（Video Uploads bucket，100/天、100/分钟） | https://developers.google.com/youtube/v3/docs/videos/insert | documented | — |
| `thumbnails.set` = **50 units** | https://developers.google.com/youtube/v3/determine_quota_cost | documented | 一条视频 + 缩略图 = 51 |
| `captions.insert` = **400 units**；`captions.update` = 450；`captions.download` = 200；`captions.list` = 50 | 同上 | documented | 字幕是单条视频最大开销：1+50+400 = 451 units/条 |
| `videos.update` = **50 units**；`videos.list` = **1 unit**；`videos.delete` = 50；`videos.rate` = 50 | 同上 | documented | 元数据修正很贵，CLI 应避免重复 PUT |
| `videoCategories.list` = 1 unit | 同上 | documented | 取 categoryId 成本可忽略 |
| 配额查看：Cloud Console → Quotas | https://console.cloud.google.com/iam-admin/quotas（文档引用） | documented | — |

按默认池估算：`10,000 / 451 ≈ 22 条`"上传+缩略图+字幕"完整流程/天（`videos.insert` 的 100/天 bucket 不是瓶颈）；不含 update 时约 22 条，含一次 update 则 ≈20 条。

---

## 三、OAuth scopes

| Scope | 官方描述 | 来源 URL | 证据等级 |
|---|---|---|---|
| `https://www.googleapis.com/auth/youtube.upload` | Manage your YouTube videos | https://developers.google.com/identity/protocols/oauth2/scopes#youtube | documented |
| `https://www.googleapis.com/auth/youtube` | Manage your YouTube account | 同上 | documented |
| `https://www.googleapis.com/auth/youtube.force-ssl` | See, edit, and permanently delete your YouTube videos, ratings, comments and captions | 同上 | documented |
| `https://www.googleapis.com/auth/youtubepartner` | View and manage your assets and associated content on YouTube | 同上 | documented |

各方法接受范围（这是 CLI 授权设计的关键）：

| 方法 | 接受 scopes | 来源 |
|---|---|---|
| `videos.insert` | `youtube`、`youtubepartner`、`youtube.force-ssl`、`youtube.upload` | https://developers.google.com/youtube/v3/docs/videos/insert |
| `thumbnails.set` | `youtube`、`youtubepartner`、`youtube.force-ssl`、`youtube.upload` | https://developers.google.com/youtube/v3/docs/thumbnails/set |
| `videos.update` | 同上四项 | https://developers.google.com/youtube/v3/docs/videos/update |
| `captions.insert` | **仅** `youtubepartner`、`youtube.force-ssl` | https://developers.google.com/youtube/v3/docs/captions/insert |

即：只申请 `youtube.upload` 无法上传字幕；一条流水线要么申请 `youtube.force-ssl`，要么同时申请 `youtube.upload` + `force-ssl`。

---

## 四、`video` 资源：status / snippet 可写字段与语义

来源：https://developers.google.com/youtube/v3/docs/videos （证据等级：documented，除注明外）

| 字段 | 事实 |
|---|---|
| `status.privacyStatus` | `public` / `unlisted` / `private`；insert 省略时默认 `public`；**明确写明"未验证 API 项目上传不再被限制为 private"** |
| `status.publishAt` | ISO 8601；**仅当视频为 private 且从未发布过时可设**；`videos.update` 设置时必须同时把 `status.privacyStatus` 设为 `private`（即使已是 private）；**时间设为过去则立即发布** |
| `status.license` | `youtube` / `creativeCommon`；update 省略则重置为 `youtube` |
| `status.embeddable` | 上传默认 `true`；**`videos.update` 且 part 含 `status` 时若省略则重置为 `false`** |
| `status.publicStatsViewable` | 上传默认 `true`；update 省略则重置为 `false` |
| `status.madeForKids` | **Output only**（由 selfDeclared 或平台判定反映） |
| `status.selfDeclaredMadeForKids` | insert/update 可写；`videos.list` **仅在频道所有者授权时返回** |
| `status.containsSyntheticMedia` | insert/update 可写，用于披露写实类 Altered/Synthetic 内容；**写响应会回显，但 `videos.list` 不返回** |
| `status.uploadStatus` | `uploaded` / `processed` / `failed` / `rejected` / `deleted`（output only） |
| `status.failureReason` | `conversion`、`invalidFile`、`emptyFile`、`tooSmall`、`codec`、`uploadAborted` |
| `status.rejectionReason` | `copyright`、`inappropriate`、`duplicate`、`termsOfUse`、`uploaderAccountSuspended`、`length`、`claim`、`uploaderAccountClosed`、`trademark`、`legal` |
| `snippet.title` | 最长 **100 字符**，禁止 `<` `>`；`videos.update` 更新 snippet 时 title 与 categoryId 都必填；Title Test & Compare 实验期间禁止改标题 |
| `snippet.description` | 最长 **5,000 字符**，禁止 `<` `>`；章节时间戳写在这里；URL 需频道验证/高级功能才可点击 |
| `snippet.tags[]` | 总长 **500 字符**，在过滤前计算（单个空格分隔符计入；含空格标签按加引号 +2 字符）；**超过 100 字符的标签、单字符 ASCII/Latin-1 标签、重复项被静默丢弃且不报错** |
| `snippet.categoryId` | 未设则用默认分类；可写；取值需查 `videoCategories.list` |
| `snippet.defaultLanguage` / `defaultAudioLanguage` | update 省略 `defaultAudioLanguage` 会重置为 `en-US` |

### `videos.update` 的"省略即清空"语义（对 CLI 至关重要）

来源：https://developers.google.com/youtube/v3/docs/videos/update （documented）

- `id` 必填；body 中 part 必须出现在 `part` 参数。
- **省略即清除**：`snippet.description`、`snippet.tags`、`snippet.defaultAudioLanguage` → `en-US`、`status.embeddable` → `false`、`status.publicStatsViewable` → `false`、`status.license` → `youtube`。
- **省略则保留**：`status.privacyStatus`、`status.selfDeclaredMadeForKids`、`status.containsSyntheticMedia`、`snippet.defaultLanguage`、`recordingDetails.recordingDate`。
- 对 forced-private 或 members-only 视频更新 `status` 时，必须回传当前 `status.privacyStatus`，否则 **403 forbiddenPrivacySetting**。
- 结论：CLI 的"改标题"必须是 **GET 全量 → 改字段 → PUT 全量**，不能部分更新。

---

## 五、轮询上传/处理状态

| 能力/事实 | 来源 URL | 证据等级 | 与 FFmpeg 基线/本地契约的关系 |
|---|---|---|---|
| `videos.list` part 支持 `status`、`processingDetails`；每次 1 unit | https://developers.google.com/youtube/v3/docs/videos/list | documented | 轮询成本低，但仍应退避 |
| `fileDetails`、`processingDetails`、`suggestions` **仅视频所有者可读**，否则 403 | 同上 | documented | 必须用上传者同一 OAuth 身份轮询 |
| `processingDetails.processingStatus`：`processing` / `succeeded` / `failed` / `terminated` | https://developers.google.com/youtube/v3/docs/videos#processingDetails | documented | — |
| `processingDetails.processingProgress`：`partsTotal`、`partsProcessed`、`timeLeftMs`；进度百分比 = `100 * partsProcessed / partsTotal`，且**可能回退** | 同上 | documented | UI 进度条勿用单调假设 |
| `processingFailureReason`：`uploadFailed` / `transcodeFailed` / `streamingFailed` / `other` | 同上 | documented | 转码失败可映射到本地编码问题 |
| `processingDetails` 文档明确说 `processingProgress` 就是"设计为被轮询" | 同上 | documented | — |
| `videos.list` `maxResults` 1–50，默认 5 | https://developers.google.com/youtube/v3/docs/videos/list | documented | — |

---

## 六、`thumbnails.set`

| 能力/事实 | 来源 URL | 证据等级 | 与 FFmpeg 基线/本地契约的关系 |
|---|---|---|---|
| `POST https://youtube.googleapis.com/upload/youtube/v3/thumbnails/set?videoId=...`；**必须媒体上传**，无 JSON 元数据体 | https://developers.google.com/youtube/v3/docs/thumbnails/set | documented | FFmpeg `-frames:v 1` 出 JPG/PNG 直接 PUT |
| 最大 **50 MiB**（Movies 分类视频 **2 MiB**），最小 **4 字节**；>50 MiB → **413 uploadTooLarge**；<4 字节或 Movies >2 MiB → **400 invalidImage** | 同上 | documented | 原"2MB"假设仅对 Movies 成立 |
| MIME：`image/jpeg`、`image/png`、`application/octet-stream` | 同上 | documented | — |
| 支持 YouTube Shorts：**必须在 `processingDetails.processingStatus == succeeded` 之后调用**，否则可能不生效 | 同上 | documented | 上传后不能立即设 Shorts 封面 |
| 2026-11-03 起 `thumbnails` 资源新增 `shortsAspectRatio`（9:16，最大 2160×3840） | https://developers.google.com/youtube/v3/revision_history；https://developers.google.com/youtube/v3/docs/thumbnails | documented | 读取时可用于校验封面 |
| 配额 **50 units**；scope 含 `youtube.upload` | 见第二节 / 第三节 | documented | — |
| 频道"已验证账号"要求：**API reference 当前未写**；Help Center 明确"上传自定义缩略图需账号已验证"（Studio 路径） | https://support.google.com/youtube/answer/72431 | documented（Help Center）/ **API 侧行为未知** | 见缺口 |
| 错误：`uploadRateLimitExceeded (429)`——频道近期上传缩略图过多 | https://developers.google.com/youtube/v3/docs/thumbnails/set | documented | CLI 需退避 |
| 建议分辨率：视频 3840×2160（最小宽 640）；Shorts 2160×3840（最小高 640） | https://support.google.com/youtube/answer/72431 | documented | FFmpeg 输出可直接按此规格缩放 |

---

## 七、`captions.insert`

| 能力/事实 | 来源 URL | 证据等级 | 与 FFmpeg 基线/本地契约的关系 |
|---|---|---|---|
| `POST https://youtube.googleapis.com/upload/youtube/v3/captions`；纯元数据请求 → **400 contentRequired** | https://developers.google.com/youtube/v3/docs/captions/insert | documented | — |
| 最大 **20 MiB**；20–100 MiB → **503 backendError**；>100 MiB → **413 uploadTooLarge** | 同上 | documented | 字幕文件极小，实际无压力 |
| MIME：`text/xml`、`application/octet-stream`、`*/*`；**文件必须含时间轴** | 同上 | documented | SRT 可走 `*/*`/octet-stream |
| `sync` 参数**已废弃**：API 自动同步不再支持，必须自带时间码 | 同上 | documented | 不能靠 API 给纯文本打轴 |
| body 必填 `snippet.videoId`、`snippet.language`、`snippet.name`（**≤150 UTF-8 字节**）；可选 `snippet.isDraft`；其它 snippet 字段 → **400 invalidMetadata** | 同上 | documented | `name` 别超 150 字节 |
| `part` 必填，取 `snippet`（或 `id,snippet`） | 同上 | documented | — |
| scope 仅 `youtube.force-ssl` / `youtubepartner` | 同上 | documented | — |
| 配额 **400 units** | https://developers.google.com/youtube/v3/determine_quota_cost | documented | — |
| **API 文档未列插入支持的字幕格式清单**；仅要求"含时间信息" | https://developers.google.com/youtube/v3/docs/captions/insert | documented（缺失） | 见缺口 |
| 下载侧 `tfmt` 支持：`sbv`、`scc`、`srt`、`ttml`、`vtt` | https://developers.google.com/youtube/v3/docs/captions/download | documented | 可作为格式参考，但不能反推 insert 白名单 |
| Help Center 支持的字母幕格式：`.srt`、`.sbv`/`.sub`、`.mpsub`、`.lrc`、`.cap`、`.smi`/`.sami`、`.rt`、`.vtt`、`.ttml`、`.scc` 等（面向上传 UI） | https://support.google.com/youtube/answer/2734698 | documented | 用 `.srt`（UTF-8）最稳 |

---

## 八、章节（Chapters）

| 能力/事实 | 来源 URL | 证据等级 | 与 FFmpeg 基线/本地契约的关系 |
|---|---|---|---|
| 章节 = 描述里的"时间戳 + 标题"列表；可由创作者手动加或自动生成 | https://support.google.com/youtube/answer/9884579 | documented | CLI 在 description 里拼接，无需额外 API |
| **第一个时间戳必须以 `00:00` 开始** | 同上 | documented | 从 00:00 起否则不生效 |
| **至少 3 个时间戳，且升序** | 同上 | documented | 2 个不成立 |
| **每章最短 10 秒** | 同上 | documented | 短视频难以满足 |
| 手动章节会**覆盖自动章节**；章节也可能出现在 transcripts | 同上 | documented | — |
| 部分创作者需先申请 Advanced features 才有章节入口 | 同上 | documented | UI 侧限制 |
| API 文档层面：`snippet.description` 明确"可通过在描述中包含时间戳（从 00:00 起）创建章节" | https://developers.google.com/youtube/v3/docs/videos#snippet.description | documented | API 路径与 UI 规则一致性未逐条声明 → 见缺口 |

---

## 九、Shorts

| 能力/事实 | 来源 URL | 证据等级 | 与 FFmpeg 基线/本地契约的关系 |
|---|---|---|---|
| 最长 **3 分钟（180 秒）**，方形或更高（square or taller）宽高比；**2024-10-15 起生效**，不影响此前已上传视频 | https://blog.youtube/news-and-events/tall-updates-coming-to-shorts/（2024-10-03 发布） | documented | FFmpeg 输出 9:16 / 1:1、≤180s 即命中 |
| Help Center 同步说明"可达 3 分钟" | https://support.google.com/youtube/answer/10059070 | documented | — |
| **API 无 Shorts 开关/字段**：`videos.insert` 无 Shorts 参数；`video` 资源 `snippet`/`status` 无任何 Shorts 标记（`snippet` 仅 13 个字段）；API 索引中无 Shorts 端点 | https://developers.google.com/youtube/v3/docs/videos/insert；https://developers.google.com/youtube/v3/docs/videos | documented（穷举字段 + 无端点） | CLI **不能**显式声明"这是 Shorts"，只能靠宽高比/时长被动判定 |
| 唯一的 Shorts 专用 API 面：`thumbnails.set` 可在处理完成后设 Shorts 封面；`thumbnails.shortsAspectRatio` 输出 9:16 封面 | https://developers.google.com/youtube/v3/docs/thumbnails/set；https://developers.google.com/youtube/v3/docs/thumbnails | documented | 封面时序需等 `succeeded` |
| 上传时若加黑边/横屏则按长视频处理（Help Center：竖屏/方形/横屏都会自适应显示） | https://support.google.com/youtube/answer/10059070 | documented | 不要给竖屏加黑边 |

---

## 十、审计与配额扩展

| 能力/事实 | 来源 URL | 证据等级 | 与 FFmpeg 基线/本地契约的关系 |
|---|---|---|---|
| 未验证项目**不再**被强制 private（2026-11-02 撤销 2020-07-28 政策）；默认配额内可直接上传 public/unlisted | https://developers.google.com/youtube/v3/guides/quota_and_compliance_audits | documented | 本地工具不需要审计即可公开发布 |
| 2020-07-28 原始政策原文（历史条目仍在修订记录里） | https://developers.google.com/youtube/v3/revision_history | documented | 仅存档，不再生效 |
| 需要**超过默认配额**时，必须先完成 compliance audit | https://developers.google.com/youtube/v3/guides/quota_and_compliance_audits | documented | 扩展配额路径 |
| 审计/配额扩展表：`https://support.google.com/youtube/contact/yt_api_form` | 同上（正文链接） | documented | — |
| 审计申诉表：`https://support.google.com/youtube/contact/yt_api_appeals` | 同上 | documented | — |
| 控制权变更表：`https://support.google.com/youtube/contact/yt_api_change_of_control_form` | 同上 | documented | — |
| 上传默认 private 的其它原因：创作者账号设置（非 API 政策） | https://support.google.com/youtube/answer/157177（文档引用） | documented | 排查"为何 private"时先看账号设置 |

---

## 十一、文档内部矛盾 / 需注意的版本差异

1. **`captions.insert` 大小上限**：HTML（2026-12-03）写 **20 MiB**（>20 MiB 至 100 MiB 报 503），而同页 `.md.txt` 仍写 **100MB**。以 HTML 为准。
2. **`captions.insert` 的 `sync`**：方法页写"已废弃、不再支持自动同步"，但实现指南仍教 `sync=true` 会"忽略时间码重新生成"。以方法页为准，不要使用 `sync`。
3. **`thumbnails.set` 大小**：HTML 写 **50 MiB**（Movies 2 MiB），`.md.txt` 仍写 **50MB**（无 Movies 例外）；修订记录称由 2MB 提升到 50MB。以 HTML 为准。
4. **`videos.insert` 措辞**：HTML 写"**requires** a media upload"（纯元数据 400），`.md.txt` 仍写"**supports** media upload"。以 HTML 为准。
5. **`videos.insert` 最大尺寸**：HTML 写 **256 GiB（约 275 GB）**，修订记录写"由 128GB 提升到 256GB"；`.md.txt` 写 256GB。以 HTML 的 GiB 为准。
6. **`videos.update` 与 `videos.list` 的 madeForKids**：修订记录 2026-10-15 条称 `madeForKids`/`selfDeclaredMadeForKids` "仅在指定时更新，省略不覆盖"；`videos.update` 方法页也把 `selfDeclaredMadeForKids` 列入"省略保留"清单。两处一致，但与"其它 snippet 字段省略即清空"形成不对称，CLI 需按字段区分。
7. **配额模型两代并存**：配额页同时保留"10,000 units/day"总述与"两个独立 100/天 bucket"细则；不要把 `videos.insert` 再计入 10,000 池。

---

## 十二、缺口与未知（本次无法从官方文档闭合）

1. **Resumable session URI 的有效期**：文档只说"finite lifetime"，无具体时长/续期机制 → 无法给出超时阈值 [unavailable]。
2. **`captions.insert` 实际接受的字幕格式白名单**：API reference 仅要求"含时间信息"并给 MIME；Help Center 列表是 UI 侧。API 端是否接受 `.ass`/`.ttml`/`.scc` 等未文档化；在只读约束下未实测 [unavailable]。
3. **`thumbnails.set` 是否在 API 层强制"频道已验证"**：API reference 未提；Help Center 要求。API 侧行为未知（未做带凭据调用）[unavailable]。
4. **Shorts 判定的精确阈值**：官方只说"square or taller"和"3 minutes"；未给宽高比数值边界（如 1:1 是否含、9:16 上限），也未说明 180 秒是否含端点 [documented 但精度不足]。
5. **API 上传路径是否与 UI 完全同规则生成章节**：description 是唯一载体，但官方未针对 API 路径单独声明；视为 [推断，高置信]。
6. **2020 政策撤销的实际生效日**：修订记录写 2026-11-02；无独立公告佐证是否更早生效 [推断/未知]。
7. **`videos.insert` 错误码全集**：本次未逐条抓取 `videos.insert errors` 页（如 `uploadLimitExceeded`、`quotaExceeded` 的具体映射）[未覆盖]。
8. **旧版文档快照不可得**：`web.archive.org` 多次连接超时（60s/90s），无法用存档佐证 2MB、2020 私有政策的旧原文；改以官方 `revision_history` 为准 [unavailable]。
9. **未做任何带凭据的 API 调用**：所有"可上传 / 可设封面 / 可传字幕"的结论上限均为 **documented**，不是 empirically-tested。

---

## 十三、给本地 CLI 的直接结论（基于以上事实的工程含义）

- 单条视频预算：`videos.insert` 1（独立 bucket）+ `thumbnails.set` 50 + `captions.insert` 400；再加一次 `videos.update` 50 → **约 501 units**，默认 10,000/天约 20 条。
- 授权：一条流水线要 `youtube.force-ssl`（字幕必需），或 `youtube.upload` + `youtube.force-ssl`。
- 元数据修改必须"读全量→改→写全量"，否则 `description`/`tags` 被清空、`embeddable` 变 `false`、`license` 回退 `youtube`。
- 定时发布必须 `privacyStatus=private` + `publishAt` 同时给；过去时间会立即发布。
- 缩略图：≤50 MiB（Movies ≤2 MiB），JPEG/PNG；Shorts 必须等 `processingStatus=succeeded`。
- 字幕：带时间码、UTF-8 SRT 最稳；`name` ≤150 字节；不要用 `sync`。
- Shorts：无 API 标记，靠 9:16/1:1 + ≤180s 被动命中；封面另走 `thumbnails.set`。
- 不再需要为"公开发布"做审计；审计只服务于配额扩展。

来源清单（均为本次实际抓取，HTTP 200，抓取日 2026-12-09）：
`developers.google.com/youtube/v3/docs/{videos/insert,videos/update,videos/list,videos,thumbnails/set,thumbnails,captions/insert,captions/download}`、`.../guides/{using_resumable_upload_protocol,quota_and_compliance_audits,implementation/captions,uploading_a_video}`、`.../determine_quota_cost`、`.../revision_history`、`developers.google.com/identity/protocols/oauth2/scopes#youtube`、`blog.youtube/news-and-events/tall-updates-coming-to-shorts/`、`support.google.com/youtube/answer/{9884579,10059070,72431,2734698,157177}`、`support.google.com/youtube/contact/{yt_api_form,yt_api_appeals,yt_api_change_of_control_form}`。

Scratch 目录：`/fast/scratch/mediarecon`（仅存放抓取的 HTML/`.md.txt` 快照，未做任何写入仓库或系统变更，未安装任何工具）。
