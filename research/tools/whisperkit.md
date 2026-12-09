# whisperkit — TOOL 评估（2026-12-09）

**结论：`reject`（本契约：Linux x86_64、CLI-first 公共媒体工具链）。**
结构理由：原生可消费面是 macOS 13+/arm64 + CoreML 的 Swift CLI；本机没有可安装、可调用的产物。唯一 Linux 痕迹属于**已归档**仓库的实验路径，需要 Docker 从源码构建 + Qualcomm 专有 `.tflite` 权重——那是让契约去适配厂商，不是厂商适配契约。若将来出现 Apple Silicon 车道，可降级为 `optional` 重评，不必现在引入。

## 1. 身份 / 版本 / 许可（documented）
- 上游改名：`argmaxinc/WhisperKit` → HTTP 301 → `argmaxinc/argmax-oss-swift`（本会话 curl 观察）。
- 最新 release `v1.1.1`；Homebrew formula `whisperkit-cli` stable `1.1.1`（`https://formulae.brew.sh/api/formula/whisperkit-cli.json`）。
- License：MIT。同一 Swift 包含 WhisperKit（ASR）、SpeakerKit（Pyannote v4 说话人分离）、TTSKit（Qwen3-TTS）。
- `Package.swift` 声明 `platforms: [.iOS(.v16), .macOS(.v13), .watchOS(.v10), .visionOS(.v1)]`；可执行目标 `argmax-cli`，另有同名别名 `whisperkit-cli`（同一 target）。
- Homebrew requirements：`macOS >= 13`、`arch arm64`；bottle 仅 `arm64_golden_gate / arm64_sequoia / arm64_tahoe`，无 Linux/x86_64 bottle。

## 2. 原生调用（documented，macOS arm64）
```bash
brew install whisperkit-cli
whisperkit-cli transcribe --model tiny --audio-path in.m4a \
  --word-timestamps --report --report-path out/
```
- 输入：`--audio-path` 单个或 `--audio-folder`（扩展名 `mp3/wav/m4a/flac/aiff/aac`）；`--model` 首次从 HF `argmaxinc/whisperkit-coreml` 拉 CoreML 权重，`--model-path` 可完全离线。
- 输出：`--report` 触发 `WriteSRT` + `WriteJSON`（`Sources/WhisperKit/Utilities/ResultWriter.swift`），落盘 `<basename>.srt`、`<basename>.json` 到 `--report-path` 目录（默认 `.`）；库内另有 `WriteVTT` 生成 `.vtt`，CLI 未接。
- 其他真实旗标（`Sources/ArgmaxCLI/TranscribeCLIArguments.swift`）：`--task transcribe|translate`、`--language`、`--chunking-strategy vad|none`、`--incremental-loading`、`--diarization`、`--audio-encoder-compute-units {all,cpuOnly,cpuAndGPU,cpuAndNeuralEngine,random}`、`--text-decoder-compute-units`。

## 3. 相对 FFmpeg 的独有 niche
只在 Apple 硬件上成立：CoreML/ANE 上跑 Whisper，带 VAD 分块、词级时间戳、超大文件增量流式加载、可选 SpeakerKit 分离一体化。FFmpeg n9.0.2 基线没有 ANE 推理面。
但在本机 Linux x86_64 上该 niche **不存在**：没有 ANE/CoreML，同一功能位由 whisper.cpp / faster-whisper 占据（本波另有 lane 评估）。因此本契约下无独有可采纳点。

## 4. Linux 路径核查（关键）
- 官方 Supported Platforms 页：仅 macOS 15+/M1、iOS 18+/A14、iPadOS；页面明写 `Windows: Not coming soon`；**无 Linux**。
- 唯一 Linux 痕迹：`argmaxinc/WhisperKitAndroid`，GitHub 标记 **Public archive**，README 顶部 **deprecated**（将由闭源的 `argmax-sdk-kotlin`/LiteRT 取代）。其 README `# Build From Source → CLI Development Path` 给出 `make build linux` 与 `./build/linux/whisperkit-cli transcribe --model-path ... --audio-path ... --report --report-path ...`，但要求 `make env` 起 Docker 构建、模型为 Qualcomm AI Hub `.tflite`（Qualcomm AI Model & Software License，非开源）、API 标注 experimental、Maven 最新仅 0.3.3。
- Pro SDK（非开源）提供 Android Kotlin、Local Server、自定义词表、实时；OSS/Pro 对比页确认自定义词表与实时仅 Pro——即关键能力在付费闭源层。

## 5. 证据标签
| 事实 | 标签 |
|--|--|
| `command -v whisperkit-cli` → 空输出（未安装）；`uname` → `Linux ... x86_64` | environment_observed |
| brew formula 1.1.1 / MIT / arm64-only bottle / macOS 13 要求 | documented（+ 本会话读取 JSON） |
| Package.swift 平台集合、CLI 旗标、SRT/JSON/VTT writer | documented（源码/README） |
| WhisperKitAndroid 归档、Linux 构建段、Qualcomm 权重许可 | documented（仓库页/README） |
| GitHub REST API 未认证 403 限流，故改用 raw.githubusercontent 与 HTML | environment_observed |
| 实际转录、计时、准确率 | unavailable（本机无 macOS） |

## 6. 低成本探针（grammar 已写，**未运行**）
主机不满足前置（无 macOS/arm64），任何安装尝试都会失败。
```bash
mkdir -p /fast/scratch/trndsttr-media/probes/wk/{in,out}
say -o /fast/scratch/trndsttr-media/probes/wk/in/probe.aiff \
  --data-format=LEI16@16000 "the quick brown fox jumps over the lazy dog"
whisperkit-cli transcribe --model tiny \
  --audio-path /fast/scratch/trndsttr-media/probes/wk/in/probe.aiff \
  --word-timestamps --report --report-path /fast/scratch/trndsttr-media/probes/wk/out
```
断言：退出码 0；stdout 含 `quick brown fox`；`out/probe.srt` 与 `out/probe.json` 存在且非空；JSON 有 `segments[].start/end/text`，`--word-timestamps` 下含词级时间戳。归档 Android 的 Linux 构建探针成本高（Docker + 专有模型），不建议投入。

## 7. 缺口 / 矛盾 / 风险
- 未测：任何转录行为；本报告不含计时或 WER。
- 版本矛盾：文档正文已用 `argmax-cli`，但 formula 名与可执行别名仍为 `whisperkit-cli`；两者共存期未声明弃用时间。
- 文档矛盾：WhisperKitAndroid README 把 `--report-path` 写成 `/path/to/dump/report.json`（文件），源码实际按**目录**拼接 `\(file).srt|.json`。
- 层次风险：CoreML 权重是 Apple 专有格式，无法跨平台复用；Pro 能力需鉴权与 API key；非 Apple 路径官方已归档，说明不承诺维护。
- 若未来在 macOS 集成：模型默认运行时从 HF Hub 下载（网络进入关键路径），须固定 `--model-path` 本地副本；JSON 输出直接序列化上游 `TranscriptionResult`，无 schema 版本化承诺。

## 8. 主来源（本会话已核对）
1. https://github.com/argmaxinc/argmax-oss-swift — `README` 的 `Installation → Prerequisites`（macOS 14+/Xcode 16）、`Homebrew`、`WhisperKit → Swift CLI`；`Package.swift` 的 `platforms`。
2. https://app.argmaxinc.com/docs/wiki/supported-platforms — `Supported Platforms`（macOS/iOS/iPadOS，`Windows: Not coming soon`）。
辅助证据（非"主来源"）：`https://github.com/argmaxinc/WhisperKitAndroid`（`Public archive`、`# Build From Source → CLI Development Path`）、`https://app.argmaxinc.com/docs/wiki/open-source-vs-pro-sdk`、`https://formulae.brew.sh/api/formula/whisperkit-cli.json`。
