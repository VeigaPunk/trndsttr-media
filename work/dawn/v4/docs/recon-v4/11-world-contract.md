# 11 — world contract：`worldlabs-atlas` 实测契约与 v4 go/no-go

日期：2026-12-18（本地）｜Lane：ReconWorld｜REPO/OUT/WORK **只读**。零付费调用、零上传、零生成；`opdomp_models` 共 4 次（串行），`opdomp_3d` 全部 `dryRun:true` 共 17 次（串行），零写盘。临时探测文件仅 `/fast/scratch/dawn-v4/tmp/ReconWorld/tiny.png`。未安装/更新任何工具。

## 0. Findings（结论先行）

1. **目录面（MEASURED）**：`worldlabs-atlas`，kind `world_generations`，描述 `"Interactive 3D scene/world generation from text or reference images ($1.00/task)."`；公开目录 `pricing:{unit:"per_task",display:"$1 / task",tiers:[]}`、`entitled:true`；路由 `POST /api/v1/media/worlds/tasks`、`GET .../tasks/{taskId}`、`GET .../tasks/{taskId}/content[?artifact=]`；参考图限制 `max_file_bytes:31457280`（30 MiB）、`allowed_mime_types:["image/webp","image/jpeg","image/png"]`；无 `max_prompt_length`。
2. **opdomp 只发布 4 个 parameters**：`seed(int≥0)`、`returnDepth(bool)`、`contextFrames(array<object>)`、`targetCameras(array<object>)`；`operation` 枚举 6 项：`atlasGenerate, atlasTextToImage, atlasChisel, images2PosedRGBD, posedImages2Splats, splats2Mesh`。raw schema `parameters.additionalProperties:true`，但 opdomp 对任何未发布参数键本地直接拒（`model does not publish parameter ...`，MEASURED），**native path `/api/v2/tasks:*` 也不解锁**（D15）。
3. **没有按 operation 的条件必填**：raw schema 仅 `required:["model","operation"]`；dryRun 对缺必填、空数组、错字段全部放行（D6/D11/D13），由上游 422 拒绝（经 AMR 可能表现为无 code 的 HTTP 502，见 r09）。**walkable 输出被 AMR schema 结构性阻断**：`posedImages2Splats` 的必填 `posedFrames` 被拒（D10，native path 同样拒 D15）；`splats2Mesh` 的必填 `splatAsset` 被拒（D12）；`atlasChisel` 的必填 `targetFrames` 被拒（D14）；`images2PosedRGBD` 的 `frames/targetResolution/refinePoses` 不可发布（D4）。
4. **上游 Atlas v2 契约（SOURCE docs.atlas.worldlabs.ai）**：`atlasGenerate` 必填 `contextFrames`(≥1 posed RGBD: imageAsset+camera+depth) 与 `targetCameras`(≥1 针孔相机，同一尺寸 1280×720/960×720/528×704/720×1280)；`images2PosedRGBD` 必填 `frames`(1..64，纯图)；`posedImages2Splats` 必填 `posedFrames`(精修 2..512 / 草稿 2..32，线性深度 EXR)；`splats2Mesh` 必填 `splatAsset`(.spz)；`atlasChisel` 必填 `targetFrames`(1..1440，1280×720)+`prompt`；`atlasTextToImage` 仅必填 `prompt`。
5. **价格（SOURCE）**：AMR 展示价 `$1.00/task`（per_task；MODELS.md 注明是展示值非账单）。上游 Atlas 1,000 credits=$1；仅 `posedImages2Splats` 官方公布：**refined 默认 5,000 credits ($5)，draft（`refine:false`）500 credits ($0.50)，失败免费**；其余 5 个 op 的 task 费率官方 docs 未列（“rate card shown in the platform”）。`docs.worldlabs.ai/api/pricing` 是已弃用 Marble/World API 的旧页（2027-01-08 停用），**不可套用**。
6. **工作区图像 dryRun 实测（MEASURED）**：`monolith1-plate-v2-4k.png`(6,085,490 B) + `keyart-01-v2-4k.png`(13,926,649 B) 作为 `images` → `image_asset_ids:["$upload:0","$upload:1"]`、uploads 2，**通过**；`poster-bg-v2-8k.jpg`(33,715,313 B > 30 MiB) → 拒 `reference exceeds model file limit`；`monolith-controller-tripo.glb` → 拒 `unsupported reference media`；workspace 外路径 → 拒 `resolves outside the workspace`（提示可设 `allowOutsideWorkspace`）。
7. **最便宜的合法 walkable-world 路径**：经 opdomp/AMR **不存在**（splat/mesh 必需的 `posedFrames`/`splatAsset` 无法传入，也无法把 `images2PosedRGBD`/`atlasGenerate` 产物以 Atlas assetId 回灌）。只有直连 Atlas Developer API 的三任务链可行：`images2PosedRGBD` → `atlasGenerate(returnDepth:true, ≥2 个 targetCameras)` → `posedImages2Splats(refine:false)` 产出 SPZ；**唯一公布的价格分量是草稿 splat $0.50**（refined $5），前两步费率未公布；AMR 展示价若可用本应是 $3（3×$1）但当前 schema 不通。单次最便宜的合法 Atlas 调用是 `atlasTextToImage`（$1，仅出 2720×1536 图+深度，不是 world）。
8. **v4 判定：NO-GO**。不通过 AMR 花任何 world 预算；world 镜头继续 2.5D（静帧+视频模型视差），3D 道具用既有 tripo GLB / v3 plates。只有等 AMR 发布按 operation 的参数与跨任务资产引用（或改用直连 Atlas key + 本地 splat 渲染链）后，才值得为“可漫游营销 demo”而非 4K 正片重开。

## 1. `opdomp_models` 实测（4 次串行，MEASURED）

| # | 调用 | 结果要点 |
|---|---|---|
| 1 | `{model:"worldlabs-atlas"}` | kind `world_generations`；name "World Labs Atlas"；description 含 `$1.00/task`；endpoints 3 条；6 op enum；4 个 parameters（工具映射 `images`→`image_asset_ids`）；limits 30 MiB / webp,jpeg,png；`capabilities:{}`、`voices:[]` |
| 2 | `{model:"worldlabs-atlas", schema:"raw"}` | 顶层 `required:["model","operation"]`；`operation` enum 6；`prompt:string`；`image_asset_ids:array<string minLength1>`；`parameters:{type:object, additionalProperties:true, properties:{seed:{integer,minimum:0}, returnDepth:{boolean}, contextFrames:{array,items:{object,additionalProperties:true}}, targetCameras:{同}}}`；无 per-op required/minItems/maxItems/max_prompt_length |
| 3 | `{source:"public", model:"worldlabs-atlas"}` | **拒**：`AMR invalid_arguments: public catalog mode does not take model or schema` |
| 4 | `{source:"public", kind:"world"}` | `[{"id":"worldlabs-atlas","kind":"world","name":"World Labs Atlas","pricing":{"unit":"per_task","display":"$1 / task","tiers":[]},"voices_count":0,"entitled":true}]` |

## 2. 上游 Atlas v2 契约（SOURCE：docs.atlas.worldlabs.ai 各 api-reference / how-to / billing / guides）

| operation | 必填（上游，`additionalProperties:false`） | 可选/关键限制 | 产物 | 价格（官方） |
|---|---|---|---|---|
| `atlasTextToImage` | `prompt`(minLength1) | `aspectRatio` 16:9/9:16/4:3/3:4/1:1（默认 16:9，输出 2720×1536/1536×2720/2368×1776/1776×2368/2048×2048）；`enhancePrompt` def true；`seed`；`numSteps` 1–100；`numSamples` 1–4；`returnDepth` def false（单视图 metric depth）；`base64Outputs` | `frames[]` PNG(8-bit RGB 无 alpha)+camera+可选 depth | 未公布 |
| `images2PosedRGBD` | `frames` 1..64（FrameRGBAsset，仅 imageAsset/assetId/base64<10MiB/URL；带 camera/depth/mask 会被拒） | `canonicalizeToFirstFrame`；`targetResolution` ∈ {1280×720,720×1280,960×720,528×704}；`refinePoses` def false（需≥2 帧）；`base64Outputs`；**不接受 prompt/seed/returnDepth** | 每输入一帧：imageAsset+camera(外参位置[3]+四元数[4] XYZW，rub/rdf；内参 fx,fy,cx,cy,w,h)+`depth.depthAsset`（half-float EXR）+confidence PNG；centroidWorld | 未公布 |
| `atlasGenerate` | `contextFrames`(minItems1，PosedRGBDAsset 三项必填 imageAsset+camera+depth，所有 context 相机同尺寸) 与 `targetCameras`(minItems1，PinholeCamera) | `prompt`(可 null)；`enhancePrompt` def true；`returnDepth` def false；`modelParameters{seed def42, numSteps 1–100}`；target 同一尺寸且 ∈ {1280×720,960×720,528×704,720×1280}；无畸变；8 context 时 target 上限约 1,500，超出 422；`returnDepth:true` 拒绝共心纯旋转 rig；720×1280 / >11 context / >32 target 走独立深度步，要求 context 与 target 宽高比一致且 target 主点距中心≤5% | 每 target 一帧 image(JPEG)+camera+可选 depth（response 例子在 `logDepthAsset` PNG 与 `depthAsset` EXR 间不一致，见 §4 风险） | 未公布 |
| `atlasChisel` | `targetFrames` 1..1440（每帧必须 1280×720 相机；depth/imageAsset/mask/depth.mask 字段须全请求统一有或全无）与 `prompt` | `contextFrames`（PosedRGBAsset：image+camera，无 depth/mask）；`styleReferenceImageAsset`；`enhancePrompt`；`returnDepth`（需 2–256 target）；`modelParameters`；`voxelSize`/`voxelGridOrientation`；rollout 预算 128 视图（带 depth/image 的 target=4，纯相机=1，context=1），超限任务失败 | `frames[]` 每 target 一帧 RGB(+depth) | 未公布 |
| `posedImages2Splats` | `posedFrames`（精修 2..512 / 草稿 2..32；PosedRGBDAsset：imageAsset+camera+`depth.depthAsset` 线性 EXR；所有相机同网格，∈ 四尺寸） | `prompt` 可选；`enhancePrompt` def true；`regionOfInterest`(1..16 OBB)；指南称 `refine:false` 走草稿并返回 `draftSplat`，但 api-reference 的 OpenAPI request schema **未列 `refine`/`draftSplat`**（文档版本不一致，风险） | 默认 `refinedSplats{count→SPZ}`；草稿 `draftSplat`(SPZ) | **refined 5,000 credits($5)，draft 500 credits($0.50)，失败免费**；2–32 视图约 15–21 min，草稿约 30 s |
| `splats2Mesh` | `splatAsset`（.spz，base64 需 `data:` 前缀） | `cameras`(≤512 或 strategy auto_anchors/manual_anchors/exterior_sphere，渲染 64–1024)；`textureMode` image_texture/vertex_color/none；`textureSize` 1..8192 def 4096；`targetFaces`≥1；`orientedBoundingBox`；`colliderBoxes{targetBoxes 10..100000 def1000, heightAlignVoxels 0..64}`；`advancedOptions{renderHw 64..1024 def1024, normalSource, depthSource, resolution 64..8192 2 的幂 def512, trimQuantile}` | `mesh` GLB + 可选 `colliderBoxes` GLB + anchorPositions | 未公布 |

补充（SOURCE）：所有 Atlas task 请求另有 `webhookUrl`/`purgeContentOnOperationCompletion`/`base64Outputs`（AMR/opdomp 均未发布）。如何用指南：推荐流程 `images2PosedRGBD` → `atlasGenerate`（可一次请求整条 `targetCameras` 相机路径，最多约 1,500 帧）→ `posedImages2Splats`；splat 质量指南警告：大开放空间远景变糊、天空/树叶/细杆/大平墙/玻璃易伪影，单房间建议 8–16 个重叠视图（≥50% 重叠），冲突视图会鬼影。

## 3. 本 lane `opdomp_3d dryRun:true` 实测矩阵（17 条，全免费/零上传/零写盘，MEASURED）

| # | operation | 输入 / parameters | 结果（逐字或关键 body） |
|---|---|---|---|
| D1 | images2PosedRGBD | `images:[monolith1-plate-v2-4k.png, keyart-01-v2-4k.png]`（无 prompt/参数） | **过**；`body.image_asset_ids:["$upload:0","$upload:1"]`；uploads 2 |
| D2 | images2PosedRGBD | `images:[poster-bg-v2-8k.jpg]`（33,715,313 B） | **拒**：`AMR invalid_arguments: reference exceeds model file limit` |
| D3 | images2PosedRGBD | `images:[monolith-controller-tripo.glb]` | **拒**：`AMR invalid_arguments: unsupported reference media` |
| D4 | images2PosedRGBD | `images:[monolith1-plate-v2-4k.png]`, `parameters:{targetResolution:[1280,720]}` | **拒**：`AMR invalid_arguments: model does not publish parameter targetResolution` |
| D5 | atlasGenerate | prompt + `{seed:1968, returnDepth:true, contextFrames:[{imageAsset{assetId},depth{depthAsset{assetId}},camera{extrinsics{position,quaternion,coordinateSystem:"rub"},intrinsics{fx,fy,cx,cy,width:1280,height:720}}}], targetCameras:[{extrinsics{position:[0.5,0,0],quaternion:[0,0,0,1]},intrinsics{...}}]}` | **过**；嵌套对象原样进入 `body.parameters`（上游完整形状可达） |
| D6 | atlasGenerate | prompt + `{seed:1968, contextFrames:[], targetCameras:[]}` | **过**（本地无 minItems；上游必 422） |
| D7 | atlasGenerate | prompt + `{seed:1968, returnDepth:true, enhancePrompt:false}` | **拒**：`AMR invalid_arguments: model does not publish parameter enhancePrompt` |
| D8 | atlasTextToImage | prompt + `{seed:1968, returnDepth:true, aspectRatio:"9:16"}` | **拒**：`AMR invalid_arguments: model does not publish parameter aspectRatio` |
| D9 | atlasTextToImage | prompt + `{seed:1968, returnDepth:true}` | **过**；body 含 prompt+parameters |
| D10 | posedImages2Splats | `parameters:{posedFrames:[2 帧完整 RGBD]}` | **拒**：`AMR invalid_arguments: model does not publish parameter posedFrames` |
| D11 | posedImages2Splats | `images:[monolith1-plate, keyart-01]` + `parameters:{contextFrames:[…2 个…], returnDepth:true}` | **过**（错字段也放行；body 含 image_asset_ids 2 项 + contextFrames） |
| D12 | splats2Mesh | `parameters:{splatAsset:{assetId:"asset_splat"}}` | **拒**：`AMR invalid_arguments: model does not publish parameter splatAsset` |
| D13 | splats2Mesh | 无 prompt/参数/图 | **过**；body 仅 `{model, operation}`（上游必 422 缺 splatAsset） |
| D14 | atlasChisel | prompt + `parameters:{targetFrames:[{camera{…}}]}` | **拒**：`AMR invalid_arguments: model does not publish parameter targetFrames` |
| D15 | native `/api/v2/tasks:posedImages2Splats` | `parameters:{posedFrames:[…]}` | **拒**：`AMR invalid_arguments: model does not publish parameter posedFrames`（native path 不解锁参数） |
| D16 | images2PosedRGBD | `images:[monolith1-plate-v2-4k.png]` + `{seed:1968, returnDepth:true}` | **过**（本地放行；上游 `Images2PosedRGBDRequest` 不接受 seed/returnDepth，若 AMR 原样透传将 422→502） |
| D17 | images2PosedRGBD | `images:["/fast/scratch/dawn-v4/tmp/ReconWorld/tiny.png"]` | **拒**：`AMR invalid_arguments: references: path "...tiny.png" resolves outside the workspace "/home/vgpnk/Projects/ytchan"; use a path inside the workspace, or set the user-level opdomp setting allowOutsideWorkspace` |

零副作用核验：dryRun 后 `out/dawn-of-the-planet-of-the-agents/assets/world/` 仍为空目录（`ls -la` total 0）；`find /home/vgpnk/Projects/ytchan -name 'r11-dryrun*'` 无结果；未上传、未创建任务、未写 sidecar/state。

## 4. 校验机理与关键风险（SOURCE + INFERENCE）

- **本地校验链（SOURCE `opdomp/src/amr/extras.ts:178-215,350-406`）**：`requestBody` 检查 operation 是否在 enum（仅 `/` 开头走 `native_path`，只去掉 enum/const）；遍历 `req.parameters` 的每个顶层键，必须存在于 `schema.properties.parameters.properties`，否则 `model does not publish parameter X`；再 `matches(parameters, req.parameters)`（`src/amr/schema.ts:74-116`）。`contextFrames`/`targetCameras` 的 items schema 是 `{type:"object", additionalProperties:true}`，无 `properties`，故**内部完全透明**（D5/D6/D11 实测）。
- **图像输入校验（SOURCE `extras.ts:350-382`、`amr/assets.ts:105-131`）**：普通文件 → 前 16 B 魔数嗅探（仅 PNG/JPEG/WebP 符合 `allowed_mime_types`）→ `max_file_bytes=30 MiB` → `$upload:<n>` 占位，付费提交时才 `POST /uploads`+PUT+commit 换成 `ma_...`；路径必须落在 workspace（`spatial.ts:180` `resolveReferences`；`out` 用 `resolveOutputPath`，越界拒 `resolves outside the workspace`，r09 D1' 已测）。dryRun 不读写、不建目录。
- **下载 MIME 旧阻塞已修（SOURCE `amr/assets.ts:226-234`，opdomp HEAD `43068c1` 2026-12-18）**：`normalizeMime` 将 `binary/octet-stream` 折叠为 `application/octet-stream`，修复 r15 记录的 3D/world 下载保存门拒绝；本 lane 未发起付费任务，world 产物的真实 MIME/artifact 名称仍未 live-verified。`downloadTask` 仍受 256 MiB 上限与 `task_not_ready`/`artifact_not_found` 规则约束（`extras.ts:455-488`）。
- **AMR 适配层未公开（INFERENCE 风险，阻断 walkable 判定）**：AMR wire body 是 `{model, operation, prompt, image_asset_ids, parameters}`（v1 Media API 形状，非 Atlas v2 形状）。AMR 是否把 `image_asset_ids` 翻译成 `images2PosedRGBD.frames` 或注入 `contextFrames[].imageAsset.assetId`，以及是否原样透传 `parameters` 内的嵌套对象，均无文档；`contextFrames` 需要 Atlas 项目 `asset_...`/base64/URL，而 AMR 任务响应只暴露 `artifacts[].name`+内容下载，**没有 Atlas assetId 回灌通道**（`opdomp_models`/`extras.ts` 无此字段）。另：上游 422 被 AMR 映射为无 code 的 HTTP 502（r09 实证两次）；上游 `atlasGenerate` 响应 depth 在 API reference 例子为 `logDepthAsset`（PNG+zMin/zMax），而指南例子为 `depthAsset`（EXR），而 `posedImages2Splats` 要求 `depth.depthAsset` 线性 EXR——若返回 logDepth PNG 还需本地解码重编 EXR 才能喂下一环。
- **文档不一致（SOURCE）**：`posed-images-to-splats` 指南写 `refine:false`→`draftSplat` 且 $0.50，但同站 api-reference 的 `PosedImages2SplatsRequest` OpenAPI 只有 `posedFrames/prompt/enhancePrompt/regionOfInterest`，无 `refine`，响应也只列 `refinedSplats`。直连 Atlas 前需按 live 平台 rate card/schema 复核。

## 5. 与前置侦察 09/15 对照（known errors）

- **r09 (`docs/recon-v2/09-world.md`)**：已定位 wave-1 两次 502 的根因=缺必填 `contextFrames`/`targetCameras`；`atlasGenerate` 原样重提 NO-GO；D3 完整 contextFrames 形状 dryRun 通过；参数 `aspectRatio/numSteps/numSamples/enhancePrompt/modelParameters` 不可达；`out` 越界拒绝。本 lane 新增/补强：全部 6 个 op 的上游必填/限制/定价；D10/D12/D14/D15 证明 **splat/mesh/chisel 的必填字段全部被 opdomp 拒**（含 native path）；D6 空数组、D11 错字段、D13 空参数均能过 dryRun（`dryRun 通过 ≠ 上游合法` 的实证扩展）；D16 证实 `images2PosedRGBD` 带 `seed/returnDepth` 也过 dryRun（r09 只是 SOURCE 推断应去掉）；工作区图像通过/超限/非图/越界的完整拒绝矩阵。
- **r15 (`docs/recon-v2/15-opdomp-spatial-contract.md`)**：spatial 审批/dryRun 语义、published-key 校验、native path 只改 operation enum、下载 MIME 缺陷与 `binary/octet-stream` 修复建议。现状：HEAD `43068c1` 已实现该修复（`assets.ts:226-234`）；world 内容下载仍属 documented/未 live-verified。本 lane 证实 native path 也不解锁 op 专属参数（D15），且 walkable 链在 schema 层就不可能跑通（不仅是跨任务资产映射未知）。
- **wave-1 (`docs/recon/10-world-catalog.md`)**：记录了 17 次 dryRun、公开价 `$1/task`、status.json `world.attempted:false`。本 lane 未重复无关组合，新增 17 次针对性 dryRun（含工作区图像与 splat/mesh 拒绝）与上游契约映射。

## 6. 最便宜合法 walkable-world 路径与成本

| 路径 | 任务链 | 成本（官方/展示） | 可行性 |
|---|---|---|---|
| A. 经 opdomp/AMR 产 SPZ/GLB | 需 `posedImages2Splats`/`splats2Mesh` | — | **不可行**：必填 `posedFrames`/`splatAsset`/`targetFrames` 被本地拒（D10/D12/D14/D15）；无 Atlas assetId 回灌；images2PosedRGBD 的 `frames` 映射未知 |
| B. 直连 Atlas API（需 WLT key，本仓工具链无直连支持） | ① `images2PosedRGBD`（1..64 张工作区图；`targetResolution` 定 1280×720）→ ② `atlasGenerate`（contextFrames=①的 RGBD；多 `targetCameras` 补视角，`returnDepth:true`；≤1280×720）→ ③ `posedImages2Splats`（`refine:false` 草稿，2..32 帧）→ SPZ；可选 ④ `splats2Mesh` → GLB | ① 未公布；② 未公布；③ **草稿 $0.50 / 精修 $5**；④ 未公布；失败免费（仅 splat 明示）。AMR 展示价折算本应 3×$1=$3（若其适配器支持） | 文档可行；草稿约 30 s，精修 15–21 min；目标分辨率上限 1280×720，GLB 渲染默认 1024；本地无 splat/GLB 渲染器进 `media` CLI（v3 已核） |
| C. 单次最便宜“合法” Atlas 调用 | `atlasTextToImage` + `{seed,returnDepth:true}`（D9 过；上游 prompt-only 合法） | $1（AMR 展示价） | 可行但**不是 world**：只出 1 张 2720×1536 PNG + camera/depth；同画质静帧用 gpt-image-2.6 4K ≤$0.22，深度本片无消费者 |

结论：**“最便宜合法 walkable-world 路径”= 路径 B 的三任务链，其中唯一公布价格是草稿 splat $0.50（精修 $5）**，其余两步费率需查 Atlas 平台 rate card；经现有 AMR/opdomp 工具链则是无解（A 被 schema 阻断）。

## 7. v4 建议（actionable）

1. **不付费调用 `atlasGenerate`/`images2PosedRGBD`/`atlasChisel`**：dryRun 可过但上游必缺字段/mapping 未知（422→502 风险 $1/次），且拿不到 walkable 产物。`assets/world/` 保持空；world 镜头继续 2.5D（静帧 + 视频模型推镜/视差），3D 道具沿用 tripo GLB/plates（见 10-3d-contract）。
2. **若 operator 坚持要一次 Atlas 产物作证据（$1）**：只用 `atlasTextToImage`（已双端合法：AMR dryRun D9 + 上游 prompt/seed/returnDepth）；产出 2720×1536 图+camera+depth，需立即记录 providerTaskId 并用 `opdomp_status {kind:"world"}` 读 artifacts。**不要**用 `atlasGenerate`（缺 RGBD 资产时必败）或 `images2PosedRGBD`（AMR 是否把 image_asset_ids 映射到 frames 未知）。
3. **给 AMR/opdomp 维护者的修复清单（operator_required，非本片阻塞）**：按 operation 发布参数 schema（`images2PosedRGBD.frames/targetResolution/canonicalizeToFirstFrame/refinePoses`；`atlasGenerate.enhancePrompt/modelParameters`；`atlasChisel.targetFrames/contextFrames/voxelSize`；`posedImages2Splats.posedFrames/refine/prompt/enhancePrompt`；`splats2Mesh.splatAsset/cameras/textureMode/textureSize/targetFaces/colliderBoxes`；`atlasTextToImage.aspectRatio/enhancePrompt/numSteps/numSamples`），并文档化 `image_asset_ids` 的映射、任务产物中的 Atlas assetId/相机/深度结构、以及 422→502 错误码透传。修复前任何“world 生成”调用都是盲赌。
4. **仅在 operator 批准直连 Atlas API 且目标是可漫游营销 demo（非 4K 正片）时重开**：走路径 B，先 `images2PosedRGBD`（用 3840×2160 工作区静帧，`targetResolution:[1280,720]`，多图需重叠同一场景）→ `atlasGenerate`（一次给 8–16 个带平移的 targetCameras，`returnDepth:true`）→ `posedImages2Splats` 草稿 $0.50 验几何/覆盖，满意后再决定 refined $5 或 `splats2Mesh`；场景优先封闭有纹理的服务器大厅（红木树林/天空/大开放空间按官方最佳实践会糊/伪影）；渲染用 Spark/Blender（本机 Blender 5.2.2 可用），勿期待 1080p 以上原生细节。

## 8. 证据清单

- **工具调用（MEASURED）**：`opdomp_models {model:"worldlabs-atlas"}`、`{...,schema:"raw"}`、`{source:"public",model:"worldlabs-atlas"}`（拒）、`{source:"public",kind:"world"}`；`opdomp_3d dryRun:true` ×17（D1–D17，逐条见 §3），全部无付费/无上传/无写盘。
- **本地只读命令（MEASURED）**：`file` + `stat` 工作区图像（4 张 PNG/JPG 尺寸与字节数；GLB 8,117,984 B）；`ls -la out/.../assets/world/`（空）；`find ... -name 'r11-dryrun*'`（无）；`curl` 读取 `https://docs.atlas.worldlabs.ai/{api-reference/*,how-to-use-atlas,billing,task-overview,best-practices,splat-best-practices,depth-guided-generation,images-to-posed-images,scene-to-splats,posed-images-to-splats,text-to-image,atlas-generate}.md` 与 `https://amr-api.open-design.ai/api/v1/public/media/catalog`；`git -C /home/vgpnk/Projects/opdomp log -1` → `43068c1`。
- **源码/文件（SOURCE）**：`/home/vgpnk/Projects/opdomp/src/amr/extras.ts:178-215`（requestBody）、`:350-406`（prepareTask/validateTask）、`:409-488`（submit/poll/download）；`src/amr/schema.ts:74-116`（matches）；`src/amr/assets.ts:105-131`（reference 校验）、`:226-234`（MIME 折叠修复）；`src/tools/spatial.ts:179-201`（out/images 解析与 dryRun）；`src/tools/models.ts:520-555`（public model/schema 拒绝规则）；`docs/MODELS.md:225-274`、`docs/USAGE.md:498-548`；`test-fixtures/public-media-catalog.json`（24 模型夹具含 worldlabs-atlas）。前置：`out/dawn-of-the-planet-of-the-agents/docs/recon-v2/09-world.md`、`.../15-opdomp-spatial-contract.md`、`docs/recon/10-world-catalog.md`、`docs/leads/SPATIAL_DIAGNOSIS.md`、`assets/spatial/status.json`、`DAWN_DIRECTION_BIBLE.md` §9.5。
- **上游 URL（SOURCE）**：`https://docs.atlas.worldlabs.ai/api-reference/{atlas-generate,atlas-text-to-image,atlas-chisel,images2-posed-rgbd,posed-images2-splats,splats2-mesh}.md`、`/how-to-use-atlas.md`、`/images-to-posed-images.md`、`/scene-to-splats.md`、`/posed-images-to-splats.md`、`/text-to-image.md`、`/atlas-generate.md`、`/billing.md`、`/best-practices.md`、`/splat-best-practices.md`、`/depth-guided-generation.md`。
- **安装/更新**：无。
