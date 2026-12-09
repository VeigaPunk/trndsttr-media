# 五平台官方指南：自动播放、封面、字幕/章节安全区与画幅

访问日期：**2026-12-09**。只读官方帮助与开发者文档、公开 ZIP 资产；未登录、未提交表单、未上传、未调用写接口。`documented`＝官方声明；`environment_observed`＝本次读取公开资产；`empirically_tested`＝无；`unavailable`＝未找到官方能力。

## 一、平台结论（`[硬]` 硬性，`[软]` 建议，`[广告]` 仅广告）

- **YouTube**：16:9 为标准，播放器自适应 9:16/方形；官方要求勿把黑边/填充烤进视频；16:9 推荐 1920×1080 `[软]`。Autoplay 下一视频对多数成人默认开，13–17 默认关；音频默认未在该页声明；嵌入 `autoplay=1`，Chrome 仅保证 muted autoplay。封面可选自动建议；自定义需验证频道，桌面 50MB，推荐 3840×2160、最小宽 640、16:9；Shorts 9:16；竖屏用 16:9 封面会被自动 4:5 替换 `[硬+软]`。章节必须 0:00 起、≥3 条、升序、每章≥10s `[硬]`；字幕 SRT/SBV/VTT；有机内容无安全区，广告仅 1080×1920 红区图。

- **Vimeo**：编辑器支持 16:9/9:16/1:1 `[软]`。`autoplay` 默认 `false`；`background=1` 自动播放+循环+静音，需 Creator+ `[硬]`；浏览器禁止未静音自动播放；动态缩略图默认静音 `[硬]`。封面自动选帧，可自定义，建议与视频同尺寸；支持 JPG/PNG/GIF/BMP/TIFF，80% 像素 alpha>250；API 用 `time` 秒取帧、`active:true`。章节≤80、标题≤50 字、每秒≤1 章、仅桌面显示 `[硬]`；字幕 SRT/VTT、UTF-8；无有机安全区。

- **TikTok**：广告文档推荐 9:16（≥540×960）`[广告/软]`；API 允许 360–4096px、23–60fps、4GB、10min `[硬]`；有机创作者 3/5/10min 分档。有机 autoplay 音频默认未文档化；广告创意要求 sound-on `[广告]`。封面用 `video_cover_timestamp_ms`，缺省/无效取首帧；照片用 `photo_cover_index`，≤1080p/20MB/35 张 `[硬]`。自动字幕；未发现章节字段；广告安全区模板 540×960、640×640、960×540，随 1–4 行文案变化 `[广告]`；有机安全区未档。

- **X**：API 推荐 1280×720/720×1280/720×720；宽高比 1:3–3:1；尺寸 32×32–1280×1024 `[硬]`；Media Studio 最大 1920×1080 横屏、720×720 方形。时间线原生视频/GIF 自动播放；音频默认未文档化；广告 Immersive 明确 sound-on `[广告]`。封面在 Media Studio 选帧/自定义，须与视频同比例；API v2 媒体上传文档无缩略图字段；广告缩略图 PNG/JPEG≤5MB。字幕 SRT≤1MB；时间戳≤50 且仅 iOS 可点；无章节/有机安全区。

- **Pornhub**：上传规格 16:9、1920×1080 推荐 `[硬/建议混用]`；官方又建议竖屏 9:16 用于 Shorties/手机 `[软]`；11MB–10GB、AVI/WMV/MP4/MPG/MOV、30–60fps、1500–8000kbps `[硬]`。Autoplay 未找到官方文档 `[unavailable]`。封面自动生成可选/Regenerate；自定义 640×360，文字/Logo≤1/3，无边框，缩略图动作须在视频中出现 `[硬]`。无创作者字幕/章节上传文档 `[unavailable]`；无安全区。

**硬性/建议拆分**：真正硬性的是上列章节三条件、封面验证与 50MB、Vimeo 80 章/50 字/1 章每秒、TikTok API 与照片限制、X 比例/尺寸/字幕 1MB、Pornhub 文件与 640×360 封面。16:9/9:16/1080p、sound-on、安全区多为建议或广告专用，不应写成交付硬拒绝。

## 二、五目标交付映射与编辑边界

| 平台 | 本子题原生交付物 | 编辑不能供 |
|---|---|---|
| YouTube | 16:9/9:16 视频；JPG/PNG 封面；SRT/VTT；章节=描述时间戳 | 频道验证、Made for Kids 受众（仅 Studio；API 未开放）、权利、付费披露、审核 |
| Vimeo | 原比例视频；JPG/PNG 封面；SRT/VTT；章节 | 套餐/权限、隐私、同意、权利、审核 |
| TikTok | MP4/MOV；`video_cover_timestamp_ms`；自动字幕 | `privacy_level`、brand/AIGC 开关、商业音乐权利、客户端审核、同意 |
| X | MP4/MOV；Media Studio 封面；SRT | Premium 资格、隐私/下载、年龄限制、权利、审核 |
| Pornhub | MP4 H264；640×360 封面 | 表演者 ID/同意/释放协议、权利、Public/Unlisted、审核；无字幕上传 |

编辑器可生成容器/编码/画幅/封面帧/字幕文件/元数据 JSON；**不能生成**同意、受众声明、权利链、账号验证、隐私与品牌披露、平台审核结果。

## 三、矛盾、版本与缺口

- **X 时长三套**：帮助页非 Premium 140s，API 文档默认 20min；Premium 帮助页 4h，API 6h；Media Studio 约 3h/8GB，帮助页 4h/16GB。
- **Vimeo 竖屏缩略图**：循环缩略图竖版槽位是 **2:3（1080×1620）**，编辑器肖像却是 **9:16**，不可混用。
- **YouTube 封面**：帮助页 50MB，API 为 50MiB；`Movies` 类别仅 2MiB；日限额/验证资格随地区与频道历史变化。
- **TikTok**：9:16 仅广告文档明确；有机规格未给数值；API 10min 与创作者 3/5/10min 分档不同；安全区模板名 540×960，实际 PNG 为 750×1334（`environment_observed`）。
- **Pornhub**：上传规格写 16:9，官方又建议 9:16 竖屏/Shorties，二者是场景差异不是统一硬限。
- **缺口**：Pornhub autoplay/字幕、TikTok 有机 autoplay 默认、X 有机音频默认、YouTube 嵌入未静音 autoplay 均无官方保证；有机安全区无官方像素值，广告安全区模板也不能外推到有机。

## 四、精确字段/命令（文档语法，未执行）

```bash
# 封面帧；scale 仅示例
ffmpeg -ss 3.5 -i in.mp4 -frames:v 1 -vf "scale=1280:-2" -q:v 2 cover.jpg

# YouTube：OAuth youtube.upload 等；50 MiB；image/jpeg|png|octet-stream
POST https://youtube.googleapis.com/upload/youtube/v3/thumbnails/set?videoId=VIDEO_ID

# Vimeo API 3.4；scope upload/edit
POST https://api.vimeo.com/videos/{video_id}/pictures
{"time":"3.5","active":true}

# TikTok；scope video.publish；6 req/min；未审客户端仅私有
POST https://open.tiktokapis.com/v2/post/publish/video/init/
{"post_info":{"privacy_level":"SELF_ONLY","video_cover_timestamp_ms":3500,
"brand_content_toggle":false,"brand_organic_toggle":false,"is_aigc":false}}

# X；scope media；SRT only，<=1 MB
POST /2/media/subtitles
{"id":"MEDIA_ID","media_category":"TweetVideo","subtitles":{"display_name":"zh"}}
```

Pornhub 无公开上传 API，只有官方网页/Studio 上传；禁止猜测私有端点。

## 五、官方来源（均于 2026-12-09 读取）

**YouTube**
- https://support.google.com/youtube/answer/6375112 §How your video will display
- https://support.google.com/youtube/answer/72431 §Image size & resolution
- https://support.google.com/youtube/answer/9884579 §To add your own video chapters
- https://support.google.com/youtube/answer/6327615 §Autoplay on your computer
- https://support.google.com/youtube/answer/9527654 §Set your video's audience

**Vimeo**
- https://help.vimeo.com/hc/en-us/articles/12426260232977-About-Player-Parameters §`autoplay`/`background`/`chapters`
- https://help.vimeo.com/hc/en-us/articles/29677068222737-Troubleshooting-Autoplay-restrictions §Safari/Chrome/iOS
- https://help.vimeo.com/hc/en-us/articles/12426488754449-How-do-I-change-my-video-s-aspect-ratio §editor ratios
- https://help.vimeo.com/hc/en-us/articles/12426231245585-How-to-use-chapters §What to know
- https://help.vimeo.com/hc/en-us/articles/12426471350289-How-to-change-the-thumbnail-image-for-my-video §Uploading recommendations
- https://help.vimeo.com/hc/en-us/articles/21956884955537-How-to-add-captions-or-subtitles-to-my-video §existing file
- https://developer.vimeo.com/api/upload/thumbnails §Creating a thumbnail

**TikTok**
- https://ads.tiktok.com/resources/help/article/tiktok-auction-in-feed-ads §Safe Zone
- https://developers.tiktok.com/docs/en/content-posting-api-reference-direct-post §Body
- https://developers.tiktok.com/docs/en/content-posting-api-media-transfer-guide §Video restrictions
- https://developers.tiktok.com/docs/en/content-posting-api-reference-photo-post §Source Info Object
- https://support.tiktok.com/en/using-tiktok/creating-videos/accessibility §Auto-generated captions

**X**
- https://help.x.com/en/using-x/x-videos §Watching videos / Closed captions
- https://docs.x.com/x-api/media/quickstart/best-practices §Video specifications and recommendations
- https://help.x.com/en/using-x/media-studio-faqs §Library upload specifications / thumbnails
- https://docs.x.com/x-api/media/create-media-subtitles §request body
- https://help.x.com/en/business-and-advertising/creative-ad-specifications §Immersive Video Ads

**Pornhub**
- https://help.pornhub.com/hc/en-us/articles/4419870696083-How-To-Upload-Videos §Video Specs / Verifying All Performers
- https://help.pornhub.com/hc/en-us/articles/4419860087955-How-to-Add-a-Custom-Thumbnail §Rules and tips
- https://help.pornhub.com/hc/en-us/articles/4419853116691-Video-Thumbnails §Rules
- https://help.pornhub.com/hc/en-us/articles/4419882240915-Uploading-Videos §Aspect Ratio
