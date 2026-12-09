# whisper-cpp — TOOL 侦察卡

标签：documented / environment_observed / empirically_tested=无 / unavailable(模型缺失)
安装记录：无（本机已装，未做任何安装/升级）。

## 1. 精确调用与产物
```
whisper-cli -m <ggml-model.bin> -f <in.wav> -l auto -osrt -oj -of <prefix>
# 产物：<prefix>.srt、<prefix>.json；可选 -ovtt/-olrc/-ocsv/-otxt/-ojf/-owts
```
- 版本（environment_observed）：`pacman -Q whisper-cpp` → `whisper-cpp 1.9.5-1`；`whisper-cli --version` → `whisper.cpp version: 1.9.5-dev`。上游最新 v1.9.6（releases.atom，2026-11-30）；Arch 打包 git main 的 PKGBUILD 已是 `pkgrel=2`，本机为 `-1`，滞后一档。
- 实测可用二进制：`whisper-cli`、`whisper-server`、`whisper-quantize`、`whisper-bench`、`whisper-vad-speech-segments`、`parakeet-cli`、`parakeet-quantize`（`pacman -Ql whisper-cpp`）。
- 本机 help 声明输入：`supported audio formats: flac, mp3, ogg, wav`；上游 README 称 CLI 仅 16-bit WAV，本机构建因 `-DWHISPER_COMMON_FFMPEG=ON`（Arch PKGBUILD）多出 flac/mp3/ogg，属构建差异，转写前仍建议统一：
```
ffmpeg -i in.mp4 -ar 16000 -ac 1 -c:a pcm_s16le out.wav
```

## 2. 相对 FFmpeg 基线（n9.0.2）的独特生态位
- environment_observed：本机 `ffmpeg -filters` 只有 `ass`/`subtitles`，无 `whisper`；`ffmpeg -buildconf` 无 `--enable-whisper`。即基线 FFmpeg 在本机完全不能做 ASR。
- documented：FFmpeg §8.122 `whisper` filter 需 `--enable-whisper` 链接 whisper.cpp，输出仅 `text|srt|json`，选项限于 model/language(eval|lock)/translate/queue/use_gpu/destination/format/max_len/vad_*。
- 因此可观察的独有面：`-dtw` token 级时间戳、`-ojf` 逐 token 概率、`-owts` 卡拉 OK 脚本、`-olrc/-ocsv`、GBNF `--grammar`、`-di`（仅立体声左右声道）与 `-tdrz`（需 tdrz 模型）说话人轮次、`whisper-server` 本地 HTTP `/inference` `/load`、`parakeet-cli`（NVIDIA Parakeet TDT 0.6b v3 GGUF，HF `ggml-org/parakeet-GGUF`）。这不是“支持某模型”泛称，而是可落盘的词级字幕/结构化 JSON 与本地服务接口，FFmpeg filter 均不提供。

## 3. 许可与维护
- MIT（`pacman -Qi` 与上游 LICENSE）；源码/文档 https://github.com/ggml-org/whisper.cpp （Arch 包 `url` 仍写 ggerganov，重定向到 ggml-org）。发布节奏活跃：v1.9.5→v1.9.6（2026-11-30）。

## 4. trndsttr 裁决
**adopt**（限定“字幕/转录”lane，不进转码主链路）。结构契合：CLI 原生输出 SRT/VTT/JSON 可直接消费；推理全程本地、无 auth/网络关键路径；不要求任何客户端补丁或 schema 迁就；模型只是本地只读资产。唯一成本是模型获取与磁盘（tiny 75 MiB、large-v3-turbo-q5_0 547 MiB）。

## 5. 低代价实证探针（设计，未运行）
本次任务仅授权 `whisper-cli --help` 本地探测；模型亦未安装，故下探针标注未执行。
```
mkdir -p /fast/scratch/trndsttr-media/probes/whisper-cpp
cd /fast/scratch/trndsttr-media/probes/whisper-cpp
curl -L -o ggml-tiny.en.bin https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-tiny.en.bin
curl -L -o jfk.wav https://github.com/ggml-org/whisper.cpp/raw/master/samples/jfk.wav
whisper-cli -m ggml-tiny.en.bin -f jfk.wav -l en -osrt -oj -of jfk
test -s jfk.srt && rg -i 'america' jfk.srt && jq -e '.transcription | length > 0' jfk.json
```
期望断言：exit 0；`jfk.srt` 含 `-->` 时间戳且命中 `America`；`jfk.json` 的 `transcription` 非空。信心：documented（选项来自本机 help），质量/速度未验证。

## 6. 一手来源（2026-12-09 本会话取回）
1. https://github.com/ggml-org/whisper.cpp/blob/master/examples/cli/README.md — `options:` 段列出 `-dtw`、`-di`、`-tdrz`、`-olrc/-ocsv/-owts`、`--grammar`、`--vad`；`## Non-speech audio (music/silence) hallucinations` 段给出 `-sns/-nf/--suppress-regex` 等抑制项。
2. https://ffmpeg.org/ffmpeg-filters.html#whisper — §8.122：`--enable-whisper` 前置、`destination`/`format` 仅 text/srt/json、`queue`/`language=eval|lock`/`vad_model`、`lavfi.whisper.text` 元数据。

## 7. 缺口、风险、未解项
- 模型缺失（environment_observed）：`/usr/share/whisper-cpp` 不存在，`/` 深度 4 内未找到 `ggml-*.bin`；默认 `models/ggml-base.en.bin` 相对路径不可用，必须显式 `-m`。
- 后端（environment_observed）：本机 ggml 0.26.0 仅有 `libggml.so`/`libggml-base.so`，无 cuda/vulkan/hip 库 → CPU-only（Ryzen 9 9950X，AVX512）。`-fa` 默认 true 但 GPU 路径不可用。
- 未测：真实转写质量与 RTF、`-dtw` 所需对齐头模型、`--vad` 另需 `ggml-silero-v5.1.2.bin`、长音频稳定性。
- 语义边界：`-di` 只是立体声声道分离，不等价通用 diarization；`-tdrz` 需专用 `small.en-tdrz` 模型。`whisper-server` 接受上传并用 ffmpeg 转换，上游警告需沙箱、勿以管理员运行；仅绑定 127.0.0.1。
- 版本矛盾：本机 1.9.5-1 / 上游 1.9.6；Arch PKGBUILD main 为 1.9.5-2。另有 upstream 已迁到 ggml-org、包元数据仍指 ggerganov 的陈旧引用。
