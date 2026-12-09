# Vimeo 上传 API 调研（2026-12-09）

**结论（trndsttr）**：`adopt` — tus 是原生可恢复上传，直接接官方 REST，无需客户端补丁；`optional` pull 仅当源文件已有稳定 HTTPS URL；`defer` 360/`spatial.director_timeline` 除非确有 360 素材。官方 UI 自动化只作 fallback，不称为 API，也不依赖 Vimeo 前端私有接口。

## 1. 认证、scope、app access｜`documented`

Base：`https://api.vimeo.com`。文档标注 API 3.4；reference 页 `version` 为 3.4.9。请求头：`Authorization: bearer {access_token}`。

三种相关 token 流程：
- **Client credentials**：`POST /oauth/authorize/client`，HTTP Basic（client_id:client_secret）；只能拿 public 数据，即使用户加了其它 scope。
- **Authorization code**：`GET /oauth/authorize?response_type=code&client_id={client_id}&redirect_uri={redirect_uri}&state={state}&scope={scope_list}` → `POST /oauth/access_token`；用户同意在 Vimeo 侧完成，默认 scope 为 `public private`。
- **Unauthenticated**：仅 public；用 `/me` 会报错。

**Scopes**（`/api/authentication` 的 “Access scopes” 表）：`public`、`private`、`purchased`、`create`、`edit`、`delete`、`interact`、`stats`、`upload`、`promo_codes`、`video_files`。上传需 `upload` + `edit`；`private` 是任何非 `public` scope 的前置；清理占位视频需 `delete`；`video_files` 仅 Standard 及以上成员。创建视频不要用 `create`，官方明确要 `upload`。

**App access**：创建 app 时 “Will people besides you be able to access your app?” → `No`（仅自己）/ `Yes`（其他 Vimeo 账号可授权）。**Upload access 默认关闭**：app 详情 → Permissions → Upload Access → “Request Additional Access” → 回答 3 个问题 → “Request Upload Access”。Vimeo Free 用户还需提交 support ticket，申请 approved developer application；修改已有视频不需要 upload access。每个账号单独 token；OAuth 同意不能由代码或编辑替代。

## 2. tus 可恢复上传｜`documented`

```http
POST https://api.vimeo.com/me/videos
Authorization: bearer {access_token}
Content-Type: application/json
Accept: application/vnd.vimeo.*+json;version=3.4

{"upload":{"approach":"tus","size":123967673}}
```

返回 HTTP 200，含 `upload.upload_link`、`uri`、`upload.approach`（应为 `tus`）。`upload.size` 必填，缺失报 2002；`approach` 非法报 2230。随后：

```http
PATCH {upload.upload_link}
Tus-Resumable: 1.0.0
Upload-Offset: 0
Content-Type: application/offset+octet-stream

<binary data>
```

比较响应头 `Upload-Offset` 与文件大小；未完成则用最新 offset 继续 PATCH，传旧 offset 返回 409。`HEAD {upload.upload_link}`（`Tus-Resumable: 1.0.0`、`Accept: application/vnd.vimeo.*+json;version=3.4`）返回 `Upload-Length` 与 `Upload-Offset` 用于校验。建议分块 128–512 MB；124 MB 样例可一次 PATCH。

## 3. pull 拉取｜`documented`

```http
POST https://api.vimeo.com/me/videos
{"upload":{"approach":"pull","size":123967673,"link":"https://example.com/video.mp4"}}
```

返回 HTTP 201；检查 `upload.approach` 为 `pull`。URL 必须：直接指向视频文件、URL 编码、CDN 链接未签名公开（预签名须 ≥6 小时有效）、重定向仅限同域/同主机、长度 ≤16,384 字符。无效/非视频文件仍可能 201，之后 `status` 为 `uploading_error` 或 `transcoding_error`。

**替换源文件**：`POST /videos/{video_id}/versions`，`{"file_name":"x.mp4","upload":{"status":"in_progress","size":N,"approach":"tus"}}`，再走 tus 第 2 步；pull 则同一请求传 `approach:"pull"` 与 `link`。替换保留原 URL、设置和缩略图。

## 4. 视频字段 / privacy / spatial / timelines｜`documented`

`PATCH /videos/{video_id}`（reference 请求体类型 `application/vnd.vimeo.video+json`）。共 70 个可编辑参数，关键字段：

```json
{
  "name": "≤128 chars",
  "description": "≤5000 chars",
  "privacy": {
    "view": "unlisted",
    "embed": "whitelist",
    "download": false,
    "add": false,
    "comments": "nobody"
  },
  "embed_domains": ["example.com"],
  "password": "≤32 chars",
  "license": "by-nc",
  "content_rating": ["..."],
  "locale": "en",
  "hide_from_vimeo": true,
  "review_page": {"active": true},
  "spatial": {
    "projection": "equirectangular",
    "stereo_format": "mono",
    "field_of_view": 50,
    "director_timeline": [
      {"pitch": 0, "yaw": 0, "roll": 0, "time_code": 0}
    ]
  }
}
```

- `privacy.view`：`anybody`、`contacts`、`disable`、`nobody`、`password`、`team`、`unlisted`、`users`；`contacts` 与 `users` 已标记 deprecated；`users` 只能用 `application/json`。`privacy.download` 对 Vimeo Free 不可用；`privacy.view=password` 必须同时给 `password`。`privacy.embed`：`private`、`public`、`whitelist`；whitelist 需 `embed_domains`（或 `embed_domains_add`/`_delete`）。`privacy.comments`：`anybody`、`contacts`、`nobody`。
- `license`：`by`、`by-nc`、`by-nc-nd`、`by-nc-sa`、`by-nd`、`by-sa`、`cc0`。`content_rating` 来自 `/contentratings`；`locale` 来自 `/languages`。
- `embed.*` 另有约 30 个开关：airplay、buttons.*、cards、chapters、closed_captions、color、end_screen.type、logos.*、play_button.position、playbar、quality_selector、sentiment_widgets、skipping_forward、title.*、transcript、volume 等。
- `spatial.projection`：`cubical`、`cylindrical`、`dome`、`equirectangular`、`pyramid`；`stereo_format`：`left-right`、`mono`、`top-bottom`；`field_of_view` 30–90，默认 50；`director_timeline` 为 360 导演时间线，含 `pitch`（−90–90，定义时必须）、`yaw`（0–360，必须）、`roll`（可选）、`time_code`（定义时必须）。它是唯一的上传视频 timeline 字段；侧栏的 `timeline-events` 属 embed-presets 交互事件，不是视频上传字段（`environment_observed`）。

## 5. 配额、速率与处理｜`documented`

**账户上传配额**（“Upload quota by membership level”）：

| Membership | Quota |
|---|---|
| Vimeo Free | 500 MB/week，总计 5 GB，每天最多 10 次上传 |
| Vimeo Starter | 5 GB/week，250 GB/year |
| Vimeo Standard | 20 GB/week，1 TB/year |
| Vimeo Advanced | 无周限制，总计 7 TB |

错误：4101 = 年/终身总量；4102 = 周配额；4104 = 日配额（HTTP 403）。

**API 速率**（补充官方页 `/guidelines/rate-limiting`）：每用户每分钟 Free 25、Starter 125、Standard 250、Advanced 750、Studio 1500、Enterprise 2500；使用 `fields` 过滤可翻倍。`POST /me/videos` 另有 200/hour + 1,000/day 端点限制。全局超限 HTTP 429 + 错误 9000；视频上传 10050；每日视频上传 10052；响应头 `X-RateLimit-Limit/Remaining/Reset`，端点限制用 `X-ActionLimit-*`。

**处理状态**：
- `transcode.status`：`complete`（可播放）、`error`、`in_progress`。
- `upload.status`：`canceled`、`complete`、`error`、`in_progress`。
- 视频 `status`：`available`、`failed`、`processing`、`quota_exceeded`、`total_cap_exceeded`、`transcode_starting`、`transcoding`、`transcoding_error`、`unavailable`、`uploading`、`uploading_error`。
- `upload.error` 含 `max_file_size_exceeded`（300 GB）、`duration_too_long`（24 h）、`duration_too_short`（0.5 s）、`empty_upload`、`missing_video_stream`、`unsupported_video_projection`、`disallowed_address` 等。轮询：`GET /videos/{video_id}?fields=status,transcode.status,upload.status,upload.error`。处理耗时未文档化，`unknown`。

## 6. 原生转换与 fallback

`documented`：Vimeo 接受广泛 codec/文件类型，上传后才分析；不要对已接受的 1920×1080 H.264/AAC、124 MB、141.6 s 样例重编码。硬约束：≤300 GB、0.5 s–24 h、必须有视频流、最小边 ≥2 px；未文档化分辨率/宽高比上限，服务端转码。360 只设置 `spatial.*`，不因投影重编码。

API-first fallback：官方 REST/tus → Kimi WebBridge 本地 HTTP CLI → agent-browser CLI → Andypip/ADB。UI 入口 `https://vimeo.com/upload`（`environment_observed`：308 → `/video-uploader`，200）；控件需登录后实测，成功条件为该视频进入媒体库且转码完成；登录/2FA/CAPTCHA 为人工边界。`unavailable`：本会话未调用 API、未上传、未测 UI；Andypip 模拟器未装 Vimeo Android app，ADB 路径不可用。

## 7. 五目标映射与不可编辑组件

五目标：`youtube | vimeo | pornhub | tiktok | x`。本报告只覆盖 `vimeo`，对应 `platforms/vimeo.json`、`docs/platforms/vimeo.md`、`upload.py` 的 Vimeo adapter；不能外推到其它四个。编辑/渲染无法提供：OAuth 用户同意与应用审批、上传权限、受众声明（`privacy.view/embed/password/embed_domains`）、权利与分级（`license`、`content_rating`）、账户套餐/配额，以及字幕/缩略图的权利与上传授权。素材本身可编辑，但这些属“人/账户侧声明”，不能由转码或元数据生成。

## 8. 证据、矛盾与来源

标签：全部 API 字段/枚举为 `documented`；文档抓取与 `vimeo.com/upload` 跳转为 `environment_observed`；`empirically_tested` 无。主要矛盾/缺口：
- 上传页 Table 5 的 `privacy.view` 不含 `team`，而 PATCH enum 含 `team`。
- 配额表只有 Free/Starter/Standard/Advanced；速率表还有 Studio/Enterprise，后两者上传配额未文档化。
- `privacy.view` 接受 `users` 但标记 deprecated；`privacy.download` 对 Free 不可用。
- Free 上传需 ticket/approved app；付费自助申请，审批 SLA 未文档化。
- 处理时长、真实账户配额、UI 选择器、Android app 均未验证。

主源（均于 2026-12-09 核对）：
1. https://developer.vimeo.com/api/upload/videos — “Before you begin”“Using the resumable approach”“Using the pull approach”“Setting video metadata”“Error codes 4101, 4102, and 4104”。
2. https://developer.vimeo.com/api/authentication — “Access scopes”“Using the client credentials grant”“Using the authorization code grant”。
3. https://developer.vimeo.com/api/reference/response/video — `status`、`transcode.status`、`upload.status`、`privacy.*`、`spatial.*`。

补充官方页：https://developer.vimeo.com/guidelines/rate-limiting — “How many requests do I get per minute?”“Endpoint-specific rate limits”；https://developer.vimeo.com/api/guides/videos/upload — “Enable upload access”“Check the transcode status”。
