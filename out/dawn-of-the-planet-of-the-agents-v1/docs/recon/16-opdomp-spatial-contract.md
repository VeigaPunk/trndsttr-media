# Lane 16 — opdomp spatial contract（3D / world）深度调研

日期：2026-12-17 | 仓库：`/home/vgpnk/Projects/ytchan` | 插件源码：`/home/vgpnk/.omp/plugins/node_modules/opdomp/`
只读调研：未做任何付费生成；仅调用免费 `opdomp_models`、`opdomp_3d`（全部 `dryRun:true` 或纯本地拒绝）、`opdomp_status`（只读 GET / `remote:false`）。未编辑仓库文件，未创建 `models/`、`worlds/`、`out/opdomp/`（实测均不存在）。

证据等级：**MEASURED**（命令/工具调用 + 退出/返回）/ **SOURCE**（源码行号或插件文档行号）/ **INFERENCE**（推断）。

---

## 0. 一句话结论

- `opdomp_3d` 统一承载 3D（`surface:"3d"` → `/3d/tasks`）与 world（`surface:"world"` → `/worlds/tasks`），新任务走 `validateTask` → 单次 `POST` → 轮询 `GET /{3d,worlds}/tasks/{id}` → `GET .../content[?artifact=]`，落盘为 `mediaPath` + `<out>.generation.json` sidecar。
- 现有任务可用 `opdomp_3d {surface,taskId,artifact?,out?,model?}` 直接拉取任意命名 artifact，**绝不重新提交**；`task_not_ready`（409）与 `artifact_not_found`（404）均非重试型，按提示对同一任务轮询/换 artifact 名，不重开付费任务。
- 任何空间任务都**没有 preview、没有 last-frame、没有远程 cancel**；`opdomp_asset lastFrame` 仅支持视频任务（`GET /videos/tasks/{id}/last-frame`）。空间产物只能通过 `opdomp_status.remote.artifacts` 看 artifact 名称，再用 `opdomp_3d taskId` 拉回。
- 单文件下载硬上限 `256 MiB`（`MAX_BYTES`），而 8K PBR 2M 面 GLB 有超限风险；超限/内容非 `model/*|application/zip|application/octet-stream` 会直接 `asset_error`，且失败发生在任务已成功之后。
- 已用 live 目录 + 免费 dryRun 实测 Hy3D 8K PBR Monolith 与 World Labs Atlas world 请求体均通过本地校验。

---

## 1. 工具与权限（approval）

| 项 | 行为 | 证据 |
| --- | --- | --- |
| `opdomp_3d` approval | `spatialApproval`：非空 `taskId` → 普通 `write`；否则 `generationApproval`：`dryRun:true` → `read`，新任务 → paid write（`{tier:"write", reason:"Paid OpenDesign generation", override:true}`） | SOURCE `src/tools/spatial.ts:47-51`；`src/tools/context.ts:42-49`；`docs/USAGE.md:178-179,500-502` |
| `opdomp_asset` approval | `info` → `read`；`download` / `lastFrame` → `write`；没有任何生成 POST | SOURCE `src/tools/asset.ts:39-42`；`docs/USAGE.md:467-470` |
| `opdomp_status` / `opdomp_models` | 只读（`opdomp_status` 仅做免费 `pollTask` GET） | SOURCE `src/tools/status.ts` 注释与 `approval:"read"`；`docs/USAGE.md:178,560-580` |
| 凭据 | 仅 `amr-max` provider（缺失时回退 legacy `amr`，绝不 `amr-pro`）；keyless/`N/A`/空 key 本地 `auth_failed` | SOURCE `src/tools/context.ts:162-175`；`src/amr/auth.ts`；`docs/USAGE.md:120-126` |

---

## 2. 模型目录（live authoritative）

### 2.1 `opdomp_models kind:"3d"`（MEASURED，entitled）
| id | kind | endpoints | name | limits |
| --- | --- | --- | --- | --- |
| `hy-3d-3.6` | `3d_generations` | `/api/v1/media/3d/tasks`, `/.../{taskId}`, `/.../{taskId}/content` | Hunyuan 3D 3.6 | input image jpeg/png/webp ≤31,457,280 B (30 MiB); `max_prompt_length:1024` |
| `tripo-3.0` | `3d_generations` | 同上 | Tripo H3.1 | 同上（webp/jpeg/png） |

`opdomp_models kind:"3d" source:"public"`（MEASURED）：`hy-3d-3.6` = `$0.8 / task`（per_task）；`tripo-3.0` = `$0.3 / task`；均 `entitled:true`。

### 2.2 `opdomp_models kind:"world"`（MEASURED）
| id | kind | endpoints | name | price |
| --- | --- | --- | --- | --- |
| `worldlabs-atlas` | `world_generations` | `/api/v1/media/worlds/tasks`, `/.../{taskId}`, `/.../{taskId}/content` | World Labs Atlas | public: `$1 / task`（per_task），`entitled:true` |

### 2.3 关键 schema（`opdomp_models model:"<id>"`，MEASURED）

**`hy-3d-3.6`**（description: "Tencent Hunyuan Hy3D 3.6 flagship 3D generation and post-processing suite (1,000-2,000,000 faces, 2K/4K/8K PBR textures, de-lighting, GLB/OBJ/FBX/STL/USDZ). AutoUV is invoked via the dedicated uv operation (not an in-generation toggle)."）
- `operation` enum（10）：`text_to_model`, `image_to_model`, `multiview_to_model`, `retopology`, `component`, `texture`, `uv`, `rig`, `motion`, `format`。
- `parameters` published keys（27）：`ao_strength`, `bake_lighting`, `duration`, `enable_mesh`, `enable_pbr`, `face_count`, `face_level`, `face_strict_mode`, `file`, `file_3d`, `format`, `generate_type`, `image`, `image_base64`, `image_url`, `motion_type`, `multi_view_images`, `original_model_artifact`, `original_model_task_id`, `polygon_type`, `result_format`, `seam_less`, `style`, `tex_fmt`, `tex_res`, `texture_size`, `view_types`。
- 关键枚举/范围：
  - `result_format`: `STL|USDZ|FBX|OBJ|GLB`（uppercase；omitted 返回默认 obj+glb 或 Geometry 下 glb）
  - `format`（仅 `format` 转换操作）: `STL|USDZ|FBX|OBJ|GLB|MP4|GIF`
  - `tex_res`: `2k|4k|8k`（default `4k`，仅 `generate_type=Normal`）
  - `tex_fmt`: `png|jpeg|jpg|webp`（default `jpeg`）
  - `enable_pbr`: boolean（default `false`，"Generate PBR maps (Metallic/Roughness/Normal); only applies when generate_type=Normal"）
  - `generate_type`: `Normal|Geometry`（default `Normal`）
  - `face_count`: integer `1000..2000000`（default `2000000`）；`face_strict_mode` boolean
  - `texture_size`: `1024|2048|4096`（**仅 `texture` 操作**，注意与 `tex_res` 8k 区分）
  - `seam_less`: boolean；`style`: `qinghuaci|china_style|sculpture|cartoon|cyberpunk`（text_to_model only）
  - `motion_type: 1..48`（rig）；`duration: 1..12`（motion）；`face_level: high|medium|low`（retopology）；`polygon_type: triangle|quadrilateral`（retopology）
  - `original_model_task_id` / `original_model_artifact`：以已完成 AMR 3D 任务输出为输入做后处理（uv/component/format/retopology/texture/rig），免外部托管。
- 注意矛盾：`opdomp_models` 参数清单为 `hy-3d-3.6.operation=text_to_model` 的 `prompt` 标 `maxLength: 128`，但 description 与 `limits.max_prompt_length` 为 1024（motion ≤128）。实测 370 字符 prompt 的 dryRun 通过（MEASURED，见 §6.2），说明 catalog `input_schema` 实际按 limits 放宽；仍建议正式 prompt ≤1024 Unicode 字符，motion ≤128。

**`tripo-3.0`**（description: "Text-to-3D and image-to-3D mesh asset generation ($0.30/task)."）
- `operation` enum（35，含 `text_to_model`, `image_to_model`, `multiview_to_model`, `image_to_splat`, `texture`, `texture_model`, `uv`, `rig`, `retarget`, `convert`, `convert_model`, `decimate`, `segment`, `smartsegment`, `mesh_segmentation`, `mesh_uv`, `mesh_completion`, `mesh_edit`, `edit`, `edit_multiview`, `image_to_image`, `image_to_multiview`, `generate_image`, `text_to_image`, `import`, `import_model`, `animate_*`, `rig-check`, `rig_check`, `highpoly_to_lowpoly`, `complete`）。
- `parameters`: `pbr`(bool), `style`(string), `texture`(bool), `face_limit`(int ≥1), `out_format`(string，无 AMR enum), `model_version`(string), `negative_prompt`(string), `original_model_task_id`(string)。
- 支持 leading `/` native path（如 `/v3/tasks`），文档称 Media API 接受 `/v3/*`（documented，未实测）。

**`worldlabs-atlas`**（description: "Interactive 3D scene/world generation from text or reference images ($1.00/task)."）
- `operation` enum（6）：`atlasGenerate`, `atlasTextToImage`, `atlasChisel`, `images2PosedRGBD`, `posedImages2Splats`, `splats2Mesh`。
- `parameters`: `seed`(int ≥0), `returnDepth`(bool), `contextFrames`(array), `targetCameras`(array)。
- Native path `/api/v2/tasks:<operation>` 通过 leading `/` 走 `native_path`，其余 schema 约束保留。
- `splats2Mesh` 产出 `.glb` mesh（`docs/MODELS.md:261-265`，docs）。world 无 `format`/`out_format` 参数，插件默认输出扩展名 `.bin`，必须显式 `out` 给正确扩展名（如 `.glb`/`.zip`/`.spz`）。

---

## 3. 代码路径与语义（`src/tools/spatial.ts` / `asset.ts` / `src/amr/extras.ts`）

### 3.1 新任务（无 `taskId`）

执行顺序（SOURCE `src/tools/spatial.ts:173-246`）：
1. 校验 `model` 与 `operation` 必填，否则本地 `invalid_arguments`（MEASURED，见 §6.4）。
2. `resolveOutputPath(cwd, out, kind, outputExtension(parameters))`：`outputExtension` 依次看 `parameters.format` / `result_format` / `out_format`，匹配 `/^[A-Za-z0-9]{1,10}$/` 后小写作为默认扩展名，否则 `.bin`（SOURCE `spatial.ts:54-61,179`）。显式 `out` 原样使用；缺省在 `outputDir`（默认 `out/opdomp`）下生成 `<kind>-<epoch_ms>-<8hex>.<ext>`（SOURCE `context.ts:228-232`）。路径必须落在 session workspace 内（symlink 后仍在内），否则本地 `invalid_arguments`（MEASURED，见 §6.5）。
3. `images`：`ma_` committed id 直通；本地图片文件解析为 workspace 内 regular file（`resolveReferences`，SOURCE `context.ts:252-255`）；`prepareTask` 在 validate 阶段 sniff magic bytes（JPEG/PNG/WEBP）、校验 `limits.allowed_mime_types` 与 `max_file_bytes`（30 MiB），body 里用 `$upload:<n>` 占位，`uploads[]` 返回本地路径（SOURCE `extras.ts:363-380`）。
4. `assertRequestProvenance` + `assertSafeProvenance`：`out` basename、prompt、references、operation、parameters、artifact 不能含凭据/URL/敏感 key，否则本地 `invalid_arguments` "unsafe provenance field"（SOURCE `sidecar.ts:64-106`）。
5. 若 `dryRun:true`：调用 `extras.validateTask(request)`：
   - 本地检查 `out` 和 `${out}.generation.json` 均不存在（`absent`），**不 mkdir、不写文件**；若已存在 → `asset_error: refusing to overwrite an existing file`（SOURCE `extras.ts:384-407`；`assets.ts:7-44`）。
   - `GET /models?expand=schema&include_audio=true` 读 entitled catalog，找 `kind in [3d_generations,3d]` / `[world_generations,world]` 且 `enabled !== false` 的行；不存在 → `model_not_found`（SOURCE `extras.ts:160-174,328-337`）。
   - `operation`：若不以 `/` 开头且目录有 enum/const，必须在列表内，否则 `invalid_arguments: unsupported operation ...; published operations: ...`；若以 `/` 开头则 `operationMode:"native_path"`，只移除 operation 的 enum/const，其余约束保留（SOURCE `extras.ts:178-214`）。
   - `parameters`：每个 key 必须在模型 `parameters.properties` 中，否则 `invalid_arguments: model does not publish parameter <name>`；不满足 schema → `invalid_arguments: parameters do not satisfy the selected model's schema`（SOURCE `extras.ts:190-201`；MEASURED `tex_res:"16k"` 被拒，见 §6.3）。
   - prompt 长度 > `limits.max_prompt_length`（1024）→ `invalid_arguments: model prompt limit exceeded`（SOURCE `extras.ts:202-205`）。
   - 整体 body 再经 `matches(effectiveSchema, body)`。
   - 返回 `SpatialDryRunDetails`：`{dryRun:true, model, kind, route:"/3d/tasks"|"/worlds/tasks", operationMode:"catalog_enum"|"native_path", body, uploads}`。**无上传、无 POST、无文件、无目录、无 state、无 job**（MEASURED：dryRun 后仓库无 `models/`/`worlds/`/`out/opdomp`）。
   - 注意：`artifact` 在 dryRun 中只过 `assertSafeProvenance`，**不校验** `^\S{1,200}$` 格式（实测 `"artifact":"a b"` dryRun 通过，MEASURED §6.6）；该正则只在真正下载时由 `requestedArtifact` 执行（SOURCE `extras.ts:126-130,462`）。
6. 付费提交：`runtime.jobs` 前先 `extras.submitTask(request)`：
   - 校验 `out` 与 sidecar 不存在（`prepareOutput` → 创建父目录；父目录创建发生在 catalog 读取之前，SOURCE `extras.ts:415-419`；`docs/USAGE.md:274`）。
   - 重新 `GET /models?...` 读 entitled row，做同一套 `prepareTask`；本地图片依次 `uploadReference`（`POST /uploads` → PUT signed URL → `POST /uploads/{id}/commit`），把 `$upload:<n>` 替换为真实 `ma_` id（SOURCE `extras.ts:420-429`）。
   - 单次 `POST /api/v1/media/{3d|worlds}/tasks`，带 `Idempotency-Key: <uuid>`（transport 对任何带 body 的 JSON 请求都加，SOURCE `transport.ts:115`）；仅接受 `task_id`。付费 POST 绝不重放：若 key provider 因 401 重新解析 key，第二次循环直接抛出首次 `submittedError`（SOURCE `extras.ts:411-431`；测试 `test/amr/extras.test.ts:519-545`）。
   - 立即 `runtime.state.record({providerTaskId, kind, model, status:"queued", startedAt})`（SOURCE `spatial.ts:210`）。
7. `jobs.startOrRun`：
   - 若 host 有 `ctx.startAsyncJob` 且启动成功 → 立刻返回 `SpatialJobReceiptDetails` `{jobId, providerTaskId, status:"queued", kind, model}`（JSON 文本）；后台异步任务完成后再注入 async-result，内容含 `{jobId,providerTaskId,kind,model,status:"succeeded",path,sidecar,bytes,...}`（SOURCE `spatial.ts:229-243`；`jobs.ts:235-297`）。
   - 若 async job 不可用或启动失败 → 内联 `pollAndDownload`，完成后返回 `SpatialPathDetails` `{mediaPath, kind, model, taskId, sidecar, bytes, sha256, mime, note?}`（SOURCE `spatial.ts:244-245`；`jobs.ts:316-353`）。
   - 轮询：`GET /{3d|worlds}/tasks/{id}`；每轮仅暴露 `status`（映射到 `queued|running|succeeded|failed|canceled|expired|unknown`）与 `artifactNames(raw)`；`stripUrls` 去掉所有 http(s)/blob/data URL、敏感字段名与凭据串（SOURCE `extras.ts:140-158,438-453`；`results.ts:93-100`）。
   - 轮询节流：默认 `pollIntervalMs=2000`（schema 250–30000，单次等待上限 10 s），指数 ×2 退避 `pollDelayMs = min(interval * 2^attempt, 10000)`；`maxPollMs=1800000`（30 min，默认，schema 1000–86400000）为总截止（SOURCE `settings.ts` / `package.json`；`amr/polling.ts:3-18`；`jobs.ts:145-151,266`）。
   - 瞬时轮询错误（`AmrError.retryable`：非提交的 429 或 5xx、GET 网络/超时）最多连续重试 `MAX_POLL_RETRIES=3`，退避后继续；超限或非瞬时错误直接抛出（SOURCE `jobs.ts:177-193`；`polling.ts:20-32`；`errors.ts:httpError`）。
   - 状态 `failed|canceled|expired`：`state.updateStatus(providerTaskId,{status})` 并抛 `Error("<status>: <error>" 或 "task <id> <status>")`；`unknown` 不算终态，继续轮询直到 deadline（SOURCE `jobs.ts:253-261`）。
   - 超时：`Polling timed out after <maxPollMs>ms for task <id>`（普通 Error，非 AmrError；`docs` 未提，SOURCE `jobs.ts:150-153,193,264`）。
   - `succeeded` 后：`extras.downloadTask(providerTaskId, out, {signal, kind, artifact?})` → `GET /{3d|worlds}/tasks/{id}/content[?artifact=<encodeURIComponent>]`；HTTP 2xx 直接流式写盘，或 301/302/303/307/308 跟随 `Location`（**不带 Authorization**，SOURCE `transport.ts:131-147`）。
   - `save()` 校验（SOURCE `assets.ts:262-322`）：
     - 允许 MIME：`image/*`, `video/*`, `audio/*`, `application/octet-stream`, 以及 spatial 的 `model/*` 或 `application/zip`（`SPATIAL_MIME = /^(?:model\/[\w.+-]+|application\/zip)$/`，`assets.ts:143`）。Spatial 无时长探测。
     - `content-length > MAX_BYTES` 或流式累计 `> MAX_BYTES`（**256 MiB**，`assets.ts:140`）→ `asset_error: "missing, oversized or invalid media"` / `"asset too large"`；内容为空或与 content-length 不符 → `network_error: "incomplete asset download"`；非 `model/*|zip|octet-stream`（如 `text/html`）→ `asset_error`。
     - 原子写盘：先写 `<out>.<uuid>.tmp`，再 `link(temp, out)`（不覆盖并发写），返回 `{path,mime,bytes,sha256}`。
   - 下载成功后：`state.updateStatus(providerTaskId,{status:"succeeded", path})`；写 sidecar `<out>.generation.json`（`kind:"3d"|"world"`, `role:"3d"|"world"`, `provider:"amr"`, `model`, `provider_task_id`, `synthetic:true`, `evidence:"empirically_tested"`, `opdomp:{tool:"opdomp_3d", transport:"native", jobId?}`）；sidecar 失败不掩盖文件，仅在结果附 `note`（SOURCE `jobs.ts:219-248`；`results.ts:149-206`；`sidecar.ts:108-160`）。
   - **重要 caveat（SOURCE）**：`spatial.ts:212-228` 调 `startOrRun` 时没有传 `request`（实际提交的 body），且 `asset.request` 对 spatial 为空，因此空间 sidecar 的 `request.parameters` **不会记录** `tex_res/enable_pbr/result_format` 等参数；`request.prompt` 记录、`seed:null`、`references` 记录（`results.ts:151-153,179-203`）。复现生产必须把生成参数记在外部 manifest 或改用命令记录。
   - **重要 caveat（SOURCE）**：若 poll 已返回 `succeeded` 但随后 `downloadTask` 抛错（如 409 `task_not_ready`、404 `artifact_not_found`、>256MiB `asset_error`），async job 的 catch 分支会把本地 state 与 tracked 状态写成 `failed`（`jobs.ts:317-327`），尽管远端任务实际成功。恢复方式：用 `opdomp_3d taskId` 拉取，`opdomp_status` 会重新把 state 更新成远端 `succeeded`。

### 3.2 现有任务下载（有 `taskId`）

SOURCE `src/tools/spatial.ts:122-170`：
- 参数白名单：**只接受** `surface`, `taskId`, `artifact`, `out` 和可选 `model` 提示；若同时给 `dryRun` / `operation` / 任意 `prompt`（包括空串）/ 非空 `images` / `parameters` → 本地 `invalid_arguments: taskId downloads accept only surface, taskId, artifact, out and an optional model hint; generation fields and dryRun do not apply`（MEASURED，§6.1）。
- 模型解析：`params.model ?? state.get(taskId)?.model`；本会话无记录且未给 `model` → `invalid_arguments: model is required when taskId is unknown to this session`（SOURCE `spatial.ts:131-134`）。
- 输出路径：`resolveOutputPath(cwd, params.out, kind, "bin")` —— 缺省扩展名固定 `.bin`，所以**必须显式 `out` 指定 `.glb`/`.obj`/`.usdz` 等**（SOURCE `spatial.ts:135`；`docs/USAGE.md:514`）。
- 不做任何 poll 预检，直接 `extras.downloadTask(taskId, out, {signal, kind, artifact?})`：
  - 成功：`GET .../content[?artifact=...]`（必要时 302 到 signed URL 且不带 key）→ 落盘；若 state 已存在则 `updateStatus(succeeded, path)`，否则 `record({providerTaskId:taskId, kind, model, status:"succeeded", startedAt, path})`（SOURCE `spatial.ts:141-150`）。
  - 仍写 sidecar，但 `prompt:""`、无 jobId、`opdomp.tool:"opdomp_3d"`（SOURCE `spatial.ts:152-166`；`docs/CONTRACT.md:540-541`）。
  - 结果 `SpatialPathDetails`（非 JSON receipt）：`{mediaPath,kind,model,taskId,sidecar,bytes,sha256,mime,note?}`，文本为 `Saved <kind> to <path> / Sidecar: ... / Model: ... | Task: ... | Size: ... bytes`（SOURCE `spatial.ts:62-86`）。
- 错误规则（SOURCE `extras.ts:455-487`；`docs/MODELS.md:268-276`；`docs/USAGE.md:525-527`）：
  - HTTP 409 body code `task_not_ready`：插件**不会自动改轮询**；重新读取同一 task 的 `artifacts[]`，抛出 `AmrError(code:"task_not_ready", status:409, bodyCode:"task_not_ready", retryable:false)`，消息：`task <id> is not ready; poll it to succeeded before downloading content; published artifacts: ...`。正确动作：`opdomp_status {id, kind}` 轮询到 `succeeded` 后重试同一下载；**不重新提交**。
  - HTTP 404 body code `artifact_not_found`：重新读取任务列出 `artifactNames`，抛出 `retryable:false`，消息：`artifact "<name>" was not found on task <id>; available artifacts: <list|none published>`。正确动作：从列表换 artifact 名；**不重新提交**。
  - 两者的二次 task 读取失败会被忽略，保留原内容错误（`extras.ts:471-477`）。
  - 其他错误：401/403 → `auth_failed`；402 或配额 body code → `quota_exceeded`；429 → `rate_limited`；网络/超时 → `network_error|timeout`（`retryable:true`，但 `downloadTask` 自身不重试，调用方可用同 taskId 重试）。
  - `artifact` 值在下载前校验：不能含空白（`^\S{1,200}$`）且不能含当前 key，否则本地 `invalid_arguments` 且不发请求（SOURCE `extras.ts:126-130,461-462`）。
  - `taskId` 来源 id 校验：`^[a-zA-Z0-9_-]{1,180}$`，否则本地 `invalid_arguments: invalid task or asset id`（SOURCE `extras.ts:107-113`）。

### 3.3 Artifact 选择与 `opdomp_status`

- `pollTask` 从任务 JSON 的 `artifacts[]` 提取 `{name}`（去重；忽略非对象/无名；`https://...` 名字也被 `stripUrls` 清掉，只会留下干净名称），**不暴露 `content_path` 或 signed URL**（SOURCE `extras.ts:217-226,438-453`；测试 `test/amr/extras.test.ts:584-601`）。
- `opdomp_status`（SOURCE `src/tools/status.ts:21-83`）：
  - 输入 `{id, kind?, model?, remote?=true}`。`id` 可为本地 omp `jobId` 或 AMR `providerTaskId`（`jobs.resolve` 双向映射）；`providerTaskId = tracked?.providerTaskId ?? id`。
  - `kind` 优先级：显式 `kind` > tracked.kind > stateEntry.kind；为 `3d|world` 时远程调用 `extras.pollTask(providerTaskId, {kind})`（免费 GET `/3d/tasks/{id}` 或 `/worlds/tasks/{id}`）；未知 kind 且未给 `kind` → `remote:null` + `note`。
  - spatial `remote` 形状：`{id, status, assetCount, artifacts: string[], error?}`，`assetCount = Array.isArray(task.raw.assets) ? task.raw.assets.length : task.artifacts.length`（SOURCE `status.ts:62-70`）；经典 image/video/audio 只有 `{id,status,assetCount,error?}`（无 artifacts）。
  - 若 stateEntry 存在且 `stateEntry.status !== remote.status`，会把远端状态写回 state（`status.ts:74-76`）。
  - `opdomp_status` 对未知任务实测：`remote:false` 返回 `{id,providerTaskId,kind,stateEntry:null,localJob:null,remote:null}`；`remote:true` 由远端 404 抛 `AMR api_error: request failed (HTTP 404)`（MEASURED，§6.7）。
  - 用法：新任务回执拿到 `providerTaskId`（或 `jobId`）→ `opdomp_status {id,kind:"3d"|"world"}` → 从 `remote.artifacts` 读取可用名称（如 `glb`、`pbr_model`）→ `opdomp_3d {surface,taskId,artifact,out}`。
- 默认 artifact 优先级（documented，`docs/MODELS.md:270-273`）：Tripo `pbr_model` > `model` > `base_model` > `mesh` > `splat`；Hy3D `glb` > `fbx` > `obj` > `usdz` > `stl`。省略 `artifact` 走 provider 默认；生产建议显式选择并检查状态列表。

### 3.4 格式与文件形态

| 能力 | 现状 | 证据 |
| --- | --- | --- |
| 3D 输出格式 | `hy-3d-3.6`: `result_format` STL/USDZ/FBX/OBJ/GLB（texture 等单输出），`format` 转换操作还可 MP4/GIF；纹理贴图 png/jpeg/jpg/webp；`tripo-3.0`: `out_format` 自由字符串（AMR 未发布 enum） | MEASURED `opdomp_models`；SOURCE `docs/MODELS.md:237-260` |
| World 输出格式 | `worldlabs-atlas` 无 format 参数；默认 out `.bin`；`splats2Mesh` 产出 `.glb` mesh（docs）。实际 artifact 名称/扩展以 `opdomp_status.remote.artifacts` 为准 | SOURCE `docs/MODELS.md:261-265`；`spatial.ts:54-61` |
| splat 支持 | tripo `image_to_splat` 与 artifact 优先级含 `splat`；world 有 `posedImages2Splats`/`splats2Mesh`。插件不解析 splat，只按字节落盘（`application/octet-stream` 或 `model/*`/`application/zip` 可保存） | SOURCE `docs/MODELS.md:251-273`；`assets.ts:143,265-268` |
| 下载大小上限 | 256 MiB 硬上限（`MAX_BYTES`），独立于 catalog 的输入 30 MiB 限制；`content-length` 超限直接拒，无断点续传 | SOURCE `assets.ts:140,264-284` |
| Preview / 缩略图 | **无**。`opdomp_3d` 不返回图片块、不生成预览；`capabilities:{}`；`opdomp_status` 屏蔽一切 URL/content_path | MEASURED `opdomp_models`（`capabilities:{}`）；SOURCE `spatial.ts:62-86`；`extras.ts:140-158,438-453` |
| Last-frame | 仅视频：`opdomp_asset {action:"lastFrame", taskId, model?, out?}` → `GET /videos/tasks/{taskId}/last-frame` → JPEG + image sidecar（`kind:"image", role:"last_frame"`）。Spatial 任务不可用；传 spatial taskId 会请求 `/videos/tasks/...` 失败 | SOURCE `asset.ts:105-157`；`extras.ts:331-340`；`docs/USAGE.md:465-496` |
| `opdomp_asset info/download` | 针对 committed `ma_` 资产（如上传的参考图）：`GET /assets/{id}`（metadata 去 URL/凭据）与 `GET /assets/{id}/content`（**无 sidecar**）；不是任务 artifact 接口。三条 asset 路由均 "documented, not live-verified" | SOURCE `asset.ts:74-102`；`extras.ts:307-326`；`docs/USAGE.md:465-483` |
| 远程 cancel | 不支持（`remoteCancelSupported:false`）；仅本地 job 取消，`status` 保留上次远端状态并加 `localCanceled:true`；远端任务继续运行并计费，仍可用 taskId 拉取 | SOURCE `status.ts:97-105`；`jobs.ts:364-391`；`state.ts:143-153`；`docs/USAGE.md:576-581,1050-1053` |

### 3.5 状态保留（state retention）

- `MediaStateStore`（SOURCE `src/state.ts`）：内存 `Map<providerTaskId, MediaStateEntry>`；每次 `record/updateStatus/markLocalCanceled` 都通过 `appendEntry("io.opdomp.media.state", clean)` 追加到当前 session branch（session jsonl 自定义条目）。
- 仅保留 allowlist 字段：`providerTaskId, kind, model, status, startedAt, path?, localCanceled?`（`sanitizeStateEntry`，`state.ts:61-75`）；不存 prompt、artifact、URL、key。
- `session_start` 时 `runtime.state.restore(ctx)` 扫描 branch 中所有 `custom/io.opdomp.media.state` 条目重建 Map（`state.ts:165-188`；`index.ts:56-74`）；无 TTL/条数上限，不跨 session 共享（无磁盘全局库）。
- 本地 job 注册表（`#byJobId` / `#jobIdByTask`）**只在内存**：进程/session 重启后 `jobId` 不再可解析；持久化的 `providerTaskId + model + kind` 仍可用于 `opdomp_3d taskId` 拉取和 `opdomp_status`。未知任务拉取必须显式给 `model`（且 `surface` 给出 kind）。
- 生命周期写入点：提交后立即 `status:"queued"`；轮询期间 `state` 不逐轮更新（仅内存 tracked.status）；成功下载后 `status:"succeeded", path`；终态失败/取消/过期 → `status:failed|canceled|expired`；本地取消 → `localCanceled:true` 且保留原 `status`；`opdomp_status` 发现远端状态变化会回写 state。
- 输出文件永不覆盖：`prepareOutput` 同时检查 `out` 与 `${out}.generation.json` 不存在，否则 `asset_error`（SOURCE `assets.ts:7-44`）。

---

## 4. 生产调用配方（可直接执行）

> 以下 (a)(b)(c) 的 dryRun 版本均已实测返回通过（MEASURED）；付费调用（去掉 `dryRun`）**本轮未执行**。调用路径：`/home/vgpnk/Projects/ytchan`（session workspace；输出路径必须在 workspace 内；`models/` 等目录会被付费 submit 自动创建）。

### (a) 生成并下载 `hy-3d-3.6` 8K PBR Monolith mesh

**步骤 1 — 付费提交（一次 `POST /api/v1/media/3d/tasks`，$0.80/task）**：

```json
{
  "surface": "3d",
  "model": "hy-3d-3.6",
  "operation": "text_to_model",
  "prompt": "A towering black monolith, polished obsidian surface, precise 1:4:9 proportions, standing upright on lunar regolith, monolithic minimal hard-surface sculpture, PBR metal-roughness materials, sharp edges, subtle specular glaze",
  "parameters": {
    "generate_type": "Normal",
    "tex_res": "8k",
    "enable_pbr": true,
    "tex_fmt": "jpeg",
    "seam_less": false,
    "face_count": 2000000,
    "face_strict_mode": false,
    "result_format": "GLB"
  },
  "artifact": "glb",
  "out": "models/dawn-monolith-8k-pbr.glb"
}
```

- 8K PBR 关键：`generate_type:"Normal"` + `tex_res:"8k"` + `enable_pbr:true`（`tex_res`/`enable_pbr` 只在 `Normal` 下生效；`texture_size` 是 `texture` 后处理专用，最大 4096，别混用）。
- `result_format:"GLB"` 让默认输出扩展名为 `.glb`；显式 `out` 已给 `.glb`。
- 返回 receipt：`{jobId, providerTaskId, status:"queued", kind:"3d", model:"hy-3d-3.6"}`（异步，约 30 min `maxPollMs` 默认上限内完成；轮询/下载自动在后台 job 中完成，结果注入 async-result，含 `path` 与 `sidecar`）。若 inline，直接返回 `SpatialPathDetails`。
- 该 dryRun 实测（MEASURED）：通过，`route:"/3d/tasks"`，`operationMode:"catalog_enum"`，`uploads:[]`，body 如上报文（不含 artifact/out）。同一调用还带了 `tex_fmt:"jpeg"` 也通过。
- 风险：2M 面 + 8K PBR 的 GLB 可能 > 256 MiB 下载硬上限（`MAX_BYTES`）或超时；稳妥方案二选一：降低 `face_count`（如 500k–1M）或后续用 `result_format:"OBJ"`/`"USDZ"` 并分别以 artifact 拉取，或先按默认/较小面数生成再用 `retopology`/`format` 后处理（额外 task 计费）。另 sidecar 不会记录 `tex_res/enable_pbr`（见 §3.1 caveat），生产台账需自行记录请求参数。

**步骤 2 —（如未等后台结果）查看状态与 artifacts**：

```json
{"id": "<providerTaskId 或 jobId>", "kind": "3d"}
```
`opdomp_status` → 读 `remote.status` 与 `remote.artifacts`（例如 `["glb","obj",...]`）。

**步骤 3 —（重新拉取/已存在任务）下载 artifact**：见 (c)。

### (b) 生成 `worldlabs-atlas` world 并检查 artifacts

**步骤 1 — 付费提交（一次 `POST /api/v1/media/worlds/tasks`，$1.00/task）**：

```json
{
  "surface": "world",
  "model": "worldlabs-atlas",
  "operation": "atlasGenerate",
  "prompt": "Lunar crater dawn at the monolith excavation site, astronauts and proto-ape hominids in pressure suits gathered around a black monolith, Tycho crater horizon, volumetric sunrise, 2001 Space Odyssey meets Dawn of the Planet of the Apes, interactive 3D world",
  "parameters": {"seed": 2001},
  "out": "worlds/dawn-monolith-world.bin"
}
```
- 该 dryRun 实测（MEASURED）：通过，`route:"/worlds/tasks"`，`operationMode:"catalog_enum"`，body 含 `model/operation/prompt/parameters{seed:2001}`。
- `atlasGenerate` 是 catalog 六操作之一；纯文字也可用 `atlasTextToImage`（dryRun 亦实测通过）；`splats2Mesh` 可把 splat 转 `.glb` mesh（docs）。若操作走 native 路径，可用 `"operation":"/api/v2/tasks:atlasGenerate"`（dryRun 实测通过，`operationMode:"native_path"`）。
- 由于 world 无 format 参数，插件默认扩展名是 `.bin`；如确定要 `.glb`/`.zip` 可直接写对应 `out`，或在拿到 artifacts 后用 (c) 指定正确扩展名。

**步骤 2 — 检查状态与 artifacts（免费只读）**：

```json
{"id": "<providerTaskId>", "kind": "world"}
```
期望远端返回：`remote: {id, status:"succeeded", assetCount:<n>, artifacts:["<artifact name>", ...]}`（名称来自 provider `artifacts[].name`，可能是 splat/world 包/mesh 等；不含 URL/路径）。若仍在 `queued/running`，继续用 `opdomp_status` 或等后台 job 通知。

**步骤 3 — 拉取指定 artifact**：
```json
{"surface": "world", "taskId": "<providerTaskId>", "artifact": "<remote.artifacts 中的名称>", "out": "worlds/dawn-monolith-world.glb"}
```
（`model` 可省略：若本 session 有 state 会自动恢复；跨 session 未知任务需带 `"model":"worldlabs-atlas"`。）

### (c) 拉取已存在任务的 artifact（不重新提交）

**3D 示例**（dryRun 测过的 m3d 占位 id 不可下载；下面是正确形态）：

```json
{
  "surface": "3d",
  "taskId": "m3d_existing_task",
  "artifact": "glb",
  "out": "models/dawn-monolith-artifact.glb"
}
```
- 必须只传 `surface`, `taskId`, `artifact`, `out`, 可选 `model`；任何 `dryRun`/`operation`/`prompt`/`images`/`parameters` 都会本地拒绝且不发请求。
- 未知任务必须补 `"model":"hy-3d-3.6"`（或 world 的 `"model":"worldlabs-atlas"`），因 state 里没有记录。
- 结果：`SpatialPathDetails` 文本（`Saved 3d to ...`）+ sidecar `<out>.generation.json`（空 prompt）；state 记为 `succeeded` 并带 path。
- `out` 缺省扩展名为 `.bin`，务必显式指定；目标文件或 `<out>.generation.json` 已存在会被 `asset_error` 拒绝（换路径）。
- 若 409 `task_not_ready`：用 `opdomp_status {id:<taskId>, kind:"3d"}` 轮询到 `succeeded` 再重试本调用，**不要**重新提交付费任务。
- 若 404 `artifact_not_found`：错误消息列出可用 artifacts，换 `artifact` 名重试；**不要**重新提交。

---

## 5. 状态/错误速查

| 触发 | 错误码/字段 | retryable | 正确动作 | 证据 |
| --- | --- | --- | --- | --- |
| 新任务缺 `model` 或 `operation` | `invalid_arguments: model and operation are required when submitting a new 3D/world task` | — | 补齐 | MEASURED §6.4；SOURCE `spatial.ts:175-178` |
| `taskId` 混入生成字段/`dryRun` | `invalid_arguments: taskId downloads accept only ...` | — | 去掉多余字段 | MEASURED §6.1；SOURCE `spatial.ts:123-128` |
| 未发布 parameter / 枚举值非法 | `invalid_arguments: model does not publish parameter <x>` / `parameters do not satisfy the selected model's schema` | — | 对照 `opdomp_models model:<id>` | MEASURED §6.3；SOURCE `extras.ts:190-201` |
| 未发布 operation | `invalid_arguments: unsupported operation ...; published operations: ...` | — | 用 enum 或 leading `/` native | SOURCE `extras.ts:186-188` |
| prompt > 1024 | `invalid_arguments: model prompt limit exceeded` | — | 缩短 | SOURCE `extras.ts:202-205` |
| 模型不在 entitled catalog | `model_not_found: model unavailable for <kind> in this workspace` | — | 检查 `opdomp_models` | SOURCE `extras.ts:169-173` |
| `out` 越出 workspace | `invalid_arguments: out: path "..." resolves outside the workspace ...` | — | 放到 workspace 内或用户级设置 `allowOutsideWorkspace` | MEASURED §6.5；SOURCE `context.ts:213-225` |
| `out` 或 sidecar 已存在 | `asset_error: refusing to overwrite an existing file` | — | 换输出路径 | SOURCE `assets.ts:7-17,37-44` |
| 内容下载时任务未完成 | `AmrError code:"task_not_ready" status:409 bodyCode:"task_not_ready"` | false | 轮询同任务到 succeeded 再下载 | SOURCE `extras.ts:467-487` |
| 内容下载 artifact 不存在 | `AmrError code:"artifact_not_found" status:404 bodyCode:"artifact_not_found"`，消息含 available artifacts | false | 换 artifact 名 | SOURCE `extras.ts:483-486` |
| `artifact` 含空白/凭据 | `invalid_arguments`（下载时，dryRun 不检） | — | 用 `opdomp_status.remote.artifacts` 原样名称 | MEASURED §6.6；SOURCE `extras.ts:126-130` |
| 下载 MIME 非 `model/*|application/zip|application/octet-stream` 或 >256MiB | `asset_error: missing, oversized or invalid media` / `asset too large` | false | 缩小面数或换 artifact；不要重提交 | SOURCE `assets.ts:140,143,264-284` |
| 轮询 429/5xx/网络 | `rate_limited` / `api_error` / `network_error` | true | 自动最多连续重试 3 次，退避 ≤10s；超限抛出 | SOURCE `jobs.ts:177-193`；`polling.ts` |
| 轮询超过 `maxPollMs`（默认 30min） | 普通 Error `Polling timed out after <ms>ms for task <id>` | — | 之后用 `opdomp_status` + `taskId` 拉取，不重提交 | SOURCE `jobs.ts:145-153,264` |
| 任务终态 failed/canceled/expired | `Error(\"<status>: <error>\" 或 \"task <id> <status>\")`；state 写终态 | — | 读 `remote.error` code（如 `tier_limit_exceeded`） | SOURCE `jobs.ts:253-261` |
| 取消 | `opdomp_cancel`：`remoteCancelSupported:false`；仅本地 job 取消，远端继续 | — | 远端仍可 poll/拉取；计费不撤回 | SOURCE `jobs.ts:364-391` |
| 未知任务 status 404 | `AMR api_error: request failed (HTTP 404)` | — | 核对 taskId/kind/model | MEASURED §6.7；SOURCE `errors.ts:httpError` |

---

## 6. 本轮实测记录（全部免费/只读）

### 6.1 `opdomp_3d` 带 `taskId` + `dryRun`（拒绝路径）
调用：`opdomp_3d {"surface":"3d","model":"hy-3d-3.6","taskId":"m3d_existing_task","dryRun":true}`
返回（MEASURED，工具错误）：
```
AMR invalid_arguments: taskId downloads accept only surface, taskId, artifact, out and an optional model hint; generation fields and dryRun do not apply
```
结论：在创建 client / 发任何请求之前拒绝。

### 6.2 `hy-3d-3.6` 8K PBR Monolith dryRun
调用 A（260 字符 prompt）：`opdomp_3d {"surface":"3d","model":"hy-3d-3.6","operation":"text_to_model","prompt":"<monolith prompt>","parameters":{"tex_res":"8k","enable_pbr":true,"tex_fmt":"jpeg","seam_less":false,"face_count":2000000,"generate_type":"Normal","result_format":"GLB"},"artifact":"glb","out":"models/dawn-monolith-8k-pbr.glb","dryRun":true}`
返回（MEASURED）：
```json
{"dryRun":true,"model":"hy-3d-3.6","kind":"3d","route":"/3d/tasks","operationMode":"catalog_enum","body":{"model":"hy-3d-3.6","operation":"text_to_model","prompt":"...","parameters":{"tex_res":"8k","enable_pbr":true,"tex_fmt":"jpeg","seam_less":false,"face_count":2000000,"generate_type":"Normal","result_format":"GLB"}},"uploads":[]}
```
调用 B（370 字符 prompt，去 tex_fmt/seam_less，带 face_count/result_format）：同样通过（MEASURED）→ 说明 128 maxLength 标注未实际卡住，1024 才硬卡。
`ls` 检查：`/home/vgpnk/Projects/ytchan/models`、`worlds`、`out/opdomp` 均 No such file or directory（MEASURED）→ dryRun 无目录/文件副作用。

### 6.3 未发布/非法参数拒绝
调用：`opdomp_3d {"surface":"3d","model":"hy-3d-3.6","operation":"text_to_model","prompt":"monolith","parameters":{"tex_res":"16k"},"out":"models/bad-param.glb","dryRun":true}`
返回（MEASURED）：
```
AMR invalid_arguments: parameters do not satisfy the selected model's schema
```

### 6.4 缺 model/operation
调用：`opdomp_3d {"surface":"3d","model":"hy-3d-3.6","prompt":"monolith","dryRun":true}`
返回（MEASURED）：
```
AMR invalid_arguments: model and operation are required when submitting a new 3D/world task
```

### 6.5 输出越界
调用：`opdomp_3d {"surface":"3d","model":"hy-3d-3.6","operation":"text_to_model","prompt":"monolith","out":"/fast/scratch/dawn/tmp/outside.glb","dryRun":true}`
返回（MEASURED）：
```
AMR invalid_arguments: out: path "/fast/scratch/dawn/tmp/outside.glb" resolves outside the workspace "/home/vgpnk/Projects/ytchan"; use a path inside the workspace, or set the user-level opdomp setting allowOutsideWorkspace
```

### 6.6 `artifact` 校验滞后
调用：`opdomp_3d {"surface":"3d","model":"hy-3d-3.6","operation":"text_to_model","prompt":"monolith","artifact":"a b","dryRun":true}`
返回（MEASURED）：通过（body 中不含 artifact）。下载时才由 `requestedArtifact` 拒绝。

### 6.7 `worldlabs-atlas` dryRun 与 native path
- `atlasGenerate` + `parameters:{seed:2001}` + `out:"worlds/dawn-monolith-world.wrl"`：通过，`route:"/worlds/tasks"`，`operationMode:"catalog_enum"`（MEASURED）。
- `atlasTextToImage` + `parameters:{seed:2001}`：通过（MEASURED）。
- `/api/v2/tasks:atlasGenerate`：通过，`operationMode:"native_path"`，body `operation` 保留 leading slash（MEASURED）。

### 6.8 `opdomp_status`
- `{"id":"dawn_probe_nonexistent_task","kind":"3d","remote":false}` → `{"id":"dawn_probe_nonexistent_task","providerTaskId":"dawn_probe_nonexistent_task","kind":"3d","stateEntry":null,"localJob":null,"remote":null}`（MEASURED）。
- 同 id `remote:true` → 工具错误 `AMR api_error: request failed (HTTP 404)`（MEASURED）。

### 6.9 目录/文档探测命令
- `ls -la /home/vgpnk/.omp/plugins/node_modules/opdomp/src/tools/ /.../docs/`（exit 0）。
- 源码读取：`src/tools/spatial.ts`（246 行）、`asset.ts`（158 行）、`status.ts`、`context.ts`、`jobs.ts`、`state.ts`、`settings.ts`、`results.ts`；`src/amr/extras.ts`、`assets.ts`、`transport.ts`、`errors.ts`、`sidecar.ts`、`polling.ts`、`auth.ts`、`types.ts`。
- 文档读取：`docs/USAGE.md:459-623,1040-1057`；`docs/MODELS.md:215-300`。
- 测试佐证（SOURCE）：`test/e2e/assets-spatial.e2e.test.ts`（3D/world 双任务提交→后台 job→artifact 查询→taskId 重下载且 POST 数为 0）；`test/amr/extras.test.ts:584-700`（artifact 名称去重、artifact_not_found/task_not_ready 非重试且重读任务、gltf-binary 保存/text/html 拒绝、`artifact` 非法值本地拒绝）。

---

## 7. 未知与未验证（remaining unknowns）

1. **未做任何付费 spatial 提交**：`hy-3d-3.6`、`tripo-3.0`、`worldlabs-atlas` 的真实运行时长、实际返回的 `artifacts[]` 名称/数量、默认 artifact 是否与文档优先级一致、8K PBR GLB 实际字节数是否触达 256 MiB 上限，均为 UNKNOWN（插件文档自身标注 "documented, not live-verified" / "No 3D or world generation was run"）。
2. **真实 HTTP 错误体**：`task_not_ready`(409)/`artifact_not_found`(404) 的 body 形状（`{error:"..."}` vs `{error:{code}}`）只按 OpenAPI 文档与 mock 测试实现；`errors.ts:errorCode(data.error ?? data.code)` 兼容两种形式，但未对 live AMR 验证。
3. **world 默认输出格式与预览**：`worldlabs-atlas` 的默认 artifact 是 splat 包/zip/glb 未知；插件不提供任何预览/缩略图/last-frame，需下载后自行检查（例如 GLB 可用 gltf 工具查看，world 包需外部 viewer）。
4. **`opdomp_asset` 三条路由**（`GET /assets/{id}`、`/assets/{id}/content`、`/videos/tasks/{id}/last-frame`）均为 documented not live-verified；本轮未调用。
5. **sidecar 缺失空间参数**：见 §3.1，`request.parameters` 对 spatial 任务为空；若生产要求完整可复现 manifest，需在外部台账记录 dryRun body（或评估向插件上游提 issue，但本轮不改代码）。
6. **8K 面数/贴图与 `face_strict_mode`**：上游实际面数容差、8K PBR 对应 `tex_fmt:"jpeg"` vs `webp` 对体积影响未实测。
