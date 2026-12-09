## 环境探测（只读，2026-12-09）

| 命令/对象 | 观测结果 |
|---|---|
| `command -v melt` | `/usr/bin/melt`（`melt 7.42.0`，Arch 包 `mlt 7.42.0-1`，LGPL-2.1-only） |
| `command -v otioconvert otiocat` | 均存在；`opentimelineio 0.18.1`（Arch 包 `opentimelineio 0.18.1-3`） |
| `otioconvert -h` 的 `Available adapters` | 仅 `['otio_json', 'otioz', 'otiod']` |
| `command -v ges-launch-1.0` | MISSING；`gst-inspect-1.0 ges` → `No such element or plugin 'ges'` |
| `pacman -Si gst-editing-services` | `extra 1.28.8-1`，`Licenses: LGPL-2.1-or-later`（可安装，但本次契约禁止安装） |
| `gst-launch-1.0 --version` | GStreamer 1.28.8 |
| `command -v losslesscut` | MISSING（`~/.local/bin` 无、flatpak 无） |
| `python3 -c 'import moviepy'` | `ModuleNotFoundError: No module named 'moviepy'` |
| `ffmpeg -version` | `ffmpeg version n9.0.2`（基线） |
| node（fnm default） | `v24.23.0` / npm `11.21.3`；Remotion 未安装 |
| `melt -query producers` | 有 `avformat`、`xml`、`xml-string`、`qimage`；**无 `otio`**；`/usr/lib/mlt-7/` 无 OTIO 模块 |

---

## 事实表

| 工具/能力 | 官方 CLI/API 表面 | 输入 → 输出 | 无头 | 许可 | 维护状态（截至 2026-12-09） | 证据等级 | 与 FFmpeg 基线/本地契约的可测差异 |
|---|---|---|---|---|---|---|---|
| **MLT / melt** | `melt [options] producer...`，`-consumer avformat:out.mp4`、`-consumer xml:proj.mlt`、`-query`、`-serialise`（[melt 文档](https://www.mltframework.org/docs/melt/)） | 任意 MLT producer（avformat/图片/XML）→ avformat 编码输出或 MLT XML；多轨、转场、滤镜 | 是（纯 CLI；SDL 仅用于预览） | LGPL-2.1（[仓库元数据](https://github.com/mltframework/mlt)） | **7.42.0**（2026-10-03 发布；仓库 2026-12-08 仍有提交），活跃 | documented + environment-observed + **empirically-tested** | 提供“可序列化多轨时间线工程 + 属性关键帧”，FFmpeg filtergraph 无项目文件互操作；编码仍走 avformat/FFmpeg 库 |
| **OpenTimelineIO** | `otioconvert -i in -o out [-I/-O adapter]`、`otiocat`、Python API（[otioconvert 文档](https://opentimelineio.readthedocs.io/en/latest/api/python/opentimelineio.console.otioconvert.html)） | OTIO JSON ↔ `otioz`/`otiod` 包；插件可扩展 AAF/EDL/FCP XML/xges | 是（纯 Python CLI） | Apache-2.0（[仓库](https://github.com/AcademySoftwareFoundation/OpenTimelineIO)） | **0.18.1**（2025-11-09；release 仍标 “Beta 18.1”；仓库 2026-12-03 有提交），活跃但版本号仍 beta | documented + environment-observed + **empirically-tested** | **不做渲染/编码**，只交换剪辑表；这是 FFmpeg 完全没有的能力（但需要 NLE adapter 才有实际价值） |
| **GStreamer Editing Services** | `ges-launch-1.0 +clip/+effect/+title/set-*`、`--load/--save` 工程、`-o` 渲染、`-f/-e` 编码 profile（[ges-launch 文档](https://gstreamer.freedesktop.org/documentation/tools/ges-launch.html)） | 任意 GStreamer 可解码媒体 → 编码文件；GES 工程文件（`--load/--save`，OTIO 文档称 xges） | 是（`-o` 渲染；播放才需显示） | LGPL（[GES 首页](https://gstreamer.freedesktop.org/documentation/gst-editing-services/index.html)）；Arch 包 `LGPL-2.1-or-later` | 随 GStreamer **1.28.9**（2026-11-06）；本机未装 `gst-editing-services` | documented + environment-observed（缺失）；**unavailable**（无法实测） | 与 MLT 同类（多轨/图层/效果/GStreamer 插件）；生态与工程格式使用面弱于 MLT；无可测的 FFmpeg 独有能力 |
| **Remotion** | `npx remotion render <entry> <composition> <out>`；`--props/--codec/--crf/--frames/--sequence/--concurrency/--browser-executable`（[render 文档](https://www.remotion.dev/docs/cli/render)）；`npx remotion still`（[still](https://www.remotion.dev/docs/cli/still)） | React/TS 工程 + 素材 → MP4/WebM/MKV/TS/GIF/MP3/AAC/WAV/ProRes、静帧、图像序列 | 是（默认 Chrome Headless Shell；首次渲染下载浏览器，[文档](https://www.remotion.dev/docs/miscellaneous/chrome-headless-shell)） | **自定义两级许可**（非 OSI）：个人/≤3 人公司/非营利免费；否则 Company License（[LICENSE.md](https://github.com/remotion-dev/remotion/blob/main/LICENSE.md)、[定价](https://www.remotion.dev/docs/license/pricing)） | **4.0.549**（2026-12-07），每周级发布，非常活跃 | documented（未安装，禁止 npx 下载，无法实测） | 唯一能渲染 DOM/CSS/React 动效（`interpolate()` 关键帧，[文档](https://www…
| **MoviePy** | Python API（`from moviepy import *`）；无独立 CLI（[v2 迁移指南](https://zulko.github.io/moviepy/getting_started/updating_to_v2.html)） | 任意 ffmpeg 可读媒体 → ffmpeg writer 输出；逐帧 numpy 合成 | 是（需 ffmpeg，[安装文档](https://zulko.github.io/moviepy/getting_started/install.html)） | MIT（[LICENCE.txt](https://github.com/Zulko/moviepy/blob/master/LICENCE.txt)） | **2.2.1**（2025-05-21；仓库 2026-08-26 有提交），节奏偏慢 | documented + environment-observed（未安装）；**unavailable**（无法实测） | 纯 ffmpeg 封装 + Python 逐帧编程；性能/内存不如 filtergraph；无 FFmpeg 缺失的媒体能力 |
| **LosslessCut** | `LosslessCut [options] [files]`、`--settings-json`、`--keyboard-action`、`--http-api`（[CLI 文档](https://losslesscut.app/docs/cli)）；`POST /api/action/:action`、`/api/await-event/export-complete`（[HTTP API](https://losslesscut.app/docs/api)） | 任意 ffmpeg 可读媒体 → 流拷贝剪切/容器转换；`.llc` 分段工程 | **否**（Electron GUI；CLI/HTTP 只是遥控运行中的 GUI，官方未提供 headless 模式） | GPL-2.0-only（[package.json](https://github.com/mifi/lossless-cut)） | **3.70.3**（2026-12-07），非常活跃 | documented + environment-observed（缺失）；**unavailable**（无法实测） | 本质是 ffmpeg stream copy + 关键帧感知剪切/实验性 smart cut（[features](https://losslesscut.app/docs/features)）；FFmpeg `-c copy` 已覆盖，且我们无 GUI |

---

## 实测记录（tier = empirically-tested）

工作目录仅用 `/fast/scratch/mediarecon/s3edit`，未触碰仓库。

1. **MLT 无头渲染 + MLT XML + 关键帧**
   - 生成两段 320×240@24、2s 的 `a.mp4`/`b.mp4`（ffmpeg lavfi）。
   - 手写 `project.mlt`：两个 producer、两个 playlist、`tractor` + `luma` 转场 + `brightness` 滤镜关键帧 `level=0=0;24=1;47=0`。
   - `melt project.mlt -consumer avformat:out.mp4 vcodec=libx264 acodec=aac preset=ultrafast`
   - 结果：`ffprobe` 显示 `video nb_frames=48`、`audio nb_frames=95`、`duration=2.005333` → **MLT XML 可直接作为无头渲染输入，关键帧属性生效**（画面亮度按 0→1→0 变化，未逐帧比对，仅确认渲染成功且时长/帧数正确）。
   - 另测 `melt a.mp4 b.mp4 -mix 12 -mixer luma -consumer xml:rt.mlt`：生成的 `rt.mlt` 含 4 个 `<tractor|<transition|<playlist` 结构标签，服务为 `avformat`、`luma` → **melt 可作为 MLT XML 生成器（工程序列化）**。
   - 运行时告警：`libmltmovit.so`、`libmltrtaudio.so` 缺失（可选模块），不影响 avformat 渲染。

2. **OTIO 核心 adapter 往返**
   - Python 创建含 2 clip + 1 gap 的 `t.otio`。
   - `otioconvert -i t.otio -o t.otioz` → OK；`otiocat t.otioz` 输出 Timeline JSON；`otioconvert -i t.otioz -o back.otio` → OK。
   - `otioconvert -i t.otio -o t.fcpxml` → `NoKnownAdapterForExtensionError: No adapter for suffix 'fcpxml'`。
   - 结论：本机 OTIO **只有原生三种 adapter**；AAF/EDL/FCP XML/xges 等需另装 `OpenTimelineIO-Plugins`（[官方 adapters 文档](https://opentimelineio.readthedocs.io/en/latest/tutorials/adapters.html) 明确列出），本地不可用。

3. **GES / MoviePy / LosslessCut / Remotion**：均未安装，契约禁止安装/下载，故只能给 documented 或 unavailable，不能给“可用”结论。

---

## 逐工具裁决（是否有资格进入 FFmpeg 之外的槽位）

- **MLT / melt：✅ 条件性入选（唯一现实候选）**
  - 精确niche：**可序列化的多轨时间线工程（MLT XML）+ 每属性关键帧（`0=0;24=1`，支持离散 `|`、线性 `=`、Catmull-Rom `~`，[propertyanimation](https://www.mltframework.org/docs/propertyanimation/)）+ 无头 CLI 渲染**。FFmpeg filtergraph 能表达同等画面，但没有“可被 NLE 打开/编辑的工程文件”，也没有 melt 这种“工程文件即渲染输入”的稳定契约。
  - 本地契约契合：`melt` 已装、纯 CLI、无头、LGPL-2.1、活跃维护；MLT 官方首页点名 Shotcut 为其应用。
  - 限制（必须写进 playbook）：melt 官方自述是 MLT 的**测试工具**、“命令行错误检查很弱”；MLT XML 是 MLT 私有格式，不是行业标准；本机无 OTIO 桥接。
- **OpenTimelineIO：⚠️ 窄槽位（仅交换层，非渲染/编码）**
  - 精确niche：剪辑表（cut list）在 NLE 之间的规范化交换；OTIO JSON 是稳定 schema，`otioz/otiod` 可打包媒体引用。
  - 但本机只有原生 adapter；没有 AAF/EDL/FCP XML 就等于没有实际互操作价值。若 playbook 需要与 Resolve/Premiere/AAF 交换，则装 `OpenTimelineIO-Plugins` 后入选；否则不入选。
  - 注意 release 仍标 Beta（0.18.1），API 稳定性需按 beta 对待。
- **GStreamer Editing Services：❌ 不入选**
  - 能力与 MLT 重叠（多轨/图层/效果/工程文件），但生态、工程格式使用面、可维护性均不占优；本机还需额外安装 `gst-editing-services`。没有 FFmpeg 或 MLT 缺失的可测能力。
- **Remotion：⚠️ 条件性窄槽位（仅 DOM/CSS/React 动效）**
  - 精确niche：浏览器渲染的 HTML/CSS/DOM 动效、数据驱动模板（`--props`）、React 组件化图形；FFmpeg 的 `drawtext`/ASS/overlay 无法等价表达 CSS 布局、字体排版、spring 动效。
  - 代价与门槛：Node + 首次渲染下载 Chrome Headless Shell（需网络，离线要预跑 `npx remotion browser ensure`）；自带精简 FFmpeg（v4 起内置，codec 限于 H.264/H.265/VP8/VP9/ProRes 等）；**许可是决定性的**——个人/≤3 人公司/非营利免费，否则 Company License（Automators `$0.01/render`、最低 `$100/月`；Creators `$25/seat/月`；Enterprise 起 `$500/月`），且从 5.0 起渲染 telemetry 强制（[licensing](https://www.remotion.dev/docs/licensing)）。若我们实体超过 3 人或做对外视频产品，这不是“免费工具”。
- **MoviePy：❌ 不入选**
  - v2 破坏性变更（`moviepy.editor` 移除、`set_*`→`with_*`、effects 类化、`resize`→`resized`、TextClip 需字体路径、移除 ImageMagick 依赖）。它只是 ffmpeg 的 Python 封装；逐帧 numpy 合成在长视频上内存/速度都劣于 filtergraph，且无 FFmpeg 缺失的媒体能力。
- **LosslessCut：❌ 不入选**
  - Electron GUI，官方**没有 headless 模式**；CLI/HTTP API 都标注 experimental，且只是遥控已运行的 GUI。核心能力是 ffmpeg stream copy + 关键帧感知剪切 + 实验性 smart cut，FFmpeg `-c copy`/`-ss` 已覆盖；GPL-2.0 还会污染链接。对 CLI-first、无 GUI 的本地契约不成立。

---

## 缺口 / 未验证

1. **GES 未实测**：`ges-launch-1.0` 与 `ges` 插件均缺失；`gst-editing-services 1.28.8-1` 仅在 `extra` 可安装。其“无头渲染、xges 工程、GstEncodingProfile 输出格式”目前只有 documented，没有 empirically-tested。
2. **MoviePy 未实测**：未安装；2.2.1 的运行时行为、ffmpeg 7/9 兼容性、TextClip 字体行为均未验证（仅官方迁移文档 + PyPI 元数据）。
3. **Remotion 未实测**：契约禁止 npx 下载；首次渲染的 Chrome Headless Shell 下载、离线可用性、实际渲染耗时/画质均未验证。
4. **LosslessCut 未实测**：未安装；headless 能力官方无说明，“需要显示环境”是 [INFERENCE]；HTTP API 的稳定性/并发行为未知。
5. **OTIO NLE adapter 往返质量未知**：本地仅有 `otio_json/otioz/otiod`；`OpenTimelineIO-Plugins` 提供的 AAF/cmx3600/fcp_xml/xges 等未安装、未测。
6. **MLT↔OTIO 桥接未知**：本机 MLT 无 `otio` producer/module；未找到并验证官方 MLT-OTIO 适配器（OTIO 文档中的 `xges` adapter 指向 GES，不是 MLT）。
7. **MLT XML 跨应用/跨版本兼容性未测**：Shotcut/Kdenlive 对本机 7.42.0 生成的 XML 的实际加载行为未知。
8. **Remotion 许可适用性未决**：取决于我们实体的员工数、是否对外提供视频产品；这是业务/法务输入，不是工具能回答的。GitHub 将其许可标为 `NOASSERTION`，不能按 MIT/Apache 处理。
9. **Remotion 5.0 迁移风险**：官方明确 5.0 起 Automators 的 telemetry 强制、Enterprise 才能 opt-out（月最低 $500），若我们依赖它需锁定 4.x 或接受该条款。
