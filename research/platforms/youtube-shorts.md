# YouTube Shorts：创建、分类、时长与权利（访问 2026-12-09）

## 1. 样本结论（本地只读实测）

对 `HM5EiroYW1MYwYj9.mp4` 执行只读 `ffprobe`，得到：

```text
width=1920 height=1080 display_aspect_ratio=16:9
duration=141.568000 size=123967673 bit_rate=7005406
codec=h264 r_frame_rate=30/1
```

`[empirically_tested 仅本地 ffprobe；未上传、未提交表单]`

- 该文件是 **16:9，不是 Shorts**；按 2024-10-15 后规则会作为普通长视频处理。
- 141.568 秒已满足 **≤180 秒**，也 **>60 秒**；分类条件只差宽高比，权利另算。
- Shorts 文件条件：**宽高比 ≤1**（1:1 或 9:16 等竖屏/方形），**时长 ≤180 秒**。`[documented]`

## 2. 分类机制：没有 API 字段可“强制”Shorts

- 标准频道：**2024-10-15 当日或之后上传**、方形或竖屏、≤3 分钟的视频，会被归类为 Shorts；更早上传的仍是长视频。Official Artist Channels 的对应日期是 **2025-12-08**。`[S1]`
- “square or vertical” 指 **1:1 或高于宽**；官方 thumbnail 资源把 Shorts 比例明确为 **9:16**。推荐 `1080x1920`；`1080x1080` 为方形选项。`[S1][S6]`
- 官方明确：不想被归为 Shorts，就用 **16:9 等更宽比例**。`[S1]`
- YouTube Data API v3 的 `videos.insert` 与 `Video` 资源中 **没有 `isShort` / `shorts` 字段**；可写 parts 只有 `snippet`、`status` 等。分类由平台按上传文件宽高比+时长自动完成，**不能靠 metadata、私有 endpoint 或 `#Shorts` hashtag 强制**。`[S3]` `[documented；字段不存在]`
- 结论：不要把 `#Shorts`、“shorts”：true 之类塞进标题/描述/标签当分类开关；这属于 trndsttr 禁止的 schema smuggling。`[INFERENCE，非官方保证]`

## 3. 时长分界与“有效权利”

- **<60 秒**：官方称限制无变化；仍可能有 Content ID claim，但适用短于 1 分钟的规则。
- **>60 秒且 ≤180 秒**：可作为 Shorts；但只要存在**任何 active copyright claim（含人工 claim）**，该 Short 会被**全球屏蔽**，不可播放、不可推荐、不可 monetization；解决 claim 后恢复。`[S1]`
- **>180 秒**：不再是 Shorts，按普通长视频上传与处理；普通长视频另有账号/验证限制，不在本叶展开。
- **Shorts Audio Library**：大多数歌曲在 3 分钟 Short 中最多用 **90 秒**；部分曲目限 **60 或 30 秒**。YouTube Audio Library 的 royalty-free 音乐不会收到 Content ID claim。`[S1]`
- 离线同步的 label 音乐可能产生 first-party claim；1–3 分钟的 Short 可能因此被全球屏蔽，Official Artist Channel 尤其要注意。`[S1]`
- 使用第三方版权素材必须确认已获准在 YouTube 使用；否则可能 claim、takedown 或 copyright strike。`[S2]`
- 把素材剪到 60 秒以下只是改变平台对 claim 的处理区间，**不构成授权**；本项目应拒绝无授权素材。`[INFERENCE / rights policy]`
- 官方未明确 **60.000 秒整**、**180.000 秒整**的边界；不要卡死边界，留编码/容器余量。`[unknown]`

## 4. 官方 API：`videos.insert` 精确字段

**端点**（resumable）：

```http
POST https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status,paidProductPlacementDetails&notifySubscribers=true
Authorization: Bearer $ACCESS_TOKEN
Content-Type: application/json; charset=UTF-8
X-Upload-Content-Length: <bytes>
X-Upload-Content-Type: video/mp4
```

元数据示例：

```json
{
  "snippet": {
    "title": "标题（≤100 字符）",
    "description": "描述（≤5000 字符）",
    "tags": ["tag1", "tag2"],
    "categoryId": "22",
    "defaultLanguage": "zh-Hans",
    "defaultAudioLanguage": "zh-Hans"
  },
  "status": {
    "privacyStatus": "private",
    "selfDeclaredMadeForKids": false,
    "containsSyntheticMedia": false,
    "license": "youtube",
    "embeddable": true,
    "publicStatsViewable": true
  },
  "paidProductPlacementDetails": {
    "hasPaidProductPlacement": false
  }
}
```

- `part` 必须包含 body 中出现的每个 part；`paidProductPlacementDetails` 常被漏掉。`[S3]`
- `snippet.title` ≤100；`description` ≤5000；`tags` 总长 ≤500 字符。`[S3]`
- `status.privacyStatus`：`public|unlisted|private`；**省略时默认 public**，但未成年账号等账号设置可能默认 private。`publishAt` 只能在 `private` 且从未发布时设置。`[S3]`
- 最小上传 scope：`https://www.googleapis.com/auth/youtube.upload`；`thumbnails.set` 也接受该 scope。更新/删除/字幕需 `youtube.force-ssl`（或 partner scope）。`[S3][S6]`
- 配额：`videos.insert` 使用独立 Video Uploads bucket，**1 unit/次，默认 100 次/天、100 次/分钟/project**；不是旧的 ~1600 units。`[S3]`
- 文件：最大 **256 GiB**；MIME `video/*` 或 `application/octet-stream`；API 文档未给容器白名单。官方推荐 MP4、H.264 High、AAC-LC/48 kHz、faststart。`[S3][S8]`

**Resumable 流程**：初始 POST 返回 `200 OK` + `Location`；PUT 二进制到该 URI；成功 `201 Created` + Video resource；未完成 `308 Resume Incomplete` + `Range`；用 `Content-Range: bytes FIRST-LAST/TOTAL` 续传；状态检查用 `Content-Range: bytes */TOTAL`；chunk 大小须为 256 KB 倍数（最后一块除外）；session 过期返回 404，需重新开始。`[S5]`

**生命周期**：

```http
GET  https://www.googleapis.com/youtube/v3/videos?part=status,processingDetails&id=$VIDEO_ID
PUT  https://www.googleapis.com/youtube/v3/videos?part=status
DELETE https://www.googleapis.com/youtube/v3/videos?id=$VIDEO_ID
POST https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId=$VIDEO_ID
POST https://www.googleapis.com/upload/youtube/v3/captions?part=snippet
```

- 轮询到 `processingDetails.processingStatus=succeeded` 再设 Shorts 自定义封面；否则可能不生效。`[S6]`
- `status.rejectionReason` 可含 `copyright|inappropriate|duplicate|termsOfUse|length|claim`；`status.failureReason` 可含 `codec|invalidFile|tooLarge` 等。`[S3]`
- **API 没有完整的 Content ID claim 状态字段**；上传 200/processing succeeded 不能证明权利干净。`[unavailable / documented absence]`

## 5. 封面、字幕、隐私与无障碍

- **封面**：`thumbnails.set` 现在支持 Shorts，但必须在视频处理完成后调用；Shorts 图片按 **9:16 中心裁剪**，输出 `shortsAspectRatio`，最大 **2160×3840**；API 最大 **50 MiB**（Movies 类别 2 MiB）。自定义缩略图要求频道已验证；每日限额因频道/地区而异。`[S6][S7]`
- **字幕**：`captions.insert`，媒体需带时间轴；`snippet.videoId/language/name`（name ≤150 UTF-8 bytes）；最大 20 MiB；scope 为 `youtube.force-ssl` 或 `youtubepartner`。官方 Shorts 要求页未把字幕列为分类条件。`[S9]`
- **隐私/受众**：`privacyStatus` 是发布选择；`selfDeclaredMadeForKids` 是法律性受众声明（COPPA 等），不能由编辑推断。`[S3][S10]`
- **合成媒体/付费推广**：`containsSyntheticMedia` 仅在真实 A/S 内容时如实设为 true；`hasPaidProductPlacement` 自 **2026-11-16** 起不再默认 false，无付费植入必须显式写 false。`[S4]`

## 6. 编辑侧变换（仅在本叶范围）

官方建议避免直接加黑边；但为了把 16:9 变成 9:16，必须做编辑侧变换。**已是 9:16 且 ≤180 秒时不要重编码**，直接 remux/上传即可。

```bash
# 只读断言：方形/竖屏且 ≤180 秒（假设 SAR 1:1）
ffprobe -v error -select_streams v:0 \
  -show_entries stream=width,height -show_entries format=duration \
  -of json INPUT |
jq -e '(.streams[0].width / .streams[0].height) <= 1
       and (.format.duration|tonumber) <= 180'
```

```bash
# 16:9 -> 9:16 中心裁剪；视频重编码，音频可 copy（源为 AAC-LC/48k/stereo 时）
ffmpeg -i INPUT \
  -vf "crop=608:1080:(iw-608)/2:0,scale=1080:1920:flags=lanczos,setsar=1" \
  -c:v libx264 -profile:v high -pix_fmt yuv420p -crf 18 \
  -c:a copy -movflags +faststart -t 180 OUT.mp4
```

```bash
# 保留全幅的 contain/pad（会加黑边，官方不推荐；仅作备选）
-vf "scale=1080:1920:force_original_aspect_ratio=decrease,\
pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1"
```

- 方形：`crop=1080:1080:(iw-1080)/2:(ih-1080)/2,scale=1080:1080`。
- 源超 180 秒：加 `-t 180`；输出后用上面的 `ffprobe` 复核，避免容器取整超过 180。
- 裁剪可能切掉片尾署名/水印；若许可证要求 attribution，裁剪不是删除权利信息的手段。`[rights caveat]`
- 样本 `1920x1080` 必须裁成 608×1080 再放大；这会损失两侧画面，需人工确认构图/权利。

## 7. 五目标映射与编辑不可供给项

CONTRACT 的五目标：`youtube | vimeo | pornhub | tiktok | x`。本叶只填 **youtube**；其余四目标不可套用 YouTube 的 180 秒/9:16 规则，需各自叶子。

| 目标 | 本叶覆盖 |
|---|---|
| youtube | Shorts 9:16/1:1、≤180s、API 字段、封面、字幕、权利边界 |
| vimeo / pornhub / tiktok / x | 未覆盖；由对应叶子提供 |

**编辑可以供给**：容器/视频/音频流、裁剪/缩放/补边、裁剪时长、封面图、字幕文件、metadata JSON、privacy 选择。

**编辑不能供给**：出镜人/未成年人/场地/品牌授权与 consent；`selfDeclaredMadeForKids` 受众声明；版权/许可/Content ID 清除；`status.license` 的权利真实性；账号验证与 OAuth 授权；`containsSyntheticMedia`、`hasPaidProductPlacement` 的真实性；隐私/发布授权；平台 moderation/claim 结果；封面图片本身的权利。`[documented / rights]`

## 8. 官方来源（均于 2026-12-09 直接读取）

- **[S1]** https://support.google.com/youtube/answer/15424877 — “Eligibility for three-minute Shorts”；“Third-party claimed content for Short that is over one minute”；“What music can I use?”
- **[S2]** https://support.google.com/youtube/answer/12779649 — “Upload Shorts”（≤3 分钟、square/vertical、版权警告）
- **[S3]** https://developers.google.com/youtube/data/reference/rest/v3/videos/insert — “HTTP request”；“Query parameters”；“Quota impact”；“Authorization scopes”
- **[S4]** https://developers.google.com/youtube/data/revision_history — 2026-11-02（取消未验证项目 private 限制）、2026-11-03（Shorts 自定义封面）、2026-11-16（paid placement 不再默认 false）
- **[S5]** https://developers.google.com/youtube/data/guides/using_resumable_upload_protocol — Steps 1–4
- **[S6]** https://developers.google.com/youtube/data/reference/rest/v3/thumbnails — `shortsAspectRatio`；9:16 中心裁剪、2160×3840
- **[S7]** https://support.google.com/youtube/answer/72431 — “Add a custom Short thumbnail”（已验证账号、9:16、50 MB 桌面）
- **[S8]** https://support.google.com/youtube/answer/10059070 — Shorts 创建页注明最大 1080p
- **[S9]** https://developers.google.com/youtube/data/reference/rest/v3/captions/insert — 时间轴、20 MiB、scope
- **[S10]** https://support.google.com/youtube/answer/9528076 — “made for kids” 法律声明

## 9. 矛盾、版本与未测项

- **1080p 上限冲突**：app 创建页写 Shorts 最大 1080p；Studio 上传页与 `videos.insert` 页未复述分辨率上限。4K 竖屏经 API 上传是否被当作 Shorts，**未文档化、未实测**；不要承诺。
- **未验证 API 项目 private 限制**：2020-07-28 旧政策要求 audit 后才公开；**2026-11-02 已反转**，当前 `videos.insert` 文档称未验证项目不再限制 private。audit 现在主要用于超过默认配额（100 次 `videos.insert`/天等）。旧第三方文章仍可能写“必须 audit”，以当前 revision history 为准。`[S3][S4]`
- **3 分钟日期分层**：标准频道 2024-10-15；Official Artist Channels 2025-12-08；更早上传保持长视频。`[S1]`
- **隐私默认**：API 说省略 `privacyStatus` 默认 public；账号设置（如 13–17 岁）可默认 private。两者可同时成立，不能只看 API 默认。`[S3]`
- **精确边界**：官方未说明 60.000/180.000 秒整的归属；文件时长与 `contentDetails.duration` 还可能有 ±1 秒差异。`[unknown]`
- **Shorts 上传 tips 写 “vertical”**，但 3 分钟资格页与上传页明确 **square or vertical**；方形可用。`[S1][S2]`
- **API 无 `isShort`、无完整 claim 状态**；`contentDetails.licensedContent` 只表示 partner 许可内容，不等于 claim 清单。`[unavailable]`
- **未执行**：OAuth、真实上传、发布、表单提交、CAPTCHA 绕过、Studio UI 点击、Kimi WebBridge/agent-browser/ADB 上传。UI 成功条件只能由父级用真实平台结果验证。
- **回退顺序**（如 API 不足）：官方 API → Kimi WebBridge 本地 HTTP CLI → agent-browser CLI → Andypip/ADB。UI 入口：`https://studio.youtube.com/` → `CREATE` → `Upload videos` → 选文件 → 详情/受众/可见性 → 发布；控件需实测发现，成功条件是 Studio Content 中出现该视频且处理完成/可见，Google 登录/2FA/CAPTCHA 必须由人完成，不得绕过。
