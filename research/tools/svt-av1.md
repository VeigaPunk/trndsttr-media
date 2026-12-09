# TOOL 评估：svt-av1（SVT-AV1 / SvtAv1EncApp）

**Verdict: optional** — FFmpeg n9.0.2 已动态链接系统 libSvtAv1Enc 4.2.0 并通过 `-svtav1-params` 完整传递编码参数，独立 CLI 不存在值得单列的结构性独特能力；仅作为逐帧 QP、原生 recon/stat 输出等边缘场景的备用通道，或需 4.3.1 新特性而系统库未升级时的临时替代。不 reject：纯本地、无网络/认证、BSD-3、标准码流输出，as-is 可用。

## 1. 环境观察（environment_observed，2026-12-09）

- `ffmpeg -hide_banner -h encoder=libsvtav1 | head -n 5` 原文输出：

```
Encoder libsvtav1 [SVT-AV1(Scalable Video Technology for AV1) encoder]:
    General capabilities: delay threads 
    Threading capabilities: other
    Supported pixel formats: yuv420p yuv420p10le
```

- `ffmpeg -version` → `ffmpeg version n9.0.2`；`ldd $(command -v ffmpeg)` → `libSvtAv1Enc.so.4 => /usr/lib/libSvtAv1Enc.so.4`，即 FFmpeg 与独立 App 使用同一系统编码库。
- `SvtAv1EncApp --version` → `SVT-AV1 v4.2.0 (debug)`；`pacman -Q svt-av1` → `svt-av1 4.2.0-1`。
- 上游最新 release：v4.3.1（GitHub atom `updated` 2026-11-19T14:08:16Z）；本机落后一个 minor。GitLab 项目页面实际显示 `Archived`，主开发/CI 已移至 GitHub（4.3.1 changelog：`Moved CI to GitHub Actions`），README 明示 GitHub 为 canonical URL。

## 2. 精确调用与产物

独立 CLI（官方 Docs/Ffmpeg.md “Piping from ffmpeg into the standalone encoder” 同型；当前文档版本 v4.3.1）：

```bash
ffmpeg -i in.mkv -map 0:v:0 -pix_fmt yuv420p10le -f yuv4mpegpipe -strict -1 - \
  | SvtAv1EncApp -i stdin --preset 5 --keyint 240 --input-depth 10 --crf 32 --tune 0 -b out.ivf
ffmpeg -i out.ivf -i in.mkv -map 0:v -map 1:a:0 -c:v copy -c:a copy out.mkv
```

输入：y4m/raw yuv；输出：`.ivf`（默认）或 `.obu`（`--obu`）。等价 FFmpeg 单命令：

```bash
ffmpeg -i in.mkv -c:v libsvtav1 -preset 5 -crf 32 -g 240 -pix_fmt yuv420p10le \
  -svtav1-params tune=0 -c:a copy out.mkv
```

## 3. 相对 FFmpeg 的独特能力：基本没有可采纳的 niche

- **参数面不独特**：官方 `Docs/Ffmpeg.md` “A Note on ffmpeg Versions” 明确 ffmpeg ≥5.1.0 可经 `svtav1-params` 传全部 SVT-AV1 参数；n9.0.2 远高于此。`libavcodec/libsvtav1.c`（n9.0.2）确认逐项 `svt_av1_enc_parse_parameter`，并原生处理 pass1/pass2 stats、DoVi RPU、HDR side data、gop/keyframe。本机动态链接同一 4.2.0 库，“独立二进制=特定版本”的优势也不成立（除非自建第二份库，反而增加维护面）。
- **CLI 专属项可替代**：`--recon`（重建 YUV）≈ ffmpeg 解码；`--stat-file` 原生 PSNR/SSIM ≈ `psnr`/`ssim` filter；`--obu` ≈ ffmpeg n9.0.2 自带 `obu` muxer（`libavformat/allformats.c`）；`--progress/--errlog` 为日志便利。`--qpfile/--use-q-file` 是唯一 FFmpeg 无专用接口的逐帧 QP 能力，但经 `-svtav1-params use-q-file=1:qpfile=...` 是否真正生效**未验证**（配置文件参数表列出 UseQpFile/QpFile，但文件读取与逐帧应用可能在 App 层），标注 unknown；上传工具链几乎不需要该能力。
- **高质量编码参数反而应走 FFmpeg**：SVT 4.2.0 的 `tune` 取 0–5（0=VQ、1=PSNR、2=SSIM、3=IQ 仅静态图、4=MS-SSIM、5=VMAF；Parameters.md “Options” 表 Tune 行），4.2.0 已内置约 +15% VMAF BD-rate 的 TUNE-VMAF（CHANGELOG 4.2.0）。注意 ffmpeg 的 `-crf` AVOption 上限为 63（源码 options 表），SVT 支持 1–70/0.25 步进；需 >63 时用 `-svtav1-params crf=65` 而非独立 CLI。
- **真缺口在库版本而非入口**：4.3.0/4.3.1 的收益（preset 5 VOD 约 14–15% CPU 下降、`--roi-map-block-size`、`--fgs-table`、still-image `--fast-decode 3`）应通过升级系统 svt-av1 包/共享库惠及 ffmpeg，而不是另跑 SvtAv1EncApp。

## 4. 许可与维护

- License：v0.9 起 BSD-3-Clause-Clear + Alliance for Open Media Patent License 1.0（README “License”；GitHub 页面同时检出 BSD-2 旧文件）。
- 源/维护：https://github.com/AOMediaCodec/SVT-AV1 （canonical，活跃，v4.3.1）；GitLab 镜像已归档只读。

## 5. 低成本探针（语法，本次未执行）

分配仅授权只读版本探测，故未跑编码 fixture；以下留待集成方在 `/fast/scratch/trndsttr-media/probes` 执行：

```bash
ffmpeg -f lavfi -i testsrc2=size=320x240:rate=30:duration=1 -pix_fmt yuv420p \
  -f yuv4mpegpipe -strict -1 - \
  | SvtAv1EncApp -i stdin --preset 8 --crf 40 -b probes/svt_probe.ivf
ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,width,height -of csv=p=0 probes/svt_probe.ivf
```

断言：`svt_probe.ivf` 非空，ffprobe 输出 `av1,320,240`。对照探针：同 fixture 用 `ffmpeg -c:v libsvtav1 -preset 8 -crf 40` 输出 mp4，断言 codec_name=av1 且可 mux 音频——用于确认独立路径不带来质量/体积优势。

## 6. 未知、矛盾与集成风险

- 未验证 `use-q-file`/`qpfile` 经 `svtav1-params` 的端到端效果（文件由库还是 App 读取）。
- 未验证本机 4.2.0 与上游 4.3.1 在本工具链样例上的实际码率/CPU 差异；4.2.0 已满足 CRF 1–70、TUNE-VMAF。
- 独立 CLI 只吃 y4m/raw yuv，必然多一次 ffmpeg 解码管道与一次重新封装；`--color-format` 帮助仍称 “only yuv420 is supported”，与 ffmpeg wrapper 的 yuv420p/10bit 面一致，无增量。
- 若引入独立二进制，将出现“系统库（ffmpeg 链接）”与“App 链接库”双版本漂移风险；trndsttr 结构上不采纳第二编码入口，升级共享库即可。

## 7. 一手来源（本次已核对）

1. https://github.com/AOMediaCodec/SVT-AV1/releases/tag/v4.3.1 — “Release v4.3.1”（2026-11-19T14:08:16Z）；changelog 4.3.1：preset 5 VOD 约 14–15% CPU 下降、`--roi-map-block-size`、CI 迁至 GitHub Actions。
2. https://gitlab.com/AOMediaCodec/SVT-AV1/-/raw/master/Docs/Ffmpeg.md — “A Note on ffmpeg Versions”：ffmpeg ≥5.1.0 经 `svtav1-params` 获得完整功能；“Most Common Options”：`tune`、`film-grain`；“Piping from ffmpeg into the standalone encoder”：独立 CLI 调用范式。
