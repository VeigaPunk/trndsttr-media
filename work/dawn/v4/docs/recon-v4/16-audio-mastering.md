# r16 — 本地音频母带 / 空间化工具实测与 v4 最高质量母带规范

**Lane:** ReconAudioMaster · 2026-12-18 · 仓库/out/work 只读；唯一交付为本文件。
**证据标签:** MEASURED = 本 lane 实跑；SOURCE = 仓库/文档原文；INFERENCE = 基于实测的判断。
**工具状态:** 无安装、无付费生成、无上传、无 opdomp 调用。仅使用本机 `ffmpeg` / `sox_ng` / Python(系统 scipy+numpy) / 现有 WAV。

---

## 1. 先行结论（Findings）

1. **本机具备完整 stereo 48 kHz/24-bit 母带链，5.1/7.1/7.1.4 PCM 也可行；Atmos 对象音频本地不可行。**（MEASURED）
   - `ffmpeg n9.0.2`（内置 `libsoxr`、`loudnorm`、`ebur128`、`acompressor`、`sidechaincompress`、`alimiter`、`afir`、`surround`、`pan`、`amix`）；`sox_ng 14.8.0.1` 存在；`ffprobe`、`flac`、`metaflac` 存在。
   - 缺：`loudgain`、`bs1770gain`、`mediainfo`、`mkvmerge`、Dolby/Atmos 编码工具；`sox` 实际是 SoX_ng，且**没有** EBU R128 / true-peak 计量。
2. **现有 v3 母带结果可信，但其链有 3 个应在 v4 修正的细节。**（MEASURED + SOURCE）
   - v3 print：`48 kHz / pcm_s24le / stereo / 104.2 s`，I **−14.0 LUFS**、LRA **7.9 LU**、TP **−2.7 dBTP**；AAC 256k（实际 242345 bps）编码后 I **−14.0**、LRA **7.9**、TP **−2.5 dBTP**（通过 G6）。
   - 19 个 `assets/v3/audio/stems/*.wav` 全部是 `pcm_s24le, 48000, 2ch, stereo, 24-bit`；OST FLAC 实测是 `44100 Hz / 24-bit / stereo`，I **−14.0**，TP −1.8～−3.0。
   - **风险 A：** v3 4× limiter 链未设置 `alimiter=latency=true`，脉冲实测整体延后 **+2 ms**（1.000000 s → 1.002000 s）；设 `latency=true` 回到 1.000000 s。同脚本 `T1_DX` 的 alimiter 也未写 `latency=true`（未单独测，INFERENCE 可能再叠加同量级延迟）。
   - **风险 B：** `volume=0:enable='between(t,72.0,73.5)'` 在大帧上按帧边界生效，v3 print 实际精确零区为 **72.003→73.557 s（1.5543 s）**，不是精确 72.0→73.5；“No.” 首个 >−90 dBFS 样本在 73.557 s；`T1_DX_spliced` 首个 >−60 dBFS 在 73.571 s（源于 `vo-dawn-no-v3` 自身 73.5 ms 前导静音；未截掉可听语音，但时间标记偏移）。
   - **风险 C：** 中间成品 `T6_HFX.wav` 实测 TP **+0.5 dBTP**（源/处理链过冲）；总和经 4× limiter 后才压回，应在 stem 级先限幅/校验。
3. **4× 过采样 limiter 是硬需求，不是优化项。**（MEASURED）
   - 合成 fs/4、45° 相位的 12 kHz 测试信号：样本峰值 **−2.59 dBFS**、true peak **+1.0 dBTP**。
   - 1× `alimiter(limit=0.75)`：WAV **+0.5 dBTP** / AAC **+0.6 dBTP**（均失败 ≤−1）；4×（192k，swr）→ WAV **−2.5** / AAC **−2.4 dBTP**；4×（soxr precision 28）→ WAV **−2.3** / AAC **−2.4 dBTP**。
   - 与 r25/v3 历史结果一致：单样本峰值 limiter 在 WAV 看似 −2.0 dBTP，但 AAC 后 −0.6；4× 链后 AAC 安全。**必须在最终封装后测 AAC，不可只看 WAV。**
4. **数字静音洞要按样本构造；AAC 会吃掉边缘约 10–14 ms。**（MEASURED）
   - `volume=0:enable` 在 8 s 心跳 stem 上实测闭音 3.584→5.035（比标称晚 84 ms / 34 ms）；v3 print 精确 0 区 72.003→73.557（1.5543 s）；v3 vertical 精确 0 区 32.205→33.759（1.5545 s）。
   - 用 `atrim` + `anullsrc` + `concat` 构造得到 **WAV 3.500000→5.000000（1.500000 s，−inf）**；`asetnsamples=n=64` + `volume=0:enable` 得到 3.500→5.0013（1.5013 s）。
   - 精确 1.500 s WAV 洞，AAC 后 `silencedetect`：−70 dB 约 **1.4997–1.500 s**（128k 1.4997 / 192k 1.4998 / 256k 1.5 / 320k 1.5）；−80 dB 约 **1.488–1.494 s**；−90 dB 约 **1.482–1.487 s**（AAC 前回波）。若硬门要求 AAC 后 ≥1.5 s@−80 dB，母带 WAV 洞应做 **1.56–1.60 s**。
5. **48k/24-bit WAV 实际写为 WAVE_FORMAT_EXTENSIBLE（`fmt tag=0xFFFE`），不是普通 PCM tag 1。**（MEASURED 解析 WAV 头；`ffprobe` 显示 `[1][0][0][0]` 会掩盖）
   - 实测 channel mask：stereo `0x3`；5.1 `0x3f`；7.1 `0x63f`；5.1.4 `0x2d60f`；7.1.4 `0x2d63f`。
   - Spotify profile 是 `FLAC/WAV, 44100, 24-bit, 2ch`；现有 release 走 44.1k 24-bit FLAC 已验证 `flac -t ok`。对只收普通 WAV 的消费方需注意 0xFFFE 兼容性。
6. **空间格式边界（MEASURED codec/layout matrix）：**
   - `surround` 只能 stereo→**5.1 / 7.1**；`chl_out=5.1.4/7.1.4` 返回 `Invalid argument`。`pan` 能明确生成 5.1/7.1/5.1.4/7.1.4（6/8/10/12ch）。
   - PCM `pcm_s24le`：5.1、7.1、5.1.4(10ch)、7.1.4(12ch) 全部可写并保留 layout。
   - FLAC：5.1/7.1 可，**>8ch 拒绝**（10ch `not supported (max 8)`）。
   - AAC：5.1/7.1 可；5.1.4/7.1.4(10/12ch) 编码失败。
   - AC-3/E-AC-3/TrueHD：只支持到 **5.1(side)**。传 7.1/5.1.4 且未显式 layout 时会 **rc=0 静默降混为 5.1(side)**；显式 `-channel_layout 7.1` 才报错 `not supported`。`truehd` 编码器没有 Atmos/JOC/对象元数据选项；`eac3` 也无 JOC 选项。
   - Opus：5.1/7.1 可，10ch 失败。SoX_ng 写 6ch WAV 会警告 `wave header missing extended part of fmt chunk` 且 layout 变 `unknown`；6ch FLAC 才是 `5.1(side)` 24-bit。
   - **Atmos 结论：** 本地没有 Atmos 对象编码/渲染器/ADM/BW64；可交付的最高本地沉浸式母带是 **7.1.4 PCM 48k/24-bit**，不可宣称 Atmos；需外部 Dolby Atmos 工具才能做对象音频。
7. **短对白 stem 的 loudnorm 实测可行且可为 linear。**（MEASURED on `vo-h4-v3.wav` 2.56 s，I −16.04 / TP −3.81 / LRA 0.00）
   - 2-pass `I=-16:TP=-1.5:LRA=11:linear=true` → `normalization_type: linear`，pass2 output −15.97 / −3.77；输出文件 ebur128 −15.9 LUFS / −3.8 dBTP。
   - 压力链 `highpass=80 → +9 dB → 4× limiter → 2-pass linear` → WAV/AAC 均 **I −16.0 / TP −7.6 dBTP**（因静态增益衰减；仍建议最终做精确静态 trim 到 −16.0 ±0.3）。
8. **`beats.json` 有两份不同的数据**（MEASURED/SOURCE）：v3 使用的权威文件是 `work/dawn/v3/edit/build/stems/beats.json`（events 已定义：11.005/31.564/40.328/50.578/67.817/72.0/73.5/74.6/90.1/97.37；78 beats；52→40 bpm）；`work/dawn/v3/audio/beats.json` 是旧 r06 网格（85 beats 到 115 s、无 events）。v4 必须锁死权威源。

---

## 2. 实测证据 / 命令与输出

### 2.1 工具可用性（MEASURED）
```text
ffmpeg version n9.0.2 ... --enable-libsoxr ...
sox: SoX_ng v14.8.0.1 (/usr/bin/sox, /usr/bin/sox_ng)
filters: loudnorm, ebur128, acompressor, sidechaincompress, alimiter, afir, surround,
         pan, amix, aresample, astats, silencedetect, volume, highpass, equalizer, ...
encoders: aac, ac3, eac3, truehd, flac, pcm_s24le, libopus, ...
missing: loudgain, bs1770gain, mediainfo, mkvmerge, dcaenc, aften, qaac, fdkaac
```
命令模板：
```bash
ffmpeg -hide_banner -filters | grep -E ' (loudnorm|ebur128|acompressor|alimiter|afir|surround|pan|amix|aresample|astats|silencedetect) '
sox --version
```

### 2.2 现有 v3 资产实测（MEASURED）

| 文件 | 格式 | I LUFS | LRA | TP dBTP |
|---|---|---:|---:|---:|
| `work/dawn/v3/edit/build/trailer-v3-print.wav` | 48k/s24/stereo/104.2s | −14.0 | 7.9 | −2.7 |
| `work/dawn/v3/edit/trailer-v3-master-1080p30.mp4` (AAC) | 48k/AAC/242.3k | −14.0 | 7.9 | −2.5 |
| `work/dawn/v3/edit/build/stems/T1_DX.wav` | 48k/f32/stereo/110s | −16.0 | 16.8 | −2.5 |
| `T2_MX / T3_HIT / T4_SUB / T5_AMB / T6_HFX` | 48k/f32/stereo | −30.0 / −15.1 / −13.2 / −28.0 / −24.7 | — | −15.0 / −2.5 / −1.4 / −6.6 / **+0.5** |
| `work/dawn/v3/edit/build/stems/premaster.wav` | 48k/f32 | −13.8 | 7.9 | −2.5 |
| `vertical-print.wav` / vertical mp4 | 48k/s24 / AAC 256k | −13.9 / −13.9 | 5.9 | −4.3 / −4.1 |
| `vo-h4-v3.wav` | 48k/s24/stereo/2.56s | −16.0 | 0.0 | −3.8 |
| `vo-dawn-no-v3.wav` | 48k/s24/stereo/1.36s | −16.0 | 0.0 | −3.6 |
| `vo-e1-v3 / vo-k4-v3 / vo-n4-v3` | 48k/s24/stereo | −16.0 | 0.0–0.8 | −4.4 / −5.5 / −4.6 |
| `heartbeat-38hz-52to40.wav`（r06 旧件） | 48k/s24/stereo/120s | −27.5 | 1.7 | −11.3 |
| `SY_HB.wav`（v3 当前合成心跳） | 48k/f32/stereo/110s | 实测 Welch 峰 **37.0 Hz**；beats 78，52→40 bpm | — | — |
| `release/spotify-v3/audio/01..04 *.flac` | 44.1k/24-bit/stereo | 全 −14.0 | 13–24 | −3.0 / −1.8 / −2.0 / −2.0 |
| `release/spotify-v3/audio/04 - No.flac` | 44.1k/24 | 静音 0–2.334 s 与 297.030–300.024 s；`flac -t ok` | — | — |

v3 门禁文件 `work/dawn/v3/edit/build/gates.json`（SOURCE + 复测）：`no_vs_hb` 短窗 **+12.4 LU**、宽窗 74.6–84.3 s **+10.3 LU**；vertical **+10.9 LU**；hole WAV 约 1.551 s（ffmpeg −70 dB；精确零样本实测量 1.554 s）；mono fold stereo −14.0 vs mono −17.9 LUFS（加回 3.01 dB 单声道差后 **Δ≈0.89 LU**，通过 ≤3 LU）；AAC decode errors none。

### 2.3 小 stem 母带链实测（MEASURED）
输入 `work/dawn/v3/audio/stems/vo-h4-v3.wav`（2.56 s）。复现命令核心：
```bash
# 量测
ffmpeg -hide_banner -nostats -i "$F" -af ebur128=peak=true:framelog=quiet -f null -
# 2-pass loudnorm
ffmpeg -hide_banner -nostats -i "$F" -af 'loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json' -f null - 2>ln1.log
# pass2：把 ln1.log 的 input_i/input_tp/input_lra/input_thresh/target_offset 填入 measured_*/offset
ffmpeg -i "$F" -af 'loudnorm=I=-16:TP=-1.5:LRA=11:measured_I=-16.04:measured_TP=-3.81:measured_LRA=0.00:measured_thresh=-26.98:offset=-0.03:linear=true:print_format=json' -c:a pcm_s24le out.wav
```
结果：`normalization_type: linear`；WAV `I=-15.9 LUFS, TP=-3.8 dBTP`；`media loudness` 一致（`integrated: -16.0 LUFS / range: 0.0 LU / true peak: -3.8 dBFS`）。4× limiter 链（192k）与 1× 对比见 Findings §3。

### 2.4 静音洞精确构造实测（MEASURED）
```bash
# 输入 8s 心跳 stem：3.5–5.0 s 真数字零
ffmpeg -i sfx-v3-01-haptic-heartbeat.wav -filter_complex \
 '[0]atrim=0:3.5,asetpts=PTS-STARTPTS[a];anullsrc=r=48000:cl=stereo,atrim=0:1.5,asetpts=PTS-STARTPTS[s];[0]atrim=5.0:8,asetpts=PTS-STARTPTS[b];[a][s][b]concat=n=3:v=0:a=1[o]' \
 -map '[o]' -c:a pcm_s24le hole_concat.wav
ffmpeg -i hole_concat.wav -c:a aac -b:a 256k -ar 48000 -ac 2 hole_concat.m4a
ffmpeg -hide_banner -nostats -i hole_concat.wav -af 'silencedetect=n=-90dB:d=1.0' -f null -
```
输出：WAV `silence_start: 3.5`, `silence_end: 5`, `duration: 1.5`；内部 3.60–4.90 s `Peak level dB: -inf`；AAC 256k 解码后 `3.500→5.000`@−70 dB 1.5 s，@−80 dB 1.4904 s，@−90 dB 1.4866 s（3.50–3.52 段峰值 −76.2 dBFS）。
对比 `volume=0:enable='between(t,3.5,5.0)'`：WAV silence_start **3.584**、silence_end **5.0347**；`asetnsamples=n=64` 后为 3.5→5.0013。

### 2.5 4× limiter / latency 实测（MEASURED）
```bash
ffmpeg -f lavfi -i "aevalsrc='1.05*sin(2*PI*12000*t+PI/4)|1.05*sin(2*PI*12000*t+PI/4)':s=48000:d=2" -c:a pcm_f32le isp.wav
# 1x: alimiter=limit=0.75:attack=2:release=120:level=false:asc=1
# 4x: aresample=192000,<alimiter 同上>,aresample=48000
```
结果：源 sample peak −2.59 dBFS / ebur128 TP +1.0 dBTP；1× WAV +0.5 / AAC +0.6；4× swr WAV −2.5 / AAC −2.4；4× soxr WAV −2.3 / AAC −2.4。
脉冲测试（1.000000 s）：`latency=false` 峰值 1.002000 s；`latency=true` 1.000000 s。v3/audio_mix.sh 与 build_v3.py 当前均未写 `latency=true`。

### 2.6 空间/多声道实测（MEASURED）
- `surround=chl_in=stereo:chl_out=5.1`、`7.1` rc=0；`5.1.4`、`7.1.4` rc=234（`Invalid argument`）。
- `pan=7.1.4|...` 生成 12ch，ffprobe `channels=12, channel_layout=7.1.4`。
- `ebur128`、`loudnorm`、`alimiter`、`acompressor` 对 5.1/7.1/5.1.4/7.1.4 均 rc=0 并保持原 layout（sidechaincompress 仅测 5.1，保持 5.1）。
- Codec 矩阵：AAC 5.1/7.1 可、10/12ch 失败；FLAC 5.1/7.1 可、10ch 失败；AC3/EAC3/TrueHD 5.1 可、显式 7.1 失败、未显式 layout 的 7.1/5.1.4 静默变 5.1(side)；Opus 5.1/7.1 可、10ch 失败；`pcm_s24le` 5.1/7.1/5.1.4/7.1.4 全可。
- `afir`：1 s 440 Hz stereo + 0.1 s 指数 IR，`precision=double`，输出仍为 1.000 s（不会自动追加 IR 尾部，做混响需先/后补足 tail）。
- WAV 头实测：全部 `fmt tag=0xfffe`；channelmask 见 Findings §5。

---

## 3. 可复用最高质量母带规范（v4）

### 3.1 格式与工作流基线
- 主交付/库存：`48 kHz / 24-bit / stereo PCM WAV`（`-c:a pcm_s24le -ar 48000 -ac 2`）；音乐发行 Spotify：由 48k 主带经 libsoxr 转 `44.1 kHz / 24-bit FLAC`，不要从 lossy 再转。无损归档可用 `-c:a flac -sample_fmt s32 -bits_per_raw_sample 24`。
- 混合中间态：`float32/fltp` 或 `pcm_f64le`，统一 `48 kHz`；实际降/升采样只用 `aresample=48000:resampler=soxr:precision=28`；**不要对已是 48k 的信号重复塞 soxr**（实测虽无时延，但无必要）。需要 192k 时只用于 limiter 过采样。
- 每个源文件只用一次到 48k 的转换；所有 stem 渲染时保留 `channel_layout`；导出后 `ffprobe` 断言 codec/sample_rate/channels/layout/bit depth。
- 24-bit WAV 默认是 WAVE_FORMAT_EXTENSIBLE（0xFFFE）；在脚本内直接读 WAV 头验证 `fmt tag/channelmask`，不要只信 ffprobe 的 `codec_tag_string`。

### 3.2 电平与响度门禁
| 对象 | Integrated | True Peak（WAV/FLAC） | True Peak（AAC 编码后） | 其他 |
|---|---:|---:|---:|---|
| Trailer / 影视 stereo 混音 | **−14.0 ±1 LUFS**（推荐实际 ±0.3） | ≤ **−1.5 dBTP** | ≤ **−1.0 dBTP** | LRA 6–12 LU（参考 trailer 7.9）；mux 后复测 |
| 对白 stem（DX） | **−16.0 ±1 LUFS**（推荐 ±0.3） | ≤ **−3.0 dBTP**（现有 −3.6～−5.5） | 视用途 | 单句 LRA ≤2 LU；→混音前 ≥12 dB 余量；短片尾部静态 trim 到 −16.0 |
| OST / 音乐单曲 | **−14.0 ±0.5 LUFS** | ≤ **−1.5 dBTP** | ≤ **−1.0 dBTP** | 保留 LRA（现有 13–24）与原有首尾静音 |
| 空间 bed | 立体声母版按 stereo 目标；5.1/7.1/7.1.4 另记 I / TP（无公开平台目标，勿伪造） | 同上标准保守 ≤−1.5 dBTP | 视编码 | 每声道/LFE/总混分别量测 |
- 测量命令统一：
```bash
ffmpeg -hide_banner -nostats -i "$F" -af ebur128=peak=true:framelog=quiet -f null - 2>&1
```
解析最终 `Summary:` 的 `I` / `LRA` / `Peak`；`.venv/bin/media loudness "$F"` 可作包装校验（输出 `integrated/range/true peak`）。**不要**对已完成母带调用 `media render --normalize`（单 pass 动态 loudnorm，SOURCE docs/OST-RELEASE + r25 实测）。
- 平台目标只在 profile 明确给出时套用（spotify −14/−1、youtube −14/−1；tiktok/vimeo/x 无目标，不要自创目标）。

### 3.3 增益级、2-pass linear loudnorm、4× limiter（标准顺序）
1. 混音：`amix=inputs=N:normalize=0:duration=longest`，输入先统一 48k float；每个 stem 先做静态增益/高通/限幅，再求和；用 `volume=${G}dB` 将总和提高/降低到可线性归一化的区间（参考 v3：`G = -10.6 - I(sum)`，实测 sum −21.0 → +10.4 dB）。
2. **先限幅/增益级，再 loudnorm**：
```bash
# 4x limiter，limit=0.75 (-2.4988 dBFS); latency=true 修正 +2ms lookahead
volume=${G}dB,aresample=192000,alimiter=limit=0.75:attack=2:release=120:level=false:asc=1:latency=true,aresample=48000
```
   - 测试中默认 `aresample`（swr）给出 WAV −2.5 / AAC −2.4 dBTP，优于本次 soxr 变体（−2.3 / −2.4）；沿用现有 swr 4× 链并加 `latency=true`。
   - 若需额外余量，把 `limit` 降到 0.72（−2.85 dBFS）或目标 TP 取 −2.0。
3. **2-pass loudnorm（linear）**：
```bash
# pass1
ffmpeg -hide_banner -nostats -i staged.wav -af 'loudnorm=I=-14:TP=-1.5:LRA=20:print_format=json' -f null - 2> ln1.json
# pass2：填入 measured_I/TP/LRA/thresh/offset，强制 linear=true
ffmpeg -i staged.wav -af 'loudnorm=I=-14:TP=-1.5:LRA=20:measured_I=...:measured_TP=...:measured_LRA=...:measured_thresh=...:offset=...:linear=true:print_format=json' -c:a pcm_s24le master.wav
```
   - 断言 pass2 `normalization_type == "linear"`；若 `dynamic` 或 output 偏离目标，回到 §3.3.1 重建 staging/limiter，绝不接受动态泵动。
   - 对白短句最终可再做一次静态线性 trim（实测 `vo-h4` 2-pass linear 后 −15.97，trim 到 −16.0 精确值）。
   - 不要使用 `dynaudnorm`/`speechnorm` 作为母带收尾；`acompressor` 仅用于 stem 细节，参数 threshold 是**线性幅度**（0.03 = −30.46 dBFS），不是 dB 数。

### 3.4 对白 / sidechain / 心跳 / 静音洞
- 对白链：`aresample=48000,pan=stereo|c0=c0|c1=c0`（单声道复制保持电平而非 −3 dB），`highpass=f=80`，必要时轻微 `aecho`/压缩；保持 dry；逐句量测到 −16 LUFS 级。
- 对白 keyed sidechain（沿用 v3 数值并记录线性阈值含义）：music `sidechaincompress=threshold=0.03:ratio=5:attack=40:release=450`；ambience `ratio=3:attack=60:release=600`；heartbeat `ratio=2:attack=30:release=400`。
- **对白可懂度门禁：** “No.” 0.9 s 窗 momentary max 减 heartbeat bed（HB stem 经实测 mix gain 缩放）**≥10 LU**；v3 实测 +12.4 LU 短窗 / +10.3 LU 宽窗 74.6–84.3 s；vertical +10.9 LU。复核窗口覆盖 hole 后 74.6→84.3 s。
- **心跳：** 主主题 38 Hz（实测 Welch/FFT 峰 37.0–37.6 Hz，可接受 36–40 Hz）；52→40 bpm；`SY_HB` 78 beats，0.5→103.295 s，重相位在 74.60 s；保留 76/114 Hz 泛音供手机扬声器；用 `work/dawn/v3/edit/build/stems/beats.json` 作为唯一网格源，删除/忽略旧 `work/dawn/v3/audio/beats.json`。
- **数字静音洞（强制样本精确）：** 用 `atrim + anullsrc + concat` 生成精确 1.500000 s（如需 AAC 后 −80 dB 余量则 1.56–1.60 s），**在每个 stem（含 HB）及最终 print 同时施加**；用 `astats` 验证洞口内部 `-inf`，`silencedetect -90dB` 验证 WAV；AAC 后用 `-70dB`（和 `-80dB` 记录）复测。
   - 不可用裸 `volume=0:enable` 在大帧上直接切事件边界；如必须用，先 `asetnsamples=n=64` 或按采样 trim/concat，并断言实际 `silence_start/end` 相对标称误差 ≤1 ms。
   - “No.” 源有 73.5 ms 前导静音；时间表应记录 **audible onset = t0 + 73.5 ms**，并在 hole 末端验证不被切掉；把 hole 结束时间与 “No.” 源 onset 同时写入 gate 输出。
- **AAC/封装后检查：** 用 `-c:a aac -b:a 256k -ar 48000 -ac 2 -movflags +faststart` 封装（v3 实测 242.3 kbps，I −14.0 / TP −2.5）；对最终 MP4 解码流跑 `ebur128`、`silencedetect`、`ffprobe`（codec/48000/2ch/duration）、decode errors，并跑 mono fold：`pan=mono|c0=0.5*c0+0.5*c1,ebur128`，加回 3.01 dB 后 Δ≤3 LU（v3 实测 0.89 LU）。
- **40 秒 / 长片 / 180 h 扩展：** 以 cue/episode 为单元保存 48k/24-bit 母带与 float32 stem bundle；每单元跑同一组门禁；长片另做 30 s 随机窗口/整片 `ebur128` 与 mono fold；不要对 180 h 全片一次性 loudnorm（分段/按场景保持动态，整片只做测量与必要静态增益，INFERENCE）。

### 3.5 空间交付规范（5.1 / 7.1 / 7.1.4 / Atmos）
- **最大本地沉浸式母带：** `48 kHz / 24-bit PCM WAV / 7.1.4 (12ch, mask 0x2d63f)`；其次 `5.1.4 (10ch, 0x2d60f)`、`7.1 (8ch, 0x63f)`、`5.1 (6ch, 0x3f)`；PCM 头为 extensible。
- 用 `pan=7.1.4|FL=...|FR=...|FC=...|LFE=...|BL=...|BR=...|SL=...|SR=...|TFL=...|TFR=...|TBL=...|TBR=...` 或逐 stem 离散渲染；**不要用 `surround` 做最终空间母带**（仅能 5.1/7.1；缺高度；自动化上混是 demo）。LFE 低通/路由显式管理，避免与 FL/FR 低频叠加；高度声道用独立 stem（TFL/TFR/TBL/TBR）而非复制侧面。
- 编码上限必须硬断言：AAC 最多 7.1；FLAC 最多 8ch；Opus 最多 7.1；AC-3/E-AC-3/TrueHD 最多 5.1；永远传显式 `-channel_layout` 并复核 ffprobe `channels/channel_layout`；否则 ffmpeg 可能静默降混（实测 8ch→6ch rc=0）。
- **Atmos：** 本地不可制作合规 Atmos 对象音频（无 JOC/Atmos 元数据、无 ADM/BW64、TrueHD encoder 仅 5.1(side)）；若市场要求 Atmos，只能交付 7.1.4 PCM bed/5.1 stems 给外部合规 Atmos 混音/编码工具，标签不得写 Atmos。双耳/耳机混音可用 `pan` 到 `binaural` 或外部 HRTF；`afir` 可做 IR 卷积（实测 stereo、double precision、IR≤30 s，输出长度=input，混响尾需先 pad）。
- 多声道 loudnorm/limiter 实测保持 5.1/7.1/5.1.4/7.1.4 layout；对多声道 `ebur128`/`loudnorm` 数值按 ffmpeg 权重接受，但影视/空间交付仍应逐声道+LFE 峰值质检，不能只看 integrated（INFERENCE）。
- SoX_ng 仅作独立重采样/转码备份，不用于多声道 WAV 母带（layout 丢失警告）或响度认证（无 R128/true peak）。

---

## 4. 缺口 / 风险（Gaps & Risks）

- **磁盘：** `/fast` 实测仅 **5.1 GB free（Use 100%）**；本 lane 测试目录曾 76 MB，写报告后应清理。母带不得落到 `/fast`（SOURCE Direction Bible §9；INFERENCE 建议所有测试 artifacts 清理）。
- **r25 原件：** `/fast/scratch/dawn-v2/tmp/r25/` 不存在；可执行 provenance 仅存 `work/dawn/v3/edit/audio_mix.sh`、`synth.py`、`build_v3.py`、`gates.py` 与 `docs/recon-v2/25-sound-v2.md`。v4 应固化单一脚本。
- **v3 链缺陷：** limiter 缺 `latency=true`（+2 ms）；`volume=0:enable` 洞非精确样本边界；`T6_HFX` stem 自身 TP +0.5 dBTP；两份 `beats.json` 不一致；“No.”事件标称 73.5 s 而首个 >−90 样本 73.557 s。
- **AAC 洞损耗：** 精确 1.500 s 洞在 AAC @−80 dB 只剩约 1.49 s；仅靠 WAV 测洞会误判；若门禁按 AAC −80 dB ≥1.5 s，必须预留 60–100 ms。
- **WAV 兼容：** 24-bit WAV 是 0xFFFE extensible（音乐平台/旧播放器可能挑剔）；Spotify 路线用 44.1k/24-bit FLAC；纯 WAV 下游需验证。
- **Atmos/工具缺口：** 无 Dolby Atmos encoder/ADM/JOC；无 loudgain/bs1770gain/mediainfo/mkvmerge；SoX_ng 无 LUFS/true-peak 计量。
- **多声道默认降混：** AC-3/EAC-3/TrueHD 在未显式 layout 时静默 7.1/5.1.4→5.1(side)；必须在打包器里断言 layout。
- **单声道折叠：** v3 print stereo −14.0 / mono −17.9 LUFS；修正 +3.01 dB 后仍差 ≈0.89 LU（通过 3 LU），说明低频相位/相关需在 v4 5.1/7.1 转 stereo 时继续监控。

---

## 5. 给 v4 生产的行动建议（按优先级）

1. **固化 `audio_master.py|sh` 共用守门器**（仅建议，不改 repo）：实现 `ebur128` 解析、2-pass linear loudnorm、4× limiter（加 `latency=true`）、精确 `atrim+anullsrc+concat` 洞生成、`silencedetect`/`astats` WAV+AAC 双检、`ffprobe` 格式/声道断言、mono fold、心跳频谱/beat grid、AAC 后 TP/I 门禁；所有产物写 gate JSON。
2. **v4 trailer / episode 统一采用本规范 §3.2–§3.4**：目标 −14±1 / WAV TP≤−1.5 / AAC≤−1.0；DX −16；AAC 256k；洞做 1.56–1.60 s 或 WAV 1.5 s+接受 AAC −70 dB≥1.5 s；修正 v3 的 2 ms limiter 时延与洞边界标记。
3. **修正并审计 stem 层：** `T6_HFX` 等先单独限幅/trim 到 TP≤−1.5 dBTP；保持 `amix normalize=0`；所有 stem 在洞内必须真零；统一使用 `work/dawn/v3/edit/build/stems/beats.json`，弃用旧 `audio/beats.json`。
4. **OST/长片交付：** 48k/24-bit FLAC/WAV 母带 -> Spotify 44.1k/24-bit FLAC（soxr + `flac -t` + `metaflac` 验证 24/44100/2）；保留 OST-04 首 2.33 s/尾 2.99 s 静音；YouTube/平台 wrap 走 256k AAC 并后检；禁止 `media render --normalize` 直接打母带。
5. **空间路线：** 如 v4 要沉浸式，先做 **7.1.4 48k/24 PCM WAV 离散 stem 母带**（`pan` 显式映射，非 `surround` 自动上混）并派生 5.1/7.1 版本；按编码上限分别用 WAV/FLAC/AAC/Opus；**不要宣称 Atmos**，若必须 Atmos 则外接合规 Dolby 工具。多声道母带使用 ffmpeg，不用 SoX 6ch WAV。
6. **磁盘/清理：** `/fast` 只剩 5.1 GB；v4 所有母带放 `/home`（work/out），`/fast/scratch` 仅留小日志；本 lane 测试文件测后清理。

---

## 6. 复现清单（最短）

```bash
# 工具/版本
ffmpeg -version | head -3; sox --version
# v3 现状测量
ffmpeg -hide_banner -nostats -i work/dawn/v3/edit/build/trailer-v3-print.wav -af ebur128=peak=true:framelog=quiet -f null -
ffmpeg -hide_banner -nostats -i work/dawn/v3/edit/trailer-v3-master-1080p30.mp4 -af ebur128=peak=true:framelog=quiet -f null -
.venv/bin/media loudness work/dawn/v3/audio/stems/vo-h4-v3.wav
# 小 stem 测试与预言（详见各节命令；本次临时输出位于 /fast/scratch/dawn-v4/tmp/ReconAudioMaster，测后清理）
```

**安装/更新记录：** 无。
