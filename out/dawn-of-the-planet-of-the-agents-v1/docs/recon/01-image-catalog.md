# Wave 1 / Lane 01 — Image Model Catalog Matrix（DAWN OF THE PLANET OF THE AGENTS）

- **日期**: 2026-12-17
- **范围**: 只读 recon。未做任何付费生成、未改仓库文件、未写 `out/`（全部 `opdomp_image` 均为 `dryRun: true`）。
- **数据源**: Live AMR catalog via `opdomp_models`（entitled + public 列表 + 10 个 entitled image 模型逐模型详情 + `nano-banana-3` raw schema）；辅助对照 `/home/vgpnk/Projects/ytchan/docs/VERIFICATION.md`、`docs/GENERATION.md`、`/home/vgpnk/.omp/plugins/node_modules/opdomp/docs/MODELS.md`、`README.md`。
- **重大设定更新（已纳入本报告与 dryRun prompt）**: 片中 MONOLITH 改为 **黑曜石般的黑色整体式游戏手柄/巨石（DualSense 气质、原创设计，避免 Sony/PlayStation 商标文字与 logo）**。本文所有 dryRun prompt 已按此改写；能力矩阵与选型逻辑不受道具设定影响，但"参考图一致性"与"矢量/透明底"对锁定"巨石手柄"造型更关键（见 §5(d)、§6）。

证据等级：**MEASURED** = 本次实际调用工具/命令返回；**SOURCE** = 文件行号或工具文档；**INFERENCE** = 由已测事实推导，未直接实测。

---

## 1. Live 目录概览（MEASURED）

- `opdomp_models kind=image`（entitled）：**10 个** image 模型 — `gpt-image-2`, `gpt-image-2.6-flare`, `gpt-image-2.6-sunburst`, `nano-banana-2`, `nano-banana-2-lite`, `nano-banana-3`, `seedream-5.0`, `seedream-5.0-flash`, `seedream-5.0-pro`, `seedream-5.5`。
- `opdomp_models kind=image source=public`：上述 10 个 + **`nano-banana-3-lite`**（`entitled: false`，$0.001/image；本 workspace 不可用；`MODELS.md` 记录提交前报 `model_not_found`，SOURCE）。
- 全部 image 模型 endpoints：`POST /api/v1/media/images/generations`、`POST /api/v1/media/images/edits`、`GET /api/v1/media/images/tasks/{taskId}`（MEASURED，模型详情）。
- `limits.allowed_mime_types` 全部为 `["image/webp","image/jpeg","image/png"]`（MEASURED）。
- `limits.max_file_bytes`：仅 `nano-banana-3` 为 **15,728,640 (15 MiB)**；其余全部 **31,457,280 (30 MiB)**（MEASURED）。该字段语义为文件大小上限（输入/参考文件；输出文件大小未发布，INFERENCE）。

---

## 2. 完整 Live Image 矩阵

### 2.1 核心列矩阵

| id | name | size tiers | max @16:9 | max @2:3 | max @21:9 | max @9:16 | quality / thinking knobs | seed | refs cap (schema) | output formats | max_file_bytes | price (public catalog tiers, USD/image) | edit features |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `gpt-image-2` | GPT Image 2.0 | 1K,2K,3K,4K (16 pairs gen/edit) | **4K** | **1K** | **2K** | **4K** | `quality=high\|low\|medium` (def low) | ✗ | **10** | `png, jpeg` (def png) | 30 MiB | low $0.006 / medium $0.053 / high $0.211（display $0.006–$0.211；模型 description 写 $0.006–$0.215，旧文档 $0.0091–$0.222） | IE：`images` 1..10；无 mask/markup/background/n/seed |
| `gpt-image-2.6-flare` | GPT Image 2.6 Flare | 1K,2K,3K,4K (15 gen / 14 edit pairs) | **4K** | **1K** | **2K** | **4K** | `quality=high\|low\|medium` (def low); `complexity=low\|medium\|high` (def high); `moderation=auto\|low` (def auto); `n=1..10` | ✗ | **16** | `png, jpeg, webp, gif` (def png) | 30 MiB | low $0.025 / medium $0.045 / high $0.053 | IE：`images` 1..16；**`mask_asset_id` + `markup_asset_id`**；`background=auto\|opaque\|transparent`（transparent 禁 jpeg/gif）；GIF `frame_count=2..16` (def 9), `frame_duration_ms=20..2000` (def 200，需 gif) |
| `gpt-image-2.6-sunburst` | GPT Image 2.6 Sunburst | 1K,2K,3K,4K (同 Flare；仅 model const 不同) | **4K** | **1K** | **2K** | **4K** | 同 Flare | ✗ | **16** | 同 Flare（png/jpeg/webp/gif，def png） | 30 MiB | 同 Flare：$0.025 / $0.045 / $0.053 | 同 Flare（含 mask/markup/transparent/GIF） |
| `nano-banana-2` | Nano Banana 2 | 1K,2K,4K (30 pairs gen/edit = 10 ratios × 3) | **4K** | **4K** | **4K** | **4K** | `thinking_level=minimal\|high` (def minimal); `temperature=0..1`; `top_p=0..1`; `web_search=false`, `image_search=false` | ✓ `-1..2147483647` | **14** | **未发布 output_format** | 30 MiB | 1K $0.067 / 2K $0.101 / 4K $0.151（description 写 $0.067–$0.101 陈旧） | IE：`images` 1..14 + seed/thinking/search/temperature/top_p；无 mask/markup/background |
| `nano-banana-2-lite` | Nano Banana 2 Lite | 1K only (14 ratios × 1K) | **1K** | **1K** | **1K** | **1K** | `thinking_level=minimal\|high` (def minimal) | ✓ `-1..2147483647` | **14** | **未发布 output_format** | 30 MiB | $0.034 | IE：`images` 1..14 + seed/thinking；无 mask/markup |
| `nano-banana-3` | Nano Banana 3 | 1K,2K,4K,**8K** (56 pairs = 14 ratios × 4) | **8K** | **8K** | **8K** | **8K** | `thinking_level=minimal\|medium\|high` (def medium); `background=auto\|opaque\|transparent`（transparent 禁 jpeg）；`web_search=false`, `image_search=false` | ✗（schema 无 seed；raw schema 的 `not` 明确禁止） | **14** | `png, jpeg, svg` (def png) | **15 MiB** | 1K $0.0336 / 2K $0.0504 / 4K $0.113 / **8K $0.3402** | IE：`images` 1..14；**仅 edits 有 `task=upscale`**；background/thinking/output_format；无 mask/markup |
| `seedream-5.0` | Seedream 5.0 | 2K,3K (16 pairs = 8 ratios × 2) | **3K** | **3K** | **3K** | **3K** | 仅 `output_format`；无 quality/thinking | ✗ | **10** | `jpeg, png` (def jpeg) | 30 MiB | $0.035 | IE：`images` 1..10 + output_format；无 mask/markup/background/seed |
| `seedream-5.0-flash` | Seedream 5.0 Flash | 1K,1.5K,2K (24 pairs = 8 ratios × 3) | **2K** | **2K** | **2K** | **2K** | `optimize_prompt` bool；`watermark` bool (def false)；`negative_prompt`；无 quality/thinking | ✓ `-1..2147483647` | **10** | `jpeg, png` (def jpeg) | 30 MiB | $0.018 | IE：`images` 1..10 + `background=opaque\|transparent` (def opaque；transparent 禁 jpeg 且输入须 png) + seed/negative_prompt/optimize_prompt/watermark |
| `seedream-5.0-pro` | Seedream 5.0 Pro | 1K,1.5K,2K (14 pairs；**1K 仅 1:1**) | **2K** | **2K** | **2K** | **2K** | `prompt_optimization_mode=standard\|fast` (def standard)；无 quality/thinking | ✗ | **10** | `jpeg, png` (def jpeg) | 30 MiB | ≤2,610,000 px $0.045；above $0.09（display $0.045–$0.09） | IE：`images` 1..10 + `background=opaque\|transparent` (def opaque；transparent 要求 png 输入且禁 jpeg) + prompt_optimization_mode |
| `seedream-5.5` | Seedream 5.5 | 1K,1.5K,2K (24 pairs = 8 ratios × 3) | **2K** | **2K** | **2K** | **2K** | `optimize_prompt` bool (def **true**)；`watermark` bool (def false)；`background=auto\|opaque\|transparent` (def auto，transparent 禁 jpeg) | ✓ `-1..2147483647` | **10**（schema/capabilities；description 写 "up to 1 reference image" 冲突） | `png, jpeg` (def png) | 30 MiB | ≤2,610,000 px $0.02；≤4,624,220 px $0.035；above $0.079（display $0.02–$0.079；description 写 $0.02–$0.035 陈旧） | IE：`images` 1..10 + background/seed/optimize_prompt/watermark/output_format；无 mask/markup |
| `nano-banana-3-lite`（public only, **entitled:false**） | Nano Banana 3 Lite | 1K only（`SOURCE` MODELS.md §5：14 pairs, edits maxItems=5） | 1K（SOURCE） | 1K | 1K | 1K | `thinking_level`（SOURCE） | n/a | 5（edits `SOURCE`） | n/a | 15 MiB（SOURCE） | $0.001 | 不可用；提交前 `model_not_found`（SOURCE） |

### 2.2 完整 profile 覆盖与"每比例最高分辨率"（MEASURED，来自逐模型 `resolutionPairs` / `capabilities.profiles`）

- `gpt-image-2`（16 pairs，gen 与 edit 完全相同）：
  - 1:1 → 1K,2K；3:2 → 1K；**2:3 → 1K only**；4:3 → 1K,2K,3K；3:4 → 1K,2K,3K；16:9 → 2K,4K；9:16 → 2K,4K；21:9 → 2K only；9:21 → 2K only。
  - 默认 pair：`{aspect_ratio:"16:9", resolution:"2K"}`；`capabilities.sizes.default="1K"`。
- `gpt-image-2.6-flare` / `gpt-image-2.6-sunburst`（gen 15 pairs；edits 14 pairs，无 `4:5`）：
  - 1:1 → 1K,2K；4:3 → 1K,2K,3K；3:4 → 1K,2K,3K；3:2 → 1K；**2:3 → 1K only**；4:5 → 1K (gen only)；16:9 → 2K,4K；9:16 → 2K,4K；21:9 → 2K only；9:21 → 2K only。
  - 默认 pair：`1:1@1K`。
- `nano-banana-2`（30 pairs）— 10 ratios `1:1,3:2,2:3,3:4,4:3,4:5,5:4,9:16,16:9,21:9`，每个都有 1K/2K/4K。默认 `1:1@2K`。
- `nano-banana-2-lite`（14 pairs）— 14 ratios `1:1,3:2,2:3,3:4,4:3,4:5,5:4,9:16,16:9,21:9,4:1,1:4,8:1,1:8`，仅 1K。默认 `1:1@1K`。
- `nano-banana-3`（56 pairs）— 14 ratios（同上，含 4:1/1:4/8:1/1:8），每个都有 **1K/2K/4K/8K**。默认 `1:1@1K`。gen 与 edit profiles 完全一致。
- `seedream-5.0`（16 pairs）— 8 ratios `1:1,4:3,3:4,16:9,9:16,3:2,2:3,21:9`，每个都有 2K/3K。默认 `1:1@2K`；`capabilities.sizes.default="2K"`。
- `seedream-5.0-flash`（24 pairs）— 8 ratios 同上，每个都有 1K/1.5K/2K。默认 `1:1@2K`（注意 `capabilities.sizes.default="1K"`，但 default pair 为 2K）。
- `seedream-5.0-pro`（14 pairs）：
  - 1K：**仅 `1:1`**；
  - 1.5K：`1:1, 4:3, 3:4, 16:9, 9:16`；
  - 2K：`1:1, 4:3, 3:4, 16:9, 9:16, 3:2, 2:3, 21:9`。
  - 默认 pair `1:1@2K`（`capabilities.sizes.default="1K"` 冲突，以 schema/profile 为准）。
- `seedream-5.5`（24 pairs）— 8 ratios 同上，每个都有 1K/1.5K/2K。默认 `1:1@1K`。

### 2.3 Schema vs 营销描述冲突（重要，生产按 schema 走）

| 模型 | description 声称 | live schema / capabilities | 证据 |
|---|---|---|---|
| `gpt-image-2` | "1K/2K, up to 5 reference images" | 有 1K–4K；`max_input_images=10`，edits `maxItems=10` | MEASURED |
| `gpt-image-2.6-flare` | "up to 16 reference images" | 16 — 一致 | MEASURED |
| `gpt-image-2.6-sunburst` | "up to 16 reference images" | 16 — 一致 | MEASURED |
| `nano-banana-2` | "up to 5 reference images"；$0.067–$0.101 | `max_input_images=14`；public 价 1K $0.067 / 2K $0.101 / 4K $0.151 | MEASURED |
| `nano-banana-2-lite` | "up to 5 reference images" | `max_input_images=14` | MEASURED |
| `nano-banana-3` | description 为空；旧文档称 56 profiles | 56 pairs；15 MiB 上限 | MEASURED |
| `seedream-5.0` | "up to 5 reference images" | `max_input_images=10` | MEASURED |
| `seedream-5.0-pro` | "up to 5 reference images" | `max_input_images=10` | MEASURED |
| `seedream-5.5` | "up to 1 reference image"；$0.02–$0.035 | `max_input_images=10`；public 价三档到 $0.079 | MEASURED |
| `seedream-5.0-flash` | "up to 10 reference images" | 10 — 一致 | MEASURED |

### 2.4 像素尺寸（不要假定 API 发布 WxH）

- catalog **不发布** 每个 `{aspect_ratio, resolution}` 的精确像素宽高（MEASURED：`opdomp_models` 逐模型详情与 `nano-banana-3 schema=raw` 都只有 tier/ratio，没有 WxH）。
- 已知历史实测（SOURCE `docs/VERIFICATION.md:105,112,113,445`）：
  - `gpt-image-2.6-flare` 1:1 1K → **1024×1024** PNG 782,132 B；`nano-banana-3` 1:1 1K → **1024×1024** PNG 1,752,387 B；`seedream-5.5` 1:1 1K → **1024×1024** PNG 1,629,116 B；
  - `gpt-image-2.6-flare` 16:9 4K（youtube）→ **3840×2160** PNG 10,324,509 B。
- `[INFERENCE]` 2K 16:9 ≈ 2560×1440 / 或短边 2048；8K 16:9 ≈ 7680×4320；8K 2:3 ≈ 短边 7680 量级；精确值需付费生成后实测。`gpt-image-2.6-flare` 等模型 label 是分辨率档位而不是固定 WxH 的保证（现有实测仅支持 1K 1:1=1024² 与 4K 16:9=3840×2160）。

---

## 3. 定价（public catalog 结构化 tiers，MEASURED via `opdomp_models kind=image source=public`）

| id | unit | display | tiers |
|---|---|---|---|
| `gpt-image-2` | per_image | $0.006–$0.211 | low $0.006, medium $0.053, high $0.211 |
| `gpt-image-2.6-flare` | per_image | $0.025–$0.053 | low $0.025, medium $0.045, high $0.053 |
| `gpt-image-2.6-sunburst` | per_image | $0.025–$0.053 | low $0.025, medium $0.045, high $0.053 |
| `nano-banana-2` | per_image | $0.067–$0.151 | 1K $0.067, 2K $0.101, 4K $0.151 |
| `nano-banana-2-lite` | per_image | $0.034 | 无 tiers |
| `nano-banana-3` | per_image | $0.0336–$0.3402 | 1K $0.0336, 2K $0.0504, 4K $0.113, 8K $0.3402 |
| `nano-banana-3-lite`（not entitled） | per_image | $0.001 | 无 tiers |
| `seedream-5.0` | per_image | $0.035 | 无 tiers |
| `seedream-5.0-flash` | per_image | $0.018 | 无 tiers |
| `seedream-5.0-pro` | per_image | $0.045–$0.09 | ≤2,610,000 px $0.045；above $0.09 |
| `seedream-5.5` | per_image | $0.02–$0.079 | ≤2,610,000 px $0.02；≤4,624,220 px $0.035；above $0.079 |

注意：价格是 provider 展示价，不是账单；本客户端不估算实际费用（`MODELS.md`）。

---

## 4. 实测记录（全部 `dryRun: true`，无付费、无文件写入）

### 4.1 必测四项（均已按 DualSense 手柄巨石设定更新 prompt）

1. **nano-banana-3 16:9 8K thinkingLevel=high outputFormat=png** — MEASURED（成功）
   - 调用：`opdomp_image({model:"nano-banana-3", prompt:"DAWN OF THE PLANET OF THE AGENTS — 2001: A Space Odyssey x Dawn of the Planet of the Apes, 16:9 key visual: an obsidian-black monolithic gamepad (original DualSense-inspired silhouette, no Sony/PlayStation logos or text) rising before a solar eclipse, silhouettes of apes and astronauts at dawn, dry run", aspectRatio:"16:9", resolution:"8K", thinkingLevel:"high", outputFormat:"png", out:"out/dawn/_dryrun/nb3_16x9_8k_png.png", dryRun:true})`
   - 返回（exit 0 / JSON）：`dryRun:true`, `model:"nano-banana-3"`, `kind:"image"`, `route:"/images/generations"`, `body:{ "output_format":"png", "thinking_level":"high", "model":"nano-banana-3", "prompt":"…", "output":{"aspect_ratio":"16:9","resolution":"8K"} }`, `uploads:[]`。
   - 未写文件（dryRun 语义）。
2. **nano-banana-3 2:3 8K thinkingLevel=high outputFormat=jpeg** — MEASURED（成功）
   - 调用：同模型，`aspectRatio:"2:3"`, `resolution:"8K"`, `thinkingLevel:"high"`, `outputFormat:"jpeg"`, `out:"out/dawn/_dryrun/nb3_2x3_8k_jpeg.jpg"`, `dryRun:true`；prompt 含 "obsidian-black monolithic gamepad (original DualSense-inspired silhouette, no Sony/PlayStation logos or text)"。
   - 返回：`route:"/images/generations"`, `body:{"output_format":"jpeg","thinking_level":"high","model":"nano-banana-3","prompt":"…","output":{"aspect_ratio":"2:3","resolution":"8K"}}`, `uploads:[]`。
3. **gpt-image-2.6-sunburst 16:9 4K quality=high outputFormat=png** — MEASURED（成功）
   - 调用：`opdomp_image({model:"gpt-image-2.6-sunburst", prompt:"DAWN OF THE PLANET OF THE AGENTS — YouTube cover background, 16:9: obsidian monolithic gamepad (original DualSense-inspired silhouette, no Sony/PlayStation logos or text) glowing at dawn over a misty forest and primate silhouettes, dry run", aspectRatio:"16:9", resolution:"4K", outputFormat:"png", quality:"high", out:"out/dawn/_dryrun/sunburst_16x9_4k_png.png", dryRun:true})`
   - 返回：`route:"/images/generations"`, `body:{"quality":"high","output_format":"png","model":"gpt-image-2.6-sunburst","prompt":"…","output":{"aspect_ratio":"16:9","resolution":"4K"}}`, `uploads:[]`。
4. **seedream-5.0-pro 2:3 2K outputFormat=png** — MEASURED（成功）
   - 调用：`opdomp_image({model:"seedream-5.0-pro", prompt:"DAWN OF THE PLANET OF THE AGENTS — 2:3 poster: obsidian monolithic gamepad (original DualSense-inspired silhouette, no Sony/PlayStation logos or text) in dawn light, dry run", aspectRatio:"2:3", resolution:"2K", outputFormat:"png", out:"out/dawn/_dryrun/seedream50pro_2x3_2k_png.png", dryRun:true})`
   - 返回：`route:"/images/generations"`, `body:{"output_format":"png","model":"seedream-5.0-pro","prompt":"…","output":{"aspect_ratio":"2:3","resolution":"2K"}}`, `uploads:[]`。

### 4.2 额外探针（MEASURED）

- `nano-banana-3` 21:9 8K `thinkingLevel=high` `outputFormat=png` → **成功**，`body.output={"aspect_ratio":"21:9","resolution":"8K"}`，`uploads:[]`。
- `nano-banana-2` 21:9 4K `seed=42` `thinkingLevel=high` → **成功**，`body.thinking_level="high"`, `body.seed=42`, `body.output={"aspect_ratio":"21:9","resolution":"4K"}`。
- `seedream-5.0` 2:3 3K `outputFormat=png` → **成功**，`body.output={"aspect_ratio":"2:3","resolution":"3K"}`。
- `seedream-5.5` 2:3 2K `outputFormat=png` → **成功**，`body.output={"aspect_ratio":"2:3","resolution":"2K"}`。
- `gpt-image-2.6-sunburst` 21:9 4K `quality=high` `outputFormat=png` → **拒绝**：`AMR invalid_arguments: unsupported image aspect ratio and resolution pair`（符合 profiles：GPT 2.6 的 21:9 最高仅 2K）。
- `seedream-5.0-pro` 16:9 1K `outputFormat=png` → **拒绝**：`AMR invalid_arguments: unsupported image aspect ratio and resolution pair`（符合 profiles：1K 仅 1:1）。

### 4.3 编辑/参考图 dryRun 尝试（MEASURED 拒绝；未绕过）

- 创建临时参考图：`mkdir -p /fast/scratch/dawn/recon/wave1 /fast/scratch/dawn/tmp && printf 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAusB9Y9Z0j8AAAAASUVORK5CYII=' | base64 -d > /fast/scratch/dawn/tmp/ref1.png && file … && stat …` → exit 0，`PNG image data, 1 x 1, 8-bit gray+alpha`，68 bytes。
- 对 `nano-banana-3`、`gpt-image-2.6-sunburst`（含 `mask`/`markup`/`background=transparent`）、`seedream-5.5`、`gpt-image-2` 分别用 `references:["/fast/scratch/dawn/tmp/ref1.png"]` 做 edits `dryRun:true` → 全部拒绝：
  `AMR invalid_arguments: references: path "/fast/scratch/dawn/tmp/ref1.png" resolves outside the workspace "/home/vgpnk/Projects/ytchan"; use a path inside the workspace, or set the user-level opdomp setting allowOutsideWorkspace`
- 仓库内无任何 png/jpg/jpeg/webp 可供只读引用：`glob **/*.{png,jpg,jpeg,webp}` in `/home/vgpnk/Projects/ytchan` → `No files found`（MEASURED）。因规则禁止在仓库写字，未继续尝试 workspace 内参考图；edits 路由与能力以 live schema 为 SOURCE。
- `opdomp_models({model:"nano-banana-3-lite", source:"public"})` → 拒绝：`AMR invalid_arguments: public catalog mode does not take model or schema`（MEASURED；public 模式只能列名单，不能取单模型 schema）。

### 4.4 命令/调用清单（可复现）

```text
opdomp_models kind=image
opdomp_models kind=image source=public
opdomp_models model=<id>            # 10 entitled image ids 全部调用
opdomp_models model=nano-banana-3 schema=raw
opdomp_models model=nano-banana-3-lite source=public  # → invalid_arguments
opdomp_image dryRun=true model=nano-banana-3 aspectRatio=16:9 resolution=8K thinkingLevel=high outputFormat=png out=out/dawn/_dryrun/nb3_16x9_8k_png.png
opdomp_image dryRun=true model=nano-banana-3 aspectRatio=2:3  resolution=8K thinkingLevel=high outputFormat=jpeg out=out/dawn/_dryrun/nb3_2x3_8k_jpeg.jpg
opdomp_image dryRun=true model=gpt-image-2.6-sunburst aspectRatio=16:9 resolution=4K quality=high outputFormat=png out=out/dawn/_dryrun/sunburst_16x9_4k_png.png
opdomp_image dryRun=true model=seedream-5.0-pro aspectRatio=2:3 resolution=2K outputFormat=png out=out/dawn/_dryrun/seedream50pro_2x3_2k_png.png
# + 额外探针与 edits 拒绝（见 §4.2–4.3）
```

---

## 5. BEST-IN-SLOT 推荐（基于 live 能力事实的 INFERENCE；未做付费画质对比）

> 成本为 catalog 展示价；所有选择的 `out` 仍建议放 `out/dawn/...`，先 dryRun 再付费。设定更新后，主角道具统一为"黑曜石黑色整体式巨石手柄（DualSense 气质、原创造型，画面中不出现 Sony/PlayStation 字样或 logo）"。

### (a) 8K 2:3 hero poster

1. **唯一首选：`nano-banana-3` @ 2:3 8K, `thinking_level=high`, `output_format=png`** — 唯一提供 8K 与 2:3@8K 的模型（MEASURED profiles + dryRun 成功）；$0.3402/张；refs 14；无 seed；15 MiB 输入上限。适合终稿海报；出图后用降采样生成其他尺寸。
2. **次选（4K 档）：`nano-banana-2` @ 2:3 4K, `thinking_level=high`, `seed` 可固定** — $0.151；10 ratios × 1K/2K/4K；无 output_format 控制（未知格式，INFERENCE 需实测后确认）；需 8K 时线下放大（INFERENCE）。
3. **性价比/未超 3K：`seedream-5.0` @ 2:3 3K, `output_format=png`** — $0.035，全 8 ratios 均支持 2K/3K；适合草稿/低成本迭代，不是 8K 终稿。

> 避开：`gpt-image-2` / `gpt-image-2.6-*` 的 2:3 只有 **1K**（MEASURED profiles）；`seedream-5.0-pro/flash/5.5` 2:3 最高 **2K**。

### (b) 4K 16:9 YouTube cover background（3840×2160）

1. **首选：`gpt-image-2.6-sunburst` @ 16:9 4K, `quality=high`, `output_format=png`** — $0.053；dryRun 成功；同 schema 的 `flare` 已有 3840×2160 PNG 实测（SOURCE VERIFICATION.md:445）；支持 16 张参考图 + mask/markup + webp/gif/transparent；适合做封面底图并保留后续编辑空间。`flare` 与 `sunburst` 价格/schema 相同（描述定位不同：flare 快、sunburst 高保真，INFERENCE 选择 sunburst 做终稿、flare 做草稿）。
2. **高上限备选：`nano-banana-3` @ 16:9 4K（或 8K）, `thinking_level=high`, `output_format=png`** — 4K $0.113 / 8K $0.3402；8K→4K 超采更稳；支持 svg 与透明底（透明底禁 jpeg）；14 refs；无 seed。
3. **预算档：`nano-banana-2-lite` @ 16:9 1K（$0.034）+ 本地/FFmpeg 放大到 3840×2160**（旧流水线已实测 3840×2160 输出，SOURCE GENERATION.md:42），或 `seedream-5.0-flash` 2K $0.018 放大；不追求 4K 原生细节时可省 65%+ 成本。
4. **不优先**：`gpt-image-2` 16:9 4K quality=high 为 $0.211（同档最贵，且无 mask/markup/gif）；`seedream-5.0` 16:9 最高 3K（$0.035，可作 3K 源再放大）。

### (c) 4K 21:9 cinematic key art

1. **首选：`nano-banana-3` @ 21:9 8K（或 4K）, `thinking_level=high`, `output_format=png`** — 唯一支持 21:9 到 4K/8K 的模型（LIVE profile 14 ratios × 4 tiers；21:9 8K dryRun 成功 MEASURED）；4K $0.113 / 8K $0.3402；适合宽银幕终稿/超采。
2. **次选：`nano-banana-2` @ 21:9 4K, `thinking_level=high`, `seed`** — 4K $0.151；dryRun 成功；seed 可复现；无 output_format 控制。
3. **预算档：`seedream-5.0` @ 21:9 3K, `output_format=png`** — $0.035；3K→4K 放大（INFERENCE）；同族 `seedream-5.0-flash/5.5/5.0-pro` 21:9 最高仅 2K；`gpt-image-2` 21:9 最高 2K；`gpt-image-2.6-flare/sunburst` 21:9 最高 2K（4K 请求已被拒绝，MEASURED）。

### (d) reference-guided character consistency（角色/巨石手柄造型一致性）

能力事实：refs cap 最高 **`gpt-image-2.6-sunburst` / `flare` = 16**（且 edits 额外支持 `mask_asset_id`/`markup_asset_id` + transparent background + quality high）；`nano-banana-2/2-lite/3` = 14；其余 10（`seedream-5.5` description 写 1 但 schema 是 10，MEASURED 冲突）。`seed` 可用：`nano-banana-2`、`nano-banana-2-lite`、`seedream-5.0-flash`、`seedream-5.5`；不可用：`gpt-image-2/2.6-*`、`nano-banana-3`、`seedream-5.0/5.0-pro`。

1. **首选（局部修改与多参考锁定）：`gpt-image-2.6-sunburst` edits** — 16 refs + mask + markup + `quality=high`（$0.053）+ transparent png，可把"巨石手柄"主视觉从参考图精修到不同版式；同 schema `flare` 可做低成本草稿。缺点：无 seed（不能逐 bit 复现）。
2. **第二（大尺寸/多角度角色与道具再生成）：`nano-banana-3` edits** — 14 refs + `thinking_level=high` + 1K–8K 全比例 + `task=upscale`（edits-only）；适合用一张定稿"巨石手柄"参考图生成 2:3 海报 / 16:9 / 21:9 全系列并保持一致；`png/jpeg/svg`（svg 可用于线条徽标/矢量衍生，INFERENCE）；无 seed。
3. **第三（需要 seed 复现的批量角色变体）：`nano-banana-2` edits** — 14 refs + `seed` + `thinking_level=high` + 4K；或更低成本 `seedream-5.5` / `seedream-5.0-flash`（10 refs + seed + transparent 背景，2K 上限，$0.02–$0.035）。`seedream-5.0-flash/pro` 的 edits `background=transparent` 要求 PNG 输入且禁 JPEG 输出（MEASURED schema）。
4. **说明**：本次无法对 edits 做带图 dryRun（workspace 路径限制，§4.3）；以上排序基于 live schema 能力（MEASURED/SOURCE），实际角色一致性画质需在拿到 workspace 资产后做一轮付费 A/B 才能定论（INFERENCE/待测）。

---

## 6. 对"巨石 = 黑曜石游戏手柄（DualSense 气质）"设定的落地提示

- 本报告与全部 dryRun prompt 已按 Main 的 2026-12-17 更新改写：核心意象写为 `obsidian-black monolithic gamepad (original DualSense-inspired silhouette, no Sony/PlayStation logos or text)`。
- 生产 prompt 必须显式排除 `Sony/PlayStation/DualSense logo or wordmark`（避免商标文字与 logo），只用"对称握把 + 中央触摸板周围发光灯带 + 自适应扳机"的原创描述；不要要求模型输出 DualSense 品牌标识。
- 造型一致性策略：先用 `gpt-image-2.6-sunburst`（16 refs + mask/markup）锁定一张"巨石手柄"标准参考图（1K–4K，透明底 PNG 可选），再把该图作为 reference 投喂 `nano-banana-3` 生成 8K 2:3 海报与 21:9 4K/8K key art；需要 seed 复现时用 `nano-banana-2`/`seedream-5.5`。
- `nano-banana-3` 的 `svg` 输出可用于"巨石手柄"轮廓/灯带的矢量徽标或片头图形衍生（需付费实测验证，当前仅 schema 证明可用）。

---

## 7. 剩余未知项（production 前需闭环）

1. **精确像素尺寸表**：catalog 不发布 WxH；仅实测 1K 1:1=1024×1024 与 4K 16:9=3840×2160（SOURCE VERIFICATION.md）。2K/3K/4K/8K 在各比例下的真实像素与是否被 provider 像素预算裁剪，需付费或文档确认（INFERENCE 不可当事实）。
2. **8K PNG 输出成功率与文件大小**：仅 `dryRun` 通过；未付费生成；15 MiB 上限针对输入文件，8K PNG 输出体积与下载/存储链路未测。
3. **`nano-banana-2` / `nano-banana-2-lite` 的实际输出格式**：schema 未发布 `output_format`，默认返回什么（png/jpeg/webp）未知，INFERENCE 认为由服务端决定。
4. **edits 带参考图的实际 dryRun/付费行为**：因 workspace-only 路径规则未完成带图 dryRun；上传、mask/markup 合成与 `task=upscale` 的实际效果未实测（SOURCE schema only）。
5. **画质主观对比**：`gpt-image-2.6-sunburst` vs `flare` 的"高保真 vs 快"描述、`seedream-5.5` vs `seedream-5.0-pro` 的画质/价差、`nano-banana-3` 8K 真伪细节，均无本 lane 实测画质证据；需最小付费样张 A/B（每模型 1 张 ≈ $0.34 以内）才能从能力排序升级为质量排序。
6. **`seedream-5.5` refs 冲突**：description "up to 1 reference image" vs schema `maxItems=10` / `max_input_images=10`；实测 1 张参考即可确认（禁止时会在参数校验拒绝，属免费错误）。
7. **`nano-banana-3-lite`**：entitled=false，无法取 schema/生成；不作为本 production 可用选项。

---

## 8. 关键 MEASURED/SOURCE 证据索引

- Live image 模型清单（10 entitled + public `nano-banana-3-lite` not entitled）：`opdomp_models kind=image` / `kind=image source=public`（本次 MEASURED）。
- 每模型 profiles/params/limits：`opdomp_models model=<id>` × 10（本次 MEASURED）；`opdomp_models model=nano-banana-3 schema=raw`（本次 MEASURED，确认 `not` 禁止 seed 等字段且 1K–8K 全比例 pairs）。
- dryRun 四项必测 + 额外探针 + 拒绝：本次 `opdomp_image dryRun:true`（MEASURED，§4）。
- 参考图 workspace 限制拒绝：本次 `opdomp_image` edits 尝试（MEASURED，§4.3）。
- 历史像素实测：`/home/vgpnk/Projects/ytchan/docs/VERIFICATION.md:105,112,113,445`（SOURCE）。
- 流水线角色与模型说明：`/home/vgpnk/Projects/ytchan/docs/GENERATION.md:42-50`（SOURCE）。
- 插件模型表（2026-12-13 快照，部分已过时）：`/home/vgpnk/.omp/plugins/node_modules/opdomp/docs/MODELS.md:72-88`（SOURCE；与本报告 live 差异已标注在 §2.3/§3）。
- 插件 README live 摘要：`/home/vgpnk/.omp/plugins/node_modules/opdomp/README.md:384,390`（SOURCE）。

**已按 Main 指令更新**：报告文件 `/fast/scratch/dawn/recon/wave1/01-image-catalog.md` 已包含"巨石 = 黑曜石整体式游戏手柄（DualSense 气质、原创无商标）"设定，并将 §4 所有 dryRun 示例 prompt 改写为该意象。
