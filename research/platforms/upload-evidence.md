# 上传成功证据：平台侧官方查询（trndsttr-media / wave-platforms）
2026-12-09。`documented`=官方文档；`environment_observed`=本次 HTTP 读取；`empirically_tested`=0（未上传、未发帖、未调用认证 API）；`unavailable`=官方无此能力。

**三档必须分开**：T=平台接收完整字节/关闭会话；P=转码或处理完成、资产可用；Pub=平台公开可检索。HTTP 2xx、进度条、上传页 200 都只算 T。

| 平台 | T | P | Pub |
|---|---|---|---|
| YouTube | insert 响应有 `Video.id`；`uploadStatus=uploaded` 属 T | `uploadStatus=processed` 且 `processingDetails.processingStatus=succeeded` | `privacyStatus=public`，且 API key 按 id 仍返回该 item |
| Vimeo | `upload.status=complete` | `transcode.status=complete` 且 `status=available` | `privacy.view=anybody`（前端 Public） |
| TikTok | `uploaded_bytes == video_size` | `PUBLISH_COMPLETE` | `publicaly_available_post_id` 非空 |
| X | media finalize 200（会话完成）；`POST /2/tweets` 201 + `data.id` | media `processing_info.state=succeeded` | app-only `GET /2/tweets/{id}` 200 且 attachments 含该媒体 |
| Pornhub | 上传成功 toast | Video Manager 有条目、转码完成 | 审核后公开视频页 live |

## YouTube Data API v3
```bash
# P：owner OAuth；videos.list 接受 youtube/youtubepartner/youtube.readonly/youtube.force-ssl（不含 youtube.upload）
curl -sS -G 'https://youtube.googleapis.com/youtube/v3/videos' \
  --data-urlencode 'part=status,processingDetails' \
  --data-urlencode "id=$VIDEO_ID" -H "Authorization: Bearer $ACCESS_TOKEN"
# Pub：API key
curl -sS -G 'https://youtube.googleapis.com/youtube/v3/videos' \
  --data-urlencode 'part=status' --data-urlencode "id=$VIDEO_ID" \
  --data-urlencode "key=$API_KEY"
```
断言：`items` 恰 1 项；`uploadStatus=processed`；`processingStatus=succeeded`；无 `failureReason`/`rejectionReason`/`processingFailureReason`；`privacyStatus=public`；`publishAt` 不存在或已过。`processingDetails` 仅 owner 可读；API key 只证明该 id 对调用者可见，Pub 必须看 `privacyStatus=public`（unlisted 是持链访问，不是 Public）。枚举：`uploaded|processed|failed|rejected|deleted`；`processing|succeeded|failed|terminated`。`videos.list` 1 unit，勿秒级轮询。
来源：`https://developers.google.com/youtube/v3/docs/videos/list`（Authorization、Query parameters、Response body）；`https://developers.google.com/youtube/v3/docs/videos`（`status.*`、`processingDetails.*`）；`https://developers.google.com/youtube/v3/determine_quota_cost`（videos/list=1）。

## Vimeo API 3.4
```bash
curl -sS -G 'https://api.vimeo.com/videos/{video_id}' \
  -H "Authorization: bearer $ACCESS_TOKEN" \
  --data-urlencode 'fields=uri,link,status,upload.status,transcode.status,upload.error,privacy.view'
```
`upload.status=complete` 仅 T；`transcode.status=complete` 原文 “Transcoding is complete. The video is available.”，才 P（另有 `error|in_progress`，可为 null）；`status=available` 为高层可用性；`privacy.view=anybody` 原文 “appears as `Public` on the Vimeo front end”，`unlisted` 仅是持链可访问。Pub 外部复核：client-credentials 的 public-only token 再 GET（`fields=uri,link,status`）应 200；`privacy.view=anybody` 由 owner 查询判定。认证文档明确 unauthenticated token 只访问 public 数据；状态查询建议 owner `private` scope token。
来源：`https://developer.vimeo.com/api/reference/response/video`（`upload.status`、`transcode.status`、`status`、`privacy.view`）；`https://developer.vimeo.com/api/reference/videos#get_video`；`https://developer.vimeo.com/api/authentication`（authentication process、Access scopes）。

## TikTok Content Posting API v2
```bash
curl -sS -X POST 'https://open.tiktokapis.com/v2/post/publish/status/fetch/' \
  -H "Authorization: Bearer $TT_USER_ACCESS_TOKEN" -H 'Content-Type: application/json' \
  -d '{"publish_id":"'"$PUBLISH_ID"'"}'
```
状态查询是 POST（scope `video.upload`/`video.publish`）；30 req/min/user token。只看 body：`PROCESSING_UPLOAD|PROCESSING_DOWNLOAD` 未完成 T；`PUBLISH_COMPLETE` 已发布；`FAILED` 读 `fail_reason`（`file_format_check_failed`、`duration_check_failed`、`frame_rate_check_failed`、`picture_size_check_failed`、`video_pull_failed` 等）。`uploaded_bytes`/`downloaded_bytes` 为 1-indexed 进度，等于文件大小才 T 完成。**`PUBLISH_COMPLETE` ≠ 公开**：`publicaly_available_post_id` 仅在 public viewership 且审核通过时返回；公开帖审核完成前不提供 `post_id`，审核通常 1 分钟、也可能数小时。字段名官方拼写就是 `publicaly_available_post_id`。Webhook：`post.publish.complete` 只是发布完成，`post.publish.publicly_available`（带 `post_id`）才是公开。
来源：`https://developers.tiktok.com/docs/en/content-posting-api-reference-get-video-status`（Content Status Overview、Fetch Status endpoint、Nested data struct、Content Posting webhooks、Fail reasons）。

## X API v2（OpenAPI 2.175）
```bash
# P：media status（user token，scope media）
curl -sS 'https://api.x.com/2/media/upload?media_id='"$MEDIA_ID" -H "Authorization: Bearer $X_USER_TOKEN"
# Pub：app-only Bearer
curl -sS 'https://api.x.com/2/tweets/'"$TWEET_ID"'?tweet.fields=attachments,created_at&expansions=attachments.media_keys&media.fields=media_key,type,url,duration_ms' \
  -H "Authorization: Bearer $X_APP_BEARER"
```
`processing_info.state=pending|in_progress|succeeded|failed`；`succeeded` 才可挂帖，`failed` 不可用；finalize 返回 `processing_info` 时按 `check_after_secs` 轮询。`POST /2/tweets` 201 + `CreatePostsResponseData.id` 只是接受；媒体须先 succeeded。GET security 含 `BearerToken`；app-only 文档原文 “access information publicly available on X”。断言 `data.attachments.media_keys` 含上传的 `media_key`（`13_...`；创建帖用 `media_id`，勿混），并查 `includes.media`。app-only 在排除限流/凭证错误后 404/403、而作者 token 可读=非公开。例外：`nullcast=true` 不进公共时间线，`for_super_followers_only`、`share_with_followers`、protected 账号也会让 200 不等于公共可见。
来源：`https://docs.x.com/x-api/posts/get-post-by-id`（BearerToken、`attachments`、`attachments.media_keys`）；`https://docs.x.com/x-api/media/get-media-upload-status`（processing_info.state）；`https://docs.x.com/x-api/posts/create-post`（201、`CreatePostsResponseData.id`、nullcast）；`https://docs.x.com/fundamentals/authentication/oauth-2-0/overview`（Bearer Token/app-only：publicly available）。

## Pornhub：无 API，仅 UI
`unavailable`：`https://www.pornhub.com/developers` 本次 404；`developers.pornhub.com` DNS 不解析（environment_observed）。公开文档只有浏览器上传流程，无上传 API。
- 入口 `https://www.pornhub.com/upload`（本次 200→login）。
- T：停留至官方所述的 “your video has been uploaded successfully” 通知（How To Upload Videos）。
- P：`https://www.pornhub.com/video/manage` 的 Video Manager 出现条目（官方；未登录本次 404，登录态边界）；转码 24–48h，先 SD 后 HD，“Once it is finished converting, it will appear on your stream.”
- Pub：Visibility 选 **Public**（另有 Unlisted）；官方审核文明确完整审核前不能上线，合规内容通常上传后 24h 内发布。成功条件是 Visibility=Public 且公开页 `https://www.pornhub.com/view_video.php?viewkey=<key>` 可访问/出现在频道公开列表，不是 `/upload` 200；Unlisted 也有 URL，不能只凭 URL 200。
- 人工边界：登录、Model/Studio 验证、共同表演者 ID/Release、CAPTCHA。WebBridge/agent-browser/ADB 仅 fallback，不是 API。
来源：`https://help.pornhub.com/hc/en-us/articles/4419870696083-How-To-Upload-Videos`（success notification、Visibility、转换时长、Video Manager）；`https://help.pornhub.com/hc/en-us/articles/34927506861843-Verification-Upload-and-Content-Moderation-Process`（Step 3、Step by Step Content Approval Process）；`https://help.pornhub.com/hc/en-us/articles/4419883637907-How-do-I-upload-videos`（upload/progress bar）。

## 风险与未决
1. YouTube 字段页只给 `uploadStatus` 枚举名；不能单读 `processed`，须配 `processingDetails`。`terminated` 时该 part 可省略/为空。`privacyStatus=public` 只证明平台声明公开，不证明所有地区/年龄可播放。
2. Vimeo `transcode.status` 可 null，轮询间隔未文档化；unlisted 也是持链可访问，不能用 200 替代 `privacy.view=anybody`。
3. TikTok `PUBLISH_COMPLETE` 不等于公开；public id 为空可能是非公开（SELF_ONLY/私密）或审核未完成。
4. X app-only GET 只证明公开可读；`nullcast`/仅粉丝/受保护账号仍可能 200。`media_key` 与 `media_id` 不同。
5. Pornhub 24–48h/24h 为典型值非 SLA；登录后状态标签未实测；禁止编造状态端点。
6. 本子项只读状态，无需转码；未做 live fixture，待真实账号验证。
