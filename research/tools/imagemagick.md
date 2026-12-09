# imagemagick — TOOL 评估（2026-12-09）

**结论先行：`optional`。** 通过 trndsttr 硬测试（纯本地 CLI、无 auth/网络关键路径、原生输出即可消费、无需为缺口打补丁），但只覆盖“静帧→封面/缩略图”生态位；FFmpeg n9.0.2 仍是视频基底。若 ytchan 把 1280×720 封面生产列为正式产物，则升 `adopt`。

## 1. 身份、版本、许可
- environment_observed：`magick -version | head -n 2`
  ```
  Version: ImageMagick 7.1.2-34 Q16-HDRI x86_64 c5d4ca8a0:20261014 https://imagemagick.org
  Copyright: (C) 1999 ImageMagick Studio LLC
  ```
- environment_observed：Arch 包 `imagemagick 7.1.2.34-2`；delegates 含 `heic jxl lcms openexr pango rsvg uhdr webp`；模块 `heic jxl uhdr video`；`magick -list font` 可见 `DejaVu-Sans-Bold` 等 1042 个字体。
- documented：上游最新 `7.1.2-37`（2026-12-06），changelog 显示周更节奏；本地落后 3 个补丁版。
- 许可：ImageMagick License（Apache-2.0 风格，允许商用与闭源再分发，须保留声明）。源码：https://github.com/ImageMagick/ImageMagick

## 2. 一条精确调用
```
magick frame.heic \
  -profile /usr/share/color/icc/colord/sRGB.icc \
  -resize '1280x720^' -gravity center -extent 1280x720 \
  \( -size 1280x152 -background '#000000B0' -fill white \
     -font DejaVu-Sans-Bold -pointsize 54 -gravity center \
     caption:'自动换行的标题\n第二行' \) \
  -gravity south -composite -strip -quality 88 thumbnail.jpg
```
- 输入 `frame.heic`（或 PSD/PNG/JPEG/JXL/EXR）；输出 `thumbnail.jpg`，1280×720 sRGB、无 EXIF。
- `caption:` 在 `-size` 宽度内自动换行；给足 `-size` 且省略 `-pointsize` 时按区域最佳拟合（documented：https://usage.imagemagick.org/text/#caption）。
- `-profile` 是 operator，按命令行顺序逐次转换（documented：#profile）；源文件无嵌入 profile 时只附加不转换，需先赋源 profile。

## 3. 唯一生态位（vs 本机 FFmpeg n9.0.2）
environment_observed（`ffmpeg -formats/-encoders/-decoders`）：
- FFmpeg 有 `E avif`、`exr`/`qoi` 编码器、`psd`/`libjxl` 解码器；**无 HEIC/HEIF 任何 demuxer/decoder/muxer，无 PSD 编码/muxer，无 JXL 编码器**。
- 因此可交付的差异化产物是：**HEIC 直接摄取 + PSD(alpha) 写出 + JXL 编码 + lcms ICC 转换（`-intent`/`-black-point-compensation`）+ caption 自动排版，一次无状态调用完成**。同一产物在 FFmpeg 侧至少需 libheif/avifenc 加额外排版脚本。
- documented：formats 页 PSD 行注明 “Supports alpha blending, adjustment layers, and opacity masks”；HEIC/EXR/JXL 分别依赖 libheif/OpenEXR/libjxl delegate。

## 4. 探针（仅语法，未执行）
分配只允许 `magick -version` 只读探测，故未创建 fixture。低成本探针：
```
magick -size 64x64 xc:'#3366cc' /fast/scratch/trndsttr-media/probes/p.psd \
 && magick identify -format '%m %wx%h %[colorspace]\n' /fast/scratch/trndsttr-media/probes/p.psd
```
断言：退出码 0，输出 `PSD 64x64 sRGB`（验证 FFmpeg 缺失的 PSD 写路径）。文本路径可用 `-size 320x caption:'...'` 并断言宽度 320。

## 5. 官方来源（本会话核验）
1. https://imagemagick.org/formats/#supported — “Supported Image Formats” 表：HEIC/AVIF/JXL/PSD/EXR/UHDR 的 RW 语义与 delegate 依赖。
2. https://imagemagick.org/command-line-options/#profile — “-profile filename” 的 ICM/IPTC 添加与逐次转换语义；同页 `#intent`、`#black-point-compensation`。
辅助：https://usage.imagemagick.org/text/#caption（换行/最佳拟合）、https://imagemagick.org/changelog/（7.1.2-37）。

## 6. 缺口与风险
- `unavailable`：UHDR。模块 `/usr/lib/ImageMagick-7.1.2/modules-Q16HDRI/coders/uhdr.so` 存在，但 `ldd` 报 `libuhdr.so.2 => not found`，故 `magick -list format` 无 UHDR 条目；装 libultrahdr 后才可用（本会话未安装）。
- 未 `empirically_tested`：HEIC 读取、PSD 写、JXL 编码、caption 排版均只到 documented + environment_observed；除版本/列表读取外未生成任何 fixture。
- policy：本地 `policy.xml` 无限制规则（默认开放）；`-list delegate` 含 `http:decode/https:decode`（curl）与 `video:decode`（shell 调 ffmpeg）。处理不可信文件名前应收紧 coder/path 策略（原生配置，非补丁）。
- 安全：上游周更且 changelog 密集 GHSA 修复；本地 -34 落后 -37，升级须走完整 `pacman -Syu` 门禁。
- 性能：Q16-HDRI 内存/CPU 高于 8-bit；批量应加 `-limit memory/map`。caption 最佳拟合会多次重排，文档自述可能慢 10 倍，热路径应固定 `-pointsize`。
- `-strip` 会连同刚应用的 ICC 一起删除；下游需按 sRGB 解释，或改为仅删 EXIF。
- 封面 ≤2MB 上限需用 `identify -format '%b'` 自行校验；`jpeg:extent` 本会话未在官方文档定位，不作为承诺。
- FFmpeg 侧结论仅对本机 n9.0.2 成立；换版本需重跑 `-formats/-encoders` 列表。

## 7. 结论
`optional`。结构契合：单二进制、无守护进程、无认证、确定性的文件→文件契约，输出 PNG/JPEG/WebP/HEIC/PSD/JXL 等可直接消费；无需客户端补丁，缺口（UHDR 依赖）是环境安装项而非厂商能力缺失。它是 FFmpeg 视频管线的补充而非替代；在“静帧摄取 + 封面排版 + ICC 正确性”上是对本机 FFmpeg n9.0.2 的严格增量，且不迫使工具链改变 schema 或层级。
