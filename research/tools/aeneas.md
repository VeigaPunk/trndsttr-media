# aeneas — TOOL lane 侦察报告（trndsttr-media）

**判决：reject（对本契约）** · **标签：documented + environment_observed；无 empirically_tested** · 本地仅执行 `command -v aeneas_execute_task || true`，无输出 → 未安装，不等于不可用。

## 1. 精确调用、输入输出与版本
- 版本 1.7.3（`aeneas/__init__.py:38`）；PyPI 唯一产物 `aeneas-1.7.3.0.tar.gz`（sdist，2017-03-16，无 wheel）；master `CHANGELOG` 有未发版 v1.7.3.1（2020-05-06），GitHub 最后 commit 2020-05-13。
- 安装后入口：`aeneas_execute_task`（`setupmeta.py:156-165` 的 `PKG_SCRIPTS`）；模块入口：
```
python -m aeneas.tools.execute_task AUDIO_FILE TEXT_FILE CONFIG_STRING OUTPUT_FILE [OPTIONS]
```
- README `Usage` 段最小实例：
```
python -m aeneas.tools.execute_task \
    audio.mp3 text.txt \
    "task_language=eng|os_task_file_format=json|is_text_type=plain" \
    map.json
```
- 输入：FFmpeg 可解码音频 + 文本（`plain|parsed|unparsed|mplain|munparsed|subtitles`）；输出：JSON/CSV/TSV/TXT/XML、SRT/SBV/VTT/TTML、SMIL(EPUB3)、AUD/EAF/TextGrid。
- 机制：按片段用 TTS（默认 `espeak`，`aeneas/ttswrappers/espeakttswrapper.py:780`；可切 `espeak-ng`/Festival/AWS/Nuance）合成参考语音，MFCC+DTW 对齐真实音频；无 ASR 模型、默认无网络。粒度支持句/行，`plain` 一词一行即词级（`--example-words`）；`language.py` 有 87 个 ISO 639-3 语言常量。

## 2. 相对 FFmpeg n9.0.2 的唯一 niche
FFmpeg 只解码/测量/重定时：`ffmpeg-filters.html`（1.76MB）滤镜清单中无 id 含 `align` 的滤镜，无文本→音频强制对齐（[INFERENCE]，基于该文档检索）。aeneas 的独特可观察点：**以给定文本为约束，输出音频内逐片段/逐词时间轴，不依赖 ASR**，可直接产 WebVTT/SRT 或 EPUB3 SMIL。对应"已定稿台本/字幕重对齐到新音轨""ebook↔有声书同步"；whisper 类 ASR 文本由识别决定，可能与稿件不符且需模型。这不是"支持某个 codec"式泛化差异。

## 3. 许可、来源与维护
- License：AGPL-3.0（PyPI `info.license` 与 `LICENSE` 头一致）。
- 源码 https://github.com/readbeyond/aeneas ；文档 https://www.readbeyond.it/aeneas/docs/ 。
- 维护实质冻结：2017 后仅零星文档/CI；无 Arch 官方包；AUR 搜索 `aeneas` 返回 0 个结果。

## 4. trndsttr 结构契合（硬测试）
**reject**：as-is 无法在宿主成立，采用即要求我们适配：
1. **构建即断**：`setup.py:189-190` 无条件 `from numpy.distutils import misc_util`；Arch `python-numpy 2.5.5` 官方文件清单 1907 项中无任何 `numpy/distutils` 路径 → 按文档 `pip install aeneas` 直接打印 `[ERRO] You must install numpy before installing aeneas` 并 `sys.exit(1)`。
2. **C 扩展链接断**：Linux 默认构建 `EXTENSION_CEW`，`libraries=["espeak"]`（`setup.py:230-237`）；Arch `espeak-ng 1.52.0` 只含 `libespeak-ng.so`，无 `libespeak.so`（官方 files API）→ 必须 `AENEAS_WITH_CEW=False` 才能装。
3. **运行期版本断**：classifiers 仅到 Python 3.5；`aeneas/synthesizer.py:112` 用 `import imp`（Python 3.12 已移除，仅 `tts=custom` 路径）；宿主 Python 3.14.10。
4. **分发链断**：无 wheel、无发行版包，仅 2017 sdist；要跑须自带 Python 3.11 + `numpy<2` + 旧 setuptools。
5. **AGPL-3.0**：独立子进程 CLI 调用通常可保持分离（需法务确认）；作为 Python 库 import 或随工具链分发则触发 AGPL 义务。

这是上游 6 年冻结叠加 Python/numpy/C 扩展三轮适配，而非 vendor 缺口补丁；命中红线 #5（"先包一层再说"）。若该 niche 成为硬需求，仅可复核为 defer：以隔离容器运行**未修改**的上游 sdist（Python 3.11、`numpy<2`、`AENEAS_WITH_CEW=False`），先做许可决定与实测。当前证据不足以支持 adopt/optional。

## 5. 低成本探针（设计，未执行）
```
mkdir -p /fast/scratch/trndsttr-media/probes/ae && cd /fast/scratch/trndsttr-media/probes/ae
uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python "numpy<2" "setuptools<70" wheel
uv pip install --python .venv/bin/python --no-build-isolation aeneas==1.7.3.0
espeak -v en-us -s 150 -w probe.wav "Hello world. This is a test."
printf 'Hello world.\nThis is a test.\n' > probe.txt
.venv/bin/python -m aeneas.tools.execute_task probe.wav probe.txt \
  "task_language=eng|is_text_type=plain|os_task_file_format=srt" probe.srt
ffprobe -v error -show_entries format=duration -of csv=p=0 probe.wav
```
断言：exit 0；`probe.srt` 恰 2 个 cue；每 cue `end > start`；末 cue `end` 与 wav 时长相差 ≤0.5s；日志出现 espeak 调用。安装阶段若漏设 `AENEAS_WITH_CEW=False`，步骤 4 会因 `-lespeak` 失败——这本身即复现本轮结论。

## 6. 一手来源（本会话已核）
1. https://github.com/readbeyond/aeneas/blob/master/README.md — 标题 `Goal`（forced alignment 定义、输出格式清单）、`System Requirements`（Python 2.7/3.5、FFmpeg、eSpeak）、`Usage`（CLI 语法）。
2. https://www.readbeyond.it/aeneas/docs/clitutorial.html — 段落 `The aeneas.tools.execute_task tool`（usage 与示例）。
元数据：PyPI JSON `aeneas 1.7.3.0`；Arch 包 API `python 3.14.10`、`python-numpy 2.5.5`、`espeak-ng 1.52.0`。

## 7. 缺口与未知
- 未做构建/运行实测；第 4 节 1–3 是源码与官方包清单证据，不等于 "cannot work"；Python 3.11 + `numpy<2` 隔离安装是否成功未知。
- 官方 benchmark（readbeyond.github.io/aeneas-benchmark）数据由 JS 渲染，本次仅取到 11.7KB 空壳，性能数字未采信。
- 对齐精度依赖 TTS 韵律/语言音色（espeak-ng 音色子集），未测；小时级音频耗时/内存未测（README 仅建议 4GB RAM、2GHz 64bit）。
- 无 wheel、无 AUR、无 Arch 包；master 1.7.3.1 未发 PyPI，版本口径按 1.7.3。
- 与 whisper.cpp 非替代关系：aeneas 需"已定稿文本"，whisper 不需；本工具链已有 whisper 覆盖 ASR 时，aeneas 仅补"按稿件对齐"场景。
