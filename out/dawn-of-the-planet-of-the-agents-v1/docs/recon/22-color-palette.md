# Lane 22 — Color Palette / 色彩系统（DAWN OF THE PLANET OF THE AGENTS）

> 已按 **2026-12-17 重大设定更新** 整合：片中 MONOLITH = **黑曜石质感的整体式“巨石手柄”**（原创 DualSense 气质：对称握把、中央触摸板周围发光灯带、自适应扳机；不使用 Sony/PlayStation 商标文字或 logo）。色板与渐变均围绕该意象命名与分层：`obsidian-monolith` 机身 + `hal-crimson` / `agent-teal` / `monolith-gold` 灯带状态。
> 规则遵守：全程 **READ-ONLY**，未调用任何付费生成（仅 `opdomp_models` 只读查询；未调用 `opdomp_image/video/audio/3d`，未改仓库文件），临时文件仅位于 `/fast/scratch/dawn/tmp/`，报告仅写本文件。

**证据等级**：`MEASURED` = 已运行命令 + 退出码/输出；`SOURCE` = 文件:行号；`INFERENCE` = 基于证据的推断/设计决策。

---

## 1. 输入依据与工具实测

| 项 | 结果 | 证据 |
|---|---|---|
| 现有调色板脚本 | `scripts/lunar_palette.mjs`：OKLab k-means（farthest-point + medoid），ROI `(40..1040, 120..620)`、step `(60,50)`、dominant K=8、vivid `C>=0.07 && L>=0.22`；调用 rosebuttonxxt `readPng` + `parseColor/fromRgba8/formatAll`，校验 hex6/oklch roundtrip。 | `SOURCE: scripts/lunar_palette.mjs:28-30,107,316,381-382` |
| 运行现有提取器 | 在 `/fast/scratch/dawn/tmp/frames/` 复制 `lunar-cover-youtube.png`（3840×2160 RGB PNG）后运行：`node /home/vgpnk/Projects/ytchan/scripts/lunar_palette.mjs --frames frames --out /fast/scratch/dawn/tmp/lunar-palette.json` → **exit 0**；`frames: 1`, `samples: 187`, `parse_failures: 0`, `hex6_roundtrip_failures: 0`；checks 全 ok（frames_nonempty / parse_failures_zero / hex6_roundtrip / png_reader_read_png / color_core_parse_format）。 | MEASURED（`exit 0`） |
| 提取器细节 | `listFrames` 用 `Dirent.isFile()`，**符号链接 PNG 会被跳过**（首次 symlink 运行报 `no PNG frames found`）；需真实文件或复制。 | `SOURCE: scripts/lunar_palette.mjs:107`；MEASURED（报错输出） |
| lunar cover 实测主色（现有片的冷紫罗兰花） | dominant：`#1e1027` 26.2% (oklch 0.20474 0.04792 310.88, midnightblue)、`#0e0715` 23.5%、`#020107` 19.3%、`#371534` 12.8%、`#5d264c` 8.0%、`#2e2847` 4.3%、`#be375b` 3.7% (crimson)、`#e85574` 2.1%；accents 前四：`#592b5d`、`#300e3a`、`#411e42`、`#ce345c`。 | MEASURED（`lunar-palette.json`） |
| rosebuttonxxt 色彩核心 | 公共接口 `fromRgba8` / `formatAll` / `parseColor`；`formatAll` 输出含 `oklch`、`hex6`、`color-display-p3`(带 `inGamut`)、`luminance`、`contrast-black`、`contrast-white`（WCAG2 截断 2 位）、`nearest-name`（OKLab 最近 CSS 名）。vendor culori 为 4.0.2 裁剪版，仅导出 `colorsNamed, converter, differenceEuclidean, nearest, parse, toGamut`（无 formatter / inGamut / interpolate）。 | `SOURCE: rosebuttonxxt/src/color/index.js:27,42,63; derived.js:57-82; css.js:32,39; srgb.js:96; vendor/culori.mjs:1-5` |
| opdomp 图像模型目录 | `opdomp_models kind=image` 返回 10 个模型（gpt-image-2, gpt-image-2.6-flare/sunburst, nano-banana-2/2-lite/3, seedream-5.0/flash/pro/5.5），仅含 endpoints/limits/name，**无 palette/color 参数** → 色彩系统必须经 prompt 文本 + 后期/叠加层 token 落地。 | MEASURED（工具返回，无拒绝） |

结论：现有 lunar 色彩（紫罗兰/午夜蓝 + 玫红）属于 lunar-spellcast；本片需另立 **黑曜石/骨白/苔绿/琥珀 + HAL 猩红 + 代理青绿** 体系，并以 OKLCH 感知色阶交付。

---

## 2. 设计原则（color-expert）

1. **OKLCH 感知均匀**：色阶以等 ΔL 构建；色度贴 sRGB 边界取 98% `maxChroma`（二分搜索固定 L,h），不做 RGB 截断，避免色相漂移。`[INFERENCE + MEASURED: 每步 inGamut=true、maxChroma 已列出]`
2. **Token graph**：reference tokens（10 色 + 2 ramps）→ semantic tokens（surface/text/accent/lightbar state）→ component/gradient。`[INFERENCE]`
3. **角色化叙事色（per-story color meaning）**：2001 幕 = void/obsidian/bone + HAL crimson 单一高饱和异常点；Apes 幕 = moss/ruined-concrete/desert-amber 建立生境，再由 `agent-teal` 作为“新物种苏醒”的异常点侵入。`[INFERENCE]`
4. **60-30-10**：约 60% void/obsidian、30% bone/concrete/moss/amber、10% 强调色（crimson 或 teal 二选一，不同时争抢焦点）。`[INFERENCE]`
5. **对比度双验**：WCAG 2.x + APCA（0.1.9 W3 公式），均以实测表为准；结论：`bone-white` 承担正文，`monolith-gold` 承担标题/金箔，`hal-crimson` 只做发光图形/大字号，绝不做暗底正文。`[MEASURED]`

---

## 3. 参考色板（10 tokens）— authored OKLCH / sRGB hex

> authored 值为设计输入；`exact oklch` 为 authored → hex → 再由 rosebuttonxxt 反算的精确值（视觉差异可忽略）。10/10 authored `oklch()` 经 `parseColor` → `formatAll` 转换 **逐位命中同一 hex**（30/30 含色阶，见 §6）。全部 `inGamut=true`（sRGB）且 `color-display-p3` 也 `inGamut=true`。`nearest CSS` 仅作命名参考（OKLab 最近名），不是语义名。

| Token | authored OKLCH | sRGB hex | rgb8 | maxC(h,L) | exact oklch (from hex) | nearest CSS | WCAG Y | vs 纯黑 / 纯白 | 语义角色 |
|---|---|---|---|---|---|---|---|---|---|
| `void-black` | `oklch(0.115 0.012 260)` | `#030509` | 3,5,9 | 0.0469 | `oklch(0.11385 0.0131 257.56989)` | black | 0.0015 | 1.02:1 / 20.39:1 | 最深层表面、太空虚空、letterbox、夜底 |
| `obsidian-monolith` | `oklch(0.235 0.020 255)` | `#181f28` | 24,31,40 | 0.0774 | `oklch(0.23655 0.02023 254.87745)` | midnightblue | 0.0133 | 1.26:1 / 16.59:1 | **巨石手柄机身**：黑曜石亮面黑体、冷钢高光 |
| `bone-white` | `oklch(0.94 0.016 85)` | `#f0ebdf` | 240,235,223 | 0.0639 | `oklch(0.94069 0.01686 88.00082)` | antiquewhite | 0.8327 | 17.65:1 / 1.18:1 | 2001 骨白、暗底主文字、标题、强光核心 |
| `hal-crimson` | `oklch(0.56 0.215 26)` | `#d61c26` | 214,28,38 | 0.2276 | `oklch(0.56067 0.21508 26.03469)` | crimson | 0.1527 | 4.05:1 / 5.18:1 | HAL 之眼 / 危险 / 灯带 HAL 态；唯一高饱和焦点 |
| `agent-teal` | `oklch(0.80 0.135 185)` | `#27d9c9` | 39,217,201 | 0.1410 | `oklch(0.79905 0.13475 185.19355)` | turquoise | 0.5427 | 11.85:1 / 1.77:1 | 代理生物荧光青绿 / 触摸板灯带「苏醒」态 |
| `rainforest-moss` | `oklch(0.38 0.065 148)` | `#284c2e` | 40,76,46 | 0.1100 | `oklch(0.38033 0.06577 148.07245)` | darkslategray | 0.0582 | 2.16:1 / 9.7:1 | Muir Woods 林冠、猿族领地、次级暗面 |
| `ruined-concrete` | `oklch(0.55 0.01 80)` | `#75716b` | 117,113,107 | 0.1139 | `oklch(0.55034 0.0104 78.24209)` | dimgray | 0.1665 | 4.33:1 / 4.84:1 | 废墟城市、金门大桥残骸、中性中灰面 |
| `desert-amber` | `oklch(0.76 0.125 75)` | `#dfa54d` | 223,165,77 | 0.1603 | `oklch(0.76022 0.12463 75.17836)` | goldenrod | 0.4313 | 9.62:1 / 2.18:1 | 破晓地平线、金门日出、暖调主光 |
| `monolith-gold` | `oklch(0.84 0.12 88)` | `#ebc669` | 235,198,105 | 0.1717 | `oklch(0.83993 0.11973 88.01417)` | burlywood | 0.5907 | 12.81:1 / 1.63:1 | 灯带暖态 / 金色铭文与片名箔 / 高级强调 |
| `cool-fog` | `oklch(0.82 0.022 225)` | `#b6c7cf` | 182,199,207 | 0.1212 | `oklch(0.81917 0.02174 227.59014)` | silver | 0.5530 | 12.05:1 / 1.74:1 | 旧金山海雾、大气雾霭、浅色辅助面 |

> `[MEASURED: node palette.mjs (exit 0) 输出 `palette.log`；10/10 `inGamut=true`、`oklch_parse_ok=true`、`oklch_parse_hex == hex`]`
> `[SOURCE: derived.js contrast-black/white 与 luminance 来自 rosebuttonxxt formatAll]`

---

## 4. 感知色阶（Perceptual Ramps）

### 4.1 Monolith Light 色阶（11 步，`mono-950 → mono-100`）
思路：ΔL = 0.0825 恒定；暗端冷蓝钢（h≈260→245，模拟黑曜石亮面反射夜空/屏幕冷光），中段中性枢轴（h≈90 低色度），亮端暖骨白（h≈85，与 `bone-white` 合流）。实测 ΔL 跨度仅 0.0053，ΔE_OK 0.080–0.085。

| Token | hex | authored OKLCH | exact oklch (from hex) | 关键对比（on obsidian：WCAG / APCA；on void：WCAG / APCA） |
|---|---|---|---|---|
| `--dawn-mono-950` | `#030509` | `oklch(0.115 0.012 260)` | `oklch(0.11385 0.0131 257.56989)` | 1.23:1 / 0；1.00:1 / 0 (=void) |
| `--dawn-mono-900` | `#10161f` | `oklch(0.1975 0.020 258)` | `oklch(0.19855 0.02041 258.3335)` | 1.09:1 / 0；1.12:1 / 0 |
| `--dawn-mono-850` | `#222933` | `oklch(0.28 0.021 256)` | `oklch(0.27857 0.02106 257.27742)` | 1.13:1 / 0；1.39:1 / 0 |
| `--dawn-mono-800` | `#373f48` | `oklch(0.3625 0.019 253)` | `oklch(0.36388 0.01888 251.42489)` | 1.55:1 / 0；1.91:1 / -7.8 |
| `--dawn-mono-700` | `#4e555c` | `oklch(0.445 0.015 250)` | `oklch(0.44583 0.01455 248.15423)` | 2.20:1 / -13.9；2.70:1 / -15.7 |
| `--dawn-mono-600` | `#676c6f` | `oklch(0.5275 0.008 245)` | `oklch(0.52794 0.00776 233.7546)` | 3.12:1 / -23.4；3.84:1 / -25.2 |
| `--dawn-mono-500` | `#848380` | `oklch(0.61 0.004 90)` | `oklch(0.60992 0.00462 91.47498)` | 4.38:1 / -34.3；5.38:1 / -36.2 |
| `--dawn-mono-400` | `#9e9c98` | `oklch(0.6925 0.006 86)` | `oklch(0.69322 0.00622 84.57291)` | 6.06:1 / -46.9；7.44:1 / -48.8 |
| `--dawn-mono-300` | `#b9b5af` | `oklch(0.775 0.010 84)` | `oklch(0.77463 0.00957 78.27029)` | 8.13:1 / -60.7；10.00:1 / -62.6 |
| `--dawn-mono-200` | `#d4d0c6` | `oklch(0.8575 0.014 84)` | `oklch(0.85799 0.01432 88.69516)` | 10.78:1 / -76.3；13.25:1 / -78.1 |
| `--dawn-mono-100` | `#f0ebdf` | `oklch(0.94 0.016 85)` | `oklch(0.94069 0.01686 88.00082)` | 13.95:1 / -93.1；17.15:1 / -95.0 (=bone-white) |

- MEASURED（`palette.log`）：`dL: 0.0847, 0.08, 0.0853, 0.082, 0.0821, 0.082, 0.0833, 0.0814, 0.0834, 0.0827`；`dE_ok: 0.085, 0.08, 0.0854, 0.0821, 0.0824, 0.0828, 0.0833, 0.0815, 0.0835, 0.0827`；`dL spread: 0.0053`；11/11 `inGamut=true`。
- 用途：灯带高光/机身反射/标题金属质感/灰度排版层级（`--dawn-text-muted = mono-400`）。

### 4.2 HAL Crimson 强调色阶（9 步，`crimson-900 → crimson-100`）
思路：L 以 `hal-crimson`（L=0.56, C=0.215, h=26）为中心对称 ΔL=0.0775；hue 22→30 轻微暖移；色度在暗端与亮端按 sRGB 边界自动收窄（step 8/9 取 maxChroma 的 98%），全步不过界。实测 ΔL 跨度 0.0028，ΔE_OK 0.080–0.093。

| Token | hex | authored OKLCH | exact oklch (from hex) | on obsidian：WCAG / APCA | on void：WCAG / APCA |
|---|---|---|---|---|---|
| `--dawn-crimson-900` | `#400c0f` | `oklch(0.25 0.08 22)` | `oklch(0.25004 0.07981 22.09499)` | 1.01:1 / 0 | 1.24:1 / 0 |
| `--dawn-crimson-800` | `#680311` | `oklch(0.3275 0.1295 23)` | `oklch(0.32847 0.12969 23.11545)` | 1.27:1 / 0 | 1.56:1 / 0 |
| `--dawn-crimson-700` | `#8c0518` | `oklch(0.405 0.1605 24)` | `oklch(0.40586 0.16094 23.91792)` | 1.70:1 / -9.9 | 2.09:1 / -11.8 |
| `--dawn-crimson-600` | `#b1091d` | `oklch(0.4825 0.1917 25)` | `oklch(0.4819 0.19133 25.05907)` | 2.31:1 / -17.4 | 2.84:1 / -19.3 |
| `--dawn-crimson-500` | `#d61c26` | `oklch(0.56 0.215 26)` | `oklch(0.56067 0.21508 26.03469)` | 3.20:1 / -26.2 | 3.94:1 / -28.1 — **= `hal-crimson`** |
| `--dawn-crimson-400` | `#e84f47` | `oklch(0.6375 0.19 27)` | `oklch(0.637 0.19048 26.92201)` | 4.46:1 / -36.0 | 5.48:1 / -37.9 |
| `--dawn-crimson-300` | `#f77669` | `oklch(0.715 0.16 28)` | `oklch(0.71471 0.1607 27.65192)` | 6.12:1 / -48.0 | 7.53:1 / -49.9 |
| `--dawn-crimson-200` | `#fe9e8f` | `oklch(0.7925 0.1175 29)` | `oklch(0.79323 0.11753 29.50964)` | 8.30:1 / -62.0 | 10.20:1 / -63.9 |
| `--dawn-crimson-100` | `#fec4ba` | `oklch(0.87 0.0685 30)` | `oklch(0.86953 0.06833 29.7026)` | 10.92:1 / -77.1 | 13.42:1 / -79.0 |

- MEASURED（`palette.log`）：`dL: 0.0784, 0.0774, 0.076, 0.0788, 0.0763, 0.0777, 0.0785, 0.0763`；`dE_ok: 0.093, 0.0835, 0.082, 0.0823, 0.0803, 0.0832, 0.0897, 0.0908`；`dL spread: 0.0028`；9/9 `inGamut=true`。
- 生产结论：`hal-crimson` 在暗底不可读（APCA -26）→ 只作灯带/眼部发光/大色块；暗底正文字号 Crimson 须用 `crimson-200`（APCA -62）或 `crimson-100`（-77）。

---

## 5. 对比度实测（WCAG 2.x + APCA 近似）

**方法**：WCAG 用 sRGB 线性化相对亮度公式（与 rosebuttonxxt `derived.js` 同数学）；APCA 用 W3 0.1.9 常量（Y 指数 2.4、soft-clamp 0.022/1.414、BoW 0.56/0.57、WoB 0.65/0.62、×1.14、±0.027、dead zone 0.1、deltaY 0.0005）。**自检 MEASURED**：`white on black = -107.9`，`black on white = +106.0`（与公开 APCA 基准一致）。**交叉验证 MEASURED**：rosebuttonxxt 核心 `contrast-black` / `contrast-white`（对纯黑 #000 / 纯白 #fff）例如 bone-white 17.65:1 / 1.18:1、gold 12.81:1 / 1.63:1、crimson 4.05:1 / 5.18:1、teal 11.85:1 / 1.77:1、amber 9.62:1 / 2.18:1、fog 12.05:1 / 1.74:1，与独立公式逐项吻合（差异 ≤0.03 来自 hex 8-bit 量化与截断）。

| 前景 on 背景 | WCAG 2.x | APCA Lc | 判定（AA 正文 4.5 / 大字 3.0；APCA 75 正文 / 60 中号 / 45 大字） |
|---|---|---|---|
| `bone-white` on `void-black` | **17.15:1** | **-95.0** | ✅ 正文 AAA + APCA 优（首选正文/字幕） |
| `bone-white` on `obsidian-monolith` | **13.95:1** | **-93.1** | ✅ 正文 AAA + APCA 优（手柄机身上字/标题） |
| `bone-white` on `rainforest-moss` | **8.16:1** | **-83.7** | ✅ 正文 AAA / APCA 正文级 |
| `bone-white` on `ruined-concrete` | 4.08:1 | -66.2 | ⚠️ 正文 AA 失败（4.08<4.5）；大字/中号可用（APCA -66 过 60） |
| `monolith-gold` on `void-black` | **12.45:1** | **-74.6** | ✅ 大标题/金箔 AAA；APCA 略低于正文 75，做标题/大字最佳 |
| `monolith-gold` on `obsidian-monolith` | **10.13:1** | **-72.7** | ✅ 标题/灯带暖态/片名（大字 AAA；APCA 72.7 适合 ≥24px 中等文本） |
| `monolith-gold` on `ruined-concrete` | 2.96:1 | -45.8 | ❌ 对比不足（避免） |
| `monolith-gold` on `bone-white` | 1.38:1 | +16.6 | ❌ 禁止金 on 骨白（无分离） |
| `hal-crimson` on `void-black` | 3.94:1 | -28.1 | ⚠️ 仅大字/图形（WCAG 过 3:1；APCA 低 → 只作发光元素） |
| `hal-crimson` on `obsidian-monolith` | 3.20:1 | -26.2 | ⚠️ 仅 UI 图形/灯带，禁止文字（APCA -26） |
| `hal-crimson` on `bone-white` | 4.36:1 | +61.8 | ⚠️ 大字 AA 未达（4.36<4.5）、APCA +61.8 过 60；用于印章/警示大标 |
| `hal-crimson` on `ruined-concrete` | 1.07:1 | 0 | ❌ 完全无对比（避免） |
| `agent-teal` on `void-black` | **11.51:1** | **-70.6** | ✅ 标题/发光字 AAA 大字；APCA 70.6 近正文 |
| `agent-teal` on `obsidian-monolith` | **9.37:1** | **-68.8** | ✅ 灯带/显示字 AAA 大字 |
| `agent-teal` on `rainforest-moss` | **5.48:1** | **-59.4** | ✅ AA 正文；APCA 59.4 接近中号 60 |
| `agent-teal` on `bone-white` | 1.49:1 | +20.3 | ❌ 避免青绿 on 骨白作文字 |
| `desert-amber` on `void-black` | **9.35:1** | **-59.4** | ✅ AAA（APCA 中号/大字） |
| `desert-amber` on `obsidian-monolith` | **7.61:1** | **-57.5** | ✅ AAA（APCA 中号/大字） |
| `desert-amber` on `bone-white` | 1.83:1 | +31.0 | ❌ 避免作文字（可作图形块） |
| `cool-fog` on `void-black` | **11.71:1** | **-71.0** | ✅ 副标题/雾层字 |
| `cool-fog` on `obsidian-monolith` | **9.53:1** | **-69.1** | ✅ 副标题/说明字 |
| `rainforest-moss` on `void-black` | 2.10:1 | -10.0 | ❌ 仅作背景层次（非文字） |
| `ruined-concrete` on `void-black` | 4.21:1 | -28.0 | ⚠️ 大字图形/分隔；不作正文（APCA -28） |
| `obsidian-monolith` on `void-black` | 1.23:1 | 0 | 仅材质轮廓/高光边缘分离（不是文字层级） |
| `void-black` on `bone-white` | **17.15:1** | **+94.3** | ✅ 反相（骨白底黑字）正文标准 |
| `obsidian-monolith` on `bone-white` | **13.95:1** | **+91.8** | ✅ 反相正文/标题 |

- `[MEASURED: node palette.mjs (exit 0); APCA sanity -107.9 / +106.0]`
- **APCA 说明**：为自实现近似（非 npm `apca-w3` 官方包）；对外无障碍声明前建议用 `apcacontrast.com` 或 `apca-w3` 复算（差异预期 ≤1–2 Lc）。`[INFERENCE]`

---

## 6. 转换/色域验证命令与输出

所有命令在 `/fast/scratch/dawn/tmp/`：

1. `node palette.mjs > palette.log 2>&1` → **exit 0**。输出：10 tokens 全 `inGamut=true`、`oklch_parse_ok=true`、`oklch_parse_hex == hex`；mono ramp 11/11、crimson ramp 9/9 `inGamut=true`；ΔL/ΔE_OK 见 §4；对比度表见 §5；`wrote /fast/scratch/dawn/tmp/palette-out.json`。
2. `node verify.mjs` → **exit 0**（`TOTAL_FAIL 0`）。逐项：
   - `VERIFY TOKENS (authored oklch -> core hex6)`：10/10 OK，全部 `p3_inGamut=true`。
   - `VERIFY RAMPS`：`monolith-light 11 stops; mismatches: 0`；`hal-crimson 9 stops; mismatches: 0`（用 rosebuttonxxt `parseColor → formatAll` 将输出 oklch 转回 hex6 与表一致）。
   - `GRADIENT RECIPE SAMPLING (OKLCH shorter-hue interpolation)`：`monolith-lightbar-hal`（当时按 oklch 采样）0/189 超域；`agent-awake-teal` 0/63；`dawn-horizon` 0/126。
3. authored 字符串回环（node one-liner，rosebuttonxxt `parseColor/formatAll`）→ **exit 0**：`BAD 0`，10/10 tokens + 11/11 mono + 9/9 crimson，共 30/30，均 `oklch(authored) → hex6` 精确一致。
4. 渐变中点对比（`palette.log`）：`crimson→bone`：OKLCH 中点 `#ec9383`（L .751 C .112 h30.7, Y .403）vs sRGB 中点 `#e38481`（L .714 C .118 h22.7, Y .344）→ OKLCH 中点更亮、色相更保真（无 sRGB 暗化）；`obsidian→amber`：OKLCH t=0.5 `#745f41`（h75.2 C.052）vs sRGB `#7c623b`（h77.5 C.065）。
5. `in oklch` 陷阱实测：`obsidian(#181f28,h255) → crimson-800(#680311,h23)` 在 OKLCH 取最短弧会走 +128° 经品红：t=0.5 得 `#391b41`（h319°, C.075，紫罗兰泄漏）；改 `in oklab` 且经 `crimson-900`：obsidian→crimson-900 中点 `#2e191d`（h8.7°, C.035），干净暗红棕。→ **灯带渐变用 `in oklab`**。`[MEASURED: oklab-lightbar.log]`
6. 现有 lunar 提取器：见 §1，exit 0。`[MEASURED]`

---

## 7. 交付物：CSS / JSON Token Block

### 7.1 CSS（reference → semantic → lightbar state）

```css
:root {
  /* ── Reference tokens (authored OKLCH; hex 见注释，供 sRGB-only 回退) ── */
  --dawn-void-black:        oklch(0.115 0.012 260);   /* #030509 */
  --dawn-obsidian-monolith: oklch(0.235 0.020 255);   /* #181f28 */
  --dawn-bone-white:        oklch(0.94 0.016 85);     /* #f0ebdf */
  --dawn-hal-crimson:       oklch(0.56 0.215 26);     /* #d61c26 */
  --dawn-agent-teal:        oklch(0.80 0.135 185);    /* #27d9c9 */
  --dawn-rainforest-moss:   oklch(0.38 0.065 148);    /* #284c2e */
  --dawn-ruined-concrete:   oklch(0.55 0.01 80);      /* #75716b */
  --dawn-desert-amber:      oklch(0.76 0.125 75);     /* #dfa54d */
  --dawn-monolith-gold:     oklch(0.84 0.12 88);      /* #ebc669 */
  --dawn-cool-fog:          oklch(0.82 0.022 225);    /* #b6c7cf */

  /* ── Monolith Light ramp (11) ── */
  --dawn-mono-950: #030509; --dawn-mono-900: #10161f; --dawn-mono-850: #222933;
  --dawn-mono-800: #373f48; --dawn-mono-700: #4e555c; --dawn-mono-600: #676c6f;
  --dawn-mono-500: #848380; --dawn-mono-400: #9e9c98; --dawn-mono-300: #b9b5af;
  --dawn-mono-200: #d4d0c6; --dawn-mono-100: #f0ebdf;

  /* ── HAL Crimson accent ramp (9) ── */
  --dawn-crimson-900: #400c0f; --dawn-crimson-800: #680311; --dawn-crimson-700: #8c0518;
  --dawn-crimson-600: #b1091d; --dawn-crimson-500: #d61c26; --dawn-crimson-400: #e84f47;
  --dawn-crimson-300: #f77669; --dawn-crimson-200: #fe9e8f; --dawn-crimson-100: #fec4ba;

  /* ── Semantic tokens ── */
  --dawn-surface-void:        var(--dawn-void-black);
  --dawn-surface-monolith:    var(--dawn-obsidian-monolith); /* 巨石手柄机身 */
  --dawn-surface-forest:      var(--dawn-rainforest-moss);
  --dawn-surface-ruin:        var(--dawn-ruined-concrete);
  --dawn-surface-fog:         var(--dawn-cool-fog);
  --dawn-text-primary:        var(--dawn-bone-white);
  --dawn-text-display:        var(--dawn-monolith-gold);
  --dawn-text-muted:          var(--dawn-mono-400);
  --dawn-text-on-bone:        var(--dawn-void-black);
  --dawn-accent-hal:          var(--dawn-hal-crimson);
  --dawn-accent-agent:        var(--dawn-agent-teal);
  --dawn-accent-dawn:         var(--dawn-desert-amber);
  --dawn-accent-premium:      var(--dawn-monolith-gold);
  --dawn-border-subtle:       color-mix(in oklab, var(--dawn-bone-white) 14%, transparent);

  /* ── Monolith controller light-bar states ── */
  --dawn-lightbar-idle:  var(--dawn-mono-500);      /* #848380 */
  --dawn-lightbar-hal:   var(--dawn-crimson-500);   /* = hal-crimson #d61c26 */
  --dawn-lightbar-awake: var(--dawn-agent-teal);    /* #27d9c9 */
  --dawn-lightbar-dawn:  var(--dawn-desert-amber);  /* #dfa54d */
  --dawn-lightbar-warm:  var(--dawn-monolith-gold); /* #ebc669 */
  --dawn-focus-ring:     var(--dawn-agent-teal);
}
```

### 7.2 JSON（reference + ramps + semantic；可用于 pipeline metadata / 生成后校验）

```json
{
  "dawn": {
    "schema_version": 1,
    "color_space": "oklch",
    "gamut": "srgb",
    "ref": {
      "void-black":        { "oklch": "oklch(0.115 0.012 260)",   "hex": "#030509", "role": "surface.void / letterbox" },
      "obsidian-monolith": { "oklch": "oklch(0.235 0.020 255)",   "hex": "#181f28", "role": "surface.monolith-controller / glossy black body" },
      "bone-white":        { "oklch": "oklch(0.94 0.016 85)",     "hex": "#f0ebdf", "role": "text.primary / 2001 bone / title" },
      "hal-crimson":       { "oklch": "oklch(0.56 0.215 26)",     "hex": "#d61c26", "role": "accent.hal / lightbar.hal / focal-emissive" },
      "agent-teal":        { "oklch": "oklch(0.80 0.135 185)",    "hex": "#27d9c9", "role": "accent.agent / lightbar.awake / bioluminescence" },
      "rainforest-moss":   { "oklch": "oklch(0.38 0.065 148)",    "hex": "#284c2e", "role": "surface.forest / Ape territory" },
      "ruined-concrete":   { "oklch": "oklch(0.55 0.01 80)",      "hex": "#75716b", "role": "surface.ruin / neutral-mid" },
      "desert-amber":      { "oklch": "oklch(0.76 0.125 75)",     "hex": "#dfa54d", "role": "accent.dawn / sunrise-warmth" },
      "monolith-gold":     { "oklch": "oklch(0.84 0.12 88)",      "hex": "#ebc669", "role": "accent.premium / text.display / lightbar.warm" },
      "cool-fog":          { "oklch": "oklch(0.82 0.022 225)",    "hex": "#b6c7cf", "role": "surface.fog / atmosphere" }
    },
    "ramps": {
      "monolithLight": [
        { "step": 950, "oklch": "oklch(0.115 0.012 260)",   "hex": "#030509" },
        { "step": 900, "oklch": "oklch(0.1975 0.020 258)",  "hex": "#10161f" },
        { "step": 850, "oklch": "oklch(0.28 0.021 256)",    "hex": "#222933" },
        { "step": 800, "oklch": "oklch(0.3625 0.019 253)",  "hex": "#373f48" },
        { "step": 700, "oklch": "oklch(0.445 0.015 250)",   "hex": "#4e555c" },
        { "step": 600, "oklch": "oklch(0.5275 0.008 245)",  "hex": "#676c6f" },
        { "step": 500, "oklch": "oklch(0.61 0.004 90)",     "hex": "#848380" },
        { "step": 400, "oklch": "oklch(0.6925 0.006 86)",   "hex": "#9e9c98" },
        { "step": 300, "oklch": "oklch(0.775 0.010 84)",    "hex": "#b9b5af" },
        { "step": 200, "oklch": "oklch(0.8575 0.014 84)",   "hex": "#d4d0c6" },
        { "step": 100, "oklch": "oklch(0.94 0.016 85)",     "hex": "#f0ebdf" }
      ],
      "halCrimson": [
        { "step": 900, "oklch": "oklch(0.25 0.08 22)",      "hex": "#400c0f" },
        { "step": 800, "oklch": "oklch(0.3275 0.1295 23)",  "hex": "#680311" },
        { "step": 700, "oklch": "oklch(0.405 0.1605 24)",   "hex": "#8c0518" },
        { "step": 600, "oklch": "oklch(0.4825 0.1917 25)",  "hex": "#b1091d" },
        { "step": 500, "oklch": "oklch(0.56 0.215 26)",     "hex": "#d61c26" },
        { "step": 400, "oklch": "oklch(0.6375 0.19 27)",    "hex": "#e84f47" },
        { "step": 300, "oklch": "oklch(0.715 0.16 28)",     "hex": "#f77669" },
        { "step": 200, "oklch": "oklch(0.7925 0.1175 29)",  "hex": "#fe9e8f" },
        { "step": 100, "oklch": "oklch(0.87 0.0685 30)",    "hex": "#fec4ba" }
      ]
    },
    "semantic": {
      "surface": { "void": "{ref.void-black}", "monolith": "{ref.obsidian-monolith}", "forest": "{ref.rainforest-moss}", "ruin": "{ref.ruined-concrete}", "fog": "{ref.cool-fog}" },
      "text": { "primary": "{ref.bone-white}", "display": "{ref.monolith-gold}", "muted": "{ramps.monolithLight.400}", "onBone": "{ref.void-black}" },
      "accent": { "hal": "{ref.hal-crimson}", "agent": "{ref.agent-teal}", "dawn": "{ref.desert-amber}", "premium": "{ref.monolith-gold}" },
      "lightbar": { "idle": "{ramps.monolithLight.500}", "hal": "{ramps.halCrimson.500}", "awake": "{ref.agent-teal}", "dawn": "{ref.desert-amber}", "warm": "{ref.monolith-gold}" },
      "focusRing": "{ref.agent-teal}"
    },
    "constraints": {
      "textOnVoid": "bone-white for body; monolith-gold for display; never hal-crimson/rainforest-moss/ruined-concrete",
      "textOnObsidian": "bone-white for body; monolith-gold/agent-teal/cool-fog for display; hal-crimson lightbar/graphic only",
      "never": ["monolith-gold on bone-white", "hal-crimson on ruined-concrete", "agent-teal on bone-white as text"],
      "rampLStep": { "monolithLight": 0.0825, "halCrimson": 0.0775 },
      "gradientInterpolation": { "lightbar": "oklab", "skyGlow": "oklch" }
    }
  }
}
```

---

## 8. 三条渐变配方（CSS，已采样验证色域）

> 三条配方在 OKLCH/OKLab 采样（每段 20 步 + 端点）结果：**0 超域**（`verify.mjs` exit 0）。生产实现时 `color-mix()` 可按需叠加在 stops 上，但主 stops 用已验证 token。

### 配方 A — 「巨石手柄灯带 · HAL 态」(`in oklab`！)
```css
.dawn-monolith-lightbar--hal {
  background: linear-gradient(90deg in oklab,
    var(--dawn-obsidian-monolith) 0%,
    var(--dawn-crimson-900) 10%,
    var(--dawn-crimson-700) 24%,
    var(--dawn-crimson-500) 44%,
    var(--dawn-crimson-300) 58%,
    var(--dawn-bone-white) 64%,
    var(--dawn-crimson-300) 70%,
    var(--dawn-crimson-500) 86%,
    var(--dawn-crimson-900) 94%,
    var(--dawn-obsidian-monolith) 100%);
  box-shadow:
    0 0 28px 6px color-mix(in oklab, var(--dawn-hal-crimson) 55%, transparent),
    inset 0 0 10px color-mix(in oklab, var(--dawn-bone-white) 40%, transparent);
}
```
- 实测中点（OKLab）：crimson-500→300 `#e75149`（h26.7 C.188）；crimson-300→bone `#f9b3a4`（h32.6 C.085）；obsidian→crimson-900 `#2e191d`（h8.7 C.035，无紫罗兰泄漏）。`[MEASURED: oklab-lightbar.log]`
- 若误用 `in oklch`：obsidian→crimson-800 中点为 `#391b41`（h319°, C.075 紫），避免。`[MEASURED: verify.log]`

### 配方 B — 「代理苏醒 · 荧光青绿」(`in oklch`，适合全屏氛围/灯带包围光)
```css
.dawn-agent-awake {
  background: radial-gradient(120% 90% at 50% 56% in oklch,
    var(--dawn-agent-teal) 0%,
    color-mix(in oklch, var(--dawn-agent-teal) 45%, var(--dawn-rainforest-moss)) 22%,
    var(--dawn-rainforest-moss) 46%,
    var(--dawn-obsidian-monolith) 72%,
    var(--dawn-void-black) 100%);
}
```
- 实测中点（OKLCH，teal→moss→obsidian→void）：`#349070`（L.590 C.100 h166.6）→ `#103639`（L.308 C.043 h201.5）→ `#0c1118`（L.175 C.017 h256.2）；0/63 超域。`[MEASURED: verify.log]`

### 配方 C — 「破晓地平线 · 废墟金门」(`in oklch`，天空/主视觉背景)
```css
.dawn-horizon {
  background: linear-gradient(180deg in oklch,
    var(--dawn-void-black) 0%,
    var(--dawn-obsidian-monolith) 26%,
    var(--dawn-mono-700) 42%,
    var(--dawn-ruined-concrete) 54%,
    var(--dawn-desert-amber) 72%,
    var(--dawn-monolith-gold) 84%,
    var(--dawn-bone-white) 100%);
}
```
- 实测中点（OKLCH）：void→obsidian `#0c1118`（h256.2）；obsidian→mono-700 `#323941`（h251.5）；mono-700→concrete `#5d6561`（h163.2，低色度绿灰过渡可接受）；concrete→amber `#a88c61`（h76.7）；amber→gold `#e5b55a`（h81.6）；gold→bone `#eed9a7`（h88）。0/126 超域。`[MEASURED: verify.log]`

---

## 9. 落地建议（供 Main / 其他 lane 引用）

- **Prompt 写法** `[INFERENCE]`：由于 AMR 图像模型无 palette 参数（MEASURED），在 prompt 中直接写入参考色名与 hex/oklch 语义，例如 `obsidian-monolith #181f28 monolithic game controller monolith with glowing hal-crimson #d61c26 light bar around central touchpad`、`agent-teal #27d9c9 bioluminescent rim light`、`desert-amber #dfa54d dawn horizon`、`bone-white #f0ebdf`；避免在一次画面同时让 crimson 与 teal 高饱和竞争（60-30-10）。
- **巨石手柄材质**：机身主色 `obsidian-monolith`，高光边用 `mono-800/700` 冷钢反射或 `cool-fog` 细边；触摸板灯带用语义 `--dawn-lightbar-hal`（HAL 态）/`--dawn-lightbar-awake`（代理苏醒）/`--dawn-lightbar-dawn`（破晓）；自定义扳机用 `ruined-concrete` 暗部 + `mono-600` 细节，不出现 Sony/PlayStation 文字或 logo。
- **字幕/排版**：`bone-white` on `void-black`（17.15:1 / APCA -95）为默认；标题可用 `monolith-gold`（10.13:1 / -72.7 on obsidian）；禁止 `hal-crimson` 做暗底正文。
- **后期 LUT/叠加**：若 pipeline 支持 ffmpeg/OKLab 调色，可按 §7.1 ramp 建立 1D LUT/gamma 映射；`void-black` 避免纯 `#000000`（保留 `#030509` 以维持暗部层次与 OLED 渐变）。`[INFERENCE]`

---

## 10. 未知 / 未验证项

1. **APCA 为自实现**（常量按 SAPC-APCA 0.1.9 W3 文档，自检 #fff/#000 = -107.9/+106.0）；未用官方 `apca-w3` 包或在线计算器复核，数值标为近似；对外无障碍合规前需复算。
2. **未做付费生成实测**：未用 `opdomp_image dryRun` 或真实模型验证 prompt+hex 的色彩还原；AMR 图像模型是否精确遵循 hex 未知。
3. **实际影片帧采样缺失**：未对 2001 / Dawn of the Planet of the Apes 原片取色（版权与素材不可用）；调色板源于叙事语义与设计约束，非原片测量。
4. **HDR/Display-P3 输出**：已验证 10 tokens 均在 P3 色域内（`p3_inGamut=true`），但未构建 HDR（Jzazbz/ICtCp）或 3D LUT；未验证印刷 D50。
5. **字体/排版配对**不在本 lane；与 lane 21（fonts-typography）需对齐 `monolith-gold` 标题用法与 `bone-white` 正文对比度。
6. **现有 lunar 提取脚本**仅验证对 3840×2160 图像可用；对 1080×1920 竖版帧需 ROI 适配（脚本 ROI 固定为横版坐标，`SOURCE: scripts/lunar_palette.mjs:26`），已记录但本 lane 未修改仓库。
7. 报告按 **DualSense 化巨石手柄** 更新完成；如后续灯带颜色状态命名需与视觉语法 lane（lane 28）统一，以本文件 §7.1 `--dawn-lightbar-*` 为准。
