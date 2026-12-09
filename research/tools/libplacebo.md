libplacebo（GPU 渲染库 / FFmpeg vf_libplacebo）— TOOL 评估

结论先行：adjacent-tool 层面的唯一事实是——libplacebo 没有独立批处理 CLI，其全部可编程面就是已在 FFmpeg n9.0.2 基线内核里的 `-vf libplacebo`。因此"相对基线的独有工具位" = 无；独有能力只存在于"FFmpeg 原生非 libplacebo 滤镜"的对照面。trndsttr verdict: optional（保留为画质/显示主控路径，禁止进入 ground-truth 度量路径）。

1) 精确调用与产物
- 文档化版本：libplacebo 最新 tag `v7.387.0`（committed 2026-10-25，GitLab API 读取）；FFmpeg n9.0.2 的 configure 硬约束为 `libplacebo >= 7.351.0`（见第 7 节 verbatim）。
- 唯一 CLI 形态（输出为普通视频/帧序列，无自有产物格式）：
  ffmpeg -hide_banner -i in.mp4 -vf "libplacebo=w=1920:h=1080:upscaler=ewa_lanczos:downscaler=ewa_lanczos:deband=true:deband_iterations=2:tonemapping=bt.2390:peak_detect=false:dithering=blue,format=yuv420p" -c:v libx264 -crf 18 out.mp4
- 输入任意 AVPacket/AVFrame 视频流；输出为经 GPU 渲染的 AVFrame，可继续接 `format`/编码器。无 stdin/stdout 子命令、无 JSON 报告、无 batch 模式。
- 上游另含 `demos/plplay.c`（GUI 演示播放器，README 官方称 "included plplay demo program"），不是批处理 CLI。

2) 相对 FFmpeg 基线的独有能力（具体，非"支持某编码器"）
- 单次 GPU pass 同时完成：色彩空间/传递函数转换、tone mapping、deband、蓝噪声 dither、film grain 合成、DV RPU 应用；n9.0.2 源码确认 `apply_dolbyvision`（默认 1）、`apply_filmgrain`（默认 1）为过滤器选项。
- tone mapping 算法集含 `st2094-40` / `st2094-10` / `bt.2390` / `bt.2446a` / `spline` / `mobius` / `hable` / `reinhard` / `gamma` / `linear`（n9.0.2 `vf_libplacebo.c` 的 AVOption 常量逐条存在）；FFmpeg 原生 `tonemap` 滤镜无 ST2094-40 动态元数据曲线。
- 缩放核含 `ewa_lanczos`（Jinc/EWA，文档称 "Slow but very high quality"）、`polar` 类核、`antiringing`、`sigmoid`；FFmpeg 原生 `scale`/`zscale` 无 EWA/Jinc。
- 色彩管理：ICC profile、BT.1886 模拟、黑点补偿、`.cube` 3DLUT（`lut`/`lut_type`），以及 `custom_shader_path` 加载 mpv `.hook` GLSL（RAVU/FSRCNNX/Anime4K 生态）。原生滤镜链无等价物。
- 帧率/混帧：`fps` + `frame_mixer=oversample|mitchell_clamp`，可做单一 filter 内的平滑补帧；与 `minterpolate`（CPU 运动估计）语义不同。
- CPU 回退路径被官方文档示例明确支持：`-init_hw_device vulkan:llvmpipe`（Mesa 软件 Vulkan），意味着无 GPU 也可跑，只是慢。

3) 许可证与维护
- LGPL-2.1-or-later（仓库根 `LICENSE` 为 GNU LGPL v2.1 全文；README "### License" 明写 "LGPLv2.1 (or later)"）。
- 源码/主页：https://code.videolan.org/videolan/libplacebo ，默认分支 `master`，GitLab API `last_activity_at` = 2026-12-09T16:07:49Z（当日活跃）。作者 Niklas Haas（mpv vo_gpu 核心作者）。
- 无独立发行二进制/包管理器入口需求：本机 FFmpeg 已 `--enable-libplacebo` 编译，见第 5 节 observation。

4) trndsttr 结构适配判定：optional
- 硬测试："是否按原样服务我们？" 作为独立工具：否——它是库，无 CLI、无批处理契约，且基线 FFmpeg 已内含，adopt 无对象。
- 不构成红旗的方面：参数是声明式 filter 选项，不需要客户端补丁；不反客为主、不接管 SSoT。
- 构成红旗/降级的方面：默认 `peak_detect=1` 使输出随帧内容自适应，官方文档明写"if exactly reproducible frame-perfect results are needed, it's recommended to turn this feature off"——直接与 ground-truth 复现冲突；GPU 浮点/驱动差异 + libplacebo ABI 版本漂移（v7.349→v7.351→v7.387 约 19 个月 3 次）会让同命令跨机器/跨升级产出不同像素。
- 因此：允许作为"人眼画质"支路（HDR→SDR 主控、低码率去色带、DV 内容播放式转换），必须显式 `peak_detect=false` 并固定版本；不得作为 vmaf/psnr/尺寸/时长等度量或比对基准的生成端。无独立安装、无补丁，故不 reject。

5) 低成本经验探针（本次未执行，仅给出；本 lane 只允许 `-h` 只读探针）
  ffmpeg -hide_banner -y \
    -f lavfi -i "testsrc2=s=320x240:r=2,format=yuv420p10le" -frames:v 2 \
    -init_hw_device vulkan:llvmpipe \
    -vf "libplacebo=deband=true:deband_iterations=2:peak_detect=false:dithering=blue,format=yuv420p" \
    -f framemd5 /fast/scratch/trndsttr-media/probes/pl-a.md5
  断言：(a) 退出码 0 且 framemd5 有 2 条帧记录；(b) 连跑两次 md5 完全一致（验证 `peak_detect=false` 的可复现性）；(c) 与同命令去掉 libplacebo 的对照组 md5 不同（证明滤镜实际生效，而非透传）。
  已执行的唯一本地只读探针（environment_observed）：`ffmpeg -hide_banner -h filter=libplacebo | head -n 5` 输出首行 "Filter libplacebo / Apply various GPU filters from libplacebo"，且 `ffmpeg -version` 配置含 `--enable-libplacebo` → 该 filter 已编译进本机 n9.0.2。这只能证明编译期存在，不能证明 Vulkan 运行时可用。

6) 一手 URL（本会话已访问）
- https://ffmpeg.org/ffmpeg-filters.html#libplacebo （§11.148 "libplacebo — Flexible GPU-accelerated processing filter based on libplacebo"；§11.148.1.6 Peak detection 有可复现性原话；§11.148.3 Examples 给出 llvmpipe CPU 与 `-export_side_data +film_grain` 示例）。注意该页是 master 文档（含 n9.0.2 没有的 §11.149 `libplacebo_scene`），故选项断言已回查 n9.0.2 源码 `libavfilter/vf_libplacebo.c` 与 `configure`。
- https://code.videolan.org/videolan/libplacebo （README 顶部能力清单：polar/Jinc 缩放、动态 HDR tone mapping、Dolby Vision Profile 5、ICC/3DLUT、custom shader、AV1/H.274 film grain 合成、deband、gamma-correct dithering；"### License" 段落）。

7) 缺口/风险/矛盾
- 依赖面：FFmpeg n9.0.2 `configure` 第 4212 行 `libplacebo_filter_deps="libplacebo vulkan"`，第 7425 行 `require_pkg_config libplacebo "libplacebo >= 7.351.0" libplacebo/vulkan.h pl_vulkan_create`。即 filter 是 Vulkan-only 后端；libplacebo 库本身支持 OpenGL/Metal/D3D11，但 FFmpeg 过滤器文档与源码只走 Vulkan，这是能力面收窄的官方事实。
- 未观测：本机 libplacebo 实际版本、Vulkan ICD 是否可用、llvmpipe 是否存在（`vulkaninfo` 等未跑，超出本 lane 只读探针授权）→ 运行时可用性标记 unavailable/unknown，不等于"不能工作"。
- 副作用：`shader_cache` 目录"not cleaned up automatically"，路径必须落 scratch，否则污染仓库；默认会写缓存。
- 非确定性：`peak_detect` 默认开 + GPU 驱动浮点差异 → 同参数跨卡不等价；`dither_temporal` 也是时域噪声，默认关。
- 版本漂移：本机 Arch 滚动升级可能把 libplacebo 抬到 7.4xx，渲染结果随之上浮，历史输出不可重放。建议若采用，在流水线记录 `ffmpeg -version` + libplacebo 版本，并把 libplacebo 支路的产物标注为非基准。
- 文档矛盾：ffmpeg.org 文档镜像为 master（含 `libplacebo_scene`），直接用其选项名对新版本安全、对 n9.0.2 需回查源码；本报告已回查。
- 集成风险：无 CLI 意味着无法单独版本化/单独升级；它随 FFmpeg 与系统包联动，属于"基线内置能力"而非可插拔工具。
