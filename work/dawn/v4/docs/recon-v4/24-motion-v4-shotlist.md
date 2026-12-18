# 24 — DAWN v4 运动镜头清单（14 shots）：替换 5 个 blocked/重复 beat，重建 110s 电影级 trailer

Lane `ReconMotionV4` · 2026-12-18 · 只读 repo/out/work；零付费生成、零上传；仅写本报告。全部 opdomp 调用串行（同一时刻仅 1 个）：`opdomp_models` 4 次 + `opdomp_video dryRun:true` 27 次（全部 PASS；无上传、无 POST、无落盘，`work/dawn/v4/shots/` 仍为空）。工具安装/更新：无。
标签：**MEASURED**（本 lane 实调） / **SOURCE**（文件/行号/既有报告） / **INFERENCE**（推断/预测）。

## 0. Findings first

1. **v3 病灶（MEASURED，`work/dawn/v3/edit/edl.json`）**：104.2s = motion 47.3s (45.4%) + still 30.9s + card 21.3s + black 4.7s。**5 个 blocked shots**（r28 V3-01 reveal / V3-02 migration / V3-05 bridge war / V3-06 two-hander / V3-08 Second Player，合计 59s）全部未产出（HTTP 402，SOURCE `CRITIQUE_V2.md` / `README.md`）。**重复源**：`01_reveal.mp4` 4 窗共 10.1s、`keyart-01-v2-4k.png` 2 窗 11.0s、`character-dawn-v2-4k.png` 2 窗 14.1s、`monolith1-plate-v3.png` 2.6s（与 01_reveal 同题）——重复/同题画面 37.8s = **36.3%**。
2. **v4 交付**：**14 个运动镜头**（12 个新生成 + V4-05 复用已产出 `v3-04` + V4-07 本地 4K 重渲染），全部进入 110.0s master EDL。master motion = **91.2s (82.9%)**，其中新生成/升级 motion 76.7s (69.7%)，复用 v3-04 9.0s，本地 Touchgate 5.5s；**零 Ken Burns 静帧、零重复源**。另附 52.2s vertical 与 15.0s silent teaser 剪法。
3. **最佳模型分工（MEASURED schema + dryRun）**：
   - **Seedance 2.6 `doubao-seedance-2-6-261215`（4K）** → 6 个史诗/多参考/原生声镜头：V4-02/06/09/10/11/14，共 71s。全目录唯一 4K 视频模型，30 图/10 视频/10 音频/总 50 输入。
   - **Kling 4.5 `kling-4.5-preview`（1080p, 24fps）** → 6 个帧锁定表演/微动作镜头：V4-01/03/04/08/12/13，共 46s（FLF 轨道/硬切/两 plate；i2v 面部微动作）。
   - **V4-05 HALCYON** 复用 `v3-04-halcyon-kling.mp4`（$0；可选 Seedance 2.6 4K 10s 重渲染）；**V4-07 Touchgate** 本地 numpy+ffmpeg 4K 重渲染（$0；JBM 字形只能本地做）。
4. **本 lane 新增 dryRun 证据**：Seedance 2.6 **4K + 21:9 + 3 图 reference + 1 视频 + 1 音频 + omni reference**（V4-06，5 uploads）PASS；**4K + 21:9 + 2 refs + omni + audio:false**（V4-14）PASS；**4K + 21:9 + 1 ref**（V4-09）PASS；**4K + first_frame+last_frame + adaptive + audio:true**（V4-01 备选）PASS；**4K + first_frame + 2 refs + adaptive + audio:true**（V4-02）PASS；**4K + first_frame + adaptive**（V4-05/03 备选）PASS。Kling 8 个配置（FLF 12/10/8/6s、i2v 5/8/12s、t2v 5s 16:9）全 PASS。
5. **成本（INFERENCE；公开价 MEASURED）**：推荐主线 ≈ **$55.5–$83.1**（Kling $10.11 + Seedance 2.6 4K 71s $44.2–$71.8 + 新 plates $1.22）；含 HALCYON 4K 升级 ≈ $61.7–$93.2；Seedance 1080p 降级 ≈ $37.9–$55.5。Reroll ×1.5 → **$83–$125**。串行墙钟 ≈ 50–85 min；≤3 并发 ≈ 20–35 min（MEASURED：Kling 21.5–23.4 s/output-s；Seedance 2.5 10.6 s/output-s；Seedance 2.6 4K 未付费实测，按 20–45 s/output-s INFERENCE）。
6. **先修 4 个 canon/连续性冲突**：(a) **Ring states cut, never cross-fade**（bible §2.2）vs r28 V3-06 prompt “slowly drains teal→crimson”——V4-04 必须单帧硬切/剪辑硬切；(b) KORVUS 露出侧：r26 写 image-left 露出，p-plates 写 “left-eye blank visor, exposed right amber eye”——锁一侧并写入 P7/P8；(c) DAWN v3 plates 的蕨在右肩（镜像；canon 左肩）——flop 或改 canon；(d) `work/dawn/v4/plates/korvus-{head,body}-v4-openai.png`（1672×941，非本 lane 写入，MEASURED `file/identify` + 目视）是有嘴/鼻/耳、人形装甲的猩猩机器人，**off-canon，禁作视频参考**。
7. **G1b**：v3-04 与 v3-07 的 sidecar prompt 含 2 处 homage token（`Kubrick` / `2001: A Space Odyssey`，SOURCE `critique-input.md`）。本报告所有新 prompt 均通过 r19/r20 ban-list（无 `2001|Kubrick|Stargate|Star Child|HAL 9000|Golden Gate|Planet of the Apes|DualSense|PlayStation|Sony|she/her|female|woman|beautiful|elegant|android|humanoid robot`）；复用 v3-04 会保留其 lineage warning，4K 重渲染可清除。

## 1. 替换表：5 blocked + 重复源 → v4

| v3 问题 | v3 证据 | v4 替换 |
|---|---|---|
| V3-01 reveal 未产出（402） | r28 §3 / p-plates | **V4-01** 盐滩 90° 轨道（Kling FLF 12s；Seedance 2.6 4K 备选） |
| V3-02 migration 未产出 | 同上 | **V4-02** 雾中部落迁徙（Seedance 2.6 4K 15s） |
| V3-05 bridge war 未产出 | 同上 | **V4-06** KORVUS 桥战 handheld（Seedance 2.6 4K 21:9 12s + 视频/音频参考） |
| V3-06 two-hander 未产出 | 同上 | **V4-04** 双人手悬环 teal→crimson 硬切（Kling FLF 10s + 本地派生 P6） |
| V3-08 Second Player 未产出 | 同上 | **V4-14** Second Player（Seedance 2.6 4K 21:9 12s） |
| `keyart-01-v2` 2 窗 11.0s（seg 7,21） | edl.json | 由 V4-09 Red Gate、V4-10 Room、V4-11 Tower、V4-14 取代 |
| `character-dawn-v2` 2 窗 14.1s（seg 8,17） | edl.json | 由 V4-03 “No.” ECU + V4-13 DAWN Hero 取代 |
| `01_reveal` 4 窗 10.1s（seg 2,4,5,16） | edl.json | 单镜 V4-01（10.5s）+ V4-04 环变 |
| `monolith1-plate-v3` 2.6s（seg 1） | edl.json | 并入 V4-01 首帧，不再单列 |

## 2. v4 运动镜头清单（14 shots；全部 dryRun PASS，替身见 §5）

| ID | Beat | 时长 | 首选模型 / 参数 | 参考（首/末/ref） | dryRun | 成本 USD | 墙钟（串行） | Fallback |
|---|---|---|---|---|---|---|---|---|
| V4-01 | **Edge-on→frontal reveal**：盐滩 90° 连续轨道，环在末 2s 点亮 | 12s | `kling-4.5-preview`, 1080p, `adaptive`, `watermark:false`, FLF | first **P1**；last **P2**（替身：v1 edgeon + monolith1-plate-v3） | PASS | $2.64 | 258–281s | Seedance 2.6 4K FLF 12s（dryRun PASS；$7.46–$12.13） |
| V4-02 | **Tribe migration in fog**：夜雾桥面，teal 眼环如炬，DAWN 带队 | 15s | `doubao-seedance-2-6-261215`, **4K**, `adaptive`, `generateAudio:true` | first **P3**；refs dawn-head-v3、dawn-body-v3、monolith1-plate-v3 | PASS | $9.33–$15.16 | 5–11 min | Seedance 2.5 1080p 15s adaptive+audio（dryRun PASS；$5.1–$8.5；墙钟~158s） |
| V4-03 | **DAWN “No.” ECU**：眉板收拢、格栅一闪、冠环闪后熄灭 | 5s | `kling-4.5-preview`, 1080p, `adaptive`, i2v | first **P4**（替身 dawn-head-v3） | PASS | $1.10 | 107–117s | Seedance 2.6 4K 5s i2v（dryRun PASS；$3.11–$5.05） |
| V4-04 | **Two-hander ring teal→crimson**：人手+代理手悬环；**单帧硬切** | 10s | `kling-4.5-preview`, 1080p, `adaptive`, FLF | first **P5**；last **P6**（本地 magick 派生；替身 monolith1-plate-v3 + halcyon-eye-v2） | PASS | $2.20 | 215–234s | Seedance 2.6 4K FLF 10s（$6.22–$10.11） |
| V4-05 | **HALCYON slit**：服务器大教堂缓推入横向 crimson 狭缝 | 10.04s | **复用** `work/dawn/v3/shots/v3-04-halcyon-kling.mp4`（kling 4.5, 1080p） | — | — | $0 | 0 | Seedance 2.6 4K 10s first_frame=`halcyon-eye-v2-4k.png`（dryRun PASS；$6.22–$10.11；清 G1b） |
| V4-06 | **KORVUS bridge war**：handheld 车队/部落冲锋，crimson 眼环，whip-pan KORVUS | 12s | Seedance 2.6, **4K**, `21:9`, `generateAudio:true`, omni `reference` | refs **P7**、**P8**、**P9**；video `shot-04-bridge-kling.mp4`（仅地理）；audio `sfx-05-warhorn-stinger.mp3`（替身 dawn plates） | PASS | $9.0–$13.7（含 1080p 视频输入 token≈$1.6） | 4–9 min | Seedance 2.5 1080p 12s 16:9 omni（dryRun PASS；$4.08–$6.82；墙钟 127s MEASURED）；`happywan-prime` 21:9 1080p（$3.36，SOURCE） |
| V4-07 | **Touchgate 4K**：JBM 字形流 slit-scan 走廊，bone/teal/amber/crimson/white | 10s | **本地** numpy+ffmpeg 4K 重渲染（`work/dawn/v3/fx/scripts/touchgate_slitscan.py`） | — | —（无模型） | $0 | ~5.5 min CPU（INFERENCE） | v3 1080p 母版 `touchgate-slit-scan-1080p24.mp4` |
| V4-08 | **Gate eye insert**：单只琥珀孔径眼，虹膜 teal→crimson→white | 5s | `kling-4.5-preview` t2v, 1080p, `16:9` | 无 refs | PASS | $1.10 | 107–117s | `magi-2` 5s 21:9（$0.40；25fps 需 conform，音频强制） |
| V4-09 | **Red gate**：巨环轨道门绕气态巨行星，4:9 黑碑横作门楣，环 crimson→gold→white | 12s | Seedance 2.6, **4K**, `21:9`, `generateAudio:false` | ref **P11**；ref monolith1-plate-v3（替身 monolith1-plate-v3） | PASS | $7.46–$12.13 | 4–9 min | `happywan-prime` 21:9 1080p 12s（$3.36）或 kling t2v 21:9 1080p |
| V4-10 | **The Room**：低光白室/世纪之交儿童卧室，老年 DAWN 书写、退化 DAWN 卧榻、碑在床尾 | 8s | Seedance 2.6, **4K**, `adaptive`, `generateAudio:false`, i2v | first **P12**；ref dawn-head-v3（替身 `white-room-mid-3s.jpg`） | PASS | $4.98–$8.09 | 2.7–6 min | 本地 `white-room-1080p24.mp4` 6s（$0；无卧室陈设） |
| V4-11 | **Tower fall / open hand**：冷却塔顶 gantry 起火，DAWN 拉 KORVUS 前臂，KORVUS 摊开手掌；HALCYON 狭缝熄灭 | 12s | Seedance 2.6, **4K**, `21:9`, `generateAudio:true`, omni `reference` | refs **P10**、**P7**、**P8**、dawn-body-v3（替身 dawn plates） | PASS | $7.46–$12.13 | 4–9 min | Seedance 2.5 1080p 12s 16:9；Kling FLF 8s 特写（$1.76） |
| V4-12 | **KORVUS mask switch**：同构图 顺从 amber 狭缝 → 硬切 烧伤疤痕+暴露眼+crimson 开环 | 6s | `kling-4.5-preview`, 1080p, `adaptive`, FLF | first **P15a**；last **P15b**（替身 dawn-head/body） | PASS | $1.32 | 129–140s | Seedance 2.6 4K FLF 6s（$3.73–$6.07） |
| V4-13 | **DAWN hero**：红木林缓推，眉板/眼睑微表演，冠环脉冲一次 | 8s | `kling-4.5-preview`, 1080p, `adaptive`, i2v | first **P14**（替身 character-dawn-v2-4k） | PASS | $1.76 | 172–187s | Seedance 2.6 4K 8s i2v（$4.98–$8.09） |
| V4-14 | **Second Player**：发光胎儿球体+地球夜缘+低悬巨行星，一人类手一黑曜石手，转头递出空握 | 12s | Seedance 2.6, **4K**, `21:9`, `generateAudio:false`, omni `reference` | refs **P13**、monolith1-plate-v3、dawn-head-v3（替身 dawn-head + monolith plate） | PASS | $7.46–$12.13 | 4–9 min | Kling i2v 12s 1080p adaptive（dryRun PASS；$2.64；258–281s） |

**Prompt/执行要点（全部禁 in-model text；prompt 见 r28/r20/r19 原文并做下列修正）**：
- **V4-01**：r28 V3-01 原文；首/末必须同一盐滩（v1 黑棚替身会造成 shot-02 morph）；最后 2s 闭合环点亮。轨道只此一次，不再在 74.6 复播。
- **V4-02**：r28 V3-02 原文；native foley 留 −18 dB 底 + SFX-04 swarm whisper；L3 cluster pad，不加鼓点。
- **V4-03**：r20 N1–N2：brow plates 收拢 → jaw plate 下降数毫米 → vent grille 闪一次 → crown ring 闪一次熄灭；no lips/mouth/teeth。0.72s `vo-dawn-no-v3` 落格栅闪。
- **V4-04**：把 r28 V3-06 的 “slowly drains from teal through cold white into deep crimson” 改为 **“cuts in a single frame from calm teal to deep crimson; no fade”**；P6 由 P5 经 r28 magick 配方本地派生（免费、像素对齐）；剪辑在变色帧硬切，唯一 drum hit 落切点。
- **V4-05**：复用 v3-04（on-model，MEASURED：连续居中推入、无 morph、无字）；4K 升级 prompt 去掉 “Kubrick symmetry”。
- **V4-06**：r28 V3-05 原文；用 “ruined red suspension bridge”，禁 “Golden Gate”；**全片仅此镜 handheld**（bible §5）；crimson 永不孤立（sodium/steel 同框）。
- **V4-07/08**：Touchgate 4K 重渲染保持 JBM NL 字形与 hue 排程（teal 与 amber 不相邻，无绿）；`fx/README.md` 记 bypass（≥45% <8%L）；eye insert 剪入 1.5s 与走廊排程同步。
- **V4-09**：21:9 4K + `reference` 角色（fixed ratio 合法）；“colossal orbital ring gate of weathered crimson metal around a banded gas giant, black 4:9 slab floating horizontally as a gate lintel, closed ring of light shifting crimson→gold→white”；禁 “Stargate/2001”。
- **V4-10**：P12 首帧 + 缓推；high-key 白室不套 Dawn grade（沿用 fx README）；环纯白。
- **V4-11**：**locked-off / 慢摇，不 handheld**（bible：handheld 只在桥）；DAWN 拉 KORVUS 前臂，KORVUS 另一手摊开；横向 crimson slit 熄灭；native foley 可留低。
- **V4-12**：同构图两 plate 硬切（r20 mask-switch 拍法）；KORVUS open crown arc 永不闭合；plate 不烘 crimson，crimson 为 per-shot state。
- **V4-13**：i2v from P14；uplight 照眉下（r20）；勿直接用 `character-dawn-v2-4k.png` 作首帧（材料像木雕/青铜，r26 F7）；P14 4K 重生成。
- **V4-14**：21:9 4K；foetal orb + Earth night limb + Jupiter low；一人类手、一黑曜石手，皆张开；极慢推入→转头→递出空握；禁 cherubic/religious/“Star Child”。

## 3. v4 EDL（master 110.0s / vertical 52.2s / silent teaser 15.0s）

**Master 110.0s（1920×1080, 30fps；21:9 镜头上下 letterbox 至 2.39:1）**

| # | in–out | dur | 画面 | 声/节奏 |
|---|---|---|---|---|
| 0 | 0.00–1.50 | 1.5 | black | 38Hz 心跳 `•• ••` 单独 |
| 1 | 1.50–12.00 | 10.5 | **V4-01** REVEAL（12s 源；环点亮 ~10.5） | 风/静；ignition #1（click+hum）~10.5 |
| 2 | 12.00–14.00 | 2.0 | card-b `IT WAS NEVER A MONOLITH.` | 心跳 only |
| 3 | 14.00–23.00 | 9.0 | **V4-02** MIGRATION | 雾/脚步/SFX-04；L3 cluster |
| 4 | 23.00–28.50 | 5.5 | **V4-13** DAWN HERO | 红木风；narrator `vo-n4-v3` 可落此 |
| 5 | 28.50–30.50 | 2.0 | card-e HALCYON directive | — |
| 6 | 30.50–39.50 | 9.0 | **V4-05** HALCYON（v3-04 0–9s） | HALCYON `vo-h4-v3` ~33.5；music-box 极低 |
| 7 | 39.50–48.00 | 8.5 | **V4-04** TWO-HANDER（10s 源；**46.0 硬切 crimson**） | 呼吸/伺服；**唯一 drum hit 46.0**；ignition #2 |
| 8 | 48.00–50.50 | 2.5 | **V4-12** KORVUS MASK（amber 1.2s → 硬切 scarred 1.3s） | 干 trigger tick |
| 9 | 50.50–60.00 | 9.5 | **V4-06** BRIDGE WAR（12s 源；KORVUS whip-pan） | native foley + warhorn；`vo-k4-v3`；**60.0 硬切静音** |
| 10 | 60.00–63.20 | 3.2 | **V4-03** “No.”：60.0–61.55 pre-roll（**digital silence 1.55s**）→ **61.55 “No.”**（0.72s）→ 63.2 静止 | G6：hole ≥1.5s ≤−70dBFS（留 0.05s 余量）；`vo-dawn-no-v3` 61.55（≥bed +10 LU） |
| 11 | 63.20–70.20 | 7.0 | **V4-07** TOUCHGATE（5.5s）+ **V4-08** GATE EYE（1.5s 插于 68.7–70.2） | 无拍 cluster 渐强；无 native audio |
| 12 | 70.20–75.70 | 5.5 | **V4-09** RED GATE（12s 源） | 合唱 cluster；gold→white 落点 |
| 13 | 75.70–79.70 | 4.0 | **V4-10** ROOM（8s 源；或本地 white-room 6s） | 处理后耳语/铅笔声；极静 |
| 14 | 79.70–87.70 | 8.0 | **V4-11** TOWER FALL / OPEN HAND（12s 源） | 火/风/钢索；HALCYON 熄；无 VO |
| 15 | 87.70–96.70 | 9.0 | **V4-14** SECOND PLAYER（12s 源；空握递向镜头） | 真空→celesta→gold/white 和弦 |
| 16 | 96.70–100.60 | 3.9 | card-c TITLE | ignition #3 + braam 96.70；H4#3 止于 B♭ |
| 17 | 100.60–102.90 | 2.3 | card-d `AGE I` | — |
| 18 | 102.90–105.90 | 3.0 | card-f `PAIRED.` | H4 余音 |
| 19 | 105.90–110.00 | 4.1 | end slate + synthetic-media disclosure | 0.5s fade-in；末 1.91s 静默 → 末尾 |

合计 **110.0s**（v3 门 100–110 ✓）；最长静态卡 3.9s（<4s freeze 门）；motion 91.2s = **82.9%**；无重复源、无静帧（cards/end slate 除外）。三次 ignition：V4-01 点亮 ~10.5、V4-04 snap 46.0（兼唯一 drum hit）、card-c 96.70。

**Vertical 52.2s（1080×1920, 30fps）**：V4-01 0–8.0 → V4-02 8.0–12.0 → V4-05 12.0–16.0 → V4-04 16.0–21.0（snap 20.0）→ V4-06 21.0–27.0 → V4-03 27.0–30.2（silence 27.0–28.55，“No.” 28.55）→ V4-07/08 30.2–34.2 → V4-09 34.2–37.7 → V4-11 37.7–41.2 → V4-14 41.2–45.2 → card-c 45.2–48.2 → end slate 48.2–52.2（4.0s，原生 9:16 排版）。均在 45–55s 门内。

**Silent 15.0s teaser（无 VO/配乐；可留 38Hz 心跳或全静音）**：V4-01 0–3.5（edge-on→frontal，环亮 3.0）→ V4-04 3.5–5.5（snap 5.0）→ V4-06 5.5–8.0（KORVUS whip-pan）→ V4-11 8.0–10.0（拉手/摊掌）→ V4-14 10.0–12.5（空握递出）→ card-c 12.5–15.0（静默标题）。补上 v3 “NOT PRODUCED” 的 15s 静音 teaser。

## 4. 必需 plates（新 P1–P15 + 既有复用）

新 plates 全部 4K、16:9 或 21:9；**Seedance 2.6 图上限 30 MiB**；若回灌 nb3 需 ≤15 MiB（存 JPEG）。环境/21:9 用 `nano-banana-3` 4K（$0.113；16:9@4K=5440×3060，21:9@4K 像素未实测），角色/手/室内 16:9 用 `gpt-image-2.6-sunburst` high 4K（$0.053；3840×2160 PNG 4.9–13.9 MB MEASURED）。`gpt-image-2.6-flare` 与 sunburst 同价同 schema，不更优；seedream 5.x 最高 2K/3K，仅可做 $0.018 预演。

| Plate | 文件（建议 `work/dawn/v4/plates/`） | 模型/规格 | 成本 | 用于 | 依赖 / gate |
|---|---|---|---|---|---|
| P1 | `saltflat-edgeon-v4.jpg` | nb3 16:9 4K | $0.113 | V4-01 first | 1:9 盐滩 edge-on（w/h 0.10–0.12）；禁双读控制器特征 |
| P2 | `saltflat-frontal-v4.jpg` | nb3 16:9 4K edit | $0.113 | V4-01 last | 依赖 P1 + monolith1-plate-v3；同盐滩/太阳/地平线；4:9（h/w 2.10–2.40），闭环 |
| P3 | `migration-fog-bridge-v4.jpg` | nb3 16:9 4K edit | $0.113 | V4-02 first | 依赖 dawn-head/body-v3；夜雾桥面、on-model 部落、DAWN 领头、teal 眼环；禁地标名 |
| P4 | `dawn-no-ecu-v4.png` | sunburst 16:9 4K edit | $0.053 | V4-03 first | 依赖 dawn-head-v3；近黑 uplight、split brow、格栅、无嘴/无鼻/无耳 |
| P5 | `twohander-ring-teal-v4.png` | sunburst 16:9 4K edit | $0.053 | V4-04 first | 依赖 monolith1-plate-v3 + engineer-jonah-v3 + dawn-body-v3；teal 环、人手 5 指左、黑曜石 4 指手右、悬停 |
| P6 | `twohander-ring-crimson-v4.png` | 本地 magick（r28 配方） | $0 | V4-04 last | 由 P5 派生；hue 仅环区偏移；像素对齐 |
| P7 | `korvus-head-v4.png` | sunburst 16:9 4K edit | $0.053 | V4-06/11/12 refs | 依赖 dawn-head-v3；3 视图；锁定露出侧；无嘴/无鼻/无耳；open crown arc；无 crimson 烘入 |
| P8 | `korvus-body-v4.png` | sunburst 16:9 4K edit | $0.053 | V4-06/11 refs | 依赖 P7 + dawn-body-v3；~1.9m、长臂、开环；疤/铆接替板 |
| P9 | `bridge-war-ranks-v4.jpg` | nb3 21:9 4K edit | $0.113 | V4-06 ref | 依赖 P7/P8 + dawn-body；雾中红色悬索桥三平面冲锋、KORVUS 领头；禁地标名 |
| P10 | `tower-fall-v4.jpg` | nb3 21:9 4K edit | $0.113 | V4-11 ref | 依赖 P7/P8 + dawn-body + monolith1-plate-v3；冷却塔 gantry、拉手、crimson 狭缝 |
| P11 | `red-gate-v4.jpg` | nb3 21:9 4K edit | $0.113 | V4-09 ref | 依赖 monolith1-plate-v3；巨环门+气态行星+横置碑；ring crimson→gold→white |
| P12 | `room-white-v4.png` | sunburst 16:9 4K edit | $0.053 | V4-10 first | 依赖 dawn-head/body-v3 + monolith1-plate-v3；白室/儿童卧室、老年+退化 DAWN、白环碑 |
| P13 | `second-player-earth-jupiter-v4.jpg` | nb3 21:9 4K edit | $0.113 | V4-14 ref | 依赖 monolith1-plate-v3 + dawn-head-v3；foetal orb、Earth night limb、Jupiter、一人类手一黑曜石手；黑≥45% |
| P14 | `dawn-redwoods-hero-v4.png` | sunburst 16:9 4K edit | $0.053 | V4-13 first | 依赖 dawn-head/body-v3；红木林、眉下 uplight、冠环；蕨手性先锁 |
| P15a/b | `korvus-mask-amber-v4.png` / `korvus-mask-scarred-v4.png` | sunburst 16:9 4K edit ×2 | $0.106 | V4-12 first/last | 依赖 P7；同构图两态；amber 狭缝 vs 疤痕+暴露眼+crimson 开环；不烘红 |

**新 plates 合计：nb3 4K ×7 = $0.791 + sunburst 4K ×8 = $0.424 = $1.215**（P6 本地 $0；可选 P11/P13 升 8K 各 +$0.227 → $1.67）。Gate：G-bytes ≤30 MiB；G-text 无字；G2 比例/闭环/双读；G4 黑≥8%（P13 ≥45%）；G5 hero D50 ≥35。
**既有复用**：`assets/v3/plates/dawn-head-v3.png`、`dawn-body-v3.png`、`engineer-jonah-v3.png`、`monolith1-plate-v3.png`（front 2.09 / edge 0.095 边缘 FAIL，仅作 design ref；P1/P2 重锁）；`assets/images/character-dawn-v2-4k.png`（禁直接首帧，材料偏青铜/木雕）；`out/dawn-of-the-planet-of-the-agents-v1/assets/images/halcyon-eye-v2-4k.png`（8.2 MB，HALCYON 4K 升级用）；`work/dawn/v3/fx/frames/white-room-mid-3s.jpg`（V4-10 替身）；`out/.../assets/video/shot-02-reveal-kling.mp4` / `v1/assets/video/shot-04-bridge-kling.mp4`（仅地理视频参考，off-model 机器人不可作角色）。
**注意**：`work/dawn/v4/plates/korvus-{head,body}-v4-openai.png`（1672×941，非本 lane 写入）off-canon（有嘴/鼻/耳、人形装甲），需按 P7/P8 重生成。

## 5. 实测证据（命令/结果摘要）

- **`opdomp_models`（4 次，串行，MEASURED）**：① `{kind:"video"}` → 10 entitled 模型（新增 `doubao-seedance-2-6-261215`）；② `{kind:"video",source:"public"}` → 价格：Seedance 2.6 `$3.2–$12.8/1M tokens`（`4k/false $5.2`、`4k/true $3.2`、`1080p/false $12.8`、`1080p/true $7.7`）；Seedance 2.5 `$6.4–$11.7`；kling `$0.2198/s` 1080p；happywan-prime/wan3.0-prime `$0.28/s` 1080p；magi-2 `$0.08/s`；wan-2.7 `$0.15/s`；happywan/wan3.0 `$0.165025/s`；③ `{model:"doubao-seedance-2-6-261215"}` → duration 4–30、res `720p|1080p|4K`、ratio 7 值、images≤30（first_frame|last_frame|reference）、videos≤10、audios≤10、总输入 50、omni auto|reference|edit|extend、generateAudio、无 seed/watermark/negative；④ `{model:"kling-4.5-preview"}` → 3–45s、`1080p|480p`、≤2 图（first_frame|last_frame，role 必填）、watermark、无 audio/seed/ratio-with-frames 限制确认。
- **`opdomp_video dryRun:true`（27 次调用，覆盖 18 个最终镜头/备选配置 + 时长校验，全部 PASS，MEASURED）**：关键返回 body：
  - `v4-01-kling`: `model=kling-4.5-preview dur=12 res=1080p ratio=adaptive imgs=2 uploads=2`
  - `v4-01-seedance26-4k`（直接调用）: `model=doubao-seedance-2-6-261215 dur=12 res=4K ratio=adaptive audio=true imgs=2`（first+last）
  - `v4-02-seedance26-4k`: `dur=15 res=4K ratio=adaptive audio=true imgs=3`（first+2 ref）
  - `v4-03-kling`: `dur=5 res=1080p ratio=adaptive imgs=1`；`v4-03-seedance26-4k`: `dur=5 res=4K ratio=adaptive audio=false imgs=1`
  - `v4-04-kling`: `dur=10 res=1080p ratio=adaptive imgs=2`
  - `v4-05-seedance26-4k`: `dur=10 res=4K ratio=adaptive audio=false imgs=1`
  - `v4-06-seedance26-4k`: `dur=12 res=4K ratio=21:9 audio=true imgs=3 vids=1 auds=1 omni=reference uploads=5`
  - `v4-08-kling`: `dur=5 res=1080p ratio=16:9 imgs=0`
  - `v4-09-seedance26-4k`: `dur=12 res=4K ratio=21:9 audio=false imgs=1`
  - `v4-10-seedance26-4k`: `dur=8 res=4K ratio=adaptive audio=false imgs=2`（first+ref）
  - `v4-11-seedance26-4k`: `dur=12 res=4K ratio=21:9 audio=true imgs=3 omni=reference`
  - `v4-12-kling-6s`: `dur=6 res=1080p ratio=adaptive imgs=2`；`v4-13-kling-8s`: `dur=8 … imgs=1`（i2v）；`v4-14-kling-12s`: `dur=12 … imgs=1`（i2v）
  - `v4-14-seedance26-4k`: `dur=12 res=4K ratio=21:9 audio=false imgs=2 omni=reference`
  - fallback：`v4-02-seedance25`（15s 1080p adaptive audio imgs=1）PASS；`v4-06-seedance25`（12s 1080p 16:9 audio imgs=1 vids=1 auds=1 omni=reference）PASS；`v4-14-kling-12s` 见上。
- **替身声明**：dryRun 的引用路径均为工作区既有文件（v1 `monolith-edgeon-saltflat-4k.png` / `halcyon-eye-v2-4k.png`、v3 dawn plates、`shot-04-bridge-kling.mp4`、`sfx-05-warhorn-stinger.mp3`、`white-room-mid-3s.jpg`），仅验证 schema/大小/角色；**真实 plates 生成后，付费当天必须用真实路径重跑同配置 dryRun**。`work/dawn/v4/shots/` 在全部 dryRun 后仍为 0 文件（MEASURED `ls -la`）。
- **成本公式（SOURCE peer 04 §5）**：`tokens ≈ (输入视频秒+输出秒)×W×H×fps/1024`；16:9 24fps 下 1080p=48,600 tok/s、4K=194,400 tok/s。12s 4K text-only = 2,332,800 tok → `$12.13`（false $5.2/M）或 `$7.47`（true $3.2/M）；15s 4K = $15.16/$9.33；10s = $10.11/$6.22；8s = $8.09/$4.98；5s = $5.05/$3.11。`false/true` 语义 catalog 未定义，按 peer 04 推定为“无/有视频输入”。Kling 46s = $10.11。**首笔付费 Seedance 2.6 必须核对账单 usage**（sidecar/status 不暴露 token/cost，v3 已证实）。

## 6. 延迟、并发与连续性

- **延迟（MEASURED/SOURCE + INFERENCE）**：Kling 10s 实测 215s（v3-04，21.4 s/s）与 207–275s（r28，均 23.4 s/s）→ 46s 主镜串行 989–1076s（~16.5–18 min）。Seedance 2.5 12s 实测 127s（10.6 s/s）；Seedance 2.6 4K 未付费实测 → 按 20–45 s/s INFERENCE，71s 串行 1420–3195s（~24–53 min）。Touchgate 4K ~5.5 min CPU（1080p 1m22s ×4）。Plates ~5–10 min（sunburst 实测 48–181s/张，nb3 4K ~69s/张）。**≤3 并发（MEASURED 安全，r28）；总并发墙钟 ≈ 20–35 min**（不含 reroll/队列）。
- **连续性**：无 seed/negative prompt（全视频模型）；靠 plates 与视频参考。Seedance 2.6 可一次喂 14 张 golden plates + 1 视频参考（≤30 图/总 50），显著强于 v3；Kling 仅 2 帧参考。Ring 语法：Monolith/DAWN/部落闭环；KORVUS 开弧缺口；HALCYON 横向 crimson 狭缝；ring 状态 **cut 不 cross-fade**；crimson 永不孤立；一帧一 accent；ring hue 禁 215–235° 高饱和；Dawn grade（hald-dawn）先于交付，≥45% <8%L 帧 bypass；handheld 仅 V4-06；in-model 无字（Touchgate JBM 与所有 cards 本地）。DAWN 蕨手性、KORVUS 露出侧在 P7/P8 生成前一次锁死。
- **诚实声明（G8）**：Seedance 2.6 4K 仅 dryRun 验证，**真实输出像素/编码/帧率/时长/是否加水印未付费实测**；在付费探针确认前不得对外写 “native 4K”，bible §5/§9.2 的 “1080p ceiling / No native 4K” 与 Seedance 2.5 旗舰表待实测后更新；`/fast` 仅 ~5.5G free（peer 04），4K 母版写 `/home` 的 `work/dawn/v4/`，勿把 >50MB 文件放 `/fast`。

## 7. 建议（v4 制作波次，按序）

1. **先付费探针 1 条**：Seedance 2.6 `4K` 5s（建议 V4-03 或 V4-05 HALCYON），实测输出分辨率/编码/24fps/音频/wall-clock/账单 token；通过后再放量 4K，否则切 1080p 降级方案（$37.9–$55.5）。
2. **Plates 波次（≤3 并发）**：Wave A（无新依赖）：P1、P4、P7、P12、P14 → Wave B：P2（P1）、P3（dawn plates）、P5（monolith1 + engineer + dawn-body）、P8（P7）、P15a/b（P7）→ Wave C：P6 本地派生、P9/P10（P7/P8）、P11（monolith1）、P13（monolith1 + dawn-head）。每张按 §4 gate 后 promote；拒用 off-canon KORVUS 草稿。
3. **Motion 波次**：M1 依赖 P1–P6：V4-01/02/03/04；M2：V4-06/08/09/10/11/12/13/14；V4-05 复用（可选 4K 重渲染）；V4-07 本地 4K 与 plates 并行。每批 ≤3 in flight，付费当天重跑 dryRun，`out` 不得已存在（reroll 用 `-v2`）。
4. **锁 canon**：V4-04 prompt 与剪辑改单帧硬切；KORVUS 露出侧锁一侧（建议沿用 p-plates：左眼空白 visor、右眼暴露琥珀眼、疤侧裂口、开环缺口在疤上）；DAWN 蕨 flop 到左肩或改 canon。
5. **音频/VO**：保留 v3 已通过 G6 的 print 结构（−14 LUFS / TP ≤−1 / DX −16 / hole 1.551s / “No.” +12.4 LU）；把 hole 移到 60.0–61.55、“No.” 61.55；唯一 drum hit 46.0；`vo-k4-v3` 换掉旧 `vo-k3`。
6. **重剪与门**：按 §3 EDL 替换 v3 源；runtime 110.0s、freeze<4s、无重复源、motion 82.9%、cards OCR、G1 0 hit（新 prompts）、G2 双读、G4/G5、G6 复测；4K 镜头在 master 中按 16:9/21:9 letterbox 输出，1080p 交付。
7. **更新文档**：付费实测通过后更新 bible §9.2/§11（Seedance 2.6 4K、kling/v3 复用）、`docs/recon-v4` 引用本报告；未通过则保留 1080p 表述。

*本 lane 未安装/更新任何工具；未修改 repo/out/work。*
