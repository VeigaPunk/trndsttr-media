# 平台官方 SDK/CLI 核查：YouTube / Vimeo / X / TikTok

访问日期：**2026-12-09**。范围：官方客户端、维护状态、可恢复上传、curl 最小路径。本 lane 未安装、未上传、未提交表单。证据标签：`documented`（官方文档）/ `environment_observed`（本机或源码直读）/ `empirically_tested` / `unavailable`。本机 `environment_observed`：Python 3.14.8 且无 `googleapiclient`；Node v24.23.0 / npm 11.21.3；`xurl`、`xdk`、`vimeo`、`tiktok` 均不在 PATH。

## 0. 结论表

| 平台 | 官方客户端 | 版本 / 发布 | 可恢复上传 | Trndsttr 判定 |
|---|---|---|---|---|
| YouTube | `google-api-python-client`；`googleapis`（Node） | 2.204.0 / 2026-12-08；191.0.0 / 2026-12-03 | Python 内建 resumable；Node 仅 multipart/media | Python `adopt`；Node 视频上传 `reject` |
| Vimeo | `PyVimeo`；`@vimeo/vimeo` | 1.1.2 / 2024-05-13；3.0.3 / 2024-05-21 | 两者均用 tus | `PyVimeo` `adopt`；`vimeo.js` `optional` |
| X | `xurl`（CLI）；XDK（SDK） | xurl 1.3.4 / 2026-09-29；`xdk` 0.15.1、`@xdevplatform/xdk` 0.11.1 / 2026-12-08 | INIT/APPEND/FINALIZE/STATUS | `adopt`（shell 优先 xurl） |
| TikTok | 无官方 Content Posting SDK | 文档更新 2026-11-26；Business SDK 1.0.1/2024-03（另一产品） | 纯 HTTP chunk + `Content-Range` | 官方 SDK `reject`；curl `adopt` |

## 1. YouTube

- **官方性与维护**：`google-api-python-client` 是 Google 官方 discovery 客户端；README 明确“considered complete and is in maintenance mode”，只修关键 bug/安全问题，不添新功能，但仍每周发版（2.204.0，2026-12-08）。`googleapis` 为 googleapis 组织维护的 Node 客户端，npm 191.0.0（2026-12-03）。两者 Apache-2.0。
- **可恢复能力**：Python `MediaFileUpload(..., resumable=True)`，`chunksize` 仅在 resumable 时生效；官方样例用 `chunksize=-1, resumable=True` 并轮询 `next_chunk()`。Node `googleapis` README 只声明 multipart media upload；`googleapis-common@9.4.0` 源码只设置 `uploadType=multipart|media`，**无 resumable 实现**——视频上传不要用它。
- **curl 最小路径（`documented`）**：官方 resumable 指南给出完整 HTTP 会话：

```bash
curl -sS -D headers.txt -o /dev/null -X POST \
  "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status" \
  -H "Authorization: Bearer $YT_TOKEN" \
  -H "Content-Type: application/json; charset=UTF-8" \
  -H "X-Upload-Content-Length: $(stat -c%s in.mp4)" \
  -H "X-Upload-Content-Type: video/mp4" \
  -d '{"snippet":{"title":"t","categoryId":"22"},"status":{"privacyStatus":"private"}}'
# 从 headers.txt 取 Location -> $SESSION
curl -sS -X PUT "$SESSION" -H "Authorization: Bearer $YT_TOKEN" \
  -H "Content-Type: video/mp4" -H "Content-Length: $(stat -c%s in.mp4)" \
  --data-binary @in.mp4
```

中断后以空 PUT + `Content-Range: bytes */SIZE` 查询，`308` 的 `Range` 决定续传起点；chunk 必须为 256 KB 倍数（末块除外）。
- **约束（`documented`）**：`videos.insert` 上传 URI 为 `POST https://youtube.googleapis.com/upload/youtube/v3/videos`；最大 256 GiB；scope `youtube.upload`；专用配额 1 unit/次，默认 100 次/天、100 次/分/项目；省略 `privacyStatus` 会默认 `public`。
- **独有能力**：OAuth 令牌刷新 + resumable 会话/断点续传 + 平台 processing 状态；FFmpeg 只能产出文件。
- **探针（未执行）**：`python -m venv ... && pip install google-api-python-client==2.204.0`；生成 1 秒 `tiny.mp4` 后断言 `MediaFileUpload(..., chunksize=262144, resumable=True).chunksize == 262144` 且 `.resumable is True`。

## 2. Vimeo

- **官方性与维护**：Vimeo 官方 libraries 页将 `vimeo/vimeo.py`、`vimeo/vimeo.js` 列为“Official libraries … supported by Vimeo staff”。PyVimeo 1.1.2（2024-05-13，Apache-2.0）；`@vimeo/vimeo` 3.0.3（npm 2024-05-21，Apache-2.0；仓库 2026-06 仍有提交但无新 npm 发布）。注意 npm 上旧的 `vimeo` 2.3.1（2023）不是当前包名。
- **可恢复能力（源码直读）**：PyVimeo 强制 `upload.approach='tus'`，依赖 `tuspy>=0.2.4`，默认 chunk 200 MB；vimeo.js 依赖 `tus-js-client ^1.5.1`，同样强制 `approach: 'tus'`。均为真 tus 续传。
- **curl 最小路径（`documented`）**：

```bash
curl -sS -X POST https://api.vimeo.com/me/videos \
  -H "Authorization: bearer $VIMEO_TOKEN" -H "Content-Type: application/json" \
  -H "Accept: application/vnd.vimeo.*+json;version=3.4" \
  -d '{"upload":{"approach":"tus","size":123967673},"name":"t"}'
# upload.upload_link -> PATCH，首次 Upload-Offset: 0
curl -sS -X PATCH "$UPLOAD_LINK" -H "Tus-Resumable: 1.0.0" \
  -H "Upload-Offset: 0" -H "Content-Type: application/offset+octet-stream" \
  --data-binary @in.mp4
```

`HEAD $UPLOAD_LINK` 返回 `Upload-Length`/`Upload-Offset` 用于校验；偏移不符返回 409。官方建议 tus chunk 128–512 MB。
- **约束（`documented`）**：单文件最大 300 GB、最长 24 小时；应用需申请 upload 权限；Free 用户需 approved developer app；scope `upload` + `edit`。
- **独有能力**：官方 tus 客户端已封装 offset/重试；比手写 tus 少状态机。
- **探针（未执行）**：安装 `PyVimeo==1.1.2` 后断言 `vimeo.upload.UploadVideoMixin.DEFAULT_CHUNK_SIZE == 200*1024*1024`，并检查 `pip show tuspy` 为 1.1.0。

## 3. X

- **官方性与维护**：`xurl` 是 xdevplatform 官方 CLI，MIT，v1.3.4（2026-09-29）；XDK 为官方 SDK，Python `xdk` 0.15.1、TypeScript `@xdevplatform/xdk` 0.11.1（均 2026-12-08，MIT）。
- **可恢复能力**：官方 v2 流程为 INIT `POST /2/media/upload/initialize` → APPEND `POST /2/media/upload/{id}/append` → FINALIZE `.../finalize` → STATUS `GET /2/media/upload?command=STATUS&media_id=...`。旧 `command=INIT/APPEND/FINALIZE` 已废弃。xurl 内建完整 chunked 上传：

```bash
xurl media upload /path/in.mp4          # 自动识别 media_type/category
xurl media status --wait MEDIA_ID
```

XDK Python 对应 `client.media.initialize_upload(...)`、`append_upload(id=..., segment_index=..., media=chunk)`、`finalize_upload(id=...)`、`get_upload_status(media_id=..., command="STATUS")`。
- **curl 最小路径（`documented`）**：

```bash
curl -sS -X POST https://api.x.com/2/media/upload/initialize \
  -H "Authorization: Bearer $X_USER_TOKEN" -H "Content-Type: application/json" \
  -d '{"media_type":"video/mp4","total_bytes":123967673,"media_category":"tweet_video"}'
curl -sS -X POST "https://api.x.com/2/media/upload/$MEDIA_ID/append" \
  -H "Authorization: Bearer $X_USER_TOKEN" -F "segment_index=0" -F "media=@chunk0"
curl -sS -X POST "https://api.x.com/2/media/upload/$MEDIA_ID/finalize" \
  -H "Authorization: Bearer $X_USER_TOKEN"
```

- **约束（`documented`）**：普通账号 20 分钟/512 MB，Premium/verified 6 小时/16 GB；单段 ≤8 MB（base64 JSON ≤4 MB），≤10,000 段；scope `media`，发帖另需 `tweet.write`（发帖接口安全声明为 `tweet.read`/`tweet.write`/`users.read`）。
- **独有能力**：xurl 把 chunk 计算、media category 识别、轮询封装成单命令，shell lane 零代码；XDK 提供类型化调用与 token refresh。
- **探针（未执行）**：`xurl --version` 期望 `v1.3.4`；`xurl media upload --help` 应列出 `--media-type`、`--category`；本地切块脚本断言 123967673 字节在 10 MiB chunk 下为 11 块、末块 8624313 字节。

## 4. TikTok

- **官方 SDK：`unavailable`**。Content Posting API 的 Get Started、Direct Post、Media Transfer Guide 全部只给 `curl`/HTTP 示例，无 SDK/客户端库章节；TikTok 官方 GitHub 组织仅有 `tiktok-business-api-sdk` 等面向 **TikTok API for Business / Marketing API** 的包（Python 1.0.1，2024-03-07），不能用于本 API。社区包（`tiktok-api-client` 等）非官方，不建议作为契约。
- **生命周期（`documented`）**：`POST https://open.tiktokapis.com/v2/post/publish/creator_info/query/` → `POST /v2/post/publish/video/init/`（`source=FILE_UPLOAD` 返回 `publish_id` + 1 小时有效 `upload_url`）→ 顺序 `PUT` 分块 → `POST /v2/post/publish/status/fetch/` 轮询。
- **curl 最小路径**：

```bash
curl -sS -X POST https://open.tiktokapis.com/v2/post/publish/video/init/ \
  -H "Authorization: Bearer $TT_TOKEN" -H "Content-Type: application/json; charset=UTF-8" \
  -d '{"post_info":{"title":"t","privacy_level":"SELF_ONLY"},"source_info":{"source":"FILE_UPLOAD","video_size":123967673,"chunk_size":10485760,"total_chunk_count":11}}'
curl -sS -X PUT "$UPLOAD_URL" -H "Content-Type: video/mp4" \
  -H "Content-Range: bytes 0-10485759/123967673" --data-binary @chunk0
```

- **分块规则（`documented`）**：每块 5–64 MB，末块可至 128 MB；`total_chunk_count = floor(video_size/chunk_size)`；1–1000 块；必须顺序上传；成功 206，全部完成 201；`upload_url` 过期返回 403。
- **发布约束（`documented`）**：单 token 初始化 6 请求/分钟；开发接口最长 10 分钟、最大 4 GB；MP4/H.264 推荐，23–60 fps，360–4096 px；scope `video.publish`（直发）或 `video.upload`（草稿）；未审计应用的帖子强制 private。
- **独有能力**：无；官方只给 HTTP。curl 即最小可行路径。
- **探针（未执行）**：本地生成 1 秒 `tiny.mp4`，用 shell 计算 chunk 边界并断言每块 ∈[5 MiB,64 MiB] 且 count ≤1000；不发起网络上传。

## 5. 横向判断与风险

1. **curl 是四平台共同的最小可行面**：YouTube resumable 指南、Vimeo tus、X chunked、TikTok chunk 均有官方 HTTP 示例；SDK 的增量价值主要是 token 刷新、分块状态机、进度/重试，而非协议独有。
2. **采用顺序**：YouTube 用 `google-api-python-client`（唯一官方 resumable Python 路径，注意 maintenance mode 与 >50 MB 包体）；Vimeo 用 PyVimeo（tus 完整），Node lane 才用 `@vimeo/vimeo`；X 用 xurl（shell 最省），需要嵌入 Python 时再加 `xdk`；TikTok 不引入 SDK，直接 curl。
3. **未测/未知**：本 lane 未安装任何包、未生成 fixture、未发起上传，因此所有“可恢复”均为文档或源码结论，**不是** `empirically_tested`。PyVimeo（2024-05）与 `tuspy` 1.1.0 在 Python 3.14 的兼容性未知；`vimeo.js` npm 包 2024-05 后无发布，但仓库仍有 2026 提交；X 的实际上传上限取决于**用户** Premium/verified 状态而非开发者套餐；Vimeo 需 app upload 审批；TikTok 未审计只能私密、且 6 次/分钟初始化限流。
4. **集成风险**：不要用 Node `googleapis` 做 YouTube 视频上传（无 resumable）；不要把 TikTok Business SDK 误接到 Content Posting API；X 旧 command 协议已废弃，必须走 v2 path 端点。

## 6. 主要来源（本会话已访问）

- YouTube resumable：<https://developers.google.com/youtube/v3/guides/using_resumable_upload_protocol>（“Step 1 - Start a resumable session”“Step 3 - Upload the video file”）；配额/大小：<https://developers.google.com/youtube/v3/docs/videos/insert>（“HTTP request”“Quota impact”）。
- Google 客户端维护：<https://github.com/googleapis/google-api-python-client>（“maintenance mode”）；Node multipart：<https://github.com/googleapis/google-api-nodejs-client#media-uploads>。
- Vimeo：<https://developer.vimeo.com/api/upload/videos>（“About resumable uploads”“Using the resumable approach”）；官方库列表：<https://developer.vimeo.com/api/libraries>（“Official libraries”）。
- X：<https://docs.x.com/x-api/media/quickstart/media-upload-chunked>（INIT/APPEND/FINALIZE/STATUS）；<https://github.com/xdevplatform/xurl>（“Media Upload”，v1.3.4）；<https://docs.x.com/xdks/overview>。
- TikTok：<https://developers.tiktok.com/docs/en/content-posting-api-media-transfer-guide>（“Chunk restrictions”“Video restrictions”）；<https://developers.tiktok.com/docs/en/content-posting-api-get-started>；Business SDK 反证：<https://github.com/tiktok/tiktok-business-api-sdk>。
