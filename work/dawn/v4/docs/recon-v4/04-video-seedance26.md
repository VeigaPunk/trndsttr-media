# 04 — Seedance 2.6 vs Seedance 2.5（DAWN v4 视频模型实证对照）

> 侦察：2026-12-18，lane `ReconVideoSeedance26`。只读 repo/out/work；仅写本报告与 `/fast/scratch/dawn-v4/tmp/ReconVideoSeedance26/{pubcat.json,seedance_pub.json}`。
> 纪律：零付费生成、零上传。全部证据来自 `opdomp_models`（3 次，串行，≤4）+ `opdomp_video dryRun:true`（30 次，串行；无 POST/file/state/job）+ 公开 catalog GET + 本地只读 `stat/ffprobe/jq`。
> 标签：**MEASURED**（本 lane 实际工具/命令返回）、**SOURCE**（file:line / schema 字段）、**INFERENCE**（明确推断）。

## 1. 核心发现（Findings）

1. **`doubao-seedance-2-6-261215`（Seedance 2.6）已 live 且 entitled**（`opdomp_models model:"<id>"` 成功；public join `entitled:true`）。`source:"public"` 视频行 11 个（10 entitled + `happywan-lite` `entitled:false`）。**MEASURED**
2. **2.6 最大增量是原生 4K**：`resolution` 枚举 `["720p","1080p","4K"]`，dryRun 在 12s 与 30s 均接受 `"4K"`；2.5 同请求被拒 `AMR invalid_arguments: unsupported model option`。2.5 仍为 `["720p","480p","1080p"]`。**MEASURED**
3. **引用容量 2.6 全面放开**：`images` ≤30、`videos` ≤10、`audios` ≤10、`max_total_inputs` 50；角色 `first_frame|last_frame|reference`；2 张 reference 图与 `first_frame+reference+last_frame`（省略 ratio）均 dryRun 接受；11 个 videoReferences 被拒 `too many video references`。**MEASURED**（50 总量边界仅 schema 发布，未穷举）
4. **2.5 仍限 1 张图**：`images` ≤1，角色仅 `first_frame|reference`；2 张图拒 `too many image references`，`last_frame` 拒 `model does not publish image role last_frame`；videos/audios schema 未发布 `maxItems`（1+1+1 组合 dryRun 接受）。**MEASURED**
5. **两者共同硬约束**：
   - duration 枚举完全一致：`4–30` 整数，schema 默认 `5`；2.6 的 3s/31s 均拒 `unsupported model option`；2.5 的 31s 同样拒（3s 于 `docs/recon/03-video-catalog.md` 已测拒）。**MEASURED**
   - ratio 枚举一致：`16:9,4:3,1:1,3:4,9:16,21:9,adaptive`（默认 `16:9`）。**MEASURED**（schema；16:9/21:9/adaptive/省略 ratio 实测）
   - **有 `first_frame` 或 `last_frame` 时固定 ratio 被拒**：16:9 + first_frame 在 2.6 与 2.5 均拒 `AMR invalid_arguments: request does not satisfy the selected model's input schema`；`aspectRatio:"adaptive"` 或省略 ratio 接受（2.6 省略 ratio 实测；2.5 adaptive 实测）。**MEASURED**
   - `omniReferenceTaskType` 枚举一致：`auto|reference|edit|extend`；2.6 实测 `reference`/`extend` 透传，2.5 实测 `extend` 透传。**MEASURED**（`auto`/`edit` 仅 schema）
   - `generateAudio` 为无默认 `boolean`；2.6 `true`/`false`、2.5 `true` 均接受；生产必须显式传。**MEASURED**
   - **`seed`、`watermark` 均不发布**：两模型传 `seed:123` 均拒 `AMR invalid_arguments: model does not publish seed`；传 `watermark:true` 均拒 `AMR invalid_arguments: model does not publish watermark`。**MEASURED**
   - 输入文件限制一致：image ≤30 MiB（webp/jpeg/png）、video ≤200 MiB（mp4/quicktime）、audio ≤15 MiB（wav/mpeg），总体 `max_file_bytes=31457280`（30 MiB）。**SOURCE**（`limits`）
6. **定价（public pricing，MEASURED）**：2.6 `$3.2–$12.8 / 1M tokens`，分档：1080p false `$12.8` / true `$7.7`；4k false `$5.2` / true `$3.2`；720p false `$11.7` / true `$7`。2.5 `$6.4–$11.7 / 1M tokens`：1080p false `$11.7` / true `$7`；480p 与 720p false `$10.7` / true `$6.4`。`false/true` 标签含义 catalog 未定义；按前轮 recon 的 Volcengine 价差反比 [INFERENCE] 为“输入不含视频 / 含视频”。
7. **2.5 生产实测输出**：v3-07（12s 1080p 16:9 text-only `generateAudio:true`）实际 **HEVC/H.265 1920×1080 24 fps 18.9 Mb/s + AAC 32 kHz stereo 12.064s**，wall-clock **127s**，sidecar/status **不暴露 token/费用**（SOURCE: `out/dawn-of-the-planet-of-the-agents/reports/v3-lanes/p-video-a-report.md`；本 lane ffprobe 复核 MEASURED）。
8. **文档漂移**：opdomp 插件 `README.md`/`docs/MODELS.md`/`docs/USAGE.md` 无 2.6 任何记录（`rg` 0 hit）；`out/dawn-of-the-planet-of-the-agents/DAWN_DIRECTION_BIBLE.md:275,664` 仍写“AMR video tops out at 1080p / No native 4K claim”，§9.2 只列 Seedance 2.5。**SOURCE**；2.6 的 4K 若付费验证通过需更新。

## 2. Best-in-slot（hero motion）与精确 call shape

### 2.1 选型
| 场景 | 首选 | 理由与边界 |
|---|---|---|
| **Hero motion（4–30s，4K 或 ≥2 参考/首尾帧/视频+音频引用/omni extend）** | **`doubao-seedance-2-6-261215`** | 全目录唯一发布 4K 的视频模型（dryRun 接受 4K@12s/30s）；30 图/10 视频/10 音频/总 50；支持 `last_frame`、`first_frame`、`reference`；原生音频 `generateAudio`；21:9；omni `extend`/`reference`。与 2.5 同为 30s 上限。**MEASURED**（能力）+ **INFERENCE**（画质/真实 4K 输出待付费验证） |
| **1080p hero，仅 1 图引用或纯文生 + 音频，预算敏感** | `doubao-seedance-2-5-260628` | 已有 v3 生产记录（v3-07 12s 1080p：127s、HEVC 24fps + AAC 32k）；1080p/720p token 单价约比 2.6 便宜 8–9%；但不支持 4K/last_frame/多图。**MEASURED + SOURCE** |
| **>30s 连续长镜头（31–45s）** | `kling-4.5-preview`（3–45s，1080p）或 `happywan-prime`（≤45s + 音频） | Seedance 两模型 31s 均拒 `unsupported model option`；需超 30s 必须换模型或分段。**MEASURED**（本 lane 31s 复测） |
| **21:9 宽银幕** | 2.6（或 2.5） | 两者 text/reference-only 固定 `aspectRatio:"21:9"` dryRun 接受；带首/尾帧时必须 `adaptive` 或省略 ratio（输出 ratio 跟随首帧图），故先生产 21:9 首帧 plate。4K 21:9 未 dryRun 单测，仅 schema 允许 [INFERENCE]。**MEASURED** |

### 2.2 精确调用形状（`opdomp_video`，均先 `dryRun:true` 验证；本地路径自动映射 `$upload:<n>`）
**A. 2.6 hero：4K / 1080p、16:9、12s、first_frame（有帧必须省略 ratio 或 adaptive）**
```json
{
  "model": "doubao-seedance-2-6-261215",
  "prompt": "…no text…",
  "durationSeconds": 12,
  "resolution": "4K",
  "references": [{"file": "out/dawn-of-the-planet-of-the-agents/assets/v3/plates/monolith1-plate-v3.png", "role": "first_frame"}],
  "generateAudio": true,
  "dryRun": true
}
```
（可改为 `"aspectRatio": "adaptive"`；`"aspectRatio": "16:9"` 与 first_frame 组合会被 schema 拒绝。若首帧 plate 为 16:9，adaptive 即输出 16:9 [SOURCE: schema description]）

**B. 2.6 hero：首个+末帧+角色参考（省略 ratio，2.6 实测接受，1080p 12s）**
```json
{
  "model": "doubao-seedance-2-6-261215",
  "prompt": "…no text…",
  "durationSeconds": 12,
  "resolution": "1080p",
  "references": [
    {"file": "out/dawn-of-the-planet-of-the-agents/assets/v3/plates/monolith1-plate-v3.png", "role": "first_frame"},
    {"file": "out/dawn-of-the-planet-of-the-agents/assets/v3/plates/engineer-jonah-v3.png", "role": "reference"},
    {"file": "out/dawn-of-the-planet-of-the-agents/assets/v3/plates/monolith1-plate-v3.png", "role": "last_frame"}
  ],
  "generateAudio": true,
  "dryRun": true
}
```

**C. 2.6 text-only 16:9 / 21:9（4K/1080p，12s）**
```json
{
  "model": "doubao-seedance-2-6-261215",
  "prompt": "…no text…",
  "durationSeconds": 12,
  "resolution": "4K",
  "aspectRatio": "16:9",
  "generateAudio": true,
  "dryRun": true
}
```
（21:9 将 `"aspectRatio"` 改为 `"21:9"`，1080p/12s 实测接受）

**D. 2.6 多模态参考（图 reference + 视频 + 音频 + omni extend，16:9 1080p 12s）**
```json
{
  "model": "doubao-seedance-2-6-261215",
  "prompt": "…no text…",
  "durationSeconds": 12,
  "resolution": "1080p",
  "aspectRatio": "16:9",
  "references": [{"file": "out/dawn-of-the-planet-of-the-agents/assets/v3/plates/monolith1-plate-v3.png", "role": "reference"}],
  "videoReferences": ["out/dawn-of-the-planet-of-the-agents/assets/v3/shots/v3-07-stargate-seedance.mp4"],
  "audioReferences": ["work/dawn/v3/audio/vo-dawn-no-v3.mp3"],
  "omniReferenceTaskType": "extend",
  "generateAudio": true,
  "dryRun": true
}
```
- `videoReferences`/`audioReferences` 为 `string[]`（本地路径或 `ma_` id）；`references` 为 `{file, role}` 显式角色（字符串默认为 `reference`，SOURCE: `opdomp/docs/USAGE.md`）。

**E. 2.5 fallback 精确形状（1080p 16:9 12s + first_frame，带帧必须 adaptive/省略；text-only 省略 references 并加 `"aspectRatio":"16:9"`；多模态同 D 形状）**
```json
{
  "model": "doubao-seedance-2-5-260628",
  "prompt": "…no text…",
  "durationSeconds": 12,
  "resolution": "1080p",
  "aspectRatio": "adaptive",
  "references": [{"file": "out/dawn-of-the-planet-of-the-agents/assets/v3/plates/monolith1-plate-v3.png", "role": "first_frame"}],
  "generateAudio": true,
  "dryRun": true
}
```

## 3. Schema 对照（`opdomp_models model:"<id>"`，MEASURED）

| 字段 | `doubao-seedance-2-6-261215`（Seedance 2.6） | `doubao-seedance-2-5-260628`（Seedance 2.5） |
|---|---|---|
| description | Flagship 720p/1080p/4K multimodal video generation (4–30s, up to 30 images / 10 videos / 10 audios / 50 total inputs, token-billed $3.2–$12.8/1M tokens) | High-quality 480p/720p/1080p text-to-video and image-to-video (4–30s, up to 1 reference image, token-billed $6.4–$11.7/1M tokens) |
| route | `POST /api/v1/media/videos/tasks`；dryRun `route:"/videos/tasks"` | 同左 |
| durations | `[5,4,6,7,…,30]`（4–30，default 5） | 同左 |
| resolutions | `["720p","1080p","4K"]`（caps default `720p`） | `["720p","480p","1080p"]`（caps default `720p`） |
| ratios | `16:9,4:3,1:1,3:4,9:16,21:9,adaptive`（default 16:9） | 同左 |
| images → `references` | maxItems **30**；role `first_frame,last_frame,reference` | maxItems **1**；role `first_frame,reference` |
| videos → `videoReferences` | maxItems **10**；items `{asset_id}` | 无 maxItems；items `{asset_id}` |
| audios → `audioReferences` | maxItems **10**；items `{asset_id}` | 无 maxItems；items `{asset_id}` |
| max_total_inputs | **50**（caps） | 未发布（caps 仅 `max_input_images:1`） |
| omniReferenceTaskType | `auto,reference,edit,extend` | 同左 |
| generateAudio | `boolean`，无 default | 同左 |
| seed / watermark | **不发布**（两参数传即拒） | **不发布** |
| 条件约束 | images 含 `first_frame`/`last_frame` ⇒ ratio 必须 `adaptive`（或省略） | 同左（public/entitled schema `allOf` 一致） |
| limits | 总 30 MiB；image 30 MiB（webp/jpeg/png）；video 200 MiB（mp4/quicktime）；audio 15 MiB（wav/mpeg） | 同左 |

## 4. dryRun 实测矩阵（全部 `opdomp_video dryRun:true`，MEASURED）

| # | 测试（prompt 均含 "no text"） | 2.6 结果 | 2.5 结果 |
|---|---|---|---|
| 1 | text-only 16:9 1080p 12s（+`generateAudio:true`） | 接受；body `duration:12, ratio:"16:9", resolution:"1080p", generate_audio:true` | 接受；body 同上 |
| 2 | text-only 21:9 1080p 12s | 接受；body `ratio:"21:9"` | 接受；body `ratio:"21:9"` |
| 3 | **16:9 1080p 12s + `first_frame`** | **拒绝** `AMR invalid_arguments: request does not satisfy the selected model's input schema` | **拒绝** 同左原文 |
| 4 | `first_frame` + `adaptive` 1080p 12s | 接受；body `images:[{role:"first_frame",asset_id:"$upload:0"}], ratio:"adaptive"` | 接受；body 同左 |
| 5 | 4K 16:9 12s text-only（+audio） | 接受；body `resolution:"4K"` | 拒绝 `AMR invalid_arguments: unsupported model option` |
| 6 | 4s 720p 16:9 + audio | 接受 | 接受 |
| 7 | 4s 480p 16:9 + audio | （schema 无 480p；未测） | 接受 |
| 8 | 30s：2.6 4K 16:9 / 2.5 1080p 16:9 + audio | 接受；body `duration:30, resolution:"4K"` | 接受；body `duration:30, generate_audio:true` |
| 9 | 3s（2.6）/ 31s（两者） | 3s 拒 / 31s 拒 `AMR invalid_arguments: unsupported model option` | 31s 拒 `AMR invalid_arguments: unsupported model option` |
| 10 | **reference + videoReferences**（1 图 reference + 1 视频，16:9 1080p 12s，omni `reference`，audio false） | 接受；body 含 `images/videos`, `omni_reference_task_type:"reference"`, `generate_audio:false` | （未单测该变体；见 #12 组合接受） |
| 11 | **图 reference + 1 视频 + 1 音频 + omni `extend` + audio true，16:9 1080p 12s** | 接受；`images/videos/audios` 映射 `$upload:0/1/2` | 接受；同左 body 形状 |
| 12 | `seed:123` / `watermark:true` | 拒 `model does not publish seed` / `model does not publish watermark` | 拒 同左原文 |
| 13 | `last_frame` + `adaptive` 1080p 12s | **接受**；body `images:[{role:"last_frame",asset_id:"$upload:0"}]` | **拒绝** `AMR invalid_arguments: model does not publish image role last_frame` |
| 14 | `first_frame` + `reference` + `last_frame`，**省略 ratio**，1080p 12s | **接受**；body 含 3 个 images、无 `ratio` 字段 | 不适用（max 1 image） |
| 15 | 2 张 reference 图，16:9 1080p 12s | **接受**；images 2 项 `$upload:0/1` | **拒绝** `AMR invalid_arguments: too many image references` |
| 16 | 11 个 videoReferences 16:9 1080p 12s | **拒绝** `AMR invalid_arguments: too many video references` | 未发布 maxItems（前轮 recon 测 2 videos 接受，SOURCE） |

- 本地引用样本（MEASURED `stat/ffprobe`）：图 `out/dawn-of-the-planet-of-the-agents/assets/v3/plates/monolith1-plate-v3.png`（4,923,693 B，3840×2160 PNG）、`engineer-jonah-v3.png`（13,693,763 B，3840×2160 PNG）；视频 `out/dawn-of-the-planet-of-the-agents/assets/v3/shots/v3-07-stargate-seedance.mp4`（28,748,138 B，HEVC 1920×1080 24 fps 12.04s + AAC）；音频 `work/dawn/v3/audio/vo-dawn-no-v3.mp3`（23,030 B，1.36s，44.1 kHz mono）。均通过 dryRun。
- 音频注意：`work/dawn/v3/audio/stems/*.wav` 多为 34–86 MB（如 `mx-trailer-v3-b.wav` 34,567,014 B），超过 audio 单文件 15 MiB 上限（15,728,640 B）→ 不能直接作 `audioReferences` [INFERENCE: 本地校验应拒]；改用 mp3 或 ≤15 MiB wav（如 `work/dawn/v3/audio/sfx-v3-02-trigger-click-probe.wav` 192,078 B）。

## 5. 价格与成本估算（MEASURED pricing + INFERENCE 公式）

- 公开 pricing tiers（`opdomp_models {"kind":"video","source":"public"}`，单位 `1m_tokens`）：
  - 2.6 `$3.2–$12.8 / 1M tokens`：`1080p / false $12.8`、`1080p / true $7.7`、`4k / false $5.2`、`4k / true $3.2`、`720p / false $11.7`、`720p / true $7`。
  - 2.5 `$6.4–$11.7 / 1M tokens`：`1080p / false $11.7`、`1080p / true $7`、`480p / false $10.7`、`480p / true $6.4`、`720p / false $10.7`、`720p / true $6.4`。
- 估算公式沿用前轮 recon（SOURCE: Volcengine 计费说明经 `docs/recon/03-video-catalog.md` 转引）：`tokens ≈ (输入视频秒 + 输出秒) × W × H × fps / 1024`；16:9 24fps 假设（[INFERENCE]）得 tokens/s：720p=21,600、1080p=48,600、4K=194,400。`false/true` 语义按“输入无/有视频”映射（[INFERENCE]，AMR 未定义标签；与 Volcengine 77/46 CNY 比值吻合）。
- 估算（[INFERENCE]，未计最低 token 下限，实际以 `usage` 为准；v3-07 已证明 sidecar/status 不返回 usage/cost）：
  | 配置（16:9 24fps） | tokens | 2.6 估算 | 2.5 估算 |
  |---|---|---|---|
  | 12s 1080p text-only | 583,200 | **$7.465**（≈$0.622/s） | **$6.823**（≈$0.569/s） |
  | 12s 720p text-only | 259,200 | $3.033 | $2.773 |
  | 12s 4K text-only | 2,332,800 | **$12.131**（≈$1.011/s） | 不支持 |
  | 12s 1080p + 12s 输入视频 | 1,166,400 | $8.981 | $8.165 |
  | 12s 4K + 12s 输入视频 | 4,665,600 | $14.930 | 不支持 |
  | 30s 1080p text-only | 1,458,000 | $18.662 | $17.059 |
  | 30s 4K text-only | 5,832,000 | $30.326 | 不支持 |

## 6. Gaps / Risks

1. **无付费实测**：2.6 的 4K 实际输出尺寸/编码/码率、24fps 是否保持、21:9 4K 实际尺寸、原生音频 codec/采样率、首尾帧/多参考一致性、wall-clock、真实 token `usage` 与账单均未知。2.5 的 HEVC 18.9 Mb/s + AAC 32 kHz 已由 v3-07 实测，2.6 输出容器未验证。
2. **计费标签 `false/true` 未在 catalog 定义**；成本公式与 24fps 假设为 [INFERENCE]。首次付费 2.6 调用必须取 AMR workspace billing/`usage` 反验，再做 180h 预算。
3. **未穷举边界**：2.6 `max_total_inputs=50`、audios=10、images=30 仅 schema 发布（仅验证 2 images 接受、11 videos 拒）；2.6 传 480p 的拒绝原文未测（枚举不含）；`omniReferenceTaskType` 的 `auto`/`edit` 仅 schema；4:3/1:1/3:4/9:16 仅 schema。2.5 的 `videos`/`audios` 基数仍仅前轮 recon（2 videos 接受）。
4. **文档/方向书漂移**：opdomp 插件文档无 2.6；`DAWN_DIRECTION_BIBLE.md:275,664` 的“No native 4K / 1080p ceiling”与 §9.2 的 Seedance 2.5 旗舰清单需在 2.6 付费验证后更新（否则违反 G8 诚实声明）。
5. **`/fast` 磁盘 100% 占用（仅 5.5G free，MEASURED `df -h`）**：v4 4K/30s 资产与中间文件必须控体积；付费前先清理或外置。
6. **无 seed / 无 watermark / 无 negative_prompt**：不可复现；2.5/2.6 均无边负提示字段。

## 7. 执行证据（命令与产物）

- `opdomp_models {"model":"doubao-seedance-2-6-261215"}` → schema/caps/limits（MEASURED）
- `opdomp_models {"model":"doubao-seedance-2-5-260628"}` → schema/caps/limits（MEASURED）
- `opdomp_models {"kind":"video","source":"public"}` → pricing tiers + entitled（MEASURED）
- `curl -sS https://amr-api.open-design.ai/api/v1/public/media/catalog -o /fast/scratch/dawn-v4/tmp/ReconVideoSeedance26/pubcat.json` → exit 0；238,992 B；`generated_at 2026-12-18T16:43:28.737Z`；`catalog_version 44110efe562c18a1dbb11f9e3a6e188ed31930c42282022af9fdecb6e9e8ffe5`；models 30；video 11。
- `jq '[.models[] | select(.model=="doubao-seedance-2-6-261215" or .model=="doubao-seedance-2-5-260628")]' pubcat.json > seedance_pub.json` → 21,264 B；allOf 条件与 entitled schema 一致。
- `opdomp_video dryRun:true` × 30（2.6：16 次；2.5：14 次），逐条结果见 §4；所有 rejected 原文逐字引用。
- 本地只读：`stat`、`ffprobe`、`jq`、`rg`（opdomp 插件文档无 2.6）、`df -h /fast`。
- 安装/更新：无。repo/out/work 零修改（`git status --porcelain` 仅既有 `?? .run/`）。
