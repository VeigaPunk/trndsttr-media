## 领域 2：编码/转码/封装备选工具 — 精确生态位侦察

**一句话结论**：本机上唯一"FFmpeg 真正缺、且我们流水线用得上"的两处是 **MKVToolNix 的原地改头（mkvpropedit）** 与 **ab-av1 的 VMAF 目标 CRF 搜索**；**Shaka/Bento4/GPAC 的生态位是 DRM/OTT 封装**（YouTube 上传链路用不到，且 FFmpeg 的 PSSH/DRM/cbcs 确实为零）；**x264/x265/SVT/NVENC/VAAPI/QSV 的独立 CLI 全部被 FFmpeg 参数透传覆盖**，没有引入价值。

### 主表

| 工具 / CLI | 精确可观测生态位 | FFmpeg 覆盖? | 官方 URL | tier | 建议 |
|---|---|---|---|---|---|
| **FFmpeg n9.0.2**（基线） | 转码/滤镜/封装全家桶；`dash`/`hls`/`segment` 封装器、`movflags cmaf`、mp4 CENC | 基线自身 | https://ffmpeg.org/ffmpeg-formats.html | environment-observed | **必须** |
| **VapourSynth `vspipe`** R80 | 逐帧 Python 脚本化滤镜（帧精确随机访问、mvtools/descale 等插件生态）；`-c y4m/mkv` 单管道输出**全部** video+audio output；`--info/--graph/--filter-time/--timecodes/--json` 内省 | **部分**：FFmpeg 有 `-filter_complex`，但无等价的帧级脚本+插件生态；`-c mkv` 多输出单管道 FFmpeg 无法原生生成 | https://www.vapoursynth.com/doc/output.html#vspipe | environment-observed | **可选**（仅重滤镜工序） |
| **NVENC 经 FFmpeg** | `h264/hevc/av1_nvenc`；P1–P7、tune hq/ll、multipass、spatial/temporal AQ、rc-lookahead、b_ref_mode | **完全覆盖**（本流水线所需） | https://docs.nvidia.com/video-technologies/video-codec-sdk/13.0/nvenc-application-note/index.html | empirically-tested | **采用**（走 ffmpeg） |
| **NVIDIA Video Codec SDK 独立 sample** | 无官方独立 CLI；samples 用于 SDK 新 knobs、**Split Frame Encoding**（多 NVENC 聚合，SDK 12.0/Ada 起 HEVC+AV1） | 覆盖（这些特性我们不用） | https://developer.nvidia.com/video-codec-sdk | documented | **排除** |
| **VAAPI（libva + Mesa/AMD）** | 无独立编码 CLI，只有 ffmpeg `*_vaapi`；`vainfo` 仅枚举 profile/entrypoint | **完全覆盖**（编码路径）；无 CRF，仅 CQP，无 2-pass/lookahead | https://trac.ffmpeg.org/wiki/Hardware/VAAPI | empirically-tested | **可选 fallback**（AMD iGPU 的 h264/hevc） |
| **QSV / Intel VPL** | ffmpeg `*_qsv`；独立栈是 oneVPL（`libvpl` API+examples，工具已拆到 `libvpl-tools`） | 覆盖（若有 Intel GPU） | https://github.com/intel/libvpl | **unavailable**（本机无 Intel GPU） | **排除** |
| **Shaka Packager 3.9.3** | **只封装不转码**；DASH/HLS；CENC `cenc/cbc1/cens/cbcs` + SAMPLE-AES；Widevine/PlayReady/FairPlay/Marlin/CommonSystem；CPIX；密钥轮换；LL-DASH；I-frame playlist | **不覆盖**：ffmpeg 仅 `cenc-aes-ctr`，无 PSSH/DRM 信令、无 cbcs/cens、HLS 仅 AES-128 | https://shaka-project.github.io/shaka-packager/html/documentation.html | documented | **排除**（除 OTT/DRM 需求） |
| **Bento4 1.6.0.641** | `mp4dump` 盒级树、`mp4info`；`mp4fragment`；`mp4dash`/`mp42hls` 双出 + `--hls-iframes-playlist-name` + Widevine/PlayReady/FairPlay 信令 | **部分**：ffprobe 无盒树；fMP4 有 `movflags frag_keyframe`；**无 PSSH/I-frame 变体生成** | https://www.bento4.com/documentation/ | documented | **可选（仅诊断）**；GPL/商业双许可警示 |
| **MKVToolNix 102**（mkvmerge/mkvextract/mkvpropedit） | `mkvpropedit` **原地改头不重封装**；`mkvmerge --split parts/parts-frames/chapters`、`--append-mode track`、`--default-duration`、`--identification-format`(JSON)；`mkvextract` 轨道/时间戳 v2/cues/附件/章节 | **不覆盖**：FFmpeg 必整文件重封装；`segment` 只能按时间/帧号重写；ffprobe 只读章节 | https://mkvtoolnix.download/doc/mkvpropedit.html | documented | **采用**（性价比最高） |
| **GPAC / MP4Box 26.07** | `-dash` + `-dash-ctx` 续跑、`-out live.m3u8:dual:cmaf`、`-crypt` CENC、`-add/-rem/-info`、HEIF | **部分**：ffmpeg 有 `movflags cmaf`、dash 带 `-hls_playlist`；无 `-dash-ctx`/多 Period/DRM | https://wiki.gpac.io/MP4Box/MP4Box/ | documented | **可选** |
| **x264 CLI 0.165.3222** | `--zones`/`--qpfile`/`--stitchable`/`--avcintra-class`/`--nal-hrd`/`--filler`、raw ES 输出 | **基本覆盖**：`libx264` + `-x264-params` 透传；`-f h264` 可出 ES | https://www.videolan.org/developers/x264.html | environment-observed | **排除**（避免双套参数约定） |
| **x265 CLI 4.3** | 同上 + 8/10/12-bit 构建、raw HEVC 输出 | **基本覆盖**：`libx265` + `-x265-params` | https://x265.readthedocs.io/en/master/cli.html | environment-observed | **排除** |
| **SVT-AV1 `SvtAv1EncApp` 4.2.0** | 全参数（`--tune 0-5`、`--fast-decode`、`--film-grain`、variance-boost、`--progress`）、y4m stdin、IVF/OBU | **覆盖**：`libsvtav1` 仅 5 个显式选项，但 `-svtav1-params` 透传全部键 | https://gitlab.com/AOMediaCodec/SVT-AV1/-/blob/master/Docs/Parameters.md | environment-observed | **排除** |
| **ab-av1 0.12.0** | VMAF 目标下 `crf-search`/`auto-encode`：抽样编码→插值二分找 crf、预测全片体积/耗时、`--verify` 解码校验 | **不覆盖**：ffmpeg 只有 `libvmaf` 打分，无搜索闭环 | https://github.com/alexheretic/ab-av1 | documented | **可选**（MIT，最贴合"质量目标"流程） |
| **libvmaf（`vmaf` CLI + ffmpeg filter）** | filter 已内建；CLI 支持多模型、`--feature psnr/ssim/cambi`、json/csv/sub、`--gpumask` | **完全覆盖**（filter 实测 VMAF 分数正常输出） | https://github.com/Netflix/vmaf/blob/master/libvmaf/tools/README.md | empirically-tested | **仅用 filter** |

### 本地探针证据（environment-observed / empirically-tested）

- **存在**：`/usr/bin/vspipe`、`x264`、`x265`、`SvtAv1EncApp`、`vmaf`、`ffmpeg`、`ffprobe`、`nvidia-smi`。
- **缺失**：`packager`、`mp4dump`、`mp4info`、`mp4fragment`、`mp4dash`、`mkvmerge`、`mkvextract`、`mkvpropedit`、`MP4Box`、`ab-av1`、`vainfo`（均未安装；按只读契约**未安装任何东西**）。
- **版本**：FFmpeg `n9.0.2`（含 `--enable-libvmaf` 等）；VapourSynth Core `R80`；x264 `0.165.3222`；x265 `4.3`（8/10/12bit）；SVT-AV1 `v4.2.0 (debug)`；libvmaf `3.2.0`。上游对照：SVT-AV1 `4.3.0`（2026-11-02）、libvmaf `3.2.1`、Shaka `3.9.3`、GPAC `26.07`/`26.08-DEV`、ab-av1 `0.12.0`、MKVToolNix `102.0`。
- **GPU**：`nvidia-smi -L` → RTX 5070（driver `615.78.08`，compute `12.0`，Blackwell）；`/dev/dri/renderD128` = nvidia，`renderD129` = amdgpu（Radeon 610M，`1002:13C0`）。
- **NVENC 实测**：`h264_nvenc`/`hevc_nvenc`/`av1_nvenc` 各编 5 帧到 `-f null -`，**exit 0**。`h264_nvenc` 支持 `nv16/p210le/p212le`（4:2:2）与 `yuv444p`——`yuv422p` 输入会自动选 `nv16`（未失败），与 NVIDIA Blackwell 表里"H.264 4:2:2/10-bit 新增支持"一致。
- **NVENC 并发**：官方文档明确非 Qualified 的 GeForce 全系统**最多 8 个并发编码会话**（NVENC App Note §3）——批量渲染要按此限流。
- **VAAPI 实测**：`renderD129` 上 `h264_vaapi`、`hevc_vaapi` 均 **exit 0**；`av1_vaapi` **exit 218**（`No usable encoding entrypoint for VAProfileAV1Profile0`）；`renderD128`（nvidia）全部无编码 entrypoint。即 AMD iGPU 可用 H.264/HEVC 编码，AV1 编码不可用。
- **QSV 实测**：`-init_hw_device qsv=hw` 直接 `Device creation failed: -542398533` → 本机无 Intel GPU，无法验证。
- **FFmpeg 打分实测**：`[0:v][1:v]libvmaf` 两路 lavfi 输出 `VMAF score: 100.000000`（默认模型 `vmaf_v0.6.1` 可用）。
- **FFmpeg 封装器缺口（本机 n9.0.2 帮助文本 grep 计数）**：`mp4`/`dash`/`hls` 三个 muxer 中 **pssh=0、widevine=0、playready=0、iframe_playlist=0**；mp4 仅 `-encryption_scheme none|cenc-aes-ctr`；HLS 仅 `-hls_enc`（AES-128）。`hls_flags iframes_only` 只是"给全 I 帧流打 EXT-X-I-FRAMES-ONLY 标签"，**不能从普通 GOP 生成 I-frame-only 变体**。`mp4` 有 `movflags cmaf|dash`，`dash` 有 `-hls_playlist 1`。
- **MKVToolNix 差异**：`mkvpropedit` 标题即 "Modify properties of existing Matroska files **without a complete remux**"；`mkvmerge` 有 `--split parts:`/`parts-frames:`/`chapters:`、`--append-mode`、`--default-duration`、`--identification-format`；`mkvextract` 支持 tracks/tags/attachments/chapters/cues/timestamps_v2。FFmpeg `segment` muxer 只有 `-segment_time(s)/-segment_frames`，且必然重写数据。
- **发行版渠道**：Arch `extra` 有 `gpac 1:26.07.0-2`（LGPL-2.1-only）、`mkvtoolnix-cli 102.0-1`（GPL-2.0-only）、`vapoursynth 80-1`；AUR 有 `bento4 1.6.0.641-1`、`ab-av1 0.12.0-1`、`shaka-packager-bin 3.9.3-1`。Bento4 为 GPL/商业**双许可**（mp4dash/mp42hls 落在 GPL 侧），公开仓库集成需注意。

### 推荐（include / exclude）

**Include（按优先级）**
1. **FFmpeg + FFprobe（n9 基线）**：唯一编码/封装主路径；NVENC 已验证三编码器可用。
2. **`mkvtoolnix-cli`**：唯一能"不重封装改头"的工具（语言/默认轨/标题/标签/章节/附件），且 `mkvmerge` 的分段/追加/时间戳语义比 FFmpeg `segment` 精确；GPL-2.0、Arch 官方源，成本最低。
3. **`ab-av1`（可选）**：把"目标 VMAF → 自动 CRF"变成一条命令，MIT、静态二进制、只依赖 ffmpeg 的 libsvtav1+libvmaf（本机均具备）。若仓库走"质量目标"而非"码率目标"，这是唯一有真实增量的封装层。
4. **`vspipe`（可选，条件触发）**：仅当需要逐帧脚本、插件级降噪/IVTC/descale 或"多输出单管道"时；否则 `-vf` 足够。

**Exclude**
1. **x264/x265/SVT-AV1 独立 CLI**：FFmpeg 的 `-x264-params`/`-x265-params`/`-svtav1-params` 是全量透传，独立 CLI 只增加第二套参数约定与版本漂移。
2. **NVENC SDK samples / 独立 NVENC 工具**：无官方 CLI；本流水线不需要 split-frame 聚合。
3. **QSV**：本机无 Intel GPU，`qsv` 设备创建即失败。
4. **VAAPI AV1**：iGPU 无 AV1 编码 entrypoint（实测 218）；H.264/HEVC VAAPI 仅作 NVENC 不可用时的 fallback，注意无 CRF、无 2-pass/lookahead。
5. **Shaka Packager / Bento4 / GPAC 的打包能力**：YouTube 上传链路不需要 DASH/HLS/DRM；FFmpeg 的 `dash`+`-hls_playlist`+`movflags cmaf` 已覆盖基础自托管场景。GPAC 仅在需要 CMAF/HLS 双出、`-dash-ctx` 续跑、盒级编辑时考虑；Bento4 仅作诊断（盒树/I-frame playlist），且许可需评估。

### 缺口 / 未解项

1. **打包类工具全部未实测**：`packager`/`MP4Box`/`mp4dump`/`mp4fragment`/`mp4dash`/`mkvmerge`/`mkvpropedit`/`ab-av1` 本机未安装，只读契约禁止安装，表中相关行为均为 **documented**，不是 empirically-tested。
2. **Shaka 的 CMAF**：官方文档与 README 均未出现 "CMAF" 字样（只有 DASH/HLS + CENC + SAMPLE-AES），**CMAF 合规输出未获文档证实**（unavailable）；CMAF 目前能确认的是 FFmpeg `movflags cmaf` 与 GPAC `-out ...:dual:cmaf`。
3. **FFmpeg CENC 未端到端验证**：`cenc-aes-ctr` 需写文件并解密回放，只读契约下未测；cbcs/cens、密钥轮换、PSSH 生成在 FFmpeg 侧**确认不存在**（帮助文本 grep=0 + 官方 muxer 选项表）。
4. **QSV 无法验证**：无 Intel GPU；oneVPL/`libvpl-tools` 未构建，"独立 QSV 栈是否覆盖 ffmpeg 未暴露的 knob" 只能标 documented。
5. **VAAPI 只验证了本机 AMD 610M**：其它 AMD 代际的 AV1/4:2:2 编码能力未测；`vainfo` 缺失（libva-utils 未装），profile 枚举未做。
6. **版本漂移**：本地 SVT-AV1 4.2.0(debug) vs 上游 4.3.0；libvmaf 3.2.0 vs 3.2.1；x265 4.3 的上游 tag 未核对。
7. **`mkvmerge -J` 别名未逐字确认**：文档只明确 `--identification-format`（JSON 输出），`-J` 为社区常用别名，标 **inference**。
8. **无质量/速度基准**：本侦察只回答"生态位与覆盖"，未做同码率 VMAF/速度对比；若要选 NVENC vs libx264/SVT 的默认路径，需要一次受控的码率-VMAF 曲线实测（不在本 ticket 范围）。

**说明**：按要求全程只读——未安装/升级任何软件包，未写任何输出文件（临时 HTML 仅落在 `/fast/scratch/mediarecon`，已清理），未做任何外发或凭据操作。
