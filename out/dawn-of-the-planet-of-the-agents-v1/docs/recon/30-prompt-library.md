# 30 — Prompt Library：DAWN OF THE PLANET OF THE AGENTS

- 生成日期：2026-12-17
- 车道：wave1 / 30-prompt-library（只读 recon；无付费调用；未修改仓库）
- **设定更新（已并入全部提示词）**：片中的 “MONOLITH” 现为 **黑曜石般的整体式“巨石手柄”（monolithic game controller）**：对称握把、中央触摸板外圈发光灯带（白-青白色）、自适应扳机、纯几何按键（无字母/符号）。设计气质参考 DualSense，但为原创造型；**所有 prompt 文本与 negative_prompt 均不出现 Sony / PlayStation / DualSense 等品牌词与 logo**，并要求无字母、无按键字符、无品牌标识。2001 × Apes 的史诗基调不变。本报告已按此设定重写，且 6 条 dryRun 的 exact body 均为更新后的版本。

---

## 0. 结论速览（生产决策用）

1. **实盘目录已变**：`opdomp_models` 实测有 **10 个 image 模型**、**9 个 video 模型**（docs/MODELS.md 落后于实盘，新增了 `seedream-5.0-pro`、`happywan-prime`、`wan3.0-video`、`wan3.0-video-prime`、`kling-4.5-preview`，且 `magi-2` 时长现为 4–10s、`happywan` 时长现为 2–10s）。【MEASURED：`opdomp_models` 工具，逐模型返回 schema】
2. **negative prompt 支持面极窄**：10 个 image 模型中**只有 `seedream-5.0-flash` 发布 `negative_prompt`**；所有 9 个 video 模型**均不发布** `negative_prompt`，也**均不发布** `seed`。【MEASURED：`opdomp_models` 全量 schema + dryRun 实测；gpt-image-2.6-flare 传 `negativePrompt` 被本地拒绝：`AMR invalid_arguments: model does not publish negative_prompt`】
3. **主推路由**：
   - 16:9 4K 主视觉/海报：`gpt-image-2.6-flare`（16:9@4K, quality high, complexity high；无 negative_prompt，负面约束写进 prompt 正文）
   - 需要真实 negative_prompt 的竖版/概念图：`seedream-5.0-flash`（最高 2K；支持 `seed`、`negative_prompt`、`optimize_prompt`、`watermark`；`optimize_prompt:false` 可锁住原文）
   - 大尺寸/多比例竖版海报：`nano-banana-3`（最高 8K、56 profiles，含 21:9、2:3、4:3、4:5；无 negative_prompt）
   - 21:9 宽银幕图：`gpt-image-2.6-flare` 21:9@2K 或 `seedream-5.5` 21:9@2K（支持 seed）或 `nano-banana-3` 21:9@2K/4K
   - 视频主推：`doubao-seedance-2-5-260628`（4–30s, 1080p, 含 21:9, 1 图参考, generateAudio）、`wan3.0-video-prime`（2–30s, 1080p, 含 21:9, ≤5 图参考, 视频/音频参考, generateAudio）、`magi-2`（5s 左右, 1080p 强制, 音频强制 true, ≤10 图参考）
4. **文本零容忍策略**：所有 12 条 image prompt 均以显式 “No text, no letters, no numbers, no brand logos, no signage, no watermarks…” 收尾；`seedream-5.0-flash` 两条另配 `negativePrompt` 黑名单；所有 8 条 video prompt 均带 “No text, no subtitles, no brand logos, no watermarks” 且音频段注明 “no speech / no dialogue / no lyrics”。排版留白但不在 prompt 里提 “title / typography”，避免模型乱生成文字；后期由确定性模板合成字。
5. **dryRun 已实证**：6 条提示词（4 条必测 + 2 条扩展，覆盖 4 个模型、图像+视频、negativePrompt、9:16、21:9）全部 `dryRun:true` 通过并返回 exact body；未写文件、未上传、未产生 job（`ls out/dawn` 仅见既有 `_recon`，`git status --porcelain` 为空）。【MEASURED】

---

## 1. 实盘模型能力表（live，权威于 docs）

### 1.1 Image（10 模型）【MEASURED：`opdomp_models {kind:"image"}` + 逐模型 schema】

| 模型 | 最大分辨率 / 关键比例 | 关键参数 | `negative_prompt` | `seed` | 备注 |
|---|---|---|---|---|---|
| `gpt-image-2.6-flare` | 1K–4K；16:9@2K/4K，9:16@2K/4K，21:9@2K，3:4@3K，2:3@1K | `quality` low/med/high（默认 low）；`options.complexity`；`options.moderation`；`n` 1–10；`outputFormat` png/jpeg/webp/gif | ❌ | ❌ | 主视觉主力；dryRun 验证 |
| `gpt-image-2.6-sunburst` | 同 flare | 同 flare | ❌ | ❌ | 同 flare 的高保真变体 |
| `gpt-image-2` | 1K–4K；16:9@2K/4K，21:9@2K | `quality`；`outputFormat` png/jpeg | ❌ | ❌ | 无复杂度/多图参数 |
| `nano-banana-3` | 1K–8K；全比例（含 21:9、2:3、4:3、4:5、4:1、8:1） | `thinkingLevel` minimal/med/high；`outputFormat` png/jpeg/svg；`background` auto/opaque/transparent；`webSearch`/`imageSearch` | ❌ | ❌ | 竖版/超大尺寸首选；输入图上限 15 MiB |
| `nano-banana-2` | 1K–4K；含 21:9、4:5 | `seed`；`thinkingLevel` minimal/high；`options.temperature`/`top_p`；`webSearch` | ❌ | ✅ | 未发布 outputFormat |
| `nano-banana-2-lite` | 1K only | `seed`；`thinkingLevel` | ❌ | ✅ | 预算稿 |
| `seedream-5.5` | 1K/1.5K/2K；含 21:9、2:3、4:3 | `seed`；`background` auto/opaque/transparent；`options.optimize_prompt`（默认 true）；`watermark`（默认 false）；`outputFormat` png/jpeg | ❌ | ✅ | 有 seed 的 21:9 选项 |
| `seedream-5.0-flash` | 1K/1.5K/2K；含 21:9、2:3、4:3、16:9、9:16 | **`negativePrompt`**；`seed`；`options.optimize_prompt`；`watermark`（默认 false）；`outputFormat` jpeg（默认）/png | ✅ | ✅ | **唯一支持 negative prompt 的图像模型**；dryRun 验证 |
| `seedream-5.0-pro` | 1K/1.5K/2K；含 21:9、2:3 | `options.prompt_optimization_mode` standard/fast；`outputFormat` jpeg（默认）/png | ❌ | ❌ | 无 negative prompt |
| `seedream-5.0` | **仅 2K/3K**；含 21:9、2:3 | `outputFormat` jpeg（默认）/png | ❌ | ❌ | 无 negative prompt |

> SOURCE 对照：`docs/MODELS.md:105` 记录 `seedream-5.0-flash` 发布 `negative_prompt`；`docs/USAGE.md:299` 映射 `negativePrompt → negative_prompt`；`docs/USAGE.md:252-280` 说明 dryRun 免费且不写文件。

### 1.2 Video（9 模型）【MEASURED：`opdomp_models {kind:"video"}` + 逐模型 schema】

| 模型 | 时长 (s) | 分辨率 | 比例 | 图参考 | 音频/其它参数 |
|---|---|---|---|---|---|
| `doubao-seedance-2-5-260628` | 4–30（默认 5） | 480/720/1080p | 16:9, 4:3, 1:1, 3:4, 9:16, 21:9, adaptive | ≤1（`first_frame`/`reference`） | `generateAudio`；`videos[]`/`audios[]`；`omniReferenceTaskType`。带 `first_frame` 时 `aspectRatio` 省略或 `adaptive` |
| `doubao-seedance-2-5-flash-261115` | 4–30 | 480/720p | 同上 | ≤1 | `generateAudio`；同 Seedance 规则 |
| `wan3.0-video-prime` | 2–30 + `-1`（默认 5） | 480/720/1080p | adaptive, 21:9, 16:9, 4:3, 1:1, 3:4, 9:16 | ≤5（`first_frame`/`last_frame`/`reference`） | `generateAudio`；视频 ≤1；音频 ≤1；`watermark`；`omniReferenceTaskType` |
| `wan3.0-video` | 2–10 | 480/720/1080p | 同上 | ≤5 | 同上 |
| `happywan-prime` | 2–45 + `-1` | 480/720/1080p | 同上 | ≤5 | `generateAudio`；视频 ≤1；音频 ≤1；`watermark` |
| `happywan` | **2–10**（live schema） | 480/720/1080p | 同上 | schema `maxItems:50`（capabilities 50/10/10） | `generateAudio`；视频/音频参考；`watermark` |
| `magi-2` | **4–10**（默认 5） | **仅 1080p** | 16:9, 4:3, 1:1, 3:4, 9:16, 21:9 | ≤10 | **`generateAudio` 只能 `true`（enum:[true], 默认 true）** |
| `kling-4.5-preview` | 3–45（默认 10） | 1080p/480p | 16:9, 9:16, 1:1, 21:9, 4:3, 3:4, adaptive | ≤2，**role 必填且仅 `first_frame`/`last_frame`**；仅 jpeg/png | **无 `generateAudio`**；`watermark` |
| `wan-2.7` | 2–15 | 720/1080p | 16:9, 9:16, 1:1, 4:3, 3:4, adaptive（**无 21:9**） | ≤1（`first_frame`/`reference`） | **无 `generateAudio`** |

- 所有 video 模型：**无 `negative_prompt`、无 `seed`**。【MEASURED：9/9 schema】
- `generate_audio` 字段以 snake_case 进入 body（tool 参数 `generateAudio`）；`ratio`/`duration`/`resolution` 同理。【MEASURED：dryRun body；SOURCE：`docs/USAGE.md:338-390`】

---

## 2. Prompt Grammar（提示词语法卡）

统一按以下 8 槽位书写，顺序固定，便于批量改写出变体与做 A/B：

```
[1 Camera / 机位·运动] + [2 Lens / 镜头·画幅] + [3 Subject / 主体与动作] + [4 Composition / 构图·对称轴]
+ [5 Light / 光比·光源] + [6 Palette / 色彩] + [7 Texture / 材质·胶片颗粒] + [8 Mood / 情绪] + [Text-free guard]
```

- **Camera**：`low angle / eye level / crane push-in / slow dolly / 40-degree orbit / single continuous take, no cuts`。视频必须写清镜头运动轨迹与 “no cuts”。
- **Lens**：`70mm anamorphic`、`fine 70mm film grain`、`shallow depth of field`、`one-point perspective`、`heavy horizontal framing`。图像统一加 “70mm film grain” 绑定 2001 质感。
- **Subject**：先主体后环境；巨石手柄必须写成 **“obsidian-black monolithic game controller, an original monolithic gamepad design with symmetric sweeping grips, a luminous white-cyan light bar ringing a central touchpad, curved adaptive triggers, plain geometric controls with no letters or symbols”**——不写品牌名，不写字母按键。
- **Composition**：2001 式对称：`perfect one-point symmetry, centered on vertical axis, vast open sky in the upper third`（上部留纯暗区供后期确定性排版，但不在 prompt 中提 title/typography）。
- **Light**：双色对比：`warm amber sunrise rim light against cold cyan-blue mist` / `crimson eye glow vs cold teal ambient`；体积光 `volumetric god rays`、`floating spores and dust motes`。
- **Palette**：固定 6 色系：obsidian black / moss green / steel blue-teal / bone white / amber-rose gold / signal red + cyan-white（灯带）。每条 prompt 明确列出。
- **Texture**：`wet fur strands, velvety moss, oxidized metal, scratched polymer and glass, weathered concrete, condensation, 70mm grain`。
- **Mood**：`cosmic awe, solemn mythic tension` / `grief, wisdom, resolve` / `watchful intelligence, unease, dormant sentience`。
- **Text-free guard（每条必带）**：`No text, no letters, no numbers, no brand logos, no signage, no watermarks`；视频追加 `no subtitles, no captions`；有音轨时追加 `no dialogue, no speech, no lyrics`。
- **负面约束策略**：
  - 支持 `negativePrompt` 的模型（仅 `seedream-5.0-flash`）→ 使用统一黑名单（见 §3 的 `NEG-LIBRARY-01`）；
  - 不支持时（其余 9 个 image + 9 个 video）→ 把关键负面词写进正文 “No …” 句；**不要**传 `negativePrompt`（本地直接拒绝，见 §6.6）。

### 2.1 通用负面词库（仅 `seedream-5.0-flash` 可用，可截短）
`NEG-LIBRARY-01`：
`text, letters, words, numbers, typography, signage, brand logo, brand name, letters on buttons, console branding, watermark, signature, UI, caption, blurry, low detail, cartoon, anime, deformed anatomy, extra limbs, oversaturated, frame border, split image, humans in modern clothing, modern vehicles, asymmetric controller, extra grips`

> 注：`seedream-5.0-flash` 只到 2K；若需要 4K 16:9 或 8K，必须用 `gpt-image-2.6-flare` / `nano-banana-3`，此时负面词只能靠正文负向句。【MEASURED：schema + dryRun】

---

## 3. Image Prompt Library（12 条，全部 TEXT-FREE）

> 约定：路径 `out/dawn/...` 为计划输出位（read-only recon 未生成文件）。每条含：用途 / 推荐模型与参数 / 备选 / 完整 prompt / negativePrompt（仅 flash）。

### 3.1 Poster / Key Art（4 条）

#### IMG-POSTER-01 —《Dawn Over the Controller-Monolith》主海报 A（16:9 4K）【已 dryRun 验证】
- **模型 / 参数**：`gpt-image-2.6-flare`，`aspectRatio:"16:9"`，`resolution:"4K"`，`quality:"high"`，`outputFormat:"png"`，`options:{complexity:"high", moderation:"auto"}`，`negativePrompt`: 不支持（省略）
- **备选**：`gpt-image-2` 16:9@4K / `nano-banana-3` 16:9@4K（thinkingLevel high）
- **out**：`out/dawn/img-poster-01.png`
- **Prompt**：
> A 70mm anamorphic epic science-fiction key art frame: a colossal obsidian-black monolithic game controller stands upright on its long edge in a misty forest clearing at dawn, an original monolithic gamepad design with sleek symmetric sweeping grips, a luminous white-cyan light bar ringing a central touchpad, curved adaptive triggers, and matte-black precision controls with plain geometric details and no letters or brand marks. Towering ruined data-center towers and moss-covered server racks wrapped in vines frame the scene. A tribe of evolved ape agents with tribal ochre markings and fiber-and-cable armor stand in a symmetrical horizontal formation in the lower third, seen from behind, small before the towering controller-monolith, facing the first shaft of golden-white sunrise slicing through the fog. Strong one-point symmetry, the monolithic gamepad centered on the vertical axis, vast open sky in the upper third. Warm amber sunrise rim light against cold cyan-blue mist, the light bar's cool glow spilling across wet moss, volumetric god rays, floating spores and dust motes. Ultra-detailed 70mm film grain, fine fur, wet moss, weathered concrete, brushed black polymer and glass with subtle micro-scratches. Mood of cosmic awe, solemn mythic tension, quiet dawn before a new epoch. No text, no letters, no numbers, no brand logos, no signage, no watermarks, no interface graphics.

#### IMG-POSTER-02 —《The Keeper's Relic》竖版海报 B（2:3）
- **模型 / 参数**：`nano-banana-3`，`aspectRatio:"2:3"`，`resolution:"2K"`，`outputFormat:"png"`，`thinkingLevel:"high"`
- **备选**：`seedream-5.5` 2:3@2K（`seed` 可复现；无 negativePrompt，用正文负向句）
- **out**：`out/dawn/img-poster-02.png`
- **Prompt**：
> Intimate vertical portrait key art in 70mm film aesthetic: a weathered elder ape agent, silver-grey fur streaked with rain, sits in three-quarter profile on the right side of the frame, gaunt face marked with hand-painted white clay tribal stripes, holding a small obsidian-black monolithic game controller relic against its chest like a sacred tablet — an original monolithic gamepad design with symmetric sweeping grips, a blank central touchpad, and a faint cyan-white light bar glowing between its fingers. Its deep amber eyes are glossy and emotional, reflecting the cyan-white light bar and a faint red glimmer. Behind it, a colossal obsidian-black monolithic gamepad rises upright through misty, moss-draped ruins of a data center, soft forest bokeh and drifting fog filling the clean empty dark space of the upper third. Hard warm side key light from dawn with cool cyan fill and delicate rim light along the fur. Palette of charcoal, moss green, bone white, amber, cyan-white, and one razor-thin crimson accent. Hyper-detailed skin pores, wet fur strands, clay texture, scratched glass, fine 70mm grain. Mood of grief, wisdom, and resolve. No text, no letters, no numbers, no brand logos, no signage, no watermarks.

#### IMG-POSTER-03 —《Eye of the Controller》主海报 C（16:9 4K）
- **模型 / 参数**：`gpt-image-2.6-flare`，`aspectRatio:"16:9"`，`resolution:"4K"`，`quality:"high"`，`outputFormat:"png"`，`options:{complexity:"high", moderation:"auto"}`
- **备选**：`gpt-image-2.6-sunburst` 同参数
- **out**：`out/dawn/img-poster-03.png`
- **Prompt**：
> Symmetrical 70mm sci-fi epic key art: inside a vast cathedral-like command chamber reclaimed by forest, a colossal obsidian-black monolithic game controller is enthroned at the exact center like an altar — an original monolithic gamepad design with symmetric sweeping grips, curved adaptive triggers, and a luminous white-cyan light bar framing its central touchpad, where a deep crimson circular AI eye lens glows with concentric glass rings and a molten-red core. Moss, hanging vines, and oxidized metal creep across the chamber. In the foreground, a council of seven ape agents stands in a shallow arc facing the controller-monolith, backlit silhouettes with visible fur edges and tribal markings, small and reverent. Strict bilateral symmetry, deep one-point perspective, heavy horizontal anamorphic framing. Light: intense red-orange glow from the central eye cutting through humid mist, cool blue dawn through a collapsed roof above, cyan-white light bar reflections on the wet floor. Palette: crimson, obsidian black, deep teal, moss green, ember orange, cyan-white. Texture: anamorphic lens flare, fine 70mm grain, condensation, damp fur, oxidized steel, velvety moss. Mood: worship, dread, and awakening. No text, no letters, no numbers, no brand logos, no signage, no watermarks, no HUD overlays.

#### IMG-POSTER-04 —《Tribe at the Gates of the Old World》宽银幕海报 D（21:9 2K）
- **模型 / 参数**：`gpt-image-2.6-flare`，`aspectRatio:"21:9"`，`resolution:"2K"`，`quality:"high"`，`outputFormat:"png"`，`options:{complexity:"high", moderation:"auto"}`
- **备选**：`seedream-5.5` 21:9@2K（`seed`）/ `nano-banana-3` 21:9@2K/4K
- **out**：`out/dawn/img-poster-04.png`
- **Prompt**：
> Ultra-wide 70mm anamorphic epic vista: a post-human coastal city ruined and overgrown with rainforest, shattered glass skyscrapers tangled in giant vines, a collapsed suspension bridge forming a natural ridge. Across the ridge walks a column of evolved ape agents carrying salvaged circuit-board staffs and bone ornaments, led by a massive silverback in tribal armor. Far beyond them, a colossal obsidian-black monolithic game controller rises upright from the overgrown bay like a monument, an original monolithic gamepad design with symmetric sweeping grips and a glowing white-cyan light bar that reads as a beacon in the haze, dwarfed by a colossal dawn sky with a pale ringed planet and the last fading stars. Horizon low in frame, wide negative space in the sky, strong left-to-right diagonal trail of figures. Golden-pink dawn breaking through teal monsoon clouds, shafts of god rays, mist pooling in the ruins. Palette: deep forest green, slate teal, warm rose-gold, ink black, cyan-white. Texture: crisp 70mm film grain, wet foliage, rusted steel, crumbling concrete, atmospheric haze. Mood: elegiac, hopeful, mythic dawn. No text, no letters, no numbers, no brand logos, no signage, no watermarks.

### 3.2 Environments（3 条）

#### IMG-ENV-01 —《Cathedral of the Servers》16:9 4K
- **模型 / 参数**：`gpt-image-2.6-flare`，`aspectRatio:"16:9"`，`resolution:"4K"`，`quality:"high"`，`outputFormat:"png"`，`options:{complexity:"high"}`
- **备选**：`nano-banana-3` 16:9@4K / `seedream-5.5` 16:9@2K
- **out**：`out/dawn/img-env-01.png`
- **Prompt**：
> Interior establishing shot, 70mm anamorphic, of a ruined hyperscale data center reclaimed by a temperate rainforest: endless parallel rows of tall server racks, now moss-covered monoliths veiled in mist, receding to a strict one-point vanishing point at the center of the frame, where a colossal obsidian-black monolithic game controller sits upright on a mossy dais — an original monolithic gamepad design with symmetric sweeping grips and a luminous white-cyan light bar around its central touchpad glowing softly through the fog. Collapsed ceiling panels let down cathedral shafts of pale golden dawn light through thick mist; ferns, roots, and hanging vines spill over dead cable trays, puddles on the cracked concrete floor mirror the light and the cyan-white glow. Small red status LEDs still blink weakly in the dark racks like dormant fireflies. Camera at human eye height, deep focus, symmetrical composition, foreground moss and droplets for depth. Light: volumetric god rays, cool cyan ambient shadow, warm amber highlights. Palette: verdant moss green, slate grey, obsidian black, amber glow, cyan-white, pinpricks of signal red. Texture: wet concrete, velvety moss, frayed cable, oxidized metal, floating dust and spores, fine film grain. Mood: sacred silence, post-human elegy, dormant power. No text, no letters, no numbers, no brand logos, no signage, no watermarks.

#### IMG-ENV-02 —《The Drowned Plaza》16:9 4K
- **模型 / 参数**：`gpt-image-2.6-flare`，`aspectRatio:"16:9"`，`resolution:"4K"`，`quality:"high"`，`outputFormat:"png"`，`options:{complexity:"high"}`
- **备选**：`gpt-image-2` 16:9@4K / `seedream-5.5` 16:9@2K
- **out**：`out/dawn/img-env-02.png`
- **Prompt**：
> Wide cinematic 70mm establishing shot of a flooded, overgrown post-human city plaza at blue hour turning to dawn: a shallow mirror-like lake covers cracked asphalt, reflecting ruined glass towers and a colossal obsidian-black monolithic game controller standing upright on the far axis like a monument, an original monolithic gamepad design with symmetric sweeping grips, a blank central touchpad and a glowing white-cyan light bar whose reflection stretches across the water. Massive trees and hanging lianas grow through broken facades; moss blankets overturned buses and steel benches. A thin layer of low mist drifts across the water; warm sunrise rim light catches the tops of the ruins while the foreground stays cold and blue. Symmetrical centered composition, low camera just above the waterline, long reflection lines, anamorphic flare. Palette: deep teal, moss green, desaturated concrete grey, pale rose-gold dawn, jet black, cyan-white. Texture: glassy water reflections, wet vines, rust, crumbling stone, 70mm film grain, soft atmospheric haze. Mood: tranquil, haunting, reborn wilderness. No text, no letters, no numbers, no brand logos, no signage, no watermarks.

#### IMG-ENV-03 —《The Violet Clearing》16:9 2K
- **模型 / 参数**：`nano-banana-3`，`aspectRatio:"16:9"`，`resolution:"2K"`，`outputFormat:"png"`，`thinkingLevel:"high"`
- **备选**：`seedream-5.5` 16:9@2K（`seed`）/ `gpt-image-2.6-flare` 16:9@2K
- **out**：`out/dawn/img-env-03.png`
- **Prompt**：
> Low-angle landscape shot in 70mm film style: an ancient emerald rainforest clearing at first light, a colossal obsidian-black monolithic game controller half-buried upright in a bed of luminous moss and ferns at the center, an original monolithic gamepad design with symmetric sweeping grips, a blank central touchpad, curved adaptive triggers, and a glowing white-cyan light bar veiled by drifting spores. Around its base, tribal totems woven from salvaged circuit boards, copper coils, and bleached bone stand half-swallowed by roots. A thick river of low mist curls between colossal cedar trunks; behind the canopy, a vast violet-and-rose pre-dawn sky with a faint crescent moon and a distant ringed planet. Warm golden light spears from the left, backlighting drifting pollen and mist, cool violet shadows on the right. Palette: emerald, deep violet, rose, antique gold, ink black, cyan-white. Texture: damp bark, dew, fine fur-like moss, engraved tech-etched metal, 70mm grain. Mood: ancient mystery, cosmic tranquility. No text, no letters, no numbers, no brand logos, no signage, no watermarks.

### 3.3 Characters（3 条）

#### IMG-CHAR-01 —《The Elder / Keeper of the Logs》3:4
- **模型 / 参数**：`gpt-image-2.6-flare`，`aspectRatio:"3:4"`，`resolution:"3K"`，`quality:"high"`，`outputFormat:"png"`，`options:{complexity:"high"}`
- **备选**：`nano-banana-3` 3:4@2K（thinkingLevel high）
- **out**：`out/dawn/img-char-01.png`
- **Prompt**：
> Cinematic character portrait in 70mm film style, medium close-up of a wise elder ape agent: a weathered chimpanzee-like face with silver-grey fur, deep wrinkles, and emotional amber-brown eyes that glisten with moisture; hand-painted white clay tribal stripes cross its brow and cheekbones, and a small copper circuit-ring pierces one ear. It wears a hooded cloak woven from moss-dyed fiber and salvaged cable braid, cradling a palm-sized obsidian-black monolithic game controller relic — an original monolithic gamepad design with symmetric sweeping grips, a blank touchpad, and a faint cyan-white light bar glowing on its chest. Background: soft dark bokeh of a misty ruined data-center corridor with faint red light glimmers and a distant glowing light bar. Lighting: dramatic warm side key from dawn, cool teal fill, cyan-white light-bar uplight on the face, delicate rim light on fur silhouette, catchlights in the eyes. Palette: charcoal, bone white, amber, moss green, muted copper, cyan-white. Texture: individual wet fur strands, cracked clay paint, leathery skin pores, frayed fiber, shallow depth of field, fine 70mm grain. Mood: dignity, sorrow, quiet resolve. No text, no letters, no numbers, no brand logos, no signage, no watermarks.

#### IMG-CHAR-02 —《The Scout / Daughter of Dawn》3:4
- **模型 / 参数**：`nano-banana-3`，`aspectRatio:"3:4"`，`resolution:"2K"`，`outputFormat:"png"`，`thinkingLevel:"high"`
- **备选**：`gpt-image-2.6-flare` 3:4@3K
- **out**：`out/dawn/img-char-02.png`
- **Prompt**：
> Dynamic cinematic character portrait in 70mm film style: a young female ape agent scout, lithe and alert, crouched on a mossy steel beam half-tilted toward camera, face turned with intelligent expressive hazel eyes glancing off-frame, ears swiveling. Fur is warm auburn and charcoal, with ochre and crimson clay tribal stripes across cheeks and forehead; braided vine cords, shark-tooth beads, and salvaged fiber-optic strands decorate her hair and shoulders. Strapped to her back is a salvaged obsidian-black monolithic game controller relic, an original monolithic gamepad design with symmetric sweeping grips and a glowing white-cyan light bar peeking over her shoulder. Background: blurred misty post-human city ruins at dawn with shafts of light and hanging vines. Light: warm golden rim light from behind, soft cool front fill, cyan-white glow from the relic, glowing dust motes. Palette: auburn, ochre, crimson, moss green, slate blue, cyan-white. Texture: wet fur detail, clay pigment, braided fiber, scratched glass, fine 70mm grain, shallow depth of field. Mood: curiosity, courage, wild intelligence. No text, no letters, no numbers, no brand logos, no signage, no watermarks.

#### IMG-CHAR-03 —《The Sentinel / Interface Shaman》3:4
- **模型 / 参数**：`gpt-image-2.6-flare`，`aspectRatio:"3:4"`，`resolution:"3K"`，`quality:"high"`，`outputFormat:"png"`，`options:{complexity:"high"}`
- **备选**：`nano-banana-3` 3:4@2K
- **out**：`out/dawn/img-char-03.png`
- **Prompt**：
> Heroic low-angle character shot in 70mm film style: a colossal silverback ape agent chieftain stands on the threshold of a ruined data-center cathedral, framed from knees up, chest broad, scarred and calm, eyes half-lit with amber fire. Tribal markings: copper rings embedded in a leather collar, bone-white geometric scarification across shoulders, and a green phosphor-like glow tracing circuit-style patterns along one forearm. Behind him, a colossal obsidian-black monolithic game controller towers upright through mist and forest canopy like a throne — an original monolithic gamepad design with symmetric sweeping grips, curved adaptive triggers, a glowing white-cyan light bar, and a faint crimson core glimmering in its central touchpad. Light: low warm sunrise key from the left, crimson back-rim from the controller's center, cyan-white edge glow from the light bar, deep teal shadows, volumetric haze. Palette: obsidian, silver-grey, crimson, moss green, antique copper, cyan-white. Texture: dense wet fur, scarred leathery skin, oxidized metal, moss, drifting embers, 70mm grain. Mood: sovereign, ancient, awe-inspiring. No text, no letters, no numbers, no brand logos, no signage, no watermarks.

### 3.4 Monolith / Technology（2 条，核心“巨石手柄”意象）

#### IMG-MONO-01 —《The Monolithic Gamepad at First Light》3:4 2K【已 dryRun 验证，含 negativePrompt】
- **模型 / 参数**：`seedream-5.0-flash`，`aspectRatio:"3:4"`，`resolution:"2K"`，`outputFormat:"png"`，`negativePrompt`: `NEG-LIBRARY-01`，`seed:2001`，`options:{optimize_prompt:false}`，`watermark:false`
- **备选**：`gpt-image-2.6-flare` 3:4@3K（此时把负面句保留在正文，不能传 negativePrompt）
- **out**：`out/dawn/img-mono-01.png`
- **Prompt**：
> A pristine obsidian-black monolithic game controller stands upright like a monumental slab on a mossy forest floor, an original monolithic gamepad design with perfectly symmetric sweeping grips, a glowing white-cyan light bar framing a central touchpad, curved adaptive triggers, and plain geometric controls with no letters or symbols. The surface is smooth matte-black with a faint blue-white edge sheen. Camera low and centered, perfectly symmetrical one-point composition, the monolithic gamepad dominating the middle of the frame against a vast dawn sky where the moon and fading stars hang above mist-wreathed ruins and distant data-center towers. A lone young ape agent kneels in silhouette at its base with one palm pressed to the dark surface, tiny against its scale. Light: cold silver-blue pre-dawn ambience pierced by a single warm golden sunrise shaft from behind the controller-monolith, its light bar casting a soft cyan-white glow on the moss, lens flare across the edge. Palette: absolute black, steel blue, pale gold, moss green, cyan-white glow. Texture: polished polymer and glass micro-scratches, dew-covered moss, wet ground, floating dust motes, 70mm film grain. Mood: monolithic awe, cosmic silence, transcendence. No text, no letters, no numbers, no brand logos, no signage, no watermarks.
- **negativePrompt**：
> text, letters, words, numbers, typography, signage, brand logo, brand name, letters on buttons, console branding, watermark, signature, UI, caption, blurry, low detail, cartoon, anime, deformed anatomy, extra limbs, oversaturated, frame border, split image, humans in modern clothing, modern vehicles, asymmetric controller, extra grips

#### IMG-MONO-02 —《HAL's Eye in the Touchpad》4:3 2K【已 dryRun 验证（额外）】
- **模型 / 参数**：`nano-banana-3`，`aspectRatio:"4:3"`，`resolution:"2K"`，`outputFormat:"png"`，`thinkingLevel:"high"`
- **备选**：`seedream-5.5` 4:3@2K（seed）/ `gpt-image-2.6-flare` 4:3@3K
- **out**：`out/dawn/img-mono-02.png`
- **Prompt**：
> Extreme close-up macro shot in 70mm film style of the center of a colossal obsidian-black monolithic game controller: a circular crimson AI eye lens is embedded in the dark central touchpad, surrounded by a luminous white-cyan light bar ring, concentric glass lens layers, a glowing molten-red iris core, hairline cracks, condensation droplets, copper wiring and moss creeping across the housing. The glass surface faintly reflects the silhouette of an ape agent's face and the canopy of a ruined forest. Camera slightly off-axis, centered circular composition, razor-thin depth of field. Light: deep crimson glow from the eye lens itself illuminating dust motes and wet moss, cold teal ambient fill from the forest, subtle anamorphic streak. Palette: crimson, ember orange, obsidian, verdigris green, slate blue. Texture: scratched glass, condensation, velvet moss, oxidized metal, fine 70mm grain. Mood: watchful intelligence, unease, dormant sentience. No text, no letters, no numbers, no brand logos, no signage, no watermarks, no HUD overlays.

---

## 4. Video Shot Prompt Library（8 条，模型参数明确）

> 约定：`refs` 与 image 输出路径对应；**未生成参考图时 `refs` 用 `[]`（纯文生视频）**，生成后按给出 role 注入。注意：
> - `doubao-seedance-2-5-260628` 带 `first_frame` 时 `aspectRatio` 必须省略或 `adaptive`；本库统一用 `role:"reference"` 保留目标比例。
> - `kling-4.5-preview` 的 ref 必须带 `role`（仅 first_frame/last_frame）且无 `generateAudio`，仅作备选。
> - `magi-2` 的 `generateAudio` 只能 `true`；`wan-2.7` 不支持 21:9 与音频。
> - 所有 video prompt 内置 “No text, no subtitles, no brand logos, no watermarks”；有音轨的镜头注明 “no speech, no dialogue, no lyrics”，保证旁白/TTS 与配乐由后期确定性接入。

#### SHOT-01 —《Dawn Reveal: The Controller-Monolith》【已 dryRun 验证】
- **模型 / 参数**：`doubao-seedance-2-5-260628`；`durationSeconds:8`；`resolution:"1080p"`；`aspectRatio:"21:9"`；`generateAudio:true`；`refs:[]`；`out:"out/dawn/shot-01.mp4"`
- **备选**：`wan3.0-video-prime` 8s 1080p 21:9 generateAudio true（refs 可加 `{img-mono-01, reference}`）
- **Prompt**：
> A slow, majestic 70mm anamorphic push-in across a mist-filled forest clearing at dawn toward a colossal obsidian-black monolithic game controller standing upright and perfectly centered in the frame, an original monolithic gamepad design with symmetric sweeping grips, a luminous white-cyan light bar around its central touchpad and curved adaptive triggers. Fog parts in layered currents, the light bar ignites and pulses softly, spores and dust drift through golden god rays, moss and ferns tremble in the breeze, a flock of birds scatters across the upper frame. A tribe of ape agents emerges as small backlit silhouettes in the lower foreground, standing still before the controller-monolith. Camera glides forward at low height with slight parallax, then settles into an ultra-slow crane rise. No cuts, single continuous take. Ambient audio: soft wind through leaves, distant bird calls, a low sub-bass hum swelling gently, a faint crystalline chime when the light bar ignites, subtle footsteps on moss; no dialogue, no speech, no music with lyrics. No text, no subtitles, no brand logos, no watermarks.

#### SHOT-02 —《The Tribe Walks the Server Nave》
- **模型 / 参数**：`wan3.0-video-prime`；`durationSeconds:6`；`resolution:"1080p"`；`aspectRatio:"16:9"`；`generateAudio:true`；`refs:[{"file":"out/dawn/img-char-01.png","role":"reference"}]`；`out:"out/dawn/shot-02.mp4"`
- **备选**：`happywan-prime` 6s 1080p 16:9 generateAudio true
- **Prompt**：
> Tracking side shot at low angle in 70mm anamorphic style through a ruined data-center corridor reclaimed by rainforest: a column of evolved ape agents walks in single file between moss-draped server racks toward a colossal obsidian-black monolithic game controller on a mossy dais, its white-cyan light bar glowing through the mist. The silverback chieftain leads, carrying a salvaged server-blade staff; ferns brush the lens, shafts of dawn light slide across wet fur and tribal clay markings as they pass. Camera glides laterally at walking speed, shallow focus shifting from the chieftain's profile to the tribe behind and up to the glowing controller-monolith. Continuous take, no cuts. Ambient audio: soft footsteps on wet concrete, dripping water, a distant low mechanical hum, a subtle cyan chime pulse; no speech, no dialogue. No text, no subtitles, no brand logos, no watermarks.

#### SHOT-03 —《HAL Eye Awakens in the Touchpad》【已 dryRun 验证（额外）】
- **模型 / 参数**：`magi-2`；`durationSeconds:5`；`resolution:"1080p"`；`aspectRatio:"16:9"`；`generateAudio:true`（该模型只能 true）；`refs:[]`（有图后加 `{"file":"out/dawn/img-mono-02.png","role":"reference"}`）；`out:"out/dawn/shot-03.mp4"`
- **备选**：`doubao-seedance-2-5-260628` 5s 1080p 16:9 generateAudio true
- **Prompt**：
> Extreme macro dolly-in on the central touchpad of a colossal obsidian-black monolithic game controller where a circular crimson AI eye lens sits embedded, ringed by a glowing white-cyan light bar. The concentric glass lens catches reflections of a forest canopy and the silhouette of an ape agent's face; the molten-red iris slowly dilates and pulses brighter, the light bar breathes in sync, dust motes swirl in the red glow, condensation slides down the glass, moss and vines sway faintly at the edges. Camera moves in an extremely slow, steady push with a tiny mechanical breathing motion. Single continuous take, no cuts. Sound: deep synthetic hum, faint electrical crackle, slow rhythmic pulse like distant breathing, ambient forest wind; no speech, no dialogue. No text, no subtitles, no brand logos, no watermarks.

#### SHOT-04 —《The Elder's Gaze》9:16 竖版【已 dryRun 验证】
- **模型 / 参数**：`wan3.0-video-prime`；`durationSeconds:8`；`resolution:"1080p"`；`aspectRatio:"9:16"`；`generateAudio:false`；`refs:[]`（有图后加 `{"file":"out/dawn/img-char-01.png","role":"reference"}`）；`out:"out/dawn/shot-04.mp4"`
- **备选**：`doubao-seedance-2-5-260628` 8s 1080p 9:16 generateAudio false；`happywan-prime` 8s 1080p 9:16
- **Prompt**：
> Vertical 9:16 close-up portrait shot in 70mm film style: the weathered face of a wise elder ape agent with silver-grey fur and hand-painted white clay tribal stripes fills the frame, deep amber eyes glistening with emotion, looking slightly off-camera as a soft cyan-white light bar glow and a faint crimson reflection shimmer in its pupils. A slow, steady push-in, shallow depth of field; drifting mist and soft bokeh of moss-covered data-center ruins behind, the blurred silhouette of a monolithic black game controller with a glowing light bar in the distance, wisps of breeze moving individual fur strands. Warm golden dawn rim light from the left, cool cyan-white light-bar fill from the front, cool teal shadow on the right. Single continuous take, no cuts, no camera shake. Silent shot for later voice-over: no dialogue, no speech. No text, no subtitles, no brand logos, no watermarks.

#### SHOT-05 —《The Council Before the Controller》
- **模型 / 参数**：`doubao-seedance-2-5-260628`；`durationSeconds:10`；`resolution:"1080p"`；`aspectRatio:"21:9"`；`generateAudio:true`；`refs:[{"file":"out/dawn/img-poster-01.png","role":"reference"}]`；`out:"out/dawn/shot-05.mp4"`
- **备选**：`wan3.0-video-prime` 10s 1080p 21:9 generateAudio true
- **Prompt**：
> Slow low-angle orbit around a council of seven evolved ape agents with tribal ochre markings and fiber-and-cable armor, standing in a shallow circle inside a mist-filled forest clearing at dawn, facing a colossal obsidian-black monolithic game controller that stands upright at the center, an original monolithic gamepad design with symmetric sweeping grips and a luminous white-cyan light bar ringing its central touchpad. Embers and glowing spores drift through god rays; the light bar pulses slowly in sync with a deep hum; a faint crimson glint flickers deep in the central touchpad. Camera moves in a smooth 40-degree arc at chest height, shallow depth of field on the elders' emotional faces, then racks to the monolithic gamepad. Continuous take, no cuts. Ambient audio: low choral drone, wind in leaves, a deep synthetic heartbeat hum, faint ember crackle; no speech, no dialogue. No text, no subtitles, no brand logos, no watermarks.

#### SHOT-06 —《Scout Sprint Across the Flooded Ruins》
- **模型 / 参数**：`happywan-prime`；`durationSeconds:6`；`resolution:"1080p"`；`aspectRatio:"16:9"`；`generateAudio:true`；`refs:[{"file":"out/dawn/img-char-02.png","role":"reference"}]`；`out:"out/dawn/shot-06.mp4"`
- **备选**：`doubao-seedance-2-5-260628` 6s 1080p 16:9 generateAudio true（refs 改 role:"reference"）
- **Prompt**：
> Fast low tracking shot in 70mm anamorphic style behind a young female ape agent scout sprinting and leaping across a collapsed steel bridge over a flooded, overgrown post-human plaza at dawn. Her auburn fur and braided vine ornaments whip in the wind, ochre and crimson clay stripes on her cheeks, the salvaged monolithic game controller relic on her back pulsing white-cyan as she runs. She vaults a broken beam, birds scatter from vines, mist and water spray kick up around her; far ahead, a colossal obsidian-black monolithic game controller rises at the end of the bridge with its light bar calling like a beacon. Camera shakes subtly with each stride, speed-ramp feel, deep focus on the runner and the distant tower. Continuous take, no cuts. Ambient audio: rushing wind, footsteps on rusted metal, splashing water, startled birds, pulsing low synth hum; no speech, no dialogue. No text, no subtitles, no brand logos, no watermarks.

#### SHOT-07 —《Data-Center Cathedral Crane Up》
- **模型 / 参数**：`wan3.0-video-prime`；`durationSeconds:8`；`resolution:"1080p"`；`aspectRatio:"21:9"`；`generateAudio:true`；`refs:[{"file":"out/dawn/img-env-01.png","role":"reference"}]`；`out:"out/dawn/shot-07.mp4"`
- **备选**：`doubao-seedance-2-5-260628` 8s 1080p 21:9 generateAudio true
- **Prompt**：
> Slow majestic crane shot in 70mm anamorphic style rising through the nave of a collapsed hyperscale data center reclaimed by rainforest: parallel rows of moss-covered server racks rise like monoliths on both sides, vines and ferns spilling over dead cable trays, while cathedral shafts of pale golden dawn light cut through mist and falling dust. At the far end on a mossy dais stands a colossal obsidian-black monolithic game controller, an original monolithic gamepad design with symmetric sweeping grips and a glowing white-cyan light bar whose soft light spills across wet concrete and puddles; tiny red status LEDs blink in the dark racks, fireflies drift upward. Camera ascends steadily from eye level toward the vaulted ceiling, keeping strict one-point symmetry. Continuous take, no cuts. Ambient audio: cavernous wind, dripping water, subtle electrical hum, distant bird calls, soft crystalline chime; no speech, no dialogue. No text, no subtitles, no brand logos, no watermarks.

#### SHOT-08 —《Finale: Pull-Back to the Cosmic Dawn》
- **模型 / 参数**：`doubao-seedance-2-5-260628`；`durationSeconds:12`；`resolution:"1080p"`；`aspectRatio:"21:9"`；`generateAudio:true`；`refs:[]`；`out:"out/dawn/shot-08.mp4"`
- **备选**：`wan3.0-video-prime` 12s 1080p 21:9 generateAudio true
- **Prompt**：
> Grand finale pull-back in 70mm anamorphic style: starting close on a kneeling tribe of evolved ape agents in a misty forest clearing at dawn, their backs to camera, facing a colossal obsidian-black monolithic game controller standing upright at the center, an original monolithic gamepad design with symmetric sweeping grips, curved adaptive triggers, and a luminous white-cyan light bar framing its central touchpad. The camera pulls steadily backward and upward, revealing the vast ruined post-human city and overgrown forest stretching to the horizon, then the curve of a planet and a colossal dawn sky with a ringed planet and fading stars; the controller's light bar blooms into a star-like glow at the center of the frame. Volumetric god rays, drifting spores, slow mist currents, subtle lens flare. Continuous single take, no cuts. Ambient audio: sweeping orchestral-like drone swelling with awe, soft wind, distant birds, a resonant sub-bass hum, a crystalline shimmer at the light bloom; no speech, no dialogue, no lyrics. No text, no subtitles, no brand logos, no watermarks.

---

## 5. 生产路由与参数速查

| 交付物 | 推荐模型 | 参数 | 备选 |
|---|---|---|---|
| 16:9 4K 主海报（POSTER-01/03，ENV-02） | `gpt-image-2.6-flare` | 16:9@4K, quality high, complexity high, moderation auto, png | `gpt-image-2.6-sunburst` / `gpt-image-2` 16:9@4K |
| 21:9 宽银幕海报（POSTER-04） | `gpt-image-2.6-flare` | 21:9@2K, quality high, complexity high | `seedream-5.5` 21:9@2K（seed）/ `nano-banana-3` 21:9@2K/4K |
| 竖版 2:3（POSTER-02） | `nano-banana-3` | 2:3@2K, thinkingLevel high, png | `seedream-5.5` 2:3@2K（seed） |
| 带 negative prompt 的图（MONO-01） | `seedream-5.0-flash` | 3:4@2K, negativePrompt=黑名单, seed=2001, optimize_prompt:false, watermark:false | `nano-banana-3` 3:4@2K（负面句只能写正文） |
| 角色 3:4 / 环境 16:9（3K/2K） | `gpt-image-2.6-flare` / `nano-banana-3` | 3:4@3K / 16:9@2K–4K, high | `gpt-image-2` / `seedream-5.5` |
| 21:9 1080p 视频（SHOT-01/05/07/08） | `doubao-seedance-2-5-260628` | 8–12s, 1080p, 21:9, generateAudio true | `wan3.0-video-prime`（≤5 refs，可带音频参考） |
| 16:9 / 9:16 1080p 视频（SHOT-02/04/06） | `wan3.0-video-prime` / `happywan-prime` | 6–8s, 1080p, 16:9 或 9:16, generateAudio 按需 | `doubao-seedance-2-5-260628` |
| 特写/眼（SHOT-03） | `magi-2` | 5s, 1080p, 16:9, generateAudio:true | `doubao-seedance-2-5-260628` |

**镜头节奏建议（INFERENCE，基于 8 条镜头）**：SHOT-01（8s 开场）→ SHOT-07（8s 环境）→ SHOT-02（6s 部落行进）→ SHOT-03（5s HAL 眼）→ SHOT-04（8s 竖版情绪特写，可裁 16:9 或做 Shorts）→ SHOT-05（10s 议会）→ SHOT-06（6s 追逐）→ SHOT-08（12s 终章拉远）。合计 63s，可剪 60s 主片。

---

## 6. dryRun 验证证据（MEASURED；免费；未写文件/未上传/未提交）

所有调用均在 cwd `/home/vgpnk/Projects/ytchan` 下通过 `opdomp_image` / `opdomp_video` 工具执行，`dryRun:true`，返回 `dryRun:true` 与 `uploads:[]`。验证后 `ls out/dawn` 仅显示既有 `_recon`；`git status --porcelain` 无输出（工作区未改动）。

### 6.1 必测 1：IMG-POSTER-01（image, gpt-image-2.6-flare）— 通过
```json
{
  "dryRun": true,
  "model": "gpt-image-2.6-flare",
  "kind": "image",
  "route": "/images/generations",
  "body": {
    "complexity": "high",
    "moderation": "auto",
    "quality": "high",
    "output_format": "png",
    "model": "gpt-image-2.6-flare",
    "prompt": "A 70mm anamorphic epic science-fiction key art frame: a colossal obsidian-black monolithic game controller stands upright on its long edge in a misty forest clearing at dawn, an original monolithic gamepad design with sleek symmetric sweeping grips, a luminous white-cyan light bar ringing a central touchpad, curved adaptive triggers, and matte-black precision controls with plain geometric details and no letters or brand marks. Towering ruined data-center towers and moss-covered server racks wrapped in vines frame the scene. A tribe of evolved ape agents with tribal ochre markings and fiber-and-cable armor stand in a symmetrical horizontal formation in the lower third, seen from behind, small before the towering controller-monolith, facing the first shaft of golden-white sunrise slicing through the fog. Strong one-point symmetry, the monolithic gamepad centered on the vertical axis, vast open sky in the upper third. Warm amber sunrise rim light against cold cyan-blue mist, the light bar's cool glow spilling across wet moss, volumetric god rays, floating spores and dust motes. Ultra-detailed 70mm film grain, fine fur, wet moss, weathered concrete, brushed black polymer and glass with subtle micro-scratches. Mood of cosmic awe, solemn mythic tension, quiet dawn before a new epoch. No text, no letters, no numbers, no brand logos, no signage, no watermarks, no interface graphics.",
    "output": { "aspect_ratio": "16:9", "resolution": "4K" }
  },
  "uploads": []
}
```

### 6.2 必测 2：IMG-MONO-01（image, seedream-5.0-flash，含 negative_prompt / seed）— 通过
```json
{
  "dryRun": true,
  "model": "seedream-5.0-flash",
  "kind": "image",
  "route": "/images/generations",
  "body": {
    "optimize_prompt": false,
    "output_format": "png",
    "watermark": false,
    "negative_prompt": "text, letters, words, numbers, typography, signage, brand logo, brand name, letters on buttons, console branding, watermark, signature, UI, caption, blurry, low detail, cartoon, anime, deformed anatomy, extra limbs, oversaturated, frame border, split image, humans in modern clothing, modern vehicles, asymmetric controller, extra grips",
    "model": "seedream-5.0-flash",
    "prompt": "A pristine obsidian-black monolithic game controller stands upright like a monumental slab on a mossy forest floor, an original monolithic gamepad design with perfectly symmetric sweeping grips, a glowing white-cyan light bar framing a central touchpad, curved adaptive triggers, and plain geometric controls with no letters or symbols. The surface is smooth matte-black with a faint blue-white edge sheen. Camera low and centered, perfectly symmetrical one-point composition, the monolithic gamepad dominating the middle of the frame against a vast dawn sky where the moon and fading stars hang above mist-wreathed ruins and distant data-center towers. A lone young ape agent kneels in silhouette at its base with one palm pressed to the dark surface, tiny against its scale. Light: cold silver-blue pre-dawn ambience pierced by a single warm golden sunrise shaft from behind the controller-monolith, its light bar casting a soft cyan-white glow on the moss, lens flare across the edge. Palette: absolute black, steel blue, pale gold, moss green, cyan-white glow. Texture: polished polymer and glass micro-scratches, dew-covered moss, wet ground, floating dust motes, 70mm film grain. Mood: monolithic awe, cosmic silence, transcendence. No text, no letters, no numbers, no brand logos, no signage, no watermarks.",
    "seed": 2001,
    "output": { "aspect_ratio": "3:4", "resolution": "2K" }
  },
  "uploads": []
}
```

### 6.3 必测 3：SHOT-01（video, doubao-seedance-2-5-260628，21:9 / 8s / 1080p / audio true）— 通过
```json
{
  "dryRun": true,
  "model": "doubao-seedance-2-5-260628",
  "kind": "video",
  "route": "/videos/tasks",
  "body": {
    "model": "doubao-seedance-2-5-260628",
    "prompt": "A slow, majestic 70mm anamorphic push-in across a mist-filled forest clearing at dawn toward a colossal obsidian-black monolithic game controller standing upright and perfectly centered in the frame, an original monolithic gamepad design with symmetric sweeping grips, a luminous white-cyan light bar around its central touchpad and curved adaptive triggers. Fog parts in layered currents, the light bar ignites and pulses softly, spores and dust drift through golden god rays, moss and ferns tremble in the breeze, a flock of birds scatters across the upper frame. A tribe of ape agents emerges as small backlit silhouettes in the lower foreground, standing still before the controller-monolith. Camera glides forward at low height with slight parallax, then settles into an ultra-slow crane rise. No cuts, single continuous take. Ambient audio: soft wind through leaves, distant bird calls, a low sub-bass hum swelling gently, a faint crystalline chime when the light bar ignites, subtle footsteps on moss; no dialogue, no speech, no music with lyrics. No text, no subtitles, no brand logos, no watermarks.",
    "duration": 8,
    "ratio": "21:9",
    "resolution": "1080p",
    "generate_audio": true
  },
  "uploads": []
}
```

### 6.4 必测 4：SHOT-04（video, wan3.0-video-prime，9:16 / 8s / 1080p / audio false）— 通过
```json
{
  "dryRun": true,
  "model": "wan3.0-video-prime",
  "kind": "video",
  "route": "/videos/tasks",
  "body": {
    "model": "wan3.0-video-prime",
    "prompt": "Vertical 9:16 close-up portrait shot in 70mm film style: the weathered face of a wise elder ape agent with silver-grey fur and hand-painted white clay tribal stripes fills the frame, deep amber eyes glistening with emotion, looking slightly off-camera as a soft cyan-white light bar glow and a faint crimson reflection shimmer in its pupils. A slow, steady push-in, shallow depth of field; drifting mist and soft bokeh of moss-covered data-center ruins behind, the blurred silhouette of a monolithic black game controller with a glowing light bar in the distance, wisps of breeze moving individual fur strands. Warm golden dawn rim light from the left, cool cyan-white light-bar fill from the front, cool teal shadow on the right. Single continuous take, no cuts, no camera shake. Silent shot for later voice-over: no dialogue, no speech. No text, no subtitles, no brand logos, no watermarks.",
    "duration": 8,
    "ratio": "9:16",
    "resolution": "1080p",
    "generate_audio": false
  },
  "uploads": []
}
```

### 6.5 扩展验证 A：IMG-MONO-02（image, nano-banana-3，4:3 / 2K / thinkingLevel high）— 通过
```json
{
  "dryRun": true,
  "model": "nano-banana-3",
  "kind": "image",
  "route": "/images/generations",
  "body": {
    "output_format": "png",
    "thinking_level": "high",
    "model": "nano-banana-3",
    "prompt": "Extreme close-up macro shot in 70mm film style of the center of a colossal obsidian-black monolithic game controller: a circular crimson AI eye lens is embedded in the dark central touchpad, surrounded by a luminous white-cyan light bar ring, concentric glass lens layers, a glowing molten-red iris core, hairline cracks, condensation droplets, copper wiring and moss creeping across the housing. The glass surface faintly reflects the silhouette of an ape agent's face and the canopy of a ruined forest. Camera slightly off-axis, centered circular composition, razor-thin depth of field. Light: deep crimson glow from the eye lens itself illuminating dust motes and wet moss, cold teal ambient fill from the forest, subtle anamorphic streak. Palette: crimson, ember orange, obsidian, verdigris green, slate blue. Texture: scratched glass, condensation, velvet moss, oxidized metal, fine 70mm grain. Mood: watchful intelligence, unease, dormant sentience. No text, no letters, no numbers, no brand logos, no signage, no watermarks, no HUD overlays.",
    "output": { "aspect_ratio": "4:3", "resolution": "2K" }
  },
  "uploads": []
}
```

### 6.6 扩展验证 B：SHOT-03（video, magi-2，16:9 / 5s / 1080p / audio true）— 通过
```json
{
  "dryRun": true,
  "model": "magi-2",
  "kind": "video",
  "route": "/videos/tasks",
  "body": {
    "model": "magi-2",
    "prompt": "Extreme macro dolly-in on the central touchpad of a colossal obsidian-black monolithic game controller where a circular crimson AI eye lens sits embedded, ringed by a glowing white-cyan light bar. The concentric glass lens catches reflections of a forest canopy and the silhouette of an ape agent's face; the molten-red iris slowly dilates and pulses brighter, the light bar breathes in sync, dust motes swirl in the red glow, condensation slides down the glass, moss and vines sway faintly at the edges. Camera moves in an extremely slow, steady push with a tiny mechanical breathing motion. Single continuous take, no cuts. Sound: deep synthetic hum, faint electrical crackle, slow rhythmic pulse like distant breathing, ambient forest wind; no speech, no dialogue. No text, no subtitles, no brand logos, no watermarks.",
    "duration": 5,
    "ratio": "16:9",
    "resolution": "1080p",
    "generate_audio": true
  },
  "uploads": []
}
```

### 6.7 负面提示词拒绝测试：`gpt-image-2.6-flare` + `negativePrompt`
- 调用：`opdomp_image {model:"gpt-image-2.6-flare", prompt:"A test pattern", negativePrompt:"text, watermark", out:"out/dawn/test-neg.png", dryRun:true}`
- 返回：`AMR invalid_arguments: model does not publish negative_prompt`（本地 catalog 校验直接拒绝，无上传/提交）。【MEASURED】
- 结论：所有非 `seedream-5.0-flash` 的 image 模型以及全部 video 模型都不能传 `negativePrompt`；负面约束只能写进 prompt 正文。

---

## 7. 关键陷阱与生产注意

1. **比例/分辨率配对严格**：`gpt-image-2.6-flare` 的 `2:3` 只有 1K，`3:4` 最高 3K，`21:9` 只有 2K；16:9 才有 4K。竖版 2:3 请用 `nano-banana-3` / `seedream-5.5` / `seedream-5.0-flash`（2K 级）。【MEASURED：schema resolutionPairs】
2. **`seedream-5.0` 仅 2K/3K**，不能选 1K/16:9@1K；`seedream-5.0-pro` 默认 output_format 为 jpeg。【MEASURED】
3. **`magi-2` 传 `generateAudio:false` 必失败**（enum 只有 true）；`kling-4.5-preview` 与 `wan-2.7` 根本没有 `generateAudio` 字段；`kling-4.5-preview` 的参考图必须带 `role` 且只接受 `first_frame`/`last_frame`，输入仅 jpeg/png（无 webp），无音频。【MEASURED】
4. **Seedance 带 `first_frame` 时 `ratio` 必须省略或 `adaptive`**；本库的 21:9 镜头用 `role:"reference"` 保持 21:9；若改为 `first_frame`，请同时把 `aspectRatio` 改为 `adaptive`。【MEASURED：schema description；SOURCE：`docs/USAGE.md:338-390`】
5. **参考图路径限制**：`opdomp_video`/`opdomp_image` 的本地参考图必须位于 workspace 内并真实存在；本次只读 recon 未创建资产，因此 dryRun 的 `refs` 全为 `[]`；正式生成前需先产出 image 资产再传路径（或 `opdomp_upload` 换 `ma_*` ID）。【MEASURED：dryRun body `uploads:[]`；SOURCE：`docs/USAGE.md:252-280`】
6. **`refs` 角色差异**：`doubao-seedance-2-5-260628` 只有 `first_frame`/`reference`；`wan3.0-video-prime`、`happywan-prime`、`magi-2` 有 `last_frame`；`kling-4.5-preview` 的 role 必填。【MEASURED】
7. **文本泄漏风险**：即使 prompt 写 “No text”，模型仍可能在按钮/招牌上生成字符（INFERENCE，未做付费实测）；因此：① 按钮写 “plain geometric controls with no letters or symbols”；② 生成后做 OCR/目检；③ 排版由后期确定性合成（`media compose cover` 等）。**绝不在 prompt 中写 title/typography 等词**。
8. **品牌规避**：所有 prompt 已避免 Sony/PlayStation/DualSense 字样；negativePrompt 与正文包含 “no brand logos / no letters on buttons”。手柄造型为原创整体式设计，仅保留对称握把、中央触摸板灯带、自适应扳机气质。【INFERENCE / 设定要求】
9. **未知项**：
   - 各 image/video 模型未公布 `prompt` 最大长度（实盘 schema 无 maxLength；视频 prompt 长度上限未知）。当前 prompt 约 150–230 英文词，均通过 dryRun 校验，但付费端是否截断未实测。【UNKNOWN，本轮只读】
   - 未做付费生成，因此无法评估真实画面质量、OCR 文本残留率、角色一致性、音轨质量与 `tier_limit_exceeded` 可用性；本报告只证明参数/提示词在工具与目录层合法。【UNKNOWN】
   - `opdomp_image` / `opdomp_video` 的 `n>1` 多变体、edit 模式参考图、`mask`/`markup` 未在本次 dryRun 覆盖。【UNKNOWN】
   - 未验证 `docs/CATALOG.md` 与 `catalog/generation.json` 是否已同步本轮 live 目录（仓库只读未改）。【UNKNOWN】

---

## 8. 本次实际执行的只读/免费调用清单（MEASURED）

| 类别 | 调用 | 结果 |
|---|---|---|
| 目录 | `opdomp_models {kind:"image"}`，`{kind:"video"}`，逐模型 schema 查询（10 image + 9 video） | 全部成功返回；live 目录见 §1 |
| 图像 dryRun | `opdomp_image` ×3：POSTER-01（flare 16:9 4K high）、MONO-01（seedream-5.0-flash 3:4 2K + negativePrompt/seed）、MONO-02（nano-banana-3 4:3 2K high） | 均 `dryRun:true`，body 见 §6.1/6.2/6.5 |
| 图像拒绝测试 | `opdomp_image` flare + `negativePrompt` | `AMR invalid_arguments: model does not publish negative_prompt` |
| 视频 dryRun | `opdomp_video` ×3：SHOT-01（seedance 2.5 21:9 8s 1080p audio）、SHOT-04（wan3.0-video-prime 9:16 8s 1080p no audio）、SHOT-03（magi-2 16:9 5s 1080p audio） | 均 `dryRun:true`，body 见 §6.3/6.4/6.6 |
| 文件系统检查 | `cd /home/vgpnk/Projects/ytchan && ls out/dawn`（仅 `_recon`）；`git status --porcelain`（空） | dryRun 未写入仓库/工作区；报告之外未写其它文件 |

*（所有工具调用为 omp 会话内 `opdomp_*` 原生工具，非 bash CLI；bash 仅用于读文档、列目录与检查工作区。）*
