# r19 — Box-office / cultural landscape refresh (2026-12-18)

Lane `ReconBoxOffice`（m_flash）· RE-READ ONLY on repo/out/work · As-of: **2026-12-18 16:46 UTC / 08:46 PT**（周五早场，周五实际票房与 CinemaScore 尚未发布）。
证据标签：**SOURCE**（公开报道/页面，URL 见下）· **MEASURED**（本 lane 算术，Python，2026-12-18）· **INFERENCE**（预测/判断，非事实）· **UNAVAILABLE**（已搜，未发布）。
基线：`out/dawn-of-the-planet-of-the-agents/docs/leads/BOXOFFICE_STRATEGY.md`（v2，2026-12-18 晨）与 `docs/recon-v2/21-boxoffice-refresh.md`。
未安装/更新任何工具；未付费生成、未上传；`opdomp_*` 未调用。临时抓取件在 `/fast/scratch/dawn-v4/tmp/ReconBoxOffice/`。

---

## 0. Findings first（先看结论）

1. **Doomsday 的“急剧走软”判断已被周四夜场逆转；但预测市场仍未给 $400M 高概率。** Deadline 周五 08:00 PT 定稿：周四预映 **$75M**，北美影史预映新纪录（前纪录 *Spider-Man: Brand New Day* $72M）；海外累计 **$243.4M**（截至周五晨）。SOURCE https://deadline.com/2026/12/box-office-avengers-doomsday-dune-3-1237254065/
   - 行业预测翻回高位：Variety **$400–425M**、Boxoffice Pro **$400–425M**、Box Office Theory **$427M**、BOW 周三主预测 **$405M（区间 $395–410M）**；Disney 口径约 **$310M**；BOW 周四 Update 曾在预映前因 walk-up 弱下调至 **$385M**（区间 $385–405M）。
   - 但 Polymarket 实时（gamma-api，updatedAt `2026-12-18T16:38:31Z`）：$300–340M **18.05%**、$340–360M **38.65%**、$360–400M **39.50%**、**≥$400M 仅 4.05%**（24h 量 $378.6k）⇒ 市场中位仍约 **$365–375M**，破 $360.1M 纪录概率 **≈43.6%**。**优先看：交易日预测 vs 预测市场的巨大分歧，不要只引一边。**
2. **Dune: Part Three 预映 $19M+（周一至周四 7 天滚动，非单夜），最终周五白天前可能 $20M；跟踪 $80–110M，但 Polymarket 偏 $70–90M（79%）。** Deadline 周五：$19M+，比 *Part Two* $12M 高 42%，但含周一 34 个 IMAX 70mm 点、周二 1,200 PLF 约 $7M、周三 950 约 $3M、周四 14:00 起 3,200 馆。SOURCE https://deadline.com/2026/12/box-office-avengers-doomsday-dune-3-1237254065/ ; https://boxofficewatch.com/analysis/week-51
3. **口碑（周五 16:4x UTC 实测页面）：** Doomsday RT **42%**（265 评）、MC **38**（54 评）、Popcornmeter **84%**（5,000+ 验证）；Dune RT **78%**（281 评，Certified Fresh）、MC **67**（56 评）、Popcornmeter **91%**（1,000+）。SOURCE https://www.rottentomatoes.com/m/avengers_doomsday ; https://www.rottentomatoes.com/m/dune_part_three ; https://www.metacritic.com/movie/avengers-doomsday/ ; https://www.metacritic.com/movie/dune-part-three/
4. **成本口径更新（关键陈旧项）：** Dune 不是 ~$200M。Deadline 周五：**net $250M**，Legendary 80% / Warner Bros. 20%；Variety 12/15：**$270M production**，比前两部高约 $100M。SOURCE https://deadline.com/2026/12/box-office-avengers-doomsday-dune-3-1237254065/ ; https://variety.com/2026/film/box-office/avengers-doomsday-box-office-opening-break-record-1236973802
   Doomsday：Deadline “net range **$400–500M**”，Variety “$400M production”；all-in ~$700–800M 假设（营销 ~$300M 为二手估算）仍成立（INFERENCE）。
5. **银幕/IMAX：** Doomsday **4,020 馆**，含 **1,500 Infinity Vision PLF**（1,250 PLF + 150 ScreenX + 100 4D motion）、2,500 3D 银幕、250 motion 银幕；美国 IMAX 前 3 周缺席。Dune **3,600 馆**，独享北美约 **400 块 IMAX** 3 周（~至 2027-01-07）；IMAX 70mm：**美国 25 + 加拿大 9 = 北美 34 馆，全球 41 馆**（IMAX 官方表；Deadline 说 12/14 insider 场在 34 个 IMAX 70mm 点）。SOURCE https://deadline.com/2026/12/box-office-avengers-doomsday-dune-3-1237254065/ ; https://boxofficewatch.com/analysis/week-51 ; https://www.imax.com/movie/dune-part-three
6. **海外与全球开局：** Doomsday 海外首日 $101.3M / 28 市场（UK 单日影史第一 $15.4M；China $39.1M；Indonesia $2.1M 等），周五晨海外累计 $243.4M；Deadline 海外开局预测**上调**至 **$600–630M**。若北美 $385–425M ⇒ 全球开局 **$985M–$1.055B**（MEASURED，输入均为 SOURCE 预测）。SOURCE https://deadline.com/2026/12/box-office-international-avengers-doomsday-1237253293/ ; 同 Deadline 周五稿。Dune 海外约 $100M / 79 领地，China 12/31；全球开局约 $185–190M。
7. **“影史最大合并周末”不再是风险项，而很可能发生：** BOW 预测合并 **$520M**（Doomsday $405M + Dune $93M），BOP 预期 $500M+，Variety 称将超过 2026-07 的 $437M 纪录；预测区间合计 $470–525M（MEASURED）> $437.1M。**仍等周日 studio estimates / 周一 actuals 才能宣称。** SOURCE https://variety.com/2026/film/box-office/avengers-doomsday-box-office-opening-break-record-1236973802 ; https://www.boxofficepro.com/weekend-preview-avengers-doomsday-x-dune-part-three-and-a-record-breaking-weekend/
8. **Attention-hours 更新（MEASURED on INFERENCE）：** 2026 平均票价用 The Numbers 工作值 **$11.96**（非旧稿 $12.04；Filmgrail 12/10 汇编）；runtimes 2.5h（Doomsday MC 页写 2h45m，与 Deadline/Wikipedia 2h30m 冲突——见风险）。
   - Doomsday 中性情景 $385–405M × 2.4× ⇒ **193.1–203.2M 人时**（≈1.07–1.13M 次 180h 完播 / 19.3–20.3M 位 10h 观众）；上行情景 $425M × 2.5× ⇒ **222.1M h**；低情景 $310M × 2.2× ⇒ **142.6M h**。旧稿“178–196M（中位 193M）”偏低且区间太窄；**193M 中位仍可用，但上沿应到 ~222M**。
   - Dune $93M × 3.8× ⇒ **353.4M 北美 / 29.55M 票 / 73.9M 人时**（≈0.41M 完播 / 7.39M 10h 观众）；区间 $80–110M × 3.4–3.8× ⇒ **56.9–87.4M h**。
9. **AI 电影/文化场（验证旧稿 r22 + 新增）：**
   - *Artificial*（Neon，Luca Guadagnino，OpenAI 起源故事，**12-25 上映**）：RT **93% / 54 评**（早评；无观众分），Variety/NPR/New Yorker 均评“Social Network 续作级”但《New Yorker》批评概念空泛。它把“AI 故事”的评论门槛抬高到 90%+，且它是**人类导演**的剧情片，不是 AI 生成片。SOURCE https://www.rottentomatoes.com/m/artificial_2026 ; https://www.npr.org/2026/12/18/nx-s1-6078300/artificial-review-ai-chatgpt
   - ReelCritix（截至 2026-12-18）：2026 年目录 **841** 部 AI 电影/剧集（30 长片、40 剧集、771 短片）；仅 **36 篇评论覆盖 17 部**；**58% 负面**；6 部达 3 评门槛（*Strings* 100% 仅 3 评；*Gods Don't Give Gifts* **33%**）。与旧稿 r22 的“841 / 17 / 58%”完全吻合（旧稿 17 部、58% 仍成立）。SOURCE https://reelcritix.com/ai-films-2026
   - *Gods Don't Give Gifts*：12-04 洛杉矶单屏限定一周，恶评（IndieWire “amateurish/tediously told”、Futurism “Yikes”），Academy 动画长片资格被拒（制片方称上诉）；官网确认 **1-22 全美公映**；RT 页目前 0 篇 critic reviews / Popcornmeter 63%（50+）。SOURCE https://futurism.com/future-society/review-fully-ai-movie-theaters ; https://godsdontgivegifts.com/
   - The Verge 12-15 年终：2026 AI 娱乐“still too sloppy”；被夸的只有人类深度介入的定制工作流（DeepMind *Dear Upstairs Neighbors*）；Fincher 在 *Cliff Booth* 用 AI 引发负面舆情；中国首部全 AI 院线片 *Sanxingdui: Future Past* 首日 10,000 屏仅不到 $250k。SOURCE https://www.theverge.com/ai-artificial-intelligence/1049455/2026-ai-films-movies-david-fincher-interpositive-ash-koosha-darren-aronofsky ; https://futurism.com/future-society/review-fully-ai-movie-theaters
   - Golden Globes 规则已核实：84 届（2027-01-10 颁奖；12-07 提名）要求申报生成式 AI 使用；表演奖须“primarily derived from the work of the credited performer”，AI 主导表演不可提名。SOURCE https://goldenglobes.com/wp-content/uploads/2026/08/FINAL_84th-ANNUAL-GOLDEN-GLOBES-ELIGIBILITY-AND-CONSIDERATION-RULES_8_3_2026.pdf ; https://variety.com/2026/film/news/golden-globes-ai-rules-1236740750
10. **文化物/触达规模远超旧稿暗含水平：** Doomsday RelishMix 跨平台触达 **3.47B**（3.7× 超英均值；高于 *Brand New Day* 2.8B、*Endgame* 2.3B），15 位演员社交触达 237.1M 粉丝；最终预告 24h **563M** 播放（WaveMetrix，Wikipedia）；全营销 3.3B 播放 / 4.8M 社交提及。AMC+Odeon 两片全球预售破 **$100M**（公司历史纪录），AMC US 配 **>12M 座位**、**>60 家** 24h 营业；截至 12/13 近 **25 万** AMC Stubs 会员同时买两片。Dune 靠 IMAX 70mm 稀缺 + 收藏品（Double Sandworm 爆米花桶、Thumper、发光杯）、*Desert Chant* 单曲与 250k 双片人群。SOURCE https://deadline.com/2026/12/box-office-avengers-doomsday-dune-3-1237254065/ ; https://en.wikipedia.org/wiki/Avengers:_Doomsday ; https://investor.amctheatres.com/news-events/press-releases/detail/448/ ; https://en.wikipedia.org/wiki/Dune:_Part_Three
   旧稿 C7 的“≥1M Monolith-1 UGC 帖 / 预告 ≥Dunesday 中位预告”**不现实**（Dune 两版预告 YouTube 累计 41.8M / 45.6M；Doomsday 563M/24h；中位远高于 25M）。需降级为“小众 cult object”指标（见 §3）。

---

## 1. BOXOFFICE_STRATEGY 逐项核验（STALE / HOLD / UPDATE）

| 旧稿（v2 12/18 晨） | 12/18 晚些时候刷新 | 判定与证据 |
|---|---|---|
| Doomsday “softened sharply”，trackers $355–390M；BOW $405→$385；Polymarket $400M+ 6%、modal $340–360 39%；破纪录 ≈40–42% | 预映 **$75M 影史第一**；Variety/BOP **$400–425M**、BOT **$427M**、BOW 主预测 **$405M**（周四 Update $385M）；Polymarket $340–360 38.65%、$360–400 39.5%、**≥$400M 4.05%**，≥$360M ≈43.6% | **STALE（叙事/交易预测）**；市场纪录概率 ~44% 与旧稿 40–42% 接近，但 $400M+ 不是 6% 而是 4%。SOURCE Deadline 12/18 08:00 PT；BOW；gamma-api 16:38Z |
| Dune 跟踪 $87–97M（BOW $93M）；Polymarket $70–90 66% / $90–110 28% | 跟踪 $80–110M（Deadline $90M；Variety $85–90；BOP $80–100；BOT $101；BOW $87–97/$93）；Polymarket **$70–90 79% / $90–110 16% / ≥$110 ≈2%** | **UPDATE**：交易区间略宽，市场反而更偏 $70–90M。SOURCE 同上；gamma-api |
| Dune 预映 $17M+；wide Thu ≈$7M（比 Part Two 低 30–36%） | 预映 **$19M+**（或周五晨 $20M），+42% vs Part Two $12M；但为 Mon–Thu 7 天：Mon 34 IMAX70 点、Tue 1,200 PLF ~$7M、Wed 950 ~$3M、Thu 3,200 馆 | **部分 STALE**：$17M/周四 $7M 是周四夜中途数；总预映已 $19M+，口径不可与单夜直比。SOURCE Deadline 12/17 更新 + 12/18 |
| Doomsday RT 41–44、MC 40–41、Popcornmeter 84 | RT **42%（265）**、MC **38（54）**、Popcornmeter **84%（5,000+）** | **MC STALE**（40–41 → 38）；RT 42 落在旧区间。SOURCE RT/MC 实测 |
| Dune RT 78（246）/ MC 68 | RT **78%（281，CF）**、MC **67（56）**、Popcornmeter **91%** | **MC 微 STALE**（68→67）；评论数 246→281。SOURCE RT/MC 实测 |
| Dune 成本 ~$200M / all-in $300–350M | **net $250M**（Deadline，80% Legendary/20% WB）；**$270M production**（Variety）；all-in ~$350–400M（INFERENCE） | **STALE 且重要**：影响 C3 ROI 比较。SOURCE Deadline 12/18；Variety 12/15 |
| Doomsday 成本 $400–500M / all-in $700–800M | Deadline “net $400–500M”；Variety “$400M production”；all-in ~$700–800M 假设维持 | **HOLD**（营销 ~$300M 仍是 INFERENCE）。SOURCE Deadline 12/17-18；Variety |
| Doomsday 预映周四未出 / 4,020 馆 | 预映 **$75M**；4,020 馆 = 1,500 Infinity Vision（1,250 PLF+150 ScreenX+100 4D）+2,500 3D+250 motion | **UPDATE**。SOURCE Deadline 12/18 |
| Dune 北美 IMAX 独享到 ~2027-01-07；~25 美国 IMAX 70mm | 3 周独享（约 400 块北美 IMAX，BOW 估算，至 ~01-07）；IMAX 70mm **25 美国 + 9 加拿大 = 34 北美 / 41 全球**；12/14 insider 在 34 点 | **HOLD**（~25 美国正确；补充加拿大/全球数与 34 点）。SOURCE IMAX 官网；BOW；Deadline |
| Doomsday 海外首日 $101.3M/28 市场；海外开局 $500–576M；全球 $855–966M | 海外累计 **$243.4M**（周五晨）；海外预测**上调 $600–630M**；NA $385–425M ⇒ 全球开局 **$985M–$1.055B**（MEASURED 加总预测） | **STALE（偏低）**。SOURCE Deadline 12/17-18 |
| “合并周末 $442–502M，$500M+ 有风险” | BOW **$520M**（405+93）；BOP 预期 $500M+；Variety 将超 $437M 纪录；预测合计 $470–525M | **STALE（过于保守）**；等周日/周一 actuals 才可宣称。SOURCE BOW/BOP/Variety |
| Dune 海外 ~$100M/79 领地，China 12/31；WW ~$190M | 维持；北美预售 $66.5M、海外预售 $56M（12/15） | **HOLD**。SOURCE Deadline 12/15-17 |
| C1 门槛 $405M（最高 live tracker）；C2 国内 $850–930M、WW ~$2B | 最高 live tracker 已到 **$427M**（BOT）；BOW 从 $405M 开可 ~$970M 国内，若 2.4×+ 可挑战 *Brand New Day* $967.7M；2026 #1 WW 仍 $2.537B | **C1/C2 门槛 STALE**：C1 应记 ≥$400–427M；C2 国内 ~$970M–$1.04B、WW ≥$2.5B。SOURCE BOW/BOT/Variety |
| C3 ROI：>3.0×，由 Dune ~2.3–3.0× 设定；DAWN >90% 过 3×（gross） | 按 Dune $800–900M WW / all-in $350–400M ⇒ **2.0–2.6×**（gross/all-in）；Doomsday $1.5–2.2B / $700–800M ⇒ **1.9–3.1×**；DAWN 自身 §7 base **2.0×**（net/all-in），仅 breakout 3.6× | **逻辑矛盾 / 过乐观**：base 2.0× 并不 beat Dune 中性；“>90%”无支撑。见 §3 重构。MEASURED（INFERENCE 输入） |
| C4 Doomsday 178–196M h（mid 193）；Dune 73M（63–79） | 用 $11.96、2.5h：Doomsday 中性 **193–203M**（193–222M 上行；low 143M；front-load 163M）；Dune **73.9M**（57–87M） | **更新区间**；mid 193M 仍可用；方法 HOLD。MEASURED |
| C5 门槛 beat Dune RT ≥79–80、MC ≥69–70；audience ≥90% | Dune 现 **RT 78 / MC 67 / Popcornmeter 91%**；新基准 *Artificial* **93% RT（54）**；Doomsday RT 42/MC 38/Pop 84 | **MC 门槛可下调至 ≥68**；RT ≥79 仍成立；audience ≥90% 维持；新增 Artificial 93 标杆。SOURCE RT/MC |
| C6：GDGG 排除、Globes 规则使 AI 表演奖非目标；Oscar nom ≤3% | Academy 动画长片仍排除（上诉中）；Globes 披露+人类主导规则核实；GDGG 1/22 公映；Oscar 提名 **2027-01-21**、Globes **01-10**；Artificial 12/25 93% 成更强 AI 题材奖季选手 | **HOLD**（规则核实）；奖季 AI 题材竞争更强。SOURCE Globes 规则 PDF；Oscars key dates；RT |
| C7 ≥1M Monolith-1 UGC/30d；预告 ≥ 中位 Dunesday 预告；15–30% | Doomsday RelishMix **3.47B** 触达、563M/24h 预告；Dune 预告 41.8M/45.6M；1M UGC 极不现实 | **STALE/不现实**：改为 cult-object 指标（§3）。SOURCE Deadline；Wikipedia；YouTube |
| 日历：12/18–20 静默 teaser；12/21 日出揭名；12/25–1/1 Countdown；1/16–24 FORGE；2–10 月 Ages；11/12–18 资格放映；11/20–28 THE 180 | 无盒占位变化触发改期；12/25 对手：*Jumanji: Open World*、*Werwulf*、*Mr. Irrelevant*、*Artificial*；1/7 IMAX 结束、1/10 金球、1/21 Oscar 提名、1/22 GDGG 全美 | **HOLD**；补充 12/25 与 12/23 *Angry Birds Movie 3* 开画竞争。SOURCE BOW 尾段；Oscars/GDGG/Globes |
| 触发：Doomsday 次周末跌 ≥65% → 拉 Forge Hour 到 1/1–3；Dune 开画 ≥$110M 且次周 ≤40% → IMAX 可能延；CinemaScore A 且 >2.6× → C4 抬到 ≥205M h | 保留；Dune ≥$110M 当前 Polymarket 概率仅 ~2%；Doomsday ≥$400M×2.6 → 约 220M h（$11.96） | **更新数字**：若 A/2.6×，C4 抬到 **~217–222M h**（非 205M）。INFERENCE |

---

## 2. Attention-hours 复算（MEASURED；公式与敏感性）

公式：北美终值 = 开画 × legs；票数 = 终值 ÷ $11.96；人时 = 票数 × 2.5h；180h 完播等价 = 人时 ÷ 180。legs 是 INFERENCE（BOW 对 Doomsday 中性 ~2.4×，A/CinemaScore 可能 2.5×，B+ 约 2.2×；Dune 3.4× 地板 / 3.8× 基准 / 4.5× Avatar 级）。
（`eval` Py 输出摘要；$12.04 敏感性：中性 193.1→191.9M、203.2→201.8M，Dune 73.9→73.4M；2.75h 敏感性：Doomsday 385×2.4→212.5M、405×2.4→223.5M、425×2.5→244.3M。）

| 情景（INFERENCE） | 开画 | legs | 北美终值 | 票数 | **人时** | 180h 完播 | 10h 观众 |
|---|---|---|---|---|---|---|---|
| Doomsday Disney 低 | $310M | 2.2× | $682M | 57.0M | **142.6M h** | 0.79M | 14.3M |
| Doomsday front-loaded | $355M | 2.2× | $781M | 65.3M | **163.3M h** | 0.91M | 16.3M |
| Doomsday Polymarket 中位低 | $365M | 2.4× | $876M | 73.2M | **183.1M h** | 1.02M | 18.3M |
| **Doomsday BOW 中性** | **$385M** | **2.4×** | **$924M** | **77.3M** | **193.1M h** | **1.07M** | **19.3M** |
| **Doomsday $405M 中性** | **$405M** | **2.4×** | **$972M** | **81.3M** | **203.2M h** | **1.13M** | **20.3M** |
| Doomsday $405M + A/2.5× | $405M | 2.5× | $1.013B | 84.7M | **211.6M h** | 1.18M | 21.2M |
| **Doomsday 上行 $425×2.5** | **$425M** | **2.5×** | **$1.063B** | **88.8M** | **222.1M h** | **1.23M** | **22.2M** |
| Dune 区间低（$80×3.4） | $80M | 3.4× | $272M | 22.7M | **56.9M h** | 0.32M | 5.7M |
| **Dune 中性（$93×3.8）** | **$93M** | **3.8×** | **$353M** | **29.6M** | **73.9M h** | **0.41M** | **7.4M** |
| Dune $100×3.8 | $100M | 3.8× | $380M | 31.8M | **79.4M h** | 0.44M | 7.9M |
| Dune 上行 $110×3.8 | $110M | 3.8× | $418M | 35.0M | **87.4M h** | 0.49M | 8.7M |
| Dune 圣诞强腿 $100×4.5 | $100M | 4.5× | $450M | 37.6M | **94.1M h** | 0.52M | 9.4M |

**结论（MEASURED on INFERENCE）：** 旧稿“Doomsday 178–196M、Dune 73M”在中性区仍可用，但 Doomsday 上沿应扩到 ~222M h（若 $425M 开画 + 2.5×）；下沿 143M h（若 Disney $310M + 2.2×）。DAWN 匹配 Doomsday 中性 193–203M h 需 **1.07–1.13M 次 180h 完播** 或 **19.3–20.3M 位 10h 观众**；匹配 Dune 73.9M h 需 **0.41M 完播 / 7.4M 10h 观众**。

**每美元注意力小时（MEASURED on INFERENCE）：**
- Doomsday：all-in $750M ÷ 193.1M 北美小时 = **$3.88/人时**（若 all-in $800M，$4.14/h）。
- Dune：all-in $375M ÷ 73.9M 北美小时 = **$5.07/人时**（all-in $350–400M ⇒ $4.73–5.41/h）。
- DAWN（all-in $4.5M）：**只要 1.16M 小时即胜 Doomsday，0.89M 小时即胜 Dune**；10M h → $0.45/h；25M h → **$0.18/h**（~21–28× 便宜）；73.9M h → **$0.061/h**（~64–83×）；193.1M h → $0.023/h。**这是最稳的“硅能赢的王冠”。**

---

## 3. 王冠重估：硅可以现实赢什么

| 冠 | 刷新门槛（12/18） | 现状判断（INFERENCE） | 建议 |
|---|---|---|---|
| C1 开画 | 需北美 **≥$400–427M**（最高 live tracker；纪录 $360.1M）；全球 ≥~$1B | <1%；**不竞争** | 只争夺 2027-01 事件档期；绝不碰开画/周末金额。 |
| C2 总票房 | 北美 **~$970M–$1.04B**（BOW 2.4–2.5×）；全球 **≥$2.5B** 才压 2026 #1 | <1% | 不竞争。 |
| C3 ROI | 按 gross/all-in：Dune **~2.0–2.6×**（WW $800–900M/all-in $350–400M）；Doomsday **~1.9–3.1×**（$1.5–2.2B/$700–800M）。DAWN base **2.0× net**（$9M/$4.5M），breakout 3.6×，floor 0.5× | **旧“>3× 且 >90%”不成立**：base 只与 Dune 中性持平/略低；3× 需 net ≥$13.5M 或 all-in ≤$3M | **拆成 C3a 绝对倍数（不作主冠，3× 为 stretch）与 C3b 资本效率/风险调整回报（真冠）**：最大绝对风险 $4.5M、下行情景仅亏 ~$2.25M，vs 对手 $350–800M all-in 与 $100M+ 级潜在亏损。对外只说 “return per dollar at $4.5M scale”，不混淆 gross 与 net 口径。 |
| C4a 绝对 attention-hours | Doomsday **193–203M h**（上沿 222M）；Dune **73.9M h**（57–87M） | 超 Dune 25–35%；超 Doomsday 中性 6–11%（若 Doomsday 冲 222M 则 3–7%） | 保留为 stretch；不可作为主叙事。 |
| **C4b 人时/美元** | 过 Doomsday $3.88/h 需 **≥1.16M h**；过 Dune $5.07/h 需 **≥0.89M h** | **>90% 可达成**（只要 90 天内 ≥1.2M 小时；KPI floor 1M 已接近） | **主冠之一，月度报告**：成本/人时、成本/完播；在 25M h 目标下比对手便宜 20–80×。 |
| C5 评论共识 | beat Dune **RT ≥79、MC ≥68**；audience ≥90%（Dune Pop 91%）；新基准 *Artificial* 93% RT（人类导演 AI 题材） | 40–60%（若故事先过）；DAWN 85/92 目标仍合理，但 93% 标杆意味着 92 不再“封顶” | **硬门槛**：先过 pilot（60 min）RT ≥80/MC ≥70 再谈其他；1/21 解禁早于 GDGG 1/22；公开披露但不做标题；别碰 AI 表演奖。 |
| C6 奖项/机构 | Globes 披露+人类主导；Academy 排除 GDGG 动画长片（上诉）；Oscar 提名 1/21；Globes 1/10 | 表演奖非目标；创新/纪录/评审团路线 20–40% | 维持非目标；专注 Peabody/Webby/Annecy/Ars Electronica/Venice Immersive/SXSW/GWR；提交 ReelCritix（目前仅 6 部达 3 评门槛，DAWN 只要 ≥3 篇好评即可登顶“最佳 AI 片”，但别把低门槛当大众认知）。 |
| C7 文化物 | 旧“≥1M UGC/30d、预告≥中位 Dunesday 预告”不现实（Doomsday 3.47B 触达/563M 24h；Dune 预告 42–46M） | 15–30% 不适用；应改为 cult object | **唯一可行文化冠：一个被带走的物件 + 一个仪式**。目标：5–20k UGC/30d（stretch 100k）、预告 1–5M（stretch 25M）、Monolith-1 桌面复刻品设计绕开后限量售罄、Last Touch 服务端计数 9 秒同步。不要试图在 Dunesday 周末比梗图传播量。 |

**净判断：** 硅能现实赢的不是“最大开画/最多人时/最高大众声量”，而是 **人时/美元 + 风险调整 ROI + 评论共识门槛（若 pilot 过 80/70）+ 一个小而可携带的文化物**。

---

## 4. 定位与可执行动作（面向 v4 生产波）

1. **定位 v3 仍成立但三角要更新：** ① **无魂奇观/臃肿系列**（Doomsday RT 42/MC 38，被评 “lumbering bore / worst film in Marvel history”；但开画可能 $400–425M——**只能说“评论失败/成本与口碑失衡”，不能说“票房失败/哑火”**，走 earned media，不在 owned copy）；② **AI 作为故事**（*Artificial* 12/25，RT 93%，人类导演；它抢走“AI 题材”的高端评论话语，DAWN 不与之争“AI 题材首作”，而是“authored, finite, human-directed”长叙事）；③ **AI 作为 slop**（GDGG 33%、841 部中 58% 负评、中国 AI 院线片崩盘）。Lead line 保持：`180 HOURS. ONE STORY. IT ENDS.`；不点名任何竞品/模型。
2. **12/18–12/21 立即动作：**
   - 本周末保持 **静默 15s Monolith teaser，仅 organic，不投付费**（Dunesday 注意力极端拥挤，AMC 60+ 家 24h；CPM 高）。
   - 准备两套周一话术卡：A（$400–425M 开画、2.4–2.5× ⇒ **203–222M h**）与 B（$365–385M、2.2–2.4× ⇒ **163–193M h**）；等 **Sat 12/19 周五实际、Sun 12/20 studio estimate + CinemaScore、Mon 12/21 actuals** 落定后再发绝对数字。中位现用 **193–203M h / 1.07–1.13M 完播 / 19.3–20.3M 10h 观众**，并注明票价 $11.96、runtime 2.5h。
   - **12/21 日出 ET 揭名** 维持：周一 actuals 新闻周期将围绕“$400M/纪录/成本 vs 口碑”，ROI/每美元人时框架可搭顺风车；务必用 **earned-media 口径**，不引用对手 RT 分数。
3. **12/25 Countdown 起：** 同档 *Jumanji: Open World*、*Werwulf*、*Mr. Irrelevant*、*Artificial*（93% RT，AI 题材舆论强）。Countdown 8 支 60–90s 继续排期；主题中可加“authored/finite/human-directed”与 `/provenance` 披露页预告，但不要蹭 *Artificial* 具体人物/台词。
4. **1 月窗口确认（无改期理由）：** 1/7 Dune IMAX 独享结束；1/10 Globes → 同天发 `NO NOMINATIONS. 180 HOURS.` + 披露 ledger；1/16–24 THE FORGE；1/21 Oscar 提名日解禁 pilot（60 min）；1/22 GDGG 全美公映。GDGG 已被批倒且 Academy 排除，但 1/22 仍是“AI 电影”媒体日，提前一天让 DAWN 的评论先落地仍然正确。
5. **触发规则更新（INFERENCE）：**
   - Doomsday 次周末跌 ≥65%（12/25–27，actuals 12/28）→ 把 Forge Hour 预览拉进 1/1–3 周末；若跌幅温和（圣诞缓冲）则不动。
   - Dune 开画 ≥$110M 且次周跌 ≤40% → 重查 IMAX 是否延过 1/14；当前 Polymarket ≥$110M 仅 ~2%、BOW $87–97M，概率低但保留。
   - Doomsday CinemaScore A / ≥2.6× legs，或开画 ≥$400M → C4 门槛抬到 **~217–222M h**（不是旧稿 205M）。
6. **钱与 KPI 口径修正：**
   - C3 不再宣称“>90% 过 3×”；base 2.0× 只求“正回报 + 风险极小”；要 3×，需 net ≥$13.5M（赞助/授权/复刻品/事件票）或把 all-in 压到 ≤$3M。复刻品仍受 Monolith-1 设计绕开备忘录 gate。
   - KPI 重设建议：Watch-hours 90d floor/target/stretch **1M / 25M / 74M**；每美元人时 **≤$4 / ≤$0.18 / ≤$0.06**；UGC 30d **5k / 20k / 100k**；teaser views 72h **250K / 3M / 25M**；critics **75 / 85 / 92**（RT），MC **62 / 72 / 80**；Last Touch 同步按 **10K / 500K / 5M** 维持。
   - 文化物资产：38Hz heartbeat + 1.5s 数字静默 + “No.”；手触黑曜石板闭环的单张静帧；Monolith-1 桌面复刻品（设计绕开后）；Last Touch 9 秒。坚持 JetBrains Mono NL 与披露硬 gate。
7. **可安全引用 vs 暂不可引用（copy 卫生）：**
   - 安全（已发生/已确认）：Doomsday **$75M 预映影史纪录**；海外首日 $101.3M/28 市场、UK $15.4M、China $39.1M、Indonesia $2.1M；AMC/Odeon 两片合计 >$100M 全球预售纪录；近 250k AMC Stubs 双片购票；Dune IMAX 70mm 25 美国/41 全球、3 周独享。
   - 暂不可（等 actuals）：Doomsday“打破开画周末纪录”（市场 ~44%）；“影史最大合并周末”（预测会，但等周日/周一）；“Dune $90M+ 开画”；“$400M 开画”；“Doomsday 票房哑火”（若 $400M+ 开画即错）。
   - 禁用：在 owned media 引用对手 RT/MC；称对手“flop”；称自己“longest film”；把 Dune 7 天预映与 Doomsday 4 天当同口径；再用 Dune ~$200M 预算；再用 Doomsday 预映前“$355–390M”当现状；宣称 1M UGC/30d 或预告超 Dunesday 中位。

---

## 5. 缺口 / 风险 / 待补

- **UNAVAILABLE（截至 16:46 UTC 12/18）：** 周五开画日票房、周六/周日 studio estimates、CinemaScore/PostTrak、周一 actuals。周五夜 CinemaScore 预计今晚/周六出。Deadline 周五稿称“audience score less than A 与否今晚知”；Popcorn Desk 传“B+ 至 A- 早期出口民调轨迹”属二手，不可当事实。
- **预测市场 vs 交易分歧：** Polymarket 16:38Z 实时价与 Variety/BOP/BOT 的 $400M+ 预测方向相反；流动性 24h Doomsday $378k、Dune $26k，可能滞后新闻，但仍是唯一可核的实时概率。pdata 页面为 12/17 缓存，勿再引用其旧数；用 gamma-api 直读（`https://gamma-api.polymarket.com/events?slug=...`）。
- **成本/ROI 不确定性：** Dune 预算有 $200M（旧报）/ $250M net（Deadline）/ $270M（Variety）三种口径；营销与 all-in 均为估算（INFERENCE）。Doomsday all-in $700–800M 也含二手营销估算。ROI 比较必须标口径（gross/all-in vs net/all-in）。
- **Runtime 冲突：** Deadline/Wikipedia *Doomsday* 2h30m；Metacritic 页 2h45m。本报告用 2.5h；若 2.75h，人时 +10%（385×2.4→212.5M；405×2.4→223.5M；425×2.5→244.3M）。
- **票价：** $11.96 为 The Numbers 2026 工作均值（Filmgrail 12/10）；旧稿 $12.04；差异 <1%。IMAX/PLF 占比高可能使实际均价略高，从而人时略低。
- **Dune 预映口径：** 7 天滚动 + PLF/IMAX 加权，导致 $19M+ 不能直接乘单夜倍率；BOW/Deadline 均警告“Dune 的 opening 跨 7 天、Doomsday 跨 4 天”。
- **IMAX 约 400 块北美** 为 BOW 估算，非 IMAX 官方数字；70mm 41 馆为 IMAX 官网列表实数。Dune “3 周至 01-07” 为 Variety/Wikipedia/BOW 口径，无 IMAX 合同原文。
- **AI 侧：** *Artificial* 93% 为 54 评早评且无 Popcornmeter，12/25 才开画，可能回落；GDGG RT 页 0 评 vs ReelCritix 3 评（33%）——RT 未收录其评论；旧稿 r22 的“无任何 authored finite 100h+ AI narrative”与“841/17/58%”本次只重验了后者（ReelCritix 12/18 完全一致），前者未重新穷举，沿用旧 SOURCE 并视为待复核。
- **Dune CGV Golden Egg 95%** 旧值本次未重验（RT Popcornmeter 91% 已替代）；**Doomsday 1,500 Infinity Vision** 明细来自 Deadline；**《The Odyssey》2026 国内/全球纪录** 仅作对照，未重验。
- **没有 paid/generation/upload**；无工具安装；所有页面为公开源，抓取时间 2026-12-18 16:20–16:46 UTC。

---

## 6. 证据/命令/输出（可复现）

- 实测页面（`read` / `curl`）：Deadline 12/18 08:00 PT `box-office-avengers-doomsday-dune-3-1237254065`（$75M 预映、4,020 馆、1,500 PLF、$243.4M 海外、Dune $19M+、net $250M、RelishMix 3.47B）；Deadline 12/17 `box-office-international-avengers-doomsday-1237253293`（$101.3M/28 市场、$400–500M）；Deadline 12/17 `box-office-dune-part-three-1237252966`（7 天预映分解、$17M→$19M+）；Deadline 12/15 `doomsday-dune-3-box-office-opening-projection-1237251166`（$612.5M 预售、$240M NA+$250M 海外、$850–976M 全球）；Variety 12/15 `avengers-doomsday-box-office-opening-break-record-1236973802`（$400–425M vs Disney $310M、Dune $270M、3 周 IMAX）；BOW `week-51`（$385–405M Thu update / $405M call、$520M 合并、$437.1M 旧纪录、Dune $87–97M/$93M、3.4× 地板/3.8× 基准）；BOP `weekend-preview-...`（$400–425M / $80–100M）；AMC 新闻稿（>$100M 合并预售、12M 座位、60+ 24h、250k Stubs）；IMAX 官网 Dune 页面（25 美国/34 北美/41 全球 70mm）；RT/MC 实测（Doomsday 42%/265、MC 38/54、Pop 84%/5k；Dune 78%/281、MC 67/56、Pop 91%/1k）；ReelCritix `ai-films-2026`（841/36/17/58%）；Verge 12/15；Futurism 12/12；Globes 规则 PDF；Oscars key dates。
- 预测市场命令与输出：
  ```bash
  curl -sL -A "Mozilla/5.0" "https://gamma-api.polymarket.com/events?slug=avengers-doomsday-opening-weekend-box-office" | jq '.[0].markets[] | {question, outcomePrices, lastTradePrice}'
  curl -sL -A "Mozilla/5.0" "https://gamma-api.polymarket.com/events?slug=dune-part-three-opening-weekend-box-office" | jq '.[0].markets[] | {question, outcomePrices, lastTradePrice}'
  ```
  `updatedAt=2026-12-18T16:38:31Z`；Doomsday：<260 0.25%、260–300 1.05%、300–340 18.05%、340–360 38.65%、360–400 39.50%、≥400 4.05%（24h vol $378,589）；Dune：<70 1.45%、70–90 79%、90–110 16%、110–130 1.35%、≥130 0.65%（24h vol $26,364）。
- 算术命令（`eval` Python，输出见 §2）：$11.96 票价、2.5h；Doomsday 385×2.4=924M→77.26M 票→**193.1M h**；405×2.4=972M→81.27M 票→**203.2M h**；425×2.5=1062.5M→88.84M 票→**222.1M h**；Dune 93×3.8=353.4M→29.55M 票→**73.9M h**；Doomsday all-in $750M/193.1M=$3.884/h；Dune $375M/73.9M=$5.074/h；DAWN $4.5M 对应阈值 1.159M h / 0.887M h；25M h=$0.18/h；73.9M h=$0.0609/h。
- 抓取件：`/fast/scratch/dawn-v4/tmp/ReconBoxOffice/`（BOW/Deadline HTML、`pm_doom.json`、`pm_dune.json`）。无仓库/out/work 写入（仅本报告写入 `/fast/scratch/dawn-v4/recon/19-boxoffice-refresh.md`）。
