# 10 · world-catalog — `worldlabs-atlas` 实况目录与生产调用方案

- 项目：DAWN OF THE PLANET OF THE AGENTS（2001 × Apes；**MONOLITH = 黑色整体式 DualSense 风格“巨石手柄”**）
- 范围：opdomp world 表面（`worldlabs-atlas`）、live `opdomp_models` 详情、全部 6 个 operation、4 个 parameters、`$1/task`、`atlasGenerate` 免费 dryRun、artifact 取回/轮询/状态/下载、预告片用法。
- 规则遵守：全程只读 + `dryRun:true`；未执行任何付费生成（`opdomp_3d` 均带 `dryRun:true`，未调用任何 `opdomp_image/video/audio`；未改仓库文件；只写了本报告）。
- 证据等级：`MEASURED`（工具调用/命令 + 返回或退出码）、`SOURCE`（插件文件:行号或文档 URL）、`INFERENCE`（推断）。

---

## 1. 重大设定更新（最高优先级）— MONOLITH = 巨石手柄

> 来源：Main 的 IRC 通知（本次 recon 期间到达）：片中 MONOLITH 改为一块黑曜石般的黑色整体式游戏手柄/巨石，对称握把、中央触摸板周围发光灯带、自适应扳机；**禁止 Sony/PlayStation 商标文字与 logo**，做原创“巨石手柄”设计，气质一眼联想到 DualSense。`2001 × Apes` 史诗气质不变。

**已更新本报告对应章节并重跑 dryRun**（原“黑色 1:4:9 单石碑”提示词已被取代，见 §3.2 记录）。

### 1.1 推荐付费提示词（商标安全版，已 dryRun 通过）

> 避免在提示词中出现 `Sony` / `PlayStation` / `DualSense` 等商标词，只用几何与光效描述；显式加 `no brand logos or text`。

```
vast ruin of a Silicon Valley data-center cathedral reclaimed by redwood forest, a towering obsidian-black monolithic game controller at the center — an original seamless black slab-pad with symmetric grips, a softly glowing light bar framing the central touchpad, sculpted adaptive triggers, glassy obsidian surface like a monolith, no brand logos or text — golden hour volumetric light, mist, cinematic epic scale
```

- 设计锚点清单（用于场景/美术一致性）：`obsidian-black monolithic slab controller` · `symmetric grips` · `glowing light bar around central touchpad` · `sculpted adaptive triggers` · `no logos / no text` · `1:4:9 monolith silhouette`（保留 2001 黑色巨碑比例与压迫感）· `redwood-encroached Silicon Valley data-center cathedral` · `golden-hour volumetric light + mist`。
- 全片“巨碑”资产合同：任何提到 monolith 的画面/提示词/封面/口播都应替换为“巨石手柄”意象；`1:4:9` 比例可保留为整体轮廓比例，但主体形体是手柄（对称握把 + 中央触摸板 + 发光灯带 + 自适应扳机）。

### 1.2 旧提示词（已废弃，仅留痕）

```
vast ruin of a Silicon Valley data-center cathedral reclaimed by redwood forest, a black 1:4:9 monolith at the center, golden hour volumetric light, mist, cinematic epic scale
```

---

## 2. Live 目录面（MEASURED）

### 2.1 `opdomp_models` 列表与详情

- 调用：`opdomp_models {kind:"world"}` →
  ```json
  [{"id":"worldlabs-atlas","kind":"world_generations","endpoints":["/api/v1/media/worlds/tasks","/api/v1/media/worlds/tasks/{taskId}","/api/v1/media/worlds/tasks/{taskId}/content"],"limits":{"max_file_bytes":31457280,"allowed_mime_types":["image/webp","image/jpeg","image/png"]},"name":"World Labs Atlas"}]
  ```
- 调用：`opdomp_models {model:"worldlabs-atlas"}` →
  ```json
  {
    "model": "worldlabs-atlas",
    "kind": "world_generations",
    "name": "World Labs Atlas",
    "description": "Interactive 3D scene/world generation from text or reference images ($1.00/task).",
    "endpoints": ["/api/v1/media/worlds/tasks", "/api/v1/media/worlds/tasks/{taskId}", "/api/v1/media/worlds/tasks/{taskId}/content"],
    "limits": {"max_file_bytes": 31457280, "allowed_mime_types": ["image/webp","image/jpeg","image/png"]},
    "voices": [],
    "capabilities": {}
  }
  ```
  工具映射（同上返回，tool=`opdomp_3d`）：`model`(required, const `worldlabs-atlas`)、`operation`(required, enum 6 项)、`prompt`(string)、`images`→wire `image_asset_ids`(array)、`parameters`(object)；`parameters.seed`(integer, `minimum:0`)、`parameters.returnDepth`(boolean)、`parameters.contextFrames`(array)、`parameters.targetCameras`(array)。
- 调用：`opdomp_models {model:"worldlabs-atlas", schema:"raw"}` → 返回同上 schema 原文：`parameters.properties.{seed:{type:"integer",minimum:0}, returnDepth:{type:"boolean"}, contextFrames:{type:"array",items:{type:"object",additionalProperties:true}}, targetCameras:{type:"array",items:{type:"object",additionalProperties:true}}}`；`parameters.additionalProperties:true`；顶层 `required:["model","operation"]`；**无 `max_prompt_length`**（limits 只有文件限制）。
- 调用：`opdomp_models {kind:"world", source:"public"}` →
  ```json
  [{"id":"worldlabs-atlas","kind":"world","name":"World Labs Atlas","pricing":{"unit":"per_task","display":"$1 / task","tiers":[]},"voices_count":0,"entitled":true}]
  ```
- 调用：`opdomp_models {model:"worldlabs-atlas", source:"public"}` → 拒绝：`AMR invalid_arguments: public catalog mode does not take model or schema`（SOURCE `docs/USAGE.md:224-233`：`source:"public"` 不能与 `model`/`schema` 合用）。

**价格结论**：`$1.00 / task`（entitled description）≡ 公开价 `$1 / task`（`per_task`, `tiers:[]`）。价格是展示值，非账单（SOURCE `docs/MODELS.md:43-46`）。每次新任务提交按 1 task 计费；同一 `taskId` 的命名 artifact 重下载**不产生新提交**（SOURCE `src/tools/spatial.ts:118-158`、`CONTRACT.md:487-495`）。

### 2.2 6 个 operation（全部 catalog enum）

`atlasGenerate` · `atlasTextToImage` · `atlasChisel` · `images2PosedRGBD` · `posedImages2Splats` · `splats2Mesh`（MEASURED：`opdomp_models` 与 `opdomp_3d` 拒绝消息均列出同一 6 项）。

- 文档事实（SOURCE `docs/MODELS.md:261-266`）：`splats2Mesh` 产出 `.glb` 网格；AMR Media API reference 还接受任意 `/api/v2/tasks:<operation>` 原生路径（经 `operation` 以 `/` 开头、`operationMode:"native_path"` 使用；未 live-verified）。
- 客户端**不按 operation 做条件必填校验**：schema 仅要求 `model` + `operation`；dryRun 证明 `atlasChisel` / `posedImages2Splats` / `splats2Mesh` / `images2PosedRGBD` 仅传 prompt（甚至无 prompt/无 images）都能通过校验（MEASURED，见 §4.4）。各 operation 实际需要的输入语义 AMR schema 未发布 → unknown。

### 2.3 4 个参数（wire 全部在 `parameters` 内，snake/camel 按目录原样）

| 参数 | 类型/约束 | 语义（插件/文档） | 证据 |
| --- | --- | --- | --- |
| `seed` | integer ≥ 0（无最大值） | 传给服务端；世界生成种子（示例 `seed:7`） | MEASURED schema；SOURCE `docs/USAGE.md:535-538` |
| `returnDepth` | boolean | 返回深度产物开关（若服务端支持） | MEASURED schema |
| `contextFrames` | array of object（内部字段完全开放，`additionalProperties:true`） | 上下文帧；对象内部结构未发布 | MEASURED schema；内部字段 unknown |
| `targetCameras` | array of object（同上） | 目标相机；对象内部结构未发布 | MEASURED schema；内部字段 unknown |

- 未发布参数会被免费拒绝：`bogusParam` → `AMR invalid_arguments: model does not publish parameter bogusParam`（MEASURED）。
- `parameters` 只能经 `opdomp_3d.parameters` 传入（spatial 用 `parameters` 不用 `options`，SOURCE `docs/USAGE.md:253-255`）。

---

## 3. DryRun 实测（全部 `dryRun:true`，零上传/零 POST/零写盘/零 job）

命令形式：`opdomp_3d {surface:"world", model:"worldlabs-atlas", operation:"…", prompt:"…", parameters:{…}, out:"…", dryRun:true}`。以下均为工具实际返回 JSON（MEASURED，无花费）。

### 3.1 最终推荐请求（巨石手柄提示词，`atlasGenerate`, seed 1968）

`opdomp_3d` 返回：
```json
{
  "dryRun": true,
  "model": "worldlabs-atlas",
  "kind": "world",
  "route": "/worlds/tasks",
  "operationMode": "catalog_enum",
  "body": {
    "model": "worldlabs-atlas",
    "operation": "atlasGenerate",
    "prompt": "vast ruin of a Silicon Valley data-center cathedral reclaimed by redwood forest, a towering obsidian-black monolithic game controller at the center — an original seamless black slab-pad with symmetric grips, a softly glowing light bar framing the central touchpad, sculpted adaptive triggers, glassy obsidian surface like a monolith, no brand logos or text — golden hour volumetric light, mist, cinematic epic scale",
    "parameters": {"seed": 1968}
  },
  "uploads": []
}
```

同一提示词 `operation:"atlasTextToImage"` + `parameters:{seed:1968}` 也返回同形 body（operation 换为 `atlasTextToImage`，MEASURED）。

### 3.2 旧提示词 dryRun（已被 §1 取代）

`atlasGenerate` + 旧提示词 + `parameters:{seed:1968}` + `out:"out/opdomp/atlas-monolith-cathedral.world"` 返回完全同构 body（prompt 为旧句），`uploads:[]`（MEASURED）。`out` 不出现在 dryRun 返回里，仅在本地做存在性/覆盖预检（SOURCE `src/tools/spatial.ts:179-201`、`src/amr/extras.ts:384-406`）。

### 3.3 其余 dryRun 实测结果

| 调用变体 | 结果（MEASURED） |
| --- | --- |
| `atlasGenerate`, `parameters:{seed:1968, returnDepth:true}` | 通过；body.parameters 含两者 |
| `atlasTextToImage`, `parameters:{seed:0, returnDepth:true}` | 通过（seed 0 合法；returnDepth 对任意 operation 均通过，schema 共享） |
| `atlasGenerate`, `parameters:{seed:1, contextFrames:[{"x":1}], targetCameras:[{"y":2}]}` | 通过；原样进入 body.parameters（内部键不校验） |
| `images2PosedRGBD` + `images:["ma_deadbeef"]` | 通过；`body.image_asset_ids:["ma_deadbeef"]`（已提交 `ma_` id 直通） |
| `images2PosedRGBD` 无 images + prompt "test" | 通过；body 只有 `{model, operation, prompt}`（客户端无条件必填） |
| `atlasChisel` / `posedImages2Splats` / `splats2Mesh` + prompt "test" | 均通过（catalog_enum） |
| `operation:"/api/v2/tasks:atlasGenerate"` + prompt "test" | 通过；`operationMode:"native_path"`，body.operation 为原字符串 |
| `atlasGenerate`, `out:"package.json"` | 通过（ytchan 根目录无 `package.json`，非覆盖） |

### 3.4 免费拒绝（全部 MEASURED，措辞逐字）

| 输入 | 返回错误 |
| --- | --- |
| `parameters:{seed:-1}` | `AMR invalid_arguments: parameters do not satisfy the selected model's schema` |
| `parameters:{seed:1, bogusParam:true}` | `AMR invalid_arguments: model does not publish parameter bogusParam` |
| `parameters:{returnDepth:"yes"}` | `AMR invalid_arguments: parameters do not satisfy the selected model's schema` |
| `parameters:{contextFrames:["not-an-object"]}` | `AMR invalid_arguments: parameters do not satisfy the selected model's schema` |
| `operation:"bogusOperation"` | `AMR invalid_arguments: unsupported operation "bogusOperation"; published operations: atlasGenerate, atlasTextToImage, atlasChisel, images2PosedRGBD, posedImages2Splats, splats2Mesh` |
| `out:"pyproject.toml"`（工作区已存在文件） | `AMR asset_error: refusing to overwrite an existing file` |
| `images:["nonexistent.png"]` | `AMR asset_error: cannot read reference media` |
| `taskId:"fake_task"` + `dryRun:true` + 生成字段 | `AMR invalid_arguments: taskId downloads accept only surface, taskId, artifact, out and an optional model hint; generation fields and dryRun do not apply`（本地即拒，未发远程请求） |

补充（SOURCE）：本地输入图校验依次检查普通文件、魔数嗅探（PNG/JPEG/WebP/GIF/BMP…）、`limits.allowed_mime_types`、`max_file_bytes=30 MiB`；失败文案 `unsupported reference media` / `reference exceeds model file limit`（`src/amr/assets.ts:105-131`、`src/amr/extras.ts:354-366`）。dryRun 中本地图显示为 `$upload:<n>` 并列入 `uploads[]`；付费提交时先 `POST /uploads` → 签名 PUT → commit，再把 `ma_` id 填入 `image_asset_ids`（SOURCE `src/amr/extras.ts:409-435`）。

---

## 4. 任务生命周期、轮询与 artifact 取回

### 4.1 路由与提交

- 3 条路由：`POST /api/v1/media/worlds/tasks`、`GET /api/v1/media/worlds/tasks/{taskId}`、`GET /api/v1/media/worlds/tasks/{taskId}/content`（可带 `?artifact=<name>`）（MEASURED `opdomp_models`；SOURCE `test-fixtures/public-media-openapi.json`：POST 可选 `Idempotency-Key` 头 maxLength 128，202 返回 `{task_id,status}`；content 200 或 302 到签名 URL，query 参数 `artifact` string）。
- 提交是**单次付费 POST**，每次新 `Idempotency-Key`，**永不自动重试/重放**；提交出错会被记住，密钥轮换也不会重发（SOURCE `README.md:206-211`、`src/amr/extras.ts:409-435`）。
- `opdomp_3d` 付费路径（SOURCE `src/tools/spatial.ts:204-238`）：`submitTask` 返回 `{taskId}` → 状态记 `queued` → 若宿主提供 `ctx.startAsyncJob` 返回 `SpatialJobReceiptDetails {jobId, providerTaskId, status:"queued", kind:"world", model}` 并后台轮询；否则内联轮询直到完成返回 `SpatialPathDetails {mediaPath,kind,model,taskId,sidecar,bytes,sha256,mime,note?}`（文本 3 行，无图片预览块）。
- `surface:"world"` 选择 `/worlds/tasks` 路由段、state/status/sidecar kind=`world`（SOURCE `docs/USAGE.md:505`、`src/tools/spatial.ts`）。

### 4.2 轮询行为

- `GET /worlds/tasks/{taskId}` 为免费读（SOURCE `src/amr/extras.ts:438-453`）；校验 `task_id` 一致性，状态映射到 `queued|running|succeeded|failed|canceled|expired|unknown`（未知字符串→`unknown`），错误码经 `errorCode` 抽取。
- 退避（SOURCE `src/amr/polling.ts:1-27`、`src/settings.ts:62-69`）：默认 `pollIntervalMs=2000`，每次 `×2`，封顶 `10 s`（`MAX_POLL_DELAY_MS=10000`）；总超时 `maxPollMs=1800000`（30 min）；单请求超时 `requestTimeoutMs=30000`。
- 瞬态轮询错误（`network_error`/`timeout`/`rate_limited`/5xx，即 `retryable===true`）最多重试 `3` 次（`MAX_POLL_RETRIES=3`），之后视为丢失；auth/tier/配额错误不重试（SOURCE `src/amr/polling.ts:21-27`）。
- 终态 `failed|canceled|expired` 抛错并记录；`succeeded` 后立即下载（SOURCE `src/jobs.ts:196-245`）。
- **无远程取消路由**：3D/world 的 `opdomp_cancel` 仅取消本地 job，`remoteCancelSupported:false`，远端任务继续跑（SOURCE `docs/USAGE.md:574-577,1050`、`README.md:624`）。
- `429 tier_limit_exceeded` 是停止闸（不换 key、不换模型重试、不重投已接受任务；SOURCE `README.md:213-218`）。世界/3D 从未被 opdomp live 生成过，**目录≠权益**，只有一次付费提交能证明（SOURCE `docs/MODELS.md:226-240,300-306`）。

### 4.3 Artifact 名称与格式

- 成功任务含 `artifacts[]`，每项 `{name, content_path}`（documented）；`content_path` 绝不外泄，签名 URL 被剥离；`pollTask` 仅暴露去重后的 `name[]`（SOURCE `src/amr/extras.ts:217-225,438-453`；fixture 测试 `test/amr/extras.test.ts:600-613`）。
- `GET …/content` 不带 query 用服务端默认 artifact；带 `?artifact=<name>` 选择命名产物（SOURCE `src/amr/extras.ts:455-488`、`docs/MODELS.md:267-274`）。**Atlas 的默认 artifact 优先级未在插件文档给出**（Tripo 为 `pbr_model/model/base_model/mesh/splat`，Hy3D 为 `glb/fbx/obj/usdz/stl`；Atlas 缺省 → unknown，建议显式传 `artifact`）。
- 已知格式：仅 `splats2Mesh` → `.glb` 网格（SOURCE `docs/MODELS.md:263`）。`atlasGenerate` 的产物名/格式（splat 文件如 `.spz/.ply`、`returnDepth` 的 depth 图、是否含预览视频/图）**均未发布**，必须在任务 `succeeded` 后用 `opdomp_status.remote.artifacts` 读取真实名称。
- 下载：`GET /worlds/tasks/{id}/content[?artifact=…]`，`Authorization` 只发 AMR 源；遇到 302 手动跟随且丢弃 `Authorization`（SOURCE `src/amr/transport.ts`、`test/amr/extras.test.ts:587-598`）。本地保存：流式临时文件、`Content-Length` 校验、**256 MiB 上限**、SHA-256、原子硬链发布、no-overwrite（含 `<out>.generation.json`）（SOURCE `src/amr/assets.ts:140-143,262-310`、`README.md:266-271`）。
- 内容错误：`409 task_not_ready` / `404 artifact_not_found` 为非重试终结错误；客户端会重读同一任务，把已发布 artifact 名单写进错误消息（`available artifacts: …`），**绝不据此重投新任务**（SOURCE `src/amr/extras.ts:465-487`）。
- `opdomp_status {id, kind:"world", model?}`（read 审批）：返回 `{id,providerTaskId,kind,stateEntry,localJob,remote}`；`remote = {id,status,assetCount,artifacts:string[],error?}`，`assetCount` 取原始 `assets[]` 长度，否则 `artifacts.length`（SOURCE `src/tools/status.ts:36-91`、`docs/USAGE.md:555-572`）。
- `opdomp_asset` 只处理 `ma_` 资产（图/视频 lastFrame），**不处理 world 任务**（world 返回 task id + artifacts 而非 `ma_` asset id）（SOURCE `README.md:158-163`、`src/tools/asset.ts`；INFERENCE：world 任务没有 `ma_` id 可传）。
- 已有任务重下载：`opdomp_3d {surface:"world", taskId:"<id>", artifact:"<name>", out:"<file>", model?:"worldlabs-atlas"}`，仅允许 `surface/taskId/artifact/out/model` 五字段；`out` 缺省固定 `.bin`（须显式给扩展名）；`taskId` 从本地 state 恢复可省 `model`，未知 taskId 必须带 `model`；结果为 write 审批，不新建 task、不扣费（SOURCE `src/tools/spatial.ts:118-158`、`docs/USAGE.md:511-521`）。
- `out` 新任务缺省名：`<outputDir>/world-<epochMs>-<uuid8>.bin`（`outputDir` 缺省 `out/opdomp`）；`outputExtension` 只识别 `parameters.{format,result_format,out_format}`，`worldlabs-atlas` 未发布这些键 → 恒为 `.bin`；建议生产**显式传 `out` + 目标扩展**（SOURCE `src/tools/spatial.ts:53-60,179`、`src/tools/context.ts:228-232`）。

### 4.4 背景/事件产物（Sidecar）

- 任务成功后写 `<out>.generation.json`：`{schema_version:1, kind:"world", role:"world", platform:null, provider:"amr", model:"worldlabs-atlas", request:{prompt, negative_prompt:null, width:null, height:null, duration_seconds:null, seed:…, references:[]}, provider_task_id, output:{name, sha256, bytes, width:null, height:null, duration_seconds:null, postprocess:[]}, synthetic:true, started_at, finished_at, opdomp:{tool:"opdomp_3d", transport:"native", jobId?}}`（SOURCE `src/results.ts:125-205`、`src/amr/sidecar.ts:1-42,94-125`；e2e 断言 `test/e2e/assets-spatial.e2e.test.ts:339-355`）。
- **已知缺陷/风险（SOURCE，非 MEASURED 实跑）**：`opdomp_3d` 调 `jobs.startOrRun` 时未传 `seed`/`request`（`src/tools/spatial.ts:212-228`），而 manifest 取 `params.seed ?? actual.seed` 且 `actual = params.request ?? asset.request ?? {}`（`src/results.ts:151-162`）→ **world/3D sidecar 的 `request.seed` 将为 `null`，`operation` 与 `parameters`（含 `returnDepth`）不会记录**。若下游 provenance 需要 `seed=1968` 与 operation，需在报告/元数据侧手工补记或由上层修复（不在本只读工单范围）。

---

## 5. 预告片中的 world 预览用法（生产方案）

### 5.1 硬事实

- `opdomp_3d` **不生成视频/预览图**：内联结果只有 `Saved world to … / Sidecar / Model|Task|Size` 文本与 `SpatialPathDetails`，无图片预览块（SOURCE `src/tools/spatial.ts:63-86,239-246`）。图片多资产“至多 1 张预览”仅适用于 `opdomp_image`（SOURCE `docs/USAGE.md:310-314`）。
- `opdomp_asset lastFrame` 仅支持 **video** 任务，不支持 world 任务（SOURCE `opdomp_asset` schema / `src/amr/extras.ts:203-215`；README "video last frame"）。
- 本仓库 `media` CLI（`.venv/bin/media`）**没有 3D/world/splat 命令或输入**：`media --help` 列出 `probe plan render verify loudness metadata timeline edit compose generate release opentv upload`；`media generate --help` 只有 `image` 与 `video`；`grep -rn -i "world\|3d\|atlas\|splat" src/` 无匹配（MEASURED，bash exit 0）。`media probe` 是 ffprobe（音/视频流），无法解析 glb/splat（MEASURED `media probe --help`；INFERENCE 对 glb 的失败结论）。
- 仓库 `out/` 当前只有 `dawn/`、`lunar-spellcast/`，无 world 产物（MEASURED `ls -la out/`）。

### 5.2 推荐工作流（含成本）

1. **首选：世界/场景 3D 镜头（$1）**
   - 付费调用（去掉 `dryRun`）：
     ```json
     {"surface":"world","model":"worldlabs-atlas","operation":"atlasGenerate",
      "prompt":"vast ruin of a Silicon Valley data-center cathedral reclaimed by redwood forest, a towering obsidian-black monolithic game controller at the center — an original seamless black slab-pad with symmetric grips, a softly glowing light bar framing the central touchpad, sculpted adaptive triggers, glassy obsidian surface like a monolith, no brand logos or text — golden hour volumetric light, mist, cinematic epic scale",
      "parameters":{"seed":1968,"returnDepth":true},
      "out":"out/dawn/world/atlas-monolith-controller.bin"}
     ```
     （`returnDepth:true` 可选，若服务端返回 depth 产物可用于 2.5D 视差；若不需要可去掉。）
   - 提交后拿到 `providerTaskId`（`SpatialJobReceiptDetails` 或内联 `SpatialPathDetails`）；轮询期间可 `opdomp_status {id:"<taskId>", kind:"world"}` 读取 `remote.status` 与 `remote.artifacts`。
   - 任务 `succeeded` 后：`opdomp_status` 列出 artifact 名 → 用 `opdomp_3d {surface:"world", model:"worldlabs-atlas", taskId:"<taskId>", artifact:"<name>", out:"out/dawn/world/<name>.<ext>"}` 逐个下载（同一 task 免费，无新提交；建议默认产物下载后先 `file`/`xxd` 探测真实格式再定扩展名）。
   - 用外部渲染器（如 Blender 或 splat 渲染器，**不在本仓库工具链内**）把 splat/mesh 渲染成 1080p/4K 序列帧或 MP4 → 把该 MP4 当作普通视频素材交给 `media plan/render/edit` 做时间线。
2. **如要实体网格（+$1）**：`splats2Mesh` 文档称产出 `.glb`（SOURCE `docs/MODELS.md:263`）；但 AMR catalog 未发布“把上一任务 splat 作为输入”的参数/字段（可发布字段只有 `prompt`/`image_asset_ids`/4 个 parameters），跨 operation 串联属于 **unknown/未验证**，需付费实测（$1/task）。
3. **海报/封面/关键帧（另计价）**：world 任务没有预览图，预告片封面与分镜静帧用 `opdomp_image`（如 `gpt-image-2.6-flare` 2K/4K、$0.009–$0.222/张，详见 01/02 lane）生成同提示词/同“巨石手柄”设定的静帧；或 `atlasTextToImage`（$1/task，同 schema），但图像模型更便宜且有 `16:9@2K/4K` profile（SOURCE `docs/MODELS.md:63-67`）。
4. **音频/剪辑**：world 产物无音轨；配乐/口播/SFX 走 audio lane，剪辑走 `media edit/render`。

### 5.3 成本小计（展示价，非账单）

- 1 个 world 主场景：`$1.00`；若加 `splats2Mesh`：再 `$1.00`；同任务多 artifact 下载：`$0`。
- `out` 无覆盖保护：重复提交前需检查目标文件与 `.generation.json` 不存在（dryRun 免费预检会报 `refusing to overwrite an existing file`）。
- 本工单未执行任何付费调用；实际提交前建议先在最终环境跑一遍同参数 `dryRun:true` 复核（免费）。

---

## 6. 证据汇总与未知项

### 6.1 命令 / 工具调用清单

- Tool `opdomp_models {kind:"world"}`、`{model:"worldlabs-atlas"}`、`{model:"worldlabs-atlas", schema:"raw"}`、`{kind:"world", source:"public"}`（均成功；后者返回 `$1 / task`, `entitled:true`）；`{model:"worldlabs-atlas", source:"public"}`（拒绝）。
- Tool `opdomp_3d` `dryRun:true` 共 17 次：旧/新提示词 `atlasGenerate`、`atlasTextToImage`、`atlasChisel`、`images2PosedRGBD`（有/无 `ma_` id）、`posedImages2Splats`、`splats2Mesh`、`returnDepth`、`contextFrames`/`targetCameras`、native path、越权/非法参数/覆写/缺图/taskId 组合（见 §3.3–3.4）。零上传、零 POST、零文件写入。
- Bash（read-only，均 exit 0，除 `ls` 缺 `package.json` 打印 `ls: cannot access 'package.json'`；无异常）：
  - `ls -la /home/vgpnk/.omp/plugins/node_modules/opdomp/{,src/,docs/}`；读 `README.md`、`docs/{MODELS,USAGE,SURFACES,CATALOG,WEB-SURFACE-MAPPING}.md`、`CONTRACT.md`、`src/tools/{spatial,status,context}.ts`、`src/amr/{extras,assets,sidecar,polling}.ts`、`src/{jobs,results,settings}.ts`、`src/tools/spatial.ts`、`test/amr/extras.test.ts`、`test/e2e/assets-spatial.e2e.test.ts`。
  - `jq '.paths… worlds…' test-fixtures/public-media-openapi.json`；`jq '.models[] | select(…worldlabs-atlas)' test-fixtures/public-media-catalog.json`。
  - `cd /home/vgpnk/Projects/ytchan && .venv/bin/media --help`、`.venv/bin/media generate --help`（exit 0）；`grep -rn -i "world\|3d\|atlas\|splat" src/`（仅 `opentv.py` stage3d，与生成无关）；`ls -la` 根目录/`out/`。

### 6.2 关键 SOURCE 定位

- `docs/MODELS.md:226-274`（3D/world 行、6 operations、4 parameters、`splats2Mesh`→`.glb`、artifact 选择、`task_not_ready`/`artifact_not_found`、`artifacts[].content_path`）。
- `docs/USAGE.md:498-548`（`opdomp_3d` 参数表、world 示例 `out:"worlds/courtyard.bin"`、existing-task 下载字段限制）；`docs/USAGE.md:555-586`（`opdomp_status`/`opdomp_cancel`）。
- `src/tools/spatial.ts:53-86`（默认扩展 `.bin`、无预览文本结果）、`:118-158`（taskId 重下载）、`:179-238`（dryRun/付费/async job）。
- `src/amr/extras.ts:178-215`（operation enum/native path、parameters 发布检查、body 组装）、`:217-225`（artifact 名提取）、`:384-406`（validateTask）、`:409-435`（submit）、`:438-453`（poll）、`:455-488`（download + 409/404 映射）。
- `src/jobs.ts:130-273`（轮询退避/重试/下载/sidecar/manifest）、`:274-370`（async 或内联）。
- `src/amr/polling.ts`、`src/settings.ts:62-69`（退避/超时默认值）；`src/amr/assets.ts:105-131,140-143,262-310`（引用校验、256 MiB 上限、原子保存）。
- `src/tools/status.ts:36-91`（spatial 状态与 artifacts 名单）；`src/results.ts:125-205`（sidecar manifest）；`src/amr/sidecar.ts:1-125`。
- `CONTRACT.md:208-246,474-495,524-541`；`docs/WEB-SURFACE-MAPPING.md:47,74,124,146-148,173`（web 页面 `/api/v1/media/3d/worlds` 404，原生为 `/api/v1/media/worlds/tasks`；web 详情页 `https://router.open-design.ai/models/worldlabs-atlas/`）。

### 6.3 剩余未知（需付费实测或外部文档）

1. **权益与实际可跑性**：3D/world 从未被 opdomp live 运行（MODELS.md §4）；catalog 显示 `entitled:true` 但不保证提交成功；可能出现 `tier_limit_exceeded`。
2. **`atlasGenerate` 实际产物名单/格式**：splat 格式、是否附带预览图/视频/depth、默认 artifact 优先级、任务响应是否含 `assets[]`；只能 Task `succeeded` 后由 `opdomp_status.remote.artifacts` 观察。
3. **operation 语义与串联**：`images2PosedRGBD` / `posedImages2Splats` / `splats2Mesh` 的输入契约（是否需要上一任务产物、如何引用）在 AMR schema 中未发布；`contextFrames`/`targetCameras` 对象内部字段未发布（需 Atlas 官方文档）。
4. **native path** `/api/v2/tasks:<operation>` 仅客户端接受、未 live 验证。
5. **任务 ID 前缀**：e2e mock 使用 `mwd_…`，真实前缀未观察。
6. **world/3D sidecar 缺 `seed`/`operation`/`parameters`**（SOURCE 推断，非实跑）；若下游严格追溯需补丁或外部记录。
7. **`splats2Mesh` → `.glb`** 为文档声明，非实测。
8. **prompt 长度无上限**（schema/limits 未发布 `max_prompt_length`），过长提示词的服务端行为未知。
9. **256 MiB 下载上限**：若 world 产物（高面数 glb/高分辨率 splat）超过上限会被本地拒绝，实际文件大小未知。
