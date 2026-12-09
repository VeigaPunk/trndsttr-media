sox / SoX_ng — TOOL 评估（2026-12-09）
标签：documented | environment_observed | empirically_tested | unavailable
（本 lane 仅执行 `sox --version`；未跑任何 fixture，故无 empirically_tested 项）

## 结论
verdict: optional — 不纳入 pipeline 依赖，仅作离线单点音频工具。
结构契合：SoX_ng 是维护活跃、无网络/无 auth 的本地 GPL CLI，as-is 可用，通过 trndsttr 硬测试；但本机 FFmpeg n9.0.2（配置含 --enable-libsoxr、--enable-librubberband）已覆盖上传链路的全部音频操作。SoX 最硬的独占能力是 PCM→DSD 写出（FFmpeg 无编码器/复用器），另有 centercut/splice/--plot 等无直接等价项，均与视频上传契约无交集；接入意味着 ffmpeg 拆音频→sox→ffmpeg 回封的第二条音频管线，属于为工具改流程。若父级要求最小依赖集，可直接降为 reject。

## 本机身份（environment_observed）
- `sox --version` → 退出码 0，输出：
      sox:      SoX_ng v14.8.0.1
- /usr/bin/sox -> sox_ng（symlink）；/usr/bin/soxi -> soxi_ng -> sox_ng。包 `sox 14.8.0.1-1`，Licenses: GPL-2.0-only，Depends On 含 ffmpeg。
- 官方最新 stable：14.9.0.1（2026-11-28）；另有预发布 14.9.0+git20261201；本地落后一个 minor。
- gnuplot、octave 均未安装 → `--plot` 需额外安装外部程序。

## 规范调用与产物（documented）
与 pipeline 最接近的一条：
    sox_ng input.wav out48.wav rate -v 48000 channels 2 dither
输入任意 PCM WAV；输出 48 kHz/16-bit 立体声 WAV。`rate -v` 为 VHQ 重采样；输出位深低于 24 且发生降位深时，SoX 自动加 TPDF dither（sox_ng(1) §Dithering）。
独特能力调用（PCM→DSD）：
    sox_ng probe.wav -r 2822400 -b 1 probe.dsf sdm
输入 PCM WAV，输出 DSF/DSD64（2822400 Hz，1-bit）；`.dff/.dsf` 写出时自动重采样到 DSD64/128/256（soxformat_ng(7) §.dff/.dsf）。

## 相对 FFmpeg 的独特能力
1. DSD 写（唯一硬差异）：`.dff/.dsf` DSD64/128/256，另有 `sdm` 1-bit sigma-delta 与 `dop` 封装。本机 FFmpeg 只有 dsd_lsbf / dsd_msbf / dsd_lsbf_planar / dsd_msbf_planar 四个解码器与 `dsf` demuxer；`ffmpeg -encoders | grep -i dsd` 与 `ffmpeg -muxers | grep -iE 'dsf|dsdiff'` 均无输出（environment_observed），官方 ffmpeg-formats §Muxers 目录也无 dsf/dsdiff 条目（documented）。→ 唯一可观测的写侧独占能力，但与上传无关。
2. `--plot gnuplot|octave`：导出效果传递函数供滤波器设计（sox_ng(1) §--plot）；FFmpeg 无对应，但本机缺 gnuplot/octave。
3. 效果：`centercut`（频谱剥离中心/人声并输出第三通道）、`splice`（波相似度自动对齐 + 交叉淡化）、`vad`；FFmpeg 无直接等价（`oops` 可用 pan 近似，centercut 不行）。属卡拉 OK/播客剪辑，非上传链路。
4. 经 libsndfile 可写 mat4/mat5/paf/xi/sd2 等遗留格式，FFmpeg 无对应 muxer；同样与视频无关。

## 重叠与反向风险
- 重采样、抖动、声道映射、fade、trim、concat、降噪、静音检测 FFmpeg 全有；`rate -v` 不优于本机 soxr。
- 响度：`sox_ng file.wav -n stat -e -j` 文档称可给 ebur128_momentary / short_term / integrated / true_peak（LUFS）；但 `loudness` 效果只是 ISO 226 等响增益（65 dB 参考），不是 LUFS 归一。平台 -14 LUFS 目标仍应走 `ffmpeg loudnorm`（单遍测量+归一）。
- “多四十余种格式/抽视频音轨”由 ffmpeg 子进程完成：README §Runtime dependencies 明说；Arch 包 Depends On ffmpeg。即该格式面依附基线，不是独立能力。
- 无视频处理；视频内音频必须额外拆/回封。
- `stat` 的 `-e`/`-j` 只出现在正文，synopsis 未列（`stat [-s scale] [-rms] [-freq] [-v] [-d] [-a] [-h]`），文档自相矛盾。

## 许可与维护（documented）
GPL-2.0-only（Arch 元数据；仓库 COPYING 提交 “Replace blanket GPL/LPGL licences with GPLv2”）。README 仍写 “GNU GPL and GNU LGPL … libsox_ng dual-licensed”，与 COPYING/包元数据冲突，按 GPL-2.0-only 处理。Codeberg 仓库 2026-12-06 仍有提交，28 个 release、半年发布节奏，issue/邮件列表公开。

## 低成本探针（仅记录，未执行）
    mkdir -p /fast/scratch/trndsttr-media/probes && cd /fast/scratch/trndsttr-media/probes
    ffmpeg -v error -f lavfi -i "sine=frequency=1000:duration=0.5:sample_rate=48000" -ac 2 -c:a pcm_s16le probe.wav
    sox_ng probe.wav -r 2822400 -b 1 probe.dsf sdm
    soxi_ng probe.dsf
    ffprobe -v error -show_entries stream=codec_name,sample_rate -of csv probe.dsf
    ffmpeg -v error -i probe.wav -f dsf neg.dsf   # 负对照，预期失败
断言：`soxi_ng probe.dsf` 报 Sample Rate 2822400、Channels 2、Precision 1-bit；`ffprobe` 报 dsd_lsbf,2822400；负对照报找不到 dsf muxer。若 `-b 1` 被拒，去掉它重试并记录正确 incantation（`-e/-j` 的 LUFS 输出同理需现场确认）。

## 主源（2026-12-09 实读）
- https://codeberg.org/sox_ng/sox_ng — README.md §Runtime dependencies（ffmpeg 提供额外格式与视频音轨抽取）、首段（14.4.2 硬分支、半年发布节奏）
- https://codeberg.org/sox_ng/sox_ng/releases — 14.9.0.1 Stable 2026-11-28；14.9.0（2026-11-18，opus 原生编码）；14.9.0+git20261201 预发布
对照基线：https://ffmpeg.org/ffmpeg-formats.html §Muxers；本机 `ffmpeg -encoders/-muxers` 输出。

## 未决/矛盾
- 14.8.0.1 与 14.9.0.1 行为差异（opus 原生编码、wavmp3、adpcm 质量、mp3 样本精确 seek）未逐项核验；若采用须钉版本。
- `stat -e/-j` 未见 synopsis；EBUR128 JSON 在 14.8.0.1 是否实测可用未验证。
- libebur128 分支 2026-11-20 仍在开发，未来可能出现 R128 归一化效果；当前 release notes 未宣布。
- `-t ffmpeg` 路径依赖外部 ffmpeg 版本；Arch 包未钉版本。
- 未执行 fixture；全部功能判断基于官方 man/文档与本机版本串，父级整合时需自行复验。
