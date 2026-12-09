# Domain 6 侦查结果：Vimeo 官方 API 与 Pornhub 官方 API

**方法说明（重要）**：`developer.vimeo.com` 现为 Next.js 客户端渲染站点，静态 HTML 只有壳。本报告中的 Vimeo 指南正文与 API 参考，是我从页面自带的 `__NEXT_DATA__`/OpenAPI JSON 块与对应 `chunks/pages/apipages/...js` 中提取的原文（每页正文均可复现），URL 一律给"页面 URL"并在需要处标注"内容取自该页 JS chunk"。全程只做 `GET/HEAD/OPTIONS`，未登录、未上传、未提交表单、未安装任何工具。

---

## 结论摘要

- **Vimeo**：上传是官方一等公民。三条通道（`tus` / `post` / `pull`），主推 `tus` 断点续传；`POST /me/videos` 建占位 → `PATCH upload.upload_link` 传字节 → `HEAD` 查 offset → `?fields=transcode.status` 轮询。**tus 不是标准 tus 建链**（没有 `POST /files`），上传链接由 Vimeo 预先生成。
- **免费账号上传需人工审批**（付费套餐自动批准），最长 5 个工作日；且 tarball 级限制明确：**单文件 ≤ 300 GB、时长 ≤ 24 小时**。
- **Pornhub：不存在任何官方公开上传 API。** 官方 webmasters 面只提供**只读**资产（嵌入库 CSV 打包、RSS、搜索 JSON），上传只能走网页 UI / Model Program 人工入驻。`developer.pornhub.com` 无 DNS，`api.pornhub.com` 根路径返回 `Not Found`。

---

## A. Vimeo API

### A1. 上传通道与端点

| 能力/事实 | 来源 URL | 证据等级 | 与 FFmpeg 基线/本地契约的关系 |
|---|---|---|---|
| 建视频占位：`POST /me/videos`（别名 `/users/{user_id}/videos`），body 中 `upload.approach` 必填，枚举 `post`/`pull`/`tus` | https://developer.vimeo.com/api/reference/videos （OpenAPI 内嵌块，`operationId: upload_video`，`x-mill-path-aliases:["/me/videos"]`） | documented | 直接对接：本地 FFmpeg 产出成品后用 tus 推送，无需后端转码 |
| 该端点 security 为 `oauth2: ["upload"]`；限流 **200 请求/小时、1000 请求/天（每用户）** | 同上（operation 的 `security` 与 `description` 原文） | documented | 批量投递需本地排队；1000/天 对日更 1–3 条绰绰有余 |
| tus 步骤：① `POST /me/videos`，body `{"upload":{"approach":"tus","size":"{bytes}"}}`；② `PATCH {upload.upload_link}`；③ `HEAD {upload.upload_link}` 查 offset；④ 续传/完成 | https://developer.vimeo.com/api/upload/videos （页面 JS chunk `pages/apipages/upload/videos-*.js`，含 "Table 1/2/3"） | documented | 可断点续传，适合大文件与不稳定网络；本地只需按字节切片 |
| POST 表头（Table 1）：`Authorization: bearer {token}`、`Content-Type: application/json`、`Accept: application/vnd.vimeo.*+json;version=3.4` | 同上 | documented | 版本头必须带 3.4，否则行为按老版本 |
| PATCH 表头（Table 2）：`Tus-Resumable: 1.0.0`、`Upload-Offset: 0`（首次）/ 后续为当前 offset、`Content-Type: application/offset+octet-stream` | 同上 | documented | 这是手工实现 tus 的最小集合 |
| HEAD 表头（Table 3）：`Tus-Resumable: 1.0.0`、`Accept: application/vnd.vimeo.*+json;version=3.4`；响应返回 `Upload-Length`、`Upload-Offset` | 同上 | documented | 用两值比较判断是否传完，是续传唯一可靠依据 |
| offset 不匹配时返回 **HTTP 409 Conflict**；"始终使用最新的 `Upload-Offset`" | 同上 | documented | 本地重试逻辑必须回读 HEAD 而不是自增 |
| 分片建议 **128–512 MB**（仅当使用按 max chunk 切分的 tus 库时）；更小分片会拖慢上传 | 同上 | documented | 与 FFmpeg 无关，但影响吞吐 |
| 指南称 tus 的 `POST /me/videos` **返回 HTTP 200**；API 参考写 **201**（"The upload procedure has begun."） | 指南 https://developer.vimeo.com/api/upload/videos ；参考 https://developer.vimeo.com/api/reference/videos | documented（两处官方文档互相矛盾） | 客户端应同时接受 200/201 —— 这是实测风险点，未做真实上传 |
| tus 的 `POST` 响应含 `upload.upload_link`（上传地址）与 `uri`（视频资源地址），并回显 `upload.approach` | https://developer.vimeo.com/api/upload/videos | documented | 这两个字段是后续所有步骤的入口 |
| `upload.size` 在 API 参考里 `required=false`，但指南明确"resumable 方式**必须**提供"；schema 为 string，示例 `"13623861"`，上限 `322122547200`（300 GB） | 参考 + 指南（同上） | documented（文档内部不一致） | 本地必须强制传，且用字符串形式的字节数 |
| **单文件上限 300 GB，时长上限 24 小时** | https://developer.vimeo.com/api/upload/videos （Prerequisites 段） | documented | FFmpeg 侧应在投递前做时长/体积预检 |
| pull 方式：`{"upload":{"approach":"pull","size":"{bytes}","link":"{url}"}}`，`link` 必须 ≥24 小时有效 | https://developer.vimeo.com/api/upload/videos ；参数说明见 https://developer.vimeo.com/api/reference/videos | documented | 若素材已在 CDN/对象存储，pull 可完全绕开本地上传带宽 |
| pull 的硬约束：直链到视频文件、URL 编码、CDN 链接需无签名公开、预签名需 ≥6 小时有效、重定向仅限同域、URL 长度 ≤ 16,384 字符 | https://developer.vimeo.com/api/upload/videos （"Requirements" 表） | documented | 自建 S3 预签名 <6h 会失败，需注意 |
| pull 对非法/非视频文件仍返回 **201 + video URI**，但随后 GET 会失败（"can't analyze the file until it's on our server"） | 同上 | documented | 本地必须自行校验容器/编码，不能靠 201 判成功 |
| `post`（表单）方式仍存在且未被标为弃用：`POST /me/videos` 带 `upload.approach=post` + `upload.redirect_url`，响应 `upload.form` 为可直接嵌入的 HTML 表单 | https://developer.vimeo.com/api/upload/videos ；https://help.vimeo.com/hc/en-us/articles/12427751730449-Upload-videos-from-a-client-or-web-browser | documented | 单向流、不可续传，服务器场景不推荐 |
| 官方"弃用清单"里**没有** `post/form`；被弃用的是 Simple API、Advanced API、RSS、以及 **Resumable PUT "streaming"**（2018 年 API 3.4 起由 tus 取代，官方称"未来 API 更新将永久移除"） | https://help.vimeo.com/hc/en-us/articles/12427942328209-Deprecated-APIs-libraries-and-upload-methods | documented | 结论：form 未弃用，但 tus 是官方推荐路径 |
| 替换已有视频源：`POST /videos/{id}/versions`（`upload.status=in_progress` + `upload.approach` + `upload.size`[+`upload.link`]），新版本沿用原 URL/缩略图 | https://developer.vimeo.com/api/upload/videos （"Replacing the source file" 段） | documented | 重传修订版不用换 URL，适合"修好再发" |
| 旧版本 API（<3.4）在 versions 端点上报错 5013：仅当 `upload.approach=tus` 才可用 | https://developer.vimeo.com/api/reference/videos （versions 端点 5013 说明） | documented | 进一步确认 tus 是 3.4 的主路径 |

### A2. 限流、配额

| 能力/事实 | 来源 URL | 证据等级 | 与基线/契约的关系 |
|---|---|---|---|
| 全局限流按"每用户每分钟"计；表：**Free 25 / Starter 125 / Standard 250 / Advanced 750 / Studio 1500 / Enterprise 2500**（假设为 authenticated token） | https://developer.vimeo.com/guidelines/rate-limiting （页面 JS chunk，Table 1 `rows:[["Vimeo Free",25],...]`） | documented | 免费额度 25/min 对"上传+轮询"够用，但轮询要节流 |
| **字段过滤（`?fields=...`）把配额翻倍** | 同上 | documented | 轮询 `transcode.status` 时附带 fields 既省流量又翻倍额度 —— 强烈建议 |
| 未认证 token 的配额记在 **app owner** 头上；认证 token 每个用户独立配额 | 同上 | documented | 多账号矩阵必须用各自 authenticated token，否则共享 25/min |
| 超全局限额：HTTP **429 + error 9000**；超端点限额：HTTP 429 + **10xxx** 错误码（如 `10050` 每小时视频上传、`10052` 每日视频上传、`10053` 每小时 media copy） | 同上 | documented | 本地重试要区分 9000 与 10xxx，退避策略不同 |
| 响应头：全局 `X-RateLimit-Limit/Remaining/Reset`；端点级 `X-ActionLimit-*` | 同上 | documented | 可直接驱动自适应节流 |
| 端点级限额（参考文档逐条写明）：`POST /me/videos` 200/h + 1000/天；`POST /videos/{id}/texttracks` 100/h；`POST /videos/{id}/pictures` 100/h | https://developer.vimeo.com/api/reference/videos | documented | 字幕/封面批量导入会成为瓶颈（100/h） |
| **2026 年新套餐的存储口径**：公开且关闭嵌入的视频**无限**；可嵌入/非公开视频计入 **Managed storage**：Free 3 GB、Creator 50 GB、Core 500 GB（自动迁移用户 2 TB）、Professional 7 TB、Studio 10 TB | https://help.vimeo.com/hc/en-us/articles/52596250640785-About-changes-to-Vimeo-plans-in-2026 ；https://help.vimeo.com/hc/en-us/articles/12425432518801-What-s-included-with-the-Free-plan- | documented | 我们的发布视频默认 public → 实际存储成本为 0；但"先私密后公开"的工作流会吃 Managed 配额 |
| 超额后果：视频被**锁定**（从最新上传开始），**不删除** | https://help.vimeo.com/hc/en-us/articles/26238519669393-I-reached-my-upload-quota-video-usage-or-total-storage-limit-What-can-I-do | documented | 失败可恢复，不会丢素材 |
| 开发者文档里的配额表仍是**旧套餐**：Free 500 MB/周、上限 5 GB、10 上传/天；Starter 5 GB/周、250 GB/年；Standard 20 GB/周、1 TB/年；Advanced 无周限、7 TB 总量 | https://developer.vimeo.com/api/upload/videos （Table 8 "Upload quota by membership level"） | documented（与 2026 帮助中心文章冲突，后者更新） | 以帮助中心为准；开发文档明显滞后 |
| API 侧的超额错误码仍按旧口径：`4101`（磁盘空间）、`4102`（每周配额）、`4104`（总量/日配额），HTTP 403 | https://developer.vimeo.com/api/reference/videos ；https://developer.vimeo.com/api/upload/videos | documented | 错误处理按错误码分支即可，不必依赖套餐名 |

### A3. 元数据 / 状态 / 媒体资源

| 能力/事实 | 来源 URL | 证据等级 | 与基线/契约的关系 |
|---|---|---|---|
| 转码轮询：`GET /videos/{id}?fields=transcode.status`；`transcode.status` 枚举 **`complete` / `error` / `in_progress`** | https://developer.vimeo.com/api/reference/responses/video ；示例代码见 https://developer.vimeo.com/api/guides/videos/upload | documented | 本地"上传后等可播"只需这一个字段，配合 fields 翻倍配额 |
| `complete` = 可播放；`error` = 转码失败（指南建议重传）；`in_progress` = 继续等 | https://developer.vimeo.com/api/guides/videos/upload （"Check the transcode status" 段，PHP/Python/Node 三份示例） | documented | 建议指数退避：10s→30s→60s… |
| 另有更粗粒度的 `status` 枚举：`available`/`failed`/`processing`/`quota_exceeded`/`total_cap_exceeded`/`transcode_starting`/`transcoding`/`transcoding_error`/`unavailable`/`uploading`/`uploading_error` | https://developer.vimeo.com/api/reference/responses/video | documented | 区分"上传失败"与"转码失败"要用它 |
| 官方帮助中心称：**"API 目前不提供 webhook/callback/push 通知转码完成，必须轮询"**（文章更新 2025-05-27） | https://help.vimeo.com/hc/en-us/articles/12427776744593-Get-video-transcode-status-from-the-API | documented | 直接决定本地实现：轮询是唯一可靠路径 |
| 但 API 参考（2026 版）列出 webhook 类型：`video-transcode-complete`、`video-transcode-playable`、`video-transcode-fully-playable`、`video-created` 等 | https://developer.vimeo.com/api/reference/api-apps | documented（与上一条**冲突**） | 若采用 webhook 需实测；当前建议以轮询为准 |
| `upload.status` 枚举：`canceled`/`complete`/`error`/`in_progress` | https://developer.vimeo.com/api/reference/responses/video | documented | 上传层与转码层状态要分开判 |
| `privacy.view`（请求体枚举，8 值）：`anybody`、`contacts`、`disable`、`nobody`、`password`、`team`、`unlisted`、`users` | https://developer.vimeo.com/api/reference/videos （POST /me/videos 的 `privacy.view` 参数） | documented | 发布用 `anybody`；预览用 `unlisted`；私有草稿 `nobody` |
| 响应体 `privacy.view` 枚举更大（13 值），含 `cold_storage`、`ptv`、`ptvhide`、`stock`、`stock_purchased` 等；`contacts`、`ptv`、`ptvhide`、`stock`、`stock_purchased`、`users` 标注 deprecated | https://developer.vimeo.com/api/reference/responses/video | documented | 读响应时不要对枚举做严格白名单，否则会炸 |
| 语义：`anybody`=Public、`disable`=Embed only（站内隐藏）、`nobody`=Private、`unlisted`=可访问但站内不可搜、`team`=Company only | 同上 | documented | 与"公开可搜"目标对应 `anybody` |
| `privacy.embed` 枚举：`private`/`public`/`whitelist`（whitelist 需配 `embed_domains`） | https://developer.vimeo.com/api/reference/videos | documented | 单纯公开不够，嵌入策略需另设 |
| `privacy.download` 字段**对 Free 会员不可用**；部分隐私设置对 Free 不可用 | 同上 | documented | 免费号做"可下载"发布需注意 |
| 缩略图三步：① `POST /videos/{id}/pictures`（body 可给 `time` 秒数从帧生成，`active` 可置 true），需 `upload` scope，限 100/h；② 取响应 `link`，`PUT` 二进制图片（JPEG/PNG）；③ `PATCH /videos/{id}/pictures/{picture_id}` 置 `active=true` | https://developer.vimeo.com/api/upload/thumbnails ；端点 https://developer.vimeo.com/api/reference/videos | documented | 免去本地截帧；若要精确封面仍可用 FFmpeg 出图后 PUT |
| `picture` 对象：`link` 为上传 URL（仅在首次创建时出现，`required=false`）、`base_link` 为无参数图片地址、`sizes[]` 为各尺寸 | https://developer.vimeo.com/api/reference/responses/picture | documented | 上传后要立即保存 `link`，否则拿不到 |
| 缩略图外链 **1 小时过期**，需每小时刷新或自行下载托管 | https://developer.vimeo.com/api/upload/thumbnails | documented | 若站外引用封面，必须缓存到本地/CDN |
| 文本轨四步：`GET /videos/{id}` 取 `texttracks.uri` → `POST /videos/{id}/texttracks`（body 必填 `type`、`language`、`name`，可选 `active`）→ `PUT` 响应里的 `link`，body 为 **WebVTT** 全文 → `PATCH` 该轨 URI 置 `active=true` | https://developer.vimeo.com/api/upload/texttracks ；端点 https://developer.vimeo.com/api/reference/videos | documented | FFmpeg 不能直接产出 WebVTT 时可先用 `-f webvtt` 转；Vimeo 只收 VTT |
| `type` 枚举：`captions`/`chapters`/`descriptions`/`metadata`/`subtitles`；**chapters 无法通过 API 上传**（官方明确） | 同上 + 指南正文 | documented | 章节只能站内手工建 |
| 文本轨 `link` 带 `link_expires_time`（ISO 8601），过期需重建资源 | https://developer.vimeo.com/api/reference/responses/text-track | documented | 长流程要检查过期时间 |
| 每语言每类型只能有 1 条 active 轨 | https://developer.vimeo.com/api/upload/texttracks | documented | 多语言字幕互不冲突，同语言覆盖需 PATCH |
| 视频文件直链：需 token 具备 `public`、`private`、`video_files` 三个 scope；`play` 链接 24h 过期、`files` 不过期、`download` 24h 过期；所有链接是 302 跳 CDN | https://help.vimeo.com/hc/en-us/articles/12427806914577-About-video-file-download-links-from-the-API | documented | 若要把成品再分发到 Pornhub，这里可取回源文件（但需付费套餐） |

### A4. 认证、scope、应用审批

| 能力/事实 | 来源 URL | 证据等级 | 与基线/契约的关系 |
|---|---|---|---|
| 授权类型（grant types）：`client_credentials`、`authorization_code`、`implicit`、`device_code`；另支持 basic auth（不推荐，且拿不到 metadata） | https://developer.vimeo.com/api/authentication | documented | 服务端单账号自动化 → client_credentials（仅公开数据）；要写自己账号 → PAT 或 auth code |
| Token 两大类：**unauthenticated**（不绑定成员，仅公开数据）与 **authenticated**（绑定成员，含私有数据） | 同上 | documented | 上传必须 authenticated |
| **Personal Access Token**：App 详情页 → Authentication → 选 Authenticated → 勾 scope → 生成；不选类型默认 Unauthenticated(public)；丢失不可恢复 | https://developer.vimeo.com/api/guides/start | documented | 本地单账号发布的最短路径 |
| 上传所需 token scope：**`upload` + `edit`** | https://developer.vimeo.com/api/upload/videos （Prerequisites） | documented | 只给 `upload` 会在 PATCH 元数据时 403 |
| Scope 全表：`public`、`private`、`purchased`、`create`、`edit`、`delete`、`interact`、`stats`、`upload`、`promo_codes`、`video_files` | https://developer.vimeo.com/api/authentication （Table 1 "Access scopes"） | documented | 最小权限：发布用 `upload edit`，取文件再加 `video_files private public` |
| `video_files` 定义："访问 **Vimeo Standard 及以上**会员的视频文件" | 同上 | documented | 免费号拿不到源文件直链（2026 套餐改名后映射未知，见缺口） |
| 端点级 scope 映射（实测自 OpenAPI 的 `security`）：`POST /me/videos`→`upload`；`PATCH /videos/{id}`→`edit`；`DELETE /videos/{id}`→`delete`；`POST /videos/{id}/pictures`→`upload`；`PATCH picture`→`edit`；`POST /videos/{id}/texttracks`→`upload` | https://developer.vimeo.com/api/reference/videos | documented | 可直接生成权限矩阵 |
| **上传权限（Upload Access）默认关闭**：App 详情页 Permissions → Upload Access → "Request Additional Access" → 回答 3 个问题 → 提交 | https://developer.vimeo.com/api/guides/videos/upload#enable-upload-access | documented | 这是"能不能发"的硬门槛，不是代码问题 |
| **付费套餐自动批准**上传权限；免费用户（含升级前创建过 App 的用户）需申请，**人工审核最长 5 个工作日**，也可提 support ticket | https://help.vimeo.com/hc/en-us/articles/12427803706001-How-to-request-API-upload-access | documented | 本地契约若用免费号，首次上线需预留 5 天 |
| 上传落点由 token 决定："To upload to your account，首个请求必须用你账号的 token"；也支持用各自 token 让第三方上传到自己账号 | https://help.vimeo.com/hc/en-us/articles/12427725019665-Use-the-API-to-let-others-upload-to-my-account | documented | 多账号矩阵 = 每账号一枚 token，天然隔离 |

---

## B. Pornhub

### B1. 官方存在的东西（全部只读）

| 能力/事实 | 来源 URL | 证据等级 | 与基线/契约的关系 |
|---|---|---|---|
| `/webmasters` 页面标题为 **"Embed Videos - Pornhub.com"**，内容只有"嵌入库下载 + RSS"两块，无任何 API/上传文档 | https://www.pornhub.com/webmasters | environment-observed（GET 200，832 KB HTML；正文提取确认） | 该站点的"webmasters"= 嵌入分发，不是开发者门户 |
| 嵌入库全量打包：`https://www.pornhub.com/files/pornhub.com-db.zip`，`content-type: application/zip`，`content-length: 1,610,552,855`（≈1.6 GB）；页面称内含 .ZIP 里的 .CSV，字段为 video URLs、thumbnail URLs、tags、duration、title、embed codes | https://www.pornhub.com/webmasters （下载链接 `/files/pornhub.com-db.zip`） | environment-observed（仅 HEAD，未下载） | 这是"批量取元数据"的唯一官方全量途径；与上传无关 |
| 新增视频 RSS / 更新 feed：`https://www.pornhub.com/video/webmasterss`，`content-type: application/xml` | https://www.pornhub.com/webmasters （"RSS for Added Videos"/"Update feed"） | environment-observed（HEAD 200） | 增量发现用 |
| 删除视频清单：`https://www.pornhub.com/files/deleted.csv`，`content-type: text/csv`，`content-length: 2,049,047,285`（≈2.0 GB） | 同上（"RSS for Deleted Videos"） | environment-observed（仅 HEAD，未下载） | 删除同步用 |
| 搜索 JSON API（公开、无需 token）：`GET https://www.pornhub.com/webmasters/search`，返回 `{"videos":[...]}`，默认 30 条 | https://www.pornhub.com/webmasters/search | environment-observed（GET 200，`application/json`） | 可做选题/竞品分析；只读 |
| 已实测可用参数：`search`、`page`、`tags[]`、`stars[]`、`category`、`thumbsize`（如 `thumbsize=large`） | 同上 | environment-observed（逐参数 GET 对比：`search=test`、`page=3`、`tags[]=test`、`stars[]=test`、`category=asian` 均返回 30 条；`category=test` 返回错误对象） | 参数**无官方文档**，只能按行为推断 |
| `ordering=newest` 与 `ordering=hottest` 返回的首页视频 ID 相同 —— 未观察到可辨别效果 | 同上 | environment-observed（样本量 1，可能巧合） | 不要依赖该参数排序 |
| 错误体：`{"code":"2001","message":"No Videos found!","example":"https://www.pornhub.com/webmasters/search?page=1&search=sexy&thumbsize=large"}` —— 官方示例 URL 反过来暴露了 `page`/`search`/`thumbsize` 三参数 | 同上（`category=test`、`search=zzzzqqqqnotexist` 实测） | environment-observed | 这是目前最接近"官方参数说明"的东西 |
| 每条形如：`video_id`、`title`、`url`（`view_video.php?viewkey=`）、`duration`（"17:43"）、`views`、`rating`、`ratings`、`publish_date`、`thumb`/`default_thumb`/`thumbs[]`、`tags[]`、`categories[]`、`pornstars[]`、`segment` | 同上（`jq '.videos[0]|keys'` 实测） | environment-observed | 字段足够驱动选题与元数据生成 |
| 分类清单：`GET https://www.pornhub.com/webmasters/categories` → `{"categories":[{"id":37,"category":"18-25"},...]}` | https://www.pornhub.com/webmasters/categories | environment-observed（GET 200，8.7 KB JSON） | 用于把 `category` 参数约束到合法值 |
| 标签清单：`GET https://www.pornhub.com/webmasters/tags?list=a` → `{"warning":"We had to change the response structure due to high amount of tags...","tagsCount":472949,"tags":[...]}`；不带 `list=a` 时返回 `{"code":"3002","message":"No tags found.","example":".../webmasters/tags?list=a"}` | https://www.pornhub.com/webmasters/tags?list=a | environment-observed（GET 200，7.47 MB） | 47 万标签，按首字母分片拉取 |
| 评分/点赞 GUID 等辅助接口在 HTML 中存在（如 `/api/v1/user/*` 登录相关），但均非内容 API、需登录态 | https://www.pornhub.com/webmasters （页面脚本内 `checkAccountUrl`、`checkPasswordUrl`） | environment-observed | 不碰登录面 |

### B2. 明确不存在的（unavailable 行）

| 能力/事实 | 来源 URL | 证据等级 | 与基线/契约的关系 |
|---|---|---|---|
| **不存在任何官方公开的"上传视频"API**（无 endpoint、无 scope、无 token 发放、无文档） | 全站检索结论：https://www.pornhub.com/webmasters （只有嵌入库/RSS）；https://help.pornhub.com/hc/en-us/search?query=API （仅返回透明度报告里提到的 Google Content Safety API）；https://www.pornhub.com/api → 404 HTML；https://www.pornhub.com/api/v1/video/search → 404 HTML | **unavailable** | 本地契约的"发布到 Pornhub"必须降级为人工/半自动（生成素材+元数据+上传清单），不能自动化投递 |
| `developer.pornhub.com` 不存在（DNS 无法解析，curl exit 000） | `getent hosts developer.pornhub.com` 无结果；`curl https://developer.pornhub.com/` → 000 | **unavailable** | 无开发者门户 |
| `api.pornhub.com` 存在主机但**根路径与 `/v1/` 均返回纯文本 `Not Found`（9 字节）**，无 API 根、无文档、无版本发现 | https://api.pornhub.com/ ；https://api.pornhub.com/v1/ | **unavailable** | 该域名不是对外 API 入口 |
| 无任何官方 OAuth / API key / 应用注册流程 | 上述各处均无 app 注册、client_id、token 页面 | **unavailable** | 只能人工操作 |
| 上传只能走网页 UI（`/upload`、`/upload/video` 均返回 200 HTML，需登录态）；"批量上传 + 定时发布"也是 UI 内功能 | https://www.pornhub.com/upload ；https://help.pornhub.com/hc/en-us/articles/26163716355731-Can-I-Do-Batch-Uploads-and-Scheduled-Releases | documented（帮助中心，2026-10-29 更新） | 批量仍是人工点选，不是 API |
| 内容合作方入驻为**人工审核流程**（Content Partner Program / Model Program），无技术对接文档；官网流程写的是 "Register → Upload videos → Traffic → Make money" | https://www.pornhub.com/partners/cpp ；https://www.pornhub.com/partners/models ；https://www.pornhub.com/information/partner | documented | 规模化发布需谈 CP 合作，仍非公开 API |
| 上传流程本身需逐条人工填元数据、共同表演者身份验证、可见性选择（Public/Unlisted）、可选 Shorties 竖版 | https://help.pornhub.com/hc/en-us/articles/4419870696083-How-To-Upload-Videos （2026-12-07 更新） | documented | 自动化只能做到"准备好文件+字段"，最后一步必须人工 |

---

## C. 与 FFmpeg 基线 / 本地契约的关系（要点）

1. **Vimeo 是"直传"模型**：本地 FFmpeg 出片 → tus 推送 → 轮询 `transcode.status`。Vimeo 侧负责转码与多码率，本地不需要为 Vimeo 生成 HLS。
2. **Vimeo 的硬边界可直接做前置校验**：≤300 GB、≤24 h；`upload.size` 必须精确到字节（string）。
3. **Vimeo 的字幕/封面也可 API 化**：VTT 由 FFmpeg `-f webvtt` 产出后 PUT；封面可用 `POST pictures` 的 `time` 参数让 Vimeo 截帧，省一次本地抽帧（若要精确构图再用 FFmpeg）。
4. **Pornhub 无上传 API**，本地契约只能做到"产出符合其要求的 MP4 + 标题/标签/描述清单 + 竖版 Shorties 变体"，发布环节人工。其官方只读搜索 JSON 可用于选题与标签研究，但**无文档、无 SLA、无速率承诺**，需自带节流与缓存。
5. **Pornhub 的 1.6 GB / 2.0 GB 全量包**不适合每次拉取，适合一次性建库 + RSS/删除 CSV 增量。

---

## D. 缺口（gaps / unknowns）

1. **未做真实上传**（只读契约）：tus 全流程、200 vs 201 的实际返回、`upload.upload_link` 的有效期、409 的具体触发条件，均为 documented 而非 empirically-tested。
2. **Vimeo 文档内部矛盾未解**：① 指南说 tus 的 POST 返回 200，参考说 201；② 帮助中心（2025-05）说"没有转码 webhook"，API 参考（2026）却列出 `video-transcode-complete` 等 webhook；③ 参考说 `upload.size` 非必填，指南说 tus 必填。
3. **2026 套餐改名后的 API 映射未知**：限流表仍写 Free/Starter/Standard/Advanced/Studio/Enterprise，而现行套餐是 Free/Creator/Core/Professional/Studio；`video_files` scope 的"Standard 及以上"如何映射到新套餐，官方未说明。
4. **Vimeo 新套餐的 API 配额口径未明**：Managed storage（3 GB/50 GB/500 GB/7 TB/10 TB）是否就是 API 上传的实际上限、`4102`（每周配额）在新套餐下是否还会触发，均无明确文档。
5. **Vimeo tus 上传链接 TTL 未文档化**：只知 `upload.upload_link` 由 POST 返回，未说明多久失效；长任务需实测。
6. **Vimeo `privacy.view` 请求体与响应体枚举不一致**（8 vs 13），且 `team`/`users` 语义在新套餐下是否仍可用未验证。
7. **Vimeo 个人访问令牌的 scope 上限**：文档说在 App 页勾选，但未说明免费号能否勾 `video_files`（该 scope 明写需 Standard+）。
8. **Pornhub 搜索 JSON 完全无官方文档**：参数集合是我按行为探测（`search`/`page`/`tags[]`/`stars[]`/`category`/`thumbsize`），`ordering` 无效；无速率限制、无 ToS 条款说明、无稳定性承诺。是否允许程序化调用、允许的 QPS，均未知。
9. **Pornhub 是否存在非公开的 CP/Partner 上传接口**：官方页面只写人工流程，未提及技术对接；无法从不登录的公开面证伪"合作方私下有 API"。
10. **Pornhub 全量包的实际字段与更新频率**未验证（仅 HEAD，未下载 1.6 GB/2.0 GB 文件）。
11. **未验证 Vimeo 免费账号审批的实际时长**（官方称最长 5 个工作日）与拒绝率。
12. **未检查 Vimeo OTT / Livestream 独立 API**（超出本次"上传/媒体/元数据/认证"范围）。

**工具安装记录**：无（本次仅使用系统自带 `curl`/`jq`/`python3`，未安装或升级任何工具）。
