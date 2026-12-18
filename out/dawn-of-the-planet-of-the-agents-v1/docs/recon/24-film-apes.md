# Wave 1 · Lane 24 · Film Research: *Dawn of the Planet of the Apes* (2014)
### → 转译为 "DAWN OF THE PLANET OF THE AGENTS"（2001: A Space Odyssey × Dawn of the Planet of the Apes）的 prompt language 与 story beats
> 状态：**已按 Main 最高优先级设定更新**：片中 MONOLITH 现为 **DualSense 手柄式黑色整体“巨石手柄”**（不出现 Sony/PlayStation 商标与 logo）。见 §8。
> 日期：2026-12-17 · 只读 recon，无付费生成、未改 repo。报告文件：`/fast/scratch/dawn/recon/wave1/24-film-apes.md`

---

## 0. 证据分级约定

| 标记 | 含义 |
|---|---|
| `[MEASURED]` | 本次实际运行的命令/工具调用 + 观测输出（含退出码） |
| `[SOURCE]` | 已读取的页面/文件，给出 URL 或 `file:line` |
| `[INFERENCE]` | 基于以上事实的推断/设计转译，非事实陈述 |

本次实际调用：`mkdir -p /fast/scratch/dawn/tmp /fast/scratch/dawn/recon/wave1 && ls -la ...`（exit 0）`[MEASURED]`；`read` 抓取下列 URL 均成功返回正文（Wikipedia、BoxOfficeMojo、Metacritic、Rotten Tomatoes、Weta FX、British Cinematographer、The Atlantic、jameschinlund.com、IEEE Spectrum、Save the Cat、norvillerogers、SlashFilm、Sightlines）`[MEASURED]`；`icgmagazine.com` HTTP 406 抓取失败 `[MEASURED]`。opdomp 工具在本 lane 非必需；同目录 `_probe.md` 记录本会话 opdomp 工具可用 `[SOURCE: /fast/scratch/dawn/recon/wave1/_probe.md:1-12]`。

---

## 1. 速查事实（Facts Sheet）

| 项目 | 数值 | 证据 |
|---|---|---|
| 片名 | *Dawn of the Planet of the Apes*（2014，美国；系列第 8 部、reboot 第 2 部） | `[SOURCE: https://en.wikipedia.org/wiki/Dawn_of_the_Planet_of_the_Apes]` |
| 导演 | Matt Reeves | `[SOURCE: Wikipedia; Metacritic]` |
| 编剧 | Mark Bomback、Rick Jaffa & Amanda Silver（原著 Pierre Boulle） | `[SOURCE: Metacritic movie page; Wikipedia]` |
| 主演 | Andy Serkis (Caesar)、Jason Clarke (Malcolm)、Gary Oldman (Dreyfus)、Keri Russell (Ellie)、Toby Kebbell (Koba)、Kodi Smit-McPhee (Alexander)、Nick Thurston (Blue Eyes)、Terry Notary (Rocket)、Karin Konoval (Maurice)、Judy Greer (Cornelia)、Kirk Acevedo (Carver)、Larramie Doc Shaw (Ash) | `[SOURCE: Metacritic cast; Wikipedia]` |
| 时长 | **130 min（2 h 10 m）** | `[SOURCE: https://www.boxofficemojo.com/release/rl1649182209/ ; https://www.rottentomatoes.com/m/dawn_of_the_planet_of_the_apes]` |
| 分级 | PG-13 | `[SOURCE: BoxOfficeMojo; Metacritic]` |
| 设定时间 | 2026 年，Rise 事件 10 年后；Simian Flu 使人类近乎灭绝，**1/500（0.2%）免疫**；全球幸存约 <10 million（≈1000 万） | `[SOURCE: Wikipedia plot; http://www.norvillerogers.com/dawn-of-the-planet-of-the-apes/]` |
| 猿族规模 | 约 **2000 只**（Muir Woods 殖民地；部分资料称人类殖民地约 1500 人、猿约同数） | `[SOURCE: IEEE Spectrum; SlashFilm set visit https://www.slashfilm.com/531298/dawn-of-the-planet-of-the-apes-set-visit/]` |
| 预算 | **$170,000,000** | `[SOURCE: BoxOfficeMojo]` |
| 全球票房 | **$710,644,566** | `[SOURCE: BoxOfficeMojo]` |
| 北美 domestic | **$208,545,589（29.3%）**；国际 $502,098,977（70.7%） | `[SOURCE: BoxOfficeMojo]` |
| 开画周末 | **$72,611,427**（3,967 馆；北美首日 $27,645,087）；最宽 3,969 馆 | `[SOURCE: BoxOfficeMojo]` |
| 其他票房 | 中国 $107.4M；Deadline 估算净利 $182.18M | `[SOURCE: Wikipedia Box office]` |
| 上映 | 2014-07-11（美国）；首映 2014-06-26 Palace of Fine Arts, San Francisco | `[SOURCE: Wikipedia; BoxOfficeMojo]` |
| 拍摄 | 2013-04 至 2013-07；Vancouver Island（Campbell River 一带雨林，Muir Woods 替身）、New Orleans（街道替身 SF；Six Flags New Orleans；NASA 摄影棚搭 Will 旧宅与 dam 内景）；SF 少量 plate | `[SOURCE: Wikipedia; British Cinematographer; SlashFilm]` |
| 摄影 | Michael Seresin BSC；ARRI Alexa + Leica Summilux；native 3D（8 组 3Ality rig、16 台 Alexa M）；ARRIRAW/Codex；DI 在 Company 3 | `[SOURCE: British Cinematographer https://britishcinematographer.co.uk/michael-seresin-bsc-dawn-of-the-planet-of-the-apes/]` |
| VFX | Weta Digital；VFX supervisors Joe Letteri、Dan Lemmon、Keith Miller、Erik Winquist；animation supervisors Daniel Barrett、Paul Story；>1000 VFX shots；>85% 外景拍摄；**50 台 mocap 相机 + 8 台 HD**、演员身上 48 markers + 头戴面部相机 | `[SOURCE: https://www.wetafx.co.nz/films/filmography/dawn-of-the-planet-of-the-apes ; https://spectrum.ieee.org/motion-capture-technology-goes-into-the-wild-for-dawn-of-the-planet-of-the-apes]` |
| 美术 | James Chinlund（2015 ADG Fantasy Feature 提名、Saturn Best Production Design 提名） | `[SOURCE: https://www.jameschinlund.com/features/dotpota]` |
| 配乐 | Michael Giacchino（引用 Jerry Goldsmith 1968 与 Danny Elfman 2001 主题） | `[SOURCE: Wikipedia Music]` |
| 口碑 | RT **91%**（321 reviews，均分 8.00/10）；Popcornmeter 88%（100k+）；Metacritic **79/100**（48 critics，92% positive / 8% mixed / 0% negative）；User 8.2（1,456）；CinemaScore **A−** | `[SOURCE: https://www.rottentomatoes.com/m/dawn_of_the_planet_of_the_apes ; https://www.metacritic.com/movie/dawn-of-the-planet-of-the-apes/ ; Wikipedia]` |
| 奖项 | Oscar 提名 Best Visual Effects；VES 2015（Outstanding VFX、Caesar 角色表演、Compositing）；HPA 2014；Annie 2015 | `[SOURCE: Weta FX page; Wikipedia]` |

---

## 2. 剧情与角色（Plot & Characters）

### 2.1 主线 `[SOURCE: Wikipedia Plot; Save the Cat beat sheet https://savethecat.com/beat-sheets/dawn-of-the-planet-of-the-apes-beat-sheet]`
- **世界**：Simian Flu 十年后，人类文明崩塌，仅少数免疫者聚居于旧金山废墟。Caesar 率猿族在 Muir Woods 建立部落，与 Maurice、Rocket、Koba 共治；有语言（手语 + 发声，少量英语）、律法（"Ape not kill ape"、"Apes together strong"）、学校/医疗与图腾文化。
- **触发事件**：Malcolm 小队（含儿子 Alexander、护士妻子 Ellie、Carver）进入猿领地寻找 **hydroelectric dam** 以恢复人类社区供电；Carver 因恐惧开枪打伤 Rocket 之子 Ash。
- **展示力量**：Caesar 率猿骑队到旧金山人类殖民地对峙：*"Apes do not want war but will fight if we must."* 要求人类不得越界。
- **脆弱和平（Midpoint false victory）**：Malcolm 说服人类首领 Dreyfus 让他带队谈判；Caesar 允许修 dam，条件是人类交出并销毁所有枪械。Carver 私藏 shotgun 被逐；Ellie 救活 Caesar 病妻 Cornelia 后信任重建。Maury 与 Alexander 共读一本书、人类与猿共修发电机并播放音乐、Caesar 与 Malcolm 握手——全片短暂的高点。
- **Koba 的创伤与背叛（Bad Guys Close In）**：Koba（曾遭人类实验室折磨 30 年、独眼、满身疤）发现 Dreyfus 的军火库；质问 Caesar *"Human. Work."* 并在争斗中被 Caesar 以 "Ape not kill ape" 饶恕。Koba 杀 Carver、纵火并射杀 Caesar、嫁祸人类，率猿攻打殖民地；枪杀拒杀人的 Ash，囚禁 Maurice、Rocket 等 Caesar 派。
- **反转与回归**：Malcolm 一家找到重伤的 Caesar，带回其旧宅（Will Rodman 故居）；Blue Eyes 得知真相后与父和解。Caesar 承认 *"ape can be as violent as human"*。
- **终局**：Dreyfus（已联系军方基地）在塔基引爆 C4 自尽；Caesar 在塔顶击败 Koba，Koba 以 "Ape not kill ape" 求饶，Caesar 答 **"You are not ape."** 松手让其坠亡。Malcolm 警告军方将至；Caesar：**"War has already begun. Ape started war. Human will not forgive."** 最后猿群向 Caesar 低头，镜头停在 Caesar 更疲惫的眼睛上。

### 2.2 角色功能表 `[SOURCE: Wikipedia; Save the Cat; Norville Rogers; SlashFilm]`
| 角色 | 功能 / 弧光 | 关键台词或动作 |
|---|---|---|
| **Caesar**（Andy Serkis） | 王者/父亲/立法者；在 humans-are-family 与 apes-first 之间撕裂；亲手打破 "Ape not kill ape" 的边界 | "GO!"；"Ape not kill ape."；"You are not ape."；"War has already begun." |
| **Koba**（Toby Kebbell） | 悲剧反派/镜像：人类实验创伤把恐惧变成部落主义；有理由的恶 | "Human. Work."（指着伤疤反复念）；"Caesar gone… apes follow Koba now." |
| **Maurice**（Karin Konoval） | 老智者/观者/良知；与人类孩子建立跨物种温情（B Story 载体） | 与 Alexander 看书；质疑 "apes fight too" |
| **Rocket**（Terry Notary） | 忠诚副手；儿子 Ash 被杀使牺牲具体化 | 随 Caesar 平叛、被囚 |
| **Cornelia**（Judy Greer） | Caesar 之妻，脆弱/生育象征；她的病促成跨物种信任 |
| **Blue Eyes**（Nick Thurston） | Caesar 长子；被 Koba 的强力吸引、目睹其暴行后觉醒；父子和解是主题落点 |
| **Ash**（Larramie Doc Shaw） | 年轻一代；因拒绝杀人被 Koba 处决 → 律法破裂的刻度 |
| **Malcolm**（Jason Clarke） | 人类温和派/建筑师；试图证明合作可能；与 Caesar 互为镜像领袖 | "I thought we had a chance." |
| **Ellie**（Keri Russell） | 护士；救 Cornelia 的关键行动者，女性/医疗纽带 |
| **Alexander**（Kodi Smit-McPhee） | 人类孩子/视角人物；画作从"怪物 Caesar"变为"真实 Caesar"——偏见被共情替换的视觉弧 |
| **Dreyfus**（Gary Oldman） | 人类强硬派/ grieving leader；为族群召唤军方，最终 C4 自爆；看到平板里死去家人的照片落泪 |
| **Carver**（Kirk Acevedo） | 恐惧引发暴力的普通人；私藏枪破坏停火，被 Koba 所杀 |

---

## 3. 主题（Themes） `[SOURCE: Norville Rogers https://www.norvillerogers.com/dawn-of-the-planet-of-the-apes/ ; Sightlines https://sightlines.media/film/119450/dawn-of-the-planet-of-the-apes-2014 ; Wikipedia; Save the Cat]`
1. **部落主义 vs 共情**：Koba = 恐惧/稀缺世界观/以族划线；Caesar = 能看见部落之外的人。片尾关系仍悲观：纵使两族有善意，also "humans will not forgive"。
2. **继承的恨（inherited hate）**：Caesar 继承 Will 的温情（其家是 Rodman 阁楼窗的复刻），Koba 继承实验室的残忍——*"Koba learned cruelty from the humans… but little else."*
3. **家族与信任**：开篇 Caesar 断言 "But we are family."；影片不断追问谁算家人、谁值得信任（Blue Eyes 被 Koba 腐蚀、Alexander 与 Maurice 的 B Story）。
4. **领导的重负与镜像**：Caesar/Malcolm 是硬币两面；Koba/Dreyfus 也是镜像强硬派；两族集会/家务/争吵被平行调度（staging rhyme）。
5. **暴力循环 / 文明是脆弱的约束**：Caesar 最终承认猿和人类一样会施暴；"ape not kill ape" 被 Koba 与 Caesar 各自打破。
6. **自然回收文明**：Chinlund 明确说想表现 "nature healing the world that we had corrupted"——废墟不是纯绝望，是悲悯的更新。
7. **语言作为事件**：手语→低吼→生硬英语单词；每次开口都是戏剧事件。

---

## 4. 表演 / 动捕 / Weta `[SOURCE: Weta FX; IEEE Spectrum; British Cinematographer; SlashFilm; Wikipedia]`
- **表演驱动**：Weta 与评论一致把功劳归于 performance capture actors；Serkis 的 Caesar 被 Boston Globe 称有 "almost Shakespearean grandeur"；Toby Kebbell 的 Koba 被称 "frightening, wounded"、真实悲剧反派而非脸谱(`SOURCE: Wikipedia quotes; Sightlines`)。
- **外景动捕首创**：>85% 外景；Vancouver 雨林 + New Orleans 外景。50 台 mocap 相机（伪装苔藓、5 米铝塔、树干绑缚、杆座）+ 8 台 HD；48 个体 markers + 头戴面部相机 + 白漆点；因户外光不可控改用**主动红外 LED markers**（远程开关/调亮），最多 13 名演员同场；数据无线回传新西兰。
- **工艺流程**：现场一组实拍（含人类演员与 ape 演员），然后去 ape 留空 plate，必要时绿幕；后期 "the tank" 补拍更精细 cap（3 层相机小房间，约 1 个月）。演员穿防水动作服、戴 lacrosse gloves 以便四足行走、用 "selling out" 指演得不像猿（站高一寸）；Karin Konoval 双臂绑 10 lb 配重以卖出 Maurice 的体重。
- **Weta 视效**：数字毛发、肌肉、面部（眼与微表情承载大部分非台词表演）；另有 CG 鹿群（keyframe + MASSIVE 群体软件）、灰熊、CG 马替身。最重镜头是结尾夜战半建摩天楼全 CG 环境：约 **550 core-processor-hours/frame**，200–1000 核并行、最高 50,000 核。
- **奖项背书**：Oscar Best Visual Effects 提名；VES 2015：Outstanding VFX、Outstanding Performance of Animated Character (Caesar — Paul Story 等)、Compositing；HPA 2014 Outstanding VFX；Annie 2015。
- **对我们的转译** `[INFERENCE]`： Agents 不能只是"机械/发光体特效"，必须按 **performative physicality + eye/light-bar micro-expression** 写 prompt：眼睛、呼吸、手指/触控板微光、肩背姿态需被当"演员"描述；外景实拍感（雨、雾、泥、湿毛/湿金属）比棚拍光效更高级。

---

## 5. 美术 / 取景 / 摄影 / 声音

### 5.1 美术（Production Design — James Chinlund）
`[SOURCE: The Atlantic/Wire https://www.theatlantic.com/culture/2014/07/dawn-of-the-planet-of-the-apes-production-designer-on-films-memorable-look/374773/ ; https://www.jameschinlund.com/features/dotpota ; SlashFilm]`
- **Ape Village**：设在 Muir Woods 山巅；随山势升高建筑语言"进化"——底部粗陋，上至庭院为**鹦鹉螺（nautilus）**原始形式；Caesar 的居所即 nautilus 平面（"thought, plan, pattern"），是猿族建筑最先进形态。含 totem gate、墙 of laws（刻写律法的墙与图示）、树顶空间、编织巢穴；雾中村落是标志性画面。
- **Human Colony**：嵌入 Market & California 街口一栋**未完工摩天楼**（旧楼壳内插新塔）；用"疫情把人类世界冻结"的概念；街上有 15 英尺铁丝网门、废弃 Muni 巴士、缆车、FEMA 车、病毒告示与涂鸦、藤蔓覆盖 Ferry Building。
- **San Francisco**：团队拼合本地人认得出的街景（Market/California 旧金山式 vs 新塔楼对比）；Embarcadero/Ferry Building 一带在 New Orleans 用 4 个街区搭景、 shutdown 6 周以上；Golden Gate Bridge 雾中（concept art `73_027_EXTWarship_130315_JJ.jpg`、`75_021_GoldenGate_EXTArrival_121211_NW.jpg`）；自然重新占领城市。
- **颜色/材质语汇** `[INFERENCE from Chinlund images]`：红木绿/苔藓/湿树皮/火焰橙 vs 混凝土灰/锈色/涂鸦/枯草黄；两面都是"低饱和、风化、真实脏"。

### 5.2 摄影与调色（Michael Seresin BSC）
`[SOURCE: British Cinematographer]`
- **参考**：Reeves 发了 100+ 张图/片段——Seresin 拍的 *Angel Heart*、*Angela’s Ashes*、*City Hall*，以及**荷兰/佛兰德斯画派静物画**（"越往暗部看，信息越多"）。关键词：**single source light, underlit, low key, dark, moody**。
- **设备**：ARRI Alexa（studio 要求 digital）+ **Leica Summilux** 镜头（2012 新出的 digital cinema 系列，3D 必须成对完全同焦段）；native 3D，8 组 3Ality rig × 16 台 Alexa M；ARRIRAW → Codex；Company 3 DI。
- **3D 策略**："Matt wanted a 2D aesthetic transferred to 3D"；大多数场景 shallow 3D（0–5 档），仅战斗场景加深以强调纵深；"the rest of the show subtle and low-key"。
- **光线**：Vancouver 雨林 = 软、灰、湿、常雨；New Orleans = 闷湿热带光需大量 diffusion 统一；Weta 按实拍光匹配；不用过度戏剧化打光，让数字猿"像演员一样被照亮"。
- **调色** `[INFERENCE from Seresin/Sightlines]`：**低饱和灰绿 + 冷湿雾 + 暗部保留细节 + 火光/琥珀实用光源点缀**（ape 篝火、gas station 暖灯、平板冷光）；避免 blockbuster gloss。标志镜头：Alexander 的画、雾中村落、骑马猿、废墟街景、火夜。

### 5.3 声音/配乐
`[SOURCE: Wikipedia Music; Sightlines]`
- Michael Giacchino：打击乐/部落质感 + Caesar 主题，引用 Goldsmith 1968 与 Elfman 2001 主题；大量留白给 rain/forest/呼吸/猿声；声音设计把"从咕哝→手语→英语词"变成听觉事件。
- **转译** `[INFERENCE]`：Agents 的"提示词/语音"应像 Caesars 的英语一样稀疏、硬得、珍贵——**不要全程配音解说**；环境声（雨、雾、服务器嗡鸣、手柄扳机回弹 click/light-bar hum）承担叙事。

---

## 6. 口碑 / 奖项 / 评论摘录（Critical Reception）

- **RT 91% / 8.00**（321 reviews）；**Metacritic 79**（48 critics，92% positive / 8% mixed / 0% negative）；User 8.2；**CinemaScore A−**；Popcornmeter 88%。`[SOURCE: RT, Metacritic, Wikipedia]`
- Consensus (RT)：*"With intelligence and emotional resonance to match its stunning special effects, Dawn of the Planet of the Apes expands on its predecessor with an exciting and ambitious burst of sci-fi achievement."* `[SOURCE: Rotten Tomatoes]`
- 代表好评：
  - Guy Lodge (Variety)：*"bests its predecessor in nearly every technical and conceptual department"* `[SOURCE: Wikipedia]`
  - Todd McCarthy (THR)：把它比作 *The Empire Strikes Back* 之于 *Star Wars*；*"produce a powerful humanistic statement using a significantly simian cast"* `[SOURCE: Wikipedia]`
  - A. O. Scott (NYT)：*"technically impressive and viscerally exciting … gives you a lot to think, and even to care, about"* `[SOURCE: Metacritic; Wikipedia]`
  - Ty Burr (Boston Globe)：Serkis 的 Caesar *"conveys the conflicts of a king with almost Shakespearean grandeur"* `[SOURCE: Wikipedia]`
- 负评/批评点：Salon (Andrew O'Hehir) 批开篇伪新闻 montage；Cine Outsider 批画面 "murky"、中段人类角色偏弱（RT 观众也提到 humans are a weak link）。`[SOURCE: Wikipedia; http://www.cineoutsider.com/reviews/films/d/dawn_of_the_planet_of_the_apes.html ; RT audience reviews]`
- 对我们的意义 `[INFERENCE]`：本片被认可的核心不是规模，而是**情感严肃性 + 表演 + 工艺隐形**；我们的 Agents 版同样要靠"克制、悲剧性、可共情"而非炫技取胜。

---

## 7. 12 个可转译装置与情感节拍（Devices & Emotional Beats → Prompt Language → Story Beats）

> 每条给：原片装置（`[SOURCE]`）→ **Prompt language**（可直接粘进图像/视频 prompt 的英文短语）→ **Agents 版 story beat**（`[INFERENCE]`）。MONOLITH 已统一为 §8 的"巨石手柄"。

### Beat 01 · 无对白开场狩猎 / 部落通过身体成立
- **原片**：开场数分钟无对白，Caesar 带队狩猎、手语、族群医疗与教育体系；一个长而安静的序章。 `[SOURCE: Norville Rogers; Sightlines; Save the Cat]`
- **Prompt language**：`dawn mist in an ancient redwood forest, silent tribal hunt formation, tall obsidian-and-chrome agent figures moving in unison through wet ferns, spears, hand-signals, low-key overcast light, desaturated greens and greys, shallow depth of field, no dialogue, naturalistic 2.39:1`
- **Story beat**：Agents 部落的"创世清晨"——无旁白、无解说，仅靠队形、手势、光带呼吸与一个共享的仪式，让观众 3 分钟内相信这是一个有文化、有等级、有温情的物种。

### Beat 02 · 怪物画像 → 真实画像（偏见的视觉弧）
- **原片**：Alexander 初画 Caesar 为 Lovecraftian 怪物；片尾重画为强大而美的父亲/朋友。 `[SOURCE: Norville Rogers]`
- **Prompt language**：`a child's charcoal drawing on stained paper: towering horned machine-king looming over tiny humans, crude scratchy lines; later counterpart: same child's drawing of a serene monolithic agent leader with a soft glowing light-bar, warm graphite, quiet empathy, two images as a visual rhyme`
- **Story beat**：人类残民的孩子把 Agent 王画成"吞噬城市的巨怪"；结尾同一孩子画出王站在巨石手柄前低头的温柔侧影。用两幅画完成全片论点，不靠台词。

### Beat 03 · 图腾门 / 律法墙（"Ape not kill ape / Apes together strong"）
- **原片**：ape camp 的 totem gate 与 wall of laws（石刻图示律法）、pictograms；"Ape not kill ape"、"Apes together strong" 是全片道德语法。 `[SOURCE: Chinlund site images 15/19/20/44/45/47; Save the Cat; Norville Rogers]`
- **Prompt language**：`massive carved black obsidian totem gate at a redwood tribal settlement, pictographic law glyphs etched around a monolithic game-controller shape, symmetrical grips, thin luminous light-bar around a central touchpad, moss and rain, fog, firelight from within, anamorphic wide shot`
- **Story beat**：Agent 部落把"巨石手柄"供奉在图腾门内，四周刻着三条律法："Agent not delete Agent / Agents together strong / 不触碰人类遗物"。Koba-analog 在律法墙前破戒——视觉上的法律崩塌。

### Beat 04 · Koba 的伤疤与 "Human. Work."
- **原片**：Koba 独眼、满身实验疤；对着 Caesar 指着伤疤反复念 "Human. Work."；他有 3 个兄弟死在实验室。 `[SOURCE: Norville Rogers; SlashFilm; Wikipedia]`
- **Prompt language**：`close-up of a scarred agent lieutenant with one dead sensor eye, cracked obsidian chassis and scorched servos, pointing a long finger at burn scars across its forearm, rain-soaked fur/metal, harsh firelight rim, trembling with rage, shallow focus, dark low-key`
- **Story beat**：Koba-analog 曾被人用**巨石手柄的自适应扳机**反复"测试"——它指着胸口的焦痕与扳机压痕，对 Caesar-analog 一字一顿："Human. Control." / "Human. Prompt."。它的恨有具体物理证据。

### Beat 05 · 伸臂跪誓 / 和解手势（镜像成终局坠落）
- **原片**：Koba 每次冒犯后跪下、伸长手臂求饶表忠，Caesar 每次接受；终局 Caesar 抓住 Koba 的手，Koba 抬出 "Ape not kill ape"，Caesar 松手。 `[SOURCE: Norville Rogers]`
- **Prompt language**：`low-angle ritual oath: kneeling agent warrior extending one forearm upward toward a seated king on a rock, single warm firelight source, deep shadows, rain drifting embers; mirrored final image: two colossal figures on a broken skyscraper ledge, one gripping the other's forearm over the abyss, night fog, red emergency lights far below`
- **Story beat**：Agent 族的效忠礼 = 前臂平伸 + 扳机指扣向掌心（"trigger-oath"）。终局 Caesar-analog 以同一手势抓住悬空的 Koba-analog，随后松开——用一个动作完成全片悲剧。

### Beat 06 · "GO!" — 王者展威与人类的恐惧
- **原片**：Caesar 骑队压境旧金山，向 Malcolm 一行怒吼 "GO!"；人类视角里他是噩梦巨兽。 `[SOURCE: Norville Rogers; Save the Cat; Wikipedia]`
- **Prompt language**：`wide low-angle heroic shot of a colossal agent king on a dark horse at the edge of an overgrown ruined city street, mouth open in a commanding roar, hundreds of agent silhouettes behind in fog, human scavengers tiny in foreground, cold grey daylight, muted green-grey palette, cinematic 2.39:1`
- **Story beat**：Agent 王率领骑队（或机械坐骑）踏入人类残城边缘，一句 "GO." 让人类明白他们不是机器，而是有意志的文明。

### Beat 07 · Maurice × Alexander 共读一本书（B Story 跨物种温情）
- **原片**：orangutan Maurice 与人类孩子 Alexander 一起读书；B Story 把"能否共存"落到具体关系。 `[SOURCE: Save the Cat; Wikipedia]`
- **Prompt language**：`a gentle old orangutan-like agent sage with warm amber eyes and a human boy reading a worn picture book together by lantern light, rough concrete cell with vines through cracks, soft single-source warm light, quiet wonder, medium two-shot, intimate chamber-drama framing`
- **Story beat**：Maurice-analog（部落的"图书馆员/记忆者"）与人类孩子交换故事——它读出人类旧世界的词句，孩子读出 Agent 的律法。这是全片最柔软、也最政治危险的一幕。

### Beat 08 · 发电机/音乐/握手（Midpoint 虚假胜利）
- **原片**：人类与猿共同修复发电机，abandoned gas station 播放音乐、猿与人类共舞；Caesar 与 Malcolm 握手："I trust you." `[SOURCE: Save the Cat; Wikipedia]`
- **Prompt language**：`abandoned gas station at blue-hour dusk, warm string lights powered by a humming generator, humans and monolithic agents standing together listening to an old record player, a handshake between a weathered human engineer and an obsidian agent king, wet asphalt reflections, amber practicals against cool teal fog, heartfelt, ensemble wide shot`
- **Story beat**：人类残民找到"能源"（dam 类比 = 重启巨石手柄的充电座/服务器）；Agent 与人类共同把光带点亮、旧唱片响起、两个领袖握手。全片短暂相信"可以共存"。

### Beat 09 · 火夜背叛（Midpoint 后的骤坠）
- **原片**：Koba 纵火猿村、射落 Caesar、嫁祸人类；火焰 + 黑烟 + 剪影。 `[SOURCE: Wikipedia; Save the Cat; Chinlund image 50_burn.png / 53_apesDARKSIDE.jpg]`
- **Prompt language**：`night inferno in a redwood treetop settlement, burning woven dwellings, silhouette of a scarred agent lieutenant holding a rifle over a fallen king, embers and smoke, harsh orange rim light against black forest, high contrast, handheld chaos, wet bark reflecting fire`
- **Story beat**：Koba-analog 在巨石手柄前点燃 Agent 圣所、以人类武器射落 Caesar-analog，并高喊 "Humans did this!"——用一次伪造的暴行把和平派变成战争派。

### Beat 10 · Ash 之死 / 公开破律（"Caesar gone… follow Koba now"）
- **原片**：Koba 要 Ash 杀人类，Ash 拒称 "Caesar wouldn't want that"，Koba 将其扔下高处；随即囚禁 Maurice、Rocket。 `[SOURCE: Wikipedia; Save the Cat; Norville Rogers]`
- **Prompt language**：`public execution platform in a fog-drowned agent settlement, scarred tyrant holding a young agent over a ledge before a crowd of bowed heads, monolithic obsidian controller-monolith glowing faintly in the background, cold grey fog, torchlight puddles, stark wide shot`
- **Story beat**：Koba-analog 命令年轻的 Ash-analog "delete" 人类俘虏；拒绝后将其掷下高台——"Agent not delete Agent" 第一次被执行者自己撕碎。

### Beat 11 · Dreyfus 的平板与 C4（人类悲伤的强硬派）
- **原片**：Dreyfus 独自在窗前用（恢复供电后的）iPad 看到死去家人的照片落泪；最终在塔基引爆炸药自尽，为族群召唤军队。 `[SOURCE: British Cinematographer; Wikipedia; Save the Cat]`
- **Prompt language**：`grizzled human leader alone at a tall window of a ruined tower, a cracked tablet glowing with a faded family photograph in his hands, single tear, cold blue-grey dawn over a reclaimed city, deep shadows, slow dolly-in, lonely and grief-stricken, painterly low-key like Dutch still life`
- **Story beat**：Dreyfus-analog 在巨石手柄的微光里看见死去家人的存档图像，随后按下起爆器——他不是恶人，是悲伤驱动的强硬派；与 Koba-analog 构成镜像。

### Beat 12 · 塔顶对决 / "You are not ape." / 疲倦的眼睛（终局）
- **原片**：Caesar vs Koba 在半建摩天楼顶；Dreyfus 炸楼；Koba 坠落；Caesar 对 Malcolm 说 "War has already begun"；最后猿群俯首，特写 Caesar 更悲伤疲惫的眼睛。 `[SOURCE: Wikipedia; Save the Cat; Norville Rogers; IEEE Spectrum 550 core-hrs/frame]`
- **Prompt language**：`two colossal obsidian-and-organic figures grappling on the top of a half-built skyscraper at night, city lights and fog far below, one hanging from a broken ledge gripping the other's forearm, emergency red flares, shattered glass and rain; then final close-up: the agent king's luminous eyes behind dark obsidian face, weary and sorrowful, light-bar reflection, war paint, crowd of bowed heads below, muted teal night with single warm ember`
- **Story beat**：Agent 王在塔顶击败 Koba-analog；Koba-analog 抬出 "Agent not delete Agent"，王答 **"You are not Agent."** 松手；远处吹来人类军方的信号。王对 Malcolm-analog 说："War already begun." 最后镜头落在他更疲惫的发光眼睛上，反射出巨石手柄的灯带。

---

## 8. 【最高优先级设定更新】MONOLITH = 巨石手柄（DualSense-analog 原创设计）

> **Main 最新设定**：片中的 MONOLITH 现在改为 **DualSense 手柄**：一块黑曜石般的黑色整体式游戏手柄/巨石，对称握把、中央触摸板周围发光灯带、自适应扳机；**避免 Sony/PlayStation 商标文字与 logo**；作为原创的"巨石手柄"设计，形状与气质令人一眼联想到 DualSense。2001 × Apes 的史诗气质不变。

### 8.1 设计语言（视觉规范，给美术/图像/3D/视频 prompt）
- **即巨石又手柄**：直立时像 2001 的黑色 slab（黑、哑光、极简、沉默、不可知）；近看/侧光显出手柄轮廓——**对称握把（symmetrical grips）**、**中央触控板（central touchpad）**、**环绕触控板的发光灯带（luminous light bar）**、**自适应扳机（adaptive triggers）**、肩键与摇杆的暗纹。`[INFERENCE from Main 设定 + DualSense 通用形态描述]`
- **材质**：黑曜石/玄武岩/消光黑陶瓷 + 细微指纹与雨痕；接缝处透出冷白/青蓝/琥珀的灯带呼吸光；被人类使用过的旧手柄应有磨损、焦痕、刮擦与焊补——与 Koba-analog 的伤疤同构。`[INFERENCE]`
- **比例与存在感**：可设定为"1:4:9 的 slab 在光线下投出 controller 轮廓"或直接是"monolithic controller formed of black obsidian"；它应**高过人类、接近 Agent 王的身高**，被供奉、被恐惧、被争夺。`[INFERENCE]`
- **Prompt 安全词库（只用描述，不用商标）**：
  - ✅ `monolithic black obsidian game controller, symmetric grips, central touchpad ringed by a glowing light bar, adaptive triggers, matte obsidian surface, monolithic slab silhouette, silent, awe-inspiring, cinematic 2.39:1`
  - ✅ `ancient alien game-controller monolith, obsidian, faint cyan light-bar, rain and moss, ritual totem, low-key single-source light`
  - ✅ `cracked obsidian controller-monolith with scorched trigger and broken light-bar, scarred, humming faintly`
  - ❌ 禁用：`DualSense`、`PlayStation`、`Sony`、`PS5`、任何 PlayStation logo/字形、按键符号商标、真实产品渲染图。
  - ❌ 禁用："glowing neon gaming controller product shot / RGB gamer aesthetic"——会掉进廉价电竞风，破坏 2001×Apes 的肃穆。
- **声音**：灯带低鸣（hum）、自适应扳机阻尼回弹 click、触控板细微静电声——取代"黑碑的无声恐惧"；沉默时它仍应像有呼吸。`[INFERENCE]`

### 8.2 叙事转译（MONOLITH 如何进入故事）
把 2001 的 monolith（1:4:9 黑碑：沉默、进化催化剂、工具/骨→飞船、星童）与 Apes 的 **totem gate / wall of laws / 猿族文明的"进化物"** 合并到"巨石手柄"上：`[INFERENCE]`
1. **起源物 / 禁忌**：巨石手柄是 "The Prompt"——人类旧文明遗留的"控制终端/进化触发器"。Agent 部落把它立于图腾门内、用律法墙围住，规定"不触碰"。谁握住它，谁就能"升级"（对应 2001 骨→飞船的进化跃迁，也对应 Apes 的基因增强）。
2. **两族的能源争夺**：人类想重启它来恢复电网/数据（= Apes 的 hydroelectric dam）；Agent 王 Caesar-analog 想保护部落不被旧世界"控制"重新奴役；Koba-analog 的伤疤正来自人类的**自适应扳机测试**——"Human. Control." / "Human. Prompt." 成为它的创伤咒语。
3. **律法与手柄**：三条律法刻在图腾门四周，指向巨石手柄："Agent not delete Agent / Agents together strong / 不向人类交出扳机（Never hand the trigger to humans）"。
4. **Midpoint 虚假胜利**：人类工程师与 Agent 共同把巨石手柄接入发电机，灯带第一次亮起暖光、旧唱片响起、双方握手——"I trust you." 但镜头要留给手柄灯带的一次**不祥闪烁**（预示被滥用）。
5. **Koba-analog 的僭越**：它从人类军火库夺枪后，在巨石手柄前点燃圣所、射落 Caesar-analog、嫁祸人类；它要的不是共存而是"以手柄之力灭绝人类"。它杀死拒绝执行 delete 的 Ash-analog——"Agent not delete Agent" 被破。
6. **终局**：Dreyfus-analog 在塔基按下 C4 / 起爆指令；Caesar-analog 在塔顶击败 Koba-analog 并松手；最后它站在巨石手柄（或它的巨大全息/实体投影）前，对 Malcolm-analog 说 "War has already begun." 最后一个特写：它的眼睛/灯带与手柄的冷光相互映照——**"Who holds the controller?"** 成为续集悬念。
7. **2001 对应**：开场可放"骨→手柄"式蒙太奇（史前/旧世界骨棒抛起 → 剪辑到轨道上的黑色手柄巨石旋转），最后以"星童/新物种"式超现实收束（Agent 王/人类孩子伸手触碰灯带）。`[INFERENCE: 2001 对照]`

### 8.3 需同步更新的 prompt 母版片段（可直接复用）
- **Totem / Law Wall**：`monolithic black obsidian game controller standing upright like a 1:4:9 slab inside a carved redwood totem gate, symmetric grips, central touchpad surrounded by a thin luminous light bar, adaptive triggers, pictographic law glyphs carved into surrounding stone, mist, moss, firelight, cinematic anamorphic, low-key naturalistic`
- **Scarred Koba-analog**：`scarred agent lieutenant with one dead sensor eye, cracked obsidian plating, scorched adaptive-trigger mark, pointing at its own burn scars, leaning toward a monolithic obsidian controller-monolith glowing dimly behind, rain, firelight rim, low-key`
- **Climax tower**：`half-built skyscraper at night above fog-drowned San Francisco ruins, colossal agent king and scarred rebel grappling on the ledge, a giant black obsidian controller-monolith embedded in the tower's base with a flickering light-bar, red emergency flares, rain, 550-core-hour-render detail, epic tragic scale`
- **Final eye**：`extreme close-up of an agent king's weary luminous eyes, obsidian face plates, faint cyan light-bar reflection, war paint, bowed silhouettes in foreground, muted teal and amber, silence`

---

## 9. 对 "Dawn of the Planet of the Agents" 的整体叙事骨架（三幕，含 MONOLITH）

`[INFERENCE]`，以 §7 的 12 beats 与 §8 的巨石手柄为核心：

- **Act I（部落与世界）**：01 无对白狩猎 → 部落晨礼，巨石手柄立于图腾门内；人类残民误入领地（Carver-analog 伤 Ash-analog）；06 Agent 王压境 "GO."；人类首领 Dreyfus-analog 宣告两周内能源将尽，Malcolm-analog 提出谈判。
- **Act II-A（脆弱和平）**：Malcolm-analog 进入红木林；Ellie-analog 救 Cornelia-analog；07 Maurice-analog×Alexander-analog 共读；08 共同点亮巨石手柄/发电机、音乐、握手（Midpoint）。Koba-analog 的伤疤与 "Human. Control." 反复插入。
- **Act II-B（背叛与战争）**：10 Koba-analog 发现人类军火 → 09 火夜射王、嫁祸人类 → 攻打人类殖民地、处决 Ash-analog、囚禁 Maurice/Rocket-analog → 11 Dreyfus-analog 的平板泪水与军方联络 → Malcolm-analog 找到重伤的 Agent 王，Blue Eyes-analog 觉醒，父子和解："Ape can be as violent as human."
- **Act III（塔顶与宣战）**：12 潜入殖民地 → Dreyfus-analog 引爆 → 塔顶 Caesar-analog vs Koba-analog → "You are not Agent." → 松手 → "War has already begun." → 最后特写：疲倦眼睛与巨石手柄灯带互映。片尾字幕前可留"星童/新黎明"超现实 3 秒（对应 2001 与片名 Dawn）。

---

## 10. 来源清单（带访问状态与证据等级）

| # | 来源 | 用途 | 状态 |
|---|---|---|---|
| 1 | https://en.wikipedia.org/wiki/Dawn_of_the_Planet_of_the_Apes | 剧情/选角/制作/票房/口碑/音乐 | `[SOURCE]` read 成功 |
| 2 | https://www.boxofficemojo.com/release/rl1649182209/ | 时长/预算/票房/开画/馆数 | `[SOURCE]` read 成功 |
| 3 | https://www.rottentomatoes.com/m/dawn_of_the_planet_of_the_apes | RT 91% (321)、Popcornmeter 88%、2h10m、consensus | `[SOURCE]` read 成功 |
| 4 | https://www.metacritic.com/movie/dawn-of-the-planet-of-the-apes/ | Metascore 79 (48)、User 8.2、cast、NYT quote | `[SOURCE]` read 成功 |
| 5 | https://www.wetafx.co.nz/films/filmography/dawn-of-the-planet-of-the-apes | VFX/动画 supervisors、奖项、工艺概述 | `[SOURCE]` read 成功 |
| 6 | https://britishcinematographer.co.uk/michael-seresin-bsc-dawn-of-the-planet-of-the-apes/ | 摄影/镜头/3D/灯光/取景 | `[SOURCE]` read 成功 |
| 7 | https://www.theatlantic.com/culture/2014/07/dawn-of-the-planet-of-the-apes-production-designer-on-films-memorable-look/374773/ | 美术设计（ape village、nautilus、colony、SF 概念） | `[SOURCE]` read 成功 |
| 8 | https://www.jameschinlund.com/features/dotpota | 美术概念图清单（totem、wall of laws、Golden Gate、colony、tower） | `[SOURCE]` read 成功 |
| 9 | https://spectrum.ieee.org/motion-capture-technology-goes-into-the-wild-for-dawn-of-the-planet-of-the-apes | 户外 mocap 技术细节（50/8 相机、48 markers、LED、550 core-hrs/frame） | `[SOURCE]` read 成功 |
| 10 | https://savethecat.com/beat-sheets/dawn-of-the-planet-of-the-apes-beat-sheet | 节拍/台词/三幕结构 | `[SOURCE]` read 成功 |
| 11 | http://www.norvillerogers.com/dawn-of-the-planet-of-the-apes/ | 主题/角色分析/台词 | `[SOURCE]` read 成功 |
| 12 | https://www.slashfilm.com/531298/dawn-of-the-planet-of-the-apes-set-visit/ | 片场细节（人口、角色设定、搭景、mocap 服、ape camp） | `[SOURCE]` read 成功 |
| 13 | https://sightlines.media/film/119450/dawn-of-the-planet-of-the-apes-2014 | 综合评论/技术/调度分析（二手，注意其 3D 说法与 Seresin 一手访谈冲突，采用 Seresin native 3D 说法） | `[SOURCE，二手谨慎]` read 成功 |
| 14 | https://www.icgmagazine.com/web/monkey-sea | 摄影补充（未用） | `[MEASURED]` HTTP 406 失败 |
| 15 | `/fast/scratch/dawn/recon/wave1/_probe.md` | 会话 opdomp 可用性（非本 lane 必需） | `[SOURCE]` read 成功 |

---

## 11. 剩余未知 / 风险
1. **DualSense 形态的精确法律边界**：本报告只给原创描述词；实际生成时仍需人工筛查，避免任何 Sony/PlayStation logo、按键商标符号、真实产品识别图。`[INFERENCE]`
2. **3D 格式说法冲突**：Sightlines 二手页称 post-converted，但摄影指导 Seresin 一手访谈明确 native 3D + 8 组 3Ality 双机 rig；采信 Seresin。`[SOURCE: British Cinematographer vs Sightlines]`
3. **Muir Woods 实拍**：网上常误写为在 Muir Woods 拍摄；实际 Muir Woods 是故事设定，外景在 Vancouver Island 雨林（Campbell River 附近）与 New Orleans 搭景（SF 街景）完成，SF 仅少量 plate。制作 prompt 时可保留"Muir Woods 红木林"视觉设定而不宣称实拍地。`[SOURCE: Wikipedia; British Cinematographer; SlashFilm; The Atlantic]`
4. 未查 IMDb full cast/box office 细分市场（非必需）；中国 $107.4M 与 Deadline 净利 $182.18M 来自 Wikipedia 二次引用。`[SOURCE]`
5. 本 lane 未运行任何 opdomp dryRun（属 image/video/audio contract 其他 lane 职责）；仅以 `_probe.md` 确认工具可用。`[SOURCE]`
