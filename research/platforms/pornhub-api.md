# pornhub-api 侦察（访问日 2026-12-09）

## 判定
**Pornhub：`unavailable`。** 没有面向普通创作者的公开、文档化上传 API；官方只文档化 Web 上传，且上传权限绑定已验证的 Model/Studio 账号。xHamster 同类无公开 API；OnlyFans 官方明确“no public facing API”；ManyVids/Fansly 仅有 Web/App 上传帮助。相邻反例：Fanvue 有公开 OAuth 上传 API，但不是 Pornhub-like tube，不能用于 Pornhub。

## Pornhub 证据
- 官方上传流程：登录后点搜索栏旁 “upload” → 拖放文件或 “Select videos to upload”；可选 “Pornhub Network” 同步到 Pornhub/YouPorn/Redtube。全文无 endpoint/token/scope。S1
- Trust & Safety：“Only verified content creators may upload content to Pornhub.” 只允许 Model Program 的 Verified Models 或 Content Partner Program 的 Verified Studios；Model 上传前须提交所有表演者的政府证件和 signed Release Forms。S2
- Content Partner 须披露所有 Content Owner，并取得其书面授权才能上传/授权平台使用。S3
- Webmasters 页标题 “Embed Videos - Pornhub.com”，是嵌入/分发入口，不是上传 API。S4
- 帮助中心搜 `API` 仅 9 条，均为 Google Content Safety API/透明度页面；`FTP`、`bulk` 各 0 条；`upload` 118 条均为 Web UI/表单文章。S5
- 环境观察：`GET https://www.pornhub.com/developers` → 404；`developers.pornhub.com` DNS 不解析；`GET https://www.pornhub.com/upload` → 200，最终落在 `/login?redirect=...`。无公开 API 文档/OAuth scope。
- 因此无 create/resume/status/delete 上传 API、无 API key、无公开 quota/rate limit。私有 partner ingest 可能存在但未文档化，禁止依赖。

## xHamster
- 官方 FAQ：“Photo and video uploads are available for Verified Members only... convert your account into a Creators or a Producers account and verify...” S6
- `GET https://xhamster.com/api` → 404；`https://xhamster.com/developers` → 404；`https://xhamster.com/upload` → login。FAQ 全文无 “API”。判定 `unavailable`；官方路径是登录后的 Web 上传。
- Creator 页只描述 Model / Producer-Studio 账号和 Ad Revenue，不提供 API。S7

## 同类对照
- **OnlyFans**：官方帮助“OnlyFans does not have a public facing API...”；只有 Web/App。`documented`（直连被 Cloudflare JS 挑战，引用官方页文本）。S8 第三方“OnlyFans API”均非官方，项目拒绝。
- **ManyVids**：官方 Vid Upload Guide 只列 Web dashboard/mobile 上传入口，未发现 API 文档。`unavailable`（无公开文档，不排除私有）。S9
- **Fansly**：官方 Posting/Media Vault 帮助只描述 Web/App，未发现 API 文档。`unavailable`。S10
- **Fanvue（相邻反例，不是 tube）**：官方 OAuth 2.0 API；`POST https://api.fanvue.com/media/uploads`（`mediaType:"video"`、`sizeBytes`）→ `GET .../parts/urls` → `PUT` 分片 → `PATCH ...` → `GET /media/{uuid}` 轮询 `ready`；`POST https://api.fanvue.com/v1/posts` 带 `mediaUuids`。Scope `write:media`/`write:post`；1.5 GiB；默认 200 req/min；App 在 `https://www.fanvue.com/dev` 创建（creator/agency admin + verified email）；无 API key；API-only app 不上架；版本头 `X-Fanvue-API-Version: 2025-06-26`。`documented`，未实测；不能用于 Pornhub。S11–S13

## 五目标映射
CONTRACT 五目标 id：`youtube|vimeo|pornhub|tiktok|x`。本项只填 `pornhub`：`api.documented=false`；若 schema 强制 `docs_url`，只能指官方上传帮助并注明 UI-only；其余四目标由各自 leaf 决定，不能据本项外推。

Pornhub 组件：容器/视频/音频/时长/大小/宽高无 API 字段（见 pornhub-ingest）；封面/字幕/标题/标签/描述是 Web 表单字段；隐私/可访问性/审核/权利由账号、program、审核与人工权利文件决定。

**编辑不能供给**：账号注册与 18+ 验证、政府证件/活体人脸、共同表演者 ID + signed Release + 逐次上传确认、Content Owner 书面授权/所有权、Model vs Content Partner / Premium Viewshare / 收款税务选择、平台审核与发布状态。这些是 human/account 组件，不是 FFmpeg 能补的。

## Fallback
官方 API → `unavailable`。Kimi WebBridge → 官方入口 `https://www.pornhub.com/upload`（GET 落 login）；登录后人工上传，发现 file input/表单项；未执行。agent-browser → 同一入口，未执行。Andypip/ADB → 仅官方 Android app/浏览器 UI；未验证，不推断私有 intent。成功条件必须是平台侧视频页/处理完成/审核发布，不是 HTTP 200。人类边界：登录、年龄/身份验证、co-performer 验证、CAPTCHA；不绕过。无 live form submit/upload probe。trndsttr：API 路径 reject（无 native API，禁止客户端补丁）；browser 路径仅 fallback，不宣称 API。

## 标签与矛盾
- `documented`：上述官方文档；`environment_observed`：404/DNS/login redirect/help search counts；`empirically_tested`：0（未上传、未调 API）；`unavailable`：Pornhub/xHamster/OnlyFans/ManyVids/Fansly 公开上传 API。
- 矛盾：“Pornhub API”搜索多为第三方只读 wrapper 或 Webmasters embed；Pornhub 页面 HTML 含内部 `/api/v1/user/*` 登录调用（仅观察，未使用），属 Web 内部，不是公开上传 API，项目禁用。
- 未知：Pornhub/xHamster 私有 partner ingest；OnlyFans 帮助全文因 Cloudflare 未渲染；Fanvue 商业 eligibility/审核未实测。

## 来源
S1 https://help.pornhub.com/hc/en-us/articles/4419883637907-How-do-I-upload-videos  
S2 https://help.pornhub.com/hc/en-us/categories/4419836212499  
S3 https://www.pornhub.com/partners/cpp  
S4 https://www.pornhub.com/webmasters  
S5 https://help.pornhub.com/hc/en-us/search?query=API  
S6 https://xhamster.com/info/faq  
S7 https://xhamster.com/creator  
S8 https://onlyfans.com/help/196/205/213  
S9 https://help.manyvids.com/hc/en-ca/articles/44003418634771-Vid-Upload-Guide  
S10 https://help.fansly.com/en/articles/12315636-posting  
S11 https://api.fanvue.com/docs/tutorials/uploading-media.md  
S12 https://api.fanvue.com/docs/v1/api-reference/create-a-new-post.md  
S13 https://api.fanvue.com/docs/index.md
