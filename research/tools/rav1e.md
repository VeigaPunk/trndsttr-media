# rav1e 侦察报告（2026-12-09）

## 结论
**trndsttr verdict: `optional`**。唯一可观察 niche：独立 CLI 的 AV1 film grain synthesis（`--film-grain-table` 的 aomenc/svt-av1 表格式，以及 `--photon-noise` 0-64）。FFmpeg n9.0.2 的 `librav1e` 包装无法触发这两项：`rav1e_config_parse` 的键表无 photon/grain，包装仅解析该 C API。但 FFmpeg 已链接同一 `librav1e.so.0.8`，独立 CLI 其余能力重复，且 I/O 仅 Y4M→IVF。结构适配干净（本地、BSD-2、stdin、无认证/网络、无需客户端补丁），但 niche 不承重，故仅显式 grain 作业使用。

## 1. 精确调用与产物
```sh
ffmpeg -v error -i input.mp4 -map 0:v:0 -pix_fmt yuv420p -f yuv4mpegpipe - \
| rav1e - --speed 6 --quantizer 100 --tiles 4 -o output.ivf
```
- 输入：stdin 的 Y4M 4:2:0 8-bit；`-` 在 `src/bin/common.rs` 映射到 `io::stdin()`。
- 输出：AV1 OBU 封装为 IVF（无音轨/容器元数据），需 remux：`ffmpeg -i output.ivf -i input.mp4 -map 0:v -map 1:a -c copy out.mp4`。
- grain 变体：`rav1e - --film-grain-table grain.tbl --quantizer 90 -o out.ivf`（与 `--photon-noise` 互斥）。
- 当前稳定版：v0.8.1（2025-06-16）；本机 `rav1e 0.8.1-3`，`rav1e --version` 报 `0.8.1 (UNKNOWN) (release)`。

## 2. 独特能力边界
environment_observed：`ffmpeg -h encoder=librav1e` 仅有 `-qp -speed -tiles -tile-rows -tile-columns -rav1e-params`；`ldd /usr/bin/ffmpeg` 显示 `librav1e.so.0.8`。FFmpeg `librav1e.c` 经 `rav1e_config_parse` 支持 `tune`、`still_picture`、`low_latency`、`switch_frame_interval`、`level`、`no_scene_detection`、`rdo_lookahead_frames`，并实现 `AV_CODEC_FLAG_PASS1/PASS2` 两遍统计；故 two-pass、still-picture、low-latency、level 已被覆盖。CLI 独有：film-grain-table、photon-noise、scd-speed（C API 仅布尔 no_scene_detection）、metrics/psnr/重建 Y4M 诊断。仅前两项是包装不可达的真实差异（未知 rav1e-params 键仅告警并忽略）。FFmpeg `libaom-av1` 已有 `-denoise-noise-level`，故 grain synthesis 整体并非基线外能力；显式预计算表/固定 photon noise 才是 rav1e 独有。SVT-AV1 的 film-grain 参数未在本次验证，不作断言。

## 3. 许可证与维护
**BSD-2-Clause**（`LICENSE`，crates.io 元数据一致），另有 `PATENTS`（AOM 专利许可）。源码 <https://github.com/xiph/rav1e>；稳定 v0.8.1 发布于 2025-06-16，master 到 2026-08-31 仍有提交，但 releases 页最后 weekly 为 `p20250902`，master `Cargo.toml` 仍写 0.8.0：代码活、发版慢，非弃维护。

## 4. 判定理由（trndsttr）
原生 CLI 无需改 vendor，硬测试通过；但编码核心已由 FFmpeg 内嵌，独立二进制强制额外 Y4M→IVF 管道，唯一增益是窄需求。默认 `ffmpeg -c:v librav1e`；仅在明确要求 grain 表或 photon noise 时使用 rav1e，并 remux。

## 5. 低代价探针（未运行）
分配仅允许只读 help 探针，以下**未执行**：
```sh
cd /fast/scratch/trndsttr-media/probes
ffmpeg -v error -f lavfi -i testsrc2=size=160x90:rate=10 -frames:v 8 -pix_fmt yuv420p tiny.y4m
rav1e tiny.y4m --speed 10 --quantizer 100 -o tiny.ivf
ffprobe -v error -count_frames -select_streams v:0 \
  -show_entries stream=codec_name,width,height,nb_read_frames -of default=nw=1 tiny.ivf
```
断言：rav1e 退出码 0；ffprobe 输出 `codec_name=av1`、`width=160`、`height=90`、`nb_read_frames=8`。

## 6. 主要来源（本会话已读）
1. <https://github.com/xiph/rav1e> — README `Features`/`Usage`：Y4M 输入、monochrome 不支持、still picture、8/10/12-bit、4:2:0/4:2:2/4:4:4；本机 `rav1e --help`（0.8.1）原文给出 grain/photon/scd 选项。
2. <https://raw.githubusercontent.com/FFmpeg/FFmpeg/master/libavcodec/librav1e.c> — `librav1e` 选项、`get_stats`/`set_stats`（PASS1/2）、`rav1e_config_parse`、像素格式与能力。
辅助：<https://github.com/xiph/rav1e/releases/tag/v0.8.1>、<https://raw.githubusercontent.com/xiph/rav1e/master/LICENSE>、<https://raw.githubusercontent.com/xiph/rav1e/master/src/capi.rs>（键表无 grain/photon）。

## 7. 缺口与风险
- **未做实际编码**：grain 表解析/与 aomenc/svt-av1 的兼容性、photon noise 输出均为 documented，未 empirically_tested。
- `librav1e.c` 取自 FFmpeg master；n9.0.2 的包装选项与 master 一致（help 观测），但“n9.0.2 打包版支持两遍”属源码推断，未本机执行验证。
- 版本信息互相矛盾：releases 停在 p20250902、master Cargo.toml 为 0.8.0、crates.io 稳定 0.8.1；引用以 v0.8.1 为准并标注滞后。
- 性能未比较；README 仅称“libaom 太慢时适用”，不能据此宣称优于 SVT-AV1。grain 表通常需先用 aomenc/SVT-AV1 生成，增加旁路依赖。
- 独立 CLI 输出仅 IVF；音轨/字幕/元数据需 FFmpeg remux。monochrome 与非 Y4M 输入不支持，管道多一次未压缩视频拷贝。
