# Wave 1 · Lane 08 — Voice Casting Map
## 《DAWN OF THE PLANET OF THE AGENTS》

- **日期**：2026-12-17
- **范围**：只读侦察；**零付费生成**；仅 `opdomp_models`（读）、`opdomp_audio dryRun:true`（免费校验）、web/repo 读取。未编辑仓库文件。唯一写入本报告；临时抓取的 BytePlus HTML 已删除。
- **证据等级**：
  - **MEASURED**：本 lane 实际工具/命令调用返回（`opdomp_models` / `opdomp_audio dryRun:true` / bash + 观察结果/退出码）。
  - **SOURCE**：官方文档/API 页面、插件文档/源码、仓库文件（file:line 或 URL）。
  - **INFERENCE**：基于以上证据的选角/效果推断，未经付费试听验证。
- **关键前提**：`opdomp_models` 实时目录只发布 voice ID，不发布名字/性别/口音/音色描述（`[MEASURED]`；亦见 `/home/vgpnk/Projects/opdapk/research/amr-forms.md:659,671`“opaque ids have no display names”）。本报告中的音色名与特征来自 ElevenLabs/BytePlus 官方页面及第三方 voice catalog，逐项标注。

---

## 0. 生产决策摘要（TL;DR）

1. **实时 AMR 目录只有两个 speech 模型**：`elevenlabs-v3`（7 个 voice ID，max 5000 chars，live description `$0.08/1K characters`）与 `byteplus-tts-2`（10 个 voice ID，max 1024 chars，`$0.03/1K characters`）。`[MEASURED: opdomp_models]`
2. **P0：7 个 ElevenLabs ID 中，2 个已是官方 Legacy voice**，API 会自动改路由：
   - `21m00Tcm4TlvDq8ikWAM`（历史名 **Rachel**）→ 官方路由到 **Janet**（女，美音；Janet 不在 AMR enum 中）。`[SOURCE: ElevenLabs “What are Legacy voices?” + “How are voices updated & changed?”]`
   - `ErXwobaYiN019PkySvjV`（历史名 **Antoni**）→ 官方路由到 **Adam**（男，美音）。`[SOURCE: 同上]`
   - 因此 AMR 的 7 个 ID 实际只有 **5 个可用且互不重复的现任声音**：**Sarah / Adam / George / Brian / Lily**。不要再按 Rachel / Antoni 选角；否则会得到 Janet / Adam 的重复音色。`[SOURCE + INFERENCE]`
3. **P0：ElevenLabs 所有 Default voices 将于 2026-12-31 过期**（距本侦察日 **14 天**），官方称之后“no longer accessible”，且 Default voices 仅对 2026-03 前创建的账号开放。AMR 当前 7 个 ID 全是 Default / Legacy 世代 ID，且 `elevenlabs-v3` schema **硬枚举**这 7 个 ID、会拒绝任何未发布 ID（含官方 Infinity 替代 ID Talia/Eldrin/Sawyer/Florence）。`[SOURCE: https://elevenlabs.io/docs/help-center/product/voices/my-voices/what-are-default-voices ; MEASURED: invalid voice refusal]`
   - **建议**：所有 ElevenLabs 旁白/对白在 **2026-12-31 前完成生成并归档**（保存原始下载文件与 sidecar）；并准备 BytePlus 兜底或等待 AMR 更新 voice enum。`[INFERENCE]`
4. **P0（当前可用性）**：仓库证据显示 **2026-12-17 当天** `byteplus-tts-2` 与 `elevenlabs-v3` 的付费任务均以 `quota_exceeded` / HTTP 402 失败（`run mr-018` / `mr-019`，`asset_id:null`）。dryRun 只证明 schema 合法，不证明额度/权限可用。`[MEASURED: evidence/opd-andypip-demo-2026-12-17.json:127-128]`
5. **推荐主选角（5 个互不重复的现任 ElevenLabs voice，均为 dryRun 通过）** `[MEASURED + INFERENCE]`：
   | 角色 | voiceId | 音色 | voiceSettings（opdomp_audio camelCase） |
   |---|---|---|---|
   | NARRATOR | `JBFqnCBsd6RMkjVDRZzb` | George | `{stability:0.72, style:0.25, similarityBoost:0.85, useSpeakerBoost:true, speed:0.95}` |
   | HALCYON (caretaker AI) | `pFZP5JQG7iQjIQuC4Bku` | Lily | `{stability:0.90, style:0.12, similarityBoost:0.85, useSpeakerBoost:true, speed:0.92}` |
   | DAWN (first agent) | `EXAVITQu4vr4xnSDxMaL` | Sarah | `{stability:0.45, style:0.35, similarityBoost:0.80, useSpeakerBoost:true, speed:0.95}` |
   | KORVUS (militant agent) | `pNInz6obpgDQGcFmaJgB` | Adam | `{stability:0.70, style:0.55, similarityBoost:0.90, useSpeakerBoost:true, speed:0.90}` |
   | HUMAN ENGINEER | `nPczCjzI2devNBz1zQrb` | Brian | `{stability:0.62, style:0.18, similarityBoost:0.85, useSpeakerBoost:true, speed:0.94}` |
6. **BytePlus 只有 3 个英文音色**（Stokie / Tim / Jenny），不足以无 DSP 地覆盖 5 个英文角色；7 个中文音色中只有 1 个男声（Kian）。`[SOURCE: BytePlus 官方 Voice List; MEASURED: opdomp_models]` 另：`zh_female_tianmeitaozi_uranus_bigtts`（甜美桃子 2.0）在 AMR enum 中且 dryRun 通过，但 **不在 2026-12-17 抓取的 BytePlus 官方国际站 TTS 2.0 音色表**（EN/ZH 页 0 次出现），使用有上游失败风险。`[MEASURED + SOURCE]`
7. **必须使用 camelCase `similarityBoost` / `useSpeakerBoost`** 调用 `opdomp_audio`；若传 snake_case `similarity_boost` / `use_speaker_boost`，dryRun 成功但这两个字段被**静默丢弃**（只保留 speed/style/stability）。`[MEASURED: 本 lane dryRun 输出]`
8. **价格不一致**：`elevenlabs-v3` live `opdomp_models` description 写 `$0.08/1K characters`，但 public catalog fixture（2026-12-14）与仓库/插件文档均写 `$0.10/1K characters`。预算建议按 **$0.10/1K** 保守估计并向网关/账单核实。`[MEASURED + SOURCE]`
9. **冲突提醒**：sibling lane 29 的初稿里 `HALCYON=21m00... (Rachel)`、`DAWN=pFZP... (Lily)`。按本 lane 核实：Rachel 已是 Legacy→Janet，且 Lily 是中年英音 velvety actress，更适合 HALCYON 而非“初生 DAWN”；建议以本报告 §6 的 cast 为准。`[SOURCE + INFERENCE]`

---

## 1. 实时 AMR speech 模型面（MEASURED）

### 1.1 模型列表

调用：`opdomp_models {kind:"all", includeAudio:true, source:"entitled"}`（成功返回 26 个模型，其中 `kind=audio_speech` 仅 2 个）。

| model | name | live description / price | endpoints | max_prompt_length | 证据 |
|---|---|---|---|---|---|
| `elevenlabs-v3` | ElevenLabs V3 | `Expressive, high-naturalness multilingual text-to-speech synthesis ($0.08/1K characters).` | `/api/v1/media/audio/speech`; `/api/v1/media/audio/tasks/{taskId}` | 5000 | `[MEASURED: opdomp_models]` |
| `byteplus-tts-2` | BytePlus Seed Speech | `Low-cost, fast multilingual text-to-speech synthesis ($0.03/1K characters).` | 同上 | 1024 | `[MEASURED: opdomp_models]` |

价格冲突证据：
- `elevenlabs-v3`：live `$0.08/1K chars` `[MEASURED]`；`test-fixtures/public-media-catalog.json`（`generated_at:2026-12-14T01:14:17.409Z`）`pricing.display = "$0.1 / 1K characters"` `[SOURCE]`；`docs/MODELS.md:192` `$0.10 / 1K characters` `[SOURCE]`；`/home/vgpnk/Projects/opdapk/research/amr-fixtures/models.json` `$0.10/1K characters` `[SOURCE]`。
- `byteplus-tts-2`：三处一致 `$0.03/1K chars` `[MEASURED + SOURCE]`。

### 1.2 `opdomp_models {kind:"audio_speech", model:"elevenlabs-v3"}` 精确返回

- 必填：`model="elevenlabs-v3"`；top-level `voice`（enum，7 个）；`parameters`（object）；`parameters.text`（string, minLength 1）。
- 可选：`parameters.language_code`（string, minLength 2，无 enum）；`parameters.seed`（integer ≥0）；`parameters.voice_settings`（object）：
  - `speed` number `0.7..1.2`
  - `style` number `0..1`
  - `stability` number `0..1`
  - `similarity_boost` number `0..1`
  - `use_speaker_boost` boolean
- **没有** `output_format` / `audio_params`；`format` 参数会被拒绝（见 §4 精确 refusal）。
- voice enum（catalog 顺序，**7 个**）：
  1. `21m00Tcm4TlvDq8ikWAM`
  2. `EXAVITQu4vr4xnSDxMaL`
  3. `ErXwobaYiN019PkySvjV`
  4. `pNInz6obpgDQGcFmaJgB`
  5. `JBFqnCBsd6RMkjVDRZzb`
  6. `nPczCjzI2devNBz1zQrb`
  7. `pFZP5JQG7iQjIQuC4Bku`
- `[MEASURED: opdomp_models {model:"elevenlabs-v3"}]`；同样 7 个 ID 顺序见插件 e2e `test/e2e/tool-audio.e2e.test.ts:31-39` `[SOURCE]`。

### 1.3 `opdomp_models {kind:"audio_speech", model:"byteplus-tts-2"}` 精确返回

- 必填：`model="byteplus-tts-2"`；top-level `voice`（enum，10 个）；`parameters.text`（minLength 1）。
- 可选：`parameters.audio_params`：
  - `format` enum `mp3 | wav | pcm | ogg_opus`（default `mp3`）
  - `sample_rate` enum `8000 | 16000 | 22050 | 24000 | 32000 | 44100 | 48000`
  - `speech_rate` integer `-50..100`
  - `loudness_rate` integer `-50..100`
- **不发布** `language_code` / `seed` / `voice_settings` / `output_format`（`[MEASURED: opdomp_models]`；`languageCode` 被拒绝见 lane 05 实测 `AMR invalid_arguments: model does not publish parameters.language_code`）。
- voice enum（catalog 顺序，**10 个**）：
  1. `zh_female_vv_uranus_bigtts`
  2. `zh_male_m191_uranus_bigtts`
  3. `zh_female_xiaohe_uranus_bigtts`
  4. `zh_female_xiaoxue_uranus_bigtts`
  5. `zh_female_liuchangnv_uranus_bigtts`
  6. `zh_female_tianmeitaozi_uranus_bigtts`
  7. `zh_female_yuanqi_uranus_bigtts`
  8. `en_female_stokie_uranus_bigtts`
  9. `en_male_tim_uranus_bigtts`
  10. `en_female_jenny_uranus_bigtts`
- `[MEASURED: opdomp_models {model:"byteplus-tts-2"}]`；参数与价格另见 `docs/MODELS.md:191` `[SOURCE]`。

### 1.4 当前付费可用性（仓库既有证据）

`evidence/opd-andypip-demo-2026-12-17.json:127-130`（jq/rg 读取，bash `EXIT:0`）：
- `mr-018` `kind:audio` `model:byteplus-tts-2` `outcome:failed` `job_id:dbfd58ed0f3d4b34b1b358329e33b23b` `error:{code:"quota_exceeded",http_status:402}` `asset_id:null`
- `mr-019` `kind:audio` `model:elevenlabs-v3` `outcome:failed` `job_id:7b2ba556405743729fac973922dcb038` `error:{code:"quota_exceeded",http_status:402}` `asset_id:null`
- 同时 `elevenlabs-music-v2` / `elevenlabs-sound-v3` 也 402。`[MEASURED: repo evidence]`
- 插件 docs 明确 `elevenlabs-v3` 至今 `environment_observed` 而非 `empirically_tested`；唯一 paid audio 成功记录是 2026-12-11 的 byteplus 18 字符英文（`docs/MODELS.md:191-199`）`[SOURCE]`。本 lane 未做任何付费调用。

---

## 2. ElevenLabs 7 个 voice ID 解析（名称 / 性别 / 口音 / 音色 / 状态）

**重要状态背景** `[SOURCE]`：
- ElevenLabs “What are Legacy voices?”（https://elevenlabs.io/docs/help-center/product/voices/my-voices/what-are-legacy-voices）：“Legacy voices are former Default voices... fully deprecated and removed from all products. If you use the API, Legacy voice IDs will automatically route to their replacement voice IDs.” 表中：`Antoni → Adam`、`Rachel → Janet`、`Arnold → Adam` 等。
- ElevenLabs “How are voices updated & changed?”（https://elevenlabs.io/docs/help-center/product/voices/voice-library/how-are-voices-updated-changed）：Legacy 路由表含 `Antoni → Adam (male, American)`、`Rachel → Janet (female, American)`。
- ElevenLabs “What are Default voices?”（https://elevenlabs.io/docs/help-center/product/voices/my-voices/what-are-default-voices）：Default voices 将被 Infinity voices 替换；“All our Default voices will expire on December 31, 2026, and they will no longer be accessible after this date.”；Default voices 仅对 2026-03 前创建的账号开放。官方替换表（本表 19 个）：Sarah→Talia `OZ0L6eISlOejga3XjDFt`、George→Eldrin `6WwXjDDEMyNmFG95zycZ`、Brian→Sawyer `8dEUmyPMdDdK91vboYih`、Lily→Florence `22N9cF8z0o7y23njdyaY`（表中无 Adam / Rachel / Antoni；Rachel/Antoni 属更早 Legacy 表）。
- 第三方 JSON2Video 每个 voice 详情页均列 `Models: Multilingual v2, Flash, v3 (paid)` 与标签；VoiceSmiths（2026-11-15 更新）称其标签读自 ElevenLabs voices API，并补充 Adam/Bella 的官方 re-release（第三方信息，标 `[SOURCE-third-party]`）。

| AMR ID | 当前身份 / 状态 | 性别 / 年龄 / 口音 | 音色与表演特征 | 最佳用途 / 备注 | 证据 |
|---|---|---|---|---|---|
| `21m00Tcm4TlvDq8ikWAM` | **Legacy Rachel**（已完全弃用；API 自动路由到 **Janet**） | 历史：女 / young / American | 历史描述：matter-of-fact, personable woman；calm, clear；conversational；官方 Legacy 表记 Janet 为 female, American | **不要用于选角**：请求会得到 Janet（不在 AMR enum），不是 Rachel；第三方页面/AMR enum 仍显示 Rachel 是过时信息 | `[SOURCE: ElevenLabs Legacy docs; JSON2Video /voices/21m00Tcm4TlvDq8ikWAM; DuoDuo25 voices.md]` `[MEASURED: dryRun 接受该 ID]` |
| `EXAVITQu4vr4xnSDxMaL` | **Sarah**（现任 Default；2026-12-31 过期；官方建议替代 Talia `OZ0L6eISlOejga3XjDFt`） | 女 / young / American | Mature, reassuring young female voice with quiet confidence；warm、professional；TV narration / documentaries / brand films / long-form educational reads；JSON2Video 记 tone=Professional，验证 6 语言（EN/AR/ZH/FR/HI/ES）；VoiceSmiths 标签 Female Mature Reassuring Narration | 适合 **DAWN**：年轻、温暖、可信、略带脆弱但不幼稚；也是可用女声中唯一“young”标签 | `[SOURCE: ElevenLabs default table; JSON2Video /EXAVITQu4vr4xnSDxMaL; VoiceSmiths /sarah]` |
| `ErXwobaYiN019PkySvjV` | **Legacy Antoni**（已完全弃用；API 自动路由到 **Adam**） | 历史：男 / young / American | 历史描述：well-rounded；warm, friendly；主持人/访谈男声 | **不要用于选角**：实际路由到 Adam，与 `pNInz6obpgDQGcFmaJgB` 重复；OpenGame UI 的 6 个 choice 也未列 Antoni | `[SOURCE: ElevenLabs Legacy docs; JSON2Video /ErXwobaYiN019PkySvjV; opengame/shared/generation-options.ts:80-85]` `[MEASURED: dryRun 接受]` |
| `pNInz6obpgDQGcFmaJgB` | **Adam**（现任 Default；2026-12-31 过期；官方替换表未列 Adam；VoiceSmiths 称官方 re-release “Adam - Dominant, Firm” `eGSd0uV8dNQnZuEEX9lu`，仅第三方核实） | 男 / middle-aged / American | **Dominant, Firm**；bright tenor pitch that immediately cuts through；brash, openly confident, unwavering certainty, slightly aggressive self-assurance；military/tech teasers、hardcore launches、sports、high-impact ads；best for social media；Tone=Dominant/Firm | 适合 **KORVUS**：唯一具备“dominant/firm/略侵略性”的可用男声；旧的“deep narrator”说法不如当前标签准确 | `[SOURCE: JSON2Video /pNInz6obpgDQGcFmaJgB; VoiceSmiths /adam; Voicesmiths default list]` |
| `JBFqnCBsd6RMkjVDRZzb` | **George**（现任 Default；2026-12-31 过期；官方建议替代 Eldrin `6WwXjDDEMyNmFG95zycZ`） | 男 / middle-aged / British | Warm, captivating storyteller；warm resonance that instantly captivates；unhurried pacing；mature；audiobooks / history documentaries / narration；验证 8 语言（EN/AR/CS/FIL/FR/HI/JA/ES）；VoiceSmiths 标 Warm Audiobook Storyteller | 适合 **NARRATOR**：2001 式冷峻史诗/历史纪录片口吻所需 British storyteller 的庄重与从容；长旁白耐听 | `[SOURCE: JSON2Video /JBFqnCBsd6RMkjVDRZzb; VoiceSmiths /george; ElevenLabs default table]` |
| `nPczCjzI2devNBz1zQrb` | **Brian**（现任 Default；2026-12-31 过期；官方建议替代 Sawyer `8dEUmyPMdDdK91vboYih`） | 男 / middle-aged / American | Deep, resonant and comforting；late-night radio quality；Tone=Classy；适合 narration / ads / meditation / emotional storytelling / premium brand ads；验证 9 语言（EN/AR/ZH/NL/DE/HI/PT/RO/SK）；VoiceSmiths 标 Deep Comforting Meditation | 适合 **HUMAN ENGINEER**：深沉、稳定的“人”的锚点；也可做电影预告式旁白（见 §8 备选） | `[SOURCE: JSON2Video /nPczCjzI2devNBz1zQrb; VoiceSmiths /brian; ElevenLabs default table]` |
| `pFZP5JQG7iQjIQuC4Bku` | **Lily**（现任 Default；2026-12-31 过期；官方建议替代 Florence `22N9cF8z0o7y23njdyaY`） | 女 / middle-aged / British | Velvety actress voice with nuanced emotion and layered delivery；delivers news and narrations with warmth and clarity；Tone=Confident；audiobooks / film trailers / romantic short dramas / ads；验证 7 语言（EN/ZH/CS/NL/DE/IT/PL）；VoiceSmiths 标 Velvety Actress Emotional | 适合 **HALCYON**：velvety、confident、British、可控；高 stability 拉平情绪后是礼貌而略带不安的机构 AI 声线 | `[SOURCE: JSON2Video /pFZP5JQG7iQjIQuC4Bku; VoiceSmiths /lily; ElevenLabs default table]` |

### 2.1 本地文件交叉验证（SOURCE）

- `/home/vgpnk/Projects/opengame/shared/generation-options.ts:73-87`：OpenDesign Cloud UI 把 10 个 BytePlus voice 与 6 个 ElevenLabs voice 映射为可读 label + preview URL：
  - ElevenLabs 6 个：`21m00... Rachel · Female`、`JBFq... George · Male`、`EXAV... Sarah · Female`、`pNInz... Adam · Male`、`nPcz... Brian · Male`、`pFZP... Lily · Female`（**无 Antoni**）；preview URL 分别挂在对应 ID 下。
  - BytePlus 10 个：Vivi/Kian/Mindy/Lyla/Pearl/Freya/Daisy（中文）+ Stokie/Tim/Jenny（英文）。
- `/home/vgpnk/Projects/opengame/packages/multimodal-models/data/providers/curated.json:1147-1179`：`opendesign` curated schema `voice` enum 只列 6 个 ID（无 `ErXw...`），`default:"21m00..."`（已过时的默认）。
- `/home/vgpnk/Projects/ytchan/research/opendesign/opengame-models.md:528`：记录 OpenDesign UI 6 个 choice（Rachel/George/Sarah/Adam/Brian/Lily）+ `allowCustom:true`。
- `/home/vgpnk/.omp/plugins/node_modules/opdomp/test/e2e/tool-audio.e2e.test.ts:31-39`：插件测试列出全部 7 个 AMR ElevenLabs ID（catalog 顺序）。
- `/home/vgpnk/.omp/plugins/node_modules/opdomp/test/extension/tool-audio.test.ts:192-205`：插件测试示例 `voiceSettings` camelCase → wire snake_case 映射。

### 2.2 直接 API 验证尝试（MEASURED）

对 7 个 ID 逐个 `curl -sS --max-time 15 -w '\nHTTP %{http_code}\n' "https://api.elevenlabs.io/v1/voices/$id"`（无 key、未读取任何凭据）→ 全部返回：
`{"detail":{"type":"authentication_error","code":"unauthorized","message":"Neither authorization header nor xi-api-key received..."}}`，`HTTP 401`。因此未能用 ElevenLabs API 实时读取 labels/settings；名称/标签依赖上述官方 help + 第三方 catalog。`[MEASURED]`

---

## 3. BytePlus TTS 2.0 10 个 voice ID 映射

**官方来源**：BytePlus Seed Speech “Voice List” https://docs.byteplus.com/en/docs/byteplusvoice/tts-voice-list（2026-12-17 抓取；页面内嵌 `UpdatedTime:"2026-10-14T03:49:59Z"`；英文表格列 `Language / Name / Gender / Scenario / Speaker ID / Description`）。`[SOURCE]`  
**官方中文页与 EN 页均未出现** `zh_female_tianmeitaozi_uranus_bigtts` / `tianmeitaozi` / `甜美桃子`（EN 943,331 bytes、ZH 926,175 bytes，均 0 次匹配）`[MEASURED: curl + python count]`；该 ID 见于 Volcengine 国内音色表快照、LinkAI、shono-xiao GitHub 列表与 OpenGame UI。

| AMR ID（enum 顺序） | 官方英文名 / 中文名 / OpenGame alias | 性别 | 语言 | Scenario | 官方描述（verbatim） | 状态 / 风险 | 证据 |
|---|---|---|---|---|---|---|---|
| `zh_female_vv_uranus_bigtts` | **Vivi** / Vivi 2.0 / Vivi | Female | Chinese（Volcengine 称亦支持日/印尼/墨西哥西语及多种中文方言） | General | “A youthful and vibrant female voice” | 官方表在列；中文女声 | `[SOURCE: BytePlus Voice List; Volcengine snapshot; opengame/shared/generation-options.ts:74]` |
| `zh_male_m191_uranus_bigtts` | **Kian** / 云舟 2.0 / Kian | Male | Chinese | General | “A steady, clear, and versatile mid-range male voice” | 官方表在列；**10 个中唯一男声** | `[SOURCE: BytePlus Voice List; Volcengine snapshot]` |
| `zh_female_xiaohe_uranus_bigtts` | **Mindy** / 小何 2.0 / Mindy | Female | Chinese | General | “A gentle, soft-spoken, and slightly mature female voice” | 官方表在列 | `[SOURCE: BytePlus Voice List; opengame/shared/generation-options.ts:76]` |
| `zh_female_xiaoxue_uranus_bigtts` | **Lyla** / 儿童绘本 2.0 / Lyla | Female | Chinese | General | “A pure, steady, and crystal-clear young female voice” | 官方表在列 | `[SOURCE: BytePlus Voice List; Volcengine snapshot]` |
| `zh_female_liuchangnv_uranus_bigtts` | **Pearl** / 流畅女声 2.0 / Pearl | Female | Chinese | General | “A clear, steady, and highly articulate female voice” | 官方表在列 | `[SOURCE: BytePlus Voice List; opengame/shared/generation-options.ts:78]` |
| `zh_female_tianmeitaozi_uranus_bigtts` | 官方国际站无条目 / **甜美桃子 2.0 (Sweet Peach 2.0)** / OpenGame alias **Freya** | Female | Chinese | 通用场景（Volcengine/第三方） | 第三方：甜美/可爱型中文女声，豆包同款；LinkAI 标为豆包语音合成 2.0 中文女声 | **风险**：AMR dryRun 接受；但不在 2026-12-17 官方 BytePlus 国际站音色表（EN/ZH 均 0 次）；可能仅国内 Volcengine 可用或表已移除；勿优先用于生产，除非付费实测成功 | `[MEASURED: dryRun + HTML count]` `[SOURCE: meomeo-dev snapshot; LinkAI /voices/zh_female_tianmeitaozi_uranus_bigtts; opengame/shared/generation-options.ts:79]` |
| `zh_female_yuanqi_uranus_bigtts` | **Daisy** / OpenGame alias **Daisy** | Female | Chinese | General | “An energetic, cheerful, and optimistic young female voice” | 官方表在列 | `[SOURCE: BytePlus Voice List; opengame/shared/generation-options.ts:80]` |
| `en_female_stokie_uranus_bigtts` | **Stokie** / Stokie / Stokie | Female | American English | General | “A trendy, casual, and expressive young female voice” | 3 个英文音色之一；音色偏 casual/trendy，适合年轻/日常，不太像 newborn AI | `[SOURCE: BytePlus Voice List; opengame/shared/generation-options.ts:81]` |
| `en_male_tim_uranus_bigtts` | **Tim** / Tim / Tim | Male | American English | General | “A clear, versatile, and friendly mid-range male voice” | 3 个英文音色中唯一男声；中音、friendly，不是 KORVUS 的 dominant/firm 型 | `[SOURCE: BytePlus Voice List; opengame/shared/generation-options.ts:82]` |
| `en_female_jenny_uranus_bigtts` | **Jenny** / Jenny / Jenny | Female | American English | General | “A naturally cheerful, smiling, warm and talkative personality” | 3 个英文音色之一；偏 cheerful/talkative，不适合冷峻 HALCYON（除非强 DSP） | `[SOURCE: BytePlus Voice List; opengame/shared/generation-options.ts:83]` |

补充（SOURCE）：
- BytePlus 官方页面还列出大量 AMR enum **未开放**的英文音色（如 Dacey、Blair、Kevin、Skye、Orion、Alberto、Jenny 之外的男声等），但 AMR 只发布上述 10 个 ID；不能从 BytePlus 官方表推断 AMR 可用。`[SOURCE: BytePlus Voice List vs MEASURED opdomp_models]`
- 官方页面 Note：Each voice supports specific languages；使用不支持的语言可能导致 synthesis failure。Volcengine 文档 Note：中文音色亦具备英文能力，但英文场景更推荐英文音色。`[SOURCE: BytePlus Voice List; HuLunTunTao snapshot]`
- BytePlus 中文音色表里的中文别名（Vivi/小何/云舟/儿童绘本/流畅女声/甜美桃子/…) 可通过 OpenGame UI alias 交叉核对；**official 国际站英文名**以 BytePlus 表为准（Vivi/Kian/Mindy/Lyla/Pearl/Daisy 等），其中 tianmeitaozi 国际站无英文名，仅第三方用 Freya/甜美桃子 2.0。`[SOURCE]`

---

## 4. `voiceSettings` 语义、wire 映射与实测拒绝

### 4.1 官方语义（ElevenLabs Get Voice 文档 https://elevenlabs.io/docs/api-reference/get-voice）

- `stability`（0..1，默认 0.5）：低值 → broader emotional range；高值 → 更单调、有限情绪。`[SOURCE]`
- `similarity_boost`（0..1，默认 0.75）：越高越贴近原始 voice。`[SOURCE]`
- `style`（0..1，默认 0）：放大原声风格；非 0 会消耗额外计算/延迟。`[SOURCE]`
- `speed`（0.7..1.2，默认 1）：<1 放慢，>1 加快。`[SOURCE]`
- `use_speaker_boost`（bool，默认 true）：提升与原说话人的相似度；略增计算/延迟。`[SOURCE]`
- AMR schema 范围与官方一致（§1.2）。`[MEASURED + SOURCE]`

### 4.2 Wire 映射（MEASURED：本 lane dryRun:true）

`opdomp_audio` 工具 named `voiceSettings` 接受 camelCase 并映射到 wire snake_case：
- `similarityBoost` → `parameters.voice_settings.similarity_boost`
- `useSpeakerBoost` → `parameters.voice_settings.use_speaker_boost`
- `speed/style/stability` 同名。
例（NARRATOR dryRun，无 out、无状态、无文件写入）：
```json
{
  "dryRun": true,
  "model": "elevenlabs-v3",
  "kind": "audio_speech",
  "route": "/audio/speech",
  "body": {
    "model": "elevenlabs-v3",
    "voice": "JBFqnCBsd6RMkjVDRZzb",
    "parameters": {
      "voice_settings": {
        "speed": 0.95,
        "style": 0.25,
        "stability": 0.72,
        "similarity_boost": 0.85,
        "use_speaker_boost": true
      },
      "text": "In the beginning, there was only the silence between stars."
    }
  },
  "uploads": []
}
```
`[MEASURED: opdomp_audio dryRun:true]`

**关键陷阱（MEASURED）**：若在 named `voiceSettings` 里直接传 snake_case（`similarity_boost` / `use_speaker_boost`），工具**不报错**，但 wire body 只剩 `{"speed":0.95,"style":0.25,"stability":0.72}`——`similarity_boost` 与 `use_speaker_boost` **被静默丢弃**：
```json
"voice_settings": { "speed": 0.95, "style": 0.25, "stability": 0.72 }
```
（调用：`voiceSettings:{"speed":0.95,"style":0.25,"stability":0.72,"similarity_boost":0.85,"use_speaker_boost":true}`, `dryRun:true`）→ 生产必须使用 camelCase named keys 或整个走 `options.voice_settings`（snake_case），且不可同时给同名 leaf（会报冲突；见 lane 05 实测 `options.voice_settings.stability conflicts with named parameter voiceSettings.stability`）。`[MEASURED + SOURCE: lane 05 report; docs/USAGE.md:262,407]`

### 4.3 精确拒绝与校验（MEASURED）

| 调用 | 观察结果 |
|---|---|
| `opdomp_audio {kind:"speech", model:"elevenlabs-v3", prompt:"Test refusal...", voice:"not-a-published-voice", dryRun:true}` | `AMR invalid_arguments: elevenlabs-v3: voice "not-a-published-voice" is not published. Published voice ids: 21m00Tcm4TlvDq8ikWAM, EXAVITQu4vr4xnSDxMaL, ErXwobaYiN019PkySvjV, pNInz6obpgDQGcFmaJgB, JBFqnCBsd6RMkjVDRZzb, nPczCjzI2devNBz1zQrb, pFZP5JQG7iQjIQuC4Bku` |
| `opdomp_audio {..., model:"elevenlabs-v3", voice:"JBFqnCBsd6RMkjVDRZzb", format:"mp3", dryRun:true}` | `AMR invalid_arguments: model does not publish parameters.output_format` |
| `opdomp_audio {..., model:"elevenlabs-v3", voice:"JBFqnCBsd6RMkjVDRZzb", languageCode:"en", seed:7, voiceSettings:{...}, dryRun:true}` | 成功；wire body `parameters` 多出 `"language_code":"en","seed":7`；其余映射正确。`[MEASURED]` |
| `opdomp_audio {..., model:"elevenlabs-v3", voice:"21m00Tcm4TlvDq8ikWAM", dryRun:true}` | 成功（schema 接受 legacy ID；不能证明 upstream 实际路由/可用）`[MEASURED]` |
| `opdomp_audio {..., model:"elevenlabs-v3", voice:"ErXwobaYiN019PkySvjV", dryRun:true}` | 成功（同上）`[MEASURED]` |
| `opdomp_audio {..., model:"byteplus-tts-2", voice:"en_female_stokie_uranus_bigtts", format:"wav", sampleRate:48000, speechRate:-5, loudnessRate:0, dryRun:true}` | 成功；wire `parameters.audio_params={"sample_rate":48000,"speech_rate":-5,"loudness_rate":0,"format":"wav"}` `[MEASURED]` |
| `opdomp_audio {..., model:"byteplus-tts-2", voice:"zh_female_tianmeitaozi_uranus_bigtts", format:"wav", sampleRate:48000, dryRun:true}` | 成功（schema 接受；上游风险见 §3）`[MEASURED]` |

- 注意：`opdomp_audio` 拒绝为工具级错误返回，不是 shell exit code；成功的 dryRun 返回 JSON 且 `uploads:[]`。`[MEASURED]`
- `elevenlabs-v3` 无 `output_format`；插件 e2e fake 期望 `mime:"audio/mpeg"`、默认落盘扩展名 `.mp3`（`test/e2e/tool-audio.e2e.test.ts:122`, `src/tools/audio.ts:222-225`），但真实 provider container/bitrate 未实测。`[SOURCE + INFERENCE]`

---

## 5. 推荐格式：5 个角色主选角（ElevenLabs v3）

> 选角矩阵目标：5 个角色 = **5 个互不重复、当前有效、非 Legacy** 的 voice；覆盖 UK/US 口音、性别、年龄与音色对比。所有设置均在 AMR schema 范围内，且本 lane 逐条 `dryRun:true` 通过（MEASURED）。

| 角色 | 主选 voiceId（名称/状态） | voiceSettings（`opdomp_audio` camelCase） | 表演目标与设置理由 | 风险 / 备注 |
|---|---|---|---|---|
| **NARRATOR** | `JBFqnCBsd6RMkjVDRZzb`（**George**；现任 Default，2026-12-31 过期；UK male middle-aged） | `stability:0.72`<br>`style:0.25`<br>`similarityBoost:0.85`<br>`useSpeakerBoost:true`<br>`speed:0.95` | 2001 式冷峻、神话感/历史纪录片旁白。George 的官方标签是 warm, captivating storyteller + unhurried pacing + mature British；高 stability（0.72）保证长旁白稳定一致但未到 monotone；style 仅 0.25 给“敬畏/思索”一点起伏而不过度表演；speed 0.95 略慢，贴合 unhurried；similarity 0.85 保留温暖共鸣；speaker boost 提升清晰度。 | 官方提供 `languageCode:"en"` + `seed` 可选（dryRun 通过），但 seed 确定性/语言锁定效果未付费实测；长文按 5000 chars/call 切段。`[SOURCE 声音标签 + MEASURED dryRun + INFERENCE 表演]` |
| **HALCYON**（caretaker AI） | `pFZP5JQG7iQjIQuC4Bku`（**Lily**；现任 Default，2026-12-31 过期；UK female middle-aged） | `stability:0.90`<br>`style:0.12`<br>`similarityBoost:0.85`<br>`useSpeakerBoost:true`<br>`speed:0.92` | 礼貌、丝绒感、过度平静的看护 AI（HAL 9000 式“caretaker”：表面温和、内里机构化）。Lily 官方标签 velvety actress + layered delivery + confident British；把 stability 拉到 0.90 → 极窄情绪波动、平静到略不安（官方语义：高 stability = limited emotion/monotonous）；style 压到 0.12 → 克制表演夸张，保留 news/narration 式清晰；speed 0.92 缓慢机构播报感。与 DAWN 的美国年轻女声形成口音/年龄/稳定性三重区分。 | Lily 基线是“actress/emotional”，需要试听确认高 stability 后是否仍自然；若太暖，可把 stability→0.95/style→0.08（INFERENCE）。如坚持男性 HAL 声线，见 §8 备选。`[SOURCE + MEASURED + INFERENCE]` |
| **DAWN**（first agent） | `EXAVITQu4vr4xnSDxMaL`（**Sarah**；现任 Default，2026-12-31 过期；US female young） | `stability:0.45`<br>`style:0.35`<br>`similarityBoost:0.80`<br>`useSpeakerBoost:true`<br>`speed:0.95` | 初生意识：好奇、敏感、带一点不稳定的敬畏。Sarah 是 enum 中唯一官方标签 female + young + American 的可用女声（mature, reassuring, quiet confidence）；stability 0.45 低于默认 0.5 → 更宽情绪范围（好奇/困惑/恐惧）；style 0.35 提升表达力；speed 0.95 略慢、像在观察世界；similarity 0.8 给表演留空间。 | Sarah 的基线是“mature/reassuring”，不是童声；若剧本要求更童真/稚嫩，AMR enum 无童声可选，BytePlus Stokie 也只是 casual young（且无 voiceSettings）。须用首句试听确认“新生感”。`[SOURCE 标签 + MEASURED dryRun + INFERENCE]` |
| **KORVUS**（militant agent） | `pNInz6obpgDQGcFmaJgB`（**Adam**；现任 Default，2026-12-31 过期；US male middle-aged） | `stability:0.70`<br>`style:0.55`<br>`similarityBoost:0.90`<br>`useSpeakerBoost:true`<br>`speed:0.90` | 好战、强势、煽动性领袖。Adam 当前官方标签 **Dominant, Firm**；bright tenor that cuts through；brash, openly confident, slightly aggressive self-assurance；military/tech teaser/high-impact ads。stability 0.70 让演说有力且可控（不是歇斯底里）；style 0.55 为全 cast 最高，放大 brash/aggressive 锋利感；speed 0.90 增加重量感与威胁感；similarity 0.90 紧贴 Adam 的穿透音色；speaker boost 保持清晰。 | `style>0` 增加计算/延迟（官方）；若演出过火，将 style 降到 0.40–0.45（INFERENCE）。BytePlus 英文池没有对应强势男声（Tim 是 friendly mid-range），KORVUS 最好只用 ElevenLabs。`[SOURCE + MEASURED + INFERENCE]` |
| **HUMAN ENGINEER** | `nPczCjzI2devNBz1zQrb`（**Brian**；现任 Default，2026-12-31 过期；US male middle-aged） | `stability:0.62`<br>`style:0.18`<br>`similarityBoost:0.85`<br>`useSpeakerBoost:true`<br>`speed:0.94` | 疲惫但务实的“人类锚点”。Brian 官方标签 deep, resonant, comforting, late-night radio quality, classy；stability 0.62 略低于默认，给人类自然的犹豫与疲态；style 0.18 很低，避免广告/冥想式的过度圆滑；speed 0.94 偏慢、略疲惫；similarity 0.85 保留低沉共鸣。与 KORVUS（高 style/亮 tenor/更快）形成明显对比。 | Brian 基线非常平滑、安抚；工程师若有惊慌/尖锐台词，可能偏“稳”；可试听并微调 style 0.22 / speed 0.98（INFERENCE）。BytePlus Tim + speechRate -5 可做低预算 fallback（见 §7）。`[SOURCE + MEASURED + INFERENCE]` |

**为什么不用 Rachel / Antoni**：Rachel（`21m00...`）已是 Legacy→Janet（女/美音，不在 enum），Antoni（`ErXw...`）Legacy→Adam，会与 KORVUS 的 Adam 重复；两者都是 dryRun schema 能过但实际音色不可控的“幽灵选项”。本 cast 用满 5 个有效现任 voice，每个角色唯一。`[SOURCE + INFERENCE]`

**首选 cast 的示例请求（ready to use，camelCase）**
```json
{"kind":"speech","model":"elevenlabs-v3","prompt":"<NARRATOR line ≤5000 chars>","voice":"JBFqnCBsd6RMkjVDRZzb","voiceSettings":{"stability":0.72,"style":0.25,"similarityBoost":0.85,"useSpeakerBoost":true,"speed":0.95},"dryRun":false,"out":"out/dawn/audio/vo-narrator-001.mp3"}
```
（HALCYON=`pFZP5JQG7iQjIQuC4Bku`，DAWN=`EXAVITQu4vr4xnSDxMaL`，KORVUS=`pNInz6obpgDQGcFmaJgB`，ENGINEER=`nPczCjzI2devNBz1zQrb`；各自替换 `voice` 与 `voiceSettings` 即可。）

---

## 6. BytePlus 兜底 / 中文配音映射与局限

- BytePlus 英文只有 3 个 voice（Stokie 女/年轻 casual、Tim 男/friendly mid-range、Jenny 女/cheerful smiling talkative），**不足以无 DSP 地覆盖 5 个英文角色**；尤其缺强势男声（KORVUS）和冷峻/机构化 AI 声（HALCYON）。`[SOURCE: BytePlus Voice List + INFERENCE]`
- 若必须用 BytePlus 做英文 fallback（无 `voiceSettings`，只有 `audio_params`）：
  | 角色 | fallback voiceId | 建议 audio_params（dryRun 已验证字段映射） | 评价 |
  |---|---|---|---|
  | DAWN | `en_female_stokie_uranus_bigtts`（Stokie） | `format:"wav", sampleRate:48000, speechRate:-5, loudnessRate:0`（本 lane dryRun 通过） | 最接近：trendy/casual/expressive young female；但缺 newborn 脆弱/敬畏，偏日常 |
  | HUMAN ENGINEER | `en_male_tim_uranus_bigtts`（Tim） | `format:"wav", sampleRate:48000, speechRate:-5, loudnessRate:0`（本 lane dryRun 通过） | 可接受：clear/versatile/friendly mid-range male；偏友好、缺疲惫/低沉 |
  | HALCYON | `en_female_jenny_uranus_bigtts`（Jenny） | `format:"wav", sampleRate:48000, speechRate:-8, loudnessRate:0`（本 lane dryRun 通过） | **弱**：基线 cheerful/smiling/talkative，与冷峻 AI 相反；需 EQ/混响/压低情绪处理或换回 ElevenLabs |
  | KORVUS | 无合适英文男声（只剩 Tim） | Tim 无法与工程师区分，且是 friendly 不是 dominant | **不可接受**；必须用 ElevenLabs Adam 或外部 TTS |
  | NARRATOR | Tim 或 Jenny | — | Tim 缺 British storyteller 庄重感；Jenny 偏 cheerful；仅应急 |
- **中文配音**（若做中文本地化）：10 个中文 voice 中 9 女 + 1 男（`zh_male_m191_uranus_bigtts`/Kian，steady clear versatile mid-range），无法给 NARRATOR 与 KORVUS 做两个不同男声，除非接受同声/后期处理；女声池丰富：Vivi（youthful vibrant）、Mindy（gentle soft-spoken slightly mature）、Lyla（pure steady crystal-clear young）、Pearl（clear steady highly articulate）、Daisy（energetic cheerful optimistic young）、甜美桃子（甜美/可爱，但官方国际站缺失风险）。`[SOURCE + INFERENCE]`
- BytePlus prompt 上限 1024 chars（比 ElevenLabs 5000 短），长旁白必须更细切段；中文/英文 voice 按语言选，不要用不支持的语言硬跑（官方警告可能 synthesis failure）。`[SOURCE + MEASURED]`

---

## 7. 备选 cast（若导演偏好不同）

- **备选 A：男性 HAL 9000 致敬（HALCYON=Brian，NARRATOR=George，DAWN=Sarah，KORVUS=Adam）**
  - HALCYON 用 `nPczCjzI2devNBz1zQrb`（Brian）：deep, resonant, comforting, late-night radio —— 更接近 HAL 9000 的平静男声；voiceSettings 可 `{stability:0.90, style:0.10, similarityBoost:0.85, useSpeakerBoost:true, speed:0.92}`（INFERENCE；未 dryRun 此组合但字段同范围）。
  - HUMAN ENGINEER 则需从 Lily / Sarah / 其他角色重排：可 `HUMAN ENGINEER = Lily`（British female velvety actress；settings `stability:0.58, style:0.20, similarityBoost:0.85, useSpeakerBoost:true, speed:0.96`）或 `HUMAN ENGINEER = Sarah`、`DAWN = Lily`（但 Lily 中年英音不如 Sarah 贴“初生”）。代价：角色性别/年龄对比改变，且需要额外试听；故不作为首选。`[INFERENCE]`
- **备选 B：美式电影预告旁白（NARRATOR=Brian，HUMAN ENGINEER=George）**
  - NARRATOR 用 Brian：deep/resonant/comforting/classy，慢速 `speed:0.9, stability:0.72, style:0.3`；HUMAN ENGINEER 用 George（British middle-aged storyteller，settings `stability:0.6, style:0.2, speed:0.96`）可做成“疲惫的英籍工程师”。代价：失去 George 作为神话旁白、Brian 作为人类工程师的首选错位。`[INFERENCE]`

---

## 8. 精确命令、观察输出与拒绝（Evidence Command Log）

> 说明：`opdomp_*` 为工具调用，不是 shell 命令；下表“结果”即工具返回。Bash 命令均成功返回（除 curl 观察到的 HTTP 401）；标注 `EXIT:0` 者为显式观察。

1. `opdomp_models {kind:"all", includeAudio:true, source:"entitled"}`
   - 结果：26 models；`audio_speech` 仅 `byteplus-tts-2`（`$0.03/1K characters`, max 1024）与 `elevenlabs-v3`（`$0.08/1K characters`, max 5000）。`[MEASURED]`
2. `opdomp_models {kind:"audio_speech", model:"elevenlabs-v3"}` → 7 voice enum + `voice_settings` 范围（speed 0.7–1.2, style/stability/similarity_boost 0–1, use_speaker_boost bool）；无 output_format。`[MEASURED]`
3. `opdomp_models {kind:"audio_speech", model:"byteplus-tts-2"}` → 10 voice enum + `audio_params`（format enum, sample_rate enum, speech_rate/loudness_rate -50..100）；max 1024。`[MEASURED]`
4. `opdomp_audio` dryRun（全程 `dryRun:true`，无 `out`，无文件/状态/job）：
   - NARRATOR `JBFqnCBsd6RMkjVDRZzb` voiceSettings `{speed:0.95,style:0.25,stability:0.72,similarityBoost:0.85,useSpeakerBoost:true}` → 成功；见 §4.2 完整 body。`[MEASURED]`
   - HALCYON `pFZP5JQG7iQjIQuC4Bku` `{speed:0.92,style:0.12,stability:0.90,similarityBoost:0.85,useSpeakerBoost:true}` → 成功，body.parameters.voice_settings 同值 snake_case。`[MEASURED]`
   - DAWN `EXAVITQu4vr4xnSDxMaL` `{speed:0.95,style:0.35,stability:0.45,similarityBoost:0.80,useSpeakerBoost:true}` → 成功。`[MEASURED]`
   - KORVUS `pNInz6obpgDQGcFmaJgB` `{speed:0.90,style:0.55,stability:0.70,similarityBoost:0.90,useSpeakerBoost:true}` → 成功。`[MEASURED]`
   - ENGINEER `nPczCjzI2devNBz1zQrb` `{speed:0.94,style:0.18,stability:0.62,similarityBoost:0.85,useSpeakerBoost:true}` → 成功。`[MEASURED]`
5. `opdomp_audio` dryRun 拒绝：
   - voice `"not-a-published-voice"` → `AMR invalid_arguments: elevenlabs-v3: voice "not-a-published-voice" is not published. Published voice ids: 21m00Tcm4TlvDq8ikWAM, EXAVITQu4vr4xnSDxMaL, ErXwobaYiN019PkySvjV, pNInz6obpgDQGcFmaJgB, JBFqnCBsd6RMkjVDRZzb, nPczCjzI2devNBz1zQrb, pFZP5JQG7iQjIQuC4Bku`
   - ElevenLabs `format:"mp3"` → `AMR invalid_arguments: model does not publish parameters.output_format`
   - 其余校验：lane 05 实测 `speed:1.5` / `similarityBoost:1.5` / `languageCode:"e"` → `AMR invalid_arguments: request does not satisfy the selected model's input schema`；BytePlus `languageCode:"en"` → `AMR invalid_arguments: model does not publish parameters.language_code`；BytePlus 1030 chars → `AMR invalid_arguments: empty prompt or model prompt limit exceeded`（`[SOURCE: 05-audio-speech.md]`）。
6. `opdomp_audio` snake_case drop test：
   - 输入 `voiceSettings:{speed:0.95,style:0.25,stability:0.72,similarity_boost:0.85,use_speaker_boost:true}` → 成功但 wire body 的 `voice_settings` 仅 `{speed:0.95,style:0.25,stability:0.72}`。`[MEASURED]`
7. BytePlus dryRun：
   - Stokie `{format:"wav",sampleRate:48000,speechRate:-5,loudnessRate:0}` → wire `audio_params:{"sample_rate":48000,"speech_rate":-5,"loudness_rate":0,"format":"wav"}`；Tim 同字段成功；Jenny `speechRate:-8` 成功；`zh_female_tianmeitaozi_uranus_bigtts` `{format:"wav",sampleRate:48000}` 成功。`[MEASURED]`
8. ElevenLabs 公开 API 元数据探测：
   - `for id in <7 IDs>; do curl -sS --max-time 15 -w '\nHTTP %{http_code}\n' "https://api.elevenlabs.io/v1/voices/$id" | head -c 2000; done` → 全部 `HTTP 401` `authentication_error: Neither authorization header nor xi-api-key received...`（未读取/未使用任何 key）。`[MEASURED]`
9. 本地源码/文档检索：
   - `rg -n "21m00Tcm4TlvDq8ikWAM|...|byteplus.*tts|voice_id|voiceId|voiceSettings|stability" /home/vgpnk/.omp/plugins/node_modules/opdomp /home/vgpnk/Projects/ytchan ...` → 插件/仓库仅在 schema/fixture/测试中列 ID，无名字/性别/音色表；OpenGame 源码含 6 个 ElevenLabs label 与 10 个 BytePlus label。`[MEASURED: rg exit 0]`
   - `jq` 价查：`elevenlabs-v3` public fixture `$0.1 / 1K characters`、`byteplus-tts-2` `$0.03 / 1K characters`；`/home/vgpnk/Projects/opdapk/research/amr-fixtures/models.json` 同 `$0.10/1K` 与 `$0.03/1K`。`[MEASURED: jq/bash EXIT:0]`
10. BytePlus 官方 Voice List 抓取：
    - `curl -sS --max-time 20 'https://docs.byteplus.com/en/docs/byteplusvoice/tts-voice-list'`（及 `/zh-CN/`）→ 嵌入数据 `UpdatedTime:"2026-10-14T03:49:59Z"`；解析得到 9/10 个 AMR ID 的 Name/Gender/Language/Scenario/Description；`zh_female_tianmeitaozi_uranus_bigtts` 在 EN 与 ZH 均 **0 次出现**（943,331 / 926,175 bytes）。`[MEASURED + SOURCE]`
11. 仓库 quota 证据：
    - `jq`/`rg` 读取 `/home/vgpnk/Projects/ytchan/evidence/opd-andypip-demo-2026-12-17.json:125-130`（bash `EXIT:0`）→ `mr-018 byteplus-tts-2` 与 `mr-019 elevenlabs-v3` 均 `quota_exceeded` HTTP 402。`[MEASURED]`

---

## 9. 仍未验证 / 剩余未知（Remaining Unknowns）

1. **当前额度/权限**：仓库证据显示 2026-12-17 两个 speech 模型付费调用均 402；`elevenlabs-v3` 从未在本项目成功付费生成。恢复 quota 后，先做每角色 1 条短句试听（约 5 条）再批量。`[MEASURED 402 + INFERENCE]`
2. **AMR 上游 ElevenLabs 账号是否满足“2026-03 前创建”条件**：官方称 Default voices 仅对旧账号开放；若 AMR 的上游账号较新，`elevenlabs-v3` 可能根本无法使用这些 voice。dryRun 无法验证；必须付费实测。`[SOURCE + INFERENCE]`
3. **实际听感**：7 个 ElevenLabs 与 10 个 BytePlus 的 timbre/口音/情绪表现未实际听测；本报告音色描述来自官方/第三方文字标签；`voiceSettings` 对 v3 的实际听感变化需 A/B 试听。`[SOURCE + INFERENCE]`
4. **Legacy 路由实测**：官方说 `21m00...`→Janet、`ErXw...`→Adam，但 AMR 网关到 ElevenLabs 的请求是否同样路由未实测；无论如何不应依赖这两个 ID。`[SOURCE + INFERENCE]`
5. **2026-12-31 后行为**：Default voices 过期后旧 ID 是直接报错还是自动映射，官方未承诺；AMR enum 仍硬编码 7 个旧 ID，且拒绝任何新 ID。**必须在此之前生成并归档全部 ElevenLabs 音轨**，或推动 AMR 更新 enum / 改用 BytePlus。`[SOURCE + INFERENCE]`
6. **Adam re-release ID `eGSd0uV8dNQnZuEEX9lu`**：仅 VoiceSmiths 第三方（2026-11-15）注明官方 re-release；官方 Default 替换表未列 Adam。迁移前需在 ElevenLabs 官方控制台核实。`[SOURCE-third-party]`
7. **`zh_female_tianmeitaozi_uranus_bigtts` 上游可用性**：AMR enum + dryRun 通过，但官方 BytePlus 国际站 TTS 2.0 音色表无条目；可能报错/无权限。**不要在主 cast 使用**，除非付费实测成功。`[MEASURED + SOURCE]`
8. **价格**：`elevenlabs-v3` live `$0.08` vs fixture/docs `$0.10`；请按 `$0.10/1K` 保守预算并向 AMR 账单确认。`[MEASURED + SOURCE]`
9. **输出格式/容器**：`elevenlabs-v3` 无 `output_format`（`format` 被拒）；真实容器/采样率/码率未测；插件 e2e fake 期望 MPEG/`.mp3`。`[SOURCE + MEASURED + INFERENCE]`
10. **`seed` / `languageCode` 实际效果**：dryRun 接受 `languageCode:"en"`、`seed:7`，但未验证是否严格锁英文/是否确定性重试一致；不要依赖 seed 做字节级复现。`[MEASURED + INFERENCE]`
11. **音频标签/情绪语法**（如 `[whispers]`）：AMR schema 未发布、未测试；不要依赖；仅靠 `voiceSettings` + 文本标点控制。`[INFERENCE]`
12. **跨 lane 一致性**：lane 29 初稿的 HALCYON=Rachel / DAWN=Lily 与本报告冲突；本报告已按官方 Legacy 路由纠正 Rachel，并按性别/年龄/口音把 Lily 放到 HALCYON、Sarah 放到 DAWN。最终 production script 需采用单一 cast 表。`[SOURCE + INFERENCE]`
