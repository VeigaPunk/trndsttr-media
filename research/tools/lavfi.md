# lavfi（FFmpeg 虚拟输入设备 / libavfilter）— TOOL 评估
2026-12-09。宿主：ffmpeg 包 `2:9.0.2-2`，`n9.0.2`，libavfilter 12.1.102（environment_observed）。

## 1. 对象与精确调用面
lavfi 不是独立软件，而是 FFmpeg 自带的虚拟输入设备 + libavfilter 过滤框架 [documented]。官方定义：“Libavfilter input virtual device… reads data from the open output pads of a libavfilter filtergraph”；图由 `graph` 选项给出，开放输出 pad 以 `outN` 标注（ffmpeg-devices §3.11）。独立 `lavfi` 可执行文件 [unavailable]——上游不存在，唯一入口是 `-f lavfi`。

调用形态（二选一）：
`ffmpeg -hide_banner -f lavfi -i "testsrc2=s=1280x720:r=30:d=5" -c:v libx264 ...`
`ffmpeg -filter_complex "testsrc2=s=1280x720:r=30:d=5,hflip[a];sine=f=1000:d=5[b]" -map "[a]" -map "[b]" ...`
输出就是普通视频/音频流，交给既有 encoder/muxer；宿主 `ffmpeg -devices` 显示 `D lavfi Libavfilter virtual input device`，只支持解复用/输入，不能写出 [environment_observed]。

## 2. 相对 FFmpeg baseline 的独特能力
无。它与 baseline 是同一二进制、同一 libavfilter，不新增编解码器、协议、schema、版本面或依赖。相对 shell，它确有“零素材、确定性合成 A/V”的用途：testsrc2 支持比 testsrc 更多像素格式，官方称可免 `format` 转换；`alpha` 0–255；宿主 `-filters` 共 564 条注册项，含 testsrc2/sine/smptebars/color [documented + environment_observed]。但这属于 FFmpeg 内建能力，不构成采纳外部工具的理由。

唯一“超出 CLI”的形态是进程内链接 libavfilter C API（OBS/mpv 式），需自建编译与 ABI 耦合，违背 CLI-first 契约，本 lane 不采纳。

## 3. 许可与维护
FFmpeg 核心 LGPL-2.1+；启用可选 GPL 部分时整体 GPL-2+。宿主配置含 `--enable-gpl` [environment_observed]，本地使用不触发分发义务；若分发该二进制，按 GPL 处理。维护源：https://git.ffmpeg.org/ffmpeg 。官方最新稳定为 9.0.3 “Lei”（2026-11-28，libavfilter 12.1.103），宿主 9.0.2 落后一个点版本；官方声明点版本只修 bug、不加特性。

## 4. 低成本探针（本卡仅允许 help 探针，编码探针未执行）
已执行 `ffmpeg -hide_banner -h filter=testsrc2`，exit 0，得到 size/rate/duration/sar/alpha；另读取 `-version`、`-devices`、`-filters` 的只读枚举（秒级，未编码、未写媒体文件）[environment_observed]。

若集成方要 fixture，可运行：
`ffmpeg -hide_banner -f lavfi -i "testsrc2=s=320x240:r=25:d=2" -c:v ffv1 -y /fast/scratch/trndsttr-media/probes/lavfi-320x240.mkv`
`ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=codec_name,width,height,r_frame_rate,nb_read_frames -of default=nw=1 /fast/scratch/trndsttr-media/probes/lavfi-320x240.mkv`
期望断言：`codec_name=ffv1`、320、240、`25/1`、`nb_read_frames=50`。

## 5. 风险与未知
- duration 默认负值/0 表示无限生成（testsrc2 help 默认 -0.000001；sine 默认 0），必须显式 `d=` 或 `-t` [environment_observed]。
- 图字符串含 `[];,`，shell 需整体加引号，官方有专门转义规则 [documented]。
- 大版本（8.x→9.x）行为可能漂移；CI 应锁 9.0.x，用 ffprobe/`framemd5` 断言帧数与像素，不要比较容器哈希。
- 未做真实编码验证；目标 CI 镜像是否启用 `-f lavfi` 未核（本机已启用）。

## 6. 主要来源（本会话读取）
1. https://ffmpeg.org/ffmpeg-devices.html#lavfi — §3.11 “lavfi”：虚拟输入设备、graph 选项、outN 标注与 ffplay 示例。
2. https://ffmpeg.org/ffmpeg-filters.html#allrgb_002c-allyuv_002c-color_002c-colorchart_002c-colorspectrum_002c-haldclutsrc_002c-nullsrc_002c-pal75bars_002c-pal100bars_002c-rgbtestsrc_002c-smptebars_002c-smptehdbars_002c-testsrc_002c-testsrc2_002c-yuvtestsrc — §18.13：testsrc2 多像素格式与 alpha；同页 §4/§4.1 filtergraph 语法。
辅助核对：https://ffmpeg.org/download.html（9.0.3 日期/库版本）、https://ffmpeg.org/legal.html（LGPL/GPL 条款）。

## 7. trndsttr 结论
**reject**：拒绝的是“作为独立工具采纳”这一动作，不是禁用。它是 baseline 自身的组成部分：没有外部面需要适配，没有客户端补丁，也没有独立利基，硬测试通过但空转；不存在应纳入依赖清单的对象。建议仅在测试/fixture 场景直接使用 baseline 的 `-f lavfi`（可选、零新增依赖），不建立 adopt 记录。
