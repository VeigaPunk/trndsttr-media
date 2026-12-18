# 27 — Provenance / Disclosure / Legal Posture Audit（DAWN v4）

Lane: `ReconLegalProvenance` · 2026-12-18 · READ-ONLY（未编辑 repo/out/work，未调用任何 opdomp/付费/上传）。
包根：`out/dawn-of-the-planet-of-the-agents`（下称 `$PKG`）；对照归档 `out/dawn-of-the-planet-of-the-agents-v1`。
证据标签：`MEASURED`（本 lane 命令实测）、`SOURCE`（文件/源码引用）、`INFERENCE`（判断）。

## 0. Findings first（结论摘要）

1. **机械校验面（sidecars/元数据/字体/G1a 公共文本）基本干净**：`$PKG` 86 个 `.generation.json` 全部 sha/bytes 匹配（86/86）；4 平台 metadata 均 `synthetic_media.declared=true` 且各列 19 个资产（= 18 个合成剪辑源 + 1 平台封面），与 trailer lineage 18 个合成源完全一致；42 个公共文本工件 G1a 违例 0；17/17 HTML 模板仅 JetBrains Mono NL；OCR 46/46 行通过。`MEASURED`
2. **但“全包 G1”不成立，且 lint 有盲区**：`$PKG` 内共 **44 个文件**含 G1a 词（绝大多数在随包 `docs/` + `DAWN_DIRECTION_BIBLE.md`，另 `manifest.json:9` 的正则本身、`reports/`）。`README.md`（包根）与 `DAWN_DIRECTION_BIBLE.md` 不在 verifier 扫描范围。bible 有 2 处硬命中（L25、L160 的 `Planet of the Apes`）。`MEASURED`
3. **文件命名/Canon 泄漏**：`sfx-v3-10-star-child-tone.wav` 及其 sidecar/LEDGER/SHA256SUMS 仍携带已退役名 `star-child`（G7：`Star Child / Star-Agent → retired as names`），并在 `README.md:39` 出现。`MEASURED`
4. **音色 13 天后到期（最高时效风险）**：AMR `elevenlabs-v3` 的 7 个默认 voice 全部 **2026-12-31** 失效（`docs/recon-v2/05-speech.md:11-12`）；5 个已选角 voice 同日失效。今天 2026-12-18，剩 13 天；v3 已产 5 条已锁盘，但任何 v4 新台词/重录必须在截止前完成或换声。`SOURCE + MEASURED`
5. **标题/trade-dress 仍是最高法律敞口且未清**：bible §2.5 三项（trade-dress/design-patent/trademark clearance memo、title clearance、fallback title `DAWN OF THE AGENTS`）在 §11.3 仍列 BLUEPRINT；无 memo/检索证据文件。`SOURCE`
6. **披露文案有事实性措辞缺陷**：包 README 与描述宣称“Every image”AI 生成，但 6 张 title card 是 `local-compose, synthetic:false`、2 个 FX 是本地程序化；bible G8 写“Every asset … synthetic:true”与实测 6 个 `false` 及 2 个无 sidecar 的 FX 矛盾；end slate 漏 `sound effects` 且用 “COMPOSED LOCALLY” 可能误导；end slate cast/credits（MIRA/THE ENGINEER vs `VOICES THE NARRATOR`）与成片/描述不一致。`MEASURED + SOURCE`
7. **平台 UI 披露说明在 repo/CLI/干跑报告里仍漂移**：YouTube 写 `Attributes`（实测 UI 为 Details → Show more → AI use），TikTok/X 写“app-only / 无 UI toggle”（实测 Studio 与 X composer 均有开关）。包 README 已用正确观察值，但 `platforms/*.json`、`src/trndsttr_media/clients/common.py` 与 5 份 `reports/upload-*dryrun.json` 仍带旧文案；v4 一旦重生 metadata/dry-run 会回灌旧文案。`SOURCE + MEASURED`
8. **sidecar schema 丢参数、宿主路径出包**：voice/voiceSettings/seed（语音）与 SFX loop/duration/influence/format 只存在 `assets/v3/audio/LEDGER.jsonl`，不入 sidecar/`media metadata`；56 个包内文件含 `/home/vgpnk/...` 宿主路径（含 `assets/v3/covers/templates/*.rendered.html` 的 `file:///home/vgpnk/...` 背景引用）。`MEASURED`
9. **repo 级旧声明**：`README.md:349`、`docs/GENERATION.md:169` 称“无生成素材上传/仅离线”，与同文件 `README.md:12` 的 2026-12-17 lunar 四平台公开+披露读回证据冲突；`docs/VERIFICATION.md:5,120,150,209,442,471` 同样过时。`MEASURED + SOURCE`

---

## 1. Sidecars 与溯源链（MEASURED）

命令：`find $PKG -name '*.generation.json' | wc -l`、Python 遍历校验、`jq` 读 `reports/derived-lineage.json`/@ `reports/verification.json`。

| 项 | 结果 | 证据 |
|---|---|---|
| sidecar 总数 | 86（image 40 · audio 40 · video 3 · 3d 3） | MEASURED |
| `synthetic` 分布 | `true` 80 · `false` 6（仅 6 张本地 title card：`card-b/c/d/e/f/end-slate-v3.png`，`provider=local-compose`，无 provider_task） | MEASURED |
| sha256/bytes 与产物一致 | 86/86，0 不匹配；输出文件 0 缺失 | MEASURED |
| 无 `.generation.json` 的媒体文件 | 46 个（trailers ×4、OpenTV zip、stems ×19、FX ×2 + frames ×4、release FLAC/MP4 ×8、OST covers ×4、2 张 FX still、hald-dawn.png、heartbeat wav ×2 等）；全部被 `derived-lineage.json`（77 entries，`unresolved=[]`）或 `release/**/*.manifest.json` 覆盖，**uncovered=0** | MEASURED |
| 封面/poster 继承 | 4 平台 cover（`assets/v3/covers` + `deliverables/*/cover`）与 2 poster：`provider=local-compose, synthetic=true`（背景 `poster-bg-v2-8k.jpg`/`keyart-01-v2-4k.png` 等带 synthetic 引用） | MEASURED |
| sidecar 内 URL/密钥 | 外部 URL 0；`sk-`/`Bearer`/`X-Amz`/`AK` 类密钥 0 命中（全包 grep） | MEASURED |
| `request.references` | 57 条（basename + sha256；verifier 校验 reference hashes 通过） | MEASURED |
| sidecar prompts 品牌词 | G1a 硬命中 0；G1b 2 条（`v3-04-halcyon-kling` prompt 含 `Kubrick`，`v3-07-stargate-seedance` prompt 含 `2001`） | MEASURED |
| parity check | trailer `deliverables/youtube/video/dawn-trailer-v3-1080p.mp4` 有 26 个源（18 synthetic + 6 本地 card + 2 本地 FX）；18 个合成源全部出现在 YouTube metadata 的 `synthetic_media.assets`，metadata 多出的 1 项为平台 cover | MEASURED |

**缺口/风险**
- **参数不入 sidecar**：v3 语音 sidecar 只有 `request.prompt`/`duration_seconds`，`seed:null`；voice id、voiceSettings、languageCode 只在 `$PKG/assets/v3/audio/LEDGER.jsonl`（39 行，含完整 prompt、`out: work/dawn/v3/audio/...` 宿主路径与原始响应）。旧 r25 `assets/audio/vo-k3.mp3.generation.json`（成片中 KORVUS 实际用声）连 voice/seed 都没有，仅能靠 `SOUND_BIBLE` 推断。`MEASURED + SOURCE`（同 `docs/recon-v2/05-speech.md:14`）
- **v4 必须补**：sidecar schema 增加 `voice/voiceSettings/languageCode/seed`（语音）与 `loop/duration_seconds/promptInfluence/format`（SFX），或把 ledger 的哈希写入 sidecar `references`；否则 `media metadata --generated` 无法从 sidecar 自动生成完整 credit/披露。
- **宿主路径与内部材料随包**：`rg -l '/home/vgpnk' $PKG | wc -l` → 56 个文件；包括 `assets/v3/covers/templates/cover-youtube-v3.rendered.html:14` 等 `background:url("file:///home/vgpnk/.../keyart-01-v2-4k.png")`、`README.md:61`、`reports/derived-lineage.json`、`LEDGER.jsonl`。非密钥，但若 zip 公开分发，泄露本机用户名/目录且破坏 sidecar “host paths never enter”的清洁承诺（sidecar 本身 OK）。`MEASURED`

---

## 2. 合成媒体声明与平台披露 wording

metadata 文件：`$PKG/deliverables/{youtube,vimeo,tiktok,x}/metadata/dawn-trailer-v3-*.metadata.json`，各 `checks[].ok=true`，`synthetic_media.declared=true`、19 assets、含 1 条 `synthetic_media` check。`MEASURED`

| 平台 | profile/元数据字段 | 元数据值/surface | 实测/文档 UI 操作（recon 31 + `evidence/lunar-publish-*`） | 公开文案现状 |
|---|---|---|---|---|
| YouTube | `status.containsSyntheticMedia` | `true` / `api` | API 需 `--synthetic-media true`（`videos.list` 不可读回）；Studio：**Details → Show more → AI use = Yes**（非 `Attributes`）；发布后读回 | 描述含完整 disclosure 段与 credits；标题不含“AI” |
| Vimeo | `Includes AI-generated content that appears real` | `true` / `web`（API 只读 `metadata.ai_content`） | 视频设置 → **Content** 勾主框，再勾 Audio 和/或 Visuals；metadata 带 `operator_required` | 标题含 `(Proof of Concept, AI-Generated)`；描述同 disclosure 段 |
| TikTok | `post_info.is_aigc` | `true` / `api`（reference only） | Upload-to-inbox 无 `post_info`；实测 Studio web：Settings → Show more → `[data-e2e="aigc_container"]` 开关 | caption 写明 “AI-generated: images, video, voices, score and sound are synthetic media.” |
| X | `made_with_ai` | `true` / `api`（reference only） | 实测 web composer：**Content Disclosures → Made with AI**（勾后出 chip）；保留正文 AI 文字 | post 写明 “Made with AI: every image, shot, voice and note is synthetic media.” |
| Pornhub（v3 未列目标） | AI 自声明（web） | “fully or partially AI-generated” | 需已验证 Model Program/Content Partner；当前账号被年龄/资格 modal 阻断，未见控件；目标为 18+ 内容时还需 18 U.S.C. §2257、performer ID/consent（`docs/platforms/pornhub.md`） | 无 v3 metadata |
| Spotify（distributor） | `surface:none` | 无字段 | 由 distributor 上传时收集 AI credits（beta，部分 distributor，per-role，移动端）；`media release` 只产本地包 | `release.csv` 无 AI 披露列（列：`file,title,artist,duration_seconds,isrc,upc,explicit,language,genre`） |

**wording 缺陷**
- `README.md` “Every image, video shot, voice, music cue and sound effect is AI-generated. Title cards, covers, poster typesetting and the two FX shots were composed locally.” —— 前后矛盾：title cards 是 image，FX 是 video shot，且 6 张 card `synthetic:false`；covers/poster 是 AI 背景 + 本地排版（`synthetic:true`）。`MEASURED`
- 描述文案同句 “Every image, video shot, voice, music cue and sound effect was generated with AI models; title cards and two procedural effects shots were composed locally” 同样把 title cards 归为 image 又归为 local；需改成“generative images/video/voice/music/SFX…；local renders 为 cards/FX/typesetting”。
- end slate（`assets/v3/cards/src/end-slate-v3.html`）：`SYNTHETIC MEDIA — IMAGES, VIDEO, VOICES AND MUSIC GENERATED WITH AI, COMPOSED LOCALLY.` 漏 **sound effects**；`COMPOSED LOCALLY` 易被读成生成在本地。poster legal 行 `SYNTHETIC MEDIA · AI-GENERATED IMAGES, COMPOSED LOCALLY` 亦有同样歧义。
- 平台 operator 旧文案仍在：`platforms/youtube.json`（Attributes）、`platforms/tiktok.json`（app-only/no web toggle）、`platforms/x.json`（no web/app toggle）、`src/trndsttr_media/clients/common.py` operator_step、`docs/platforms/{youtube,tiktok,x}.md`、`$PKG/reports/upload-*-dryrun.json` 与 `uploads-dry-run.json`；`$PKG/README.md` 的披露操作说明已按实测 UI 修正（唯一正确处）。`MEASURED + SOURCE`

---

## 3. G1 banned-term lint（MEASURED）

- verifier 正则（`$PKG/reports/verify_dawn_v2.py:86-91`）：
  - G1a HARD：`(?i)(?<![A-Za-z0-9])(sony|playstation|ps5|dualsense|planet of the apes|golden gate|hal ?9000)(?![A-Za-z0-9])`
  - G1b WARN：`(?i)(?<![A-Za-z0-9])(kubrick|2001)(?![A-Za-z0-9])`
- 扫描范围（`audit_text_artifacts`）：`assets/ deliverables/ timeline/ release/` 下 .json/.txt/.md/.html/.csv 等（排除 `reports/` 与 `.generation.json`；`assets/` 内生成器/状态 json 也扫）→ 42 个公共文本工件；另有 HTML 模板审计与 sidecar 的 `request.prompt` G1a 检查。**不含** `README.md`、`DAWN_DIRECTION_BIBLE.md`、`manifest.json`、`docs/**`、`SHA256SUMS`。
- 实测结果：
  - 公共文本 42 件：0 违例（0 G1a / 0 G1b）。
  - sidecar prompts：0 G1a，2 G1b（见 §1）。
  - 全包 `rg -P`（含 docs/reports/md/json）：**44 个文件**含 G1a 命中；其中公开面仅：`DAWN_DIRECTION_BIBLE.md` 2 处（L25 `*Dawn of the Planet of the Apes*`、L160 `"Planet of the Apes"`）与 `manifest.json:9`（正则自身列出 6 个品牌/标题词）。其余在 `docs/leads/*`（7 文件）、`docs/recon*`（约 28 文件）、`reports/`（3 文件）。
  - `$PKG/README.md`：0 G1a / 0 G1b；但含退役词 `star-child`（L39）。`MEASURED`
  - 扩展词表扫描（`xbox|nintendo|switch|steam deck|dualshock|ds4|ds5|valve|microsoft|daisy bell|star[ -]child|star-agent|halcyon-9|hal-9`，非 docs）：命中 `README.md`（star-child）、bible（Daisy Bell / Star Child / HAL-9 / HALCYON-9 / Star-Agent）、`SHA256SUMS`（star-child 文件名）、`LEDGER.jsonl`、sidecar `sfx-v3-10-star-child-tone.wav.generation.json`。`MEASURED`
- 缺口：现行 G1a 词表不含 `xbox/nintendo/switch/steam deck/dualshock/ds4/ds5/microsoft/valve/daisy bell/star child/star-agent/hal-9/halcyon-9`；不扫文件名、`output.name`、`SHA256SUMS`、`reference` 名、root md、docs；sidecar 只扫 `prompt` 不扫 `negative_prompt/title/subtitle`。`SOURCE + MEASURED`

---

## 4. 字体与 licensing（MEASURED + SOURCE）

- 字体：`JetBrainsMonoNL Nerd Font Mono`，16 个 TTF（`/usr/share/fonts/TTF/JetBrainsMonoNLNerdFontMono-*.ttf`），`pacman -Q ttf-jetbrains-mono-nerd` → `3.5.1-2`；`fc-scan` fontversion `150994`（=2.304，与 bible §4 相符）。`MEASURED`
- License：SIL OFL 1.1，`/usr/share/licenses/ttf-jetbrains-mono-nerd/OFL.txt`（Copyright 2020 The JetBrains Mono Project Authors）。包内未再分发 TTF；end slate credit `TYPE JETBRAINS MONO NL · SIL OFL 1.1` 与 `README.md` 注明 OFL；若 v4 打包字体文件或 HTML 内嵌 woff/ttf，必须随附 OFL.txt 与版权行。`SOURCE`
- 渲染：17/17 模板 JetBrains-only；CSP `default-src 'none'; font-src 'none'`；无 fallback 栈；OCR 46/46 行通过；Nerd Font PUA glyph 禁用。`MEASURED`
- 代码许可 `LICENSE` 为 MIT（版权 2026 VeigaPunk）——仅覆盖仓库代码；**生成/合成媒体、模型输出与服务条款不在 MIT 内**（`docs/GENERATION.md:167` 将 licensing/terms 标 `operator_required`）。包内无独立 media rights/NOTICE 文件；v4 应加 `NOTICE`（列出模型/供应商条款归属、字体 OFL、原创设计声明）。`SOURCE`

---

## 5. 标题 / trade-dress 风险（SOURCE）

- 锁定标题 `DAWN OF THE PLANET OF THE AGENTS`（bible Mandates）；DNA 是 `2001: A Space Odyssey × Dawn of the Planet of the Apes`。bible §2.5 要求商用前：（1）trade-dress、design-patent、trademark clearance memo；（2）title clearance（`"Planet of the Apes"` 是片厂 franchise mark；援引 *Jack Daniel's v. VIP* (2023)，戏仿标题非安全港）；（3）备用商业标题 `DAWN OF THE AGENTS`（现成 fallback，§12 停止门：Title opinion red → 商用改 fallback，完整标题仅保留片内）。`SOURCE`
- §11.3 把 “GWR filings; title and design-around legal memos” 列为 BLUEPRINT；无任何 memo/检索结果落在 `out/` 或 `evidence/` → **open item**。`MEASURED`
- Monolith-1 是“有意唤起当代主机手柄的原创设计”；bible §2.4 禁止：品牌词/字标/logo、面键符号、d-pad、品牌 home、中心 pill、扬声器孔阵、双色壳、触控板两侧 LED、蓝色灯条、横向手柄剪影、分段环、镀铬/裂纹、画面内生成文字、真实地标（桥只称 “a colossal ruined suspension bridge in fog”）。`SOURCE`
- v1 归档 README 含 `DualSense-style`、`Golden Gate`、`Planet of the Apes` 等；**v2 包公开文本（README/bible 之外）已 0 命中**；v1 撤回静帧（`keyart-01-4k.png`、`poster-bg-8k.jpg`、`tribe-goldengate-4k.jpg`）不在 v2 `assets/images`（现有为 v2/v3 版）。`MEASURED`
- 强制 billing 行（bible §2.5）：`Synthetic media. Images generated with AI and composed locally. Monolith-1 is an original design, not affiliated with or endorsed by any console manufacturer.` 包 README 与 poster/end slate 已有等价声明（不是逐字版）。`SOURCE`

---

## 6. Voice expiry（MEASURED + SOURCE）

- AMR `elevenlabs-v3` 仅发布 7 个 voice id（`docs/recon/05-audio-speech.md:38,181`），全部 ElevenLabs Default 世代，**2026-12-31 到期**（`docs/recon-v2/05-speech.md:11-12`，SOURCE elevenlabs 官方页 2026-12-17 抓取）；替代 Infinity ID（Florence/Eldrin/Talia/Sawyer）**不在 AMR enum**；2026-12-31 后 `elevenlabs-v3` 可能无 voice 可用。`SOURCE + MEASURED`
- 已用 5 声：DAWN `EXAVITQu4vr4xnSDxMaL`、KORVUS `pNInz6obpgDQGcFmaJgB`、HALCYON `pFZP5JQG7iQjIQuC4Bku`、ENGINEER `nPczCjzI2devNBz1zQrb`、NARRATOR `JBFqnCBsd6RMkjVDRZzb`；v3 线 `vo-dawn-no/h4/n4/k4/e1-v3` 记录在 `LEDGER.jsonl`（voice/voiceSettings/seed 齐全）；成片用 `vo-k3`（r25，sidecar 无 voice/seed）。`MEASURED`
- BytePlus 应急：`byteplus-tts-2`（WAV 48k，$0.03/1K）实测仅 ENGINEER 可用，DAWN 勉强，HALCYON 弱，**KORVUS/NARRATOR 无可用 voice**（`docs/recon-v2/05-speech.md:119`）——不能撑全 cast。`SOURCE`
- 建议：v4 所有定稿 VO + 每角色声纹参考包在 2026-12-31 前完成并锁盘；写 `work/dawn/v4/vo/manifest.json`（text/voice/voiceSettings/seed/languageCode/task_id/sha256）；向 AMR 申请替换 ID（`operator_required`）；成片用 `vo-k3` 补记 voice provenance（若不可考则改录同角色）。

---

## 7. External refs、credits 与宿主路径

- 外部依赖：sidecar 0 URL；HTML 无外链（只有 SVG `xmlns="http://www.w3.org/2000/svg"` 与 `data:` SVG 噪点 URI；CSP 禁网/禁字体加载）；描述/metadata 无 URL；vendor 名仅作署名（ElevenLabs v3/Music v2/Sound v3、Kling、Seedance、JetBrains Mono NL），并声明 “All other marks belong to their owners.”。`MEASURED`
- 公开描述 credits：`voices — Narrator, HALCYON, DAWN, KORVUS (synthetic, ElevenLabs v3); score …; SFX …; stills/plates …; motion shots (Kling, Seedance); type …`；未列 `THE ENGINEER` 声音，尽管 `vo-e1-v3` 已生成（未入 cut，metadata 只声列入 cut 的 18 源）。`MEASURED`
- end slate 不一致：cast `WITH DAWN · HALCYON · KORVUS · THE ENGINEER · MIRA`（MIRA 为 BLUEPRINT，无片内素材；THE ENGINEER 有 plate 但无成片 VO）；credits `VOICES THE NARRATOR` 漏列 DAWN/HALCYON/KORVUS；`DIRECTED BY THE ORCHESTRATOR / WRITTEN BY THE STORY LANE / …` 均为 lane 代号而非真人署名，与“human core, AI department / human departments credited first”策略不一致（建议 v4 改真人署名 + 工具/部门分列）。`MEASURED + SOURCE`
- 宿主路径：见 §1；另 `README.md:61` 含 `cd /home/vgpnk/Projects/ytchan`，属复现命令可接受但对外交付宜改相对路径。

---

## 8. Stale claims（需改文档，本 lane 未改）

| 位置 | 现状 | 建议修正 |
|---|---|---|
| `$PKG/README.md` Disclosure 段 | “Every image, video shot, voice, music cue and sound effect is AI-generated… Title cards, covers, poster typesetting and the two FX shots were composed locally.” | 区分 generative assets（AI 生成，`synthetic:true`）与 local renders（6 cards + 2 FX，`synthetic:false`；covers/poster 为 AI 背景+本地排版，`synthetic:true`）；并补 “sound effects”。 |
| `$PKG/DAWN_DIRECTION_BIBLE.md:544` G8 | “Every asset has a sidecar with `synthetic:true`.” | 改为 “generative asset sidecar `synthetic:true`; local-compose 无 AI 背景为 `synthetic:false`; 无 sidecar 的本地 FX/stems 必须有 lineage 条；metadata 声明 synthetic；…” |
| `$PKG/DAWN_DIRECTION_BIBLE.md:171-189` Voice 表 | 所列 settings 数值与 v3 LEDGER 实际 `voiceSettings` 不一致（如 KORVUS `.70/.55/.90/.90` vs LEDGER stability .35/style .70/sim .90/speed .90；HALCYON `.90/.12/.85/.92` vs .95/.05/.85/.90） | 标为“casting 意向”，并加一列 v3 实际 LEDGER 值；注明 5 声统一 2026-12-31 到期（已写）。 |
| `$PKG/README.md` 标题/法律段 | “Clearing the title is an open legal item” 正确，但无 status 链接 | 保持；在 v4 增加 title/trade-dress clearance 状态栏与 fallback 切换条件。 |
| `README.md`（repo）`:190-194` 表 | YouTube `Studio → Attributes`；TikTok `App: More options`；X “no documented UI toggle” | 按 recon 31 实测更新；并同步 `platforms/{youtube,tiktok,x}.json`、`docs/platforms/*.md`、`docs/GENERATION.md:133`、`src/trndsttr_media/clients/common.py` operator_step。 |
| `README.md:349`、`docs/GENERATION.md:169` | “No upload of a generated asset exists / disclosure gate offline only.” | 与 `README.md:12` 及 `evidence/lunar-publish-*-2026-12-17.json` 对齐：2026-12-17 lunar 四平台已公开、披露已读回；更新为“DAWN v3 未上传；lunar 已实测”。 |
| `docs/VERIFICATION.md:5,120,150,209,442,471` | 仅两次 YouTube live upload / 无生成素材上传 / Vimeo·TikTok·X no live upload | 补 lunar 2026-12-17 实测或加 superseded 标记。 |
| `$PKG/reports/upload-*-dryrun.json` | 仍带旧 operator_step（Attributes / app-only / no UI toggle） | 修 `platforms/*.json`+`common.py` 后重跑 dry-run 以更新。 |

---

## 9. v4 Compliance Checklist（可执行）

**A. 溯源（每资产）**
- [ ] 每个生成/编辑资产有 `<asset>.generation.json`（schema_version=1；kind/role/provider/model/request/output/synthetic/UTC/evidence）；`output.sha256` 与文件一致。
- [ ] 语音 sidecar 增记 `voice`、`voiceSettings`、`languageCode`、`seed`；SFX 增记 `loop/duration/influence/format`；或 ledger 哈希入 references。（当前仅 LEDGER）`MEASURED` 基线：86/86 valid。
- [ ] 本地渲染（cards/FX/stems/typeset）落 `.generation.json`（无 AI 背景 `synthetic:false`）或 `derived-lineage.json`；lineage 的 synthetic 与 sidecar 一致（verifier check 14）。
- [ ] 每个引用（refs）记 basename+sha256；禁止把 8K（>15MiB/超尺寸）直接当 ref 回喂。
- [ ] 出包前清掉宿主路径（rendered HTML 的 `file:///home/vgpnk/...`、LEDGER out、lineage note、README 绝对路径）或明确放 internal 目录。

**B. 合成媒体披露（每平台）**
- [ ] `media metadata --generated` 对每平台从最终 cut+cover sidecars 生成 `synthetic_media`（`declared:true`，含 `assets[]` 与 `synthetic_media` check；dedupe；仅 `assets/` 源一次）。
- [ ] YouTube：`status.containsSyntheticMedia=true`（API 传 `--synthetic-media true`）；Studio **Details → Show more → AI use = Yes**；发布后人工读回。
- [ ] Vimeo：web **Content → 主框 + Audio + Visuals**；API 只读 `metadata.ai_content`，metadata 保留 `operator_required`。
- [ ] TikTok：Studio web `AI-generated content` 开关（`[data-e2e="aigc_container"]`）；inbox 路径无 `post_info`，不要依赖字段。
- [ ] X：composer **Content Disclosures → Made with AI** + 正文保留 AI 声明；按账号 tier 校验 512MB/20min（v3 X 为 1080×1920，lunar 实测 720p fallback 才过 512MB）。
- [ ] Pornhub（若纳入）：先解决 verified creator/Model Program 资格、18 U.S.C. §2257、performer ID/release；上传表单选 AI 自声明；封面必须取自成片帧（平台规则），不得独立生成封面。
- [ ] Spotify：distributor 侧填 AI credits（若 distributor 支持）；`release.json`/`release.csv` 加本地 `ai_disclosure`/credits 字段与 `NOTICE`。
- [ ] 所有公开描述逐条检查 “Every image / video shot / sound effect” 等全称措辞与 sidecar 实际一致；end slate 补 sound effects，改 “GENERATED WITH AI; ASSEMBLED AND TYPESET LOCALLY”。
- [ ] end slate cast/credits 与成片一致：移除未出场 MIRA 或注明 blueprint；`VOICES` 列全 DAWN/HALCYON/KORVUS（+NARRATOR）；加真人署名（human departments first）。

**C. G1 / 品牌 / Canon**
- [ ] 单源 `scripts/lint_g1.py`（或等价）扩词表：G1a 加 `xbox|nintendo|steam deck|dualshock|ds4|ds5|microsoft|valve|hal-?9\b|halcyon-9`；G1b 加 `2001: a space odyssey|kubrick`；G7 退役词 `daisy bell|star[ -]child|star-agent`；扫描范围扩至**文件名、output.name、SHA256SUMS、manifest、README、bible（分级）、docs/leads、all prompt fields、参考文献名、OCR 文本**。
- [ ] 公共交付面（metadata/descriptions/cards/release/README 公开段）G1a/G7 违例 0；`manifest.json` 不存原始 banned pattern（只存 hash 或引用 verifier）。
- [ ] 改文件名 `sfx-v3-10-star-child-tone.*`（及 sidecar/LEDGER/SHA256SUMS/README）为中性名（如 `sfx-v3-10-crystalline-tone`），v4 不再新增退役名。
- [ ] 内部 docs/leads、docs/recon* 与公开包分离（或加 `INTERNAL — NOT FOR DISTRIBUTION` 声明），否则全包 G1 永不可能为 0（当前 44 文件命中）。
- [ ] 两张 G1b 提示词（`v3-04` Kubrick、`v3-07` 2001）在 v4 重生成时移除；sidecar 保留历史则标注 internal。
- [ ] 每张图 OCR text-free；每屏逐项过 §2.4 禁项（面键/孔阵/双色/LED/横向手柄剪影/分段环/镀铬裂纹/真实地标）。

**D. Legal / 时效**
- [ ] **2026-12-31 前**锁定全部 v4 VO 与每角色声纹参考包；写 `work/dawn/v4/vo/manifest.json`；向 AMR 请求 Infinity 替换 voice ID（`operator_required`）；承认 BytePlus 不能覆盖全 cast。
- [ ] 商用/ merch/STL/付费分发前取得：trade-dress + design-patent + trademark clearance memo；title clearance opinion；否则切 fallback 标题 `DAWN OF THE AGENTS`（片内保留全标题按停止门）。把 memo 存入 `out/.../legal/` 或 `evidence/`。
- [ ] billing line 逐字/等价出现在 README、poster、end slate、各平台描述：“Synthetic media… Monolith-1 is an original design, not affiliated with or endorsed by any console manufacturer.”
- [ ] 加 `NOTICE`：repo MIT（代码）；字体 SIL OFL 1.1（若分发 TTF 附 OFL.txt）；模型/服务条款与生成内容权利 operator_required；第三方商标归属声明。
- [ ] 重新生成 upload 干跑前先修 repo `platforms/*.json` + `common.py` operator_step（当前旧文案会被 v4 继承）。

---

## 10. 证据命令摘录（可复跑）

```sh
PKG=out/dawn-of-the-planet-of-the-agents
find $PKG -name '*.generation.json' | wc -l                          # 86
jq '[.[]?]' /dev/null 2>/dev/null; python3 <sidecar-audit>            # synthetic true:80 false:6; sha mismatch 0
jq -r '.trailers["deliverables/youtube/video/dawn-trailer-v3-1080p.mp4"].sources[]|[.path,.synthetic]|@tsv' $PKG/reports/derived-lineage.json  # 26 sources: 18 true, 8 false
rg -P -ino '(?i)(?<![A-Za-z0-9])(sony|playstation|ps5|dualsense|planet of the apes|golden gate|hal ?9000)(?![A-Za-z0-9])' \
  $PKG/README.md $PKG/DAWN_DIRECTION_BIBLE.md $PKG/manifest.json $PKG/assets/descriptions
# → bible L25/L160 Planet of the Apes; manifest L9 regex literal; README/metadata 0
rg -P -il '(?i)(?<![A-Za-z0-9])(sony|playstation|ps5|dualsense|planet of the apes|golden gate|hal ?9000)(?![A-Za-z0-9])' $PKG | wc -l   # 44
rg -l '/home/vgpnk' $PKG | wc -l                                     # 56
rg -n -i 'star[ -]child' $PKG/README.md $PKG/assets/v3/audio/sfx-v3-10-star-child-tone.wav.generation.json $PKG/SHA256SUMS
rg -n 'No upload of a generated asset|Attributes|app-only|No documented UI toggle' README.md docs/ 2>/dev/null
pacman -Q ttf-jetbrains-mono-nerd                                     # 3.5.1-2
fc-scan --format '%{family}\n%{fontversion}\n' /usr/share/fonts/TTF/JetBrainsMonoNLNerdFontMono-Regular.ttf  # ...150994
```

*本 lane 未做任何编辑；以上修订项留给 v4 文档/流水线 owner。*
