# Subtitle Edit / seconv — TOOL scout

**判定：adopt（范围仅 `seconv` headless CLI；不引入 Avalonia GUI）**

结构适配：通过。`seconv` 是独立单文件 CLI，无显示、守护进程、鉴权依赖；`--json` 输出单文档，未知选项直接 exit 1 并给最近建议，不以 schema 或 wrapper 绑架调用方。字幕域能力作为流水线从属转换器接入，不触碰 SSoT 层级，无需任何客户端补丁。

## 文档事实（documented）

- 版本 v5.4.0，2026-11-06 发布；release 页显示 main 领先该 tag 1463 commits，维护活跃。
- 许可：仓库根 `LICENSE` 为 **MIT**（Copyright (c) 2026 Nikolaj Olsson），`.github/workflows/build-seconv.yml` 亦写明 "MIT terms"。**矛盾**：subtitleedit.org 旧页仍称 GPL 并链 gnu.org/licenses/gpl.txt；以仓库 LICENSE 为准。
- Linux 发布：独立资产 `SeConv-Linux-x64.tar.gz`，39.8 MB，`sha256:6d640b4e4dcb49cf8e5b85ecd276d9603b7513178dbbc7ab5c1bec5e44aeda16`；workflow 以 `-r linux-x64 --self-contained true -p:PublishSingleFile=true` 构建 net10.0 单文件，release 二进制无需另装 .NET。另有 ARM64 与 Flatpak。
- 精确调用（OCR 路径）：
```
seconv movie.sup subrip --ocr-engine:tesseract --ocr-language:eng \
  --output-folder:./out --output-filename:movie.srt --overwrite
```
输入 PGS/Blu-ray `.sup` 位图；输出 `out/movie.srt`（默认 UTF-8 BOM）。成功 exit 0，任一失败 exit 1，Ctrl+C 130。
- 广播/影院路径：
```
seconv master.srt ebustl --ebu-header-file:reference.stl --overwrite
seconv master.srt dcinemasmpte2014mxf --fps:24 --dcinema-font:Arial.ttf --reel-duration:01:32:10:04
```

## 相对 FFmpeg n9.0.2 的独有 niche

- 图像字幕 → 文本：PGS/SUP、VobSub、DVB-sub、AVI XSUB、MKV/MP4 内嵌图像轨，7 个 OCR 引擎（Tesseract、nOCR、BinaryOCR、Ollama、llama.cpp、PaddleOCR、Apple Vision）。FFmpeg 无 OCR 路径。[FFmpeg 对比为 INFERENCE；本 lane 未运行格式清单]
- 380+ 字幕格式读写，含 EBU STL、PAC、Cavena890、Cheetah、CapMakerPlus、D-Cinema interop/SMPTE 2014、DCP SMPTE MXF 字幕轨、Blu-ray SUP/BDN 图像输出；这些不属于 FFmpeg 的编码/封装面。

## 环境观察（environment_observed）

- `command -v subtitleedit` → 空：未安装（absent，不代表不可用）。
- Arch 官方仓库搜索 `subtitleedit` 为 0 匹配；分发走官方 release 资产或 Flatpak，无 pacman 包。
- 本 lane 未安装、未运行 `seconv`；其是否已在 PATH 未探测（仅授权上述一条本地命令）。

## 探针（设计，未执行；empirically_tested = 无）

```
mkdir -p /fast/scratch/trndsttr-media/probes/subtitleedit && cd $_
printf '1\n00:00:01,000 --> 00:00:02,000\nHello\n' > src.srt
seconv --version
seconv src.srt webvtt --output-filename:tiny.vtt --overwrite
seconv src.srt bluraysup --resolution:1920x1080 --output-filename:tiny.sup --overwrite
seconv tiny.sup subrip --ocr-engine:tesseract --ocr-language:eng --output-filename:ocr.srt --overwrite
seconv src.srt subrip --remove-formating; echo "exit=$?"
```
预期断言：`tiny.vtt` 以 `WEBVTT` 开头；`tiny.sup` 非空；`ocr.srt` 含 `Hello`（允许 OCR 误差，至少时间码约 `00:00:01`）；最后一条 exit=1 且提示 `Did you mean '--remove-formatting'?`。OCR 失败但时间码通过时，归因引擎/语言包而非格式转换。

## 缺口与风险

- Tesseract 本体及 `eng` 语言包未在本机验证；nOCR/BinaryOCR 的 `.nocr`/`.db` 不随 seconv 发布，需 `--ocr-db`（Linux 默认 `~/.config/Subtitle Edit/OCR/`）。
- 图像输出依赖系统字体（默认 Arial），缺字体会影响渲染。
- `--settings` 是 seconv 自有 JSON schema（非 GUI `Settings.json`），可用 `dump-settings` 生成；仅定制时需要，非硬绑定。
- `--burn-in-video` 内部调 ffmpeg，与基线重叠，不作为采纳理由。
- 许可表述矛盾（站点 GPL vs LICENSE MIT）应在目录中记为 MIT，分发附 LICENSE。
- 集成时须取 **SeConv** 专用资产，而非 GUI 的 `SubtitleEdit-Linux-x64.tar.gz`。

## 主源（本会话已读）

1. https://subtitleedit.github.io/subtitleedit/reference/command-line.html — "Highlights"、"OCR"、"Containers / tracks"、"Exit codes"、"Architecture"。
2. https://github.com/SubtitleEdit/subtitleedit — "System Requirements → Linux"、release v5.4.0、根 `LICENSE`（MIT）。
