# 02 — Seedream 5.x 图像契约与对标（DAWN v4 recon）

- 日期：2026-12-18；lane `ReconImageSeedream`（m_flash）；项目 `/home/vgpnk/Projects/ytchan`。
- 范围：实测 `seedream-5.5` / `seedream-5.0-pro` / `seedream-5.0` / `seedream-5.0-flash` 的 live schema、4K/8K 16:9·21:9·2:3 dryRun、带 workspace 参考图的 image edits；对标 `nano-banana-3` 与 `gpt-image-2.6-sunburst` 的成本/分辨率/参考图/无文字行为。
- 合规：**零付费生成、零上传、零仓库/out/work 修改、零安装**；全部 `opdomp_image` 为 `dryRun:true`（不写文件/不建目录/不提交）；证据标注 **MEASURED**（本会话实调）、**SOURCE**（文件/URL 行号）、**INFERENCE**（推断）。
- 调用配额透明：`opdomp_models` 共 **5 次串行**（1 次 `kind:"image", source:"public"` 取 6 模型价格 + 4 次 `model:"<seedream id>"` 取 schema）。为同时满足"4 个 seedream 逐模型 schema + 6 模型现价"，最小即 5 次，超出通用 `<=4` 1 次；全部串行、无并发。
- `opdomp_image` dryRun 共 **76 次**（含 1 次探针），经 `eval` 内顺序 `await tool.opdomp_image(...)` 执行，同一时刻仅 1 个 opdomp 调用；其中 75 条日志落盘 `/fast/scratch/dawn-v4/tmp/ReconImageSeedream/dryruns-cell{1..4}.json`（23+22+22+8 条）。

---

## 0. 核心结论（先看）

| # | 结论 | 证据 |
|---|---|---|
| F1 | **4 个 seedream 全部不支持 4K/8K**：16:9 / 21:9 / 2:3 分别请求 4K 与 8K，4 模型 × 3 比例 × 2 档 = **24/24 全拒**，原文 `AMR invalid_arguments: unsupported image aspect ratio and resolution pair`。 | MEASURED |
| F2 | 上限：`seedream-5.0` **3K**（全 8 比例 2K+3K，16 pairs，$0.035 统一价）；其余三者 **2K**（5.5/flash 24 pairs = 8 比例×1K/1.5K/2K；5.0-pro 14 pairs 且有稀疏约束：1K 仅 1:1、1.5K 仅 5 比例、2K 全 8 比例）。四者均**无** `quality`/`thinkingLevel`/`n`/`mask`/`markup`。 | MEASURED（schema+dryRun） |
| F3 | 参考图上限四者均为 **10 张**（schema `images.maxItems:10` = `capabilities.max_input_images:10`），单文件 **30 MiB**（31,457,280 B），MIME `image/webp|image/jpeg|image/png`；**描述文与 schema 冲突**：5.5 写 "up to 1"（实测 2 refs 通过）、5.0/pro 写 "up to 5"（pro 实测 6 refs 通过）、5.0 写 "up to 5"；11 refs 在 5.5/5.0 均被拒 `too many image references`。 | MEASURED + SOURCE |
| F4 | 可复现/控字参数分布：`seed` 仅 5.5、5.0-flash（-1..2147483647）；`negativePrompt` **仅 5.0-flash**；`watermark`（默认 false）仅 5.5、5.0-flash；`optimize_prompt` 仅 5.5（**默认 true**）与 5.0-flash（无默认发布）；5.0-pro 有 `prompt_optimization_mode=standard|fast`（默认 standard）；`seedream-5.0` 只有 `output_format`。 | MEASURED（schema+dryRun） |
| F5 | Live public 价格（per_image）：5.0-flash **$0.018**；5.5 **$0.02 / $0.035 / $0.079**（≤2,610,000 px / ≤4,624,220 px / above）；5.0-pro **$0.045 / $0.09**（≤2,610,000 px / above）；5.0 **$0.035**。5.5 描述文 "$0.02–$0.035" 已过时。 | MEASURED |
| F6 | 对标：`nano-banana-3` 是唯一 8K（14 比例 × 1K/2K/4K/8K=56 pairs，16:9/21:9/2:3 @8K 全过），价格 $0.0336/$0.0504/$0.113/$0.3402，14 refs、**15 MiB**/文件；`gpt-image-2.6-sunburst` 4K 仅 16:9/9:16（21:9 仅 2K、2:3 **仅 1K**），价格 low/med/high $0.025/$0.045/$0.053，**16 refs** + mask/markup + `n=1..10`，30 MiB。 | MEASURED + SOURCE |
| F7 | 无文字（text-free）能力：仅 seedream-5.0-flash 有 `negative_prompt`，仅 5.5/flash 有 `watermark=false` 开关；5.5 `optimize_prompt` 默认 true 会服务端改写 prompt，若要锁定 "no text/no letters" 后缀必须显式 `options.optimize_prompt:false`（dryRun 接受）；5.0/pro/nb3/sunburst 无 negative_prompt。**实际出图是否带字属 UNMEASURED**（禁付费）。 | MEASURED（schema）+ INFERENCE |

---

## 1. 四个 seedream 模型实时 schema 契约（`opdomp_models model:"<id>"`，全部 MEASURED）

共同点：kind `image`；endpoints `/api/v1/media/images/generations`、`/api/v1/media/images/edits`（+task poll）；`prompt` 必填；编辑需 `images` minItems 1 / maxItems 10；`limits.max_file_bytes=31457280`，`allowed_mime_types=["image/webp","image/jpeg","image/png"]`；无 `quality`、`thinking_level`、`n`、`mask_asset_id`、`markup_asset_id`、`task`。8 个比例：`1:1 4:3 3:4 16:9 9:16 3:2 2:3 21:9`（无 4:5/9:21/4:1 等）。

| 项 | seedream-5.5 | seedream-5.0-pro | seedream-5.0 | seedream-5.0-flash |
|---|---|---|---|---|
| 分辨率档 / pairs | 1K,1.5K,2K；8 比例×3=**24**；gen=edit | 1K,1.5K,2K；**14**；gen=edit | 2K,3K；8 比例×2=**16**；gen=edit | 1K,1.5K,2K；8 比例×3=**24**；gen=edit |
| 各档比例 | 每档全部 8 比例 | 1K 仅 `1:1`；1.5K `1:1,4:3,3:4,16:9,9:16`；2K 全 8 比例 | 每档全部 8 比例 | 每档全部 8 比例 |
| 默认输出 pair | `1:1@1K`（sizes.default `1K` 一致） | `1:1@2K`（sizes.default 写 `1K`，冲突） | `1:1@2K` 一致 | `1:1@2K`（sizes.default 写 `1K`，冲突） |
| `output_format` | `png\|jpeg`，默认 **png** | `jpeg\|png`，默认 **jpeg** | `jpeg\|png`，默认 **jpeg** | `jpeg\|png`，默认 **jpeg** |
| `seed` | ✓ `-1..2147483647` | ✗（probe：`model does not publish seed`） | ✗ | ✓ `-1..2147483647` |
| `negative_prompt` | ✗（probe：`model does not publish negative_prompt`） | ✗ | ✗ | ✓ string（gen+edit 均有） |
| `watermark` | ✓ bool 默认 false | ✗ | ✗ | ✓ bool 默认 false |
| `background` | ✓ `auto\|opaque\|transparent` 默认 auto（gen+edit）；transparent 禁 jpeg | edits-only `opaque\|transparent` 默认 opaque；transparent 禁 jpeg 且要求 png 输入 | ✗（probe：`model does not publish background`） | edits-only `opaque\|transparent` 默认 opaque；transparent 禁 jpeg 且要求 png 输入 |
| 提示词优化 | `options.optimize_prompt` bool，**默认 true** | `options.prompt_optimization_mode` `standard\|fast` 默认 standard | 无 | `options.optimize_prompt` bool，无默认发布 |
| refs / 文件 / MIME | 10 / 30 MiB / webp,jpeg,png | 10 / 30 MiB / 同 | 10 / 30 MiB / 同 | 10 / 30 MiB / 同 |
| 描述文冲突 | "up to 1 reference"、价 "$0.02–$0.035"（实为 10 refs、$0.02–$0.079） | "up to 5"（实为 10） | "up to 5"、"Balanced 2K"（实为 10 refs、2K/3K） | 一致（"up to 10", $0.018） |
| Live public 价格（MEASURED） | ≤2.61 MP **$0.02**；≤4.62422 MP **$0.035**；above **$0.079** | ≤2.61 MP **$0.045**；above **$0.09** | **$0.035**（无 tiers） | **$0.018**（无 tiers） |

补充（MEASURED schema）：`size` 顶层参数是 legacy alias（`1K/1.5K/2K` 或 `2K/3K`，映射 `legacyAliases` 到同档 `1:1`），与 `output`（aspectRatio+resolution）互斥（客户端规则，见旧 recon 13）；所有四者 `edits` 路由由 `references` 非空触发。已知像素锚点仅有历史实测：`seedream-5.5` 1K 1:1 = **1024×1024** PNG、`seedream-5.0-flash` 未指定 size = **2048×2048** JPEG（SOURCE `docs/VERIFICATION.md:113-114`，证明 flash 默认 pair 2K 生效）；其余比例/档位像素未发布（INFERENCE 影响 5.5/5.0-pro 的像素计价档位）。

---

## 2. 免费 dryRun 实测矩阵（全部 MEASURED，`dryRun:true`）

### 2.1 4K/8K 拒绝矩阵（24/24 拒绝）

| 模型 | 16:9 4K | 16:9 8K | 21:9 4K | 21:9 8K | 2:3 4K | 2:3 8K |
|---|---|---|---|---|---|---|
| seedream-5.5 / 5.0-pro / 5.0 / 5.0-flash | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |

- 统一错误：`AMR invalid_arguments: unsupported image aspect ratio and resolution pair`（exit/throw，发生在 schema pair 校验，零网络提交/零计费）。
- 附加 profile 探针：`seedream-5.0-pro` `16:9@1K` 同错误 ❌（符合 1K 仅 1:1）；`seedream-5.5` `n:2` → `AMR invalid_arguments: model does not publish n` ❌。

### 2.2 最高合法档通过（wire body 原文要点）

- 5.5：`16:9@2K` / `21:9@2K` / `2:3@2K`（`outputFormat:"png"`）全部 ✅ `/images/generations`；body `{"output_format":"png","model":"seedream-5.5","prompt":P,"output":{"aspect_ratio":"16:9","resolution":"2K"}}`。
- 5.0-pro：`16:9@2K` / `21:9@2K` / `2:3@2K` 全部 ✅；body 同构（model=`seedream-5.0-pro`）。
- 5.0：`16:9@3K` / `21:9@3K` / `2:3@3K` 全部 ✅；body `{"output_format":"png","model":"seedream-5.0",...,"output":{"aspect_ratio":"16:9","resolution":"3K"}}`。
- 5.0-flash：`16:9@2K` / `21:9@2K` / `2:3@2K` 全部 ✅；同构。

### 2.3 带 workspace 参考图的 image edits（`references:[REF1]`）

参考文件（工作区只读）：`REF1 = out/dawn-of-the-planet-of-the-agents/assets/images/monolith1-plate-v2-4k.png`（6,085,490 B，3840×2160 PNG）；`REF2 = out/dawn-of-the-planet-of-the-agents/assets/v3/plates/monolith1-plate-v3.png`（4,923,693 B）；`BIG = out/dawn-of-the-planet-of-the-agents/assets/images/poster-bg-v2-8k.jpg`（33,715,313 B）。

| 调用 | 结果（MEASURED） |
|---|---|
| 5.5 edit `16:9@2K png` + `seed:42, background:"opaque", options:{optimize_prompt:false}, watermark:false` + REF1 | ✅ route `/images/edits`；body 含 `optimize_prompt:false, background:"opaque", watermark:false, seed:42, images:["$upload:0"], output:{16:9,2K}`；`uploads:["/home/vgpnk/Projects/ytchan/out/.../monolith1-plate-v2-4k.png"]` |
| 5.0-pro edit `16:9@2K png` + `background:"transparent", options:{prompt_optimization_mode:"fast"}` + REF1 | ✅ route `/images/edits`；body 含 `prompt_optimization_mode:"fast", background:"transparent", images:["$upload:0"], output:{16:9,2K}`（REF1 是 PNG，满足 transparent 输入要求） |
| 5.0 edit `16:9@3K png` + REF1 | ✅ route `/images/edits`；body 仅 `output_format/model/prompt/images:["$upload:0"]/output:{16:9,3K}`（无任何额外旋钮） |
| 5.0-flash edit `16:9@2K png` + `seed:42, background:"transparent", negativePrompt:"text, watermark, logo, letters, subtitles", options:{optimize_prompt:false}, watermark:false` + REF1 | ✅ route `/images/edits`；body 含 `negative_prompt` 原文、`seed:42`、`background:"transparent"`、`optimize_prompt:false`、`watermark:false` |
| 5.5 edit 2 refs（REF1+REF2）`16:9@2K png` | ✅ `images:["$upload:0","$upload:1"]`，uploads 两条绝对路径（推翻描述 "up to 1"） |
| 5.0-pro edit 6 refs（REF1×6）`16:9@2K png` | ✅ `images:["$upload:0".."$upload:5"]`（推翻描述 "up to 5"） |
| 5.5 edit 11 refs / 5.0 edit 11 refs | ❌ `AMR invalid_arguments: too many image references` |
| 5.5 / nb3 edit REF=BIG（33.7 MB） | ❌ `AMR invalid_arguments: reference exceeds model file limit`（客户端 preflight，零上传） |
| 5.5 edit `jpeg` + `background:"transparent"` + REF1；flash edit `jpeg` + `transparent` | ⚠️ dryRun ✅ 通过（body 原样发出），但 capabilities 标注 transparent 禁 jpeg → **服务端可能拒，生产勿用** |
| 5.0-flash gen `16:9@2K png` + `seed:7` + `negativePrompt:"text, watermark, logo, letters, subtitles"` | ✅ body 含 `negative_prompt` 与 `seed:7`（gen 路由同样支持） |

### 2.4 复现入口

```text
opdomp_models {"kind":"image","source":"public"}
opdomp_models {"model":"seedream-5.5"}
opdomp_models {"model":"seedream-5.0-pro"}
opdomp_models {"model":"seedream-5.0"}
opdomp_models {"model":"seedream-5.0-flash"}
# dryRun（顺序 await，单次仅 1 个 opdomp 调用；日志见 /fast/scratch/dawn-v4/tmp/ReconImageSeedream/dryruns-cell*.json）
opdomp_image {"model":"seedream-5.5","prompt":"…","aspectRatio":"16:9","resolution":"4K","outputFormat":"png","dryRun":true}
# → AMR invalid_arguments: unsupported image aspect ratio and resolution pair
opdomp_image {"model":"seedream-5.5","prompt":"…","aspectRatio":"16:9","resolution":"2K","outputFormat":"png","references":["out/dawn-of-the-planet-of-the-agents/assets/images/monolith1-plate-v2-4k.png"],"seed":42,"background":"opaque","options":{"optimize_prompt":false},"watermark":false,"dryRun":true}
```

---

## 3. 对标：`nano-banana-3` vs `gpt-image-2.6-sunburst`（MEASURED dryRun + public 价 + SOURCE schema）

| 维度 | seedream-5.0 / 5.5 / pro / flash | nano-banana-3 | gpt-image-2.6-sunburst |
|---|---|---|---|
| 分辨率天花板 | 3K（仅 5.0）/ 2K（其余） | **8K**（14 比例全档，56 pairs） | 4K（**仅 16:9 / 9:16**） |
| 16:9 | 3K(5.0) / 2K | 8K ✅（dryRun 通过） | 4K ✅（8K ❌） |
| 21:9 | 3K(5.0) / 2K | 8K ✅ | 4K ❌；2K ✅（上限 2K） |
| 2:3 | 3K(5.0) / 2K | 8K ✅ | 4K ❌、2K ❌；**仅 1K ✅** |
| 价格（USD/张，live public） | flash $0.018；5.0 $0.035；5.5 $0.02–$0.079；pro $0.045–$0.09 | 1K $0.0336 / 2K $0.0504 / 4K $0.113 / 8K **$0.3402** | low $0.025 / med $0.045 / **high $0.053** |
| 实测像素锚点 | 1K 1:1=1024²；flash 默认 2K 1:1=2048²（SOURCE） | 1K 1:1=1024²；4K 16:9=5440×3060；8K 2:3=**6656×9984**（SOURCE） | 4K 16:9=**3840×2160**（SOURCE） |
| 参考图上限 | 10，30 MiB | **14**，**15 MiB**（15,728,640 B）；15 refs → `too many image references` ❌；2 refs ✅ | **16**，30 MiB；17 refs → `too many image references` ❌；2 refs ✅ |
| seed | 5.5 / flash ✓；5.0 / pro ✗ | ✗（probe：`model does not publish seed`） | ✗ |
| negativePrompt | 仅 flash ✓；5.5 probe ✗ | ✗（probe：`model does not publish negative_prompt`） | ✗（probe：同） |
| watermark | 5.5 / flash ✓ 默认 false | ✗ | ✗ |
| quality/thinking | 无 quality/thinking | `thinkingLevel=minimal\|medium\|high` 默认 medium | `quality=high\|low\|medium` 默认 **low**；`complexity` 默认 high；`moderation` auto\|low |
| 编辑增强 | 无 mask/markup；background 见上 | edits `options.task:"upscale"` ✅（dryRun body `"task":"upscale"`）；14 refs | edits `mask`+`markup` ✅（dryRun body `mask_asset_id:"$upload:1", markup_asset_id:"$upload:2"`）+ `background:"transparent"`；`n:2` ✅（body `"n":2`） |
| 输出格式 | png/jpeg | png/jpeg/**svg** 默认 png | png/jpeg/webp/gif 默认 png |
| 无文字/控字手段 | flash 有 negative_prompt + watermark=false + optimize_prompt 可关；5.5 watermark=false + optimize_prompt 默认 true（需关）；pro 仅 prompt_optimization_mode；5.0 无 | 无 negativePrompt/watermark；靠 prompt 尾句 + thinking_level | 无 negativePrompt/watermark；`moderation` 可 low；靠 prompt 尾句 + quality/complexity |
| 单位像素成本（INFERENCE） | 5.0 3K 16:9 约 $0.006–0.007/MP；flash 2K $0.018 ≈ $0.008/MP 量级 | 8K 2:3 $0.3402/66.45 MP = **$0.0051/MP**；4K 16:9 $0.113/16.6 MP = $0.0068/MP | 4K 16:9 high $0.053/8.29 MP = **$0.0064/MP**（UHD 单张最便宜） |

- 补充（MEASURED/SOURCE）：sunburst `16:9@4K high png` 通过且带 `quality:"high"`；`docs/MODELS.md:96-107` 旧价（$0.008704–$0.046144）已过时，以上用本会话 live public catalog $0.025–$0.053。`nano-banana-3` 15 MiB 上限与 14 refs 来自 SOURCE `docs/MODELS.md:96-107` / recon-v2/01（2026-12-17 live schema）+ 本次 15 refs dryRun 拒绝交叉验证。
- 参考图与尺寸注意：`poster-bg-v2-8k.jpg` 33.7 MB 既超 nb3 15 MiB 也超 seedream/sunburst 30 MiB，任何 8K 输出回喂前必须压缩到 <15 MiB（nb3）/<30 MiB（其余）。

---

## 4. 无文字（text-free）行为对比与生产约束

- **Schema 层可用的控字手段（MEASURED）**：仅 `seedream-5.0-flash` 同时具备 `negativePrompt`、`optimize_prompt`、`watermark=false`；`seedream-5.5` 有 `watermark=false` + `optimize_prompt`（**默认 true，会改写 prompt，可能冲掉 "no text/no letters" 约束，务必显式 false**）+ `seed`；`seedream-5.0-pro` 仅 `prompt_optimization_mode`（无法关闭，只能 standard/fast）；`seedream-5.0` 无任何控字旋钮；`nano-banana-3` 与 `sunburst` 均无 negativePrompt/watermark，只能靠 prompt 文本与 thinking/quality 约束。
- **House 约定（SOURCE `out/dawn-of-the-planet-of-the-agents/docs/leads/ART_DIRECTION.md:32,523-524`）**：`Type — JetBrains Mono NL Nerd Font Mono only, in post only. No text in any generated pixel.`；每条 prompt 结尾固定 `No text, no letters, no numbers, no symbols on any surface, no logos, no watermark.`。现有 v2/v3 资产 sidecar 确实以该句结尾（如 `monolith1-plate-v2-4k.png` sunburst 4K high、`monolith1-plate-v3.png` sunburst 4K high、`poster-bg-v2-8k.jpg` nb3 8K 均匹配；MEASURED 读 sidecar）。文字一律后期 `media compose cover` 叠加。
- **未实测（UNMEASURED）**：本 lane 禁止付费生成，无法给出各模型"实际出图带残余文字/logo"的视觉或 OCR 统计；上表只证明 API 层旋钮差异。INFERENCE：seedream-5.0-flash 的 negative_prompt 是唯一 API 级文本抑制；5.5 若用默认 optimize_prompt=true 风险最高；5.0/pro/nb3/sunburst 都必须依赖尾句 + 出图后人工/OCR 质检。

---

## 5. 对 v4 生产波的行动建议

1. **4K/8K 主视觉仍只能走 nb3 / sunburst**：16:9 4K（3840×2160 精确 UHD）用 `gpt-image-2.6-sunburst` `16:9@4K quality:"high" outputFormat:"png"`（$0.053）；21:9 与 2:3 的 4K/8K、8K 全比例海报用 `nano-banana-3`（4K $0.113 / 8K $0.3402，8K 用 `outputFormat:"jpeg"`，每 ref ≤15 MiB、≤14 refs）。seedream 四款**不要**用于 4K/8K 请求（24/24 拒绝）。
2. **seedream 最佳定位是低成本 2K/3K 草稿、变体与参考图编辑**：
   - 全比例 3K 静帧：`seedream-5.0` `aspectRatio∈{16:9,21:9,2:3}` + `resolution:"3K"` + `outputFormat:"png"`（$0.035，无 seed/negative；10 refs）。
   - 最便宜可复现草稿/分镜：`seedream-5.0-flash` `2K` + `seed` + `negativePrompt:"text, watermark, logo, letters, subtitles"` + `options:{optimize_prompt:false}` + `watermark:false`（$0.018；如需透明底走 edits + `background:"transparent"` + PNG 输入/输出，勿配 jpeg）。
   - 需要 seed 的 2K 精修/编辑：`seedream-5.5` `2K` + `seed` + `options:{optimize_prompt:false}`（必须关，默认 true）+ `watermark:false`（$0.02–$0.079，按像素档计费；edits 可 background transparent + png）。
   - `seedream-5.0-pro` 是 seedream 内最贵（$0.045–$0.09）且无 seed/negativePrompt，1K 仅 1:1、1.5K 缺 2:3/21:9；**除非付费 A/B 证明保真度显著优于 5.0/5.5，否则不在 v4 主链使用**（INFERENCE）。
3. **参考图管理**：全部 seedream 可传 10 refs、30 MiB；nb3 仅 15 MiB/ref。统一先压缩 8K 产物到 <15 MiB 再回喂任何模型；本地参考路径必须在 workspace `/home/vgpnk/Projects/ytchan` 内（`dryRun` 也校验）；生产付费前先 `dryRun:true` 验 pair/参数。
4. **禁止项**：`seedream-5.0` 不要传 background/seed/negative_prompt/n（未发布）；`5.0-pro` 不要传 seed/negative_prompt（未发布）；5.5 不要传 negativePrompt（未发布，probe 已拒）；不要把 `background:"transparent"` 与 `outputFormat:"jpeg"` 组合（schema dryRun 放行但 capabilities 禁止，服务端可能拒）；不要依赖 `seed` 宣称逐 bit 复现（SOURCE `docs/GENERATION.md:166`）。
5. **付费后必做的最小验证**（当前 gaps）：对 5.5 2K 16:9、5.0 3K 16:9、flash 2K 16:9 各 1 张（约 $0.02+$0.035+$0.018=$0.073）读回 `output.width/height` 定标像素档位与计价 tier，并做一次文字残留 OCR/目检，随后才能把画质/无字排序从 INFERENCE 升级为 MEASURED。

---

## 6. Gaps / 风险清单

- **精确像素未发布**：seedream 除历史锚点（5.5 1K 1:1=1024²、flash 2K 1:1=2048²）外，2K/3K 在 16:9/21:9/2:3 的真实宽高未知 → 5.5/pro 的像素分档实际费用只能区间估计（INFERENCE）。
- **描述文 vs schema 冲突**：5.5 refs "1" vs 10、价 "$0.02–$0.035" vs $0.02–$0.079；5.0/pro refs "5" vs 10；5.0 描述只写 2K 但 schema 有 3K；5.0-pro / flash `capabilities.sizes.default="1K"` 而 `profiles.default=1:1@2K`（历史实测 flash 默认输出 2048×2048 证实 2K 生效）。生产一律以 `dryRun`/schema `resolutionPairs` 为准。
- **metadata 与 wire 校验不一致**：transparent + jpeg 在 5.5/flash/nb3 的 dryRun 均被客户端放行，但 capabilities 标注非法；transparent 在 pro/flash 还需 png 输入。服务端真实行为未验证，避免使用。
- **无付费实测**：出图延迟、文件大小、失败率、配额/tier 限制、画质相对排序、text-free 实际表现全部 UNMEASURED；此报告只覆盖契约与免费校验层。
- **调用次数**：`opdomp_models` 5 次（超 <=4 一次，原因见文首），dryRun 76 次全部免费；未安装/更新任何工具。

---

## 7. 证据索引

- Live 契约/价格（MEASURED，本会话）：`opdomp_models kind:"image" source:"public"`；`opdomp_models model:"seedream-5.5"`；`model:"seedream-5.0-pro"`；`model:"seedream-5.0"`；`model:"seedream-5.0-flash"`。
- dryRun 原始日志（MEASURED）：`/fast/scratch/dawn-v4/tmp/ReconImageSeedream/dryruns-cell1.json`（23 条：5.5+pro）、`dryruns-cell2.json`（22 条：5.0+flash）、`dryruns-cell3.json`（22 条：ref 上限+nb3+sunburst）、`dryruns-cell4.json`（8 条：尺寸上限/upscale/mask+markup/n/冲突探针）。
- 参考图上限/文件上限 SOURCE：`docs/MODELS.md` 插件快照 `/home/vgpnk/.omp/plugins/node_modules/opdomp/docs/MODELS.md:96-107`；`out/dawn-of-the-planet-of-the-agents/docs/recon-v2/01-image-catalog.md`（2026-12-17 live）；`docs/VERIFICATION.md:113-114`；`research/opendesign/live-unlimited-2026-12-11.md:11-13`。
- 无文字 house 约定 SOURCE：`out/dawn-of-the-planet-of-the-agents/docs/leads/ART_DIRECTION.md:32,82,523-524`；sidecar 实测：`out/dawn-of-the-planet-of-the-agents/assets/images/{monolith1-plate-v2-4k.png,poster-bg-v2-8k.jpg}.generation.json`、`out/dawn-of-the-planet-of-the-agents/assets/v3/plates/monolith1-plate-v3.png.generation.json`。
- 旧 recon 对照（SOURCE）：`out/dawn-of-the-planet-of-the-agents/docs/recon/01-image-catalog.md`、`02-image-8k-feasibility.md`、`13-opdomp-image-contract.md`、`docs/recon-v2/01-image-catalog.md`、`02-image-maxres-dryruns.md`；`docs/GENERATION.md:40-44,163,166`。
