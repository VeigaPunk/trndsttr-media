## 结论摘要

本次核查采用只读方式，范围仅限官方仓库、官方文档和本地只读命令，访问日期为 2026-12-09。证据等级的含义是：**文档**表示来自官方 README、文档或帮助源码，**环境观测**表示本地 `which`、`--version`、`--help` 的输出，**实测**表示用 FFmpeg 合成信号实际运行得到的输出。

本地环境中已有的工具：`ffmpeg`/`ffprobe` n9.0.2、`whisper-cli` 1.9.5-dev、`sox` SoX_ng 14.8.0.1、`magick` 7.1.2-34 Q16-HDRI、`vips` 8.18.7。未安装的工具：`piper`、`espeak-ng`、`mediainfo`、`ffsubsync`、`alass`、`qcli`、`ffmpeg-normalize`、`faster-whisper`。`whisper-cli` 的常见模型目录中没有发现 ggml 模型，因此尚未实测转写。

---

## 1. 字幕、STT 与强制对齐

| 工具 | 独特能力（仅列 FFmpeg 没有的） | FFmpeg已有? | URL | tier | 本地状态 |
|---|---|---|---|---|---|
| **whisper.cpp / whisper-cli** | 纯 C/C++ 离线 ASR；用 `--vad` 加 Silero 模型分段；`-ml 1` 生成词级时间戳；用 `-oj/-ojf/-osrt/-ovtt/-olrc/-owts` 输出 JSON/SRT/VTT/LRC/卡拉OK 脚本；用 `-dtw` 计算 token 级时间戳；用 `-tdrz` 判断说话人转向 | 否 | https://github.com/ggml-org/whisper.cpp | 文档 + 环境观测 | 已装；未装模型 |
| **faster-whisper** | CTranslate2 int8/GPU 批量推理；`word_timestamps=True`；内置 Silero VAD；README 给出了 batched 吞吐对照。**官方没有 CLI**，只有 Python API；`whisper-ctranslate2` 是第三方 CLI | 否 | https://github.com/SYSTRAN/faster-whisper | 文档 | 未安装 |
| **WhisperX** | wav2vec2 强制音素对齐到词级；pyannote 说话人分离（需要 Hugging Face token，模型为 gated）；CLI `whisperx`；输出 `srt/vtt/json/txt/tsv/aud` | 否 | https://github.com/m-bain/whisperX | 文档 | 未安装 |
| **aeneas** | 给定**文本**与音频做强制对齐，不需要 ASR；输出 SRT/SMIL/VTT/TTML/TextGrid 等；espeak/eSpeak-ng 后端。**已停滞**：PyPI 最新 1.7.3.0（2017-03），默认分支最近提交 2020-05 | 否 | https://github.com/readbeyond/aeneas | 文档 | 未安装；现代环境可用性存疑 |
| **MFA** | 发音词典加声学模型做**音素级**强制对齐；`mfa align CORPUS DICT MODEL OUT`；输出 `long_textgrid/short_textgrid/json/csv`；含 G2P、训练、OOV 工具 | 否 | https://montreal-forced-aligner.readthedocs.io/en/latest/user_guide/workflows/alignment.html | 文档 | 未安装；官方安装路径是 conda/mamba |
| **Subtitle Edit seconv** | 无 GUI 的 CLI；支持大量字幕格式互转；7 种 OCR 引擎（Tesseract、nOCR、BinaryOCR、Ollama、llama.cpp、PaddleOCR、Apple Vision）；可用本地 LLM 翻译、`lint` 校验，并通过 `--burn-in-video` 调用 ffmpeg `ass` 烧录；**需要 .NET runtime** | 部分：FFmpeg 能 mux/转基本文本字幕、烧录 ASS；**不能 OCR、不能覆盖整个格式矩阵** | https://subtitleedit.github.io/subtitleedit/reference/command-line.html | 文档 | 未安装；v5.4.0 有 Linux x64 `SeConv-Linux-x64.tar.gz` |
| **ffsubsync** | VAD（webrtc/auditok/silero/fused）加 FFT 互相关求偏移；帧率比例搜索（`--gss` 黄金分割）；分段 split；默认 `--max-offset-seconds 60`；语言无关 | 否 | https://github.com/smacke/ffsubsync | 文档 | 未安装；PyPI 0.5.1，2026-07 |
| **alass** | 语言无关；同时修正恒定偏移、广告/导演剪辑 split、帧率；可对视频或参考字幕对齐；速度快 | 否 | https://github.com/kaegi/alass | 文档 | 未安装；仓库 2023-12 后停更 |
| **ffprobe** | 帧/包级 `-show_frames/-show_packets`、`-count_frames`、JSON/XML/CSV；容器/流元数据基线 | 是（本身） | https://ffmpeg.org/ffprobe.html | 环境观测 | 已装 |

**关键结论**：STT、TTS、对齐和字幕同步是 FFmpeg 的真实空白。若只选一个本地 ASR，选 `whisper-cli`；它没有 Python 依赖，并且直接输出 SRT/VTT/JSON。`faster-whisper` 没有官方 CLI，只有需要 Python 的库；`WhisperX` 的说话人分离需要 HF token 和 gated 模型，与“无认证关键路径”的契约冲突。

---

## 2. TTS

| 工具 | 独特能力 | FFmpeg已有? | URL | tier | 本地状态 |
|---|---|---|---|---|---|
| **Piper（piper1-gpl / piper-tts）** | 本地神经 TTS（ONNX），内嵌 espeak-ng 做音素化；CLI 为 `python3 -m piper_tts -m <voice> -f out.wav -- "text"`；支持 `--output-raw`、`--sentence-silence`、`--volume`、raw phonemes；引擎 GPL-3.0 | 否 | https://github.com/OHF-Voice/piper1-gpl ; https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/CLI.md | 文档 | 未安装；旧 `rhasspy/piper` 已 archived |
| **espeak-ng** | 共振峰 TTS；`-x` 输出音素助记符、`--ipa=3` 输出 IPA、`-q` 只输出音素、`-m` 支持 SSML、MBROLA 后端；可作为 G2P 前端 | 否 | https://github.com/espeak-ng/espeak-ng ; https://github.com/espeak-ng/espeak-ng/blob/master/src/espeak-ng.1.ronn | 文档 | 未安装 |
| **Coqui TTS** | 上游 `coqui-ai/TTS` 已停更（PyPI `TTS` 0.22.0，2023-12；仓库最后 push 2024-08；`coqui.ai` 域名已过期）；活跃 fork 为 `idiap/coqui-ai-TTS`，PyPI `coqui-tts` 0.28.0（2026-10）；XTTSv2 多语种/克隆；模型卡为 CPML，许可证原文链接已不可达 | 否 | https://github.com/idiap/coqui-ai-TTS ; https://github.com/coqui-ai/TTS | 文档 + 环境观测 | 未安装；不建议进最小集 |

**关键结论**：Piper 是唯一“本地、轻量、CLI 可脚本化”的神经 TTS 候选；espeak-ng 更适合做音素检查/兜底，不用于成品配音。Coqui 上游已死，fork 可用但 PyTorch 重、模型许可需单独核对，且 XTTS 的 CPML 原文当前不可访问。

---

## 3. 音频母带与音频 QC

| 工具 | 独特能力 | FFmpeg已有? | URL | tier | 本地状态 |
|---|---|---|---|---|---|
| **ffmpeg loudnorm** | EBU R128 单/双 pass；目标 IL/LRA/真峰；动态模式升采样到 192 kHz 测真峰；`print_format=json` 输出测量值，二次 pass 用 `measured_I/LRA/TP/thresh` | 是（基线本身） | https://ffmpeg.org/ffmpeg-filters.html#toc-loudnorm | 文档 | 已装 |
| **ffmpeg ebur128** | 实时 EBU R128 扫描，`peak=true` 真峰；日志/视频表输出 | 是 | https://ffmpeg.org/ffmpeg-filters.html#toc-ebur128 | 实测 | 已装；合成 1 kHz 正弦跑通，输出 Integrated/LRA/True peak |
| **ffmpeg silencedetect / freezedetect / blackdetect** | 静音、冻结、黑场区间检测；`n`/`d` 参数；输出 `silence_start/end` 等 | 是 | https://ffmpeg.org/ffmpeg-filters.html#toc-silencedetect ; #toc-freezedetect ; #toc-blackdetect_002c-blackdetect_005fvulkan | 实测（silencedetect）/文档（其余） | 已装；`silencedetect` 合成信号跑通 |
| **ffmpeg-normalize** | **没有新的 DSP**；只是 loudnorm 的批处理封装：默认双 pass、`--batch` album 模式、preset、ReplayGain tag、`--threshold` 跳过已达标文件、`--print-stats` | 是（包装 FFmpeg） | https://github.com/slhck/ffmpeg-normalize | 文档 | 未安装；可选 |
| **sox（本机 SoX_ng）** | 只有少数窄项：`stat -e -j` 输出 EBU R128 JSON 统计；`silence` 修剪；`spectrogram`；`synth`；`--combine mix-power/merge`；`--effects-file`；`rate`（soxr）。注意 `loudness` effect 是等响度滤波，**不是** `loudnorm` 的 EBU R128 积分响度 | 大部分有：`ebur128`、`astats`、`silencedetect`、`showspectrumpic`、`sine`、`amix`、`aresample`；FFmpeg 也有 `rubberband` | https://codeberg.org/sox_ng/sox_ng | 环境观测 | 已装 SoX_ng 14.8.0.1 |

**关键结论**：母带处理不需要 SoX。`loudnorm` 双 pass 加 `ebur128` 已经是完整方案；`ffmpeg-normalize` 只有在“批量专辑/多文件统一增益”时才有价值，而且它的能力完全可以用一段 FFmpeg 两遍脚本替代。SoX 只建议作为 `stat -e -j` 或 `--combine mix-power` 的补充。

---

## 4. 海报、缩略图与媒体 QC

| 工具 | 独特能力 | FFmpeg已有? | URL | tier | 本地状态 |
|---|---|---|---|---|---|
| **ImageMagick `magick`** | `magick compare -metric SSIM/PSNR/RMSE/NCC`（含 `-subimage-search`）；`magick montage` 拼图/标签/边框；`-caption/-label/-annotate` 做文字海报；Q16-HDRI | 部分：`drawtext`、`ssim`、`psnr` 有；**montage/subimage-search/排版能力没有** | https://imagemagick.org/compare/ ; https://imagemagick.org/montage/ ; https://imagemagick.org/command-line-options/ | 环境观测 | 已装 7.1.2-34 |
| **libvips `vips`** | `dzsave` 生成 DeepZoom/Google/Zoomify 金字塔切片（可 zip）；`vipsthumbnail --smartcrop attention`；需求驱动、按区域流式处理，超大图内存占用受限 | 否：FFmpeg 没有切片金字塔、没有 smartcrop | https://www.libvips.org/API/current/method.Image.dzsave.html ; https://www.libvips.org/API/current/using-vipsthumbnail.html ; https://www.libvips.org/API/current/how-it-works.html | 环境观测 | 已装 8.18.7；`vips-openslide.so` 加载警告（仅影响 openslide 输入） |
| **MediaInfo CLI** | `--Output=JSON/XML/CSV/EBUCore/PBCore/EBUCore_JSON`；`--Full` 显示全部内部标签；`--Trace_Level=1/--Details=1` 输出 MediaTrace；格式特定字段更丰富（MXF、Dolby Vision、Auro、CEA-608/708 等） | 部分：`ffprobe` JSON/XML 有；**EBUCore/PBCore/MediaTrace 没有** | https://mediaarea.net/en/MediaInfo/Support/CLI ; https://github.com/MediaArea/MediaInfo | 文档 | 未安装 |
| **QCTools / qcli** | `qcli -i in.mkv -o out.qctools.xml.gz`；`-s` 只统计、`-a` 全量（统计+缩略图+面板）；过滤链含 signalstats/cropdetect/psnr/ebur128/aphasemeter/astats/ssim/idet/entropy；输出逐帧 XML.gz + 面板图 | 部分：底层就是 FFmpeg 的 lavfi/ffprobe；**没有整合的 QCTools 报告/面板** | https://github.com/bavc/qctools ; https://github.com/bavc/qctools/blob/master/docs/data_format.md | 文档 | 未安装；Linux 构建可用性未验证 |
| **ffmpeg thumbnail / scdet / signalstats / ssim / psnr** | `thumbnail` 选代表帧；`scdet` 场景切换；`signalstats` 逐帧信号统计；`ssim/psnr` 双流比较；`cropdetect` 自动裁剪 | 是 | https://ffmpeg.org/ffmpeg-filters.html#toc-thumbnail | 环境观测 | 已装；filter 列表确认 |

**关键结论**：视频缩略图仍然用 FFmpeg `thumbnail` 选帧；海报排版、拼图、静帧对比用 ImageMagick；DeepZoom/超大图切片才需要 libvips。MediaInfo 只有在需要 EBUCore/PBCore/MediaTrace 时才比 ffprobe 多出东西；qcli 的价值是“整合报告”，不是新的分析能力。

---

## 5. 推荐最小集

按本地契约（直接以 CLI 调用，不修改 vendor 代码）推荐：

1. **ffmpeg + ffprobe**（已装，基线）
2. **whisper.cpp `whisper-cli` + Silero VAD 模型 + 一个 ggml 模型**
   - 例：`whisper-cli -m models/ggml-large-v3.bin -f 16k.wav --vad -vm models/ggml-silero-v6.2.0.bin -osrt -oj -ml 1`
   - 先用 FFmpeg 转 16 kHz mono s16：`ffmpeg -i in.mp4 -vn -ar 16000 -ac 1 -c:a pcm_s16le 16k.wav`
   - 理由：唯一无需 Python、可直接出 SRT/VTT/JSON 的本地 ASR；README 注明 CLI 仅 16-bit WAV，FFmpeg 预处理最稳
3. **ffsubsync**（`ffs video.mp4 -i in.srt -o out.srt`；帧率问题加 `--gss`）
   - 理由：活跃维护（2026-07），VAD+FFT 方案成熟；比 alass 维护状态好
4. **Piper（`piper-tts` 1.9.0）**
   - 例：`python3 -m piper_tts -m en_US-lessac-medium -f vo.wav -- "text"`
   - 理由：本地神经 TTS、可脚本化；引擎 GPL-3.0，声音模型许可逐个看 `MODEL_CARD`
5. **ImageMagick `magick`**
   - 例：`magick compare -metric SSIM a.png b.png null:`；`magick montage -label %f -geometry 320x180+4+4 *.png sheet.jpg`
   - 理由：静帧 QC + 海报/拼图，FFmpeg 的 `drawtext/ssim` 覆盖不了排版和 montage

**按需追加，不进入默认最小集**：

- `seconv`：需要 OCR（硬字幕/蓝光 SUP）或大格式矩阵转换时；需 .NET runtime。
- `MediaInfo`：需要 EBUCore/PBCore/MediaTrace 或更丰富的容器字段时。
- `qcli`：档案级逐帧 QC 报告/面板时；普通短视频 QC 用 `ffmpeg` 的 `ebur128/blackdetect/silencedetect/freezedetect` 足够。
- `libvips`：需要 DeepZoom/Google/Zoomify 切片或超大图低内存缩略图时。
- `MFA`：需要音素级对齐（配音口型/ phoneme timing）时；conda 安装，重。
- `WhisperX`：需要说话人分离 + 词级时间戳时；需 HF token。
- `faster-whisper`：需要大批量吞吐且接受 Python 库时；无官方 CLI。
- `ffmpeg-normalize`：需要批量/专辑统一增益时；否则直接写两遍 `loudnorm`。
- `alass`：ffsubsync 失败时的备用同步器；已停更。
- `sox`：只需要 `stat -e -j` 或 `--combine mix-power` 时；核心 DSP 与 FFmpeg 重叠。

---

## 6. 缺口与未验证

- **未做端到端实测**：whisper.cpp 无本地 ggml 模型；Piper、espeak-ng、ffsubsync、alass、seconv、qcli、MediaInfo 均未安装。上表中 ASR/TTS/对齐/同步/OCR 的能力均为**文档级**，不是“跑通”级。
- **aeneas 现代可用性风险**：PyPI 最新 1.7.3.0 停留在 2017，默认分支最近提交 2020-05；`setup.py` 依赖 `numpy.distutils`，而 NumPy 2 已移除该模块、Python 3.12 已移除 `distutils`。**[推断]** 在现代 Python 上源码安装很可能失败；未实际安装验证。
- **Coqui 上游状态**：`coqui-ai/TTS` 未标 archived，但最后 push 2024-08、PyPI 最后 0.22.0（2023-12）；`coqui.ai` 域名已过期，CPML 许可证原文链接不可达。活跃 fork 是 `idiap/coqui-ai-TTS`（`coqui-tts` 0.28.0），但模型许可需单独核对。
- **WhisperX 的认证依赖**：说话人分离需要 Hugging Face token，且 pyannote 模型为 gated；这与“认证不进入关键路径”的本地契约冲突。词级对齐本身可不用 token，但 diarization 不行。
- **MFA 的破坏性变更**：文档明确 MFA 4.0（计划 2026 年底）会把 `mfa align` 的签名切换为 `align_hf`，旧签名变为 `align_legacy`；若采用需 pin 3.x。
- **seconv 运行时**：官方文档写明只依赖 .NET runtime；Linux x64 tar.gz 资产存在，但本机未装 .NET，未验证实际启动。OCR 引擎中 Tesseract/PaddleOCR 等仍需外部安装。
- **alass 维护状态**：仓库最后 push 2023-12-28；GitHub Releases API 未返回最新 release（可能未用 GitHub Releases 发布）；静态二进制可用性未验证。
- **MediaInfo / qcli 安装**：本机均未安装；qcli 的 Linux 发行包/构建方式未验证。MediaInfo 的 `--Trace_Level=1/--Details=1` 来自官方 `Help.cpp`，未实际运行。
- **libvips 环境缺陷**：本机 `vips` 加载 `vips-openslide.so` 失败（缺 `libopenslide.so.1`）；不影响 `dzsave`/`vipsthumbnail`，但 openslide 格式输入不可用。
- **whisper.cpp 输入格式口径冲突**：README 写 CLI 仅支持 16-bit WAV；本机 1.9.5-dev `--help` 列出 flac/mp3/ogg/wav。以本地二进制为准，但最稳妥仍是 FFmpeg 先转 16 kHz mono s16。
- **faster-whisper 无官方 CLI**：官方只提供 Python API；`whisper-ctranslate2` 是第三方兼容 CLI，不应写成官方入口。
- **Piper 旧仓库已 archived**：`rhasspy/piper` 已归档；新入口是 `OHF-Voice/piper1-gpl`，命令是 `python3 -m piper_tts`，不是 `piper` 二进制。
- **SoX 的 `loudness` 不是 EBU R128**：本机 `sox --help-effect loudness` 显示它是按参考电平做等响度滤波；EBU R128 统计要用 `stat -e`。不要把它当 `loudnorm` 替代。
- **FFmpeg `loudnorm` 双 pass 的前提**：第二遍必须把第一遍 `print_format=json` 的 `measured_I/measured_LRA/measured_TP/measured_thresh` 原样喂回；否则不是真正的双 pass。
