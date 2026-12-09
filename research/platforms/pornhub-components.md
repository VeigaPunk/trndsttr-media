# Pornhub 上传器元数据组件（只读侦察）

范围：标题、分类、标签、Pornstar/Performers 标签、缩略图、可见性、排期、URL 上传。仅官方帮助中心与官方 Playbook PDF；未登录、未上传、未提交表单；无显式内容示例。

证据标签：`documented`｜`environment_observed`｜`empirically_tested`（本次 0 项）｜`unavailable`。取证日 2026-12-09。

取证方式（environment_observed）：PDF `http=200 type=application/pdf size=7809265`，42 页，`ver 2.7`，`CreationDate 2025-08-15`，`sha256=5b143e5486d1ae0f48b9833ea4675e2b9d1b943360782fd4a90093353e27d14e`。帮助中心 HTML 对 curl 返回 301/403（前置防护），正文改由公开 Zendesk Help Center JSON API 读取：`http=200`，246 篇，含 `updated_at`。上传入口 `https://www.pornhub.com/upload` 未登录返回 `301 location: /login?redirect=…`。

## 1. 字段矩阵

| 字段 | 语义与上限 | 编辑/生命周期 | 来源·置信度 |
|---|---|---|---|
| 标题 Title | 搜索/点击核心字段。**65 字符**（P1 §2.2 p12；H8 §Video Titles）vs **100 字符**（H2 §正文，2026-12-06）。可设标题语言并加翻译（P1 Quick Plays p37；H1 §Translating titles）。 | Video Manager → Edit → Settings 可改标题/描述（H1 §Changing the title）。 | 冲突，UI 未测 → 中 |
| 分类 Categories | 相关且准确。**4 个**（H3 §正文 2026-12-08；H8）vs **8 个**（H1 §Categories 2026-12-07；P1 §2.3 p13、Appendix p35）。60FPS/HD/已标 pornstar 自动追加分类；VR 必须选 Virtual Reality 才出现 VR 设置。 | 未见“上传后改分类”的官方步骤；按不可变处理。 | 冲突，疑与 Model/Content Partner 分区有关［INFERENCE］→ 中 |
| 标签 Tags | 动作/体位/场景/物件/属性关键词。**最少 2、最多 16**（H5 §How Many Tags Are Allowed?）；分类名自动成为标签；按分类生成建议标签且可删；提交后**不可编辑**，错误只能邮件 support；建议英文（H5 §FAQ；H4；P1 §2.4 p14）。 | 提交即冻结。 | 高 |
| Pornstar Tags | **最多 4 个**站内 pornstar 名；输入即自动补全；不要重复写入 tags（H4 §Pornstar Tags；H8；P1 §2.5 p15）。 | 未记载独立编辑入口。 | 高 |
| Performers（Who is in this video?） | **最多 7 个** Collaborator/Co-Performer（H12 §正文）。Co-Performer 需 ID+Release Form；Collaborator 需已接受协作请求并带蓝标；未完成验证不得发布（H11 Step 2–3；H12）。 | 上传时添加；审核阶段校验。 | 高 |
| 缩略图 Thumbnail | 自动缩略图（P1 Appendix p35：取自 16 个时间点，可 Regenerate）或自定义。自定义**必须 640×360px**；文字/Logo/水印 ≤1/3；2022-05 起禁边框；禁播放按钮/箭头/“top video”等诱导元素；画面动作必须在视频中出现；promo shot 与拼贴允许；视频与缩略图**分开审核**，上传时提交的缩略图可能在上线后 24–48h 才通过；违规可撤销权限（H7 §Rules and tips；H6；P1 §2.7 p17）。 | Video Manager → Thumbnail 可换/重生成。 | 高 |
| 可见性 Visibility | **Public**（免费）/ **Unlisted**（仅直链）/ **Private**（仅好友）。Public 与 Unlisted 均计入 Tiers 变现资格（H1 §Choose your Video Visibility Setting；H24；H10）。 | Video Manager 的 “public” 下拉可切 Private（H10）。 | 高 |
| Shorties | 竖屏 **9:16**；审核通过并获观看后可自动进入；上传时可开 **“Publish to Shorties Only”**（H14 §How to Post；P1 §1.6 p9；H15 §Aspect Ratio）。 | 上传时开关。 | 高 |
| Premium/Viewshare | 勾选 **“Premium Viewshare Scene”** 将全长 HD 场景放入付费墙；另需高潮结尾、无黑边、合集有主题、音频清晰（H16；H13 §To be eligible for Pornhub Premium）。 | 上传时勾选。 | 高 |
| 排期 Schedule | “When will this be published” → **Schedule Date**，可选日期/时间/时区；不得早于 **12h**、不得晚于上传后 **3 个月**；Tiers 以实际上传日期计季度，不能把本季度上传排到下季度（H1 §Scheduling video posts；H9；P1 §2.8 p18）。 | 上传时设定；发布前可改？未记载。 | 高 |
| 分发 Network | 上传时可选 **Pornhub Network** 同步 YouPorn/Redtube（P1 §2.1 p11；H1）；另有自动导出到网络站，可在 Core Settings → Account Details → Export Options 关闭（H17）。Tiers 只作用于 Pornhub（H18）。 | 账户级开关。 | 中（opt-in 与自动导出并存） |
| 其他元数据 | 视频/口播语言、翻译；**Sponsored content** 声明；reaction 内容需填被 reaction 的 **Pornhub URL（仅限 Pornhub）**；描述可改；水印仅 logo/URL，置上/下、左/中/右；**AI 标题建议**需 opt-in，可改可弃（H1；H19；H20）。 | 标题/描述随时；水印烧录在文件内。 | 高 |
| 字幕 Captions | 未见创作者上传字幕/CC 文件的官方入口；站内 CC/Described Video 为官方策展集合（H22）→ `unavailable`。 | — | 高（缺席证据） |

## 2. 原生生命周期（无公开 API）

1. 入口 `https://www.pornhub.com/upload`；未登录 301 → `/login`（observed）。仅 verified Model / Content Partner 可发布（H11 Step 1）；无 API key、scope、endpoint 文档。
2. 选择文件或拖放；官方下限 **11MB**，上限 **10GB**（H1 §Video Specs）vs **50GB**（H13 §Basic Video Specs）。
3. 填元数据 → **Submit for Review**（P1 Quick Plays p37）。
4. 审核：title/tags 先过 **banned word list**，命中词不可提交或转人工；再做 CSAM/非自愿内容扫描与人工复核；合规内容通常 **24h 内发布**；音频无法被理解会被拒（H11 Step 3）。
5. 转码 **24–48h**，先 SD 后 HD；缩略图就绪后通知选取（H1 §How long does it take；H6）。
6. 编辑/删除：标题/描述随时；tags 不可改；缩略图/隐私在 Video Manager；删除用 trash 图标（H1；H5；H10；H23）。
7. **无公开上传 API**：246 篇帮助文章无 API/feed/XML 文档；`api.pornhub.com` 根路径返回 `Not Found`（observed）。不得据此推断或探测私有上传端点。

## 3. 文档冲突

| 项 | A | B | 处理 |
|---|---|---|---|
| 标题上限 | 65（P1；H8） | 100（H2，2026-12-06） | UI 未观测；自动化取 65，提交前读计数器 |
| 分类上限 | 4（H3、H8） | 8（H1、P1） | 按 4 保守，运行时读 UI |
| 文件上限 | 10GB（H1、P1） | 50GB（H13） | 归 ingest lane；探测用 >11MB 夹具 |
| Action Tags | 系统自动（P1 §2.6 p16；H4） | 转码后可手动标（H1 §Action Tags） | 视为“自动+可补充”，待 UI 验证 |
| 分发 | 上传时 opt-in（P1） | 默认自动导出，可 opt-out（H17） | 按 opt-out 处理 |
| URL 上传 | Playbook 称有该选项（P1 §2.1 p11） | 帮助中心只写本地文件/拖放 | 见 §4 |

## 4. 未观测 / 不可用

- **URL 上传**：仅 P1 §2.1 p11 一句 “You also have the option to upload via URL.”；无协议、格式、大小、超时、回调、鉴权说明；帮助中心无专文；上传器登录门禁 → `unavailable`。不得推断其 endpoint。
- 上传器实际计数器、分类真实上限、可见性完整枚举、video type 枚举、语言/翻译数量：未登录不可见，`unavailable`。
- 缩略图格式与字节上限：官方只给 640×360px。
- 上传 API scopes、rate limit、硬性配额：无官方文档；只有 Tiers 活跃度规则（如每 6 个月至少 1 条合格视频）。
- 登录、2FA/CAPTCHA：人工边界；不绕过。

## 5. trndsttr 结论

- 原生写能力只有浏览器上传器，**无公开 API** → CLI 原生 lane `defer`；浏览器自动化 `optional`。
- 采用链：官方 API（无）→ Kimi WebBridge（已登录真实浏览器）→ agent-browser → Andypip/ADB；只操作官方上传页，不逆向私有端点。
- 成功条件：页面出现 “uploaded successfully” 通知 **且** Video Manager 出现该视频及审核状态；不以 HTTP 200 或表单打开为成功。
- 编辑器侧只需 640×360 缩略图裁切与字符串约束；视频不因元数据重编码（平台转码）。
- 不做客户端补丁或字段伪造；4/8、65/100 冲突在运行时读 UI，不硬编码猜测。

## 6. 来源（2026-12-09 实取）

分区（environment_observed，取自帮助中心 section）：H2/H3/H4/H6/H8/H13 = Content Partner Program；H1/H5/H7/H9/H12 = Model Program；H10 = Members F.A.Q；H11 = Trust & Safety。

- **P1** Playbook PDF：https://bs.phncdn.com/misc/Pornhub_Playbook_2025_1.pdf （`ver 2.7`，42 页；§1.6 p9、§2.1 p11、§2.2 p12、§2.3 p13、§2.4 p14、§2.5 p15、§2.6 p16、§2.7 p17、§2.8 p18、Appendix p35、Quick Plays p37）
- **H1** How To Upload Videos（2026-12-07）：https://help.pornhub.com/hc/en-us/articles/4419870696083-How-To-Upload-Videos
- **H2** Video Titles（2026-12-06）：https://help.pornhub.com/hc/en-us/articles/4419855545619-Video-Titles
- **H3** Video Categories（2026-12-08）：https://help.pornhub.com/hc/en-us/articles/4419866204819-Video-Categories
- **H4** Video Tags（2026-11-20）：https://help.pornhub.com/hc/en-us/articles/4419860542483-Video-Tags
- **H5** Adding Tags to Your Videos（2026-11-22）：https://help.pornhub.com/hc/en-us/articles/54901851883283-Adding-Tags-to-Your-Videos
- **H6** Video Thumbnails（2026-12-06）：https://help.pornhub.com/hc/en-us/articles/4419853116691-Video-Thumbnails
- **H7** How to Add a Custom Thumbnail（2026-12-06）：https://help.pornhub.com/hc/en-us/articles/4419860087955-How-to-Add-a-Custom-Thumbnail
- **H8** How to Format Videos（2026-11-28）：https://help.pornhub.com/hc/en-us/articles/4419863257747-How-to-Format-Videos
- **H9** Batch Uploads and Scheduled Releases（2026-10-29）：https://help.pornhub.com/hc/en-us/articles/26163716355731-Can-I-Do-Batch-Uploads-and-Scheduled-Releases
- **H10** Change privacy settings（2026-11-14）：https://help.pornhub.com/hc/en-us/articles/4419883865875-How-do-I-change-the-privacy-settings-on-my-video
- **H11** Verification, Upload, and Content Moderation（2026-12-07）：https://help.pornhub.com/hc/en-us/articles/34927506861843-Verification-Upload-and-Content-Moderation-Process
- **H12** How do I tag a Collaborator?（2026-10-03）：https://help.pornhub.com/hc/en-us/articles/32742657804563-How-do-I-tag-a-Collaborator
- **H13** Video Specs（2026-12-09）：https://help.pornhub.com/hc/en-us/articles/4419859542419-Video-Specs
- **H14** What are Shorties?（2026-12-08）：https://help.pornhub.com/hc/en-us/articles/19695173119251-What-are-Shorties
- **H15** Uploading Videos（Aspect Ratio）：https://help.pornhub.com/hc/en-us/articles/4419882240915-Uploading-Videos
- **H16** Upload full length scenes to Premium：https://help.pornhub.com/hc/en-us/articles/4419871753107-How-do-I-upload-full-length-scenes-to-Premium
- **H17** Auto-Exports（2026-12-09）：https://help.pornhub.com/hc/en-us/articles/4419852644627-Make-More-Money-in-the-Model-Program-with-Auto-Exports
- **H18** Tiers scope（2026-10-23）：https://help.pornhub.com/hc/en-us/articles/26560658171539-Will-Tiers-Only-Affect-Pornhub
- **H19** AI Generated Video Titles（2026-12-07）：https://help.pornhub.com/hc/en-us/articles/55074344243091-AI-Generated-Video-Titles
- **H20** Video watermark（2026-11-17）：https://help.pornhub.com/hc/en-us/articles/4419860032531-Video-watermark
- **H22** Accessibility（2026-12-09）：https://help.pornhub.com/hc/en-us/articles/4419869864211-Accessibility
- **H23** Delete a video（2026-10-02）：https://help.pornhub.com/hc/en-us/articles/4419883930899-How-do-I-delete-a-video
- **H24** How do I watch a private video?（2026-12-08）：https://help.pornhub.com/hc/en-us/articles/4419871999251-How-do-I-watch-a-private-video
- **O1** 上传入口：`curl -D - https://www.pornhub.com/upload` → `HTTP/2 301 location: /login?redirect=…`
- **O2** 帮助中心 API：`https://help.pornhub.com/api/v2/help_center/en-us/articles.json?per_page=100` → 200，`count=246`

## 7. 剩余未知

1. 上传器实际计数（65/100、4/8）与错误提示；2. URL 上传是否仍在 2026 UI、接受何种源；3. 缩略图格式/字节上限；4. 分类/标签提交后是否可改（官方仅明确 tags 不可改）；5. Private 视频是否参与变现；6. 语言列表与翻译条数；7. video type/channel 枚举；8. 上传频率硬限制（官方只有建议值）；9. Pornstar Tags 与 Performers 是否已在 UI 合并。
