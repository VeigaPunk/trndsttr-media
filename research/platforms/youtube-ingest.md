# YouTube 摄取：格式/编码/限额（访问 2026-12-09）

范围：YouTube 长视频上传。证据：除注明外为 `documented`；`environment_observed` 仅本机 ffprobe；未上传、未提交表单，故无 `empirically_tested`。接口为 YouTube Data API v3 REST 文档，页面未给修订号。

## 1. 接受格式 ≠ 推荐格式

**接受**（官方 “Supported YouTube file formats”）：`.MOV .MPEG-1 .MPEG-2 .MPEG4 .MP4 .MPG .AVI .WMV .MPEGPS .FLV 3GPP WebM DNxHR ProRes CineForm HEVC (H.265)`。该列表混装容器与编解码器；DNxHR/ProRes/CineForm/HEVC 是编码而非容器，落库须拆分。MKV 不在通用列表，仅 HDR 页称 “tested to work”；接受格式页未给出完整音频编解码矩阵。

**推荐**（质量建议，不是准入门槛）：MP4；无 edit lists（否则可能处理异常）；moov 前置/Fast Start；H.264 High、progressive、2 consecutive B frames、closed GOP=帧率一半、CABAC、VBR（官方 “No bitrate limit is required”）、4:2:0。参考码率 1080p 8/12 Mbps、2160p 35–45/53–68 Mbps（标准/高帧率）。

音频：AAC-LC 或 Opus 或 Eclipsa Audio；stereo 或 stereo+5.1；48 kHz；参考 mono 128 / stereo 384 / 5.1 512 kbps。帧率按原生，常见 24/25/30/48/50/60，其他可接受；交应先反交错。

画幅：16:9 为标准；推荐 7680x4320 至 426x240；竖屏/方形由播放器自适应，勿烤入黑边；2022 起移除 4K–8K 间部分播放分辨率（如 5K）。色彩：SDR 推荐 BT.709；未标注时按 BT.709 解释；不建议 RGB 矩阵；full range 会转 limited。

**HDR 另计**：已测试容器 MOV/MP4/MKV；推荐 VP9 Profile 2、AV1、HEVC/H.265；ProRes 422/4444、DNxHR HQX、H.264 10-bit 可用但需高码率；10/12-bit、Rec.2020、PQ/HLG、23.976–60 fps、720p–2160p；PQ 需 ST 2086 与 MaxCLL/MaxFALL（缺失用 Sony BVM-X300 值）；网页编辑器不能编辑 HDR。

音频文件不能单独生成视频；MP3/WAV 仅可作额外语言音轨。若源文件已在接受列表且满足上限，不要仅因不是“推荐编码”而重编码。

## 2. 大小/时长/配额（accounted limits）

- 未验证账号 15 分钟；手机验证后可上传更长。
- 上限：256 GB 或 12 小时，取较小者（Help 71673 “Maximum upload size”）。
- API：最大 256 GiB（约 275 GB）；MIME `video/*` 或 `application/octet-stream`；与 Help 的 256 GB 单位矛盾。
- 频道日上传数：官方确认存在但未公布；未验证为 limited、手机验证为 higher，桌面/移动/API 合并计数；高级功能另层（Help 57407、9890437）。
- API 项目配额：`videos.insert` 用独立 Video Uploads bucket，1 unit/call，默认 100 次/天、100 次/分钟/项目；旧 “1600 units/次” 说法与当前文档冲突，属版本变化。项目审计/配额扩展流程未在本页展开。
- 大小与时长同时生效：高码率先撞 256 GB，低码率长片先撞 12 h。

## 3. 原生 API 摄取（exact）

`POST https://youtube.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status`
（resumable 指南用 `www.googleapis.com` host；两者均为官方文档，属差异。）

Headers：`Authorization: Bearer ...`、`Content-Type: application/json; charset=UTF-8`、`X-Upload-Content-Length`、`X-Upload-Content-Type: video/*`。

Body：
`{"snippet":{"title":"...","description":"...","tags":["..."],"categoryId":"22"},"status":{"privacyStatus":"private","selfDeclaredMadeForKids":false,"containsSyntheticMedia":false,"license":"youtube","embeddable":true}}`

200 → `Location` session URI；`PUT` 二进制；201 成功；308 用 `Range` 续传；分块 256 KB 倍数（末块除外）；metadata-only POST 400 badRequest。

Scopes：`youtube`、`youtubepartner`、`youtube.force-ssl`、`youtube.upload`。可写 parts：`brandPartner, localizations, paidProductPlacementDetails, recordingDetails, snippet, status`。

默认陷阱：省略 `privacyStatus` 默认 `public`；`notifySubscribers` 默认 true；省略 title 用 Slug 头或 `"unknown"`；省略 category 用默认类目；`embeddable` 上传默认 true、update 省略会重置 false。工具链必须显式设 privacy。`publishAt` 仅当 private 且从未发布时可设；过去时间立即发布。`status.containsSyntheticMedia` 仅在写入响应回显，`videos.list` 不返回。

状态：`status.uploadStatus` = uploaded/processed/failed/rejected；`failureReason` 含 codec/invalidFile/tooSmall/emptyFile；`rejectionReason` 含 length/copyright 等。更新、删除、缩略图、字幕是独立端点。

## 4. 五目标映射/编辑不可供给

五目标 `youtube|vimeo|pornhub|tiktok|x` 中本报告只填 YouTube；其余四支由各自 leaf 提供。映射 `platforms/youtube.json`：`accepted_containers`、`video_codecs`、`audio_codecs`、`max_bytes`、`max_duration_seconds`、`profiles`、`metadata`。

`max_bytes`：API `274877906944`（256 GiB）vs Help `256000000000`（256 GB）；schema 只能一个整数，建议保守存后者并注记，不要把推荐码率当拒绝条件。`max_duration_seconds`：`43200`（已验证），notes 注 `900`（未验证）。`profiles` 1920x1080、1080x1920、1080x1080 是渲染选项，非平台硬上限。metadata：title 100、description 5000、tags 总长 500 字符。

交付组件：容器（推荐 MP4，接受 16 种）、视频流（SDR H.264 或 HDR 编解码）、音频流（AAC-LC/Opus/Eclipsa）、画幅/分辨率；封面与字幕是独立资源；metadata/privacy/受众/版权属账户声明。

编辑/FFmpeg 不能供给：`selfDeclaredMadeForKids` 受众声明、`containsSyntheticMedia` 合成披露、`license` 版权选择与发行权、consent/肖像与音乐授权、账号验证（手机/ID）、OAuth 同意与令牌、隐私/发布授权。字幕、缩略图需另行生成/上传。

回退链按项目契约：official API → Kimi WebBridge → agent-browser → Andypip/ADB；浏览器路径不是官方 API，也不保证格式接受。UI 仅 fallback：`https://studio.youtube.com/` → CREATE → Upload videos；成功须平台显示处理完成/可见状态，表单打开或 HTTP 200 不算；登录/2FA/CAPTCHA 为人工边界。

## 5. 观察/未测/矛盾

`environment_observed`：样例 `HM5EiroYW1MYwYj9.mp4`，ffprobe 为 1920x1080 H.264 High yuv420p 30fps、AAC-LC stereo 48 kHz、141.568 s、123967673 bytes、容器总码率约 7.0 Mb/s；trace 中 `moov` 先于 `mdat`（序号 2 vs 43），`elst` 计数 0 → 符合 Fast Start/无 edit list 推荐；远在 15 分钟与 256 GB 内。总码率略低于 1080p 推荐的 8 Mbps，但推荐不是门槛，不应仅因此重编码。

`unavailable`：频道日限数值、HDR/8K 实际处理、API 默认 public 的真实账号行为、缩略图/字幕端点均未测。

矛盾/层级：① 256 GB vs 256 GiB；② 推荐页带 “only available to partners who use YouTube Studio Content Manager” 说明，但 HDR 页将其作通用推荐链接；③ 接受列表混装容器/编解码器；④ HDR 页写上传分辨率 720p–2160p，编码页却给 8K HDR 码率；⑤ API 默认 public；⑥ 频道日限不公开，API 项目 100/day 是另一层；⑦ Content Manager/DDEX 的 MPEG-2 偏好是 partner-only，不能外推普通频道。

## 6. 来源（2026-12-09 访问）

1. https://support.google.com/youtube/answer/1722171 — “YouTube recommended upload encoding settings”（Container/Audio codec/Video codec/Frame rate/Bitrate/Color Space）。
2. https://support.google.com/youtube/troubleshooter/2888402 — “Supported YouTube file formats”。
3. https://support.google.com/youtube/answer/71673 — “Maximum upload size”、15 分钟与验证；日限见 https://support.google.com/youtube/answer/57407 与 https://support.google.com/youtube/answer/9890437。
4. 接口契约：https://developers.google.com/youtube/data/reference/rest/v3/videos/insert 与 https://developers.google.com/youtube/data/guides/using_resumable_upload_protocol — 256 GiB、MIME、parts、scopes、quota、续传。

以上为只读 leaf 报告；父级负责整合与最终验证。
