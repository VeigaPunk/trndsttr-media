# zscale 侦察报告

日期：2026-12-09。基线与范围：FFmpeg n9.0.2（含 libplacebo）；只执行了 `ffmpeg -hide_banner -h filter=zscale`。

## 结论

`zscale` 不是独立 CLI 或独立二进制，而是 FFmpeg 内链接 zimg（z.lib）的视频滤镜。本机基线 FFmpeg n9.0.2 已编译并暴露该滤镜，help 命令退出码 0（environment_observed）。相对基线 FFmpeg 没有可独立采纳的新能力，**trndsttr 判 `reject`（作为外部工具）**；它只能作为基线 filtergraph 的可选实现，不构成新依赖。

置信度：高——身份、基线可用性、无独立 CLI 由 help/源码/上游文档一致支持；中——主机 zimg 具体版本与跨版本性能未测。

## 1. 身份、版本、精确调用

- 组件：FFmpeg `zscale` filter（`libavfilter/vf_zscale.c`），依赖 zimg。
- 版本：`zscale` 无独立版本号，随 FFmpeg 发布；本机 FFmpeg n9.0.2 源码已核对。上游 zimg 最新 release **3.0.6**（commit `f819b14`，2025-08-15）；master 最近提交 2026-11-22。
- 上游交付为 C++ 库（libzimg），未见独立 `zscale` 可执行文件；调用面是 FFmpeg filtergraph。
- 调用（输入 `input.mp4`，输出 `output.mp4`）：

```bash
ffmpeg -y -i input.mp4 -vf "zscale=w=1280:h=720:filter=lanczos:rangein=tv:range=tv:primariesin=709:primaries=709:transferin=709:transfer=709:matrixin=709:matrix=709:dither=error_diffusion" -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a copy output.mp4
```

输出保持输入 DAR，zscale 通过改写 SAR 实现；音频直通。

## 2. 相对 FFmpeg n9.0.2 的独特能力

**没有独立、可观测的 niche。** 本机 help 显示其能力为缩放、range/primaries/transfer/matrix 转换、chroma location、dither（`none`/`ordered`/`random`/`error_diffusion`）、滤波核 `point` 到 `lanczos`、`npl`/`agamma`，并标注 `slice threading supported`；纯 CPU，无 GPU 依赖。这些与基线重叠：

- `scale`（libswscale）在 n9.0.2 源码中已有 `in/out_color_matrix`、`in/out_primaries`、`in/out_transfer`、`in/out_range`、`in/out_chroma_loc`。
- `colorspace` 滤镜覆盖矩阵/TRC/primaries 转换。
- `libplacebo` 提供 GPU 单 pass 色彩管理与 tone mapping，功能更宽。

zimg README 明确它不是 color management system，不应做 BT.2020→BT.709 这类剧烈 gamut reduction，因此也不能替代 libplacebo 的 HDR tone mapping。其差异点：BT.2020 **CL**（`matrix=2020_cl`）、BYTE/WORD/HALF/FLOAT、最高 100x 重采样、error diffusion。但 FFmpeg `colorspace` 源码中 BT.2020 CL 仍是 `FIXME`，属于极窄的广播/归档场景，不是该媒体工具链的可观测需求。zimg 宣称比 swscale 4.0.2 快约 2x，这是 2019 年旧基准，未在 n9.0.2 上复测。

=> 无可观测的独特 niche；不采纳为独立工具。

## 3. 许可证与维护

- License：WTFPL v2（上游 `COPYING`）。
- Source：https://github.com/sekrit-twc/zimg
- 维护：3.0.6 release 后 master 仍有 254 commits（GitHub release 页计数），最近提交 2026-11-22；活跃，但 release 节奏慢。

## 4. 低成本探针（未执行）

按 leaf 限制只跑了 help；以下 fixture 未执行：

```bash
ffmpeg -v info -f lavfi -i testsrc2=size=320x180:rate=1:duration=1 -vf "zscale=w=160:h=90:filter=spline36:dither=error_diffusion,showinfo" -frames:v 1 -f null -
```

断言：exit 0，`showinfo` 出现 `s:160x90`，无 zimg/scale 错误。若失败，优先检查 `--enable-libzimg` 与输入色彩标签。

## 5. 主 URL（本次访问）

1. https://ffmpeg.org/ffmpeg-filters.html#zscale — §11.299：zscale 使用 z.lib，需 `--enable-libzimg`；列出 dither/filter/range/primaries/transfer/matrix/chromal 等选项；强制输出 DAR 同输入。
2. https://github.com/sekrit-twc/zimg — README “Capabilities > Colorspace / Depth / Resize” 与 “Performance”；`COPYING` 为 WTFPL v2；Releases v3.0.6。

## 6. 缺口/风险

- 主机 zimg 具体版本未观测（只证明滤镜存在）；上游 3.0.6，发行版可能不同。
- 可移植性：目标 FFmpeg 未带 `--enable-libzimg` 时滤镜不可用。
- 输入未标色彩标签时需显式 `*in` 选项，否则可能因 unknown matrix/transfer 失败。
- `agamma` 默认 true（近似 gamma）；色彩严谨场景应显式 `agamma=0` 并验证。
- 无 tone mapping；HDR→SDR 应走 libplacebo。
- 输出依赖链接的 zimg 版本，跨主机结果可能不完全可复现。

## 7. trndsttr verdict

**`reject`**（独立工具）。结构理由：它已经作为 FFmpeg 基线的一部分存在，接入面只是 filtergraph 字符串，没有独立版本、配置、凭据或 schema 需要适配；把它列为外部工具等于重复基线，且没有超出 `scale`/`colorspace`/`libplacebo` 的可观测独特能力。若父级把它列入 filtergraph 选项，最多标 `optional`，但不应进入外部工具清单。
