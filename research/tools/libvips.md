# libvips（vips 8.18.7）· trndsttr-media 侦察

**裁决：`optional`**。不是视频路径组件；在"封面/缩略图/大图预览"边界上，它是唯一一条命令产出标准瓦片金字塔的本地 CLI。若仓库契约严格限定为"视频→上传"，应降为 `reject`（视频侧无 niche）。

证据分级：`documented` = 官方文档；`environment_observed` = 本机 CLI/包元数据实查；`empirically_tested` = 无（本项只许 `vips --version`，未跑 fixture）；`unavailable` = `vips-openslide` 模块（依赖库缺失，加载失败）。

## 1 精确调用与产物
```
vips dzsave src.jpg out/dz --tile-size 512 --overlap 0 --depth onepixel --suffix '.jpg[Q=82]'
```
产物：`out/dz.dzi`（XML，含 TileSize/Overlap/Format 及每层一个 `<Size>`）+ `out/dz_files/<level>/<col>_<row>.jpg`。layout 枚举 `dz|zoomify|google|iiif|iiif3`；container `fs|zip|szi`（输出名以 `.zip`/`.szi` 结尾即单文件归档）；另有 `--skip-blanks`、`--region-shrink mean|median|mode|max|min|nearest`、`--angle d0|d90|d180|d270`、`--suffix '.jpg[Q=90]'` 逐瓦片编码选项。
日常缩略：`vipsthumbnail cover.jpg --size 1280x720 --smartcrop attention --output-profile srgb --path 'thumb_%s.jpg[optimize_coding,keep=none]'`。
本机（environment_observed）：`vips-8.18.7`；`/usr/bin/{vips,vipsthumbnail,vipsheader}` 均在；`pacman -Q libvips` → `libvips 8.18.7-1`（Arch，2026-10-20）。上游 `v8.19.0`（2026-11-30）、`v8.18.8`（2026-11-27）。

## 2 相对本机 FFmpeg n9.0.2 的独有 niche
实查 `ffmpeg -decoders/-demuxers/-muxers/-filters`（environment_observed）：

| 能力 | FFmpeg n9.0.2 | libvips 8.18.7 |
|---|---|---|
| 瓦片金字塔 / DeepZoom / IIIF 输出 | 无（`-vf tile` 只出单张拼图） | `dzsave` 5 种 layout + zip/szi |
| 分块金字塔 TIFF | 无 | `tiffsave --tile --pyramid --subifd` |
| HEIC/HEIF 输入 | 无 demuxer/decoder | `heifload`（libheif，dynamic） |
| 相机 RAW | 无（仅 `rawvideo`） | `dcrawload`（50+ 扩展名） |
| PDF 输入 | 无 | `pdfload`（poppler） |
| ICC 配置文件像素变换 | 仅 `iccdetect`/`iccgen` | `icc_transform`/`icc_import`/`icc_export`（lcms2） |
| 内容感知裁切 | 无（只有 `cropdetect` 黑边） | `smartcrop attention / entropy` |

支撑证据（environment_observed，`vips --vips-config`）：`JXL load/save with libjxl: true (dynamic module: true)`、`HEIC/AVIF load/save with libheif: true (dynamic module: true)`、`PDF load with poppler-glib: true`、`RAW load with libraw_r: true`、`ICC profile support with lcms2: true`。本报告仅额外跑了只读自省（`--vips-config`、`-l foreign`、各 operation 的 usage），未执行任何图像变换。

**避免误判**：本机 FFmpeg 已含 `librsvg` 解码器（SVG 输入不缺）、`libjxl` 编解码器（`ffmpeg -h encoder=libjxl` 有 "Encoder libjxl"）、`avif` muxer、exr/tiff/webp 解码——这些均不构成 niche，已从表中剔除。
最硬观测（documented）：10,000×10,000 JPEG 缩略 `0.317s`，`--linear` 时 `4.660s`；差值来自 shrink-on-load（解码域缩放）。FFmpeg 侧无文档化等效路径，`-lowres` 仅少数视频解码器支持[INFERENCE]。

## 3 许可与维护
LGPL-2.1-or-later（docs 首页 License 与 pacman 元数据一致）；源 `https://github.com/libvips/libvips`；8.18 系列仍在出补丁，8.19.0 为主分支最新。

## 4 trndsttr 结构契合
硬测试"原样服务还是逼我们变形"→ 原样：纯本地 CLI + C 库，无网络、无鉴权、无 schema；退出码与 stdout 可管道，每个 operation 即子命令（文档 §Operation database and APIs："the command-line interface uses introspection to run any libvips operation"），产物是标准 DZI/IIIF/TIFF 而非私有中间层。无需 client-side patch，无 vendor 变 SSoT 风险。扣分项：只覆盖静态图，视频时间轴/音频完全缺席，故为可选叶子而非主干；无 patch、无 wrapper 计划。

## 5 探针（本项未执行；grammar 备查）
```
mkdir -p /fast/scratch/trndsttr-media/probes/libvips
vips black /fast/scratch/trndsttr-media/probes/libvips/sq.v 1024 1024 --bands 3
vips dzsave /fast/scratch/trndsttr-media/probes/libvips/sq.v /fast/scratch/trndsttr-media/probes/libvips/dz \
  --layout dz --depth onepixel --tile-size 512 --overlap 0 --suffix '.jpg[Q=82]'
grep -c '<Size' /fast/scratch/trndsttr-media/probes/libvips/dz.dzi    # 期望 11
vipsheader /fast/scratch/trndsttr-media/probes/libvips/dz_files/0/0_0.jpg  # 期望 512x512
```
断言依据：1024→1 每层减半 = 11 层；level0 为 2×2 的 512 瓦片。

## 6 主源（本 session 实取）
1. `https://www.libvips.org/API/current/making-image-pyramids.html` §"Using > Building image pyramids"：`vips_dzsave()` 兼容 DeepZoom/Zoomify/Google，`--container zip`、`--depth one` 切片、`--suffix .jpg[Q=90]`。
2. `https://www.libvips.org/API/current/how-it-works.html` §Regions / Partial images / Data sources："An image can be very large, much larger than the available memory"；§Data sinks 描述分块流式写出。
补充（同为实取）：`using-vipsthumbnail.html`（0.317s/4.660s 实测）；`github.com/libvips/libvips/releases`（8.18.8/8.19.0 版本与变更）。

## 7 缺口与风险
- **环境瑕疵（environment_observed）**：可选模块 `vips-openslide.so` 加载失败（缺 `libopenslide.so.1`），每次调用 stderr 打 `VIPS-WARNING`，退出码仍 0；集成需 `2>/dev/null` 或只解析 stdout。
- 版本落后一档（8.18.7 vs 8.18.8/8.19.0）；8.18.8 多为越界/竞态修复，CLI 用法不受影响，不建议为此做部分升级。
- `dzsave` 产出大量小文件（inode 压力），批量场景用 `.zip`/`--container zip`；批处理限流用 `--vips-concurrency N`、`--vips-cache-max-memory N`。
- jxl/heif/poppler/magick 均为 dynamic module，加载失败会静默降级，自检应读 `vips --vips-config`。
- 未验证：IIIF3 目录命名、`--skip-blanks` 数值语义、CMYK JPEG 经 `icc_transform` 的实际结果。
- 安装记录：本次未安装或升级任何包。
