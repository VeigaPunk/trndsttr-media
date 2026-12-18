# Wave 1 · Lane 04 · Video Dry-Run 实测报告（DAWN OF THE PLANET OF THE AGENTS）

**设定更新（2026-12-17，Main IRC 最高优先级）**：片中 MONOLITH 改为 **黑曜石般的黑色整体式 DualSense 风格游戏手柄/巨石**（对称握把、中央触摸板周围发光灯带、自适应扳机；**禁止 Sony/PlayStation 商标文字与 logo**，原创"巨石手柄"设计）。本报告所有 dryRun 提示词、Hero Shot 参数对象、策略均按此设定执行。

**范围与纪律**：全程只读；未调用任何付费生成（全部 `opdomp_video` 带 `dryRun:true`，`opdomp_models` 只读；未调用 `opdomp_upload`/`opdomp_pipeline`）。未编辑 repo 文件。仅写入本报告与已清理的 `/fast/scratch/dawn/tmp/tiny.mp4` 临时文件（测试 workspace 外路径拒绝用，已删除）。`out/dawn/` 目录在本 lane 开始前已存在（内容仅 `_recon/meta.json`，属其他 lane；本 lane 的 dryRun 未在 repo 产生任何文件，`ls -la /home/vgpnk/Projects/ytchan/out/dawn` 实测确认）。

**工具可用性**：本 session `opdomp_models`、`opdomp_video` 均可用（MEASURED）。plugin 源码/文档位于 `/home/vgpnk/.omp/plugins/node_modules/opdomp/`（MEASURED，`ls` exit 0）。

---

## 1. 结论摘要（TL;DR）

| 模型 id | 1080p | 21:9 | 最长可过 dryRun 时长 | 原生生成音频 | 图像参考 | 音频参考 | 视频参考 | 1080p 公开价 | 结论 |
|---|---|---|---|---|---|---|---|---|---|
| `doubao-seedance-2-5-260628` | ✅ | ✅ | **30s**（31 拒绝） | ✅ `generate_audio` | ≤1（`first_frame`\|`reference`；**无 `last_frame`**） | ✅（`audios[]`，本地未限数量） | ✅（`videos[]`，本地未限数量） | 按 token：1080p/true $7.0、false $11.7 /1M tokens | 唯一支持音频参考 + 原生音频 + 1080p 30s；**带 `first_frame` 时 ratio 必须省略或 `adaptive`** |
| `kling-4.5-preview` | ✅ | ✅ | **45s**（46 拒绝） | ❌（`generate_audio` 未发布，传 `generateAudio:true` 被拒） | ≤2（`first_frame`/`last_frame`，role 必填，仅 jpeg/png） | ❌（`audios` 未发布，被拒） | ❌（schema 无 `videos`；未测，INFERENCE 同拒） | $0.2198/s → 30s ≈ $6.59 / 45s ≈ $9.89 | 最长 45s + 首尾帧控制；**静音**，需另铺音轨 |
| `wan3.0-video-prime` | ✅ | ✅ | **30s**（31 拒绝；`-1` 哨兵可过） | ✅ `generate_audio` | ≤5（`first_frame`/`last_frame`/`reference`） | ✅ ≤1 | ✅ ≤1（总输入 ≤5） | $0.28/s → 30s = $8.40 | 30s 带音频 + 三模态参考 + 首尾帧；$0.28/s 最贵档之一 |
| `happywan-prime` | ✅ | ✅ | **45s**（46 拒绝；`-1` 哨兵可过） | ✅ `generate_audio` | ≤5（`first_frame`/`last_frame`/`reference`） | ✅ ≤1 | ✅ ≤1（总输入 ≤5） | $0.28/s → 45s = $12.60 | **Hero Shot 首选**：1080p 21:9 45s 原生音频 + 全参考模态 |
| `magi-2` | ✅（唯一分辨率） | ✅ | **10s**（11 拒绝；但描述写 4–5s，服务端是否接受 6–10s 未知） | ⚠️ 只能 `true`（`generateAudio:false` 被 schema 拒；不传时 body 不含 `generate_audio`，服务端默认 true） | ≤10（`first_frame`/`last_frame`/`reference`） | ❌（被拒） | ❌（schema 无 `videos`，INFERENCE） | $0.08/s → 5s $0.40 / 10s $0.80 | 最便宜短镜头（5s 约 $0.40），适合 B-roll/插入镜头 |

- **统一路由**：全部模型 `route = "/videos/tasks"`（工具返回的相对路径；catalog `endpoints` 完整路径为 `/api/v1/media/videos/tasks`、`.../{taskId}`、`.../{taskId}/content`）。证据等级：MEASURED（dryRun 返回 + `opdomp_models`）。
- **标准 body 键**：`model`、`prompt`、`duration`（named param `durationSeconds`）、`ratio`（`aspectRatio`）、`resolution`、`generate_audio`（`generateAudio`）、`watermark`、`omni_reference_task_type`（`omniReferenceTaskType`）、`images[].{asset_id,role}`、`videos[].{asset_id}`、`audios[].{asset_id}`。证据等级：MEASURED（dryRun body 实测）+ SOURCE（`src/amr/schema.ts` `videoBody()`）。
- **dryRun 语义**：`opdomp_video {..., dryRun:true}` 走 `generationApproval→read`，调用 `AmrClient.validate`：一次 catalog GET + 本地 schema/上传预检，**不 upload、不 POST、不写 out/sidecar、不建目录、不建 state/job**；本地参考在 body 中以 `$upload:<n>` 占位，路径列在 `uploads[]`；committed `ma_` id 原样透传不重复上传。证据等级：SOURCE（`docs/USAGE.md:252-392`、`src/amr/client.ts:242-252`、`src/tools/video.ts:189-210`）+ MEASURED（多次 dryRun 后 repo 无新文件）。

---

## 2. 实测命令与精确结果

说明：本节 `opdomp_video` / `opdomp_models` 为 tool 调用（无 shell exit code）；错误为工具返回的 `AMR <code>: <message>`。bash 检查均 exit 0。

### 2.1 基线指定调用（全部 dryRun:true）

1. **seedance text-only**（1080p 16:9 30s generateAudio true）
   - 调用：`opdomp_video {model:"doubao-seedance-2-5-260628", durationSeconds:30, aspectRatio:"16:9", resolution:"1080p", generateAudio:true, dryRun:true, out:"out/dawn/recon-seedance-t2v.mp4"}`
   - 结果（MEASURED）：`{"dryRun":true,"model":"doubao-seedance-2-5-260628","kind":"video","route":"/videos/tasks","body":{"model":"doubao-seedance-2-5-260628","prompt":"...","duration":30,"ratio":"16:9","resolution":"1080p","generate_audio":true},"uploads":[]}`

2. **seedance + first_frame**（原始请求 `aspectRatio:"16:9"`）
   - 结果（MEASURED）：**失败** `AMR invalid_arguments: request does not satisfy the selected model's input schema`
   - 原因（MEASURED，raw schema `allOf.if/then`）：`images` 含 `role in [first_frame,last_frame]` 时 `ratio` 必须 `const "adaptive"`（或缺省）。`opdomp_models {model:"doubao-seedance-2-5-260628", schema:"raw"}` 显示该 if/then。

3. **seedance + first_frame（修正 `aspectRatio:"adaptive"`）**，30s 1080p generateAudio true，reference `out/lunar-spellcast/assets/images/lunar-cover-youtube.png` role `first_frame`
   - 结果（MEASURED）：
   ```json
   {"dryRun":true,"model":"doubao-seedance-2-5-260628","kind":"video","route":"/videos/tasks",
    "body":{"model":"doubao-seedance-2-5-260628","prompt":"...",
      "images":[{"role":"first_frame","asset_id":"$upload:0"}],
      "duration":30,"ratio":"adaptive","resolution":"1080p","generate_audio":true},
    "uploads":["/home/vgpnk/Projects/ytchan/out/lunar-spellcast/assets/images/lunar-cover-youtube.png"]}
   ```
   - 变体：`aspectRatio` 省略（30s 1080p first_frame generateAudio true）也通过（MEASURED），body 含 `images:[{role:first_frame,asset_id:"$upload:0"}]`、`duration:30`、`resolution:"1080p"`、`generate_audio:true`，无 `ratio` 键；`uploads` 同上。
   - 变体：`aspectRatio:"21:9"` 无参考 30s 1080p generateAudio true 通过（MEASURED），body `ratio:"21:9"`。

4. **kling-4.5-preview text-only**（1080p 21:9 30s）
   - 调用：`opdomp_video {model:"kling-4.5-preview", durationSeconds:30, aspectRatio:"21:9", resolution:"1080p", dryRun:true, ...}`
   - 结果（MEASURED）：`body: {"model":"kling-4.5-preview","prompt":"...","duration":30,"ratio":"21:9","resolution":"1080p"}`，`uploads: []`。无 `generate_audio` 字段。

5. **kling-4.5-preview + first_frame+last_frame**
   - 原始 `aspectRatio:"21:9"` → **失败** `AMR invalid_arguments: request does not satisfy the selected model's input schema`（同因：raw schema `allOf.if/then` 要求有 frame 角色时 `ratio` 为 `adaptive`；且 raw schema 有 `else` 禁止无图时 `ratio:"adaptive"`）。（MEASURED）
   - 修正 `aspectRatio:"adaptive"`，30s 1080p，refs `[ {lunar-cover-youtube.png, first_frame}, {lunar-cover-tiktok.jpg, last_frame} ]` → 通过（MEASURED）：
   ```json
   {"body":{"model":"kling-4.5-preview","prompt":"...",
     "images":[{"role":"first_frame","asset_id":"$upload:0"},{"role":"last_frame","asset_id":"$upload:1"}],
     "duration":30,"ratio":"adaptive","resolution":"1080p"},
    "uploads":[".../lunar-cover-youtube.png",".../lunar-cover-tiktok.jpg"]}
   ```
   - 单 first_frame（45s 1080p adaptive watermark:false）通过（MEASURED）：body 含 `watermark:false`、`images:[{role:first_frame,asset_id:"$upload:0"}]`、`duration:45`、`ratio:"adaptive"`、`resolution:"1080p"`，1 upload。
   - 单 last_frame（10s 1080p adaptive）通过（MEASURED）：`capabilities.allow_standalone_last_frame=true`。
   - **危险缺口**：kling 无图 + `ratio:"adaptive"` 的 dryRun **通过**（MEASURED），但 raw schema 的 `else` 明确要求无 frame 时 `ratio != adaptive` → 服务端可能拒。原因：本地 `matches()` 只评估 `if/then`，**从不评估 `else`**（SOURCE `src/amr/schema.ts` `matches()`）。生产上严禁无图传 `adaptive`。

6. **wan3.0-video-prime**（1080p 21:9 30s generateAudio true）
   - 结果（MEASURED）：`body: {"model":"wan3.0-video-prime","prompt":"...","duration":30,"ratio":"21:9","resolution":"1080p","generate_audio":true}`，`uploads: []`。
   - `durationSeconds:-1` 通过（MEASURED）：body `duration:-1`（schema 默认 `-1`；capabilities 列表含 `-1` 且 default 5）。
   - 带 first_frame+last_frame + ratio `21:9` 30s generateAudio true 通过（MEASURED）：raw schema **无** if/then，不强制 adaptive。
   - 单独 last_frame（10s 1080p 21:9）**通过 dryRun**（MEASURED），尽管 capabilities `allow_standalone_last_frame=false` → 本地校验不检查该 capability，服务端可能拒（INFERENCE；见 §4 缺口）。
   - 三模态参考（2 image first+last + 1 video `work/lunar-spellcast/tmp/core/smoke/lunar-smoke-10s-portrait.mp4` + 1 audio `out/lunar-spellcast/assets/sfx/mark-1301.wav`，总 4 ≤5）通过（MEASURED）：body 含 `images`(2)、`videos`(1)、`audios`(1)、`duration:30`、`ratio:"21:9"`、`resolution:"1080p"`、`generate_audio:true`；`uploads` 4 项。

7. **happywan-prime**（1080p 21:9 45s generateAudio true）
   - 结果（MEASURED）：`body: {"model":"happywan-prime","prompt":"...","duration":45,"ratio":"21:9","resolution":"1080p","generate_audio":true}`，`uploads: []`。
   - `watermark:false` 传参通过（MEASURED）：body 含 `"watermark":false`（键顺序在首位）。
   - `durationSeconds:-1` 通过（MEASURED）：body `duration:-1`。
   - 2 image refs（first_frame+last_frame）+ 1 audio ref + ratio `adaptive` 45s 1080p generateAudio true 通过（MEASURED）：body `images`(2)、`audios`(1)、`duration:45`、`ratio:"adaptive"`、`resolution:"1080p"`、`generate_audio:true`；`uploads` 3 项。
   - 1 image(ref first_frame) + 1 video + 1 audio + ratio `adaptive` 20s 1080p generateAudio true 通过（MEASURED）：body `images`(1)、`videos`(1)、`audios`(1)、`duration:20`、`ratio:"adaptive"`、`resolution:"1080p"`、`generate_audio:true`；`uploads` 3 项。

8. **magi-2**（1080p 16:9 5s）
   - 结果（MEASURED）：`body: {"model":"magi-2","prompt":"...","duration":5,"ratio":"16:9","resolution":"1080p"}`，`uploads: []`（未传 `generateAudio` 时 body 不含 `generate_audio`，schema default true）。
   - 10s 也通过本地 dryRun（MEASURED）：`duration:10`。11s 被拒 `AMR invalid_arguments: unsupported model option`（MEASURED）。raw schema duration enum `[5,4,6,7,8,9,10]`，但模型描述与 `docs/MODELS.md:142` 写 "4–5 s" → **6–10s 服务端是否接受未知**（INFERENCE 风险）。
   - `generateAudio:false` 被拒（MEASURED）：`AMR invalid_arguments: request does not satisfy the selected model's input schema`（raw schema `generate_audio` 为 `enum:[true]`）。
   - 图像参考：schema `images.maxItems=10`、capabilities `max_input_images=10`（MEASURED，raw schema + `opdomp_models`）；docs/MODELS.md:142 的 "≤5" 已过时。

### 2.2 音频参考与全模态参考实测

- **seedance audioReference**（10s 720p 16:9 generateAudio true，`audioReferences:["out/lunar-spellcast/assets/sfx/mark-1301.wav"]`）→ 通过（MEASURED）：
  ```json
  {"body":{"model":"doubao-seedance-2-5-260628","prompt":"...",
    "audios":[{"asset_id":"$upload:0"}],"duration":10,"ratio":"16:9","resolution":"720p","generate_audio":true},
   "uploads":["/home/vgpnk/Projects/ytchan/out/lunar-spellcast/assets/sfx/mark-1301.wav"]}
  ```
- **seedance 三模态**（first_frame + videoReference + audioReference + omniReferenceTaskType:"reference"，10s 1080p adaptive generateAudio true）→ 通过（MEASURED）：body 含 `omni_reference_task_type:"reference"`、`images:[{role:first_frame,asset_id:"$upload:0"}]`、`videos:[{asset_id:"$upload:1"}]`、`audios:[{asset_id:"$upload:2"}]`、`duration:10`、`ratio:"adaptive"`、`resolution:"1080p"`、`generate_audio:true`；`uploads` 3 项（png、mp4、wav）。
- **wan3.0-video-prime audioReference**（10s 1080p 21:9 generateAudio true）→ 通过（MEASURED），body `audios:[{asset_id:"$upload:0"}]`，1 upload。
- **happywan-prime** 对 audio/video ref 通过（见 2.1.7）。
- **kling audioReference** → **拒绝** `AMR invalid_arguments: model does not publish audios`（MEASURED）。
- **magi-2 audioReference** → **拒绝** `AMR invalid_arguments: model does not publish audios`（MEASURED）。

### 2.3 拒绝矩阵（全部 MEASURED，除非标注）

| 调用 | 返回错误 |
|---|---|
| seedance first_frame + ratio `16:9` | `AMR invalid_arguments: request does not satisfy the selected model's input schema` |
| kling first+last + ratio `21:9` | `AMR invalid_arguments: request does not satisfy the selected model's input schema` |
| seedance role `last_frame` | `AMR invalid_arguments: model does not publish image role last_frame` |
| kling `generateAudio:true` | `AMR invalid_arguments: model does not publish generate_audio` |
| kling `audioReferences:[wav]` | `AMR invalid_arguments: model does not publish audios` |
| magi-2 `audioReferences:[wav]` | `AMR invalid_arguments: model does not publish audios` |
| magi-2 `generateAudio:false` | `AMR invalid_arguments: request does not satisfy the selected model's input schema` |
| seedance duration 31 / kling 46 / wan3prime 31 / happywanprime 46 / magi-2 11 | `AMR invalid_arguments: unsupported model option` |
| seedance 参考不存在 `out/dawn/does-not-exist.png` | `AMR asset_error: cannot read reference media` |
| seedance `references:[wav]`（错误模态） | `AMR invalid_arguments: references: expected image reference media, got audio` |
| seedance `videoReferences:["/fast/scratch/dawn/tmp/tiny.mp4"]`（workspace 外） | `AMR invalid_arguments: videoReferences: path "/fast/scratch/dawn/tmp/tiny.mp4" resolves outside the workspace "/home/vgpnk/Projects/ytchan"; use a path inside the workspace, or set the user-level opdomp setting allowOutsideWorkspace` |
| kling 无图 + ratio `adaptive` | ⚠️ **未拒绝**（通过 dryRun）但 raw schema `else` 禁止 → 服务端风险 |

### 2.4 本地预检与上传约束（SOURCE + MEASURED）

- 本地参考路径必须位于 workspace `/home/vgpnk/Projects/ytchan` 内；`/fast/scratch/dawn/tmp/...` 绝对路径被拒（MEASURED，见上）。每路参考先做存在性、MIME 魔数嗅探、模态与大小预检（SOURCE `src/amr/assets.ts:93-134`，`src/amr/client.ts:47-52`）。
- 模态嗅探（SOURCE `src/amr/assets.ts:62-87`）：PNG/JPEG/WebP/GIF/BMP；MP4/MOV（`ftyp`）；WAV（RIFF/WAVE）；MP3（ID3 / frame sync）。
- 大小限制（MEASURED，`opdomp_models`）：
  - `doubao-seedance-2-5-260628`、`wan3.0-video-prime`、`happywan-prime`：image ≤30 MiB（jpeg/png/webp/bmp），video ≤200 MiB（mp4/quicktime），audio ≤15 MiB（wav/mpeg）。
  - `kling-4.5-preview`：仅 image jpeg/png ≤30 MiB（no by_modality）。
  - `magi-2`：仅 image webp/jpeg/png ≤30 MiB。
- 实测素材：`out/lunar-spellcast/assets/images/lunar-cover-youtube.png` 10,324,509 B（PNG 3840×2160 16:9，SHA-256 `3558161c…dcbe`）；`lunar-cover-tiktok.jpg` 183,836 B（JPEG 1080×1920 9:16，SHA-256 `dfdb6726…d4cf`）；`mark-1301.wav` 76,844 B（RIFF PCM 48k stereo，SHA-256 `93cb7fb1…71fe`）；`work/lunar-spellcast/tmp/core/smoke/lunar-smoke-10s-portrait.mp4` 27,974,721 B（MEASURED，`file`/`sha256sum`/`find` exit 0）。均在限制内。
- `references` 的 role 对象触发 `imageReferences` 路径以保持顺序；本地文件生成 `$upload:<n>`；已提交 `ma_` id 透传（SOURCE `src/tools/video.ts:56-198`、`src/amr/schema.ts` `attach()`/`isAssetId`）。MEASURED：所有本地参考 dryRun 均列出 `uploads[]` 绝对路径且 body 用 `$upload:<n>`。

---

## 3. 定价（公开目录，MEASURED：`opdomp_models {kind:"video", source:"public"}`）

| 模型 | 计价 | 1080p 单价 | 本 lane 目标时长成本 |
|---|---|---|---|
| `doubao-seedance-2-5-260628` | 1M tokens | 1080p / true $7.0；1080p / false $11.7（480p/720p：true $6.4，false $10.7） | 30s 的 token 数未公布 → 成本未知（INFERENCE） |
| `kling-4.5-preview` | per second | $0.2198/s（480p $0.0588/s） | 30s ≈ $6.59；45s ≈ $9.89 |
| `wan3.0-video-prime` | per second | $0.28/s（720p $0.14，480p $0.068） | 30s = $8.40 |
| `happywan-prime` | per second | $0.28/s（720p $0.14，480p $0.068） | 45s = $12.60 |
| `magi-2` | per second | $0.08/s | 5s = $0.40；10s = $0.80 |
| `wan3.0-video`（非 prime） | per second | $0.165025/s | 参考：30s ≈ $4.95 |
| `happywan`（非 prime） | per second | $0.165025/s | 参考：45s ≈ $7.43 |

注意：公开目录中 `happywan-prime`、`wan3.0-video-prime`、`kling-4.5-preview`、`doubao-seedance-2-5-260628`、`magi-2` 均 `entitled:true`（MEASURED）；docs/CATALOG.md:196-197 记录 router web 页面漏列 `happywan-prime`/`wan3.0-video-prime`（SOURCE），但原生目录可用。

---

## 4. 风险与缺口（生产前必读）

1. **本地 dryRun 不评估 JSON Schema `else`**（SOURCE `src/amr/schema.ts` `matches()` 仅处理 `if/then`）。实测 kling 无图 + `ratio:"adaptive"` 通过 dryRun，但 raw schema `else` 禁止 → 付费提交可能被服务端拒。对策：kling 无参考一律显式标准比例（如 `21:9`），有 frame 才用 `adaptive` 或省略。（MEASURED + SOURCE）
2. **本地 dryRun 不检查 capabilities `allow_standalone_last_frame=false`**（SOURCE 全 src grep 无引用）。wan3.0-video-prime/happywan-prime 单独 `last_frame` 通过 dryRun 但服务端可能拒 → 对策：始终配 `first_frame` 或改用 `reference` 角色。（MEASURED + INFERENCE）
3. **magi-2 时长矛盾**：schema enum 4–10 且 10s 过 dryRun，但描述 "4–5s"、docs/MODELS.md:142 "4 or 5 s" → 付费前先用 5s 验证；6–10s 视为未知。（MEASURED + SOURCE + INFERENCE）
4. **seedance/kling 首尾帧强制 `ratio=adaptive`**：有 `first_frame`/`last_frame` 时不能指定 `21:9`/`16:9`；输出比例跟随首帧图。现有 `lunar-cover-youtube.png` 是 16:9（3840×2160）、`lunar-cover-tiktok.jpg` 是 9:16（1080×1920），首尾不一致 → 若要做 21:9 首尾帧驱动，需先产出 21:9 的首帧/末帧（或改用 wan3prime/happywan-prime，它们无此 if/then，实测 21:9+frames 通过）。（MEASURED + SOURCE）
5. **seedance `videos[]`/`audios[]` 基数未发布**：本地不限制数量（无 maxItems/capabilities），多参考是否被服务端接受未知；`videos[]`/`audios[]` 提交也被 docs 标注 "no submit carrying one was observed"（SOURCE `docs/USAGE.md`/schema 注释）→ 首次付费使用音频/视频参考需小成本单测。（MEASURED + SOURCE + INFERENCE）
6. **kling 无原生音频**：`generateAudio`/`audioReferences` 均被拒；hero 若需环境声/配乐需后期合成或选 seedance/wan3prime/happywanprime。（MEASURED）
7. **`omni_reference_task_type`**：seedance/wan3prime/happywanprime 发布 `auto|reference|edit|extend`；kling/magi-2 未发布（INFERENCE 拒）。实测 seedance 传 `"reference"` 通过。
8. **prompt 长度上限**：5 个视频模型的 raw schema 均未发布 `maxLength`/`max_prompt_length`（MEASURED）；服务端上限未知（INFERENCE）。
9. **dryRun 不是付费能力/额度证明**（SOURCE `docs/USAGE.md:252-275`）：只证明本地 schema + catalog 校验通过；未实际提交，未验证账户额度/并发槽。

---

## 5. Hero Shot 参数对象（精确可执行；含 DualSense 巨石手柄设定）

### 5.1 首选 Hero（有原生音频、1080p 21:9 45s、全参考模态、约 $12.60）
**模型**：`happywan-prime`。**理由**：最长 45s、原生 1080p 21:9、原生 `generate_audio`、可挂 ≤5 图片 + 1 视频 + 1 音频参考、无 frames→adaptive 强制、`watermark:false` 可控。证据：MEASURED（dryRun 45s 21:9 1080p generateAudio true 通过；frames+audio 通过）。

`opdomp_video` 参数对象（付费时去掉 `dryRun` 或设 false）：
```json
{
  "model": "happywan-prime",
  "prompt": "Dawn on a prehistoric volcanic plain, 2001: A Space Odyssey meets Dawn of the Planet of the Apes. An obsidian-black monolithic game controller — an original monolithic gamepad design with symmetric grips, a luminous light bar framing the central touchpad, and sculpted adaptive-trigger forms, no brand text or logos — stands half-buried in the earth like a black monolith. Awe-struck ape silhouettes gather at its base, reaching toward the glowing light bar. Slow anamorphic 21:9 push-in from low angle, 35mm film grain, volumetric god rays piercing morning mist, dust motes, deep bass swell and orchestral sunrise chorale, cinematic, photoreal, epic scale.",
  "durationSeconds": 45,
  "aspectRatio": "21:9",
  "resolution": "1080p",
  "generateAudio": true,
  "watermark": false,
  "dryRun": true,
  "out": "out/dawn/hero-happywanprime-21x9.mp4"
}
```
实测 dryRun body（骨架，MEASURED）：
`route:"/videos/tasks"`；`body:{model:"happywan-prime", prompt:"...", duration:45, ratio:"21:9", resolution:"1080p", generate_audio:true}`；带 `watermark:false` 时 body 含 `watermark:false`；`uploads:[]`。

**带首尾帧 + 配乐参考的 Hero 变体**（若已有 21:9 首尾帧；当前仓库图比例不符，需新资产）：
```json
{
  "model": "happywan-prime",
  "prompt": "<同上 DualSense 巨石手柄 prompt>",
  "durationSeconds": 45,
  "aspectRatio": "21:9",
  "resolution": "1080p",
  "references": [
    {"file": "out/dawn/assets/hero-first-21x9.png", "role": "first_frame"},
    {"file": "out/dawn/assets/hero-last-21x9.png", "role": "last_frame"}
  ],
  "audioReferences": ["out/dawn/assets/hero-score.wav"],
  "generateAudio": true,
  "watermark": false,
  "dryRun": true,
  "out": "out/dawn/hero-happywanprime-frames.mp4"
}
```
（注意：`uploads` 将列出 3 个文件，body 中为 `$upload:0..2`；此组合的 45s/2-image+1-audio/adaptive 变体与 20s/image+video+audio/adaptive 变体均已实测通过 dryRun，MEASURED。）

### 5.2 备选 Hero（30s、带音频参考、成本未知/按 token）
`doubao-seedance-2-5-260628` 1080p 21:9 30s generateAudio true（无参考）或 1080p 16:9 30s + first_frame + audioReference：
```json
{
  "model": "doubao-seedance-2-5-260628",
  "prompt": "<同上 DualSense 巨石手柄 prompt>",
  "durationSeconds": 30,
  "aspectRatio": "21:9",
  "resolution": "1080p",
  "generateAudio": true,
  "dryRun": true,
  "out": "out/dawn/hero-seedance-21x9.mp4"
}
```
带首帧 + 音频参考变体（**`aspectRatio` 必须省略或 `"adaptive"`**；若首帧为 3840×2160，输出为 16:9）：
```json
{
  "model": "doubao-seedance-2-5-260628",
  "prompt": "<同上 DualSense 巨石手柄 prompt；由首帧推进>",
  "durationSeconds": 30,
  "aspectRatio": "adaptive",
  "resolution": "1080p",
  "references": [{"file": "out/lunar-spellcast/assets/images/lunar-cover-youtube.png", "role": "first_frame"}],
  "audioReferences": ["out/lunar-spellcast/assets/sfx/mark-1301.wav"],
  "generateAudio": true,
  "dryRun": true,
  "out": "out/dawn/hero-seedance-firstframe-audio.mp4"
}
```

### 5.3 静音长镜头备选（首尾帧精确控制，45s，约 $9.89）
`kling-4.5-preview`（**无音频**；无参考时用 `21:9`，有 frame 时 `adaptive`/省略；`watermark:false`）：
```json
{
  "model": "kling-4.5-preview",
  "prompt": "<同上 DualSense 巨石手柄 prompt，无音效描述>",
  "durationSeconds": 45,
  "aspectRatio": "21:9",
  "resolution": "1080p",
  "watermark": false,
  "dryRun": true,
  "out": "out/dawn/hero-kling-21x9.mp4"
}
```
带首尾帧时：`aspectRatio:"adaptive"`，`references:[{first_frame 21:9 图},{last_frame 21:9 图}]`；实测 30s + 16:9/9:16 现有图组合通过 dryRun（MEASURED，输出比例跟随首帧，需 21:9 首帧）。

### 5.4 短插入/B-roll（5s，约 $0.40）
`magi-2` 1080p 16:9 5s（`generateAudio` 不传即服务端默认 true；**不可传 false**）：
```json
{
  "model": "magi-2",
  "prompt": "<同上 DualSense 巨石手柄 prompt，精简为 5s 单镜头>",
  "durationSeconds": 5,
  "aspectRatio": "16:9",
  "resolution": "1080p",
  "dryRun": true,
  "out": "out/dawn/hero-magi2-5s.mp4"
}
```

---

## 6. 仍未知（需付费或额外探测才能确认）

- 服务端对 dryRun 通过的组合的实际接受度：magi-2 6–10s、wan3prime/happywanprime 单独 `last_frame`、kling 无图 `adaptive`、seedance 多 `videos[]`/`audios[]` 参考。
- seedance token 计费换算（30s 1080p 实际 token 数与美元成本）；所有模型真实生成耗时/时长偏差（`duration` 是请求值，实际文件时长需下载后 probe）。
- 服务端对 prompt 最大长度、并发槽/排队行为、`concurrency_slot_ttl_seconds=1800` 之外的任务超时。
- `watermark` 未传时的服务端默认值（kling 为 preview 模型，是否有水印未知）；kling 的 `generate_audio` 是否将通过 `options` 透传（schema 未发布 → 被本地拒绝）。
- 实际生成质量/风格一致性（本 lane 为只读 dryRun，无付费样片）。

## 7. 复现命令清单

- `opdomp_models {kind:"video"}`、`opdomp_models {kind:"video", source:"public"}`、`opdomp_models {model:"<id>"}`、`opdomp_models {model:"<id>", schema:"raw"}`（均只读；返回见上）。
- `opdomp_video {model, prompt, durationSeconds, aspectRatio, resolution, references?, videoReferences?, audioReferences?, generateAudio?, watermark?, omniReferenceTaskType?, dryRun:true, out}`（全部上列 25+ 次 dryRun；无付费调用）。
- bash 文件检查（exit 0）：`file out/lunar-spellcast/assets/images/lunar-cover-youtube.png out/lunar-spellcast/assets/images/lunar-cover-tiktok.jpg out/lunar-spellcast/assets/sfx/mark-1301.wav`；`sha256sum ...`；`find . -type f -iname '*.mp4' ...`；`ls -la out/dawn`。
- 源码/文档核对（SOURCE）：`src/amr/schema.ts`（`matches`、`videoBody`、`attach`、`prepare`）、`src/amr/client.ts:242-252`（`validate`）、`src/amr/assets.ts:62-134`（嗅探/限额）、`src/tools/video.ts:1-263`、`docs/USAGE.md:252-392`、`docs/MODELS.md:137-175,343`、`docs/CATALOG.md:185-215`。
