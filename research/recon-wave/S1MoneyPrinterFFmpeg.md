# Domain 1 侦察结论：harry0703/MoneyPrinterTurbo 先例 + FFmpeg/libav/GStreamer 定位

证据等级约定：`documented` = 官方文档/仓库源码（一级来源，代码为 commit `b70e72c`，2026-12-09）；`environment-observed` = 本机只读探测；`empirically-tested` = 本机实际跑过（无落盘产物）；`unavailable` = 未能取得。

## 结论先行

MoneyPrinterTurbo 是 **MIT、v1.3.12、148,542 stars、2026-12-09 仍在推送** 的“主题→成片”一体化管线；入口是 **Streamlit WebUI + CLI + FastAPI**，三条入口共用同一条 `task._run_pipeline`。合成层是 **MoviePy 2.2.1（逐帧 Python 合成、PIL 画字幕）+ FFmpeg CLI（仅用于片段 concat 与编码）**；**没有用 libav 库、没有用 GStreamer、没有用 `subtitles`/`ass`/`loudnorm` 滤镜**。它的工程契约值得借：分阶段 `--stop-at`、机器可读 JSON、`storage/tasks/<id>/` 产物、原子发布、BT.709 标记、concat demuxer、硬件编码器回退；它的媒体栈不值得照搬：MoviePy 合成、PIL 字幕、缺失响度归一化、三段式重复编码、第三方 Upload-Post 发布。

---

## 一、MoneyPrinterTurbo：流水线与接口

| 能力/事实 | 来源（URL） | 等级 | 与 FFmpeg 基线/本地契约的关系 |
|---|---|---|---|
| 六阶段流水线：`script → terms → audio → subtitle → materials → rendering`，`_run_pipeline` 顺序硬编码，任一步失败即终止 | https://github.com/harry0703/MoneyPrinterTurbo/blob/main/app/services/task.py#L1694-L2100 | documented | 可直接映射为我们的可重入阶段：每阶段一个 FFmpeg/HTTP 动作，产物落 `tasks/<id>/`；阶段边界是成本控制点（LLM/TTS 付费调用只在前面发生） |
| CLI 存在：源码 `python cli.py`，安装后 `mpt cli`；`mpt webui` 只启 Streamlit | https://github.com/harry0703/MoneyPrinterTurbo/blob/main/cli.py#L267-L780 ; https://github.com/harry0703/MoneyPrinterTurbo/blob/main/app/launcher.py#L40-L80 | documented | 符合“CLI-first”契约：CLI 是完整入口，WebUI/HTTP 只是壳 |
| CLI 关键参数：`--video-subject/--video-script/--video-terms/--video-source/--video-materials/--stop-at/--video-aspect/--video-count/--voice-name/--voice-rate/--subtitle-enabled/--subtitle-position/--subtitle-display-mode/--bgm-*/--n-threads/--task-id/--batch-file` | 同上 `cli.py` | documented | 参数命名可借鉴（尤其 `--stop-at`、`--task-id`、`--batch-file`） |
| `--stop-at` 取值为 `script/terms/audio/subtitle/materials/video`，打印该阶段结果后退出 | `cli.py` epilog 与 `run_cli` | documented | 我们的“已验证 playbook”应强制每阶段可单独复跑，便于逐步验收 |
| 批量模式：UTF-8 JSON 数组或 JSONL，≤100 任务、≤1 MiB；未知字段拒绝；每任务可用 `VideoParams` 字段覆盖 CLI 默认 | `cli.py` epilog + `_build_batch_tasks` | documented | 批量清单是“可复现生产”的最低成本形态；比直接调 HTTP 更适合本地契约 |
| 输出契约：stdout 只有一行 JSON 汇总；日志走 stderr；成功 0，任务失败 1，参数/清单错误 2（批次启动前） | https://github.com/harry0703/MoneyPrinterTurbo/blob/main/cli.py#L1879-L1920 | documented | 与“CLI 可被脚本/agent 解析”直接一致，建议照抄这一退出码语义 |
| HTTP API：FastAPI，`/api/v1` 前缀（`new_router` 设置 `router.prefix`），可选 `x-api-key` 鉴权，未配置即免认证；CORS 由 `CORS_ALLOWED_ORIGINS` 显式白名单控制 | https://github.com/harry0703/MoneyPrinterTurbo/blob/main/app/controllers/v1/base.py ; https://github.com/harry0703/MoneyPrinterTurbo/blob/main/app/asgi.py | documented | 我们的 HTTP 层也应“默认本地、显式开网”；但 API 只做任务入队，不做媒体处理 |
| 端点（精确路径）：`GET /ping`；`POST /api/v1/videos`、`/subtitle`、`/audio`；`GET /api/v1/tasks`、`GET/DELETE /api/v1/tasks/{task_id}`；`GET/POST /api/v1/musics`；`GET/POST /api/v1/video_materials`；`GET/HEAD /api/v1/stream/{file_path}`、`/download/{file_path}`；`POST /api/v1/scripts`、`/terms`、`/social-metadata`；静态 `/tasks/*` 产物、`/` 公开页；Swagger `/docs` | https://github.com/harry0703/MoneyPrinterTurbo/blob/main/app/controllers/v1/video.py#L214-L620 ; https://github.com/harry0703/MoneyPrinterTurbo/blob/main/app/controllers/v1/llm.py#L22-L70 ; `app/router.py` | documented | 端点划分值得借：生成/查询/取产物/素材管理分离；`/stream` 支持 Range，适合预览 |
| 任务模型：`POST /videos` 立即返回 `task_id`，`GET /tasks/{id}` 轮询 `state/progress/videos`；内存或 Redis 队列（`enable_redis`）、最大并发/排队可配 | `app/controllers/manager/*`、`schema.py` `TaskResponseData/TaskStatusData` | documented | 轮询模型简单可靠；我们无需 Redis，文件锁 + 进程内队列即可（MPT 也提供 `task_directory_lock`） |
| 产物布局：`storage/tasks/<task_id>/`，最终文件 `final-*.mp4`，任务 JSON/日志同目录；写入用临时文件 + `os.replace` 原子发布 | `app/utils/utils.py` `task_dir`、`video.py` `_write_videofile_with_codec_fallback(atomic_output=True)` | documented | 直接采用；原子发布避免“下载到一半”的坏产物 |
| 发布阶段：`video` 阶段结束后可选自动 cross-post，调用第三方 **Upload-Post** SaaS（TikTok/Instagram/YouTube Shorts），并生成 YouTube 标题/描述/privacy/made-for-kids 字段 | https://github.com/harry0703/MoneyPrinterTurbo/blob/main/app/services/upload_post.py ; `task.py#L1434-L1690` | documented | **不要继承**：这不是官方 YouTube Data API 直连；仓库内未发现 `googleapis`/YouTube OAuth 实现（全仓 grep 仅命中元数据与 Upload-Post 调用） |
| Agent 接口：仓库自带 `docs/skill/SKILL.md` + `mpt_agent.py`，把 CLI 包装成 agent 可调用的安装/生成/取片流程 | https://github.com/harry0703/MoneyPrinterTurbo/blob/main/docs/skill/SKILL.md | documented | 与我们的“CLI-first + playbook”同构，可借鉴文档结构，不借其实现 |

## 二、MoneyPrinterTurbo：媒体栈事实

| 能力/事实 | 来源 | 等级 | 与 FFmpeg 基线/本地契约的关系 |
|---|---|---|---|
| 合成核心是 **MoviePy 2.2.1**：`CompositeVideoClip`、`SubtitlesClip`、`TextClip`、`AudioFileClip`、`CompositeAudioClip`；依赖锁定 `moviepy==2.2.1`、`imageio-ffmpeg==0.6.0`、`pydub==0.25.1`、`av<19` | `pyproject.toml` / `requirements.txt`；https://github.com/harry0703/MoneyPrinterTurbo/blob/main/app/services/video.py#L1-L30 | documented | MoviePy 自己是 FFmpeg 的 Python 包装；对我们是**多余抽象层**，应直接用 ffmpeg 滤镜图 |
| 最终渲染：`write_videofile(codec=..., audio_codec="aac", audio_bitrate="192k", fps=30, threads=N)`；默认 `libx264`，支持 `h264_nvenc/amf/qsv/mf/videotoolbox`，失败自动回退 `libx264` | `video.py` 101-130、434-486、2003-2016 | documented | 编码参数可借鉴；硬件编码器“探测 + 回退”思路可借，但实现应配置化，不要运行时全局黑名单 |
| 颜色：显式 `scale=out_color_matrix=bt709:out_range=tv,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv`，理由是无标记 HD 被播放器/YouTube 按 BT.709 解码会偏色 | `video.py` 121-130 | documented | **强烈建议照抄**：这是可观察、可测量的正确性修复（`setparams` 本机存在，已验证） |
| 片段拼接：每段先用 MoviePy 重编码成临时 mp4（`_write_videofile_with_codec_fallback`），再用 FFmpeg **concat demuxer** 二次编码拼接：`-f concat -safe 0 -i list.txt -c:v <codec> -threads N -vf <bt709> -pix_fmt yuv420p [-t max_duration]` | `video.py#L626-L716`、`#L1170-L1230` | documented | 拼接协议可借；但**每段一次 + 拼接一次 + 成片一次 = 三次编码**（[INFERENCE] 画质与耗时代价）；我们应改为“采集/下载时统一规格一次，拼接 `-c copy`” |
| 9:16 适配：`VideoAspect.portrait = 1080x1920`；`cover`（放大+居中裁剪）与 `contain`（缩放+黑边）都在 Python 里用 `clip.resized()/cropped()/OpaqueCompositeVideoClip` 实现 | `schema.py#L41-L53`、`video.py#L915-L975` | documented | 应替换为 `scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920` 或 `pad`，避免逐帧 Python 处理 |
| 音频：`AudioFileClip` + `afx.MultiplyVolume`；BGM 循环铺满 + `AudioFadeOut(3)`；**全仓未发现 `loudnorm`/`ebur128`/`libass`/`subtitles=` 滤镜调用**（rg 审计） | `video.py#L1940-L2000`；全仓 grep | documented | 这是相对 FFmpeg 基线的**明确缺口**：没有 EBU R128 响度归一化，只有线性音量乘法；我们应加 `loudnorm` 两遍法 |
| TTS：默认 `edge_tts`（无需 API key）；另有 Azure v1/v2、SiliconFlow、Gemini、MiniMax、ElevenLabs、Chatterbox、Kokoro、Fish Audio、VoxCPM、MiMo，以及 `no-voice` | `voice.py` 662-1100；`config.example.toml` 的 `[azure]/[siliconflow]/...` | documented | TTS 是“可替换后端”；我们只需 1-2 个可验证后端，默认 edge 的“零密钥”策略值得保留 |
| 字幕：默认 `subtitle_provider = "edge"`，用 edge-tts 的 `SubMaker` 词边界生成 SRT；`subtitle_provider = "whisper"` 时用 `faster-whisper`（默认 `large-v3`, CPU `int8`），且 Edge 失败**不会**自动切 Whisper（避免静默下载数 GB 模型） | `task.py#L764-L838`；`subtitle.py#L15-L67`；`config.example.toml#L780-L783` | documented | 两处可借：词级时间轴来自 TTS 边界；Whisper 必须显式 opt-in |
| 字幕渲染：`SubtitlesClip` + `TextClip`（PIL 字体绘制）叠加到 `CompositeVideoClip`；阿拉伯文另用 `khatt`（HarfBuzz/FreeType wheel）做 shaping；**未使用 libass** | `video.py#L1880-L1945`；`requirements.txt` 的 `khatt[video]` | documented | 这正是 libass 的替代品，也是其痛点证据；我们本机 FFmpeg 已 `--enable-libass`，应直接用 `subtitles`/`ass` 滤镜 |
| 素材：默认 `video_source="pexels"`；搜索源 Pexels/Pixabay/Coverr/Aigei；生成源 WaveSpeed/Seedance/Ofox/Infistar/Modelflare/HiAPI/Jalapeno/Metaso/MuAPI/UseAPI/OpenAI 图像/Codex 图像；本地源 `local`；下载用 `requests`（无 yt-dlp） | `material.py` 421/533/680/845/899+；`config.example.toml`；`cli.py` `_CLI_VIDEO_SOURCES` | documented | 素材层可借“provider 归一化为 `MaterialInfo(url, duration, provider)`”的接口；但 13+ 源是维护负担，建议按“官方 API + 许可明确”收缩 |
| 竖屏选材：`video_orientation.py` 下载 RightWayUp ONNX（HF，固定 revision + SHA256），本地抽样 5 帧判断横倒方向 | `app/services/video_orientation.py#L1-L40` | documented | 属于“素材质量门”；我们的契约里可以做可选预处理，但不应成为默认网络依赖 |
| FFmpeg 解析优先级：`IMAGEIO_FFMPEG_EXE` → PATH → `imageio_ffmpeg.get_ffmpeg_exe()` → 字面 `"ffmpeg"`；流水线启动前跑 `ffmpeg -version` 预检；**没有 ffprobe 调用**（媒体探测交给 MoviePy/ffmpeg 内部） | `app/utils/utils.py#L141-L243`；`task.py#L1911-L1918` | documented | 预检思路可借；我们应显式用 `ffprobe -of json` 做规格校验，而不是依赖库内部探测 |
| 状态：任务目录文件锁（`task_directory_lock`）、跨进程 owner 检测、`generation_progress.stage()` 阶段进度、30s 心跳日志、concat 超时可配（默认 3600s） | `task.py#L135-L230`、`video.py#L518-L625` | documented | 长任务可观测性直接可借：心跳 + 超时 + 阶段进度，避免“无输出=卡死” |

---

## 三、FFmpeg / libav* / GStreamer：官方文档事实

| 能力/事实 | 来源（官方） | 等级 | 与 FFmpeg 基线/本地契约的关系 |
|---|---|---|---|
| **concat demuxer**：文本清单逐文件解复用，时间戳全局重排；要求所有文件“same streams (same codecs, same time base, etc.)”；`duration` 不准则产生伪影，可用 `duration` 指令覆盖；`-safe 1` 默认拒绝含协议/绝对路径/特殊字符的路径，`-safe 0` 接受任意文件名 | https://ffmpeg.org/ffmpeg-formats.html#concat-1 （§3.6，含 §3.6.1 Syntax、§3.6.2 Options、§3.6.3 绝对路径示例） | documented | 这是“本地片段拼接”的最低成本方案；但必须先把片段统一到同 codec/timebase，才能 `-c copy`；否则只能重编码。MPT 用 `-safe 0` 正是因为写绝对路径 |
| **concat filter**：在滤镜图内串联 N 段，要求每段流数量一致；段间格式不同需 `unsafe=1`；会重新编码 | https://ffmpeg.org/ffmpeg-filters.html#concat-filter （§20.9） | documented | 适合“单次 filter_complex 完成拼接+叠加+字幕”的离线批处理；不适合流式 |
| **subtitles filter**：libass 烧录；需要 `--enable-libass`，且需要 libavcodec/libavformat 把输入字幕转成 ASS；支持 `filename/original_size/fontsdir/alpha/force_style` 等 | https://ffmpeg.org/ffmpeg-filters.html#subtitles-1 （§11.250） | documented | 本机 build 已 `--enable-libass`（见下）；这是我们替代 MPT “PIL 字幕”的正解 |
| **ass filter**：与 subtitles 相同但**不依赖 libavcodec/libavformat**，仅接受 ASS；`shaping=auto/simple/complex`，复杂文字（阿拉伯/希伯来/天城文/泰文）需 libass 带 HarfBuzz | https://ffmpeg.org/ffmpeg-filters.html#ass （§11.5） | documented | 词级弹出/卡拉OK 样式应生成 ASS 后用 `ass`；本机 libass + HarfBuzz 已启用 |
| **overlay**：两输入一输出，主视频 + 叠加层；`x/y` 支持表达式，`eval=init/frame`，`eof_action` 控制结束行为 | https://ffmpeg.org/ffmpeg-filters.html#overlay-1 （§11.190） | documented | 水印/Logo/贴纸/PIP 的标准做法；比 MoviePy `CompositeVideoClip` 快且确定 |
| **loudnorm**：EBU R128，单遍（直播/文件）与双遍（文件）；目标 IL/LRA/TP；动态模式为真峰值检测会升采样到 192 kHz；可用 `print_format=json` 输出测量值 | https://ffmpeg.org/ffmpeg-filters.html#loudnorm （§8.97） | documented（本机行为已实测，见下） | 短影音平台会做响度归一化；不先归一化会导致“同一账号不同视频音量跳变”。建议双遍：先测 `input_i/input_tp/input_lra/thresh`，再带 `measured_*` 应用 |
| **scale**：libswscale 缩放/像素格式转换；`w/h` 表达式、`force_original_aspect_ratio`；可指定 `out_color_matrix`/`out_range` | https://ffmpeg.org/ffmpeg-filters.html#scale-1 （§11.223） | documented | 9:16 适配的正确工具；`scale=...:force_original_aspect_ratio=increase,crop=...` 一行完成 cover |
| **pad**：给输入加边距并把原图放在 `x,y`；宽高可用表达式 | https://ffmpeg.org/ffmpeg-filters.html#pad-1 （§11.192） | documented | `contain` 模式（黑边/ blurred 背景）用 `pad`，避免 Python 合成黑底 |
| **ffprobe JSON**：`-of/-print_format json`、`-show_format`、`-show_streams`、`-show_entries`、`-select_streams`；JSON 是正式 writer（§4.5） | https://ffmpeg.org/ffprobe.html | documented（本机已实测输出） | 规格校验（宽高、codec、timebase、duration、rotation）应走 ffprobe JSON，而不是 MoviePy 的隐式探测 |
| **libavformat**：`avformat_open_input`（开输入读头）、`avformat_find_stream_info`（读包拿流信息）、`av_read_frame`（取下一包）、`avformat_close_input` | https://ffmpeg.org/doxygen/trunk/group__lavf__decoding.html | documented | 只有在我们需要“进程内、零临时文件、长驻服务”时才值得用；否则 CLI 子进程更简单、可观测、崩溃隔离 |
| **libavfilter**：`avfilter_graph_alloc`、`avfilter_graph_create_filter`、`avfilter_graph_config`；buffer source `av_buffersrc_add_frame_flags`、buffer sink `av_buffersink_get_frame_flags` | https://ffmpeg.org/doxygen/trunk/group__lavfi.html ; https://ffmpeg.org/doxygen/trunk/group__lavfi__buffersrc.html ; https://ffmpeg.org/doxygen/trunk/group__lavfi__buffersink.html | documented | 与 CLI 的 `-vf/-af` 是同一套滤镜；库方式的收益是避免进程边界与重复解析，代价是 C ABI/内存管理/错误处理 |
| **gst-launch-1.0**：按 `!` 连接元素的管线描述；官方明确“primarily a debugging tool. You should not build applications on top of it”；应用应使用 `gst_parse_launch()` 或 API | https://gstreamer.freedesktop.org/documentation/tools/gst-launch.html | documented | 不能作为生产编排层；只能用于手工验证管线 |
| **ges-launch-1.0 / GES**：创建多媒体 timeline，播放或渲染到指定格式；支持 `--outputuri`、`--format`、`--encoding-profile`、`--track-types`、场景脚本 | https://gstreamer.freedesktop.org/documentation/tools/ges-launch.html ; https://gstreamer.freedesktop.org/documentation/ges/index.html | documented | 这是 GStreamer 相对 FFmpeg 的**编辑服务**niche：多轨时间线、转场、工程文件；但本机未安装，且对“确定性离线批处理”没有优势 |
| **GStreamer 定位**：图结构任意管线、多线程透明、DMA-BUF/GPU 内存零拷贝、**live pipelines with latency management**、clocking/QoS、插件动态加载（C/Rust/Python） | https://gstreamer.freedesktop.org/features/ | documented | 明确 niche：实时采集/直播/低延迟 GPU 合成/动态重配；离线短视频拼装仍应 FFmpeg |

---

## 四、本机环境观测（2026-12-09）

| 观测项 | 结果 | 等级 |
|---|---|---|
| `which ffmpeg ffprobe` | `/usr/bin/ffmpeg`、`/usr/bin/ffprobe` | environment-observed |
| `ffmpeg -version` / `ffprobe -version` | `n9.0.2`，Arch 构建；`--enable-libass --enable-libx264 --enable-libfreetype --enable-libharfbuzz --enable-libfribidi`（fribidi 见完整 buildconf） | environment-observed |
| 关键滤镜存在 | `concat`（demuxer 与 filter）、`subtitles`、`ass`、`overlay`、`loudnorm`、`scale`、`pad`、`setparams`、`zoompan`、`xfade`、`amix`、`aresample`、`anullsrc` 全部存在 | environment-observed |
| `ffmpeg -h demuxer=concat` | `-safe` 默认 `true`；`-auto_convert` 默认 `true`；`-recursion_depth` 默认 10 | environment-observed |
| loudnorm 实测（无落盘） | `ffmpeg -f lavfi -i sine=... -af loudnorm=print_format=json -f null -` 输出 `input_i=-21.75, input_tp=-18.06, output_i=-24.05, normalization_type=linear` | empirically-tested |
| ffprobe JSON 实测（管道） | `ffmpeg ... -f wav pipe:1 \| ffprobe -v error -of json -show_format -show_streams -i pipe:0` 返回合法 JSON，含 `codec_name/sample_rate/channels/time_base` | empirically-tested |
| `gst-launch-1.0 --version` | `1.28.8`；元素 `compositor/videoconvert/x264enc/textoverlay/subtitleoverlay` 均存在；`gst-inspect-1.0 -a` 共 199,209 条 feature | environment-observed |
| `gst-launch-1.0 -q videotestsrc num-buffers=2 ! fakesink` | 退出码 0 | empirically-tested |
| `ges-launch-1.0` | **不存在**（`command not found`） | environment-observed |
| `pacman -Ss '^gst-editing-services$'` | `extra/gst-editing-services 1.28.8-1` 可用，但**未安装** | environment-observed |

---

## 五、明确判词：借什么、避什么

### 应该借（按价值排序）

1. **阶段化 CLI 契约**：`--stop-at script|terms|audio|subtitle|materials|video` + 每阶段独立产物 + stdout 单行 JSON + 退出码 0/1/2 + `--batch-file`（JSON/JSONL，≤100）。这直接满足“可验证、可复跑、可审计”。
2. **单一管线、多个薄入口**：CLI/HTTP/WebUI 都调 `task.start()`，HTTP 只做入队与查询。我们的 repo 也应只保留一个 `run` 实现，HTTP 是适配层。
3. **产物与状态契约**：`storage/tasks/<task_id>/`、`final-*.mp4`、`state/progress` 轮询、`os.replace` 原子发布、任务目录锁。避免半成品被下游读取。
4. **concat demuxer 拼接**：先统一片段规格，再 `-f concat -safe 0`；若 codec/timebase 一致则 `-c copy`（文档要求），把 MPT 的“拼接再编码”降为零次。
5. **BT.709 显式转换与标记**：`scale=out_color_matrix=bt709:out_range=tv,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv`。这是可测量的正确性修复，直接纳入基线。
6. **编码器探测 + 回退 + 长任务可观测性**：`ffmpeg -encoders` 探测、失败回退 `libx264`、`-nostdin`（防止控制台 `q`/`c` 误杀）、30s 心跳、concat 超时、`-version` 预检。
7. **字幕时间轴来源**：优先用 TTS 词边界（edge-tts `SubMaker`）；Whisper 只在显式配置时加载，绝不静默下载模型。
8. **Agent 文档形态**：`SKILL.md` + 一个 helper 脚本，把“安装→配置→生成→取片”写成可执行步骤；我们的 playbook 可沿用这一结构。

### 应该避（含替代方案）

1. **MoviePy 作为合成核心**（`CompositeVideoClip`/`TextClip`/`SubtitlesClip`）。问题：逐帧 Python、alpha mask 规避、内存峰值、三次编码（每段→concat→成片）。替代：**一条 `ffmpeg -filter_complex`** 完成 `concat`/`overlay`/`subtitles`/`scale`/`pad`/`loudnorm`，一次编码出片。
2. **PIL 画字幕**。MPT 需要 `khatt` 处理阿拉伯文 shaping，正说明 PIL 路线在复杂文字上要打补丁。替代：生成 ASS/SRT，用 `subtitles`（SRT/ASS）或 `ass`（纯 ASS、支持 `shaping=complex`）烧录；本机 libass + HarfBuzz 已具备。
3. **没有响度归一化**。MPT 只有 `MultiplyVolume` 与 BGM fade；替代：两遍 `loudnorm`（先测 `input_*`，再带 `measured_*` 应用），目标按平台取 -14 LUFS / TP -1 dBTP（具体目标需按平台文档再确认，见缺口）。
4. **Python 里做 9:16 cover/contain**。替代：`scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920`（cover）或 `scale=...:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2`（contain）。
5. **第三方 Upload-Post 发布**。MPT 的 YouTube 发布不是官方 Data API 直连，而是 SaaS 转发；对“verified playbook”不可接受。替代：官方 YouTube Data API `videos.insert` 的 resumable upload（另行侦察，本域不展开）。
6. **provider 爆炸**：13+ 素材源、12+ TTS 后端、动态导入与付费确认参数。维护与验证成本极高；我们只保留官方、许可清晰、可离线验证的少量后端。
7. **运行时全局编码器黑名单**（`_runtime_disabled_video_codecs`）。这是进程级可变状态，难测试；替代：启动时探测一次，写入配置/能力表，后续纯函数决策。

---

## 六、缺口与未解项

1. **未安装/运行 MoneyPrinterTurbo**：所有 MPT 行为结论来自源码与官方 README（`documented`），没有端到端成片、耗时、失败率、画质对比数据。
2. **`imageio-ffmpeg==0.6.0` 内置 FFmpeg 的具体版本/构建未知**：未下载 wheel 检查；其是否含 libass/fontconfig、是否支持 `loudnorm` 均未验证。MPT 在系统 PATH 有 ffmpeg 时会优先用系统二进制，因此其真实能力取决于部署机。
3. **Upload-Post 行为未验证**：无凭据，且契约禁止真实发布；只能确认代码调用与字段，不能确认平台侧结果。
4. **GES/ges-launch 未实测**：本机未安装（`gst-editing-services` 仅在 Arch extra 可见），GES 的 timeline/transition 能力仅为文档级；未做 GStreamer vs FFmpeg 的性能对比。
5. **concat demuxer 的异构片段行为未实测**：文档明确要求同 codec/timebase；MPT 通过“每段先重编码”规避，我们若要走 `-c copy` 需自行保证规格一致（本域未做混合素材实验）。
6. **平台响度目标未在本域确认**：YouTube 等平台的归一化目标值需查各自官方文档；本报告只确认 `loudnorm` 的 EBU R128 能力与实测输出。
7. **MPT 的 `visual` 质量细节未逐项核对**：如 `preset/crf` 未显式设置（依赖 MoviePy 默认），未测量其码率/画质；对“是否值得借鉴其编码参数”只能给方向性判断。
8. **FFmpeg 文档锚点按 2026-12-09 抓取**：`ffmpeg-filters.html` 章节号（11.250 等）随版本可能变化；引用以 anchor（`#subtitles-1` 等）为准。
