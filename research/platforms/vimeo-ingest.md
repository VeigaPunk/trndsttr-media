# Vimeo 摄取/源上传约束（官方文档，2026-12-09）

**范围与证据**：只读核对官方页面；未调用 `POST /me/videos`、未 PATCH/HEAD `upload_link`、未提交表单或做上传探测。下文均为 `documented`；`environment_observed` 仅指本会话 curl 读取官方页面；`empirically_tested` 无；真实上传、账号档位差异、8K 播放为 `unavailable`。无 MCP、委派、项目文件修改。

**裁决**：`adopt` 官方 `tus`（Python 标准库 HTTP，不引入 SDK）；`optional` `pull`；`reject` 大文件走 `post` 表单（单流、不可续传）；`defer` 8K/HDR 实测。

## 1. 容器 / 码流

- 容器：**MP4、MOV 首选**；官方称接受多种视频类型但未穷举；不支持则 `Invalid File`。音频-only（`.mp3`/`.wav`）、PPT/PDF/项目文件、DVD ISO 等不支持。
- 视频：H.264 **High Profile**（≤4K）、Apple ProRes 422 HQ、H.265/HEVC（≤8K）；官方称接受 most major codecs，故三者是推荐而非白名单。
- 音频：AAC-LC 推荐；320 kb/s CBR；48 kHz（非 48 kHz 会转 48 kHz）；多轨需先 mix down 成单视频+单音频轨。
- 像素/扫描：推荐 1:1 方像素、progressive；上传后统一转方像素；隔行建议去隔行。
- 推荐码率（非硬限）：1080p 10–20、4K 30–60、8K 50–80 Mbps；CRF ≤18。
- HDR：PQ（SMPTE 2084）或 HLG；≥10-bit；BT.2020/BT.709；Dolby Vision 仅 Profile 8.4（HEVC 10-bit HLG），不支持混合 DV/HDR10+。

## 2. 画幅 / 帧率 / 尺寸 / 时长

- 画幅：摄取端**未给最大 DAR**；任意画幅按正确比例显示。编辑器仅 16:9/9:16/1:1，**不是**摄取限制。360 为 2:1；立体 360 上下 4:1（4096×1024/eye）。
- 帧率：保持原生 CFR；**>60 fps 自动降帧**（非拒绝）；常见 23.98/24/25/29.97/30/50/59.94/60。VFR 会转 CFR。
- 分辨率：H.264 ≤4K；HEVC ≤8K（8K UHD 8192×4320）。HDR/DV 输出 **≤4K**，即使源 8K；8K 播放仅 8K Spatial + HEVC 设备。
- 大小：硬上限 **300 GB = 322122547200 bytes**；另建议 <200 GB 提高成功率。
- 时长：**≤24 h = 86400 s**。
- 未发现按档位变化的单文件大小/时长上限；300 GB/24 h 为统一值。

## 3. API 生命周期（exact）

```http
POST https://api.vimeo.com/me/videos
Authorization: bearer $VIMEO_TOKEN
Content-Type: application/json
Accept: application/vnd.vimeo.*+json;version=3.4

{"upload":{"approach":"tus","size":123456789},"name":"...","privacy":{"view":"unlisted"}}
```

响应 HTTP 200；检查 `upload.approach=="tus"`，取 `upload.upload_link` 与 `uri`。`upload.size` 对 tus **必填**（guide 明确；spec 标 required=false，按 guide）。

```http
PATCH {upload.upload_link}
Tus-Resumable: 1.0.0
Upload-Offset: 0
Content-Type: application/offset+octet-stream

<binary chunk>
```

```http
HEAD {upload.upload_link}
Tus-Resumable: 1.0.0
Accept: application/vnd.vimeo.*+json;version=3.4
```

HEAD 返回 `Upload-Length` 与 `Upload-Offset`；相等即完成，不等则从该 offset 续传；offset 不匹配返回 **409**。分块建议 **128–512 MB**。scope：`upload` + `edit`。限流：**200 请求/小时、1,000/天/用户**。API 版本 **3.4.9**；规范路径 `/users/{user_id}/videos`，guide 使用 `/me/videos`。

状态：`GET /videos/{video_id}` 的 `transcode.status` ∈ `in_progress|complete|error`；`DELETE /videos/{video_id}` 可删视频。`upload.status="in_progress"` 只用于 `POST /videos/{video_id}/versions` 替换源文件，**不是**初始上传字段。tus 中止/取消上传链接未文档化，不要猜。

同一 POST 可带：`name`、`description`、`folder_uri`、`privacy.view`（`anybody`/`unlisted`/`password`/`nobody`/`team`/`users`/`disable`；`contacts` 已废弃）、`privacy.embed`（`private`/`public`/`whitelist`）、`privacy.download`、`privacy.comments`、`privacy.add`、`password`（`view=password` 时必填）、`license`（`by`/`by-nc`/`by-nc-nd`/`by-nc-sa`/`by-nd`/`by-sa`/`cc0`）、`content_rating`（值取自 `/contentratings`）、`embed.*`、`locale`、`spatial.*`。Free 会员 `privacy.download` 不可用，部分隐私设置不可用。

`pull`：`upload.approach="pull"`，`upload.link` 必须公网免鉴权、至少有效 24 小时。`post`：`upload.redirect_url`；表单单次使用、不可续传。

## 4. 档位 / 限额

| 计划 | Managed storage | Managed BW | 4K/HDR/DV |
|---|---|---|---|
| Free | 3 GB（Basic 迁移 5 GB） | 1 TB/月 | ✅ |
| Creator | 50 GB | 1 TB/月 | ✅ |
| Core | 500 GB* | 2 TB/月 | ✅ |
| Professional | 7 TB | 2 TB/月 | ✅ |
| Studio | 10 TB | 36 TB/年 | ✅ |

公共、不可嵌入视频在包括 Free 的所有计划上**无限**。`*` 自动迁移到 Core 的旧用户为 2 TB；新购/降级为 500 GB。达到 Managed storage 上限：**仍可上传**，但不能嵌入新上传或把隐私改为非 Public，直到释放/升级；降档超额视频会被冻结（不删除，9 个月内可播放/下载）。4K/HDR/Dolby 支持矩阵对所有档位为 ✅；8K 未列为档位权益，实际受 Spatial/HEVC 设备限制。

## 5. 五目标映射与编辑不可供给项

五目标：`youtube|vimeo|pornhub|tiktok|x`。Vimeo 切片：

- `platforms/vimeo.json`：`accepted_containers:["mp4","mov"]`（首选，非穷举）；`video_codecs:["h264","hevc","prores"]`；`audio_codecs:["aac"]`；`max_bytes:322122547200`；`max_duration_seconds:86400`；`profiles` 1920×1080 / 1080×1920 / 1080×1080 **仅为渲染选项**；`default_frame:"landscape"`；`api.documented:true`，docs_url 用上传 guide。
- `media probe/plan/render/verify` 负责容器、视频/音频流、画幅、帧率、大小、时长；`media metadata` 只负责 `name`/`description`（Vimeo 标题长度未在本次文档中给出，置 `null`）；tags/chapters/thumbnail/captions 是独立组件，本次未验证。
- uploader 负责 `tus` 的 POST/PATCH/HEAD；不猜私有端点，只用文档端点与响应返回的 `upload.upload_link`。
- 编辑不能供给：**同意/年龄/法律声明**（该 POST body 无 consent 字段）、**受众/隐私**（`privacy.view`、`password`、`embed` 域名）、**权利/许可**（`license` 的 CC 选择、`content_rating`）、**账号授权/API app scopes/upload access**、**审核/TOS/内容指南接受**。封面与字幕可生成，但其事实内容与权利需人审。

## 6. 矛盾 / 缺口 / 版本

1. `upload.size` spec `required=false` vs guide 明说 tus 必填；操作上按 guide。
2. 300 GB 硬上限 vs 200 GB 成功率建议。
3. HDR 文章（2025-05-30）：HDR 源即使 8K 也只转 4K；2023-08-31 8K 文章称“HDR >5K 才生成 5–8K transcode”；8K 播放又仅限 8K Spatial。**文档冲突**，以较新 HDR 文章 + Spatial 条件记录，待实测。
4. H.264 4K vs HEVC 8K；8K 播放仅 Safari 11+/Edge 15+（支持硬件）、移动端不支持，非全平台保证。
5. 编辑器 16:9/9:16/1:1 vs 摄取端任意画幅。
6. Free API 上传需人工审批（最多 5 个工作日）；付费自动批准。
7. legacy 计划仍有周配额/视频数模型；现行计划用 Managed storage，勿把 legacy 写进 Vimeo profile。
8. tus 中止/取消未文档化；真实上传、档位差异、8K 播放均未实测（`unavailable`）。

## 来源（本会话 curl，2026-12-09）

核心 3：
1. https://developer.vimeo.com/api/upload/videos#before-you-begin / #resumable-approach / #setting-video-metadata — 300 GB/24 h、POST/PATCH/HEAD、scopes。
2. https://developer.vimeo.com/api/reference/videos#upload_video — 字段、`322122547200`、限流、API 3.4.9。
3. https://help.vimeo.com/hc/en-us/articles/12426043233169-About-video-and-audio-compression-guidelines — 编解码、帧率、分辨率、音频、HDR。

补证（同官方域）：
4. https://help.vimeo.com/hc/en-us/articles/12426058107409-How-to-prepare-your-video-file-for-uploading — MP4/MOV、200 GB 建议、方像素。
5. https://help.vimeo.com/hc/en-us/articles/51688797787281-About-managed-storage-on-Vimeo — 档位存储。
6. https://help.vimeo.com/hc/en-us/articles/12425432033937-About-Vimeo-plans — 4K/HDR 全档位。
7. https://help.vimeo.com/hc/en-us/articles/12427803706001-How-to-request-API-upload-access — Free 审批。
8. https://help.vimeo.com/hc/en-us/articles/12426058389649-Upload-HDR-HDR10-and-Dolby-Vision-videos — HDR 4K 上限/DV 8.4。
9. https://help.vimeo.com/hc/en-us/articles/12425929379729-Watch-videos-above-4K-5K-6K-7K-8K — 8K 播放条件。
10. https://developer.vimeo.com/api/reference/response/video — `transcode.status`。
