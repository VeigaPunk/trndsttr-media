# opentimelineio (OTIO) — TOOL 侦察

标签：`documented` 官方文档；`environment_observed` 本机二进制/包清单；`empirically_tested` **无**（本项只允许只读版本探测，未生成 fixture、未转换文件）；`unavailable` 本机缺失的能力。

## 0. 结论

**verdict: optional**（非 adopt）。它是唯一能与 FFmpeg n9.0.2 互补的“编辑决策（editorial cut）数据层”：本地、离线、Apache-2.0、无认证/网络，消费其原生 `.otio` 即可，不需要为它改我方 schema；但当前 wave 的探针/编码/字幕/响度/封装各条线都不消费剪辑表，且本机 Arch 构建只带 3 个原生 adapter（EDL/FCP/AAF 插件未装），其独有价值尚未被任何条目触发。触发条件：出现“导入/导出 EDL、FCP XML、AAF 或做 cut-list 一致性校验”的需求时才纳入，且不得成为核心路径硬依赖。

## 1. 精确调用与产物

本机（`environment_observed`）：
```
$ otioconvert --version
OpenTimelineIO version: 0.18.1
```
`/usr/bin/otioconvert`、`/usr/bin/otiostat`，另随包有 `otiocat`、`otiopluginfo`、`otiotool`（Arch 包文件清单）。`python3 -c "import opentimelineio"` 亦为 0.18.1。上面这三次均为只读版本探测，未写文件。

当前可直接运行（仅内置 adapter `otio_json`/`otiod`/`otioz`）：
```
otioconvert -i in.otio -o out.otioz
otiostat in.otio
```
参数语法见源码 `console/otioconvert.py`：`-i/-o` 输入输出，`-I/-O` 强制指定输入/输出 adapter，`-a key=value` 传给输入 adapter，`-A key=value` 传给输出 adapter，`-T 0,1` 选轨，`--begin/--end "VALUE,RATE"` 裁剪。

装入 `OpenTimelineIO-Plugins` 后才是价值调用：
```
otioconvert -i edit.edl -o edit.otio -I cmx_3600 -a rate=25
otioconvert -i edit.otio -o edit.edl -O cmx_3600 -A rate=25 -A style=premiere -A reelname_len=8
```
产物：`.otio`（JSON 时间线）、`.otioz`（zip，内含 `content.otio` + 媒体，见 `adapters/otioz.py`）、`.otiod`（目录包）。

## 2. 相对 FFmpeg 的唯一生态位

不是编解码/封装能力，而是 FFmpeg 完全没有的**编辑时间线模型**：
- 有类型的 `RationalTime/TimeRange`（opentime）、record/source 时间码、reel、marker、transition、linear speed effect、CDL、image sequence reference（cmx_3600 adapter 能力矩阵：单视频轨 ✔、音频轨 ✔、gap ✔、marker ✔、transition ✔、CDL ✔、线性变速 ✔；多视频轨 ✖、嵌套 ✖、音视频 effect ✖）。
- adapter 层可在 CMX3600 EDL、FCP7 XML、AAF、FCPX XML、xges、svg 之间转换；FFmpeg 无任何对应 adapter，`-f concat` 只是文件列表（`inpoint/outpoint`），不是 SMPTE 258M EDL，也无 AAF/FCP XML/OTIO 读写。
- `otiotool` 提供 `--trim/--stack/--concat/--flatten/--video-only/--only-clips-with-name/--relink-by-name` 等时间线运算；`otiostat` 做结构校验（schema、轨道数、轨长一致性、最深嵌套、clip 数、总时长及其时间码）。没有 shell 单行能等价复现“按 SMPTE 258M 解析 EDL 并得到带转场的结构化时间线”。

## 3. 许可与维护

Apache-2.0（PyPI classifier、Arch `licenses`、`LICENSE.txt`）。ASWF 项目，源码 https://github.com/AcademySoftwareFoundation/OpenTimelineIO 。README `DEVELOPMENT STATUS` 自述“mature framework widely deployed… API considered stable”，支持 VFX platform 2023–2027、Python 3.9–3.15。PyPI 最新版 0.18.1，与本机一致；`OpenTimelineIO-Plugins` 有匹配的 0.18.1。0.16 之后 adapter 外置为独立仓库，需版本配对。

## 4. trndsttr 结构适配

硬测试“它服务我们，还是我们迁就它”：**通过**。它是纯本地库/CLI，无账号、无网络、无遥测，失败模式可枚举（解析异常）；我们只把它当“派生的交换格式生产者/消费者”，SSoT 仍在我方，不存在层级倒置或客户端补丁。反例面：它不是媒体处理器（README `Overview`: “not a container format for media”），不替代 FFmpeg；若拿它当渲染/转码层就是错位。

## 5. 低成本探针（设计，未执行）

原生往返（本机即可，秒级）：
```
cd /fast/scratch/trndsttr-media/probes
python3 - <<'PY'
import opentimelineio as otio
r = otio.opentime.RationalTime
tl = otio.schema.Timeline(name="probe")
tr = otio.schema.Track(kind=otio.schema.TrackKind.Video)
tl.tracks.append(tr)
tr.append(otio.schema.Clip(name="A", source_range=otio.opentime.TimeRange(r(0,25), r(50,25))))
tr.append(otio.schema.Clip(name="B", source_range=otio.opentime.TimeRange(r(10,25), r(25,25))))
otio.adapters.write_to_file(tl, "probe.otio")
PY
otiostat probe.otio
```
断言：`otiostat` 输出含 `number of clips` = 2、`total duration` = `75/25`（3 秒）、`Tracks are the same length` = True；再跑 `otioconvert -i probe.otio -o probe_rt.otio`，退出码 0，`otiostat probe_rt.otio` 数值相同。注意 `.otioz` 不在此探针内：`otioz.py` 文档说明默认 `media_policy=error_if_not_file`，MissingReference 会报错，需先有真实本地媒体。

EDL 探针（需先装插件；未执行，失败先核对 EDL 行格式与 rate）：
```
printf 'TITLE: probe\n001  AX       V     C        00:00:00:00 00:00:02:00 01:00:00:00 01:00:02:00\n' > probe.edl
otioconvert -i probe.edl -o probe_from_edl.otio -I cmx_3600 -a rate=25
otiostat probe_from_edl.otio
```
断言：clip 数 1、总时长 `50/25`。

## 6. 主源（本次会话已读）

1. https://github.com/AcademySoftwareFoundation/OpenTimelineIO/blob/main/README.md — `DEVELOPMENT STATUS`（成熟、API 稳定）、`Overview`（interchange format，非媒体容器）、`Adapter Plugins`（0.16 后 adapter 外置，需 `OpenTimelineIO-Plugins` 匹配版本）、`License`。
2. https://opentimelineio.readthedocs.io/en/latest/tutorials/adapters.html — `Built-In Adapters`（仅 otio_json/otiod/otioz）与 `Batteries-Included Adapters`（AAF、cmx_3600、fcp_xml、svg、xges 等）。

交叉核对（非主线引用）：https://archlinux.org/packages/extra/x86_64/opentimelineio/files/ ；https://pypi.org/project/OpenTimelineIO/ ；能力矩阵 https://github.com/OpenTimelineIO/otio-cmx3600-adapter 。

## 7. 缺口、风险、未解

- **本机只装核心**：Arch `opentimelineio 0.18.1-3` 文件清单仅有 `otio_json/otiod/otioz` 三个 adapter；`--version` 只打印核心一行、无插件行（推断：无第三方 adapter 注册）。因此 `-I cmx_3600` 现在会失败（`unavailable`，未实测报错文本）。EDL/FCP/AAF 需 `OpenTimelineIO-Plugins==0.18.1`，安装路径须独立 venv/uv tool，不能装进系统 python3.14；会引入 `python-aaf2` 等依赖。
- 版本配对：核心与插件各自发版，跨版本（如核心 0.18.1 + 插件 0.17.0）不受支持。
- EDL 往返有损：单视频轨、无嵌套、无 effect；多轨 stack 会被压平或拒绝。作为“读入甲方剪辑表”足够，作为“编辑工程备份”不够。
- 无渲染/转码/探测媒体事实能力：必须与 FFmpeg/ffprobe 组合，OTIO 只给 cut 与引用。
- 未验证：`otiopluginfo` 实际列出内容、`otiotool --flatten` 在真实多轨工程上的行为、AAF 适配器对本机 `python-aaf2` 版本兼容性。均为 `unavailable`/未测，不作结论。
- 判定边界：`optional` 意味着“需要就装、不需要不引入”；若未来仅需 EDL 解析，先评估 200 行自写解析器是否更可控——OTIO 的优势只在需要多格式互转与时间码/转场/变速语义时成立。
