# Vimeo 组件族核对：标题/简介/缩略图/文本轨/章节/分类/隐私/替换版本/Embed（2026-12-09）

**证据图例**：`documented`=官方文档明确；`environment_observed`=本波 2026-12-09 抓取的官方页面/HTTP 外壳；`empirically_tested`=无；`unavailable`=未直读或未实测。范围：只读官方源，未调用 `api.vimeo.com`、未上传、未提交表单；无 MCP/委派/安装。

**裁决**：`adopt` 官方 REST。组件均有原生端点，不需要浏览器补丁或转码；UI 仅 fallback（Vimeo Library → 视频 Settings，登录/2FA/CAPTCHA 为人工边界），本会话未操作。

## 0. 版本、头与 scope
- API 3.4.9（参考页 `version`）；`Accept: application/vnd.vimeo.*+json;version=3.4`；Base `https://api.vimeo.com`；`Authorization: bearer {token}`。
- 媒体类型：`application/vnd.vimeo.video+json`、`...picture+json`、`...video.texttrack+json`、`...video.chapter+json`、`...video.version+json`、`...preset+json`、`...category+json`。
- scope：pictures POST `upload`、PATCH/DELETE `edit`；texttracks POST `upload`、PATCH `edit`、DELETE `delete`；chapters POST `upload`、PATCH `edit`、DELETE `delete`；categories PUT `edit`；privacy domains/users `edit`；preset apply/remove `edit`、preset delete `delete`；versions POST 参考未列 scope（指南要求 bearer），PATCH/DELETE `edit`。

## 1. 标题/简介与字段限制（`documented`）
`PATCH /videos/{video_id}`（`#edit_video`）：

| 字段 | 限制/语义 |
|---|---|
| `name` | ≤128 字符；初始 POST 省略时默认 `Untitled`（pull 用源文件名） |
| `description` | ≤5000 字符 |
| `password` | ≤32 字符；`privacy.view=password` 时必须同时提供 |
| `tags` | ≤20/视频（帮助中心 “Tag your videos”；API 标签端点本次未核对） |
| `locale` | 取 `/languages?filter=texttracks` |
| `content_rating` | 取 `/contentratings` |
| `license` | `by`/`by-nc`/`by-nc-nd`/`by-nc-sa`/`by-nd`/`by-sa`/`cc0` |

同一 `name`/`description` 也可在初始 `POST /me/videos` body 设置；限制以 PATCH 参考为准。

## 2. 缩略图（pictures，`documented`）
1. `GET /videos/{video_id}?fields=metadata.connections.pictures.uri`。
2. 自定义图：`POST {pictures_uri}`（仅 `Authorization`+`Accept`，空 body）→ 201；响应 `link` 即上传 URL（picture 的 `link` “仅创建时出现”）。
3. `PUT {link}` body=图片二进制；`Content-Type: image/jpeg` 或 `image/png`；无需 `Authorization`；200 OK。
4. `PATCH {picture_uri}` `{"active":true}`（scope `edit`）设为默认缩略图。
抽帧替代：`POST /videos/{video_id}/pictures` body `{"time":300,"active":true}`（秒偏移），跳过 PUT。
其他：`GET /videos/{id}/pictures?sizes=1280x720`；DELETE；响应含 `active`、`base_link`、`type`=`caution|custom|default`、`sizes[]`（含 `link_with_play_button`）、`uri`。`POST` 限 100 次/小时/用户；读取需 team 权限。
格式：API 指南只写 JPEG/PNG；帮助中心 UI 列 JPG/JPEG/GIF（不支持动画 GIF）/BMP/TIFF/PNG；建议上传与视频完全同尺寸，且 ≥80% 像素 alpha>250（Google 视频索引）。**未文档化**最大字节/最小尺寸（`unavailable`）。

## 3. 文本轨（WebVTT，`documented`）
类型：`subtitles`、`captions`、`descriptions`、`metadata`，枚举还含 `chapters`；播放器不支持 descriptions/metadata。
- `POST /videos/{video_id}/texttracks`（scope `upload`；限 100/h）body `{type,language,name,active?}` → 201；响应 `link`。
- `PUT {link}` body=完整 WebVTT 文本；官方表只列 `Accept`（Content-Type 未规定）→ 200。
- `PATCH {texttrack_uri}` `{"active":true}`（scope `edit`）；同一语言仅一条 active（参考写作“每语言+每类型”）。
- `language` 取 `/languages?filter=texttracks`；错误：2112 类型、2235 语言、2205 body、400 Invalid Caption File、403 link 过期/错误、405 方法。
- 冲突：指南称 `name` 可选，参考 POST 把 `name`/`language`/`type` 标 required；指南称 API 不能上传可用章节，参考枚举仍接受 `chapters`；UI 还接受 SRT，API 指南只写 WebVTT。
- **未文档化**：`name` 长度、文件大小、PUT 的 Content-Type。

## 4. 章节（`documented`）
- `POST /videos/{video_id}/chapters`（scope `upload`，201）body `{title,timecode,active_thumbnail_uri?,thumbnail_uris?}`；`timecode` 为距视频开头的秒数；`PATCH/DELETE /chapters/{chapter_id}`（`edit`/`delete`）。
- 帮助中心：每视频 ≤80 章、标题 ≤50 字符、最多 1 章/秒；仅 Vimeo 播放器/嵌入/showcase 生效，第三方发布站无章节；替换成更短视频会删掉新时长之外的章节/时间戳。
- 章节缩略图：`POST /videos/{id}/chapters/{chapter_id}/pictures` 空 body → upload link，或 `{"timecode":140}` 自动抽帧；未保存章节用 `/chapters/temporary/pictures`；`PATCH .../{uid}` `{"active":true}`；DELETE 同时删两类缩略图。
- 文本轨 `type=chapters` 与独立 chapters API 是两套资源；前者不能产生可用章节（指南），后者可创建（参考）。

## 5. 分类（`documented`）
- `GET /categories`（`sort=name|last_video_featured_time`，分页）。
- `PUT /videos/{video_id}/categories`（scope `edit`，201；operationId `suggest_video_category`）：描述示例 `[{"category":"Tech"},{"category":"Music"}]`，但同一参考把 `category` 参数描述为“names array”——两种形状冲突，执行前必须实测。
- 帮助中心：每视频最多 2 个分类 + 每分类 1 个子分类；分类页由 Vimeo 策展，不保证出现；部分地区不可用。标签 ≤20。

## 6. 隐私（`documented`）
- `privacy.view`：`anybody`(Public)、`unlisted`、`password`、`disable`(Embed only)、`nobody`(Private)、`team`(Company only)、`contacts`/`users`（deprecated）。
- `privacy.embed`：`private`/`public`/`whitelist`；`embed_domains` 全量覆盖、`embed_domains_add`/`_delete` 增量，均要求 whitelist；另 `GET/PUT/DELETE /videos/{id}/privacy/domains[/{domain}]`（`edit`）。
- `password` ≤32；`privacy.download`（Free 不可用）、`privacy.add`、`privacy.comments`=`anybody|contacts|nobody`、`hide_from_vimeo`（unlisted 链接仅 owner）、`review_page.active`。
- `unlisted` 链接含 privacy hash，嵌入/分享必须保留；帮助中心：unlisted/password/embed only 需付费计划，public/private 全计划；`team` 仅 Enterprise。
- 指定用户访问 unlisted：`GET/PUT /videos/{id}/privacy/users`、`PUT/DELETE .../users/{user_id}`（`edit`）。

## 7. 替换/版本（`documented`）
- 指南 `#replacing-a-source-file`：`POST /videos/{video_id}/versions`（bearer）body `{file_name?,upload:{status:"in_progress",size,approach}}`；`tus` → `upload.upload_link` 续传；`post` → `upload.form`；`pull` → `upload.link` 一步完成。201；保留 URL、全部设置、缩略图；版本号递增（V5→V6）。
- 参考 `#create_video_version`：body `file_name`、`upload.approach`(post/pull/tus)、`upload.link`(pull，≥24h)、`upload.redirect_url`(post)、`upload.size`；限 30 次/分、300 次/时。`DELETE /versions/{version_id}?revert=true`（删除进行中的替换并修复播放态）；`PATCH` `{is_current?,description?}`；`GET .../versions/{version_id}/picture`。
- 冲突：指南要求 `upload.status`，参考未列；参考 `upload.size` 为 string，视频上传处为 number；版本替换未单列 300 GB/24 h 上限（源上传限制见上传指南）。
- 帮助中心：restore 旧版本会新建一个版本，旧评论保留；替换后版本号递增。

## 8. Embed / presets（`documented`）
- 每视频 `PATCH /videos/{id}` 可写约 40 个 `embed.*`：`airplay`、`audio_tracks`、`buttons.{embed,fullscreen,hd,like,scaling,share,watchlater}`、`cards.*`、`cc_track_menu`、`chapters`、`chromecast`、`closed_captions`、`color`、`context_menu`、`end_screen.type`=`empty|loop|share|thumbnail`、`logos.{vimeo,custom.*}`、`play_button.position`=`auto|bottom|center`、`playbar`、`quality_selector`、`sentiment_widgets.*`、`skipping_forward`、`title.{name,owner,portrait}`=`hide|show|user`、`transcript`、`volume`。
- 预设：`POST /users/{id}/presets`（200）body `name`、`apply_to_all`、`embed.*`（另含 `embed.colors.color_one..four`；`embed.speed`、`outro=nothing` 只在 PATCH 出现）；`GET/PATCH/DELETE /users/{id}/presets[/{preset_id}]`；应用到视频 `PUT /videos/{id}/presets/{preset_id}`（`edit`，204），`DELETE` 移除，`GET` 查询是否应用；`GET /users/{id}/presets/{preset_id}/videos` 列出已应用视频；自定义 logo `POST /users/{id}/customlogos`，供 `embed.logos.custom.id`。
- 冲突：同一个 `end_screen.type` 在视频（4 值）与 preset（11 值：beginning/custom/email/image/link/loop/nothing/share/text/threevideos/videos）两处枚举不同；preset 独有的 colors/speed/outro 未出现在视频 PATCH 列表；preset POST 与 PATCH 字段集也不完全一致。

## 9. 编辑器侧原生转换
无需重编码：本地生成 UTF-8 WebVTT；缩略图用视频同尺寸 JPEG/PNG，或直接交给 `time` 服务端抽帧；章节时间码由脚本算；分类/隐私/preset 纯元数据。不要把章节/字幕烧进画面来“模拟”原生能力。素材的标题、封面、字幕文本与权利仍需人审。

## 10. Fallback 与未测
官方 API → Kimi WebBridge 本地 HTTP CLI → agent-browser CLI → Andypip/ADB。本组件族只有官方 API 是一等路径；UI 入口为 Vimeo Library → 视频 Settings（Thumbnail、Languages、Interactive→Chapters、Categories、Appearance/Embed），成功条件为 API `GET` 或设置页可见；登录/2FA/CAPTCHA 人工边界。本会话未执行任何 UI/API 写操作。
`unavailable`：缩略图指南直读（Cloudflare challenge，HTTP 200 / 20432 bytes 空壳）、任何实账号 POST/PUT/PATCH、计划差异与 Free 限制、错误码实测。
未决：缩略图字节/尺寸上限；文本轨 name/文件大小/Content-Type；版本 `upload.status` 与 `upload.size` 类型；分类 body 形状；chapters POST 的 title/timecode 是否必填（参考未标 required）；preset/视频枚举漂移的权威值。

## 来源（2026-12-09 核对）
**主源（3）**
1. https://developer.vimeo.com/api/reference/videos — `#edit_video`（128/5000/32、privacy/embed）、`#create_video_thumbnail`、`#edit_video_thumbnail`、`#create_text_track`、`#edit_text_track`、`#create_chapter`、`#create_chapter_thumbnail_or_upload_link`、`#set_chapter_thumbnail_active`、`#create_video_version`、`#edit_video_version`、`#add_video_privacy_domain`、`#add_video_privacy_users`
2. https://developer.vimeo.com/api/upload/texttracks — “Uploading a text track”（Steps 1–4）、“Changing the name or active status”、“Handling errors”
3. https://developer.vimeo.com/api/upload/videos#replacing-a-source-file — “Replacing the source file…”（tus/post/pull）

**补充（同官方域/官方仓库）**
4. https://developer.vimeo.com/api/reference/embed-presets — `#create_embed_presets`、`#edit_embed_preset`、`#add_video_embed_preset`
5. https://developer.vimeo.com/api/reference/categories — `#suggest_video_category`
6. https://developer.vimeo.com/api/upload/thumbnails — “Uploading a thumbnail to a video” Steps 1–4、“Returning the thumbnails of a specific size only”（直读被 Cloudflare 拦截；步骤与官方 OpenAPI、检索索引原文交叉核对）
7. https://github.com/vimeo/openapi/blob/master/api.yaml — `/me/pictures` POST：“Send the binary data ... to the location ... from the link field”
8. https://help.vimeo.com/hc/en-us/articles/12426231245585-How-to-use-chapters — “What to know before using chapters”
9. https://help.vimeo.com/hc/en-us/articles/12426157049105-Categories-and-tags — “Overview of categories”“Tag your videos”
10. https://help.vimeo.com/hc/en-us/articles/12426199699985-About-video-privacy-settings — “Overview of privacy settings”
11. https://help.vimeo.com/hc/en-us/articles/12426471350289-How-to-change-the-thumbnail-image-for-my-video — “Uploading recommendations for custom thumbnails”
12. https://help.vimeo.com/hc/en-us/articles/12426058338961-How-to-manage-video-versions-and-access-history — “To replace your video file”“To restore a previous version”
13. https://help.vimeo.com/hc/en-us/articles/12426259745937-How-to-customize-the-embedded-player — “Player settings”
