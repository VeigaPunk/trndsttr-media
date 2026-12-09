# TOOL: moviepy — trndsttr-media 侦察报告（2026-12-09）

## 判定：reject

结构理由：本工具链是 CLI-first、以宿主 FFmpeg n9.0.2 为 ground truth。moviepy 2.2.1 无任何 CLI 入口
（wheel 内无 entry_points.txt、无 moviepy/cli、无 __main__.py，仅 129871 bytes 纯 Python），只能以
Python DSL 引入；其可交付媒体输出是 FFmpeg 的严格子集，却把编码默认值（preset、无 CRF 一等参数、
pix_fmt、音频 44.1 kHz、无 faststart）搬成第二套语法，需在客户端逐项镜像 FFmpeg 参数才能与本仓库
编码契约对齐——trndsttr 硬测试（工具原样服务我们，而非我们适配工具）不通过。若未来确需帧级 Python
处理，候选应是 PyAV（libav* 绑定，无影子二进制、无 rawvideo 管道）（[INFERENCE]，不属本条目）。

## 版本 / 许可 / 维护

- PyPI 最新 **2.2.1**，上传 2025-05-21；**MIT**；源码 https://github.com/Zulko/moviepy；文档 https://zulko.github.io/moviepy/。
- 运行时依赖 7 个：decorator<6、imageio<3、imageio_ffmpeg>=0.2、numpy>=1.25、proglog<=1.0、python-dotenv>=0.10、pillow<12。
- 维护：master 最新提交 **2026-08-26**（commits/master.atom，另有 2026-08-11），仓库活跃；但距最近
  PyPI 发布已约 18.6 个月。Unreleased CHANGELOG 含未发布修复：“Fix TextClip broken with Pillow >
  11.2”、“pixel_format parameter was ignored … PR #2359”、“Rewrite FFmpegInfosParser” → 2.2.1 用户拿不到。

## 唯一调用面：原生 Python API（无 CLI）

```python
# /fast/scratch/trndsttr-media/probes/moviepy_probe.py
import os
os.environ["FFMPEG_BINARY"] = "/usr/bin/ffmpeg"  # 用宿主 n9.0.2，避开 imageio-ffmpeg 影子二进制
from moviepy import VideoFileClip

src = "HM5EiroYW1MYwYj9.mp4"
clip = VideoFileClip(src).subclipped(0, 3)
clip.write_videofile(
    "/fast/scratch/trndsttr-media/probes/wave_moviepy.mp4",
    codec="libx264", preset="medium", audio_codec="aac", audio_fps=48000,
    ffmpeg_params=["-crf", "23", "-movflags", "+faststart"], logger=None,
)
```

文档示例的形式为 `final_clip.write_videofile("result.mp4", codec="libvpx-vp9", fps=24, preset="ultrafast", threads=4)`；
`.mp4` 默认 codec 为 `libx264`（VideoClip.py:253），`codec`/`preset`/`bitrate`/`threads`/`ffmpeg_params`/
`pixel_format` 为公开参数（VideoClip.py:208 起）。除 `ffmpeg_params` 透传外没有 CLI，也没有 JSON/管道契约。

## 相对 FFmpeg n9.0.2 的唯一生态位：无媒体能力新增

唯一差异是**编程模型**：clip 对象图（subclipped/with_start/CompositeVideoClip/effects）、每帧任意 Python
可调用，以及进程内 `get_frame(t)` 直接取 numpy RGB。渲染路径是把 rgb24 裸帧经 stdin 交给 ffmpeg
（1080p30 ≈ 186 MB/s 管道流量），官方文档自述“瓶颈可能在 MoviePy 每帧计算而非 ffmpeg 编码”
（rendering.html 该节 Note）。

已发布 v2.2.1 源码中的具体偏差：

1. `moviepy/video/io/ffmpeg_writer.py:147-156`：对 `libx264`/`h264_nvenc` 且宽高皆为偶数时**强制**
   `-pix_fmt yuva420p`，与同文件 :38-40 文档字符串“默认使用 yuv420p”自相矛盾。libx264 无 alpha
   像素格式，FFmpeg 收到不兼容 pix_fmt 时告警并回退 yuv420p（此回退为 [INFERENCE]，本机未执行编码；
   若 FFmpeg 9 改为硬错误，则 `write_videofile` 对 1080p 直接失败，是该条目的决定性反证）。后果：
   该路径下用户显式 `pixel_format=` 被吞，无法为默认 codec 指定 yuv444p 等。
2. `VideoClip.py:208`（`write_videofile`）先由**第二支 ffmpeg 进程**把音频编码到临时文件
   （`audio_fps=44100` 默认，:215），再以 `audio_codec="copy"` 混流（:377-395），`remove_temp=True`
   删除临时文件。对 48 kHz 源会静默重采样到 44.1 kHz；与视频本体是两次 ffmpeg 调用。
3. `moviepy/config.py:18`：`FFMPEG_BINARY` 默认 `"ffmpeg-imageio"` → imageio_ffmpeg 内置二进制，
   **不是**宿主 `/usr/bin/ffmpeg`；可用环境变量/`.env` 覆盖（属原生 wiring，非 patch）。imageio-ffmpeg
   0.8.2（2026-11-27）在 Linux x86_64 锁定 BtbN GPL autobuild-2026-09-30 的 `ffmpeg-n9.0.2`，
   版本号同为 9.0.2 但构建不同；该依赖 wheel 67998765 bytes（约 68 MB）。
4. 默认 `preset="medium"`；无 CRF/两遍编码/mux 元数据/faststart 一等参数，只能塞 `ffmpeg_params`。

## 低成本探针（未执行；本条目只允许 find_spec 只读探针）

```bash
cd /fast/scratch/trndsttr-media/probes
uv venv --python 3.12 .venv-moviepy && uv pip install --python .venv-moviepy moviepy==2.2.1
.venv-moviepy/bin/python moviepy_probe.py
ffprobe -v error -show_entries stream=codec_name,width,height,pix_fmt,sample_rate,duration \
  -show_entries format=duration -of default=nw=1 wave_moviepy.mp4
ls *_TEMP_MPY_wvf_snd.* 2>&1
```

期望断言：exit 0；`codec_name=h264`、`1920x1080`、`pix_fmt=yuv420p`、音频 `aac/48000`；
`format.duration ≈ 3.0 ± 0.1`；stderr 出现 `Incompatible pixel format 'yuva420p' for codec 'libx264',
auto-selecting format 'yuv420p'`；目录无残留临时音频。探针若不带 `FFMPEG_BINARY`，测的是内置
BtbN 构建而非宿主 n9.0.2。

## 证据标签

- documented：PyPI metadata（2.2.1/2025-05-21/MIT/依赖）、CHANGELOG.md、docs 两页、v2.2.1 tag 源码、
  imageio-ffmpeg `tools/ffmpeg-sources.json`（v0.8.2 tag）。
- environment_observed：`python3 -c "import importlib.util;print(importlib.util.find_spec('moviepy'))"`
  → `None`；wheel 清单无 CLI/entry_points；PyPI wheel 体积 67998765 bytes；GitHub REST API 返回 403
  （`x-ratelimit-remaining: 0`，改用 commits atom 与 raw 文件）。
- empirically_tested：无。
- unavailable：本机未安装 moviepy，未安装、未执行任何渲染；内置二进制的实际 filter/codec 集合不可读。

## 剩余未知与风险

FFmpeg 9 对 `yuva420p` 请求是告警回退还是硬错误（未实测）；TextClip 在 Pillow ≥12 的行为（2.2.1 pin
`pillow<12`）；BtbN 构建是否含 libvmaf/libplacebo（未验证，宿主 FFmpeg 自带两者，故两套二进制能力面
可能不一致）；2.2.1 之后的修复只存在于 master，采用即锁定在无补丁的旧 release。集成风险集中在“编码
默认值双源”：同一输出经 moviepy 与 FFmpeg CLI 得到不同 pix_fmt/音频采样率/容器 flags，破坏本仓库
以 FFmpeg 为 ground truth 的可复现性。

## 主源（本会话已读）

1. https://zulko.github.io/moviepy/getting_started/install.html#installation-of-additional-binaries —
   “You don’t need to worry about ffmpeg, as it should be automatically downloaded/installed by ImageIO
   during your first use of MoviePy”；FFMPEG_BINARY 默认 `'ffmpeg-imageio'`。
2. https://zulko.github.io/moviepy/user_guide/rendering.html#video-files-mp4-webm-ogv —
   `write_videofile` 示例；“it is possible to pass additional parameters to ffmpeg command line invoked
   by MoviePy by using the ffmpeg_params argument”；同节 Note 指出每帧计算可能才是瓶颈。
