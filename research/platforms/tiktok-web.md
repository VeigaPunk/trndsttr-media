# TikTok Studio 网页上传（TikTok Web Upload）官方能力侦察

范围：TikTok Studio 网页版的官方上传字段、限制与生命周期。只读侦察，访问日期 2026-12-09；未登录、未点击上传、未提交表单、未发布内容。证据标签：documented（官方页面陈述）/ environment_observed（本机 HTTP 读取）/ empirically_tested（未做上传，故无）/ unavailable（官方未提供或未能读取）。

## 1. 官方入口与门槛

- 官方入口（documented）：`https://www.tiktok.com/tiktokstudio`。Newsroom 2024-05-24 明确“visiting www.tiktok.com/tiktokstudio on a desktop web browser”；Help Center 的 TikTok Studio 条目同样把 web 版指向该地址。
- 上传路由（environment_observed）：`GET https://www.tiktok.com/tiktokstudio/upload` 返回 HTTP 200、219,668 bytes、`<title>TikTok Studio</title>`；页面是未登录 SPA，不能据此证明可上传。
- 年龄（documented）：TikTok Studio 部分功能要求至少 18 岁（韩国 19 岁）；Newsroom 亦称 18+。个人号与商业号均可用（Help Center：available for both Personal and Business Accounts）。
- 登录复用 TikTok 账号；TikTok 与 TikTok Studio 的设置部分共享。

## 2. 上传容器/视频规格与编辑器边界

Help Center「Creator tools and TikTok Studio」的 **Upload** 节（documented）：
- 文件格式：MP4 或 WebM
- 分辨率：720x1280 或更高
- 时长：最长 30 分钟
- 大小：小于 10 GB
- 网页支持整段上传；Help Center「Making a post」明确 web 上传整段视频，网页不能改片长，要改长度须在 App 上传（documented）。

矛盾（未决）：Creator Academy 文章「Reaching your content goals with TikTok Studio Web」（Last updated: Aug 18, 2026）称网页可上传最长 **60 分钟**、1080p/2K/4K、最大 **30 GB**。与 Help Center 的 30 分钟/<10 GB 不一致，可能按账号/地区/版本分批。集成时不要硬编码，须以实际上传控件的报错为准；两套限制都满足的输入（如 1080p、141.568s、~124 MB 样本）无需转码，直接上传即可（documented + 输入来自既有 host observation，未上传）。

## 3. 上传页字段语义

- **Caption（描述/文案）**：上传页有 Caption 字段，hashtag 直接写在同框（documented）。官方 Help Center 不公布网页字数上限；Content Posting API 文档的上限为 **2200 UTF-16 runes**（documented，属 API 契约而非网页 UI 实测，网页计数以控件为准）。
- **Auto captions（自动字幕）**：TikTok Studio 的 Create 功能列出“Auto captions: Add and edit captions for your posts”（documented）；Accessibility 帮助说明上传视频会自动生成字幕、可在发布时选择视频语言、发布后点字幕再“Edit captions”修改（documented，App 语境）。网页 Studio 是否同一入口，页面未写明（unknown）。
- **Cover（封面）**：网页 Upload 提供“Cover: Select a cover image”（documented）；Creator Academy 明确“Upload your own cover or select a frame from a video as the cover”（documented）。App 路径为选帧、拖动、Save（documented）；网页自定义封面上传的按钮文案未在帮助中给出具体名称。
- **Schedule（定时）**：Creator Academy（2026-08-18）称“schedule your posts up to 30 days in advance”（documented）；TikTok for Business 的 Video Scheduler 公告（2021）称 **15 分钟到 10 天**，且桌面定时需 Business Account（documented）。两者冲突；以账号实际日期选择器为准。共同点：定时后不能改视频、caption、定时时间，只能删除重传（documented）。
- **Disclosure（商业内容披露）**：官方要求推广品牌/产品/服务时开启商业内容披露；选项为 **Your brand** 与 **Branded content**，后者可 tag Brand partnership（默认授权 60 天）；标签分别为 Promotional content / Paid partnership（documented）。未披露可能失去 For You 分发，有 24 小时响应窗口；正确披露不影响推荐（documented）。帮助给出的开启路径是 App 的“Content disclosure and ads”，网页 TikTok Studio 的对应控件名称/位置未在官方页写明（unknown）。
- **AI-generated content（AI 内容）**：创作者可加 creator label“creator labeled as AI-generated”；TikTok 也可能基于 TikTok 特效或 C2PA Content Credentials 自动加“AI-generated”标签，自动标签不可移除（documented）。官方给出的开启路径是 App 的“More options → AI-generated content”，**网页 Studio 的对应开关未记载**（unknown）。显著 AI 修改或写实合成内容必须标注；禁止伪造权威来源、未授权真人（尤其未成年人）形象等（documented）。
- **Privacy（谁可观看）**：网页字段为“Who can watch this video”（documented）。新帖会继承上一条帖子的隐私设置（官方例：上一条为 Only you，下一条自动 Only you），发布前必须逐条检查（documented）。公开视频才显示在 Posts 标签，私密视频在锁形入口（documented）。
- **Comments（评论）**：上传页有“Allow comments”开关（documented）；账号级可选 Everyone（公开号）/Followers（私密号）/Friends，另有垃圾、关键词、全部评论过滤与 Creator Care Mode（documented，App 路径）。
- **Duet / Stitch**：网页字段为“Allow others to: Duet, Stitch, create stickers with your videos, and/or add your videos to their Stories”（documented）。账号必须公开才能被他人 Duet/Stitch；账号级可选 Everyone / Friends / Only you，且账号级关闭后单条帖子不能强行开启（documented）。单条帖子与账号级“reuse of content”均可控制（documented）。
- **其它**：可选“Run a copyright check”（网页，documented）；草稿；>1k 粉丝可批量上传最多 30 条；>10k 粉丝可建播放列表；网页支持 60 分钟长视频（Creator Academy，与 Help Center 冲突）。

## 4. 编辑限制与生命周期

- 网页选择文件 → 填写 Caption/Cover/Who can watch/Allow others/Allow comments/版权检查 → Post 或 Schedule（documented）。
- 定时帖锁定：不能改视频、caption、时间；删除后重传（documented，Business 公告）。
- 发布后：TikTok Studio 的 Posts 可调整隐私、删除、看数据（documented）；帮助未记载网页可改已发布帖的 caption/cover（unknown，勿承诺）。
- 网页不能修剪片长（documented）；App 编辑会话上限：单帖 35 个素材、8 个 overlay、1 条音轨（documented，属 App 编辑器，不适用于网页“整段上传”路径）。
- 删除帖子有最长 30 天保留/ Recently deleted 恢复期（documented）。

## 5. 集成与风险

- 官方未提供 TikTok Studio 网页的公开上传 API；Content Posting API 是独立产品，需开发者应用与审核，本项未验证（unavailable）。不得推断私有上传端点。
- 回退顺序遵守 lane 契约：官方 API → Kimi WebBridge 本地 HTTP CLI → agent-browser CLI → Andypip/ADB。UI 路径只写官方入口，成功条件必须是平台侧出现已发布/已定时状态，不能以 HTTP 200 或打开表单代替。
- 机器人防护（environment_observed）：连续 GET 后，`support.tiktok.com` 文章返回 35,639 bytes 的 `pumbaa-rule` 挑战页；同一内容经只读文本抽取可读。自动化抓取不稳定，浏览器路径需使用真实已登录会话，遇 CAPTCHA 即停，不绕过。
- 人工认证边界：登录、验证码、手机确认均需真人；不得在 recon 中上传。

## 6. 核心官方来源（3 组）

1. Help Center：`https://support.tiktok.com/en/using-tiktok/creating-videos/creator-tools-on-tiktok`（Upload 节：格式/分辨率/30 分钟/10 GB、Caption、Cover、Who can watch、Allow others、Allow comments、版权检查）；`https://support.tiktok.com/en/using-tiktok/creating-videos/tiktok-studio`（What is TikTok Studio / Features：Auto captions、18+、共享隐私）；`https://support.tiktok.com/en/using-tiktok/creating-videos/making-a-post`（Web browser 节：整段上传、隐私继承）；`.../duets-settings`、`.../stitch-settings`、`.../ai-generated-content`；评论：`https://support.tiktok.com/en/account-and-privacy/account-privacy-settings/manage-comments`；封面：`https://support.tiktok.com/en/using-tiktok/creating-videos/editing-posting-and-deleting`（Adding a video cover）。
2. Creator Academy：`https://www.tiktok.com/creator-academy/article/tool-web-creation-intro`（Managing your content / Editing your videos：60 分钟、30 GB、30 天定时、自定义封面、批量上传）。
3. TikTok for Business / Ads Help：`https://ads.tiktok.com/business/en/blog/introducing-video-scheduler-now-you-can-plan-tiktoks-in-advance`（15 分钟–10 天、定时后不可编辑）；`https://ads.tiktok.com/help/article/about-the-content-disclosure-setting-for-creators` 与 `https://ads.tiktok.com/help/article/how-to-turn-on-the-commercial-content-disclosure-setting-in-tiktok`（Your brand / Branded content、60 天授权、24 小时窗口）。

## 7. 未决与未测

- 30 分钟/<10 GB 与 60 分钟/30 GB 的账号实际边界。
- 定时 10 天与 30 天的账号/地区/版本适用性；桌面定时是否仍限 Business/10k 粉丝。
- 网页 Caption 实际字符计数、网页 AI 内容披露与自定义封面按钮的确切文案/位置。
- 发布后 caption/cover 是否可经网页编辑；官方未记载。
- 未做任何上传或定时，故无 empirically_tested 结论；上传成功与否、审核/限流未验证。
