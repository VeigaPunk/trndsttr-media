# 31 — Disclosure + Upload Surfaces Recon（DAWN OF THE PLANET OF THE AGENTS）

- 日期：2026-12-17
- 车道：31 disclosure-upload
- 仓库：`/home/vgpnk/Projects/ytchan`（trndsttr-media，`media 0.1.0`）
- 约束：READ-ONLY；未调用任何付费生成（未调用 `opdomp_image/video/audio/3d`，未调用 `opdomp_models`）；未传 `execute:true`；未修改仓库文件；仅写本报告。
- 实测工具：`opdomp_pipeline` 工具（step=upload 干跑 6 次）、`.venv/bin/media`（dry-run/status）、只读 `curl`、`jq`。
- 文档说明：仓库内无 `docs/USAGE.md`；本报告读取的 `docs/USAGE.md` 为 `/home/vgpnk/.omp/plugins/node_modules/opdomp/docs/USAGE.md` 的 upload / disclosure 章节，另读了仓库 `docs/FALLBACKS.md`、`docs/GENERATION.md`、`README.md`、`docs/platforms/*.md`。`opdomp_pipeline` 工具在本会话可用并已实测；本车道不涉及模型选择，未调用 `opdomp_models`。

## 0. 创意设定更新对齐（parent 2026-12-17 IRC，已纳入本报告）

- **核心意象更新**：MONOLITH 改为「黑曜石般的整体式巨石手柄/控制器」——对称握把、中央触摸板周围发光灯带、自适应扳机；气质与形态令人联想到 DualSense，但必须作为原创“巨石手柄”设计，**不得出现 Sony / PlayStation / DualSense 商标文字与 logo**。
- **对 disclosure-upload 车道的影响（与平台机制的关系）**：
  - 若后续封面/缩略图/title-band 画面按新设定重绘或重绘背景，任何生成素材仍必须保留 `synthetic: true` 的 generation sidecar，并经 `media metadata --generated` 写入 `synthetic_media` 声明；当前 `out/lunar-spellcast` 的封面是旧的 `local-compose/title-band` 合成封面（见 §5），不包含新“巨石手柄”意象。
  - 标题、描述、标签、封面文字若加入该意象，使用中性原创英文词（如 `obsidian monolith controller` / `pulse-lit controller monolith`），**不要写 Sony / PlayStation / DualSense**；商标风险属于 `operator_required`（见 `docs/GENERATION.md:167` 对权利/条款的定性 `[SOURCE: docs/GENERATION.md:167]`）。
  - 平台 AI disclosure 控制项与上传门槛不因创意设定改变：仍按 §2–§8 的字段与操作员步骤执行。

## 1. TL;DR（生产决策摘要）

- **Disclosure 声明链路可用，且门禁严格**：5 个目标平台的 metadata 均存在（含 Vimeo），`synthetic_media.declared=true`；把 youtube metadata 误传给 vimeo 的平台不匹配被 CLI 拒绝（exit 2 `invalid_arguments`）`[MEASURED]`。
- **5 个指定 dry-run（opdomp_pipeline）全部 exitCode 0 / code `dry_run`**：YouTube(webbridge)、YouTube(agent-browser)、Vimeo(webbridge)、TikTok(webbridge)、X(webbridge) 的精确 argv / message / `operator_step` 见 §3–§4 `[MEASURED]`。
- **`--ack-disclosure` 只是操作员确认记录，不设置任何平台字段**（唯一实际写入字段的路径是 YouTube Data API 的 `--synthetic-media true`，不在本次 5 个 browser dry-run 中）`[SOURCE: docs/FALLBACKS.md:78-79; src/trndsttr_media/clients/common.py:201-264]`。
- **浏览器面当前未就绪**：
  - **Kimi WebBridge：不可用**。daemon `running:true` 但 `extension_connected:false`（v2.0.36，可升级 v2.0.43）；status exit 3 `operator_required` `[MEASURED]`。需要 operator 重新打开带扩展的浏览器。
  - **agent-browser：CLI ready**（0.38.2，exit 0 `ready`），但 `https://studio.youtube.com/` 读到的是登录页（`# Faça login`），隔离会话未登录；需要 operator 手动登录 `[MEASURED]`。
- **Live 发布证据**：2026-12-17 lunar publish wave 已公开验证 YouTube / Vimeo / TikTok / X 四平台，且四平台 disclosure 均已由 operator 在 UI 设置并留有 readback；Pornhub 仍为 `operator_required`（年龄/法律弹窗 + 非 Model Program/Content Partner 上传资格封锁）`[MEASURED: evidence/lunar-publish-2026-12-17.json 及分平台记录]`。
- **重要文档/实现漂移（生产前需修）**：
  1. `out/lunar-spellcast/reports/uploads-dry-run.json`（2026-12-17T03:25:54Z）的 YouTube `operator_step` 是旧文案，与当前 `media 0.1.0` 输出不一致 `[MEASURED]`。
  2. X 与 TikTok 的 `platforms/*.json` notes 及当前 CLI `operator_step` 仍称“无文档化 UI toggle / app-only”，但实测 live publish 已在 X web composer 与 TikTok Studio web 找到并成功设置 AI disclosure 控件 `[MEASURED: evidence/lunar-publish-x/tiktok-2026-12-17.json + publish logs]`。
  3. `docs/GENERATION.md:169`、`docs/VERIFICATION.md:5,145-150,208-210`、`README.md:293-295` 仍称只有 2 个 YouTube live upload / 未上传生成素材，与 `README.md:12`、`evidence/lunar-publish-2026-12-17.json` 冲突 `[SOURCE + MEASURED]`。

## 2. 平台 profile `generation.disclosure` 矩阵

命令：`jq '.generation.disclosure' platforms/<id>.json`（exit 0）`[MEASURED]`；profile 行号 `[SOURCE]`。

| 平台 | `field` | `value` | `surface` | evidence | source URL | profile 行 |
|---|---|---|---|---|---|---|
| youtube | `status.containsSyntheticMedia` | `true` | `api` | documented | https://developers.google.com/youtube/v3/docs/videos | `platforms/youtube.json:76` |
| vimeo | `Includes AI-generated content that appears real` | `true` | `web` | documented | https://help.vimeo.com/hc/en-us/articles/40699250643345-How-to-label-my-videos-to-indicate-they-contain-AI-generated-or-AI-enhanced-content | `platforms/vimeo.json:69` |
| tiktok | `post_info.is_aigc` | `true` | `api` | documented | https://developers.tiktok.com/doc/content-posting-api-reference-direct-post | `platforms/tiktok.json:69` |
| x | `made_with_ai` | `true` | `api` | documented | https://docs.x.com/x-api/posts/create-post | `platforms/x.json:66` |
| pornhub | `AI-generated content self-declaration (upload form)` | `"fully or partially AI-generated"` | `web` | documented | https://ei.phncdn.com/static/misc/legal/Risk_Assessment_for_Pornhub_April_2026_1784563392.pdf | `platforms/pornhub.json:70` |
| spotify | `null` | `null` | `none` | unavailable | https://support.spotify.com/us/artists/article/ai-credits | `platforms/spotify.json:78` |

关键 profile notes（`[SOURCE: platforms/*.json generation.disclosure.notes]`）：
- **YouTube**：可写字段在 `videos.insert/update` 的 `status`；写入响应会回显但 `videos.list` 不返回，无法通过 API 读回；Studio 对应 “AI use”；profile 采取保守策略：只要有生成素材就标 true。
- **Vimeo**：只有 web 设置可写；API 仅以只读 `metadata.ai_content.{audio,visual,audio_auto,visual_auto}` 暴露，`PATCH /videos/{id}` 无 AI 字段。
- **TikTok**：Direct Post init body 的 `post_info.is_aigc` 可写；Upload-to-inbox init 无 `post_info`。profile note 写“app-only; no web Studio toggle documented”，**但实测 web Studio 有 toggle（见 §6）**。
- **X**：`POST /2/tweets` 请求体 `made_with_ai`，按 Post 而非按 media；profile note 称“No help.x.com article documents a web/app toggle”，**但实测 web composer 有 Content Disclosures → Made with AI（见 §6）**。
- **Pornhub**：Aylo DSA 风险评估要求上传时自声明 fully or partially AI-generated；精确表单 label/option 未公开，需现场读取。
- **Spotify**：无平台侧字段；AI credits 由 distributor 在分发上传时收集（beta，部分 distributor，按角色，移动端显示，非曲目级标签）；`surface:none`。

## 3. Disclosure gate 实测行为（`media 0.1.0`）

### 3.1 metadata 文件与声明状态（都存在于 `out/lunar-spellcast/deliverables/<platform>/metadata/`）

命令：`jq '{platform,title,description_chars,tags_count,synthetic_media}' out/lunar-spellcast/deliverables/*/metadata/*.json`（exit 0）`[MEASURED]`
- youtube / vimeo / tiktok / x：`synthetic_media.declared=true`，`field/value/surface` 与 profile 完全一致；assets[0] = `{role:"cover", model:"title-band", sha256:<cover sha>}`。
- pornhub：`synthetic_media: null`（该平台 metadata 未声明；evidence 记录 cover 为视频帧，description 提到 synthetic VFX/SFX）`[MEASURED + SOURCE: evidence/lunar-publish-pornhub-2026-12-17.json]`。
- **Vimeo metadata 存在**（`out/lunar-spellcast/deliverables/vimeo/metadata/vimeo.metadata.json`，3885 B）；all five target platforms metadata exist `[MEASURED: stat]`。

### 3.2 声明重校验 / 拒绝实测

- **平台不匹配拒绝**：
  - 命令：`.venv/bin/media upload webbridge attach --platform vimeo --file out/lunar-spellcast/deliverables/youtube/video/lunar-spellcast-youtube.mp4 --metadata-file out/lunar-spellcast/deliverables/youtube/metadata/youtube.metadata.json`
  - 输出：`{"success": false, "code": "invalid_arguments", "message": "declared synthetic media needs a known, matching platform"}`
  - exit code：`2` `[MEASURED]`
  - 对应源码：`src/trndsttr_media/clients/common.py:224-227`；文档：`docs/FALLBACKS.md:64-69`、`README.md:185`。
- **字段/value/type/surface 篡改拒绝**：`build_disclosure` 重新读取平台 profile 并做严格相等 + `type()` 比较，不一致抛 `invalid_arguments`（`src/trndsttr_media/clients/common.py:235-246`）`[SOURCE]`；本次未单独篡改实测。
- **surface/field/value 为 none 的约束**：`surface:none` 要求 field/value 均 null（`common.py:230-233`）；spotify 属此类 `[SOURCE]`。

### 3.3 干跑中 `--ack-disclosure` 的差异（实测）

- **带 `ackDisclosure:true`**（本次 5 个指定 dry-run 的实际参数，pipeline 因此给 CLI argv 追加 `--ack-disclosure`）：`synthetic_media.acknowledged=true`，message 为 `"nothing sent; rerun with --execute --yes to attach the file"`（agent-browser 为 `"nothing launched; ..."`）`[MEASURED]`。
- **不带 `ackDisclosure`**（额外实测 youtube webbridge 干跑）：
  - argv 不含 `--ack-disclosure`（其余相同）
  - exitCode 0 / code `dry_run`
  - message：`"nothing sent; rerun with --execute --yes to attach the file; add --ack-disclosure to acknowledge the synthetic-media operator step"`
  - `synthetic_media.acknowledged=false` `[MEASURED]`
  - 源码：`src/trndsttr_media/upload.py:338-341`；文档：`docs/FALLBACKS.md:74`。
- 干跑**不会**发送任何内容，也不包含 `--execute`/`--yes`（全部 dry-run argv 已核对）`[MEASURED]`。

### 3.4 live-upload（`--execute --yes`）disclosure 门禁

- **CLI 层**：`execute_upload` 在调用任何 transport handler 前检查 `disclosure is not None and args.execute and not args.ack_disclosure` → 抛 `disclosure_unacknowledged`（exit 3，nothing sent）`[SOURCE: src/trndsttr_media/upload.py:324-336; docs/FALLBACKS.md:71-76]`。
- **opdomp_pipeline 包装层**：`execute: true` 且 `ackDisclosure` 不为 true 时，在 spawn 之前返回 refusal(3, `disclosure_unacknowledged`, `DISCLOSURE_REFUSAL`)，`argv` 为空 `[SOURCE: /home/vgpnk/.omp/plugins/node_modules/opdomp/src/pipeline/index.ts:743-745,874-876; docs/USAGE.md:727-731]`。
  - 本次为遵守 READ-ONLY 规则**未调用 `execute:true`**，故该 refusal 属于 SOURCE 而非 MEASURED。
- **acked 干跑 vs live**：`execute:true` + `ackDisclosure:true` 时 pipeline 追加 `--execute --yes`，并仅在 `transport=api` 且 metadata 声明 synthetic 时追加 `--synthetic-media true`（若显式传 `syntheticMedia:false` 且 metadata 声明了 synthetic，会在 spawn 前 exit 2 `invalid_arguments` 拒绝）`[SOURCE: src/pipeline/index.ts:864-907; docs/USAGE.md:780-788]`。
- **`--ack-disclosure` 不等于 set field**：文档与源码一致，"It sets no platform field on any surface"；结果中 `synthetic_media.evidence="operator_required"`，`operator_step` 给出人工操作指令 `[SOURCE: docs/FALLBACKS.md:78-79; src/trndsttr_media/clients/common.py:250-263]`。
- **唯一例外**：YouTube Data API 路径在 token 存在且显式传 `--synthetic-media true|false` 时，将 `status.containsSyntheticMedia` 放入 `videos.insert` metadata 发送；若 token 缺失，先返回 `unavailable`（exit 3）；若 token 存在但未传 `--synthetic-media`，CLI 抛 `disclosure_unacknowledged` `[SOURCE: src/trndsttr_media/upload.py:416-470; docs/FALLBACKS.md:84]`。已有 dry-run 报告记录 YouTube api 因 `YOUTUBE_ACCESS_TOKEN` 未设置 → exit 3 `unavailable` `[SOURCE: out/lunar-spellcast/reports/uploads-dry-run.json]`。

### 3.5 旧 dry-run 报告过期警告（必须重跑）

- `out/lunar-spellcast/reports/uploads-dry-run.json` 生成于 `2026-12-17T03:25:54Z`，summary：15 entries / 11 dry_run / 4 unavailable `[MEASURED]`。
- 其中 YouTube 的 `operator_step` 为旧文案：
  - 旧：`"In YouTube Studio, open Attributes and set 'AI use' to 'Yes' (Altered or synthetic content) before publishing. This tool does not send status.containsSyntheticMedia=true. See https://support.google.com/youtube/answer/14328491"`
  - 当前 CLI：`"In YouTube Studio, open Attributes and set 'AI use' to 'Yes' (Altered or synthetic content) before publishing. The Data API upload sends status.containsSyntheticMedia when --synthetic-media is passed; browser handoffs leave the Studio control to the operator. See https://support.google.com/youtube/answer/14328491"`（`src/trndsttr_media/clients/common.py:181-185`）`[MEASURED + SOURCE]`
- 生产流水线若引用该 JSON 作为当前输出，会携带过期的 YouTube 披露说明；应重新生成该报告 `[INFERENCE]`。
- 另外旧报告用 `entry_url=https://www.pornhub.com/upload` 跑了 pornhub 干跑；当前 CLI 的 `ENTRY_URLS["pornhub"]=None`，不传 `--entry-url` 会在 attach 干跑前以 `operator_required` 停止（`src/trndsttr_media/clients/common.py:38-45,148-162`）`[SOURCE]`。

## 4. 指定 5 个 upload dry-run（通过 `opdomp_pipeline` 工具，`execute` 未传/false）

公共结果字段（5 个成功干跑均相同）：
- `exitCode: 0`，`code: "dry_run"`，`json.success: true`，`json.kind: "video"`，`json.kind_source: "probe"`，`json.probe: {"has_video": true, "has_audio": true}`
- `handoffRequired` / `json.handoff_required` 原文：
  `"operator reviews the attached file, sets title/privacy/audience in the platform UI and publishes; this tool never clicks publish and does not assert publication"`
- 所有 argv 都带 `--ack-disclosure`（因为 dry-run 调用传了 `ackDisclosure:true`），**都不带** `--execute`/`--yes` `[MEASURED]`。

### 4.1 YouTube — webbridge（METADATA: `out/lunar-spellcast/deliverables/youtube/metadata/youtube.metadata.json`）

`[MEASURED]` 调用参数：`{"step":"upload","platform":"youtube","transport":"webbridge","file":"out/lunar-spellcast/deliverables/youtube/video/lunar-spellcast-youtube.mp4","metadataFile":"out/lunar-spellcast/deliverables/youtube/metadata/youtube.metadata.json","ackDisclosure":true}`

- `exitCode`: **0**
- `code`: **`dry_run`**
- `argv`:
```json
[
  "/home/vgpnk/Projects/ytchan/.venv/bin/media",
  "upload",
  "webbridge",
  "attach",
  "--platform",
  "youtube",
  "--file",
  "/home/vgpnk/Projects/ytchan/out/lunar-spellcast/deliverables/youtube/video/lunar-spellcast-youtube.mp4",
  "--metadata-file",
  "/home/vgpnk/Projects/ytchan/out/lunar-spellcast/deliverables/youtube/metadata/youtube.metadata.json",
  "--ack-disclosure"
]
```
- `message`: `nothing sent; rerun with --execute --yes to attach the file`
- `entry_url`: `https://studio.youtube.com/`；`session`: `trndsttr-media`；`file`: `lunar-spellcast-youtube.mp4` (323024579 bytes)
- `synthetic_media`:
  - `declared: true`，`platform: "youtube"`，`surface: "api"`，`field: "status.containsSyntheticMedia"`，`value: true`，`acknowledged: true`，`evidence: "operator_required"`，`planned_api_payload: {"status":{"containsSyntheticMedia":true}}`，`control_evidence: "documented"`
  - **`operator_step` 原文**：
    `In YouTube Studio, open Attributes and set 'AI use' to 'Yes' (Altered or synthetic content) before publishing. The Data API upload sends status.containsSyntheticMedia when --synthetic-media is passed; browser handoffs leave the Studio control to the operator. See https://support.google.com/youtube/answer/14328491`
- `steps`: `["find_tab or navigate(newTab) in the owned session", "snapshot + read-only file-input probe", "upload(selector, files=[file]) with --selector or the single input[type=file]"]`

### 4.2 YouTube — agent-browser

`[MEASURED]` 调用参数：同上但 `transport:"agent-browser"`。

- `exitCode`: **0**
- `code`: **`dry_run`**
- `argv`:
```json
[
  "/home/vgpnk/Projects/ytchan/.venv/bin/media",
  "upload",
  "agent-browser",
  "attach",
  "--platform",
  "youtube",
  "--file",
  "/home/vgpnk/Projects/ytchan/out/lunar-spellcast/deliverables/youtube/video/lunar-spellcast-youtube.mp4",
  "--metadata-file",
  "/home/vgpnk/Projects/ytchan/out/lunar-spellcast/deliverables/youtube/metadata/youtube.metadata.json",
  "--ack-disclosure"
]
```
- `message`: `nothing launched; rerun with --execute --yes to attach the file`
- `entry_url`: `https://studio.youtube.com/`；`session`: `trndsttr-media-youtube`；`file`: `lunar-spellcast-youtube.mp4` (323024579 bytes)
- `commands`（干跑计划）:
  1. `["agent-browser","--session","trndsttr-media-youtube","--json","open","https://studio.youtube.com/"]`
  2. `["agent-browser","--session","trndsttr-media-youtube","--json","get","count","input[type=file]"]`
  3. `["agent-browser","--session","trndsttr-media-youtube","--json","upload","input[type=file]","/home/vgpnk/Projects/ytchan/out/lunar-spellcast/deliverables/youtube/video/lunar-spellcast-youtube.mp4"]`
- `synthetic_media.operator_step` 与 §4.1 完全相同 `[MEASURED]`。

### 4.3 Vimeo — webbridge（METADATA 存在：`out/lunar-spellcast/deliverables/vimeo/metadata/vimeo.metadata.json`）

`[MEASURED]` 调用参数：`{"step":"upload","platform":"vimeo","transport":"webbridge","file":"out/lunar-spellcast/deliverables/vimeo/video/lunar-spellcast-vimeo.mp4","metadataFile":"out/lunar-spellcast/deliverables/vimeo/metadata/vimeo.metadata.json","ackDisclosure":true}`

- `exitCode`: **0**
- `code`: **`dry_run`**
- `argv`:
```json
[
  "/home/vgpnk/Projects/ytchan/.venv/bin/media",
  "upload",
  "webbridge",
  "attach",
  "--platform",
  "vimeo",
  "--file",
  "/home/vgpnk/Projects/ytchan/out/lunar-spellcast/deliverables/vimeo/video/lunar-spellcast-vimeo.mp4",
  "--metadata-file",
  "/home/vgpnk/Projects/ytchan/out/lunar-spellcast/deliverables/vimeo/metadata/vimeo.metadata.json",
  "--ack-disclosure"
]
```
- `message`: `nothing sent; rerun with --execute --yes to attach the file`
- `entry_url`: `https://vimeo.com/upload`；`session`: `trndsttr-media`；`file`: `lunar-spellcast-vimeo.mp4` (323024579 bytes)
- `synthetic_media`:
  - `declared: true`，`platform: "vimeo"`，`surface: "web"`，`field: "Includes AI-generated content that appears real"`，`value: true`，`acknowledged: true`，`evidence: "operator_required"`
  - **`operator_step` 原文**：
    `In Vimeo video settings open Content and tick 'Includes AI-generated content that appears real', then choose Audio and/or Visuals; the API cannot set it, so confirm before publishing.`

### 4.4 TikTok — webbridge

`[MEASURED]` 调用参数：`{"step":"upload","platform":"tiktok","transport":"webbridge","file":"out/lunar-spellcast/deliverables/tiktok/video/lunar-spellcast-tiktok.mp4","metadataFile":"out/lunar-spellcast/deliverables/tiktok/metadata/tiktok.metadata.json","ackDisclosure":true}`

- `exitCode`: **0**
- `code`: **`dry_run`**
- `argv`:
```json
[
  "/home/vgpnk/Projects/ytchan/.venv/bin/media",
  "upload",
  "webbridge",
  "attach",
  "--platform",
  "tiktok",
  "--file",
  "/home/vgpnk/Projects/ytchan/out/lunar-spellcast/deliverables/tiktok/video/lunar-spellcast-tiktok.mp4",
  "--metadata-file",
  "/home/vgpnk/Projects/ytchan/out/lunar-spellcast/deliverables/tiktok/metadata/tiktok.metadata.json",
  "--ack-disclosure"
]
```
- `message`: `nothing sent; rerun with --execute --yes to attach the file`
- `entry_url`: `https://www.tiktok.com/tiktokstudio/upload`；`session`: `trndsttr-media`；`file`: `lunar-spellcast-tiktok.mp4` (716025555 bytes)
- `synthetic_media`:
  - `declared: true`，`platform: "tiktok"`，`surface: "api"`，`field: "post_info.is_aigc"`，`value: true`，`acknowledged: true`，`evidence: "operator_required"`，`planned_api_payload: {"post_info":{"is_aigc":true}}`
  - **`operator_step` 原文**：
    `In the TikTok app, turn on More options > AI-generated content before publishing; the API field post_info.is_aigc=true is reference only and is not sent.`
  - **漂移提示**：live publish 实测 TikTok Studio **web** 有 AI-generated content toggle（见 §6），该 `operator_step` 仅提到 app，且 profile note 称 web toggle 无文档 — 实际 web 路径可操作 `[MEASURED: evidence/lunar-publish-tiktok-2026-12-17.json]`。

### 4.5 X — webbridge（使用实际发布所用 720x1280 fallback）

`[MEASURED]` 调用参数：`{"step":"upload","platform":"x","transport":"webbridge","file":"out/lunar-spellcast/deliverables/x/video/lunar-spellcast-x-720x1280.mp4","metadataFile":"out/lunar-spellcast/deliverables/x/metadata/x.metadata.json","ackDisclosure":true}`

- `exitCode`: **0**
- `code`: **`dry_run`**
- `argv`:
```json
[
  "/home/vgpnk/Projects/ytchan/.venv/bin/media",
  "upload",
  "webbridge",
  "attach",
  "--platform",
  "x",
  "--file",
  "/home/vgpnk/Projects/ytchan/out/lunar-spellcast/deliverables/x/video/lunar-spellcast-x-720x1280.mp4",
  "--metadata-file",
  "/home/vgpnk/Projects/ytchan/out/lunar-spellcast/deliverables/x/metadata/x.metadata.json",
  "--ack-disclosure"
]
```
- `message`: `nothing sent; rerun with --execute --yes to attach the file`
- `entry_url`: `https://x.com/compose/post`；`session`: `trndsttr-media`；`file`: `lunar-spellcast-x-720x1280.mp4` (315201712 bytes)
- `synthetic_media`:
  - `declared: true`，`platform: "x"`，`surface: "api"`，`field: "made_with_ai"`，`value: true`，`acknowledged: true`，`evidence: "operator_required"`，`planned_api_payload: {"made_with_ai":true}`
  - **`operator_step` 原文**：
    `No documented UI toggle; disclose AI use in the post text and verify it before publishing; the API field made_with_ai=true is reference only and is not sent.`
  - **漂移提示**：live publish 实测 X web composer 有 `Content Disclosures → Made with AI`（menuitemcheckbox，可勾选并持久化，status HTML 内嵌 `has_ai_generated_media:true`、`UserDeclared`、meta `trainedAlgorithmicMedia`）。生产时应勾选该 UI 开关并在正文中保留 AI 说明；建议更新 profile note / `operator_step` `[MEASURED: evidence/lunar-publish-x-2026-12-17.json; out/lunar-spellcast/publish/x/logs/disclosure-menu.json, disclosure-probe.json]`。
- **额外实测（1080p 文件干跑）**：用 `out/lunar-spellcast/deliverables/x/video/lunar-spellcast-x.mp4` (716025555 bytes) 跑同一 dry-run 也返回 exit 0 `dry_run`，`synthetic_media` 相同 `[MEASURED]`。说明 **dry-run 不会按平台体积上限拦截**；实际发布时 X 默认账号 512 MB 上限导致 1080p 文件被弃用，改用 720x1280 315201712 B 文件并成功发布 `[MEASURED: evidence/lunar-publish-x-2026-12-17.json]`。因此 X 生产应默认使用 720p fallback，直到账号 Premium 上限确认 `[INFERENCE | based on documented X default 512MB/20min in docs/platforms/x.md:26 and live evidence]`。

### 4.6 其余平台的 verbatim `operator_step`（SOURCE，未跑干跑）

- **pornhub**（若 metadata 声明 synthetic 并使用 --platform pornhub；`src/trndsttr_media/clients/common.py:195-197` `[SOURCE]`）：
  `In the Pornhub upload form find 'AI-generated content self-declaration (upload form)' and select the option for "fully or partially AI-generated"; the exact label is unpublished, so verify it before publishing.`
  - 当前 `pornhub.metadata.json` 的 `synthetic_media` 为 null，因此不会触发该 step；若生产为 pornhub 重新生成 AI 资产 metadata，需声明并现场验证表单标签。
- **spotify**（surface none 通用分支；`src/trndsttr_media/clients/common.py:177-179` `[SOURCE]`）：
  `No synthetic-media field is declared; describe the AI-generated content in the description or caption and confirm it in the upload form before publishing.`
  - Note：音频发布是 distributor 包（`media release`），此分支主要对 `surface:none` 的 metadata 声明结果生效；spotify 无平台字段。

## 5. 素材声明现状（为什么 disclosure 是 production 必选项）

- 四平台 cover 的 `.generation.json` 全部为 `synthetic: true, provider: "local-compose", model: "title-band"`，背景继承 synthetic，经 Chromium 155 截图 + FFmpeg 转 JPEG `[MEASURED: out/lunar-spellcast/deliverables/*/cover/*.generation.json]`：
  - youtube `youtube-cover.jpg` 3840x2160 sha256 `36b03b376eccd44a28ff17b5511461ee55607b4dbd4ec8121dbcdba562c5d3b1`
  - vimeo `vimeo-cover.jpg` 1920x1080 sha256 `42bd26f5020ed37873325fa4d215ee0c5517d302bb74896dcc16f2d7ab5a0ea4`
  - tiktok `tiktok-cover.jpg` 1080x1920 sha256 `ab944c7f3036cc0aa4d3816b7cb6ec146cfcfaae63793298e06a912080e4f342`
  - x `x-cover.jpg` 1080x1920 sha256 `ab944c7f3036cc0aa4d3816b7cb6ec146cfcfaae63793298e06a912080e4f342`
- 这些 cover 的 sha256 与各 metadata `synthetic_media.assets[0].sha256` 一致，proof 声明链路一致 `[MEASURED]`。
- 视频本身也有合成 VFX/SFX（`out/lunar-spellcast/reports/vfx.json`, `sfx.json`；描述写明 synthetic VFX + SFX）`[SOURCE: metadata description; evidence/lunar-publish-*]`。
- 因此生产版即使封面改绘“巨石手柄”也必须重新生成 sidecar + metadata 声明；并且平台 AI 控制需要 operator 手动设置（或 YouTube API 带 `--synthetic-media true`）`[INFERENCE]`。

## 6. Live publish 证据与 disclosure readback（2026-12-17 lunar wave）

主记录：`evidence/lunar-publish-2026-12-17.json`；分平台：`evidence/lunar-publish-{youtube,vimeo,tiktok,x,pornhub}-2026-12-17.json`（均为 `empirically_tested`）`[MEASURED via file read/jq]`。

| 平台 | 状态 | URL / 可见性 | Disclosure 实测 readback | 匿名公开验证 |
|---|---|---|---|---|
| YouTube | `published` / `verified_public` | https://www.youtube.com/watch?v=Pd6ME7fgB1I (`Public`) | Studio AI use = Yes（`VIDEO_HAS_ALTERED_CONTENT_YES`，aria-checked=true，发布后 reload 持久化）；控制实际位于 Details → Show more → `#altered-content`，不是旧文档所述的独立 Attributes tab；`disclosure.observed=true`。注意：分平台证据的 limitations 说 logged-out watch HTML 未出现 “Altered or synthetic content/How this content was made/containsSyntheticMedia” 字样，而主汇总称 public watch page 显示 AI badge / Made with AI — 两处 evidence 表述冲突；可确定的是 Studio 控制已设置并持久化 `[MEASURED + 记录内冲突]` | oEmbed/watch/watch mobile/embed/RSS/thumbnail HTTP 200（maxres 1280x720 与 cover 匹配）；youtu.be 303 |
| Vimeo | `published` / `verified_public` | https://vimeo.com/1256037858 (`Public`) | Manage 页 Content 主 checkbox=true，Audio=true，Visuals=true（reload 2 次持久化）；捕获 PATCH `metadata.ai_content {audio:true, visual:true}`；公开页显示 “Includes AI” badge（client-rendered，匿名服务端 HTML 无）；`disclosure.observed=true` | oEmbed/public page/thumbnail HTTP 200；player.vimeo.com 401 bot protection；内容分级未设置（Vimeo 警告部分观众不可见） |
| TikTok | `published_public` / `verified_public` | https://www.tiktok.com/@joaov6868/video/7720113335831694598 (`Everyone`) | Studio web toggle aria-checked false→true（[data-e2e="aigc_container"] switch；预览显示 “Creator labeled as AI-generated”）；公开 itemStruct `ShowAIGC=true`, `aigcLabelType="1"`, `IsAigc=false`；匿名 HTML 含 “Creator labeled as AI-generated”；`disclosure.observed=true` | direct page/oEmbed/cover/originCover HTTP 200；playAddr 403 CDN；公开转码 720x1280 而源 1080x1920 |
| X | `published` / `verified_public` | https://x.com/veigapunk/status/2133406922275700815 (`Everyone`) | Composer Content Disclosures → Made with AI menuitemcheckbox false→true；发布前 composer 显示 “Made with AI” chip；匿名 status HTML 内嵌 `content_disclosure.ai_generated_disclosure {ai_generated_detection_source:"UserDeclared", has_ai_generated_media:true}`，meta `digitalsourcetype=trainedAlgorithmicMedia`，渲染 “Made with AI”；`disclosure.observed=true` | status ?s=20 / oEmbed / syndication / video CDN / poster HTTP 200；720x1280 fallback 发布（1080p 716 MB 超默认 512 MB 限制）；composer 无独立 cover 上传控件，自动 poster |
| Pornhub | `operator_required`（not uploaded） | 无 URL | 未观察到表单/控件；`disclosure.observed=false`。阻断：可见年龄/法律自声明 modal `#modalWrapMTubes.ageDisclaimer.isVisibleMTubes`（未点击） + 登录账号 `COVIDadoVIP` 见 `.disabledUploads` “Video and Photo uploads are only available to members of our Model Program and Content Partner Program.”，`input[type=file]`=0，无 metadata 字段/AI 自声明控件；匿名 `/upload` 301→`/login` `[MEASURED: evidence/lunar-publish-pornhub-2026-12-17.json]` | 无公开对象可验证 |

- **文档/证据漂移**（生产决策要注意）：
  - `docs/GENERATION.md:169`：“No upload of a generated asset has been made. The disclosure gate is tested offline only.” 与 2026-12-17 四平台 live publish（带 synthetic cover + UI disclosure 设置及 readback）冲突 `[SOURCE + MEASURED]`。
  - `docs/VERIFICATION.md:5,145-150,208-210` 仍称只有 2026-12-09 两个 YouTube live upload、Vimeo/TikTok/X/Pornhub 无 live upload；与 `README.md:12` 和 `evidence/lunar-publish-2026-12-17.json` 冲突 `[SOURCE + MEASURED]`。
  - `README.md:293-295` 仍写 TikTok/X/Pornhub no upload、Upload of a generated asset None；与 `README.md:12` 及 evidence 冲突 `[SOURCE + MEASURED]`。
  - 结论：这些 stale 声明不代表 CLI 的 API upload 被 live 验证过 — 四平台发布实际走的是 **WebBridge 操作真实浏览器 UI**，而非 `media upload --execute` 或 Data API（`evidence/lunar-publish-2026-12-17.json` 的 `not_claimed` 明确说明）`[MEASURED]`。生产上不要误以为 CLI live upload 已被端到端验证。

## 7. 浏览器面 readiness（实测，2026-12-17 当前状态）

### 7.1 Kimi WebBridge — **未就绪**（`operator_required`, exit 3）

命令与输出 `[MEASURED]`：
```bash
.venv/bin/media --version
# -> media 0.1.0
.venv/bin/media upload webbridge status --platform youtube
# EXIT=3
```
```json
{
  "success": false,
  "code": "operator_required",
  "message": "WebBridge list_tabs failed: no extension connected: the Kimi browser extension was connected to this daemon and dropped (browser closed, machine asleep, or the extension disabled). Ask the user to reopen the browser with the extension enabled, then retry — it reattaches on its own within ~30s. Help: https://www.kimi.com/products/kimi-webbridge (English: https://www.kimi.com/en/products/kimi-webbridge)",
  "action": "list_tabs",
  "daemon_error": {
    "code": "extension_not_connected",
    "message": "no extension connected: the Kimi browser extension was connected to this daemon and dropped (browser closed, machine asleep, or the extension disabled). Ask the user to reopen the browser with the extension enabled, then retry — it reattaches on its own within ~30s. Help: https://www.kimi.com/products/kimi-webbridge (English: https://www.kimi.com/en/products/kimi-webbridge)"
  }
}
```
只读直连 daemon（`curl -sS --max-time 3 http://127.0.0.1:10086/status`，HTTP=200）`[MEASURED]`：
```json
{"extension_connected":false,"extension_id":"","extension_version":"","port":10086,"running":true,"skills":[],"tab_id_arg":true,"update_available":{"current":"v2.0.36","latest":"v2.0.43","command":"kimi-webbridge upgrade"},"uptime_seconds":3256,"version":"v2.0.36"}
```
- 结论：daemon 在跑但浏览器扩展没连上；**WebBridge 四平台 attach 目前全部会被 `operator_required` 阻断**，直到 operator 重开带扩展的浏览器（约 30s 自动重连）`[MEASURED + SOURCE: src/trndsttr_media/clients/webbridge.py:75-97]`。
- 一旦连上，CLI 会实际 attach 到 operator 的真实浏览器会话/标签组（默认 session `trndsttr-media`；不接管用户已有 tab，只开自己的 tab group；`status` 只读 GET + list_tabs 不导航）`[SOURCE: docs/FALLBACKS.md §3]`。

### 7.2 agent-browser — **CLI ready，但隔离会话需 operator 登录**

命令与输出 `[MEASURED]`：
```bash
timeout 25 .venv/bin/media upload agent-browser status --platform youtube
# EXIT=0
```
```json
{
  "success": true,
  "code": "ready",
  "message": "agent-browser present; entry page fetched over HTTP (no browser launch)",
  "platform": "youtube",
  "session": "trndsttr-media-youtube",
  "version": "agent-browser 0.38.2",
  "entry_url": "https://studio.youtube.com/",
  "entry_read": {"chars": 938, "first_line": "# Faça login"},
  "commands": [
    ["agent-browser", "--version"],
    ["agent-browser", "--session", "trndsttr-media-youtube", "--json", "read", "https://studio.youtube.com/", "--max-output", "2000"]
  ]
}
```
- `agent-browser` 在 PATH：`/run/user/1000/fnm_multishells/386874_1797553626000/bin/agent-browser`，`agent-browser 0.38.2` `[MEASURED]`。
- `entry_read.first_line="# Faça login"` 说明目标是登录页（葡萄牙语环境），会话是隔离的、无用户 cookie；实际 attach 前 operator 必须在 headed 窗口里手动登录（文档建议 `--headed --executable-path /usr/bin/chromium`；登录只存于运行中的 session daemon，默认 1h idle 过期）`[MEASURED + SOURCE: docs/FALLBACKS.md §4]`。
- 结论：agent-browser 作为 fallback 可用性比 WebBridge 好（二进制/HTTP 可达），但**不是**已登录就绪；且它不会读取现有浏览器 cookies `[SOURCE: docs/FALLBACKS.md §4]`。

### 7.3 Android（未实测，SOURCE）

- 参考观测：emulator-5590 YouTube 20.10.41 未注册 `ACTION_SEND` video/mp4 handler，`share` 在 push 前即 `unavailable`；`andypip` 不在 PATH `[SOURCE: docs/FALLBACKS.md §5]`。生产不应把 Android 作为默认主路径。

## 8. Live-upload 门槛与 `operator_required` 清单

### 8.1 所有平台的通用门槛

1. **Disclosure 声明与确认**：metadata 必须声明 synthetic_media（字段/值/类型/surface 匹配 profile），live 必须 `--execute --yes --ack-disclosure`；任何未确认 live 请求在 CLI 和 pipeline 两层都 exit 3 `disclosure_unacknowledged` 且不发送 `[SOURCE: docs/FALLBACKS.md:56-79; src/trndsttr_media/upload.py:329-334; src/pipeline/index.ts:743-745,874-876]`。
2. **`--ack-disclosure` 不设置 platform field**：operator 必须自己在页面勾选/选择平台披露控制（或对 YouTube API 传 `--synthetic-media true`），并在发布后读回验证；`synthetic_media.evidence` 永远是 `operator_required` `[SOURCE: common.py:250-263; docs/FALLBACKS.md:78-87]`。
3. **浏览器会话**：
   - WebBridge：先由 operator 重开带扩展的 Chromium（当前 extension_connected=false）→ 确认 daemon status `ready`；然后用真实浏览器里已登录的账号（或让 operator 登录）执行 `inspect`/`attach`；页面跳离平台 host（登录/consent/2FA）→ `operator_required` `[MEASURED + SOURCE]`。
   - agent-browser：headed 登录窗口手动登录；1h idle；不共享 cookie `[SOURCE: docs/FALLBACKS.md §4]`。
4. **工具永远不点击 Create/Upload/Publish，不 patch DOM**：浏览器面成功只到 `attached`（文件写入一个 `input[type=file]`），`publication: "not_asserted"`，`handoff_required` 要求 operator 填 metadata、隐私/受众、设 disclosure 并手动发布 `[SOURCE: docs/FALLBACKS.md:18-19,52-53,87; docs/USAGE.md:799-804]`。
5. **Selector 歧义**：0 个或多个 file input → `selector_required`（exit 3）；YouTube Studio 需 operator 先点 Create → Upload videos 让对话框产生 input；X 有 dialog-scoped selector 需求（页面有 2 个 input，实测用 `[role="dialog"] input[type=file]`）`[SOURCE: docs/FALLBACKS.md §3; MEASURED: evidence/lunar-publish-x-2026-12-17.json]`。
6. **平台政策/受众/权利/同意**（made-for-kids、内容分级、performer consent、TikTok Music Usage Confirmation、AI 自声明等）全部 operator-only `[SOURCE: docs/FALLBACKS.md:51; docs/platforms/*]`。
7. **无自动重试/无自动换 surface**：401/scope/429/quota/网络错误按固定 stop code 停下，由 operator 决定 `[SOURCE: docs/FALLBACKS.md:43-60]`。
8. **Token 安全**：`YOUTUBE_ACCESS_TOKEN` / `VIMEO_ACCESS_TOKEN` 只从 env 读取，不打印；pipeline 子进程只获最小 env 白名单；dry-run 只报告 `token_env_present` `[SOURCE: docs/FALLBACKS.md:39-41; docs/USAGE.md:738-742]`。

### 8.2 分平台 live-upload gates 与 operator 剩余动作

| 平台 | API 路径状态/门槛 | 浏览器路径（WebBridge / agent-browser） | Disclosure 控件与实测 UI | 仍有 `operator_required` 的事项 |
|---|---|---|---|---|
| YouTube | `api`: 需 OAuth client + `YOUTUBE_ACCESS_TOKEN`（scope `youtube.upload` 等）+ 显式 `--synthetic-media true|false`；无 token 时 dry-run/执行均 `unavailable` exit 3（已有报告实测）；配额 bucket 默认 100 uploads/day/project；`privacy` 必须显式传（省略默认 public）；CLI 不负责 thumbnail（`thumbnails.set` 无实现）`[SOURCE: docs/FALLBACKS.md §2, §6.2; docs/platforms/youtube.md]` | 默认 entry `https://studio.youtube.com/`；**当前 WebBridge 扩展断开**；agent-browser 登录页；Studio dialog 需 operator 手动点 Create → Upload videos；attach 只设 FileData input；disclosure 控制当前 UI 在 Details → Show more → `#altered-content`（radio `VIDEO_HAS_ALTERED_CONTENT_YES`），非 Attributes；thumbnail 用 `#file-loader` 单独上传；完成后 operator 填 title/description/20 tags/audience/privacy 并点 Publish `[MEASURED: evidence/lunar-publish-youtube-2026-12-17.json; SOURCE: docs/FALLBACKS.md §6.2]` | `status.containsSyntheticMedia`/Studio AI use = Yes；实测通过 WebBridge UI 设置并 reload 持久化；公开页是否显示 AI badge 记录有冲突（见 §6） | 扩展重连/登录；创建上传对话框；AI use=Yes；made-for-kids=No；隐私 Public；缩略图；发布确认；若要 API 路径则 OAuth token + scope + 配额；任何权利/版权声明 |
| Vimeo | `api`: tus 已实现；需 Vimeo app upload access + token 含 `upload`+`edit` scopes；dry-run 4 个 planned requests；live 需显式 `--privacy`（`anybody/contacts/disable/nobody/password/unlisted/users`）；`--metadata-json` 仅 name/description/privacy/password；失败后 placeholder 保留需 operator 处理；**API 不能设置 AI disclosure** `[SOURCE: docs/FALLBACKS.md §1; existing uploads-dry-run.json]` | entry `https://vimeo.com/upload`；真实浏览器 attach；Manage/Video settings > Content 勾选；tags 逐个 pill 提交；内容分级需手动选（live wave 未设）`[MEASURED: evidence/lunar-publish-vimeo-2026-12-17.json]` | Profile: `Includes AI-generated content that appears real`（web）；实测勾选主框 + Audio + Visuals，PATCH `metadata.ai_content {audio:true, visual:true}`，reload 持久化；公开页 badge 为 client-rendered；API 读只读仅 `metadata.ai_content` | WebBridge 扩展/登录；`upload`+`edit` scope 的 Vimeo token 与 app upload access；内容分级、隐私、AI disclosure 三勾选；tags/描述/cover；发布后读回 |
| TikTok | `api`: `media upload api --platform tiktok` 永远 `unavailable`（Direct Post 需 app 审核 `video.publish`，未审核客户端限 `SELF_ONLY`；inbox draft `video.upload` 需同资格且无 `post_info`）`[SOURCE: docs/FALLBACKS.md §2, §6.5]` | entry `https://www.tiktok.com/tiktokstudio/upload`；web Studio 上传后 caption/cover/who can watch/interactions/copyright check，然后 Post；公开前有 “Content under review” 阶段，review 后才可切 Everyone；`[UNVERIFIED UI]` selectors 会变 `[MEASURED: evidence/lunar-publish-tiktok-2026-12-17.json]` | Profile: `post_info.is_aigc`（api）；实测 Studio web Settings → Show more → `[data-e2e="aigc_container"]` switch aria-checked false→true，预览标签 “Creator labeled as AI-generated”；公开状态 `ShowAIGC=true`, `aigcLabelType="1"`（`IsAigc=false`） | 扩展/登录；Studio caption/cover/privacy；web AI-generated content switch；审核等待与切换 Everyone（或 app 路径 More options）；Music Usage Confirmation/版权检查；不得声称 `post_info.is_aigc` API 已发送 |
| X | `api`: `media upload api --platform x` 永远 `unavailable`（需 user-context token + media.write/tweet.write，未实现；`xurl` 未安装）`[SOURCE: docs/FALLBACKS.md §2; docs/platforms/x.md]` | entry `https://x.com/compose/post`；composer 交互动画/后台 tab 需 focus 才能处理视频（live wave 用 CDP focus emulation）；页面有 2 个 file input，需 dialog-scoped selector；无独立 cover 上传；默认 512MB 限制下 720x1280 fallback 315201712 B 已成功 `[MEASURED: evidence/lunar-publish-x-2026-12-17.json]` | Profile: `made_with_ai`（api）；实测 web composer `Content Disclosures → Made with AI` checkbox，check 后 chip 显示 “Made with AI”，公开 status HTML `has_ai_generated_media:true` + `UserDeclared` + `trainedAlgorithmicMedia` | WebBridge 扩展/登录；正文/话题；Content Disclosures → Made with AI（**不要仅依赖旧的“无 UI toggle”文案**）；确认 720p 文件满足账号大小限额；点击 Post；发布后公开 status 验证 |
| Pornhub | `api`: 无公开上传 API → `unavailable`；无 `ENTRY_URLS`，webbridge 需 operator 提供 `--entry-url` `[SOURCE: platforms/pornhub.json; common.py:38-45]` | 需登录的 verified creator web uploader（`https://www.pornhub.com/upload`）；当前账号 `COVIDadoVIP` 见年龄/法律 modal + `.disabledUploads`（Model Program/Content Partner Program only），0 file input，匿名 301→/login `[MEASURED: evidence/lunar-publish-pornhub-2026-12-17.json]` | Profile: `AI-generated content self-declaration (upload form)` = `"fully or partially AI-generated"`（web）；精确 label/option 未公开，live wave 未见到任何 AI 控件（因上传器不可达） | operator 必须是已验证 Model Program/Content Partner 创作者；接受年龄/法律声明；performer ID/release/consent 与 2257/权利声明；读取 live 上传表单并选择 AI self-declaration；发布后 modality 审核；当前账号无自服务上传路径 |
| Spotify | 无音频上传 API/无 artist 音频上传页；`media upload api/webbridge/agent-browser/android` 对音频均为 `operator_required`/`unavailable`；唯一路径是 `media release` 构建 distributor 包（FLAC + 3000x3000 cover + release.csv + SHA256SUMS）`[SOURCE: docs/FALLBACKS.md §6.3; docs/platforms/spotify.md]` | entry `https://artists.spotify.com/providers`（distributor 入口），无 file input → `selector_required`/`operator_required`；没有音频附件面 `[SOURCE: docs/FALLBACKS.md §6.3]` | `surface:none`，无 Spotify 字段；AI credits 经 distributor 上传（beta，部分 distributor，按角色） | operator 在 distributor portal 完成登录/2FA/税与权利声明/上传包/提交/跟踪分发；任何 Spotify AI credits 由 distributor 侧填写；CLI 无法提交或读回 |

### 8.3 当前 5 个指定 dry-run 的直接生产结论

- 五条命令均**可以安全干跑且全部通过**（exit 0 `dry_run`，无网络发送）`[MEASURED]`。
- 真正发起 live 之前仍缺：
  1. WebBridge 扩展重连（当前断开）或 agent-browser 手动登录（当前登录页）。
  2. operator 逐平台确认/设置 AI disclosure：YouTube Studio AI use=Yes（Details → Show more → AI use）；Vimeo Content 三勾选（主+Audio+Visuals）；TikTok Studio AI-generated content toggle；X composer Content Disclosures → Made with AI（**并保留正文 AI 文字说明**，因为 CLI `operator_step` 仍提示只写正文，实际 UI 可勾选）。
  3. X 使用 720x1280 fallback 文件（315201712 B）而非 1080p 716025555 B 文件（默认账号 512 MB 上限；dry-run 不拦截）。
  4. 发布后在页面上完成 title/description/tags/cover/audience/privacy 等 UI 字段，并由 operator 点击发布；工具不点发布、不声明 publication。
  5. 对公开 URL 做匿名/登录态 readback 验证 disclosure 与正文（可复用 `evidence/lunar-publish-*` 的方法与 logs）。

## 9. 对下一部作品（“DAWN OF THE PLANET OF THE AGENTS”）的制作建议（本车道视角）

1. **先用当前 CLI 重跑 dry-run 报告**：修正 `uploads-dry-run` 过期 YouTube `operator_step`；并把 X 的 720p fallback 纳入默认 plan `[MEASURED 依据 §3.5/§4.5]`。
2. **Disclosure 作为必过 gate**：任何生成的 cover/thumbnail/VFX/SFX 都经 `media metadata --generated <sidecar>` 写入声明并检查 profile 匹配；live 前必须 `ackDisclosure:true`；发布后按平台逐项读回（YouTube Studio AI use、Vimeo Content checkbox + `metadata.ai_content`、TikTok `ShowAIGC/aigcLabelType` + 可见标签、X `has_ai_generated_media` + “Made with AI”）。把“新巨石手柄”画进 cover 后，旧的 `out/lunar-spellcast` 声明/校验不能直接复用，需重新生成并重新验证 `[INFERENCE]`。
3. **优先使用已实测可用的表面组合**：
   - 若用户真实 Chromium 已登录并重连 WebBridge：四平台 WebBridge（与 2026-12-17 live wave 相同的路线）最快且能复用账号登录；注意扩展当前断开，必须先由 operator 重开浏览器。
   - 若 WebBridge 不可用：agent-browser fallback 可用（0.38.2），但需要 headed window 手动登录，且没有持久登录态；只能作为单次会话 fallback。
   - API 只在有 OAuth 凭证时作为 Vimeo/YouTube 替代；Vimeo API 无法写 AI disclosure（仍需 web 手动勾选）；YouTube API 必须显式 `--synthetic-media true`。
4. **Pornhub 不是默认可发布目标**：当前账号被 Model Program/Content Partner 资格与年龄法律模态双重阻断；如作品要求 Pornhub，需要先解决账号资格/合规/同意，且表单 AI 自声明 label 未文档化需现场读取。
5. **品牌合规**：片中“巨石手柄”意象不得出现 Sony/PlayStation/DualSense 字样/logo；任何标题/描述/标签/封面文本都避免商标词，采用原创 “obsidian monolith controller” 等表述；披露仍按合成媒体验证。

## 10. 剩余未知 / 未执行项（诚实边界）

- 未执行任何 live upload（无 `--execute`、无 `execute:true`）；因此 5 个 dry-run 之外的 live transport 行为（尤其当前 WebBridge 断开状态重连后的表现、agent-browser 登录后的实际操作、CLI `--execute --yes --ack-disclosure` 的实际 payload 与平台返回）均未在本轮复测 `[未实测]`。
- WebBridge 扩展断开的根本原因（浏览器关闭/扩展禁用/机器睡眠）未知；仅测得 `extension_connected:false` 和错误提示 `[MEASURED]`。
- 未实际运行 `opdomp_pipeline` 的 `execute:true`（按 READ-ONLY 规则禁止），`disclosure_unacknowledged` 的 pipeline 拒绝路径来自源码/文档 `[SOURCE]`，CLI 层同样未触发 live `execute` `[SOURCE]`；已有 `docs/USAGE.md:773-778` 记录此前实测过 `media 0.1.0` 的 `disclosure_unacknowledged`。
- X 社区记录中 “No documented UI toggle” 与实测 “Content Disclosures → Made with AI” 的冲突尚未回写到 `platforms/x.json` / `common.py` `operator_step`（本车道只读，未改仓库）；TikTok profile note 的 “no web Studio toggle documented” 同理 `[MEASURED vs SOURCE]`。
- YouTube 公开页 AI badge 的主汇总与分平台 limitations 记录存在内部矛盾（见 §6），未重开浏览器复核；Studio AI use=Yes 的持久化记录明确 `[MEASURED via evidence files]`。
- Pornhub 上传表单及 AI self-declaration 控件从未渲染（账号资格阻断），其精确 label/option 与 live 上传上限仍 `operator_required/unavailable` `[MEASURED: evidence/lunar-publish-pornhub-2026-12-17.json]`。
- Spotify distributor 交付、AI credits 收集均未实测；没有凭证/账号操作 `[SOURCE: docs/platforms/spotify.md]`。
- 未检查/未修改任何其他车道报告或共享文件；未执行 `git` commit/push；未产生临时文件（`/fast/scratch/dawn/tmp/` 为空目录，如存在）。

## 11. 命令与退出码清单（EVIDENCE LOG）

| 命令/调用 | 退出码 / 结果 | 关键输出 |
|---|---|---|
| `.venv/bin/media --version` | 0（背景任务完成） | `media 0.1.0` |
| `.venv/bin/media upload webbridge status --platform youtube` | **3** | `operator_required`；`list_tabs` failed: extension_not_connected（详见 §7.1） |
| `curl -sS --max-time 3 http://127.0.0.1:10086/status` | 0（HTTP 200） | `extension_connected:false`, `running:true`, `version:"v2.0.36"`, `update_available.latest:"v2.0.43"` |
| `timeout 25 .venv/bin/media upload agent-browser status --platform youtube` | **0** | `code:"ready"`, `agent-browser 0.38.2`, entry read 938 chars `# Faça login` |
| `opdomp_pipeline {step:"upload", platform:"youtube", transport:"webbridge", ..., ackDisclosure:true}` | **0 / `dry_run`** | §4.1；含 `--ack-disclosure`，无 `--execute` |
| `opdomp_pipeline {step:"upload", platform:"youtube", transport:"agent-browser", ..., ackDisclosure:true}` | **0 / `dry_run`** | §4.2 |
| `opdomp_pipeline {step:"upload", platform:"vimeo", transport:"webbridge", ..., ackDisclosure:true}` | **0 / `dry_run`** | §4.3 |
| `opdomp_pipeline {step:"upload", platform:"tiktok", transport:"webbridge", ..., ackDisclosure:true}` | **0 / `dry_run`** | §4.4 |
| `opdomp_pipeline {step:"upload", platform:"x", transport:"webbridge", ..., ackDisclosure:true}`（720p） | **0 / `dry_run`** | §4.5 |
| `opdomp_pipeline {step:"upload", platform:"youtube", transport:"webbridge", ...}`（无 ackDisclosure） | **0 / `dry_run`** | message 追加 `; add --ack-disclosure to acknowledge the synthetic-media operator step`，acknowledged=false |
| `.venv/bin/media upload webbridge attach --platform vimeo --file <youtube.mp4> --metadata-file <youtube.metadata.json>`（故意平台错配） | **2 / `invalid_arguments`** | `declared synthetic media needs a known, matching platform` |
| `.venv/bin/media upload webbridge attach --platform x --file out/.../lunar-spellcast-x.mp4 --metadata-file .../x.metadata.json --ack-disclosure`（1080p） | **0 / `dry_run`** | 716025555 B；证明 dry-run 不做平台体积上限校验 |
| `jq '.generation.disclosure' platforms/*.json` | 0 | §2 表格 |
| `jq ... out/lunar-spellcast/deliverables/*/metadata/*.json` / `cover/*.generation.json` | 0 | metadata 均声明（pornhub null）；4 个 cover `synthetic:true` |
| 读取 `evidence/lunar-publish-*.json` | 0（文件存在/可读） | 4 平台 published/verified_public + disclosure readback；pornhub operator_required |
| `git status --short`（只读检查） | 0（无输出） | 仓库工作树无未提交改动 |

## 12. 关键参考（SOURCE 索引）

- 平台披露 profiles：`platforms/{youtube,vimeo,tiktok,x,pornhub,spotify}.json` 的 `generation.disclosure`（行号见 §2）。
- Upload 表面与 fallback 总则：`docs/FALLBACKS.md`（尤其 26-90 行：输出/退出码/stop triggers/disclosure gate；92-151 行 Vimeo API；§3 WebBridge；§4 agent-browser；§6 music）。
- Disclosure 实现：`src/trndsttr_media/clients/common.py:175-264`（operator_step / build_disclosure）；`src/trndsttr_media/upload.py:300-342`（execute_upload gate）；`src/trndsttr_media/upload.py:416-470`（YouTube API synthetic flag）。
- opdomp 包装器：`/home/vgpnk/.omp/plugins/node_modules/opdomp/src/pipeline/index.ts:743-745,760-779,795-911`; 文档 `/home/vgpnk/.omp/plugins/node_modules/opdomp/docs/USAGE.md:600-807`（pipeline params, wrapper behaviors, disclosure rule, per-service sequences）。
- 实测 live 记录：`evidence/lunar-publish-2026-12-17.json` 及 `evidence/lunar-publish-{youtube,vimeo,tiktok,x,pornhub}-2026-12-17.json`；`out/lunar-spellcast/publish/{youtube,vimeo,tiktok,x}/logs/` 与 `shots/`。
- 平台 playbooks：`docs/platforms/{youtube,vimeo,tiktok,x,pornhub,spotify}.md`；`docs/GENERATION.md:127-139`；`README.md:178-205,224-265`。
- 已有（部分过期）报告：`out/lunar-spellcast/reports/uploads-dry-run.json`（2026-12-17T03:25:54Z，YouTube `operator_step` 旧文案）。
