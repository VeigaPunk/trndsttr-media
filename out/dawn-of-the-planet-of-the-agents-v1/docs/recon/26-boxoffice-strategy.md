# 26 · Box-Office & Release Strategy — DAWN OF THE PLANET OF THE AGENTS

**Lane:** 26-boxoffice-strategy（wave 1 生产侦察，只读）
**日期：** 2026-12-17（Dunesday 前夜）
**项目：** *DAWN OF THE PLANET OF THE AGENTS* — 2001: A Space Odyssey × Dawn of the Planet of the Apes 气质的 180 小时（7.5 天）原创史诗；**MONOLITH = DualSense-气质原创「巨石手柄」**（obsidian 黑整体式手柄、对称握把、中央触摸板周围发光灯带、自适应扳机；禁止 Sony/PlayStation 商标文字与 logo）。
**证据等级：** `MEASURED`（本会话命令 + 退出码）、`SOURCE`（文件:行号 或 URL）、`INFERENCE`（显式假设的推断，所有预测均属此类）。
**纪律：** 未发起任何付费生成；`opdomp_models` 只读调用 1 次；未修改仓库文件；本文件为唯一写入。

---

## 0. 核心结论（给制作决策者）

1. **不要在 2026-12-18 与 Dunesday 正面抢银幕。** Dune: Part Three 与 Avengers: Doomsday 同日开画，后者 tracking $375–425M（Variety $400–425M；Disney 内部预期约 $310M），前者 $90–115M（BOW 预测 $90–120M），AMC 双片全球预售合计破 $100M 创历史纪录；Dune 拿下北美 IMAX **3 周独占**，Avengers 被迫推出自建 PLF 认证 **Infinity Vision** 且把片尾彩蛋绑到该认证影院。这是「双 IP 事件」不是可插足的档期。`SOURCE` [CNBC 2026-12-17](https://www.cnbc.com/2026/12/17/dunesday-disney-vs-warner-bros-opening-weekend.html)；[Box Office Watch 2026-11-23](https://boxofficewatch.com/analysis/december-2026-preview)；[AMC IR 2026-12-14](https://investor.amctheatres.com/news-events/press-releases/detail/448/avengers-doomsday-and-dune-part-three-combine-for-more-than-100-million-in-global-advance-ticket-sales-at-amc-theatres-and-odeon-cinemas-an-all-time-company-record)。
2. **定位 = 原创神话 / 反 IP 事件（"The Third Thing"）。** 不和 Avengers 比规模、不和 Dune 比明星；把 **180 小时** 与 **巨石手柄** 做成不可复制的「参与式文化事件」：一部只能在流媒体时代存在、必须靠观众接力/直播/马拉松才成立的巨片。`INFERENCE`
3. **主发行 = streaming-first + 分集矩阵，而非院线首映。** 平台硬上限实测：YouTube 12h/片（43200s，256GiB）、Vimeo 24h/片（86400s，300GB）、TikTok API 10min、X 默认 20min / Premium 6h、Spotify 仅发行商交付。180h 正好切出：**15 集 × 12h（YouTube）**、**8 集 Vimeo（7×24h + 1×12h）**、**1080 条 TikTok 10min**、**30 条 X 6h（Premium）**。`SOURCE` [platforms/youtube.json:21-22](platforms/youtube.json)；[platforms/vimeo.json:17-18](platforms/vimeo.json)；[platforms/tiktok.json:17-18,28-30](platforms/tiktok.json)；[platforms/x.json:29](platforms/x.json)
4. **影院/IMAX/70mm 走「限定活动放映 + 奖项资格放映」，不做虚假格式宣称。** 生成管线原生最高视频 1080p、图片可到 8K；4K 需静态大图/放大策略；IMAX/70mm 是策展与展映语言，不是摄制规格。`SOURCE` [docs/GENERATION.md:36-50](docs/GENERATION.md)；`INFERENCE`
5. **180h 是传播引擎，不是卖点数字本身。** Guinness 现有类目：最长电影 *Logistics* 857h（2012）、影院连续观影马拉松 121h18m、非停影院放映 250h（1992）、完整商业发行最长片 *Die Zweite Heimat* 25h32m——180h **不能**宣称 "world's longest film"；需与 GWR 预审一个准确新类目（如 longest continuous streaming premiere / longest marathon watching a single film）。`SOURCE` [GWR longest film made](https://www.guinnessworldrecords.com/world-records/69763-longest-film-made)；[GWR marathon watching films](https://www.guinnessworldrecords.com/world-records/longest-marathon-watching-films)；[GWR non-stop cinema show](https://www.guinnessworldrecords.com/world-records/69875-longest-non-stop-cinema-show)；[GWR longest commercially released](https://www.guinnessworldrecords.com/world-records/69767-longest-film-commercially-released-in-its-entirety)
6. **收入结构假设：广告/平台分成很薄，真正利润在赞助、周边（巨石手柄复刻）、限定放映、奖项/品牌与 OST。** 例如 100 万 watch-hours 的 YouTube 广告按显式推导仅约 $4k–32k；需要 merch/sponsor/theatrical 才能覆盖 180h 的制作与分发。`INFERENCE`（假设见 §8）

---

## 1. 竞争格局基线：Dunesday (2026-12-18)

| 事实 | 数值 / 描述 | 证据 |
|---|---|---|
| 同档双片 | *Avengers: Doomsday*（Disney/Marvel，Russo 兄弟，RDJ 饰 Doctor Doom，2h30m）与 *Dune: Part Three*（Warner Bros./Legendary，Villeneuve，Chalamet/Zendaya）均 2026-12-18 开画 | `SOURCE` [CNBC](https://www.cnbc.com/2026/12/17/dunesday-disney-vs-warner-bros-opening-weekend.html)；BOW |
| Avengers tracking | $375–425M 北美开画（Box Office Watch）；Variety $400–425M（4000 影院）；Disney 预期约 $310M；NRG 早期 >$270M；全球开画或 >$1B | `SOURCE` BOW；[Variety via Yahoo](https://www.yahoo.com/entertainment/movies/box-office-results/articles/avengers-doomsday-box-office-tracking-203310640.html)；[DisneyScoop](https://thedisneyscoop.com/avengers-doomsday-tracking-record-400-million-opening-weekend/) |
| Dune tracking | 北美开画约 $90–115M（约 $93–101M，系列新高；Part Two 为 $82.5M）；全球首周末近 $200M（CNBC）；最终北美预测 $315–400M | `SOURCE` [Box Office Watch](https://boxofficewatch.com/analysis/december-2026-preview)；CNBC；[Box Office Pro](https://www.boxofficepro.com/long-range-forecast-dune-part-3-aims-for-a-series-high-debut-as-it-opens-against-avengers-doomsday/) |
| 历史参照 | Endgame $357.1M 北美开画（2019）；2026 夏 *Spider-Man: Brand New Day* $360.1M 刷新开画纪录并达 $959.0M 北美 | `SOURCE` BOW |
| 预售 | AMC/ODEON 双片全球预售合计 >$100M，创公司历史纪录；部分转售座位炒到约 $300 | `SOURCE` [AMC IR](https://investor.amctheatres.com/news-events/press-releases/detail/448/avengers-doomsday-and-dune-part-three-combine-for-more-than-100-million-in-global-advance-ticket-sales-at-amc-theatres-and-odeon-cinemas-an-all-time-company-record)；CNBC |
| IMAX 格局 | Dune 锁定北美 IMAX **三周独占**；Avengers 无美国 IMAX，改用 Disney 自建 PLF 认证 **Infinity Vision**，片尾彩蛋仅 Infinity Vision 影院放映 | `SOURCE` CNBC；[tickerline](https://tickerline.io/avengers-doomsday-dune-part-three-dunesday-box-office-explained/) |
| 70mm | Dune 首波售票主要是 IMAX 70mm；全美仅约 25 块 IMAX 70mm 银幕，与 *The Odyssey* 共享 | `SOURCE` [Velvet Hollywood](https://velvethollywood.com/stories/dune-part-three-imax-70mm-los-angeles-screens-odyssey-return-tcl-chinese/)；BOW |
| 圣诞后一周 | *Jumanji: Open World*（Sony，12-25，预测开画 $45–60M）、*The Angry Birds Movie 3*（12-23，$9–16M）；*Zero A.D.* 已移至 12-11 避让 | `SOURCE` BOW |
| 2027 年 1 月 | 传统淡季；主要新片 *The Beekeeper 2*、*Children of Blood and Bone*（1-15）、*Animal Friends* / *Air Bud Returns*（1-22） | `SOURCE` [Popnerd](https://popnerd.app/en/new-movies-january-2027)；[CineSum](https://cinesum.com/release-calendar/2027/01) |
| 2027 年 12 月 | *Avengers: Secret Wars* 与 *The Lord of the Rings: The Hunt for Gollum* 再次同日对撞 | `SOURCE` CNBC |
| 奖项日历 2027 | 金球提名 2026-12-07；金球颁奖 2027-01-10；BAFTA 长名单 01-07、提名 01-19、颁奖 02-21；Oscar 提名投票 01-11→15、提名 01-21、颁奖 03-14 | `SOURCE` [Le Petit Jaune 2026-12-13](https://lepetitjaune.com/movies/awards-season-2027-key-dates-baftas-oscars-golden-globes/) |
| 本机/仓库基线 | `.venv/bin/media --version` → `media 0.1.0`，exit 0；`opdomp_models`（entitled）返回 26 个模型（含 `elevenlabs-music-v2`、`elevenlabs-v3`、`magi-2`、`nano-banana-3` 等），无定价字段；未做付费生成 | `MEASURED`（命令见 §11） |

**策略含义：** Dunesday 会吸干 12 月中旬全部媒体注意力与影院排片；对一部 180h 的 AI/原创长片来说，最佳姿态是 **不挡路、借势、错峰**：Dunesday 当周只做「预告/预告片/巨石手柄揭晓」的轻量蹭热点，把正式事件放到 2027 年 1 月淡季或与奖项季配合。`INFERENCE`

---

## 2. 定位：Original Myth vs IP Event

### 2.1 竞品本质
- **Avengers: Doomsday**：纯 IP 事件 / 粉丝必看 / 预售驱动 / 全球 $1B+ 开画预期。`SOURCE` BOW
- **Dune: Part Three**：作者导演 + 顶级 IP + IMAX 格式崇拜 + 三部曲完结。`SOURCE` BOW/CNBC
- **Dawn of the Planet of the Agents**：**没有现成粉丝盘子**，但拥有两者都没有的三件东西：
  1. **180 小时**（可参与、可直播、可马拉松的「时长事件」）；
  2. **2001 × Apes 的神话骨架**（人类黎明、工具/进化、巨石/猿 vs AGI agents）；
  3. **巨石手柄**（把 2001 的黑碑从「不可触碰的恐惧」转译成「握在手里的控制器」——人类用双手握住自己的进化工具，DualSense 气质但完全原创）。`INFERENCE`

### 2.2 一句话定位（供文案/媒体包使用）
- 英文主句：**"2001 meets Apes. 180 hours. One monolith you can hold."**
- 副句：**"The first blockbuster designed to be survived, not streamed."**
- 中文：**「把黑碑握在手里：一部 180 小时、只能靠观众接力活下来的电影。」**
- 传播母题：**Monolith = Controller = 人类给自己造的下一个进化按钮**；触摸板灯带颜色代表 agents 的「觉醒阶段」，自适应扳机代表「代价/阻力」，对称握把代表 2001 的 1:4:9 比例暗喻（可做产品设计彩蛋）。`INFERENCE`

### 2.3 与 IP 事件的差异化矩阵

| 维度 | Avengers / Dune（IP 事件） | Dawn of the Planet of the Agents（原创神话事件） | 证据/说明 |
|---|---|---|---|
| 门槛 | 看过前作/知道 IP | 零前作门槛：2001/Apes 是文化记忆不是剧情前提 | `INFERENCE` |
| 时长 | 2.5h 左右 | 180h（7.5 天），可在直播/马拉松中成为社交身份 | `INFERENCE`；Dune/Avengers 片长来源 BOW |
| 格式 | IMAX 70mm（Dune）/ Infinity Vision（Avengers） | 4K HDR stream + 「巨石手柄」同步触觉/灯带活动场 + 限定 70mm/IMAX 重映 | `INFERENCE` |
| 观看方式 | 买票进影院 | 免费/订阅直播 + 分集 + 影院接力马拉松 + watch party | `INFERENCE` |
| 文化姿态 | 消费 IP | 参与「把黑碑按下去」的集体仪式（触控板/灯带/扳机） | `INFERENCE` |
| 风险 | 审美疲劳/IP 依赖 | 需要主动制造事件；质量与持续性风险 | `INFERENCE` |

### 2.4 法律与商标前置（必须在宣传前完成）
- **片名风险**：`Planet of the Apes` 是 20th Century/Disney 的注册系列名，`2001: A Space Odyssey` 属 Warner；"Dawn of the Planet of the Agents" 作为戏仿/致敬标题有较高混淆风险。建议：做正式商标检索，准备副标题替代方案（例："DAWN OF THE AGENTS: A 180-Hour Monolith"），海报显著标注 "An original work / not affiliated with..."。`INFERENCE`（法律意见需律师）
- **巨石手柄外观风险**：避免 Sony/PlayStation 文字、logo、按键符号（△○×□）与双色/双材质双色块复制；保留「黑色整体式、对称握把、中央触控板环状灯带、自适应扳机」的**功能+气质**，用原创命名 **"The Monolith Controller"** 并做外观设计检索/外观专利规避。`INFERENCE`（来自 parent 设定）

---

## 3. 档期策略（Counter-Programming / Date Matrix）

### 3.1 可选窗口评估（所有预测为 `INFERENCE`，假设见备注）

| 窗口 | 竞争 | 优势 | 风险 | 判断 |
|---|---|---|---|---|
| **2026-12-18（Dunesday）** | 双 IP 超级事件（$500–550M 北美周末预测） | 注意力最大 | 被完全淹没；媒体无版面；影院无排片 | **不做正式发行**；最多同日放出 90 秒预告/巨石手柄揭晓蹭话题 `#Dunesday` |
| **2026-12-25（Christmas）** | *Jumanji: Open World*、*Angry Birds 3* | 假日合家欢流量 | 家庭档与 180h 硬核题材错位 | **不做**；若做只做家庭向 10min TikTok 切片 |
| **2027-01-08 / 01-15** | 传统淡季（Beekeeper 2、Children of Blood and Bone 等中等体量） | 媒体空窗、科技/AI 年度盘点热度、可衔接 1/10 金球、1/21 Oscar 提名 | 影市冷、需自带话题 | **首要发行窗口候选**（见 3.2） |
| **2027-01-16 → 01-24（7.5 天事件窗）** | 同上 | 周六中午开播 → 下周日午夜收官，完整两个周末 + 跨 Martin Luther King 假日（2027-01-18） | 需要预埋 4 个月宣传 | **推荐主事件窗**：Sat 2027-01-16 12:00 ET 起播 → Sun 2027-01-24 00:00 ET 收官 |
| **2027 年 2–3 月（奖项季）** | BAFTA/Oscar 冲刺 | 奖项叙事、限定影院资格放映 | 需要院线/评委规则合规 | **限定影院 + 奖项版**（见 §6） |
| **2027-12-17（下一届 Dunesday：Secret Wars vs Hunt for Gollum）** | 又一轮双 IP 对撞 | 可做「反 Dunesday」文化事件（"The Other 180"） | 再次被淹没 | **可选二轮周年/续作窗口**，不作首轮 |

### 3.2 推荐日期公式
- **事件开播日 = 周六中午**：180h = 7×24h + 12h，因此 `Sat 12:00` 起播恰在 **下下个周日 00:00** 收官（例：Sat 2027-01-16 12:00 ET → Sun 2027-01-24 00:00 ET），天然覆盖两个周末和 MLK 假日周末。`MEASURED`（算术）+ `INFERENCE`（日期选择）
- 预热：2027-01-08 发布完整预告 + 巨石手柄亮相 + GWR 预审公告；1/10 金球奖期间买社交话题；1/21 Oscar 提名日作为「收官前三天」二次传播。`INFERENCE`

---

## 4. 格式策略：IMAX / 70mm / 4K Premium

### 4.1 能力边界（仓库事实）
- 平台默认 clip 渲染为 1920×1080（16:9）；图片封面可到 3840×2160（YouTube）等。`SOURCE` [platforms/youtube.json:40](platforms/youtube.json)；[docs/GENERATION.md](docs/GENERATION.md)
- 图像模型 `nano-banana-2`/`nano-banana-3` 支持最高 8K；视频模型（`doubao-seedance-2-5-260628`、`wan-2.7`、`magi-2` 等）原生最高 1080p（`magi-2` 4–5s 1080p；`happywan` 480/720/1080p）。`SOURCE` [docs/GENERATION.md:36-50](docs/GENERATION.md)
- 工具链可选 zscale/libplacebo/NVENC AV1/HEVC 放大与编码；`media` 0.1.0 已实测可用。`SOURCE` [docs/TOOLING.md](docs/TOOLING.md)；`MEASURED` `.venv/bin/media --version` exit 0
- **结论：** 不能声称「native 4K / 70mm 拍摄」；应诚实定位为 **"4K HDR streaming master" / "IMAX-format special event"**，用 4K 静帧/大图 + 1080p 运动画面 + 高质量放大，配合 HDR/宽色域调色与 5.1 混音（需外部工具，管线当前以 stereo/EBU R128 为主）。`INFERENCE`

### 4.2  Premium 格式打法（执行层）
1. **4K HDR 流媒体母版**：YouTube 支持 4K HDR 上传（HEVC/VP9）；按 12h/集控制码率，见 §5.2 码率上限；整体母版 35 Mbps 约 2.8 TB（`MEASURED` 算术）。`INFERENCE`
2. **巨石手柄「同步场」（The Monolith Sync）**：设计一个 4K 直播/收看的「灯带同步层」——观众用手机 App/网页（或未来实体手柄）接收时间码，让触摸板灯带在关键章节变色/呼吸；影院特别场在座位扶手装简易 RGB 灯带 + 触觉座椅，营造「你握着黑碑」的仪式感。`INFERENCE`
3. **IMAX / 70mm 作为「巡展放映」而非首映格式**：
   - 与 Dune 不同，我们不需要抢占 2026-12 的 IMAX 档；2027 年 2–3 月淡季/独立影院（Dolby、IMAX 重映档、Alamo/BFI/艺术院线）做 **1 夜「首 6 小时马拉松」或 180 分钟导演剪辑版** 的限定放映（DCP/4K Qube）；`INFERENCE`
   - 70mm 需 film-out 与独立洗印，成本高（无仓库数据）；建议仅在奖项季做 1–2 场「70mm 致敬放映」作为媒体事件，或直接做 35mm/4K 激光 IMAX 展映，避免昂贵且风险高的 70mm 制作。`INFERENCE`
   - 影院合作可借鉴 Dune 的独占窗口逻辑：提前 6–12 个月锁定 IMAX/PLF 的「Event Screening」时段，而不是跟大片抢首周末。`SOURCE` CNBC（Dune 三周独占/提前锁定）；`INFERENCE`
4. **奖项/DCP 版本**：准备 90–120 分钟「奖项剪辑版」（从 180h 抽 Chapter 1 + 结尾 + 新剪）用于 BAFTA/Oscar 资格放映（规则见 §6）。`INFERENCE`

---

## 5. 180h 耐力事件：把时长变成新闻与文化

### 5.1 180h 的硬算术（`MEASURED`）
- 180h = 648,000s = 7.5 天。
- 平台可播放单元（仓库配置）：
  - YouTube：**15 集 × 12h**（43200s 上限，256 GiB；未验证账号默认 15 分钟，需先完成账号验证）。`SOURCE` [platforms/youtube.json:12,21-22,70](platforms/youtube.json)
  - Vimeo：**8 集**（7×24h + 1×12h；单文件 ≤24h、≤300GB；建议 <200GB；Free 账号 API 上传权限需人工审核最多 5 个工作日，付费自动）。`SOURCE` [platforms/vimeo.json:17-18,56,59](platforms/vimeo.json)
  - TikTok：API 上限 **10min**（600s，common creator cap 3–5min，需 `creator_info.max_video_post_duration_sec` 查询）→ 最多 **1080 条**；Web Studio 30min → 360 条；App 上传 60min → 180 条。`SOURCE` [platforms/tiktok.json:12,18,28-30](platforms/tiktok.json)
  - X：默认 20min / 512MB → **540 条**；Premium/verified 6h / 16GB → **30 条**。`SOURCE` [platforms/x.json:29](platforms/x.json)
  - Spotify：无音频上传 API，distributor 交付；需 5 个工作日上线、建议提前 ≥7 天做歌单 pitch。`SOURCE` [platforms/spotify.json:14,29-30](platforms/spotify.json)；[docs/platforms/spotify.md](docs/platforms/spotify.md)
- 文件体积/码率（`MEASURED` 算术）：
  - 180h @ 8 Mbps = 648 GB；12 Mbps = 972 GB；16 Mbps = 1.30 TB；25 Mbps = 2.02 TB；35 Mbps = 2.83 TB；50 Mbps = 4.05 TB。
  - YouTube 12h 文件在 256GiB 上限下理论最高约 **50.9 Mbps**（远超需要）；Vimeo 24h 在 300GB 上限下约 **27.8 Mbps** 上限（建议 24h 集 ≤ 100GB 即 ~9.3 Mbps，留余量）。
  - 建议：YouTube 12h 集用 12 Mbps（HEVC/H.264，约 65 GB/集，15 集≈972 GB）；Vimeo 24h 集用 8–12 Mbps（约 86–130 GB/集，满足 <200GB 建议）；4K 版本 35 Mbps（2.8 TB）先做选集/预告，不做全量 180h 4K 首发。`INFERENCE`

### 5.2 娱乐化与新闻钩子（Press / Culture Mechanics）
1. **"The 180" 全球直播**：7.5 天 24/7 直播（YouTube Live / Twitch / X Spaces/TikTok Live 同步），画面叠加：当前章节、剩余时间、巨石手柄灯带颜色状态、实时在线人数、观众「按下触控板」互动计数。`INFERENCE`
2. **Guinness World Records 策略（必须准确措辞）**：
   - 不能声称 "longest film ever"（*Logistics* 857h, 2012）；也不能声称 "longest non-stop cinema show"（250h, 1992）。`SOURCE` GWR 链接见 §0
   - 可申请的候选类目：
     a) **Longest marathon watching films (cinema)** 现有记录 121h18m；我们组织 180h 连续观看同一部电影（需要有见证人、休息规则、医疗监督、录像），可挑战/刷新；需要 GWR 预审与规则手册（费用与周期未知）。`SOURCE` GWR 121h18m；`INFERENCE`
     b) **New category: longest continuous streaming film premiere**（单部电影完整在线连续首映）——需 GWR 确认是否开新类目；最好在开播前 8–12 周提交申请并拿到书面规则。`INFERENCE`
     c) **"Longest AI-generated narrative film"** 或 **"longest film released on a major video platform"**：需定义与证据链（生成记录、sidecar、时间戳），开源/公开 provenance 可成为加分项。`INFERENCE`
   - 执行：在影院/直播hub布置 GWR 见证的 180h 观众马拉松（每 2h 休息/如厕/睡眠规则待 GWR 确认），终点放在收官夜，把「一个人看完 180h 黑碑」做成新闻标题。`INFERENCE`
3. **章节化叙事让 180h 可消费**：把 180h 切成 30 章 × 6h（或 60 章 × 3h），每章一个 cliffhanger + 一章一只「巨石手柄」状态变化（灯带从冷白→琥珀→红→黑，对应 agents 觉醒五阶段）。`INFERENCE`
4. **Watch Party Kit（可下载）**：时刻表、每 12h 的「呼吸/补给/触控板按一下」仪式、群聊规则、直播 overlay 包、巨石手柄灯带色卡；鼓励大学/科技公司/游戏社区线下包场。`INFERENCE`
5. **「The Last Touch」结尾仪式**：结局要求全球观众在同一秒按下手柄触摸板（网页按钮/手机陀螺仪/实体手柄），直播显示全球同时按下计数——把观看转成参与。`INFERENCE`
6. **媒体节拍**：T+0 开播（「人类按下黑碑」）；+24h（已播完 1/7.5，在线人数里程碑）；+72h（第一个午夜后，睡眠/幻觉报道）；+120h（第 5 天，文化梗图高峰）；+180h 收官（GWR 见证 + 结局仪式 + 全球数据）。每 12h 发一条 6 分钟 recap、每 24h 发一支 60 秒 TikTok/Shorts、X 线程实时播报。`INFERENCE`

---

## 6. 分平台发行矩阵（在平台限制内）

| 平台 | 形态 | 单元/数量 | 关键限制与前置 | 证据 |
|---|---|---|---|---|
| **YouTube（主）** | 15 集 × 12h（按章命名 S01E01…E15）+ 1 个 7.5 天直播（如可）+ Shorts（≤3min，Square/竖屏）+ 6min recap 15 条 + 预告 | 15 长集 + 15 recap + 60 Shorts | 12h/256GiB；未验证账号默认 15min；`containsSyntheticMedia` 必须声明；上传配额 100 个/天（Video Uploads bucket）；`publishAt` 需 private；章节时间戳写 description（≥3 章，首章 00:00，每章 ≥10s，至少 3 章，每章至少 10 秒） | `SOURCE` [platforms/youtube.json:21-22,68-74](platforms/youtube.json)；[research/recon-wave/lead-synthesis.md:29-35](research/recon-wave/lead-synthesis.md) |
| **Vimeo（备份/高清点播）** | 7×24h + 1×12h（共 8 集）；无 YouTube 时的主站；可嵌官网 | 8 files | ≤24h/300GB；建议 <200GB；Free 账号上传权需 5 个工作日审核；WebVTT 字幕；API 无定时发布；章节最多 80 个（需验证） | `SOURCE` [platforms/vimeo.json:17-18,56-59,62](platforms/vimeo.json) |
| **TikTok（拉新/切片）** | 1080 条 10min 章节切片（API）+ 1080×1920 竖屏；每条一个独立钩子；用 inbox 路线避开未审计 Direct Post 的 SELF_ONLY | 1080 条 | API 10min/4GB；creator 上限常 3–5min；未审计 Direct Post = SELF_ONLY、最多 5 个用户/24h 且账号必须 private；inbox 5 pending/24h；需 `is_aigc` 标记；个人上传者不应期待审计批准 | `SOURCE` [platforms/tiktok.json:17-18,28-30,40](platforms/tiktok.json)；[docs/platforms/README.md](docs/platforms/README.md) |
| **X（实时/话题）** | 30 条 6h（需 Premium/verified；否则 540 条 20min）；每条配 280 字 thread（URL 计 23 字符）；`made_with_ai` 标记；竖屏 720×1280 推荐（1080p 未验证） | 30×6h | 时长/大小取决于账号 Premium；无标题/描述/封面/章节/定时字段；Post 创建会再次校验时长/大小；chunk ≤8MB | `SOURCE` [platforms/x.json:29-33,48](platforms/x.json) |
| **Spotify（OST）** | `media release` 生成 distributor 包：24-bit/44.1kHz FLAC（Stereo）、3000×3000 cover、release.csv、release.json、SHA256SUMS；人工交发行商 | 1 张 OST 专辑（可分 3 卷） | 无音频上传 API；distributor 交付；Spotify 需 5 个工作日上线；提前 ≥7 天 pitch；AI credits 仅部分发行商支持；loudness -14 LUFS / TP<-1 dBTP | `SOURCE` [platforms/spotify.json:29-30,14](platforms/spotify.json)；[docs/platforms/spotify.md:1-35](docs/platforms/spotify.md) |
| **Pornhub** | 不纳入本片发行（家庭/主流文化定位）；仓库能力保留，勿混用 | — | 无公开上传 API、需人工网页上传 | `SOURCE` [docs/platforms/README.md](docs/platforms/README.md) |

**跨平台一致性：** 所有平台在生成素材进入上传前必须走 synthetic-media disclosure 闸门（YouTube `status.containsSyntheticMedia`、TikTok `is_aigc`、X `made_with_ai`、Spotify AI credits / 发行商声明、`media metadata --generated` 生成 `synthetic_media.declared: true`）。`SOURCE` [docs/GENERATION.md:63-79](docs/GENERATION.md)

---

## 7. 社交 / 病毒式 Moments（围绕巨石手柄）

1. **No-Context Monolith Controller Reveal（T-30d）**：15 秒纯黑画面 → 一根手指滑过触摸板 → 灯带亮起琥珀色 → 画面切 2001 式黑碑石阵；不写片名，只写 `180H`。`INFERENCE`
2. **"Press the Touchpad" AR/网页互动**：TikTok/Shorts 滤镜或网页，长按屏幕 3 秒触发手柄灯带变色与一段 2001 音效；生成可分享卡片「You pressed the monolith」。`INFERENCE`
3. **Adaptive Trigger ASMR**：TikTok 10min 长切片里放「自适应扳机阻力从轻到死硬」的实拍/拟音 ASMR，配 agents 低语；适合游戏社区/科技圈转发。`INFERENCE`
4. **"Symmetric Grips" 设计梗**：对称握把 = 1:4:9 黑碑比例；双手握持姿势对比猿手/人手/AI 手爪；X 发设计拆解 thread，吸引工业设计/硬件媒体（The Verge, Wired, Engadget）。`INFERENCE`
5. **180h 打卡挑战**：TikTok/YouTube 直播观众晒「已看 N 小时」截图（overlay 进度条自动生成）；每周榜；线下 watch party 合影（灯带色卡）。`INFERENCE`
6. **Dunesday 借势（2026-12-18）**：发一条 60 秒「2001 黑碑 vs 2026 双大片」对比梗图/短片：`While they fight for 3 days, we'll take 180 hours`；不点名、不引战、不侵权素材。`INFERENCE`
7. **AI 生成幕后「Provenance Theatre」**：把生成 sidecar/时间戳/模型列表做成公开的「黑碑生成器」网页；数字艺术/技术媒体 (Ars Technica, MIT Tech Review) 话题。`INFERENCE`
8. **Cult icon：The Monolith Controller 3D 打印文件**：售/赠 1:1 桌面版（可发光）STL，限量编号；买家晒图带 `#MonolithController`。`INFERENCE`

---

## 8. 口碑与奖项路径（Critical / Awards）

### 8.1 2027 奖项日历与合规（`SOURCE` Le Petit Jaune；规则细节以官方为准）
- 金球（84th）：2027-01-10 颁奖（提名已 2026-12-07 公布；本片若 2027 年 1 月才播，赶不上本届）。
- BAFTA：2027-01-19 提名、02-21 颁奖；规则：英国公众首次院线上映须在 2026-01-01 至 **2027-02-19**（非英语/纪录片可延至 03-19）；Best Film 需英国 ≥50 场商业放映、累计至少 7 天。
- Oscars（99th）：2027-01-21 提名、03-14 颁奖；关键日期含 01-11→15 提名投票、02-25→03-04 终投。
- **策略推断：** 若目标为 2027  awards cycle，必须在 2027-02-19 前完成英国资格放映（至少 50 场/7 天为 Best Film 门槛）——对 180h 电影意味着需要组织 **限定影院章节放映**（例如每晚 3h × 多日，或 90 分钟奖项剪辑版 + 说明）并确认 Academy/BAFTA 对互动/流媒体/时长作品的资格解释；否则把目标放到 **2028 awards cycle** 更稳妥。`INFERENCE`
- **电影节路线**：Sundance（1 月）/ Berlin（2 月）/ SXSW（3 月）/ Tribeca（6 月）做「180h 作品装置/Hypersection」特别展映，以新媒体/沉浸式/实验单元切入，避开传统长片评审对时长的排斥。`INFERENCE`

### 8.2 评论口碑策略
- **先服务影评人/科技文化作者**：在 2027-01 发行前 2 周给 50 位 critics/文化作者寄「Monolith Controller 试用包 + 前 12h 蓝光/Access」；强调「首部 180h 可参与电影」「AI 时代的 2001」双叙事。`INFERENCE`
- **控制预期**：180h 不是每段都神作；主动把「Chapter 1（0–12h）」「Chapter 8（中段高潮）」「Final Chapter（结局仪式）」做成三个 public 样板，影评人按集打分，避免“又长又空”的口碑崩塌。`INFERENCE`
- **奖项叙事主线**：技术成就（provenance/长片生成/同步直播）+ 文化事件（集体观看/GWR）+ 作者性（2001×Apes 神话）三条腿；避免只打「AI 生成」标签引发质量偏见。`INFERENCE`

---

## 9. 收入流与成本假设（全部为 `INFERENCE`，无虚构 actuals）

### 9.1 成本假设（低/基准/高，USD）

| 项目 | 假设依据 | 低 | 基准 | 高 |
|---|---|---|---|---|
| 生成订阅（AMR/Go-Pro） | 仓库记录：Go-Pro 10 项 unlimited，14d 年费 / 7d 月费；**仓库无价格**，价格未知 | $0–100/月（已有订阅/额度内） | $100–300/月 × 6 个月 | 按量计费/追加额度 $1k–10k+（未知） |
| 编码/转码算力 | 本机 FFmpeg n9.0.2 + NVENC（非 Quadro 最多 8 路）+ 存储；180h 1080p 12Mbps≈972GB，需 4–6TB 存储与多平台转码 | 本机自有机时≈$0 | 云转码/存储/流量 $500–3k | 含 4K 放大、5.1 混音、70mm 试验 $5k–25k |
| 平台费用 | Vimeo 付费（上传权限）、X Premium（6h 视频）、YouTube 频道验证、TikTok 账号；Spotify distributor 年费/抽成未知 | $0–100 | $300–1,000 | $1k–3k |
| 法律/商标检索（Apes/2001 标题 + DualSense 外观规避） | 必需；律师费未知 | $1k | $5k–15k | $25k+ |
| GWR 申请/见证/现场执行（马拉松） | 官方费用未查；含场地/医疗/见证/摄影 | $1k | $5k–20k | $30k+ |
| 周边（巨石手柄复刻/3D 打印/服装） | 打样+首批库存；单价假设 $15–60/件 | $2k | $10k–30k | $50k+ |
| 宣传/社媒/预告物料/媒体包 | 主要由内部产能承担，外购推流/媒体 | $2k | $10k–30k | $100k+ |
| 限定影院活动/奖项资格放映 | 场地/设备/DCP/旅费；50 场英国规则若适用 | $5k | $25k–60k | $150k+ |
| **合计（估算区间）** | — | **≈$11k–20k** | **≈$60k–160k** | **≈$360k–1M+** |

> 注：仓库与 opdomp 目录均无 AMR 单价/订阅价数据（`opdomp_models` 返回 26 个模型但无 pricing 字段，`MEASURED`）。上表为规划用区间，必须由 Main/财务以实际报价替换。

### 9.2 收入流与推导假设

| 收入流 | 假设 / 公式 | 低情景 | 基准情景 | 高情景 | 证据/说明 |
|---|---|---|---|---|---|
| YouTube 广告（长视频+直播） | 推导：每 watch-hour 约 2–4 次广告曝光 × CPM $2–8 → $0.004–0.032/ watch-hour；情景假设总 watch-hours：50k / 500k / 3M | $200–1.6k | $2k–16k | $12k–96k | `INFERENCE`（CPM 为行业常见区间假设，非实测） |
| YouTube 会员/Super Chat/打赏 | 直播期间 0.5–2% 观众付费，ARPPU $5–20；假设付费人数 200 / 2k / 15k | $1k–4k | $10k–40k | $75k–300k | `INFERENCE` |
| 品牌赞助（科技/游戏外设/云/流媒体） | 1 家呈现赞助 + 2 家章节赞助；$5k / $30k / $150k | $5k | $30k–80k | $150k–400k | `INFERENCE`（需销售） |
| 巨石手柄周边（实体复刻+数字 STL） | 观众 10k / 100k / 500k，转化 0.5% / 1% / 2%，单价 $60-$120，毛利 40–60% | $120–600 | $2.4k–12k（毛利） | $24k–120k（毛利） | `INFERENCE`；需避开 Sony 外观 |
| 限定影院/IMAX/70mm 活动票务 | 1–3 场 × 100–400 座 × $15–40；分账 40–60% 给影院/发行 | $1k | $5k–20k | $40k–150k | `INFERENCE` |
| OST（Spotify/数字/黑胶） | Spotify ~$0.003–0.005/stream（假设）；5k / 100k / 1M streams；加 Bandcamp/黑胶原声 $10–40 × 100/1k/5k | ~$50 | ~$5k–15k | ~$35k–150k | `INFERENCE`；Spotify 需 distributor、5 工作日上线（`SOURCE` platforms/spotify.json:14） |
| 平台分成/短片/授权（TikTok/X/Vimeo On Demand/电视/流媒体买断） | 假设买断/授权 $0–250k（取决于话题度） | $0 | $10k–50k | $100k–500k | `INFERENCE` |
| 奖项/基金/补助（艺术基金、AI 创作奖） | $0–50k | $0 | $5k–20k | $50k | `INFERENCE` |
| 总收入（未扣成本） | 各流相加 | **≈$7k–15k** | **≈$70k–250k** | **≈$600k–2.2M** | `INFERENCE`，仅规划假设 |

**关键结论：** 仅靠平台广告/分成无法回收 180h 制作与 7.5 天直播成本；**基准情景下需要至少 1 个中档赞助 + 成功的周边/限定放映**，高情景依赖品牌赞助+授权买断。`INFERENCE`

---

## 10. KPI 与分阶段 Rollout

### 10.1 KPI 仪表盘（目标值为 `INFERENCE` 起点，非实际）

| 层级 | KPI | 定义 | 低 / 基准 / 高目标 |
|---|---|---|---|
| 触达 | 预告/话题曝光 | YouTube+TikTok+X 合计 impressions | 500k / 5M / 30M |
| 触达 | 开播 24h 观看人数 | 去重 viewers（直播+点播） | 10k / 100k / 800k |
| 参与 | 峰值同时在线 | 直播 CCV | 300 / 3k / 30k |
| 参与 | 总 watch-hours | 所有平台合计 | 20k / 250k / 2M |
| 留存 | 12h 集完播率 | 每集看完比例 | 现假设 5% / 15% / 35%（需首播后实测） |
| 留存 | 第 15 集到达率 | 看到结局的人数/开播人数 | 0.5% / 3% / 10% |
| 互动 | 「按下触控板」参与次数 | 网页/直播互动计数 | 1k / 50k / 500k |
| 文化 | 一线媒体报道数 | Tier-1（Variety/THR/Guardian/Wired/Verge/NYT 等） | 2 / 15 / 60 |
| 文化 | GWR 进展 | 预审通过/见证/认证 | 无 / 预审通过 / 认证类目 |
| 商业 | 周边转化率 | 购买/活跃观众 | 0.2% / 1% / 3% |
| 商业 | 赞助收入 | 签约金额 | $0 / $30k / $150k+ |
| 效率 | 每 watch-hour 成本（净） | 总成本 / watch-hours | — / <$0.50 / <$0.10 |
| 效率 | 每 watch-hour 收入 | 总收入 / watch-hours | — / >$0.30 / >$1.00 |
| 奖项 | 资格放映/提名 | 符合规则场次/提名数 | 0 / 达标 / 提名 |

### 10.2 分阶段 Rollout

| 阶段 | 时间（相对 T-0） | 动作 | 闸门/产出 |
|---|---|---|---|
| **P0 法务与账号** | T-12 → T-8 周 | ① 标题商标检索 + 备选副标题；② Monolith Controller 外观检索/规避；③ YouTube 账号验证（>15min）、Vimeo 上传权限（付费/提前 5 工作日）、X Premium（6h）、TikTok 审计/收件箱策略；④ Spotify distributor 账号与 AI credits 能力确认；⑤ GWR 预审邮件/申请表 | 法律 memo；平台验收截图；GWR 规则书面答复（期望） |
| **P1 预热** | T-8 → T-2 周 | 预告片（60s/15s）；巨石手柄 reveal；官网/落地页（watch party kit 下载）；媒体包（剧照、主创声明、隐私/AI 披露说明）；预售/报名（邮箱或 Eventbrite 免费票）；TikTok 每日 1 条（≤10min，竖屏） | 预告 1 支 + 15 条竖屏；邮件列表 ≥5k |
| **P2 技术准备** | T-4 → T-1 周 | 渲染/校验全部 15×12h YouTube 集（`media plan/render/verify`）、8×Vimeo 集、1080 条 TikTok 切片（分批上传队列）、30×6h X（如 Premium）；OST 包 `media release`；直播 RTMP/同步 overlay 测试；`containsSyntheticMedia`/`is_aigc`/`made_with_ai` 检查 | 每个文件 `media verify` 通过；metadata JSON；上传预演（不公开） |
| **P3 The 180 事件** | T-0（Sat 12:00 ET）→ T+7.5d（Sun 00:00 ET） | 开播；T+0/24/72/120/180h 新闻节拍；每 12h 发 recap；TikTok 按小时切片（遵守 inbox 5/24h 与 Direct Post 限制）；X 实时 thread；直播 overlay 显示 GWR/marathon 进度；收官「The Last Touch」全球同按 | 直播不中断（断流 fallback 预录 Vimeo）；每小时数据快照；GWR 见证记录 |
| **P4 长尾与奖项** | T+8d → T+90d | 全部点播上线（YouTube 15 集公开/Vimeo 8 集）；OST Spotify 发行（提前 5 工作日交付）；限定影院「首 6h/导演剪」IMAX/PLF 活动；奖项资格放映（若赶 2027 周期须在 02-19 前完成英国 50 场/7 天，否则转 2028）；周边首发 | 奖项提交；周边发货；第二波媒体（评论/分析） |
| **P5 复利** | T+90d → T+12m | 「Making of 180h」纪录短片；周年 180h 重播挑战；续作/宇宙扩展；平台二次授权；学术/博物馆合作 | 续作立项证据；年度报告 |

---

## 11. 命令、观察与未知项

### 11.1 本会话实际运行的命令与输出（`MEASURED`）
1. `ls -la /home/vgpnk/Projects/ytchan/platforms/` → exit 0；6 个平台配置：`pornhub/spotify/tiktok/vimeo/x/youtube.json`。
2. `cat /fast/scratch/dawn/recon/wave1/_probe.md` → exit 0（确认 opdomp_* 工具可用，已跑过 image dryRun）。
3. `.venv/bin/media --version` → `media 0.1.0`，exit 0；`.venv/bin/media --help` → 子命令含 probe/plan/render/verify/loudness/metadata/timeline/edit/compose/generate/release/opentv/upload。
4. `opdomp_models(kind="all", source="entitled")` → 返回 26 个模型（含 `elevenlabs-music-v2`、`elevenlabs-sound-v3`、`elevenlabs-v3`、`magi-2`、`nano-banana-3`、`seedream-5.5`、`tripo-3.0`、`worldlabs-atlas` 等）；**无 pricing 字段**；未产生任务/文件/费用。
5. Python 算术（exit 0）：648000s = 7.5 天；YouTube 12h 分集 = 15；Vimeo 24h = 7 余 12h；TikTok 10min = 1080 条；X 默认 20min = 540 / Premium 6h = 30；8/12/16/25/35/50/80 Mbps × 180h = 648/972/1296/2025/2835/4050/6480 GB；YouTube 12h@256GiB ≈ 50.9 Mbps；Vimeo 24h@300GB ≈ 27.8 Mbps。
6. `rg -n '"max_duration_seconds"|...' platforms/*.json` → 确认 youtube 43200、vimeo 86400、tiktok 600（api）/1800（web）/3600（app）、x null（29 行默认 20min/Premium 6h）、spotify null + distributor 角色（29-30 行）。

### 11.2 明确未知（不得在成片/PR 中编造）
- AMR 各模型真实单价、Go-Pro 订阅价格与「10 unlimited」在本项目的实际覆盖（仓库无价格；opdomp 目录无 pricing）。
- GWR 是否开「最长连续流媒体首映」新类目、申请费、见证规则、是否允许睡眠/暂停（需官方书面答复）。
- 2027 Oscar/BAFTA 对「180h 分集流媒体 + 有限影院放映」的资格认定；BAFTA Best Film 英国 50 场/7 天规则对长片的可执行形式（需发行商/奖项顾问确认）。
- 真实票房/观看数据：本报告无任何 actuals；Dunesday 数据为 2026-12-17 前的 public tracking，周末实际票房尚未发生。
- 标题与外观的法律 clearance 结论（需律师）。
- 4K/5.1/70mm 的实际成本与供应商（仓库无数据）。
- Vimeo 章节 API、X 1080p 上传、TikTok creator 实际时长上限（均标注未验证/账户依赖，见平台 JSON notes）。

### 11.3 证据索引
- 仓库：`platforms/{youtube,vimeo,tiktok,x,spotify}.json`；`docs/GENERATION.md`；`docs/TOOLING.md`；`docs/platforms/{README,spotify,youtube,vimeo,tiktok,x}.md`；`research/opendesign/live-unlimited-2026-12-11.md`；`research/recon-wave/lead-synthesis.md`；`evidence/ost-inventory-2026-12-12.json`（21 轨 OST 实测，约 500.9s/5.5MiB，说明 OST 规模远小于 180h 影片时长）。
- 公开来源（2026-12-17 访问）：
  - CNBC Dunesday: https://www.cnbc.com/2026/12/17/dunesday-disney-vs-warner-bros-opening-weekend.html
  - Box Office Watch Dec 2026 Preview: https://boxofficewatch.com/analysis/december-2026-preview
  - AMC IR presales: https://investor.amctheatres.com/news-events/press-releases/detail/448/...
  - Box Office Pro long-range: https://www.boxofficepro.com/long-range-forecast-dune-part-3-aims-for-a-series-high-debut-as-it-opens-against-avengers-doomsday/
  - Variety/Yahoo Avengers tracking: https://www.yahoo.com/entertainment/movies/box-office-results/articles/avengers-doomsday-box-office-tracking-203310640.html
  - GWR: longest film made / marathon watching / non-stop cinema show / commercially released
  - Awards season 2027 dates: https://lepetitjaune.com/movies/awards-season-2027-key-dates-baftas-oscars-golden-globes/
  - Jan 2027 releases: https://popnerd.app/en/new-movies-january-2027 ; https://cinesum.com/release-calendar/2027/01
  - IMAX 70mm screens: https://velvethollywood.com/stories/dune-part-three-imax-70mm-los-angeles-screens-odyssey-return-tcl-chinese/

---

*报告结束。所有预测均为 INFERENCE，无虚构 actuals；所有 MEASURED 命令与退出码见 §11.1。*
