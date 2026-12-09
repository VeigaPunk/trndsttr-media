# ffmpeg-vaapi（VAAPI 编码面）侦察报告

标签：documented | environment_observed | empirically_tested：无 | unavailable：无独立制品

## 1. 精确调用、产物与版本
`h264_vaapi` 是 FFmpeg 内建编码器，没有独立可执行文件（`command -v ffmpeg-vaapi` → `no such executable`；无同名包）。documented 调用（官方 wiki「Encoding」+「Encode-only」）：

    ffmpeg -hide_banner -init_hw_device vaapi=va:/dev/dri/renderD129 -filter_hw_device va \
      -i input.mp4 -vf 'format=nv12,hwupload' -c:v h264_vaapi -rc_mode CQP -qp 23 out.mp4

纯硬件链路（wiki「Transcode」）：

    ffmpeg -hwaccel vaapi -hwaccel_device /dev/dri/renderD129 -hwaccel_output_format vaapi \
      -i input.mp4 -c:v h264_vaapi -b:v 2M -maxrate 2M out.mp4

输入必须是 VAAPI surface；软帧需 `format=nv12,hwupload`，否则报错。产物为 MP4/H.264（可选 hevc_vaapi、av1_vaapi）。版本：`ffmpeg 2:9.0.2-2`，`ffmpeg version n9.0.2`（environment_observed）。`-vaapi_device <device>` 仍在 CLI（`ffmpeg -h full` 可见，语义为 `-init_hw_device vaapi=vaapi0:<dev> -filter_hw_device vaapi0`，wiki「Device Selection」），但现行 ffmpeg-all 正文以 `-init_hw_device` 为准。

## 2. 相对 FFmpeg/本地 shell 的独特能力
**无。** 该编码器与基线是同一二进制内的同一组件（`libavcodec/vaapi_encode_h264.c`），边际能力为 0；差异仅在运行参数：固定功能硬件编码、CPU 占用低、`-hwaccel vaapi -hwaccel_output_format vaapi` 可让解码→`scale_vaapi`→编码全程留在显存。代价（wiki「Mapping options from libx264」）：仅 CQP/CBR/VBR/ICQ/QVBR，无 CRF 类、无 two-pass、无 lookahead；`-compression_level` 是设备相关小整数（1..7，越大越快越差）；质量随驱动/固件波动。文档另述 `low_power` 取决于驱动是否提供低功耗 entrypoint（§16.34）。

环境观察：双 GPU。`/dev/dri/by-path`：`pci-0000:16:00.0-render -> renderD129`（AMD Radeon 610M，vulkaninfo 报 `RADV RAPHAEL_MENDOCINO`）、`pci-0000:01:00.0-render -> renderD128`（NVIDIA RTX 5070）。`nvidia-vaapi-driver` 未安装，故 VAAPI 实际只能走 AMD 的 `radeonsi_drv_video.so -> libgallium-26.2.5`（mesa 1:26.2.5-1、libva 2.24.1-1）；`vainfo` 缺失。`ffmpeg -h encoder=h264_vaapi` 输出：

    Encoder h264_vaapi [H.264/AVC (VAAPI)]:
        General capabilities: dr1 delay hardware reorderedopaque
        Threading capabilities: none
        Supported hardware devices: vaapi
        Supported pixel formats: vaapi

## 3. 许可证与维护
FFmpeg 主体 LGPL-2.1-or-later（该编码器文件头为 LGPL 2.1+；本机构建含 `--enable-gpl`，不影响此文件）。源码 https://github.com/FFmpeg/FFmpeg/blob/master/libavcodec/vaapi_encode_h264.c ，随 FFmpeg 主树维护。

## 4. trndsttr 结论：`reject`（作为独立工具项）
结构理由：它就是基线 FFmpeg 的同一组件，没有“采纳”动作可做，边际价值为 0，不应作为独立依赖入清单——不是否定该能力。需要硬件吞吐时，直接在既有 n9.0.2 调用上加 `-init_hw_device`/`-vf format=nv12,hwupload`/`-c:v h264_vaapi` 即可（可选运行路径）；画质优先仍走 libx264/libx265。

## 5. 低成本实证探针（本 lane 未执行，仅提议）
    ffmpeg -hide_banner -init_hw_device vaapi=va:/dev/dri/renderD129 -filter_hw_device va \
      -f lavfi -i testsrc2=size=320x240:rate=30 -frames:v 60 \
      -vf format=nv12,hwupload -c:v h264_vaapi -rc_mode CQP -qp 23 \
      /fast/scratch/trndsttr-media/probes/vaapi_h264.mp4

预期断言：退出码 0；`ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,pix_fmt,width,height` 得 `h264/yuv420p/320x240`。失败面：`Failed to initialise VAAPI connection` 或 `No usable encoding entrypoint`，即该 VCN 未暴露 H.264 encode（记为 unavailable，不等于“不能工作”）。

## 6. 官方主源（本 session 已读）
1. https://ffmpeg.org/ffmpeg-all.html#VAAPI-encoders — §16.34「VAAPI encoders」：仅接受 VAAPI surface、需 hwupload；选项 `rc_mode`（auto/CQP/CBR/VBR/ICQ/QVBR）、`low_power`、`async_depth`、`compression_level`、`max_frame_size`。
2. https://trac.ffmpeg.org/wiki/Hardware/VAAPI — 「Device Selection」（render node、`-vaapi_device` 等价式）、「Surface Formats」（`vaapi` pixfmt、nv12 上传）、「Encoding」、「Mapping options from libx264」（无 CRF/two-pass/lookahead）。

## 7. 缺口、未知与集成风险
- 未真机编码（lane 限制）；AMD 610M 是否暴露 H.264 编码 entrypoint 未证实，`vainfo` 缺失无法枚举——RDNA2 VCN 支持编码属推断。
- 610M 仅 2 CU，1080p 实时性与画质未测；9950X 上 libx264 veryfast 的墙钟对比亦未测。
- 默认设备是 renderD128（NVIDIA），而 `nvidia-vaapi-driver` 缺失，省略 `-init_hw_device` 会初始化失败（environment_observed，未执行验证）。
- Mesa 22.3+ 专有 `-compression_level` 位掩码（speed=0/balanced=2/quality=4/pre-encode=8/VBAQ=16/valid bit 1），跨设备不可移植（wiki「AMD / Mesa」）。
- 本 lane 无安装/更新动作。

## 8. 给 parent 的集成要点
- 编码器选项面：`-profile` 用数值（wiki 示例 `-profile 578` 为 constrained baseline；`-profile 2` 为 HEVC Main10），`-bf`/`b_depth`/`slices`/`async_depth` 可用；音频与封装照常（`-c:a copy`、`-movflags +faststart`）。
- VAAPI 编码与 `-hwaccel vaapi` 解码是两条独立开关：解码 hwaccel 失败可单独回退软解，编码器仍可经 `hwupload` 工作；反之解码成功也不保证编码 entrypoint 存在。
- 不要把 VAAPI 与 NVENC/QSV 混为一条路径：三者在同一 ffmpeg 中并存（本机 `-hwaccels` 列出 `vdpau cuda vaapi qsv drm opencl vulkan amf`），设备/选项互不通用；NVIDIA 侧应走 `h264_nvenc`，本机 `nvidia-vaapi-driver` 未装。
- 判定词边界：本轮仅 `ffmpeg -h encoder=h264_vaapi` 属 environment_observed，其余均为 documented 或推断；未产生任何编码产物。
