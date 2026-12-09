# gstreamer · 工具评估（trndsttr-media TOOL lane，2026-12-09）

本卡唯一允许的本地探测是 `gst-launch-1.0 --version`；未安装、未改配置、未运行 fixture。

## 1. 版本 / 许可 / 维护
- 本机 `gst-launch-1.0 --version`，exit 0（environment_observed）：
```
gst-launch-1.0 version 1.28.8
GStreamer 1.28.8
https://www.archlinux.org/
```
- 官方当前 stable：1.28.9（2026-11-06 发布；1.28.0 于 2026-01-27），开发系列 1.29.2（documented，releases 页）。
- 许可：官网明确 "released under the LGPL"；1.x API/ABI 自 2012 稳定（documented，首页）。部分插件受外部库约束（如 x264enc→GPL libx264，与 FFmpeg libx264 同类约束）[INFERENCE]。
- 源码/维护：https://gitlab.freedesktop.org/gstreamer/gstreamer （首页显示 12 个月 3,825 MR、327+ contributors，2026-11-25 数据，documented）。

## 2. 精确 CLI 调用（语法 documented；本卡未执行）
与仓库上传准备同型的文件转码：
```
gst-launch-1.0 -e mp4mux name=m ! filesink location=/path/out.mp4 \
  filesrc location=/path/in.mp4 ! qtdemux name=d \
  d.video_0 ! queue ! avdec_h264 ! videoconvert ! x264enc speed-preset=veryfast bitrate=7000 ! h264parse ! queue ! m. \
  d.audio_0 ! queue ! avdec_aac ! audioconvert ! audioresample ! avenc_aac bitrate=128000 ! queue ! m.
```
输入 in.mp4 → 输出 out.mp4。`-e/--eos-on-shutdown` 在 Ctrl-C 时强制 EOS，因 mp4mux/qtmux 未 finalize 的文件不可读（文档 Options 节明示）。插件依赖：mp4mux/qtdemux（good）、avdec_h264/avdec_aac/avenc_aac（gst-libav）、x264enc（ugly）、videoconvert/audioresample（base）。上述插件是否随本机安装**未验证**（只有 CLI 二进制被证实）。

## 3. 相对 FFmpeg 的独特能力
- 唯一硬差异：`webrtcbin`（plugin `webrtc`，Package "GStreamer Bad Plug-ins"）实现 W3C peerconnection API 子集：offer/answer、SDP、DTLS/ICE、data channel、双向收发（documented）。FFmpeg 面向文件/协议，CLI 没有可编程 WebRTC 对等端点（[INFERENCE]，本会话未测 FFmpeg 侧）。
- 但这不是 CLI 能力：需要自写 signaling 应用（C/Python/Rust）驱动，`gst-launch` 只能跑静态图。
- **文件转码/上传准备路径：无独特能力。** 上游在 gst-launch 文档 Description 明确写 "primarily a debugging tool. You should not build applications on top of it."，并建议改用 `gst_parse_launch()` 写应用。重叠项（解码/编码/封装、硬件加速、VMAF）均由 FFmpeg 基线覆盖。

## 4. trndsttr verdict: optional
结构理由：本地、无认证/网络、无 schema 或 SSoT 层级倒置，作为旁路可选工具通过 hard test（用其原生能力即可，无需补丁）；但核心转码路径已由 FFmpeg 覆盖，且把 gst-launch 当生产 CLI 需自写应用 = 适配工具，故不进入 load-bearing surface。若未来需要"可编程 WebRTC/实时低延迟端点"，可升级 adopt（native webrtcbin，无需客户端补丁）。

## 5. 可复现小探针（未执行，待父级授权）
```
gst-launch-1.0 -e videotestsrc num-buffers=30 ! video/x-raw,width=320,height=240,framerate=30/1 ! x264enc speed-preset=ultrafast ! h264parse ! mp4mux ! filesink location=/fast/scratch/trndsttr-media/probes/gst-smoke.mp4
ffprobe -v error -show_entries stream=codec_name,width,height -of csv=p=0 /fast/scratch/trndsttr-media/probes/gst-smoke.mp4
```
期望断言：exit 0；文件非空；ffprobe 输出 `h264,320,240`（时长约 1s）。当前状态：未测试，无 empirically_tested 证据。

## 6. 主要来源（2026-12-09 读取）
- [primary] https://gstreamer.freedesktop.org/documentation/tools/gst-launch.html — Description（debugging tool）、Options（`-e`）、Pipeline Description（`!`/caps/bin 语法）。
- [primary] https://gstreamer.freedesktop.org/documentation/webrtc/index.html — webrtcbin 层级、Plugin/包、Pad、DTLS/ICE 说明。
- [required source] https://gitlab.freedesktop.org/gstreamer/gstreamer
- [aux] https://gstreamer.freedesktop.org/releases/ — "Latest stable release: 1.28.9 … 6 November 2026"；https://gstreamer.freedesktop.org/ — LGPL 与 live/WebRTC 定位。

## 7. 缺口与风险
- 插件集未验证：拥有 gst-launch 不等于已装 good/bad/ugly/libav；webrtcbin、x264enc 可能缺失（未观测，不是 unavailable 结论）。
- 未跑 fixture：无实测；版本 1.28.8 落后 stable 1.28.9 一个补丁级。
- gst-launch 与 FFmpeg 心智模型不同（request pad `m.`、caps filter、`-e`），脚本化易错；上游不建议作为应用接口。
- x264enc 暴露码控旋钮少于 FFmpeg libx264（CRF 需 option-string 之类）[INFERENCE]；质量/码率参数需逐项对照。
