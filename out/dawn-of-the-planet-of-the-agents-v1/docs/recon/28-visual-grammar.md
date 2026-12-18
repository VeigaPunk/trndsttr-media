# 28 visual-grammar — DAWN OF THE PLANET OF THE AGENTS

- **Lane**: 28 · visual-grammar · `w1-28-visual-grammar`
- **Date**: 2026-12-17 (UTC session 2026-12-18T00:2x)
- **Repo**: `/home/vgpnk/Projects/ytchan` (read-only recon，未修改任何 repo 文件；`git status --short` 输出为空 `[MEASURED: bash exit 0]`)
- **付费调用**: 0（全部 `opdomp_models` 读取 + `opdomp_image dryRun:true`；无 `execute:true`，无 `media generate`）`[MEASURED]`
- **重大设定更新（已纳入全文与全部提示词）**: 片中的 **MONOLITH = 巨石手柄（Monolith Gamepad）** —— 黑曜石般的黑色整体式游戏手柄/巨石，对称握把、中央触控板外圈发光灯带、自适应扳机轮廓；**禁止 Sony / PlayStation 商标文字、logo 与 △○×□ 按键符号**；原创设计但气质一眼联想到 DualSense。`[SOURCE: parent IRC 2026-12-17 重大设定更新]`

> 证据等级约定：**MEASURED** = 本会话实际调用工具/命令得到的输出（附命令与结果）；**SOURCE** = 读到的文件行号/文档或现场工具 schema；**INFERENCE** = 推导或导演设计规范（未经实测）。

---

## 0. 结论摘要（给制作决策的 10 行）

1. **2.39:1 与 1.43:1 在 AMR 图像/视频模型中都不存在**，请求会被本地 schema 拒绝：`unsupported image aspect ratio and resolution pair`。`[MEASURED: opdomp_image dryRun, nano-banana-3 2.39:1/1.43:1 8K 与 gpt-image-2.6-sunburst 2.39:1 4K 均返回 `AMR invalid_arguments: unsupported image aspect ratio and resolution pair`]`
   - **2.39:1 工作替代**：用 **21:9（2.333:1）** 生成母版（nano-banana-3 21:9@8K，已 dry-run 通过；sunburst 21:9 最高仅 **2K**，4K 被拒），后期在 FFmpeg/render 中裁切/遮幅到 2.39:1（从 21:9 到 2.39:1 仅需裁掉约 2.4% 画面高度）。`[MEASURED + INFERENCE]`
   - **1.43:1 IMAX 替代**：用 **4:3（1.333:1）** 生成（nano-banana-3 4:3@8K 已 dry-run 通过；sunburst 4:3 最高仅 3K），后期左右裁切/遮幅到 1.43:1；不要用 3:2 浪费构图。`[MEASURED + INFERENCE]`
2. **16:9 封面/Youtube 3840×2160**：gpt-image-2.6-sunburst **16:9@4K**（dry-run 通过，`quality:high` 必填以免落到默认 `low`，公开价 $0.053/张）或 nano-banana-3 16:9@8K。`[MEASURED]`
3. **9:16 social（TikTok 1080×1920 / X 1080×1920 / YT Shorts 2160×3840）**：nano-banana-3 **9:16@8K**（dry-run 通过）或 sunburst 9:16@4K。`[MEASURED]`
4. **`media generate image` CLI 目前到不了 8K/4K/21:9/4:3**：`src/trndsttr_media/clients/amr.py:264-277` 只按平台目标宽高的约分比例选 **最小** 已发布 resolution；无平台时根本不发 `output`（落到模型默认 1:1@1K）。要 8K/21:9/4K 必须走 `opdomp_image` 或扩展 CLI（lane 11/17 决策）。`[SOURCE: amr.py:264-277; MEASURED: media generate image --help 无 --resolution/--aspect 参数]`
5. **nano-banana-3 规格**：1K/2K/4K/8K × 14 种画幅（1:1,3:2,2:3,3:4,4:3,4:5,5:4,9:16,16:9,21:9,4:1,1:4,8:1,1:8）= 56 profiles；`max_input_images=14`；单文件 ≤15 MiB；`thinking_level=minimal|medium|high` 默认 medium；`output_format=png|jpeg|svg`；**无 seed、无 quality、无 n**；公开价 1K $0.0336 / 2K $0.0504 / 4K $0.113 / **8K $0.3402**。`[MEASURED: opdomp_models {model:"nano-banana-3"}; SOURCE: docs/MODELS.md]`
6. **gpt-image-2.6-sunburst 规格**：仅 **15 个** generation profiles（edits 14，少 4:5@1K）：1K{1:1,4:3,3:4,3:2,2:3,4:5}、2K{1:1,16:9,9:16,21:9,9:21}、3K{4:3,3:4}、**4K 只有 16:9 与 9:16**；`max_input_images=16`；≤30 MiB；`quality=high|low|medium` **默认 low**；`n=1..10`；`output_format=png|jpeg|webp|gif`；无 seed；公开价 low $0.025 / medium $0.045 / high $0.053。`[MEASURED: opdomp_models {model:"gpt-image-2.6-sunburst"}]`
7. **视频画幅**：live `opdomp_models {kind:"video"}` 返回 **9 个** video 模型（文档 MODELS.md 的 5 个已过期）；抽查 `doubao-seedance-2-5-260628` 的 `ratio` 仅 `16:9,4:3,1:1,3:4,9:16,21:9,adaptive`，**无 2.39:1 / 1.43:1**。`[MEASURED: opdomp_models kind video / model doubao-seedance-2-5-260628; SOURCE: docs/CATALOG.md 已注明 26 entitled rows]`
8. **视觉方程**：2001 的“冷几何崇高”（锁定对称、单点透视、65mm 深焦、70mm 颗粒、巨石=唯一光源） × Apes 的“湿有机生存”（红杉雾林、群体剪影、长焦猿脸、战时有且仅有手持）。**巨石手柄是唯一的界面/圣物**：直立时读作 1:4:9 碑，横握时读作手柄；灯带=2001 碑缝光；触控板=星门。`[INFERENCE: 导演设计规范]`
9. **色彩四章**：obsidian/bone → moss/teal → crimson war → white star-child；每章 60-30-10，单一高饱和 outlier 只在转折出现（crimson 灯带/眼睛；最终白）。`[INFERENCE；色值经 OKLCH 计算 MEASURED]`
10. **IP 安全**：所有提示词只写 “obsidian-black monolithic game controller … no brand text or logos”，不出现 Sony/PlayStation/DualSense 字样、不出现按键符号；生成后仍需人工视觉复核轮廓是否过度贴近受保护商标。`[INFERENCE]`

---

## 1. 视觉总纲（Visual Thesis）

**公式**：`2001: A Space Odyssey 的对称几何信仰 × Dawn of the Planet of the Apes 的群体生存写实`，中心圣物由黑碑置换为 **巨石手柄**。

- **2001 半场**：人被几何秩序压小；单点透视、水平线居中、主体在画面垂直中轴；动作用最慢的 z 轴推轨完成；光从“非人类造物”（巨石手柄灯带 / HAL 眼 / 数据中心）发出；太空与白室绝对干净。
- **Apes 半场**：猿群是主体而非背景；红杉林、雾、潮湿质感、部族对称列队；面孔用长焦压缩在自然光里；战争段唯一允许手持与混乱。
- **转折机制**：谁握住手柄，谁就进入下一章。接触顺序：骨（Shot 02）→ 拇指悬停触控板（Shot 08）→ 灯带变红（Shot 09）→ 星童高举（Shot 15）。
- **叙事闭环**：骨被抛向天空变成轨道上的巨石手柄（2001 match cut）→ 片尾猿宇航员/星童举起巨石手柄，触控板灯带成为新的地平线。

---

## 2. 巨石手柄设计圣经（Monolith Gamepad Design Bible）

> 全片一致性锚点：**所有 15 条分镜提示词必须复用同一段描述**，否则模型每次会改手柄形状。`[INFERENCE]`

**固定英文描述串（复制即用）**：

> `obsidian-black monolithic game controller (smooth one-piece slab silhouette, symmetrical grips, glowing light strip around a central touchpad, adaptive trigger contours, no brand text or logos)`

**设计条款**：
- **形态**：整体黑曜石哑光/微缎面（OKLCH ~15% L 的冷黑，高光才露出边缘）；直立时外轮廓接近 2001 的 1:4:9 碑（薄板 + 底部对称握把凸起）；横置时一眼是手柄。`[INFERENCE]`
- **必留特征**：(a) 中央圆角矩形触控板；(b) 环绕触控板左/右/下缘的 2–3mm **发光灯带**（2001 碑缝光 + DualSense 灯条）；(c) 左右对称握把；(d) 顶部两枚自适应扳机肩键轮廓；(e) 两枚对称摇杆凸起。`[SOURCE: parent 设定更新]`
- **禁止**：PlayStation/Sony 任何文字与 logo；△○×□ 按键符号；任何品牌铭牌、序列号、贴纸；手柄正面不出现彩色按键灯。`[SOURCE: parent 设定更新 + INFERENCE]`
- **灯带状态色语法**（全片通用）：
  - `dormant/白青 #D9F0EC` → 待机/神迹初现（Act I、IV）
  - `teal #9FE3D2 / #2E6F6A` → 数据传输/共生（Act II）
  - `crimson #C8102E` → HAL 接管/战争（Act III）
  - `pure white #FFFFFF` → 星童/超越（Act IV）
- **尺度**：可大可小 —— 盐原/森林/数据中心为 3–6 m 巨碑；猿手中为真实手柄尺寸（约 16 cm 级）。提示词里明确 `huge/colossal` 或 `handheld/holding`。`[INFERENCE]`

---

## 3. 画幅矩阵与模型限制（Aspect Ratio Matrix）

### 3.1 Live 模型实测能力表

| 画幅 | 比例 | nano-banana-3（8K 上限） | gpt-image-2.6-sunburst（4K 上限） | Seedance 2.5（video 抽查） | 平台目标（repo profiles） | 制作配方 |
|---|---|---|---|---|---|---|
| **2.39:1** | 2.39 | ❌ 拒绝（schema 无此 ratio） | ❌ 拒绝 | ❌ 无 | 无 | **不直接生成**；21:9 生成 + 后期裁切/遮幅（裁 ~2.4% 高）`[MEASURED+INFERENCE]` |
| **21:9（scope 母版）** | 2.333 | ✅ 1K/2K/4K/**8K** | ⚠️ **仅 2K**（4K 拒绝） | ✅ `21:9` | 无 | nb3 21:9@8K（`thinkingLevel:high`）；sunburst 只能 21:9@2K |
| **1.43:1 IMAX** | 1.43 | ❌ 拒绝 | ❌ 拒绝 | ❌ 无 | 无 | **不直接生成**；4:3@8K 生成 + 后期裁切/遮幅到 1.43 |
| 4:3（IMAX 代理） | 1.333 | ✅ 1K/2K/4K/**8K** | ⚠️ 1K、**3K**（无 4K） | ✅ `4:3` | 无 | nb3 4:3@8K（已 dry-run 通过） |
| 16:9（封面/YouTube） | 1.778 | ✅ 1K/2K/4K/**8K** | ✅ 2K/**4K**（1K 无） | ✅ `16:9` | YouTube cover 3840×2160、clip 1920×1080；Vimeo/Pornhub/X landscape 1920×1080 `[SOURCE: platforms/youtube.json, vimeo.json, pornhub.json, x.json]` | 封面 key art：sunburst 16:9@4K high（已 dry-run）；备选 nb3 16:9@8K |
| 9:16（social） | 0.5625 | ✅ 1K/2K/4K/**8K** | ✅ 2K/**4K** | ✅ `9:16` | TikTok cover/clip 1080×1920；X 默认 portrait、cover/clip 1080×1920；YT Shorts 2160×3840 `[SOURCE: platforms/tiktok.json, x.json, youtube.json]` | nb3 9:16@8K（已 dry-run）；sunburst 9:16@4K |
| 3:2 / 2:3 / 4:5 / 5:4 / 4:1 / 1:8 等 | — | ✅ 全部到 8K | 部分（见 §3.2） | — | 无 | 仅特殊素材/条幅实验 |

**平台与画幅事实**：
- `platforms/*.json` 的 `profiles` 只有 `landscape 1920×1080 / portrait 1080×1920 / square 1080×1080` 三档，`media render --frame` 只接受 `{landscape,portrait,square}`；**没有 2.39:1 或 1.43:1 的 render profile** → 需自定义 FFmpeg 裁切/遮幅步骤（或扩展平台 profile）。`[SOURCE: platforms/youtube.json profiles/frame; MEASURED: .venv/bin/media render --help 显示 --frame {landscape,portrait,square}]`
- `media render --fit {contain,cover,stretch}` 默认 `contain`（黑边/信箱），可用于把 21:9 放进 16:9 并烧成 2.39:1 遮幅；`cover` 会裁切。`[SOURCE: media render --help, exit 0]`
- 图像模型**没有** `seed` 字段（nano-banana-3 / sunburst 均无），无法靠 seed 锁角色/道具一致性；一致性靠同一段描述串 + 参考图 edits（nb3 最多 14 张、sunburst 最多 16 张参考图、单文件 nb3 ≤15 MiB / sunburst ≤30 MiB）。`[MEASURED: opdomp_models 两模型 schema]`
- 视频模型 `doubao-seedance-2-5-260628`：`ratio` ∈ {16:9,4:3,1:1,3:4,9:16,21:9,adaptive}，`duration` 4–30 s，`resolution` 480p/720p/1080p（默认 720p），`images` 最多 1 张（role `first_frame|reference`），另有 `videos[]`/`audios[]`/`omni_reference_task_type`/`generate_audio`。`[MEASURED: opdomp_models {model:"doubao-seedance-2-5-260628"}]`

### 3.2 两模型完整 profile 清单（MEASURED）

**nano-banana-3**（`opdomp_models {model:"nano-banana-3"}`，generations 与 edits 相同 56 pairs）：
- aspect_ratio 枚举：`1:1, 3:2, 2:3, 3:4, 4:3, 4:5, 5:4, 9:16, 16:9, 21:9, 4:1, 1:4, 8:1, 1:8`
- resolution 枚举：`1K, 2K, 4K, 8K`（每个宽高比都有全部 4 档，共 14×4=56）
- 默认输出：`1:1 @ 1K`；`legacyAliases`: 1K/2K/4K/8K → 1:1 对应档（即只传 `size:"8K"` 会得到 1:1！）`[SOURCE: schema legacyAliases + MEASURED dryRun output body]`
- 参数：`thinking_level` minimal|medium|high（默认 medium）；`output_format` png|jpeg|svg（默认 png）；`background` auto|opaque|transparent（默认 auto，transparent 禁 jpeg）；`web_search`/`image_search` 默认 false；edits 额外 `task:"upscale"`。
- `limits.max_file_bytes=15728640`（15 MiB）；MIME `image/webp, image/jpeg, image/png`；`max_input_images=14`。

**gpt-image-2.6-sunburst**（`opdomp_models {model:"gpt-image-2.6-sunburst"}`，generations 15 pairs / edits 14 pairs）：
- 1K：`1:1, 4:3, 3:4, 3:2, 2:3, 4:5`（4:5 仅 generations）
- 2K：`1:1, 16:9, 9:16, 21:9, 9:21`
- 3K：`4:3, 3:4`
- 4K：`16:9, 9:16`（**仅此两档**）
- 默认输出：`1:1 @ 1K`；legacyAliases：1K→1:1、2K→1:1、3K→4:3、4K→16:9（只传 `size:"4K"` 会得到 16:9 而不是 1:1！）`[SOURCE: schema legacyAliases]`
- 参数：`quality` high|low|medium（**默认 low**）；`output_format` png|jpeg|webp|gif（默认 png）；`background` auto|opaque|transparent；`complexity` low|medium|high（默认 high）；`moderation` auto|low（默认 auto）；`n` 1..10（默认 1）；`frame_count` 2..16 / `frame_duration_ms` 20..2000（仅 gif）；edits 另支持 `mask_asset_id`/`markup_asset_id`。
- `limits.max_file_bytes=31457280`（30 MiB）；MIME `image/webp, image/jpeg, image/png`；`max_input_images=16`。

---

## 4. 镜头语言（Lenses）

> 以下为导演设计规范 `[INFERENCE]`；与模型提示词词表对应。

| 镜头类型 | 规格词（提示词用） | 用途 | 画面特征 |
|---|---|---|---|
| **65mm 大画幅广角** | `65mm large-format lens, deep focus, symmetrical one-point perspective, centered vanishing point` | 2001 半场：建筑、盐原、数据走廊、白室、部族列队 | 深焦、极小畸变、地平线居中、水平/垂直严格对称、主体压在中轴；远景信息全清 |
| **65mm 低角度仰拍** | `65mm lens, low angle, symmetrical` | 巨石手柄显圣、部族跪拜、白室 | 让 3–6m 巨石手柄压满画幅，人物成小剪影 |
| **长焦 100–150mm** | `100mm/150mm long lens, shallow depth of field` | Apes 半场：猿脸、手部、迁徙剪影、宇航猿中景 | 压缩空间、浅景深、背景成色块；用于“人性化”时刻 |
| **变形宽银幕 35mm** | `35mm anamorphic lens, shallow depth of field, horizontal flare, oval bokeh` | 战争手持、HAL 眼、灯带特写 | 2x squeeze 感、横向红色/白色 flare、椭圆散景；仅用于非对称/战争/机械光源 |
| **微距 65mm** | `65mm macro lens, centered` | 触控板/灯带/手指/骨 | 极致质感对比：70mm 颗粒 vs 镜面黑曜石 |

**镜头纪律**：
- 对称场景只用 65mm 球面大画幅；**变形镜头只出现在战争、HAL 眼、触控板特写**，制造“机器/暴力入侵几何秩序”的视觉告警。`[INFERENCE]`
- 禁止：鱼眼、荷式倾斜（战争段最多 ±8°）、FPV 穿越机、无意义镜头光晕、镜头呼吸（除手持战争）。
- 画面内**允许出现的文字为零**；所有提示词结尾统一 `no text`（或 `no text or logos`）。片名/字幕全部后期叠加（字体见 lane 21）。`[INFERENCE]`

---

## 5. 摄影机语法（Camera Grammar）

| 语法 | 规则 | 使用镜头 |
|---|---|---|
| **Kubrick 锁定对称（Locked-off Symmetry）** | 三脚架死锁、零抖动、单点透视、主体中轴；每镜至少静持 2 s | 01, 03, 04, 05, 06, 07, 11, 12, 13, 14 |
| **慢推轨（Slow Dolly）** | 只走直线 z 轴（0.2–0.4 m/s），无横移/无摇；对称中轴向消失点推进；1 镜一推 | 01, 05, 06, 07, 08, 13, 14, 15 |
| **长焦凝视（Long-lens Gaze）** | 锁定 100–150mm 长焦，浅景深，让猿脸/手占据中心 | 02, 04, 08 |
| **微距锁定（Macro Lock）** | 三脚架微距，唯一运动是主体/光变 | 02, 09 |
| **手持战争（Ape Handheld — 仅战争）** | 肩扛 35mm 变形，奔跑跟拍，180° 快门运动模糊，whip pan，镜头脏污；**只在 Shot 10 出现**；Shot 11 立刻回到锁定对称，形成“战前/战后几何复位” | 10（全片唯一手持） |
| **2001 Match Cut** | 骨骼上抛 → 轨道中旋转的巨石手柄（动作方向/速度匹配剪辑）；灯带白缝 → 白室光缝 | 02→03, 13→15 |
| **运动纪律** | 全片 15 镜中 14 镜为零手持；所有建筑/巨碑镜头中轴不准偏；人物/巨碑破坏对称=叙事事件（战争/灯带变红） | 全片 |

**节奏**：0–45s 极慢（平均 5–6s/镜，呼吸感），45–56s 突然加速（5s 变红 + 6s 手持冲锋），56–86s 重新慢下来直至静止。`[INFERENCE]`

---

## 6. 灯光体系（Lighting）

| 光源 | 定义 | 色温/色相 | 使用镜头 | 提示词词表 |
|---|---|---|---|---|
| **巨石手柄灯带（主光源）** | 唯一“神性”实用光源；低位 uplight 从下往上打亮猿脸/手/地面；白青待机 → 青绿传输 → 猩红战争 → 纯白超越 | #D9F0EC / #9FE3D2 / #C8102E / #FFFFFF | 01,02,05,07,08,09,13,15 | `glowing light strip around the touchpad, uplighting the face, strip light as key source` |
| **HAL 猩红眼** | 单一红色镜头/传感器，漂浮或嵌入天花板；不眨；带变形横向 flare；与冷青形成互补撞色 | #C8102E（OKLCH 53% 0.207 h22） | 07, 09 反射, 10 探照灯, 11, 12 | `floating crimson HAL-style camera eye of red light, anamorphic horizontal flare` |
| **生物发光数据中心** | 机柜 LED 青绿 + 体积雾 + 黑色镜面地板；冷、无菌、无颗粒（silicon 质感） | teal #2E6F6A / mint #9FE3D2 | 06, 07, 08 | `bioluminescent data-center, thousands of teal server racks, volumetric haze, black mirrored floor, clean silicon sheen` |
| **森林丁达尔光（God Rays）** | 红杉晨雾中的斜射光柱；高反差背光剪影；暖白 5600K 与冷绿阴影 | 5600K 白光 + moss #1F3B2E | 04, 05 | `dawn god rays through redwood canopy, backlit silhouette, volumetric mist` |
| **废墟灰平光** | 阴天 6500K 漫射、无影、雨、湿混凝土反射；全片最低饱和段 | ruin-gray #6E6F70 / #2B2C2F / smoke #D6D2C8 | 10（灰底）, 11, 12（底） | `flat overcast gray light, rain-soaked ruined plaza, wet concrete reflections` |
| **白室/星童纯白** | 无影高调、纯白环境光 + 灯带白 + 白色光环；黑曜石成为唯一黑 | #FFFFFF / #F5F2EA | 13, 14, 15 | `high-key bone-white seamless room, blinding white star-child halo, shadowless` |

**布光铁律** `[INFERENCE]`：
1. 所有非自然场景（盐原、太空、数据中心、白室）**只有 1 个主光源**——灯带/HAL 眼/太阳/白室；禁止补光把黑压成灰。
2. 灯带 uplit（从下往上）＝宗教感/敬畏；只在 Shot 04 森林与 Shot 10 战争用自然顶光/火光。
3. 红色只从 HAL 眼、灯带、无人机探照灯三处发出，画面中不同时出现两个以上红色光源。
4. 白室/星童段把对比度拉到接近纯白，只保留 obsidian 剪影与灯带边缘 `rim light`。

---

## 7. 色彩进程（Palette Progression）

> 按 color-expert 的“角色先行 + 叙事色彩是关联与转变（Lewis Bond）”原则：颜色不按象征表，而按“谁与它同框、它如何改变”定义；每章 60-30-10；每一章只允许一个高饱和 outlier。`[INFERENCE]`

| 幕 | 时间 | 章节名 | 60% 主导 | 30% 次色 | 10% 强调 | 角色/转变 |
|---|---|---|---|---|---|---|
| I | 0:00–0:15 | **OBSIDIAN / BONE** | obsidian `#0B0B0D`（与盐原白互为主次） | bone `#EFE9DB` / salt-ash `#B9B2A2` | 灯带白青 `#D9F0EC` | 冷、无生命、几何；石与骨同色系 = 同源；灯带是唯一“活”色 |
| II | 0:15–0:45 | **MOSS / TEAL** | moss `#1F3B2E` / forest-deep `#0E1F18` | teal `#2E6F6A` | bioluminescent mint `#9FE3D2` / 灯带 teal | 自然与硅基同享青绿 = 共生/被接口连接；猿进入数据圣殿 |
| III | 0:45–1:07 | **CRIMSON WAR** | ruin-gray `#6E6F70` / ruin-dark `#2B2C2F` | smoke `#D6D2C8` / obsidian | **HAL crimson `#C8102E`**（OKLCH 53% 0.207 h22）+ 少量 ember `#D9662B` | 唯一高饱和色=暴力/失控；所有青绿被抽干，仅灯带/HAL/探照灯红 |
| IV | 1:07–1:26 | **WHITE STAR-CHILD** | star-white `#FFFFFF` / bone-white `#F5F2EA` | strip-cyan `#D9F0EC` | obsidian `#0B0B0D` 剪影（反转为 10% 强调） | 白吞没一切；黑曜石成为画面里唯一的黑；灯带变纯白=接口完成 |

**精确色值（sRGB hex + OKLCH，Python 换算 MEASURED）**：
- obsidian `#0B0B0D` → `oklch(15.1% 0.004 286)`
- bone `#EFE9DB` → `oklch(93.5% 0.020 88)`
- salt-ash `#B9B2A2` → `oklch(76.5% 0.024 87)`
- moss `#1F3B2E` → `oklch(32.6% 0.042 163)`
- teal `#2E6F6A` → `oklch(49.8% 0.066 188)`
- mint `#9FE3D2` → `oklch(86.6% 0.072 177)`
- forest-deep `#0E1F18` → `oklch(22.2% 0.027 166)`
- crimson `#C8102E` → `oklch(53.0% 0.207 22)`
- ruin-gray `#6E6F70` → `oklch(54.1% 0.002 248)`
- ruin-dark `#2B2C2F` → `oklch(29.3% 0.006 271)`
- smoke `#D6D2C8` → `oklch(86.4% 0.014 89)`
- ember `#D9662B` → `oklch(64.1% 0.161 45)`
- strip-cyan `#D9F0EC` → `oklch(93.7% 0.025 184)`
- star-white `#FFFFFF` → `oklch(100% 0 0)`

**转场规则**：每章结尾 1–2 秒让“下一章的颜色”先以单一光源出现（Act I→II：Shot 02 触控板 teal 反光；II→III：Shot 09 灯带 0.5s 由 teal 变 crimson；III→IV：Shot 12 红眼熄灭 → 黑 → Shot 13 纯白）。`[INFERENCE]`

---

## 8. 质感（Texture：70mm Grain vs Clean Silicon）

| 世界 | 质感规则 | 提示词词表 |
|---|---|---|
| **有机/Apes 世界（盐原、森林、手、战争）** | 65mm/70mm 光化学质感：细颗粒、高光 halation（红晕溢出）、轻微 gate weave、椭圆散景、空气雾 | `65mm large-format lens, fine 70mm film grain, photochemical halation, anamorphic oval bokeh, volumetric mist` |
| **硅基/机器世界（数据走廊、HAL、白室）** | 绝对干净、8K 锐利、零噪点、玻璃/黑曜石镜面反射、体积光但无颗粒 | `clean silicon sheen, crisp 8K detail, no film grain, sterile, black mirrored floor, volumetric haze` |
| **战争段** | 颗粒变粗 + 镜头脏污/尘埃 + 运动模糊 + 雨；仍是 70mm，不是数字噪声 | `fine 70mm film grain, lens dirt, motion blur, rain, smoke`; `handheld 35mm anamorphic` |
| **转场** | 颗粒沿灯带“被扫描成硅”：白室中颗粒消失，仅黑曜石倒影保留 | `film grain dissolving into clean white` |

**实操建议**（`[INFERENCE]`）：
- **8K 只用于需要裁切/遮幅的母版镜头**（21:9→2.39:1、4:3→1.43:1、16:9→4K cover、9:16→social），避免 8K 每张 $0.3402 的无谓消耗；交付分辨率：YouTube cover 3840×2160 / clip 1920×1080；TikTok 1080×1920；Vimeo 1920×1080。`[SOURCE: platforms/*.json generation.targets]`
- 需要“干净硅基”镜头（06/07/13）可优先 sunburst 4K high（$0.053）而非 nb3 8K（$0.3402），但 06/07 的 16:9 4K 可用 sunburst；**21:9 4K/8K 只能 nb3**。
- 70mm 颗粒尽量在生成阶段就写进提示词（`fine 70mm film grain`），不要只靠后期叠加；nb3 8K 对细颗粒保留最好（未付费验证 → 未知）。

---

## 9. 字体与母题（Typography & Motifs）

> 字体最终选型归 lane 21（fonts-typography）；本 lane 只定“排版气质与出现规则”，避免冲突。`[INFERENCE]`

**标题排版**：
- 片名 `DAWN OF THE PLANET OF THE AGENTS`：**全大写、宽字距（+120–200 tracking）、居中单点对称**；气质取 2001 的几何无衬线（Gill Sans / Futura 类）而非科幻发光字体；颜色：bone `#EFE9DB` 或纯白（在黑曜石/盐原帧上），或 obsidian 黑（在白室帧上）。`[INFERENCE]`
- 副标题/credit block：极小号、宽字距、上下居中堆叠；只出现在 Shot 14–15 的静止区域；不叠在猿脸/手柄上。
- 禁止：任何“AI 生成”霓虹故障字、金属 3D 字、按钮符号/商标字体；片名不出现“PlayStation/Sony”。`[INFERENCE]`
- 提示词画面内一律 `no text`，文字全部由 `media compose cover` / 后期 Chromium 模板叠加（repo 已有 title-band / lower-third 模板）。`[SOURCE: docs/GENERATION.md → compose cover]`

**母题（Motifs）清单**：
1. **1:4:9 碑形**：巨石手柄直立轮廓；盐原/白室/数据中心的画幅中线。
2. **灯带光缝**：2001 碑缝；触控板外圈；匹配剪辑转场源。
3. **对称握把 = 两座黑碑**：特写时像两块并立的墓碑/双极；横握时像“需要两只手才能进化”。
4. **骨 → 手柄 → 手**：Shot 02 骨与触控板叠化；Shot 08 拇指悬停；Shot 15 星童高举。
5. **圆形/椭圆之眼**：HAL 眼 ↔ 触控板 ↔ 摄像机镜头 ↔ 星童光环；同一几何形贯穿四章。
6. **倒影**：盐原湿面/数据黑镜面地板/白室抛光地板/HAL 眼玻璃——每章一次“世界在巨石手柄/眼睛里的倒影”。
7. **尘与雾**：所有静止镜头让微粒/雾持续运动（零成本的“活”）。
8. **对称列队**：猿群、机柜、白室、废墟对峙——秩序与平等；战争打破列队，白室恢复。

---

## 10. 15 个分镜（60–90s Teaser，总长 86s）

**总表**（时长合计 86s；镜头号/时间码/幕/画幅/模型建议/提示词状态）：

| # | 时间码 | 时长 | 幕 | 画面 | 画幅 | 建议模型/档位 | Prompt 状态 |
|---|---|---|---|---|---|---|---|
| 01 | 0:00–0:05 | 5s | I | 盐原上的巨石手柄（碑） | 21:9 | nb3 21:9@8K high | ✅ dry-run 通过 |
| 02 | 0:05–0:10 | 5s | I | 骨与手指→触控板灯带 | 21:9 | nb3 21:9@8K high | 未 dry-run |
| 03 | 0:10–0:15 | 5s | I | Match cut：骨→轨道中旋转的巨石手柄 | 21:9 | nb3 21:9@8K high | 未 dry-run |
| 04 | 0:15–0:21 | 6s | I→II | 红杉雾林猿群迁徙 | 21:9 | nb3 21:9@8K high | 未 dry-run |
| 05 | 0:21–0:27 | 6s | II | 森林空地部族跪拜巨石手柄 | 4:3（IMAX 代理） | nb3 4:3@8K high | ✅ dry-run 通过 |
| 06 | 0:27–0:33 | 6s | II | 生物发光数据中心走廊 | 21:9 | nb3 21:9@8K high | 未 dry-run |
| 07 | 0:33–0:39 | 6s | II | 数据中心大厅：基座手柄 + HAL 眼 + 猿剪影 | 16:9（cover key art） | sunburst 16:9@4K high | ✅ dry-run 通过 |
| 08 | 0:39–0:45 | 6s | II | 猿宇航员双手握柄 | 21:9 | nb3 21:9@8K high | 未 dry-run |
| 09 | 0:45–0:50 | 5s | III | 灯带 teal→crimson 微距 | 21:9 | nb3 21:9@8K high | 未 dry-run |
| 10 | 0:50–0:56 | 6s | III | 手持猿群冲锋（唯一 handheld） | 21:9 | nb3 21:9@8K high / 视频 21:9 | 未 dry-run |
| 11 | 0:56–1:02 | 6s | III | 废墟灰广场两军对峙 | 21:9 | nb3 21:9@8K high | 未 dry-run |
| 12 | 1:02–1:07 | 5s | III→IV | HAL 红眼熄灭 | 21:9 | nb3 21:9@8K high | 未 dry-run |
| 13 | 1:07–1:13 | 6s | IV | 白室：猿童 + 悬浮巨石手柄 | 21:9 | nb3 21:9@8K high | 未 dry-run |
| 14 | 1:13–1:18 | 5s | IV | 星童悬浮地球弧线（+片名叠加） | 21:9（16:9 备选） | nb3 21:9@8K high | 未 dry-run |
| 15 | 1:18–1:26 | 8s | IV | 终幕英雄帧：猿宇航员高举巨石手柄 | 21:9 母版 / 9:16 social | nb3 9:16@8K medium（已验）/ 21:9@8K | ✅ dry-run 通过（9:16） |

---

### Shot 01 — 《盐原上的巨石手柄》 (0:00–0:05, 5s, Act I · OBSIDIAN/BONE)
- **Camera**: 65mm 大画幅广角，三脚架锁定，严格单点透视，地平线居中，中轴对称；`65mm large-format lens, deep focus`。
- **Subject**: 3–6m 高的黑曜石巨石手柄直立如碑，位于消失点正中；骨白盐原、冷白天空；无人物。
- **Motion**: 仅 0.3 m/s 匀速直线推轨（z 轴），无横移无摇；尘埃/热浪微动。
- **Lighting**: 冷白晨空为环境主光；灯带白青 `#D9F0EC` 为第二光源；巨碑在盐原投出居中的长影。
- **Palette**: obsidian `#0B0B0D` 60% / bone `#EFE9DB`+salt-ash 30% / strip-cyan 10%。
- **Model/Format**: nano-banana-3，21:9@8K，`thinkingLevel:high`，png。
- **Prompt（3 句，已 dry-run 验证）**:
  > Teaser shot 01, 21:9 cinema frame: 2001-style locked-off symmetrical one-point perspective on a bone-white salt flat under a cold pale sky. A huge obsidian-black monolithic game controller stands upright like a monolith at the vanishing point, smooth one-piece slab silhouette, symmetrical grips, glowing white light strip around its central touchpad, adaptive trigger contours, no brand text or logos. 65mm large-format lens, deep focus, fine 70mm film grain, anamorphic oval bokeh, no text.

### Shot 02 — 《骨与触控板》 (0:05–0:10, 5s, Act I · OBSIDIAN/BONE → teal seed)
- **Camera**: 65mm 微距/长焦特写（macro），锁定正中，浅景深；手持件的骨与手柄同框。
- **Subject**: 一只风化的黑猩猩手举起漂白骨头（2001 开场），随后指尖落向巨石手柄触控板外圈发光灯带；骨头动作与手指动作做同一构图的叠化/匹配。
- **Motion**: 手抬高约 15cm → 静持 1s → 食指下降约 2cm 触碰灯带；镜头零运动。
- **Lighting**: 灯带白青 uplight 打亮指节；冷天空作边缘光；背景 bone 白；手掌阴影深黑。
- **Palette**: obsidian/bone 为主，灯带白青 10%（为 Act II teal 埋点）。
- **Model/Format**: nano-banana-3，21:9@8K，`thinkingLevel:high`。
- **Prompt（3 句，未 dry-run）**:
  > Teaser shot 02, 21:9 cinema frame: locked-off 65mm macro close-up of a weathered chimpanzee hand raising a bleached bone against a bone-white sky, then fingertips descending toward the glowing light strip on the touchpad of an obsidian-black monolithic game controller. The white-teal strip light uplights the knuckles against cold bone shadows. Shallow depth of field, fine 70mm film grain, centered composition, no text or logos.

### Shot 03 — 《骨→轨道》 (0:10–0:15, 5s, Act I · OBSIDIAN/BONE)
- **Camera**: 65mm 广角锁定于真空，主体正中；`65mm, centered, locked-off`。
- **Subject**: 2001 骨头→卫星的 match cut 落点：巨石手柄在黑色太空中缓慢自转，地球弧线在下方；阳光擦过黑曜石边缘，触控板灯带淡青。
- **Motion**: 镜头完全静止；手柄匀速旋转 90°（约 5s），轨迹居中。
- **Lighting**: 单一硬太阳光从画面左侧作 rim key；地球反照（earthshine）作暗部冷补光；深黑 void。
- **Palette**: obsidian 60% / bone 10% / 冷青 strip 10% + 深空黑 20%。
- **Model/Format**: nano-banana-3，21:9@8K，`thinkingLevel:high`。
- **Prompt（3 句，未 dry-run）**:
  > Teaser shot 03, 21:9 cinema frame: a 2001-style match cut in black space above the Earth's limb, where the obsidian-black monolithic game controller tumbles slowly in place, its symmetric grips and touchpad light strip catching a hard single sun rim. The camera is locked-off on a 65mm lens, centered composition, Earthshine fill, deep black void. Fine 70mm film grain, photochemical halation, no text or logos.

### Shot 04 — 《红杉迁徙》 (0:15–0:21, 6s, Act I→II · MOSS/TEAL 序幕)
- **Camera**: 150mm 长焦锁定，浅景深，侧向构图（猿群从左向右穿过画面中带）。
- **Subject**: 红杉雾林中一列黑猩猩单列迁徙，持木矛、脸涂骨白颜料；前景蕨类；猿群剪影在中景。
- **Motion**: 猿群匀速从左至右行走；镜头锁定；雾缓慢流动，逆光尘粒漂浮。
- **Lighting**: 红杉树冠漏下的晨间丁达尔光（god rays）做背光；冷绿环境补光；rim light 勾出毛发与矛尖。
- **Palette**: moss `#1F3B2E`/forest-deep 60% / teal 30% / bone 白颜料 + 光柱 10%。
- **Model/Format**: nano-banana-3，21:9@8K，`thinkingLevel:high`。
- **Prompt（3 句，未 dry-run）**:
  > Teaser shot 04, 21:9 cinema frame: locked-off 150mm long lens on a line of chimpanzees walking single-file across a misty redwood ridge, carrying wooden spears, bone-white paint on their faces, ferns in the foreground. Dawn god rays cut through the canopy, backlighting the column and turning the forest moss-teal. Shallow depth of field, fine 70mm film grain, no text or logos.

### Shot 05 — 《部族跪拜》 (0:21–0:27, 6s, Act II · MOSS/TEAL)
- **Camera**: 65mm 低角度锁定，对称单点；4:3 画幅（IMAX 1.43 代理，后期左右裁切/遮幅）。
- **Subject**: 雾中青绿红杉林间空地正中矗立巨型巨石手柄；细窄丁达尔光打在灯带上，黑猩猩部族在两侧对称跪成剪影。
- **Motion**: 缓慢 0.2 m/s 推轨推进；部族静止（只有呼吸/雾动）；灯带由白青过渡到 teal。
- **Lighting**: 晨光 god rays 从树冠斜射；灯带白青 uplight 打亮地面雾；深绿阴影。
- **Palette**: moss/teal 60-30 / 灯带 mint 10% / 剪影 obsidian。
- **Model/Format**: nano-banana-3，4:3@8K，`thinkingLevel:high`（IMAX 1.43 裁切用母版）。
- **Prompt（3 句，已 dry-run 验证）**:
  > Teaser shot 05, IMAX 1.43 proxy frame in 4:3: a misty moss-teal redwood forest clearing at dawn, symmetrical one-point composition. A colossal obsidian-black monolithic game controller stands centered in the clearing, its touchpad light strip glowing white-teal while thin god rays strike it, and a chimpanzee tribe kneels in symmetric silhouette before it. Locked-off 65mm lens, deep focus, fine 70mm film grain, volumetric mist, no text.

### Shot 06 — 《硅之教堂》 (0:27–0:33, 6s, Act II · MOSS/TEAL)
- **Camera**: 65mm 广角锁定，严格单点对称走廊；25mm 等效超广；0.4 m/s 直线推轨推进。
- **Subject**: 生物发光数据中心无尽走廊，两侧青绿灯带服务器机柜向中心消失点收束；一名穿骨白 EVA 宇航服的猿背对镜头走向正中明亮门洞；黑色镜面地板倒影完整。
- **Motion**: 猿匀速向前走远（背影渐小）；镜头缓慢跟随推入；机柜 LED 呼吸闪烁；薄雾流动。
- **Lighting**: 青绿机柜 LED 为环境光；消失点深处过曝白门；体积雾中可见光束；**无胶片颗粒**（clean silicon）。
- **Palette**: teal/moss 60-30 / 门洞白 + 倒影 mint 10%。
- **Model/Format**: nano-banana-3，21:9@8K，`thinkingLevel:high`（8K 保机柜细节）；或 sunburst 仅 21:9@2K（不够裁切，不推荐）。
- **Prompt（3 句，未 dry-run）**:
  > Teaser shot 06, 21:9 cinema frame: a locked-off symmetrical one-point corridor inside a bioluminescent data-center, endless teal-lit server racks receding to a bright centered doorway. A lone chimpanzee in a bone-white EVA suit walks away from camera down the black mirrored floor as a 65mm dolly pushes slowly forward through volumetric haze. Clean silicon sterility, crisp 8K detail, no film grain, no text or logos.

### Shot 07 — 《圣殿大厅：基座、HAL 眼与猿》 (0:33–0:39, 6s, Act II · MOSS/TEAL，16:9 封面 key art)
- **Camera**: 65mm 变形宽画幅广角锁定，严格对称单点；0.25 m/s 慢推轨。
- **Subject**: 生物发光数据中心大厅：数千青绿机柜向单一消失点收束；正中基座上安放巨型巨石手柄（灯带白青）；其旁悬浮一只猩红 HAL 风格摄像头眼；下方正中一名黑猩猩剪影仰望。
- **Motion**: 镜头极慢前推；HAL 眼缓慢向画面左漂移 0.5m；灯带呼吸，青红撞色在雾中扩散。
- **Lighting**: 机柜青绿环境光 + 雕塑白灯带 uplight + HAL 眼猩红点光 + 变形横向红光 flare；深阴影 + 体积雾。
- **Palette**: teal/moss 60% / 深阴影 30% / crimson 10% 点睛（全片第一次出现红）。
- **Model/Format**: **gpt-image-2.6-sunburst，16:9@4K，`quality:high`**（cover key art）；后续可另出 nb3 21:9@8K 做动态版。
- **Prompt（3 句，已 dry-run 验证）**:
  > Teaser shot 07, 16:9 cover frame: a wide symmetrical bioluminescent data-center hall where thousands of teal server racks recede to a single vanishing point. At center, a colossal obsidian-black monolithic game controller rests on a plinth with a white light strip glowing around its central touchpad, a floating crimson HAL-style camera eye of red light hovers beside it, and a lone chimpanzee silhouette stands below. 65mm anamorphic lens, volumetric haze, deep shadows, clean silicon sheen, no text or logos.

### Shot 08 — 《宇航猿握柄》 (0:39–0:45, 6s, Act II · MOSS/TEAL)
- **Camera**: 100mm 长焦中景，正面居中，浅景深；0.2 m/s 慢推轨。
- **Subject**: 年轻黑猩猩穿骨白 EVA 宇航服，双手横握巨石手柄，拇指悬停触控板上方；面罩/头盔反光映出机柜与一点红光；背景暗数据中心。
- **Motion**: 推轨极慢；拇指下降 1cm 后停住；灯带 teal 脉动一次；呼吸雾在面罩内凝结。
- **Lighting**: 灯带 teal uplight 打亮脸部（唯一主光）+ 背后极弱冷轮廓光；背景虚化 bokeh。
- **Palette**: teal/moss 60-30 / strip mint 10% / 骨白宇航服作次色。
- **Model/Format**: nano-banana-3，21:9@8K，`thinkingLevel:high`。
- **Prompt（3 句，未 dry-run）**:
  > Teaser shot 08, 21:9 cinema frame: centered medium shot of a young chimpanzee astronaut in a bone-white EVA suit holding the obsidian-black monolithic game controller in both hands, thumb hovering above the glowing touchpad light strip. A 100mm lens with shallow depth of field holds on the ape's eyes while the strip light uplights its face teal in a dark data-center. Fine 70mm film grain, no text or logos.

### Shot 09 — 《灯带变红》 (0:45–0:50, 5s, Act III · CRIMSON WAR 触发)
- **Camera**: 65mm 微距，三脚架锁定正中；极浅景深；前 2s 完全静止，后 3s 仅主体光线变化。
- **Subject**: 巨石手柄中央触控板与黑色镜面外壳的极端微距；画面边缘一只黑猩猩指尖；灯带在 0.5s 内由 teal 跳变为饱和 HAL crimson，红色反光淹没黑曜石表面。
- **Motion**: 灯带色变 + 红光在黑色表面蔓延；手指因惊惧微缩 1mm。
- **Lighting**: 唯一光源=灯带；teal 环境光瞬间熄灭；红光高反差、深黑阴影、轻微变形横向 flare。
- **Palette**: obsidian 60% / crimson 30% / teal 残影 10% → 全红黑。
- **Model/Format**: nano-banana-3，21:9@8K，`thinkingLevel:high`。
- **Prompt（3 句，未 dry-run）**:
  > Teaser shot 09, 21:9 cinema frame: extreme macro close-up of the black monolithic game controller's central touchpad, locked-off 65mm lens, centered. The glowing light strip snaps from pale teal to saturated HAL crimson, its reflection flooding the surrounding obsidian surface and a chimpanzee fingertip at the frame edge. High-contrast, deep black shadows, fine 70mm film grain, no text or logos.

### Shot 10 — 《猩战冲锋》（全片唯一手持） (0:50–0:56, 6s, Act III · CRIMSON WAR)
- **Camera**: 肩扛 35mm 变形宽银幕，跟跑，180° 快门运动模糊，whip pan，镜头脏污；**全片唯一 handheld 镜头**。
- **Subject**: 黑猩猩/倭黑猩猩战士持矛与缴获步枪，冲锋穿过灰色浓雾中的废弃悬索桥；上方无人机猩红探照灯扫过烟雾；橙红余烬飞溅；远处废墟轮廓。
- **Motion**: 摄影机随猿群奔跑颠簸；战士从左前向右前冲过画面；烟、灰、火星迎面扑来；探照灯横扫。
- **Lighting**: 阴天灰平光为底 + 无人机 crimson 探照灯束（体积光）+ 稀疏橙色火光余烬；镜头污渍散射；全片最高对比/最乱构图。
- **Palette**: ruin-gray/ruin-dark 60% / smoke 30% / **crimson 10%**（唯一高饱和）+ ember 微量。
- **Model/Format**: nano-banana-3，21:9@8K，`thinkingLevel:high`（视频段可走 Seedance 2.5 `ratio:"21:9"`，lane 03/04 决策）。
- **Prompt（3 句，未 dry-run）**:
  > Teaser shot 10, 21:9 cinema frame: handheld shoulder-mounted 35mm anamorphic shot running alongside a charging column of chimpanzee warriors with spears and looted rifles across a ruined suspension bridge in gray fog. Crimson searchlight beams from overhead drones sweep through smoke, orange embers scatter, lens dirt and motion blur streak the frame. Fine 70mm film grain, desaturated war palette with one saturated crimson accent, no text or logos.

### Shot 11 — 《废墟灰对峙》 (0:56–1:02, 6s, Act III · CRIMSON WAR)
- **Camera**: 65mm 广角锁定，恢复严格对称单点（战争混乱后的几何复位）；0.2 m/s 慢推轨。
- **Subject**: 阴雨废墟城市广场：画面正中直立完好无损的巨石手柄（灯带暗红将熄）像分界线；左列黑猩猩、右列人类士兵对称对峙，间距相等，雨丝斜落，湿地倒影清晰。
- **Motion**: 极慢推轨；雨丝落下；对峙双方纹丝不动；灯带暗红做 1Hz 微弱闪烁。
- **Lighting**: 阴天 6500K 平光（无影）为主；湿混凝土冷反射；灯带暗红为唯一点光。
- **Palette**: ruin-gray/ruin-dark 60% / smoke 30% / crimson 10% 将至熄灭。
- **Model/Format**: nano-banana-3，21:9@8K，`thinkingLevel:high`。
- **Prompt（3 句，未 dry-run）**:
  > Teaser shot 11, 21:9 cinema frame: locked-off symmetrical one-point wide shot of a rain-soaked ruined city plaza in flat overcast gray light. Two equal lines face each other across the frame — chimpanzees on the left, human soldiers on the right — with the obsidian-black monolithic game controller standing upright between them at center, its touchpad light strip dim crimson. 65mm lens, deep focus, fine 70mm film grain, ruin-gray palette, no text or logos.

### Shot 12 — 《HAL 之眼熄灭》 (1:02–1:07, 5s, Act III→IV)
- **Camera**: 65mm 广角低角度仰拍，锁定正中；零推轨。
- **Subject**: 粗野主义黑暗天花板上嵌入的巨大 HAL 风格猩红摄像头眼，镜片龟裂；前景正中是巨石手柄的黑色剪影；红光在 4s 内逐渐熄灭，最后 1s 一次回光反闪后全黑。
- **Motion**: 仅光源衰减 + 裂纹内一缕烟升起；镜头静止。
- **Lighting**: crimson 点光由强到无；变形横向 flare 收缩；teal 已完全消失，最终画面滑向纯黑（为白室做负空间转场）。
- **Palette**: obsidian 60% / crimson→black 40%。
- **Model/Format**: nano-banana-3，21:9@8K，`thinkingLevel:high`。
- **Prompt（3 句，未 dry-run）**:
  > Teaser shot 12, 21:9 cinema frame: low-angle locked-off 65mm shot of a colossal cracked HAL-style crimson camera eye embedded in a dark brutalist ceiling, its red glow guttering and dying. In the foreground, the silhouette of the obsidian-black monolithic game controller stands centered against the fading flare. Deep black shadows, anamorphic horizontal flare, fine 70mm film grain, no text or logos.

### Shot 13 — 《白室》 (1:07–1:13, 6s, Act IV · WHITE STAR-CHILD)
- **Camera**: 65mm 广角锁定，严格对称单点（2001 白室）；0.25 m/s 慢推轨。
- **Subject**: 骨白无缝白室，一名穿骨白连体服的猿童跪坐在抛光白地板正中；巨石手柄直立悬浮在猿童正上方，灯带纯白；地板映出清晰倒影；除黑曜石外全画面近乎无阴影。
- **Motion**: 极慢推轨；手柄悬浮微升 2cm；猿童抬头仰望；白室光雾缓慢呼吸；**无颗粒 clean silicon**。
- **Lighting**: 高调纯白环境光（无影）+ 灯带纯白 + 地板倒影；黑曜石是画面唯一深色块。
- **Palette**: star-white/bone-white 90% / obsidian 剪影 10%。
- **Model/Format**: nano-banana-3，21:9@8K，`thinkingLevel:high`（或 sunburst 21:9@2K 仅测试用）。
- **Prompt（3 句，未 dry-run）**:
  > Teaser shot 13, 21:9 cinema frame: 2001-style bone-white seamless room in perfect symmetrical one-point perspective, a chimpanzee child in a bone-white suit kneeling centered on a polished white floor. The obsidian-black monolithic game controller floats upright above the child, its touchpad light strip glowing pure white with a soft reflection beneath. Locked-off 65mm lens, clean silicon sterility, no grain, high-key white palette, no text or logos.

### Shot 14 — 《星童与地球弧线》（片名叠加帧） (1:13–1:18, 5s, Act IV · WHITE STAR-CHILD)
- **Camera**: 65mm 广角锁定，对称居中，地球弧线横贯画面下 1/3；0.2 m/s 慢推轨。
- **Subject**: 发光幼年黑猩猩星童穿骨白 EVA 服，悬浮在地球弧线上方正中；巨石手柄在旁漂浮，灯带纯白；白色光环包裹；四周纯白辉光向外溢出。
- **Motion**: 星童与手柄缓慢上浮；光环呼吸扩张；颗粒在纯白中“消失”；标题在后期居中叠加（画面内 no text）。
- **Lighting**: 纯白光环背光（blinding halo）+ 黑曜石边缘 rim light + 地球冷反照；高调、无影。
- **Palette**: star-white 85% / bone 5% / obsidian 剪影 10%。
- **Model/Format**: nano-banana-3，21:9@8K，`thinkingLevel:high`（16:9 cover 备选 sunburst 16:9@4K）。
- **Prompt（3 句，未 dry-run）**:
  > Teaser shot 14, 21:9 cinema frame: a luminous young chimpanzee star-child in a bone-white EVA suit floats centered above the curved Earth limb, the obsidian-black monolithic game controller drifting beside it with a pure white light strip. Locked-off 65mm wide lens, centered symmetrical composition, blinding white halo backlight with the obsidian slab edge rimmed in light. Fine 70mm film grain dissolving into clean white, no text or logos.

### Shot 15 — 《终幕英雄帧：高举巨石手柄》 (1:18–1:26, 8s, Act IV · WHITE STAR-CHILD，social 9:16 变体)
- **Camera**: 65mm 广角锁定，绝对对称居中；0.2 m/s 慢推轨至 6s 后定格 2s（用于片名/logo 落版）。
- **Subject**: 年轻黑猩猩宇航员穿骨白 EVA 服站立正中，双手将巨石手柄高举向天空；触控板灯带点燃为纯白；背后是致盲白色星童光环与飘散的 moss-teal 残雾。
- **Motion**: 灯带由微光→纯白爆亮；雾缓慢上下漂浮；推轨慢入后定格；光环轻微外扩。
- **Lighting**: 纯白光环背光 + 灯带纯白正面 uplight；teal 雾作最后一缕冷记忆；全画面近乎纯白高调。
- **Palette**: star-white/bone 85% / strip-cyan 5% / obsidian 剪影 10%（+ moss-teal 残雾 5% 作为色彩记忆）。
- **Model/Format**: **nano-banana-3，9:16@8K，`thinkingLevel:medium`，png**（social 9:16 主交付，已 dry-run 验证）；21:9 母版同 prompt 改画幅另出（未 dry-run）。
- **Prompt（3 句，已 dry-run 验证，9:16）**:
  > Teaser shot 15, 9:16 social frame: a young chimpanzee astronaut in a bone-white EVA suit stands centered, holding the obsidian-black monolithic game controller up to the sky as its touchpad light strip ignites pure white. Behind it, a blinding white star-child halo and drifting moss-teal mist fill the frame. Ultimate symmetrical composition, 65mm film grain, no text.

---

## 11. Dry-run 实测记录（全部免费；无付费提交；无文件写入）

### 11.1 有效 dry-run（4 条最终提示词全部通过）

工具调用统一格式（`opdomp_image`，`dryRun:true`），返回 `{"dryRun":true,"model":...,"kind":"image","route":"/images/generations","body":{...},"uploads":[]}`；均**无报错、未写文件**。`[MEASURED]`

| # | 调用参数（model / aspectRatio / resolution / 其它） | 返回 route + body 关键字段 | 结果 |
|---|---|---|---|
| A · Shot 01 | `nano-banana-3`, `aspectRatio:"21:9"`, `resolution:"8K"`, `thinkingLevel:"high"`, `outputFormat:"png"`, `prompt=<Shot01 3 句>`, `dryRun:true` | `/images/generations`; body: `output_format:"png"`, `thinking_level:"high"`, `model:"nano-banana-3"`, `prompt:...`, `output:{aspect_ratio:"21:9",resolution:"8K"}`; `uploads:[]` | ✅ 通过 |
| B · Shot 05 | `nano-banana-3`, `aspectRatio:"4:3"`, `resolution:"8K"`, `thinkingLevel:"high"`, `outputFormat:"png"`, `prompt=<Shot05 3 句>`, `dryRun:true` | body: `output_format:"png"`, `thinking_level:"high"`, `output:{aspect_ratio:"4:3",resolution:"8K"}` | ✅ 通过 |
| C · Shot 07 | `gpt-image-2.6-sunburst`, `aspectRatio:"16:9"`, `resolution:"4K"`, `quality:"high"`, `outputFormat:"png"`, `prompt=<Shot07 3 句>`, `dryRun:true` | body: `quality:"high"`, `output_format:"png"`, `model:"gpt-image-2.6-sunburst"`, `output:{aspect_ratio:"16:9",resolution:"4K"}` | ✅ 通过 |
| D · Shot 15 | `nano-banana-3`, `aspectRatio:"9:16"`, `resolution:"8K"`, `thinkingLevel:"medium"`, `outputFormat:"png"`, `prompt=<Shot15 3 句>`, `dryRun:true` | body: `output_format:"png"`, `thinking_level:"medium"`, `output:{aspect_ratio:"9:16",resolution:"8K"}` | ✅ 通过 |

（另：更早对 `nano-banana-3` 21:9@8K、`nano-banana-3` 9:16@8K、`gpt-image-2.6-sunburst` 16:9@4K 的旧版“black monolith”提示词也均 dry-run 通过；上表为设定更新为巨石手柄后的最终 4 条。）`[MEASURED]`

### 11.2 拒绝 / 限制实测（全部返回 `AMR invalid_arguments`）

| 测试 | 调用参数 | 观察到的精确报错 | 结论 |
|---|---|---|---|
| 2.39:1（nb3） | `nano-banana-3`, `aspectRatio:"2.39:1"`, `resolution:"8K"`, `dryRun:true` | `AMR invalid_arguments: unsupported image aspect ratio and resolution pair` | 2.39:1 无 profile；必须 21:9 生成 + 后期遮幅 `[MEASURED]` |
| 1.43:1（nb3） | `nano-banana-3`, `aspectRatio:"1.43:1"`, `resolution:"8K"`, `dryRun:true` | `AMR invalid_arguments: unsupported image aspect ratio and resolution pair` | 1.43:1 无 profile；必须 4:3 生成 + 后期遮幅 `[MEASURED]` |
| 2.39:1（sunburst） | `gpt-image-2.6-sunburst`, `aspectRatio:"2.39:1"`, `resolution:"4K"`, `quality:"high"`, `dryRun:true` | `AMR invalid_arguments: unsupported image aspect ratio and resolution pair` | 同上 `[MEASURED]` |
| 21:9 @ 4K（sunburst） | `gpt-image-2.6-sunburst`, `aspectRatio:"21:9"`, `resolution:"4K"`, `quality:"high"`, `dryRun:true` | `AMR invalid_arguments: unsupported image aspect ratio and resolution pair` | sunburst 的 21:9 只发布 2K；scope 4K/8K 必须用 nb3 `[MEASURED]` |
| 输出路径在工作区外 | 两次调用 `out:"/fast/scratch/dawn/tmp/28-dryrun-*.png"`（nb3 / sunburst），`dryRun:true` | `AMR invalid_arguments: out: path "/fast/scratch/dawn/tmp/28-dryrun-nb3-8k.png" resolves outside the workspace "/home/vgpnk/Projects/ytchan"; use a path inside the workspace, or set the user-level opdomp setting allowOutsideWorkspace`（sunburst 同结构报错） | dryRun 仍做路径 containment；`out` 需在 repo 工作区内（dryRun 不落盘）；源码见 `src/workspace.ts:11-15` `[MEASURED + SOURCE]` |

源码依据：`/home/vgpnk/.omp/plugins/node_modules/opdomp/src/amr/schema.ts:171-194`（`imageOutput()` 精确 profile pair 匹配，:189 抛 `unsupported image aspect ratio and resolution pair`）；`/home/vgpnk/.omp/plugins/node_modules/opdomp/src/workspace.ts:11-15`（`WorkspacePathError` 报错文案）。`[SOURCE]`

### 11.3 Bash 命令与输出摘要

- `cd /home/vgpnk/Projects/ytchan && .venv/bin/media --help` → exit 0，列出 `probe/plan/render/verify/loudness/metadata/timeline/edit/compose/generate/release/opentv/upload`。`[MEASURED]`
- `cd /home/vgpnk/Projects/ytchan && .venv/bin/media generate image --help` → exit 0，参数仅 `--prompt --model --out --platform --ref --seed --json --role {cover}`；**无 `--aspect-ratio` / `--resolution` / `--quality` / `--dry-run`**。`[MEASURED]`
- `cd /home/vgpnk/Projects/ytchan && .venv/bin/media render --help` → exit 0，`--frame {landscape,portrait,square}`、`--fit {contain,cover,stretch}`；无 2.39:1/1.43:1 frame。`[MEASURED]`
- `cd /home/vgpnk/Projects/ytchan && git status --short` → 空输出（本 lane 未改 repo；注意 `out/dawn/_recon/meta.json` 与 `/fast/scratch/dawn/tmp/*` 是其他 lane 产物，非本 lane 写入）。`[MEASURED]`
- `opdomp_models {kind:"image", source:"public"}` → 11 个 image 模型（含 `nano-banana-3` entitled=true、8K $0.3402；`gpt-image-2.6-sunburst` entitled=true、high $0.053；`nano-banana-3-lite` entitled=false）。`[MEASURED]`
- `opdomp_models {kind:"video"}` → 9 个 video 模型（`doubao-seedance-2-5-260628`, `doubao-seedance-2-5-flash-261115`, `happywan`, `happywan-prime`, `kling-4.5-preview`, `magi-2`, `wan-2.7`, `wan3.0-video`, `wan3.0-video-prime`）；`docs/MODELS.md` 与 `catalog/generation.json` 仍写 5 个 video / 22 entitled（文档过期，以 live 为准）。`[MEASURED + SOURCE]`
- Python OKLCH 换算脚本（仅标准库，输出见 §7 色值行）→ exit 0。`[MEASURED]`

---

## 12. 生产决策、风险与剩余未知

1. **母版策略（硬约束）**：本项目所有“scope/IMAX”交付无法由 AMR 原生生成 2.39:1 / 1.43:1；必须选择：
   - 方案 A（推荐）：nb3 生成 **21:9@8K**（scope 母版）与 **4:3@8K**（IMAX 代理）；FFmpeg 后期统一裁切/遮幅到 2.39:1 与 1.43:1；16:9 封面用 sunburst 16:9@4K；9:16 social 用 nb3 9:16@8K。`[INFERENCE + MEASURED 可行性]`
   - 方案 B：接受 2.33:1（21:9）作为“实际发行画幅”，放弃 2.39:1 字样（不需要后期遮幅）。`[INFERENCE]`
2. **CLI 缺口**：`.venv/bin/media generate image` 只会按平台目标选**最小** resolution，无法产出 8K/4K/21:9；若制作流程坚持走 `media` CLI，需要 lane 11/17 扩展 `generate image`（新增 `--aspect-ratio/--resolution/--quality/--thinking-level`）或让 wave2 统一走 `opdomp_image`。`[MEASURED + SOURCE: amr.py:264-277]`
3. **成本敏感**：nb3 8K 单张 $0.3402（是 4K $0.113 的 3 倍、1K $0.0336 的 10 倍）；sunburst high $0.053。建议：只对 15 个最终分镜的关键帧用 8K（约 15×$0.34≈$5.1 若全用 8K）；草稿/选型用 nb3 1K/2K 或 sunburst 1K/2K；封面用 sunburst 16:9@4K high（$0.053）性价比最高。成本为公开目录展示价，不等于账单。`[SOURCE: opdomp_models public pricing + docs/MODELS.md]`
4. **未验证的质量风险**：本 lane 零付费调用，**四条通过 dry-run 的提示词实际出图效果未测**（是否真的呈现 DualSense-like 巨石手柄轮廓、是否出现品牌/按键符号、8K 是否保留 70mm 颗粒、sunburst 是否服从 “clean silicon / no grain” 与 “no logos” 都是未知）；建议 wave2 先以 nb3 1K/2K 各出 1 张做视觉验证，再上 8K。`[INFERENCE]`
5. **prompt 长度上限未发布**：nb3 与 sunburst schema 均无 `max_prompt_length`；本报告最长 prompt 约 600 字符已 dry-run 通过（本地无长度校验），服务端上限未知。`[MEASURED local pass / unknown server limit]`
6. **参考图一致性路径**：nb3 edits 最多 14 张参考图（≤15 MiB/张）、sunburst edits 最多 16 张（≤30 MiB/张），支持 `mask_asset_id`/`markup_asset_id`（sunburst）；可先生成一张“巨石手柄设定图”，后续 15 镜全部作为 `references` 传入 edits 以锁定造型（`opdomp_upload` 提交为 `ma_` 资产或本地文件）。未实测 edits dry-run（本 lane 未做），lane 13 可补。`[MEASURED schema / INFERENCE workflow]`
7. **视频段**：Seedance 2.5 支持 21:9/16:9/4:3/9:16（无 2.39/1.43），4–30s，1080p 上限；全片 15 镜可先以 2.39:1 遮幅静态 key art 做 animatic，再挑 3–5 镜生成 I2V（first_frame 用已生成的 16:9/21:9 图）。视频 tier/付费结果归 lane 03/04。`[SOURCE: opdomp_models doubao-seedance-2-5-260628 + docs/GENERATION.md]`
8. **IP/品牌合规**：提示词已避免“Sony/PlayStation/DualSense”及按键符号，但“一眼联想到 DualSense”的形状仍可能在公开发行时构成外观/商标风险；建议 wave2 出图后做外形偏离度检查（握把角度、灯带位置、触控板形状保留“气质”但避免 1:1 复刻），片名/宣传物料不出现 Sony/PlayStation。`[INFERENCE]`
9. **字体**：本报告只定排版气质（全大写、宽字距、居中、几何无衬线、bone/白/黑三色），最终字体文件与授权归 lane 21；封面文字用 `media compose cover` 的 Chromium 模板叠加，不用模型生成文字。`[SOURCE: docs/GENERATION.md; INFERENCE]`
10. **与相邻 lane 的接口**：lane 22（color-palette）若给出不同 hex，以本报告色值作为镜头级叙事映射、由其统一全局 token；lane 30（prompt-library）可直接复用 §2 固定描述串与 §10 全部 15 条 prompt；lane 29（sound-direction）对应：Shot 01 静默/低频、Shot 09 灯带变红配电子尖啸、Shot 10 手持段唯一打击乐、Shot 15 白噪/童声。

---

## 附：本 lane 使用的固定提示词纪律（复述）

- 所有 prompt 结尾 `no text` 或 `no text or logos`；不生成任何片名/字幕。
- 巨石手柄统一描述串：`obsidian-black monolithic game controller (smooth one-piece slab silhouette, symmetrical grips, glowing light strip around a central touchpad, adaptive trigger contours, no brand text or logos)`。
- 画幅只用已发布 profile：21:9、4:3、16:9、9:16；**不请求 2.39:1 / 1.43:1**。
- 模型档位：scope/IMAX 母版 → `nano-banana-3` 8K `thinkingLevel:"high"`；封面/silicon 16:9 → `gpt-image-2.6-sunburst` 4K `quality:"high"`；social → `nano-banana-3` 9:16 8K。
