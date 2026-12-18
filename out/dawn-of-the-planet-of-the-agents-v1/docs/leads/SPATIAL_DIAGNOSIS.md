# Wave 3 · Spatial lane — 3D/world 失败诊断与安全恢复

日期：2026-12-18T01:00Z（本地 2026-12-17 22:00 -03）｜只读：仓库未修改；本 lane 未做任何付费提交
证据标签：**MEASURED**（本 lane 实跑/实读输出）｜**SOURCE**（源码/转录行号）｜**INFERENCE**（推断）

## 0. 结论（直接回答）

1. **hy-3d 首次 `HTTP 400 [invalid_request]`**（本地 21:46:54 提交 → 21:46:57 返回）：POST 被服务端在验收阶段拒绝，**没有创建任务**（MEASURED 错误串；无 task_id/无 state 条目；INFERENCE：400 不产生任务）。首轮 `parameters` 多带了 `polygon_type:"triangle"`（schema 描述 `retopology operation only`）、`seam_less:true`、显式 `generate_type:"Normal"`；插件本地 schema 只校验已发布 key/枚举，不校验 operation 专属约束，因此 dryRun 不会拦截；**最可疑是 `polygon_type`**（INFERENCE）。
2. **hy-3d 重试 `AMR api_error: invalid task or asset id`**（本地 21:47:26 提交 → 21:47:34 返回，耗时 8.58 s）：**是 `identifier(accepted.task_id, key)` 抛出的**（`src/amr/extras.ts:426-427` → `src/amr/client.ts:19-23`）。该错误**无 HTTP 状态码、无 bodyCode**，与 `identifier()` 的 `new AmrError("api_error", "invalid task or asset id")` 完全一致；另一处 `requestedId()`（`extras.ts:113-116`）给的是 `AMR invalid_arguments: ...`，不是 `api_error`。在无 `images` 的 text_to_model 路径中，`prepareTask` 后 uploads 循环为空，`identifier()` 唯一可达调用点就是 `extras.ts:427` 对 `accepted.task_id` 的校验。`accepted` 来自 `api.json(..., submit=true)`，只有 `response.ok`（2xx）且 JSON 解析成功才会返回（`transport.ts:114-117`）。
   → **极可能已创建一个付费 3D 任务（$0.80），并可能已计费/正在运行**；但 provider 返回的 `task_id` 缺失/非字符串/不符合 `^[a-zA-Z0-9_-]{1,180}$`/含 key，被 `identifier()` 丢弃。因异常发生在 `spatial.ts:209` 之前，`spatial.ts:210` 的 `runtime.state.record()` 从未执行 → **task_id 未落盘、未进 state、未出现在转录或日志中，无法用 `opdomp_status` 查询**（INFERENCE 高置信；无法 100% 排除 2xx 返回异常 envelope 而未建任务）。
3. **worldlabs-atlas `atlasGenerate` 两次 `HTTP 502`**（本地 21:46:57、21:47:34 各一次）：`failure()` 未解析到 JSON error code → `httpError(502, undefined, true)` → `AMR api_error: submission failed (HTTP 502)`（SOURCE `transport.ts:92-101`、`errors.ts:43-58`）。`submit=true` 时 `retryable=false`，插件不自动重放；两次都是手工并发/重试。**无 task_id、无 state 条目**；502 网关错误通常意味着上游未创建任务（INFERENCE 中置信），但没有可轮询的 id，也不能完全证明未计费。建议暂不再付 $1 重试。
4. **时间更正**：失败发生在本地 **21:46:54–21:47:34**（UTC 00:46:54–00:47:34Z），不是 21:50–21:55。转录/状态中**没有** hy-3d 或 world 的 providerTaskId；主 agent 在 21:47:04 用 `opdomp_status {"id":"monolith-controller","kind":"3d"}` 查询得到 HTTP 404——那不是真实 task id。
5. **新进展（调查期间主 agent 已执行）**：本地 21:59:16（00:59:16Z）主 agent 用 `tripo-3.0 text_to_model`（`parameters:{pbr:true,texture:true,out_format:"glb",face_limit:100000}`，out `out/dawn-of-the-planet-of-the-agents/assets/3d/monolith-controller-tripo.glb`）付费提交**成功**，返回 providerTaskId `98f8cfc9-5981-42d1-8718-606214e33ba3`（裸 UUID，匹配 identifier 正则），21:59:23 写入 state queued。本 lane 用该真实 id 调 `opdomp_status {id, kind:"3d"}`（免费只读，MEASURED @~01:00Z）→ `remote.status:"running"`, `assetCount:1`, `artifacts:["generated_image"]`。这证明 `/3d/tasks` 路由与 identifier 正则对 tripo 正常，hy-3d 的 `invalid task or asset id` 是该次响应特有的问题（模型/响应形状差异，INFERENCE）。

## 1. 精确时间线与证据

主转录：`/home/vgpnk/.omp/agent/sessions/-Projects-ytchan/2026-12-18T00-16-57-860Z_01a28682-5404-774f-a1eb-9fd7e9eda1aa.jsonl`（UTC 时间戳；本地 = UTC-3）。

| 本地时间 | 事件 | 返回/证据 |
| --- | --- | --- |
| 21:46:54.610 | `opdomp_3d` hy-3d-3.6 text_to_model #1：`parameters:{face_count:500000, tex_res:"4k", tex_fmt:"png", enable_pbr:true, generate_type:"Normal", result_format:"GLB", seam_less:true, polygon_type:"triangle"}`, out `.../assets/3d/monolith-controller.glb` | 转录 L273（MEASURED） |
| 21:46:54.611 | `opdomp_3d` worldlabs-atlas atlasGenerate #1：`parameters:{seed:1968, returnDepth:false}`, out `.../assets/world/atlas-datacenter-valley.bin` | 转录 L273（MEASURED） |
| 21:46:54.619 | `out/.../assets/3d` 与 `assets/world` 目录被 `prepareOutput` 创建（均空，无 sidecar/产物） | `stat`（MEASURED） |
| 21:46:57.573 | hy-3d #1 结果 `AMR api_error: submission failed (HTTP 400) [invalid_request]` | 转录 L276（MEASURED） |
| 21:46:57.574 | world #1 结果 `AMR api_error: submission failed (HTTP 502)` | 转录 L277（MEASURED） |
| 21:47:04.955 | 主 agent `opdomp_status {id:"monolith-controller", kind:"3d"}` → `AMR api_error: request failed (HTTP 404)`（猜的标签，不是 task id） | 转录 L279/L282（MEASURED） |
| 21:47:26.078 | hy-3d #2：`parameters:{face_count:2000000, tex_res:"8k", enable_pbr:true, tex_fmt:"png", result_format:"GLB"}`, prompt 为 200 字符版本；world #2 同 prompt，`parameters:{seed:1968}` | 转录 L289（MEASURED） |
| 21:47:34.659 | hy-3d #2 结果 `AMR api_error: invalid task or asset id`（无 HTTP 码/无 `[...]`） | 转录 L292（MEASURED） |
| 21:47:34.660 | world #2 结果 `AMR api_error: submission failed (HTTP 502)` | 转录 L293（MEASURED） |
| 21:59:16.460 | 主 agent tripo-3.0 text_to_model 付费提交（prompt `obsidian monolith controller, symmetric grips, glowing light bar around touchpad, adaptive triggers, brushed titanium, crimson optical eye, matte black monolithic slab`，同参数） | 转录 L508（MEASURED） |
| 21:59:23.656 | state 条目 `io.opdomp.media.state`：`{providerTaskId:"98f8cfc9-5981-42d1-8718-606214e33ba3", kind:"3d", model:"tripo-3.0", status:"queued"}` | 转录 L511（MEASURED） |
| 22:00Z 左右 | `opdomp_status {id:"98f8cfc9-5981-42d1-8718-606214e33ba3", kind:"3d"}` → `remote:{status:"running", assetCount:1, artifacts:["generated_image"]}` | 本 lane 调用（MEASURED） |

**State 审计（MEASURED）**：扫描主转录所有 `custom/io.opdomp.media.state` 条目——失败时刻之后、tripo 提交之前，3D/world 条目为 0；截至 22:00Z 仅有 1 条 3D 条目（上面的 tripo-3.0）。日志 `~/.omp/logs/omp.2026-12-17.*.log` 与主转录 `local/*.log` 中没有 hy-3d/world 的 provider task id 或响应 body；插件在 `identifier()` 抛错时直接丢弃 `accepted` 响应体，无任何落盘记录。

## 2. 代码级定位

- `src/amr/extras.ts:409-434` `submitTask()`：`prepareOutput`（416-419）→ `prepareTask`（420）→ uploads（421-424，空）→ **`const accepted = await api.json(key, prepared.route, signal, prepared.body, true)`**（426）→ **`return { taskId: identifier(accepted.task_id, key) }`**（427）。
- `src/amr/client.ts:19-24` `identifier()`：`typeof value !== "string" || !/^[a-zA-Z0-9_-]{1,180}$/.test(value) || value.includes(key)` → `throw new AmrError("api_error", "invalid task or asset id")`（无 status/bodyCode → 消息无 `(HTTP …)`/`[…]`）。
- `src/amr/extras.ts:112-117` `requestedId()`：同一文案但走 `invalid()` → `AMR invalid_arguments: ...`，**可排除**（观测为 `api_error`）。
- `src/amr/transport.ts:104-118`：`api.json` 仅 `!response.ok` 走 `failure()`；2xx 走 `readJson`。`failure()`（92-101）解析 error code 后 `httpError(status, code, submit)`。
- `src/tools/spatial.ts:207-210`：`const { taskId } = await extras.submitTask(...)` 成功后才 `runtime.state.record(...)`；因此 #2 异常时无 state、无 jobId、无 sidecar、无轮询。
- `src/amr/errors.ts:14,43-58`：`AmrError` 消息拼装与 `httpError`；`submit=true` 时 `retryable=false`（57-58），重试只可能来自调用方。
- OpenAPI fixture `test-fixtures/public-media-openapi.json`：`POST /api/v1/media/3d/tasks`、`/worlds/tasks` 响应 202 `{task_id:string, status:string}`，**没有任务列表/usage 路由**（只有 `GET .../tasks/{taskId}` 与 `/content`）。故无法用插件枚举未知任务。
- `docs/MODELS.md:226-276`、`docs/USAGE.md:498-548`：3D/world 路由为 `documented, not live-verified`；`out` 不发送给 AMR；`task_not_ready`/`artifact_not_found` 绝不重提交；同 taskId 命名 artifact 重下载免费。

## 3. 安全恢复方案（本 lane 未做任何付费 submit）

### 3.1 首选：等待/复用主 agent 已提交的 tripo-3.0 任务（已付费，$0.30）
- 已在运行：`providerTaskId = 98f8cfc9-5981-42d1-8718-606214e33ba3`（kind `3d`, model `tripo-3.0`）。
- 轮询（免费）：`opdomp_status {"id":"98f8cfc9-5981-42d1-8718-606214e33ba3","kind":"3d"}`。当前 `artifacts:["generated_image"]` 可能是预览/中间产物，待 `succeeded` 后按实际 `remote.artifacts` 列表下载；默认 artifact 优先级（docs）`pbr_model > model > base_model > mesh > splat`。
- 下载（免费，同 taskId，不重新提交）：`opdomp_3d {"surface":"3d","taskId":"98f8cfc9-5981-42d1-8718-606214e33ba3","artifact":"<remote.artifacts 中的名称>","out":"out/dawn-of-the-planet-of-the-agents/assets/3d/monolith-controller-tripo-<artifact>.glb"}`（`model` 可省，主 session state 有记录；跨 session 仍建议带 `"model":"tripo-3.0"`）。
- 如果 `out` 与已有文件/sidecar 冲突，换新文件名。

### 3.2 不推荐立即重提 hy-3d-3.6（$0.80，可能重复计费）
- 若 AMR 控制台/workspace usage 能看到本地 21:47:26–21:47:34 创建的 3D 任务，**不要重提交**；用 `opdomp_3d {surface:"3d", taskId:"<id>", model:"hy-3d-3.6", artifact:"glb", out:"out/.../assets/3d/monolith-controller-hy3d.glb"}` 免费拉取（`out` 给新路径，避免覆盖 tripo 产物）。
- 若必须重跑 hy-3d，用去掉 `polygon_type`/`seam_less`/显式 `generate_type` 的更简参数（本 lane 已 `dryRun:true` 验证，MEASURED @01:00Z，返回 `route:"/3d/tasks", operationMode:"catalog_enum", uploads:[]`，无文件/状态副作用）：
  ```json
  {"surface":"3d","model":"hy-3d-3.6","operation":"text_to_model",
   "prompt":"monolithic obsidian-black game controller fused with a 1:4:9 slab, symmetric grips, glowing light bar framing a central touchpad, adaptive triggers, micro-etched golden circuit lattice, cinematic, PBR",
   "parameters":{"face_count":500000,"tex_res":"4k","enable_pbr":true,"tex_fmt":"jpeg","result_format":"GLB"},
   "out":"out/dawn-of-the-planet-of-the-agents/assets/3d/monolith-controller.glb"}
  ```
  拒绝 `polygon_type`/`seam_less` 的理由：首轮 400 的额外字段里只有 `polygon_type` 明确标注 retopology-only（INFERENCE）；`jpeg` + 4k/500k 面降低 8K PNG GLB 超过 256 MiB 下载上限的风险（SOURCE `assets.ts` MAX_BYTES=256MiB）。**注意**：重提可能再次触发 `identifier()` 丢弃 task_id（若 hy-3d 响应 task_id 形状异常是模型特有），且可能与未知的 #2 任务重复计费；先等 tripo 结果或确认用量后再决定。

### 3.3 world（worldlabs-atlas，$1.00）：暂缓，勿连续重试
- 两次 502 都是网关/上游失败且无 task_id/state；再试每次风险 $1.00。建议先向主 agent/用户确认仍在预算内并等一段时间。
- 若确需重试，用已 dryRun 通过的精确调用（原 prompt/seed/out 路径仍不存在，`assets/world` 为空目录）：
  ```json
  {"surface":"world","model":"worldlabs-atlas","operation":"atlasGenerate",
   "prompt":"A vast ruined Silicon Valley data-center cathedral reclaimed by redwood forest: a flooded central aisle of black mirrored concrete, giant redwood trunks growing through collapsed server halls, hanging cables and ferns, and a colossal obsidian-black monolithic game controller standing upright at the vanishing point, its central touchpad framed by a thin glowing cyan light strip. Golden dawn god rays through mist, volumetric light, symmetrical one-point perspective, epic awe and dread, cinematic 70mm, photorealistic. No text, no logos, no brand marks.",
   "parameters":{"seed":1968},
   "out":"out/dawn-of-the-planet-of-the-agents/assets/world/atlas-datacenter-valley.bin"}
  ```
  若成功必须立即记下 `providerTaskId`（回执 JSON）；若再 502 立即停止并检查 workspace usage。502 不代表确定未扣费（INFERENCE），但当前无可查 id。

## 4. 本 lane 执行记录（全部免费/只读，MEASURED）

1. `opdomp_3d` dryRun tripo-3.0：prompt `monolithic obsidian-black game controller fused with a 1:4:9 slab, ...`，`parameters:{pbr:true,texture:true,out_format:"glb",face_limit:100000}`，`out:"out/.../assets/3d/monolith-controller-tripo.glb"`, `dryRun:true` → 通过，返回 route `/3d/tasks`、catalog_enum、uploads `[]`。
2. `opdomp_3d` dryRun hy-3d-3.6（§3.2 精简参数）→ 通过，同上。
3. `opdomp_status {"id":"98f8cfc9-5981-42d1-8718-606214e33ba3","kind":"3d"}` → `remote.status:"running"`, `assetCount:1`, `artifacts:["generated_image"]`（免费 GET）。
4. 只读审计：主转录/子转录 state 条目、目录为空、源码行号、OpenAPI 路径（无列任务/usage 路由）。未编辑仓库，未写 `/tmp`，未读密钥，未调用任何付费生成。
