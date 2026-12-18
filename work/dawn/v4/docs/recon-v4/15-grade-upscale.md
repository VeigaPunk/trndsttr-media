# 15 · Grade / Upscale / 本地最高质量 finishing 侦察报告

Lane: ReconGradeUpscale · 2026-12-18 · 只读仓库/out/work；所有产物仅写入 `/fast/scratch/dawn-v4/tmp/ReconGradeUpscale`（已清理至 88KB）。无付费调用、无上传、无安装。数字若无特别说明均为 **MEASURED**。

## 1. 结论先行

1. **静帧最佳链（1080p→4K）**：`zscale lanczos`(RGB48) → `cas=0.3` → `format=rgb48le`（必须，见 §7 坑）→ `haldclut=tetrahedral`（`hald-dawn.png`）→ 16-bit PNG 母版。实测 D50 67.62（参照 64.54）、PSNR 28.97、SSIM 0.9601、1.67s/张。优于 `unsharp`（D50 73.32 但过锐）、`libplacebo`（VRAM 受限且更糊）、Real-ESRGAN（D50 73.76 但 PSNR 27.87 最低）。
2. **先放大后调色（order B）严格优于先调色后放大（order A）**：zscale 4K 同核下 PSNR 28.94 vs 28.45、D50 65.19 vs 62.81、SSIM 0.9609 vs 0.9569。8K 同趋势（28.30 vs 28.03，D50 20.30 vs 19.14）。静帧一律在目标分辨率做 Hald。
3. **8K 结论（G5 红线）**：1080p→8K 任何传统缩放 D50 约 20.3–20.7，而 8K 合成基准为 38.09 → **1080p 来源的 Lanczos 8K 不可宣传为 8K**。真 4K 来源→8K：`zscale lanczos` D50 35.72（基准 92.5%）、PSNR 33.89，可交付但需按 G5 记录“grade-assisted / upscale-assisted”。Real-ESRGAN animevideov3 x4 1080p→8K 单帧 4.15s（GPU0）得 D50 36.37/PSNR 28.41，接近基准，但属 AI 重绘，须逐镜目检 + D50 门控；两遍 x2→x2 D50 45.75、PSNR 26.28（过锐幻觉）不推荐。
4. **运动最佳链（4K）**：1080p 源 → Hald@1080p (RGB48) → `zscale` lanczos 4K → `yuv420p10le` bt709 limited → **x265 Main10 crf18 medium**（保底兼容母版）或 **SVT-AV1 10-bit crf24 preset 6**（RD 更优：0.64MB vs 0.72MB，PSNR 56.09 vs 54.85，VMAF 98.60 vs 98.51，2.35s vs 1.59s / 2s 合成片）。**10-bit 必选**：x265 10-bit 比 8-bit PSNR +2.75 dB 且体积更小（0.72 vs 0.84MB）。全链 4K 2s 合成片 1.65s（≈1.21× 实时）；高细节类内容（touchgate FX）4K 2s 为 4.96s、26.4MB（105.7 Mbps）。
5. **8K 运动**：`grade@1080 → zscale 8K → x265 crf20 fast` 全 2s 48 帧 10.31s（4.65 fps，0.19× 实时）、峰值 RSS 7.55GB、输出 1.51MB（合成片）；SVT-AV1 8K preset 8 更慢（2.6 fps 转码）。8K 编码需避开 llama-server 占用期（系统 30GB，已占 20.9GB RAM）。
6. **胶片颗粒**：必须加在**目标分辨率放大之后**。4K 上 `noise=alls=2:allf=t+u` 不增体积（0.72MB）且提升与参考的一致性（psnr_f24_ref 24.72→25.03）；`alls=4` +29%（0.93MB）；`alls=6` +314%（2.98MB）；在 1080p 放大前加 `alls=6` 体积爆到 10.84MB（+1400%）且 PSNR 跌到 45.72 → 绝对不要前置。`x265 -tune grain` 为保颗粒 +129%（1.65MB）。`noise` 两遍 framemd5 完全一致（确定性 MEASURED）。
7. **HDR/HLG 不建议伪造**：`zscale` 可正确输出 HLG/PQ 10-bit 标签（需写全 in/out 参数，否则 exit -22），HLG 往返 PSNR 46.85 dB（含两次 x265 crf16），`libplacebo` BT.2390 可跑；但源为 SDR sRGB，转换不增加动态范围。母版保持 **SDR BT.709 10-bit**；若未来做真 HDR 需线性重调色并保留 SDR trimaster。
8. **GPU 当前不可依赖**：NVIDIA RTX 5070 (12GB) 被 `llama-server` 占用 10.4–11.5GB，仅剩 86–365MB 空闲。导致：`libplacebo` 4K 多平面输出/8K 失败（"Failed creating FBO texture… Output requires multiple planes…"），4K NVENC 失败（"CreateInputBuffer failed: out of memory (10)"），`realesrgan-x4plus` GPU0 崩溃（vkAllocateMemory -2 / 段错误，仅 llvmpipe 能跑但极慢）。CPU 32 核（9950X）已足够快，推荐生产用 CPU 确定性链。

## 2. 本机工具链矩阵（MEASURED）

- FFmpeg n9.0.2（libavcodec 63.1.102），`--enable-libplacebo --enable-libzimg`；x264 0.165.3222（支持 `yuv420p10le`），x265 4.3（8/10/12-bit），SVT-AV1 v4.2.0，prores_ks（profile 0..5 = proxy/lt/standard/hq/4444/4444xq）。NVENC 驱动 13.1 可初始化（640×360 三编码器成功；4K 因显存 OOM 失败）。
- 滤镜：`zscale`（filter 0–6: point/bilinear/bicubic/spline16/spline36/lanczos/spline64；dither 0–3: none/ordered/random/error_diffusion）、`libplacebo`、`haldclut`、`lut3d`、`curves`、`huesaturation`、`colorbalance`、`cas`、`unsharp`、`deband`、`hqdn3d`、`nlmeans`、`bm3d`、`atadenoise`、`noise`、`tmix`、`vignette`、`libvmaf`、`psnr`、`ssim`。
- 图像：ImageMagick 7.1.2-34 Q16-HDRI（OpenCL/OpenMP；Lanczos/LanczosSharp/Jinc/…；`-hald-clut`）；OpenCV 5.0.0（Python，**CUDA 0**，`dnn_superres` 模块在但本机无任何 EDSR/ESPCN/FSRCNN 模型文件）；Pillow 13.0.0；numpy 2.5.4 / scipy 1.18.1 / skimage 0.26.0；cjxl/djxl 0.12.0；vips。
- AI 超分：`realesrgan-ncnn-vulkan`（20220424 二进制，**13:47 被其他 lane 重装迁移**：现位于 `~/.local/share/realesrgan/realesrgan-ncnn-vulkan`，`~/.local/bin/realesrgan-ncnn-vulkan` 为新符号链接；模型：realesr-animevideov3 x2/x3/x4、realesrgan-x4plus、realesrgan-x4plus-anime）。**Topaz 不存在**（PATH/文件系统无任何 Topaz 二进制或目录）；无 torch/basicsr/onnxruntime/diffusers。
- 硬件：AMD Ryzen 9 9950X 32T；RTX 5070 12GB（驱动 615.78.08）；`/fast` 仅剩 5.6GB（测试前 6.0GB）→ 大母版必须放 `/home`。

## 3. 基准与指标校准

- 资产：`work/dawn/v3/fx/hald-dawn.png` 512×512 16-bit sRGB（64³ Hald，sha256 `2311bc7ff5507cd8…`），`dawn-grade-e.vf` sha256 `e9dc07c2f427d2f9…`，与圣经一致。
- D50（p-final 法，OpenCV `INTER_LANCZOS4` 50% → 8-bit gray → 4 邻域 `[0,1,0;1,-4,1;0,1,0]` float32 `filter2D` → SD）校准：`character-dawn-v2-4k.png` 23.75（critique-input 23.76）、`dawn-head-v3.png` 44.90（44.91）、`monolith1-plate-v3.png` 29.86（29.86）→ 指标实现一致。
- Hald vs 直连 `dawn-grade-e.vf`（1080p 合成帧）：PSNR 45.28 dB、SSIM 0.9975（圣经 38.5 dB 为另一图，同量级）。ImageMagick `-hald-clut` vs ffmpeg `haldclut`：PSNR 55.86 dB、D50 相同（73.94）→ 精度略异，生产统一用 ffmpeg `haldclut`。
- 合成基准：自研解析测试图（平滑天空渐变+太阳光晕+自然多倍频纹理+zone plate+1/2/3px 细线条码+7 色块+可控细颗粒），`src1080` = 解析 4K 图经 Lanczos4 降 1080p；2s 24fps 1080p 源为 10-bit HEVC crf12（552KB）。PSNR 绝对值偏低（28–29 dB）是因为 zone plate/亚像素条码在 1080p 不可逆丢失；平坦天空区平均绝对差仅 0.83/255（PSNR 47.12）、低通到 1080p 后 PSNR 39.35 dB，证明色调/矩阵链正确。
- 基准 D50：4K graded 64.54（t=1.0 时 64.44；未调色 59.76）；8K graded 38.09（按 G5 50% 缩到 3840×2160 后计算）/ 未调色 37.50。8K 基准缩回 4K 与 4K 基准 PSNR 36.80、D50 60.18（一致性良好）。

## 4. 4K 静帧：1080p→4K + Dawn grade（`ref4k_t00_graded8.png` 参照，3840×2160，全片同法）

| 方法 | 顺序 | wall s | PNG8 KB | D50 | PSNR | SSIM |
|---|---|---:|---:|---:|---:|---:|
| sws bicubic | B up→grade | 1.67 | 5174 | 65.14 | 28.56 | 0.9612 |
| sws lanczos | B | 1.83 | 5577 | 65.20 | 28.94 | 0.9609 |
| zscale lanczos | B | 1.81 | 5576 | 65.19 | 28.94 | 0.9609 |
| zscale spline36 | B | 1.76 | 5423 | 64.39 | 28.84 | 0.9609 |
| zscale lanczos + cas0.3 | B | 1.98 | 5968 | 67.62 | 28.97 | 0.9601 |
| zscale lanczos + unsharp 5:5:0.5 | B | 1.97 | 6066 | 73.32 | 28.80 | 0.9594 |
| libplacebo ewa_lanczos (RGB) | B | 3.09 | — | 58.11 | 28.97 | 0.9608 |
| zscale lanczos | A grade→up | 1.80 | 5533 | 62.81 | 28.45 | 0.9569 |
| libplacebo ewa | A | 3.62 | 6414 | 54.49 | 28.42 | 0.9538 |
| ImageMagick Lanczos | B | 4.41 (resize 2.85) | 5505 | 65.26 | 28.96 | 0.9611 |
| ImageMagick LanczosSharp | B | 4.28 | 5474 | 66.87 | 28.96 | 0.9614 |
| OpenCV INTER_LANCZOS4 | B | 1.93 (resize 0.16) | 5792 | 64.47 | 29.10 | 0.9597 |
| Real-ESRGAN animevideov3 x2 (GPU0, 1.75s) | B | 3.75 | 6399 | 73.76 | 27.87 | 0.9541 |

- 结论：质量差距在 0.1–0.3 dB；zscale/cv2/magick Lanczos 等价，ffmpeg zscale 赢在 16-bit 线性管线与单命令可复现；`cas=0.3` 是唯一兼顾细节提升（D50 +2.4）且不伤 PSNR（+0.03）的锐化；`unsharp` 伤 PSNR/SSIM。
- 推荐命令已实测（修正 `format` 后 D50 67.62 / PSNR 28.97 / SSIM 0.9601，PNG16 34.82MB，1.67s）：
```bash
ffmpeg -y -i IN.png -i work/dawn/v3/fx/hald-dawn.png -filter_complex \
"[0]format=rgb48le,zscale=w=3840:h=2160:filter=lanczos:rangein=full:range=full:primariesin=709:primaries=709:transferin=iec61966-2-1:transfer=iec61966-2-1:matrixin=709,format=rgb48le,cas=strength=0.3,format=rgb48le[a];[a][1:v]haldclut=interp=tetrahedral,format=rgb48le" \
-frames:v 1 -pix_fmt rgb48le OUT_4k_master.png
```

## 5. 8K 静帧：1080p→8K 与 4K→8K

| 方法 | 来源 | wall s | PNG8 MB | D50(8K→50%) | PSNR |
|---|---|---:|---:|---:|---:|
| 基准 ref8k graded | — | — | 25.00 | 38.09 | — |
| sws lanczos | 1080p | 4.08 | 15.17 | 20.32 | 28.30 |
| zscale lanczos | 1080p | 3.97 | 15.16 | 20.30 | 28.30 |
| zscale spline36 | 1080p | 3.81 | 14.79 | 19.67 | 28.19 |
| zscale lanczos + cas0.3 | 1080p | 4.29 | 15.49 | 20.68 | 28.35 |
| zscale lanczos (order A) | 1080p | 3.97 | 15.15 | 19.14 | 28.03 |
| OpenCV Lanczos4 | 1080p | 4.22 | 15.18 | 20.55 | 28.44 |
| Real-ESRGAN animevideov3 x4 (GPU0, 4.15s) | 1080p | 12.29 | 25.77 | 36.37 | 28.41 |
| Real-ESRGAN anime x2→x2 (6.79s) | 1080p | 14.69 | 23.60 | 45.75 | 26.28 |
| zscale lanczos | 4K 源 | — | 19.91 | 35.72 | 33.89 |
| sws lanczos | 4K 源 | — | 19.91 | 35.74 | 33.89 |
| Real-ESRGAN animevideov3 x2 (GPU0, 4.45s) | 4K 源 | — | 22.94 | 48.07 | 29.52 |
| libplacebo ewa | 任意 | FAIL | — | — | — |

- 1080→8K AI x4 的 D50 36.37 接近基准 38.09，但 PSNR 与 Lanczos 持平（28.41），属纹理重绘；两遍 AI 与 4K→8K AI 都显著超基准 D50（过度锐化/幻觉）。
- 8K 静帧格式体积（合成图）：PNG16 78.7MB、PNG8 26.2MB、JXL lossless16 23.7MB（1.42s）、JPEG q95 4.33MB（0.61s）、JXL q90 0.87MB（1.54s）。
- 4K 静帧格式体积（同一 graded 图）：PNG16 34.3MB、PNG8 5.7MB、JXL lossless16 22.4MB（1.02s）、JPEG q95 1.67MB（PSNR 47.69 vs PNG8）、JXL q90 0.38MB（PSNR 42.51）、AVIF q90 0.49MB、WebP q90 0.42MB（PSNR 40.17）。
- 静帧交付建议：母版 PNG16（或 JXL lossless16 省 30–35% 且快）；网络交付 JPEG q95（兼容）或 JXL q90（体积 1/4、PSNR 42.5 dB）。

## 6. 运动：2s 合成 1080p24→4K/8K + Dawn grade

### 6.1 编码器对比（4K 10-bit mezz → 2s 48 帧，24fps；合成片内容极简，体积仅作相对比较）

| 编码 | wall s | MB | Mbps | PSNR vs mezz | SSIM vs mezz | VMAF vs mezz | D50 f24 |
|---|---:|---:|---:|---:|---:|---:|---:|
| x265 10b crf18 medium | 1.48 | 0.72 | 3.0 | 54.85 | 0.9989 | 98.51 | 64.33 |
| x265 10b crf16 medium | 1.48 | 0.89 | 3.7 | 56.09 | 0.9991 | — | 64.39 |
| x265 10b crf20 medium | 1.45 | 0.58 | 2.4 | 53.60 | 0.9987 | — | 64.23 |
| x265 10b crf18 slow | 2.55 | 0.78 | 3.3 | 55.14 | 0.9989 | — | 64.42 |
| x265 10b crf18 medium `-tune grain` | 2.12 | 1.65 | 6.9 | 56.16 | 0.9990 | — | 64.46 |
| x265 **8b** crf18 medium | 1.25 | 0.84 | 3.5 | 52.10 | 0.9961 | — | 64.46 |
| x264 8b crf16 slow | 2.69 | 1.79 | 7.5 | 51.64 | 0.9959 | 98.33 | 64.49 |
| x264 10b crf16 slow | 4.00 | 1.28 | 5.4 | 54.32 | 0.9987 | — | 64.39 |
| SVT-AV1 10b crf24 preset 6 | 1.98 | 0.64 | 2.7 | 56.09 | 0.9991 | 98.60 | 64.31 |
| SVT-AV1 10b crf24 preset 4 | 22.12 | 0.59 | 2.5 | 56.04 | 0.9991 | — | 64.29 |
| SVT-AV1 10b crf30 preset 6 | 1.98 | 0.47 | 2.0 | 54.60 | 0.9989 | — | 64.15 |
| ProRes 422 HQ 10b (profile 3) | 1.29 | 99.49 | 417.3 | 61.62 | 0.9998 | 99.00 | 64.30 |
| ProRes 4444 10b (profile 4) | 1.68 | 128.51 | 539.0 | 69.71 | 0.9999 | — | 64.61 |
| ProRes 4444XQ 10b (profile 5) | 1.67 | 138.28 | 553.1 | — | — | — | — |
| FFV1 level3 10b (mkv) | 0.69 | 83.32 | 333.3 | — | — | — | — |
| HLG zscale + x265 10b crf18 | 1.53 | 0.51 | 2.1 | 20.86* | 0.9626* | — | 42.18* |
| NVENC hevc/av1/h264 4K | FAIL | — | — | — | — | — | — |

*HLG 数值是 SDR 度量下与 SDR mezz 的必然差异，不代表质量。* 参照 D50 64.44（t=1.0）。

- **10-bit 是硬要求**：x265 10-bit 优于 8-bit 2.75 dB 且文件更小；x264 同理（10-bit 1.28MB/54.32dB vs 8-bit 1.79MB/51.64dB），但 X.264 10-bit（High10）兼容性较窄，仅作母版/存档。
- **SVT-AV1 crf24 preset6 是速度/体积/画质最佳点**（比 x265 crf18 小 11%、高 1.2 dB、VMAF +0.10，编码 1.5× 慢）；preset4 慢 10 倍换 8% 体积不值。
- **存档/剪辑中间母版**：FFV1 lv3（0.69s）或 x264 qp0 10-bit（76MB/2s 合成）最快最小；ProRes 422HQ/4444/4444XQ 供 NLE 交换（417–553 Mbps）。180h 全片不可常驻 ProRes（>30TB 级，INFERENCE）。
- **全链 4K 单命令**：`grade@1080 → zscale 4K → x265 crf18 medium` 总耗时 **1.65s / 2s**（1.21× 实时）；libplacebo YUV 链失败输出 372KB、PSNR 20.52（不可用）。
- **真实内容体积参照**（2s）：`touchgate-slit-scan`（56.2% <8%L，void-native 跳过调色）4K x265 crf18 medium = **26.44MB / 4.96s**（105.7 Mbps，0.40× 实时）；`v3-07-stargate-seedance`（79.5% <8%L）仅 0.44MB/1.83s。说明合成图 0.72MB 远低于高细节内容；真实成片码率需在亮部/复杂镜头抽测（INFERENCE：crf18 4K 10-bit 约 20–60 Mbps）。
- **颗粒**：见 §1.6 数据；4K `noise=alls=2:allf=t+u` 体积不变且 fidelity 改善；配 x265 `-tune grain` 或 alls=4。前置 1080p 加颗粒体积爆炸（10.84MB）。
- **HDR/HLG**：`zscale=rangein=limited:range=limited:primariesin=709:primaries=2020:transferin=709:transfer=arib-std-b67:matrixin=709:matrix=2020_ncl,format=yuv420p10le` + x265 + `-color_primaries bt2020 -color_trc arib-std-b67 -colorspace bt2020nc -color_range tv` 工作并写入正确标签；PQ (`smpte2084`) 也 exit 0；HLG→709 往返 PSNR 46.85 dB；`libplacebo=tonemapping=bt.2390:peak_detect=false` 可解码。**缺 matrixin/primariesin/transferin 会 exit -22**。
- **滤镜速度**（1080p 2s 48f，10-bit）：`deband` 0.20s、`hqdn3d` 0.25s、`cas=0.3` 0.25s、`noise` 0.19s；`nlmeans` 8 帧就 8.05s（≈1 fps）→ 仅静帧/极短插入可用。

### 6.2 8K 运动（2s 1080p→8K + grade）

- 全链 `grade@1080 → zscale=7680:4320:filter=lanczos → yuv420p10le → libx265 crf20 preset fast`：**10.31s / 2s（4.65 fps，0.19× 实时）**，maxrss **7.55GB**，1.51MB，48 帧，Main10 yuv420p10le，解码 0 错。首帧对比 8K 基准：D50 20.45（基准 38.09）、PSNR 24.66 → 与静帧同结论：纯缩放 8K 细节不达标。
- 8 帧测速：8K x265 fast 1.19s（6.7 fps）；8K SVT-AV1 preset8 3.08s/8f（2.6 fps）；4K mezz→8K zscale+x265 fast 1.41s/8f（5.7 fps）。
- 8K 合成片体积极小（1.5MB/6 Mbps），高细节 8K 需实测；8K 编码内存 7.5GB 在 llama-server 运行时存在 OOM 风险。

## 7. 关键坑与证据

- **`cas` 后必须显式 `format=rgb48le`**：`cas` 输出为平面格式，省略时 `haldclut` 按打包 RGB 误读，出现通道轮转（BGR 均值从 [40,59,74] 变为 [74,40,59]），PSNR 跌到 16.12 dB（MEASURED）。正确写法 `...,format=rgb48le,cas=strength=0.3,format=rgb48le[a];[a][1:v]haldclut...`。
- **Real-ESRGAN x4plus**：`-s 2`（非原生倍率）输出错位（与 4K 参照 SSIM 0.44，而 `-s 4` 再降采样 SSIM 0.783，D50 107.9 vs 参照 110.4，与 Lanczos 0.796/102.7/20.56 基本持平）；**必须用原生 `-s 4`**。x4plus GPU0 因显存不足崩溃（`vkAllocateMemory failed -2` / 段错误）；llvmpipe `-g 2` 可跑：480×270 x4 31.8s（外推全 1080p 约 6 分钟/帧，INFERENCE）。animevideov3 x2/x4 在 GPU0（约 365MB 空余下）可用：1080p→4K 1.75s，1080p→8K 4.15–4.89s，4K→8K 4.45s。
- **libplacebo**：1080p→4K RGB 单帧 OK（3.09s）；1080p→4K 输出 YUV 多平面在 4K 视频链报 FBO 失败并产出坏帧（PSNR 20.52）；4K 输入 deband 报 "Failed creating FBO texture! Disabling advanced rendering.. Failed dispatching scaler.. disabling"；8K 失败。均与 GPU 仅剩 365MB 一致。
- **NVENC**：4K `hevc_nvenc` 报 `CreateInputBuffer failed: out of memory (10)`；仅在极小分辨率可用，不适合当前生产。
- **覆盖率门控**：`v3-07-stargate` 暗像素 79.5%、`touchgate` 56.2%（均 ≥45%）→ 按圣经 §5 跳过 Dawn grade（void-native）；白房间不调色；Hald 在 4K/8K 上直接调色可行（4K Hald 1.69s，8K 8.21s 含 PNG16 写出）。

## 8. 推荐 v4 生产链（可直接执行）

**静帧（4K 母版）**
```bash
HALD=work/dawn/v3/fx/hald-dawn.png
ffmpeg -y -i IN.png -i "$HALD" -filter_complex \
"[0]format=rgb48le,zscale=w=3840:h=2160:filter=lanczos:rangein=full:range=full:primariesin=709:primaries=709:transferin=iec61966-2-1:transfer=iec61966-2-1:matrixin=709,format=rgb48le,cas=strength=0.3,format=rgb48le[a];[a][1:v]haldclut=interp=tetrahedral,format=rgb48le" \
-frames:v 1 -pix_fmt rgb48le OUT_4k.png        # 母版 PNG16；同时留 8-bit PNG/JPEG q95/JXL q90 交付
```
- 4K→8K：`w=7680:h=4320`（仅当真 4K 源；1080p 源不要宣称 8K；G5 D50 门控 ≥35）。
- void-native 帧（≥45% <8%L）跳过 `haldclut` 节点；白房间不调色。
- 批处理替代：OpenCV `INTER_LANCZOS4` 最快（0.16s/4K）但需随后用 ffmpeg Hald；不要用 ImageMagick `-hald-clut` 混搭（与 ffmpeg 有 55.86 dB 级差）。

**运动（4K 交付母版）**
```bash
ffmpeg -y -i IN.mp4 -i "$HALD" -filter_complex \
"[0:v]format=rgb48le[a];[a][1:v]haldclut=interp=tetrahedral,format=rgb48le,zscale=w=3840:h=2160:filter=lanczos:rangein=full:range=full:primariesin=709:primaries=709:transferin=iec61966-2-1:transfer=iec61966-2-1:matrixin=709:matrix=709:range=limited,format=yuv420p10le[o]" \
-map "[o]" -an -c:v libx265 -crf 18 -preset medium -x265-params log-level=error \
-pix_fmt yuv420p10le -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv OUT_4k.mp4
```
- 备选 AV1：`-c:v libsvtav1 -crf 24 -preset 6 -pix_fmt yuv420p10le`（更小更优，慢 1.5×）；H.264 兼容：`-c:v libx264 -crf 16 -preset slow -pix_fmt yuv420p`（8-bit）。
- 颗粒：在放大后（`zscale` 之后、编码前）加 `noise=alls=2:allf=t+u`（或 4）；要保颗粒用 x265 `-tune grain`；禁止在 1080p 阶段加。
- 8K 运动：同图改 `7680:4320` + `-c:v libx265 -crf 20 -preset fast`（约 0.19× 实时，需 8GB 空闲 RAM）；仅用作真 4K→8K/AI-validate 的内容，标注 grade-assisted/upscale-assisted。
- 中间母版/存档：`-c:v ffv1 -level 3 -slices 24 -slicecrc 1 -pix_fmt yuv420p10le` 或 `libx264 -preset ultrafast -qp 0 -pix_fmt yuv420p10le`；NLE 交换用 `prores_ks -profile:v 3 -vendor apl0 -pix_fmt yuv422p10le`（或 4/5）。
- 不做假 HDR/HLG；母版统一 SDR BT.709 10-bit 显式标签。`deb`/`hqdn3d` 可用（毫秒级）；`nlmeans` 仅静帧。`libplacebo`/NVENC/AI 超分仅在释放 GPU 显存后再启用。

## 9. 缺口与风险

- 显存/内存竞争：llama-server 占 11GB VRAM（剩 365MB）和 20.9GB RAM；阻塞 libplacebo 4K/8K、NVENC 4K、realesrgan-x4plus，并让 8K x265（峰值 RSS 7.55GB）有 OOM 风险。需排期停 llama-server 或在空闲窗口做 GPU 测试。
- 真实内容覆盖：本机唯一可读亮部素材缺失（现有 shot 暗部 79.5%，touchgate 56.2% 旁路调色）；真实电影镜头的 4K/8K 码率与耗时需用样片复测。合成测试对细节极苛刻（PSNR 28–29 dB 为高频损失，不是颜色误差）。
- 8K 声称：纯 Lanczos 1080p→8K D50 20.7 远低于 G5（≥35）；4K→8K 35.7 恰好过线；AI x4 36.4 可用但需防幻觉，且 48 帧×4.15s≈200s/2s（无直通管线，ncnn CLI 文件 I/O 生成 43MB PNG/帧，不适合直接做全片）。
- `/fast` 仅 5.6GB 空闲：不要把 8K/ProRes/FFV1 母版写入 `/fast`；本次测试产物已全部清理（仅留 88KB 脚本/日志）。
- 安装记录：本 lane 未安装/升级任何软件。观察：`~/.local/bin/realesrgan-ncnn-vulkan` 于 13:47 被其他 lane 迁移至 `~/.local/share/realesrgan/`（旧目录 `~/.local/share/realesrgan-ncnn-vulkan-20220424` 仍在），期间曾出现短暂 Permission denied，之后新路径可用。
