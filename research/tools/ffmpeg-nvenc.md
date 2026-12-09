# ffmpeg-nvenc — TOOL 评估（2026-12-09）

主机：Arch Linux x64；NVIDIA GeForce RTX 5070，driver 615.78.08。Baseline：FFmpeg n9.0.2（已含 NVENC/VAAPI）。

## 结论

**verdict: `reject`（作为独立工具条目）**。`ffmpeg-nvenc` 不是独立 CLI/二进制/包，而是 FFmpeg 的 NVENC 编码后端（本机已观察到 `h264_nvenc`；`hevc_nvenc`/`av1_nvenc` 仅文档），属 baseline 已内置能力。相对 baseline 无独立能力面、无额外构件、无版本或许可分叉，单独采纳只是重复 baseline。**baseline 内按需使用可记 `optional`**：吞吐优先的代理/预览、Blackwell 上的 4:2:2 硬件编码；不作为归档母版默认编码器。

trndsttr 硬测试：它作为 FFmpeg 原生选项工作，不要求客户端补丁，故“不强迫适配”通过；但“独特生态位 = 无”，因此不构成 justified adoption。

## 1. 精确调用

```bash
ffmpeg -hide_banner -hwaccel cuda -hwaccel_output_format cuda -i in.mp4 \
  -map 0:v:0 -c:v h264_nvenc -preset p5 -tune hq \
  -rc vbr -cq 23 -b:v 6M -maxrate 8M -bufsize 12M \
  -map 0:a? -c:a copy -movflags +faststart out.mp4
```

输入 `in.mp4`；输出 `out.mp4`（H.264 视频 + 原音频）。`hevc_nvenc`/`av1_nvenc` 可互换；HEVC/AV1 还可用 `-tune uhq`（分别需 SDK 12.2/13.0+）[documented]。`-hwaccel cuda` 仅适用于 NVDEC 可解输入，普通内存输入可去掉。版本：FFmpeg n9.0.2 [environment_observed]；`nv-codec-headers` 对应 Video Codec SDK 13.1.15，Linux 最低驱动 610.0（构建依赖说明）。

## 2. 相对 FFmpeg/local shell 的独特能力

**无。** 所有能力均由 baseline FFmpeg 暴露：

- Blackwell 9th Gen NVENC：RTX 5070 行显示 H.264/HEVC YUV 4:2:2、AV1 YUV 4:2:0、最多 12 个并发会话 [documented]。
- 本机 `h264_nvenc` 的像素格式含 `p210le p212le p216le`、`yuv444p10msble` 等，与 4:2:2/高 bit depth 路径一致 [environment_observed]。
- 但这些是“baseline 的硬件编码选项”，不是独立工具 niche；软件 x264/x265 同样支持 4:2:2/10-bit。NVENC 的差异是固定功能硬件的速度，代价是 12 会话上限与通常更低的率失真效率（未实测）。

## 3. 许可与维护

FFmpeg 主体 LGPL-2.1+；启用 GPL 组件（本 baseline 含 libx264）时整体按 GPL-2+ 分发（ffmpeg.org/legal.html，[documented]）。NVENC 头文件为 MIT 文本；运行时为 NVIDIA 专有驱动，无额外授权费。源码：https://git.ffmpeg.org/ffmpeg.git ；头文件：https://github.com/FFmpeg/nv-codec-headers（13.1.15）。第三方同名 static `ffmpeg-nvenc` 构建无收益，只会引入版本漂移。

## 4. 本地只读证据

```text
$ ffmpeg -hide_banner -h encoder=h264_nvenc | head -n 5
Encoder h264_nvenc [NVIDIA NVENC H.264 encoder]:
    General capabilities: dr1 delay hardware reorderedopaque flush 
    Threading capabilities: none
    Supported hardware devices: cuda cuda 
    Supported pixel formats: yuv420p nv12 p010le yuv444p p012le p016le nv16 p210le p212le p216le yuv444p10msble yuv444p12msble yuv444p16le bgr0 bgra rgb0 rgba x2rgb10le x2bgr10le gbrp gbrp10msble gbrp16le cuda
```

附加只读观测：`ffmpeg -version | head -n 2` → `ffmpeg version n9.0.2`；`nvidia-smi --query-gpu=name,driver_version --format=csv,noheader` → `NVIDIA GeForce RTX 5070, 615.78.08`；`/dev/nvidia0`、`/dev/nvidiactl`、`/dev/nvidia-uvm` 存在。[environment_observed]

`empirically_tested`：无。未初始化 NVENC、未编码。

## 5. 低成本 fixture 探针（未运行；本 assignment 仅允许 help）

```bash
mkdir -p /fast/scratch/trndsttr-media/probes/nvenc
ffmpeg -hide_banner -f lavfi -i testsrc2=size=640x360:rate=30 -t 2 \
  -c:v h264_nvenc -preset p4 -f mp4 \
  /fast/scratch/trndsttr-media/probes/nvenc/smoke.mp4
ffprobe -v error -select_streams v:0 \
  -show_entries stream=codec_name,width,height,pix_fmt -of csv=p=0 \
  /fast/scratch/trndsttr-media/probes/nvenc/smoke.mp4
```

预期断言：编码进程 exit 0，ffprobe 输出 `h264,640,360,yuv420p`，日志无 `Cannot load libcuda` / `No NVENC capable devices`。此探针才能证明运行时会话建立，而不仅是编译期编码器存在。

## 6. 主源（本 session 已访问）

1. https://ffmpeg.org/ffmpeg-codecs.html#NVENC-encoders — §9.29 “NVENC encoders”：三个编码器、依赖 ffnvcodec、选项随 SDK/driver 变化；§9.29.1 CUDA/CUARRAY 硬件帧；§9.29.3.1 preset 默认 p4、tune 默认 hq；§9.29.6 `high422`/`high10` 需 SDK 13.0+。
2. https://developer.nvidia.com/video-encode-and-decode-gpu-support-matrix-new — 表 “GeForce RTX 5070 / Blackwell / 9th Gen / D / 1 / 1 / 12”，列 “H.264 (AVC) YUV 4:2:2 = YES”“H.265 (HEVC) YUV 4:2:2 = YES”“AV1 YUV 4:2:0 = YES”。

## 7. 缺口、未知与集成风险

- help 只证明编码器编入本 build，不证明本机 driver/NVENC 会话可建立；未实测。
- `hevc_nvenc`/`av1_nvenc` 本地 help 未观察（assignment 仅允许 h264_nvenc）；其存在仅 documented。
- 本 build 的 SDK 头版本未由 FFmpeg 打印；4:2:2 由像素格式与文档推断 [INFERENCE]。
- 12 会话、4:2:2 端到端、相对 x264/x265/SVT-AV1 的率失真与吞吐均未测。
- 硬依赖 NVIDIA 专有驱动（最低 610.0；本机 615.78.08）；无 GPU 的 CI/容器不可用，需 device passthrough。
- 多进程并发超过 12 会话会失败；与 CUDA filter 争用 GPU 引擎/显存。
- 输出随 GPU/driver 代际变化，非 bit-exact，不适合要求可复现母版的归档流程。
- `-hwaccel cuda` 零拷贝路径绑定 NVDEC；不支持的 codec 必须回退软解/软编。

**最终**：独立工具 `reject`；baseline 内 `optional`（吞吐/4:2:2 预览），归档仍用 x265/SVT-AV1/x264。
