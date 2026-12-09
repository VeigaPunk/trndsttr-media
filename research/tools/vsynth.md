# vsynth / VapourSynth + vspipe — TOOL 评估

**结论: optional（有条件）。** 本机已装且可执行，但核心插件只能造 BlankClip，不能解码媒体；价值不在编解码，而在“Python 逐帧、可随机取帧的滤镜图”。基线转码/封装仍归 FFmpeg。

## 环境观测（environment_observed）
- `vspipe --version` → `VapourSynth Video Processing Library ... Core R80`，`API R4.3`。
- `python3`（3.14.8）`import vapoursynth` 成功：`core_version R80`、`num_threads 32`、`max_cache_size 15490`。
- 已装插件仅核心 3 个命名空间：`resize`（8 函数）、`std`（82，含 `FrameEval`/`ModifyFrame`/`Expr`/`Lut`）、`text`（5）。**无 bestsource/ffms2/mvtools**。
- `ffmpeg n9.0.2` 配置含 `--enable-vapoursynth`；`ffmpeg -formats` 有 `D vapoursynth`；`ffmpeg -h demuxer=vapoursynth` 正常，唯一选项 `max_script_size`（默认 1048576）。
- Arch `extra`：`vapoursynth 80-1`；可另装 `vapoursynth-plugin-bestsource R22`、`vapoursynth-plugin-mvtools 29`、`deblock 9`、`vship-vulkan 5.1.1`（均未装）。

## 精确 CLI / 产物（documented + environment_observed）
```bash
# 1) .vpy 直接作为 FFmpeg 原生输入（脚本内须 set_output()）
ffmpeg -hide_banner -f vapoursynth -i probes/vs_probe.vpy -c:v libx264 -crf 18 probes/out.mp4
# 2) 或显式管道；y4m 头携带尺寸/帧率/色彩
vspipe -p -c y4m probes/vs_probe.vpy - | ffmpeg -hide_banner -f yuv4mpegpipe -i - -c:v libx264 -crf 18 out.mp4
# 3) 单管道承载脚本设置的全部视频+音频输出（PCM，不转像素）
vspipe -c mkv probes/vs_probe.vpy - | ffmpeg -i - -c:v ffv1 -c:a flac out.mkv
```
输入：`.vpy`（Python，加脚本内 source 插件）；输出：y4m/mkv 流或 FFmpeg 编码文件。当前文档版 **R82（2026-11-02）**，本机 **R80（Arch 80-1）**。

## 相对 FFmpeg 的独特能力（documented）
- `std.FrameEval`：“Allows an arbitrary function to be evaluated every frame”；`std.ModifyFrame` 每帧调用 selector；`clip.get_frame(n)` 随机取帧，`frame[plane]` 直接读写像素数组（`doc/pythonreference.html` §Raw Access to Frame Data）。即：任意 Python 逐帧/跨帧算法，由核心做帧缓存与并行调度。
- FFmpeg 滤镜是编译进二进制的 C 滤镜，无逐帧解释回调、无运行时滤镜 ABI；frei0r 仅当前帧，不能随机取邻帧。同等逻辑只能写 C 滤镜重编译 FFmpeg，或裸帧子进程编排。
- 插件 ABI 另给 Vulkan/GPU 与 mvtools 类时域滤镜；但需另装，本机不可观测。
- **诚实边界**：只有核心 3 插件时，resize/Expr/Lut 与 FFmpeg 重叠，不构成 niche；niche 仅在“需要 Python 自定义时域逻辑或特定插件”时成立，非开箱。

## trndsttr verdict: `optional`
结构适配：原生 CLI、离线、无网络/auth；`.vpy` 是己方产物，不改我们的 schema/SSoT；FFmpeg 原生消费，无需客户端补丁。但它不是编码器/封装器，核心无解码源；只有当出现 FFmpeg 无等价滤镜的逐帧/时域需求时才接入，故不 adopt 为基线依赖，也不 reject。

## 低代价探针（未执行；本次仅允许版本只读探测）
fixture `probes/vs_probe.vpy`：`c.std.BlankClip(width=64,height=36,format=vs.YUV420P8,length=3)` + `set_output()`。
```bash
vspipe --info probes/vs_probe.vpy -
vspipe -p -c y4m probes/vs_probe.vpy - | ffmpeg -hide_banner -f yuv4mpegpipe -i - -frames:v 1 -f null -
ffmpeg -hide_banner -f vapoursynth -i probes/vs_probe.vpy -frames:v 1 -f null -
```
断言：info 打印 `Width: 64`/`Height: 36`/`Frames: 3`；两条 ffmpeg 日志出现 `Video: rawvideo` 与 `64x36`，退出码 0。**未运行，故无 empirically_tested。**

## 许可与维护
核心 **LGPL-2.1-or-later**（`COPYING.LESSER`；Arch 另标 OFL-1.1），源码 https://github.com/vapoursynth/vapoursynth （tag `R82`）。插件许可各异：mvtools **GPL-2.0-only**，且上游 README 称 “MVTools is no longer actively developed”，推荐 MVUtensils fork；Arch 仍打包 mvtools 29。

## 主要来源（2，均本会话读取）
1. https://www.vapoursynth.com/doc/output.html §VSPipe / §Matroska output：示例 `vspipe -c y4m script.vpy - | ffmpeg -i - encoded.mkv`；mkv “writes ... every output ... video and audio ... no pixel is converted”。
2. https://ffmpeg.org/ffmpeg-formats.html#vapoursynth §3.31：脚本不自动探测，“add `-f vapoursynth` before the input `-i yourscript.vpy`”。

## 缺口 / 风险
- 本机无任何 source 插件，`.vpy` 无法读取真实媒体；需装 bestsource/ffms2（未验证装载）。
- FFmpeg vapoursynth demuxer 是否支持脚本多输出/音频未知（文档只述 wrapper），需探针或源码确认。
- R80 安装 vs R82 上游存在版本漂移；mvtools 上游停更。
- 未执行 fixture，探针结果待测。未安装/升级任何包，未写除本报告外的文件。
