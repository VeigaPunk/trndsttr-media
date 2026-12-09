# MP4Box（GPAC）TOOL 评估 — 2026-12-09

## 0. 本地状态
- environment_observed：`command -v MP4Box` 无输出，同包 `gpac` 亦无输出 → 未安装。`unavailable` 只指本机无 binary，不代表能力不存在。
- 未安装、未运行 fixture 探针（本工单仅允许上述只读探测）。
- 候选版本（documented）：Arch `gpac 1:26.07.0-3`（build 2026-10-25，last updated 2026-11-10），包内含 `/usr/bin/MP4Box`，Installed Size 31.0 MiB；上游 GitHub latest release `v26.07.0`（页面显示 24 Jul，2026），ABI 16.21。README 标 `26.08-DEV`（master），与 latest release 存在版本字符串漂移。

## 1. 精确调用与产物
真正值得评估的调用（box 级诊断，FFmpeg 无等价）：
```
MP4Box -diso -std input.mp4 > boxes.xml
MP4Box -udta 0:type=test:str=probe input.mp4
MP4Box -dump-udta test input.mp4
```
输入普通 MP4；输出为 IsoMedia box 树 XML（stdout）、被重写的 MP4、udta 回读内容（stdout）。
风险（documented）：MP4Box 默认 “rewrites the input file”；生产调用必须 `-out` 或先复制，绝不能直接指向源素材。
与 FFmpeg 重叠的代表调用（不构成采用理由）：
```
MP4Box -hint -out hinted.mp4 input.mp4
MP4Box -sdp hinted.mp4
```

## 2. 相对 FFmpeg n9.0.2 的独特能力
先纠正常见误判：RTP hint tracks 不是 MP4Box 独有。FFmpeg mov muxer 的 `movflags` 含 `rtphint`（官方格式文档：“add RTP hinting tracks to the output file”），另有 `rtpflags`。`-hint` 只是参数更细（`-mtu`、`-multi`、`-sdp`、`-drtp`），不属于独有类别。

真正超出 FFmpeg 的窄缝：
- ISOBMFF box 树 XML dump：`-diso`/`-disox`/`-dxml` 输出完整 box 结构；ffprobe 只到 stream/format 层，未发现等价选项。
- 任意 udta/box 手术：`-udta`（4CC + str/base64/box 文件）、`-patch`（按文件打 box 补丁）、`-comp`（替换压缩 box 类型）、`-topcount`/`-topsize`。FFmpeg 只能写已知 metadata key。
- 精确无重编码切分：`-splitf` 用 edit list 做到 “exactly the specified range”，而 `ffmpeg -ss/-to -c copy` 受关键帧约束；但 edit list 在平台侧常被忽略（判断），上传场景通常宁可重编码，价值有限。
- 其余（`-add`/`-cat`、`-dash`、`-itags`、CENC）与 FFmpeg concat/dash/metadata/`-encryption_scheme` 大面积重叠。

结论：存在“MP4 结构取证 / 原子级修补”这一可观察窄缝；但对本项目（平台上传前的转码、缩略图、元数据、分片）没有 load-bearing 缺口。

## 3. 许可证与维护
- LGPL-2.1-or-later（上游 README：“LGPL v2.1 or later”，COPYING 为 LGPL 2.1）；Arch 元数据写 `LGPL-2.1-only`，属轻微表述不一致。
- 维护活跃：gpac/gpac 持续发版（26.07.0、26.02.0、2.4…），年.月版本号；Arch 打包在 2026-10 仍跟进。

## 4. trndsttr 判定：optional
结构适配通过：本地 CLI、无认证/网络、LGPL、可直接脚本化，不触发 red flag（无需客户端补丁）。
但选 `optional` 而非 `adopt`：上传工具链已确认的需求由 FFmpeg n9.0.2 全覆盖；引入 MP4Box 只增加第二个 muxer、31 MiB 依赖面与“默认原地重写”的误用风险，不换取 vendor 原生能力。建议仅作离线诊断候选（box 树审计、畸形 udta 修补），不进 pipeline 依赖图；若采用，固定 `-out` 并 pin 版本。

## 5. 探针（未执行；binary unavailable）
fixture：
```
mkdir -p /fast/scratch/trndsttr-media/probes
ffmpeg -v error -f lavfi -i testsrc2=size=320x240:rate=25 \
  -f lavfi -i sine=frequency=440:sample_rate=48000 -t 1 \
  -c:v libx264 -pix_fmt yuv420p -c:a aac \
  /fast/scratch/trndsttr-media/probes/mp4box-fixture.mp4
MP4Box -diso -std /fast/scratch/trndsttr-media/probes/mp4box-fixture.mp4 \
  > /fast/scratch/trndsttr-media/probes/mp4box-boxes.xml
grep -q 'ftyp' /fast/scratch/trndsttr-media/probes/mp4box-boxes.xml
grep -q 'moov' /fast/scratch/trndsttr-media/probes/mp4box-boxes.xml
cp /fast/scratch/trndsttr-media/probes/mp4box-fixture.mp4 \
  /fast/scratch/trndsttr-media/probes/mp4box-udta.mp4
MP4Box -udta 0:type=test:str=probe /fast/scratch/trndsttr-media/probes/mp4box-udta.mp4
MP4Box -dump-udta test /fast/scratch/trndsttr-media/probes/mp4box-udta.mp4
```
预期断言（documented，非实测）：XML 含 ftyp 与 moov 节点；`-dump-udta` stdout 回读 `probe`。失败首查 4CC、引号与版本差异。

## 6. 缺口与风险
- 文档页自称 “based on GPAC 2.0”，与 26.07.0 有代差；`-patch` 等长尾选项可能变化。
- README `26.08-DEV` 与发布版 `26.07.0` 不一致。
- 默认原地改写输入是真实破坏面。
- 未实测：本机无 binary，无法给出 `MP4Box -version` 与 XML schema 稳定性结论；documented 不等于 empirically_tested。
- Arch 包依赖 ffmpeg 等 28 项，存在系统升级耦合。

## 7. 主要来源（本次会话已读）
1. https://wiki.gpac.io/MP4Box/MP4Box/ — “Delivery Setup”（`-hint`/`-inter`）、“Content Packaging”（`-add`/`-rem`）。
2. https://wiki.gpac.io/MP4Box/mp4box-dump-opts/ — “File Dumping”（`-diso`/`-dxml`/`-dump-udta`）、“File splitting”（`-splitf` 精确 edit list）。
对照：https://ffmpeg.org/ffmpeg-formats.html mov muxer `movflags` 段（`rtphint`）。
版本/许可证元数据：https://archlinux.org/packages/extra/x86_64/gpac/ ；https://github.com/gpac/gpac README “GPAC Introduction”。

置信度：版本、许可、选项语义为高（官方页面直读）；“独有性”判断为中（基于 FFmpeg 官方格式文档的对比，未做本机 binary 对照）。未验证波次，交由 parent 集成。
