# 30 — DAWN v4 递归自改进（RSI）闭环、评分卡与目标门槛

Lane `ReconRSIMetrics` · 2026-12-18 · READ-ONLY（未改 repo/out/work；0 paid calls；0 opdomp calls）· 证据标签：MEASURED / SOURCE / INFERENCE。
证据文件：`out/dawn-of-the-planet-of-the-agents/reports/{verification.json,critique-input.md,iterations.json}`、`docs/leads/{CRITIQUE_V2.md,CRITIQUE_AND_ITERATION.md}`、`work/dawn/v3/edit/{edl.json,build/gates.json}`、`reports/v3-lanes/*.md`、`docs/recon-v2/*.md`。

## 0. 结论先行（Findings）
1. **基线**：CRITIQUE_V2 的 10 轴（v2 package / v3 资产）mean **7.55**、weighted **7.52**（MEASURED 复算：90.25/12）；v1 为 4.7。自动 harness 14/14 PASS，但 **harness PASS ≠ G1–G8 全绿**：G2 比例边缘 FAIL、G5 poster D50 不足、G7 仍缺 tribe/bridge/SECOND PLAYER 画面、G1b 仍有 2 条 sidecar 警告、G14 语音 13 天后过期。
2. **扩展评分**：保留原 10 轴，新增 A11 Motion & Editing、A12 Story & Dramatic Architecture、A13 Character & Cast Consistency、A14 World & Production Design、A15 Campaign & Key Art；权重总和 18.0。v3 扩展基线（新轴为 INFERENCE）mean **7.37**、weighted **7.33**；v4 目标分数卡 mean **8.63**、weighted **8.65**、min **8.0**。
3. **“创意主导”门槛 D2**：mean ≥8.5、weighted ≥8.5、无轴 <8.0、强制轴 A3/A4/A5/A7/A11/A12 均 ≥8.5、至少 4 轴 ≥9.0，且所有硬门（G1–G14）全过。D1 为最低可发货（mean ≥8.0、无轴 <7.0），D3 为 canon-defining 拉伸（mean ≥9.0、无轴 <8.5、≥6 轴 ≥9.0）。
4. **当前最大缺口**：A3 Apes DNA 5.5→8.5（+3.0，加权缺口 4.5）、A5 情绪 6.5→8.5（+2.0）、A11 运动/剪辑 6.5→8.5（+2.0）、A13 角色一致性 6.5→8.5（+2.0）、A12 故事 7.0→8.5（+1.5）。v3 成片运动占比仅 **47.3/104.2 = 45.4%**（EDL），且 `01_reveal` 用 4 段 10.1 s、keyart 2 段 11.0 s、character-dawn-v2 2 段 14.1 s；KORVUS/tribe/bridge/two-hander 因 402 未产出。
5. **必须落地的 v4 新增门**：G9 运动完整性、G10 EDL/lineage 一致性、G11 provenance/verification、G12 可读性与安全区、G13 可复现交付、G14 语音/法律时钟；并把 D50 测量方法钉死为单一方法（p-final 与 p-plates 数值不同，见 §10）。
6. **执行方式**：父 lane 按 §9 的 8 步闭环执行；所有候选写 append-only `iterations.jsonl` + `ledger.jsonl`；A/B 先硬门后主指标，不达标即 keep A；任何硬门回退立即 rollback 到 snapshot。建议 v4-prod-01 硬上限 **$60**、单资产 still ≤$1.50 / video shot ≤$10、单资产 ≤3 轮、每 session ≤4 h。

## 1. 基线：v3 实测与评分

### 1.1 评分基线（MEASURED 复算 / SOURCE CRITIQUE_V2）
| 轴 | 权重 | v1 | v2/v3 基线 | v4 目标 | 基线证据与缺口 |
|---|---:|---:|---:|---:|---|
| A1 Concept originality | 1.00 | 7.0 | **7.5** | 9.0 | 概念已成立；需用成片证明不是噱头 |
| A2 2001 DNA | 1.00 | 6.0 | **8.0** | 8.5 | 4:9/1:9、白房、Touchgate、静默已具备 |
| A3 Apes DNA | 1.50 | 3.0 | **5.5** | 8.5 | 无 tribe/KORVUS/bridge war 在 cut 中（402 阻塞） |
| A4 Controller-monolith clarity | 1.50 | 5.0 | **8.5** | 9.0 | 正面 H:W 2.09 vs 2.10–2.40、edge 0.095 vs 0.10–0.12 边缘 FAIL |
| A5 Emotional resonance | 1.50 | 4.0 | **6.5** | 8.5 | “No.” 强；无 two-hander/hand-over-ring；两 still 重复 |
| A6 Visual craft | 1.00 | 6.0 | **7.0** | 8.5 | keyart/cover D50 高；poster native 22.5<25；DAWN v2 D50 低 |
| A7 Typography | 1.50 | 2.0 | **9.0** | 9.5 | 17/17 JBM、OCR 46/46、0 非白名单；保持 |
| A8 Sound | 1.00 | 6.0 | **8.5** | 9.0 | −14.0 LUFS/TP −2.5、静默 1.551 s、“No.” +12.4 LU；KORVUS 旧声 |
| A9 Box-office / cultural wedge | 1.00 | 4.0 | **7.0** | 8.0 | 策略与 attention-hours 已更新；live beats 仍 operator-gated |
| A10 180h feasibility | 1.00 | 4.0 | **8.0** | 8.0 | 15×12、成本/工期模型；pilot 仍 blueprint |
| A11 Motion & editing | 1.50 | — | **6.5**[I] | 8.5 | EDL 运动 45.4%（47.3 s），stills 30.93 s，cards 21.27 s，重复源 3 处 |
| A12 Story & dramatic architecture | 1.50 | — | **7.0**[I] | 8.5 | STORY_BIBLE/26-beat/15 Ages 在；cut 未完整落 beat |
| A13 Character & cast consistency | 1.25 | — | **6.5**[I] | 8.5 | DAWN v3 head/body/young、ENGINEER 有；KORVUS 无；fern 手性镜像；旧 KORVUS 声 |
| A14 World & production design | 1.00 | — | **8.0**[I] | 9.0 | 设计 canon/grade/HALCYON/white room/Touchgate 强；3D/world 非 canon |
| A15 Campaign & key art | 0.75 | — | **7.0**[I] | 8.5 | web poster/covers 强；print poster D50 不足；15 s teaser 未产 |
| **汇总** | **18.0** | 4.7 mean | **7.55 / 7.52**（10 轴）；**7.37 / 7.33**[I]（15 轴） | **8.63 / 8.65** | 目标 min=8.0；≥4 轴 ≥9.0（A1/A4/A7/A8/A14） |

### 1.2 客观门与工艺基线（MEASURED，除标注外）
| 项目 | v3 实测 | 门/目标 | 状态 |
|---|---|---|---|
| harness | 14/14 PASS，26.4 s，rc=0 | 14/14 + v4 新门 | PASS（但覆盖不全） |
| sidecars / media / coverage | 86/86、130、102/102（baseline 71，lineage 77，legacy 0） | 100% | PASS |
| OCR | 46/46 行；17/17 模板 JBM-only | 100% | PASS |
| G1 | G1a hard=0；G1b warnings=2（v3-04 `kubrick`、v3-07 `2001`） | hard=0，v4 目标 G1b=0 | 边缘 |
| G2 | front H:W 2.09、edge w/h 0.095；ring closed；two-read 未跑 | 2.10–2.40 / 0.10–0.12；two-read ≥4/5 | 边缘 FAIL |
| G4/G5 | poster print D50 22.49（p-final）/22.16（p-plates）<25；web 42.3；character-dawn-v2 23.76/15.66 <35；monolith plate 22.67/29.86 | poster ≥25、hero ≥35（void/portrait 预先登记豁免） | FAIL/需重生成 |
| G6 | master −14.0 LUFS / TP −2.5 / LRA 7.9；vertical −13.9 / −4.1 / 5.9；DX −16.0；silence 1.551/1.552/1.91 s inner −inf；“No.” 12.4/10.9 LU；freeze>4s 无；dead audio>2s 无 | −14±1、TP≤−1、DX−16±1、≥1.5 s、≥10 LU | PASS |
| G7 | cut 有 HALCYON/edge-on；**无 tribe/bridge war/SECOND PLAYER** | 每个必需画面至少 1 帧 | FAIL（cut 层） |
| G9（新） | 运动 47.3/104.2=45.4%；stills 30.93 s；cards 21.27 s；black 4.7 s；重复源 3 处 | 运动 ≥60%（目标 ≥70%）、0 未登记重复、无 morph | FAIL |
| G14（新） | 5 个 cast voice 2026-12-31 过期；KORVUS 为 r25 旧声 | 过期前锁声 + manifest + fallback | 风险 |
| 花费 | v1/v2 ≈$12–15；v3 ≈$14–20（audio $4.23–6.78；video-a ≈$9.04；plates $0.265–0.431）；v4 recon $0 | v4 wave cap ≤$60（建议） | 受 402 阻断 |

### 1.3 复现命令与输出（MEASURED）
```bash
python3 out/dawn-of-the-planet-of-the-agents/reports/verify_dawn_v2.py out/dawn-of-the-planet-of-the-agents \
  --emit-dir /fast/scratch/dawn-v4/tmp/ReconRSIMetrics/verify --json /fast/scratch/dawn-v4/tmp/ReconRSIMetrics/verify.json
# rc=0, 26.4 s, 14/14 PASS, 86/86 sidecars, 130 media, 46/46 OCR, 102/102 coverage, G1a=0, G1b=2
jq '{ok:.summary.ok,passed:.summary.checks_passed,total:.summary.checks_total,warnings:.summary.provenance_warnings}' /fast/scratch/dawn-v4/tmp/ReconRSIMetrics/verify.json
# {"ok":true,"passed":14,"total":14,"warnings":2}
# 评分复算（Python）：CRITIQUE_V2 mean=7.55 weighted=7.5208；v4 target mean=8.6333 weighted=8.6528 min=8.0；
# v3 extended provisional mean=7.3667 weighted=7.3264
# EDL 统计（work/dawn/v3/edit/edl.json）：total 104.2; video 47.3; still 30.93; card 21.27; black 4.7;
# repeated: 01_reveal.mp4 x4 10.1s, keyart-01-v2-4k.png x2 11.0s, character-dawn-v2-4k.png x2 14.1s
```

## 2. v4 评分 rubric（扩展 CRITIQUE_V2 10 轴 → 15 轴）
- 刻度沿用 CRITIQUE_V2：1 = absent/harmful · 5 = present but generic · 8 = distinctive & ship-ready · 9 = canon-defining · 10 = landmark/industry-defining；只允许 0.5 分步进。
- 每轴评分必须同时给：`score`、`prev`、`delta`、≥1 个 MEASURED 证据路径、评审人/盲测票数；无证据不得打分。
- 主轴（primary axes）：still = A4/A6/A13/A14；video shot = A11/A14/A13；trailer/cut = A5/A11/A12；audio = A8；type/cover/poster = A7/A15；strategy/blueprint = A9/A10/A12。
- 新轴定义：
  - **A11 Motion & editing**：真实运动镜头占比、镜头调度/编排、剪辑节奏、无 morph/freeze/重复源、声画同步、镜头内连续性。
  - **A12 Story & dramatic architecture**：2001 movement × Apes emotional engine、15 Ages × 12 eps 结构、场景冲突/升级/回收、克制与无 parody、片长节奏。
  - **A13 Character & cast consistency**：物种可读性（DAWN 非人类 3/3）、跨 plate/shot/voice 一致、KORVUS 开环/HALCYON slit/ENGINEER、表演在眼/眉、手性与配件一致、voice lock。
  - **A14 World & production design**：Monolith-1、Redwood Hall、cathedral、salt pan、bridge、white room、Touchgate；材质/比例/调色/声世界；跨资产连续性。
  - **A15 Campaign & key art / cultural object**：poster/covers/teaser/event identity、缩略图 stop power、标题处理、Monolith-1 作为可持有文化物件、campaign copy 与发布执行。

## 3. 硬门（Hard Gates，全部必须 PASS；任一失败阻止发货）
| Gate | 通过条件 | v3 现状 |
|---|---|---|
| G1 Brand/provenance | 所有公开文本/提示词/sidecar/metadata/文件名（含 root `*.md`、`docs/leads`、`reports`、文件名）0 个 G1a 词；OCR 无生成文本；v4 目标 G1b=0；退役名如 `star-child` 不得留在文件名 | G1a=0，G1b=2；peer 27 实测 44 个包内文件含 G1a 词、verifier 只扫 42 个公共文本（边缘） |
| G2 Monolith design | 正面 W:H∈[0.40,0.50]（内控 H:W 2.10–2.40）；edge-on w/h∈[0.10,0.12]；闭环；ring hue 不在 215–235°@S>0.5；0/3 banned features；two-read ≥4/5 双向 | 2.09/0.095；two-read 未跑（FAIL/边缘） |
| G3 Typography | 仅 JBM NL、无 fallback；`measureText` 1920±1；白名单字符；居中 ≤1 px；240 px 宽 cap height ≥7 px；OCR 每行通过；无 title-band | PASS（46/46） |
| G4 Colour/blacks | 0.08≤L≤0.92 内至多一个 hue band >2%；hero ≥8% 像素 <8%L，HALCYON ≥45%；grade 应用或 bypass 记录；teal_mid ≤0.02% | 大部分 PASS；需按资产复核 |
| G5 Craft | 钉死 D50 方法：hero ≥35、poster ≥25；void 用 masked SD（>20/255），portrait 豁免须预先登记 ROI；8K 仅当 D_native≥25 且 8K≥4K；5 指；无解剖矛盾 | poster 22.5<25；DAWN v2 15.66<35（FAIL） |
| G6 Audio | 后 AAC：−14±1 LUFS-I、TP ≤−1 dBTP；DX −16±1；静默 ≥1.5 s 且 ≤−70 dBFS（内峰 ≤−80）；“No.” ≥10 LU；heartbeat 38 Hz 52→40 bpm；48 kHz | PASS（1.551/1.552 s；12.4/10.9 LU） |
| G7 Story/mandates | 精确标题；canon 名；“No.” 为首词；无 Daisy/无 pun；tribe、bridge war、HALCYON、THE SECOND PLAYER、edge-on slab 各 ≥1 帧；DAWN 3/3 non-human | cut 缺 tribe/bridge/SECOND PLAYER（FAIL） |
| G8 Disclosure/honesty | 每资产 sidecar（生成资产 `synthetic:true`；本地渲染允许 `synthetic:false` 但必须有 lineage reason）；4 平台 metadata 声明；PRODUCED/BLUEPRINT ledger；INFERENCE 标注；无 native 4K/70mm/IMAX 声明；poster edition 与 end slate 披露文案准确（含 sound effects、不把“本地合成”写成“本地生成”） | PASS（但 peer 27 发现 end slate 漏 sound effects、6 张本地 card 为 `synthetic:false`，文案需修） |
| **G9 Motion integrity（新）** | 运动镜头（video/fx）占总时长 ≥60%（目标 ≥70%）；无 freeze >4 s；无 dead audio >2 s@−50 dB；除 opener/hole 外无 black >1.2 s；frame-step 无 morph；无未登记重复 still | 45.4%；重复源 3 处（FAIL） |
| **G10 EDL/lineage（新）** | EDL 每个 source 存在且有 sidecar/lineage；`derived-lineage.json` unresolved=0；timeline 与 EDL 一致；chapters ≥10 s；时长窗口 100–110 s / 45–60 s；无孤儿文件 | lineage 0 unresolved；重复源未门禁（需新增） |
| **G11 Provenance/verification（新）** | harness 14/14；sidecar sha/bytes/synthetic 全对；新文件覆盖 100%；legacy_uncovered=0；每轴有证据路径；spend ledger 对账 | 14/14、102/102 PASS |
| **G12 Legibility/safe area（新）** | OCR 100%；居中 ≤1 px；240 px 缩略图 cap height ≥7 px；9:16 end slate disclosure ≥0.85× 16:9 相对尺寸或 native 9:16；KORVUS 400 px 可辨；DAWN 3/3；文字对比 ≥7:1 | vertical end slate 约 0.67×（FAIL/需修） |
| **G13 Release reproducibility（新）** | `sha256sum -c SHA256SUMS` rc0；`zip -X` 排序确定性；manifest schema 2；`media verify` 4/4；`media opentv inspect` ok；SHA256SUMS 最后写；README 复现命令非破坏；/fast 剩余 ≥3 GB 且无 >50 MB 文件 | v3 已有；v4 重跑 |
| **G14 Voice/legal clock（新）** | 所有 v4 VO 在 2026-12-31 前生成并归档；manifest 记录 voice ID/settings/seed/text hash；byteplus-tts-2 fallback 已测；标题/外观 clearance 状态与 fallback title 记录 | 5 voices 13 天后过期；KORVUS 旧声（风险） |

**停止/护栏门（Stop gates）**：任何 paid call 无 `dryRun:true` 或 operator 批准即停；HTTP 402 立即停且不重试；未知结果不重提交；≤3 并发 video（music 串行）；单资产 still ≤$1.50、video shot ≤$10、wave ≤$60；单资产 ≤3 轮且最佳轮提升 <0.5 即升级设计而非换 seed；/fast 剩余 <3 GB 或需写 >50 MB 即停；live upload 仅 `--execute --yes` + ack disclosure。

## 4. 通过门槛与目标分数卡
| 门槛 | 条件 | 用途 |
|---|---|---|
| **D1 Gate（最低可发货）** | 所有硬门 G1–G14 通过；mean ≥8.0；weighted ≥8.0；无轴 <7.0 | 不满足不得 stage/发布 |
| **D2 Dominance（v4 创意主导）** | 所有硬门通过；mean ≥8.5；weighted ≥8.5；无轴 <8.0；强制轴 A3/A4/A5/A7/A11/A12 ≥8.5；≥4 轴 ≥9.0；0 G1b；verify 14/14+ | v4 主目标；不满足继续迭代 |
| **D3 Canon-defining（拉伸）** | mean ≥9.0；weighted ≥9.0；无轴 <8.5；≥6 轴 ≥9.0 | 有余力再追 |
| **回归规则** | 任一轴相对当前 best 下降 >0.5，或 weighted 下降 ≥0.25，或任何硬门回退 → rollback | 防止越改越差 |

**目标分数卡（D2 达标解）**：A1 9.0 · A2 8.5 · A3 8.5 · A4 9.0 · A5 8.5 · A6 8.5 · A7 9.5 · A8 9.0 · A9 8.0 · A10 8.0 · A11 8.5 · A12 8.5 · A13 8.5 · A14 9.0 · A15 8.5 → **mean 8.63、weighted 8.65、min 8.0**；强制轴全部 ≥8.5；≥9.0 的轴为 A1/A4/A7/A8/A14（5 轴）。按加权缺口排序：A3(4.5) > A5(3.0) = A11(3.0) > A13(2.5) > A12(2.25) > A6/A1(1.5) > A15(1.125)。

## 5. 迭代日志 schema（append-only）
路径：工作中 `work/dawn/v4/rsi/iterations.jsonl`（每行一个候选）；最终摘要 `out/.../reports/rsi/iterations.json`、`scorecard.json`、`baseline-v4.json`。一行示例：
```json
{"schema_version":1,"iter_id":"v4-w01-i001","parent_id":"v3-baseline","wave":"v4-w01","lane":"p-plates","created_at":"2026-12-18T14:00:00Z","asset_id":"korvus-head","scope":"asset","hypothesis":"KORVUS head sheet closes A3 gap","change":{"kind":"prompt","summary":"canon open-ring visor","files":[],"variables_changed":["prompt"]},"inputs":{"model":"gpt-image-2.6-sunburst","params":{"aspectRatio":"16:9","resolution":"4K","quality":"high"},"references":["work/dawn/v4/plates/dawn-head-v3.png"],"prompt_sha256":"...","dry_run":true},"spend":{"calls":1,"usd_est":0.053,"usd_confirmed":0.053,"billing_status":"confirmed","cap_usd":1.5},"time":{"started_at":"...","finished_at":"...","wall_s":0,"concurrency":1},"outputs":[{"path":"work/dawn/v4/plates/korvus-head.png","sha256":"...","bytes":0,"dims":"3840x2160","sidecar":"..."}],"gates":{"G1":true,"G2":true,"G3":true,"G4":true,"G5":true,"G6":null,"G7":true,"G8":true,"G9":null,"G10":null,"G11":true,"G12":true,"G13":true,"G14":null},"scores":{"A3":{"score":8.5,"prev":5.5,"delta":3.0,"evidence":["work/dawn/v4/plates/korvus-head.png"],"judge":"blind-3/3"}},"aggregate":{"mean":0,"weighted":0,"min_axis":0,"min_axis_id":"A3"},"verdict":"pending","ab":{"pair_id":"p01","group":"B","primary_axis":"A3","primary_delta":0,"blind_votes":""},"rollback":null,"evidence_labels":["MEASURED"]}
```
必填字段：`schema_version,iter_id,parent_id,wave,lane,created_at,asset_id,scope,hypothesis,change,inputs,spend,time,outputs,gates,scores,aggregate,verdict,ab,rollback,evidence_labels`。`verdict∈{pending,keep,reject,rollback}`；修正只能追加新行（新 `iter_id` + `parent_id`），不得改历史行。`gates` 中不适用记 `null`，不得省略。

## 6. A/B 选择规则
1. **配对**：同一资产/同一 beat/同分辨率/同 codec/同 refs；只改一个变量（prompt/model/param/edit）。多变量改动标 `bundle`，不得凭单对直接晋级。
2. **预注册**：生成前写 `primary_axis`、主客观指标、最小显著差、硬门清单、预算/轮次上限。
3. **盲评**：隐藏模型名/prompt，随机 A/B 顺序；客观指标用同一脚本；主观轴 2 名评审、A3/A5/A11/A12 用 3 名盲评，票差 >1.5 分交裁决；记录票数与理由。
4. **选择规则**：先硬门——B 若失败 A 通过的任一硬门，立即 reject。硬门均过后，B 仅在以下情况胜出：主指标 ≥ +0.5 分，或客观增量达预设阈值（如 D50 +3、运动占比 +10 pp、重复源 −1、OCR 100%、静默 +0.05 s、居中 ≤1 px），且**没有任何轴下降 >0.5**、weighted 不下降。否则 keep A（tie 归 incumbent）。
5. **成本/时间**：B 成本 >1.5× A 且主指标增益 <0.5 时 keep A；分数相同选更便宜/更快；超 cap 直接 reject。
6. **记录与停止**：A/B 两个候选都写日志并归档到 `work/dawn/v4/ab/<pair>/`（不删失败品）；单资产最多 3 轮；某轮最佳提升 <0.5 → 改设计/提示词，不再盲换 seed；全轮失败也记录原因。

## 7. 回滚规则
- **快照**：每轮前 `cp -a --reflink=always` 到 `work/dawn/v4/rsi/snapshots/<iter_id>/`，保存 `best.json`（路径+sha256+scorecard+gate 状态）；只在 `work/dawn/v4/` 探索，绝不直接改 `out/`。
- **立即回滚触发**：任一硬门 G1–G14 回退/失败（G1a、G3 为立即阻断）；mandatory 轴下降 ≥0.5 或 weighted 下降 ≥0.25；sidecar/lineage 缺失、hash 不符、manifest 陈旧、复现失败；超 spend/time cap、402、billing unknown；成片出现 morph/重复源/freeze >4 s/dead audio >2 s/响度或静默回归；voice 过期或 legal red。
- **动作**：从 snapshot reflink 恢复 `best` 文件 → 重跑 harness/新门 → 校验 sha256 与 `jq .summary.ok` → 追加 `verdict:"rollback"` 行（原因、from/to sha、restored paths）→ 失败候选留在 `work/dawn/v4/ab/` 供 distillation。
- **范围**：默认 asset-level；若 ≥2 个硬门同时失败或 weighted < 基线，冻结整个 package 并回到上一稳定 snapshot。

## 8. 花费/时间账本
- **文件**：`work/dawn/v4/rsi/ledger.jsonl`（append-only，每 call 事件一行）+ `work/dawn/v4/rsi/ledger.json`（rollup：按 model/kind/lane 汇总 confirmed/estimated/unknown、calls/kept R、wall_s、并发、失败率、cap 余额）。
- **字段**：`ts,event(planned|submitted|succeeded|failed|rejected|rollback),iter_id,lane,asset_id,kind,model,units,unit,unit_price_usd,usd_est,usd_confirmed,billing_status(confirmed|estimated|unknown),provider_task_id,job_id,dry_run,dry_run_ok,out,sha256,wall_s,concurrency,status,cap_usd`。
- **纪律**：提交前 `dryRun:true` 并检查 `out`/sidecar 不存在；提交后立即写 `submitted` + `provider_task_id`；成功/失败后补 `succeeded/failed`；402 停止全 wave；未知账单记 `unknown` 并按最坏情况预留；music 串行；≤3 video / ≤4 image / ≤8 audio 并发。
- **已知单价（SOURCE r31 / peer 09）**：kling-4.5-preview $0.2198/s；seedance-2-5 ≈$0.569/s（INFERENCE，实际未暴露）；sunburst 4K high $0.053；nb3 4K $0.113 / 8K $0.3402；music $0.15/min；TTS $0.08/1K chars；SFX ≈$0.002–0.0066/s（INFERENCE，按 $0.0066/s 上限估）；tripo $0.30；atlas $1。
- **时间基线（MEASURED）**：v3-04 kling 215 s/10 s = 21.5 s/s；v3-07 seedance 127 s/12 s = 10.6 s/s；4K image 48–181 s（median 64.5 s）；music 17–60 s；VO/SFX 4–8 s；verify harness 26.4 s。
- **v4 预算建议（INFERENCE）**：v4 recon $0；v4-prod-01 wave cap **$60**（首轮预计 $25–35：补齐 12 张图 ≈$1.68 + 4–6 个视频镜头 $12–25 + 音频 ≤$5），per-asset cap 见 §3；每 session ≤4 h，超时或 402 立即停。

## 9. 可执行的 v4 RSI 闭环（父 lane 按序执行）
```bash
# 0) 建工作区、冻结 v3 baseline、确认 harness 可复现（只写 work/ 和 /fast 临时目录）
mkdir -p work/dawn/v4/rsi/snapshots work/dawn/v4/ab /fast/scratch/dawn-v4/tmp/rsi
cp -a --reflink=always out/dawn-of-the-planet-of-the-agents work/dawn/v4/rsi/snapshots/v3-baseline
python3 out/dawn-of-the-planet-of-the-agents/reports/verify_dawn_v2.py out/dawn-of-the-planet-of-the-agents \
  --emit-dir /fast/scratch/dawn-v4/tmp/rsi/verify --json /fast/scratch/dawn-v4/tmp/rsi/verify.json
```
1. **Baseline**：把 §1 的 15 轴分数、硬门状态、D50/运动/重复源/花费写入 `work/dawn/v4/rsi/baseline-v4.json`；钉死 D50 测量脚本并重测全部 hero/poster（见 §10）。
2. **选瓶颈**：按 `weighted_gap = weight × (target − current)` 选最高者（当前 A3）；写 `iterations.jsonl` 的 `planned` 行（假设、primary axis、硬门、A/B 设计、cap）。
3. **生成 A/B**：A=incumbent，B=单变量 challenger；先 `dryRun:true`，`out` 必须不存在；≤2 候选；每 call 写 `ledger.jsonl`（`planned→submitted→succeeded/failed`）；≤3 并发 video；402 立即停。
4. **测量**：跑 `verify_dawn_v2.py --emit-dir <tmp>` + §3 新门 + 客观指标 + 盲评；写 `scores`/`aggregate`/`gates`；用 `scorecard.py`（下方）判 D1/D2/D3。
5. **选择**：按 §6 选 keep/reject/rollback；keep 才更新 `best.json` 和 `scorecard.json`；reject 归档到 `work/dawn/v4/ab/`。
6. **Staging**：仅当完整包 G1–G14 全过且 D2 达标，才 reflink 到 `out/`；更新 sidecar/lineage/metadata/timeline；最后重写 `manifest.json`、`SHA256SUMS` 并 `sha256sum -c`；zip 用排序 `zip -X`。
7. **Distill & 版本**：把胜出 prompt/params、失败原因写入 `work/dawn/v4/rsi/distilled.jsonl`；bump 版本；进入下一轮；满足 D2 或触发停止规则（3 轮/资产、预算、4 h、deadline）即冻结。
```python
# work/dawn/v4/rsi/scorecard.py（父 lane 落地；输入 scores.json：{axis: score|{score,...}}）
import json,sys
W={"A1":1.0,"A2":1.0,"A3":1.5,"A4":1.5,"A5":1.5,"A6":1.0,"A7":1.5,"A8":1.0,"A9":1.0,"A10":1.0,
   "A11":1.5,"A12":1.5,"A13":1.25,"A14":1.0,"A15":0.75}
MAND={"A3","A4","A5","A7","A11","A12"}
def eval_score(raw):
    s={k:(v["score"] if isinstance(v,dict) else v) for k,v in raw.items()}
    assert set(s)==set(W), set(s)^set(W)
    mean=sum(s.values())/len(W); wmean=sum(s[k]*W[k] for k in W)/sum(W.values())
    mn=min(s.values()); min_axis=min(s,key=s.get)
    d1=mean>=8.0 and wmean>=8.0 and mn>=7.0
    d2=mean>=8.5 and wmean>=8.5 and mn>=8.0 and all(s[k]>=8.5 for k in MAND) and sum(v>=9.0 for v in s.values())>=4
    d3=mean>=9.0 and wmean>=9.0 and mn>=8.5 and sum(v>=9.0 for v in s.values())>=6
    return {"mean":round(mean,2),"weighted":round(wmean,2),"min":mn,"min_axis":min_axis,"D1":d1,"D2":d2,"D3":d3}
if __name__=="__main__": print(json.dumps(eval_score(json.load(open(sys.argv[1]))),ensure_ascii=False,indent=2))
```
**v4 新门检查命令（补充 harness）**：
```bash
# G9 运动占比/重复源（示例：从 EDL 统计；父 lane 可固化为 verify_dawn_v4.py 检查）
python3 - <<'PY'
import json,collections
d=json.load(open("work/dawn/v3/edit/edl.json")); segs=d["segments"]
tot=sum(s["dur"] for s in segs); mov=sum(s["dur"] for s in segs if s["kind"] in ("video","fx"))
print("motion_share",round(mov/tot,3),"total",round(tot,2))
c=collections.Counter(s["src"] for s in segs if s.get("src")); print("repeats",{k:v for k,v in c.items() if v>1})
PY
# G9 freeze/dead audio：ffmpeg -i MASTER -vf "freezedetect=n=0.003:d=4" -af "silencedetect=n=-50dB:d=2" -f null -
# G6 响度/静默：.venv/bin/media loudness MASTER --json；ffmpeg -i MASTER -map 0:a:0 -af silencedetect=noise=-70dB:d=0.25 -f null -
# G5 D50（钉死方法，ImageMagick 等价；必须与基线同一实现）：
# magick IMG -resize 50% -colorspace gray -morphology Convolve '3x3: 0,1,0 1,-4,1 0,1,0' -format "%[fx:standard_deviation*255]" info:
```

## 10. Gaps / Risks 与 v4 建议
1. **D50 方法不一致**：`critique-input.md` 明确 p-final 与 p-plates 数值不同（如 dawn-head-v3 44.91 vs 27.15；monolith plate 29.86 vs 22.67）。v4 必须只用一个脚本（推荐 OpenCV `INTER_LANCZOS4` 50% → 8-bit gray → 4-neighbour kernel `[0,1,0;1,-4,1;0,1,0]` float32 → SD；void 用 masked SD，portrait 预先登记 face ROI），并把方法版本写入 `baseline-v4.json`。
2. **硬门未全绿**：G2 2.09/0.095 边缘 FAIL；poster print D50 22.5<25；character-dawn-v2 D50 15.66/23.76<35；G7 缺 tribe/bridge/SECOND PLAYER；G12 vertical end slate 0.67×；G14 5 voices 13 天后过期。v4 第一优先不是再加新概念，而是补齐这些红项。
3. **创意瓶颈集中在 A3/A5/A11/A13/A12**：先跑 `ready-to-run` 12 张图（KORVUS head/body、tribe、bridge ranks、two-hander、saltflat edge-on/frontal、white room、second player、keyart-01-v3、poster-bg-v3），再跑 bridge war / migration / reveal orbit / two-hander 运动；重剪 trailer 至运动占比 ≥60%（目标 70%）、0 未登记重复、0 morph、beat 完整；这会直接抬升 A3/A5/A11/A12/A13。
4. **G1b 与 provenance（peer 27 实测）**：v3 的 2 条 sidecar 警告（`kubrick`/`2001`）v4 目标清零；包内 44 个文件含 G1a 词（多在 `docs/`、bible、`reports/`，root README/bible 不在 verifier 扫描），文件名仍有退役名 `star-child`；56 个文件含 `/home/vgpnk` 宿主路径；语音 sidecar 丢 voice/voiceSettings/seed（只在 `LEDGER.jsonl`）；end slate 漏 `sound effects`。v4 的 G1/G8/G14 必须扩扫描面、修 sidecar schema 与披露文案，并把 prompt 禁词 lint 放在 dryRun 前。
5. **评分可信度**：新轴 v3 基线为 INFERENCE；父 lane 应先做一次 15 轴校准评审（盲评 3 人、锚点样例、记录 judge 一致性），之后每轮只重评受影响轴 + 全局加权；硬门与主观分严格分离，禁止用高分掩盖红门。
6. **harness 扩展**：当前 `verify_dawn_v2.py` 14 项不含运动占比、重复源、G2 比例、poster D50、G7 画面覆盖、G1b 严格模式。建议父 lane 在 `work/dawn/v4/` 写 `verify_dawn_v4.py`（复用 v2 14 项 + G9–G14），并在 final lane 以 `--emit-dir` 只读试跑后 `--finalize`。
7. **预算/时间**：v3 已被 402 中断；v4 任何 paid wave 先 dryRun、确认余额、operator 批准；seedance 单价未暴露（$6.84 为 INFERENCE），按最坏情况记账；/fast 当前仅 6.0 GB 可用且禁止放 >50 MB 文件，masters 一律放 `/home`（`out/`、`work/dawn/v4/`）并用 reflink。
8. **4K 与 OpenTV（peer 18 实测）**：`platforms/*.json` 无 4K profile，`media plan/render` 会把 3840×2160 降到 1920×1080；4K 交付必须外部 upscale/encode 且不得称 native 4K；OpenTV 上限 512 MiB 且固定双份视频，只适合 trailer 级归档，不能装 12h/24h 影片。v4 的 G13 需增加“4K 独立编码与交付记录”检查。
9. **立即行动（下一步）**：① 父 lane 建立 `work/dawn/v4/rsi/`、冻结 baseline、落 `scorecard.py`；② 先做一次免费 15 轴校准与 D50 重测；③ 余额确认后按 A3→A5→A11→A13→A12 顺序执行 v4-prod-01；④ 每轮结束更新 `iterations.jsonl`/`ledger.jsonl`/`scorecard.json`；⑤ 达标 D2 且 G1–G14 全绿才 stage/finalize。
