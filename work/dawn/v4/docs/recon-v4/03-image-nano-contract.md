# 03 — Nano Banana 3 / 2 / 2-lite 图像契约实测（DAWN v4 recon）

Lane: ReconImageNano · 2026-12-18 · 范围：`nano-banana-3` / `nano-banana-2` / `nano-banana-2-lite`
约束遵守：仅 `opdomp_models`（4 次，串行）+ `opdomp_image` 免费 `dryRun:true`（18 次，串行）；无付费生成、无 live upload、无 repo/out/work 写入（已核验 `work/dawn-v4`、`out/opdomp` 不存在）；临时文件仅在 `/fast/scratch/dawn-v4/tmp/ReconImageNano/`；无安装/更新。
证据标签：MEASURED（本 lane 实测）/ SOURCE（仓库或插件源码）/ INFERENCE。

## 0. 决策级发现（findings first）

| # | 发现 | 证据 |
|---|---|---|
| F1 | **只有 `nano-banana-3` 发布 `8K`**，且为全 14 纵横比 × 1K/2K/4K/8K = **56 对**，generations 与 edits 完全一致。`nano-banana-2` 仅 10 纵横比 × 1K/2K/4K = 30 对（无 4:1/1:4/8:1/1:8）；`nano-banana-2-lite` 仅 1K，但 14 纵横比 = 14 对。 | MEASURED `opdomp_models` |
| F2 | **8K 实测几何**：NB3 `2:3@8K jpeg high` = **6656×9984**（66.45 MP），输出 33.7–37.2 MB，74–122 s；NB3 `16:9@4K jpeg high` = **5440×3060**（16.65 MP），11.49 MB，69 s。8K 16:9 按 4K 线性×2 推 ≈10880×6120（66.6 MP）；8K 21:9 未测。 | MEASURED sidecars / INFERENCE 16:9@8K、21:9@8K |
| F3 | **价格倒挂**：NB3 每个共同档位都比 NB2 便宜（1K $0.0336 vs $0.067；2K $0.0504 vs $0.101；4K $0.113 vs $0.151），且 NB3 1K $0.0336 还略低于 NB2-lite 的 $0.034。NB2/NB2-lite 的独有价值只有 `seed`、`temperature/top_p`、`web_search/image_search`、30 MiB 参考上限（NB3 15 MiB）。 | MEASURED `opdomp_models source:public` |
| F4 | **参考图上限（`limits.max_file_bytes`）**：NB3 **15,728,640 B（15 MiB）**；NB2、NB2-lite **31,457,280 B（30 MiB）**；三者 `allowed_mime_types` 均为 `image/webp`、`image/jpeg`、`image/png`，`max_input_images` 均为 **14**（NB2/NB2-lite 描述写 "up to 5 reference images" 与 schema 冲突，以 schema 为准）。 | MEASURED schema；描述冲突 MEASURED |
| F5 | **NB3 `task:"upscale"` 仅 edits 可用**：带 ref + `options:{"task":"upscale"}` 通过（body `"task":"upscale"`）；无 ref 走 generations 时报 `AMR invalid_arguments: model does not publish task`。 | MEASURED dryRun #5/#14 |
| F6 | **`thinkingLevel`**：NB3 `minimal|medium|high`（默认 `medium`）；NB2/NB2-lite `minimal|high`（默认 `minimal`）。NB2 传 `medium` → `AMR invalid_arguments: request does not satisfy the selected model's input schema`。 | MEASURED schema + dryRun #15 |
| F7 | **`output_format` 仅 NB3 发布**（`png|jpeg|svg`，默认 `png`）；NB2 传 `outputFormat:"png"` → `AMR invalid_arguments: model does not publish output_format`（NB2-lite schema 同样未发布）。`background` 也仅 NB3 发布（`auto|opaque|transparent`，默认 `auto`）。 | MEASURED dryRun #16 + schema |
| F8 | **8K 原始输出无法直接回灌**：`poster-bg-v2-8k.jpg` 33,715,313 B > NB3 15 MiB → `AMR invalid_arguments: reference exceeds model file limit`。但**重编码后的 8K JPEG 可以**：`vips jpegsave --Q=90 --strip` 得 12,207,629 B（6656×9984）；本地排版版 `dawn-poster-v3.jpg` 14,866,470 B 也被 NB3 dryRun 接受。此前"8K 永远不能做 ref"应精确为"原始 8K 输出不能直接做 ref"。 | MEASURED dryRun #6/#7 + 本地编码 |
| F9 | **参考图必须位于 workspace 内**（`/home/vgpnk/Projects/ytchan`），`/fast/scratch/...` 参考图被拒：`AMR invalid_arguments: references: path "…" resolves outside the workspace …`；`allowOutsideWorkspace:false`。 | MEASURED dryRun #8 + `omp plugin config list opdomp` |
| F10 | **NB3 `background:"transparent"` + `outputFormat:"jpeg"` 的 dryRun 竟然通过**（schema 有 `disallowed_formats_when.transparent:["jpeg"]`），服务端行为未知；绝不可发送。 | MEASURED dryRun #17 + SOURCE schema |
| F11 | **NB3 独有 `svg` 输出**：`1:1@4K outputFormat:"svg" background:"transparent"` dryRun 通过（`thinking_level:"medium"`）；实际 SVG 质量/大小未付费验证。 | MEASURED dryRun #18 |
| F12 | **CLI 不可用于 4K/8K**：`src/trndsttr_media/clients/amr.py:265-281` 按目标 aspect 取 `min(options, key=_resolution)`，对 NB3/NB2 永远选 1K，且不发 `thinking_level/output_format/background/options.task`。生产必须走 `opdomp_image`。 | SOURCE `amr.py` |

## 1. 三模型完整契约（verbatim schema）

| 维度 | nano-banana-3 | nano-banana-2 | nano-banana-2-lite |
|---|---|---|---|
| endpoints | `/images/generations`, `/images/edits` | 同左 | 同左 |
| resolutions | `1K` `2K` `4K` `8K` | `1K` `2K` `4K` | `1K`（const） |
| aspect_ratio（共 N） | 14：`1:1` `3:2` `2:3` `3:4` `4:3` `4:5` `5:4` `9:16` `16:9` `21:9` `4:1` `1:4` `8:1` `1:8` | 10：`1:1` `3:2` `2:3` `3:4` `4:3` `4:5` `5:4` `9:16` `16:9` `21:9` | 14：与 NB3 相同（含 `4:1` `1:4` `8:1` `1:8`） |
| resolutionPairs | 56（gen=edits） | 30（gen=edits） | 14（gen=edits） |
| 默认输出 | `1:1@1K` | `1:1@2K`（注意不是 1K） | `1:1@1K` |
| output_format | `png` `jpeg` `svg`，默认 `png` | 未发布 | 未发布 |
| background | `auto` `opaque` `transparent`，默认 `auto`；transparent 禁 `jpeg` | 未发布 | 未发布 |
| thinking_level | `minimal` `medium` `high`，默认 `medium` | `minimal` `high`，默认 `minimal` | `minimal` `high`，默认 `minimal` |
| seed | 未发布（dryRun 拒绝） | ✓ `-1..2147483647` | ✓ `-1..2147483647` |
| 其他参数 | `web_search`、`image_search`（bool，默认 false）；edits-only `options.task:"upscale"` | `web_search`、`image_search`；`options.temperature` `0..1`；`options.top_p` `0..1` | 无 |
| 未发布 | `seed`、`negative_prompt`、`quality`、`watermark`、`n`、`mask`/`markup` | `output_format`、`background`、`quality`、`negative_prompt`、`watermark`、`n`、`mask`/`markup` | 同 NB2 且无 search/temperature/top_p |
| refs | 1..14，`max_file_bytes` **15,728,640 B**（15 MiB），MIME webp/jpeg/png | 1..14，**31,457,280 B**（30 MiB），webp/jpeg/png | 1..14，**31,457,280 B**（30 MiB），webp/jpeg/png |
| 公开价（USD/张） | 1K **0.0336** · 2K **0.0504** · 4K **0.113** · 8K **0.3402** | 1K 0.067 · 2K 0.101 · 4K 0.151 | **0.034**（仅 1K） |
| entitled | true | true | true |
| 描述 | 空 | "…1K/2K…up to 5 reference images ($0.067–$0.101/image)"（描述陈旧，实际 4K/14 refs） | "Fast, lower-cost 1K…up to 5 reference images ($0.034/image)"（实际 14 refs） |

补充（SOURCE `schema.ts imageOutput`）：只传 `aspectRatio` 时，除默认 aspect 外会落到该 aspect 的第一个 profile（NB3/NB2 非 1:1 即 1K）；只传 `resolution` 时落到默认 aspect `1:1`；两者都省则 body 不带 `output`，由服务端默认（NB3/NB2-lite `1:1@1K`，NB2 `1:1@2K`）。**生产必须同时显式传 `aspectRatio` + `resolution`**。
公开目录另有 `nano-banana-3-lite`（$0.001，`entitled:false`），不可用；`nano-banana-2-lite` 的 `seed` 是它与 NB3 1K 的主要差异。

## 2. DryRun 实测日志（全部免费，route/body/错误 verbatim）

| # | 调用 | 结果 |
|---|---|---|
| 1 | NB3 8K **2:3** gen，jpeg/opaque/high | ✅ `/images/generations`，body `{"output_format":"jpeg","background":"opaque","thinking_level":"high","model":"nano-banana-3","prompt":"…","output":{"aspect_ratio":"2:3","resolution":"8K"}}`，uploads `[]` |
| 2 | NB3 8K **21:9** gen，同上 | ✅ `/images/generations`，body 同上，`output.aspect_ratio:"21:9"` |
| 3 | NB3 8K **16:9** gen，同上 | ✅ `/images/generations`，body 同上，`output.aspect_ratio:"16:9"` |
| 4 | NB3 **4K 16:9 edit**，2 refs（`monolith1-plate-v3.png` 4,923,693 B；`dawn-head-v3.png` 10,426,073 B），png/opaque/high | ✅ `/images/edits`，body `{"output_format":"png","background":"opaque","thinking_level":"high","model":"nano-banana-3","prompt":"…","images":["$upload:0","$upload:1"],"output":{"aspect_ratio":"16:9","resolution":"4K"}}`；uploads = 两文件绝对路径 |
| 5 | NB3 8K 16:9 edit + `options:{"task":"upscale"}`，1 ref（4,923,693 B），jpeg/high | ✅ `/images/edits`，body 首键 `"task":"upscale"`，`images:["$upload:0"]`，`output:{"aspect_ratio":"16:9","resolution":"8K"}` |
| 6 | NB3 edit ref `poster-bg-v2-8k.jpg`（33,715,313 B） | ❌ `AMR invalid_arguments: reference exceeds model file limit` |
| 7 | NB3 edit ref `dawn-poster-v3.jpg`（14,866,470 B，6656×9984 JPEG） | ✅ `/images/edits`，`images:["$upload:0"]`，uploads 为该路径 |
| 8 | NB3 edit ref `/fast/scratch/dawn-v4/tmp/ReconImageNano/poster-8k-q90.jpg` | ❌ `AMR invalid_arguments: references: path "…" resolves outside the workspace "/home/vgpnk/Projects/ytchan"; use a path inside the workspace, or set the user-level opdomp setting allowOutsideWorkspace` |
| 9 | NB2 **4K 16:9 edit**，1 ref（4,923,693 B），thinking high，seed 1968，`options:{temperature:0.7,top_p:0.9}` | ✅ `/images/edits`，body `{"temperature":0.7,"top_p":0.9,"thinking_level":"high","model":"nano-banana-2","prompt":"…","images":["$upload:0"],"seed":1968,"output":{"aspect_ratio":"16:9","resolution":"4K"}}`（无 output_format/background） |
| 10 | NB2 4K 16:9 gen，thinking high，seed 1968 | ✅ `/images/generations`，body `{"thinking_level":"high","model":"nano-banana-2","prompt":"…","seed":1968,"output":{"aspect_ratio":"16:9","resolution":"4K"}}` |
| 11 | NB2-lite **1K 16:9 edit**，1 ref，thinking high，seed 1968 | ✅ `/images/edits`，body `{"thinking_level":"high","model":"nano-banana-2-lite","prompt":"…","images":["$upload:0"],"seed":1968,"output":{"aspect_ratio":"16:9","resolution":"1K"}}` |
| 12 | NB2-lite 4K 16:9 edit | ❌ `AMR invalid_arguments: unsupported image aspect ratio and resolution pair` |
| 13 | NB2 8K 16:9 edit | ❌ `AMR invalid_arguments: unsupported image aspect ratio and resolution pair` |
| 14 | NB3 8K 16:9 gen + `options:{"task":"upscale"}`（无 ref） | ❌ `AMR invalid_arguments: model does not publish task` |
| 15 | NB2 4K 16:9 gen `thinkingLevel:"medium"` | ❌ `AMR invalid_arguments: request does not satisfy the selected model's input schema` |
| 16 | NB2 4K 16:9 gen `outputFormat:"png"` | ❌ `AMR invalid_arguments: model does not publish output_format` |
| 17 | NB3 4K 16:9 gen jpeg + `background:"transparent"` | ✅ dryRun 通过（body 同时含 `"output_format":"jpeg","background":"transparent"`）— 客户端不拦，禁止实发 |
| 18 | NB3 4K 1:1 gen `outputFormat:"svg"` + `background:"transparent"` + `thinkingLevel:"medium"` | ✅ `/images/generations`，body `{"output_format":"svg","background":"transparent","thinking_level":"medium",…,"output":{"aspect_ratio":"1:1","resolution":"4K"}}` |

## 3. 已付费产出实测（现有 sidecar，只读）

| 文件 | 模型/规格 | 实测像素 | 字节 | 耗时 | 证据 |
|---|---|---|---|---|---|
| `assets/images/poster-bg-8k.jpg` | NB3 2:3@8K jpeg high | 6656×9984 | 37,161,629 | 122 s（00:30:53→00:32:55） | MEASURED sidecar |
| `assets/images/poster-bg-v2-8k.jpg` | NB3 2:3@8K jpeg high + 1 ref | 6656×9984 | 33,715,313 | 74 s（00:52:37→00:53:51） | MEASURED sidecar |
| `out/...-v1/assets/images/tribe-goldengate-4k.jpg` | NB3 16:9@4K jpeg high，无 ref | 5440×3060 | 11,486,540 | 69 s（00:40:58→00:42:07） | MEASURED sidecar |
| `assets/v3/cards/dawn-poster-v3.jpg` | 本地排版自 `poster-bg-v2-8k.jpg` | 6656×9984 | 14,866,470（JPEG q95） | 本地 | MEASURED identify |
| `poster-bg-v2-8k.jpg` 编码参数 | — | — | quality=100, sampling 2x2,1x1,1x1, sRGB | — | MEASURED identify |

NB3 4K 16:9（16.65 MP）与 8K 2:3（66.45 MP）恰为线性×2 / 面积×4；INFERENCE：8K 16:9 ≈ 10880×6120，8K 21:9 约 12400×5300 级（按 66.5 MP 面积推算），以首次付费 sidecar 为准。NB2/NB2-lite 在 `out/`、`work/` 无任何已付费 sidecar，4K 实际像素与输出 MIME 未测。

## 4. 每 MP 成本（INFERENCE，公开标价 ÷ 实测像素）

- NB3 8K 2:3：$0.3402 / 66.45 MP = **$0.00512/MP**（全目录最低）。
- NB3 4K 16:9：$0.113 / 16.65 MP = **$0.00679/MP**。
- NB2 4K：$0.151，像素未知；若同属 ~16.6 MP 级则 ≈$0.0091/MP（比 NB3 4K 贵 34%）。
- NB2 1K/2K 价格是 NB3 的约 2 倍；NB2-lite $0.034 ≈ NB3 1K $0.0336（无价格优势）。seedream-5.0-flash $0.018（2K，seed + negativePrompt）更便宜。

## 5. best-in-slot 判定

1. **nano-banana-3（绝对主力）**：
   - 唯一 8K；全 14 纵横比（含 21:9、2:3、4:5、4:1/8:1 极端画幅）；所有共同档位价格最低；唯一支持 `outputFormat`（png/jpeg/svg）、`background` 透明、三档 `thinkingLevel`、`task:"upscale"`。
   - 最佳场景：8K 海报/主视觉/IMAX 级母版；21:9 / 2:3 / 4:5 / 1:1 的 4K/8K；4K 设计锁编辑；已批准 4K→8K upscale；透明 SVG 徽记/图形板；16:9 4K 超采样母版（5440×3060 下采样到 UHD）。
2. **nano-banana-2（仅特殊需求）**：
   - 仅当必须 `seed`（4K 可复现编辑/重滚）、`temperature/top_p` 采样控制、`web_search/image_search`，或参考图必须原样 15–30 MiB 时才选。
   - 代价：仅 10 纵横比、最高 4K、无 output_format/background/task、每个共同档位比 NB3 贵；通常把 ref 重编码到 <15 MiB 后用 NB3 更便宜且规格更高。
3. **nano-banana-2-lite（边际价值有限）**：
   - 仅当需要"带 seed 的 1K、14 纵横比（含 4:1/8:1）、30 MiB refs"的 previz/animatic/contact sheet；描述称 "Fast" 但延迟未实测。
   - 标价 $0.034 与 NB3 1K $0.0336 几乎相同（NB3 还多 output_format/background/medium thinking），廉价 previz 更应对比 seedream-5.0-flash $0.018（2K+seed+negativePrompt）。

## 6. 参考图安全编码路径（MEASURED + SOURCE）

**规则链（SOURCE）**：`workspace.ts` 词法 + realpath 双重 workspace 包含检查 → `assets.ts referenceMime()` 按魔数嗅探（PNG `89504e470d0a1a0a`、JPEG `ffd8ff`、WebP `RIFF....WEBP`；GIF/BMP 可识别但被 `allowed_mime_types` 拒）→ `reference()` 校验 `blob.size > max_file_bytes` 才拒（等于上限允许，仍应留余量）→ 上传 `POST /uploads {mime_type,size_bytes}` → signed PUT（`Content-Type: mime`、`Content-Length`）→ `POST /uploads/{asset_id}/commit`（要求 `status:"ready"`）→ `applyUploads` 把 body `$upload:i` 替换为 `ma_...` → 提交一次。dryRun 仅返回 `$upload:i` 占位与 `uploads` 绝对路径，不上传。

**本地实测编码命令（宿主已有 `/usr/bin/vips` 8.18、`/usr/bin/magick`，无需安装）**：
```bash
# 8K 2:3 JPEG 33.7 MB → 12.2 MB，仍在 NB3 15 MiB 内（保留 6656×9984）
vips jpegsave poster-bg-v2-8k.jpg ref-8k-q90.jpg --Q=90 --strip
# → 12,207,629 B, 6656x9984, image/jpeg（Q85=6,850,881 B；Q80=5,644,419 B）

# 8K → 3840 长边代理（推荐用于常规 ref，上传更快）
vips thumbnail poster-bg-v2-8k.jpg ref-3840.jpg 3840 --height 3840 --size down
# → 837,429 B, 2560x3840（默认 Q=75；需要高质量加 --Q=90）
magick poster-bg-v2-8k.jpg -resize '3840x3840>' -strip -quality 90 ref-3840.jpg
# → 1,494,844 B, 2560x3840, quality 90

# 4K PNG（10.4 MB，可直接用）→ JPEG/WebP 代理
vips jpegsave dawn-head-v3.png ref-q90.jpg --Q=90 --strip   # 1,508,556 B, 3840x2160, image/jpeg
vips webpsave dawn-head-v3.png ref-q90.webp --Q=90 --strip  # 994,940 B, image/webp
```

**上线前校验（每条 ref 必跑）**：
```bash
case "$(realpath "$ref")" in /home/vgpnk/Projects/ytchan/*) ;; *) echo OUTSIDE; exit 1;; esac
# 必须位于 /home/vgpnk/Projects/ytchan 内（realpath 后仍在其中）
stat -c %s "$ref"    # NB3 < 15,728,640；NB2/NB2-lite < 31,457,280；建议 NB3 目标 ≤14 MiB 留余量
file --mime-type -b "$ref"   # 仅 image/jpeg | image/png | image/webp
# 然后 opdomp_image {...,"references":["<workspace 内相对/绝对路径>"],"dryRun":true}
# 检查 route == /images/edits、body.images == ["$upload:0",...]、uploads == 期望绝对路径，再发付费调用
```

**复用路径**：生产 lane 可对稳定 golden refs 调用一次 `opdomp_upload {file}`（approval `write`，非生成；本 lane 因禁止 live upload 未调用）拿 `ma_...`，后续 `references:["ma_..."]` 免重复上传；注意 sidecar 对 `ma_` ref 记录 `sha256:""`，需外部维护 `ma_id→sha256` 映射（SOURCE `results.ts referenceEntries`）。

**安全阈值总结**：
- NB3 15 MiB：原始 8K 输出（33.7–37.2 MB）与 8K PNG（63.2 MB）超限；重编码 q90 8K JPEG（12.2 MB）、14.87 MB 排版版、4K PNG（≤13.9 MB）均可用；4K PNG 超 15 MiB 的需先转 JPEG/WebP。
- NB2/NB2-lite 30 MiB：4K PNG 直接可用；原始 8K q100 JPEG（33.7 MB）与 8K PNG 仍超限，需 q90 重编码或降采样。
- 永不发送 `background:"transparent"` + `outputFormat:"jpeg"`（客户端 dryRun 不拦，服务端行为未知）。
- 显式 `out` 扩展名不会被自动纠正；NB3 8K 必须显式 `outputFormat:"jpeg"` 配 `.jpg`（不传时服务端默认 `png` 写进 `.jpg`）。NB2/NB2-lite 未发布 `output_format`，首次付费建议 `.png` 并核对 `details.mime`/sidecar（或省略 `out` 让插件按响应魔数重命名）。

## 7. 差距与风险

1. **NB2/NB2-lite 无付费实测**：实际输出像素（NB2 4K 是否 ~16.6 MP）、输出 MIME（无 `output_format` 默认格式）、延迟、与 NB3 的画质差异均未知（本 lane 禁付费）。
2. **NB3 8K 16:9 / 21:9 像素未测**：16:9@8K ≈10880×6120 为 INFERENCE；21:9@8K 未知，首次付费后读 sidecar `output.width/height/bytes`。
3. **描述与 schema 漂移**：NB2/NB2-lite 描述称 "up to 5 reference images"、NB2 描述称 1K/2K，但 schema 发布 14 refs / 4K；以 schema + dryRun 为准。
4. **下载超时风险**：`omp plugin config list opdomp` 当前 `requestTimeoutMs: 30000`（覆盖整个签名下载 body），8K JPEG 33–37 MB 历史成功，但 8K PNG 63 MB / 大 SVG 未验证；建议 operator 在 8K 批量前调至 120000（lane 不要自行改配置）。
5. **无 seed 的 NB3**：同 prompt 重滚不可复现；需要锁定随机性时只能 NB2/NB2-lite 或靠 refs 锁定视觉。
6. **透明+jpeg 客户端不校验**：见 F10，必须由 lane 自检。
7. **`nano-banana-3-lite`** 公开目录 $0.001 但 `entitled:false`，不可用（SOURCE 公开目录 + docs/GENERATION.md）。
8. **`media generate image` 只取 1K**：不能用于 4K/8K、thinking high、outputFormat jpeg、upscale、background opaque。

## 8. v4 生产波次可执行建议

1. **8K 母版/海报/极端画幅统一走 NB3**：
   `opdomp_image {model:"nano-banana-3", aspectRatio:"2:3"|"21:9"|"16:9", resolution:"8K", outputFormat:"jpeg", background:"opaque", thinkingLevel:"high", references:[<≤15 MiB 且 workspace 内 refs>], out:"work/dawn-v4/stills/<name>-8k.jpg"}`。预算 $0.3402/张、74–122 s、33–37 MB；先 dryRun。
2. **16:9 4K 主视觉**：要精确 3840×2160 且低成本用 `gpt-image-2.6-sunburst 4K high`（$0.053，3840×2160，16 refs/30 MiB）；要 16.6 MP 超采样母版或非 16:9 画幅用 NB3 4K（$0.113，5440×3060，14 aspects）。
3. **4K→8K 不重画**：NB3 edits + `options:{"task":"upscale"}`，ref 为已批准 4K（≤15 MiB，建议 q90 JPEG），`aspectRatio` 与 ref 一致、`resolution:"8K"`、`outputFormat:"jpeg"`、`thinkingLevel:"high"`；预算 $0.3402；fidelity 尚未付费验证，先用 1 张测试。
4. **NB2 仅按需**：需要 `seed`/`temperature`/`top_p`/`web_search`/`image_search` 或 15–30 MiB refs 时使用；4K 编辑传 `seed` + `thinkingLevel:"high"`，首次确认输出 MIME。
5. **NB2-lite 仅按需**：带 seed 的 1K 14 画幅 previz / 30 MiB refs；否则优先 NB3 1K（同价更多旋钮）或 seedream-5.0-flash（$0.018，2K+seed+negativePrompt）。
6. **Golden reference set 工程化**：14 张 4K 参考板全部转成 JPEG/WebP/PNG ≤15 MiB（目标 ≤10 MiB）存 workspace；8K 产物回灌前统一 `vips jpegsave --Q=90 --strip`（12.2 MB）或 `vips thumbnail ... 3840 --height 3840 --size down`（0.84 MB）；每次 dryRun 验证 route/body/uploads；稳定 refs 用 `opdomp_upload` 预提交成 `ma_...` 并外部记录 sha256。
7. **安全红线**：8K 永远 `outputFormat:"jpeg"`；绝不 transparent+jpeg；ref 必须在 workspace 内；不传未发布参数（NB2/NB2-lite 的 outputFormat/background，NB3 的 seed/negativePrompt/quality/n）；out 文件已存在时插件会拒（dryRun 不查，lane 自查）。
8. **SVG**：NB3 `outputFormat:"svg"` 可用于矢量徽记/图形板，先做 1 次低成本 1K 付费探针确认服务端 SVG 质量与体积。

## 9. 环境与证据留档

- 使用工具：`opdomp_models`（4 次：NB3、NB2、NB2-lite、public image catalog）；`opdomp_image` dryRun（18 次，全部串行）；本地只读 `jq/vipsheader/identify/file/stat/omp plugin config list`。
- 临时编码文件（`/fast/scratch/dawn-v4/tmp/ReconImageNano/`）：`poster-8k-q90.jpg`（12,207,629 B）、`poster-8k-q85.jpg`、`poster-8k-q80.jpg`、`poster-thumb-3840.jpg`（837,429 B）、`poster-ref-3840.jpg`、`poster-ref-4096.jpg`、`dawn-head-ref-q90.jpg`（1,508,556 B）、`dawn-head-ref-q90.webp`（994,940 B）。
- 安装/更新：无。仓库/out/work 零写入。
