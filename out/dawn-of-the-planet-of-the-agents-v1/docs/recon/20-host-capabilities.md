# Wave 1 / Lane 20 — Host Capabilities Recon

- 项目：`DAWN OF THE PLANET OF THE AGENTS`（2001: A Space Odyssey × Dawn of the Planet of the Apes）
- 范围：只读主机能力探测；未修改仓库文件，未发起任何付费生成调用。
- 探测时间：2026-12-17 21:27–21:30（-03:00）；并发负载较高（详见资源快照）。
- 证据等级约定：
  - **MEASURED**：本机实际运行命令的结果，附命令要点与退出码。
  - **SOURCE**：文档/仓库行号（本 lane 无关键代码引用，故无 SOURCE 结论）。
  - **INFERENCE**：基于测量结果的生产判断或未直接验证的推断。

## 0. 生产结论速览

| 能力 | 结论 | 证据等级 |
|---|---|---|
| 4K stills（3840×2160 / 4000×6000） | 可用；Chromium headless 1–2.4s，ImageMagick/vips 可用，exiftool 可校验 | MEASURED |
| 8K stills（7680×4320 / 8000×12000） | 可用；Chromium 4.2s/307MB RSS 与 8.1s/722MB RSS，输出尺寸精确；未测更大尺寸 | MEASURED + INFERENCE |
| 1080p / 4K video masters（CPU x264/x265） | 可用且快；4K x265 1s/30fps 合成片源 0.88s，x264 1.89s（受并发负载影响） | MEASURED |
| 8K video master（CPU x264/x265） | 可完成但内存重：x265 6.30s/4.5GiB RSS，x264 8.78s/3.5GiB RSS | MEASURED |
| NVENC（h264/hevc/av1） | 当前不可用：`OpenEncodeSessionEx failed: unsupported device (2)` + `No capable devices found`，退出码 187；CUDA init 本身成功 | MEASURED |
| 关键 filters | `loudnorm`, `ebur128`, `libvmaf`, `drawtext`, `subtitles`, `ass`, `gradients`, `zscale`, `libplacebo` 均存在；`zscale` 需显式输入色彩元数据；`libplacebo` 在 4K 下因 FBO 纹理失败不可靠 | MEASURED |
| 磁盘 `/fast` | 仅剩 5.1–5.6G（100% 已用，xfs）；`/` 剩 436G（btrfs）；大中间文件不要放 `/fast` | MEASURED |
| 内存 | 30Gi RAM 高占用（剩余 283Mi–2.9Gi 波动），swap 已用 8.6–12Gi；8K 编码/多 Chromium 并发有压力 | MEASURED + INFERENCE |

---

## 1. 主机与资源快照

### 1.1 OS / CPU / 内存 / GPU

| 项目 | 观测值 | 命令与退出码 | 证据等级 |
|---|---|---|---|
| Kernel / host | `Linux plazir27 7.2.11-arch1-1 #1 SMP PREEMPT_DYNAMIC Fri, 16 Oct 2026 00:28:58 +0000 x86_64 GNU/Linux` | `uname -a`, rc=0 | MEASURED |
| CPU | AMD Ryzen 9 9950X 16-Core，16 cores / 32 threads | `lscpu`, rc=0; `nproc` -> 32 | MEASURED |
| RAM / swap | 30Gi total；多次采样 used 28–29Gi、available 283Mi–2.9Gi；swap 30Gi used 8.6–12Gi | `free -h`（21:27, 21:28, 21:29）, rc=0 | MEASURED |
| 负载 | 21:28 load average `8.53`；编码开始 `11.73`；编码结束 `15.82`；清理时 `12.36`（32 threads；存在其他重任务） | `uptime`, rc=0 | MEASURED |
| GPU | NVIDIA GeForce RTX 5070，12227 MiB，driver `615.78.08` | `nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader`, rc=0 | MEASURED |
| GPU 显存占用 | 21:28 采样：used `11623 MiB` / free `221 MiB`；`llama-server` pid 2340 占 `10428 MiB`，`qemu-system-x86_64-headless` 占 `186 MiB` | `nvidia-smi --query-compute-apps=pid,process_name,used_memory --format=csv`, rc=0 | MEASURED |
| GPU 驱动设备 | `/dev/nvidia0`, `/dev/nvidiactl`, `/dev/nvidia-uvm`, `/dev/nvidia-modeset` 存在；NVRM `615.78.08`；CUDA UMD `13.4` | `ls -l /dev/nvidia*`; `cat /proc/driver/nvidia/version`; `nvidia-smi -q`, rc=0 | MEASURED |
| DRI / Vulkan | `/dev/dri/{card0,card1,renderD128,renderD129}` 存在；Vulkan Instance `1.4.363`；GPU0 NVIDIA RTX 5070（api 1.4.351）、GPU1 AMD Radeon Raphael iGPU、GPU2 llvmpipe | `ls -l /dev/dri`; `vulkaninfo --summary`, rc=0 | MEASURED |

### 1.2 磁盘与临时空间

| 挂载点 | 文件系统 | 容量 / 可用 | 观测时间 | 命令与退出码 | 证据等级 |
|---|---|---|---|---|---|
| `/` | btrfs | 930G，491G used，**436G avail** (53%) | 21:27 / 21:29 | `df -hT / /fast`, rc=0 | MEASURED |
| `/fast` | xfs | 804G，798–799G used，**5.6G→5.1G→5.2G avail** (100% used) | 21:27 / 21:28 / 21:29 | `df -hT / /fast`, rc=0 | MEASURED |
| `/dev/shm` | tmpfs | 8.0G，1.4M used，8.0G avail | 21:27 | `df -h /dev/shm`, rc=0 | MEASURED |
| `/tmp` | (未测类型) | 128G，2.7G used，126G avail | 21:27 | `df -h /tmp`, rc=0 | MEASURED |

- **MEASURED**：`/fast` 在并发 wave1 活动期间从 5.6G 降到 5.1G 又回到 5.2G，说明可用空间紧张且波动。
- **INFERENCE**：`/fast` 不足以容纳多 GB 级视频中间文件；本 lane 的临时文件均用后立即删除。报告外未保留 /fast 测试资产。

---

## 2. 工具链版本与路径

| 工具 | 版本 / 路径 | 命令与退出码 | 证据等级 |
|---|---|---|---|
| ffmpeg | `n9.0.2`，`/usr/bin/ffmpeg`，pacman `2:9.0.2-2` | `ffmpeg -version`, rc=0; `pacman -Q ffmpeg`, rc=0 | MEASURED |
| ffprobe | `n9.0.2`，`/usr/bin/ffprobe` | `ffprobe -version`, rc=0 | MEASURED |
| ImageMagick | `7.1.2-34 Q16-HDRI`，`/usr/bin/magick` 与 `/usr/bin/convert`，pacman `7.1.2.34-2` | `magick -version`, rc=0; `convert -version`, rc=0 | MEASURED |
| libvips | `vips-8.18.7`，`/usr/bin/vips`，pacman `8.18.7-1` | `vips --version`, rc=0 | MEASURED |
| exiftool | `13.55`，`/usr/bin/vendor_perl/exiftool`，pacman `13.55-1` | `exiftool -ver`, rc=0 | MEASURED |
| melt | `melt 7.42.0`，`/usr/bin/melt`，pacman `mlt 7.42.0-1` | `melt --version \| head -3`, rc=0 | MEASURED |
| otiocat / OpenTimelineIO | `otiocat` 在 `/usr/bin/otiocat`；OpenTimelineIO `0.18.1-3` | `otiocat --help` rc=0；`pacman -Q opentimelineio` -> `opentimelineio 0.18.1-3` rc=0（`otiocat --version` 无版本输出） | MEASURED |
| OpenColorIO | `2.5.1-2`，`/usr/bin/ocio*`（如 `ocioconvert`, `ociobakelut`） | `pacman -Q opencolorio`, rc=0 | MEASURED |
| Chromium | `Chromium 155.0.8059.84 Arch Linux`，`/usr/bin/chromium`，pacman `155.0.8059.84-1` | `chromium --version`, rc=0 | MEASURED |
| Node（PATH） | `v24.23.0`，PATH 指向 `/run/user/1000/fnm_multishells/386826_1797553625788/bin/node` | `node -v`, rc=0 | MEASURED |
| Node（fnm default） | `v24.23.0`，`/home/vgpnk/.local/share/fnm/aliases/default/bin/node`；npm `11.21.3`；npx `11.21.3` | `~/.local/share/fnm/aliases/default/bin/node -v`; `npm -v`; `npx -v`，均 rc=0 | MEASURED |
| 系统 `/usr/bin/node` | `v26.12.0`，pacman `nodejs 26.12.0-1` | `/usr/bin/node -v`, rc=0 | MEASURED |
| Bun | `1.4.4`，`/home/vgpnk/.local/bin/bun`（非 pacman） | `bun --version`, rc=0 | MEASURED |
| .venv Python / media | Python `3.15.0`；`media 0.1.0` | `/home/vgpnk/Projects/ytchan/.venv/bin/python --version`; `.venv/bin/media --version`, rc=0 | MEASURED |

- **MEASURED**：按项目规则 Node/npm/npx 必须走 fnm；当前 PATH 已经是 fnm multishell 的 v24.23.0，但 `/usr/bin/node` 是 v26.12.0（不要误用）。fnm default 位于 `/home/vgpnk/.local/share/fnm/aliases/default/bin/`。
- **MEASURED**：`magick -version` 的 Delegates 包含 `jpeg png webp jxl heic tiff openexr rsvg lcms2` 等；Features 包含 `HDRI OpenCL OpenMP`。
- **MEASURED**：`vips --vips-config` 显示 `JPEG`, `PNG`, `WebP`, `JXL (dynamic module)`, `HEIC/AVIF (dynamic module)`, `TIFF`, `EXR`, `SVG`, `PDF`, `lcms2` 等启用；每次启动打印 warning：`unable to load "/usr/lib/vips-modules-8.18/vips-openslide.so" -- libopenslide.so.1: cannot open shared object file`，但基本图像操作仍 rc=0。
- **MEASURED**：ImageMagick `magick -list format` 中 JPEG/PNG/WEBP/JXL/AVIF/TIFF/PSD 等格式可见；实际 8K 操作见第 5 节。

---

## 3. FFmpeg 构建、编码器与 filters 清单

### 3.1 构建配置与硬件加速

- **MEASURED** `ffmpeg -hide_banner -buildconf`（rc=0）可见启用：
  `--enable-nvenc --enable-libx264 --enable-libx265 --enable-libsvtav1 --enable-libaom --enable-librav1e --enable-libplacebo --enable-libvmaf --enable-libzimg --enable-libass --enable-libfreetype --enable-libsrt --enable-libjxl --enable-libwebp --enable-libvpx --enable-libopus --enable-libvorbis --enable-cuda-llvm --enable-amf --enable-gpl --enable-lcms2` 等。
- **MEASURED** `ffmpeg -hide_banner -hwaccels`（rc=0）列出：`vdpau cuda vaapi qsv drm opencl vulkan amf`。
- **MEASURED** `ffmpeg -hide_banner -encoders`（rc=0）目标编码器均存在：
  `libx264`, `libx264rgb`, `libx265`, `h264_nvenc`, `hevc_nvenc`, `av1_nvenc`, `libsvtav1`, `libaom-av1`, `librav1e`, `libvpx-vp9`, `prores_ks`, `prores_aw`, `ffv1`, `libjxl`, `libjxl_anim`, `png`, `mjpeg`, `libwebp`, `libwebp_anim`；同时有 `apng`、`av1_qsv/amf/vaapi/vulkan`、`prores_ks_vulkan` 等。
- **MEASURED** `ffmpeg -hide_banner -pix_fmts`（rc=0）含 `yuv420p10le`, `yuv420p12le`, `yuv422p10le`, `yuv444p10le`, `yuva420p`, `rgb48be`, `gbrapf32le` 等。

### 3.2 关键 filters 存在性

- **MEASURED** `ffmpeg -hide_banner -filters`（rc=0）中确认存在：
  - 音频：`loudnorm`, `ebur128`, `anlmdn`, `afftdn`, `highpass`, `lowpass`, `bass`, `crystalizer`
  - 质量/色彩：`libvmaf`, `xpsnr`, `libplacebo`, `zscale`, `colorspace`, `tonemap`, `lut3d`, `curves`, `haldclut`, `colortemperature`, `vignette`, `gblur`, `unsharp`, `noise`, `geq`
  - 字幕/文字：`drawtext`, `subtitles`, `ass`, `drawbox`, `drawgrid`
  - 合成/转场：`gradients`, `color`, `colorchart`, `overlay`, `xfade`, `scale`, `scale_cuda`, `scale_vulkan`, `concat`, `tpad`, `fps`
  - 其他：`prores`/`ffv1` 编码器已列；`vidstabdetect`/`vidstabtransform` 存在。

### 3.3 关键 filters 实际 smoke 测试

以下均在 `/fast/scratch/dawn/tmp/probe` 中运行，结束后删除。

| 测试 | 命令要点 | 退出码 | 观测输出 | 证据等级 |
|---|---|---|---|---|
| `loudnorm` + `ebur128` | `ffmpeg -f lavfi -i 'sine=frequency=440:sample_rate=48000:duration=1' -af 'loudnorm=I=-16:TP=-1.5:LRA=11,ebur128=peak=true' -f null -` | 0 | True peak `-12.3 dBFS`；time `0.03s`，RSS `62,560 KB` | MEASURED |
| `drawtext` | `testsrc=size=320x180:rate=30:duration=0.2` + `drawtext=fontfile=/usr/share/fonts/TTF/DejaVuSans.ttf:text='DAWN 2001':fontsize=28:fontcolor=white:x=(w-text_w)/2:y=(h-text_h)/2` | 0 | 3 frames；time `0.03s`，RSS `48,340 KB` | MEASURED |
| `subtitles` (.srt) | 320×180 0.5s `testsrc` + `subtitles=filename=sub.srt` | 0 | libass 成功；`fontselect: (Arial...) -> LiberationSans-Regular.ttf`；time `0.03s` | MEASURED |
| `ass` (.ass) | 320×180 0.5s `testsrc` + `ass=filename=sub.ass` | 0 | libass 成功；`fontselect: (DejaVu Sans) -> /usr/share/fonts/TTF/DejaVuSans.ttf`；time `0.04s` | MEASURED |
| `zscale`（仅缩放 RGB） | `testsrc` rgb24 + `zscale=w=160:h=90` | 0 | 输出 `gbrp(pc)` 160×90；time `0.03s` | MEASURED |
| `zscale`（未指定输入色彩元数据） | `format=yuv420p10le,zscale=transfer=bt709:matrix=bt709:primaries=bt709` | **187** | 失败：`[Parsed_zscale_1] code 3074: no path between colorspaces`；`Error while filtering: Generic error in an external library` | MEASURED |
| `zscale`（显式补充输入元数据） | `format=yuv420p,setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=limited,zscale=w=160:h=90:matrix=709:transfer=709:primaries=709:range=limited` | 0 | 输出 `yuv420p(tv, bt709)` 160×90；time `0.03s` | MEASURED |
| `zscale`（zscale 自身 input 参数） | `format=yuv420p,zscale=w=160:h=90:min=709:tin=709:pin=709:rin=limited:matrix=709:transfer=709:primaries=709:range=limited` | 0 | 输出 `yuv420p(tv, bt709)` 160×90；time `0.03s` | MEASURED |
| `zscale` 错误参数示例 | 使用 `in_matrix=709` / `in_transfer=...` 选项名 | 8 | `Option not found`（正确 option 名为 `matrixin`/`min`, `transferin`/`tin`, `primariesin`/`pin`, `rangein`/`rin`） | MEASURED |
| `gradients` | `-f lavfi -i 'gradients=size=320x180:c0=#050505:c1=#f5f5f5' -frames:v 1 grad.png` | 0 | PNG 320×180 8-bit sRGB rgba，`2,672 B`；image2 提示单帧文件名需 pattern 或 `-update 1`（仍成功） | MEASURED |
| `libvmaf` | 两路 320×180 10fps 0.5s `testsrc` + `[0:v][1:v]libvmaf` -f null | 0 | `VMAF score: 98.450767`；time `0.07s`，RSS `53,224 KB` | MEASURED |
| `libplacebo`（小尺寸） | 320×180 0.2s `testsrc` + `libplacebo=w=160:h=90` -f null | 0 | 3 frames 160×90；time `2.14s`，RSS `430,608 KB`（Vulkan 初始化开销明显） | MEASURED |
| `libplacebo`（4K 输入→1080p 1 frame） | `testsrc=3840x2160:rate=1:duration=1` + `format=yuv420p,libplacebo=w=1920:h=1080` -frames:v 1 -f null | 0 (但见错误) | 日志：`Failed creating FBO texture! Disabling advanced rendering..`、`Failed rendering image!`；`video:0KiB`；time `1.79s`，RSS `433,296 KB`。不可信 | MEASURED |
| Vulkan init | `-init_hw_device vulkan` + 64×64 color 3 frames | 0 | 选中 `NVIDIA GeForce RTX 5070`；time `0.70s`，RSS `195,432 KB` | MEASURED |
| CUDA init | `-init_hw_device cuda=cu:0` + 64×64 color 1 frame | 0 | 成功（CUDA runtime/device init 本身可用） | MEASURED |

**zscale 结论（MEASURED）**：filter 本身可用，但从 `testsrc` 等无色彩元数据的 RGB 源做色彩空间转换会报 `code 3074: no path between colorspaces`；在 filter 前加 `setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=limited` 或给 `zscale` 指定 `min/tin/pin/rin` 即可成功。

---

## 4. 编码器 smoke 与 1s 基准测试

### 4.1 编码器 smoke（短片段，输出到 null）

| 编码器 | 命令要点 | 退出码 | 观测 | 证据等级 |
|---|---|---|---|---|
| `h264_nvenc` | 1280×720 30fps 0.3s `testsrc` `-c:v h264_nvenc -f null -` | **187** | `OpenEncodeSessionEx failed: unsupported device (2): (no details)`；`No capable devices found`；`Error while opening encoder`；frame=0 | MEASURED |
| `hevc_nvenc` | 同上 `-c:v hevc_nvenc` | **187** | 同样 `unsupported device (2)` + `No capable devices found` | MEASURED |
| `av1_nvenc` | 同上 `-c:v av1_nvenc` | **187** | 同样 `unsupported device (2)` + `No capable devices found` | MEASURED |
| `libsvtav1` | 640×360 24fps 0.25s `testsrc` `-c:v libsvtav1 -preset 12 -f null -` | 0 | 6 frames；time `1.04s`，RSS `435,928 KB`；`SvtMalloc[info]: you have no memory leak` | MEASURED |
| `libaom-av1` | 640×360 24fps 0.25s `testsrc` `-c:v libaom-av1 -cpu-used 8 -f null -` | 0 | 6 frames；time `0.21s`，RSS `172,588 KB` | MEASURED |
| `prores_ks` | 640×360 24fps 0.25s `testsrc` `-c:v prores_ks -profile:v 3 -f null -` | 0 | 输出 `prores (HQ) (apch)` yuv444p10le；6 frames；time `0.04s` | MEASURED |
| `ffv1` | 640×360 24fps 0.25s `testsrc` `-c:v ffv1 -f null -` | 0 | 6 frames bgr0；time `0.04s` | MEASURED |

- **MEASURED**：NVENC 三条路径当前全部失败，错误一致；`nvidia-smi` 同时显示显存仅 221 MiB free（RTX 5070 12 GiB 被 `llama-server` 占 10.4 GiB）。CUDA init 成功说明不是 `libcuda` 加载失败；**根因（驱动/硬件支持 vs 资源耗尽）仍未确定**。
- **INFERENCE**：在释放 GPU 显存（停掉 `llama-server` 或换空闲 GPU 时段）前，不应把 NVENC 放进生产转码路径。

### 4.2 1s 3840×2160 / 7680×4320 `lavfi testsrc` 编码基准

统一命令模板（所有测试均用 `/usr/bin/time -f 'WALL_SEC=%e MAX_RSS_KB=%M'` 包裹，`timeout 240`）：

```bash
ffmpeg -hide_banner -nostdin -y \
  -f lavfi -i "testsrc=size=${W}x${H}:rate=30:duration=1" \
  -c:v ${CODEC} -preset medium -crf 18 -pix_fmt yuv420p -an "$OUT"
```

输出写入 `/fast/scratch/dawn/tmp/enc/`，每次测量后立即 `rm -f "$OUT"`。测试时间 21:28:59–21:29:19，同时段 load average 从 `11.73` 升至 `15.82`（32 threads，其他负载活跃）；因此 wall 时间偏保守，非空载基准。

| 分辨率 | 编码器 | wall (s) | 输出大小 | MAX RSS | 编码器/ffprobe 观测 | 退出码 | 证据等级 |
|---|---|---:|---:|---:|---|---:|---|
| 1920×1080 | `libx264` | 0.75 | 43,608 B / 0.042 MB | 642,184 KB (~0.61 GiB) | 30 frames, 333.45 kb/s; ffprobe bit_rate 348,864 | 0 | MEASURED |
| 1920×1080 | `libx265` | 0.30 | 29,042 B / 0.028 MB | 793,232 KB (~0.76 GiB) | x265 `encoded 30 frames in 0.22s (135.05 fps), 202.30 kb/s` | 0 | MEASURED |
| 3840×2160 | `libx264` | 1.89 | 109,577 B / 0.105 MB | 2,216,084 KB (~2.11 GiB) | 30 frames, 861.21 kb/s; ffprobe bit_rate 876,616 | 0 | MEASURED |
| 3840×2160 | `libx265` | 0.88 | 52,518 B / 0.050 MB | 2,106,244 KB (~2.01 GiB) | x265 `encoded 30 frames in 0.74s (40.64 fps), 390.10 kb/s` | 0 | MEASURED |
| 7680×4320 | `libx264` | 8.78 | 290,422 B / 0.277 MB | 3,688,504 KB (~3.52 GiB) | 30 frames, 2,307.95 kb/s; ffprobe bit_rate 2,323,376 | 0 | MEASURED |
| 7680×4320 | `libx265` | 6.30 | 109,305 B / 0.104 MB | 4,705,896 KB (~4.49 GiB) | x265 `encoded 30 frames in 5.58s (5.38 fps), 844.40 kb/s` | 0 | MEASURED |

说明：
- **MEASURED**：所有 6 项均 rc=0，`ffprobe` 确认输出尺寸/像素格式正确、duration=1.000000。
- **INFERENCE**：输出体积异常小（例如 4K x264 仅 0.105 MB）是因为 `testsrc` 合成图案高度规则且 CRF=18；**不能把此 MB 数当作真实影片比特率/体积估计**。真实 4K/8K 素材的体积与速度需用实际画面重测。
- **INFERENCE**：按 1s/30fps 合成片源粗算（含进程启动，且受并发负载影响）：4K x264 ≈16×实时、4K x265 ≈34×实时；8K x264 ≈3.4×实时、8K x265 ≈4.8×实时（均为 INFERENCE，生产容量规划需留余量）。
- **MEASURED**：8K x265 峰值 RSS 约 4.5 GiB，8K x264 约 3.5 GiB；当前主机可用内存仅 0.3–2.9 GiB（其余被并发占用/缓存/swap 吸收），8K 编码虽成功但依赖 swap 且会和其他任务争用。

---

## 5. 静态图 / Chromium Headless / 图像后端

### 5.1 Chromium headless 截图

测试页：`/fast/scratch/dawn/tmp/chrome/poster.html`，自定义 2:3 海报排版（径向/线性 CSS 渐变、单块 monolith、标题排版、inline CSS，无外部资源）。使用默认 sandbox（未加 `--no-sandbox`）、`--headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=1`、`--user-data-dir` 与 `TMPDIR` 均置于 `/fast/scratch/dawn/tmp/chrome`（未写 `/tmp`）。模板：

```bash
/usr/bin/time -f 'TIME %e s RSS %M KB' timeout 150 \
  env TMPDIR="$T" XDG_CACHE_HOME="$T/cache" \
  chromium --headless=new --disable-gpu --hide-scrollbars \
    --force-device-scale-factor=1 --window-size=${W},${H} \
    --screenshot="$T/$OUT" --user-data-dir="$T/profile-${W}x${H}" \
    --no-first-run --no-default-browser-check --disable-extensions \
    --disable-background-networking --disable-component-update \
    --disable-sync --metrics-recording-only --mute-audio \
    --virtual-time-budget=1000 "file://$T/poster.html"
```

| 目标尺寸 / 用途 | wall (s) | RSS | 输出大小 | 校验结果 | 退出码 | 证据等级 |
|---|---:|---:|---:|---|---:|---|
| 4000×6000（2:3 poster，24.0MP） | 2.36 | 250,080 KB | 5,837,404 B / 5.6M | `magick identify`: PNG 4000×6000 depth=8 sRGB TrueColor；exiftool: 4000×6000, 24.0MP, PNG, BitDepth 8 | 0 | MEASURED |
| 3840×2160（16:9 UHD，8.3MP） | 1.14 | 279,028 KB | 2,297,642 B / 2.2M | PNG 3840×2160 depth=8 sRGB TrueColor；exiftool: 3840×2160 | 0 | MEASURED |
| 7680×4320（8K UHD，33.2MP；额外测试） | 4.24 | 306,864 KB | 7,031,910 B / 6.8M | PNG 7680×4320 depth=8 sRGB TrueColor | 0 | MEASURED |
| 8000×12000（8K 2:3 poster，96.0MP；额外测试） | 8.05 | 722,128 KB | 18,366,878 B / 18M | PNG 8000×12000 depth=8 sRGB TrueColor；stderr 有 `registration_request.cc:291 ... DEPRECATED_ENDPOINT`（GCM 网络报警，不影响截图） | 0 | MEASURED |

- **MEASURED**：所有输出尺寸与 `--window-size` 完全一致；headless 截图在默认 sandbox 下成功，无需 `--no-sandbox`。使用 `--disable-gpu` 软件光栅，未测试 GPU raster。
- **MEASURED**：2:3 定制 poster 与 16:9 都正常渲染，中文字体未测试（本页仅英文/符号，字体 fallback 未造成错误）。字体配置本身由其他 lane 负责。
- **INFERENCE**：4000×6000 和 3840×2160 完全满足生产；8K UHD 与 8000×12000 也可生成，但 96MP 单进程约 722MB RSS、8s；并发多张 8K 时需控制并发数。未测 >8000×12000 或 GPU 加速模式。

### 5.2 ImageMagick / libvips / exiftool 8K 测试

| 操作 | 命令 | 退出码 | 结果 | 证据等级 |
|---|---|---:|---|---|
| ImageMagick 8K 渐变 PNG | `/usr/bin/time -f '...' magick -size 7680x4320 gradient:'#05070c-#ffd28a' -depth 8 grad-8k.png` | 0 | wall 0.97s，RSS 800,916 KB；`109,760 B` (108K)；identify: 7680×4320 depth=8 sRGB | MEASURED |
| ImageMagick PNG→JPEG q92 | `/usr/bin/time -f '...' magick grad-8k.png -quality 92 grad-8k.jpg` | 0 | wall 0.55s，RSS 595,632 KB；`686,842 B` (671K)；identify: 7680×4320 depth=8 sRGB quality=92 | MEASURED |
| libvips 8K 生成/转码 | `vips black vips-black.jpg 7680 4320`; `vips copy grad-8k.png vips-copy.jpg[Q=92]`; `vips copy grad-8k.png vips-copy.webp[Q=90]`; `vips copy grad-8k.png vips-copy.jxl[Q=90]` | 均 0 | 输出均 7680×4320；文件大小依次 381K / 1.3M / 115K / 60K（渐变测试源）；每次有 openslide module warning，但操作成功 | MEASURED |
| exiftool 校验 | `exiftool -FileType -ImageSize -Megapixels -Quality ...` | 0 | PNG/JPEG 可读：`File Type: JPEG`、`Image Size: 7680x4320`、`Megapixels: 33.2`（某些标签如 Quality 未输出） | MEASURED |
| ImageMagick 8K 内存 | `magick` PNG 生成峰值 RSS 约 801MB；JPEG 约 596MB | 0 | 与 Chromium 8K 相近，单张可行 | MEASURED |

- **MEASURED**：ImageMagick `magick` 支持 JPEG/PNG/WebP/JXL/HEIC/TIFF/OpenEXR/RSVG 等 delegates；libvips 支持 JPEG/PNG/WebP/JXL/HEIF(AVIF)/TIFF/EXR/SVG/PDF（jxl/heif 为 dynamic module）。
- **INFERENCE**：静态图生产链路可用「Chromium HTML/CSS 渲染 → PNG → ImageMagick 调色/合成/导出 JPEG/WebP/JXL」或 libvips 批处理；8K 单张内存 0.6–0.8GB，需要注意并发与 `/fast` 空间。渐变图压缩率不代表照片/复杂海报实际大小。

---

## 6. 对生产方向的直接判断

1. **4K stills（MEASURED + INFERENCE）**：Chromium 4000×6000（2:3）和 3840×2160 均已实测成功且尺寸准确；`magick`/`vips`/`exiftool` 可用。推荐作为海报/剧照主路径。
2. **8K stills（MEASURED + INFERENCE）**：7680×4320 与 8000×12000 均成功，但内存 307–722MB、耗时 4–8s；可做，但批量渲染需限并发，并避免同时跑 8K 视频编码。
3. **1080p/4K video masters（MEASURED + INFERENCE）**：软件 `libx264`/`libx265` 稳定且快（在 load 12–16 下 4K x265 0.88s/1s、x264 1.89s/1s）；master 输出可走 CPU。测试只覆盖 `preset medium, crf 18, yuv420p`；10-bit、slow preset、真实素材需另测。
4. **8K video masters（MEASURED + INFERENCE）**：可完成（x265 6.3s/1s，RSS ~4.5GiB），但主机可用内存低、swap 已高，且 `/fast` 仅 ~5G 空闲；8K 任务必须串行、输出放 `/` 或及时清理。
5. **NVENC / GPU 编码（MEASURED + INFERENCE）**：当前不可用（h264/hevc/av1 均 rc=187 `unsupported device (2)`）。同时段显存仅 221MiB free（`llama-server` 10.4GiB）。在释放显存并重测前，不要把 NVENC 作为生产依赖。
6. **libplacebo（MEASURED + INFERENCE）**：小尺寸能跑；4K 测试出现 `Failed creating FBO texture` / `Failed rendering image`，而 ffmpeg 仍返回 rc=0，存在“静默坏帧”风险。当前显存条件下不要用于 4K 成片；需 >1GB 空闲 VRAM 后复测。
7. **zscale（MEASURED + INFERENCE）**：可用但需在 lavfi/无元数据源上显式设置输入 colorspace（`setparams` 或 `min/tin/pin/rin`），否则 rc=187 `code 3074`。
8. **磁盘/内存（MEASURED + INFERENCE）**：`/` 有 436G 可用，`/fast` 仅 ~5G 且 100% 已用；大文件不要落 `/fast`。主机总内存 30Gi 但并发占用高，8K 编码/并发 Chromium 可能触发 swap 抖动。

---

## 7. 失败、拒绝与未解项

- **NVENC 失败根因未解（MEASURED 错误；根因 INFERENCE/未解）**：
  - 观测：`h264_nvenc`/`hevc_nvenc`/`av1_nvenc` 均 rc=187，`OpenEncodeSessionEx failed: unsupported device (2): (no details)` + `No capable devices found`。
  - 同时：`ffmpeg -init_hw_device cuda=cu:0` rc=0；Vulkan 选中 RTX 5070；`nvidia-smi` 显示显存仅 221MiB free（`llama-server` 占 10.4GiB），Encoder 利用率 0%、sessionCount 0。
  - 未做：释放 VRAM 后重测；单独验证 NVENC 硬件/驱动是否被 615.78.08 open kernel module 支持。未终止任何用户/其他 agent 进程。
- **libplacebo 4K 失败但 rc=0**：日志明确 `Failed creating FBO texture! Disabling advanced rendering..` 与 `Failed rendering image!`，`video:0KiB`；判为不可用/不可信（显存不足可能性高，未测释放显存后的行为）。
- **`zscale` 首次失败（rc=187）**：源无 colorspace 元数据导致；已用两种显式方案修复到 rc=0（见 3.3）。
- **`gradients` 单帧文件名 warning**：未加 `-update 1` 时 image2 提示 pattern；输出仍 rc=0。生产脚本应加 `-update 1` 或 `%03d`。
- **未测试**：
  - 真实电影/复杂素材的 4K/8K 比特率、体积、VMAF；当前仅 synthetic `testsrc` + CRF 18 medium。
  - 10-bit / 4:2:2 / 4:4:4 母版、`preset slow`、two-pass loudnorm、ProRes 4K、SVT-AV1 4K/8K 基准。
  - VAAPI/QSV/AMF 编码器（仅 `-hwaccels` 列出，未做功能测试）；AMD iGPU 的 Vulkan 设备存在，但未测其编码。
  - Chromium GPU raster / >8000×12000 / 多窗口并发；仅测软件光栅。
  - `melt` 和 `otiocat` 仅测 `--version`/help 与包版本，未做渲染/OTIO 解析功能测试。
  - libvips `vips-openslide.so` 缺 `libopenslide.so.1` 的 warning 未修（不影响本次静态图操作）。

---

## 8. 清理与源数据说明

- 本 lane 仅写入：
  - 本报告：`/fast/scratch/dawn/recon/wave1/20-host-capabilities.md`
  - 临时目录：`/fast/scratch/dawn/tmp/{probe,chrome,magick,enc}`（已全部 `rm -rf`；截图、编码 mp4、测试 HTML/PNG 均未保留）。
- **MEASURED**：清理命令 `rm -rf /fast/scratch/dawn/tmp/probe /fast/scratch/dawn/tmp/chrome /fast/scratch/dawn/tmp/magick /fast/scratch/dawn/tmp/enc` rc=0；未触碰 `/fast/scratch/dawn/tmp` 中其他 agent 的文件。
- 清理时最终快照（21:29:43）：`/` 436G avail；`/fast` 5.2G avail；load average `12.36 6.84 5.13`；RAM available `303Mi`，swap used `12Gi`（测量受并发活动影响，后续可能变化）。
