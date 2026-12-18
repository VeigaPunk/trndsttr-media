# 01 — 图像模型契约：`gpt-image-2.6-flare` / `gpt-image-2` vs `gpt-image-2.6-sunburst`

Lane `ReconImageFlare` · 2026-12-18 · 只读侦察，零付费调用、零上传、零仓库写入。
`opdomp_models` 4 次（顺序）；`opdomp_image` dryRun 29 次（顺序，`dryRun:true`，schema 校验 + 本地参考检查；无上传、无 POST、无落盘；每次含一次免费 catalog GET，见 `src/amr/client.ts:245-250`；`work/dawn/v4/recon-dryrun/` 不存在已验证）。
证据标签：**MEASURED** = 本轮或仓库既有实测；**SOURCE** = 源码/文档/sidecar；**INFERENCE** = 推断。

## 0. 核心发现（决策级）

| # | 发现 | 标签 |
|---|---|---|
| F1 | **`gpt-image-2.6-flare` 与 `gpt-image-2.6-sunburst` 的 schema 逐项同构**：同 15 个 `aspect_ratio×resolution` 对、同参数集、同上限、同价格（`$0.025/$0.045/$0.053`，按 quality 档）。唯一差别是描述：flare = "Fast, cost-effective…"，sunburst = "High-fidelity…"。 | MEASURED `opdomp_models` |
| F2 | **4K 只存在于 `16:9` 和 `9:16`**（三个模型均如此）。`21:9@4K` 在 flare/gpt-image-2 均被拒；21:9 上限 **2K**。`2:3@8K` 在 flare/gpt-image-2/sunburst 均被拒；**2:3 上限 1K**。 | MEASURED dryRun |
| F3 | **没有任何 GPT 图像模型支持 8K**：分辨率枚举最高 `4K`，`2:3@8K` 统一报 `unsupported image aspect ratio and resolution pair`。8K 只有 `nano-banana-3`。 | MEASURED dryRun + SOURCE |
| F4 | **编辑路由**：带 `references` / `mask` / `markup` 自动走 `/images/edits`，参考图映射为 `images:["$upload:0",…]`、`uploads:[绝对路径…]`。`dawn-head-v3.png`（10,426,073 B，3840×2160）在三个模型上均可直接作为参考。 | MEASURED dryRun |
| F5 | **参考图上限**：flare/sunburst **16** 张（17 张拒绝 `too many image references`）；gpt-image-2 **10** 张（6 张通过、11 张拒绝），但它的 description 写 "up to 5 reference images" — 描述与 schema/capabilities 冲突。单张 ≤ **31,457,280 B (30 MiB)**，MIME `webp/jpeg/png`。 | MEASURED dryRun + SOURCE schema |
| F6 | **mask/markup 仅 2.6 支持**：flare/sunburst edits 发布 `mask_asset_id`/`markup_asset_id`，必须 ≥1 张 reference（无 reference 报 `mask and markup require at least one reference image`），本地 mask 映射为 `mask_asset_id:"$upload:1"`。gpt-image-2 拒绝：`model does not publish mask_asset_id`。mask 功能在插件源码标注 "documented, not live-verified"，本轮仅 dryRun。 | MEASURED dryRun + SOURCE |
| F7 | **gpt-image-2 功能明显更窄**：无 `background`、`complexity`、`moderation`、`n`、`mask`、`markup`、gif 帧参数；`output_format` 仅 `jpeg/png`（webp 被拒 `request does not satisfy the selected model's input schema`）；无 `4:5` 比例（`4:5@1K` 被拒）。但多出 `4:3@2K`/`3:4@2K`，默认输出为 `16:9@2K`（2.6 系为 `1:1@1K`）。 | MEASURED dryRun + SOURCE schema |
| F8 | **价格**：flare = sunburst = low `$0.025` / medium `$0.045` / **high `$0.053`**；gpt-image-2 = low `$0.006` / medium `$0.053` / **high `$0.211`**。gpt-image-2 的 high 是 2.6 的 **3.98×**，medium 与 2.6 high 同价却功能更少。价格只按 quality 档，不随分辨率/比例变化。 | MEASURED `opdomp_models source:public` |
| F9 | **已实测像素**：flare `1:1@1K` = **1024×1024**（PNG 782,132 B，13.1 s）；sunburst `16:9@4K high` = **3840×2160**（8 个唯一产物，PNG 4.9–13.9 MB，48–181 s）；gpt-image-2 无任何成功付费产物。flare 的 16:9@4K 原生像素未直接实测（lunar 的 3840×2160 是 CLI 从 2K 原生 ffmpeg 放大）。 | MEASURED / INFERENCE |
| F10 | **`media generate image` 不能拿原生 4K**：CLI 对平台目标选该比例**最小**已发布分辨率（`amr.py` `min(options, key=_resolution)`），2.6 的 16:9 最小是 2K → 后续 ffmpeg scale+crop 到 3840×2160。要原生 4K 必须用 `opdomp_image` 显式 `aspectRatio+resolution`。 | SOURCE `src/trndsttr_media/clients/amr.py:276` + `evidence/lunar-spellcast-2026-12-17.json:527` |

## 1. 权威 schema 对比（`opdomp_models model:"<id>"`，全部 `entitled:true`）

| 项 | `gpt-image-2.6-flare` | `gpt-image-2.6-sunburst` | `gpt-image-2` |
|---|---|---|---|
| 描述 | Fast, cost-effective… 16 refs，`$0.025–$0.053` | High-fidelity… 16 refs，`$0.025–$0.053` | "1K/2K, up to 5 refs … `$0.006–$0.215`"（与 schema 冲突） |
| endpoints | generations + edits | generations + edits | generations + edits |
| 比例枚举 | 1:1,4:3,3:4,3:2,2:3,4:5,16:9,9:16,21:9,9:21 | 同 flare | 1:1,4:3,3:4,3:2,2:3,16:9,9:16,21:9,9:21（**无 4:5**） |
| 分辨率枚举 | 1K,2K,3K,4K | 1K,2K,3K,4K | 1K,2K,3K,4K |
| 合法对（15） | 1K: 1:1,4:3,3:4,3:2,2:3,4:5；2K: 1:1,16:9,9:16,21:9,9:21；3K: 4:3,3:4；4K: 16:9,9:16 | 同 flare | 合法对 16：1K: 1:1,4:3,3:4,3:2,2:3；2K: 1:1,16:9,9:16,4:3,3:4,21:9,9:21；3K: 4:3,3:4；4K: 16:9,9:16 |
| 默认输出 | `1:1@1K` | `1:1@1K` | `16:9@2K` |
| quality | high/low/medium，默认 **low** | 同 flare | high/low/medium，默认 **low** |
| output_format | png/jpeg/webp/gif，默认 png | 同 flare | **jpeg/png**，默认 png |
| background | auto/opaque/transparent，默认 auto；transparent 禁止 jpeg/gif | 同 flare | **不发布**（传 `opaque` 被拒） |
| complexity / moderation | low/medium/high 默认 high / auto/low 默认 auto | 同 flare | **不发布** |
| n | 1..10，默认 1 | 1..10 | **不发布** |
| gif 参数 | frame_count 2..16 (9)、frame_duration_ms 20..2000 (200) | 同 flare | **不发布** |
| size + legacyAliases | 1K..4K；1K→1:1@1K, 2K→1:1@2K, 3K→4:3@3K, 4K→16:9@4K | 同 flare | 同 flare |
| edits refs | 1..16 | 1..16 | 1..**10** |
| mask / markup | 有（edits） | 有（edits） | **无** |
| 参考文件上限 | 31,457,280 B；webp/jpeg/png | 同 flare | 同 flare |
| 价格 (low/med/high) | $0.025 / $0.045 / **$0.053** | $0.025 / $0.045 / **$0.053** | $0.006 / $0.053 / **$0.211** |

> 注：`catalog/generation.json` 记录 quality 枚举与官方 prose 存在冲突（prose 为 auto/low/medium/high/xhigh/max、默认 medium；AMR schema 为 low/medium/high、默认 low）。生产必须显式传 `quality:"high"`，不可依赖默认。

## 2. DryRun 实测日志（29 次 `opdomp_image`，全部顺序、`dryRun:true`、`out` 均在 `work/dawn/v4/recon-dryrun/` 内）

**通过（16 次）**

| # | 模型 | 请求 | 结果 |
|---|---|---|---|
| 1 | flare | 文本 16:9@4K high png bg=opaque options={complexity:high,moderation:auto} | `/images/generations`；body `{"complexity":"high","moderation":"auto","quality":"high","output_format":"png","background":"opaque","model":"gpt-image-2.6-flare","prompt":…,"output":{"aspect_ratio":"16:9","resolution":"4K"}}`；uploads `[]` |
| 2 | flare | 文本 9:16@4K high png bg=opaque | `/images/generations`；body 同上，`output:{aspect_ratio:"9:16",resolution:"4K"}` |
| 3 | flare | 文本 21:9@2K high png | `/images/generations`；`output:{aspect_ratio:"21:9",resolution:"2K"}` |
| 4 | flare | 文本 2:3@1K high png | `/images/generations`；`output:{aspect_ratio:"2:3",resolution:"1K"}` |
| 5 | flare | edits ref `…/assets/v3/plates/dawn-head-v3.png` 16:9@4K high png bg=opaque | `/images/edits`；`images:["$upload:0"]`；uploads=[`/home/vgpnk/Projects/ytchan/out/dawn-of-the-planet-of-the-agents/assets/v3/plates/dawn-head-v3.png`] |
| 6 | flare | edits ref 同上 + mask `…/assets/3d/monolith-tripo-generated.png` 16:9@4K high png | `/images/edits`；`images:["$upload:0"]`，`mask_asset_id:"$upload:1"`；uploads=[ref, mask] |
| 7 | gpt-image-2 | 文本 16:9@4K high png | `/images/generations`；body `{"quality":"high","output_format":"png","model":"gpt-image-2","prompt":…,"output":{"aspect_ratio":"16:9","resolution":"4K"}}` |
| 8 | gpt-image-2 | 文本 9:16@4K high png | `/images/generations`；`output:{aspect_ratio:"9:16",resolution:"4K"}` |
| 9 | gpt-image-2 | 文本 21:9@2K high png | `/images/generations`；`output:{aspect_ratio:"21:9",resolution:"2K"}` |
| 10 | gpt-image-2 | 文本 2:3@1K high png | `/images/generations`；`output:{aspect_ratio:"2:3",resolution:"1K"}` |
| 11 | gpt-image-2 | edits ref `dawn-head-v3.png` 16:9@4K high png | `/images/edits`；`images:["$upload:0"]`；uploads=[ref] |
| 12 | gpt-image-2 | edits **6 refs** 16:9@4K high png | `/images/edits`；`images:["$upload:0"…"$upload:5"]`（客户端接受 6 张） |
| 13 | sunburst | edits ref `dawn-head-v3.png` 16:9@4K high png bg=opaque | `/images/edits`；`images:["$upload:0"]`；uploads=[ref] |
| 14 | nano-banana-3 | 文本 2:3@8K thinking=high jpeg bg=opaque | `/images/generations`；`{"output_format":"jpeg","background":"opaque","thinking_level":"high","model":"nano-banana-3",…,"output":{"aspect_ratio":"2:3","resolution":"8K"}}` |
| 15 | nano-banana-3 | edits ref `dawn-head-v3.png` 16:9@8K thinking=high jpeg bg=opaque options={task:"upscale"} | `/images/edits`；`{"task":"upscale","output_format":"jpeg","background":"opaque","thinking_level":"high",…,"images":["$upload:0"],"output":{"aspect_ratio":"16:9","resolution":"8K"}}` |
| 16 | nano-banana-3 | edits ref `monolith1-plate-v3.png` 21:9@8K thinking=high jpeg bg=opaque | `/images/edits`；`output:{aspect_ratio:"21:9",resolution:"8K"}` |

**拒绝（13 次，全部 `AMR invalid_arguments:` 前缀，发生在任何上传/POST/写盘之前）**

| # | 模型 | 请求 | 精确错误 |
|---|---|---|---|
| 1 | flare | 文本 21:9@4K | `unsupported image aspect ratio and resolution pair` |
| 2 | flare | 文本 2:3@8K | `unsupported image aspect ratio and resolution pair` |
| 3 | flare | 仅 mask 无 reference | `mask and markup require at least one reference image` |
| 4 | flare | edits 17 refs 16:9@4K | `too many image references` |
| 5 | flare | edits ref + `options.task:"upscale"` 16:9@4K | `model does not publish task` |
| 6 | gpt-image-2 | 文本 21:9@4K | `unsupported image aspect ratio and resolution pair` |
| 7 | gpt-image-2 | 文本 2:3@8K | `unsupported image aspect ratio and resolution pair` |
| 8 | gpt-image-2 | edits ref + mask | `model does not publish mask_asset_id` |
| 9 | gpt-image-2 | 文本 4:5@1K | `unsupported image aspect ratio and resolution pair` |
| 10 | gpt-image-2 | 文本 16:9@4K + `background:"opaque"` | `model does not publish background` |
| 11 | gpt-image-2 | 文本 16:9@4K `outputFormat:"webp"` | `request does not satisfy the selected model's input schema` |
| 12 | gpt-image-2 | edits 11 refs 16:9@4K | `too many image references` |
| 13 | sunburst | 文本 2:3@8K | `unsupported image aspect ratio and resolution pair` |

## 3. 既有付费实测证据（只读核查）

- **flare `1:1@1K`**：`research/opendesign/evidence/native-image-gpt-image-flare-2026-12-11.json` — 请求 `output:{aspect_ratio:"1:1",resolution:"1K"}, quality:"low", complexity:"low", output_format:"png", n:1`；task `mit_j7bivgakxkmiouig6lp3ifua`；**1024×1024 PNG，782,132 B**，sha256 `15fcf544…`；22:24:36.613→22:24:49.735（**13.1 s**）。MEASURED
- **flare CLI 两次（lunar-spellcast）**：tiktok `mit_zvbcpargqp9tcy09iomqrh5d` 1080×1920 JPG 183,836 B（36 s）；youtube `mit_xyf7apnq9bvksslijk512d1x` 3840×2160 PNG 10,324,509 B（26 s，`postprocess:["ffmpeg scale+crop 3840x2160"]`，`evidence/lunar-spellcast-2026-12-17.json:527` 明确为 provider 较小原生 16:9 输出的放大）。SOURCE/MEASURED
- **sunburst `16:9@4K high png`**：`out/dawn-of-the-planet-of-the-agents/assets/` 下 8 个唯一产物，全部 **3840×2160**、4,923,693–13,926,649 B、48–181 s、0–2 refs（v3 plates：`dawn-head-v3.png` 10,426,073 B/98 s/1 ref、`dawn-body-v3.png` 9,956,554 B/77 s/2 refs、`dawn-young-v3.png` 10,740,600 B/108 s/1 ref、`engineer-jonah-v3.png` 13,693,763 B/59 s/0 ref、`monolith1-plate-v3.png` 4,923,693 B/51 s/1 ref；v2：`character-dawn-v2-4k.png` 181 s、`keyart-01-v2-4k.png` 81 s、`monolith1-plate-v2-4k.png` 48 s）。MEASURED（sidecar）
- **画质参照（r27，`out/…/docs/recon-v2/27-keyart-poster-v3.md`）**：sunburst keyart D=49.95（3840×2160 原生）；nano-banana-3 8K 海报 D_native=16.71 / D_4k=21.25（8K 像素≈2K 细节）。SOURCE
- **nano-banana-3 既有实测**：`2:3@8K` = **6656×9984** JPEG 33.7–37.2 MB、74–122 s、`$0.3402`；`16:9@4K` = 5440×3060 JPEG；14 refs，单张 ≤15,728,640 B；edits `task:"upscale"` dryRun 通过（r02/r12/r27）。SOURCE/MEASURED
- **gpt-image-2**：仓库内 0 个成功产物；仅 `evidence/opd-andypip-demo-2026-12-17.json:110` 一条 402 `quota_exceeded` 失败记录（另一网关）。无像素/画质实测。MEASURED（缺失）

## 4. 像素尺寸现状

| 模型 | 组合 | 像素 | 标签 |
|---|---|---|---|
| flare | 1:1@1K | 1024×1024 | MEASURED |
| sunburst | 16:9@4K | 3840×2160 | MEASURED |
| flare | 16:9@4K | 未直接实测；同 schema 族推断 3840×2160 | INFERENCE |
| flare/sunburst/gpt-image-2 | 9:16@4K、21:9@2K、2:3@1K | 未付费实测（预计 9:16@4K=2160×3840、2:3@1K=1024×1536，21:9@2K 待测） | INFERENCE |
| gpt-image-2 | 16:9@4K 等 | 未实测 | INFERENCE |
| nano-banana-3 | 2:3@8K / 16:9@4K | 6656×9984 / 5440×3060 | MEASURED（既有 sidecar） |

## 5. 各资产类别 Best-in-slot

| 资产类别 | 目标规格 | 最佳模型 | 关键参数 | 单价（public list） | 依据 |
|---|---|---|---|---|---|
| 英雄静帧 hero still | 16:9 4K 3840×2160 | **`gpt-image-2.6-sunburst`**（主）；flare 仅作同价 A/B 候选 | `16:9@4K, quality:"high", outputFormat:"png", background:"opaque", options:{complexity:"high"}`，≤16 refs | $0.053 | 8 个实测产物 3840×2160，D 41–50；flare schema/价格相同但无 4K 付费质量证据 |
| 角色设定图 character plate | 16:9 4K + 1–2 refs | **`gpt-image-2.6-sunburst`** | edits 同上 + `references:[…]`（可选 mask） | $0.053 | v3 五张 plate 已用 sunburst 产出；16 refs + mask/markup；gpt-image-2 贵 4× 且无 mask/bg |
| 海报 poster | 2:3 8K 6656×9984 | **`nano-banana-3`** | edits `2:3@8K, thinkingLevel:"high", outputFormat:"jpeg", background:"opaque", references:[≤15 MiB plate]` | $0.3402 | GPT 三模型 2:3 上限 1K（8K 拒绝）；NB3 是唯一 8K；需过 D_4k≥25 门槛，勿轻信 "8K" 细节 |
| 21:9 关键视觉 key art | 21:9（最高 8K） | **`nano-banana-3 21:9@8K`**；若限 GPT 系则 **sunburst 21:9@2K** | NB3：`21:9@8K, thinkingLevel:"high", jpeg, opaque`；sunburst：`21:9@2K, quality:"high", png` | $0.3402 / $0.053 | 三 GPT 模型 `21:9@4K` 均拒，21:9 上限 2K；NB3 21:9@8K dryRun 通过 |
| 8K 升采样 8K upscale | 从 4K/2K 参考升 8K | **`nano-banana-3` edits `options:{task:"upscale"}`** | `16:9/21:9/2:3@8K, outputFormat:"jpeg", background:"opaque", thinkingLevel:"high", options:{task:"upscale"}, references:[≤15 MiB]` | $0.3402 | flare/sunburst/gpt-image-2 无 8K 且无 `task` 参数（flare 实测 `model does not publish task`）；NB3 upscale dryRun 通过（保真度未付费验证） |
| 廉价探索（非交付） | 低质草稿 | gpt-image-2 low ($0.006) 可选；**不要用 gpt-image-2 high** | 仅 `quality/output_format/aspectRatio/resolution/references` | $0.006 / $0.211 | gpt-image-2 high $0.211 = 2.6 high 的 4×，且缺 mask/background/4:5/webp/n |

**可直接复制的调用（去掉 `dryRun` 即付费；`out` 必须改为新文件名，仓库/工作区只读侦察阶段不要执行）**

```jsonc
// 1) 英雄静帧 / 角色 plate（sunburst 16:9 4K）
{"model":"gpt-image-2.6-sunburst","prompt":"<no-text prompt>","aspectRatio":"16:9","resolution":"4K","quality":"high","outputFormat":"png","background":"opaque","options":{"complexity":"high"},"references":["out/dawn-of-the-planet-of-the-agents/assets/v3/plates/dawn-head-v3.png"],"out":"out/dawn-of-the-planet-of-the-agents/assets/v4/plates/<name>.png"}
// 2) 9:16 4K 竖版（sunburst/flare/gpt-image-2 均支持；gpt-image-2 不要传 background）
{"model":"gpt-image-2.6-sunburst","prompt":"<no-text prompt>","aspectRatio":"9:16","resolution":"4K","quality":"high","outputFormat":"png","background":"opaque","out":"out/dawn-of-the-planet-of-the-agents/assets/v4/vertical/<name>.png"}
// 3) 海报 2:3 8K（nano-banana-3，jpeg，refs ≤15 MiB）
{"model":"nano-banana-3","prompt":"<no-text poster prompt>","aspectRatio":"2:3","resolution":"8K","thinkingLevel":"high","outputFormat":"jpeg","background":"opaque","references":["out/dawn-of-the-planet-of-the-agents/assets/v3/plates/monolith1-plate-v3.png"],"out":"out/dawn-of-the-planet-of-the-agents/assets/v4/poster/<name>-8k.jpg"}
// 4) 21:9 8K key art（nano-banana-3）
{"model":"nano-banana-3","prompt":"<no-text 21:9 prompt>","aspectRatio":"21:9","resolution":"8K","thinkingLevel":"high","outputFormat":"jpeg","background":"opaque","references":["out/dawn-of-the-planet-of-the-agents/assets/v3/plates/monolith1-plate-v3.png"],"out":"out/dawn-of-the-planet-of-the-agents/assets/v4/keyart/<name>-8k.jpg"}
// 5) 8K 升采样（nano-banana-3 edits + task=upscale；输入 ref ≤15 MiB）
{"model":"nano-banana-3","prompt":"upscale, preserve composition and identity, no text","aspectRatio":"16:9","resolution":"8K","thinkingLevel":"high","outputFormat":"jpeg","background":"opaque","options":{"task":"upscale"},"references":["out/dawn-of-the-planet-of-the-agents/assets/v3/plates/dawn-head-v3.png"],"out":"out/dawn-of-the-planet-of-the-agents/assets/v4/plates/<name>-upscaled-8k.jpg"}
```

## 6. 缺口与风险

1. **flare vs sunburst 画质无对照实测**：flare 仅有 1:1 1K low 探针 + 两次 2K CLI 产物；其 "Fast, cost-effective" 描述与 sunburst 同价（$0.025–$0.053）。是否真正更快/更便宜只能看首张付费账单；速度数据不同分辨率不可直接比（flare 13 s@1K / 26–36 s@2K vs sunburst 48–181 s@4K）。
2. **原生像素缺口**：9:16@4K、21:9@2K、2:3@1K 与 gpt-image-2 全部组合无付费实测；首轮付费探针应记录 `output.width/height`。
3. **mask/markup 未 live 验证**：插件源码明示 "documented, not live-verified"；且 `background:"transparent"` + `jpeg` 客户端不拦截（r12 记录），永远不要发送。
4. **gpt-image-2 描述自相矛盾**：写 "1K/2K, up to 5 refs, $0.006–$0.215"，schema/caps 实为最高 4K、10 refs、$0.211。客户端允许 6 refs；服务端真实上限未验证，保守按 ≤5 用。
5. **默认质量陷阱**：三个模型 AMR schema 默认 `quality:"low"`（官方 prose 说默认 medium 且枚举更宽）。漏传 `quality` 会静默降档；必须显式 `quality:"high"`。
6. **CLI 平台路径会降分辨率**：`media generate image --platform …` 选最小可用分辨率；2.6 16:9 会落到 2K 再被 ffmpeg 放大。4K 交付必须用 `opdomp_image` 显式 `aspectRatio+resolution`。
7. **8K 参考限制**：NB3 ref ≤15 MiB；8K 输出 33–37 MB 不能回灌为参考，需先做 ≤15 MiB 代理（`vips resize`/`magick` 到工作区）。30 s 请求超时覆盖整包下载（r12），8K 下载有超时风险，建议操作员将 `requestTimeoutMs` 调到 120000。
8. **8K 细节不足**：NB3 8K 的 D_native≈16.7（r27），需要 D_4k 门槛与可能的 4K→8K 两段路线；不要把未过 D 门槛的图标注 "8K"。
9. **dryRun 仅本地 schema 校验**：不做服务端额度/内容/上传校验；付费前仍需自行检查 `out` 与 `.generation.json` 不存在（付费路径拒绝覆盖，dryRun 不查）。

## 7. 对 v4 生产波次的可执行建议

1. **默认锁定 sunburst** 生成 16:9/9:16 4K 英雄静帧与角色 plate（`quality:"high"`、`outputFormat:"png"`、`background:"opaque"`、`options:{complexity:"high"}`），沿用 v3 已验证配方与 sidecar 流程。
2. **只有在速度成为瓶颈时** 才做一次受控付费 A/B：同 prompt、同 ref、同 `16:9@4K high png`，sunburst vs flare 各 1 张（合计 $0.106），用 r27 的 Laplacian D 指标、环闭合/身份一致性、OCR 对比；flare 不显著胜出就继续 sunburst。
3. **海报 / 21:9 关键视觉 / 8K 升采样统一走 nano-banana-3**（显式 8K、jpeg、opaque、thinking high），参考图先压到 ≤15 MiB；海报按 r27 的 D_4k≥25 与 D_native≥25 门槛验收，必要时走"sunburst 9:16 4K → 裁 2:3 → NB3 upscale 8K"两段路线。
4. **禁止把 gpt-image-2 用于 high 档生产**（$0.211，4× 价格，功能更少）；仅在需要 $0.006 草稿探索且不涉及 mask/background/4:5/webp/n 时考虑。
5. **参考图治理**：固定 plate 先用 `opdomp_upload` 换 `ma_…` 复用，避免每次 10 MB 上传挤占 30 s 请求预算；sidecar 对 `ma_` 引用记录 `sha256:""`，需在 lane 报告维护 `ma_id→sha256` 映射。
6. **验收/预算**：英雄静帧 $0.053/张；8K 海报/关键视觉/升采样 $0.3402/张；每类保留 3 轮上限；付费前 dryRun 比对 route/body；失败带 task id 时只查 `opdomp_status`，绝不重投。

## 8. 安装/更新记录

无安装或更新（本轮仅只读探针与 dryRun）。
