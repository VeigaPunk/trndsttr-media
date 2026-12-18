# 26 — verify_dawn_v2 审查与 v4 verification harness 设计

Lane: `ReconVerificationV4`｜Date: 2026-12-18｜范围: 只读审查 `out/dawn-of-the-planet-of-the-agents/reports/verify_dawn_v2.py`、`verify-expect-v3.json`、产出包与平台/媒体 CLI 行为；全部写入仅在 `/fast/scratch/dawn-v4/`。
证据标签: **MEASURED**＝本 lane 实跑/实测；**SOURCE**＝仓库/报告/代码原文；**INFERENCE**＝判断或建议。

## 1. Findings first（结论）

- **MEASURED** 现有 harness 能在外部目录完整跑通：`verify_dawn_v2.py --emit-dir /fast/scratch/dawn-v4/tmp/verify` 退出 `0`，`14/14 PASS`，耗时 `25.80s`；86/86 sidecars、130 个媒体 ffprobe、4 trailers、8 covers、OCR 46/46、new coverage 102/102。没有修改 `out/...` 的 manifest/SHA256SUMS/verification（mtime 保持 `2026-12-18 01:20`）。
- **MEASURED** 它验证的是一个 **v2/v3 POC 包**，不是 v4：当前包 13 个视频全部 `<=1920x1080`（30fps/24fps），最高图像为 `6656x9984` 海报（5 个文件）；`work/dawn/v4/` 为空；没有 180h、没有 4K 视频交付、没有 v4 新模型资产、没有 OpenTV 多项目/分集。
- **SOURCE** 核心缺口：expect 文件硬编码 v3 文件名/glob/尺寸（`verify-expect-v3.json:6-213`）；`check_v3_assets` 只检查 expect 已列出的字段（`verify_dawn_v2.py:1275-1327`）；没有 180h ledger、集/季/章节一致性、G4/G5/G6 质量阈值、OpenTV 内容检查、4K/8K 原生-vs-upscale 溯源、视频动作/冻结检测。
- **SOURCE + INFERENCE** 最危险的“假通过”路径：
  1. `discover_trailer_mix()` 永远返回 `final: True`，找不到显式 mix 时回退到 trailer 音频流（`verify_dawn_v2.py:663-678`）；`run_loudness()` 只验证输出 `kind == "media-loudness"`，不校验 `-14±1 LUFS` / `TP <= -1 dBTP` / LRA（`:681-700`）。
  2. `check_coverage()` 汇总 `lineage_unresolved` 但**不判失败**；新生成资产可用 lineage 代替 sidecar；`synthetic:false` 的本地渲染只需 lineage reason（`:1620-1670`）。
  3. `discover_trailers()` 第一轮把 `deliverables/*/video/*` 的**所有视频**都当 trailer；`shot-` 排除只在第二轮（`:483-504`）。未来 v4 若把分集/镜头放进 `deliverables/.../video/`，会误跑 `media verify/plan` 甚至误判。
  4. `--skip-trailers` 时 `summary.ok=false`，但 `main()` 因 `checks_ok` 为真仍返回退出码 `0`（`:2070-2071`）；`--allow-missing` 直接容错整个 `v3_assets_present_probed` check（`:2072-2075`）。
  5. tesseract 不存在时 `--ocr auto` 返回 `ok:true, skipped`（`:1521-1524`）；`--finalize` 也不要求 `--ocr require`。
  6. `--emit-dir <target 自身>`：`emit_dir != root` 为假，绕过“必须外部输出”的检查（`:1754-1755`）。
- **SOURCE** 现有包中真实存在的 provenance 缺口：VO sidecar `vo-dawn-no-v3.mp3.generation.json` 只有 `prompt/duration_seconds/seed:null`，没有 `voice` / `voiceSettings`；本地 FX 只有 lineage、没有 sidecar（`assets/v3/fx/white-room-1080p24.mp4`）；3D sidecar 的 `request.prompt` 为空字符串。这些在 v3 被接受，但 v4 必须成为硬门槛。
- **INFERENCE** v4 harness 应 fork 为 `reports/verify_dawn_v4.py`（保留 checks 1–14 的 id 或在报告中标记 legacy），新增配置驱动 expect v4、saga ledger、质量/分辨率/动作/音频/OpenTV/checksum 校验，并采用 sha+mtime 缓存与有界并发；否则 180h 规模下固定 120/180/300s 超时和重复全树哈希会成为瓶颈。

## 2. Empirical evidence / commands / output

### 2.1 本次运行（MEASURED）
```bash
mkdir -p /fast/scratch/dawn-v4/tmp/verify /fast/scratch/dawn-v4/tmp/verify-tmp
TMPDIR=/fast/scratch/dawn-v4/tmp/verify-tmp \
python3 out/dawn-of-the-planet-of-the-agents/reports/verify_dawn_v2.py \
  --emit-dir /fast/scratch/dawn-v4/tmp/verify \
  --json /fast/scratch/dawn-v4/tmp/verify/full.json \
  > /fast/scratch/dawn-v4/tmp/verify/run.log 2>&1
echo "EXIT=$?"
```
- 结果：`EXIT=0`，`overall: OK`，14/14 PASS，耗时 `25.80s`。
- `reports/verification.json`（emitted）: `generated_at: 2026-12-18T16:43:23Z`；`checks_passed=14`，`checks_failed=[]`，`checks_pending=[]`；`sidecars: 86/86`；`media_probed=130`；`trailers_found=4`；`covers_found=8`；`provenance_warnings=2`（G1b：`v3-04-halcyon-kling` 的 `kubrick`、`v3-07-stargate-seedance` 的 `2001`）；`ocr_lines_passed=46/46`；`new_files=102`，`new_covered=102`，`legacy_uncovered=0`。
- `media_cli`: 4 trailers 均 probe/verify/plan=true；8 covers 均 probe/target=true；`loudness` 为 `-14.0 LUFS / LRA 7.9 LU / true_peak -2.5 dBFS`（source=`trailer_audio_stream`，非显式 mix 文件）。
- 输出文件（全部在 scratch）: `manifest.json` 122,225 B（132 assets），`reports/verification.json` 360,248 B，`SHA256SUMS` 43,007 B；目标包 `manifest.json` 仍为 `Dec 18 01:20` 122,256 B。
- 注意（并发环境观测）：运行后目标树在 `13:44:36` 出现 `reports/__pycache__/verify_dawn_v2.cpython-314.pyc`（396 个文件；非本 lane 写入，本 lane 只写了 `/fast/scratch`）；该 `.pyc` 未被旧 `SHA256SUMS` 收录。v4 finalize 前需要清点临时/缓存文件。

### 2.2 当前包资产画像（MEASURED，来自 emitted `full.json` 与 `manifest.json`）
- 视频分辨率：`(1920,1080)=11`，`(1080,1920)=2`；fps：`30/1=8`，`24/1=5`；没有 4K 视频。
- 图像：`>=3840` 宽有 22 张（含 17 张 3840×2160、5 张 6656×9984）；`long edge >=7680` 有 5 张（poster v3 的 png/jpg/web）。
- 音频：`(48000,2)=32`，`(44100,1)=19`，`(44100,2)=12`，`(48000,1)=1`；manifest 中共 132 assets（audio 64 / image 53 / video 13 / 3d 1 / zip 1）。
- OpenTV（`.venv/bin/media opentv inspect ... --json`，MEASURED）：`kind=opentv-inspect`，`assetCount=1`，`missingAssets=[]`，`finalVideo=assets/videos/final.mp4`，`outputVideos=["assets/videos/final.mp4","final.mp4"]`；`reports/opentv-export.json` 记录 export `ok:true`、video sha `c07e7e9e...`、`1920x1080/104.2s/191812834 B`；包内只有 1 个 `opentv/dawn-trailer-v3.opentv.zip`（383 MB）。
- 平台配置（SOURCE `platforms/*.json`）：YouTube clip `1920x1080`, `max_seconds=43200`；Vimeo `1920x1080`, `max_seconds=86400`；TikTok `1080x1920`, `max_seconds=600`；X `1080x1920`；YouTube cover `3840x2160 ≤50MiB`；TikTok cover `1080x1920`；X cover `≤5MB`。
- 媒体 CLI（SOURCE `src/trndsttr_media/media.py:796-865`）：`verify_probe` 只检查 stream/codec/pix_fmt/container/size/max_duration，**不检查分辨率**；因此平台 verify 不能代替 4K/8K 检查。

## 3. verify_dawn_v2.py 已检查 14 项（逐项矩阵）

| # | id | 实际检查（SOURCE 行号） | v3 实测 | v4 关键缺口 |
|---|---|---|---|---|
| 1 | `sidecars_sha256_bytes_synthetic` | 所有 `*.generation.json` 的 schema=1、synthetic bool、kind、output.name/sha/bytes、reference sha warning、request.prompt G1a（`:171-336`） | 86/86 | 不要求 provider/model/task/time/voice/seed/reference 绝对匹配；synthetic:false 可被 local-compose 绕过；不要求每个 generative 资产有 sidecar |
| 2 | `ffprobe_all_media` | `ffprobe` 全部 image/video/audio，记录首视频/首音频流（`:431-456`） | 130 | 无完整解码、帧数、VFR、多流、位深/HDR/色彩、字幕流；旋转后仍用原始 width/height |
| 3 | `final_trailer_media_cli` | `media probe/verify/plan` 对所有发现 trailer；probe/plan 只要求是 dict（`:595-658`） | 4/4 | 发现逻辑含非 trailer；不校验 plan checks/尺寸；不覆盖分集；平台 verify 无分辨率检查 |
| 4 | `cover_probe_and_platform_target` | `platforms/<id>.json` cover 尺寸/格式/max_bytes + cover sidecar synthetic/platform（`:544-594`） | 8/8 | 不含 v4 cover 目录（`assets/v4/covers`）；不检查 cover 版本/内容/共享复用/文本 OCR |
| 5 | `trailer_mix_loudness` | 对一个候选跑 `media loudness`，只校验 `kind=media-loudness`（`:663-700`） | PASS（-14.0） | 无 LUFS/TP/LRA 阈值；只测一个 trailer；mix 回退逻辑永远 final=true；不测 stems/OST/逐集 |
| 6 | `jetbrains_only_typography` | 全部 HTML 的 `--mono`/font-family/@font-face/禁字体 + fc-match/TTF + sidecar template sha link（`:714-953`） | 17 HTML，23 links | 不测 raster glyph/字幕 SRT/VTT/ASS/PDF/视频内嵌字；`title-band` 模板未禁；hardcoded host 字体路径；`unlinked_rendered_images` 只警告 |
| 7 | `public_text_clean` | 扫描 `assets/deliverables/timeline/release` 内 json/txt/srt/vtt/ass/csv/md 及任意 html；G1a/banned/CJK/PUA/font（`:833-910`） | 42 artifacts | 不扫根目录 `README.md`/`DAWN_DIRECTION_BIBLE.md`/`docs/`/`opentv/`/文件名；`HAL-9000`/`HAL_9000` 不被 `hal ?9000` 匹配；G1b 只警告 |
| 8 | `core_deliverables_present` | 只把 final_trailer / youtube_cover / poster / trailer_mix 设为 core；其余 optional 不失败（`:957-1073`） | PASS | 没有 180h/pilot/分集/OST/metadata/OpenTV 的 core 要求；mix 槽由 trailer 回退自动满足 |
| 9 | `poster_2x3_aspect` | 所有发现 poster 的 `|w/h-2/3|<=0.002`（`:1232-1236,1967+`） | 5 files | 只检查 aspect；无 8K 细节门槛/G5 lap50；`poster_paths` 硬编码 `dawn-poster-v3*` |
| 10 | `v3_assets_present_probed` | expect `v3_assets` 20 行：glob/path、min/max_count、width/height/min_width/fps/duration/codec/audio/max_bytes（`:1275-1327`） | 20/20 | 全部 v3 硬编码；不查 v4 新资产；不查 decode/craft/bit depth/upscale；`required:false` 失败只 WARN |
| 11 | `spatial_artifacts` | `assets/3d|world|spatial` GLB/ZIP/PLY/SPZ sniff + sidecar + status 一致性（`:1333-1405`） | 3 files / glb=1 | status 缺失时 `{}` 可意外 consistent；不校验 GLB buffer/accessor/纹理/三角形；不要求 world；`synthetic:false` spatial 严格失败 |
| 12 | `digital_silence_beat` | 3 个硬编码 v3 窗口：ffmpeg silencedetect + astats inner peak + optional next_onset_by（`:1413-1471`） | 1.551/1.552/1.91s | 时间点硬编码；无单元/逐集；不验证 “No.” 语音/相对 bed +10 LU；无每 stem 检查；固定 300s 超时 |
| 13 | `title_card_ocr` | 8 个硬编码 v3 card/cover metrics crop + tesseract psm7/6/11 + 阈值 sweep（`:1478-1567`） | 46/46 | 不覆盖 v4 新卡/视频帧；无 `--ocr require` 强制；缺失 metrics 会直接抛异常；仅文本，不检查字体/排版/重叠/对比度；tesseract 缺失 auto 跳过 |
| 14 | `new_file_sidecar_coverage` | 相对 baseline-v1 的新/变更媒体、spatial、zip 必须有 sidecar 或 lineage；required globs；synthetic globs（`:1573-1670`） | 102/102 | lineage 可替代侧车；`lineage_unresolved` 不失败；baseline 仍是 v1；不扫 JSON/HTML/报告；`fnmatch` 的 `*` 跨 `/`；不验证 manifest/SHA256SUMS |

## 4. v4 缺口与 fragile assumptions（按主题）

### 4.1 4K/8K 与质量
- **SOURCE** 没有任何“4K/8K 必须存在”的行：expect 最高视频要求为 `1920x1080@30`/`1920x1080@24`（`verify-expect-v3.json:11-20,89-99`）；图像 `min_width=6000` 只用于 v3 poster（`:124-135`），不是 8K 细节检查。
- **SOURCE** bible G5 要求 pinned 4-neighbour Laplacian@50%：hero ≥35、poster ≥25；v3 poster 实测 22.5（FAIL），但 harness 仍 PASS 因为完全不测 G5/G4。4K/8K 不检查 bit depth、pix_fmt、color primaries/transfer/space、HDR 声明、10-bit 母版。
- **INFERENCE** AMR 视频上限 1080p（bible §9.2）；v4 若交付“4K 视频”必须标记为 post-upscale，harness 要校验 `source=1920x1080` + `upscale` 证据，并禁止 `native 4K / 70mm / IMAX` 公共文案。图像 8K 要同时检查精确目标尺寸、原生/放大、G5 与“8K vs 4K detail”比较。

### 4.2 新资产 / 新模型 / 命名
- **SOURCE** `poster_paths`、`discover_covers`、`lineage_required_globs` 只识别 v3/covers/v3/cards 路径（`:1232-1236,507-529`；expect `:306-324`）；v4 的 `assets/v4/...` 不在默认发现范围。
- **SOURCE** sidecar 不校验 model 白名单或模型参数完整性；语音/音乐/SFX 的 `voice`、`voiceSettings`、`seed`、`loop`、`promptInfluence` 不在 schema 强制项；`request.prompt` 对 3D 可以是空串；reference 按 basename 取 `matches[0]`，存在同名歧义（`:239-278`）。
- **INFERENCE** v4 expect 必须把新模型（`gpt-image-2.6-flare`、`seedream-5.5/5.0-pro/5.0/flash`、`nano-banana-2/2-lite/3`、`doubao-seedance-2-6-261215`、`seedance-2-5`、`wan3.0-video/prime`、`happywan/prime`、`wan-2.7`、`kling-4.5-preview`、`magi-2`、`seed-audio-1.5`、`byteplus-tts-2`、`elevenlabs-v3/music-v2/sound-v3`、`tripo-3.0`、`hy-3d-3.6`、`worldlabs-atlas`）作为可配置 allowlist/路由表，并按 kind 强制必填 provenance 字段。

### 4.3 180 小时 / 分集 / 章节
- **SOURCE** 当前 harness 不知道 15 Ages × 12 episodes × 60min = 648,000s；没有读取分集 ledger、没有集数/时长求和、没有 YouTube 15×12h（≤43200s）、Vimeo 8 段（≤86400s）、TikTok ≤600s 的分段约束校验；`discover_deliverables` 不要求metadata/chapters/转场；`timeline` 只检查文件存在（`:1030-1036`）。
- **SOURCE** manifest 硬编码 `schema_version: 2` 与 `statement: "POC package only; the 180-hour saga is blueprint, not rendered."`（`:1102-1108`）；v4 即使产出分集，manifest 仍写错误声明。
- **INFERENCE** v4 必须同时支持两种合法状态：`blueprint`（诚实声明未渲染）或 `produced`（文件+ledger 对得上）；绝不能用“文件缺失但 statement 说完成”通过。metadata JSON 的 `synthetic_media.declared`、chapters（首章 00:00、间隔 ≥10s）、tags/标题长度要进硬检查。

### 4.4 Motion shots
- **SOURCE** 只检查 `assets/v3/shots/*.mp4` 至少 2 个、1920×1080、24fps、5–15s（expect `:88-99`）；不检查是否真正运动、是否解码全片、是否有冻结/黑帧、声轨策略、shot 是否进入 timeline、required beats（reveal orbit/hand-over-ring/bridge 等）是否覆盖。v3 实际只有 2 个生成 shot（`v3-04`, `v3-07`）加 2 个本地 FX（bible §11.2）。
- **INFERENCE** v4 需要 `motion_shots` 行 + 帧差/冻结/黑帧/帧数/sidecar 参考图/时间线 linkage 检查；逐集/预告中出现的每个 source shot 都必须存在且有 sidecar 或 lineage。

### 4.5 Sidecars / lineage
- **SOURCE** `validate_sidecars()` 计算了 `assets_without_sidecar` 但只是返回字段（`:321-333`）；不失败。check 14 把一个 sidecar 无效的 generative 文件用 lineage 合法化；`lineage_unresolved` 仅展示。`_sidecar_valid()` 只要求 schema/synthetic bool/sha/name/kind（`:1573-1584`）。
- **INFERENCE** v4 要区分“生成资产”（必须 sibling sidecar）与“本地派生”（lineage 允许但需 `synthetic:false` + reason + tool + 输入 hashes）；lineage 必须 `unresolved == []`；G8 的 disclosure 以 sidecar `synthetic:true`（本地渲染明确标注 `synthetic:false reason`）统一校验，并与 metadata `synthetic_media.declared` 对齐。

### 4.6 Brand / font
- **SOURCE** `BANNED_RE` 只有 `sony|playstation|ps5|dualsense|planet of the apes|golden gate|hal ?9000`（`:71-73`）；`HAL-9000`/`HAL_9000` 不命中，未覆盖全部 console/manufacturer 产品词与变体；`audit_text_artifacts()` 只扫部分目录（`:833-870`），根 README/bible/docs/OpenTV 内部 JSON/文件名不进入；bible 已承认有 2 处 pre-existing G1a 字符串（`reports/p-final-report.md`）。
- **SOURCE** G3 只查 template CSS/HTML 与 JSON font 字段；不检查 `title-band` 模板（bible §4 要求任何 release cover `template=title-band` 失败）、SRT/VTT/ASS 样式、视频烧录字幕/生成帧中的字体；`--ocr auto` 在无 tesseract 时静默通过。`JETBRAINS_TTF_GLOB` 硬编码 `/usr/share/fonts/TTF/...`。

### 4.7 Audio
- **SOURCE** 未对 `integrated_lufs`、`true_peak_dbfs`、`loudness_range_lu` 做任何阈值断言；只测一个 `youtube` trailer；不测 Vimeo/TikTok/X 副本、OST FLAC/MP4、stems；不查 48k/24bit/声道/削波/音频-视频 sync；不检查 “No.” +10 LU、heartbeat 38Hz 52→40bpm；silence 只测 v3 三窗口且仅看 silence_end ≤ onset（没有验证之后确实有人声/能量）。`discover_trailer_mix` 可误选任意首个匹配文件。
- **SOURCE** 语音 sidecar 缺少 voice/settings/seed（实测 `vo-dawn-no-v3.mp3.generation.json` request 只有 prompt/duration_seconds/seed:null）；bible §7 要求外部 manifest 保存这些参数，harness 不检查外部 manifest。
- **INFERENCE** `media loudness` 的 `result.note` 明确“measurement only; no platform loudness target is asserted”，所以 v4 阈值必须由 harness 配置文件给出并显式失败。

### 4.8 OpenTV
- **SOURCE** 只把 `opentv/*` 当作 optional 存在槽位（`:1040-1041`）与 coverage zip；不运行 `media opentv inspect/verify`，不检查 zip 成员完整性、`missingAssets`、`finalVideo`、project name/aspectRatio、final video hash 与 trailer 一致性、品牌文本；当前单一 zip 的手工检查只记在 `reports/opentv-export.json`。`discover_deliverables` 不会为 180h/分集导出建立 expected 集合。

### 4.9 Harness fragile assumptions（附行号）
- 退出码/汇总不一致、`--allow-missing` 过宽（`:2070-2075`）；`--emit-dir == root` 绕过 guard（`:1754`）；`--finalize` 非原子写；`write_outputs` 逐文件无锁，文件消失时静默跳过（`:1210-1213`）。
- `ffprobe_json()` 每次重新 probe，`check_v3_assets` 重复 probe；`_sha()` 用可变默认 dict 缓存（`:1244`），`write_outputs` 再次全树 hashing；`run_cmd` 固定 120/180/300s 超时对 12h 文件/长音频不足。
- `expect` 默认 `verify-expect-v3.json`、baseline 默认 `baseline-files-v1.json`（`:1727-1728`），v4 不改参数会拿 v3 规则给 v4 判 PASS。
- 文本扫描范围/文件名、根目录 docs、OpenTV zip 内部、`__pycache__`、`TMPDIR`（`expect.tmp_dir=null` 时 `TemporaryDirectory` 走系统临时目录，除非外部设 `TMPDIR`）。
- `status` 缺失时 spatial 可偶然 consistent；`check_coverage` 中 `fnmatch` 与 `rglob` 均不限制根；并发写入没有 before/after 快照。

## 5. v4 verification harness 扩展设计（exact checks & pass criteria）

**形态（INFERENCE）**：`reports/verify_dawn_v4.py` + `reports/verify-expect-v4.json` + `reports/saga-ledger.json` + `reports/quality-report.json` + `reports/opentv-export.json`（多导出数组或 per-project 文件）。保留旧 v2 输出供对照；`--expect` 必填或默认 v4；写盘只在外部 `--emit-dir` 或显式 `--finalize`（root 内只允许 finalize，原子 tmp+rename）。运行：
```bash
python3 reports/verify_dawn_v4.py <TARGET> --repo <REPO> \
  --expect reports/verify-expect-v4.json --baseline reports/baseline-files-v3.json \
  --emit-dir /fast/scratch/dawn-v4/tmp/verify-v4 --ocr require --strict --jobs 4
```
**退出码/通过标准**：`0` = 所有 required 检查 PASS 且无 pending；`1` = 任一 required FAIL；`2` = 用法/IO；`3` = 仅 `--preview` 且有 pending（`summary.ok` 必须等于 `exit==0`；final 禁止 pending）。`--allow-missing` 删除或只允许 expect 明确标 `optional:true` 的单个 slot，不能容错整个 check。

### 5.1 `verify-expect-v4.json` 最小结构（配置驱动，禁止硬编码 v3）
```json
{"schema_version": 4, "allowed_models": ["gpt-image-2.6-flare", "nano-banana-3", "..."],
 "tiers": [{"id":"hero_4k_16x9","glob":"assets/v4/heroes/*.png","dim":[3840,2160],"exact":true,"native_required":false,"craft_g5":"hero"}],
 "saga": {"ledger":"reports/saga-ledger.json","ages":15,"episodes_per_age":12,"episode_seconds":3600,"chunk_limits":{"youtube":43200,"vimeo":86400,"tiktok":600}},
 "motion_shots": [{"id":"v4-01","required":true,"glob":"assets/v4/shots/v4-01-*.mp4","duration":[3,45],"fps":24,"audio":false}],
 "audio": [{"id":"trailer_mix","glob":"deliverables/youtube/audio/*mix*.wav","integrated_lufs":[-15,-13],"true_peak_max":-1,"sample_rate":48000,"channels":2,"silence_before_no":[1.5,-70,-80],"no_over_bed_lu":10}],
 "opentv": [{"id":"trailer","zip":"opentv/*.opentv.zip","source":"deliverables/youtube/video/*trailer*.mp4","platform":"youtube"}],
 "craft": {"lap50_hero_min":35,"lap50_poster_min":25,"g2_approval_required":true}}
```
每一行必须能按路径/glob 精确定位；`required` 默认 `true`；`required:false` 只给 WARN，不计入 PASS 数。

### 5.2 V4 checks（id / method / pass criteria）

| id | 检查方法 | 通过标准（全部满足） |
|---|---|---|
| `v4_cli_contract` | 参数/写盘 guard、快照开始/结束 stat+hash、report schema | emit-dir 必须严格 outside root 且 != root；final 不允许 pending；开始/结束树快照一致；`summary.ok == (exit==0)`；environment 记录 ffmpeg/ffprobe/media/tesseract/python 版本与 `--expect/--baseline` 绝对路径 |
| `v4_checksums_manifest` | `SHA256SUMS` 逐行校验 + manifest assets 对比 + 自检 verification | 所有 listed 文件 sha 匹配；target 内除临时文件外无未列入文件；manifest `{sha256,bytes}` 与实测一致；`reports/verification.json` 为本次运行产物且 sha 写入 manifest；无 `__pycache__`/`.partial` |
| `v4_sidecars_provenance` | 每个新生成媒体/spatial 校验 sibling sidecar；本地派生校验 lineage | sidecar：schema 1/2、`kind` 合法、`synthetic` bool、`provider/model` 非空、`output.name/sha256/bytes/dims/duration` 与 ffprobe 一致（duration ±0.1s）；非 local 必须 `provider_task_id/started_at/finished_at`；prompt 非空；reference 精确相对路径存在且 sha 匹配（basename 歧义 FAIL）；voice/settings/seed、music instrumental、sfx loop/duration/promptInfluence、upscale `{source_path,source_sha256,method}` 按 kind 必填；生成资产缺 sidecar FAIL；本地派生允许 lineage 但须 `synthetic:false`+`reason`+`tool`+全源 sha，`lineage.unresolved==[]`；G1a prompt 0 hit |
| `v4_media_integrity` | 全媒体 ffprobe（多流）+ 解码验证 | ffprobe exit 0；≥1 媒体流；≤1h 文件 `ffmpeg -v error -xerror -i F -map 0 -f null -` exit 0；>1h 文件按 10%/50%/90% 窗口解码 + packet/frame count；`format.duration` 与 video/audio 差 ≤0.1s；`nb_frames` 存在时与 `round(duration*fps)` 差 ≤2；`r_frame_rate` 与 `avg_frame_rate` 差 ≤0.001（或显式声明 VFR）；非预期交错/旋转错误 FAIL；记录 color_space/primaries/transfer/range/bit_depth |
| `v4_resolution_tiers` | expect `tiers` 逐行精确匹配；upscale/HDR/claim 校验 | 每行 `dim` 精确匹配（4K UHD=3840×2160；8K 2:3=6656×9984；8K 16:9=7680×4320 或行内声明的目标）；aspect 误差 ≤0.002；图片 bit depth/色彩符合行；声称 4K 视频必须 3840×2160 且 sidecar/lineage 有 `upscale.source` 1920×1080+method；声称 native/70mm/IMAX 或 8K 但无 `native:true` 证据 FAIL；HDR 声明必须有非 SDR 色彩元数据 |
| `v4_craft_g4_g5` | 对 required hero/poster 重算 pinned 4-neighbour Laplacian@50%（ImageMagick 命令见 bible §5）；G4 black/hue；校验 `quality-report.json` | 8-bit gray lap50：hero ≥35、poster ≥25；void-native 用 masked SD；G4 黑位 ≥8%/HALCYON ≥45%，teal/amber hue 同时 >2% FAIL；8K 被营销时 lap50(8K) ≥ lap50(4K 同构图)；G2/G7 人工审批文件按 asset sha256 匹配且 sha 变更后审批失效；缺失指标/过期审批 FAIL |
| `v4_saga_ledger` | 读取 `reports/saga-ledger.json` 并对照文件/produced 状态 | `ages=15`、每 Age `episodes_per_age=12`、`episodes_total=180`、每集 3600s±0.5s、总和 `648000s`；集 ID 唯一（S01E01..S15E12）；每集 12 cues×300s；`status=produced` 的文件必须存在、duration 与 ledger 差 ≤0.5s、sha 唯一、平台分段不超过 `max_seconds`（YT 43200/Vimeo 86400/TikTok 600）；`status=blueprint` 时 manifest/README 不得出现“rendered/complete 180h”声明；有 180h 完成声明则 180/180 必须 produced；pilot 若 produced 需 3600s+12 cues+完整音频/4K-or-upscale 证据 |
| `v4_deliverables_platform` | 按 expect 明确列出 trailer/每平台视频/cover/metadata/OST；每项跑 `media verify --platform`（不是只要求 dict） | expect 中 required 文件全部存在且 sha 与 manifest 一致；`media verify` exit 0 且 `ok:true`、全部 checks 无 FAIL；`probe/plan` parsed 含预期尺寸/action；每平台 metadata JSON 可解析、`platform` 与目录一致、`synthetic_media.declared:true`（youtube/vimeo/tiktok/x）、chapters 首章 00:00 且间隔 ≥10s（平台规定豁免除外）、title/description/tags 在 profile 限制内；cover 精确匹配 `platforms/<id>.json generation.targets.cover` 的 dims/format/max_bytes 且有 synthetic:true sidecar；同源副本（youtube/vimeo、tiktok/x）sha 相等或列明独立编码差异 |
| `v4_motion_shots` | expect `motion_shots` 逐行：ffprobe + 解码 + frame-diff/blackdetect/freezedetect + sidecar + timeline linkage | 文件存在、时长在行区间且与 sidecar ±0.1s、fps 精确 ±0.01、宽高/编码/ pix_fmt/progressive 符合；全片解码 exit 0，`nb_frames` 差 ≤2；无未授权音频（audio:false 时必须无音轨或 `audio_policy` 声明）；黑段 ≤0.5s、冻结段 ≤0.5s（除非行声明 hold 并在报告登记）；帧差/SSIM 证明运动（两端 SSIM <0.995 或非相同帧比例 >50%，motion shot 不得是静帧）；sidecar 的 model/prompt/task/references 合法；timeline 中 `src_in/src_out` 在 shot 时长内、required beat 至少出现一次 |
| `v4_audio_mastering_g6` | expect 每个 mix/OST/stem 跑 `media loudness` + 解码 + 时长/声道/位深 + 数字静默 + “No.”/heartbeat 测量 | master/OST：`-14±1 LUFS`、`true_peak_dbfs <= -1.0`（MP4 以 AAC 编码后结果为准）、LRA 在行范围；dialogue stem `-16±1 LUFS`；stems WAV `48000Hz`/期望声道/24-bit，时长=timeline±0.05s，全片解码 0 error，无削波；每个要求的 stem 与 master 在 “No.” 前窗口存在 ≥1.5s 的 ≤-70dBFS 静默且 inner peak ≤-80dB（或行配置）；silence end 与 EDL “No.” onset 差 ≤0.05s；“No.” 窗口比 preceding bed ≥+10 LU；heartbeat 频谱峰 38±2Hz，bpm 52→40±2；语音 sidecar/外部 manifest 含 voice/voiceSettings/seed；缺失或数值 NaN FAIL |
| `v4_opentv` | expect 每个 `opentv` 行：zip 完整性 + `media opentv inspect --json` + extract + `media opentv verify` + export 报告比对 | zip 存在、testzip()=None、必需成员 `project.json/assets-index.json/canvases/*.json` 存在；inspect exit 0、`kind=opentv-inspect`、`missingAssets==[]`、`assetCount>=1`、`finalVideo` 在 zip 内；视频提取后 ffprobe dims/duration/sha 与 expect/source trailer 匹配（或声明 upscale 变体）；`final.mp4` 与 `assets/videos/final.mp4` 双份 sha 相等；zip sha/bytes 与 `reports/opentv-export.json` 一致；project id/name/aspectRatio/kind 正确；zip 内所有文本成员 G1a 0 hit、无绝对宿主路径；`media opentv verify --platform <id> --asset final` exit 0 |
| `v4_brand_typography` | 全公共文本/文件名/OpenTV JSON/HTML/SRT/VTT/ASS/JSON + 字体环境 + 渲染模板 | 扩展 BANNED_RE（含 `hal[-_ ]?9000`、console/manufacturer 产品变体）；扫描根 README/bible/docs 公共文件、deliverables、assets/descriptions、metadata、timeline、release、opentv zip 内文本与文件名：G1a 0 hit；G1b 在公共文案/交付物 0 hit（sidecar 内部 prompt 可 WARN，可配置）；CJK/PUA 公共/片内 0；全部 HTML CSS `--mono` 仅 JetBrains、无 `@font-face`/fallback/禁字体；`template=title-band` FAIL；SRT/VTT/ASS 字体仅 JetBrains；模板与所有渲染 sidecar 的 sha/template link 全部解析且 `font_ok=true`；`fc-match` 与 16 TTF 通过；OCR 必须用 `--ocr require` 且 metrics viewport 与图像尺寸一致（不一致 FAIL）；`unlinked_rendered_images==[]` |
| `v4_timeline_cut` | 解析 `timeline/*.json` 与 `edl.json` 等价字段 | segments 按 in/out 排序且不重叠、总时长与 master/vertical duration 差 ≤0.05s；每个 source 文件存在且有 sidecar/lineage；src_in/src_out 不超出源时长；required beats/chapters 全部出现且时间升序；音轨事件在 ±0.05s 内有对应音频 onset/静默窗口；无未知 kind/source |
| `v4_spatial_world` | 扩展 check 11：GLB/ZIP/PLY/SPZ 完整解析 + status + 可选 world | status 文件必须存在且 schema 合法；`assets_produced`=实际文件数；`status=unavailable` iff 0；GLB 校验 chunk/buffer/accessor 长度、mesh/primitive/triangle 数 >0；sidecar kind/synthetic/task/sha 完整；`require_world:true` 时必须有 worldlabs-atlas 产物 + sidecar + status；`canon` 与 status 一致；缺失/无效 FAIL |
| `v4_coverage_lineage` | 相对冻结的 `baseline-files-v3.json` 逐文件 sha 对比；`lineage` 全量校验 | 新/变更的 COVERAGE_EXTS 全部有 sidecar 或合法 lineage；生成资产不得仅 lineage；lineage `unresolved==[]`、所有 sources 存在且 sha 匹配、sidecar/lineage synthetic 一致；扩展 required globs：`assets/v4/**`、`deliverables/**/*.mp4`、`deliverables/**/*.jpg|png`、`release/**`、`opentv/**/*.zip`、`assets/v4/**/*.glb|ply|spz`；legacy_uncovered 必须为 0（不再 warn） |
| `v4_performance_hygiene` | 运行时测速/超时/缓存 | 每个文件 sha 最多计算一次并缓存（key=path+mtime+size+sha，缓存放 scratch，不改 target）；ffprobe 结果按路径复用；`--jobs` 有界并行；超时按媒体时长缩放（如 `max(120, 2*duration)`）且超时 FAIL 而非静默跳过；临时文件只写 `$TMPDIR`（强制 `/fast/scratch/...`）；target 内不生成 pycache/临时文件 |

### 5.3 精确实现细节（INFERENCE）
- **基线**：在 v4 任何写入前冻结 `reports/baseline-files-v3.json`（至少包含当前 395 个文件的 COVERAGE_EXTS sha + manifest 132 assets 完整清单），不要覆盖 v1 baseline；v4 land 后把基线切换为 v3 快照。
- **渲染质量**：优先复用 `reports/critique-input.md` 的 D50/lap 方法，但 harness 必须自行重算或校验 `quality-report.json` 的指标文件 hash；人工 gates（G2 two-read、G7 story）用 `reports/quality-approvals.json` 绑定资产 sha256，任何重渲染使旧审批失效。
- **音频**：`media loudness` 只做测量；阈值全部由 `verify-expect-v4.json` 提供。对长文件（12h）不要整段重复跑 `silencedetect` 多次：按 EDL 窗口/关键区间切片测量，但 master 的 EBU R128 仍需对最终 AAC/MP4 完整测量并缓存。

## 6. Actionable recommendations（v4 production wave）

1. **先冻结基线 + 建 v4 规则文件**：在任何 v4 产物落盘前生成 `reports/baseline-files-v3.json`（运行快照 395 files / 132 assets 的 sha；清点并发产生的 `__pycache__` 后当前为 396 files），创建 `reports/verify-expect-v4.json`（新模型 allowlist、tiers、saga、motion_shots、audio、opentv、craft、public-text scope）；老 `verify_dawn_v2.py` 保留只作为历史对照。
2. **修 harness 再产 v4**：fork `verify_dawn_v4.py` 并先落地 6 个硬 bug 修复——退出码/pending 一致、emit-dir guard、原子写、`--ocr require`、lineage unresolved fail、生成资产强制 sidecar；随后加入 §5.2 的 checks。运行必须默认 `TMPDIR=/fast/scratch/...`。
3. **4K/8K 策略**：图像按 bible 用 `nano-banana-3` 等新模型 8K/4K 目标尺寸，但进入 `verify-expect-v4.json` 前先用 `opdomp_models`/dryRun 实测精确 dims；8K poster 必须重做 G5（v3 22.5 不够 ≥25）且 8K≥4K detail；视频保持 1080p 生成、4K 仅在 post-upscale 并记录 `upscale.source`，公共文案禁止 native 4K/70mm/IMAX。
4. **180h 诚实账本**：新建 `reports/saga-ledger.json`（15/180/648000s，pilot 以及对未渲染集标 `blueprint`）；driver 按 `status` 生成 manifest statement，禁止 POC 固定文案；v4 若只完成 pilot/预告，允许 blueprint 架构检查 PASS，但任何“完整 180h”公开声明必须被 ledger 否证并 FAIL。
5. **Motion shots 先规格化**：选定的每个 beat（reveal orbit、hand-over-ring、bridge、white room 等）在 expect 中有独立 row（model/duration/fps/audio policy/references），sidecar 写入 prompt/reference sha；`verify_dawn_v4.py` 做全片解码、冻结/黑帧检测、帧差运动评分、timeline linkage。
6. **音频 gate 前置到混音交付**：为 trailer/episode/OST/stems 配置每项 LUFS/TP/LRA/采样率/声道/位深阈值；所有 stem 与 master 测 “No.” 前 ≥1.5s ≤-70dBFS 数字静默、No. onset、+10 LU、38Hz/52→40bpm；语音 sidecar 或外部 `voice-manifest` 记录 voice/voiceSettings/seed（现有 v3 VO sidecar 缺失，v4 不得沿用）。
7. **OpenTV 纳入脚本 gate**：每个交付/每集导出 `.opentv.zip`，自动跑 `media opentv inspect --json`、提取并校验 `finalVideo` sha/duration、zip 完整性与 project JSON 品牌扫描；不要只检查 `opentv/*` 非空。
8. **公共文本/字体扩围**：修复 `BANNED_RE`（`HAL-9000` 等变体），把根 README/bible/docs 公共部分、deliverables metadata、SRT/VTT/ASS、OpenTV 内 JSON 纳入扫描；禁 `title-band`，OCR 强制 `--ocr require`；把 G1b 在公共营销文案中升为 FAIL、仅内部 sidecar 保留 WARN（operator 可配置）。
9. **性能与 180h 扩展**：采用分阶段 `--scope static|media|deep|release`、`--jobs`、sha/ffprobe 缓存、长文件窗口采样 + 全片 R128 缓存；禁止全树重复哈希；对 12h 分集使用分段验证报告汇总；先以当前 v3 包（25.8s）回归，再以 1 集 pilot（60min）压测超时与内存。
10. **验证顺序（INFERENCE）**：先跑 `v4_cli_contract`/`checksums`/`sidecars`/`brand_typography` → `resolution_tiers`/`craft`/`saga_ledger` → `media_integrity`/`motion_shots`/`audio`/`opentv` → 最后 `coverage_lineage` 与 `deliverables_platform`；任何 G1/G3/G5/G6 失败阻断对应资产发布，不因 optional 槽位或 `--allow-missing` 放行。
