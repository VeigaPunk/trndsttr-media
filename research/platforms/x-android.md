# X 视频上传侦察（访问日 2026-12-09）

**结论与裁决**：X 有公开原生 API，Trndsttr verdict 为 **`adopt`**（API 原生路径）；ADB 分享仅 **`optional`** 的 UI 兜底，不是 API。X 是五目标 `youtube|vimeo|pornhub|tiktok|x` 中的 `x`，本报告只覆盖 X。

## 1. 官方原生 API（documented）

**Auth**：OAuth 2.0 user token，scope `media`（替代已弃用别名 `media.write`，旧 token 仍有效）；OAuth 1.0a user context 也可。App-only bearer 不能上传。

1. `POST https://api.x.com/2/media/upload/initialize`  
   Body：`{"media_category":"tweet_video","media_type":"video/mp4","total_bytes":123967673}`  
   → `data.id`、`expires_after_secs`；`total_bytes` 上限 `17179869184`。类别必须用 `tweet_video`，误用 `dm_video` 等会在发帖阶段失败。

2. `POST /2/media/upload/{id}/append`  
   Body：`{"media":"<base64>","segment_index":0}`；JSON 每段 ≤4 MB（base64 膨胀），multipart 原始字节 ≤8 MB；最多 10,000 段，可按 `segment_index` 重试。

3. `POST /2/media/upload/{id}/finalize`  
   → `data.processing_info.state`、`check_after_secs`。

4. `GET /2/media/upload?media_id={id}`（`command=STATUS` 可省）  
   轮询至 `succeeded`；`failed` 不可用；会话过期需重新 initialize。

5. 可选元数据/无障碍：`POST /2/media/metadata`  
   `{"id":"...","metadata":{"alt_text":{"text":"..."},"allow_download_status":{"allow_download":false}}}`；`alt_text.text` ≤1000 字符。  
   字幕：先以 `media_category:"subtitles"`、`media_type:"text/srt"` 走同一分块流程，再 `POST /2/media/subtitles`：  
   `{"id":"<video id>","media_category":"TweetVideo","subtitles":{"id":"<srt id>","language_code":"ZH","display_name":"中文"}}`；SRT ≤1 MB。该页未给完整端到端示例。注意上传枚举是小写 `tweet_video`，字幕关联枚举却是 PascalCase `TweetVideo`，官方 schema 自身不一致。

6. 发帖：`POST /2/tweets`  
   `{"text":"...","media":{"media_ids":["<id>"]}}`；1 条 Post 最多 20 图 / 1 GIF / 1 视频；可用 `media.description`、`preview_media_id`、`made_with_ai`、`paid_partnership`、`reply_settings`。媒体端点表无公开 delete；删帖用 `DELETE /2/tweets/{id}`。

**配额/计费**（per user）：initialize/append/finalize 各 1,875/15min；status 1,000/15min；metadata 500/15min。2026-12-09 文档已改为 pay-per-use、无订阅：Post Create `$0.015`/request（含 URL `$0.200`）、Media Metadata `$0.005`；上传三步未单列价格，不能断言免费。

**CLI**：`xurl media upload --media-type video/mp4 --category tweet_video path.mp4`；`xurl media status --wait MEDIA_ID`。官方 `xdevplatform/xurl`，MIT，当前 v1.3.4：https://github.com/xdevplatform/xurl 。本机未安装 `xurl`（environment_observed），未执行。其独有能力是原生分块上传、异步转码状态、平台侧字幕关联和发帖；FFmpeg/local shell 只能产出文件，不能替代。

## 2. 限制、矛盾与样本

**API 文档**（OpenAPI `info.version: 2.175`）：
- 默认账号 Post 视频 20 分钟 / 512 MB；Premium/verified 6 小时 / 16 GB；DM 视频默认 140 秒 / 512 MB（Premium 10 分钟 / 1 GB）。
- H.264 High、yuv420p、progressive、closed GOP、AAC-LC mono/stereo；30/60 fps；推荐 1280x720 / 720x1280 / 720x720，订阅者可 1080p。Advanced 又写尺寸 `32x32–1280x1024`，与同页 1080p 推荐矛盾；推荐最低 5,000 kbps 与表内 2048K 也不一致。
- **上传成功 ≠ 可发帖**：`POST /2/tweets` 按发帖账号重新校验，超限 403 `This user is not allowed to post a video longer than N minutes.`

**Help Center**（2026-11-20 / 11-19 更新）：
- 非 Premium 140 秒 / 512 MB；Premium 4 小时 1080p / 16 GB（web/iOS），**Android 仅 10 分钟**。与 API 的 20 分钟 / 6 小时冲突，且 entitlement 口径不同（verified vs 付费订阅）。
- 分辨率 32x32–1920x1200（及 1200x1900）、比例 1:2.39–2.39:1、最高 40 fps / 25 Mbps；与 API 的 1:3–3:1、60 fps 冲突。

**样本 ffprobe（environment_observed，只读）**：141.568 s，123,967,673 B，1920x1080，30 fps，H.264 High / yuv420p，AAC-LC 48 kHz stereo，视频 6.87 Mbps。
- 512 MB、25 Mbps、30 fps、yuv420p ✓；progressive / closed GOP 未验证。
- 141.568 s：按 API 20 min ✓；按 Help 140 s ✗（超 1.568 s）。
- 1920x1080：按 Help 上限 ✓；按 API Advanced 1280x1024 ✗；按 1080p Premium 推荐 ✓。

因此 API 路径不应无据重编码；若要覆盖非 Premium/Android 的 140 s 保守路径，先 `media plan ... --clip 0:140`（或 `0:139` 留余量）再渲染。是否必须裁剪取决于账号 tier，本轮未实测。

## 3. Android 官方帮助与 ADB

官方入口：https://help.x.com/en/using-x/x-videos 的 “To record a video for a post → Android” 和 “To upload and post a video via the web”。Android UI（控件需经验观察）：Post → 相机/媒体库 → 选视频 → Trim → Post。Help 的 “four ways” 只把 Import 写给 iPhone/iPad，Android 段又说可 take/upload，同页矛盾。

ADB 仅 UI fallback；**environment_observed**：`emulator-5590` 在线，`com.twitter.android` 未安装 → 当前 `unavailable`。命令骨架未执行：

```bash
adb -s emulator-5590 push clip.mp4 /sdcard/Movies/clip.mp4
adb -s emulator-5590 shell am start -a android.intent.action.SEND -t video/mp4 \
  --eu android.intent.extra.STREAM content://media/external/video/media/<id>
```

用 `content://` 而非 `file://`（Android 7+ 可能 `FileUriExposedException`）；`<id>` 需 MediaStore 已索引，获取未实测。成功条件：X composer 显示视频缩略图，且人工点 Post 后平台出现帖子；分享表打开或 HTTP 200 都不算成功。不得写入 `platform.api`，不得依赖 X Android 内部未公开上传端点。

## 4. 五目标映射与编辑边界

X catalog 建议：`accepted_containers:["mp4"]`（文档另接受 webm/ts/mov）；`video_codecs:["h264"]`；`audio_codecs:["aac"]`；`max_bytes:536870912`（默认；Premium `17179869184`）；`max_duration_seconds:1200`（API 默认；Help 140 冲突，Android Premium 600）；`metadata.description_max_chars:280`（Premium 例外）；`api.documented:true`；`default_frame:"landscape"`；profiles 用 1280x720 / 720x1280 / 720x720（1080p 仅 Premium）。

编辑/渲染不能提供：出镜者同意、音乐/影片权利、受众声明（X 只有账号级 protected；`reply_settings` / `for_super_followers_only` 不是公开/私密开关，`nullcast` 不应拿来当隐私）、paid partnership / AI 生成 / 敏感内容 / 下载许可的真实声明、字幕与 alt text 的准确性、封面选择、OAuth consent。`media render` 只能解决容器/编码/尺寸/时长。

**来源**：
1. https://docs.x.com/x-api/media/introduction （Size and duration limits；Creation）
2. https://docs.x.com/x-api/media/quickstart/best-practices （Video specifications；Posting errors）
3. https://help.x.com/en/using-x/x-videos （Android；web upload；resolution FAQ）  
工具：https://github.com/xdevplatform/xurl （MIT，v1.3.4）

**未测**：任何真实 initialize/append/finalize/发帖；`xurl` 未安装；ADB 未向 X 分享；X Android 包未安装。以上均不得写成 `empirically_tested`。本报告为只读侦察，父级整合并验证；未声明 wave 已通过。
