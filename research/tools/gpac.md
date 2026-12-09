# gpac（GPAC 框架 / `gpac` filter-session CLI）TOOL 评估 — 2026-12-09

**结论先行：optional。** 本机未安装；相对 FFmpeg n9.0.2，`gpac` 的可观察独特点不在“再做一个 muxer”，而在**自适应流 origin/校验器**（DASH/HLS 客户端、RTSP/HTTP 服务、单图组合打包）。当前“上传前单文件交付”合同不需要它，故不进核心依赖；有原生 CLI、LGPL、无鉴权/网络耦合，门禁通过。

## 0. 本地状态
- environment_observed：`command -v gpac || true` 空输出（exit 0）→ PATH 无 `gpac`，未安装。`unavailable` 仅指本机 binary，不代表能力不存在。
- 未安装、未跑 fixture 探针（本工单仅允许上述只读命令）。同包 `MP4Box` 由另一工单评估（mp4box.txt）。
- 候选版本（documented）：上游 latest tag `v26.07.0`（release 页 `datetime="2026-07-24T16:55:58Z"`，ABI 16.21）；Arch extra `gpac 1:26.07.0-3`（built 2026-10-25，last updated 2026-11-10，Installed Size 31.0 MiB，提供 `/usr/bin/gpac`、`/usr/bin/MP4Box`）。
- 安装通道（未执行）：`sudo pacman -S --needed --noconfirm gpac`。

## 1. 精确调用与产物（文件型主调用）
```
gpac -i input.mp4 -o out/live.m3u8:dual:profile=onDemand
```
输入 H.264/AAC MP4；输出 `out/live.m3u8` + `out/live.mpd` + 每质量一个 ISOBMFF 文件（onDemand 内含 `sidx`）。文档示例用 `source1 source2` 两个 rendition；单输入即单 representation。成功断言：exit 0，两清单存在且引用同一媒体文件集。当前版本 26.07.0。

同一 binary 的第二种独有面（服务型，documented）：
```
gpac rtspout:mounts=/path/to/media
```
把目录内资源暴露为 `rtsp://SERVER/RES`；文档明确这是常驻 RTSP 1.0 服务器（TCP，RTP over UDP 或 interleaved），FFmpeg 无等价的“文件目录 RTSP 服务器”。

## 2. 相对 FFmpeg n9.0.2 的独特能力（先排除伪独有）
- **CENC 加密不是独有**：FFmpeg mov/mp4 muxer 官方手册有 `encryption_scheme cenc-aes-ctr`、`encryption_key`、`encryption_kid`；Changelog 记 CENC MP4 编解码自 3.0，CENC AV1 自 8.0。GPAC 多出的是 `cbcs`/ISMA/Adobe/多 DRM XML/CPIX，与公开平台上传无关。
- **RTP hint tracks 不是独有**：FFmpeg `movflags` 含 `rtphint`（“add RTP hinting tracks to the output file”）。
- **DASH+HLS 双清单不是独有**：shaka-packager 一次调用也可产 MPD + HLS master，并共享分片模板；纯打包场景它更轻（单二进制、BSD）。
- 真正超出 FFmpeg 的窄面：
  1. 自适应流 **origin/校验器**：`dashin` 读取 MPD/HLS/Smooth，带 `algo`、`start_with`、`split_as`、`forward=file|segb|mani` 等 ABR/转发控制；`mediaserver` 是 MABR HTTP 服务器/代理；`rtspout:mounts` 是真实 RTSP 服务器。FFmpeg 能读清单，但没有这些服务端/ABR 表面。
  2. **单 filter graph 串起** 采集/reframe/加密/打包/输出（如 `gpac -i src cecrypt:cfile=drm.xml -o dest.mpd:profile=live`），无需中间文件；MP4Box 需多 session，gpac 一次完成。
  3. 包内 MP4Box 的 in-place ISOBMFF 编辑、HEIF item 创作（属另一工单，不重复计分）。

对本项目（`media render` 产单文件、平台摄取 MP4），以上均非 load-bearing。

## 3. 许可证与维护
- 上游 README：“GPAC is distributed under the LGPL v2.1 or later”，COPYING 为 LGPL 2.1；Arch 元数据写 `LGPL-2.1-only`，属轻微表述不一致。部分组件可商业授权。
- 维护活跃：v26.07.0（2026-07-24）、master `26.08-DEV`、Arch 包 2026-11-10 仍在跟进；源码 https://github.com/gpac/gpac 。
- 成本：Arch 包 31.0 MiB、28 个依赖（含 ffmpeg），比 shaka 单文件重；作为可选工具可接受，进入核心依赖则不划算。

## 4. trndsttr 判定：optional
结构硬测试通过：本地 CLI、打包路径无认证/网络、LGPL、输出为标准 MPD/m3u8/ISOBMFF，不需要客户端补丁，也不发生 schema 倒灌或层级倒置。选 `optional` 而非 `adopt`：当前合同的 remux/转码/元数据/校验已被 FFmpeg n9.0.2 全覆盖；gpac 的独有面是“自适应流服务/校验 + 目录型输出”，而 `media render` 的 artifact 契约是单文件 `path+sha256`，直接接入需要在我们侧扩展多文件 manifest——这是允许的自有扩展，但没有当前平台需求支撑。触发条件：工具链新增 DASH/HLS/CMAF 交付、本地 origin/播放验证，或“采集→加密→打包→服务”单图需求。纯打包优先 shaka-packager。

## 5. 低成本探针（未执行；binary unavailable，仅 grammar）
```
mkdir -p /fast/scratch/trndsttr-media/probes/gpac/out
ffmpeg -hide_banner -loglevel error \
  -f lavfi -i testsrc2=size=320x240:rate=25 \
  -f lavfi -i sine=frequency=440:sample_rate=48000 \
  -t 2 -c:v libx264 -preset ultrafast -pix_fmt yuv420p -c:a aac -b:a 64k \
  -movflags +faststart /fast/scratch/trndsttr-media/probes/gpac/fixture.mp4
gpac -i /fast/scratch/trndsttr-media/probes/gpac/fixture.mp4 \
  -o /fast/scratch/trndsttr-media/probes/gpac/out/live.m3u8:dual:profile=onDemand
test -s /fast/scratch/trndsttr-media/probes/gpac/out/live.m3u8 && \
test -s /fast/scratch/trndsttr-media/probes/gpac/out/live.mpd
```
预期断言（documented，非实测）：exit 0；两清单存在；`grep -oE '[^"/]+\.(mp4|m4s)'` 从两份清单提取的媒体文件名集合非空且一致（若 MPD 用 `SegmentTemplate`，退化为检查同一 BaseURL/文件名前缀）；`ffprobe -show_entries format=format_name` 分别返回 `hls`/`dash`；onDemand 媒体文件可用同包 `MP4Box -diso` 检出 `sidx`。失败首查输出目录是否需预建、`:dual`/`profile` 选项在 26.07 的精确语义。

## 6. 缺口、版本不确定与风险
- gpac.io 同页矛盾：“current GPAC release is 26.07” 与 “Even-numbered versions are stable, odd-numbered are development builds”（26.07 为奇数）；稳定/开发编号规则表述已过时或含义不同。
- README(master) 写 “Current version/Latest Release: 26.08-DEV”，与 GitHub latest tag `v26.07.0` 不一致。
- Wiki 的 MP4Box 选项页自称 “based on GPAC 2.0”，与 26.07.0 有代差；`gpac` 的 HLS 页未标版本，`dual` 语法需以 26.07 实测为准。
- 本机无 binary：exit code、stderr、输出命名、onDemand 单文件行为均未实测；本报告只能给 documented 结论。
- GPAC 对输出总是完全重写（官方 MP4Box vs gpac 页明说），不要用于大文件 in-place 编辑。
- Arch 包链接发行版 ffmpeg；若项目固定私有 ffmpeg n9.0.2，存在 libav*/插件 ABI 耦合风险。
- 目录型输出与项目单文件 manifest 不匹配，属集成期自有 schema 扩展点。

## 7. 主要来源（本会话已抓取）
1. https://wiki.gpac.io/Howtos/dash/hls/ — 章节 “Dual DASH + HLS Generation”：逐字给出 `gpac -i ... -o res/live.m3u8:dual:profile=onDemand`，并写明生成 `live.m3u8` 与 `live.mpd`、每质量单文件（onDemand 内含 `sidx`）。
2. https://gpac.io/downloads/ — “The current GPAC release is 26.07, released on 2026-07-24.” 及 nightly/stable 政策段。
辅助核对：https://github.com/gpac/gpac/releases/tag/v26.07.0（ABI 16.21）；https://archlinux.org/packages/extra/x86_64/gpac/（版本/许可/体积/依赖）；https://raw.githubusercontent.com/gpac/gpac/master/README.md（LGPL 2.1+、26.08-DEV）；https://wiki.gpac.io/Filters/rtspout/（“Server mode”）；https://wiki.gpac.io/Filters/dashin/、https://wiki.gpac.io/Filters/mediaserver/；https://ffmpeg.org/ffmpeg-formats.html（mov muxer 的 `encryption_scheme`/`rtphint`，用于排除伪独有）。

## 8. 目录合并提示
```json
{"id":"gpac","binary":"gpac","version":"26.07.0","license":"LGPL-2.1-or-later","verdict":"optional","install":"sudo pacman -S --needed --noconfirm gpac","provides":["/usr/bin/gpac","/usr/bin/MP4Box"],"unique":"adaptive-streaming origin/validator (dashin/mediaserver/rtspout) + dual-manifest packaging; not unique: CENC, RTP hint, pure dual packaging","trigger":"adaptive delivery/origin/validation or combined capture-encrypt-package-serve graph; not the single-file render path"}
```
