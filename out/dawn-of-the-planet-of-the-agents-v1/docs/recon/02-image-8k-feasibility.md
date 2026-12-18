# Lane 02 — Image 8K Feasibility（nano-banana-3 / nano-banana-2 × 2001×Apes）

日期：2026-12-17。范围：只读侦察 + 免费 `dryRun:true` + `opdomp_models`；**零付费调用、零仓库修改**（仅写本报告）。
环境：本会话 `opdomp_models`、`opdomp_image` 可用并已实际调用（所有 `opdomp_image` 均 `dryRun:true`）。插件源码：`/home/vgpnk/.omp/plugins/node_modules/opdomp/`。仓库：`/home/vgpnk/Projects/ytchan`。`/fast/scratch/dawn/tmp/` 未写入任何文件（越界 dryRun 被拒）。

> **设定更新已纳入（2026-12-17 IRC）**：MONOLITH 已改为原创「巨石手柄」——黑曜石般整体式黑色游戏手柄巨石（对称握把、中央触摸板周围发光灯带、自适应扳机；**避免 Sony/PlayStation 商标文字与 logo**），保持 2001×Apes 史诗气质。本报告第 5 节给出对应 2:3 8K 海报与 16:9 YouTube 封面的提示词/构图/交付链更新；未改动其他章节既有实测结论。

---

## 0. 生产结论摘要（先看这个）

| 结论 | 证据 | 分级 |
|---|---|---|
| `nano-banana-3` **合法** 8K 组合：`16:9`、`2:3`、`21:9` 等全部 14 个画幅 × `1K/2K/4K/8K` 共 56 个 profile；`output_format` 合法值 `png/jpeg/svg`（默认 `png`）。5 个指定 dryRun 全部通过，返回精确 wire body。 | `opdomp_models {model:"nano-banana-3"}` 实时返回；5 次 `opdomp_image dryRun:true` | MEASURED |
| `nano-banana-2` **不支持 8K**（仅 1K/2K/4K，30 profiles），`16:9@8K` dryRun 被拒：`AMR invalid_arguments: unsupported image aspect ratio and resolution pair`；且未发布 `output_format`（无法选 jpeg/svg）。8K 只能走 `nano-banana-3`。 | `opdomp_image dryRun:true model=nano-banana-2 resolution=8K`；`docs/MODELS.md:101,120` | MEASURED + SOURCE |
| **8K 精确像素值未在任何官方 schema/文档中声明**：AMR catalog / raw schema / 公共 OpenAPI 只收 `resolution:"8K"` 字符串，不携带像素映射。唯一实测锚点：`nano-banana-3` 1K 1:1 = `1024x1024`（1,752,387 B PNG），`seedream-5.5/flash` 2K 1:1 = `2048x2048` → 推断 K 档按 1024 长边倍增（8K 长边 8192，2:3 ≈ 5461×8192），但 8K UHD 惯例 7680、或 1000 进制 8000 **无法排除**。建议先花 $0.0336 跑一张 1K 16:9 探针定标，再下 $0.3402 的 8K 单。 | `src/amr/schema.ts:175-195`；`research/opendesign/live-unlimited-2026-12-11.md:11-13`；`catalog/generation.json` nano-banana-3 行 | SOURCE + MEASURED + INFERENCE |
| **`limits.max_file_bytes = 15728640`（15 MiB）在客户端只约束输入 reference 上传，不约束输出下载**：`assets.ts:118-124` 在 `reference()` 中拦截超限本地参考图（`preflightUploads`→`upload`）；输出下载上限是硬编码 `MAX_BYTES = 256 MiB`（`assets.ts:140,265,281`），只做图片 MIME 嗅探与 header 尺寸测量，没有 15 MiB 输出检查。**服务端是否对生成结果另设输出上限，公开文档与插件源码均无记载（未知）**。 | `src/amr/assets.ts:79-88,93-126,140,262-317`；`src/amr/client.ts:46-51,58-67`；`docs/MODELS.md:78-79,103,390-393` | SOURCE |
| **8K PNG 很可能超 15 MiB**：44.7 MP（5461×8192）合成高熵测试图 PNG = **82,983,707 B（79.1 MiB）**，JPEG q2 = **16,223,271 B（15.5 MiB，略超 15 MiB）**，JPEG q5 = **4,851,475 B（4.6 MiB）**。若服务端对输出套用 15 MiB（或存储/CDN 限制），8K PNG 几乎必拒，8K JPEG 也可能因编码质量超线；若客户端/服务端不约束输出，则仅本地下载 256 MiB 上限。**生产首选 `jpeg`，并准备 4K 兜底**。 | 合成测量命令（见 §3.3）；`assets.ts:140,265,281`；`docs/MODELS.md:78-79` | MEASURED + INFERENCE |
| 仓库 CLI `.venv/bin/media generate image` **无法生成 8K，也无法选 jpeg/svg 或 quality**：它只接受 `--prompt/--model/--out/--platform/--ref/--seed/--role`，且 `amr.py:270-276` 固定挑选该画幅**最小** resolution profile（nano-banana-3 任意画幅都会选 `1K`），body 不带 `output_format/thinking_level/background/task`。`--platform youtube` 只是在 1K 原图上 ffmpeg 放大到 3840×2160。**8K 路径必须走 `opdomp_image`（显式 aspectRatio+resolution）或直连 AMR HTTP。** | `src/trndsttr_media/cli.py:65-77`；`src/trndsttr_media/clients/amr.py:265-281`；`src/trndsttr_media/generate.py:139-159,195-211`；`docs/GENERATION.md:25,94` | SOURCE + MEASURED（`media generate --help`） |
| `opdomp_image` 的 `out` 必须在会话 workspace 内：`out=/fast/scratch/...` 在 dryRun 阶段即被拒（`out: path ... resolves outside the workspace "/home/vgpnk/Projects/ytchan"`），即使 `allowOutsideWorkspace` 可在用户级设置。dryRun 不写文件、不建目录、不上传。 | 5 次带 `/fast/scratch` out 的 dryRun 拒绝 + 5 次省略 out 的 dryRun 成功；`src/tools/image.ts:166-217`；`docs/USAGE.md:97-98,275` | MEASURED + SOURCE |
| 价格（public catalog per_image）：1K `$0.0336`、2K `$0.0504`、4K `$0.113`、8K `$0.3402`。两张 8K（海报+封面）≈ `$0.6804`；8K 海报 + 4K 封面 ≈ `$0.4532`。 | `opdomp_models nano-banana-3`（capabilities 无价，public catalog `pricing.tiers`）；`docs/MODELS.md:103` | MEASURED + SOURCE |

---

## 1. 权威实时 schema（`opdomp_models` 实测）

### 1.1 `nano-banana-3`（image）
- `kind: "image"`，endpoints：`/api/v1/media/images/generations`、`/api/v1/media/images/edits`（另有 task poll）。
- 参数：
  - `model` const `nano-banana-3`（必填）；`prompt` string minLength 1（必填）。
  - `size`：enum `1K | 2K | 4K | 8K`（顶层别名；与 `output` 互斥，`schema.ts:280` 显式拒绝同传）。
  - `output`：object，`oneOf` 精确对：aspect_ratio ∈ `1:1, 3:2, 2:3, 3:4, 4:3, 4:5, 5:4, 9:16, 16:9, 21:9, 4:1, 1:4, 8:1, 1:8`（14） × resolution ∈ `1K, 2K, 4K, 8K`（4）= **56 profiles**（generations 与 edits 相同）。默认 pair `1:1@1K`。
  - `output_format`：enum `png | jpeg | svg`，default **`png`**。
  - `background`：enum `auto | opaque | transparent`，default `auto`。注意 capabilities 元数据写 `disallowed_formats_when.transparent: ["jpeg"]`，但 raw schema 没有该条件、dryRun `transparent+jpeg` 也通过——**能力元数据与 schema 不一致，paid 提交可能被服务端拒，勿依赖 transparent+jpeg**。
  - `thinking_level`：enum `minimal | medium | high`，default `medium`。
  - `web_search`、`image_search`：boolean，default `false`。
  - edits-only `task`：enum `["upscale"]`（唯一值）；edits `images`：minItems 1、maxItems 14（capabilities `max_input_images: 14`）。
  - **不接受 `seed`**：raw schema `not.anyOf` 明确把 `required:["seed"]` 列为禁止；`nano-banana-3` 不可复现同 seed（要一致画面只能 reference/edit 或本地合成）。
- `limits`：`max_file_bytes: 15728640`（15 MiB = 15 × 1024 × 1024）；`allowed_mime_types: ["image/webp","image/jpeg","image/png"]`（**不含 svg**，即生成的 svg 不能回传作参考图）。
- `capabilities.edits: true`, `max_input_images: 14`；`sizes.default: "1K"`；`profiles.generations.default: 1:1@1K`。
- 定价（public catalog）：per_image tiers 1K `$0.0336` / 2K `$0.0504` / 4K `$0.113` / 8K `$0.3402`（`docs/MODELS.md:103` 同）。

### 1.2 `nano-banana-2`（image）
- `kind: "image"`，endpoints generations/edits；`size` enum 仅 `1K | 2K | 4K`；aspect_ratio enum 10 个（`1:1,3:2,2:3,3:4,4:3,4:5,5:4,9:16,16:9,21:9`）；30 profiles；默认 pair `1:1@2K`。
- 参数：`seed` int `-1..2147483647`；`thinking_level` enum `minimal|high` default `minimal`；`web_search`、`image_search` bool；`options.temperature/top_p` `0..1`。**未发布 `output_format`/`background`/`task`**；edits `images` maxItems 14。
- `limits`：`max_file_bytes: 31457280`（30 MiB）；`allowed_mime_types: ["image/webp","image/jpeg","image/png"]`。
- 描述文写 `$0.067–$0.101/image`（与 `docs/MODELS.md:101` 的 `$0.08–$0.12` 不一致，预算取保守值）。
- **无 8K**：`16:9@8K` 实测拒绝（见 §2.2）。

---

## 2. dryRun 实测矩阵（全部免费，零写入）

所有成功调用省略 `out`（避免 `/fast/scratch` 越界；`opdomp_image` 在 validate 前先 `resolveOutputPath`，见 `tools/image.ts:166`）。实际观测到的 wire body：

### 2.1 必测 5 项 + 追加项（`nano-banana-3`）

| # | 请求参数（model 均为 nano-banana-3） | 结果 |
|---|---|---|
| 1 | aspectRatio `16:9`, resolution `8K`, outputFormat `jpeg` | ✅ route `/images/generations`；body `{"output_format":"jpeg","model":"nano-banana-3","prompt":"recon dry run 8k 16:9 jpeg","output":{"aspect_ratio":"16:9","resolution":"8K"}}`；uploads `[]` |
| 2 | aspectRatio `2:3`, resolution `8K`, outputFormat `jpeg` | ✅ 同上结构；`output_format:"jpeg"`, `output:{aspect_ratio:"2:3",resolution:"8K"}` |
| 3 | aspectRatio `21:9`, resolution `8K`, outputFormat `png` | ✅ `output_format:"png"`, `output:{aspect_ratio:"21:9",resolution:"8K"}` |
| 4 | aspectRatio `16:9`, resolution `8K`, outputFormat `svg` | ✅ `output_format:"svg"`, `output:{aspect_ratio:"16:9",resolution:"8K"}` |
| 5 | aspectRatio `16:9`, resolution `4K`, outputFormat `png` | ✅ `output_format:"png"`, `output:{aspect_ratio:"16:9",resolution:"4K"}` |
| 6 | aspectRatio `2:3`, resolution `8K`, outputFormat `png`（追加） | ✅ 同 #3 结构（2:3） |
| 7 | aspectRatio `2:3`, resolution `8K`, outputFormat `svg`（追加） | ✅ 通过，body `output_format:"svg"` |
| 8 | aspectRatio `16:9`, resolution `8K`, outputFormat `jpeg`, background `transparent`（追加） | ✅ dryRun 通过（wire body 含 `"background":"transparent"`）；但 capabilities 标注 jpeg 不允许 transparent → 服务端行为未知，勿用 |
| 9 | **edits**：references `["work/lunar-spellcast/tmp/images/png-youtube-cover.png"]`, aspectRatio `2:3`, resolution `8K`, outputFormat `jpeg`, options `{"task":"upscale"}`（追加） | ✅ route `/images/edits`；body `{"task":"upscale","output_format":"jpeg","model":"nano-banana-3","prompt":...,"images":["$upload:0"],"output":{"aspect_ratio":"2:3","resolution":"8K"}}`；uploads `["/home/vgpnk/Projects/ytchan/work/lunar-spellcast/tmp/images/png-youtube-cover.png"]` |

### 2.2 观测到的拒绝（原文）
- `out` 越界（5 次，含 `/fast/scratch/dawn/tmp/dry_8k_16x9.jpg`）：
  `AMR invalid_arguments: out: path "/fast/scratch/dawn/tmp/dry_8k_16x9.jpg" resolves outside the workspace "/home/vgpnk/Projects/ytchan"; use a path inside the workspace, or set the user-level opdomp setting allowOutsideWorkspace`
- `outputFormat: "webp"`（nano-banana-3）：
  `AMR invalid_arguments: request does not satisfy the selected model's input schema`（schema enum 只有 png/jpeg/svg；`image.ts` 不透传非法格式）
- `nano-banana-2` `16:9` + `8K`：
  `AMR invalid_arguments: unsupported image aspect ratio and resolution pair`（`schema.ts:175-191` 按 `capabilities.profiles` 精确查对）
- 空 prompt 会被 `schema.ts:362-365` 拒绝（未测，SOURCE）。

### 2.3 dryRun 语义（SOURCE）
- `schema.ts:358-384 prepare()`：查找同 workspace/同 key 的 entitled row（`enabled!==false`），用对应 endpoint `input_schema` 校验；`assertPublished` 拒绝未发布字段，`matches` 校验 enum/const/oneOf/not/if-then；`size` 与 `output` 不能同传。
- `tools/image.ts:204-217`：dryRun 调 `client.validate()`，只做 catalog GET（`/models?expand=schema&include_audio=false`），不上传、不 POST、不写文件/状态；返回 `{dryRun,model,kind,route,body,uploads}`。
- 因此 **dryRun 通过 ≠ 服务端 paid 一定成功/额度可用**（`docs/MODELS.md:394-398` 明示 dryRun 不证明 entitlement）。

---

## 3. 8K 像素尺寸与 15 MiB 限制的精确判定

### 3.1 像素尺寸：schema/文档均未给出映射
- AMR raw schema（`opdomp_models schema:"raw"`）里 `output` 只是 `{aspect_ratio,resolution}` 的 const 串，没有任何宽高数字；`capabilities`/public catalog 同样只有 profile 字符串。插件 `src/amr/schema.ts:175-195` 只做 pair 查表后原样返回 `{aspect_ratio,resolution}`。公共 OpenAPI（共享 scratch `pubopenapi.json` 检索：`8192` 0 命中、`7680` 0 命中）也无像素表。
- 实测锚点（SOURCE + MEASURED 历史）：
  - `nano-banana-3` 1K `1:1` 无 platform 请求 → **1024×1024 PNG，1,752,387 bytes**（`research/opendesign/live-unlimited-2026-12-11.md:11`；`evidence/generation-unlimited-2026-12-11.json`；`catalog/generation.json` `live_result`）。
  - `seedream-5.5` 1K 1:1 → 1024×1024；`seedream-5.0-flash` 无 size（2K 默认）→ 2048×2048（同文件；`docs/MODELS.md` 未给其他非 1:1 的 K 档实例）。
  - 注意 `seedream-5.0-flash` TikTok `1K 9:16` 记录的 1080×1920 是 `--platform` 经 FFmpeg 缩放到平台 cover target 后的尺寸（`generate.py:144-156`），**不能**反推 provider 1K 9:16 像素。
- 候选表（全部 **INFERENCE**，直到一次 1K 16:9 探针实测）：

| 标称 | 假设 A：长边 = 1024×K（最可能） | 假设 B：8K UHD 惯例长边 7680 | 假设 C：1000 进制长边 |
|---|---|---|---|
| 4K 16:9 | 4096×2304 | — | 4000×2250 |
| 8K 16:9 | 8192×4608 | 7680×4320 | 8000×4500 |
| 8K 2:3 | 5461×8192（或对齐 8/16 的 5464×8192） | 5120×7680 | 5333×8000（或 5360×8000） |
| 8K 21:9 | 8192×3511 | 7680×3291 | 8000×3429 |
| 8K 1:1 | 8192×8192 | 7680×7680 | 8000×8000 |

- **低成本定标建议**：花 `$0.0336` 调一次 `nano-banana-3` `1K 16:9 jpeg`（不要平台），读输出 sidecar/`opdomp_image` 返回的实测 `width/height`（`assets.ts:310-312` 从 PNG/JPEG 头读取；`results.ts:198-206` 写入 manifest `output.width/height`）。若返回 1024×576 → 假设 A 成立（8K → 8192×4608 / 2:3 → 5461×8192）；若 1820×1024 → 短边 1024；若 1024×1024 → 画幅可能未生效。无需盲押 $0.3402。
- SVG：schema 允许 8K `svg`，但 SVG 是矢量，`resolution:"8K"` 对 SVG 输出的实际意义（是否只影响 viewBox 或 raster 预览、返回字节大小）未知；插件 `assets.ts:146-167,222` 可从 `<svg width/height|viewBox>` 解析尺寸并接受 `image/svg+xml`（`assets.ts:233-240`），但仓库 `generate.py:57-64 _image_info` 只认 `png/mjpeg/webp`，`media generate image`/`compose cover` 的输出格式检查只接受 `.png/.jpg/.jpeg`，所以 **svg 产物不能直接进入 ytchan 媒体管线**；且 `allowed_mime_types` 不含 svg，svg 不能作为 reference 回传。SVG 只适合作为额外矢量母版（需 `magick`/`rsvg-convert` 光栅化后才可用）。

### 3.2 `max_file_bytes = 15728640` 作用域（SOURCE）
- 输入参考图（严格拦截，客户端）：
  - `src/amr/assets.ts:79-88 modalityLimits()` 取 row-level `max_file_bytes/allowed_mime_types`（`by_modality` 可覆盖）。
  - `assets.ts:118-124 reference()`：`blob.size > effective.max_file_bytes` → `invalid("reference exceeds model file limit")`；`allowed_mime_types` 不含则 `invalid("unsupported reference media")`。
  - `client.ts:46-51 preflightUploads()` 在提交前检查所有 upload 槽；`client.ts:58-67 upload()` 同样先 `reference()` 再 `POST /uploads`，因此超 15 MiB 的本地参考图**在零网络/零计费前被拒**。
  - 文档一致：`docs/MODELS.md:78-79`（nano-banana-3 为 15 MiB，其余 30 MiB）、`MODELS.md:103`（**input ≤15 MiB**）、`MODELS.md:390-393`（"the client refuses an unsupported MIME or oversize input before uploading it"）。
- 输出（不按 15 MiB 拦截，客户端）：
  - `src/amr/assets.ts:140 MAX_BYTES = 256 * 1024 * 1024`；`save():262-317` 只检查 `Content-Length`/流式累计 ≤ 256 MiB（`265,281`）、响应 MIME 合法且图片 magic 可嗅探（`295-304`）、写侧车时文件 size 必须等于 `output.bytes`（`sidecar.ts:127-129`）。
  - 全文检索插件 `src/`：`max_file_bytes` 仅出现在 `assets.ts:85,122`（reference 上下文）；没有任何 `max_output_bytes`/输出 15 MiB 判断。`results.ts:228` 只限制内联图片预览体积（不删文件）。
- 服务端输出限制：**未知**。公共 catalog 的 `limits` 只有 `max_file_bytes` 与 `allowed_mime_types`（`opdomp_models` 实时返回；pubcat 同），没有输出上限字段；AMR OpenAPI 也未发布输出大小约束（`pubopenapi.json` 0 命中）。`limits.max_file_bytes` 是模型行级字段，从语义看针对上传/输入文件，但无法从本地证据证明服务端不会对 8K 生成结果应用同一上限（或网关/CDN 限制）。

### 3.3 8K 输出体积经验测量（MEASURED，合成图）
命令（stdout 管道计数，不落盘；`testsrc2` + `noise=alls=18` 高熵图案，非真实 AI 摄影，仅数量级参考）：

```bash
for dim in 1365x2048 5461x8192; do
  png=$(ffmpeg -hide_banner -loglevel error -f lavfi -i "testsrc2=size=$dim:rate=1" -frames:v 1 -vf "noise=alls=18:allf=t+u" -f image2pipe -vcodec png -pix_fmt rgb24 - | wc -c)
  jpg2=$(ffmpeg -hide_banner -loglevel error -f lavfi -i "testsrc2=size=$dim:rate=1" -frames:v 1 -vf "noise=alls=18:allf=t+u" -f image2pipe -vcodec mjpeg -q:v 2 - | wc -c)
  echo "$dim png=$png jpeg(q2)=$jpg2"
done
```
观测（exit 0，含一次干净 testsrc2 对照）：
- `1365x2048`（2:3 约 2K）：PNG 5,203,586 B（~4.96 MiB）；JPEG q2 1,045,999 B（~1.0 MiB）；JPEG q5 330,057 B。
- `5461x8192`（2:3 按 8192 长边，44.74 MP）：**PNG 82,983,707 B（79.1 MiB）**；**JPEG q2 16,223,271 B（15.47 MiB，略超 15 MiB）**；JPEG q5 4,851,475 B（4.6 MiB）。
- 对照：无 noise 的 testsrc2 5461×8192 PNG 仅 4,447,068 B（高度可压缩），说明真实照片/AI 图 PNG 体积介于两者之间，但几乎不可能压到 15 MiB 以下。
- 判定（INFERENCE）：8K 2:3 PNG 被 15 MiB 限制拒的概率很高（如果服务端或有输出大小检查）；8K JPEG 在高质量档贴近/超过 15 MiB，存在风险；中等质量 JPEG（<15 MiB）较稳。客户端本身不会拒收 8K PNG（只拦 256 MiB）。

---

## 4. 仓库 CLI 与 opdomp 路径对比（生产可达性）

| 能力 | `opdomp_image` | `.venv/bin/media generate image` |
|---|---|---|
| 指定 8K / aspectRatio | ✅ `aspectRatio`+`resolution` → body `output` | ❌ 无 `--resolution/--aspect-ratio`；只按 `--platform` 缩放出宽高，`amr.py:270-276` 固定选该画幅**最小** profile（1K） |
| 指定 `outputFormat=svg/jpeg`、`thinkingLevel`、`background`、`task=upscale` | ✅ 全部透传（dryRun 实测） | ❌ 无对应参数；`generate_image` body 只有 `model,prompt,output?,seed?,images?`（`amr.py:269-281`），永远走 provider 默认 `png` |
| 参考图（edits） | ✅ `references` → `images[]` + `$upload:n`；`max_input_images=14` | ✅ `--ref` 可上传，但只能生成默认 png 且最小分辨率 |
| 输出位置 | 仅 workspace（或用户级 `allowOutsideWorkspace`）；拒绝覆盖已有文件 | 任意本地 `--out`；但拒绝覆盖；只接受 `.png/.jpg/.jpeg`（`generate.py:20,204-209`） |
| 平台 cover target | 不自动缩放；输出实测尺寸进 sidecar，可另行 `media compose cover`/ffmpeg | `--platform youtube` 时 ffmpeg `scale+crop` 到平台 target 并检查 `max_bytes`（`generate.py:144-159`），但源图是 1K 上采样 |
| 计费/授权 | 需 `generationApproval`（会话中 dryRun 免费，paid 需审批） | 需环境变量 `AMR_API_KEY`；本会话 shell 未设置（`env | grep -c '^AMR_'` = 0；`.venv/bin/media generate models --kind image --json` → `media: error: AMR auth_failed: AMR_API_KEY is not set`，exit 1） |
| 模型目录核对 | `opdomp_models`（entitled）与 public catalog | `media generate models` 走 `/v1/models`（含未 entitled 的 `nano-banana-3-lite`，提交会 `model_not_found`；`docs/GENERATION.md:164`） |

- 仓库里 `media compose cover`（Chromium headless，`/usr/bin/chromium` 存在；`docs/TOOLING.md:141` Chromium 155 已验证）：按平台 `generation.targets.cover` 精确渲染并校验 target `formats/max_bytes`，写 `.generation.json`，背景 sidecar sha256 匹配时继承 `synthetic:true`（`docs/GENERATION.md:96`；`compose.py:299-312,363,397-399,429-433`）。适合做 3840×2160 封面二次排版（标题字），但不是 8K 生成器。

---

## 5. 推荐交付链：2:3 8K 海报 + 3840×2160 YouTube 封面（含新「巨石手柄」设定）

### 5.0 题材/提示词更新（DualSense-like 巨石手柄 × 2001×Apes）
- **核心意象**：把「MONOLITH」替换为原创的 **obsidian monolithic game controller**——一整块黑曜石/漆黑抛光石材般的整体式游戏手柄巨石，对称握把轮廓，中央触摸板周围一圈冷白/冰蓝发光灯带，自适应扳机造型；**不出现 Sony / PlayStation 文字、PS logo、DualSense 商标**。与 2001 的 1:4:9 巨碑比例/黑色镜面质感、Apes 的黎明森林/原始部族/宇航员史诗场景融合。
- 2:3 海报提示词要点（英文可直接入 prompt）：`"A towering obsidian black monolithic game controller, an original monolithic handheld-controller sculpture with symmetric grips, a glowing light bar around its central touchpad, adaptive trigger forms, no brand logos or text; standing upright like a 1:4:9 monolith at dawn in a misty primeval forest, silhouetted apes in ritual awe, distant astronauts and a pale sun in the sky, 2001: A Space Odyssey × Dawn of the Planet of the Apes cinematic sci-fi epic, ultra-detailed, dramatic rim light, film grain, vertical 2:3 poster composition, no text, no watermark"`；`thinkingLevel:"high"`、`outputFormat:"jpeg"`。
- 16:9 YouTube 封面提示词要点：同一巨石手柄置于画面中央偏左/黄金分割，右侧留出标题安全区；背景为黎明星球地平线/森林剪影/宇航员与猿群对峙；保持与海报同色调（黑曜石+冷白光带+暖黎明）；`aspectRatio:"16:9"`，`outputFormat:"jpeg"` 或 `png`（目标最终 3840×2160）。
- 构图注意（对 2:3 → 16:9 裁切）：若 8K 长边 8192，2:3 画面为 5461×8192；中心裁成 16:9 仅保留 5461×3072（垂直仅 37.5%），会切掉头顶/脚部。**不要把海报当唯一封面源**；要么单独生成 16:9，要么海报主体集中在中央 1/3 条带并接受上下裁切。

### 5.1 Step 0（可选但推荐，$0.0336）：1K 16:9 像素定标探针
- 调 `opdomp_image`：`model:"nano-banana-3", prompt:"calibration", aspectRatio:"16:9", resolution:"1K", outputFormat:"jpeg", out:"work/dawn/calib-1k-16x9.jpg"`。
- 读返回/sidecar 的 `width/height`（`results.ts:198-206` 记录实测几何；`assets.ts:310-312` 从文件头读尺寸）。确定 1K/8K 长边规则后再下 8K 单。
- 若跳过定标，按假设 A（8K 长边 8192）规划，但保留 7680 可能。

### 5.2 Step 1：2:3 8K 海报生成
- 调用（工具参数；`out` 必须在 workspace 内，先建 `work/dawn/` 目录由工具创建）：
  ```json
  {
    "model": "nano-banana-3",
    "prompt": "…（§5.0 2:3 提示词）…",
    "aspectRatio": "2:3",
    "resolution": "8K",
    "outputFormat": "jpeg",
    "thinkingLevel": "high",
    "out": "work/dawn/poster-8k-2x3.jpg",
    "dryRun": false
  }
  ```
  - 预估费用 `$0.3402`；`dryRun:true` 先验证（已实测通过）；paid 需 `generationApproval`。
  - **不要传 `seed`**（nano-banana-3 schema 禁止）；不要 `background:"transparent"` 配 jpeg（元数据冲突）；`n=1` 默认。
- 产出后立即校验：`ffprobe -v error -select_streams v:0 -show_entries stream=width,height,codec_name -of json work/dawn/poster-8k-2x3.jpg` 或 `magick identify -format '%wx%h %m %b' work/dawn/poster-8k-2x3.jpg`；确认 `bytes` 与 sidecar `output.sha256/bytes/width/height`。
- **失败/拒绝兜底阶梯**（付费前无法确认服务端是否拒 8K 输出；建议首单先试 8K jpeg）：
  1. 8K 2:3 JPEG（首选，最稳达到 8K 且体积最可能 <15 MiB）。
  2. 若 8K 被拒/超时/服务端 15 MiB：`4K 2:3 jpeg`（`$0.113`，约 2731×4096 / 可能 2732×4096 或 2560×3840，视规则）；再本地 Lanczos 放大到 8K 长边（见 §5.3 命令，把目标设为 5461×8192 或 5120×7680 视定标结果）。
  3. 若需无损母版：`4K 2:3 png`（体积 ~5–25 MiB，远低于 8K PNG）→ 本地放大；或先 4K 再 `opdomp_image` edits `options:{"task":"upscale"}` + `resolution:"8K"`（dryRun 已验证 route/body；仍需付费且输出 8K，风险同 8K）。
  4. 8K SVG（`outputFormat:"svg"`）仅作矢量实验支线：需 `magick`/`rsvg-convert` 光栅化，且 `media` 管线不接受 svg 源，不建议主链。
- 所有产物在 workspace 内生成后，可用 `cp`/报告搬运到 `/fast/scratch/dawn/...`（opdomp 工具自身拒绝越界输出）。

### 5.3 Step 2：3840×2160 YouTube 封面
- YouTube target（SOURCE `platforms/youtube.json` `generation.targets.cover`）：`3840×2160`，`jpg` 或 `png`，`max_bytes: 52428800`（50 MiB）；thumbnails.set 还要求 16:9、最小宽 640（`platforms/youtube.json` notes）。平台 `media verify`/metadata 会检查该目标。
- **方案 A（推荐，画面质量最好，追加一次 AMR 生成）**：单独生成 16:9 封面（可带海报做 reference，保证同世界观）。
  - 16:9 生成：`aspectRatio:"16:9", resolution:"8K"`（或省钱的 `"4K"`，$0.113）`outputFormat:"jpeg"`，`thinkingLevel:"high"`；若要引用海报：先把海报压成 ≤15 MiB 的 jpeg 放 workspace（例如 `magick work/dawn/poster-8k-2x3.jpg -resize '2048x3072>' -quality 92 work/dawn/poster-ref.jpg`），然后 `references:["work/dawn/poster-ref.jpg"]`（走 `/images/edits`；输入 reference 受 15 MiB 限制，且本地文件必须 magic=JPEG/PNG/WebP，不能是 SVG；dryRun 对 edits 已验证）。注意 `references` 会改变路线，prompt 应写"recompose as 16:9 cover, keep same monolith controller and mood"。
  - 本地降到精确 3840×2160（FFmpeg，Lanczos + 强制裁切；输入可能是 8192×4608 或 7680×4320）：
    ```bash
    ffmpeg -y -nostdin -hide_banner -v error -i work/dawn/cover-raw-16x9.jpg \
      -vf "scale=3840:2160:force_original_aspect_ratio=increase:flags=lanczos,crop=3840:2160,setsar=1" \
      -frames:v 1 -q:v 2 -update 1 -f image2 out/dawn/youtube-cover-3840x2160.jpg
    ```
    （若已严格 16:9，`force_original_aspect_ratio=increase` 不会产生额外裁切；要极致可控可先 `scale=3840:2160:flags=lanczos`，再用 `crop=3840:2160` 兜底。）
  - ImageMagick 等价：
    ```bash
    magick work/dawn/cover-raw-16x9.jpg -filter Lanczos -resize '3840x2160^' \
      -gravity center -extent 3840x2160 -strip -quality 95 out/dawn/youtube-cover-3840x2160.jpg
    ```
    （`^` 表示填满后中心裁切；`-strip` 去元数据；输出 JPEG 约 1–4 MB，远低于 50 MiB。）
  - 校验：`ffprobe`/`magick identify` 确认 `3840x2160` 与 bytes ≤ 52,428,800；`file` 确认为 JPEG/PNG。
- **方案 B（零追加生成费用，排版+裁切）**：以 8K 海报为背景用仓库现成 `media compose cover`（本地 Chromium，CSP 无网络，输出精确 3840×2160 并校验 50 MiB，sidecar 继承 `synthetic:true`）：
  ```bash
  .venv/bin/media compose cover --background work/dawn/poster-8k-2x3.jpg \
    --title "DAWN OF THE PLANET OF THE AGENTS" --subtitle "A 2001 × Apes Story" \
    --template title-band --platform youtube --out out/dawn/youtube-cover.jpg --json
  ```
  - 背景会被缩放到填满 3840×2160（中心裁切），2:3 → 16:9 会丢失上下约 62.5% 高度 → 只有主体在中央条带时可用；否则用方案 A 单独生成 16:9 再 compose 加标题。
- **方案 C（纯本地从 2:3 裁切，不推荐）**：
  ```bash
  ffmpeg -y -hide_banner -v error -i work/dawn/poster-8k-2x3.jpg \
    -vf "crop=iw:iw*9/16:0:(ih-iw*9/16)/2,scale=3840:2160:flags=lanczos,setsar=1" \
    -frames:v 1 -q:v 2 -update 1 -f image2 out/dawn/youtube-cover-crop.jpg
  ```
- **Provenance/disclosure**：AMR 生成资产由 `opdomp_image` 自动写 `<asset>.generation.json`（`synthetic:true`，含实测 `output.width/height`、`sha256`、`bytes`、model、request output/aspect_ratio/resolution/output_format/thinking_level 等；`results.ts:148-217`、`sidecar.ts:94-144`）。本地缩放/裁切的最终封面，若走 `media compose cover` 会自动生成自己的 sidecar；若纯 ffmpeg 缩放，需在生成清单/`media metadata --generated` 中保留原 sidecar 并说明 postprocess，且 YouTube 上传需要 `status.containsSyntheticMedia=true` 披露（`platforms/youtube.json` generation.disclosure）。

### 5.4 预算与耗时（INFERENCE）
- 定标 1K 16:9：$0.0336（可选）。
- 8K 2:3 JPEG 海报：$0.3402；8K 16:9 JPEG 封面：$0.3402 → 两张 8K 合计 $0.6804（含可选定标 1K 探针 $0.0336 则为 $0.714）。若封面用 4K（$0.113）总计约 $0.4532（含定标约 $0.4868）。8K 为 4K 的 3.01 倍价；成本可控。
- 8K 任务生成耗时未知（历史 1K nano-banana-3 任务约 20 s：23:31:25Z→23:31:45Z，`evidence/generation-unlimited-2026-12-11.json`）；异步 poll 默认 2 s 起 ×2 退避至 10 s，最大 30 min（`client.ts:31-34`；`docs/USAGE.md:99`）。

---

## 6. 未知项与后续付费验证清单

1. **8K 精确像素**：需 1K 非 1:1 探针（$0.0336）或直接 8K 实测；schema 无像素表。
2. **服务端是否对生成输出执行 15 MiB/其他大小限制**：公开文档/插件源码均无依据；需一次 8K PNG（或 8K JPEG）paid 观测是否被拒、返回 bytes/尺寸/耗时。
3. **8K `svg` 输出语义**：是否矢量（viewBox 缩放）或嵌入栅格；dryRun 只验证 schema。
4. **`background:"transparent"` + `outputFormat:"jpeg"`**：dryRun 通过但 capabilities 标注不允许，paid 行为未知。
5. **`nano-banana-3` edits `task:"upscale"` 的效果与计费档**：dryRun 通过，未 paid 验证；是否按 8K 档 $0.3402 计费未知。
6. **AMR_API_KEY**：本会话 shell 未设置，`.venv/bin/media generate *` 全部 `auth_failed`；实际 paid 只能走具备凭证的 `opdomp_image`（需审批）或由有 key 的环境走 `media generate`（但该 CLI 不支持 8K/格式选择）。
7. 本报告未执行任何付费调用；`opdomp_image` dryRun 均未写文件（`out` 越界时在 preflight 即被拒，省略 `out` 时 dryRun 不落盘）。
