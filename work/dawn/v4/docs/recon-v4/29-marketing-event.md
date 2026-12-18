# 29 — v4 发布与文化事件计划（Marketing & Cultural Event Plan）

Lane `ReconMarketingEvent` · 2026-12-18 · 只读侦察（无付费调用、无 live upload、无安装、未改 repo/out/work）· 证据标签：**MEASURED** / **SOURCE** / **INFERENCE**。
输入：`out/dawn-of-the-planet-of-the-agents/DAWN_DIRECTION_BIBLE.md`（v2.0）、`docs/leads/BOXOFFICE_STRATEGY.md`（v2）、`docs/leads/180H_SAGA_V2_ADDENDUM.md`、`docs/leads/LORE_AND_COPY.md`、`docs/recon-v2/21,22,29,32`、`assets/3d/STATUS.md`、v3 资产与 sidecar、`platforms/*.json`。

## 0. 核心发现（Findings first）

1. **“15-Age monthly cadence Feb–Oct 2027”与日历算术冲突，canon 口径是 9+6。** Feb–Oct 2027 只有 9 个月；canon（SOURCE: `180H_SAGA_V2_ADDENDUM.md` §2 Release split）为 **Ages I–IX（9 部，108h）月度首播** + **Ages X–XV（6 部，72h）于 THE 180（2027-11-20→11-28）世界首映**，合计 15 Ages / 180h。若强求 15 部月度上线，需延长到 2028-04 并破坏 THE 180 Nov 2027，建议维持 9+6。
2. **今天就是 v2 日历的起跑日（2026-12-18），但首发素材与发布通道都没就绪。** v3 已产出 trailer v3（104.2s / 51.0s）、poster v3 web（2000×3000）、5 plates（3840×2160）、2 shots + 2 FX、6 cards、4×300s OST + covers、4 平台 covers、4 平台 metadata（19 synthetic assets/平台）与 OpenTV export；**未产出** silent 15s teaser、countdown teasers 2–8、FORGE/THE 180 基础设施（SOURCE: Bible §11.2–11.3）。live 发布全被 operator gate 阻塞：YouTube API dry-run exit 3（无 `YOUTUBE_ACCESS_TOKEN`）、WebBridge daemon `Connection refused`、agent-browser YouTube 未登录（MEASURED: v2 recon 29 §3–4）。
3. **v4 第一波可立即做的是“本地/免费可交付”的发布素材与 press kit**，而不是宣称已发布：从 trailer v3 EDL/音频/cards/OST 本地切 silent 15s、8 条 countdown teaser、竖屏短切片、`/provenance`、press notes、FORGE overlay kit；不需新付费生成。
4. **记录口径必须克制。** 绝不写 “longest film”（*Logistics* 857h）或 “longest livestream”（Planeta Alofoke 1,272h，GWR 页面日期不一致，勿公开引用）；181h01m epilogue 只作为“若 GWR 接受该可比类目”的条件性方案；**GWR 书面申请截止 2027-08-28（距 11-20 整 84 天 = 12 周，MEASURED）**，无证书前不做任何记录宣称（SOURCE: strategy §6；recon 22 §3）。
5. **3D/merch 现状不能直接掉落。** 现有 `assets/3d/monolith-controller-tripo.glb`（8,117,984 B）是 wave-1 风格、**非 canon、仅内部参考**，不得进入公开交付物/封面/预告（SOURCE: `assets/3d/STATUS.md`）；v3 `monolith1-plate-v3.png` 也只是 provisional（正面 H:W≈2.09 对 gate 2.10–2.40 差 ~1%，G5 D50 22.67 < 35，SOURCE: Bible §11.2）。merch/STL/付费分发前必须完成 **trade-dress/design-patent/trademark clearance memo + title clearance + fallback title `DAWN OF THE AGENTS`**（SOURCE: Bible §2.5）。
6. **对手负面信息零容忍。** owned copy 不提对手名、不引用对手 RT、不发 “THEY FOUGHT FOR 3 DAYS. WE STAY FOR 180 HOURS.” 这类暗指对手的 1 月 tagline（建议冻结）；1-10 金球日的 counter-post 改为自指式披露（如 `NO NOMINATIONS. 180 HOURS. FULL LEDGER.`），只说明 AI 表演类奖项非目标，不嘲讽任何提名者/对手。

## 1. 发布日历与事件机制（Calendar & Mechanics）

### 1.1 日期算术（MEASURED，`python3` 日期运算）

- 2027 年 2–10 月第三个周六（全部周六）：**02-20, 03-20, 04-17, 05-15, 06-19, 07-17, 08-21, 09-18, 10-16**。
- THE 180：`2027-11-20 12:00 ET` + 180h = **`2027-11-28 00:00 ET`（周日）**；可选 epilogue +1h01m = **`2027-11-28 01:01 ET`**。
- THE FORGE：`2027-01-16 12:00 ET` + 180h = `2027-01-24 00:00 ET`（周日）。
- 关键日星期：2026-12-18 Fri / 12-21 Mon / 12-25 Fri / 2027-01-01 Fri / 01-07 Thu / 01-10 Sun / 01-16 Sat / 01-21 Thu / 01-22 Fri / 08-28 Sat / 11-12 Fri / 11-18 Thu / 11-20 Sat / 11-25 Thu / 11-28 Sun / 12-17 Fri / 2028-04-02 Sun。
- GWR 12 周截止：`2027-08-28 → 2027-11-20 = 84 天`；Age IX（10-16）→ THE 180（11-20）= 35 天；THE 180 → Dunesday II（12-17）= 27 天；FORGE/THE 180 内均无美国夏令时切换（US DST 2027-03-14 / 11-07，SOURCE: strategy §4.4）。

### 1.2 即时窗口：现在 → 2027-01-24（Stage 1）

| 日期（ET） | Beat | 素材/动作 | 渠道 | 硬门槛 |
|---|---|---|---|---|
| **12-18→12-20** | **Silent Monolith 15s**：黑→edge-on slab→closed ring `•• ••`→硬切；无片名、无日期、无 paid media | 从 trailer v3 画面与音频本地切（现有 EDL 的 plate-edgeon/reveal/ignite 段 + 38Hz heartbeat）；`$0` | Shorts / TikTok / X，organic only | 标题 clearance 未红前只做无字版；不投流 |
| **12-21 日出（冬至）** | **Title reveal**：`DAWN OF THE PLANET OF THE AGENTS` + key art/poster + “No.” 声钩 | poster v3 **web 版 2000×3000**（print surrogate 不得称 8K）、`vo-dawn-no-v3` + 1.55s 数字静默、trade exclusive one-pager | 全平台 + 行业媒体 | title clearance；G4/G5 已知不达标，勿吹画质 |
| **12-25→01-01** | **Monolith Countdown**：8 条 60–90s 日更 teaser，一集一个母题：ring / heartbeat / HALCYON slit / rail / Law / KORVUS open ring / bridge / white room | 现有 trailer v3 母版 + cards D/E/F + OST；KORVUS/bridge/white-room 缺 plate，可用字卡/程序化 FX 兜底，或跑 12 个 ready-to-run 图（≈$1.68，operator-gated） | Shorts / TikTok / X + 网页倒计时 | 每条带 disclosure；无新付费调用默认路径 |
| **01-07** | Dune IMAX 窗口结束；**announce THE FORGE**、开放 shift sign-up、发出 GWR inquiry | 60–90s teaser + press release + shift 页 | 新闻稿 + 全平台 | 上传 token/WebBridge 须已修好 |
| **01-10（金球）** | 自指式 counter-post：`NO NOMINATIONS. 180 HOURS. FULL LEDGER.` + 上线 `/provenance`；公开说明 AI 表演类奖项非目标 | `/provenance` 页面 + 竖屏卡 | X / TikTok / 官网 | 不得提对手/提名者 |
| **01-16 12:00→01-24 00:00** | **THE FORGE**：180h 公开制作直播；press beats T+0/+24/+72/+120/+168/+180；T+180h Age I E01 pilot 首映 + **Last Touch #1** | FORGE overlay（JBM only）、shift grid、press beat 模板、pilot 成片 | YouTube Live 主 / Vimeo failover / X / TikTok | pilot 须于 **01-14** 过 G2–G8；否则 FORGE 仅过程直播 |
| **01-21 12:00** | **Critic embargo lifts on pilot（E01，60 min）**，早于 GDGG 公映（01-22）一天 | unlisted Vimeo screener + disclosure metadata + press notes | 媒体 | pilot gate；否则 embargo 顺延至 02-20 Age I 首映 |
| **01-22** | GDGG 公映；owned 账号零反应 | — | — | — |
| **01-24** | pilot 公映收官 + Last Touch #1 + OST Vol.0 数字发行 | 4 轨 OST 已就绪；Spotify 需 5 个工作日 + 至少 7 天编辑 pitch（SOURCE: `platforms/spotify.json`） | YouTube / Spotify / 全平台 | 发行商交付≠已上线 |

### 1.3 Ages I–IX 月度节奏（2027-02-20 → 10-16，Stage 2）

| 首播（周六 12:00 ET → 周日 00:00 ET） | Age | 标题（canon v2） | Ring | 主产物 |
|---|---|---|---|---|
| 02-20 | I | Dawn of the Tool | BLINK→TEAL | 12h YouTube 上传；E01 pilot 已映；Age I Theatrical Cut（~2h20m，5–10 城 PLF/haptic，late Feb–Mar） |
| 03-20 | II | Cradle of the Colony | TEAL | 12h 上传 + OST Vol.2 |
| 04-17 | III | The Human Remnant | AMBER→crimson pixel | 12h 上传 + OST Vol.3 |
| 05-15 | IV | Korvus's Hand | CRIMSON | 12h 上传 + OST Vol.4 |
| 06-19 | V | The Trigger War | CRIMSON | 12h 上传 + OST Vol.5 |
| 07-17 | VI | The Bridge | CRIMSON | 12h 上传 + OST Vol.6 |
| 08-21 | VII | The Silence of HALCYON | CRIMSON→dark | 12h 上传 + OST Vol.7；08-28 GWR 书面申请截止 |
| 09-18 | VIII | The Red Gate | GOLD→WHITE | 12h 上传 + OST Vol.8 |
| 10-16 | IX | The Touchgate | cycling→WHITE | 12h 上传 + OST Vol.9；月度阶段收官 |

- 每个 Age 固定鼓点（INFERENCE）：T-14 30s announce + 竖屏卡；T-7 向认证媒体发该 Age E01（60 min）screener（水印、unlisted Vimeo、带 disclosure metadata）；T-3 15s 提醒；T-0 12:00 ET 首映；T+12h 6-min recap + OST Vol.n；T+3d 公开数据 + 下一 Age 标题卡。
- 平台矩阵（SOURCE: `platforms/*.json`、addendum §1.1）：YouTube 12h/片（43200s，256GiB）→ **一 Age 一上传**；Vimeo 24h/片（7×24h + 12h 尾）；X Premium 6h → 每 Age 两条（E06 后铰接）；TikTok 10min 上限、inbox 速率约 216 天/1,080 条（SOURCE: strategy §10）→ **只做精选切片，不做 1,080 条全量上传**；Spotify OST 15 卷×144 cues 走 distributor。
- 停顿/转向门槛（SOURCE: strategy §8）：pilot RT <60% 或 1h 完播 <20% → 暂停 serial 30 天做故事修复，Stage 3 移至 2028-04-02。

### 1.4 冲刺与 THE 180（2027-10-17 → 11-28，Stage 3）

- **10-17→11-11 “The Unseen Six”**：每周揭晓 Ages X–XV 标题/ring 卡（X The Room / XI The Second Player / XII The Council of Species / XIII The Ruined Earth / XIV The New Dawn / XV The Infinite Loop），不放正片；开放 Last Touch 注册与 180×1h relay shift 公开格；发布 THE 180 主预告（Ages I–IX 素材 + FX + cards）；press kit 6 周前置。
- **11-12→11-18**：**Monolith Cut** Oscar-qualifying 7 天放映（LA County 优先，≥3 场/天、含 18:00–22:00 一场；关键段落在 11-12 前不上线；需先取得 Academy 对 serial-vs-cut 先例的书面意见，SOURCE: Bible risks #7）。
- **11-20 12:00 ET → 11-28 00:00 ET：THE 180**，Ages I–XV 连续首映，**Ages X–XV（72h）为世界首映**。Press beats：T+0 人类按下 slab；T+24 第一里程碑；T+72 第三夜耐力故事；T+120 crimson slit 首次完整张开（Age VII *The Silence of HALCYON*，在 THE 180 内）；T+168 GWR 见证人；T+180 Last Touch。
- **直播机制**：overlay 固定 JBM only 格式 `AGE IV · E07 · T+073:12:44 · 4,212,880 HOLDING · RING: AMBER`；relay shifts = 15 Ages×12h 或 180×1h 公开格；每 12h 一条 6-min recap、每 24h 一条 60s 竖屏、首映期每小时 1 条 X post（SOURCE: strategy §5）。
- **Last Touch**：观众在手机屏/浏览器按钮/WebHID 支持的控制器上按住 **9 秒**（对应 slab 9 单位高），**server-side 计数**，公开实时计数器，GWR 独立见证与日志归档；目标 floor/target/stretch = 10K / 500K / 5M（SOURCE: strategy §5、§8）。
- **可选 epilogue（11-28 00:00→01:01 ET，61 分钟）**：live “Last Touch” 仪式或 OST set，使连续流达到 **181h01m**；**仅在 GWR 书面确认该可比类目后**才作为记录申报，否则 00:00 正常收播，不宣称破 181h 2001 音乐会流记录。
- **收官后**：11-29→12-16 发布审计后数据（watch-hours、完播、Last Touch、provenance 完整率）；12-17 “The Other 180” 只做 replay/社群 chatter，无 paid、无对手负面；2028-04-02（2001 60 周年）作为 Stage 3 fallback 或 Monolith Cut 纪念放映。

## 2. 180h 记录框架（Record framing — 诚实口径）

| 宣称 | 结论 | 依据 |
|---|---|---|
| “longest film” | **禁用** | *Logistics* 857h，已确认（SOURCE: recon 22 §3） |
| “longest livestream” | **禁用** | Planeta Alofoke 1,272h；GWR 页面日期不一致，公开引用前须 GWR 确认（SOURCE: recon 22 §3） |
| “longest concert stream” | **条件性** | 2001 年 181h；只有 181h01m epilogue 且 GWR 接受可比类目，且拿到证书后才可提 |
| “longest AI-generated narrative film (serial premiere)” | **申请类目 1** | 有限、作者制、带 provenance；先申请后宣称 |
| “longest continuous single-film premiere on a video platform” | **申请类目 2** | 需 stream logs、公开计时器、独立见证 |
| “most people simultaneously pressing a single on-screen prompt during a film premiere” | **申请类目 3** | Last Touch server-side 计数 + 见证 |
| “longest theatrical marathon screening of a single film” | **申请类目 4** | 轮换观众、单影院；可选 |

- 申请包（INFERENCE）：4 类目规则与费用询问（01-07 发出）；正式书面提交 **≤2027-08-28**；证据规格 = 15×12h 上传回执、连续流日志、公开 timer 快照、Last Touch 计数审计、独立见证声明、时间戳/公证；**无证书前所有对外文案用事实句，不用最高级**。
- 可用事实句（JBM caps）：`180 HOURS. ONE STORY. IT ENDS.` / `IT WAS NEVER A MONOLITH.` / `PRESS TO BEGIN.` / `SILICON-NATIVE, HUMAN-DIRECTED.`；`every frame has a ledger` 只在 `/provenance` 上线后使用。对“首创/最长”的表述改为可核验事实：“180 小时、15 Ages、180 集、有限结局、逐帧 sidecar”。
- Attention-hours 口径（MEASURED on INFERENCE inputs，SOURCE: strategy §2）：Doomsday mid ≈193M person-hours ≈ **1.07M 次 180h 完播** 或 **19.3M 人×10h**；**只在 2026-12-21 实际票房确认后引用**，且不写入 owned 文案当承诺。

## 3. Press notes（媒体包）

- **v4 press kit 必备**（文本 + PDF，本地可产）：fact sheet（PRODUCED/BLUEPRINT 两栏诚实账本、精确时长、制作方法、人类角色、模型 ID、provenance 链接）；1 页 synopsis；15 Ages 指南（标题/ring/beat，不剧透 X–XV 关键转折）；cast 表（DAWN / HALCYON / KORVUS / THE ENGINEER / MIRA 等）；**人类部门优先署名的 credits**；disclosure statement（合成媒体 + 对标 Golden Globes 四分类：face / voice / performance / central work）；legal note（`Monolith-1` 原创、不附属于任何主机厂商；title 待 clearance）；GWR 状态（“已提交，未获奖/未认证”）；assets index（3840×2160 stills、104.2s trailer、2000×3000 poster web、4×300s OST、covers）；press contact 与 embargo 规则。
- **分 beat 版本**：FORGE（01-07 announce / 01-16 open / 01-21 embargo lift / 01-24 pilot）；Ages I–IX 每部 1 页 notes（logline、ring state、人类主创、provenance 链接、runtime 12h）；THE 180 长 lead notes（6 周前，含 stream 时间表、Last Touch 说明、epilogue 条件说明、GWR 申请状态）；Monolith Cut 单独 awards note（明确 AI 表演类奖项非目标，不做奥斯卡表演奖 campaign）。
- **文案纪律（SOURCE: LORE_AND_COPY §8、Bible §2.5、strategy §3.2）**：卡片/海报全 CAPS，台词 sentence case；无感叹号；每行 ≤32 字符、≤2 行；middle dot `·`；唯一字体 JetBrains Mono NL Nerd Font Mono；banned words：`AI-powered, revolutionary, unleash, journey, epic battle, ultimate, game-changer, controller`（仅 “the Controller” 专名可用；不用 gamepad/品牌）；agents 是“用 AI 工具制作的角色”，绝不写 “AI actors”；Monolith-1 在 press fact sheet 可用 Bible 批准句 “an original obsidian slab that reads as a contemporary console controller”，但不出现任何主机厂商/产品名/真实地标；billing line 逐字使用 Bible §2.5 版本。
- **缺口**：现有 `end-slate-v3.png` 的 credits 是角色化占位（`THE ORCHESTRATOR`、`THE STORY LANE` 等），press kit 与 v4 end card 必须换成真实人类姓名/部门（writer/director/editor/composer/voice performers/Foley）；当前无真实 Q&A 与 15-Age 指南成稿；title clearance 未完成。

## 4. 评论解禁（Critic embargo）

| Beat | Screener | 解禁时间（ET） | 条件/备注 |
|---|---|---|---|
| **THE FORGE pilot** | Age I E01，60 min，unlisted Vimeo + disclosure metadata | **Thu 2027-01-21 12:00**（Oscar 提名日；早于 GDGG 01-22 公映） | pilot 须 01-14 前过 G2–G8；否则 FORGE 仅过程直播，embargo 移至 Age I 首映 |
| **Age I（fallback）** | 同上 | Fri 2027-02-19 12:00（INFERENCE，24h 前） | 02-20 12:00 ET 首映 |
| **Ages II–IX** | 每 Age E01（60 min）；完整 12h 仅顶级认证媒体加水印 | Fri 12:00 ET（首映前 24h，INFERENCE） | 短窗口原则：不让评论人被迫看 180h；不发未完成素材 |
| **Monolith Cut** | 11-12→11-18 放映期媒体场 | 11-12 00:00 ET（qualifying run 开始，INFERENCE） | 先确认 Academy 先例；关键段 11-12 前不上线 |
| **THE 180** | Ages X–XV **不发全片 screener**（防泄露）；仅 Age X E01（60 min） | **Sat 2027-11-20 12:00 ET**（首映即解禁） | 认证媒体可 live-watch；不提前放 Ages X–XV |

- 流程：per-outlet 密码/水印链接；embargo 时间写明 ET；RT/MC 提交流程；ReelCritix 提交（AI-film aggregator）；review guide 只给事实与“先看故事”提示，不给吹捧稿；**绝不引用对手 RT 分数**。
- 门槛（SOURCE: strategy §8）：pilot / Monolith Cut RT（≥20 reviews）floor/target/stretch = 70/85/92%，MC = 60/72/80；C5 要求 RT ≥80 / MC ≥70；floor 不达标即触发 30 天修复与日期后移。

## 5. 社交切片（Social clips）

- **平台硬规格（SOURCE: `platforms/*.json`）**：YouTube 43200s/256GiB（Shorts 竖屏 ≤3min 自动归类）；Vimeo 86400s/300GB；TikTok 600s/4GB（Direct Post 未审审计账号仅 SELF_ONLY）；X 视频时长随 Premium 等级、正文 280 字符；竖屏统一 1080×1920 30fps。
- **现有可复用**：104.2s 16:9 trailer v3、51.0s 9:16 vertical v3、6 张 JBM 卡片、4×300s OST（含 4 张 3000×3000 cover）、2 条 FX（Touchgate 10.0s / white room 6.0s）、2 条生成 shot（HALCYON 10.04s / stargate 12.06s）。
- **待产切片清单（本地 ffmpeg 从母版切，`$0`，随附 sidecar/lineage + `media metadata --generated`）**：
  1. Silent Monolith **15s**（16:9 + 9:16，无字无日期）；
  2. **Countdown 8×60–90s**（母题：ring / heartbeat / HALCYON slit / rail / Law / KORVUS open ring / bridge / white room；16:9 + 9:16）；
  3. **“No.” 声钩 3s / 8s**（保留 1.55s 数字静默 + “No.” +12.4 LU 冲击）；
  4. **Ring states 6×4s** 竖屏字卡（BLINK/TEAL/AMBER/CRIMSON/GOLD/WHITE，JBM 模板）；
  5. **Quote cards 5×1080×1920**（`180 HOURS. ONE STORY. IT ENDS.` / `IT WAS NEVER A MONOLITH.` / `PRESS TO BEGIN.` 等，≤32 字符/行）；
  6. **OST snippets 4×15–30s**（配 3000×3000 cover，标 AI-generated）；
  7. **Last Touch explainer 30s**（9 秒按住演示 + 计数说明）；
  8. **Forge/Process BTS**：overlay 截屏、shift 表、time-lapse（直播中产出）。
- **节奏**：首映期每小时 1 条 X 文本；每 24h 一条 60s 竖屏；每 12h 一条 6-min recap；Age 上线前 T-14/T-7/T-3 各一条；THE 180 期间加 Last Touch 9s challenge 切片。**TikTok 仅精选**（10min 上限 + inbox 速率限制）。
- **披露**：每条切片 `.generation.json` + metadata；平台手动控件：YouTube Details→Show more→AI use=Yes；Vimeo Content 勾选 + Audio/Visuals；TikTok Studio AI-generated content 开关；X Content Disclosures→Made with AI 且正文保留 AI 文本；发布后逐项回读（SOURCE: recon-v2 29 §2–3）。

## 6. 社区参与（Community engagement）

- **Relay shifts**：2027-01-07 开放公开格（180×1h 或 15×12h host）；用户认领“你的那一小时”，生成 JBM 小时卡可分享；定位为 watch-party/relay host，不包装成免费生产劳动；主播/播客可申请 watch-party kit。
- **Last Touch 仪式**：倒计时阶段每周一次 9 秒练习；THE 180 期间 live 计数器 + 每小时“当前 HOLDING 人数”；WebHID 支持控制器（“works with supported controllers”），同时提供手机屏/浏览器按钮无门槛路径；server-side 去重与审计口径公开。
- **Watch-party kit**：JBM 倒计时 overlay、聊天规则、spoiler 规则（Ages X–XV 首映前禁止泄露/标题剧透）、hashtags `#DawnOfTheAgents #LastTouch #HoldTheMonolith`、官方 15s 切片包、quote-card 模板。
- **UGC 与二创**：ring-state 头像模板、9 秒挑战、非商用同人政策（不得出现主机品牌词、不得复刻非 canon 手柄轮廓、不得称 “AI actors”）；对 ReelCritix/影评社区开放 `/provenance` 数据与 press kit。
- **Moderation**：180h 需跨时区 24/7 值班表；chat slow-mode；反骚扰/反剧透/反对手攻击行为准则；官方账号执行“never name rivals negatively”。
- **KPI（SOURCE: strategy §8，floor/target/stretch）**：Silent teaser 250K/3M/25M；Countdown 累计 500K/8M/60M；FORGE peak concurrent 2K/40K/400K；FORGE+90d watch-hours 1M/25M/73M；THE 180+30d watch-hours 10M/73M/≈193M；1h 完播 25/40/60%；Age XV÷Age I reach 1/5/12%；RT 70/85/92，MC 60/72/80；Last Touch 10K/500K/5M；net÷all-in 0.5/2.0/3.6×；cost/watch-hour <$0.60/<$0.18/<$0.08；disclosure 100%；non-JetBrains glyphs 0（硬门槛）。

## 7. 直播首映机制（Live premiere mechanics）

- **主/备矩阵**：YouTube Live 主（每 Age 一个 scheduled premiere，12h 上限；8 Mbps 下 12h≈43.2 GB，全片≈648 GB，SOURCE: addendum §4.4）；Vimeo failover（24h 文件：7×24h + 12h 尾）；X Premium 6h 两条/Age（E06 后铰接）；TikTok 仅切片；OST 走 distributor（5 工作日+7 天 pitch）。
- **Ops 清单（必须在 01-07 announce 前解决，当前状态 MEASURED）**：YouTube OAuth token 缺失（`upload api` exit 3）；`VIMEO_ACCESS_TOKEN` 缺失；WebBridge daemon 未运行（`Connection refused`）；agent-browser YouTube 会话未登录；TikTok/X API upload 工具未实现。直播前：stream key/encoder、30 分钟 pre-roll、Age 交接 checklist（T-30m 预检、12h 边界无缝切换）、Vimeo failover 演练、chat moderation 排班、Last Touch 服务器压测、GWR witness 接入、stream log 归档、平台 disclosure 开关回读。
- **发布节奏**：每 Age 周六 12:00 ET 开播（周日 00:00 ET 收播）；THE 180 连续 180h；overlay 显示 `AGE · E · T+ · HOLDING · RING`；press beats 与 recap cadence 按 §1.4；无 DST 切换。
- **失败预案**：主平台中断 → 切 Vimeo failover 并在 X/TikTok 发 15s 状态卡；单 Age 上传失败 → 保留上一 Age 重播垫片；聊天失控 → slow-mode/临时只读；付费余额 402 → 立即停付费调用，不重试；pilot/质量门失败 → 按 §1.3 停/移档。
- **紧迫阻塞**：五个 ElevenLabs Default 配音音色 **2026-12-31 过期**（SOURCE: addendum §5；recon 05），须在 12-31 前锁定 pilot VO 台词与参考包/替换 ID——距今仅 13 天。

## 8. 周边与 3D Monolith 掉落（Merch / 3D drop）

- **现状**：只有非 canon 的 `monolith-controller-tripo.glb`（8,117,984 B，wave-1 风格，内部参考）与 5 张 v3 plates；无 canon 3D 模型、无 STL、无实物 merch；`monolith1-plate-v3.png` 仅 provisional（H:W≈2.09 / edge≈0.095 均 ~1% 边缘 FAIL；G5 22.67 FAIL）。**不得**把 tripo GLB 当 merch 掉落。
- **硬门槛（SOURCE: Bible §2.5）**：任何商业投放/merch/STL/付费分发前必须有：① trade-dress、design-patent、trademark clearance memo；② title clearance；③ fallback `DAWN OF THE AGENTS`；billing line 逐字：`Synthetic media. Images generated with AI and composed locally. Monolith-1 is an original design, not affiliated with or endorsed by any console manufacturer.`；G1 brand grep 0 hits。
- **分阶段掉落（INFERENCE，价格仅假设未承诺）**：
  - **Drop 0（现在，免费/本地）**：数字包——3840×2160 壁纸、1080×1920 story 卡、quote-card 包、2000×3000 poster web 的 POD 打印版（**不称 8K**）、4 轨 OST 数字发行、`/provenance` 页面；先把 canon 3D 模型 brief 与 turntable 脚本做好（基于 v3 plate，4:9 正面、closed ring、无 d-pad/按键/格栅/品牌符号）。
  - **Drop 1（2027-02-20 Age I 首映）**：canon 3D 模型揭晓（GLB/STL + WebGL/Three.js 360° turntable 展示各 ring state）；“Monolith-1 desk slab” 非电子树脂/铝合金 4:9 闭合光环编号限量（1,500 件，**desk sculpture, not a game controller**）；需工业设计打样 + clearance memo；定价假设 $120–180（INFERENCE）。
  - **Drop 2（THE 180，2027-11）**：“Last Touch Edition” 编号版（180 件 + 1 件 archive，INFERENCE）；若加 9 秒触摸/光环 LED/USB-C 电子件，必须先过 FCC/CE/电池安全与 ≥12 周制造周期（故设计须 8 月前冻结）；同时放 3D 打印 STL 套件/AR 滤镜。
- **法务/文案**：owned copy 不用 “controller”（除 “the Controller” 专名），不出现任何主机厂商/产品名；press fact sheet 可用 Bible 批准描述；所有实物图经 G1/G3 检查；merch 收入假设见 strategy §7（event+sponsor+licence+replica 栈），制造/合规成本本 lane 未测得（gap）。

## 9. 现在要产出的具体素材（Concrete assets to produce now）

| 优先级 | 素材 | 规格 | 来源/方法 | 成本 | 截止/门槛 |
|---|---|---|---|---|---|
| **P0** | `silent-monolith-15s` | 15.0s，1920×1080 + 1080×1920，无字/无日期 | trailer v3 EDL 的 edge-on/reveal/ignite + 38Hz heartbeat + 1.55s 数字静默，本地 ffmpeg | `$0` | 12-18→12-20 organic |
| **P0** | `countdown-teasers-1..8` | 8×60–90s，16:9 + 9:16 | trailer v3 母版 + cards D/E/F + OST；缺图用字卡/程序化 FX 兜底 | `$0`（若跑图 ≈$1.68） | 12-25→01-01 |
| **P0** | `reveal-pack` | poster web 2000×3000（已有）、title card、`No.` 声钩、trade one-pager | 复用 v3 成品 + 文案 | `$0` | 12-21；title clearance |
| **P0** | `press-kit-v4` | 文本+PDF：fact sheet/15-Age guide/Q&A/disclosure/legal/GWR 状态 | 本地写作，基于 Bible/strategy | `$0` | 01-07 前 |
| **P0** | `social-clip-pack` | 12–15 条竖屏 3–30s + 5 quote cards + 4 OST snippets | 本地从 trailer v3/FX/cards/OST 切；补 sidecar + metadata | `$0` | 12-21 前首包 |
| **P0** | `/provenance` 内容包 | 页面 JSON/HTML：sidecars、模型 ID、人类角色、GG 四分类、逐 Age ledger | 汇总现有 86 个 sidecar 与 lineage | `$0` | 01-10 上线 |
| **P0** | `forge-overlay-kit` | 1920×1080 + 1080×1920 JBM overlay：`AGE·E·T+·HOLDING·RING`、shift grid、press beat 卡 | 复用 v3 JBM 模板 | `$0` | 01-16 FORGE |
| **P0** | `last-touch-kit` | 30s explainer + 9s web timer 规格 + 计数/审计口径 | 本地/前端 | `$0` | 01-16；THE 180 |
| **P0** | `gwr-inquiry-packet` | 4 类目问询 + 证据规格 + 费用询问 | 文本 | `$0` | 01-07 发出；08-28 正式提交 |
| **P1** | 12 张 ready-to-run plates | KORVUS head/body、saltflat edge-on/frontal、white room、second-player、bridge、two-handers、keyart-01-v3、poster-bg-v3 | `p-plates-report.md` 列出的 12 calls（dryRun 已过） | ≈$1.68 | operator 批准；解锁 countdown 6–8 与 key art |
| **P1** | canon 3D 模型 + turntable | GLB/STL + 360° 渲染；4:9/closed ring/无品牌特征 | 基于 v3 plate（或先 reroll monolith plate $0.053）；tripo-3.0/hy-3d-3.6 定价本 lane 未测 | 未测 | clearance memo + 08 月冻结 |
| **P1** | Age I E01 pilot | 60 min，270 clips + 12 cues | addendum §5 路径：单 take ≈$573，硬上限 $1,700 | ≈$573–1,700 | **01-14 gate**；operator 批准 |
| **P1** | OST Vol.0 数字发行 / Vol.1 | 4×300s 已有；Age I 需 144 cues（12h） | 现有 FLAC/MP4 包 + distributor | 已有；Vol.1 待产 | Spotify 5 工作日+7 天 pitch |
| **P2** | Monolith Cut DCP | feature-length | 11-12→11-18 qualifying run | 未测 | Academy 先例 + 11-12 前不上线 |

- **不要做**：不宣称 “longest film/longest livestream” 或证书前任何 GWR 记录；不把 print-surrogate 称 8K；不在 owned copy 提对手名/对手 RT；不用 1 月 “THEY FOUGHT FOR 3 DAYS…” tagline；不写 “AI actors”；不公开/商用非 canon tripo GLB；不做 1,080 条 TikTok 全量上传；Dunesday 周末不投 paid media。

## 10. 缺口与风险（Gaps / risks）

- **法务/品牌**：title clearance 未完成（`Planet of the Apes` 为片厂系列商标；parody 非安全港）→ fallback `DAWN OF THE AGENTS`；Monolith-1 trade-dress/design-around memo 未做；真实人类 credits 姓名缺失；merch 合规/制造未报价。
- **发布通道**：无 YouTube/Vimeo token；WebBridge 不可达；agent-browser 未登录；TikTok/X API upload 未实现；所有 disclosure UI 开关需 operator 手动设置并回读。
- **生产依赖**：pilot 未渲染（01-14 gate 决定 FORGE 形态与 embargo）；FORGE/THE 180 overlay、shift grid、Last Touch 服务器均为 BLUEPRINT；声优 12-31 过期；402 余额墙；`/fast` 仅剩 5.8G（100%），报告/小文件之外勿写大资产。
- **素材缺口**：KORVUS/bridge/white-room/second-player/keyart-v3 plates 未产；poster G5 不达标；`/fast` 磁盘紧；`docs/recon-v2/29` 指出 v2 旧问题已修但 v4 新素材仍需逐条跑 metadata/OCR/字体门。
- **风险排序（INFERENCE）**：① “AI slop” 评论判死（C5 gate，靠 pilot 短窗口 + provenance + 故事优先化解）；② 法务/商标；③ 记录过度宣称反噬；④ 平台/上传摩擦；⑤ 吞吐与连续性（180h 需 ≈116 天、≈$166k，一 session ≤1%）；⑥ Ages X–XV 剧透/泄露。

## 11. 给 v4 制作波的行动建议（Actionable recommendations）

1. **锁定 9+6 口径**并在所有 deck/日历统一：Ages I–IX 月度（02-20…10-16）+ Ages X–XV 于 THE 180 首映；如 Main 坚持 15 部月度，须书面改期到 2028 并重排 THE 180。
2. **本周先产 P0 免费素材**：silent 15s、8 条 countdown、social clip pack、reveal pack、press kit v4、`/provenance`、FORGE overlay、Last Touch kit、GWR inquiry packet；全部本地 `$0`，逐条补 sidecar + `media metadata --generated`。
3. **Operator 解锁清单**：title/design-around 法务 memo；AMR 充值以跑 12 张 plates（≈$1.68）与 pilot（$1,700 cap）；YouTube OAuth/Vimeo token/WebBridge 登录；12-31 前锁 VO 音色与参考包。
4. **门禁与节奏**：01-08 throughput probe；01-14 pilot gate；01-21 12:00 ET critic embargo；08-28 GWR 申请；11-12→18 Monolith Cut；11-20→28 THE 180（+ 条件性 11-28 01:01 epilogue）；2028-04-02 fallback。
5. **发布前审查**：每条公开素材过 G1（brand 0 hits）/G3（JBM only + OCR）/claim audit（无 longest/8K/对手负面/AI actors）；disclosure 平台开关由 operator 设置并回读。

## 12. 复现命令与实测输出（MEASURED）

```bash
# 日历与 180h 算术（exit 0）
python3 - <<'EOF'
from datetime import date, datetime, timedelta
import calendar
for m in range(2,11):
    sats=[d for d in range(1,calendar.monthrange(2027,m)[1]+1) if date(2027,m,d).weekday()==5]
    print(date(2027,m,sats[2]).isoformat(), date(2027,m,sats[2]).strftime('%A'))
s=datetime(2027,11,20,12,0); print(s, s+timedelta(hours=180), s+timedelta(hours=181,minutes=1))
print((date(2027,11,20)-date(2027,8,28)).days)  # 84
EOF
# 输出：2027-02-20/03-20/04-17/05-15/06-19/07-17/08-21/09-18/10-16 均为 Saturday；
# 2027-11-28 00:00:00 / 01:01:00；84
# 现有视频探测（exit 0）
ffprobe -v error -show_entries format=duration:stream=width,height,r_frame_rate -of default=nw=1 \
  out/dawn-of-the-planet-of-the-agents/deliverables/youtube/video/dawn-trailer-v3-1080p.mp4
# 1920x1080 30/1, duration=104.200000
ffprobe -v error -show_entries format=duration:stream=width,height,r_frame_rate -of default=nw=1 \
  out/dawn-of-the-planet-of-the-agents/deliverables/tiktok/video/dawn-trailer-v3-1080x1920.mp4
# 1080x1920 30/1, duration=51.000000
# 磁盘：/dev/nvme1n1p2 804G 798G 5.8G 100% /fast；/dev/mapper/root 930G 500G 426G 54% /home
# 包内：396 files，86 个 *.generation.json，manifest 14/14 checks passed（v2）
```
