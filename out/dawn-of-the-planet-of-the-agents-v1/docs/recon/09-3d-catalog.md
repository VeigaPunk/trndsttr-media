# Wave 1 · 09 3d-catalog — AMR 3D 表面侦察（hy-3d-3.6 / tripo-3.0）

- 项目：DAWN OF THE PLANET OF THE AGENTS（2001: A Space Odyssey × Dawn of the Planet of the Apes）
- 目录：`/home/vgpnk/Projects/ytchan`（trndsttr-media）
- 链路：`opdomp_models` / `opdomp_3d` 均在当前会话可用（无需 bash 回退读源码）；插件源码/文档路径 `/home/vgpnk/.omp/plugins/node_modules/opdomp/`
- 规则：只读侦察；所有 `opdomp_3d` 调用均 `dryRun:true`，零付费、零上传、零生成；未修改仓库文件。
- **【重大设定更新 · 已并入本报告】** 片中 MONOLITH 改为 **DualSense 风格原创“巨石手柄”**（黑曜石质感整体式游戏手柄/巨石：对称握把、中央触摸板周围发光灯带、自适应扳机；不得出现 Sony/PlayStation 商标文字或 logo）。本报告所有提示词与资产方案均已按此改写；更新后的两条 text_to_model 已重新 dryRun 通过（见 §4.4/§4.5）。

---

## 1. 目录总览（Live AMR catalog）

| 模型 id | kind | 显示名 | 端点 | 价格 | 证据 |
|---|---|---|---|---|---|
| `hy-3d-3.6` | `3d_generations` / `3d` | Hunyuan 3D 3.6（Tencent） | `POST /api/v1/media/3d/tasks`, `GET …/tasks/{taskId}`, `GET …/tasks/{taskId}/content` | `$0.8 / task`（per_task，无阶梯） | **MEASURED**：`opdomp_models kind=3d` + `opdomp_models kind=3d source=public` 返回 `pricing.display:"$0.8 / task"`；**SOURCE** `docs/MODELS.md:231`（public catalog 价；entitled description 未发布价格） |
| `tripo-3.0` | `3d_generations` / `3d` | Tripo H3.1（web 显示 `Tripo 3.0`） | 同三条 3d 路由 | `$0.30 / task`（per_task，无阶梯） | **MEASURED**：`opdomp_models kind=3d source=public` 返回 `pricing.display:"$0.3 / task"` + entitled description `"… ($0.30/task)"`；**SOURCE** `docs/MODELS.md:232` |

- 两者 limits（entitled 返回 **MEASURED**）：
  - `hy-3d-3.6`: `max_file_bytes: 31457280`（30 MiB）, `allowed_mime_types: ["image/jpeg","image/png","image/webp"]`, `max_prompt_length: 1024`
  - `tripo-3.0`: `max_file_bytes: 31457280`, `allowed_mime_types: ["image/webp","image/jpeg","image/png"]`（**未发布** `max_prompt_length`）
- 下载默认 artifact 优先级（**SOURCE** `docs/MODELS.md:268-277`，documented 未实测）：Hy3D = `glb > fbx > obj > usdz > stl`；Tripo = `pbr_model > model > base_model > mesh > splat`。可用 `artifact?` 指定其它 `artifacts[].name`。
- 生成/处理均为异步 task；`dryRun:true` 路径返回 `{dryRun, model, kind, route, operationMode, body, uploads}`，不写文件、不上传、不建任务（**MEASURED** + **SOURCE** `docs/USAGE.md:513`）。

---

## 2. `hy-3d-3.6`（Hunyuan 3D 3.6）完整表面

### 2.1 10 个 operations（**MEASURED**：`opdomp_models model=hy-3d-3.6` + raw schema；**SOURCE** `docs/MODELS.md:237-247`）

| operation | 用途 | 必需输入 | 关键参数 |
|---|---|---|---|
| `text_to_model` | 文生 3D | `prompt`（≤1024 码点） | `face_count`, `tex_res`, `tex_fmt`, `enable_pbr`, `seam_less`, `generate_type`, `face_strict_mode`, `result_format`, `style`, `original_model_task_id`（schema 未禁止） |
| `image_to_model` | 单图生 3D | `image_asset_ids`（`images`）**或** `parameters.image_url` **或** `parameters.image_base64`，三者互斥 | 同上；图片 128–5000px，JPEG/PNG/WEBP；上传 ≤30 MiB、base64 ≤6 MiB、URL 需公网可达 |
| `multiview_to_model` | 多视图生 3D | 1 正面 + 最多 7 张额外视图；`parameters.view_types` 顺序 `back,left,right,top,bottom,left_front,right_front`；或 `parameters.multi_view_images[{view_type, view_image_url}]` | `ao_strength`（0–1，default 0，仅 `generate_type=Normal`）等 |
| `retopology` | 重拓扑（PolyGen 2.0） | `parameters.file_3d` 或 `original_model_task_id` | `face_level: high|medium|low`（default `high`），`polygon_type: triangle|quadrilateral`（default `triangle`） |
| `component` | 部件拆分（PartGen 2.0） | `parameters.file` 或 `original_model_task_id` | 仅 GLB/FBX |
| `texture` | 重贴图/去光照 | `parameters.file_3d` 或 `original_model_task_id` | `texture_size: 1024|2048|4096`; `bake_lighting`（false=去光照出 albedo，true=烘焙原光照）;可选 `parameters.image.{url|base64≤6MB}` 重绘 |
| `uv` | AutoUV（独立 op，非生成开关） | `parameters.file`（GLB/OBJ/FBX）或 `original_model_task_id` | — |
| `rig` | 绑定骨架 | `parameters.file_3d` 或 `original_model_task_id` | `motion_type: 1..48` |
| `motion` | 文生动作 | `prompt`（≤128 字符） | `duration: 1..12`s; `enable_mesh: boolean`（同时导出预览网格，仅 motion）；输出可含 MP4/GIF |
| `format` | 格式转换 | `parameters.file` 或 `original_model_task_id` + `parameters.format`（大写） | enum `STL|USDZ|FBX|OBJ|GLB|MP4|GIF`，须与源格式不同 |

### 2.2 Parameters（28 个，**MEASURED** raw schema `/models/hy-3d-3.6/schema`；全部经 `opdomp_3d.parameters` 按 snake_case 校验，未发布 key 直接拒绝）

- **网格/面数**：`face_count` int `1000..2000000`，default `2000000`；`face_strict_mode` bool default false（更严格贴近 `face_count`，实际面数随上游模型容差）；`face_level`（retopology）`high|medium|low`；`polygon_type` `triangle|quadrilateral`；`generate_type` `Normal|Geometry` default `Normal`（Geometry=无贴图白模，仅返回 glb）。
- **贴图/PBR**：`tex_res: "2k"|"4k"|"8k"` default `"4k"`（仅 `generate_type=Normal`）；`tex_fmt: "png"|"jpeg"|"jpg"|"webp"` default `"jpeg"`；`enable_pbr` bool default false（生成 Metallic/Roughness/Normal PBR 贴图，仅 Normal）；`seam_less` bool default false（true 减少接缝，false 保留细节）；`texture_size`（texture op）`1024|2048|4096`；`bake_lighting` bool default false；`ao_strength` 0–1 default 0（multiview Normal）；`style` enum `qinghuaci|china_style|sculpture|cartoon|cyberpunk`（text_to_model only）。
- **输出格式**：`result_format` enum **大写** `STL|USDZ|FBX|OBJ|GLB`（省略时默认返回 `obj + glb`；Geometry 仅 `glb`）；`format` 转换 enum `STL|USDZ|FBX|OBJ|GLB|MP4|GIF`。
- **3D 输入**：`file`（uv/component/format 用，类型 `glb|obj|fbx`；component 仅 GLB/FBX）；`file_3d`（retopology/texture/rig 用，类型 `glb|obj|fbx|stl|usdz`）；源文件 ≤200 MiB（URL 或 `original_model_task_id`）；`original_model_task_id` + 可选 `original_model_artifact`（同一 workspace 已完成 AMR 3D task 链式后处理，无需外部托管）。
- **图像输入**：`image_asset_ids`（`opdomp_3d.images`，本地图先上传/已提交 `ma_` id 直传）互斥于 `parameters.image_url` / `parameters.image_base64`（≤6 MiB）；`parameters.image` 对象仅 texture op 参考重绘。
- **动作/绑定**：`motion_type` 1..48；`duration` 1..12；`enable_mesh`；`view_types`；`multi_view_images`。

**注意（MEASURED 实测陷阱）**：`opdomp_models model=hy-3d-3.6` 摘要里 `prompt.maxLength: 128` 是误读来源——它合并了 `motion` 条件分支的 128 限制（**SOURCE** `src/tools/models.ts:345-349` 的 mergeSummary 取已有 maxLength）。实际：`limits.max_prompt_length=1024`；**180 字符 prompt dryRun 通过**（MEASURED）；**>1024 字符 prompt 被拒** `AMR invalid_arguments: model prompt limit exceeded`（MEASURED）；仅 `motion` 仍 ≤128（**SOURCE** raw schema allOf motion then prompt maxLength 128）。

**另一陷阱（MEASURED）**：描述称 `result_format` “lowercase input is normalized”，但插件按 raw schema enum 校验：`{"result_format":"glb"}` → `AMR invalid_arguments: parameters do not satisfy the selected model's schema`。**必须传大写 `GLB`**（`{"result_format":"GLB"}` 通过）。

---

## 3. `tripo-3.0`（Tripo H3.1）完整表面

### 3.1 35 个 operation enum（**MEASURED** raw schema + `opdomp_models model=tripo-3.0`；**SOURCE** `docs/MODELS.md:249-258`）

`animate_prerigcheck`, `animate_retarget`, `animate_rig`, `complete`, `convert`, `convert_model`, `decimate`, `edit`, `edit_multiview`, `generate_image`, `highpoly_to_lowpoly`, `image_to_image`, `image_to_model`, `image_to_multiview`, `image_to_splat`, `import`, `import_model`, `mesh_completion`, `mesh_edit`, `mesh_segmentation`, `mesh_uv`, `multiview_to_model`, `retarget`, `rig`, `rig-check`, `rig_check`, `segment`, `smartsegment`, `smartsegment_image`, `smartsegment_model`, `text_to_image`, `text_to_model`, `texture`, `texture_model`, `uv`。

- 描述（MEASURED `opdomp_models`）：`"Text-to-3D and image-to-3D mesh asset generation ($0.30/task)."`。
- 原生 `/v3/*` operation 路径：以 `/` 开头走 `native_path` 模式（保留其它 schema 约束）；**MEASURED**：`operation:"/v3/tasks", parameters:{"pbr":true}` dryRun 通过，返回 `operationMode:"native_path"`。文档标注 documented、未 live-verified（**SOURCE** `docs/MODELS.md:258`、`docs/USAGE.md:507`）。
- 只发布 8 个通用 parameters（**MEASURED**）：`pbr` (bool), `style` (string), `texture` (bool), `face_limit` (int ≥1，**无上限发布**), `out_format` (string，**无 enum 发布**——合法值官方标 `unavailable`，不得从 Tripo 直连 API 借用), `model_version` (string), `negative_prompt` (string), `original_model_task_id` (string)。无 `face_count`、无 `tex_res`、无 `tex_fmt`、无 `result_format`、无 `polygon_type`/`face_level` 等发布参数。
- **MEASURED 拒绝**：未发布参数 `{"foo":1}` → `AMR invalid_arguments: model does not publish parameter foo`。
- 图像输入：`images`→`image_asset_ids`；JPEG/PNG/WEBP ≤30 MiB；**MEASURED**：3840×2160 / 10,324,509 B 的 `lunar-cover-youtube.png` + `{"pbr":true,"texture":true,"out_format":"glb","face_limit":100000}` dryRun 通过（`image_asset_ids:["$upload:0"]`）。
- 贴图分辨率（2K/4K/8K）、PBR 通道细节、UV/retopo 参数、rig/motion 参数细节：**unavailable**（AMR schema 未发布）；只能传模型发布的 8 个参数或走原生 `/v3/*` operation（参数仍受已发布 key 校验——**SOURCE** `src/amr/extras.ts:182-205`：未知参数一律先被 `model does not publish parameter` 拒绝）。

---

## 4. 指定 dryRun 实测记录（全部 **MEASURED**，exit 无异常/工具无报错；均未花费、未上传、未写文件）

### 4.1 `hy-3d-3.6` text_to_model（原始任务指定）
调用：`opdomp_3d(surface:"3d", model:"hy-3d-3.6", operation:"text_to_model", prompt:"monolithic black obsidian slab, 1:4:9 proportions, micro-etched golden circuit lattice, cinematic, PBR", parameters:{face_count:2000000, tex_res:"8k", enable_pbr:true, tex_fmt:"png", result_format:"GLB"}, dryRun:true)`
返回：
```json
{"dryRun":true,"model":"hy-3d-3.6","kind":"3d","route":"/3d/tasks","operationMode":"catalog_enum",
 "body":{"model":"hy-3d-3.6","operation":"text_to_model",
   "prompt":"monolithic black obsidian slab, 1:4:9 proportions, micro-etched golden circuit lattice, cinematic, PBR",
   "parameters":{"face_count":2000000,"tex_res":"8k","enable_pbr":true,"tex_fmt":"png","result_format":"GLB"}},
 "uploads":[]}
```
结论：全部参数通过校验（含 8k + PBR + png + 2,000,000 面 + GLB 单格式输出）。

### 4.2 `hy-3d-3.6` image_to_model（`out/lunar-spellcast/assets/images/lunar-cover-youtube.png`）
文件实测（`file` / `identify`）：`PNG image data, 3840 x 2160, 8-bit/color RGB`；大小 `10,324,509` bytes（9.85 MiB）。满足 128–5000px、image/png、≤30 MiB。
调用：`opdomp_3d(surface:"3d", model:"hy-3d-3.6", operation:"image_to_model", images:["out/lunar-spellcast/assets/images/lunar-cover-youtube.png"], dryRun:true)`
返回：
```json
{"dryRun":true,"model":"hy-3d-3.6","kind":"3d","route":"/3d/tasks","operationMode":"catalog_enum",
 "body":{"model":"hy-3d-3.6","operation":"image_to_model","image_asset_ids":["$upload:0"]},
 "uploads":["/home/vgpnk/Projects/ytchan/out/lunar-spellcast/assets/images/lunar-cover-youtube.png"]}
```
追加带完整参数的同图 dryRun（`parameters:{tex_res:"8k", enable_pbr:true, tex_fmt:"png", face_count:2000000, result_format:"GLB"}`）同样通过，body 含该 parameters 块 + `image_asset_ids:["$upload:0"]`，`uploads` 同上。付费提交时会先上传该文件再单次 POST（dryRun 返回 `$upload:0` 占位，不实际上传）。

### 4.3 `tripo-3.0` text_to_model（原始任务指定）
调用：`opdomp_3d(surface:"3d", model:"tripo-3.0", operation:"text_to_model", prompt:"agent head bust, brushed titanium, crimson optical eye, 1:4:9 monolith background", parameters:{pbr:true, texture:true, out_format:"glb", face_limit:100000}, dryRun:true)`
返回：
```json
{"dryRun":true,"model":"tripo-3.0","kind":"3d","route":"/3d/tasks","operationMode":"catalog_enum",
 "body":{"model":"tripo-3.0","operation":"text_to_model",
   "prompt":"agent head bust, brushed titanium, crimson optical eye, 1:4:9 monolith background",
   "parameters":{"pbr":true,"texture":true,"out_format":"glb","face_limit":100000}},
 "uploads":[]}
```
结论：通过。`out_format:"glb"` 因无 enum 约束被放行（任何字符串均放行，不代表上游支持；实际合法值 unavailable）。

### 4.4 更新设定后的巨石手柄提示词（hy-3d-3.6，dryRun 通过）
`prompt:"monolithic obsidian-black game controller fused with a 1:4:9 slab, symmetric grips, glowing light bar framing a central touchpad, adaptive triggers, micro-etched golden circuit lattice, cinematic, PBR"`（200 字符 ≤1024），同样的 `{face_count:2000000, tex_res:"8k", enable_pbr:true, tex_fmt:"png", result_format:"GLB"}` → 通过。

### 4.5 更新设定后的巨石手柄提示词（tripo-3.0，dryRun 通过）
`prompt:"obsidian monolith controller, symmetric grips, glowing light bar around touchpad, adaptive triggers, brushed titanium, crimson optical eye"`（138 字符），`{pbr:true, texture:true, out_format:"glb", face_limit:100000}` → 通过。

### 4.6 其它验证过的 dryRun 与拒绝（MEASURED）
- hy `retopology` `{original_model_task_id:"m3d_example", face_level:"high", polygon_type:"quadrilateral"}` → 通过。
- hy `uv` `{original_model_task_id:"m3d_example"}` → 通过（AutoUV 独立 op 确认）。
- hy `rig` `{original_model_task_id:"m3d_example", motion_type:5}` → 通过。
- hy `texture` `{original_model_task_id:"m3d_example", texture_size:4096, bake_lighting:false}` → 通过。
- hy `format` `{original_model_task_id:"m3d_example", format:"FBX"}` → 通过。
- hy `text_to_model` `{tex_res:"8K"}`（大写）→ 拒绝 `AMR invalid_arguments: parameters do not satisfy the selected model's schema`（enum 小写 `2k|4k|8k`）。
- hy `text_to_model` `{result_format:"glb"}`（小写）→ 同上拒绝。
- hy `text_to_model` prompt >1024 字符 → `AMR invalid_arguments: model prompt limit exceeded`。
- tripo `text_to_model` `{foo:1}` → `AMR invalid_arguments: model does not publish parameter foo`。
- `opdomp_models source=public model=hy-3d-3.6` → `AMR invalid_arguments: public catalog mode does not take model or schema`（public 模式需 `kind` 过滤，不能同时传 model）。
- 插件对参考图的本地预检（**SOURCE** `src/amr/assets.ts:105-131`）：只做 regularFile + 魔数嗅探 MIME + `allowed_mime_types` + `max_file_bytes`；**不**检查像素尺寸（128–5000px 为上游文档约束，未在插件侧强制）。

---

## 5. 两模型对比 / 选型要点

| 维度 | hy-3d-3.6（$0.80/task） | tripo-3.0（$0.30/task） |
|---|---|---|
| 生成控制粒度 | 高：面数 1k–2M、2K/4K/8K 贴图、PNG/JPEG/WEBP、PBR 开关、seam_less、face_strict_mode、generate_type、5 种风格 | 低：只有 `pbr`/`texture`/`face_limit`/`out_format`/`style`/`model_version`/`negative_prompt`/`original_model_task_id`（无分辨率/贴图格式/面数上限控制） |
| 后处理链 | 完整：retopology(PolyGen 2.0)、component(PartGen 2.0)、texture(+de-light 4K)、uv(AutoUV)、rig(48 种 motion_type)、motion(文生动作 1–12s + preview mesh)、format | 枚举了 35 个 op（rig/animate/retarget/decimate/uv/texture/segment/splat/edit/convert…），但参数表面未发布（除 8 个通用 key）；语义 `unavailable` |
| 输出格式 | `result_format` 大写枚举 STL/USDZ/FBX/OBJ/GLB；格式转换另支持 MP4/GIF；默认返回 obj+glb | `out_format` 字符串无 enum（官方标 unavailable；常规值如 glb 实测仅插件放行，未验证上游） |
| 输入图 | 128–5000px JPEG/PNG/WEBP；上传 ≤30MiB；base64 ≤6MiB；URL 公网可达；支持 multiview（1+7） | JPEG/PNG/WEBP ≤30MiB；`images`；支持 `multiview_to_model` op 名（参数语义未发布） |
| 默认下载 artifact | `glb > fbx > obj > usdz > stl` | `pbr_model > model > base_model > mesh > splat` |
| 价格 | $0.80/次（约 tripo 的 2.67×） | $0.30/次 |
| 定价差异 | public 显示 $0.8；entitled description 未写价 | entitled description 明确 $0.30/task |

（表内非 dryRun 实测的 artifact 优先级与报价来源均如上标注 SOURCE。）

---

## 6. 推荐最佳资产方案（按 **MONOLITH = DualSense 风格原创巨石手柄** 设定改写）

### 6.1 “巨石手柄”核心资产（Hero，最高质量）
- **首选：`hy-3d-3.6` text_to_model**，参数 `{face_count:2000000, tex_res:"8k", enable_pbr:true, tex_fmt:"png", result_format:"GLB"}`（已 dryRun 通过，$0.80）。
  - 推荐提示词（已 dryRun 通过，200 字符）：`monolithic obsidian-black game controller fused with a 1:4:9 slab, symmetric grips, glowing light bar framing a central touchpad, adaptive triggers, micro-etched golden circuit lattice, cinematic, PBR`
  - 规避 Sony 商标：只用通用描述词（symmetric grips / central touchpad / glowing light bar / adaptive triggers / monolith controller），**不要**出现 “DualSense / PlayStation / PS5 / Sony” 字样。
- **形状保真升级（强烈建议，仍 $0.80）：`hy-3d-3.6` image_to_model** 用已绘制的“巨石手柄”概念图/主视觉作为输入（≤5000px，推荐 2048–4096px 方图；`lunar-cover-youtube.png` 3840×2160 已验证可过 dryRun），带 `{face_count:2000000, tex_res:"8k", enable_pbr:true, tex_fmt:"png", result_format:"GLB"}` → 手柄对称握把、触摸板、灯带等硬表面结构比纯文本更可控；若有多角度概念图可用 `multiview_to_model`（1 正面 + back/top/left/right 等，最多 8 视图）。
- **去光照/重贴图/UV/绑定链（同一 `original_model_task_id` 串行，无需 URL 托管）**：
  1. 生成后若需干净 albedo：`texture` + `{texture_size:4096, bake_lighting:false}`（去光照；要保留烘焙光则 `true`）；
  2. 若需轻量实时资产：`retopology` + `{face_level:"medium", polygon_type:"quadrilateral"}`（2M 面 GLB 可重拓扑到低模；PolyGen 2.0）；
  3. UV：单独调 `uv`（AutoUV，非生成开关）；
  4. 若需要片头“手柄觉醒/操控”微动画：`rig` + `motion_type`（1–48，需实测选型）+ `motion` `{prompt ≤128 chars, duration:1..12, enable_mesh:true}`；
  5. 交付格式：`result_format:"GLB"` 直接拿单格式（避免默认 obj+glb 双产物）；需要 FBX/OBJ/STL/USDZ 时再用 `format` 转换（大写目标格式）。
- **贴图分辨率提醒**：`tex_res:"8k"` 是生成期贴图；`texture` 后处理 op 的 `texture_size` 只到 `4096`。需要 8K 就必须在首次生成时指定 `tex_res:"8k"`（且 `generate_type:"Normal"`，默认即 Normal）。
- **面数提醒**：`face_count:2000000` 为上限且是默认值；若下游渲染吃不下，用 `retopology` 降面或生成时直接设较低 `face_count` 并开 `face_strict_mode:true`（实际面数仍受上游容差影响，未付费实测）。

### 6.2 廉价迭代/配角资产：`tripo-3.0`（$0.30/task）
- 适合：概念阶段快速出多个“巨石手柄”方向（text_to_model 或 image_to_model 走 4K 概念图），以及 Agent 头像半身像、Apes 角色、场景道具等配角。
- 推荐参数：`{pbr:true, texture:true, out_format:"glb", face_limit:100000}`（已 dryRun 通过）。
- 更新后的手柄提示词（已 dryRun 通过，138 字符）：`obsidian monolith controller, symmetric grips, glowing light bar around touchpad, adaptive triggers, brushed titanium, crimson optical eye`
- Agent 主角半身像原提示词也可保留但需把 monolith 换成手柄语境（原文 “1:4:9 monolith background” 改为 “1:4:9 monolith controller background” 或省略，避免与手柄设定冲突）；示例（未额外 dryRun，长度远低于限制，**INFERENCE** 可通过）：`agent head bust, brushed titanium, crimson optical eye, obsidian monolith controller silhouette in background`。
- 注意：`out_format` 无 enum，`"glb"` 仅被插件放行；建议交付前用 `opdomp_status` 检查 `remote.artifacts` 实际产物名（默认优先 `pbr_model`）。tripo 的 `rig`/`uv`/`texture` 等 op 参数表面未发布，深度后处理链仍应走 `hy-3d-3.6`。

### 6.3 预算级建议（**INFERENCE**，基于已测价格）
- 高质量单条 hero 线：`hy-3d-3.6` text_to_model（$0.80）+ 可选 image_to_model（$0.80）→ 约 $1.60/手柄方向；若加 retopology/uv/rig/motion 每条 post-op 均按 3D task 计费（价格按同模型 $0.80/task 推测，**INFERENCE**，未实测计费明细）。
- 快速比价：先用 `tripo-3.0` $0.30 试 2–3 个方向，选定后交 `hy-3d-3.6` 做 8K PBR 终版。

### 6.4 可直接使用的 `opdomp_3d` 调用（dryRun:true 已验证；付费时把 dryRun 改 false 或去掉）
```json
{"surface":"3d","model":"hy-3d-3.6","operation":"text_to_model",
 "prompt":"monolithic obsidian-black game controller fused with a 1:4:9 slab, symmetric grips, glowing light bar framing a central touchpad, adaptive triggers, micro-etched golden circuit lattice, cinematic, PBR",
 "parameters":{"face_count":2000000,"tex_res":"8k","enable_pbr":true,"tex_fmt":"png","result_format":"GLB"},
 "dryRun":true}
```
```json
{"surface":"3d","model":"hy-3d-3.6","operation":"image_to_model",
 "images":["out/lunar-spellcast/assets/images/lunar-cover-youtube.png"],
 "parameters":{"face_count":2000000,"tex_res":"8k","enable_pbr":true,"tex_fmt":"png","result_format":"GLB"},
 "dryRun":true}
```
```json
{"surface":"3d","model":"tripo-3.0","operation":"text_to_model",
 "prompt":"agent head bust, brushed titanium, crimson optical eye, 1:4:9 monolith background",
 "parameters":{"pbr":true,"texture":true,"out_format":"glb","face_limit":100000},
 "dryRun":true}
```

---

## 7. 剩余未知（未进行任何付费生成，均需付费实测）
1. 实际面数是否达标（`face_count:2000000` + `face_strict_mode` 上游容差）、生成耗时、失败率与计费是否按 task 固定（$0.8 / $0.3 均为 catalog 标价，未跑真实 task）。
2. `tex_res:"8k"` 的实际贴图分辨率/文件体积（8K PNG 贴图可能使 GLB 体积很大，下载上限 256 MiB 由插件侧 `MAX_BYTES` 限制，SOURCE `src/amr/assets.ts:158`）。
3. `rig` 的 `motion_type: 1..48` 具体动作映射、`motion` 文生动作质量与 `enable_mesh` 产物名（只知枚举范围）。
4. `hy-3d-3.6` `style` 5 种风格对硬表面手柄的实际效果；`multiview_to_model` 多视图输入上限/质量。
5. `tripo-3.0` 的 `out_format` 上游合法值、`face_limit` 实际上限、其它 25+ op（rig/uv/texture/segment 等）的真实参数语义与 `/v3/*` 原生路径是否 live-verified（文档标 documented，仅插件 dryRun 验证了 `operationMode:"native_path"` 与通用参数校验）。
6. 公开价 `$0.8/task` vs entitled 未标价是否有差异；entitled 返回的 hy description 直接写 “$0.30/task” 仅 tripo 有。
7. `component`（PartGen 2.0）与 `texture` 参考图重绘的产物 artifact 命名（需真实任务后用 `opdomp_status.remote.artifacts` 读取）。
8. `lunar-cover-youtube.png` 若是 16:9 画面（含背景/文字），直接 image_to_model 生成的 mesh 可能包含扁平背景板；**INFERENCE** 建议为手柄单独绘制纯色/透明底单物体概念图后再走 image_to_model。
