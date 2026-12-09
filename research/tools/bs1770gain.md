# bs1770gain — TOOL scout 报告

## 裁决
**reject**。结构不契合：唯一实增量（ReplayGain 2.0 标签）不服务视频上传契约；测量/归一化与 FFmpeg n9.0.2 基线重叠；且公开仓库采用它需自带 Debian 式内容补丁与陈旧 Arch 打包。

## 1. 精确调用与产物（documented）
- 当前版本：上游 **0.9.10**，tarball 时间 2026-10-06 12:27、265K（`http://pbelkner.de/projects/files/bs1770gain/bs1770gain/0.9.10/`）。Debian unstable 仍为 0.9.8-1；0.9.10-1 仅在 VCS（UNRELEASED，2026-10-06）。
- 测量：`bs1770gain -ismrpt --xml <file|dir>` → stdout XML，形如 `<album folder=…><track …><integrated lufs="-16.2" lu="-6.8"/>…<summary>`；官方示例输入为 `.mkv`，即支持视频容器内音轨。另有 `-f log`、UTF-16 日志。
- ReplayGain 写入：`bs1770gain --replaygain --track-tags --album-tags -o <outdir> <files>`；`--overwrite` 与 `-o` 互斥，供批量打标签（上游 News 0.7.0-β₂ 称 "mass replay-gain tagging"）。目标值：EBU R128 −23、ATSC A/85 −24、ReplayGain 2.0 −18 LUFS。
- 许可：**GPL-3.0-or-later**（上游首页逐字声明 "either version 3 … or any later version"）。

## 2. 相对 FFmpeg 的唯一 niche
唯一可观察增量：**ReplayGain 2.0 track/album 标签的生成与写入**（专辑聚合、`--tag-prefix`、`--unit`、输出目录或覆盖式）。FFmpeg 的 `ebur128`/`loudnorm` 只测量与归一化，不计算/写 RG 标签。其余能力——integrated/LRA/momentary/shortterm/sample peak/true peak、XML 报告、`--script` 环境变量钩子（可回调 ffmpeg）——用 FFmpeg + bash/jq 可等价完成；且本工具自身链接 libavcodec/libavformat/libavfilter/libswresample/libswscale，是基线之上的封装。[推断] 本仓库的视频上传契约没有消费方读取 RG 标签（平台按 LUFS 归一化），故该 niche 对本期为零价值。

## 3. 维护与来源（documented / environment_observed）
- 上游：`http://pbelkner.de/projects/web/bs1770gain/`（§News、§4 Command Line Syntax）。未发现官方公开 git，发布为个人站点 tarball（2020 年从 SourceForge 迁出）。
- Debian 打包活跃：`https://tracker.debian.org/pkg/bs1770gain`（§versions、§action needed）；0.9.10 changelog 写明 "Fixes build with FFMPEG 9 (Closes: #1144027)" 与 recent glibc，说明 0.9.10 已能在 FFmpeg 9 下构建（对应 1000/1010/1020 补丁在 series 中已注释）。
- 风险：上游页面及 usage 含极端政治口号；Debian 以 `debian/patches/2000-non-controversial-usage.patch` 删除 `#TeamWhite` 横幅；上游 2019 News 记录 Arch 曾用 `remove-hate.patch` 做同类删除。本机 `pacman -Si bs1770gain` 无输出（Arch 官方仓库现无包），AUR 仅 0.6.0-4（2021-08-23），Arch 采用需自维护 PKGBUILD。
- 对照：若将来确有 RG 标签需求，`complexlogic/rsgain`（2026-10-11 仍有推送，752 stars）是维护更活跃的同类实现。

## 4. 本地证据
- `command -v bs1770gain` → 空 → **unavailable（未安装；不等于不可用）**。未运行任何扫描/fixture；未安装、未改配置。

## 5. 低成本探针（提案，未执行）
```bash
ffmpeg -hide_banner -loglevel error -f lavfi -i "sine=frequency=1000:sample_rate=48000:duration=3" -af volume=-20dB -ac 1 -c:a flac /fast/scratch/trndsttr-media/probes/bs1770_mono.flac
bs1770gain -i -t --xml /fast/scratch/trndsttr-media/probes/bs1770_mono.flac
bs1770gain --replaygain --track-tags -o /fast/scratch/trndsttr-media/probes/rg /fast/scratch/trndsttr-media/probes/bs1770_mono.flac
ffprobe -v error -show_entries format_tags -of json /fast/scratch/trndsttr-media/probes/rg/bs1770_mono.flac
```
断言：XML 的 integrated ≈ −20.0 ±0.3 LUFS、true peak ≈ −20.0 ±0.2 dBFS；输出 FLAC 的 `REPLAYGAIN_TRACK_GAIN` ≈ +2.00 dB（−18 − (−20)）；与 `ffmpeg -af ebur128=peak=true` 的 I/TP 差 ≤0.3。

## 6. 未知与缺口
- 未执行 0.9.10 `--help`：上游页面展示的是 0.6.7 帮助，man page 为 2017 年（Debian 9），个别选项名（如 `--sample-peak` vs `--samplepeak`）须以 0.9.10 实际输出复核。
- `-o` 对视频容器的 remux/转码策略、标签写入的容器支持面（FLAC/Vorbis、MP3/ID3v2、APE 等）未在本机验证；`--overwrite` 的原地语义仅由选项名与 News 推断。
- 发布说明滞后：上游页 Last updated 2025-07-22、News 止于 0.9.8，而 0.9.10 tarball 为 2026-10-06；版本时间线综合目录列表与 Debian changelog。
- 无官方 VCS/签名，供应链依赖个人 HTTP 站点（历史上已迁移一次）。

## 来源（2026-12-09 已读）
1. `http://pbelkner.de/projects/web/bs1770gain/` — GPLv3+、版本 News、§4 CLI、RG 目标值。
2. `https://tracker.debian.org/pkg/bs1770gain` — 版本状态、FFmpeg 9/glibc 修复、`2000-non-controversial-usage.patch`（`https://salsa.debian.org/multimedia-team/bs1770gain`）。
基线对照：`https://ffmpeg.org/ffmpeg-filters.html#ebur128`、`#loudnorm`。
