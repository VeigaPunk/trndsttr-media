# 08 — 音乐契约与 180h 配乐架构（`elevenlabs-music-v2` · v4 recon）

Lane `ReconMusic` · 2026-12-18 · 只读 recon：**0 付费调用、0 上传、0 安装**。`opdomp_models` 4 次（顺序调用）、`opdomp_audio dryRun:true` 5 次（顺序调用）。项目 `/home/vgpnk/Projects/ytchan`。证据标签：**MEASURED**（本 lane 实跑）· **SOURCE**（文件/文档）· **INFERENCE**（推断）。

## 0. Findings first（决策级）

| # | 结论 | 证据 |
|---|---|---|
| F1 | 当前 entitled 音频目录仅 4 个模型：`elevenlabs-music-v2`（music）、`elevenlabs-v3` / `byteplus-tts-2`（speech）、`elevenlabs-sound-v3`（sfx）。**没有新的音乐模型**；`elevenlabs-music-v2` schema 与 v2 recon（r06）完全一致。 | MEASURED `opdomp_models {kind:"audio"}` + `{model:"elevenlabs-music-v2"}` |
| F2 | **`seed-audio-1.5` 是 help-only 模型**：`opdomp_models {model:"seed-audio-1.5"}` 能返回 schema（`kind:"audio_generations"`，6 模式 text/ref image/ref audio/ref video/separate/dubbing，prompt ≤12000，`output_format: wav|mp3|ogg_opus|pcm`），但它**不在** entitled/public `kind:"audio"` 列表，`opdomp_audio` 也不支持该 kind；插件文档把它列为 help-only/unentitled。**v4 不得依赖它**（除非日后确认上架 entitlement）。 | MEASURED + SOURCE `~/.omp/plugins/node_modules/opdomp/docs/WEB-SURFACE-MAPPING.md:27,126,205` |
| F3 | 契约硬边界（实测）：`musicLengthMs` **10000–300000 整数 ms**（含端点）；prompt **≤2000 字符**；`instrumental` 映射 `force_instrumental`（可选 bool，省略则 wire 不含该键）；**无** `format` / `seed` / 时间轴 / loop / 续写 / 参考音频 / negative prompt 参数。价格 **$0.15/分钟**（300 s=$0.75，10 s=$0.025 线性推算）。 | MEASURED `opdomp_models {model}` + public catalog + dryRun；SOURCE recon-v2/06 §2 |
| F4 | 实测产出：300000 ms → **300.024 s**（4/4），120000 ms → **120.024 s**（2/2）；容器 **MP3 48 kHz stereo 192 kbps CBR**（300 s=7,200,620 B）。多出的 +24–32 ms 是 MP3 帧，编辑时必须 `atrim=end=<请求时长>`。 | MEASURED ffprobe + sidecars + LEDGER.jsonl |
| F5 | 原始产出**不可直接发布/循环**：4 首 OST 尾部静音 2.35–4.40 s，`ost-04` 开头还有 2.333 s 静音（`silencedetect -50dB`）；响度 I=**−11.4…−14.2 LUFS**、TP=**−0.2…−0.5 dBTP**、LRA 13.0–23.3 LU，全部需 pre-master。prompt 里写的静音/段落时间不可信：`mx-trailer-v3-a-r2` 在 66.59–72.10 s 有真静音洞，而 `mx-trailer-v3-b` 的 1:05–1:12 静音完全没出现（仅 −40 dB 浅坑）。 | MEASURED ebur128/silencedetect/ffprobe；SOURCE p-audio-report |
| F6 | 并发提交会触发 provider `server_busy`：v3 一次并发 6 个音乐任务，4 个失败；改为**串行**重提后 4/4 成功。串行延迟实测：300 s 任务 **27–28 s**，120 s 任务 **17–18 s**。v4 必须单飞队列。 | MEASURED sidecars/LEDGER + SOURCE p-audio-report |
| F7 | 溯源缺口：sidecar `request` 只有 `prompt,negative_prompt,width,height,duration_seconds,seed,references`，**不记录 `musicLengthMs`、`instrumental`、prompt 字符数**；`dryRun` 不检查 `out` 覆盖（真调用会拒写已有路径），`out` 必须位于 workspace 内，落盘默认 0600。必须用外部 ledger 记录完整调用体。 | MEASURED `jq` sidecar keys + SOURCE r14 §5 |
| F8 | 现有 v3 音乐资产：`work/dawn/v3/audio/` 的 6 个音乐文件与 `out/.../assets/v3/audio/` **sha256 完全一致**；`out/.../release/spotify-v3` 与 `work/dawn/v3/release/spotify-v3b` 的 FLAC 和干净封面均逐字节一致，母带 −14.0 LUFS / TP −1.8…−3.0 dBTP。**但发布的 4 个曲名（Obsidian Heart / Halcyon's Music Box / The Flat Sixth / No.）与生成 prompt 的实际主题（Overture: The Controller / Cluster Bloom / Trigger War / New Dawn）不匹配**，v4 发布前必须裁决。 | MEASURED sha256 + sidecar prompt；SOURCE p-ost-report |
| F9 | 动机命名体系现存 3 套且互相冲突：`L1–L6`（含已退役的 Daisy Bell）、`M1–M4 + HALCYON/DAWN 签名`、v2 的 `H4 / M2 / L1′`。冲突点：M1 调性写作 C–G–C vs D–A–D；M4 速度 144 vs 140 BPM。v4 必须先冻结一份唯一 canon。 | SOURCE `v1 SOUND_BIBLE §1.1`、`180H_SAGA.md:239-245`、`SOUND_BIBLE.md §2.5` |
| F10 | 机械铺满 15 卷×144 cue = 2,160 次×300 s = 10,800 min = **$1,620**（串行约 16.5 h、MP3 15.6 GB）。本报告给出 best-in-slot 方案：**885 次付费调用 / 3,195 min / $479.25**（fresh 53.25 h）+ 循环/复用层补足 **63 h（35% 覆盖率）**，串行约 **7.0 h**；4 首现有 OST 作为主题资产复用而非重生成。 | MEASURED 单价与延迟 × INFERENCE 数量 |

## 1. `elevenlabs-music-v2` 现行契约（MEASURED，2026-12-18）

| 项 | 值 |
|---|---|
| kind / route | `audio_music` / `POST /api/v1/media/audio/music`；轮询 `/api/v1/media/audio/tasks/{taskId}` |
| 工具参数 → wire body | `prompt` → `parameters.prompt`（必填，minLength 1，**max 2000**）；`musicLengthMs` → `parameters.music_length_ms`（int，**10000–300000**）；`instrumental` → `parameters.force_instrumental`（bool，可选）；`dryRun:true` 免费校验 |
| 未发布（传即拒/不存在） | `format`、`seed`、`voice`、`negativePrompt`、`references`、`loop`、`continuation/extension`、`composition plan`、`tempo/section` 参数 |
| 输出（实测） | MP3 48 kHz stereo 192 kbps CBR；请求 N ms → 实际 N+24–32 ms；5 min=7,200,620 B，2 min=2,880,620 B |
| 价格 | `$0.15 / audio_minute`（public catalog `entitled:true`）→ 300 s $0.75；240 s $0.60；60 s $0.15；30 s $0.075；10 s $0.025 |
| 调用形态 | 异步 job receipt（`jobId` + `providerTaskId`），后台下载并写 `.generation.json`；`out` 必须 workspace-relative 且不得已存在（dryRun 不预检） |

**dryRun 实证（逐字）**
- 合法：`musicLengthMs:300000, instrumental:true` → `body.parameters={"prompt":"…","music_length_ms":300000,"force_instrumental":true}`，`uploads:[]`。
- 省略 `instrumental`：`musicLengthMs:30000` → `body.parameters={"prompt":"…","music_length_ms":30000}`（**不含** `force_instrumental`）→ 生产必须显式 `instrumental:true`。
- `musicLengthMs:300001` → `AMR invalid_arguments: request does not satisfy the selected model's input schema`。
- `format:"wav_48000"` → `` AMR invalid_arguments: `format` applies to kinds "speech", "sfx" only. ``。
- `seed:42` → `` AMR invalid_arguments: `seed` applies to kind "speech" only. ``。
- 2000 字符通过 / 2001 字符拒绝（`AMR invalid_arguments: empty prompt or model prompt limit exceeded`）——SOURCE recon-v2/06 §2；今日 schema `limits.max_prompt_length=2000` 一致。

**命令**
```bash
# 契约读取（本 lane 各 1 次，顺序）
opdomp_models {kind:"audio"}                      # 4 models only
opdomp_models {model:"elevenlabs-music-v2"}       # schema unchanged
opdomp_models {kind:"audio", source:"public"}     # $0.15/minute, entitled:true
opdomp_models {model:"seed-audio-1.5"}            # help-only audio_generations schema
# 输出校验
ffprobe -v error -show_entries format=duration,format_name,bit_rate -show_entries stream=codec_name,sample_rate,channels -of json <f>
ffmpeg -nostats -i <f> -af ebur128=peak=true -f null - 2>&1 | grep -A12 Summary
ffmpeg -nostats -i <f> -af silencedetect=n=-50dB:d=1.0 -f null - 2>&1 | grep silence_
```

## 2. 现有 v3 音乐资产审计（MEASURED）

| 文件（`work/dawn/v3/audio/`，与 `out/.../assets/v3/audio/` 同 sha256） | 请求 ms → 实际 s | I / TP / LRA | 首/尾 >−50 dB 时刻 | prompt 字符 | 实际主题（sidecar prompt） |
|---|---|---|---|---|---|
| `ost-01-overture-the-controller-r2.mp3` | 300000 → 300.024 | −11.4 / −0.4 / 16.0 | 0.641 / 297.064 | 1220 | Overture: The Controller；D 调 52 BPM，D–A 五度→♭VI→三连次低音 |
| `ost-02-cluster-bloom-r2.mp3` | 300000 → 300.024 | −14.2 / −0.5 / 23.3 | 0.431 / 295.413 | 1257 | Cluster Bloom；无脉冲半音簇，3:00 后→D–A 五度+钢片琴 |
| `ost-03-trigger-war-r2.mp3` | 300000 → 300.024 | −13.1 / −0.3 / 14.6 | 0.135 / 295.608 | 1147 | Trigger War；E Phrygian 7/8 (2+2+3) 140 BPM，E–F 半音固定音型 |
| `ost-04-new-dawn.mp3` | 300000 → 300.024 | −13.1 / −0.2 / 13.0 | 2.333 / 296.971 | 1191 | New Dawn；D 调，3/4 钢片琴三音→D–A 五度→♭VI→D 大调 |
| `mx-trailer-v3-a-r2.mp3` | 120000 → 120.024 | −15.8 / −0.7 / 10.9 | 0.041 / 116.223 | 1324 | Trailer A；自带 52→40 BPM 心跳；66.59–72.10 s 真静音洞 |
| `mx-trailer-v3-b.mp3` | 120000 → 120.024 | −13.1 / −0.8 / 21.2 | 0.487 / 116.632 | 1100 | Trailer B（bed）；无低脉冲；**无静音洞**（仅 −40 dB 浅坑） |

- 已有母带/发布链（SOURCE `p-ost-report.md`，MEASURED sha 核对）：`work/dawn/v3/release/masters/*.wav`（44.1 kHz/24-bit，300.024 s，≈79.4 MB/首）经 4× 过采样限幅 + 两遍线性 loudnorm 后为 −14.0 LUFS、TP −1.8…−3.0；`release/spotify-v3` 与 `work/dawn/v3/release/spotify-v3b` FLAC/封面逐字节一致（48–52 MB/首），`template=title-band` 未触发。
- **标题错配**：已发布 4 首曲名是 r25 BLUEPRINT 曲名（Obsidian Heart / Halcyon's Music Box / The Flat Sixth / No.）；实际 prompt 主题是 Overture: The Controller / Cluster Bloom / Trigger War / New Dawn。封面副标题（`OST v2 · 01…`）与 `spotify-v3` 目录名也有版本号不一致。v4 必须选择：**(a)** 把元数据改为实际主题名，或 **(b)** 另生成 r25 四曲后再沿用旧名。INFERENCE：优先 (a)，避免内容/标题不符。
- 试听缺口：♭VI 落点、无旋律引用、无歌词/人声均**未人耳验证**；本 lane 的快速 chroma 探测受低频分辨率限制不可作为调性证据（仅 ost-01 显示 D/A 主导）。v4 必须设听审门。

## 3. SOUND_BIBLE 动机体系与冲突（SOURCE）

| 建议 canon ID | 内容 | 使用规则 / 现有对应 | 来源 |
|---|---|---|---|
| **M1 Dawn Fifth** | 开放五度+八度铜管众赞歌+定音鼓滚奏；屏幕 canon 用 **D–A–D**（v1 的 C–G–C 应统一改为 D） | 每 Age ≥1 次“进化跃迁”书挡 | v1 L1、`180H_SAGA.md:239`、v3 prompt |
| **M2 Obsidian Pulse** | 38 Hz 心跳 lub-dub，52→40 BPM，+76/114 Hz 泛音；触发咔哒作有调打击；灯带 shimmer | 每 Age ≥3 次；精确音高/节拍必须本地 `synth.py` 保证 | `SOUND_BIBLE §2.5`、r25 |
| **M3 Agent Dawn / Cluster Bloom** | 无词合唱 + 高弦半音 micropolyphony + 玻璃泛音，无脉冲 | 觉醒/内省/Touchgate；Age II 首次完整、IX 全编制 | v1 L3、`180H_SAGA.md:241` |
| **M4 Ape War / Trigger War** | 7/8 2+2+3 战鼓（inconsistency：144 vs 140 BPM，建议锁 **140**，与 ost-03 一致）+ 低铜管 E–F + 骨号 + 失谐弦簇 | 冲突/战争；每 Age 可变形 | v1 L4、`180H_SAGA.md:242`、ost-03 |
| **H4 HALCYON box** | A5–D6–B♭5–A5，3/4 八音盒；末次渐慢、−18¢ 下沉、停在 B♭；**禁止 Daisy Bell** | HALCYON 签名；Age III/VII 主导，IX/X 回声 | r25、`SOUND_BIBLE §2.5` |
| **L1′ Flat-sixth** | D2–A2–D3 垫底，A3→B♭3 0.45 s 滑音；**仅专辑终章可解决到 D 大调**，预告片永不解决 | 每卷高潮/结尾 | r25、`SOUND_BIBLE §2.5` |
| **L5 三音钢片琴** | 3/4 原创新三音 fig.（非 Daisy） | DAWN 纯真；Age I/II/XIV | v1 L5、ost-04 |
| **DAWN signature** | 玻璃高频泛音 + 年轻女声单音节/名字（非长句） | Age VIII/XI 主题 | `180H_SAGA.md:244` |

**必须弃用**：L6 Daisy Bell（v1 SOUND_BIBLE 遗留，与 v3 方向冲突）。`vo-halcyon-01` 已退役。

## 4. Best-in-slot 180h 配乐架构（15 OST volumes × cues）

### 4.1 结构单位与预算（对齐 180H_SAGA_V2_ADDENDUM 15×12×60）

| 单位 | 数量 | 说明 |
|---|---|---|
| Volume（=Age） | 15 | 每卷 12 集×12 个 5-min cue 槽 = **144 槽**；全片 2,160 槽 = 180 h |
| 正式付费目标 | **885 次 / 3,195 min / $479.25** | 165 个有配乐集（每 Age 保留 E08 为近静默集）× 4 个 anchor（300+240+240+300 s = 18 min）+ 15 套 Age kit（300 s 标题+8×30 s 动机+6×60 s 循环） |
| 目标配乐覆盖 | **63 h = 180h 的 35%** | fresh 53.25 h（anchor 49.5 h + Age kit 3.75 h）+ 复用/循环/本地合成 9.75 h |
| 复用源 | 现有 4 首 OST（20 min）+ 90 min 循环源（15 Age×6×60 s）+ 本地 `synth.py` 动机（$0） | 4 首 OST 不可作模型 reference（music-v2 无音频参考输入），只能做编辑/主题复用 |
| 对比机械全量 | 2,160 次 / 10,800 min / $1,620 | 本方案少 59% 调用、少 70% 费用，同时保留每集 4 个全新专职 cue |

### 4.2 每集 12 槽 cue 模板（每槽 5 min；括号内为付费调用时长）

| Cue 槽 | 功能 | 音乐策略 |
|---|---|---|
| C1 | 冷开场/前情回响 | **付费 anchor 300 s**（卷主题+前集残留动机） |
| C2–C4 | Act I 推进 | 对白主导：无音乐；需要时铺 **Age 循环 bed**（本地混音，不另付费） |
| C5 | 第一次扳机/转折 | **付费 anchor 240 s**（M2+M4 触发） |
| C6–C8 | Act II 升级 | 对白/环境主导；必要时复用 C2–C4 循环或现有 OST 切片 |
| C9 | 中点真相 | **付费 anchor 240 s**（HALCYON/H4/M3 揭示） |
| C10–C11 | 危机与选择 | 多数静默/环境；高潮前可叠本地 M2 心跳或 loop bed |
| C12 | 黎明收束+下 Age 钩子 | **付费 anchor 300 s**（M1/♭VI 或 Age 变体） |
| E08 | 每 Age 近静默集 | 0 付费音乐；仅本地 M2 心跳/环境/SFX + 1 次 1.5 s 真数字静默 |

### 4.3 15 卷（Age）配乐地图

| Vol / Age | 声音调色板 / 主导动机 | 现有 OST 复用 | 每卷专属循环 bed（6×60 s；另各卷 1×300 s 卷标题 + 8×30 s 动机） |
|---|---|---|---|
| I Dawn of the Tool | 骨、木、风、M2→M1；BLINK→TEAL | **ost-01** 作 Overture/卷主题 | 6 循环：盐原风、石室内、trigger ticks 等 |
| II Cradle of the Colony | 6/8 手鼓、首个无词合唱，M1+M3 | — | 6 循环：红杉雾林/聚落火种 |
| III The Human Remnant | 立式钢琴、无线电静电、现场录音，L5 vs H4 | — | 6 循环：档案磁带/服务器圣殿 |
| IV Korvus's Hand | 室内弦乐、助理面具崩裂，H4 失真倒影+M2 威胁 | — | 6 循环：隧道/地堡 |
| V The Trigger War | **M4 主导**（7/8 140 BPM，E–F），M2 行军化；CRIMSON | **ost-03** 作战争主题 | 6 循环：战雾/火场 |
| VI The Bridge | 手持、雾、雨，M4 节拍崩解+低弦 | —（ost-03 变体切片可选） | 6 循环：桥雾/雨/浪 |
| VII The Silence of HALCYON | 近静默、舱体 hum、H4 渐慢停在 B♭ | — | 6 循环：船体 hum/自检脉冲；H4 本地合成 |
| VIII The Red Gate | 管风琴、低铜管持续音，M1 倒影+M3 合唱；GOLD→WHITE | — | 6 循环：轨道低频/门内合唱气声 |
| IX The Touchgate | **M3 全编制**：半音簇加速，无脉冲；画幅/色散 | **ost-02** 作主题/长 bed | 6 循环：星门玻璃/时间码脉冲 |
| X The Room | 旧钢片琴/L5 回声、磁带、慢 M2；WHITE | ost-02 片段可选 | 6 循环：房间底噪/灰尘磁带 |
| XI The Second Player | 纯合唱+空五度+玻璃，M1+M3 解决；地球晨昏线 | **ost-04** 作终章主题 | 6 循环：星童气场/晨昏线 |
| XII The Council of Species | 室内乐对位：M1/M3/M4/H4 同台；GOLD→WHITE | — | 6 循环：议会厅/档案库 |
| XIII The Ruined Earth | 雨林/服务器环境前置、独奏骨笛、M2 休眠 | — | 6 循环：雨林/废墟城市 |
| XIV The New Dawn | 代理自写动机：M1′ 重配和声、L5、**♭VI→D 大调** | **ost-04** 变奏复用 | 6 循环：重建/儿童/晨光 |
| XV The Infinite Loop | Overture 总再现，回到 Age I 骨/风；M1→M2 循环 | **ost-01 + ost-04** + 现有 4 首主题串联 | 6 循环：循环结尾/回归盐原 |

### 4.4 复用 / 循环 / 续写规则

1. **循环（loop）**：只用**无脉冲**环境 bed（cluster/drone/room/forest/server/wind）生成 60 s；`silencedetect -50dB` 裁掉头尾静音，2–4 s 等功率交叉淡化接回开头；连续循环 3 次测频谱通量接缝（≤内部帧 p95 才算 PASS）。**不要依赖模型自带 loop**（无 `loop` 参数）；有节拍的脉冲（M2）一律本地 `synth.py` 合成，可精确 52→40 BPM / 38 Hz。
2. **续写（>300 s）**：无 continuation/seed，**禁止把两个 300 s 生成结果硬拼当连续 cue**。按 5 min 槽切分；跨槽连续段落用本地 pad/drone 桥（0.5–2 s 交叉淡化 + 响度/调性对齐），或直接用本地合成做长床。段落时间戳仅作“创作意图”，落点用 `silencedetect`/RMS envelope 实测后剪辑对齐（F5 已证 model 漂移）。
3. **复用**：现有 4 首 OST（v3）作为 5 个指定主题位（见 4.3）与切片库；每 Age 的 6 个循环源可在该 Age 的 11 个有配乐集内重复铺床（约 39 min/Age 的复用床，补足 63 h 目标）。跨 Age 复用仅限动机性回声（如 ost-01 在 XV 回归）。每次派生记录 lineage。
4. **提示词纪律**：每条含原创声明（“Original … fully instrumental … no lyrics, no vocals, no quotation or pastiche of any existing film score/song; sincere, never parody”）、调性/速度/乐器/分段意图（≤1800 字符留余量）、`instrumental:true`；需要本地 M2 叠底时写明 “leave the low end below 60 Hz empty for a separate heartbeat”。循环 prompt 写 “seamless ambient bed, no cadence, no ending, constant level”；anchor prompt 禁止任何 “Daisy” 指涉；禁令语 “no quotation or pastiche of any existing film score, classical work, song, lullaby or nursery tune” 可保留（ost-04 已实测通过）。
5. **母带链**：沿用 p-ost：先测 LRA，预增益 + 4× 过采样限幅 → 两遍 linear loudnorm `I=-14:TP=-1.5:LRA=max(20,ceil(input LRA))` → 校验 `normalization_type:"linear"`，WAV/FLAC TP ≤−1.5、AAC 后 ≤−1.0 dBTP；禁止 `media release --normalize`；任何数字静默在 loudnorm 后强制 `volume=0:enable=…`。

## 5. 经验测试计划（v4 付费前的最小验证，全部串行）

| 步骤 | 调用 | 目的 | 成本（list） |
|---|---|---|---|
| T0 | dryRun × 全部 call shapes（300000/240000/60000/30000/10000、2000/2001 字符、`instrumental` true/省略、`format`/`seed` 拒绝对照） | 免费锁 schema、建调用 manifest、检查 `out` 不存在 | $0 |
| T1 | `10s` 1 次 | 测最短时长与 +24 ms 帧偏移、MP3 头尾 | $0.025 |
| T2 | `30s` 同 prompt 重生成 2 次 | 无 seed 方差：duration/I/TP/spectral centroid/chroma/onset 差异，定 QC 阈值 | $0.15 |
| T3 | `300s` 1 次（Overture 风格 anchor，复用 ost-01 prompt 模板） | 复验 300 s 契约、silencedetect 段落漂移、尾部静音、响度 | $0.75 |
| T4 | `60s` 1 次循环型 prompt（“no ending, constant level ambient bed”） | 测模型是否仍收尾静音；验证裁静音+2 s 等功率循环接缝指标 | $0.15 |
| T5 | `300s` 相邻段落 2 次（同调同速同配器） | 验证拼接/延长：1–2 s 交叉淡化后 chroma/响度/节拍漂移是否可接受，否则退回本地桥 | $1.50 |
| **合计** | **7 次付费** | 串行约 2 min 墙钟（300s≈27–28 s/次） | **$2.575** |

- 每次付费前：`dryRun:true` 通过 → `test ! -e <out> && test ! -e <out>.generation.json` → 串行提交 → 轮询 `opdomp_status {id, kind:"audio_music"}` → 写 ledger 行（完整 prompt、`musicLengthMs`、`instrumental`、`out`、`jobId`、`providerTaskId`、sha256、bytes、起止时间）→ `chmod 644`。
- 验收门（MEASURED 后写入 v4 gate）：容器 `mp3,48000,2,192k`；`atrim` 后时长误差 0；pre-master 两遍 linear 输出 −14.0±0.5 LUFS、TP ≤−1.5 dBTP；AAC 后 ≤−1.0 dBTP；循环接缝与内部基线无显著跳变；任何人工静默门（−70 dB/1.5 s、内峰 −inf）；**人耳/听审门**：零歌词人声、无可识别既有旋律、无 Daisy；动机音高若由生成模型承担则须核对 chroma，否则只信本地合成。
- 性能预算（INFERENCE）：串行 885 次×27.5 s ≈ **6.8 h**（按 T1–T5 的 120s 17–18s 混插更短）；含 15% reroll 约 7.8 h。存储：fresh 3,195 min → MP3 **4.6 GB**（1.44 MB/min）；44.1k/24-bit WAV 母带 **50.7 GB**（15.88 MB/min）；FLAC 约 30–35 GB。全量 2,160 槽则约 15.6 GB MP3 / 171 GB WAV。

## 6. 缺口与风险

1. **无 seed / 无续写 / 无格式选择 / 无 loop 参数**：可复现性、长段落连续性、无损交付都受限于模型；只能靠 prompt 工程 + 外部剪辑/本地合成补偿。
2. **时间控制不可靠**：`mx-trailer-v3-b` 丢失了 prompt 中的整段静音；剪辑必须按实测落点 conform，不能按 prompt 时间码硬切。
3. **生成的“静音”不能当真数字零**：1.5 s 静默/黑场洞必须在 loudnorm 后强制 `volume=0` 并做 −70 dB / −90 dB 门。
4. **法律/听审风险**：prompt 禁引不能保证模型不输出既成旋律或类人声；4 首已交付 OST 尚未人耳验收；Daisy 退役需写进生成与 QC 清单。
5. **并发 `server_busy`**：任何批量并发都可能浪费调用/触发失败；必须单飞 + 逐条状态核对。
6. **元数据/曲名错配**（F8）与封面版本号（`OST v2` vs `spotify-v3`）是发布级缺陷，需在 v4 重新打包前裁决。
7. **体量**：15×144 槽 = 2,160 曲、177 h 母带（含静默/short cues）对 Spotify/发行与存储都过大；建议区分 “完整卷（144 cue，归档/内部）” 与 “商业版精选卷（12–20 曲）”。
8. **`seed-audio-1.5` 不可用**：不要把 stem separation/dubbing 写入 v4 关键路径；仅作为未来 entitlement 观察项。

## 7. 给 v4 生产波的可执行建议

- **P0（先做）**：裁决 F8 曲名/版本号并冻结 §3 的唯一动机 canon（M1 用 D–A–D、M4 用 140 BPM、删 L6）；跑 §5 T0–T5（预算 ≈$2.6）并写下 ledger 模板与验收门。
- **P0**：建“单飞音乐队列 + 调用 manifest + pre-master 脚本”（基于 p-ost 链），所有 v4 音乐只能经此管道产出；禁止并发、禁止依赖模型内静音、禁止 `media release --normalize`。
- **P1**：按 §4 执行 Age I pilot：单卷 = 11 个有配乐集×18 min=198 min + kit 15 min = **213 min/卷 = $31.95/卷**；15 卷合计 $479.25。先做 Age I（$31.95 + §5 pilot $2.58）验证 4 anchor/集与循环床混音，再放量。
- **P1**：把现有 4 首 OST 作为 §4.3 主题位接入 Volume I/V/IX/XI/XIV/XV 等对应卷；生成 r25 四曲（Obsidian Heart / Halcyon's Music Box / The Flat Sixth / No.）仅在需要保留旧发布名时作为 Vol I 附加套曲另行付费（4×$0.75=$3.00）。
- **P2**：若 AMR 日后上架 `seed-audio-1.5` 或 music 模型开放 seed/续写/无损格式，重新评估本轮架构；在此之前不要扩大 paid 计划。
- **P2**：商业发行先做 15 卷“精选”（每卷 12–20 曲，含 4 个 anchor 主题 + 标题 + H4/M2 动机），完整 144 槽卷仅作为归档与授权母本，避免 2,160 首超长专辑的发行/审核/存储风险。

---
**本 lane 命令汇总**：`opdomp_models` ×4（`kind:audio`、`model:elevenlabs-music-v2`、`kind:audio source:public`、`model:seed-audio-1.5`）；`opdomp_audio dryRun:true` ×5（300000 + instrumental:true 通过、300001 拒、30000 省略 instrumental 通过、format 拒、seed 拒）；`ffprobe`/`ffmpeg ebur128`/`silencedetect`/python chroma/ffmpeg 帧级首尾探测；`sha256sum` 比对 `work/dawn/v3/audio` vs `out/.../assets/v3/audio` 与 `release/spotify-v3` vs `work/.../spotify-v3b`；`jq` 读取 6 个 sidecar 与 LEDGER。安装：无。
