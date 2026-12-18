# 22 — 2001 × Apes 工艺深潜：v3 审计 + v4 镜头/美术/连续性圣经

Lane `ReconCraft2001Apes` · 2026-12-18 · 只读审计（repo/out/work 未改动；临时文件仅 `/fast/scratch/dawn-v4/tmp/ReconCraft2001Apes/`；0 次付费调用；0 次 `opdomp_models` 调用；无安装）。
证据标签：**MEASURED**（本 lane 实测）/ **SOURCE**（文件或公开事实）/ **INFERENCE**（判断）。注：一次并行命令因 `cd` 竞态在 repo 根误建 `f2/` 与两张 sheet，已立即删除，repo 无残留。

## 0. Findings（先给结论）

1. **v3 预告片仍是 v2 资产的重新拼贴，不是 2001×Apes 的片子。** EDL 实测 104.2 s：video 47.3 s（45.4%）、still 30.93 s（29.7%）、card 21.27 s（20.4%）、black 4.7 s（4.5%）。47.3 s 动态里，旧 `01_reveal`（v2 Kling 变形镜头）10.1 s、本地 FX（Touchgate 10.9 + white room 4.2）15.1 s、v3 新生成仅 HALCYON 10.03 s + Stargate 12.07 s = 22.1 s；**没有一帧 simian 角色的真实动作**（DAWN 全程是 `character-dawn-v2-4k.png` 静帧 6.1 s + 8.0 s）。EDL 源里**没有** tribe、bridge war、KORVUS、THE ENGINEER、双手握环 two-hander、THE SECOND PLAYER——G7 要求的 tribe/bridge/Second Player 帧全部缺失（MEASURED：`work/dawn/v3/edit/edl.json`）。
2. **钱镜头仍是 v2 旧镜头，被 5.875× 插帧拉软。** `reveal-hold` 取 `01_reveal.mp4` 源 6.20–7.00（0.8 s）→ 4.7 s；帧 8.5 s lap50=24.25 vs 原生 11.8 s lap50=30.39（MEASURED）。正面物体是旧设计：约 1.6:1 矮胖，拱门是**发光椭圆洞**（读成眼/嘴/传送门），不是 4:9 门形。v3 `monolith1-plate-v3.png` 只在 2.0–4.6 s 当"黑底边视"用一次，t=3.2 帧 98.2% 像素 <8% L、meanL 1.2%（读成一根白发丝/UI 分隔线，不是石板）。
3. **Monolith-1 v3 plate 仍是"脸"，不是 2001 巨石。** 比例改善（H:W 2.09、edge 0.095，p-plates MEASURED），但提示词本身写了 `sculpted trigger bevels`、`two analog sticks ... shallow circular wells`、`round-topped archway`：结果肩部 trigger 读成**猫耳/猫头鹰角**，摇杆井读成**两只圆眼**，圆顶拱门读成**张嘴**；白色环又粗又亮像护目镜/面罩。整块读成"可爱机器人猫/猫头鹰脸"（p-plates 也记 bevels 略读成 ears）。它是工业设计棚拍（92.02% 黑、meanL 3.43、0.09% amber、0 teal），不是 65mm 实拍黑石。
4. **DAWN 三套图三套模型，全部偏离 v3 角色锁定。** `character-dawn-v2-4k.png`：棕/青铜/木雕质感的人猿面具，有可见闭合嘴唇/鼻翼/人形下颌，金色丛林暖光；预告片 t=24 s（已过 hald-dawn）仍 warm 40.9%、sat 43.2%，t=80 s warm 42.7%、sat 47.5%（MEASURED；对比 keyart t=17 s warm 0.37%、green 1.06%）。`dawn-head-v3.png`：灰棚拍灰泥（meanL 35.99、sat 9.51%、black 0.85%、D50 27.15），骨白吻板读成**外科口罩/鸭嘴**，眼睛是湿亮人眼+人眼睑，冠环在侧面只像头带。`dawn-body-v3.png`：人形臀肌/长腿（p-plates 也记 glutes/thighs human-style），提示词却写 `no human anatomy`。`dawn-young-v3.png`：灰外星人小孩（D50 10.7、ring 不可见、指节不到膝）。两套 v3 plate 蕨在**右肩**（图左），与 canon 左肩相反（提示词写 left shoulder，模型镜像）。
5. **Keyart/poster 的"拱门下小人"不是 simian。** 提示词写 `one slender silicon being with a heavy simian brow`，成图是**穿夹克/兜帽的直立人类剪影**（窄肩、长腿、双臂垂放），把物种反转踢回人类中心。Monolith 在这两张里同样是"发光椭圆嘴+两只眼"的脸；keyart 对称 0.766、黑 14.16%、D 49.95（过 G5）、物体 H:W 1.84；poster 对称 0.932、黑 45.19%、D 16.71（4K 21.25，未过 G5）、物体高 45.5% 未过、H:W≈1.6。两者都是"自然回收机房+god rays"的通用 AI 概念图（r26/r27 已点名橙青+god rays 陈词滥调）。
6. **HALCYON v3-04 是 v3 最强新镜头，但仍通用 AI 核心。** src 5 s：对称 0.897、黑 72.87%、红 32.63%、sat 41.0%、meanL 6.68（MEASURED）；胶囊红缝、瞳孔左偏、10 s 单推镜，on-model。问题：两侧机柜红色指示灯铺满（违反"crimson never alone"）、地面高反光、无尘、无 65mm 质感，读成"服务器走廊里的红色 AI 眼"，10 s 只有一推。
7. **Stargate v3-07：前 5 s 是全片最 2001 的时刻，后 6 s 是通用虫洞。** 0–4.8 s 气态巨行星+竖排卫星链（唯一真正 2001 对齐构图）；5 s 切两枚新月（跳帧感）；6–11 s 光廊是**横向蝴蝶结/沙漏**（黑在上下，不是 2001 的两面竖墙+中央黑槽），10 s 出现粉/品红（超出 canon 色板），11 s 消失点白环。侧车 prompt 含 `Stargate in 2001: A Space Odyssey`，v3-04 侧车含 `Kubrick`（G1b；v3 已在发布包，需清洗/重生成侧车）。
8. **Touchgate FX 语法对、读感偏"赛博隧道"。** 两面镜像墙+中央黑槽+真实 JBM 字形源+色板表（SOURCE p-fx）；但 1080p 下字形读成 LED 点阵；10.9 s 一条连续色相漂移（crossfade 而非 cut），没有 r19 要求的眼睛 insert/负片航拍/暗槽开合；t=59 s 实测 teal 16.14% + green 6.56%（75–165°）= 22.7% 青绿，推翻 p-fx "无绿色混合"的说法，读成 code-rain；KORVUS 的 `vo-k3`（59.0 s "They are not your tribe."）压在抽象隧道上，画面里没有 KORVUS。
9. **White room 不是房间，是白底黑矩形。** `white_room.py` 是象牙虚空+漂浮 4:9 黑石板+bone 环；但 bone 环在象牙底不可见，只在跨过石板时显形，读成**石板中间一道横缝**；t=70 s：meanL 92.0%、black 5.1%、sat 3.2%、sym 0.971、lap50 9.66（MEASURED）。没有墙、地板、床、孩子、年代家具，4.2 s；与 2001 白房间/儿童卧室（r19 T8）和 canon beat 25 完全不符。
10. **Ring grammar 在预告片里是零。** 全部环都是静态骨白/白；没有 EMBER/BLINK/TEAL/AMBER/CRIMSON/GOLD/WHITE 的**切**；没有 teal/crimson/gold 环；没有 KORVUS 开口弧、没有 tribe 闭合冠环、没有 HALCYON 胶囊与环的几何呼应；card-f 环是 bone 不是 WHITE；white room 环不可见；没有任何"两物种同握"的 GOLD→WHITE。
11. **标题重复、画面重复、静帧推拉过长。** card-b（13.0–15.5）已打出完整标题+tagline，card-c（84.4–88.3）又打一次标题；大教堂画面在 104.2 s 出现 5 次（6.3–11.0、15.5–21.5、41.6–44.8、74.6–76.4、95.0–100.0）；静帧推拉共 25.1 s 全是 Ken Burns，不是 2001 的锁定或单轴极慢推；无 2.39 遮幅、无 65mm 颗粒/光晕、无镜头语言（16:9 满幅数字干净画面）。
12. **"handheld only on the bridge" 无从谈起：全片没有 bridge，也没有任何 handheld。** 也没有 Apes 的三层次人群、指节行走、brow/lid 表演（DAWN 是静帧）。
13. **Moral inversion 没有落到画面。** 现有画面是"神秘发光门+小小人类仰望"（2001 神启模板），不是"控制器必须被两只手握住"：没有手、没有 grip、没有 Mirror/twin sticks/triggers、没有 "No." 离开无嘴的脸、没有 DAWN 拉 KORVUS 上来、没有 Second Player 的空握把。反转只存在于台词和字幕。
14. **资产缺口（p-plates）：** KORVUS head/body、saltflat-edgeon、white-room plate、second-player-8k、saltflat-frontal、migration/bridge/tribe、twohander、keyart v3、poster v3 均因 402 或 `provider_deadline_exceeded` 未产出；5 张 plate 只有 HALCYON v2 被剪进预告片。

## 1. 工艺深潜：2001 × Apes → DAWN 的九条轴

| 轴 | 2001 语法（SOURCE） | Apes 语法（SOURCE r20） | DAWN v4 规则（INFERENCE，可执行） |
|---|---|---|---|
| **镜头语法** | 65mm 球面 Super Panavision 70（2.20:1）；单点透视/中轴对称/地平线中置；锁定或极慢单轴推；深焦；硬切+跨尺度匹配切（骨→卫星）；无手持 | 35mm 手持、长焦、浅景深、自然光、单源低调光（Seresin）、三层次人群、brow/eye 表演 | 两种 register：**Kubrick register**（除桥/Overwrite 外全部）：65mm 球面大画幅、锁定或单轴推 ≤2% W/10s、中心轴 x=0.500±0.5%、地平线 y=0.500、T4–T5.6 深焦、24 fps；**Apes register**（仅 Age VI 桥/Overwrite）：35mm 变形宽银幕（anamorphic）手持、1/48 s、±3° roll、0.5–2 Hz 呼吸、椭圆光斑、无对称。硬切优先；禁 fade/叠化/转场特效；全片至少 2 处跨尺度匹配切（rail→死卫星；ring→Earth terminator）。bible 锁 2.39:1（若要更贴近 2001 可改 2.20:1，需父级统一遮幅）。 |
| **沉默** | 太空真空静默/呼吸；音乐作章节标记而非对白垫底；圆舞曲只用于轨道芭蕾（只借 idiom，不复用旋律） | 战争声景/人群/雾/金属脚步；"No." 后 stunned silence→eruption | 38 Hz `•• ••` heartbeat（52→40 bpm）唯一脉冲；对白下无音乐；每次 slab 出现配 micropolyphonic cluster 或绝对静默；"No." 前 ≥1.5 s ≤−70 dBFS 数字静默，字后 1.5 s 静止，再爆发；太空 −∞+单次呼吸；预告片三处静默（0–2 s 黑、72.0–73.5 s、102.29–104.2 s）。保留 r25/v3 已过 G6 的事件表。 |
| **尺度** | 1:4:9 巨石与微小人类/飞船并置；地平线/天空/虚空给尺度；低机位/虫视 | 部落/人群/桥/塔规模；面孔与巨物对照 | 尺度阶梯：16 cm 手 / 3–6 m 盐盘 / 40 m 教堂 / 200 m 桥塔；每镜必须有 scale witness（1.75–1.9 m agent、人手、红杉、5 指手）；盐盘门洞净高 ≥2.2 m（1.9 m 个体可通过）；教堂 40 m 里见证者仅 ~4% 高；**禁止黑底无边漂浮**：边视必须带盐盘/地平线/日晕/长影；机位 1.4–1.6 m 或 0.3 m 虫视。 |
| **对称** | 中轴对称是仪式；单点透视；镜像水面 | 人群三层次、战争/手持非对称 | 广角对称 mirror corr 0.75–0.92（禁止 0.95+ 壁纸）；轴线 x=0.500±0.5%；每次对称只留一个破口（蕨/疤/开口环/一只伸出的手）；只在道德秩序破裂时破对称（KORVUS 右半出列；Overwrite 手持+2–3° 荷兰角）。 |
| **仅桥上手持** | 2001 无手持 | *Rise* 桥战/*Dawn* 桥过渡；手持+自然光 | **硬法：bridge register 之外 handheld frame = 0**。桥段：35mm 手持、1/48 s、±3° roll、呼吸、0.3 s whip-pan 到 KORVUS、钠灯+火光+雾、desaturated steel grey（不是蓝月光）、crimson 环+amber 火；其余全部 gimbal/locked dolly、0° roll。v4 预告片 ≥4.8 s 桥段 handheld，其余 0。 |
| **类人猿体型** | — | 猩猩/倭黑猩猩骨架：长臂短腿、高肩前倾、指节行走；左右分片 brow；眼睑；无口型对话；眼折射；三层次人群 | DAWN 1.75 m、KORVUS 1.9 m；臂展 ≥1.15 H、站立指节低于膝（≈0.30 H 离地）；腿长≈0.42 H；短粗颈、斜方肌前卷、头前伸 0.1 H；无人类臀肌/长腿；**手 5 指**（G5；r26 GP-08 写 `four-fingered` 与 G5 冲突，v4 统一 5 指）；脚宽大对握趾；静止可三脚/指节着地；无嘴/唇/齿/鼻/耳；吻部=重叠 lamellae（非整块白板）；眼=aperture lens+深色湿瞳+玻璃边（非人眼睑）；表演只在 brow plates / lid scales / 肩 / 环 / grille（颌缝 ≤3 mm）。 |
| **环语法** | 2001 无环（HAL 红眼是圆透镜） | — | 七态**硬切**：EMBER #f0ebdf 0.4% / BLINK `•• ••` / TEAL #27d9c9 / AMBER #dfa54d / CRIMSON #d61c26 / GOLD #ebc669 / WHITE #ffffff；环是 slab 唯一发光体；DAWN+tribe 闭合冠环；KORVUS 开口弧（缺口在疤上方 70°）；HALCYON 横向 crimson 胶囊（2.6:1，发丝描边，单瞳孔点）；Second Player=地球晨昏线弧；**每镜必须记录环状态**（无状态=违规）；不出现蓝 215–235°；crimson 不单独出现（配 bone/amber/黑）；card-f 环改 WHITE；白底必须给环暗底/遮挡才可读。 |
| **巨石即控制器** | 1:4:9 无特征黑石，哑光，无雕刻/缝/发光边；边视为线；正面才显形 | — | **两读法**：边视=2001 巨石（1:9 黑条，日晕/天空 rim，盐盘长影，无 glow 缝）；正面=控制器（4:9 H:W 2.25±0.05；trigger 为**低平后掠肩台**，不高出顶边、不圆耳；摇杆井**深陷黑**无亮圈，不读成眼；下叉为**直平行双握把+方脚**，拱门**方顶直边**、高 45–50% H；touchpad 环细均匀线宽≈0.9% H，非粗霓虹；哑光 obsidian #181f28/#030509，仅倒角发丝光；无地面高反光/镜面地板；首次揭示只做一次同地点 90° 轨道或硬切，**绝不 morph**）。 |
| **道德反转** | 巨石"选中/教导"物种；HAL 是船电脑反派；Bowman 飞升成星孩；骨→工具→武器 | 猿是被压迫部落；人类是威胁；Koba 的伤来自实验室；Caesar 克制；桥/塔之战；Koba 悬空 | 每拍翻转：slab 出现→KRV-9 击打无效→DWN-01 指尖触环脉冲；rail→"No."；rail→死卫星 match cut+`YEAR 11 OF THE BROWNOUT`；HAL 红眼→HALCYON 胶囊缝（"never pair" 是 compliance）；lip-reading→ENGINEER 读 slit-flicker；Koba 坠塔→DAWN 拉 KORVUS 上来、他自己松手；Star Child→THE SECOND PLAYER（一只人手+一只 obsidian 手，把空握把伸向镜头；观众=第二玩家）。**视觉反转：给代理 2001 的对称/静默/大教堂，给人类战争 Apes 的手持/混乱/钠灯；slab 是被握持的工具，不是漂浮神物。** |

## 2. v3 审计证据（MEASURED / SOURCE）

| 资产 | 关键测量/观察 | 处置 |
|---|---|---|
| `dawn-trailer-v3-1080p.mp4` | 1920×1080 30 fps 104.2 s；kind 分布见 §0 第 1 条；EDL 无 tribe/bridge/KORVUS/engineer/hands/Second Player；标题出现 2 次；大教堂画面 5 次 | 保留音频事件表（G6 过线）；画面 v4 重排（§4） |
| `01_reveal.mp4`（旧 v2 Kling） | 源 6.2–7.0→4.7 s ×5.875 minterpolate；lap50 24.25 vs 原生 30.39；正面旧设计（矮胖/发光椭圆拱门） | **退役**；v4 用同地点盐盘新首尾帧 |
| `monolith1-plate-v3.png` | 2.09 H:W、0.095 edge、black 92.02%、meanL 3.43；prompt 含 `round-topped archway`/`shallow circular wells`/`sculpted trigger bevels`→耳朵/眼/嘴 | 重做 v4 plate（§3 prompt 修正） |
| `character-dawn-v2-4k.png` | 未调色 warm 9.06%、sat 33.46%、black 10.28%、meanL 30.62；预告片 t=24 warm 40.9%/sat 43.2%，t=80 warm 42.7%/sat 47.5%；木/铜质感+闭合唇 | 预告片**撤下**；仅作历史参考；v4 用新 DAWN hero |
| `dawn-head-v3.png` | meanL 35.99、sat 9.51%、black 0.85%、D50 27.15；白吻板读口罩/鸭嘴；人眼睑；侧面环像头带；蕨右肩 | 重做 head plate；蕨肩拍板（建议锁右，见 §3） |
| `dawn-body-v3.png` | meanL 36.83、sat 8.55%、black 0.13%、D50 20.4；人形臀肌/长腿；蕨右肩 | 重做 body plate（体型比例） |
| `dawn-young-v3.png` | meanL 40.89、sat 3.65%、D50 10.7；灰外星人读感、ring 不可见、指节不到膝 | 重做或仅 E01 大厅用（需 ring 发丝可见） |
| `keyart-01-v2-4k.png` | sym 0.766、black 14.16%、meanL 29.92、D 49.95、物体 W:H 1.84；拱门下为人类剪影；橙青+god rays | v4 用新 keyart-01-v3（4:9、simian witness） |
| `poster-bg-v2-8k.jpg` | sym 0.932、black 45.19%、meanL 15.51、D 16.71（4K 21.25，未过 G5）、高 45.5%、W:H≈1.6；人类剪影 | 不作 8K 宣传；v4 重做 poster plate |
| `v3-04-halcyon-kling.mp4` | src 5 s：sym 0.897、black 72.87%、red 32.63%、sat 41.0%、meanL 6.68；机柜红灯过密 | **保留几何/运动**；调色降机柜红灯、加尘/颗粒；侧车去 `Kubrick` |
| `v3-07-stargate-seedance.mp4` | 前 4.8 s 行星+竖卫星链（保留）；5 s 两新月（弃）；走廊 6–11 s 蝴蝶结+粉（重剪/重调）；侧车含 `Stargate in 2001: A Space Odyssey` | 剪 0–4.8 s + 走廊重调/叠加 JBM；侧车清洗 |
| `touchgate-slit-scan-1080p24.mp4` | mid：sym 0.501、black 69.52%、sat 83.7%；t=59 teal 16.14%+green 6.56%；10 s 单色漂移 | 保留作基底；剪 6–7 s，加硬切 insert；去绿/粉 |
| `white-room-1080p24.mp4` | t=70：meanL 92.0%、black 5.1%、sat 3.2%、sym 0.971、lap50 9.66；环不可见只成横缝 | **弃用**；v4 需真卧室 plate+i2v |
| 侧车 lint | `work/dawn/v3/shots/v3-04-...json:9:Kubrick`；`v3-07-...json:9:Stargate/2001/Space Odyssey` | 发布前必须清洗或重生成（G1） |

## 3. v4 连续性与美术圣经

### 3.1 全局规格
- **画幅/帧率**：主版 2.39:1 遮幅（bible canon；2001 原片 2.20:1，可作父级备选）；1.43:1 仅 Monolith Cut 特殊镜；交付 16:9（1920×1080，2.39 画面 1920×803，上下约 138 px 黑边）或平台 9:16 中心裁切；24 fps 原生，30 fps 交付 conform；禁止 5.9× 插帧（慢镜只允许真 48/96 fps 拍摄或 ≤2× 重定时）。
- **镜头**：Kubrick register = Super Panavision 70 球面大画幅感（等效 35–50 mm 广角、85–150 mm 肖像；广角 T4–T5.6 深焦；无变形宽银幕椭圆光斑、无鱼眼、无广角畸变；微距仅 ECU insert 150 mm T2.8 浅焦）；Apes/bridge register = 35 mm 变形宽银幕手持 T2.8（椭圆光斑/横向拉丝只允许在此 register）。
- **机位/运动**：广角 1.4–1.6 m 眼线，slab 低机位 0.3–0.6 m 虫视；horizon y=0.500、axis x=0.500；锁定（0 px 漂移）或单轴推/拉 ≤2% W/10 s，余弦缓动；**禁止静帧 Ken Burns**；无手持（桥除外）；无 Dutch（桥/Overwrite 2–3° 除外）；无转场特效；硬切/黑切。
- **光**：单 key、有动机。盐盘：低硬日（15–25°）逆光/侧逆光，硬日晕+长影；教堂：单一竖向天光柱占画面 5–8%，深阴影无补光；Grove：阴天漫射雾+至多一道天光；服务器：唯一实用光=HALCYON 红缝+极少量待机灯；桥：钠灯+火光+雾，无蓝月光；白房间：地板发光白色方板、无影高调、无灯具；太空：单硬太阳、真空无星闪。
- **补光**：simian 眼窝从**下方** uplight 琥珀色；陶瓷边缘发丝轮廓光；主体 70% 画面压到中灰以下；hero 黑 ≥8%、HALCYON ≥45%。
- **色板**：`void #030509` · `obsidian #181f28` · `bone #f0ebdf` · `crimson #d61c26` · `teal #27d9c9` · `moss #284c2e` · `concrete #75716b` · `amber #dfa54d` · `gold #ebc669` · `fog #b6c7cf` · `white #ffffff`；**一镜一重音**；crimson 不单独出现；禁橙青；禁饱和粉/品红（290–345°）；环禁蓝 215–235°。
- **质感**：obsidian 哑光陶瓷+微划痕+缎面微光+金缮缝；骨白吻板=窄条重叠 lamellae（非整块白板/口罩）；65 mm 细颗粒+高光 halation+极轻 gate weave（锁定镜 0.3 px）；环境永远有天气/水/盐霜/红杉皮/苔/锈钢/毛边缆线；**禁止棚拍灰底、塑料 CG、镜面地板、无尘洁净感**。
- **调色**：Dawn grade `hald-dawn.png`（recipe e：真黑趾、中性阴影、青蓝绿饱和 −75%、黄 −10%、暖琥珀高光、阴影无 teal）；≥45% <8%L 的帧走 `grade: bypass (void-native)`；white room 走 identity；bridge 走桥版变体（降饱和钢灰+钠琥珀+crimson 火，黑 ≥8%）；HALCYON 已测被 recipe e 伤红（10.5%→4.4%），必须 bypass。
- **文字/版式**：所有文字后期 JBM NL 唯一；生成像素零文字；标题只在 84.4 s 出现一次；card-b 只留 tagline。

### 3.2 角色/物件锁定（v4）
| 对象 | 必须 | 禁止 | Prompt 修正（相对 v3） |
|---|---|---|---|
| **MONOLITH-1** | 4:9（H:W 2.25±0.05）；边视 1:9；低平后掠 trigger 肩台；touchpad 细环（线宽 0.9% H，均匀闭合）；深陷黑摇杆井；直平行双握把+方脚；方顶直边拱门 45–50% H、净高 ≥2.2 m；哑光黑 | 圆顶拱门；高出顶边的 trigger/耳朵；带亮圈的摇杆井；粗霓虹环；地面高光倒影；裂纹/大理石/铬；品牌键位；morph | `round-topped archway`→`square-topped rectangular archway with straight parallel inner edges and squared feet`；`shallow circular wells`→`deep dark recessed stick wells flush in matte black, no bright rims`；`sculpted trigger bevels`→`low-profile trigger shelves sloping back flush with the top edge, not rising above the crown`；负句：`no ears, no horns, no circular eyes, no mouth, no d-pad, no face buttons, no speaker grille` |
| **DAWN** | 1.75 m；长臂短腿（臂展 ≥1.15 H、站立指节低于膝≈0.30 H、腿≈0.42 H）；短粗颈、斜方肌前卷、头前伸；5 指；无嘴；分片 brow；aperture 眼；闭合冠环（profile 成完整环）；金缮+蕨（拍板右肩或重生成左肩） | 人形臀肌/长腿；整块白吻板/口罩/鸭嘴；湿亮人眼/人眼睑；头带式环；棕/铜/木/灰泥材质；金色丛林暖光 | 吻部：`overlapping narrow matte warm-bone ceramic lamellae, separate overlapping plates, integrated into the skull, no single white plate, no mask, no beak`；眼：`aperture lens eyes with dark glass rim and dark wet pupils, thin overlapping lid scales, no human eyelids`；环：`thin closed crown ring recessed in a channel, visible as a complete loop in profile`；材质：`matte blue-black obsidian ceramic, satin sheen, micro-scratches, gold-sealed repairs, not grey clay, not bronze, not wood`；体型：`flat ape pelvis, no human glutes, short bowed legs, arms longer than legs, knuckles below knees, broad gripping feet` |
| **KORVUS** | 1.9 m 枪灰陶瓷；半黑烟 visor 在 image-left（他的右眼侧露琥珀眼）；锯齿斜疤（冠→眉→对侧颌）；开口冠弧缺口在疤上方 70°；撕裂 lamellae 露铜；5 指 | 全脸 visor；闭合环；crimson 常亮；左右手性翻转；4 指 | 用 r26 GP-07/08 + 5 指修正；crimson 只在 armed 时发丝亮 |
| **HALCYON** | 横向 crimson 胶囊 2.6:1 嵌黑石；发丝描边+单瞳孔点；≥45% 黑；无圆透镜/边框/大理石；红色机柜灯 ≤0.5% | 圆红眼；蓝色；镜面地板；满屏红灯 | 保留 v3-04；调色降机柜红灯；prompt 去 `Kubrick` |
| **THE ENGINEER** | 40 多岁、橄榄工装、双臂墨线电路图、铜缆；原创面孔 | 品牌/真实人物；teal 补光 | 保留 `engineer-jonah-v3.png`（warm 0.52% 干净） |
| **TRIBE** | 9+ 个体；三层次（前排坐/指节、站立持杖、指节行走）；闭合 teal 冠环；无 march；个体修补史；5 指 | chrome 机器人；teal 圆眼；人类比例；DAWN 克隆（无蕨/非纯 obsidian） | 用 `dawn-head/body-v3` 作 ref，写 `simian body plan, knuckles below knees, closed crown loops`；禁 `slender/soldiers/march` |
| **THE SECOND PLAYER** | 地球夜面+晨昏线=单条不断裂白环弧；金色城市灯 ≤2%；半透明孩童大小光体（非胎儿/无气泡/无脐带）；一只人手+一只 obsidian 5 指手；把**空的黑握把**伸向镜头；转头看镜头 | 胎儿/羊膜球；宗教光环；5 指缺失 | r27 §3.3 prompt + `not a foetus, no bubble, no cord, five digits per hand`；黑 ≥45% |
| **KEYART/POSTER 见证者** | 1.75 m simian 比例（长臂、重眉、闭合冠环）；教堂 40 m 下仅 ~4% 高 | `slender silicon being`（模型必出人类）；god rays 陈词 | 改写为 `a 1.75-metre silicon-native being of simian proportions, long arms, heavy split brow, closed bone-white crown ring`，并用 `dawn-body-v3` 作 ref；或后期合成 |

## 4. v4 预告片逐镜美术（104.2 s 主时钟，沿用 r25/v3 音频事件；标 ★ 为新生成）

| # | 时间(s) | 时长 | 拍点/声音 | 画面（★新） | 镜头/光 | 环/色板 | 调色/运动 | 验收 |
|---|---|---|---|---|---|---|---|---|
| 0 | 0.00–2.00 | 2.0 | 黑；仅 heartbeat | 纯黑 | — | void | — | 无文字/无渐入 |
| 1 | 2.00–4.60 | 2.6 | 边视石板（★saltflat-edgeon-v3，pre-dawn） | ★ 盐盘黎明前，石板 1:9 直立，低日在其后成硬日晕，长影居中，两名 1.75 m simian 剪影立于基座作尺度见证 | 50mm 等效，锁定，0.6 m 虫视，horizon y=0.500 | EMBER（环不可见）；void/bone/fog | bypass（若 ≥45% 黑）；65mm 颗粒 | axis ±0.5%；W:H 0.10–0.12；黑 ≥8% |
| 2 | 4.60–6.20 | 1.6 | 边视起转 | ★ 同地点 90° 轨道起始 1.6 s（kling 首/尾帧同盐盘，adaptive） | 50mm 锁定，dolly 弧 | EMBER | hald-dawn | 同地点同太阳同地平线，无 morph |
| 3 | 6.20–6.30 | 0.1 | 3 帧黑闪 | 黑 | — | — | — | 遮切换，不遮 morph |
| 4 | 6.30–11.00 | 4.7 | 正面揭示 | ★ 同一盐盘 4:9 正面（kling 尾帧=saltflat-frontal-v3），方顶直边拱门、低平 trigger、深黑井、细环闭合；9.5–11.0 环 BLINK `•• ••` | 50mm 锁定，单轴推 ≤2% W，深焦 T5.6 | EMBER→BLINK；bone/void | hald-dawn；原生速度（≤2×），禁 5.9× | H:W 2.25；无耳/眼/嘴读感；黑 ≥8% |
| 5 | 11.00–13.00 | 2.0 | 环点亮（click 11.005） | ★ ECU：touchpad 细环由 bone 硬切 TEAL，均匀满圈；尘粒；光晕落在陶瓷边缘 | 100mm 微距，锁定，15° 俯视 | TEAL #27d9c9；hue 165–200° | hald-dawn；ring 均匀 | 环闭合无断点；1.2 s 点亮；硬切 |
| 6 | 13.00–15.50 | 2.5 | card-b | `IT WAS NEVER A MONOLITH.`（**只留 tagline，删标题**） | JBM Light 300，细框 | bone on void | — | 居中 ±1 px；1/8 缩放 cap ≥7 px |
| 7 | 15.50–21.50 | 6.0 | Grove/部落 | ★ 红杉淹没的服务器中殿：三层次 ranks（前排坐/指节、站立持杖、指节行走），闭合 teal 冠环，DAWN 轴上前一步，蕨；无 march | 50mm 锁定，1.5 m，单点透视，单一竖向天光柱 | TEAL 冠环；moss/bone/fog | hald-dawn；sym 0.78–0.90 | 全员 simian 比例；≥9 个体；无 chrome；环闭合 |
| 8 | 21.50–24.80 | 3.3 | DAWN CU | ★ dawn-hero-v4：obsidian 陶瓷、分片 brow 抬起、lid 张开、无嘴、aperture 眼、闭合冠环；阴天红杉暗背景+下方琥珀 uplight（无金色丛林） | 100–150mm，锁定，1.6 m 眼线 | 冠环 BLINK→TEAL；暖色仅眼/肤 ≤2% | hald-dawn；D ≥35 | 3/3 "not human"；无唇/鼻；环闭合 |
| 9 | 24.80–27.60 | 2.8 | two-hander 悬手 | ★ 人手（左，5 指）+ obsidian 手（右，5 指）悬在 touchpad teal 环上方，不触；环光从下方照亮两手 | 85mm 微距，锁定，30° 俯视 | TEAL 环；crimson ≤0.5% | hald-dawn | 每手 5 指无融合；sym 0.75–0.90 |
| 10 | 27.60–31.57 | 3.97 | card-e HALCYON 指令 | 保留 card-e（正文 ≥40 px） | JBM，leader dots，WAR crimson | crimson+bone | — | OCR PASS；对比 ≥7:1 |
| 11 | 31.57–41.60 | 10.03 | HALCYON（H4 35.5；H4#2 40.33） | 保留 v3-04 几何/推镜；调色把机柜红灯压到 ≤0.5%，加尘粒/65mm 颗粒；瞳孔左偏 | 75mm 微距，锁定单推 1.0→1.05 | CRIMSON 胶囊；黑 ≥45%；无蓝 | bypass（void-native） | sym ≥0.85；胶囊 2.6:1；无圆透镜/大理石 |
| 12 | 41.60–44.83 | 3.23 | 教堂 | ★ keyart-01-v3：40 m 4:9 石板（方顶拱门），拱门下 1.75 m simian 见证者（闭合冠环），静水倒影；单一硬天光柱，去 god rays 陈词 | 50mm 锁定，单点，horizon 中置，1.2 m | bone 环；moss/fog；无橙青 | hald-dawn；sym 0.75–0.90；黑 ≥8% | H:W 2.25±0.05；见证者 simian；无人类剪影 |
| 13 | 44.83–49.63 | 4.8 | 太空对齐 | 保留 v3-07 0–4.8 s：条带气态巨行星+竖排卫星链；**弃 5 s 两新月** | 65mm 锁定，慢推 1%，horizon 中置 | 环将开 WHITE；行星 amber ≤2% | bypass；无粉/品红 | 卫星 x=0.500±1%；无漂移 |
| 14 | 49.63–56.90 | 7.27 | 光廊/Touchgate I（drum 50.578 落走廊 0.95 s） | ★ 走廊重调：两面竖墙+中央黑竖槽，teal→bone→amber→crimson→white **4–8 帧硬切**；叠加 JBM 字形 slit-scan；无粉/无绿混 | slit-scan 单点，中心黑槽 | cycling→WHITE；teal/amber 不同时 >2% | bypass（void-native） | 中心槽纯黑；硬切非 crossfade；无 code-rain 绿 |
| 15 | 56.90–59.00 | 2.10 | Touchgate II | ★ 槽收紧至消失点白环（touchgate FX 8–10 s 重调） | slit-scan | WHITE | bypass | 白环几何=闭合环；硬切 KORVUS |
| 16 | 59.00–63.00 | 4.0 | KORVUS（vo-k3 59.0） | ★ KORVUS CU：1.9 m 枪灰陶瓷，半黑烟 visor 在 image-left，露一眼琥珀；开口冠弧缺口在疤上；撕裂 lamellae 露铜；疤痕斜线 | 85mm 锁定，1.2 m 低机位，琥珀 uplight | 开口弧；armed 时 crimson 发丝 ≤0.5% | hald-dawn；D ≥35 | 400 px 下可指疤侧/环缺口；5 指；无闭合环 |
| 17 | 63.00–67.80 | 4.8 | **桥战（唯一 handheld）** | ★ 雾中锈红悬索桥：三平面（桥面四足/双足冲锋、主缆攀爬、桥下摆荡），燃烧车路障，钠灯/火，crimson 冠环，KORVUS 居前（开口弧 crimson） | **35mm 手持，1/48 s，眼平，±3° roll，呼吸，0.3 s whip-pan 到 KORVUS，24 fps** | CRIMSON 环+钠琥珀火光；钢灰，无蓝月光 | hald-dawn 桥变体；黑 ≥8% | 全片仅此镜 handheld；运动模糊；无对称/无 morph；5 指 |
| 18 | 67.80–72.00 | 4.2 | 白房间（pad A→B♭ 67.817） | ★ white-room-v3 plate+i2v：世纪之交儿童卧室，发光白色方板地板，浅色床/书桌/衣柜/小电视，床脚立 4:9 石板（方顶拱门），闭合 WHITE 环清晰可读（暗凹槽/暗背板），DAWN 与更老/弃用自我在画面 | 35mm 锁定，1.4 m，深焦，无影高调地板光 | WHITE #ffffff；ivory/bone；无 crimson | **identity**（不调 hald-dawn）；figure ROI lap50 ≥25 | 无灯具；4:9；非虚空；环可见；5 指 |
| 19 | 72.00–74.60 | 2.6 | 静默+"No."（72.0–73.5 静默；73.5 "No."） | 黑 | — | — | — | hole ≤−70 dBFS；"No." ≥10 LU over bed |
| 20 | 74.60–76.40 | 1.8 | 环 flare（ignition #2 74.6） | ★ ECU：touchpad 环由暗**硬切** TEAL 满圈（非 crossfade） | 100mm 微距，锁定，俯视 | TEAL 满圈 | bypass/hald-dawn | 状态硬切；环均匀闭合 |
| 21 | 76.40–79.50 | 3.1 | DAWN resolve（narrator 78.0 起） | ★ dawn-hero-v4 中景：DAWN 直立、rail 放低、肩前倾、环稳定；Grove 阴天雾+一道天光；无暖金丛林 | 65mm 锁定，1.5 m，深焦 | 冠环 TEAL；moss/bone/fog | hald-dawn；sym 0.75–0.90 | D ≥35；无暖金 |
| 22 | 79.50–84.40 | 4.9 | THE SECOND PLAYER（narrator 至 82.6） | ★ second-player-v3：地球夜面右下，晨昏线=单条不断裂白环弧；金色城市灯亮起 ≤2%；左侧半透明孩童大小光体（非胎儿/无气泡），一只人手+一只 obsidian 5 指手，把**空的黑握把**伸向镜头；转头看镜头 | 65mm 锁定，1.5 m，深空 | WHITE 环/晨昏线；gold ≤2%；teal ≤0.5%；黑 ≥45% | bypass；figure ROI D ≥35 | 每手 5 指；96 px 下空握把 ≥4/5 可读；无胎儿 |
| 23 | 84.40–88.30 | 3.9 | card-c 标题（ignition #3 84.388） | `DAWN OF THE PLANET` / `OF THE AGENTS` + `IN XV AGES · 180:00:00` + `SAT 12:00 ET`（**唯一标题**） | JBM Medium 跟踪 | bone on void | — | G3 PASS；此前无标题 |
| 24 | 88.30–91.67 | 3.37 | card-d AGE I | 保留 `AGE I — DAWN OF THE TOOL` + 15 格进度条 + `E01 / 12 · THE SALT FLAT RELIC` | JBM | bone | — | OCR PASS |
| 25 | 91.67–95.00 | 3.33 | card-f PAIRED（H4#3 91.658） | `PAIRED.` 置于闭合 **WHITE** 环内，`•• ••` 在上，`PLAYER TWO: ACCEPTED` 在下 | JBM ExtraBold | WHITE 环 | — | 环闭合；G3 PASS |
| 26 | 95.00–100.00 | 5.0 | 收尾 hero hold | ★ keyart-01-v3（或 Second Player 定格）缓拉；不复用旧 keyart | 50mm 锁定，pull-out ≤2% | bone 环；moss/fog | hald-dawn | 非 keyart-01-v2；无人类剪影 |
| 27 | 100.00–104.20 | 4.2 | end slate | 保留 end slate+disclosure；核对称谓；102.29 起静默 | JBM | bone | — | disclosure；G3 |

注：若音频允许重排（推荐），把唯一鼓点从 50.578 移到 teal→crimson 环切（two-hander 或桥前），走廊改无鼓 cluster；保持 G6 全部指标。

## 5. 实测命令与输出（摘录）

```bash
ffprobe -v error -show_entries format=duration,size:bit_rate -show_entries stream=codec_name,width,height,r_frame_rate -of json \
  out/dawn-of-the-planet-of-the-agents/deliverables/youtube/video/dawn-trailer-v3-1080p.mp4
# → h264 1920x1080 30/1, aac, duration 104.200000, size 191812834
python3 - <<'PY'  # EDL 分类时长（work/dawn/v3/edit/edl.json）
# → total 104.2 {'black':4.7,'still':30.93,'video':47.3,'card':21.27} = 4.5%/29.7%/45.4%/20.4%
PY
ffmpeg -v error -i <trailer> -vf "fps=2,scale=384:-1,drawtext=...:text='%{pts\:hms}'" f2/f%03d.jpg && tile 6x6  # 6 张 2fps 联系表
# 视频源 1fps 条带：01_reveal / v3-04-halcyon / v3-07-stargate / touchgate / white-room
magick fr-8.5.jpg  -resize 50% -colorspace gray -morphology Convolve '3x3: 0,1,0 1,-4,1 0,1,0' -format "%[fx:standard_deviation*255]" info:  # 24.25
magick fr-11.8.jpg -resize 50% ... # 30.39；fr-3.2 10.70；white-room-mid-3s 9.66
# PIL/numpy（S>0.5，0.08<=L<=0.92）：
# t=24 warm 40.9 / sat 43.2 / meanL 14.0；t=80 warm 42.7 / sat 47.5；t=59 teal 16.14 + green 6.56
# t=17 green 1.06 / warm 0.37 / black 30.9；t=70 meanL 92.0 / black 5.1；halcyon@5s sym 0.897 / black 72.87 / red 32.63
# keyart sym 0.766 / black 14.16；poster sym 0.932 / black 45.19；dawn-head meanL 35.99 / sat 9.51 / black 0.85
rg -n -i -o '2001|kubrick|space odyssey|stargate|...' work/dawn/v3/shots
# → v3-04-...json:9:Kubrick；v3-07-...json:9:Stargate/2001/Space Odyssey
```

## 6. 缺口与风险
- **余额/产出**：p-plates 因 402/超时只交付 5 张；KORVUS、saltflat-edgeon/frontal、white-room、second-player、bridge、tribe、twohander、keyart/poster v3 全缺（SOURCE p-plates）。
- **G1 侧车**：v3-04/v3-07 侧车已带 `Kubrick`/`2001: A Space Odyssey` 并随包发布，需清洗或重生成；v4 预提交 lint 必须覆盖 `stargate|2001|kubrick|space odyssey` 且失败即阻断。
- **口型/手指数冲突**：G5 要求 5 指，r26 GP-08 写 `four-fingered`；v4 统一 5 指。蕨肩 canon 左 vs 已产两 plate 右，需父级拍板（建议锁右并改 canon，省重生成）。
- **声音期限**：7 个 Default 声音 2026-12-31 到期；v4 新 VO/重录需在到期前锁定。
- **技术上限**：AMR 视频 1080p；无 seed，连续性靠 plate 集；kling 带首帧必须 `adaptive`（16:9 会被拒）；seedance 出 HEVC 24fps+32 kHz AAC，需 conform。
- **动作缺口**：现无任何 simian 角色动态镜头、无桥段、无 Second Player；v4 若只做图不做视频，仍过不了 G7 的"tribe/bridge/Second Player 帧"与"handheld only on bridge"。
- **比例/画幅**：bible 2.39 vs 2001 原片 2.20；需统一；poster v2 不可称 8K。

## 7. 给 v4 生产波的可执行建议（按 ROI 排序）
1. **先做 plate 根节点**（低成本、决定一切）：Monolith-1 v4（按 §3.2 prompt 修正，sunburst 4K high，n=3 选一，≈$0.16）→ saltflat-edgeon-v3（nb3 4K，pre-dawn，≈$0.11）→ saltflat-frontal-v3（同地点编辑，≈$0.11）；DAWN v4 head/body（修正吻板/眼/材质/体型，≈$0.11）；KORVUS head/body（≈$0.11）；white-room-v3（≈$0.05）；second-player（nb3 8K，≈$0.34）；bridge/tribe/keyart/poster 依 r26/r27 队列（≈$1.0）。一轮约 **$1.5–2.0**（INFERENCE，catalog 价）。
2. **视频波**（按 v4 逐镜表 ★）：reveal 同地点 kling 10 s（adaptive，≈$2.2）；two-hander teal→crimson kling 8 s（≈$1.8，crimson 末帧本地 magick 派生）；KORVUS CU kling 5 s（≈$1.1）；bridge war seedance 12 s 或 wan prime 10 s（≈$2.8–6.8）；white room kling i2v 6 s（≈$1.3）；DAWN brow-lift kling 5 s（≈$1.1）；second-player kling 10 s（≈$2.2）。合计约 **$12–18**（INFERENCE）；先各 1 次，不 reroll 超过 2 次。
3. **本地 $0 修复**：white room 弃用旧 FX 等新 plate；touchgate 剪 6–7 s+硬切 insert；stargate 走廊用 ffmpeg 去粉/去绿并叠加 JBM 字形 slit-scan；crimson 环帧用 r28 的 `magick` HSL mask 派生；所有静帧删 Ken Burns，改锁定或 ≤2% 单轴推。
4. **剪辑/版式**：card-b 删标题只留 tagline；标题只在 84.4 出现；删旧 `01_reveal`、删 2.0–4.6 的黑底发丝；keyart/poster 大教堂画面最多出现 2 次；主版加 2.39 遮幅（或父级拍板 2.20）。
5. **调色/质感**：统一 hald-dawn（void-native bypass、white room identity）；撤下暖金 `character-dawn-v2`；加 65mm 颗粒+halation；bridge 用独立桥版（钢灰+钠火+crimson，黑 ≥8%）。
6. **新增验收门（并入 G2/G5/G7）**：① Monolith 正面"无脸"检查（无耳/眼/嘴读感，5 人盲测 ≥4/5 说 "monolith/controller" 且 0/5 说 "face/animal"）；② 环状态日志（每镜 1 个合法状态，硬切，无 crossfade）；③ handheld 帧计数器（桥/Overwrite 之外必须 0）；④ simian 比例自动量测（臂展/腿长/指节高度，5 指）；⑤ mirror corr 0.75–0.92；⑥ 静帧推拉 ≤2% W/10 s、无 5×+ 插帧；⑦ 侧车 lint 覆盖 `stargate|2001|kubrick|space odyssey`。
7. **不要做**：不要重拍 2001 名场面；不要给巨石加魔法光晕/漂浮；不要把人类剪影放进拱门；不要用 god rays+橙青；不要在生成图里出字；不要称 poster 8K。
