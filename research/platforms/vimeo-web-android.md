# Vimeo 网页 / Android 上传（只读侦察）

访问日期 **2026-12-09**。证据标签：`documented` 为主；`environment_observed` 仅限匿名 HTTP 面；`empirically_tested` 无；`unavailable` 见末节。未登录、未提交表单、未上传。

## 1. 浏览器入口与界面路径

**Web 入口**
- 官方帮助指定 `https://vimeo.com/upload`；另一官方页使用 `https://vimeo.com/upload/videos`。两处并存，非笔误。
- 本次匿名观测：
  - `GET https://vimeo.com/upload` → `308`，`Location: /video-uploader`
  - `GET https://vimeo.com/video-uploader` → `200`，`<title>Join Vimeo</title>`
  - `GET https://vimeo.com/upload/videos` → `302 Location: /join`
  - `GET https://vimeo.com/manage/videos` → `302 Location: /log_in`
  - 响应带 Cloudflare `__cf_bm` cookie；未尝试绕过。
- 结论：入口存在，但匿名态被引导至 Join/登录页，未见上传控件。登录后流程 `documented`：右上 **New → Upload**；上传页右上隐私指示器（搜索图标旁）打开 **Privacy** 面板；`Choose files` 下方为 **Team** / 目标 **Folder** 下拉；拖放文件或点 **Choose files**；选择后自动上传。

**Android 入口**
- 官方包名 `com.vimeo.android.videoapp`，仅通过 Google Play 支持；要求 **Android 8.0 (Oreo)+**。上传/直播需 Storage、Microphone、Camera 权限；VPN/代理/过滤网络可能导致连接不可靠。
- `documented` 单人流程：首页 **New Video**（蓝底黑加号）→ **Upload a video** → 选片 → 拖蓝色手柄裁剪首尾 → **Done** → 填标题、描述、文件夹、隐私 → **Upload**。
- 批量流程：上传图标 → 多选 → **Next** → 确认/重命名/文件夹/隐私 → **Save**（Android）。

## 2. 可观察的最终成功状态

- **Web（documented）**：上传完成后进入 **video settings** 页；Library 为 `https://vimeo.com/manage/videos`，点视频标题进入设置。可观察断言：离开 `/video-uploader`，落到设置页，标题/隐私可见，视频出现在 Library。逐视频 URL 格式未在帮助页固定。
- **Android 批量（documented）**：点 **Save** 后 “Your videos will now be available in the designated folder”。单人流程仅写 “Select **Upload** to upload your video”，**未定义完成提示**；只能以 Library/Videos 列表出现为准，属 `[INFERENCE]` 缺口。
- **官方表单 API（documented）**：成功后浏览器跳转 `{redirect_url}?video_uri=/videos/{video_id}`。
- **关键区分**：上传完成 ≠ 可播放。可能停在 “Optimization Pending”；平台侧成功必须是视频出现在 Library/设置页，而不是打开表单、HTTP 200 或本地进度条走完。若审核/转码失败，`GET /videos/{id}` 的 `status` 可为 `uploading_error` / `transcoding_error`。

## 3. 五目标交付映射（本卡仅 Vimeo 列）

| 组件 | Vimeo 约束 |
|---|---|
| 容器/视频流 | MP4/MOV 优先；支持 H.264 High（≤4K）、H.265/HEVC（≤8K）、ProRes 422 HQ；建议 CFR、原生帧率，>60fps 会被降帧；建议 10-bit+、逐行、方形像素；不支持格式报 **Invalid File** |
| 音频流 | 建议 AAC-LC、320 kb/s、48 kHz；非 48 kHz 会转 48 kHz |
| 时长/大小/画幅 | ≤24 小时；网页帮助建议 ≤200 GB；API 硬上限 300 GB；所有视频转方形像素，按正确宽高比显示 |
| 封面/字幕/元数据/隐私 | 上传前可设隐私；标题/描述/标签/文件夹随上传；缩略图、字幕（自动字幕或上传字幕文件）、内容分级、CC 许可在设置页后置 |
| 审核/权利 | 所有上传受 Vimeo **Content Guidelines** 与 **Terms of Service** 约束；审核为平台侧 |

**编辑不能补足**：账号所有权与登录同意（2FA/CAPTCHA）、受众/隐私声明（`privacy.view`、Workspace/Org 默认与优先级）、权利与许可（版权、音乐、肖像授权）、内容分级与审核结论、团队/Workspace 成员资格、存储配额购买。编辑可补容器/流、时长/大小/画幅、标题/描述/标签、缩略图与字幕文件。

## 4. 官方 API 生命周期（唯一可依赖的自动化面）

版本 **v3.4**；`Authorization: bearer {access_token}`，token 需 `upload` 与 `edit` scopes；应用需开通 upload access；Free 订阅者还需 approved developer application 并提交支持工单。速率限制：`unavailable`（所查页面未给）。

```bash
curl -sS -X POST https://api.vimeo.com/me/videos \
  -H "Authorization: bearer $VIMEO_TOKEN" \
  -H "Content-Type: application/json" \
  -H "Accept: application/vnd.vimeo.*+json;version=3.4" \
  -d '{"upload":{"approach":"tus","size":123967673},"name":"trndsttr probe","privacy":{"view":"nobody"}}'
```

- 输入：源视频字节。输出：`uri` 与 `upload.upload_link`；检查 `upload.approach == "tus"`。
- 上传：`PATCH {upload.upload_link}`，头 `Tus-Resumable: 1.0.0`、`Upload-Offset: 0`、`Content-Type: application/offset+octet-stream`，body 为二进制；分块建议 128–512 MB；偏移过期返回 `409`。
- 校验：`HEAD {upload.upload_link}`，比较 `Upload-Length` 与 `Upload-Offset`；相等即收全。
- 表单：`upload.approach=post` 返回 `upload.form`；`<input type="file" name="file_data">`；一次性、不可续传。
- 拉取：`upload.approach=pull`，`upload.link` 必须直达视频文件、URL 编码、公网/未签名或预签名 ≥6 小时、≤16384 字符；重定向须同域。
- 删除：`DELETE https://api.vimeo.com/videos/{video_id}`，仅所有者。
- 注意：先 POST 会留下占位视频；未上传文件也持续存在，故应文件就绪后再创建。

## 5. 矛盾、层级与版本风险

- **200 GB vs 300 GB**：网页帮助为“建议 ≤200 GB”，API 文档为“最大 300 GB”。前者是建议值，后者是硬上限；不要混写。
- **配额表冲突**：API 文档仍列 Free 500 MB/周、5 GB 总量、10 次/日；Starter 5 GB/周、250 GB/年；Standard 20 GB/周、1 TB/年；Advanced 7 TB。当前帮助页则按 Managed storage：Free 对公开且禁嵌入视频不限量，可嵌入/非公开为 3 GB；现售计划为 Free/Creator/Core/Professional/Studio/Enterprise。API 表疑似陈旧，**不得作为现行配额编码**。
- **入口冲突**：`/upload`、`/upload/videos` 并存；本次观测 `/upload` 规范跳转 `/video-uploader`，`/upload/videos` 匿名跳 `/join`。
- **Android 单人成功态缺失**；批量页明确“出现在目标文件夹”。外部 App 内修改隐私会覆盖账号上传默认值。
- **网页上传器是否续传**：帮助页未说明，内部协议未公开，`unavailable`；不得据 API 的 tus 反推网页行为。
- 上传功能“所有计划均含”，但存储、API upload access、Workspace 角色仍分层。

## 6. 回退链与裁决

官方 API（`adopt`）→ Web UI（`optional`，人工登录；仅操作用户自己的会话，不依赖私有上传端点）→ Kimi WebBridge（打开官方 `https://vimeo.com/upload`，经验性发现控件，成功条件=设置页/Library；视为 UI 自动化而非 API）→ agent-browser（同一边界）→ Andypip/ADB（仅官方 Android 包；登录/CAPTCHA 由人完成）。私有内部上传端点自动化：`reject`。本卡不建议为浏览器路径写“非官方 API”。

## 7. 证据与未测

- `documented`：三主源下述章节。
- `environment_observed`：匿名重定向、`Join Vimeo` 标题、Play 商店页 HTTP 200；均只读。
- `empirically_tested`：无（未登录、未上传、未安装 App）。
- `unavailable`：逐视频设置页精确 URL；Android 单人完成提示；网页上传器协议/续传；上传速率限制；当前 Android App 精确版本；可复用的 DOM 选择器。

## Sources（3）

1. Vimeo Help Center, “How to upload a video to Vimeo”, sections *What to know before uploading a video* / *How to upload a video from your computer* — https://help.vimeo.com/hc/en-us/articles/18774922216721-How-to-upload-a-video-to-Vimeo
2. Vimeo Help Center, “How to upload videos using the Vimeo mobile app”, section *Upload using the Vimeo Android app* — https://help.vimeo.com/hc/en-us/articles/25318162053137-How-to-upload-videos-using-the-Vimeo-mobile-app
3. Vimeo Developer, “Working with Video Uploads” (API v3.4), sections *Before you begin* / *Using the resumable approach* / *Using the form-based approach* / *Using the pull approach* — https://developer.vimeo.com/api/upload/videos

辅助官方页（同域，未计入三主源）：压缩指南 `12426043233169`、准备上传 `12426058107409`、Managed storage `26238558836881`、Android 安装 `12425991231761`。
