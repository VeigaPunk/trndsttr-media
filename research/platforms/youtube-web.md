# YouTube Studio 上传 UI 官方帮助映射（访问 2026-12-09）

范围：Studio Web 上传向导。仅 HTTP GET 官方帮助；未打开/点击上传对话框，未上传、未提交表单、未读凭据。除注明外均 `documented`；本 lane 无 `environment_observed` UI 观察、无 `empirically_tested`。编码见 youtube-ingest.txt，API 见 youtube-api.txt。trndsttr：UI 仅作 API 不可用时的 fallback，判 `optional`；DOM 非稳定契约，不推测私有 endpoint。

## 1. 入口/四步

https://studio.youtube.com/ → **CREATE → Upload videos** → 选文件（一次 ≤15 个，逐个 **Edit**）→ **Details → Video elements → Checks → Visibility** → **SAVE/PUBLISH**（57407 “Upload videos in YouTube Studio”）。

关闭上传窗而未完成 Visibility → 视频以 **private** 保存到 Content 页；Upload≠Publish；成功须平台侧：Content 出现该视频、可见性/定时符合、watch page 至少 SD 可播；打开表单或 HTTP 200 不算。人工边界：登录、2FA、手机验证（用于 >15 分钟视频）、CAPTCHA、频道权限；未触发。回退链：官方 API → Kimi WebBridge → agent-browser → Andypip/ADB；后三者是 UI 自动化，不是官方 API，也不保证成功。

## 2. Details

- 标题 100 字符、描述 5,000；invalid characters 未列举；可 **REUSE DETAILS**。57407 “Details”。
- 缩略图：自定义上传需账号已验证；也可 Get suggestions / Ask Studio 生成；建议 3840×2160、16:9、JPG/PNG、最小宽 640px；桌面 ≤50MB；有日限但未给数值；重复违规可停用 30 天。72431 “Custom thumbnail best practices”“Custom thumbnail limits”。
- Audience：COPPA 要求必须声明 made for kids 或 not；可频道级或视频级，视频级覆盖频道级；YouTube 可 ML 覆盖，申诉每视频一次；MFK 禁评论、片尾、信息卡、通知铃、个性化广告。9527654 “Set your video's audience”“What happens when your content is set as made for kids”。
- 其余：播放列表、年龄限制、语言/caption certification、altered/synthetic content 披露、license/distribution、category、comments；YPP 另有 Monetization / Ad suitability。57407。

## 3. Video elements

- 字幕：上传中或之后 Studio → Subtitles；ADD LANGUAGE → ADD → Upload file（With timing / Without timing）／Auto-sync／Type manually；支持 SRT/SBV/VTT/SCC 等（全表见 2734698）；自动字幕仅默认语言。2734796 “Create subtitles & captions”。
- 片尾：≥25 秒，最后 5–20 秒，16:9 最多 4 元素；MFK 不可用；外链需 YPP。6388789 “Add an end screen”。
- 信息卡：每视频 ≤5，video/playlist/channel/link；外链需 YPP；MFK 不可用。6140493 “Add cards to a video”。

## 4. Checks

- 57407 “Checks”：版权检查；发现问题可移除被 claim 片段或 dispute；后台运行；可先发布后修；**“Copyright check results aren’t final.”**
- Likeness detection：后台扫已登记创作者被篡改/AI 人脸；不限制可见性，违规可后续移除。
- YPP/开广告：ad suitability 问卷后进 Checks（7687980 “How to rate your videos”第 4 步）；**“Videos can’t be monetized with ads until system checks are complete.”**（7561938）。
- 状态：**Checking** = 系统检查仍在运行，建议等完成再 public；Notice 分 informational/partial/complete，dash = 无限制（17011221 “Understand notice icons”）。
- 官方未列举 Checks 页全部状态字符串/按钮条件；“Checks complete”等标 `unavailable`，不可当契约。

## 5. Visibility 与定时

- Private：仅你/指定人，可邮件分享，无评论；Unlisted：有链接即可看，不进频道/搜索（除非加入公开播放列表）；Public：搜索/推荐/频道/feed。13–17 默认 private，18+ 默认 public；Public 可设 Premiere（157177 “About privacy settings”）。
- Schedule：日期/时间/时区；发布前 private；可改时间或立即 Public；strike 惩罚期不发布并转 private，需重排；watch page 日期按 PST（1270709 “Schedule a video to publish later”）。
- 发布门槛：**SD 处理完成**（57407 “Visibility”）。

## 6. 处理状态

- 上传后先低清处理、尽快可播；HD/4K 随后数小时；4K 30fps、60 分钟官方示例最长约 4 小时；watch page Settings→Quality 查高清档（71674 “About processing time”）。
- 默认 15 分钟，验证账号可更长；最大 256GB 或 12 小时取小；一次 ≤15 个文件（71673 “Maximum upload size”；57407）。
- 链：上传→低清/SD→可发布；Checks 并行→Checking→结果；Visibility→private/unlisted/public/scheduled；Notices→informational/partial/complete/dash。
- UI 本身不要求转码（[INFERENCE]；容器/码流判定见 youtube-ingest.txt）；仅不合规才转；缩略图/字幕是独立资源。

## 7. 矛盾、缺口与自动化边界

1. 9527654 仍写 “Basic info tab → Audience”，57407 当前四步写 **Details**；以 57407 为准，字段仍是 Audience。
2. 9527654 称 audience 工具提供给第三方/API 是 “in the near future”；版本滞后，未验证。
3. 若 catalog 沿用 2MB 缩略图上限，与当前桌面 50MB 不符；官方页无 2MB。
4. Checks 允许发布 vs 建议等完成：权限与建议之别，非矛盾。
5. 频道日上传数存在但 57407 不给数值（链接 9890437）；不要臆造。
6. Studio 文案可能本地化/实验（inference）；官方无 DOM selector、disabled 条件、完整状态枚举；未点击，均 `unavailable`。自动化必须实测发现控件，不能硬编码。
7. 未测：上传、发布、定时、缩略图/字幕上传、MFK、YPP ad suitability、Checks 结果、登录/2FA/CAPTCHA；无 `empirically_tested`。

## 8. 官方来源

主源（3）：

1. https://support.google.com/youtube/answer/57407 — “Upload videos in YouTube Studio”“Details”“Video elements”“Checks”“Visibility”。
2. https://support.google.com/youtube/answer/9527654 — “Set your video's audience”“Set your audience during upload”。
3. https://support.google.com/youtube/answer/1270709 — “Schedule a video to publish later”“Edit scheduled publication time”。

字段级补充（同一官方域名）：

- https://support.google.com/youtube/answer/157177 — “About privacy settings”。
- https://support.google.com/youtube/answer/72431 — “Custom thumbnail best practices”“Custom thumbnail limits”。
- https://support.google.com/youtube/answer/2734796 — “Create subtitles & captions”；https://support.google.com/youtube/answer/2734698 — “Supported subtitle and closed caption files”。
- https://support.google.com/youtube/answer/71674 — “About processing time”；https://support.google.com/youtube/answer/71673 — “Maximum upload size”。
- https://support.google.com/youtube/answer/17011221 — “Understand notice icons”。
- https://support.google.com/youtube/answer/6388789 — “Add an end screen”；https://support.google.com/youtube/answer/6140493 — “Add cards to a video”。
- https://support.google.com/youtube/answer/7687980 — “How to rate your videos”；https://support.google.com/youtube/answer/7561938 — “Understand ad monetization Notice icons”。

帮助页无 revision，访问 2026-12-09。以上为只读 leaf 报告；父级负责整合与最终验证。
