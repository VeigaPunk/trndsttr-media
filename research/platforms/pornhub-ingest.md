# Pornhub 上传规格与账号/内容门槛（accessed 2026-12-09）

## 结论
- **仅 Web 上传，无公开上传 API 文档**；硬约束集中在账号验证、共同表演者同意，以及 Model 路径的 **10GB/11MB**。大量“规格”是推荐值，不是拒收条件。
- 官方第一方文档自相矛盾：**10GB vs 50GB**、**1080p vs “720p 1920x1080”**、**24h vs 72h 审核**、**Tiers 7min vs 15/10min**。入库时不要把推荐值写成硬拒绝。
- 本机样本满足容器/大小/分辨率/帧率/画幅，但 2.36min 不足以进首页推荐或 Tiers 计数。

## 1. 账号与内容前置条件（documented）
| 项 | 要求 |
|---|---|
| 上传主体 | 必须是 **Verified Uploader / Content Partner / Model** 之一；仅验证账号可上传视频/照片。 |
| Model | 18+；政府照片 ID 正反面（护照例外）；活体人脸扫描 + 生物识别同意；申请审核 **48h**（注册页）/ **72h**（Model Agreement）；**14 天**内完成；每人最多 **3 个 Model 账号**；电子签名须与法定全名一致且仅英文字母。 |
| Co-Performer | 发布前强制 **ID + 签署 Release**；4 种方式：Photo+ID、Livescan ID+Face、eSignature Link、ID+Release Package；可被审计；缺文档→停号/延迟付款/删视频；**2026-05-01 起手工 consent 每 2 年续期**（eSignature/Collaborator 除外；已发布视频不受影响）。 |
| Content Partner | 公司/持有人验证 + KYC（注册证、存续证明/公司摘录、税务、账单/ID、域名所有权）+ 内容抽样审计 + **2257** 记录；耗时数周。 |
| 内容规则 | 权利/授权链；每位出镜者 consent+release；18+ 证明；2257 记录；无相关性犯罪定罪；禁止 CSAM/NCC/revenge/blackmail/fraud/misleading/gambling；Community Guidelines（**2026-12 更新**）覆盖实拍/模拟/动画/AI，禁止 deepfake/未经同意 likeness、乱伦 role-play、未成年暗示；Reaction 仅限 Pornhub 源且单条；赞助需声明；Compilation 须全片段自有且账号持有人出镜；禁止重复上传；上传内容可用于训练。 |
| 审核 | 自动扫描 + 人工；发布“typically within 24 hours” vs 博客“within 72 hours”；未过审不发布。 |
| 地区/受众 | 注册可能受限：**Virginia、Mississippi、Utah、Louisiana、Arkansas**；18+ 声明。 |

## 2. 技术规格（documented）
| 项目 | 文档值 | 性质 |
|---|---|---|
| 容器 | **AVI, WMV, MP4, MPG, MOV** | 接受 |
| 视频 codec | **H.264 / H.265** “preferable” | 偏好，非排他白名单 |
| 最大文件 | **10GB**（Model help；Playbook 2025；2017 CPG）<br>**50GB**（CP “Video Specs”，2026-11-03 编辑） | **冲突**；Model 路径按 10GB |
| 最小文件 | **11MB**（仅 Model help） | Model 路径下限 |
| 时长 | **无最大**；首页推荐≥5min，10+min 更优；Tiers **7+min** 才计数；**5+min/6 个月**保持 monetized；Playbook 称 Straight 15min / Gay 10min | 无硬上限；阈值冲突 |
| 分辨率 | **1080p 推荐**；**2160p 最优**；CP help 写 “720p 1920x1080” | 推荐值；无最小/最大硬限 |
| 帧率 | **30–60 FPS optimal** | 推荐 |
| 码率 | **min 1500 kb/s**；**8000 kb/s 推荐**；VR **12000 kb/s** | 下限/推荐 |
| 画幅 | **16:9**；Shorties **9:16** | 标准/竖屏入口 |
| 音频 | 无 codec/bitrate/channel/loudness 规格；仅“good quality, in sync” | **缺口** |
| 字幕 | 无文档 | **缺口/unavailable** |
| VR | 180/360 equirectangular；2D/3D；Over-Under/Side-By-Side LR/RL；2160p(1080/eye) 推荐；4K/eye 最优；12Mb/s | documented |
| Shorties | Beta；9:16 竖屏；正常上传或 Shorties-only；审核/观看后自动进入；无时长/分辨率规格 | documented，beta |
| 缩略图 | **640x360**；2022-05 起禁边框；文字/logo/水印≤1/3；须为视频帧或片场照 | documented |
| 元数据 | 标题 **65 字符**；分类 **4**（Format 文/2017 CPG）vs **8**（Upload 文/Playbook 2025）；标签 **16**；Pornstar **4**；视频简介字符上限未文档化 | 冲突/缺口 |

## 3. 上传生命周期与 API
- **公开上传 API：未发现第一方文档** → `api.documented: false`；禁止猜测私有端点。Content Partner 内部工具不在公开文档内，不采用。
- 本地只读观察（curl HEAD，2026-12-09）：`https://www.pornhub.com/upload` → **301** `/login?redirect=…`；`/user/verification` → **302** `/partners/models`；`/upload_video` → **404**。`environment_observed`，非 API。
- UI 流程：登录 → 上传按钮 → 拖拽/选择/URL → 元数据 + 共同表演者 + 可见性（Public/Unlisted）+ Premium Viewshare 勾选 + Shorties-only + Pornhub Network 多站 + 赞助/Reaction/ToS → 提交 → 审核 → Video Manager 管理/删除/排序。
- 回退链：官方 API（无）→ Kimi WebBridge → agent-browser → Andypip/ADB；入口 `https://www.pornhub.com/upload`；人工边界 = 登录/2FA/ID+人脸/CAPTCHA；成功条件 = Video Manager 显示 approved/published，**不是 HTTP 200**。未实测。

## 4. 本机样本对照（environment_observed）
`ffprobe` 实测：MP4，H.264 High yuv420p，1920x1080，30fps，AAC-LC 48kHz stereo，141.568s，123,967,673 B，7.005 Mb/s。
对照：容器/大小(118.22MiB)/分辨率/帧率/16:9 合规；码率低于 8Mb/s 推荐；**2.36min < 5min 首页门槛、< 7min Tiers 计数**。音频/字幕无官方规格可判。**未上传**。

## 5. `platforms/pornhub.json` 建议
```json
"accepted_containers": ["avi","wmv","mp4","mpg","mov"],
"video_codecs": ["h264","h265"],
"audio_codecs": [],
"max_bytes": null,
"max_duration_seconds": null,
"metadata": {"title_max_chars": 65, "description_max_chars": null, "tags_max_chars": null},
"profiles": {"landscape": {"width":1920,"height":1080}, "portrait": {"width":1080,"height":1920}, "square": null},
"api": {"documented": false, "docs_url": null}
```
说明：`max_bytes` 因 10GB/50GB 冲突置 null；Model 路径保守执行 **10,000,000,000**（10GB 十进制；二进制歧义未文档化）。`square` 无官方 1:1 入口。`audio_codecs: []` 表示未知，不可推断 AAC 为必需。

## 6. 五目标映射与编辑边界
五目标为 **youtube / vimeo / pornhub / tiktok / x**（`CONTRACT.md`）；本项仅 Pornhub。编辑只能提供容器/codec/分辨率/fps/码率/画幅/大小/时长/缩略图/文本；**不能提供**：实名与活体认证、共同表演者 ID+Release、2257 记录、权利/授权链、18+/司法辖区/受众声明、账号类型/付费/税务、平台审核结果。

## 7. 来源（均 2026-12-09 访问）
1. `https://help.pornhub.com/hc/en-us/articles/4419870696083-How-To-Upload-Videos` — “Video Specs → Basic Video Specs”（10GB/11MB/1080p/H.264-H.265）；“How to upload videos”。
2. `https://bs.phncdn.com/misc/Pornhub_Playbook_2025_1.pdf` — §1.6 “Technical Specifications” p.9；Appendix “Video Specification / Virtual Reality Video Specifications” p.35；PDF 创建 2025-08-15。
3. `https://help.pornhub.com/hc/en-us/articles/34927506861843-Verification-Upload-and-Content-Moderation-Process` — Step 1–3；“typically published within 24 hours”。
4. `https://www.pornhub.com/information#terms` — Last Modified **2025-11-19**；“Rules Applicable to All Content and Uploaders”；“Obligation to comply … 18 U.S.C. §2257”。
5. `https://help.pornhub.com/hc/en-us/articles/4419859542419-Video-Specs` — “Basic Video Specs”（**50GB**；“720p 1920x1080”），属 Content Partner 分类，2026-11-03 编辑（矛盾源）。
6. `https://help.pornhub.com/hc/en-us/articles/4419900587155-Community-Guidelines` — “Updated: December 2026”；“Prohibited Content”。
7. `https://help.pornhub.com/hc/en-us/articles/50829156876691-Renewing-Co-Performer-Consent` — “As of May 1st, 2026”；2 年续期。
8. `https://help.pornhub.com/hc/en-us/articles/26163687990547-How-Do-I-Remain-Active-in-the-Tiers-Program` — 7min 计数；5min/6 个月。

**证据等级**：`documented` 如上；`environment_observed` 为 curl 重定向与本地 ffprobe；`empirically_tested`：无（未上传、未提交表单）；`unavailable`：公开上传 API、音频/字幕规格、最大时长、稳定 10GB 答案。
