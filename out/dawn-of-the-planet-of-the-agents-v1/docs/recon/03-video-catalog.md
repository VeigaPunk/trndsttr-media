# 03 Video Catalog — LIVE 视频模型矩阵（DAWN OF THE PLANET OF THE AGENTS）

> 侦察时间：2026-12-17（本地）/ public catalog `generated_at: 2026-12-18T00:27:30.243Z`
> 范围：trndsttr-media checkout `/home/vgpnk/Projects/ytchan`；opdomp 插件 `/home/vgpnk/.omp/plugins/node_modules/opdomp/`
> 纪律：**仅 read-only 侦察**。全部 opdomp 调用均为 `opdomp_models` / `opdomp_video dryRun:true`；未做任何付费生成；未改 repo；写入仅本报告与 `/fast/scratch/dawn/tmp/{pubcat.json,pubopenapi.json,llms.txt}`。
> 证据分级：**MEASURED**（实际工具/命令调用与返回值，bash 附 exit code；opdomp 工具返回 JSON 文本无 shell exit code）、**SOURCE**（file:line 或 URL）、**INFERENCE**（明确推断）。
> 设定更新已纳入：片中 MONOLITH 已改为 **DualSense 手柄意象的原创“黑曜石巨石游戏手柄”**（对称握把、中央触摸板周围发光灯带、自适应扳机；避免 Sony/PlayStation 文字与 logo），见文末制作策略章节。**本报告为更新后版本。**

---

## 0. 结论速览

1. **Live entitled 视频模型 = 9 个**（`opdomp_models kind=video`，MEASURED）：`doubao-seedance-2-5-260628`、`doubao-seedance-2-5-flash-261115`、`happywan`、`happywan-prime`、`kling-4.5-preview`、`magi-2`、`wan-2.7`、`wan3.0-video`、`wan3.0-video-prime`。
2. **文档漂移严重**：`docs/MODELS.md` 仍写 “22 entitled / 5 video”（`SOURCE: docs/MODELS.md:6,129`），缺少 4 个 live 模型（`happywan-prime`、`kling-4.5-preview`、`wan3.0-video`、`wan3.0-video-prime`）；`docs/GENERATION.md` 仍写 `happywan` 2–30s / `magi-2` 4–5s（`SOURCE: docs/GENERATION.md:45-52`）。但 `docs/CATALOG.md:55-60` 的 2026-12-17 实测已记录 26 entitled rows / 9 video（与本次 live 一致）。Public catalog 共 **28** 行 / **10** video（多出 `happywan-lite`，`entitled:false`），MEASURED。
3. **entitled schema 与 public schema 存在时长漂移**：`happywan`、`magi-2`、`wan3.0-video` 在 public catalog 允许更长时长（分别到 45s/-1、30s、30s/-1），但 `opdomp_video dryRun` 走 entitled schema，实测 11s/20s 被拒 `unsupported model option`。生产必须以 entitled schema（本报告主干）为准，并在付费前做边界 dryRun。
4. **真正能合法做 1080p 16:9 20s 单条**的模型只有 4 个：`doubao-seedance-2-5-260628`（≈$11.37）、`happywan-prime`（$5.60）、`kling-4.5-preview`（$4.396）、`wan3.0-video-prime`（$5.60）。`doubao-seedance-2-5-flash-261115` 无 1080p；`happywan`、`magi-2`、`wan3.0-video` 上限 10s；`wan-2.7` 上限 15s。
5. **30–45s 1080p hero shot**：`kling-4.5-preview`（3–45s，1080p 默认，$0.2198/s，无原生音频、仅首尾帧）与 `happywan-prime`（2–45s + `-1`，1080p，$0.28/s，原生音频 + 5 图/1 视频/1 音频引用）是仅有的两个可到 45s 的 1080p 模型；`doubao-seedance-2-5-260628` 封顶 30s 但有原生音频 + omni 参考（video/audio refs）与最高质量定位。
6. **原生音频**：7/9 模型发布 `generate_audio`（Seedance 2.5 & Flash、HappyWan、HappyWan Prime、Magi-2 强制 true、Wan 3.0、Wan 3.0 Prime）；`kling-4.5-preview` 与 `wan-2.7` 不发布（传 `generateAudio` 实测拒绝）。
7. **工具契约坑**：`videoReferences` / `audioReferences` 接受 `string[]`（本地路径或 `ma_` id）；传 `{file: ...}` 对象会报 `AMR asset_error: cannot read reference media`。图片 `references` 用 `{file, role}` 对象（MEASURED）。

---

## 1. 目录层实测与漂移

### 1.1 调用与输出
- `opdomp_models {"kind":"video"}`（默认 `source:"entitled"`）→ 返回 9 个 video 行：上述 9 个 id，均 endpoints `/api/v1/media/videos/tasks`、`/tasks/{taskId}`、`/tasks/{taskId}/content`。**MEASURED**
- `opdomp_models {"kind":"video","source":"public"}` → 返回 10 个 video 行（9 个 `entitled:true` + `happywan-lite` `entitled:false`，后者 `$0.002/s`、480p only、duration `[5]`、ratios 16:9/9:16/1:1、images max 1、generate_audio/watermark bool）。**MEASURED**
- 公开 catalog 直接拉取（无认证）：
  - `curl -sS https://amr-api.open-design.ai/api/v1/public/media/catalog -o pubcat.json` → exit 0，228,266 bytes；`jq '{total:(.models|length), by_kind:...}'` → total **28**：image 11、video **10**、audio_speech 2、audio_music 1、audio_sound_effects 1、3d 2、world 1；`catalog_version cde830e0af8641ac9689fb264ebcfb867ee81a3f9f48f1546f8e0afc62ad0ddb`。**MEASURED**
  - `curl -sS https://amr-api.open-design.ai/api/v1/public/media/openapi.json -o pubopenapi.json` → exit 0，21,988 bytes。**MEASURED**
  - `llms.txt` 仅 3 行链接，无额外价格/参数事实。**MEASURED**

### 1.2 文档 vs live 漂移表

| 项 | 旧文档 | LIVE（MEASURED） | 判定 |
|---|---|---|---|
| Entitled video 数 | 5（`docs/MODELS.md:129`） | **9** | 新增 4 个：`happywan-prime`、`kling-4.5-preview`、`wan3.0-video`、`wan3.0-video-prime` |
| Public video 数 | 6（`docs/MODELS.md:282`） | **10**（9 entitled + `happywan-lite`） | 新增 4 个 |
| `happywan` 时长 | 2–30s + `-1`（`docs/MODELS.md:141`）；`GENERATION.md:51` 写 2–30s | entitled schema/caps **2–10s**（无 `-1`）；public schema 2–45s + `-1` | **三层不一致**；dryRun 走 entitled：11s/20s 拒 `unsupported model option` |
| `happywan` 引用上限 | 总 5：images≤5 / videos≤1 / audios≤1（`docs/MODELS.md:141`） | entitled：images **50** / videos **10** / audios **10** / total **70** | 旧文档数值现在对应 `happywan-prime` 的 5/1/1 total 5 |
| `magi-2` 时长 | 4 或 5s（`docs/MODELS.md:142`）；`GENERATION.md:50` 4–5s | entitled **4–10s**；public 4–30s；`llm_description` 仍写 4–5s | entitled 实测 10s 接受、11s 拒；public 漂移 |
| `magi-2` 价格 | `$0.048–$0.052/s`（`docs/MODELS.md:142`） | 公开/entitled 均 `$0.08/s` | 涨价/文档过期 |
| `wan3.0-video` 时长 | 无文档 | entitled **2–10s**；public 2–30s + `-1` | 层间漂移；entitled 11s 拒 |
| `wan3.0-video-prime` 时长 | 无文档 | entitled `-1` + **2–30s**；public 同 | 一致 |
| `happywan-prime` 时长 | 无文档 | entitled `-1` + **2–45s**（schema default `-1`，capabilities default 5）；public 同 | 一致 |
| `kling-4.5-preview` | 无文档 | 3–45s，1080p/480p，仅首尾帧，无音频 | 新增 |
| 视频 `output_format` / `return_last_frame` | public OpenAPI 全局 route 有 `output_format: mp4|mov`、`return_last_frame: bool` | 无模型 schema 发布；dryRun `options` 分别拒 `model does not publish output_format` / `return_last_frame` | 不能通过 `opdomp_video` 传；抽末帧用 `opdomp_asset lastFrame` |
| 视频 `seed` | 文档称视频无 seed | dryRun 传 `seed:123` 拒 `model does not publish seed` | 一致 |

---

## 2. 完整 LIVE Video 模型矩阵（entitled schema 为准）

### 2.1 尺寸、时长、分辨率、比例（MEASURED: `opdomp_models model=<id>` + 边界 dryRun）

| id | 显示名 | 最大时长 | durations 合法枚举（exact） | 默认 duration | resolutions 合法枚举 | 默认 res | ratios 合法枚举 | 默认 ratio |
|---|---|---|---|---|---|---|---|---|
| `doubao-seedance-2-5-260628` | Seedance 2.5 | 30s | `[4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30]`（schema 顺序首项 5） | 5（schema）/ 5 caps | `[480p,720p,1080p]` | 720p（caps；schema 无默认） | `[16:9,4:3,1:1,3:4,9:16,21:9,adaptive]` | 16:9（caps） |
| `doubao-seedance-2-5-flash-261115` | Seedance 2.5 Flash | 30s | 同上（4–30） | 5 | `[480p,720p]`（**无 1080p**） | 720p（caps） | 同上（7 项） | 16:9（caps） |
| `happywan` | HappyWan | **10s**（entitled） | `[2,3,4,5,6,7,8,9,10]`（schema 顺序首项 5） | 5 | `[480p,720p,1080p]` | 480p（caps） | `[adaptive,21:9,16:9,4:3,1:1,3:4,9:16]` | adaptive（caps） |
| `happywan-prime` | HappyWan Prime | **45s** | `[-1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35,36,37,38,39,40,41,42,43,44,45]`（schema 首项 5） | schema `-1`；caps `5` | `[480p,720p,1080p]` | 480p（caps） | `[adaptive,21:9,16:9,4:3,1:1,3:4,9:16]` | adaptive（caps） |
| `kling-4.5-preview` | Kling 4.5 Preview | **45s** | `[3,4,5,...,45]`（43 项，3–45 连续） | 10（schema+caps） | `[1080p,480p]` | **1080p**（schema+caps） | `[16:9,9:16,1:1,21:9,4:3,3:4,adaptive]` | 16:9（caps） |
| `magi-2` | Magi-2 | **10s**（entitled） | `[4,5,6,7,8,9,10]`（schema 首项 5） | 5 | `[1080p]` 仅此一档 | 1080p | `[16:9,4:3,1:1,3:4,9:16,21:9]`（无 adaptive） | 16:9（caps） |
| `wan-2.7` | Wan 2.7 | **15s** | `[2,3,4,5,6,7,8,9,10,11,12,13,14,15]`（schema 首项 5） | 5 | `[720p,1080p]` | 720p（caps） | `[16:9,9:16,1:1,4:3,3:4,adaptive]`（无 21:9） | 16:9（caps） |
| `wan3.0-video` | Wan 3.0 | **10s**（entitled） | `[2,3,4,5,6,7,8,9,10]`（schema 首项 5） | 5 | `[480p,720p,1080p]` | 480p（caps） | `[adaptive,21:9,16:9,4:3,1:1,3:4,9:16]` | adaptive（caps） |
| `wan3.0-video-prime` | Wan 3.0 Prime | **30s** | `[-1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30]`（schema 首项 5） | schema `-1`；caps `5` | `[480p,720p,1080p]` | 480p（caps） | `[adaptive,21:9,16:9,4:3,1:1,3:4,9:16]` | adaptive（caps） |

边界 dryRun 实测（MEASURED）：
- Seedance 2.5：30s 接受；3s 拒 `AMR invalid_arguments: unsupported model option`。
- Flash：720p 30s 接受；4s 480p 接受；1080p 拒 `unsupported model option`。
- happywan：2s / 10s 接受；11s / 20s 拒 `unsupported model option`。
- happywan-prime：20s / `-1` 接受；46s 拒 `unsupported model option`。
- kling：3s 480p 接受；45s 1080p 接受；2s / 46s 拒 `unsupported model option`。
- magi-2：4s / 10s 接受；11s / 20s 拒 `unsupported model option`。
- wan-2.7：15s 接受；1s / 20s 拒 `unsupported model option`。
- wan3.0-video：10s 接受；11s / 20s 拒 `unsupported model option`。
- wan3.0-video-prime：20s / 30s / `-1` 接受；31s 拒 `unsupported model option`。

### 2.2 引用模态、上限、角色与可选参数（MEASURED）

| id | images 上限 + 角色 enum | videos / audios 上限 | max_total_inputs | omni_reference_task_type | generate_audio | watermark | 其它 flags / 备注 |
|---|---|---|---|---|---|---|---|
| `doubao-seedance-2-5-260628` | ≤1；`[first_frame,reference]`（**无 last_frame**；传 last_frame 拒 `model does not publish image role last_frame`） | schema 无 maxItems；dryRun 2 个 videos 接受（cardinality 未发布） | 未发布 | `[auto,reference,edit,extend]` | `boolean`，无 default | 不发布（传拒 `model does not publish watermark`） | 条件约束：images 含 `first_frame` 时 ratio 必须为 `adaptive`（固定 `16:9` 拒 `request does not satisfy the selected model's input schema`；省略 ratio 接受） |
| `doubao-seedance-2-5-flash-261115` | 同标准版 ≤1；`[first_frame,reference]` | 同标准版无 maxItems | 未发布 | `[auto,reference,edit,extend]` | `boolean`，无 default | 不发布 | 同条件 ratio adaptive |
| `happywan` | ≤50；`[first_frame,last_frame,reference]`（6 refs 实测接受） | videos ≤10；audios ≤10 | **70** | `[auto,reference,edit,extend]` | `boolean`，无 default | `boolean`，无 default（caps `supports_watermark:true`） | caps `allow_standalone_last_frame:false`，但 dryRun 单独 `last_frame` **接受**（客户端未拦该 flag，服务端可能仍拒，见未知项）；`concurrency_slot_ttl_seconds:1800` |
| `happywan-prime` | ≤5；`[first_frame,last_frame,reference]`（6 refs 拒 `too many image references`） | videos ≤1；audios ≤1 | **5**（实测 5 img + video + audio 拒 `too many reference inputs`；3 img + video + audio 接受） | `[auto,reference,edit,extend]` | `boolean`，无 default | `boolean`，无 default（`supports_watermark:true`） | `allow_standalone_last_frame:false`（dryRun 单独 last_frame 同样接受）；slot TTL 1800 |
| `kling-4.5-preview` | ≤2；`[first_frame,last_frame]`；**每项 role required**；无 reference 角色（传拒 `model does not publish image role reference`）；`frame_inputs_only:true` | 无 videos/audios 字段 | 2 | 不发布 | **不发布**（传 `generateAudio` 拒 `model does not publish generate_audio`） | `boolean`，无 default（`supports_watermark:true`） | `allow_standalone_last_frame:true`；slot TTL 1800；首个/末帧存在时 ratio 建议 `adaptive` 或省略（fixed `16:9` 拒 schema）；干跑 text-only `adaptive` 亦被接受（与 raw schema allOf else 矛盾） |
| `magi-2` | ≤10；`[first_frame,last_frame,reference]`（3 refs 接受） | 无 | 10 | 不发布 | `enum:[true]`，default `true`（**只能 true**；传 `false` 拒 schema） | 不发布（传拒） | `resolution` 仅 1080p；无 adaptive ratio |
| `wan-2.7` | ≤1；`[first_frame,reference]`（无 last_frame） | 无 | 未发布 | 不发布 | **不发布**（传拒 `model does not publish generate_audio`） | 不发布（传拒） | 条件约束：first_frame 存在时 ratio 必须 `adaptive`（description 提到 last_frame 但 role enum 无 last_frame） |
| `wan3.0-video` | ≤5；`[first_frame,last_frame,reference]`（6 refs 拒） | videos ≤1；audios ≤1 | **5** | `[auto,reference,edit,extend]` | `boolean`，无 default | `boolean`，无 default（`supports_watermark:true`） | `allow_standalone_last_frame:false`；slot TTL 1800 |
| `wan3.0-video-prime` | ≤5；`[first_frame,last_frame,reference]` | videos ≤1；audios ≤1 | **5**（4 img+video+audio 拒 `too many reference inputs`；3 img+video+audio 接受） | `[auto,reference,edit,extend]` | `boolean`，无 default | `boolean`，无 default（`supports_watermark:true`） | `allow_standalone_last_frame:false`（dryRun 单独 last_frame 接受）；slot TTL 1800 |

输入文件限制（`opdomp_models model=<id>` limits，MEASURED）：
- Seedance 2.5 / Seedance 2.5 Flash：image ≤30 MiB（`image/webp,image/jpeg,image/png`）；video ≤200 MiB（`video/mp4,video/quicktime`）；audio ≤15 MiB（`audio/wav,audio/mpeg`）；总 `max_file_bytes=31457280`。
- happywan / happywan-prime / wan3.0-video / wan3.0-video-prime：image ≤30 MiB（`image/jpeg,image/png,image/webp,image/bmp`）；video ≤200 MiB；audio ≤15 MiB；supported_input_image_mimes 含 bmp；`concurrency_slot_ttl_seconds=1800`。
- kling-4.5-preview：仅 `image/jpeg,image/png` ≤30 MiB（无 video/audio）。
- magi-2、wan-2.7：仅 `image/webp,image/jpeg,image/png` ≤30 MiB（无 video/audio）。

未发布/被拒参数（MEASURED）：
- `seed`：全部视频模型未发布；Seedance 2.5 传 `seed:123` 拒 `model does not publish seed`。
- `watermark`：仅 happywan、happywan-prime、kling、wan3.0-video、wan3.0-video-prime 发布；Seedance 2.5 / magi-2 / wan-2.7 传 `watermark:true` 均拒 `model does not publish watermark`。
- `output_format` / `return_last_frame`：public OpenAPI 顶层 route 有，但无模型 schema 发布；Seedance 2.5 `options` 实测拒 `model does not publish output_format` / `model does not publish return_last_frame`。

### 2.3 价格与 1080p 16:9 20s 成本估算（MEASURED + SOURCE + INFERENCE）

价格来源：`opdomp_models kind=video source=public` 的 `pricing` 字段与 entitled `description`（MEASURED）。成本计算脚本（bash `python3`，exit 0，输出见 §4）。按秒计价模型直接乘法；Seedance 为 token 计价，公式来自官方价目说明并已用官方价格示例反验：

- 官方估算公式（SOURCE: Volcengine 模型价格/计费说明，经 biegao 文章转引）：`token 用量 ≈ (输入视频时长 + 输出视频时长) × 输出宽 × 输出高 × 帧率 / 1024`；官方 16:9 5s 示例反验（MEASURED bash exit 0）：1080p `1920×1080×24/1024 = 48,600 tokens/s` → 5s=243,000 tokens × 77 CNY/M = **18.711 CNY**，与官方示例 18.71 CNY 完全吻合；720p `1280×720×24/1024 = 21,600 tokens/s` → 5s=108,000 × 70 CNY/M = **7.56 CNY**，与官方 7.56 吻合。**帧率 24fps 与 16:9 1920×1080/1280×720 为 [INFERENCE]（由示例数值反推），实际 token 以返回 `usage.completion_tokens` 为准。**
- AMR 公开 pricing tiers 的布尔标签（如 `1080p / false = $11.7/M`、`1080p / true = $7/M`）与 Volcengine “输入不含视频 77 CNY / 输入包含视频 46 CNY” 比值完全一致（1.674 vs 77/46=1.674；70/42=1.667 vs 10.7/6.4=1.672）。**[INFERENCE]**：`false` = 输入不含视频（纯文生/图生视频，适用 `$11.7/M` 1080p），`true` = 输入包含视频（带 `videos[]` 时 `$7/M` 但 token 用量含输入视频时长；且官方称有最低 token 用量下限）。AMR catalog 本身未给出标签定义。

| id | 价格 display / 单位 | 分档单价 | 1080p 16:9 20s 估算 | 说明 |
|---|---|---|---|---|
| `doubao-seedance-2-5-260628` | `$6.4–$11.7 / 1M tokens` | 1080p: `false` $11.7 / `true` $7；480p & 720p: `false` $10.7 / `true` $6.4（每 1M tokens） | **≈$11.3724**（972,000 tokens @ $11.7/M，无输入视频） | 合法（4–30s, 1080p）。带 5s 输入视频：1,215,000 tokens @ $7/M ≈ **$8.505**（未计最低 token 下限）；30s 无输入视频：1,458,000 tokens ≈ **$17.06** |
| `doubao-seedance-2-5-flash-261115` | `$4.3–$7 / 1M tokens` | 480p & 720p: `false` $7 / `true` $4.3 | **不合法（无 1080p）**；720p 20s 代理估算 **≈$3.024**（432,000 tokens @ $7/M） | 4–30s，仅 480p/720p |
| `happywan` | `$0.041256–$0.165025 / second` | 480p $0.041256 / 720p $0.082513 / 1080p $0.165025 | **不合法（entitled 上限 10s）**；外推 20s = **$3.3005**；合法 10s = **$1.65025** | public 允许 45s 但 entitled 实测拒 11s |
| `happywan-prime` | `$0.068–$0.28 / second` | 480p $0.068 / 720p $0.14 / 1080p $0.28 | **$5.60**（合法） | 20s 接受；45s = $12.60 |
| `kling-4.5-preview` | `$0.0588–$0.2198 / second` | 480p $0.0588 / 1080p $0.2198 | **$4.396**（合法） | 20s 接受；45s = $9.891 |
| `magi-2` | `$0.08 / second` | 1080p $0.08（唯一档） | **不合法（entitled 上限 10s）**；外推 20s = **$1.60**；合法 10s = **$0.80** | 10s 接受、11s 拒 |
| `wan-2.7` | `$0.1–$0.15 / second` | 720p $0.10 / 1080p $0.15 | **不合法（上限 15s）**；外推 20s = **$3.00**；合法 15s = **$2.25** | 15s 接受 |
| `wan3.0-video` | `$0.041256–$0.165025 / second` | 480p $0.041256 / 720p $0.082513 / 1080p $0.165025 | **不合法（entitled 上限 10s）**；外推 20s = **$3.3005**；合法 10s = **$1.65025** | entitled 11s 拒 |
| `wan3.0-video-prime` | `$0.068–$0.28 / second` | 480p $0.068 / 720p $0.14 / 1080p $0.28 | **$5.60**（合法） | 20s/30s 接受；30s = $8.40；31s 拒 |

原生音频输出证据（SOURCE）：
- `docs/GENERATION.md:52`：`magi-2` 1080p/5s 实测输出 `1920×1080, 25 fps, 5.2 s, H.264+AAC`（audio 必开）。
- `docs/GENERATION.md:51`：`happywan` 480p/5s 实测输出 `854×480, 24 fps, 5.04 s, H.264+AAC`（即使短片段也有 AAC 音轨）。
- `docs/MODELS.md:140`：`doubao-seedance-2-5-flash-261115` 一次 4s 480p 实测成功下载 854×480 / 4.04s / H.264（当日 recon 另有 429 `tier_limit_exceeded` 记录）。

---

## 3. BEST-IN-SLOT 排名（基于目录事实 + 实测 dryRun；画质未付费验证，[INFERENCE]）

### (a) 30–45s hero cinematic shot at 1080p
1. **`kling-4.5-preview`** — 唯一 1080p 可做到 45s 且默认 1080p 的纯镜头模型（3–45s，1080p/480p，$0.2198/s；20s $4.396 / 45s $9.891）。限制：仅 `first_frame`/`last_frame` 两帧输入，无 `reference` 多图，无原生音频（`generateAudio` 被拒），需后期声音。适合长镜头 hero shot / 首尾帧锁定构图。
2. **`happywan-prime`** — 1080p + 原生音频 + 最长 45s（含 `-1` 自动时长）；5 图 + 1 视频 + 1 音频引用（总上限 5）；$0.28/s（20s $5.60 / 45s $12.60）。比 Kling 贵 27%，但带声音与多模态参考；适合需要现场音/角色参考的长镜头。
3. **`doubao-seedance-2-5-260628`** — 质量定位最高 `high_quality` + 原生音频 `generate_audio` + `videos[]/audios[]` + omni edit/extend，但 1080p 上限 30s（30s ≈$17.06，20s ≈$11.37）；适合 30s 内高预算 hero shot，或分段生成后剪辑。
4. `wan3.0-video-prime` — 1080p、30s、多模态参考 + 原生音频，价格与 happywan-prime 相同 $0.28/s，但最长仅 30s（30s $8.40），被 happywan-prime 的 45s 能力部分压过；作为备用/质量对比候选。
- 仅 20s 需求时：成本最低合法方案是 `kling-4.5-preview`（$4.396），其次 `happywan-prime`/`wan3.0-video-prime`（$5.60），最高 `doubao-seedance-2-5-260628`（$11.37）；超过 10s 后 `happywan`/`magi-2`/`wan3.0-video` 不可用。

### (b) image-to-video first-frame shot
1. **`doubao-seedance-2-5-260628`** — 4–30s、1080p、`first_frame` 角色 + 原生音频 + video/audio refs + omni task type；`high_quality` 定位。注意：必须省略 ratio 或传 `adaptive`（传 16:9 实测拒）。
2. **`kling-4.5-preview`** — 3–45s、默认 1080p、首帧/首尾帧专用（`frame_inputs_only:true`），$0.2198/s 更便宜且支持 45s，但无原生音频、无角色 reference。
3. **`happywan-prime`** — 1080p、最长 45s、原生音频、5 图 + 1 视频 + 1 音频参考、$0.28/s；适合需要同时锁角色参考和现场音的 i2v。
4. `wan3.0-video-prime`（30s，$0.28/s，含音/多模态）、`happywan`（10s，50 图，$0.165/s，最便宜带音且多参考但太短）、`magi-2`（10s，$0.08/s，强制原生音，1080p）、`wan-2.7`（15s，$0.15/s，无音）。
- Flash 无 1080p，排除 1080p i2v；仅预算 720p 时可用（720p 20s ≈$3.02）。

### (c) first+last frame interpolation
1. **`kling-4.5-preview`** — 唯一 `frame_inputs_only:true` 且 `allow_standalone_last_frame:true` 的模型；仅支持 `first_frame`/`last_frame` 双帧角色（≤2），3–45s，1080p 默认，$0.2198/s；无音频。实测双帧 + `adaptive` 接受、单独 last_frame 接受。
2. **`magi-2`** — 支持 `last_frame`，1080p only，4–10s，最多 10 图，强制原生音频，$0.08/s（10s $0.80）；短镜头/预算插值首选（需接受仅 10s 与强制 audio）。
3. **`happywan-prime`** — 支持首尾帧 + 5 图 + 视频/音频参考，1080p，最长 45s，原生音频，$0.28/s；长时插值 + 声音 + 角色参考。
- 其他支持 last_frame 的：`happywan`（10s，50 图/10 视频/10 音频，$0.165/s）、`wan3.0-video`（10s，≤5 输入，$0.165/s）、`wan3.0-video-prime`（30s，≤5 输入，$0.28/s）。
- **不支持 last_frame**：`doubao-seedance-2-5-260628`、`doubao-seedance-2-5-flash-261115`、`wan-2.7`（role enum 仅 `first_frame|reference`；Seedance 传 last_frame 实测拒）。

### (d) multi-reference character consistency
1. **`happywan-prime`** — 5 图 + 1 视频 + 1 音频（总上限 5，实测 5 图已满额；3 图+视频+音频可行），1080p，最长 45s，原生音频，$0.28/s；长镜头多角色参考的最佳平衡。
2. **`magi-2`** — ≤10 图（`reference` 角色，实测 3 refs 接受），1080p only，4–10s，强制原生音频，$0.08/s；图参考上限最高且最便宜，适合 10s 内群像/多角色镜头。
3. **`happywan`** — ≤50 图 / 10 视频 / 10 音频 / 总 70，三角色齐全，原生音频，$0.165/s；容量最大但 entitled 时长仅 10s（public 写 45s，存在层间漂移，需付费前确认）。
4. **`wan3.0-video-prime`**（5 图+1 视频+1 音频，总 5，30s，$0.28/s）与 `wan3.0-video`（同参考上限，10s，$0.165/s）；`omni_reference_task_type` 支持 `edit`/`extend`/`reference`/`auto`。
- 只有 1 图上限：Seedance 2.5/Flash、Wan 2.7；Kling 无 reference 角色（只有首尾帧），均不适合多角色参考。
- 实测总量限制：`happywan-prime` 与 `wan3.0-video-prime` 的 `max_total_inputs=5`，5 图 + video + audio = 7 被拒 `too many reference inputs`，4 图 + video + audio 也被拒；必须按“图+视频+音频合计 ≤5”分配（MEASURED）。

### (e) native-audio / sound stage
1. **`doubao-seedance-2-5-260628`** — `generate_audio` + 原生 `audios[]`/`videos[]` 参考（cardinality 未发布，2 videos dryRun 接受）+ omni `edit`/`extend` + 1080p 30s；可把音轨参考与视频参考一起喂入（实测 dryRun 1 video + 1 audio 接受），适合音画同步 stage。价格最高：1080p 20s ≈$11.37。
2. **`happywan-prime`** — `generate_audio` + 1 audio ref + 1 video ref + 5 图，1080p 45s，$0.28/s（20s $5.60）；长镜头声音性价比优于 Seedance 2.5，且有实测 AAC 输出先例（同系 happywan）。
3. **`happywan`** — 支持 10 个 audio ref + 10 个 video ref + 50 图 + `generate_audio`，$0.165/s，但 entitled 仅 10s；适合 10s 内多层次声音拼贴/音效分层（若需更长需确认 public 45s 是否可用）。
4. **`magi-2`** — `generate_audio` 强制 true，1080p，10s，$0.08/s；最便宜的原生音频 1080p 短片方案，但不能关音频、无 audios[] 参考。
5. `wan3.0-video-prime`（30s，1 audio ref，$0.28/s）、`wan3.0-video`（10s，$0.165/s）、Seedance 2.5 Flash（720p only，带 `generate_audio`，预算方案 20s 720p ≈$3.02）。
- **无原生音频**：`kling-4.5-preview`、`wan-2.7`（实测 `generateAudio` 拒 `model does not publish generate_audio`），声音必须后期/外部合成。

---

## 4. 实测命令与拒绝/接受证据汇总

### 4.1 bash 命令与 exit code
```text
mkdir -p /fast/scratch/dawn/tmp /fast/scratch/dawn/recon/wave1        # exit 0
curl -sS https://amr-api.open-design.ai/api/v1/public/media/catalog -o /fast/scratch/dawn/tmp/pubcat.json
  # exit 0; 228266 bytes; generated_at 2026-12-18T00:27:30.243Z
curl -sS https://amr-api.open-design.ai/api/v1/public/media/openapi.json -o /fast/scratch/dawn/tmp/pubopenapi.json
  # exit 0; 21988 bytes
curl -sS https://amr-api.open-design.ai/api/v1/public/media/llms.txt -o /fast/scratch/dawn/tmp/llms.txt
  # exit 0; 189 bytes (仅 3 行链接)
jq counts pubcat.json                                                  # exit 0; total 28, video 10
python3 <<'PY' ... 成本计算 ... PY                                      # exit 0
  # doubao-seedance-2-5-260628: tokens/s=48600.0, 20s tokens=972000, rate=$11.7/M, cost=$11.3724
  # doubao-seedance-2-5-flash-261115(720p): tokens/s=21600.0, 20s tokens=432000, rate=$7.0/M, cost=$3.0240
  # happywan: 1080p $0.165025/s -> 20s=$3.3005; 10s=$1.6502; 15s=$2.4754; 30s=$4.9508
  # happywan-prime: 1080p $0.28/s -> 20s=$5.6000; 10s=$2.8000; 15s=$4.2000; 30s=$8.4000
  # kling-4.5-preview: 1080p $0.2198/s -> 20s=$4.3960; 10s=$2.1980; 15s=$3.2970; 30s=$6.5940
  # magi-2: 1080p $0.08/s -> 20s=$1.6000; 10s=$0.8000; 15s=$1.2000; 30s=$2.4000
  # wan-2.7: 1080p $0.15/s -> 20s=$3.0000; 10s=$1.5000; 15s=$2.2500; 30s=$4.5000
  # wan3.0-video: 1080p $0.165025/s -> 20s=$3.3005; 10s=$1.6502; 15s=$2.4754; 30s=$4.9508
  # wan3.0-video-prime: 1080p $0.28/s -> 20s=$5.6000; 10s=$2.8000; 15s=$4.2000; 30s=$8.4000
  # 5s 1080p 16:9 tokens: 243000.0 at 77 CNY/M: 18.711
  # 5s 720p 16:9 tokens: 108000.0 at 70 CNY/M: 7.56
```

### 4.2 opdomp_models 调用清单（全部成功返回）
- `opdomp_models {"kind":"video"}` → 9 行。
- `opdomp_models {"kind":"video","source":"public"}` → 10 行（含 `happywan-lite` `entitled:false`）。
- `opdomp_models {"model":"<id>"}` × 9 个模型 → 完整 schema/capabilities/pricing description/limits。
- `opdomp_models {"model":"<id>","schema":"raw"}` × 9（`doubao-seedance-2-5-260628`、`doubao-seedance-2-5-flash-261115`、`happywan`、`happywan-prime`、`kling-4.5-preview`、`magi-2`、`wan-2.7`、`wan3.0-video`、`wan3.0-video-prime`）→ 确认 `allOf` 条件、`maxItems`、默认值。

### 4.3 dryRun 接受/拒绝原文（`opdomp_video dryRun:true`，route 始终 `/videos/tasks`）
**接受（代表）**：
- Seedance 2.5 1080p 20s 16:9 + `generate_audio:true` → body 含 `duration:20, ratio:"16:9", resolution:"1080p", generate_audio:true`。
- Seedance 2.5 `first_frame` + `ratio:"adaptive"` 5s 720p → 接受；`first_frame` 省略 `ratio` → 接受（body 无 ratio）。
- Seedance 2.5 `role:"reference"` + `ratio:"16:9"` → 接受。
- Seedance 2.5 `videos:["ma_recon_video"]` + `audios:["ma_recon_audio"]` + `omni_reference_task_type:"extend"` → 接受；`videos` 2 项 → 接受。
- Seedance 2.5 30s 1080p 接受；Flash 720p 30s 接受、4s 480p + `generate_audio:true` 接受。
- happywan 1080p 10s + `generate_audio:true` + `watermark:false` + 首尾帧 → 接受；6 张 reference 图 → 接受；`last_frame` 单独 → 接受；2s 接受。
- happywan-prime 1080p 20s / 45s?（20s 实测、`-1` 实测、`last_frame` 单独、`videoReferences`+`audioReferences` 字符串、3 图+视频+音频 → 接受）。
- kling 1080p 20s / 45s / 3s 480p、`first_frame`+`adaptive`、`first_frame` 省略 ratio、单独 `last_frame`+`adaptive`、首+尾帧+`adaptive`、text-only `adaptive`、`watermark:true` → 接受。
- magi-2 1080p 4s/5s/10s、3 refs → 接受。
- wan-2.7 1080p 15s / 5s、`first_frame`+`adaptive` → 接受。
- wan3.0-video 1080p 10s、6 图已拒但 5 图以内、`videoReferences`+`audioReferences`+`watermark:false` → 接受。
- wan3.0-video-prime 1080p 20s / 30s / `-1` / 5s、3 图+视频+音频、单独 `last_frame` → 接受。

**拒绝原文（全部 MEASURED）**：
| 调用 | 返回错误原文 |
|---|---|
| Flash 1080p 20s / 20s generateAudio | `AMR invalid_arguments: unsupported model option` |
| happywan 20s / 11s | `AMR invalid_arguments: unsupported model option` |
| happywan-prime 46s | `AMR invalid_arguments: unsupported model option` |
| kling 2s / 46s | `AMR invalid_arguments: unsupported model option` |
| magi-2 20s / 11s | `AMR invalid_arguments: unsupported model option` |
| wan-2.7 20s / 1s | `AMR invalid_arguments: unsupported model option` |
| wan3.0-video 20s / 11s | `AMR invalid_arguments: unsupported model option` |
| wan3.0-video-prime 31s | `AMR invalid_arguments: unsupported model option` |
| Seedance 2.5 3s | `AMR invalid_arguments: unsupported model option` |
| Seedance 2.5 last_frame 角色 | `AMR invalid_arguments: model does not publish image role last_frame` |
| kling reference 角色 | `AMR invalid_arguments: model does not publish image role reference` |
| Seedance 2.5 2 张图 | `AMR invalid_arguments: too many image references` |
| happywan-prime 6 张图 / wan3.0-video 6 张图 | `AMR invalid_arguments: too many image references` |
| happywan-prime 5图+video+audio / wan3.0-prime 4图+video+audio | `AMR invalid_arguments: too many reference inputs` |
| Seedance first_frame + ratio 16:9 | `AMR invalid_arguments: request does not satisfy the selected model's input schema` |
| kling first_frame + ratio 16:9 | `AMR invalid_arguments: request does not satisfy the selected model's input schema` |
| magi-2 generateAudio false | `AMR invalid_arguments: request does not satisfy the selected model's input schema` |
| Seedance watermark / magi-2 watermark / wan-2.7 watermark | `AMR invalid_arguments: model does not publish watermark` |
| wan-2.7 generateAudio / kling generateAudio | `AMR invalid_arguments: model does not publish generate_audio` |
| Seedance seed 123 | `AMR invalid_arguments: model does not publish seed` |
| Seedance options output_format / return_last_frame | `AMR invalid_arguments: model does not publish output_format` / `... return_last_frame` |
| videoReferences/audioReferences 传 `{file:...}` 对象 | `AMR asset_error: cannot read reference media`（改用字符串路径/`ma_` id 后接受） |
| 不存在的本地参考路径（非 `ma_`） | `AMR asset_error: cannot read reference media` |

---

## 5. 设定更新落地：MONOLITH = 黑曜石巨石手柄（DualSense 意象原创设计）

> **已按 Main 最新设定更新本报告**：片中“巨碑”不再是纯黑矩形石碑，而是 **一块黑曜石般的黑色整体式游戏手柄/巨石**——对称握把、中央触摸板周围发光灯带、自适应扳机；必须避免 Sony/PlayStation 商标文字与 logo，作为原创“巨石手柄”设计，形状与气质令人一眼联想到 DualSense；2001 × Apes 的史诗气质不变。

对视频选型/提示词的具体影响（[INFERENCE]，结合上文 MEASURED 能力）：
1. **核心道具一致性**：巨石手柄是全片视觉锚点。优先用 **多参考图模型** 锁定道具三视图/材质：
   - 长镜头 + 多角色：`happywan-prime`（≤5 图+1视频+1音频，45s，1080p，原生音频）或 `wan3.0-video-prime`（≤5 图+1视频+1音频，30s，1080p，原生音频）。
   - 10s 内群像/多角度：`magi-2`（≤10 图，1080p，强制原生音频，$0.08/s）或 `happywan`（≤50 图/10 视频/10 音频但 entitled 10s）。
2. **首尾帧锁定关键转场**：Dawn 场景“巨石手柄从地平线升起 / 发光灯带点亮”用 `kling-4.5-preview` 做 first+last 插值（无原生音频，后期配乐/音效），或 `magi-2` 做 10s 内带原生音频的短插值。
3. **30–45s hero shot**：
   - 若需原生声音与道具参考：`happywan-prime` 45s 1080p（20s $5.60 / 45s $12.60）。
   - 若纯画面长镜头、成本敏感：`kling-4.5-preview` 45s 1080p（20s $4.396 / 45s $9.891），注意仅首尾帧、无音轨。
   - 若 30s 内追求高质感 + 原生声音 + video/audio omni 参考：`doubao-seedance-2-5-260628`（1080p 20s ≈$11.37 / 30s ≈$17.06）。
4. **原生音频/sound stage**：`doubao-seedance-2-5-260628`（audio+video 参考、generate_audio、30s 1080p）或 `happywan-prime`（45s 1080p，1 audio ref，$0.28/s）；10s 内预算段用 `magi-2`（强制 audio，$0.08/s）或 `happywan`（可叠 10 audio refs）。
5. **提示词写法（避免商标）**：使用 `"an original obsidian-black monolithic gamepad, symmetrical grips, a glowing light strip around the central touchpad, adaptive triggers, monolithic and monumental like a black slab, cinematic 2001-style dawn over an ape village"`，**不要**出现 `DualSense`、`PlayStation`、`Sony`、logo/按钮符号等受保护文字；用“发光灯带”“中央触摸板”“对称握把”“自适应扳机”描述特征即可。
6. **实际调用参数提醒**：
   - Seedance 2.5 带 `first_frame` 时必须省略 `aspectRatio` 或传 `adaptive`；Wan 2.7 同；Kling 带首/尾帧时传 `adaptive` 或省略（固定 `16:9` 实测拒）。
   - `happywan-prime` / `wan3.0-video-prime` 引用总数上限 5（图+视频+音频合计），例如 3 图 + 1 视频 + 1 音频已是满额。
   - 所有模型无 `seed`、无 `output_format`/`return_last_frame`；抽末帧改用 `opdomp_asset lastFrame`。
   - `videoReferences`/`audioReferences` 传字符串（`ma_` id 或工作区内路径），不要传对象。

---

## 6. 未知项与残余风险

1. **未做任何付费生成**：实际画质、口型/音频质量、生成耗时、并发/tier 限制未测。历史文档记录 `doubao-seedance-2-5-flash-261115` 与 `magi-2` 曾返回 HTTP 429 `tier_limit_exceeded`（`SOURCE: docs/MODELS.md:154-171`, `docs/GENERATION.md:162`），付费前需确认账号额度；不要跨 key 重试或自动 fan-out。
2. **ENTITLED vs PUBLIC 时长漂移**：`happywan`（entitled 2–10s vs public 2–45s + `-1`）、`magi-2`（entitled 4–10s vs public 4–30s、llm_description 4–5s）、`wan3.0-video`（entitled 2–10s vs public 2–30s + `-1`）。dryRun 按 entitled 拒绝；若生产需要 >10s，需 Main/operator 确认是否后端实际已开放，不能依赖 public catalog。
3. **`allow_standalone_last_frame:false` 与 dryRun 接受矛盾**：`happywan`、`happywan-prime`、`wan3.0-video-prime` 的 capabilities 声明 false，但 dryRun 只做 schema/caps 计数校验，未拦截单独 `last_frame`。付费 submit 时服务端可能拒；建议生产始终同时给 `first_frame`+`last_frame`，或先做小额验证。
4. **Seedance `videos[]`/`audios[]` 上限未发布**：schema 无 `maxItems`，dryRun 2 个 videos 接受；实际服务端上限未知。`omni_reference_task_type` 语义（auto/reference/edit/extend）未实测，仅 schema enum。
5. **Seedance token 计价**：AMR catalog 未给出 token 公式/最低 token 下限；本报告用官方 Volcengine 公式 + 16:9 24fps 反推估算，`usage.completion_tokens` 才是真实用量。tier 布尔标签到“是否含输入视频”的映射为 [INFERENCE]。
6. **Kling raw schema allOf 与 dryRun 行为不一致**：raw schema 写无帧时 `ratio` 不能为 `adaptive`，但 dryRun text-only + `adaptive` 被接受（MEASURED）；生产建议 text-only 用 `16:9` 等固定比例，带帧用 `adaptive`/省略。
7. **`media` CLI 文档表过期**：`docs/GENERATION.md:45-52` 仅列 5 个旧视频模型；本 lane 未跑 `media generate video`（付费/无 dry-run 保证），仅通过原生 `opdomp_video` 的 `dryRun:true` 验证 9 个 live 模型。CLI 是否已支持 4 个新模型未实测（推断会走同一 catalog，但需验证）。
8. **HappyWan Lite**：public-only（`entitled:false`，$0.002/s，480p，5s，1 图，ratios 16:9/9:16/1:1，generate_audio/watermark bool），不在 entitled catalog，`opdomp_models` entitled 列表无它；按 `docs/MODELS.md:285-300` 客户端应 `model_not_found`，不可用于本片 1080p 主制作，仅可作超低预算草稿（如果后端授权，未验证）。
