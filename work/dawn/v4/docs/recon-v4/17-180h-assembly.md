# 17 — 180h 成品组装：15×12h Ages / Vimeo 8 段 / 循环与分段 / 章节元数据

Lane `Recon180hAssembly` · 2026-12-18 · recon only：未编辑 repo/out/work，0 付费调用，0 上传，0 安装；仅 free dry/probe 与本地 ffmpeg/media CLI 实测。临时目录 `/fast/scratch/dawn-v4/tmp/Recon180hAssembly/`（58 MB）。证据标签：**MEASURED**（本 lane 实测）· **SOURCE**（文件/官方文档）· **INFERENCE**（推算）。仓库与文档中未找到 “MPC” 缩写定义，以下按 **segmented MP4/MPEG-TS + stream-copy looping** 理解并实测。

## 0. 结论（先看）

- **180h 叙事正片 = BLUEPRINT，0/180 集已渲染。** 目前只有 104.2 s v3 trailer（1080p30，14.7 Mbps，191,812,834 B，MEASURED）及 stills/audio；r23 测得单 session 最多生成 ≤1% 原始素材、wave-1 仅 35.3 s（SOURCE）。本 session 不可能产出叙事正片，也无任何 Age 母版（MEASURED）。
- **180h 机械可播放成品可以本 session 产出，但必须标为 `ASSEMBLY / LOOP PROOF — NOT THE FILM`。** 本 lane 已产出：180h 容器证明 `long180h_ch.mp4`（648,000.000 s，648,000 帧，16.1 MB，0.90 s mux）＋ 15×12h Age 证明（每份 43,200.000 s、12 chapters，总 16.16 MB）＋ 8 段 Vimeo 证明（7×86,400.000 s、24 chapters + 1×43,200.000 s、12 chapters，总 16.51 MB）；15/8 文件全部 ffprobe 时长/章节校验通过，代表性文件 `media verify` 通过、`media metadata` 对 YT/Vimeo/X 均 rc=0（MEASURED）。
- **真正不同内容的 180h（15 个不同 Age）**：`/home` 可用 457.20 GB（425.8 GiB，起始值；后续波动至 429G）→ 零余量上限 **5.64 Mbps 总码率**；留 20% 余量仅 **4.52 Mbps**。因此 1080p 8 Mbps（需 648 GB）或 4K 35 Mbps（需 2.835 TB）都放不下。**现实推荐 1080p24 H.264 High，视频 3.5–4.0 Mbps + AAC 320k → 309.4–349.9 GB（15×12h，每份 20.6–23.3 GB），余 107–148 GB。**[MEASURED 算术 + INFERENCE]
- **最高分辨率（若允许 loop/reflink 证明母版）**：**4K UHD 3840×2160 HEVC 24fps，视频 48 Mbps + AAC 320k（total 48.32 Mbps），12h/份 = 260.9 GB**；YouTube 单文件 12h 上限 256 GiB = 274.88 GB，留 ~14 GB 安全余量（算术 MEASURED）。15 份相同 Age 用 btrfs reflink 物理只占 ~261 GB（逻辑 3.91 TB），`/home` 可容纳；NVENC p1 实测 4K HEVC 50 Mbps 为 260 fps/10.8× realtime（MEASURED），120 s seed 约 11 s、12h 音频约 6.7 min，写盘 ~1–4 min [INFERENCE]，可在一个 session 内完成。**8K 否决**：NVENC 8K CUDA OOM，CPU x265 ultrafast 仅 19.1 fps（3.4 GB RSS），180h 不同内容需 ~9.4 天，且是从 1080p 源 16× 像素上采样，Vimeo 24h 上限也压到 ≤27.8/18.5 Mbps。
- **若坚持“真 180h 不同内容”且要最高像素**：4K HEVC 4.0 Mbps + 192k = 339.6 GB 能放下（余 117.6 GB），但每像素 0.020 bit vs 1080p 3.5 Mbps 的 0.070 bit，且完整 180h 编码 4K NVENC p1 13.0 h / CPU 80–166 h（3.3–6.9 天）；**不建议**。**结论：叙事母版选 1080p；循环证明母版上限 4K 48 Mbps。**
- **分段**：YouTube **15×12h**（1 Age=1 文件=1 upload）；Vimeo 最小 **8 段 = 7×24h（每段 2 Ages）+ 1×12h（Age XV）**，但同一套 15×12h 也可直接传 Vimeo（12h<24h，省一份 300GB 存储）；X Premium **30×6h**，默认账号 540×20min 不可行；TikTok/Spotify 不承载 180h。
- **章节**：YouTube 描述时间戳，首条 `00:00`、≥3 条、每条 ≥10 s（SOURCE 官方 help）；每 12h Age 放 12 集章节（每章 3600 s），Vimeo 24h 放 24 章（≤80；标题 ≤50 字符）；X 无章节/标题/描述，只有 280 加权字符 Post。
- **关键坑（MEASURED）**：带音频 MP4 直接 `-stream_loop -c copy` 会每缝膨胀 ~21–23 ms（5×6s → 30.085 s；10×6s → 60.208 s；12h 可漂 ~2.5 min）；TS 循环掉帧（716/720）。正确做法：`-stream_loop -1 -i seed -t ... -vf setpts=N/FRAME_RATE/TB -af asetpts=N/SR/TB` 整体重编码（60.000 s 精确），或 **video-only stream-copy 循环（精确）+ 连续 AAC 音频一次编码 + `-c copy` mux**（60.000 s 精确）。

## 1. 口径与既有文档

- 规范结构采用 `180H_SAGA_V2_ADDENDUM.md` 与 `recon-v2/23-180h-realignment.md`：**15 Ages × 12 eps × 60 min = 180h = 648,000 s = 15,552,000 帧@24fps**；旧 `180H_SAGA.md` v1 的 12 Ages×15 已被 v2 addendum 覆盖（SOURCE）。已核对 prior docs：`180H_SAGA.md`、`180H_SAGA_V2_ADDENDUM.md`、`recon-v2/{23,29,31,32}-*.md`、`recon/{12,27}-*.md`、`platforms/*.json` 与 `docs/platforms/*.md`。
- 上传边界：15×12h 使 YouTube 14/14 内切点落在 Age 边界；Vimeo 7/7 段=2 Ages；X 14/14 半段=E06/E07 铰链（SOURCE r23 §3）。
- 既有存储结论（v2 addendum §4.4）：1080p 8 Mbps=648 GB、48k/24bit 立体声 WAV=186.6 GB；需外置/云存储。本 lane 复测：`/home` btrfs 457,203,994,624 B 可用（425.8 GiB），`/fast` xfs 仅 6.43→5.1 GiB 可用且 100% 满；`/home` 读取 4.0 GB/s（512 MiB zip 0.133 s，MEASURED），`cp --reflink=always` 在 `/`/home btrfs 已由 r32 实测可用（SOURCE）。
- 大小公式：**180h 每 1 Mbps 总码率 = 81 GB**；12h=5.4 GB/Mbps；24h=10.8 GB/Mbps；6h=2.7 GB/Mbps（MEASURED 算术）。

## 2. 平台硬约束（SOURCE: platforms/*.json + docs/platforms/*.md；本 lane 未上传）

| 平台 | 时长/字节上限 | 分段（15×12 布局） | 每文件码率天花板 | 元数据/披露/风险 |
|---|---|---|---|---|
| YouTube | 43,200 s（12h）；256 GiB=274,877,906,944 B；默认账号 15min，需验证 | **15×12h = 15 Ages** | 12h 总 ≤50.90 Mbps（256GiB）；1080p 推荐 8 Mbps、4K 35–45、8K 80–160、立体声 384k（官方 SOURCE） | 标题≤100、描述≤5000、tags≤500；chapters 在描述：首 `00:00`、≥3、每条≥10s；`status.containsSyntheticMedia=true`；15 次上传<100/日 |
| Vimeo | 86,400 s（24h）；300,000,000,000 B；建议 <200 GB | 最小 **7×24h + 1×12h = 8 段**（或同套 15×12h） | 300GB/24h→27.78 Mbps；200GB/24h→18.52 Mbps | 标题≤128、描述≤5000、tags 无 cap；chapters 独立 API，**≤80 章，标题≤50 字符，1 章/秒**；AI 披露仅 web UI（`operator_required`）；H.264/HEVC/ProRes |
| X | 默认 20min/512MB；Premium 6h/16GB（账号依赖，JSON 为 null） | Premium **30×6h**；默认 540×20min（不可行） | 默认 3.41 Mbps；Premium **5.93 Mbps 总** | 无标题/描述/章节/封面 API；Post ≤280 加权字符；`made_with_ai=true`；H.264/AAC-LC yuv420p ≤60fps；尺寸文档冲突（1280×1024 vs 1080p），建议 720p/1080p 手动 gate |
| TikTok / Spotify | 10min/4GB API；Spotify 无视频 | 不做 180h（TikTok 1080 条；Spotify 仅 OST） | — | 仅短视频/音频发行 |

- 12h 正好等于 YouTube 上限：live 上传未测；若平台按严格 `<12h` 拒绝，预留 1s 余量（422/423 风险，见 §7）。
- X 6h 16GB 预算：5.5 Mbps 视频+192k=5.692 Mbps→15.37 GB（安全）；5.4M+320k→15.44 GB。
- `media verify` 只检 video_stream/container/video_codec/pix_fmt/audio_codec/max_bytes/max_duration；**不检分辨率、fps、音频采样率、响度、章节 ≥10s**（MEASURED）。需额外 ffprobe/章节 gate。

## 3. 存储与码率数学（起始 `/home` 可用 457.20 GB = 425.8 GiB）

| 方案 | 分辨率/编码 | 视频+音频 | 12h/份 | 15×12h 总计 | 余量（/home） | 判定 |
|---|---|---:|---:|---:|---:|---|
| 叙事推荐 | 1080p24 H.264 High + AAC 320k | 3.5M+0.32M=3.82M | 20.63 GB | **309.42 GB** | 147.8 GB | 推荐；原生分辨率 |
| 叙事上限 | 1080p24 H.264 High + AAC 320k | 4.0M+0.32M=4.32M | 23.33 GB | **349.92 GB** | 107.3 GB | 可用；需留 ≥25GB 重封装峰 |
| 4K 低码率 | 3840×2160 HEVC + AAC 320k | 4.0M+0.32M=4.32M | 23.33 GB | **349.92 GB** | 107.3 GB | 仅字节可行；0.020 bit/px、上采样、13h 编码 |
| 4K 循环证明（YouTube） | 3840×2160 HEVC 48M + AAC 320k | 48.0M+0.32M=48.32M | **260.93 GB** | 逻辑 3.91 TB；**reflink 物理 260.9 GB** | ~194 GB（含 seed/audio） | **最高现实上限**；仅 loop proof |
| Vimeo 8 段（<200GB） | 4K HEVC 18.5M 总（视频 18.18+320k） | 18.5M | 12h=99.90；24h=199.80 GB | 7×24h+12h 逻辑 1.498 TB；reflink 物理 **299.7 GB**（24h+12h 各 1 份） | 157 GB | 但无法与 260.9GB YT 集同时存（560GB>457GB） |
| Vimeo 8 段（硬上限） | 27.78M 总 | 27.78M | 24h=299.99 GB；12h=150.00 GB | 物理 450 GB（24h+12h） | 仅 ~7 GB | **不建议**，接近爆盘 |
| 共享 15×12h 给 Vimeo | 18.5M 总 | 18.5M | 99.90 GB | reflink 物理 99.9 GB | 与 YT 4K 共 360.8 GB，余 ~96 GB | 可行：Vimeo 12h<24h |
| 180h 48k/24bit WAV | 音频 | 186.62 GB | 12.44 GB | 186.62 GB | 与 1080p 母版合计 496GB>457 | 不并存；只存 AAC/FLAC |

- **不可同时存两套全平台母版**：同一码率下 15×12h 与 7×24h+12h 各约 300–350GB；YouTube+Vimeo 两份即 600–700GB >457GB（MEASURED 算术）。必须：① 共享 15×12h 上传两端；或② 分阶段生成→上传→删→再生成；或③ reflink 相同 loop 证明文件。
- btrfs reflink 仅适用“内容完全相同的循环证明 Age”；真实 15 Ages 内容不同，必须占 15× 物理字节。btrfs `compress=zstd:3` 对已压缩视频几乎无效。
- 1080p 8 Mbps（YouTube 推荐）180h=648 GB；4K 35 Mbps=2.835 TB；8K 80 Mbps=6.48 TB，均超 `/home` 可用（MEASURED 算术）。

## 4. 实测（MEASURED）

**环境**：AMD Ryzen 9 9950X（32 线程）、30 GiB RAM（测试时可用 2.7–5.2 GiB）、RTX 5070 12 GB（`llama-server` 常驻占 10,428 MiB，总用 11,479 MiB/剩 137–365 MiB）、FFmpeg/FFprobe n9.0.2；无安装。

### 4.1 编码速度（30 s/60 s 合成 testsrc2，含输入解码；fps 为内容帧率）

| 分辨率/编码器 | 参数 | 实测速度 | 180h 用时（24fps） | 12h Age 用时 | 备注 |
|---|---|---:|---:|---:|---|
| 1080p H.264 NVENC | p1 hq vbr 4M | 823 fps / 34.4× | **5.25 h** | 21.0 min | 推荐；60 s wall 1.85 s |
| 1080p H.264 NVENC | p4 / p5 | 629 / 331 fps | 6.87 / 13.05 h | 27.5 / 52.2 min | 实测可用（p5 初跑初始化 -22，重跑成功） |
| 1080p HEVC NVENC | p5 | 535 fps / 22.4× | 8.07 h | 32.3 min | HEVC p4 一次 CUDA OOM、一次成功 |
| 1080p AV1 NVENC | p4 | 583 fps / 24.4× | 7.41 h | 29.6 min | 平台上传接收未证；X 仅 H.264 |
| 1080p x264 / x265 | medium | 207 / 104 fps | 20.87 / 41.54 h | 83.5 / 166 min | CPU 慢，需 NVENC |
| 1440p H.264 NVENC | p1 | 472 fps / 19.7× | 9.15 h | 36.6 min | 非标准交付档，上采样 |
| 4K H.264 NVENC | p1 4.3M | 219 fps / 9.13× | 19.73 h | 78.9 min | p4/av1 4K OOM |
| **4K HEVC NVENC** | **p1 4.5M / 50M** | **333 / 260 fps** | **12.97 / 16.62 h** | **51.9 / 66.5 min** | 50M 目标实测 50.02 Mbps，wall 30s=2.86s/10.8×；p4/av1/8K OOM |
| 4K CPU | x264 ultrafast / x265 ultrafast / fast | 26 / 54 / 29 fps | 166 / 80 / 149 h | 11.1 / 5.3 / 9.9 h | 不可行；RSS 1.5–3.9 GB |
| 8K CPU | x265 ultrafast（black） | 19.1 fps（ffmpeg 0.73×含启动） | 226.2 h（9.4 天） | 15.1 h | RSS 3.42 GB；NVENC 8K CUDA OOM |

- 4K NVENC 依赖 GPU 空闲显存：同一时段 p1 成功、p4/av1/8K 失败（`CUDA_ERROR_OUT_OF_MEMORY`）；生产需串行 p1 或释放 VRAM，不要 kill 当前 `llama-server`（它服务本 session）。[INFERENCE]
- 60 s 连续重编码（`-stream_loop -1 ... setpts/asetpts`）在 1080p H.264 p1+AAC 下实测 33.2×、wall 1.89 s，输出 60.000 s/1440 帧/音频 60.000 s；audio-only 60 s 编码 0.56 s（107×，故 12h 音频约 6.7 min，24h 约 13.4 min）。表内 180h/12h 用时由实测 fps 线性外推（INFERENCE）。[MEASURED + INFERENCE]

### 4.2 循环 / 分段 / stream-copy 实测与陷阱

- **video-only 精确**：6 s×5 `-stream_loop` 或 concat demuxer →30.000 s/720 帧；60 s seed×10800 →**648,000.000 s/648,000 帧**，16.14 MB，wall **0.90 s**；faststart 验证 `moov` 在 offset 36；全片解码 5.17 s。1h24fps video-only copy（3.55GB）wall 1.07 s（~3.3GB/s，缓冲写）；180h 24fps 15.55M 包 [INFERENCE] 约 20–30 s mux + 写盘时间。
- **audio-bearing 陷阱**：6 s seed×5 `-stream_loop -c copy` →**30.085 s**（不是 30.000，多 ~85 ms）；10×→**60.208 s**（多 208 ms）；audio-only 5×→30.085 s 且少 4 帧（1411 vs 1415）。原因：每缝 AAC priming/edit 偏移；12h 从 6s seed 循环可漂 ~2.5 min 并出现 PTS 空隙。
- **concat demuxer（有音频 MP4）**：每缝 `Non-monotonic DTS ... changing to ...`，音频 5×=30.021 s；video-only 精确。**MPEG-TS**：remux+stream-loop 5× 得 716 帧/30.1867 s（丢 4 帧），不推荐最终交付。
- **可靠循环法**：① 单 pass 重编码＋`-vf setpts=N/FRAME_RATE/TB -af asetpts=N/SR/TB`（60.000 s 精确）；或 ② video-only MP4 `-stream_loop N`（精确）+ 连续 AAC 一次编码 + `-c copy` mux（60.000 s 精确）。最终 seed 时长必须是 43,200 s 的整数因子（如 120 s=360 份）以避免截断误差。
- **分段**：`-f segment -segment_time 43200 -reset_timestamps 1 -c copy` 从 180h video-only 母版生成 15 段，全部 43,200.000 s/43,200 帧（MEASURED，wall 1.20 s）；两段 12h video-only concat →86,400.000 s/86,400 帧精确。
- **章节陷阱**：带嵌入式章节（ffprobe 显示额外 `bin_data` 轨）的 MP4 直接 `-ss 43200 -c copy` 会带出**错误/陈旧章节**；必须 `-map 0:v:0 -map 0:a:0 -map_chapters -1` 切段后再用 ffmetadata 挂新章节（实测切后 0 章→挂后 12 章，43,200.000 s 不变）。
- **章节嵌入**：ffmetadata `TIMEBASE=1/1000` 嵌入 180 章到 180h 证明，回读 180 章（0–648,000 s），wall 0.93 s；MP4 有 `track[0].edit_count=1`（YouTube 官方建议 no edit lists；video-only `-use_editlist 0` 重封装仍 43,200.000 s，AAC 母版需单独验证）。
- **证明集**：`proof_youtube/` 15 文件全部 43,200.000 s、12 章（总 16,159,785 B）；`proof_vimeo/` 7×86,400.000 s、24 章 + 1×43,200.000 s、12 章（总 16,513,628 B）。自定义 checker（≥3/首 00:00/每章 ≥10s/Vimeo ≤80 章/标题 ≤50）全 PASS。`media metadata`：YT 12h（12 章、title 55≤100、desc 661≤5000、tags 97≤500、`containsSyntheticMedia=true`）rc=0；Vimeo 24h（24 章、`operator_required`）rc=0；X 6h（无章节、title 84≤280、`made_with_ai=true`）rc=0。`media verify`：60s 1080p H.264+AAC 对 yt/vimeo/x 均 ok；代表性证明 `age-01-12h.mp4`、`vimeo-01-24h.mp4` 对 yt/vimeo ok（但未查分辨率）。

## 5. 方案与精确命令

### A. 叙事正片（BLUEPRINT；真实 15 Ages 不同内容）
- 母版规格：**1920×1080、24fps、H.264 High/yuv420p、closed GOP 48（2 s；便于 6h/12h 切点对齐）、视频 3.5 Mbps + AAC-LC 320k/48k/stereo、`+faststart`**。每 Age ~20.63 GB，总 309.42 GB；单 Age NVENC p1 约 21 min，15 Ages 约 5.25 h GPU，需 2–4 个 session；保留 ≥100 GB 余量用于重封装/元数据。
- 每 Age 模板（输入按 E01–E12 顺序、总长 43,200 s）：
```bash
ffmpeg -f concat -safe 0 -i age-01.concat.txt \
  -vf "fps=24,scale=1920:1080:flags=lanczos,setsar=1,format=yuv420p" \
  -af "aresample=48000,aformat=channel_layouts=stereo" \
  -c:v h264_nvenc -preset p1 -tune hq -rc vbr -b:v 3.5M -maxrate 4.5M -bufsize 8M -g 48 \
  -pix_fmt yuv420p -profile:v high -c:a aac -b:a 320k -ar 48000 -ac 2 \
  -t 43200 -movflags +faststart work/dawn/v4/export/age-01-12h.mp4
```
- 章节：每 Age JSON 12 项（`00:00`、`01:00:00`…`11:00:00`，各 3600 s）；YouTube 把 `HH:MM:SS Title` 写进描述（≥3 行、首条 `00:00`、每条 ≥10 s）；Vimeo API 另建 chapter（≤80、标题≤50）；X 不传章节。嵌入章节在初次 mux 或单 Age 重封装完成（20.6GB 峰值可承受）。
- 元数据命令（已用 12h 证明实测 rc=0）：
```bash
.venv/bin/media metadata work/dawn/v4/export/age-01-12h.mp4 --platform youtube \
  --title "DAWN OF THE PLANET OF THE AGENTS — Age I (12h)" --description "$(cat desc_age01.txt)" \
  --chapters assets/chapters_age01.json --tags tags.json --generated <cover-or-assets-sidecars> \
  --out meta-youtube-age01.json --overwrite
```
- 平台派生：YouTube 15×12h 直接传；Vimeo **推荐直接传同一套 15×12h**（省 300GB，12h<24h），若必须 8 段则分阶段构建 7×24h+1×12h（两 Age 拼接需要处理 AAC 缝；video-only concat 精确，音频需连续重编码；不能在磁盘同时留两套）；X Premium 只在需要时把 Age 切 6h 临时文件（`-ss 21600 -t 21600 -c copy`，映射 v/a 并 strip chapters），5.4M+320k→15.44GB/6h<16GB，传后即删；默认 X 账号不要做。

### B. 循环/装配证明（本 session 可产；最高质量，必须标 `LOOP PROOF — NOT THE FILM`）
- **4K UHD 3840×2160 HEVC 24fps，视频 48 Mbps + AAC 320k = 48.32 Mbps，12h/份 = 260.93 GB**；YouTube 15×12h，reflink 物理 ~261 GB（逻辑 3.91 TB），留 ~194 GB。**禁止把 15 个相同文件说成 15 个叙事 Ages**；标题/描述/章节都加 `[ASSEMBLY/LOOP PROOF]`，用通用章节 `LOOP — Hour 01..12`，不要伪造剧集名。
```bash
OUT=work/dawn/v4/export/180h-loop-4k; mkdir -p "$OUT"
# 1) 120.000 s video-only 4K seed（v3 trailer 104.2s 循环/补到 120s；24fps；来自 1080p，标 4K upscale）
ffmpeg -stream_loop -1 -i work/dawn/v3/edit/trailer-v3-master-1080p30.mp4 -t 120 \
  -vf "fps=24,scale=3840:2160:flags=lanczos,setsar=1,format=yuv420p" -an \
  -c:v hevc_nvenc -preset p1 -tune hq -rc vbr -b:v 48M -maxrate 52M -bufsize 100M \
  -g 48 -tag:v hvc1 -movflags +faststart "$OUT/loop-seed-4k-120s.mp4"   # ~0.72 GB, ~11 s
# 2) 12h 连续 AAC 320k（精确 43200.000 s；~1.73 GB，~6.7 min）
ffmpeg -stream_loop -1 -i work/dawn/v3/edit/trailer-v3-master-1080p30.mp4 -t 43200 \
  -vn -af "asetpts=N/SR/TB" -c:a aac -b:a 320k -ar 48000 -ac 2 "$OUT/age-12h-audio-320k.m4a"
# 3) 单 pass 直接产出 Age 1（video-only stream-copy 循环 360 份=43200s + 音频+章节；不要后置重封装，避免 2× 峰）
ffmpeg -stream_loop 359 -i "$OUT/loop-seed-4k-120s.mp4" -i "$OUT/age-12h-audio-320k.m4a" \
  -i chapters_loop12.ffmeta -map 0:v:0 -map 1:a:0 -map_metadata 2 -map_chapters 2 \
  -c copy -t 43200 -movflags +faststart "$OUT/age-01-12h.mp4"   # ~260.9 GB
# 4) verify: duration=43200.000000; nb_frames=1036800; 3840x2160; AAC 48k 2ch
# 5) 15 个逻辑 Age 文件（内容相同 loop；btrfs reflink，物理不增；若 reflink 失败则停，不要退化为拷贝）
for i in $(seq -w 2 15); do cp --reflink=always "$OUT/age-01-12h.mp4" "$OUT/age-$i-12h.mp4"; done
```
- Vimeo 8 段若要做：24h 文件受 200GB 建议限制，总码率 **18.5 Mbps**（视频 18.18M+320k）：1×24h=199.8 GB + 1×12h=99.9 GB（物理 299.7 GB）；7 个 24h 对用 reflink；**不能与 260.9 GB YouTube 4K 集同时存放**。更省事是直接传同一套 15×12h（若改用 18.5 Mbps 12h 版，1×12h=99.9GB reflink 15 份，可与 YT 4K 集共存 360.8GB/余 96GB）。
- X 6h 证明：1080p H.264 5.5M+192k=15.37GB/6h<16GB；30 个相同文件可 reflink 物理 15.4GB，但 30 条重复 Post 无传播价值，只做 teaser。

### C. 章节/元数据生成模板（MEASURED 通过）
```bash
python3 - <<'PY'  # 生成每 Age 12 章 JSON 与 ffmetadata
import json
for age in range(1,16):
  ch=[{"time":f"{i:02d}:00:00","title":f"Age {age:02d} E{i+1:02d}"} for i in range(12)]
  open(f"chapters_age{age:02d}.json","w").write(json.dumps(ch))
  with open(f"chapters_age{age:02d}.ffmeta","w") as f:
    f.write(";FFMETADATA1\n")
    for i,c in enumerate(ch):
      f.write(f"[CHAPTER]\nTIMEBASE=1/1000\nSTART={i*3600000}\nEND={(i+1)*3600000}\ntitle={c['title']}\n")
PY
ffmpeg -i age-01-12h.mp4 -i chapters_age01.ffmeta -map 0:v:0 -map 0:a:0 -map_metadata 1 -map_chapters 1 -c copy -movflags +faststart age-01-12h-ch.mp4
```
- 额外硬 gate（`media verify` 不覆盖）：`ffprobe` 断言 width/height/r_frame_rate/pix_fmt/音频 48k 2ch + duration=43200/86400/21600；章节 checker：≥3、首 `00:00`、严格递增、每章 ≥10s（含末章）、Vimeo ≤80/标题≤50；描述含全部章节行；`media metadata` 检查 title/desc/tags/disclosure；X 手动检查账号 Premium 与尺寸冲突。

## 6. PRODUCED vs BLUEPRINT 台账

- **PRODUCED（本 lane，MEASURED；仅容器/长时/章节/元数据合成证明，160×90@1fps 黑帧，无音轨，不是电影）**：
  - `/fast/scratch/dawn-v4/tmp/Recon180hAssembly/long180h_ch.mp4`：648,000.000 s、648,000 帧、180 章、16,141,131 B。
  - `proof_youtube/age-01..15-12h.mp4`：15 份 ×43,200.000 s、12 章，共 16,159,785 B（全部 ffprobe 校验；代表性 `age-01-12h.mp4` `media verify --platform youtube` ok）。
  - `proof_vimeo/vimeo-01..07-24h.mp4` + `vimeo-08-12h.mp4`：7×86,400.000 s/24 章 + 1×43,200.000 s/12 章，共 16,513,628 B（全部 ffprobe 校验；代表性 `vimeo-01-24h.mp4` `media verify --platform vimeo` ok）。
  - `meta_youtube_age01.json`、`meta_vimeo_24h.json`、`meta_x_6h.json`（均 rc=0；Yt/Vimeo synthetic_media.declared=true，Vimeo operator_required，X made_with_ai）；`check_chapters_long.py` 全 PASS；合成 1080p H.264/AAC 60 s 与 4K NVENC 50 Mbps 基准结果见 §4（临时输出已删；保留 58 MB 证明文件）。
- **BLUEPRINT（未产出）**：180 集叙事正片/15 个不同 Age 母版（0/180 集，仅 v3 trailer 104.2 s + stills/audio）；真实 1080p/4K 180h 编码与平台上传；Vimeo/Yt/X 实录。所有 loop 证明文件严禁标为剧情正片。

## 7. 缺口与风险
1. 叙事素材缺口是硬阻塞：生成 180h 需约 48.6k 物理 clips / ~$94k–166k / 116+ 天（r23）或 ~$55k floor、C=3 50–58 天（r31）；本 session 只可做组装证明与一集 pilot 计划。
2. GPU 共享：llama-server 占 10.4 GiB VRAM，4K p4/AV1/8K NVENC 随时 OOM；p1 4K 也不稳定；CPU 4K fallback 慢 10–100×；RAM 仅 2.7–5.2 GiB 可用，并行 4K x265 易 OOM/swap。
3. `/fast` 只剩 5.1–6.4 GB 且被多 lane 共用；大文件必须落 `/home`（btrfs reflink）或外置；本 lane 已只写 58 MB 证明。
4. 12h 平台边界、YouTube edit list、Vimeo 300/200GB、X 账户依赖、Vimeo 付费/API 审核、合成媒体披露均为未 live 验证项；上传前需人工/API gate。
5. 章节/容器坑：`media verify` 不检验分辨率/fps/响度/≥10s；带音频 stream-loop 漂移；TS 丢帧；stream-copy 切章节串章；4K/8K 为上采样而非原生。
6. reflink 仅物理省空间；备份/压缩包/上传复制仍按逻辑 3.9 TB；15 个相同文件上传属于证明/占位，不能冒充 15 个 Ages。

## 8. 给 v4 生产波的可执行建议
1. **锁定口径**：在 v4 文档中明确 15×12h、1080p 原生上限、180h 正片 BLUEPRINT；同时把 loop 证明明确标 `ASSEMBLY/LOOP PROOF — NOT THE FILM`，禁止“180h 已渲染”措辞。
2. **本 session 产出（若 operator 要可播放 180h artifact）**：按 §5B 生成 **4K HEVC 48M+320k 12h × 15 reflink**（物理 261GB，留 ~194GB），并跑 `ffprobe`/`media verify`/metadata gate；若只做 1080p 版则 3.5M+320k 12h 单份 20.63GB（reflink 15 份物理 20.6GB），更轻。
3. **叙事正片母版**：按 §5A 1080p H.264 3.5M+320k，15×12h 309.4GB；每 Age 完成即 gate（22min NVENC p1/Age），上传后再做下一批；Vimeo 优先共用 15×12h；X 只做 teaser，不做 30 条 6h。
4. **补齐验证脚本**：在 v4 gate 中加入分辨率/fps/音频/响度/章节 ≥10s/描述一致性检查，并保留 `media metadata --generated` 强制 synthetic_media 声明；测试 `-use_editlist 0` 对 AAC 12h 母版同步影响。
5. **清理/归档**：真实 180h 不能依赖 `/home` 单盘高码率；4K 35 Mbps/1080p 8 Mbps 版本需外置 ≥3TB；本 lane 证明文件保留至主 agent 验收后可删 `/fast/scratch/dawn-v4/tmp/Recon180hAssembly/`。
