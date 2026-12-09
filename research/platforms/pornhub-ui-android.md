# Pornhub 网页/移动上传与审核（只读侦察）

访问日期：**2026-12-09**。范围：五目标 `youtube|vimeo|pornhub|tiktok|x` 中的 `pornhub`；本卡只填此目标。未登录、未提交表单、未上传、未探测私有端点；`empirically_tested` = **无**。

**结论**：官方只文档化浏览器 UI（`https://www.pornhub.com/upload`），没有公开上传 API、OAuth scope、断点续传、速率/配额文档。上传成功 ≠ 发布；发布还须 Model/CPP 验证与人工审核。

## 1. 交付物映射（`platforms/pornhub.json`）

```json
{
  "id": "pornhub",
  "accepted_containers": ["avi", "wmv", "mp4", "mpg", "mov"],
  "video_codecs": ["h264", "h265"],
  "audio_codecs": null,
  "max_bytes": null,
  "max_duration_seconds": null,
  "metadata": {"title_max_chars": 65, "description_max_chars": null, "tags_max_chars": null},
  "profiles": {
    "landscape": {"width": 1920, "height": 1080},
    "portrait": {"width": 1080, "height": 1920},
    "square": null
  },
  "default_frame": "landscape",
  "api": {"documented": false, "docs_url": null},
  "notes": [
    "10GB vs 50GB conflict; 11MB floor only in one guide",
    "tags 2-16; categories 4 (8 conflict); pornstar tags 4; collaborators 7",
    "Public/Unlisted; Shorties 9:16 only; no caption/subtitle field documented",
    "no public upload API/OAuth/resume/rate limit documented"
  ]
}
```

`max_bytes` 不落整数：10GB 与 50GB 冲突且字节口径未确认；若必须整数，可用 `10000000000` 作 10GB 十进制假设，但不要静默当硬拒绝。

## 2. 原生规格（`documented`）

| 组件 | 文档值 |
|---|---|
| 容器/视频 | AVI、WMV、MP4、MPG、MOV；H.264/H.265 优先；16:9；720p 起，1920×1080 推荐；30–60fps；≥1500kb/s，8000kb/s 推荐；10GB（冲突 50GB）；11MB 下限仅见一页 |
| 音频 | 无 codec 文档；要求清晰、同步；语言无法被审核理解可拒 |
| 时长 | 无最大时长文档；首页推荐 ≥5 分钟，10 分钟以上更好；Viewshare 为全长度 |
| 封面 | 自动 16 个时间点选帧，`Generate Different Thumbnails`/`Regenerate`；自定义须视频帧或现场照 |
| 字幕 | `unavailable`：未见官方上传字段 |
| 元数据 | 标题 ≤65 字符；描述可改、无上限文档；分类 4（冲突 8/3）；标签 2–16；pornstar 标签 4；collaborator 7；语言/标题翻译 |
| 隐私/分发 | `Public` / `Unlisted`；`Shorties` 仅 9:16；geoblock 在设置；`Premium Viewshare Scene`；CPP 可选 `Pornhub Network` 同步 YouPorn/Redtube，需对应频道 |
| 审核/权利 | 自动扫描 + 人工；每位表演者 ID/Release/2257；须拥有权利；有 `Sponsored content` 与 reaction 源 URL 字段 |

## 3. Web 上传生命周期

1. `GET https://www.pornhub.com/upload` → `301` 到 `/login?redirect=...`（`environment_observed`；未带凭据提交）。
2. 验证账号登录后：搜索栏旁 `upload` 按钮；`Select videos to upload` 或拖放；页面显示进度条。
3. UI 字段（文档标签，**不是 API 键名**）：`title`、`description`、`categories`、`tags`、`pornstars`、`collaborators/co-performers`、`language`、`orientation`、`visibility`、`Shorties`、`Premium Viewshare Scene`、`Sponsored content`、reaction source URL、`thumbnail`、`When will this be published`（日期/时间/时区）、ToS 勾选。
4. 停留上传页直到 `uploaded successfully` 通知；转换需 24–48 小时，先 SD 后 HD。
5. 排期：最早 12 小时、最晚 3 个月；批量上传按上传日期归季度，且至少每季度一次。
6. 编辑/删除：`Video Manager` → 垃圾桶 → `I understand` → `delete video`；CPP 帮助则要求邮件 `partners@pornhub.com`。
7. **无公开 API**：不要猜 `POST` 端点；Web UI 是唯一文档入口。`resume`、速率、配额均 `unavailable`。

## 4. 移动/Android

- 官方移动路径是响应式 `www.pornhub.com`：登录 → 三条橙色横杠菜单 → `upload` → `Choose Video`（相册/直接拍摄）→ 填写字段 → `Upload Video`（2022-07-12 官方博客）。
- 当前帮助推荐桌面端上传以避免连接超时；移动端验证支持 Safari/Chrome 最近 3 个版本。
- `unavailable`：一手帮助未记录原生 Android app 或 APK 分发；`m.pornhub.com` 本机 DNS 不解析（`environment_observed`，非平台结论）。ADB/Chrome 只能操作同一网页，登录、2FA、CAPTCHA 是人工边界；成功条件看 `Video Manager`/公开页，不看 HTTP 200。

## 5. 创作者验证

- **Model**：免费账号 → `Get Verified` 或 `/user/verification` → Model Agreement 全法定名电子签名 → 国家/ID 类型 → 证件正反面 + live face scan（第三方 + 人工）→ 邮件结果。帮助页称 **48 小时**；2022 博客与 CPP 称 **72 小时**（矛盾）。2 周内完成，最多 3 个 Model 账号；部分美国州注册受限。
- **CPP**：有 paysite 的工作室 → `/partners/cpp` → **72 小时**初审 → 提供 paysite 凭据、2257 记录、KYC；年度审计。
- **Co-performer**：4 种方式（Photo+ID、Livescan ID+Face、ID+Release Package、eSignature Link）；eSig 链接 7 天未开/开启后 72 小时失效；Collaborator 请求 30 天（2024 博客为 14 天）。未批准 → `Pending`，不发布。

## 6. 发布/审核状态

文档**没有正式枚举**；出现词包括：`uploaded successfully`（收件）、转换中（24–48h，SD→HD）、`pending verification`、`Pending`、`flagged for review`、人工审核、`published`、`Scheduled`、`Public`/`Unlisted`、`deleted/removed`。

发布前必须完成完整审核；合规内容通常上传后 **24 小时**内发布，且 `cannot go live ... before ... complete moderation`。缺 ID/Release 不批准，补件后重审；违规在发布前移除，可指纹并封号；CSAM 交 NCMEC。上传 toast 不等于平台观察到的发布成功。

## 7. 矛盾、限额与未测

- **10GB**（`How To Upload Videos`、Playbook 1.6/末尾）vs **50GB**（`Video Specs`）；11MB 下限只在前者。
- 分类 **4**（`How to Format Videos`/Playbook）vs **8**（`How To Upload Videos`）vs **3**（2022 移动博客）。
- 申请 **48h**（帮助页）vs **72h**（博客/CPP）。
- Collaborator **30 天**（当前帮助）vs **14 天**（2024 博客）。
- 可见性 `Public/Unlisted`（当前）vs `public/friends`（2022）。
- 删除自助（Model）vs 邮件（CPP）。
- “24h 内发布”与“转换 24–48h”是不同阶段，非硬矛盾；移动博客“shortly”是旧文。
- 页面日期不可靠：moderation 页标 **April 2026**；移动博客 **2022-07-12**；多数帮助页显示 2022 更新却含 2024–2026 功能。
- 无文档：最大时长、音频 codec、字幕、上传 API、OAuth、resume、rate limit/quota。Tiers：`Public`/`Unlisted` 都可计收益；未见上传配额差异。

## 8. 剪辑不能提供的组件

表演者法定 ID、年龄/同意、Release/2257、Collaborator 接受、Model/CPP 验证与 KYC、账号所有权、版权/授权、sponsored/reaction 真实性、可见性/geoblock/排期决策、平台审核结果。Pornhub 无 YouTube 式 audience/made-for-kids 声明；它是 18+ 平台，不要把该字段硬套。剪辑只能供：容器/codec/分辨率/fps/码率/画幅/裁剪/时长/文件大小/封面帧/标题标签分类语言文本。

## 9. 来源（均 2026-12-09 读取）

核心：
1. `https://help.pornhub.com/hc/en-us/articles/34927506861843-Verification-Upload-and-Content-Moderation-Process` — `Step 1`、`Step 2`、`Step 3`、`Step by Step Content Approval Process`。
2. `https://help.pornhub.com/hc/en-us/articles/4419870696083-How-To-Upload-Videos` — `How to upload videos`、`Video Specs`、`Scheduling video posts`、`How long does it take...`、`How can I remove...`。
3. `https://www.pornhub.com/blog/mobile-uploading` — 2022-07-12，移动入口与字段。

矛盾/补充：
`https://help.pornhub.com/hc/en-us/articles/4419859542419-Video-Specs`（50GB）；`https://help.pornhub.com/hc/en-us/articles/4419879760403-How-to-Sign-Up-and-Join-the-Model-Program`（48h、移动浏览器）；`https://www.pornhub.com/content_partner_guide.pdf`（10GB、4 分类、16 标签）；`https://www.pornhub.com/blog/co-performer-tagging-and-verification-updates`（`Pending`、7 人、14 天）；`https://help.pornhub.com/hc/en-us/articles/22370181992083-Working-with-Co-Performers`（30 天、4 种验证）；`https://help.pornhub.com/hc/en-us/articles/26163716355731-Can-I-Do-Batch-Uploads-and-Scheduled-Releases`（季度规则）；`https://www.pornhub.com/partners/cpp`（72h）。
