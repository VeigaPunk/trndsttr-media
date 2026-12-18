# 14 · 排版法则 G3 与卡片/模板系统侦察（DAWN v4 recon）

日期 2026-12-18 · 车道 `ReconTypographyCards` · 只读侦察，零付费调用/零上传，未改 repo/out/work。
证据标签：**MEASURED**（本车道实跑）/ **SOURCE**（文件引用）/ **INFERENCE**（判断/推算）。
工具（均已存在，**未安装/更新任何东西**）：Chromium 155.0.8059.84、tesseract 5.5.3、ImageMagick 7.1.2-34、fontTools 4.67.0、PIL 13.0.0、numpy 2.5.4。
草稿：`/fast/scratch/dawn-v4/tmp/ReconTypographyCards/`（`measure.html`、`g3_audit.py`、`g3_audit.json`）。

## 0. 结论速览（findings first）

- **字体环境正确，但 silent fallback 风险仍在。** 16 个 `/usr/share/fonts/TTF/JetBrainsMonoNLNerdFontMono-*.ttf`（`ttf-jetbrains-mono-nerd 3.5.1-2`，v2.304），advance 全为 `{0,600}`，capHeight 730，无 GSUB/GPOS/kern；8 字重 `measureText("DAWN OF THE PLANET OF THE AGENTS")@100px = 1919.9979`（**MEASURED**）。
- **v3 已产**：6 张 1920×1080 卡片（b/c/d-age1/e-halcyon/f-end/end-slate）+ poster（2000×3000 web、6656×9984 print surrogate）+ 4 平台封面（3840/1920/1080×1920，x=tiktok byte copy）+ 4 OST 封面；12 份 metrics 全标志 true、advance 居中 ≤0.01px，OCR 46/46（**SOURCE** `reports/verification.json`；本车道复跑 6 卡 30/30 行 PASS，最低 ratio 0.947，**MEASURED**）。
- **对 15 Ages × 12 eps = 180 集 / 2,160 cues 的关键缺口（MEASURED/SOURCE）**：
  1. **T0 boot log、T1 cell-tracked title 未交付**：仅存在于已删除的 r16 scratch（`/fast/scratch/dawn-v2/tmp/r16/proto/` 为空）；`BUILD 2030` 未落盘。
  2. **D Age intertitle 只有 Age I 1 张**：progress 为 **12 格**（锁定规范是 **15 格**，`ART_DIRECTION.md` §6.4）；kicker/episode 仅 26px（规范 subline ≥40px@1080p）；缺 Ages II–XV 共 14 张；标题写作 `AGE I — DAWN OF THE TOOL`，与 `AGE I / XV` + `DAWN OF THE TOOL` 规范不一致。
  3. **整类模板缺失**：在片 lower thirds、cue chapter cards（v1 SAGA §2.4：每 cue 开头 `CUE 01 / 12`，2,160 张，Cue 1 可省 → 1,980）、episode 左下片头卡（180 张，00:15 3s）、credits roll / 分页 credits、9:16 专用 end slate、`NEXT: EXX — TITLE` 卡、`YEAR 11 OF THE BROWNOUT` time/place 卡。
  4. **尺寸只有 1920×1080**（poster/封面除外）：无 3840×2160 原生卡、无 9:16 卡片布局；竖版 trailer 的 end slate 是 16:9 letterbox，disclosure 缩到 0.67×（**SOURCE** `reports/critique-input.md:64`；`build_v3.py` `vcrop_filter` 对 `end-slate` cw=0.84 裁切）。
  5. **无 clean plate + type overlay 分层**（v1 SAGA 要求每张标题卡两份），v3 为烘焙 flat PNG。
  6. **180 集标题注册表缺失**：v2 canon 仅锁定 Age I E01 `THE SALT FLAT RELIC`；v1 `180H_SAGA.md` §4 有 180 条但属退役 12×15 架构且用退休名（Caelus/Karr/Nia），不可直接复用；缺 179 集标题。
  7. **end slate 文案缺 URL 与规定披露句**：`ART_DIRECTION.md` §6.3 要求 title lockup + `Contains synthetic (AI-generated) media` + URL；v3 为自定义 `SYNTHETIC MEDIA — ...`，无 URL（**MEASURED** 读 metrics 文本）。
- **G3 门控本身有三处必须修的口径/实现问题（MEASURED）**：
  1. `advance-box` 居中 ≠ 像素墨迹居中。v3 全资产 advance 居中 ≤0.01px，但像素墨迹中心偏移：`card-f PAIRED.` **−8.5px**（0.071em，句号侧距）、`card-b` tagline **−3.0px**（0.068em）、`card-b title#1` **+1.5px**、`end-slate` disclosure **−2.0/−2.5px**；其余 ≤1px。
  2. advance probe 测不出 `▮ U+25AE`/`▯ U+25AF` 与 PUA fallback：Noto Sans Mono 也是 0.6em，`measureText("▮▯")=119.9999`（ratio **1.0**）与 PUA 同样 1.0；必须加 **cmap + 字符白名单**。
  3. `verify_dawn_v2.py` 只做 HTML 静态审计 + OCR 裁切（用 metrics 的 rect），**不检查** metrics 的 `allAdvanceProbe/maxAbsCentreOffsetPx/allInSafe/fontChecks/ocrPass`（grep 0 命中，**MEASURED**），也不重跑 Chromium 或测 cap/ink。
- **cap≥7px@1/8 规范与部分模板规格冲突**：`T1` 44px@1920 → cap@240w = 4.01px；D 规范 72px → 6.57px；end-slate head 40px → 3.65px；card-e 36px → 3.29px（**MEASURED 计算**，cap 比例 0.73em）。需明确该门只作用于 thumbnail 暴露资产（poster/cover/hero card）或提高字号（D 用 80px、end-slate 两行 80px、T0/T1 豁免）。

## 1. 实测证据

### 1.1 字体与 Chromium canvas 探针（MEASURED）

命令：`fontTools` 遍历 16 文件；`chromium --headless=new --dump-dom file:///fast/scratch/dawn-v4/tmp/ReconTypographyCards/measure.html`（exit 0）。

| 项 | 结果 |
|---|---|
| 16 文件 | 8 字重 100–800 + 各自 Italic；`usWeightClass` 100…800；`unitsPerEm=1000`；`cap=730`，`xHeight=550`；`hhea asc/desc=1020/-300`；`GSUB/GPOS/kern` 均无；Regular glyphs 12455 |
| 白名单符号 cmap | `·—–×…─│┌┐└┘█▓▒░■□●○•━▸▌→♭` 全部存在；`U+25AE/U+25AF` 缺失；PUA 10610 码点存在但 canon 禁用 |
| `measureText` title @100px | 8 字重全部 **1919.9979**（=1920±1 ✓）；`M`=59.9999；`1ch`：40ch@50px DOM=1199.984（期望 1200） |
| cap ascent @100px | 权重 100–500 = **73**；600–800 = **74**；fontBoundingBox 102/30 |
| 缺字探针 | `日本` 2 字 = **199.9998**（期望 120，ratio 1.667 → 静默回落）；Emoji = 124.7706（ratio 2.08）；**`▮▯` = 119.9999（ratio 1.0，fallback 同为 0.6em）**；`ﰀﰓ` PUA = 119.9999（ratio 1.0） |
| 允许符号 25 字 | 1499.9985（期望 1500，ratio 1.0） |
| `fc-match -s` | #1 JetBrains…Regular；#2 **Noto Sans Mono**；#3 DejaVu Sans Mono（两级静默 fallback 源） |

### 1.2 现有 v3 资产、字号与 1/8 cap（MEASURED）

| 资产 | 尺寸 | 主行字号/字重 | cap@240w | 问题（相对 §6.3/§6.4） |
|---|---|---|---|---|
| `card-b-v3` | 1920×1080 | title 100px/500（2 行）；tagline 44px/300 | 9.13 / 4.01 | tagline 有尾部 `.` → 像素墨迹 −3.0px |
| `card-c-v3` | 1920×1080 | title 84px/500；ages 40px/400；date 56px/500 | 7.67 / 3.65 / 5.11 | 合规 |
| `card-d-age1` | 1920×1080 | kicker 26px；age-title 64px/300；progress 32px（**12 格**）；episode 26px | 2.37 / **5.84** / 2.92 / 2.37 | 应 15 格；kicker/episode <40px；缺 14 Ages |
| `card-e-halcyon` | 1920×1080 | header 22px/300；log 36px/400 | 2.01 / 3.29 | 62 列点线对齐 ✓；字号低于 40px（终端体可争辩） |
| `card-f-end` | 1920×1080 | PAIRED. 120px/800；player 26px/300 | 10.95 / 2.37 | player <40px；`PAIRED.` 像素墨迹 −8.5px |
| `end-slate-v3` | 1920×1080 | head 40px/500；cast 24px；credits 26px ×8；disc 26/22px；date 24px | 3.65 | head 不在 2 行 lockup；无 URL；无 9:16/4K；多项 <40px |
| `dawn-poster-v3-web` | 2000×3000 | title 112px/500（2 行）；top 29px；tagline 40px；credit 26px；legal 22px | 9.81 | 合规（legal 1.1vw ≥.9vw） |
| `dawn-poster-v3` | 6656×9984 | title 372.74px；legal 73.22px | 9.81 | print-surrogate（G5 D_native 17.58/22.16 <25，禁称 8K） |
| `cover-youtube-v3` | 3840×2160 | title 168.05px/800；subtitle 71.28px；kicker 43.2px | 7.67 / 3.25 / 1.97 | 像素墨迹 subtitle −6.0px（报告归因句号） |
| `cover-vimeo-v3` | 1920×1080 | title 84.02px；subtitle 35.64px；kicker 21.6px | 7.67 | sub/kicker <40px@1080 |
| `cover-tiktok-v3` | 1080×1920 | title 77.76px（2 行 19/19）；sub 36.72；kicker 23.76 | 12.61 | 2 行平衡 ✓；x 为 byte copy |
| `covers-ost` ×4 | 3000×3000 | OST square v3（含 `.trk` 补偿） | — | 15 Age OST volume 封面模板缺 |

- **metrics 聚合**：12 份全部 `allFontFamiliesExact/allCopyExact/allAllowedChars/noPua/noCJK/allAdvanceProbe/noOverflowClip/allInFrame/allInSafe/viewportMatchesRender/ocrPass = true`；`maxAbsCentreOffsetPx` 0–0.01；`viewportMatchesRender` 依赖 p-cards 的 143px 修复（`--dump-dom` 比 `--screenshot` 视口矮 143px）。
- **像素墨迹中心（MEASURED，`g3_audit.py`，阈值 lum>95，缩放回 1080p 像素）**：`card-f paired −8.5`，`card-b tagline −3.0`，`card-b title#1 +1.5`，`end-slate disclosure-1/2 −2.0/−2.5`，`card-c title#1 +1.0`，其余居中行 |Δ|≤1.0。左对齐行（card-e header/log、end-slate credits）不在居中集合。
- **OCR 复跑（MEASURED）**：`card-b 3/3, card-c 4/4, card-d 3/3（■□ 行跳过）, card-e 5/5, card-f 2/2, end-slate 13/13`；总计 30/30，最低 ratio 0.947（card-f / end-slate）。tesseract 5.5.3。
- **模板/O 审计（SOURCE）**：`manifest.json` `text_audit.html_count=17` 全部 JBM-only；但 `verify_dawn_v2.py` 未读 metrics 布尔值；内置 `media compose` 模板 `src/trndsttr_media/templates/covers/{title-band,lower-third}.html:16-17` 硬编码 `"Noto Sans"` 回退栈（禁用）。

## 2. 完整 JBM-only 模板集设计（15 Ages / 180 eps / 2,160 cues）

### 2.1 基座法则（全模板共用）

```css
:root{--void:#030509;--obsidian:#181f28;--bone:#f0ebdf;--crimson:#d61c26;--teal:#27d9c9;
      --moss:#284c2e;--concrete:#75716b;--amber:#dfa54d;--gold:#ebc669;--fog:#b6c7cf;
      --mono:"JetBrainsMonoNL Nerd Font Mono";--k:1} /* --k=2 for 4K, 4 for 8K archive */
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:var(--mono);font-synthesis:none;font-kerning:none;font-variant-ligatures:none;
     font-feature-settings:"liga" 0,"calt" 0;color:var(--bone);background:#030509}
.trk{letter-spacing:var(--ls,0em);padding-left:var(--ls,0em)}
.trk.opt{letter-spacing:var(--ls,0em);padding-left:calc(var(--ls,0em) + .07em)} /* 文末 '.' 光学校正 */
.bal{text-wrap:balance}
```
- 系统字族加载（**禁止 `@font-face`**，CSP `font-src 'none'` 仍可解析 100–800 全字重）；CSP 沿用 `default-src 'none'; img-src file: data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; font-src 'none'`。
- 每个模板用 `W,H` 占位 + `--k=W/1920`（9:16 用 `--k=W/1080` 独立版式，**不做 letterbox**）；安全框 5%：1920×1080 为 `96,54–1824,1026`，4K `192,108–3648,2052`，8K `384,216–7296,4104`；9:16 为 `54,96–1026,1824`。
- 断行：`text-wrap:balance`，片名固定 2 行 `DAWN OF THE PLANET` / `OF THE AGENTS`，Age/集名不断词不加连字符；每屏 ≤2 行主文 + 1 行副文；单屏强调色 ≤10% 面积，crimson 不单独出现。
- 图像内文字一律英文/ASCII + 白名单符号；中文只走外挂字幕/元数据。禁止 PUA（v1 SAGA 的 `󰒲` 图标与 v2 canon 冲突，**丢弃**）。
- 每个模板三件套：`<name>.clean.png`（无字底/框/颗粒）、`<name>.type.png`（RGBA 透明字层）、`<name>.png`（合成）；sidecar `.generation.json` 记模板 sha + 输出 sha，纯本地排版 `synthetic:false`（海报/封面若叠生成底图则 `synthetic:true` 继承背景）。

### 2.2 模板清单（ID · 用途/实例量 · 1080p 规格 · 尺寸）

| ID | 用途 / 实例量 | 文案与 1080p 排版（JBM NL） | 输出尺寸 |
|---|---|---|---|
| **T0** boot log | 开机/预告冷开场；每片 1；≈6s（见风险 R2） | 左上安全框，Light 300 / 24px / lh1.5 / fog α≥.86；52 列点线；`MONOLITH-1  FIRMWARE 0.0.1  //  BUILD 2030` 等 7 行（见 §2.3）；12 cps + `█` blink-blink-pause；硬切 | 1920×1080、3840×2160、1080×1920（32 列重排） |
| **T1** cell-tracked title | 主片名；每片 1 | 纯黑；ExtraLight 200 / 44px@1920 / **88px@3840** / 176px@7680；ls `.6em` + padding-left `.6em`（盒宽 32×1.2+.6=39em=1716px@44px）；9:16 两行 ≤43.8px@1080 | 16:9 + 9:16；clean plate/overlay |
| **T2a** tagline (card-b) | 片名+tagline；1 | title 2 行 Medium 500 / 100px / ls .12em；tagline Light 300 / 44px / ls .26em，1.5px 圆角骨框（只框 tagline）；tagline 尾 `.` 加 `.opt` | 全部 16:9/9:16 |
| **T2b** date (card-c) | 发布日/规则；1 | title 2 行 Medium 84px；15 刻度尺；`IN XV AGES · 180:00:00` 40px/400；date `SAT 12:00 ET · 180:00:00` 56px/500 gold | 全部 |
| **D** Age intertitle | **15 张**（每 Age 1） | `AGE {ROMAN} / XV` Light 300 / **≥40px** / ls .6em fog；`{AGE_TITLE}` Light 300 / **80px**（ls .3em，最长 22 字=1584px<1728）bone；`■`×(index) + `□`×(15−index) Regular 400 / 40px / ls .6em（**15 格**）；可选 `E01 / 12 · {EP_TITLE}` ≥40px | 16:9 + 4K + 9:16（9:16 title ≤48px） |
| **EP** episode card | **180 张**（每集 1，00:15 压 Cue 1 镜头 3s） | 左下；`AGE {ROMAN} · {AGE_TITLE}` Medium 500 / 48px / ls .12em bone；1px 灯带细线（Age ring 色，≤10% 面积）；`E{NN} · {EP_TITLE}` Regular 400 / 40px fog；左 2px/1px 竖线母题 | 16:9 + 4K + 9:16 overlay |
| **E** HALCYON log | HALCYON 指令日志；1 | 62 列（`l+' '+'.'*(62-len(l)-len(r)-2)+' '+r`）；header Light 22px；log 36px/400 lh1.6；仅 `WAR` Bold 700 crimson（同帧 crimson pill 伴生） | 16:9 + 4K |
| **F** PAIRED. | 终章卡；1 | CSS 点 `● ● ○`；ExtraBold 800 / 120px / ls .12em / white + 2px 圆角 48px 白环；`PLAYER TWO: ACCEPTED` Light **≥40px** / ls .5em；`PAIRED.` 用 `.opt` | 16:9 + 4K + 9:16 |
| **L** lower third | 角色/地点/时间条；按需（pilot 约 30–100） | 左对齐安全框；`{NAME}` SemiBold 600 / 48–52px / ls .06em；`{ROLE}` Regular 400 / 40px fog；1px bone rule 或 2px 灯带竖线；2–4s；不得含披露 | 16:9 + 4K + 9:16 overlay |
| **CH** chapter/cue card | 每 cue 1（Cue 1 可省）→ **1,980–2,160 张** | 压画面 00:00–00:03 淡入淡出；`CUE {NN} / 12` Medium 500 / 40px / ls .12em + 极小灯带色点；可选 `ACT I/II/III`；Cue 1 省略 | 16:9 + 4K + 9:16 overlay |
| **TP** time/place | `YEAR 11 OF THE BROWNOUT`、`REDWOOD HALL`、`MUIR RIDGE COMPUTE CAMPUS`、`COOLING BASIN 3`；按需 | 居中或左下；Light/Regular 40–72px；1–2 行；ls .2em；不出现地名/地标 | 16:9 + 4K + 9:16 |
| **NEXT** 尾钩卡 | 每集/每 Age 1（180+15） | `NEXT: E{nn} — {EP_TITLE}` 或 `NEXT: AGE {ROMAN} — {AGE_TITLE}`；Regular 40px；接片尾 | 16:9 + 4K + 9:16 |
| **S16/S9** end slate | 每集/每 Age/系列；16:9 与 9:16 独立版式 | 两行 title lockup `DAWN OF THE PLANET`/`OF THE AGENTS` Medium 80px ls .12em（cap@240=7.3 ✓）；`Contains synthetic (AI-generated) media` + URL；legal `MONOLITH-1 IS AN ORIGINAL DESIGN, NOT AFFILIATED WITH ANY HARDWARE MAKER.`；cast/date；分页避免挤爆 1080 | 1920×1080、3840×2160、1080×1920、2160×3840 |
| **CR** credits roll | 每集片尾（≤20 行/页）+ 每 Age 15 张 + 系列 1 | 单色等宽 gutter；Regular 32–40px；每页 ≤8 行；含真实合成制作披露（ElevenLabs/Kling/Seedance 等）与 SIL OFL 字体行 | 16:9 + 9:16 + 4K |
| **POSTER** | 1 web + 1 print | 现有 v3 模板量纲（vw 驱动）；title 2 行 Medium 5.6vw；legal ≥.9vw；**不宣称 8K** | 2000×3000；6656×9984 print-surrogate |
| **COV** | 平台封面 + **15 张 per-Age 12h 上传封面**（+可选 180 eps 缩略图） | 现有 `dawn-monolith-cover-v3.html` / `-9x16-v3.html`（参数 `{{TITLE}}/{{SUBTITLE}}/{{KICKER}}/{{CARD}}/{{METRICS}}`，保留 `meta media-compose`）；per-Age kicker 用 `AGE {ROMAN} / XV`；kicker 9:16 2.2vmin；sub 9:16 .034W | youtube 3840×2160、vimeo 1920×1080、tiktok/x 1080×1920 |
| **OST** | 15 Age OST volume（3000×3000） | 现有 `dawn-ost-square-v3*.html` 扩展为 15 卷；title ExtraBold；subtitle .3em+padding-left；保留 `media release` 兼容 | 3000×3000 ×15 |

### 2.3 数据与实例量（SOURCE：`180H_SAGA_V2_ADDENDUM.md` §2 + `STORY_BIBLE.md`）

- **15 Ages**：I Dawn of the Tool · II Cradle of the Colony · III The Human Remnant · IV Korvus's Hand · V The Trigger War · VI The Bridge · VII The Silence of HALCYON · VIII The Red Gate · IX The Touchgate · X The Room · XI The Second Player · XII The Council of Species · XIII The Ruined Earth · XIV The New Dawn · XV The Infinite Loop。
- Ring/Age 进度色（只取 ring 当前态）：I BLINK→TEAL · II TEAL · III AMBER(→1px crimson) · IV CRIMSON · V CRIMSON · VI CRIMSON · VII CRIMSON→dark · VIII GOLD→WHITE · IX cycling→WHITE · X WHITE · XI WHITE · XII GOLD→WHITE · XIII EMBER→AMBER · XIV GOLD · XV EMBER。
- **T0 文案（ART_DIRECTION §6.4 定稿，`BUILD 2030`）**：
  `MONOLITH-1  FIRMWARE 0.0.1  //  BUILD 2030` / `POST ... OK` / `HAPTIC CORE ... OK` / `LIGHT RING ... #F0EBDF` / `STICK WELLS L/R ... CENTRED` / `PAIRING ... NO PLAYER FOUND` / `> RUN DAWN█`（每行 52 列，点线填充）。
- **数据文件建议**：`ages.json`（15 条：roman/title/ring/index）；`episodes.json`（180 条：age/ep/title/acts/cues[12]；当前仅 I-E01 锁标题，其余 179 待 v2 编剧注册）；`lower_thirds.json`（canon cast 16 + 地点/日期）；`credits.json`（真实制作披露/URL/legal/模型清单）。
- **尺寸矩阵**：16:9 `1920×1080`（主交付）→ `3840×2160`（4K，k=2，T1 88px）→ `7680×4320`（8K 存档仅当整片真 8K 且 G5 通过；**G8：禁称 native 4K/8K/70mm/IMAX，AMR 视频上限 1080p**）；9:16 `1080×1920` / `2160×3840`；poster/OST 如上。渲染用 `--window-size=W,H --force-device-scale-factor=1` 原生排版，不用 CSS `transform:scale`。

## 3. G3 测量脚本设计（`g3_measure.py`，本地零成本，可作 v4 硬门）

### 3.1 门控定义（对每张 HTML→PNG/JPG 与每个模板）

| 检查 | 方法 | 阈值 | v3 现状（MEASURED） |
|---|---|---|---|
| **A. canvas 基线** | 无 `@font-face` 空白页，`await document.fonts.ready`；8 字重 `measureText("DAWN OF THE PLANET OF THE AGENTS")` @100px | `|w−1920|≤1` 全部字重；每行 `|measureText(line)−len×0.6×fs| ≤ max(0.5px, 2e-4×期望)` | 1919.9979 ✓；逐行 probe 全部 true |
| **B. 字体解析** | `getComputedStyle(el).fontFamily` 精确等于 `"JetBrainsMonoNL Nerd Font Mono"`（单栈、无逗号、无 var 解析失败）；`document.fonts.check(wt+' 40px …')` | 全 true；记录 `fontSynthesis:"none"`、`fontKerning:"none"` | 12/12 metrics true ✓ |
| **C. 字符白名单+cmap** | 文本 ⊆ ASCII `0x20–0x7E` ∪ `· — – × … ─ │ ┌ ┐ └ ┘ █ ▓ ▒ ░ ■ □ ● ○ • ━ ▸ ▌ → ♭` ∪ `\n`；fontTools cmap（按用到的字重 TTF）覆盖每个码点；拒绝 CJK/PUA/emoji | 0 违规；0 缺字 | 12/12 0 违规 ✓；**注意 `▮▯`/PUA 会通过 advance probe** |
| **D. 居中（两层）** | D1 advance-box：`((l + (r−ls))/2) − W/2`（减尾部字距，DOM per-char Range）；D2 像素墨迹：渲染图 rect 内 mask（`max(R,G,B)>95`，crimson 用 red 通道），`((xmin+xmax)/2) − W/2` 换算回 1080p | D1 `|Δ|≤1px`；D2 非句末 `.` `≤max(1px,0.02em)`，句末 `.` 用 `.opt` 校正后 `≤1px`（未校正允许 `≤0.08em`） | D1 ≤0.01 ✓；D2 见 §1.2（`PAIRED.` −8.5px、tagline −3.0px） |
| **E. cap 高 + 副线字号** | canvas `measureText("H")` 的 `actualBoundingBoxAscent`（或 TTF `sCapHeight/1000`）；`cap240 = capEm×fs×240/viewportW`；subline 按 1080p 等价 | 标 `data-cap-gate` 的主行 `cap240≥7px`（1920→fs≥77px，3840→≥153px，9:16→≥44px）；`ART_DIRECTION §6.3` subline ≥40px@1080（4K ≥80px） | 主行：b/c/f/poster/covers ✓；D 5.84 ✗、end-slate 3.65 ✗；sub40 见 §1.2 |
| **F. OCR** | 每 `items[]` 行裁 DOM rect（pad 16、缩放到 ~192px 高）；`psm 7→6` × `gray/red` × 阈值 `{30,40,50,65}`；符号-only 行跳过；`SequenceMatcher` 归一（`×→X`、去点线） | ratio≥0.88 ∧ worst_word≥0.6 ∧ digits 全等；每词行必过 | 6 卡 30/30 PASS；全包 46/46（SOURCE） |
| **G. 布局/溢出/视口** | `scrollWidth==clientWidth`、每行 `inFrame && inSafe`、`innerWidth×innerHeight==W×H`（`--dump-dom` 视口修正，记录 `metricsWindowExtraPx`） | 全 true | 12/12 true（`metricsWindowExtraPx=143`） |
| **H. 模板静态门** | family 单栈、无 `@font-face`、无 Noto/回退栈/generic、CSP、`trk` 补偿、无 `template=title-band`/`lower-third` 内置模板字串、无 CJK/PUA/banned | 0 违规 | 17/17 HTML PASS（SOURCE） |

### 3.2 脚本结构（已在本 lane 验证核心路径，原型见 `tmp/ReconTypographyCards/g3_audit.py`）

```python
# g3_measure.py (Python 3 + Chromium + tesseract; 无网络)
# render: 读 templates/<id>.html + data/*.json -> 替换占位 -> Chromium --screenshot + --dump-dom(增窗直到 vp==W,H)
# measure(html, png, metrics_json, roles):
#  1) static_audit_html(html)                       # family/CSP/@font-face/allowlist/Noto 字符串
#  2) run Chromium: document.fonts.ready; canvas.measureText 基线(100..800);
#     per-element computed style; per-line Range rects; measureText(line) probe;
#     写 body[data-metrics] (items/elements/fontChecks/viewportMatchesRender)
#  3) whitelist_and_cmap(texts, used_weights)        # regex + TTFont cmap; 拒 CJK/PUA/emoji
#  4) centring(metrics, png)                         # D1 DOM advance; D2 PIL/numpy pixel ink bbox
#  5) cap_height(metrics, weights)                   # canvas actualBoundingBoxAscent("H") -> capEm 0.73/0.74
#  6) ocr(png, metrics.items, tesseract=5.5.3)       # psm 7->6, gray/red, thr 30..65; skip symbol-only
#  7) layout_gates(metrics)                          # overflow/inSafe/vp match
#  -> <asset>.g3.json {ok, checks[], measured{...}}; 任一 FAIL 退出码 1
# 可选 --all: 扫 work/.../cards, covers, poster, ost + manifest templates; 输出总表
```
- 核心探针 JS（浏览器内，沿用 v3 metrics 结构并加 `capEm`、`inkRect`、`opticalApplied`）：
  `cv.font = wt+' 100px "'+FAM+'"'; const w = cv.measureText('DAWN OF THE PLANET OF THE AGENTS').width;` 逐字重断言 1920±1；逐元素 `measureText(line)` 断言 `n*0.6*fs`；逐行 Range 字符框求 `l,r`，按 D1 公式求 `advCentreOffsetPx`；`data-c` 元素必须有 `.trk` 且 `paddingLeft==letterSpacing`（尾 `.` 加 `--opt` 时记 `opticalApplied:true`；默认 0.07em，由 D2 实测回填）。
- OCR 裁切规则保持 r30 方法（pad 16、psm 7 首过、psm 6 兜底、red 通道抬 `WAR`），并通过 `metrics.items[].rect`（caps ink band `y=lineTop+0.25em, h=0.89em`）与图像 `width/viewport.w` 缩放对齐。**每次渲染含 4K/9:16 最终 JPG/PNG 都要跑 OCR**，不只跑 1080p。
- 集成：把 `g3_measure.py` 作为 v4 `verify_dawn_v*.py` 的硬门（调用其 JSON，并顺带补上 v3 verifier 缺失的 metrics 布尔值校验），模板渲染流水线输出 `<asset>.g3.json` 与 `.metrics.json`。

### 3.3 必须保留的坑与修正

1. **`--dump-dom` 视口矮 143px**（1920×1080 下 DOM 为 1920×937）：dump 前循环增大 window-size 直到 `innerWidth×innerHeight==W×H`，并写 `viewportMatchesRender:true`、`metricsWindowExtraPx`。
2. **advance probe 不足以防 fallback**：`▮▯`/PUA 在 Noto Sans Mono 下也是 0.6em（MEASURED ratio 1.0）；必须 cmap+regex 白名单；`日本` 虽然 ratio 1.667 可被抓，但不要依赖它。
3. **像素墨迹 vs advance 居中**：现行三张卡片/封面报告混用两口径；v4 明确 D1 硬门 + D2 `.opt` 校正（`PAIRED.` 8.5px/120px=0.071em、tagline 3.0px/44px=0.068em、26px disclosure −2.0px=0.077em、22px disclosure −2.5px=0.114em → 大字号默认 +0.07em，小字号按 `g3_measure.py` 实测回填 `--opt`）。
4. **1/8 cap 规则的适用范围**：T1（44px→4.01px）与 D 72px（6.57px）必然与“全模板 ≥7px”冲突；v4 把该门限定为 `data-cap-gate="hero"`（poster/cover/缩略图/hero 卡），D 提到 80px、end slate 两行 80px，T0/T1/E 标 `in-film` 不适用。
5. **CSP 与字族**：保持系统字族，不加 `@font-face`（`font-src 'none'` 会阻断）；不要使用 `media compose` 内置 `title-band`/`lower-third`（Noto）。
6. **v3 现有 metrics 的 inline `ALLOWED` 正则过窄**（只含 ASCII+`·—–×…─■□`），比 canon 白名单少 `│┌┐└┘█▓▒░●○•━▸▌→♭`；v4 统一为 canon 全集并加 cmap 检查。

## 4. 缺口与风险（汇总）

- **R1 180 集文案未注册**：仅 I-E01 锁标题；v1 旧表（180 条，12 Ages×15 eps，退休名）不能直接生成；无 179 集标题与 2,160 cue 文案 → 模板可先参数化，EP/NEXT/CH 批量渲染须等 v2 标题注册表。
- **R2 T0 时长算术冲突**：7 行 52 列约 **308–313 字符**，12 cps 需 **≈25.7–26.1s**，与 `≈6s` 矛盾（MEASURED 字符数 / INFERENCE）；需定：按行快显/滚出、提速、或延长到 ~26s（建议保留 6s 硬切：逐行 reveal + 光标，打字只打在最后 `> RUN DAWN█` 一行）。
- **R3 古老原型不可恢复**：r16 的 T0/T1 原型在已清空的 scratch；T1 规格完全明确可重写，T0 需按 §2.3 文案重做并录 `BUILD 2030`。
- **R4 免责声明位置冲突**：v1 SAGA §2.4 要每集片尾行 `SYNTHETIC MEDIA · GENERATED WITH AI · 2026`；v2 `ART_DIRECTION.md` §6.3 / critique 要披露**只在 end slate，不进任何正片卡/人脸**。统一解释：披露仅在片尾 credits/end slate，不在 EP/CH/L/TP 卡；end slate 用规定句 `Contains synthetic (AI-generated) media` + URL，并保留 v3 的法律第二行。
- **R5 9:16 end slate / 竖版可读性**：需专用 9:16 布局，不能 letterbox；当前 disclosure 0.67×。
- **R6 8K/4K 宣称**：本地文字卡可原生 4K/8K 渲染，但视频上限 1080p 且 poster G5 未过 25；不营销 8K；8K 仅内部存档/必要时 7680×4320 字卡母版。
- **R7 尺寸/合规细节**：Vimeo cover subtitle 35.64px、9:16 kicker 23.76px 低于 40px@1080；card-e header/log 22/36px 低于 40px；end-slate head 40px 不在两行 lockup；以上需在 v4 模板中修订或书面豁免。
- **R8 资产量**：2,160 cue 卡 + 180 集卡 + 180 片尾 + 15 Age 卡 + 15 Age 封面/OST；必须 JSON 驱动批量生成 + 并行渲染，不能手写 HTML 实例。

## 5. v4 行动建议（按优先级）

- **P0（阻塞 G3/canon）**：(1) 建 `work/dawn/v4/typography/{templates,data,out}`，按 §2.2 落 16 类参数化模板 + `base.css`；统一 `.trk`/`.opt`/CSP/系统字族；禁止 Noto/内置模板。(2) 写 `g3_measure.py` 并按 §3.1 的门控接进 v4 verifier；修 `verify_dawn_v2.py` 不校验 metrics 布尔值的缺口。(3) 先修现有卡缺陷：D 15 格 + 80px title + 40px kicker/ep，F player 40px + `.opt`，end-slate 两行 80px lockup + 规定披露句/URL + 9:16 独立版 + 4K。(4) 写 `ages.json`（15 条）与 `episodes.json` 壳（先锁 I-E01，标注 179 待注册）。
- **P1（180 集架构完整）**：EP/CH/TP/NEXT/L 模板 + clean/overlay 产出；180 集标题注册（从 v2 编剧 Fountain 脚本/STORY_BIBLE 抽，禁用 v1 退休名）；15 张 D 卡 + 15 张 Age 封面/OST + 15 张 Age end slate；4K 原生渲染（3840×2160）供 4K 交付，9:16 专用渲染。
- **P2（质量/资产）**：OCR 对所有最终 1080p/4K/9:16 成品重跑；生成 `<asset>.g3.json` 归档；cover Vimeo subtitle/kicker 补到 ≥40px@1080（或记录豁免）；T0 重写并校 6s 节奏；保留 `media-compose` meta 的封面/OST 模板以兼容 `media release`；poster 维持 web 2000×3000 + print-surrogate 标签，不宣称 8K。

## 6. 复核命令（本车道已跑，exit 0）

```bash
# 1) 字体度量（16 文件、advance {0,600}、cap 730、无 GSUB/GPOS/kern）
python3 -c "from fontTools.ttLib import TTFont;import glob;print([(f.split('/')[-1],sorted({a for a,_ in TTFont(f)['hmtx'].metrics.values()})) for f in glob.glob('/usr/share/fonts/TTF/JetBrainsMonoNLNerdFontMono-*.ttf')])"
# 2) canvas 探针（title@100px=1919.9979 全部 8 字重；日本=200；▮▯=120 ratio 1.0）
chromium --headless=new --no-sandbox --disable-gpu --hide-scrollbars --force-device-scale-factor=1 --window-size=1920,1080 --virtual-time-budget=3000 --dump-dom file:///fast/scratch/dawn-v4/tmp/ReconTypographyCards/measure.html
# 3) 现有 12 份 metrics + 像素墨迹中心 + 白名单/cmap 审计
cd /fast/scratch/dawn-v4/tmp/ReconTypographyCards && python3 g3_audit.py
# 4) 现有 6 卡 OCR（30/30 PASS，最低 ratio 0.947）
# 见 §1.2 复跑记录；全包 46/46 见 out/dawn-of-the-planet-of-the-agents/reports/verification.json
# 5) 当前验证脚本未检 metrics 布尔值（0 命中）
grep -nE 'allAdvanceProbe|maxAbsCentreOffsetPx|allowedChars|fontChecks|inSafe' /home/vgpnk/Projects/ytchan/out/dawn-of-the-planet-of-the-agents/reports/verify_dawn_v2.py
```
