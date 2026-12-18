# Wave 1 / Lane 21 — Fonts & Typography Recon
**Production:** 《DAWN OF THE PLANET OF THE AGENTS》 (2001: A Space Odyssey × Dawn of the Planet of the Apes)
**Repo:** `/home/vgpnk/Projects/ytchan` (trndsttr-media; CLI `.venv/bin/media`)
**Date:** 2026-12-17 · **Mode:** read-only recon (no paid calls, no repo edits)
**设定更新（已纳入）：** 片中的 MONOLITH = 黑曜石质感的黑色整体式游戏手柄（对称握把、中央触摸板周围发光灯带、自适应扳机；**不出现 Sony / PlayStation / DualSense 商标文字或 logo**）。本报告第 6 节把该视觉母题落实到三套字排系统里。

**证据等级约定：**
- `MEASURED` = 本机实跑命令/截图/像素测量，附命令或文件与退出码。
- `SOURCE` = 仓库或系统文件行号/URL。
- `INFERENCE` = 基于实测的推断，标注不确定性。

---

## 1. 宿主字体盘点（fc-list / 目录）

### 1.1 总量与目录（MEASURED）
命令：`fc-list | wc -l` → **1044** 条 fontconfig 条目；各目录文件数：
| 路径 | 文件数 | 说明 |
|---|---:|---|
| `/usr/share/fonts/TTF` | 246 | 仅 IBM Plex 全家族 + DejaVu 全家族 + JetBrainsMono Nerd Font 6 变体（每变体 16 文件）；无其他拉丁字体 |
| `/usr/share/fonts/noto` | 622 | Noto 国际脚本；Latin 仅 `NotoSans-*.ttf` / `NotoSerif-*.ttf` 各 6 个字重 |
| `/usr/share/fonts/noto-cjk` | 14 | `NotoSansCJK-*.ttc`、`NotoSerifCJK-*.ttc`（各 7 重） |
| `/usr/share/fonts/gsfonts` | 35 | URW Base35 OTF：URW Gothic / Nimbus Sans / Nimbus Sans Narrow / Nimbus Roman / Nimbus Mono PS / C059 / P052 / URW Bookman / Z003 / D050000L |
| `/usr/share/fonts/liberation` | 12 | Liberation Sans / Serif / Mono（各 4 款） |
| `/usr/share/fonts/ttf-ia-writer` | 16 | iA Writer Mono S / Duo S / Quattro S / Duospace（各 4 款） |
| `/usr/share/fonts/Adwaita` | 6 | Adwaita Sans / Adwaita Mono（单文件多命名实例 Thin–Black / Italic） |
| `/usr/share/fonts/WOFF2` | 4 | 仅 Font Awesome 7 Free/Solid/Brands/v4（图标字体，不可用于正文排版） |
| `/usr/share/fonts/encodings` | 35 | 编码表，非字体 |
| `~/.local/share/fonts` | 2 | `Cinzel.ttf`（3 个实例：Regular 400 / Bold 700 / Black 900，非 variable）、`omarchy.ttf`（状态栏图标字体，charset 仅私用区+é，不可用于标题） |

### 1.2 可用于本片的分类清单（MEASURED `fc-list` / 精确路径）
| 类别 | 家族（字重） | 精确文件 |
|---|---|---|
| **几何/wider grotesk** | **URW Gothic**（唯一真几何无衬线，ITC Avant Garde 克隆；Book 400 / Demi 600，Oblique） | `/usr/share/fonts/gsfonts/URWGothic-Book.otf`、`URWGothic-Demi.otf`、`URWGothic-BookOblique.otf`、`URWGothic-DemiOblique.otf` |
| **display 衬线 / 碑铭** | **Cinzel**（Trajan 风格全大写碑铭衬线，400/700/900） | `/home/vgpnk/.local/share/fonts/Cinzel.ttf`（**用户本地目录，非系统级**） |
| **Didone/高对比衬线** | **无真正 Didone（Bodoni/Didot）**。最接近：C059（Century Schoolbook 克隆，400/700/Italic/BdIta）、Noto Serif（Thin–Black，无 SemiBold/ExtraBold）、IBM Plex Serif（Thin–Bold）、P052（Palatino 克隆）、Liberation Serif、Nimbus Roman、DejaVu Serif | `/usr/share/fonts/gsfonts/C059-*.otf`、`/usr/share/fonts/noto/NotoSerif-{Thin,Light,Regular,Medium,Bold,Black}.ttf`、`/usr/share/fonts/TTF/IBMPlexSerif-*.ttf`、`/usr/share/fonts/gsfonts/P052-*.otf`、`/usr/share/fonts/liberation/LiberationSerif-*.ttf`、`/usr/share/fonts/gsfonts/NimbusRoman-*.otf` |
| **clean neo-grotesk** | Nimbus Sans（Helvetica 克隆，Regular/Bold/Italic/BoldItalic）、Liberation Sans（Arial 克隆，Regular/Bold）、IBM Plex Sans（Thin–Bold，8 重）、DejaVu Sans | `/usr/share/fonts/gsfonts/NimbusSans-*.otf`、`/usr/share/fonts/liberation/LiberationSans-*.ttf`、`/usr/share/fonts/TTF/IBMPlexSans-*.ttf`、`/usr/share/fonts/TTF/DejaVuSans*.ttf` |
| **condensed** | IBM Plex Sans Condensed（Thin–Bold）、Nimbus Sans Narrow（Regular/Bold/Oblique/BoldOblique）、DejaVu Sans Condensed | `/usr/share/fonts/TTF/IBMPlexSansCondensed-{Thin,ExtraLight,Light,Regular,Medium,SemiBold,Bold}.ttf`、`/usr/share/fonts/gsfonts/NimbusSansNarrow-*.otf`、`/usr/share/fonts/TTF/DejaVuSansCondensed*.ttf` |
| **monospace** | IBM Plex Mono（Thin–Bold）、iA Writer Mono S / Duo S / Quattro S / Duospace、JetBrainsMono Nerd Font（含 NF/NFM/NFP 及 NL 变体）、Adwaita Mono、Nimbus Mono PS、Liberation Mono、DejaVu Sans Mono、Noto Sans Mono | `/usr/share/fonts/TTF/IBMPlexMono-*.ttf`、`/usr/share/fonts/ttf-ia-writer/iAWriter{MonoS,DuoS,QuattroS,Duospace}-*.ttf`、`/usr/share/fonts/TTF/JetBrainsMonoNerdFont-*.ttf`、`/usr/share/fonts/Adwaita/AdwaitaMono-*.ttf`、`/usr/share/fonts/gsfonts/NimbusMonoPS-*.otf`、`/usr/share/fonts/liberation/LiberationMono-*.ttf` |
| **CJK fallback** | **Noto Sans CJK SC / Noto Serif CJK SC**（.ttc 内多地区，含 Thin–Black；无 WenQuanYi；IBM Plex Sans JP/KR/TC 无 SC） | `/usr/share/fonts/noto-cjk/NotoSansCJK-{Thin,Light,DemiLight,Regular,Medium,Bold,Black}.ttc`、`/usr/share/fonts/noto-cjk/NotoSerifCJK-{ExtraLight,Light,Regular,Medium,SemiBold,Bold,Black}.ttc` |

### 1.3 关键坑位（MEASURED / SOURCE）
- **fontconfig 本地别名**：`~/.config/fontconfig/fonts.conf` 把通用族 `sans-serif → Liberation Sans`、`serif → Liberation Serif`、`monospace → JetBrainsMono Nerd Font`（`fc-match` 实测确认）。这些别名族**没有 CJK 字形**，字体栈必须显式列出 `"Noto Sans CJK SC"` / `"Noto Serif CJK SC"`，不能只写 generic。
- **Noto Sans / Noto Serif 无 SemiBold(600)/ExtraBold(800)**：仅 Thin/Light/Regular/Medium/Bold/Black。`fc-match "Noto Sans:weight=800"` → `NotoSans-Black.ttf`；Chromium 实测 800 与 900 宽度完全相同（19.228em / 19.228em）。仓库模板写 `font-weight:800` 实际渲染是 **Noto Sans Black**。
- **Cinzel 是用户级字体**：`/home/vgpnk/.local/share/fonts/Cinzel.ttf`，只对用户 `vgpnk` 的 fontconfig 可见。若 compose 在不同用户/容器/root 下运行会静默回退（INFERENCE，需生产前移到 `/usr/share/fonts/TTF/` 或随模板资产固化）。当前会话 Chromium 以 vgpnk 运行，实测加载正常。

---

## 2. compose.py 的 CSP / 字体 / 模板规则

### 2.1 源码事实（SOURCE）
- `src/trndsttr_media/compose.py:36-37`：`TEMPLATE_DIR = .../templates/covers`，`DEFAULT_TEMPLATE = "title-band"`；内置模板仅 `title-band.html`、`lower-third.html`（`available_templates()` 实测返回 `['lower-third', 'title-band']`）。
- `compose.py:39-42`：固定 CSP：
  `default-src 'none'; img-src data:; style-src 'unsafe-inline'; font-src 'none'; script-src 'none'; connect-src 'none'; base-uri 'none'; form-action 'none'`
- `compose.py:122`：`text_units()` 宽度估算：CJK/全角 = 1.0em、空格 = 0.3em、其他字符 = **0.6em**（与字体无关）。
- `compose.py:221-241`：`fit_title()` 用 `title_size*min(w,h)` 初始字号、`title_width*width / size` 作为每行 capacity（单位 em），贪心换行，最多 `max_lines` 行，超行则字号每次 ×0.92 递减直到 `min_title_size*min(w,h)`，仍超行则报 `title too long for template`。
- `compose.py:243-263`：`render_html()` 替换占位符 `{{WIDTH}} {{HEIGHT}} {{BACKGROUND}} {{TITLE_PX}} {{SUBTITLE_PX}} {{TITLE_LINES}} {{SUBTITLE}} {{SUBTITLE_DISPLAY}} {{CSP}}`；**模板里出现未知 `{{...}}` 会报错**；`subtitle_px = round(subtitle_size*min(w,h))`。
- `compose.py:300-444`：`compose_cover()` 用固定 Chromium 参数（`--headless=new --hide-scrollbars --force-device-scale-factor=1 --window-size=W,H --host-resolver-rules="MAP * ~NOTFOUND" --proxy-server=127.0.0.1:9 ... --virtual-time-budget=5000 --screenshot=...`），背景图 base64 data URI 内嵌，截图后 FFmpeg 归一化，并校验尺寸与 `generated_cover` 平台规则；不覆盖已有文件。
- `cli.py:85-102`：`media compose cover --background PATH --title TEXT [--subtitle TEXT] [--template NAME|PATH] --platform ID --out PATH [--chromium] [--json]`；`--template` 接受 `.html` 路径（`compose.py:71-77` 校验后缀 `.html` 且存在）。模板必须含 `<meta name="media-compose" content='JSON'>`（`compose.py:91-113`），JSON 必须含正数 `title_width/title_size/min_title_size/subtitle_size` 与正整数 `max_lines`。
- 内置模板硬编码字体：`title-band.html` / `lower-third.html` 的 `.title,.subtitle { font-family:"Noto Sans","Noto Sans CJK SC","Noto Sans CJK JP","Source Han Sans SC","WenQuanYi Micro Hei","PingFang SC","Hiragino Sans","Microsoft YaHei","DejaVu Sans","Liberation Sans",sans-serif }`；`.title { font-weight:800; letter-spacing:-.01em; line-height:1.12; text-shadow:... }`。**用内置模板无法换字体**，必须自建 `.html` 模板并传 `--template PATH`。

### 2.2 CSP 与系统字体的实测行为（MEASURED）
1. **系统字体在 `font-src 'none'` 下照常渲染**（这是关键结论，与 docs 中"no fonts"措辞不矛盾但需精确理解；`README.md:202` 亦写 "no web fonts … title uses whatever matching system fonts the host has"）：
   - 测试 `/fast/scratch/dawn/tmp/fonttest.html`（含与 compose 相同的 CSP meta；Chromium 155.0.8059.84；exit 0；输出 `fonttest.png` 1400×900）。
   - 64px 文本 `"DAWN OF THE PLANET"` 各行实测墨迹宽度（PIL 逐行测）：
     Cinzel 900 = **774px**；URW Gothic Demi = **650**；Nimbus Sans Narrow Bold = **588**；IBM Plex Sans Condensed Bold = **615**；Noto Sans Black = **712**；IBM Plex Mono Medium = **685**；混合 CJK `"DAWN 黎明 中文测试"`(Noto Serif CJK SC Bold) = **623**；缺失字体 fallback = **691**。各字体明显按字形渲染，未回退。
   - Canvas 实测（`measure.html`，exit 0）：Noto Sans 800 = 19.228em、Cinzel 900 = 21.047em、URW Gothic 600 = 17.731em、IBM Plex Sans Condensed 700 = 16.740em、Nimbus Sans Narrow 700 = 16.100em、IBM Plex Mono 500 = 19.200em、Noto Serif CJK SC 700 = 20.504em、Noto Sans CJK SC 900 = 19.315em（全标题 32 字符）。
2. **`font-src 'none'` 确实阻断 `@font-face` 内嵌 data: 字体**：
   - `cspfont_withcsp.html`（同 CSP，`@font-face` src `data:font/ttf;base64,Cinzel.ttf`；exit 0）：行 A 宽 **722px**（= Liberation Sans 11.28em×64px 的 fallback），行 B 缺失字体 fallback = **689px**。
   - `cspfont_nocsp.html`（去掉 CSP；exit 0）：行 A 宽 **772px**（= Cinzel 900 12.11em×64px ✓）。
   - 结论：**不能在模板里内嵌 base64 字体**；字体必须由 fontconfig 系统级/用户级安装。不要删模板里的 `<meta http-equiv="Content-Security-Policy" content="{{CSP}}">`（保留安全边界；系统字体无需改 CSP）。
3. **模板制作注意（MEASURED 踩坑）**：若用 Python `str.format()` 生成自定义模板，`{{CSP}}`/`{{WIDTH}}` 会被 `.format` 吃成 `{CSP}`，随后 `render_html()` 不会替换（正则 `\{\{[^{}]*\}\}`），页面得到无效 CSP/尺寸/背景且不报错。自定义模板必须原样保留双花括号占位符（用 `.replace()` 注入自身参数），或直接手写 HTML 文件。正确模板渲染后实测断言含 `font-src 'none'` 且无 `{{` 残留（`final_render2.py` 全部通过）。
4. **模板额外文案**：CLI 只传 `--title` / `--subtitle`；credits 行（如 "A FILM BY THE AGENTS · OBSIDIAN MONOLITH"）需写死在自定义模板里或并入 `subtitle`。

---

## 3. 标题适配计算与实测（16:9 与 2:3）

### 3.1 `fit_title()` 默认模板实测（MEASURED，`.venv/bin/python` 调用 compose API，exit 0）
标题 `"DAWN OF THE PLANET OF THE AGENTS"`（32 字符，估算 `text_units = 17.4em`）：
| 模板 | 尺寸 | title_px | 换行（估算器） | subtitle_px |
|---|---|---:|---|---:|
| title-band | 1920×1080 | 119 | `DAWN OF THE PLANET OF THE` / `AGENTS` | 49 |
| lower-third | 1920×1080 | 92 | 同上 | 43 |
| title-band | 3840×2160 | 238 | 同上 | 97 |
| title-band | 1200×1800 (2:3) | 132 | `DAWN OF THE` / `PLANET OF THE` / `AGENTS` | 54 |
| title-band | 1080×1620 (2:3) | 119 | 同上 | 49 |
| title-band | 2000×3000 (2:3) | 220 | 同上 | 90 |
（`lower-third` 2:3 分别为 102/92/170px，同样 3 行。）

### 3.2 估算器 vs 真实字宽（MEASURED，Canvas 100px 实测，单位 em）
全标题真实宽度：Noto Sans 800/900 = **19.23**（估算 17.4 低估 10.5%）；Cinzel 900 = **21.05**（+21%）；Cinzel 700 = 20.36；URW Gothic 600 = **17.73**（最接近估算）；Nimbus Sans 700 = 19.57；Nimbus Sans Narrow 700 = **16.10**；IBM Plex Sans 700 = 18.56；IBM Plex Sans Condensed 700 = **16.74**；IBM Plex Serif 700 = 20.14；Noto Serif 900 = 20.90；C059 700 = 22.03；P052 700 = 20.29；Liberation Sans 700 = 19.67；Liberation Serif 700 = 19.73；IBM Plex Mono 500 = 19.20；iA Writer Quattro S 700 = 18.60；Noto Serif CJK SC 700/900 = 20.50/20.81；Noto Sans CJK SC 900 = 19.31。

按行实测（100px，em）：
| 字体/字重 | 全标题 | DAWN OF THE PLANET OF THE | DAWN OF THE PLANET | DAWN OF THE | PLANET OF THE | AGENTS |
|---|---:|---:|---:|---:|---:|---:|
| Noto Sans 800/900 | 19.23 | 14.97 | 11.21 | 7.03 | 7.68 | 4.00 |
| Cinzel 900 | 21.05 | 16.38 | 12.11 | 7.55 | 8.58 | 4.42 |
| Cinzel 700 | 20.36 | 15.87 | 11.76 | 7.37 | 8.25 | 4.23 |
| URW Gothic 600 | 17.73 | 13.71 | 10.21 | 6.48 | 6.94 | 3.74 |
| Nimbus Sans 700 | 19.57 | 15.17 | 11.23 | 6.96 | 7.93 | 4.13 |
| Nimbus Sans Narrow 700 | 16.10 | 12.47 | 9.24 | 5.72 | 6.52 | 3.40 |
| IBM Plex Sans 700 | 18.56 | 14.43 | 10.74 | 6.70 | 7.49 | 3.90 |
| IBM Plex Sans Condensed 700 | 16.74 | 13.01 | 9.69 | 6.04 | 6.75 | 3.52 |
| IBM Plex Serif 700 | 20.14 | 15.68 | 11.64 | 7.24 | 8.20 | 4.23 |
| Noto Serif 900 | 20.90 | 16.29 | 12.11 | 7.56 | 8.47 | 4.35 |
| C059 700 | 22.03 | 17.17 | 12.67 | 7.81 | 9.07 | 4.57 |
| P052 700 | 20.29 | 15.75 | 11.73 | 7.35 | 8.15 | 4.29 |
| Liberation Sans 700 | 19.67 | 15.22 | 11.28 | 7.00 | 7.94 | 4.17 |
| IBM Plex Mono 500 | 19.20 | 15.00 | 10.80 | 6.60 | 7.80 | 3.60 |

**生产警告（MEASURED 推导）：** 默认 `title-band` 在 1920×1080 下 title_px=119，估算器给出 2 行 `DAWN OF THE PLANET OF THE`/`AGENTS`；但 Noto Sans Black 实际行宽 14.97em×119 = **1781px > 86vw 标题盒 1651px**（超 7.9%），浏览器会在 `overflow-wrap:anywhere` 下二次软换行成 3 行，与 `fit_title` 预期不符（3840×2160 同理：14.97×238=3563 > 3302）。因此**不要依赖默认 meta 给宽字体/大字**；用自定义模板按第 4 节参数并通过实测像素边界验证。

### 3.3 平台尺寸与 2:3 poster 缺口（SOURCE）
`platforms/*.json` 的 `generation.targets.cover`：
- YouTube 3840×2160（16:9，jpg/png，≤50 MiB；Movies 类别 2 MiB）；Vimeo 1920×1080（16:9，jpg/png）；Pornhub 640×360（16:9）；TikTok 1080×1920（9:16，jpg）；X 1080×1920（9:16，jpg/png，≤5 MB）；Spotify 3000×3000（1:1，jpg/png）。
- **没有任何 `poster` 目标或 2:3 平台配置**。`media compose cover` 只能出平台 cover；2:3 poster（按 1200×1800 设计，同比例 1080×1620 / 2000×3000 线性缩放）在本只读任务中通过相同自定义 HTML + 相同 Chromium 参数直接渲染验证；生产落地需新增平台配置或独立本地渲染步骤（仓库改动超出本 lane，本报告未改）。

---

## 4. 三套排版系统（可直接落成自定义模板）

通用规则：
- 标题一律 **UPPERCASE**（CSS `text-transform:uppercase`，文案本身建议直接写全大写）；所有 `title` 用 `line-height` 1.05–1.10，避免默认 1.12 导致 3 行在 16:9 占据过高。
- 模板保留 `<meta http-equiv="Content-Security-Policy" content="{{CSP}}">` 与 `<meta name="media-compose" content='{...}'>`。
- 每套给 **16:9 模板** 与 **2:3 模板** 两组 meta（`fit_title` 的比例公式决定单模板难同时给出理想断行）。
- 4K（3840×2160）字号自动 2×（`title_size*min`），断行与 1920×1080 完全一致（已用 `fit_title` 验证：S1 281px / S2 302px / S3 292px）；640×360 按比例 ~1/3（标题 47–50px，需实拍确认可读性）。
- `subtitle_size` = 0.02–0.035 × min(w,h)，实测渲染 28–42px。

### 系统 1 —「MONOLITH PROTOCOL」（2001 几何现代主义 + HAL/手柄固件 mono）
**定位：** Kubrick 2001 的圆几何字形 + 黑曜石手柄的冷白灯带；最"2001"，适合主 cover/预告海报。
- **Title**：`URW Gothic` Demi（`font-weight:600`，文件 `/usr/share/fonts/gsfonts/URWGothic-Demi.otf`；备用 Book `/usr/share/fonts/gsfonts/URWGothic-Book.otf`）。大写，`letter-spacing:0.06em`，`line-height:1.06`，居中。
  - **16:9（1920×1080）**：**140px**（meta `title_size:0.13`；4K 281px），断行 `DAWN OF THE PLANET` / `OF THE AGENTS`；实测行宽 1580 / 1123px（max 1580 ≤ 1651=86vw；占画面宽 82.3%）；实测墨迹边距 L=180 / R=179px，band y=262–817（555px 高，垂直居中）。
  - **2:3（1200×1800）**：**132px**（meta `title_size:0.11`），断行 `DAWN OF THE` / `PLANET OF THE` / `AGENTS`；实测行宽 943 / 1020 / 542px（max 1020 ≤ 1056=88vw）；墨迹边距 L=100 / R=105px，band y=548–1251。
  - **16:9 meta**：`{"title_width":0.79,"title_size":0.13,"min_title_size":0.05,"max_lines":3,"subtitle_size":0.0352}`
  - **2:3 meta**：`{"title_width":0.86,"title_size":0.11,"min_title_size":0.05,"max_lines":3,"subtitle_size":0.035}`
- **Tagline**：`IBM Plex Mono` Medium 500（`/usr/share/fonts/TTF/IBMPlexMono-Medium.ttf`），大写，`letter-spacing:0.18em`，38px@16:9 / 42px@2:3，颜色 `rgba(235,245,255,.92)`；示例 `ONE CONTROLLER. TWO WORLDS.`（38px 实测宽 800px）。
- **Credits**：`IBM Plex Sans` Medium 500（`/usr/share/fonts/TTF/IBMPlexSans-Medium.ttf`），大写，`letter-spacing:0.12em`，22px（0.02×min），`rgba(255,255,255,.65)`。
- **CJK fallback**：`"Noto Sans CJK SC"` Bold `/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc`。
- **母题**：标题下方居中一条 **横向灯带发光细线**（`width:56vmin; height:.5vmin; background:linear-gradient(90deg,transparent,#dff2ff 35%,#fff 50%,#dff2ff 65%,transparent); box-shadow:0 0 1.2vmin rgba(170,215,255,.7)`，两端可轻微圆角，呼应手柄触摸板灯带）；半透明黑板 `rgba(6,8,12,.84)`。圆 O/D/A 字形呼应 2001 与手柄对称触摸板。

### 系统 2 —「MONUMENTAL DAWN」（碑铭衬线 / Trajan 式史诗）
**定位：** Dawn of the Planet of the Apes 的"巨石/黎明"史诗感 + 手柄作为"黑曜石板"的纪念碑性；最有电影海报大片感。
- **Title**：`Cinzel` Black 900（`/home/vgpnk/.local/share/fonts/Cinzel.ttf`；**务必先安装到系统级或确认运行用户可读到该文件**）。大写，`letter-spacing:0.03em`，`line-height:1.10`，居中。
  - **16:9（1920×1080）**：**151px**（meta `title_size:0.14`；4K 302px），断行 `DAWN OF THE` / `PLANET OF THE` / `AGENTS`；实测行宽 1190 / 1354 / 694px（max 1354 ≤ 1651）；墨迹边距 L=288 / R=289px，band y=167–912（745px 高，占高 69%，画面仍有呼吸）。
  - **2:3（1200×1800）**：**112px**（meta `title_size:0.093`），同样 3 行；实测 883 / 1005 / 515px（max 1005 ≤ 1056）；墨迹边距 L=102 / R=103px，band y=579–1220。
  - **16:9 meta**：`{"title_width":0.62,"title_size":0.14,"min_title_size":0.05,"max_lines":3,"subtitle_size":0.0278}`
  - **2:3 meta**：`{"title_width":0.73,"title_size":0.093,"min_title_size":0.05,"max_lines":3,"subtitle_size":0.0283}`
- **Tagline**：`IBM Plex Serif` Medium 500（`/usr/share/fonts/TTF/IBMPlexSerif-Medium.ttf`），大写，`letter-spacing:0.14em`，30px@16:9 / 34px@2:3，颜色 `rgba(242,233,216,.92)`（骨白/羊皮纸暖调）；示例句 30px 实测宽 623px。
- **Credits**：`IBM Plex Sans Condensed` Medium 500（`/usr/share/fonts/TTF/IBMPlexSansCondensed-Medium.ttf`），大写，`letter-spacing:0.10em`，21px（0.0175×min），`rgba(255,255,255,.65)`。
- **CJK fallback**：`"Noto Serif CJK SC"` Bold `/usr/share/fonts/noto-cjk/NotoSerifCJK-Bold.ttc`（黑体/宋体跨语种统一史诗感）。
- **母题**：标题上方暖白发光细线（同灯带形状但色温偏暖 `#fff6e6` / 低饱和青白，宽 48vmin），或纪念碑式双细线（一粗一细）；黑曜石深色 band。若必须"Didone 风"：宿主无 Didone，退而求其次用 `C059-Bold.otf`（Century Schoolbook 克隆，更宽，16:9 需降到 ~95–100px）或 `Noto Serif Black`（`NotoSerif-Black.ttf`），但会失去 Cinzel 的碑铭史诗感。

### 系统 3 —「TACTICAL MONOLITH」（Apes 军工 neo-grotesk/condensed，左对齐）
**定位：** Apes 军事工业海报的 condensed 力度 + 现代手柄 UI/固件感；与系统 1/2 的居中构图形成差异，适合左对齐标题带或 series 副海报。
- **Title**：`IBM Plex Sans Condensed` Bold 700（`/usr/share/fonts/TTF/IBMPlexSansCondensed-Bold.ttf`；替代 `Nimbus Sans Narrow` Bold `/usr/share/fonts/gsfonts/NimbusSansNarrow-Bold.otf`，更窄、更 Helvetica 电影海报）。大写，`letter-spacing:0.01em`，`line-height:1.05`，**左对齐**（88vw 内层块居中，内容左齐）。
  - **16:9（1920×1080）**：**146px**（meta `title_size:0.1352`；4K 292px），断行 `DAWN OF THE PLANET` / `OF THE AGENTS`；实测行宽 1460 / 1032px（max 1460 ≤ 1651），墨迹 L=116 / R=339px，band y=265–814（549px 高）。
  - **2:3（1200×1800）**：**100px**（meta `title_size:0.0833`），同样 2 行；实测 1006 / 711px（max 1006 ≤ 1056），墨迹 L=74 / R=145px，band y=663–1136。
  - **16:9 meta**：`{"title_width":0.80,"title_size":0.1352,"min_title_size":0.05,"max_lines":3,"subtitle_size":0.0259}`
  - **2:3 meta**：`{"title_width":0.875,"title_size":0.0833,"min_title_size":0.05,"max_lines":3,"subtitle_size":0.0233}`
- **Tagline**：`IBM Plex Mono` SemiBold 600（`/usr/share/fonts/TTF/IBMPlexMono-SemiBold.ttf`），大写，`letter-spacing:0.18em`，28px，颜色 `rgba(230,240,250,.92)`；示例句 28px 实测宽 590px。
- **Credits**：`Nimbus Sans Narrow` Regular（`/usr/share/fonts/gsfonts/NimbusSansNarrow-Regular.otf`），大写，`letter-spacing:0.08em`，20–22px，`rgba(255,255,255,.65)`。
- **CJK fallback**：`"Noto Sans CJK SC"` Bold `/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc`。
- **母题**：内层 88vw 左对齐块，顶部一条铺满块宽的冷白灯带横线（或左侧细竖灯带呼应手柄边缘灯条）；低饱和冷白/青色，不用红色 accent。

**三套实测渲染文件（全部 exit 0，含 CSP，1920×1080 与 1200×1800，PIL 量墨迹边界）：**
`/fast/scratch/dawn/tmp/final_sys1_169_1920x1080.png`、`final_sys1_23_1200x1800.png`、`final_sys2_169_1920x1080.png`、`final_sys2_23_1200x1800.png`、`final_sys3_169_1920x1080.png`、`final_sys3_23_1200x1800.png`（对应 `.html` 同目录）。均满足：`identify` 尺寸精确、背景 data URI 在 CSP 下可见（band 上下露出蓝色背景）、文字无左右/上下裁切。

---

## 5. 生产落地与命令

### 5.1 需要的仓库改动（当前只读，未执行；需主 agent/owner 落地）
1. 新建自定义模板（2 套尺寸 × 选中系统），例如：
   - `src/trndsttr_media/templates/covers/dawn-169.html`（系统 1/2/3 的 16:9 模板）
   - `src/trndsttr_media/templates/covers/dawn-poster-23.html`（2:3 模板）
   必须包含 `<meta name="media-compose" content='...'>` + `<meta http-equiv="Content-Security-Policy" content="{{CSP}}">` + 占位符 `{{WIDTH}} {{HEIGHT}} {{BACKGROUND}} {{TITLE_PX}} {{TITLE_LINES}} {{SUBTITLE_PX}} {{SUBTITLE}} {{SUBTITLE_DISPLAY}}`（不要漏 `{{CSP}}`）。
2. 若选系统 2（Cinzel）：把 `/home/vgpnk/.local/share/fonts/Cinzel.ttf` 系统级安装（例如复制到 `/usr/share/fonts/TTF/Cinzel.ttf` 并 `fc-cache -f`）或换用系统级字体重做系统 2。当前不改系统文件。

### 5.2 可用命令（模板落地后）
```bash
cd /home/vgpnk/Projects/ytchan
# 16:9 YouTube 4K（自动 2× 字号，需背景图与平台 cover 目标匹配）
.venv/bin/media compose cover --platform youtube \
  --background /path/to/bg.png \
  --title "DAWN OF THE PLANET OF THE AGENTS" \
  --subtitle "ONE CONTROLLER. TWO WORLDS." \
  --template src/trndsttr_media/templates/covers/dawn-169.html \
  --out out/cover-yt.png --json
# 16:9 Vimeo 1920×1080 / Pornhub 640×360 同理（--platform vimeo|pornhub）
# 2:3 poster：无平台 profile，需用同一模板 + 相同 Chromium 参数单独截图（compose.py:361-367）并 FFmpeg normalize；
# 或先新增平台 profile（仓库改动，本 lane 未做）。
```
（`media compose cover` 无网络/无 key；拒绝覆盖已有输出；生成 `.generation.json` sidecar，synthetic 继承自背景 sidecar。）

### 5.3 风险与未知（INFERENCE 标注）
- **[INFERENCE] 用户级 Cinzel 可移植性**：换用户/容器运行 compose 会回退到 serif；系统级安装或 asset 化是生产前置条件。
- **未解未知**：最终 2:3 poster 的交付平台/确切像素未定（本报告按 1200×1800 验证，1080×1620 与 2000×3000 只做了 `fit_title` 线性验证）；是否要做中英双语标题（如 "黎明 / 控制器巨石"）未定，CJK fallback 已确认可用但未做双语混排实拍；主片最终选哪套系统由 art direction 决定（本报告三套均已实测可行）。
- **CSP 下的字体策略限制**：不能内嵌 webfont；若未来要新增字体，必须 fontconfig 安装（系统级最稳）。不要为此移除模板 CSP。

---

## 6. 设定更新后的排版落实（MONOLITH = 黑曜石 DualSense 类手柄）

- **视觉-字体映射**：
  1. 标题的"巨石感"：系统 1 用 URW Gothic 的圆几何（2001 的极简未来）保留对称与冷静；系统 2 用 Cinzel 碑铭大写把"黑曜石板"立成纪念碑；系统 3 用 IBM Plex Sans Condensed 左对齐模拟军工/硬件丝印。
  2. **发光灯带 = 排版分隔线**：三套系统都把手柄触摸板周围的发光灯带转译为标题上方/下方的渐变发光细线（`linear-gradient` + `box-shadow` glow，宽度 48–56vmin 或贴左块边，冷白/微青；系统 2 可暖白骨色）。这是最直接、不依赖提示词也不含商标的"手柄=巨碑"排版记号。
  3. Tagline 用等宽字体（IBM Plex Mono）模拟固件/触觉反馈读数，例子 `ONE CONTROLLER. TWO WORLDS.` / `IT WAS NEVER A MONOLITH.` / `EVOLUTION IS IN YOUR HANDS.`；**文案严禁出现 Sony / PlayStation / DualSense / PS5 字样或 logo**，用 "controller / monolith / obsidian" 等原创词。
  4. 双语时用 Noto Serif CJK SC（系统 2）或 Noto Sans CJK SC（系统 1/3）；"黎明 / 黑曜石手柄" 可作副标或小字，勿与英文主标题争主次。
- 三套系统均已在第 4 节给出可直接复用的 CSS 变量、精确字号、字距、行高、meta JSON 与实测墨迹边界，无需因设定更新改尺寸参数；只需确保模板里的 accent rule 采用灯带渐变发光样式（已在验证模板中实现并出图）。

---

## 7. 复现命令与临时产物清单（均在 `/fast/scratch/dawn/tmp/`）
- `fc-list | wc -l` → 1044（exit 0）；`fc-list` 分类筛选、`fc-match` 各字体匹配（exit 0）。
- `fc-scan` 检查 Cinzel / omarchy（exit 0）。
- 离线 Chromium 截图：`chromium --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=1 --window-size=1400,900 --user-data-dir=... --host-resolver-rules="MAP * ~NOTFOUND" --proxy-server=127.0.0.1:9 --proxy-bypass-list="<-loopback>" --virtual-time-budget=5000 --screenshot=... file://...`（exit 0；`fonttest.png` 1400×900）。
- Canvas/DOM 测量：`measure.html`、`measure2.html`、`measure3.html`、`measure4.html` + `--dump-dom` 解析（exit 0；输出存 `measure.txt`/`measure*_dom.html`）。
- `font-src 'none'` 阻断内嵌字体对照：`cspfont_withcsp.png`（行 A 722px）vs `cspfont_nocsp.png`（行 A 772px），行 B 均 689px（exit 0）。
- 三套系统实拍：`final_render2.py`（调用 `compose.fit_title` + `compose.render_html`，断言 CSP 生效且无占位符残留；6 张 PNG + 6 份 HTML，全部 exit 0）；另有早期测试图 `sysA/B/C_*.png`（模板占位符曾被 Python format 破坏，仅留作踩坑对照，**不作为证据**）。
