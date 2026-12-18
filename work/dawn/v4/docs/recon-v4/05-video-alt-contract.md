# 05 · 视频备选模型契约实测：Seedance 2.5 Flash / Wan 3.0 / HappyWan / HappyWan Prime

- lane: `ReconVideoAlt` · 日期: 2026-12-18 · 范围: 只读仓库 + `opdomp_models`（4 次顺序调用）+ `opdomp_video` `dryRun:true`（全部免费、无上传、无任务、无付费生成）
- 证据标签: **MEASURED** = 本 lane 工具实测输出；**SOURCE** = 仓库内已有文件/文档；**INFERENCE** = 基于实测契约的推断
- 原始 dryRun 记录: `/fast/scratch/dawn-v4/tmp/ReconVideoAlt/dryruns.json`（31 条 dryRun + 4 份 schema 关键字段）
- 安装记录: 无任何工具安装/更新；未写入 repo/out/work。

## 1. 结论速览（先看这里）

| 需求 | 首选 | 依据（MEASURED） |
|---|---|---|
| **21:9 宽银幕 1080p 正片** | **`happywan-prime`** | 21:9 + 1080p + 2–45 s + ≤5 图参考（含 first/last frame）+ 1 视频/1 音频参考 + `generate_audio` 全部 dryRun 通过；唯一能 45 s 单镜头 21:9 1080p 的模型 |
| **长镜头（>10 s 到 45 s）** | **`happywan-prime`** | 30 s、45 s 21:9 1080p dryRun PASS；46 s 被拒。`wan3.0-video` / `happywan` 仅 2–10 s（30 s/45 s 均 `unsupported model option`）；`doubao-seedance-2-5-flash-261115` 虽 4–30 s 但最高 720p |
| **人群/舰桥战争大场面** | **长镜头用 `happywan-prime`；多参考资产锁定用 `happywan`** | `happywan-prime` 45 s 21:9 1080p + 5 图/1 视频/1 音频参考（总输入 ≤5）；`happywan` schema 放开到 50 图/10 视频/10 音频、`max_total_inputs:70`（6 图 dryRun PASS，实测超 2026-12-11 旧目录的 5 图上限），但单段仅 10 s；`wan3.0-video` 是 10 s/5 参考/总输入 ≤5 的短版（5 图+1 视频+1 音频被拒 `too many reference inputs`）；Seedance Flash 只能 720p，适合预算 previz |
| **原生对白/同步音** | **`happywan-prime`（1080p 长镜头）；`happywan`（多音频参考）** | 四模型均发布 `generate_audio: boolean`、`audios` 参考与 `omni_reference_task_type`(auto/reference/edit/extend)。`happywan-prime` 唯一同时具备 21:9 1080p + 45 s + 5 图 + 1 音频参考；`happywan` schema 支持 10 个音频参考（但 10 s）；Seedance Flash 支持音频参考但 720p 封顶。对白同步/音质无法用 dryRun 证明，见 §5 |
| **预算 previz / 分镜动态** | **`doubao-seedance-2-5-flash-261115`** | 4–30 s、21:9、`generate_audio`、图/视频/音频参考齐备；但分辨率 enum 只有 `480p`/`720p`（21:9 1080p dryRun 直接拒绝），token 计费描述 `$4.3–$7/1M tokens` |

**一句话**：四者中 `happywan-prime` 是唯一覆盖「21:9 + 1080p + 45 s 长镜头 + 首尾帧 + 音频参考 + 原生音频」的模型，应作为 21:9 宽银幕正片、长镜头、舰桥战争长调度与原生对白的主力；`happywan` 以「超多参考（schema 50 图/10 视频/10 音频）+ 10 s 上限」补足多角色/多 plate 锁定；`wan3.0-video` 是 `happywan-prime` 的 10 s 短版备胎；Seedance 2.5 Flash 仅用于 720p previz/预算段。

## 2. 四模型契约对照（MEASURED：`opdomp_models model:"<id>"`，2026-12-18）

调用方式：顺序 4 次 session 工具调用 `opdomp_models({model})`，每次只读一个模型，无并发。四个 id 均存在且 `kind:"video"`、`endpoint: /api/v1/media/videos/tasks`。

| 字段 | `doubao-seedance-2-5-flash-261115` | `wan3.0-video` | `happywan` | `happywan-prime` |
|---|---|---|---|---|
| name / desc | Seedance 2.5 Flash；"Fast, budget-friendly 480p/720p text-to-video and image-to-video (4–30s, up to 1 reference image, token-billed $4.3–$7/1M tokens)." | Wan 3.0；desc 空 | HappyWan；desc 空 | HappyWan Prime；desc 空 |
| `duration` enum | **4..30**，default 5 | **2..10**，default 5 | **2..10**，default 5 | **-1 + 2..45**；endpoint default `-1`，capabilities default `5` |
| `resolution` enum | **480p, 720p**（default 720p） | **480p, 720p, 1080p**（default 480p） | **480p, 720p, 1080p**（default 480p） | **480p, 720p, 1080p**（default 480p） |
| `ratio` enum | 16:9, 4:3, 1:1, 3:4, 9:16, 21:9, adaptive（default 16:9） | adaptive, 21:9, 16:9, 4:3, 1:1, 3:4, 9:16（default adaptive） | 同 wan3.0-video（default adaptive） | 同 wan3.0-video（default adaptive） |
| `images[].role` | **first_frame, reference**（无 last_frame） | first_frame, **last_frame**, reference | first_frame, **last_frame**, reference | first_frame, **last_frame**, reference |
| `images` max | **1** | **5** | **50** | **5** |
| `videos` max | endpoint schema 为 array（无 maxItems） | 1 | **10** | 1 |
| `audios` max | endpoint schema 为 array（无 maxItems） | 1 | **10** | 1 |
| `max_total_inputs` | 未发布 | **5** | **70** | **5** |
| `allow_standalone_last_frame` | 未发布 | **false** | **false** | **false** |
| `supports_watermark` | 未发布（无 watermark 参数） | true | true | true |
| `generate_audio` | boolean | boolean | boolean | boolean |
| `omni_reference_task_type` | auto / reference / edit / extend | 同左 | 同左 | 同左 |
| `seed` / negative prompt | 未发布（`seed:42` dryRun → `AMR invalid_arguments: model does not publish seed`） | 同左 | 同左 | 同左 |
| 上传限制 | 图 30 MiB (webp/jpeg/png)，视频 200 MiB (mp4/quicktime)，音频 15 MiB (wav/mpeg) | 图 30 MiB（jpeg/png/webp/**bmp**），视频 200 MiB，音频 15 MiB | 同 wan3.0-video | 同 wan3.0-video |
| 其他 capabilities | `max_input_images:1` | `concurrency_slot_ttl_seconds:1800` | `concurrency_slot_ttl_seconds:1800` | `concurrency_slot_ttl_seconds:1800` |

注：
- `happywan-prime` 的 `-1` 是 endpoint 参数默认哨兵；省略 `durationSeconds` 时 dryRun body **不含 `duration` 字段**（实测），但为避免上游按 `-1` 语义歧义处理，生产请求必须显式传正整数秒（与旧 bible 一致，SOURCE）。
- Seedance Flash 的 `ratio` 字段 description 明确："When images includes a first_frame or last_frame, omit ratio or set it to adaptive (output follows the first-frame image ratio)." 实测 `first_frame + 16:9` 被拒，`first_frame + adaptive` 通过（见 §3）。
- 旧仓库快照 `catalog/generation.json`（2026-12-11）中 `happywan` 记录为 `2..30`、5 图/1 视频/1 音频、`max_total_inputs:5`，与本次 live schema（`2..10`、50 图/10 视频/10 音频、`max_total_inputs:70`）**不一致**（SOURCE vs MEASURED，见 §5）。

## 3. dryRun 实测矩阵（MEASURED：`opdomp_video {..., dryRun:true}`，全部 `"dryRun": true`、无 upload/POST/job）

说明：dryRun 是工具侧对目录 schema 的本地校验，返回 `route`、`body`、`uploads`（仅本地路径，未上传）。成功时 `body` 字段与传入参数一一对应；失败时报 `AMR invalid_arguments: <原因>`。测试参考图用工作区已有文件（只读）：`out/lunar-spellcast/assets/images/lunar-cover-youtube.png`（first）、`.../lunar-cover-tiktok.jpg`（last）；视频/音频参考用 `out/dawn-of-the-planet-of-the-agents/assets/video/shot-02-reveal-kling.mp4`、`.../assets/v3/audio/heartbeat-38hz-52to40.wav`。

### 3.1 `happywan-prime`

| 请求参数 | 结果 | 观察到的 body / 错误 |
|---|---|---|
| 21:9, 1080p, 10 s, `generateAudio:true` | **PASS** | `{duration:10, ratio:"21:9", resolution:"1080p", generate_audio:true}` |
| 21:9, 1080p, 30 s, `generateAudio:true` | **PASS** | `{duration:30, ratio:"21:9", resolution:"1080p", generate_audio:true}` |
| 21:9, 1080p, 45 s, `generateAudio:true` | **PASS** | `{duration:45, ratio:"21:9", resolution:"1080p", generate_audio:true}` |
| 46 s | **FAIL** | `AMR invalid_arguments: unsupported model option` |
| 16:9, 1080p, 10 s, `references:[first_frame,last_frame]`, `generateAudio:false` | **PASS** | `images:[{role:"first_frame",asset_id:"$upload:0"},{role:"last_frame",asset_id:"$upload:1"}], duration:10, ratio:"16:9", resolution:"1080p", generate_audio:false` |
| 21:9, 1080p, 10 s, first+last frame | **PASS** | 同构，`ratio:"21:9"`（不像 Kling 拒绝 21:9+frames，SOURCE bible 对 Kling 的限制不适用于此模型） |
| 单独 `last_frame`（16:9, 5 s, 1080p） | **PASS（仅 dryRun）** | dryRun 放行；但 capabilities `allow_standalone_last_frame:false`，dryRun 不校验该能力位，提交时仍应视为不可用（见 §5） |
| 6 张 `reference` 图 | **FAIL** | `AMR invalid_arguments: too many image references`（max 5） |
| 省略 `durationSeconds`（21:9, 1080p） | **PASS** | body 无 `duration` 字段（不物化默认值） |
| `seed:42` | **FAIL** | `AMR invalid_arguments: model does not publish seed` |

### 3.2 `happywan`

| 请求参数 | 结果 | 观察到的 body / 错误 |
|---|---|---|
| 21:9, 1080p, 10 s, `generateAudio:true` | **PASS** | `{duration:10, ratio:"21:9", resolution:"1080p", generate_audio:true}` |
| 21:9, 1080p, 30 s | **FAIL** | `AMR invalid_arguments: unsupported model option` |
| 21:9, 1080p, 45 s | **FAIL** | `AMR invalid_arguments: unsupported model option` |
| 16:9, 1080p, 10 s, first+last frame | **PASS** | `images[first_frame,last_frame], duration:10, ratio:"16:9", resolution:"1080p"` |
| 6 张 `reference` 图（21:9, 1080p, 10 s） | **PASS** | `images[0..5]` 全部 `role:"reference"`；验证 schema 50 图上限可过工具校验（上游是否接受 50 图未测，见 §5） |
| 1 图 + 1 视频 + 1 音频 + `omniReferenceTaskType:"reference"`（21:9, 1080p, 10 s, `generateAudio:true`） | **PASS** | `omni_reference_task_type:"reference"`, `images:[1]`, `videos:[{asset_id:"$upload:1"}]`, `audios:[{asset_id:"$upload:2"}]`, `duration:10`, `ratio:"21:9"`, `resolution:"1080p"`, `generate_audio:true` |

### 3.3 `wan3.0-video`

| 请求参数 | 结果 | 观察到的 body / 错误 |
|---|---|---|
| 21:9, 1080p, 10 s, `generateAudio:true` | **PASS** | `{duration:10, ratio:"21:9", resolution:"1080p", generate_audio:true}` |
| 21:9, 1080p, 30 s | **FAIL** | `AMR invalid_arguments: unsupported model option` |
| 21:9, 1080p, 45 s | **FAIL** | `AMR invalid_arguments: unsupported model option` |
| 16:9, 1080p, 10 s, first+last frame | **PASS** | `images[first_frame,last_frame], duration:10, ratio:"16:9", resolution:"1080p"` |
| 21:9, 1080p, 10 s, first+last frame | **PASS** | `images[first_frame,last_frame], ratio:"21:9"` |
| 5 图 + 1 视频 + 1 音频（7 个输入） | **FAIL** | `AMR invalid_arguments: too many reference inputs`（`max_total_inputs:5` 被强制执行） |

### 3.4 `doubao-seedance-2-5-flash-261115`

| 请求参数 | 结果 | 观察到的 body / 错误 |
|---|---|---|
| 21:9, **1080p**, 10 s, `generateAudio:true` | **FAIL** | `AMR invalid_arguments: unsupported model option`（resolution enum 只有 480p/720p） |
| 21:9, 720p, 10 s, `generateAudio:true` | **PASS** | `{duration:10, ratio:"21:9", resolution:"720p", generate_audio:true}` |
| 21:9, 720p, **30 s**, `generateAudio:true` | **PASS** | `{duration:30, ratio:"21:9", resolution:"720p", generate_audio:true}` |
| 45 s | **FAIL** | `AMR invalid_arguments: unsupported model option` |
| 16:9, first+last frame | **FAIL** | `AMR invalid_arguments: too many image references`（images max 1） |
| 单张 `last_frame` | **FAIL** | `AMR invalid_arguments: model does not publish image role last_frame` |
| 单张 `first_frame` + `aspectRatio:"16:9"` | **FAIL** | `AMR invalid_arguments: request does not satisfy the selected model's input schema` |
| 单张 `first_frame` + `aspectRatio:"adaptive"`（720p, 10 s） | **PASS** | `images:[{role:"first_frame",...}], duration:10, ratio:"adaptive", resolution:"720p"` |
| 1 图 + 1 视频 + 1 音频 + `omniReferenceTaskType:"reference"`（21:9, 720p, 10 s, `generateAudio:true`） | **PASS** | `omni_reference_task_type:"reference"`, `images[1]`, `videos[1]`, `audios[1]`, `duration:10`, `ratio:"21:9"`, `resolution:"720p"`, `generate_audio:true` |

## 4. 仓库内历史 live 证据（SOURCE，非本 lane 运行；本 lane 未做付费调用）

- `evidence/opd-andypip-demo-2026-12-17.json`（`model_sweep.runs`）：
  - `happywan` **succeeded**：output `992x432`（≈21:9，480p 档）、`5.041667 s`、`2,061,418 bytes`；`started_at 01:25:11.548Z → finished_at 01:31:56.749Z` = **405.2 s 墙钟 / 5 s 片段**（≈81 s/output-s，含排队）。
  - `doubao-seedance-2-5-flash-261115` **failed**：`HTTP 402 quota_exceeded`（01:24:00.680→01:25:11.547，70.9 s），无 task/asset。
  - `wan3.0-video` **failed**：`HTTP 402 quota_exceeded`（01:43:51.630→01:44:58.831，67.2 s），无 task/asset。
  - 同 sweep 对照：`magi-2` 1920x1080 5.2 s 成功，墙钟 342.9 s（≈66 s/output-s）；`kling-4.5-preview`、`wan-2.7`、`doubao-seedance-2-5-260628` 均 402。
- `evidence/generation-unlimited-2026-12-11.json` / `research/opendesign/live-unlimited-2026-12-11.md`：`happywan` 5 s 480p 成功（854x480, 24 fps, 5.04 s, H.264+AAC, 2,283,739 bytes, task `d672e1c7-7a6b-40f3-87d0-b01cf5ee76e3`）；`doubao-seedance-2-5-flash-261115` 4 s 480p 被 429 `tier_limit_exceeded` 拒绝（operator_required）。
- v3 侧车（SOURCE）：`doubao-seedance-2-5-260628`（非 Flash）12 s 16:9 1080p `generate_audio:true` 成功，03:06:57Z→03:09:04Z = 127 s（≈10.6 s/output-s）；`kling-4.5-preview` 10 s adaptive 1080p 03:06:57Z→03:10:32Z = 215 s（≈21.5 s/output-s）。说明 Flash/wan/happywan 当前 402 是账号额度问题而非 schema 问题。
- 旧 bible（SOURCE `work/dawn/drive-v2/core/DAWN_DIRECTION_BIBLE.md:485`）称 `wan3.0-video-prime` 为 2–30 s、`happywan-prime` 到 45 s、21:9，$0.28/s at 1080p；其中 `happywan-prime` 45 s/21:9 本次已 MEASURED 确认，`wan3.0-video-prime` 因本 lane `opdomp_models` ≤4 次上限未查询，仍为未验证 SOURCE。

## 5. 缺口与风险

1. **dryRun ≠ 可提交/可出片**（MEASURED 限制）：dryRun 只做本地 schema 校验。`happywan-prime` 单独 `last_frame` dryRun PASS，但 capabilities `allow_standalone_last_frame:false`，实际提交仍可能被拒——v4 一律发 `first_frame + last_frame` 成对，或 `reference`。
2. **上游额度/可用性未验证**：最近 live 证据（2026-12-17）中 Seedance Flash 与 `wan3.0-video` 均 HTTP 402，`happywan` 成功但 480p 5 s 用了 405 s 墙钟。本 lane 无付费调用，`happywan-prime` / `wan3.0-video` / Seedance Flash 的当前可用性需 v4 付费波次首个探针确认。
3. **`happywan` 50 图/10 视频/10 音频是 schema 声明**：dryRun 只实测到 6 图通过、未验证上游对 50 图/10 视频的真实接受度与耗时/计费；`max_total_inputs:70` 未在 dryRun 边界实测。v4 先用 6–10 图小样验证。
4. **目录漂移**：`catalog/generation.json`（2026-12-11）的 `happywan` 条目已过期（2..30、5 图/1 视频/1 音频、max_total_inputs 5），且无 `happywan-prime` / `wan3.0-video` / `wan3.0-video-prime` 条目；`src/trndsttr_media/clients/amr.py` 的 `generate_video` 固定选 `min(resolutions)`（即 480p）、单参考只发 `first_frame`、多参考只发 `reference`，不支持 `last_frame`、`generate_audio`、视频/音频参考、`omni_reference_task_type`、`watermark`；`cli.py` 的 `generate video` 无 `--resolution/--aspect/--generate-audio`，且 `platforms/*.json` 无 21:9 clip 目标（只有 16:9 / 9:16）。**本地 `media generate video` 目前无法产出 21:9 1080p。**
5. **无 seed / 无 negative prompt**（MEASURED：四模型均 `seed` 未发布；schema 无 negativePrompt）。跨镜头连续性只能靠参考图/首尾帧与 plate。
6. **默认值陷阱**：`happywan-prime` endpoint default `-1`、capabilities default `5`；`wan3.0-video`/`happywan` default resolution `480p`、default ratio `adaptive`。生产调用必须显式传 `durationSeconds`/`resolution`/`aspectRatio`，不要依赖默认。
7. **音质/口型同步/对白质量未测**：`generate_audio` 仅证明参数可发；对白清晰度、口型、音画同步需 v4 用带对白 prompt 的付费探针实测。
8. **`wan3.0-video-prime` 未查**：bible 提及其 2–30 s、≤5 refs、21:9；本 lane 的 4 次 `opdomp_models` 配额已全部用于指定四模型，未验证其 schema，不应把 `wan3.0-video`（2–10 s）当成 prime。

## 6. 对 v4 制作波次的可执行建议

1. **21:9 宽银幕正片主线**：用 `happywan-prime`，显式 `aspectRatio:"21:9"`、`resolution:"1080p"`、`durationSeconds` 10–45、`generateAudio:true`；长镜头（10–45 s）直接单次生成，不要拼接 10 s 段（`wan3.0-video`/`happywan` 上限 10 s）。每镜头 ≤5 图参考（first/last frame 成对或 reference），1 视频 + 1 音频参考计入 5 个总输入上限。
2. **人群/舰桥战争**：
   - 长调度（15–45 s、21:9 1080p）→ `happywan-prime`（≤5 参考：主 plate + 角色/舰桥参考 + 1 音频参考；首尾帧锁构图）。
   - 多角色/多 plate 密集镜头（≤10 s）→ `happywan`（schema 50 图/10 视频/10 音频），先做 6–10 图小样验证上游接受度与墙钟，再放量；注意 10 s 上限与 21:9 1080p 可配。
   - 短参考镜头（≤10 s，≤5 参考）→ `wan3.0-video`（与 `happywan-prime` 同族契约，可作降级备胎）。
3. **原生对白**：对白长镜头用 `happywan-prime`（1080p 21:9/16:9 + 45 s + 音频参考 + `generate_audio:true`）；需要多音频参考/环境声叠层时用 `happywan`（≤10 s）；对白预算 previz 用 Seedance 2.5 Flash（720p，`generate_audio:true`）。若需 16:9 1080p 纯对白中景且不需 21:9，可对比 `wan-2.7`（bible：≤15 s、1080p、$0.15/s，SOURCE）与 `doubao-seedance-2-5-260628`（v3 已验证 1080p 音频，SOURCE）。
4. **Seedance 2.5 Flash 定位**：只做 720p/480p previz、animatic、预算段；21:9 可用但 1080p 会被拒；有 first_frame 时 `aspectRatio` 必须 `adaptive` 或省略（实测 16:9 被拒）。4–30 s 是其相对 `wan3.0-video`/`happywan` 的唯一时长优势。
5. **首尾帧规则**：`happywan-prime`/`wan3.0-video`/`happywan` 支持 16:9 与 21:9 直接配 first+last frame（实测 PASS）；Seedance Flash 无 last_frame 且最多 1 图。不要单独发 `last_frame`（`allow_standalone_last_frame:false`）。
6. **本地管线改造点（给 ReconPipelineCLI / Main）**：v4 若要走 `media generate video`，需扩展 `AMRClient.generate_video`/CLI 支持显式 `--resolution`（现固定 `min(resolutions)`=480p）、`--aspect`、`--generate-audio`、`--last-frame`/角色化参考、视频/音频参考、`omni_reference_task_type`；或 21:9 正片直接走 `opdomp_video` 工具。同步刷新 `catalog/generation.json`（happywan 过期、缺 happywan-prime/wan3.0-video/wan3.0-video-prime）。
7. **成本与墙钟预算**：`happywan-prime` 价格未在 `opdomp_models` 输出中给出（bible SOURCE：$0.28/s at 1080p）；按 405 s 墙钟 / 5 s（happywan 480p，SOURCE 2026-12-17）与 127 s / 12 s（seedance 2.5 1080p，SOURCE v3）估算，45 s 1080p 单镜头可能需 10–40+ 分钟墙钟，v4 调度需并发槽（`concurrency_slot_ttl_seconds:1800`）与超时（≥30 min）规划；先跑 1 条 5 s 1080p 21:9 探针确认当前额度与真实耗时再放量。
