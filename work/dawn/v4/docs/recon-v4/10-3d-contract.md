# 10 — 3D contract：tripo-3.0 / hy-3d-3.6 与 Monolith-1 v4 资产生产

日期：2026-12-18（本地）｜Lane：Recon3D｜REPO/OUT/WORK **只读**。零付费调用、零上传、零生成；全部 `opdomp_3d` 均 `dryRun:true`，`opdomp_models` 共 4 次。临时探测文件仅写 `/fast/scratch/dawn-v4/tmp/Recon3D/`。未安装/更新任何工具。

## 0. Findings（结论先行）

1. **当前工具允许用现有 4:9 plate 做图像输入（MEASURED，dryRun）**：`tripo-3.0 image_to_model`、`hy-3d-3.6 image_to_model` 与 `multiview_to_model` 均可把 `out/.../assets/v3/plates/monolith1-plate-v3.png` 作为 `images` 参数；dryRun 显示 `$upload:0`（多图 `$upload:0..2`）并列出 uploads，无付费/上传。**但路径必须在 workspace 内**；`/fast/scratch/...` 图片被拒 `resolves outside the workspace`。
2. **plate 是三视图 16:9 长图，不是单张正面图**：`monolith1-plate-v3.png` 3840×2160 PNG 4,923,693 B（sha256 `08f8d873…`）；三个视图精确像素边界已测（§2.4）。实际生成前必须裁出 front/side/threequarter 三张独立图；单图 `image_to_model` 用 front 裁剪（原整张图入模可能把三视图/地板当作场景）。
3. **模型能力（MEASURED schema + SOURCE 价格）**：`tripo-3.0`（显示名 "Tripo H3.1"，$0.30/task）35 个 op、只发布 8 个 parameters、无贴图分辨率/图尺寸上限发布；`hy-3d-3.6`（Hunyuan 3D 3.6，$0.80/task）10 个 op、28 个 parameters，面数 1k–2M、贴图 2k/4k/8k、`result_format` 大写 `STL|USDZ|FBX|OBJ|GLB`，图像 128–5000px。
4. **文本/图像/格式链 dryRun 全部通过**（§2.2）：tripo `text_to_model`/`image_to_model`、hy `text_to_model`/`image_to_model`/`multiview_to_model`、hy `format` STL（链式 `original_model_task_id`）、tripo `convert_model`（`out_format:"stl"`）。未发布参数被拒（例：`texture_quality` → `model does not publish parameter texture_quality`）。
5. **已恢复的 v2 GLB 是 NON-CANON 且不可直接 3D 打印（MEASURED，§2.3）**：95,600 tris、1 mesh、PBR 3×2048² 贴图；包围盒 W0.5679×H0.8811×D1.0（W:H=0.6445，D:H=1.135，**不是 4:9:1，深度比高度还大**）；**233 个连通岛屿、12,296 条边界/非流形边**。其伴随图 `monolith-tripo-generated.png`（实为 JPEG 768²）明确是 DualSense 风格手柄：D-pad、三角/圆/叉/方键、蓝色灯带、拉丝金属——全部命中 canon 禁用项（bible §2.4）。**仅作内部照明/块面参考，不进公开交付、不做 STL 源。**
6. **本地后处理链已实测可用（MEASURED）**：Blender 5.2.2 LTS 已装；EEVEE 无头渲染成功（512² 探针 6.8s 含启动）；`bpy.ops.wm.stl_export` 与 `bpy.ops.wm.usd_export` 成功（probe USDZ 10.2MB，`usdcat -l` OK，`usdzip -l` 列出 usdc+3 贴图）；`gltf-transform 4.5.1`、ffmpeg 9.0.2 可用。Cycles CUDA 本次探针失败（`Failed to load CUDA kernel …sm_120.cubin.zst (Out of memory)`；当时 RAM 26/30 GiB 已用），4K 转盘走 EEVEE 或等内存释放后再测。
7. **v4 推荐生产路线**：workspace 内裁 front/side/3q 方图 →（可选 $0.30）`tripo-3.0 image_to_model` 探针 →（主才 $0.80）`hy-3d-3.6 multiview_to_model` 3 视图 + 4K PBR GLB → 本地 Blender 归一化/质检 → GLB + USDZ + watertight 160mm STL + 3840×2160 转盘 → 全链 provenance sidecar。**不要再用纯 text_to_model 作为 canon hero**（wave-1 实证跑偏为带按键/蓝灯的手柄）。

## 1. 两个 3D 模型表面（MEASURED schema；价格为 SOURCE prior recon）

| 维度 | `tripo-3.0`（Tripo H3.1） | `hy-3d-3.6`（Hunyuan 3D 3.6） |
|---|---|---|
| 价格 | **$0.30/task**（entitled description 明写；prior public catalog MEASURED `$0.3 / task`） | **$0.80/task**（prior public catalog MEASURED `$0.8 / task`；本次未再查 public，遵守 <=4 models 调用预算） |
| 路由 | `POST /api/v1/media/3d/tasks`；客户端 dryRun `route:"/3d/tasks"` | 同左 |
| operations | 35：`text_to_model, image_to_model, multiview_to_model, convert, convert_model, decimate, texture, texture_model, uv, mesh_uv, rig, animate_rig, retarget, segment, smartsegment, image_to_splat, edit, edit_multiview, import_model, generate_image, …` | 10：`text_to_model, image_to_model, multiview_to_model, retopology, component, texture, uv, rig, motion, format` |
| 已发布 parameters（全部） | `pbr:bool, style:str, texture:bool, face_limit:int≥1, out_format:str(无 enum), model_version:str, negative_prompt:str, original_model_task_id:str` | `file{url,type glb/obj/fbx}`, `file_3d{url,type glb/obj/fbx/stl/usdz}`, `image{url,base64}`, `style(5 风格, text_to_model)`, `format(大写 STL/USDZ/FBX/OBJ/GLB/MP4/GIF)`, `tex_fmt(png/jpeg/jpg/webp, def jpeg)`, `tex_res(2k/4k/8k, def 4k)`, `duration 1-12`, `image_url`, `seam_less`, `enable_pbr(def false)`, `face_count(1000–2000000, def 2000000)`, `face_level`, `view_types`, `ao_strength 0-1`, `enable_mesh`, `motion_type 1-48`, `image_base64(≤6MB)`, `polygon_type`, `texture_size(1024/2048/4096)`, `bake_lighting`, `generate_type(Normal/Geometry)`, `result_format(大写 STL/USDZ/FBX/OBJ/GLB)`, `face_strict_mode`, `multi_view_images[]`, `original_model_task_id`, `original_model_artifact` |
| prompt 限制 | 无 `max_prompt_length` 发布；520 字符 dryRun 通过 | `limits.max_prompt_length=1024`（SOURCE 前测：>1024 被拒；仅 `motion` op ≤128）。summary 的 `prompt.maxLength:128` 是合并误读；本次 520、140 字符 `text_to_model` dryRun 均通过（MEASURED） |
| 图像输入限制 | 本地参考图：JPEG/PNG/WEBP，≤31,457,280 B（30 MiB）；无像素上限发布。`images` 可传本地路径→上传 | 128–5000px JPEG/PNG/WEBP；上传 ≤30 MiB，`image_base64` ≤6 MiB，`image_url` 需公网可达；`multiview_to_model` 1 front + 最多 7 extra，`view_types` 枚举 `back/left/right/top/bottom/left_front/right_front` |
| 输出/artifact | `out_format` 无 enum；wave-1 text_to_model（`pbr:true`）实际 artifacts 仅 `generated_image, model, rendered_image`（无 `pbr_model`）；默认下载优先级 SOURCE `pbr_model>model>…`。GLB 已实测恢复含 PBR 3 贴图 | `result_format` 大写；省略返回 `obj+glb`（Geometry 仅 glb）；默认 artifact 优先级 SOURCE `glb>fbx>obj>usdz>stl`；`format` 可转 STL/USDZ/FBX/OBJ/MP4/GIF |
| 本次 dryRun 图像输入结果 | 通过；`image_asset_ids:["$upload:0"]`，uploads 1 | 通过：`image_to_model` uploads 1；`multiview_to_model` 3 图 uploads 3；`view_types:["right","right_front"]` 通过 |

## 2. 实测证据（commands / output）

### 2.1 `opdomp_models`（共 4 次，串行）
`opdomp_models {model:"tripo-3.0", schema:"raw"}`、`{...}`（摘要）、`{model:"hy-3d-3.6", schema:"raw"}`、`{...}`（摘要）。
关键 limits（逐字）：
- tripo：`{"max_file_bytes":31457280,"allowed_mime_types":["image/webp","image/jpeg","image/png"]}`；description `"Text-to-3D and image-to-3D mesh asset generation ($0.30/task)."`
- hy：`{"max_file_bytes":31457280,"allowed_mime_types":["image/jpeg","image/png","image/webp"],"max_prompt_length":1024}`；description 明示 `images 128-5000px (JPEG/PNG/WEBP)`、`prompt <=1024 Unicode chars (motion <=128)`、`result_format` 大写、`image_base64 <=6MiB`、`3D source files <=200MiB`。

### 2.2 `opdomp_3d dryRun:true` 全记录（全部 MEASURED，零付费/上传）
| # | model | operation | 输入/参数 | 结果 |
|---|---|---|---|---|
| 1 | tripo-3.0 | text_to_model | 含未发布 `parameters.texture_quality` | **拒**：`AMR invalid_arguments: model does not publish parameter texture_quality` |
| 2 | tripo-3.0 | text_to_model | canon prompt 520 chars；`pbr:true, texture:true, face_limit:150000, out_format:"glb", negative_prompt:…` | **过**，`uploads:[]` |
| 3 | tripo-3.0 | image_to_model | `images:[monolith1-plate-v3.png]` + prompt 120 chars + 同参数 | **过**，`image_asset_ids:["$upload:0"]`，uploads 1 |
| 4 | hy-3d-3.6 | text_to_model | 同 canon prompt 520 chars；`face_count:150000, face_strict_mode:true, tex_res:"4k", enable_pbr:true, tex_fmt:"png", result_format:"GLB", generate_type:"Normal", seam_less:true, bake_lighting:false` | **过**，`uploads:[]`（520 chars 通过 dryRun） |
| 5 | hy-3d-3.6 | text_to_model | 140 chars 短 prompt；`face_count:150000, tex_res:"4k", enable_pbr:true, tex_fmt:"png", result_format:"GLB", generate_type:"Normal"` | **过**（140 chars 通过 dryRun） |
| 6 | hy-3d-3.6 | image_to_model | `images:[monolith1-plate-v3.png]` + prompt 120 chars + 4k/PBR/GLB 参数 | **过**，uploads 1 |
| 7 | hy-3d-3.6 | format | `parameters:{original_model_task_id:"98f8cfc9-5981-42d1-8718-606214e33ba3", original_model_artifact:"glb", format:"STL"}` | **过**，uploads 0，route `/3d/tasks` |
| 8 | tripo-3.0 | convert_model | `parameters:{original_model_task_id:"98f8cfc9-…", out_format:"stl"}` | **过**，uploads 0 |
| 9 | hy-3d-3.6 | multiview_to_model | `images` 传入 3 张 `/fast/scratch/...` 裁剪图 + `view_types:["right","right_front"]` | **拒**：`references: path "/fast/scratch/..." resolves outside the workspace "/home/vgpnk/Projects/ytchan"` |
| 10 | hy-3d-3.6 | multiview_to_model | `images:[plate, plate, plate]`（仅验证 3 上传位/参数）+ `view_types:["right","right_front"]` + 4k/PBR/GLB 参数 | **过**，`image_asset_ids:["$upload:0","$upload:1","$upload:2"]`，uploads 3 |

注：dryRun 只验证路径/上传占位/已发布参数，不验证上游语义；`original_model_task_id` 跨模型/跨名链式在服务端是否接受仍 `unverified`（SOURCE prior r15）。

### 2.3 恢复 GLB 实测（MEASURED；SHA-256 `a71b286d1522cfcdbf002a6e34f8f79597ebbc981b1c214d9da0e6efc647f28b`，8,117,984 B）
命令：
```bash
gltf-transform inspect out/dawn-of-the-planet-of-the-agents/assets/3d/monolith-controller-tripo.glb
blender -b --factory-startup --python /fast/scratch/dawn-v4/tmp/Recon3D/inspect_glb.py
file out/dawn-of-the-planet-of-the-agents/assets/3d/monolith-tripo-*.png
```
输出要点：
- glTF 2.0，`extensionsUsed/Required: KHR_mesh_quantization`，generator `https://tripo3d.ai`；1 scene/node/mesh/primitive；`TRIANGLES` 95,600；verts 54,181；attributes `POSITION/NORMAL/TANGENT/TEXCOORD_0`；无动画。
- material 单 PBR：baseColor + metallicRoughness + normal；3 张 2048×2048 内嵌贴图（Color JPEG 819.9KB、ORM JPEG 680.34KB、NormalGL PNG 3.52MB）。
- Blender bbox（Z-up）：dims `[0.567885, 1.0, 0.881108]`（glTF Y-up：x 0.5679 宽、y 0.8811 高、z 1.0 深）→ `W:H=0.6445`、`D:H=1.1349`；**233 islands**；`non_manifold_edges=12296`、`boundary_edges=12296`、`boundary_verts=12296`；`has_custom_normals=true`；体积 0.1538（单位³）。
- 伴随图：`monolith-tripo-generated.png` 实为 JPEG 768×768（DualSense 风格手柄，含 D-pad/四脸键/蓝灯/金属）；`monolith-tripo-rendered.png` 实为 RIFF WebP 512×512；两者 sidecar 的 `request.prompt` 与 `request.references` 均为空。

### 2.4 现有 plate 三视图边界（MEASURED，PIL/numpy 亮部列扫描）
`out/.../assets/v3/plates/monolith1-plate-v3.png`：3840×2160 RGB，4,923,693 B，侧车 `model:"gpt-image-2.6-sunburst"`，sha256 `08f8d873…`。
- front：x `420..1333`，y `150..2054`（914×1905；W:H=0.4798，H:W=2.084；G2 允许 0.40–0.50 通过，但比 locked 4:9=0.4444 宽约 8%）
- side（严格 edge-on）：x `1826..2012`，y `163..2039`（187×1877；约 1:10）
- three-quarter：x `2602..3419`，y `142..2065`（818×1924）
已生成 scratch 裁剪探针（1024² 方画布，黑底，物体占高 80%）：`/fast/scratch/dawn-v4/tmp/Recon3D/crops/monolith1-{front,side,threequarter}-1024.png`（23–258 KB）。**生产时须把同样裁剪写到 workspace 内（如 `work/dawn/v4/3d/inputs/`），否则上传被拒（§2.2 #9）。**

### 2.5 本地工具链探针（MEASURED）
- `blender --version`：Blender 5.2.2 LTS；引擎 `BLENDER_EEVEE`、`BLENDER_WORKBENCH`、`CYCLES` 可设；`bpy.ops.wm.stl_export`、`bpy.ops.wm.usd_export`、`bpy.context.preferences.addons['cycles'].preferences` 可用；设备列表含 `NVIDIA GeForce RTX 5070`（CUDA/OPTIX）。
- STL 导出（现有 GLB 探针）：`/fast/scratch/dawn-v4/tmp/Recon3D/probe.stl` 4,780,084 B，binary STL 95,600 tris，bounds `min[-0.2839,-0.5,-0.4406] max[0.2839,0.5,0.4406]`（Blender 场景坐标 Z-up 未转换，代表方向正确但几何继承非流形）。
- USDZ 导出（Blender 5.2 默认参数，注意 `export_textures` 关键字已不存在，传入报 TypeError）：`probe.usdz` 10,249,301 B，`usdzip -l` 列出 `probe.usdc` + `textures/{NormalGL…png, ORM…jpg, Color…jpg}`；`usdcat -l probe.usdz` → `OK`。
- 渲染探针：`probe_eevee.png` 512×512 PNG 191KB，EEVEE 无头成功（总墙钟 6.8s，含导入/启动）；Cycles GPU 探针报错 `Failed to load CUDA kernel from '/usr/share/blender/5.2/scripts/addons_core/cycles/lib/kernel_sm_120.cubin.zst' (Out of memory)`（当刻 `free -h`: 30Gi 总/26Gi 用/1.4Gi 空闲；`/fast` 仅剩 5.7G，`/home` 430G 空）。`usdcat`/`usdzip` 位于 `/usr/bin`；`gltf-transform 4.5.1` 经 fnm PATH 可见；ffmpeg/ffprobe 9.0.2。
- 未安装任何软件；无需安装即可覆盖本次格式/渲染/校验。

## 3. Canonical Monolith-1 v4 生产契约（设计）

### 3.1 输入准备（必须 workspace 内）
1. 从 `monolith1-plate-v3.png` 按 §2.4 bbox 裁出 front/side/threequarter；各自贴到纯黑 `#000` 方画布（物体高度占 80%，LANCZOS 缩到 2048×2048 PNG；≤30MiB，128–5000px 均满足）。
2. 保存到 workspace `work/dawn/v4/3d/inputs/monolith1-{front,side,threequarter}-2048.png`，并在 manifest 记录源 plate sha256、bbox、输出 sha256。生产调用只用 `work/...` 路径，不传 `/fast/scratch`。
3. 不建议整张 16:9 三视图直接送 `image_to_model`（多物体/地板易被编入几何）；`multiview_to_model` 必须用独立三图：`images:[front, side, threequarter]`，`view_types:["right","right_front"]`（若最终确认中图对应左侧则改 `left/left_front`；图面 side 为严格侧视、3q 为前方 35°，需按实际朝向对应）。

### 3.2 生成路线（预算优先，先免费 dryRun 再付费）
**Step A — 廉价探针（$0.30，`tripo-3.0`）**
```json
{"surface":"3d","model":"tripo-3.0","operation":"image_to_model",
 "prompt":"Monolith-1 upright obsidian slab, 4:9 front, closed thin bone-white ring around touchpad, twin grips with narrow archway",
 "images":["work/dawn/v4/3d/inputs/monolith1-front-2048.png"],
 "parameters":{"pbr":true,"texture":true,"face_limit":150000,"out_format":"glb",
   "negative_prompt":"text, logo, brand, chrome, marble, cracks, blue light bar, segmented ring, landscape gamepad"},
 "out":"work/dawn/v4/3d/monolith1-v4-tripo.glb"}
```
`dryRun:true` 先行；付费提交后**立刻记录 providerTaskId**，用 `opdomp_status {id, kind:"3d"}` 轮询至 `succeeded`，读 `remote.artifacts`，免费下载 `artifact:"model"`（wave-1 证明 `model` 是 GLB；无 `pbr_model`）。失败勿重提交。

**Step B — 主才终版（$0.80，`hy-3d-3.6`）**
```json
{"surface":"3d","model":"hy-3d-3.6","operation":"multiview_to_model",
 "prompt":"Monolith-1 upright obsidian slab, 4:9 front, closed bone-white ring around touchpad, twin squared grips, matte obsidian",
 "images":["work/dawn/v4/3d/inputs/monolith1-front-2048.png",
           "work/dawn/v4/3d/inputs/monolith1-side-2048.png",
           "work/dawn/v4/3d/inputs/monolith1-threequarter-2048.png"],
 "parameters":{"view_types":["right","right_front"],"face_count":300000,"face_strict_mode":true,
   "tex_res":"4k","enable_pbr":true,"tex_fmt":"png","result_format":"GLB",
   "generate_type":"Normal","seam_less":true,"bake_lighting":false},
 "out":"work/dawn/v4/3d/monolith1-v4-hy3d.glb"}
```
- 缺省 face_count=2,000,000 + 8k PNG 可能撞 opdomp 256MiB 下载硬上限（SOURCE prior r15）⇒ 建议 150k–300k 面、4k、先 png（若 >150MiB 改 jpeg）；`result_format` 必须大写 `GLB`，`tex_res` 小写 `4k`。
- 若 multiview 服务端报错或质量差，降级 `image_to_model`（front 单图，同一参数）或 tripo 探针结果；**text_to_model 只做无图兜底**，必须过 §3.2 QA。
- 记录 providerTaskId；下载同样用 `artifact:"glb"`（或 `remote.artifacts` 实际名）到 workspace，然后移/拷到 `out/.../assets/v4/3d/`（或主 agent 指定目录；不要覆盖 v2 NON-CANON 文件）。

**QA gate（模型输出即测）**
- 尺寸/比例：bbox H:W ∈ [2.00, 2.50]（canon 2.25，G2 W:H [0.40,0.50]）；D:H ≈ 1/9（0.111，允许 0.08–0.15）；非整体居中则归一化。
- 视觉/清单：G1 grep 0 品牌词；无 D-pad、无三角/圆/叉/方、无蓝灯带（ring hue ∉ 215–235° @ sat>0.5）、无分段/断环；ring 闭合连续；表面哑光 obsidian（无铬/大理石/裂纹/文字）。**有违禁项直接废弃，不进入下游。**
- 几何检查：`gltf-transform inspect`；Blender bmesh 统计 islands/boundary edges；非流形数 >0 只影响打印，不影响 GLB，但必须进入本地修复/重拓扑。

### 3.3 交付格式与本地归一化
- **GLB（主流通）**：Y-up、米制；以 canon 4×9×1 归一化包围盒（可用单位 0.4×0.9×0.1 m 或 handheld 0.0711×0.160×0.0178 m；若采用 plate 的 W:H≈0.48，则 X 方向缩放 0.9259 以回到 0.444，或保留并显式标注 G2 通过但非 locked 4:9）。PBR metallic-roughness，贴图 2K/4K，单 mesh 命名 `monolith1_v4`；`gltf-transform inspect` + 解码校验通过；sidecar 记录 sha256/bytes。
- **USDZ（Apple/OpenTV/预览）**：本地 Blender `bpy.ops.wm.usd_export(filepath=..., ...)`（默认参数即可；不传 `export_textures`）；`usdcat -l out.usdz` 必须 `OK`；`usdzip -l out.usdz` 确认 usdc + textures 内嵌；验证包体尺寸合理。**不要花 $0.80 走 hy `format` 或 tripo `convert_model` 产 STL/USDZ**：同样付费且撞 hint-less 下载门（prior r15 矩阵中 `application/sla`/`application/x-zip-compressed` 可能被 `save()` 拒），本地导出免费且已实测通过。
- **3D-printable STL（160 mm handheld 版）**：
  - 原始生成网格**不可打印**（v2：233 islands / 12,296 boundary edges）；须本地制作 watertight 单体：优先按 canon 参数化在 Blender 建模/重建（slab 4:9:1 + 圆角矩形触摸板环槽 + 双握把/拱门 + 扳机斜面），或用生成 GLB 作外形参考后 voxel remesh + boolean 挖槽。
  - 规格：单位 **mm**，Z-up，front 朝 -Y，底面 Z=0，居中 X/Y；尺寸 **71.11 W × 17.78 D × 160.00 H mm**（= 16 cm × 4:9:1）；单连通壳体（或明确分件），**0 非流形边 / 0 边界边**，法线朝外，正体积；最小壁厚 ≥2.5–3 mm（FDM；树脂 ≥1.5 mm）；拱门贯通、无桥接自交；底面 100% 平贴；环槽可选 1.0 mm 宽 × 1.0 mm 深用于嵌半透明/EL 灯条；二进制 STL，80-byte header 写 `DAWN Monolith-1 v4 print 160mm Z-up mm`；三角面 100k–300k（约 5–15MB）。
  - 校验：Blender bmesh 非流形/边界边=0、islands=1、bbox 精确；STL 二进制解析三角数/尺寸；本机无 slicer（`openscad/prusa-slicer/curaengine` 未装，`which` 为空）——切片/打印验证标为后续 operator/可选安装，不在 recon 阶段安装。
  - 法务门槛（SOURCE bible §2.5）：任何 merch/STL/付费分发前，须 trade-dress/design-patent/trademark clearance memo + title clearance；billing line 随包附上。

### 3.4 4K 转盘渲染（本地 Blender）
- 规格：**3840×2160（16:9，4K UHD）**、24 fps、12 s = 288 帧（或 10 s=240 帧）360° 恒速转盘；相机 mid-height、50mm、恒定半径、物体占画高 80%、无透视畸变；背景深黑/哑光炭黑 studio 延续 plate；主/辅/轮廓光勾出 bevel 与 ring，避免过曝 bloom；ring 默认 **EMBER `#f0ebdf`**（canon 休眠态）；如需状态集，按 bible §2.2 七态（EMBER/BLINK/TEAL/AMBER/CRIMSON/GOLD/WHITE）**硬切**，不得 cross-fade。基底 obsidian `#181f28/#030509` 哑光。
- 引擎：Blender 5.2.2 EEVEE 无头（已验证），Cycles CPU 可回退；Cycles CUDA 仅在内存空余时重测（当前 26/30GiB 占用失败）。4K 单帧耗时未测：先渲 1 帧测时/占用再全量。
- 存储/编码：帧序列写 `/home/.../work/dawn/v4/3d/turnaround/frames/`（`/home` 430G 空；`/fast` 仅 5.7G，4K PNG 序列可能写满）；ffmpeg 9.0.2 编 H.264 yuv420p 或 H.265 10-bit MP4 `monolith1-v4-turntable-4k.mp4` + 4K poster PNG + 接触表；ffprobe 校验 3840×2160；无需音频（或另附静音/心跳音轨，主 agent 定）。
- 备用：可另渲 1 张 4K 静帧供 OpenTV stage3d backdrop 或封面资产（`src/trndsttr_media/opentv.py` 的 `stage3d.glbRelativePath`/`backdropImagePath` 消费 GLB/图；如交互动线需要可直接挂 v4 GLB）。

### 3.5 Provenance（强制）
- 生成侧车：每个 AMR 下载产物保留/补全 `<file>.generation.json`：`schema_version:1, kind:"3d", role:"3d", provider:"amr", model, request:{prompt,(parameters 完整),references:[{name,sha256}]}, provider_task_id, output:{name,sha256,bytes,width:null,height:null,duration_seconds:null,postprocess:[]}, synthetic:true, evidence:"empirically_tested", opdomp:{tool:"opdomp_3d",transport:"native"}`。**不得留空 prompt/references**（修复 v2 sidecar 缺陷）。
- 本地后处理 manifest：`monolith1-v4.glb.usdz.stl.mp4` 各附 manifest，记录 inputs sha256（源 GLB + plate sha256）、工具版本（`Blender 5.2.2 LTS`, `gltf-transform 4.5.1`, `ffmpeg n9.0.2`, `usdcat/usdzip`）、变换列表（crop bbox、scale 4:9:1、watertight、STL 尺寸/manifold 统计）、输出 sha256/bytes、证据标签。
- 命名规范：`monolith1-v4-{model}.glb`、`monolith1-v4.usdz`、`monolith1-v4-print-160mm.stl`、`monolith1-v4-turntable-4k.mp4`、`monolith1-v4-poster-4k.png`；图片/模型扩展名与实际魔数一致（避免 v2 `.png` 实为 JPEG/WebP）。`assets/3d/STATUS.md` 的 NON-CANON 声明保留，v4 另立目录。

## 4. Gaps / Risks
- **付费生成质量未知**：image_to_model / multiview_to_model 的真实几何、纹理、ring 闭合度均未跑付费任务（dryRun 只证明客户端校验/上传位）；hy-3d wave-1 曾 400（`invalid_request`），prompt>128 只是旧嫌疑，本次 520 字 dryRun 通过不代表服务端必过（INFERENCE）。
- **下载 MIME 门**：Tripo `model` 经 wave-2 修复后已成功落地（MEASURED prior）；但 hy-3d 新 task 的 artifact 名/Content-Type 未实测，STL/USDZ artifact 风险更高（prior r15 `save()` 矩阵：`application/sla`/`application/x-zip-compressed` 失败）。**优先只下载 GLB，STL/USDZ 本地转。**
- **磁盘/内存**：`/fast` 100% 仅剩 5.7G；4K 转盘帧不要写 `/fast`；RAM 30Gi 当前仅 1.4Gi 空闲，32 lanes 并发下 Cycles CUDA 失败，渲染前查 `free -h`。
- **plate 比例差异**：v3 plate front W:H≈0.48 与 locked 4:9（0.444）有 ~8% 偏差（bible §11 已记 H:W≈2.09 marginal fail 1%）；3D 归一化时需决定按 0.444 校正（会压缩 X ~7.4%）或保留并说明。
- **view_types 方向未定**：plate side 为严格侧视，但属于模型 left 还是 right 需由审图确认；`multiview_to_model` 第一张永远是 front，extra 按 `view_types` 顺序对应。
- **本机无 slicer**：STL 可做几何校验，但不能在 recon 阶段做切片/打印实测（需 operator 或装 prusa-slicer/cura；未安装）。
- **法务**：STL/merch/付费分发前必须完成设计/商标 clearance；公开 billing line 与 synthetic 声明不可省。
- **Tripo `out_format` 无 enum**：`"glb"`/`"stl"` 只是插件放行，上游合法值官标 unavailable；若 image_to_model 试产失败，优先切 hy-3d。

## 5. 行动建议（v4 生产波次，按顺序）
1. **先裁输入**：在 `work/dawn/v4/3d/inputs/` 生成 3 张 2048² 黑底方图（bbox 见 §2.4），记录 sha256；不把整张三视图直接喂单图模型。
2. **先 dryRun 后付费**：按 §3.2 A($0.30 tripo image_to_model) → QA → B($0.80 hy-3d multiview_to_model, 4k PBR GLB)；每次提交立即记 providerTaskId；只下载 GLB（免费），失败不重提交。
3. **本地生产三件套**（不额外付费）：Blender 5.2.2 归一化 → GLB + USDZ（`usdcat -l` 校验）；本地 watertight 160mm STL（exact 4:9:1，0 非流形，71.11×17.78×160 mm）；EEVEE 4K 转盘（3840×2160, 24fps, 10–12s, EMBER ring）+ poster。
4. **Provenance 全链补全**：sidecar prompt/references/task id/sha256 + 本地 manifest（工具版本、变换、manifold 统计）；不要复用 v2 `assets/3d` 的 NON-CANON 文件作公开发布。
5. **交付/联动**：GLB/海报可直供 OpenTV `stage3d`（`glbRelativePath`/`backdropImagePath`）；若 PackageDelivery 决定 v4 落盘目录，保持文件命名与 sidecar 规则一致；商业 STL 分发前先过法务列表。

## 6. 证据标签与 scratch 产物
- **MEASURED**：§2.1（4 次 models）、§2.2（10 次 dryRun）、§2.3（gltf-transform/Blender/file）、§2.4（plate bbox 与裁剪）、§2.5（Blender 5.2.2/STL/USDZ/EEVEE/Cycles 失败/工具版本/磁盘内存）。
- **SOURCE**：prior `docs/recon/09-3d-catalog.md`、`docs/recon-v2/08-3d-recovery.md`、`docs/recon-v2/15-opdomp-spatial-contract.md`（价格、下载 MIME 矩阵、artifact 优先级、wave-1 400）；`DAWN_DIRECTION_BIBLE.md` §2/§9.4/§2.5；`src/trndsttr_media/opentv.py`。
- **INFERENCE**：图像/多视图真实生成质量、上游对链式 `original_model_task_id` 的接受度、4K 转盘耗时、STL/merch 打印参数。
- Scratch：`/fast/scratch/dawn-v4/tmp/Recon3D/{inspect_glb.py, export_check.py, render_probe.py, probe.stl, probe.usdz, probe_eevee.png, crops/monolith1-*-1024.png}`（合计 16MB）。
- 安装/更新：无。
