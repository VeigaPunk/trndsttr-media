# 32 · 交互面 recon — OpenTV / 3D GLB+STL / Provenance HTML / AR-ish Monolith / WebXR

Lane `ReconInteractiveOpenTV` · 2026-12-18 · 只读 repo/out/work（`git status` 干净）；零付费调用、零 live upload；仅在 `/fast/scratch/dawn-v4/tmp/ReconInteractiveOpenTV/` 写 PoC 与临时文件。
证据标签：**MEASURED**（本 lane 实跑）｜**SOURCE**（源码/文件行号）｜**INFERENCE**（推断）。

## 0. 结论（findings first）

1. **OpenTV：现有导出能用，但只是“单 editor 节点 + 双份 final.mp4”的最小项目。** `opentv/dawn-trailer-v3.opentv.zip` = 383,428,733 B（365.7 MiB，OpenTV 导入上限 512 MiB 的 74.5%），5 个成员，`final.mp4` 与 `assets/videos/final.mp4` 各 191,812,834 B（MP4 不可压缩，deflate 0%），`media opentv verify --platform youtube` 通过（7/7 checks）。
   - `media opentv` 原生理解 **`stage3d` 节点**（`stage3d.glbRelativePath / backdropImagePath / props[].glbRelativePath / cameras[].lastCapturePath / snapshots[].assetPath`）、`inputAssets/outputAssets/takeHistory`、`editorTimeline`、`edges`、`coverAssetPath`、`entities[].refAssetPath`（SOURCE `src/trndsttr_media/opentv.py:326-393,402-520`，`tests/test_opentv.py:412-441`）。
   - **MEASURED**：在 scratch 手工构造 4 节点项目（editor + stage3d + image + audio，3 条 edges，4 个 assets，含 2.8 MB GLB），`media opentv inspect` 识别 `nodeCount:4, kinds:{editor,stage3d,image,audio}, missingAssets:[]`；`media opentv export <folder> --out x.zip` 返回 `preserved:true`，7 个成员全保留；**preserved 导出不再写根 `final.mp4`**（输入文件夹里的根 `final.mp4` 被丢弃，只剩 `assets/videos/final.mp4`），所以真实 v4 项目带 104.2 s 预告片约 **195 MB**（≈383 MB 的一半），仍远低于 512 MiB。`inspect` 通过（`finalVideo: assets/videos/final.mp4`）。
   - **缺口**：新 `.zip` 在 verify check 14 属 `COVERAGE_EXTS`，必须补 `reports/derived-lineage.json` 条目（现有 v3 zip 已有：`synthetic:true`，source=YouTube trailer）。本机未发现运行中的 OpenTV 服务（`ss -ltnp` 无 OpenTV 端口）；导入路径是 `POST /api/projects/import?wait=1` 或 OpenTV CLI（SOURCE `README.md:135`），本 lane 未实测 OpenTV 客户端导入。

2. **3D：现有 Tripo GLB 是 NON-CANON，绝不能进公开交付/AR；但本地渲染链路完全通。** `assets/3d/monolith-controller-tripo.glb`：8,117,984 B，95,600 tris / 54,181 verts，3×2048² 贴图，强制 `KHR_mesh_quantization`。headless 渲染截图（`tmp/.../threepoc/file-inline-orig.png`）显示它是**横向手柄+立板**，带彩色面键、d-pad、裂纹/铬面——直接触犯 bible §2.4 多项禁用特征（face-button markings、landscape gamepad silhouette、cracks），与 `assets/3d/STATUS.md` 的“internal reference only”一致。
   - `gltf-transform optimize`（webp 1024）：8.12 MB → **2.80 MB**，0.41 s，44,970 verts / 77,336 tris，需 `EXT_texture_webp` + `KHR_mesh_quantization`。
   - three.js r187（esbuild IIFE bundle `three+GLTFLoader` = 796,494 B）：**单文件自包含 HTML**（bundle 内联 + GLB base64）4,531,974 B，`file://` 直开 186 ms 渲染（parse 29 ms，无 console error）；原 GLB 内联 11.6 MB、421 ms。优化版/原版在 three r187 均成功解析量化与 webp 扩展。
   - STL：Blender 5.2.2 headless `import_scene.gltf → wm.stl_export` 1.08 s 产出 4,780,084 B 二进制 STL（54,181 verts / 95,600 faces）；three `STLLoader` bundle 543,203 B，内联 HTML 6.9 MB，283 ms 渲染、parse 38.8 ms。**STL/merch 受 bible §2.5 法律 gate 限制**（trade-dress/设计专利/商标 clearance 前不得商业分发），且 Tripo 网格本身非 canon。
   - **建议**：零付费做**程序化 canon Monolith-1**（4:9:1 板、单一闭合环、触控板、双摇杆井、双腿拱门）——CSS/SVG 3D 或 Blender/three 生成 `monolith-canon.glb`，不要拿 Tripo GLB 做公开 AR。若 v4 后愿意花 $0.30：`tripo-3.0 image_to_model` 需**单视图**参考图（`monolith1-plate-v3.png` 是三视图 sheet，不能直接喂；先裁出正视图/侧视图，且当前插件 MIME 修复后可下载）。

3. **Provenance 单文件 HTML 可行且很轻：137 KB，52 ms 加载。** 从 `manifest.json`（132 assets：audio 64 / image 53 / video 13 / 3d 1 / zip 1）、`reports/derived-lineage.json`（77 derived + 4 trailers）、86 个 sidecar（合计 138,988 B）、`reports/verification.json`（14/14）生成单 HTML：表格 132 行，搜索/按 kind 筛选/点击看 sidecar+lineage 源、7 态 ring 图例、WebAudio 38 Hz 心跳、“PRESS TO BEGIN.”。**MEASURED**：`audit_html` PASS，Playwright 无 error，132 行、搜索 `heartbeat`→4、AUDIO 筛选→64。
   - **必须修**：`derived-lineage.json` 的 `sources[].note` 含宿主机绝对路径（`edl ref /home/vgpnk/Projects/ytchan/out/...`），公开 HTML 生成时须剥离为包内相对路径。

4. **AR-ish Monolith 单文件 HTML 可行且零依赖：11.4 KB。** 纯 CSS 3D + SVG 的 canon Monolith-1：4:9:1 板、正视图按 bible §2.1 画（顶部 trigger bevels、上三分之一 touchpad + 一条连续闭合 ring、双 stick wells、下半两直腿+squared feet+高窄拱门）；拖动/滑块旋转，**edge-on（1:9）→ face-on（4:9）**；7 个 ring state 精确 hex（EMBER 0.4% / BLINK / TEAL / AMBER / CRIMSON / GOLD / WHITE）；“PRESS TO BEGIN.”触发 WebAudio 38 Hz/52 bpm `•• ••` 心跳；“HOLD BOTH GRIPS”→ GOLD→WHITE（THE SECOND PLAYER）。**MEASURED**：`audit_html` PASS，headless 截图正/侧视图无 error，字体 computed = `"JetBrainsMonoNL Nerd Font Mono"`。

5. **WebXR：宿主无 XR runtime/头显，真沉浸式不可测；但“AR-ish + 移动端 AR 降级”路径清楚。**
   - **MEASURED**：Playwright Chromium 156 与系统 Chromium 155 headless 在 `http://127.0.0.1`（secure context）：`navigator.xr` = object，`isSessionSupported('immersive-vr')=false`、`'immersive-ar'=false`；WebGL2 可用（SwiftShader）。`data:` URL 下 `navigator.xr=undefined`（非 secure context）。
   - 宿主：`/usr/share/openxr/1` 为空，无 `monado-service`，`XR_RUNTIME_JSON` 未设 → 无 OpenXR runtime。
   - `@google/model-viewer@4.4.0`：`model-viewer-module.min.js` 475,465 B（UMD min 484,091 B，UMD 需外部全局 `three`，否则报 `Cannot read properties of undefined (reading 'Loader')`）；module + import map 指向 three r187（`three.module.js` 658,900 B + `three.core.js` 1,474,799 B）经 HTTP 测试 `loaded:true, modelIsVisible:true, canActivateAR:false`（桌面无 AR 能力）。移动端 `ar` 走 Scene Viewer/Quick Look，需 HTTPS。
   - `iwer@2.9.2`（Meta IWER，`iwer.module.min.js` 412,056 B）：在 headless 实测 `new XRDevice(metaQuest3).installRuntime({forceInstall:true})` 后 `isSessionSupported('immersive-vr')=true`、`'immersive-ar'=true`；不加 `forceInstall` 会因原生 `navigator.xr` 已存在而跳过（false）。可作本地 WebXR 开发/回归测试，不是给用户的交付路径。

6. **包内验证约束（parent 落盘前必读，全部 SOURCE `reports/verify_dawn_v2.py` + MEASURED 试跑）**
   - check 6 `audit_html` 扫描包内**所有 `.html`（整文件文本，含内联 `<script>`）**：必须含 CSS `--mono: "JetBrainsMonoNL Nerd Font Mono"`、`font-family` 只能单 JetBrains（不能逗号 fallback）、禁 `@font-face`、禁 `noto|dejavu|liberation|ibm plex|cinzel|nimbus|urw|ia writer|adwaita|sans-serif|serif|monospace|fontawesome` 任一词、禁 CJK/PUA、禁 `sony|playstation|ps5|dualsense|planet of the apes|golden gate|hal 9000`。**实测 three bundle 内含 `noto` 1×** → 把 three 内联进包内 HTML 会 FAIL；必须外置 `.js`（`audit_text_artifacts` 不扫 `.js`）或把交互页放在包外/仅作 scratch 交付。
   - check 11 `spatial_artifacts`：`assets/3d|world|spatial` 下所有 media/spatial 文件必须有 sidecar（kind∈3d/world/image/video、`synthetic:true`、sha 匹配、**`provider_task_id` 必填**）且 `assets/spatial/status.json` 的 `assets_produced`/files 一致。**程序化 GLB 无 provider_task_id，不可放 `assets/3d/`**；放 `interactive/models/` 或包外即可绕过（但若最终作为 canon 3D 资产入库，需按本地 lineage 规则扩展 check 或接受 sidecar 字段约定）。
   - check 14 `new_file_sidecar_coverage`：`COVERAGE_EXTS = 图片/视频/音频 + 3D 后缀 + .zip`；新增/变更文件需 sidecar 或 `derived-lineage.json` 条目。新 `.opentv.zip` 必须加 lineage（`.html/.js` 不在 COVERAGE_EXTS，但 `.html` 仍受 check 6 审）。
   - 现有 17 个 HTML 全部 `audit_html` PASS；本次两个 PoC HTML 也 PASS（无需改 verify）。

## 1. 实测证据（命令与结果）

| # | 命令 | 结果（MEASURED） |
|---|---|---|
| 1 | `unzip -l out/.../opentv/dawn-trailer-v3.opentv.zip`；`media opentv inspect ...` | 5 成员；`final.mp4`×2 各 191,812,834 B；总 383,428,733 B（sha256 `7bd53184…d64a43`）；1 canvas / 1 node（editor）/ 1 asset；`finalVideo: assets/videos/final.mp4`；`outputVideos` 两项 |
| 2 | `media opentv verify out/.../dawn-trailer-v3.opentv.zip --platform youtube --json` | exit 0，`ok:true`，7 checks 全 true |
| 3 | `media opentv export <4-node folder> --out scratch/...zip --overwrite --json` | `ok:true, preserved:true`，7 files，`nodeCount:4`，`missingAssets:[]`；根 `final.mp4` 被丢弃（单份视频） |
| 4 | `gltf-transform inspect assets/3d/monolith-controller-tripo.glb` | 95,600 tris / 54,181 verts / 3×2048² textures / `KHR_mesh_quantization` required；无动画 |
| 5 | `gltf-transform optimize glb/monolith.glb glb/monolith-opt.glb --compress false --texture-compress webp --texture-size 1024` | 8.12 MB → 2.80 MB，0.41 s；44,970 verts / 77,336 tris；`EXT_texture_webp` + `KHR_mesh_quantization` |
| 6 | Playwright Chromium headless `file://` 打开 `viewer-inline-opt.html` / `viewer-inline-orig.html` / `viewer-stl.html` | opt 4.53 MB：wall 186 ms / parse 29 ms；orig 11.6 MB：421 ms / 65 ms；STL HTML 6.9 MB：283 ms / 38.8 ms；均 0 console error |
| 7 | `blender -b --factory-startup --python-expr "...import_scene.gltf; wm.stl_export..."` | 1.08 s；STL 4,780,084 B；54,181 verts / 95,600 faces |
| 8 | Playwright Chromium 156 / system Chromium 155，`http://127.0.0.1` 探测 XR | `navigator.xr` object；`vr:false, ar:false`；WebGL2 true（SwiftShader）；`data:` URL：`navigator.xr=undefined` |
| 9 | `model-viewer` 4.4.0 module + import map three 0.187（HTTP） | `loaded:true, modelIsVisible:true, canActivateAR:false`，wall 1.1 s，0 error |
| 10 | `iwer` 2.9.2：`new XRDevice(metaQuest3).installRuntime({forceInstall:true})` | `vr:true, ar:true`（headless）；不传 forceInstall → `vr:false, ar:false` |
| 11 | `python3 provenance-poc/build_provenance.py out/... provenance.html` | 136,853 B；132 assets / 86 sidecars / 77 lineage；`audit_html ok=True`；Playwright load 52 ms，132 rows，search/filter/detail 正常 |
| 12 | Playwright 打开 `monolith-poc/monolith.html` | 11,393 B；`audit_html ok=True`；front/edge 截图成功；0 error；字体 JetBrains Mono NL |
| 13 | `verify_dawn_v2.py` 的 `audit_html` 对包内 17 个 HTML + 两个 PoC | 全 PASS；three bundle 文本 grep 命中 `noto` 1×、`2001` 1×（内联进 HTML 会触发 forbidden-font FAIL） |

PoC 路径（scratch，可丢弃/复制）：`/fast/scratch/dawn-v4/tmp/ReconInteractiveOpenTV/{monolith-poc,provenance-poc,threepoc,mv-poc,opentv-poc,glb,stl,xrprobe}`。

## 2. 可直接本地构建的 v4 artifacts（全部零付费、零 upload）

**A. `interactive/provenance.html` + `interactive/build_provenance.py`（最高优先级，已 PoC 验证）**
- 单文件 137 KB（打包时 132 assets / 86 sidecars / 77 lineage / 14/14）；生成脚本读 `manifest.json`、`reports/derived-lineage.json`、`reports/verification.json`、`assets/chapters.json`、全部 `.generation.json`；**清洗** `note` 与 `tool` 中的 `/home/vgpnk/...` 绝对路径；内嵌 JSON 的 `</` 转义为 `<\/`。
- UI：卡片统计 + 7 态 ring 图例 + 搜索/kind 筛选 + 132 行资产表 + 右侧 sidecar/lineage/来源 hash + 相对链接（trailer/poster/opentv/plate）+ WebAudio 心跳按钮。全部文案英文大写（避免 audit_html 的 CJK/字体/品牌词规则）。
- 包内位置：`interactive/` 不在 `COVERAGE_EXTS`，无需 lineage；但 HTML 会被 check 6 审计，生成后先跑 `audit_html`。不改 `out/` 的验证规则；最后 `verify --finalize` 更新 `manifest.json` / `SHA256SUMS`。

**B. `interactive/monolith.html`（已 PoC 验证，11.4 KB，零依赖）**
- 纯 CSS 3D + SVG 程序化 canon Monolith-1（4:9:1），无 GLB/贴图/网络；`file://` 离线可开；可加 `DeviceOrientation`/指针视差做移动端 AR-ish。
- 交互按 canon：edge-on 1:9（“rotate 90° and the myth hides”）→ face-on 4:9；7 态 ring（颜色/亮度严格按 bible §2.2，hue 不进 215–235°）；“PRESS TO BEGIN.”→ BLINK + 38 Hz/52 bpm WebAudio `•• ••`；“HOLD BOTH GRIPS”→ GOLD→WHITE（THE SECOND PLAYER / 空握）。
- 可选升级：从 `assets/v3/plates/monolith1-plate-v3.png`（3840×2160 三视图 sheet：正面/侧边/四分之三）裁出三张 sprite，做真图版 CSS 3D/视差卡片（零模型、更接近成品 plate）；或 Blender 脚本生成 `monolith-canon.glb`（约 1–3 MB）给 C。

**C. `interactive/viewer.html` + `interactive/vendor/three-r187.bundle.js` + `interactive/models/monolith-canon.glb`（可选）**
- three r187 + GLTFLoader/STLLoader 外置 `.js`（796 KB / 543 KB，**不内联进 HTML**，避开 `noto` audit 雷）；HTML 只含 CSS/UI/内联 loader 逻辑；GLB 用 `fetch`（需本地 HTTP）或 base64（`file://` 单文件 4.5 MB）。
- 只展示 canon GLB（程序化或用单视图 plate 未来付费 $0.30 tripo image_to_model）；**严禁展示 Tripo GLB**。STL 仅在法律 clearance 后作为 `interactive/models/monolith-canon.stl`（4.78 MB）或包外提供。
- 真 AR 入口：移动端 HTTPS 页用 `model-viewer`（475 KB + three）`ar` 属性（Scene Viewer / Quick Look）；桌面 `canActivateAR:false`，自动回落 3D 转盘。

**D. `opentv/dawn-interactive-v4.opentv.zip`（已验证 preserved export 路径）**
- 手写 project folder：`project.json`（schemaVersion 1, id `dawn-interactive-v4`, kind `custom` 或 `video`, aspectRatio `16:9`）、`canvases/canvas-1.canvas.json`（节点：editor[final video] + stage3d[`glbRelativePath`=canon GLB、`backdropImagePath`=plate jpg、props/cameras/snapshots] + image[monolith1-plate] + audio[heartbeat wav]，带 edges）、`assets-index.json`（每个 asset 带 id/kind/category/role/mimeType/sha256/sizeBytes/duration）、`assets/{videos,models,images,audio}/…`。
- 视频用 `/home` 上 reflink 复制（`cp --reflink=always`）到 `work/dawn/v4/export/dawn-interactive-v4/assets/videos/final.mp4`；不要在 `/fast` 生成大文件。
- 执行 `.venv/bin/media opentv export <folder> --out out/.../opentv/dawn-interactive-v4.opentv.zip --json` → 预期 `preserved:true`、单份视频（~195 MB，<512 MiB）；随后 `media opentv inspect` 断言 `missingAssets:[]`；`verify --finalize` 前在 `reports/derived-lineage.json` 增加该 zip 条目（synthetic true，source=trailer）。
- 根 `final.mp4` 可选：preserved export 会丢弃它；`media opentv inspect` 认 `assets/videos/final.mp4`，但 OpenTV 客户端是否要求根 `final.mp4` 未实测（INFERENCE 低风险；如需保险可把根 `final.mp4` 放回 zip，体积 +192 MB 仍 <512 MiB）。导入需运行中的 OpenTV：`POST /api/projects/import?wait=1` 或 OpenTV CLI（本机未运行，不执行）。

**E. Web-native myth 的“可感”设计（`interactive/index.html` hub，可选合并 A/B + trailer）**
- 第一屏黑底 38 Hz 心跳 + `PRESS TO BEGIN.` → 触发心跳与 BLINK → 播放/跳转 104.2 s 预告片；章节锚点直接取 `assets/chapters.json`（00:00 Cold Open / 00:13 It Was Never a Monolith / 00:28 HALCYON / 00:45 The Touchgate / 01:08 No. / 01:24 Age I），在 72.0–73.5 s 数字静默后 73.5 s 的 “No.” 处做 ring 由 TEAL→（停顿）的同步提示。
- “rotate 90° and the myth hides”：edge-on→face 滑块与预告片 Cold Open 的“edge-on 转 face”同构；“THE SECOND PLAYER”用双指/双手同时按住左右 grip（或两个按钮）→ GOLD→WHITE，松手回落；“/provenance”入口常驻页脚（对应 bible §0 “Disclosure … lives in metadata, credits and /provenance”）。
- 全部字体 JetBrains Mono NL、配色 `--void:#030509 / --bone:#f0ebdf / --teal:#27d9c9 / --crimson:#d61c26 / --gold:#ebc669`；不出现任何被禁品牌词/CJK/通用字体名。

**F. WebXR（不阻塞 v4；可留 `interactive/xr.html` 草案）**
- 真 `immersive-ar`：需 HTTPS（或 localhost）+ Android Chrome/ARCore 或头显；宿主无 XR runtime，桌面 fallback 必须存在（3D 转盘 + AR-ish 视差）。
- 本地回归：`iwer@2.9.2`（412 KB）`installRuntime({forceInstall:true})` 实测可让 headless 报告 vr/ar 支持；three `WebXRManager` 可接同一 canon GLB。建议 v4 只交付 A/B/D，C 视 canon GLB 而定，E/F 为 v5 增长项。

## 3. 缺口与风险

- **非 canon 3D**：现有 Tripo GLB 带违禁特征（面键/横向手柄/裂纹），不能公开；canon GLB 目前不存在（零付费需程序化生成，或未来 $0.30 单视图 image_to_model）。
- **法律 gate**：bible §2.5/§11.3 明确 STL/merch/付费分发前需 trade-dress、设计专利、商标 clearance；标题 clearance 也是 open item。公开 AR/STL 都受此约束。
- **OpenTV 客户端未实测**：preserved export 省略根 `final.mp4` 的行为只在 `media opentv inspect` 验证；OpenTV 应用导入（`POST /api/projects/import?wait=1`）本机无服务可测。风险低但需 parent 决定是否保留根 `final.mp4` 副本。
- **audit_html 整文件扫描**：内联 three bundle（含 `noto`）必 FAIL；外部 `.js` 不被扫描但 HTML 仍需 `--mono` 声明与纯 JetBrains 字体；别在 HTML/JSON 里写 CJK 注释或品牌词。lineage `note` 的宿主机绝对路径需清洗。
- **check 11 对 assets/3d 的硬要求**（sidecar 必须有 `provider_task_id` + status.json 计数一致）：程序化 GLB 放 `interactive/models/`，不要直接塞 `assets/3d/`，否则 verify 失败；若未来确实要把 canon GLB 纳入 `assets/3d/`，需同步修改 `assets/spatial/status.json` 与 verify 的 sidecar 规则（由 owner 决定）。
- **磁盘**：`/fast` 仅剩 6.0 GB；本次 scratch 仅 ~40 MB（GLB 8 MB、STL 4.8 MB、bundle 等）；大文件（trailer/zip）必须在 `/home` 生成。
- **WebXR 硬件缺位**：桌面 headless 无法验证真 AR 会话；model-viewer 桌面 `canActivateAR:false`；需移动端/头显 + HTTPS 才能端到端验收。
- **工具安装记录**：无系统级安装/升级；仅为离线 PoC 在 scratch 用 `npm pack` 下载 `three@0.187.0`、`@google/model-viewer@4.4.0`、`iwer@2.9.2`（均来自官方 npm registry，未写入 repo/out/work）。

## 4. 建议执行顺序（parent）

1. 先落 **A（provenance）** + **B（monolith）**：零风险、单文件、已过 `audit_html` 与 headless 验证；跑 `audit_html` + Playwright 截图后入 `interactive/`，`verify --finalize` 刷新 manifest/SHA256SUMS。
2. 再落 **D（OpenTV v4 preserved zip）**：用程序化 canon GLB + plate jpg + heartbeat wav + trailer；`media opentv export`/`inspect`；加 `derived-lineage.json` 条目；控制 <512 MiB 且只保留一份视频。
3. **C（viewer）** 视 canon GLB 是否在 v4 生成；STL 只在 clearance 后；**E/F** 作为 `interactive/index.html`/`xr.html` 增量。
4. 若 operator 后续批准 $0.30：用单视图 plate 裁切 → `tripo-3.0 image_to_model` 产 canon GLB（dryRun 先行，记录 providerTaskId，按现有 MIME 修复路径下载），再替换 C/D 中的程序化模型。
