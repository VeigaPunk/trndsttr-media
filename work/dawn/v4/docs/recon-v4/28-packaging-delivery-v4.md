# recon-v4 28 — 打包与交付审计 + DAWN v4 最终包设计

Lane `28-packaging-delivery-v4` · 2026-12-18 · 只读（无付费生成、无 upload、无安装）。临时文件仅在 `/fast/scratch/dawn-v4/tmp/28/`。
输入：`out/dawn-of-the-planet-of-the-agents/`（v2）、`work/dawn/drive-v2/`、`out/dawn-of-the-planet-of-the-agents/docs/recon-v2/32-delivery.md`、`work/dawn/drive/`（v1）。证据标签：`[MEASURED]` / `[SOURCE]` / `[INFERENCE]`。

## 1. 结论（findings first）

1. **v2 完整性基线通过** `[MEASURED]`：v2 包 395 files / 2,235,339,462 B；`SHA256SUMS` 394 行（含嵌套 `release/*/SHA256SUMS`），`sha256sum -c --quiet SHA256SUMS` rc=0；zip 2,232,934,997 B，sha256 `5c727790…a666c`，与 `drive-upload-receipt.json`、`.zip.sha256` 一致；`zipcheck` `members=395 sums=394 missing=0 extra=1(SHA256SUMS) bad=0`；OpenTV `inspect` `missingAssets=[]`。
2. **v2 仍有 6 类必须修的问题**：公开文档商标串漏检（Bible L25/L160 命中 G1a，但 manifest 报 `hard_ok:true`）；zip 非可复现（mtime 写入 zip 头，OpenTV `project.json` 含时间戳）；包内重复 379 MB（17.0%）+ OpenTV 内重复 191.8 MB（合计 25.5%）；`manifest.json` / `verification.json` 暴露宿主机绝对路径且 poster 标注 “8K 2:3 poster” 与 sidecar 诚实标签冲突；缺少真正 44.1k 母带（release manifest 的 input sha 在包内不存在），却带 4 个由 MP3 转出的 48k WAV 共 345.6 MB；v4 要求的 press kit / web provenance / 180h artifacts / LICENSE+OFL 在 v2 完全没有。
3. **v2 的 14 项检查全过 ≠ 文本合规全过** `[MEASURED]`：`audit_text_artifacts()` 的 `import_roots=("assets","deliverables","timeline","release")`，只扫 42 个 artifact，不扫根目录 `README.md`、`DAWN_DIRECTION_BIBLE.md`、`manifest.json`、`docs/`；`docs/leads/` 12 个文件含中文与品牌词（如 `180H_SAGA.md` brand=18 han=987、`PRODUCTION_RUNBOOK.md` brand=16 han=427）。v4 必须把 **public 包与 internal 文档物理分离**，并把品牌门禁扩到所有公开文本。
4. **工具链已够用且已实测** `[MEASURED]`：`WeasyPrint 70.0` 生成 PDF **逐字节确定性**（两次间隔 1.2 s 相同 sha，嵌入 JetBrainsMonoNL 子集）；`pandoc 3.11` 支持 HTML5 `--embed-resources` 与原生 `pptx` 输出；`LibreOffice 26.8.1.1` 可 `.fodp→.pptx`；`Chromium 155` 的 `--print-to-pdf` 非确定性（两次 sha 不同），仅用于 compose/截图；`pandoc` 和 LibreOffice 的 PPTX 也带当前时间戳（非确定性），需归一化或冻结产物。本 lane **无安装**。
5. **v4 设计取向**：公开交付树单一真源（canonical）；平台 `deliverables/` 与 `assets/` 不再互抄；PDF/HTML/JSON 从同一份 `data` 构建；`SHA256SUMS` 最后生成；zip 用 Python `zipfile` 固定 1980 时间戳 + 排序 + 按扩展名 stored/deflated + Zip64；所有 hash 链在 receipt/zip-check 收口，manifest 不包含自身或 SHA256SUMS 的 hash；`/fast` 仅放 <50 MB 的 recon 报告与校验 JSON，v4 暂存/打包全部在 `/home`（`/fast` 5.5G free/100% 满，`/home` 430G free）`[MEASURED]`。
6. **规模预算** `[INFERENCE]`：v2 2.235 GB；去掉重复/旧 WAV stems 可省约 0.72 GB；若 v4 有 4K 16:9 母版（2 份）+ 竖版 4K + 8K/4K 图 + press kit/web + OpenTV（2×4K），包约 3.5–6 GB，zip 将超过 4 GiB，必须 Zip64；ProRes/无损母带放 `work/dawn/v4/masters/` + 可选 Drive `MASTERS/` 独立归档，不塞进主 zip。

## 2. v2 审计事实（MEASURED，除注明外）

| 项 | 实测 |
|---|---|
| 树规模 | 395 files / 2,235,339,462 B（`du` 2.1G）；`assets` 924M、`deliverables` 598M、`opentv` 366M、`release` 243M、`docs` 2.6M |
| 空目录 | `assets/world/` 为空（zip 不含目录项，但树里有） |
| 侧车 | 86 个 `*.generation.json`：80 `synthetic:true`、6 `synthetic:false`（均为 title card/end-slate 的 local-compose）；provider：63 amr、23 local-compose；G1a 侧车 prompt 0，G1b 警告 2（v3-04/v3-07 prompt） |
| lineage | `reports/derived-lineage.json`：`derived=77`、`trailers=4`、`unresolved=0` |
| 嵌套校验 | `release/spotify-v3` 与 `release/youtube-v3` 的 `SHA256SUMS` 均 rc=0，且 hash 与 `work/dawn/v3/release/*-v3b` 相同 |
| 重复字节 | 包内重复 extras **379,021,043 B**（17.0%）：vimeo=youtube 191.8MB、x=tiktok 57.3MB、poster-bg 33.7MB、poster jpg 14.9MB、5 张 plates=stills ~57.9MB、covers/OST covers/recon 副本等；OpenTV 内 `final.mp4` 两份 **191.8MB**；合计 570.8MB / 25.5% |
| 无主母带 | release `.flac.manifest.json` 的 `input.sha256=b77fca01…`（44.1k/24bit master）不在包内；包内 4 个 `assets/v3/audio/stems/ost-0*.wav`（86,407,014 B ×4 = 345.6MB）lineage 写明源是 192kbps MP3（48k pcm_s24le），是旧 v2 轨道名的升采样转码，非 v3 OST 母带 |
| 公开文本泄漏 | `DAWN_DIRECTION_BIBLE.md:25`（`2001: A Space Odyssey × Dawn of the Planet of the Apes`）、`:160`（`"Planet of the Apes" is a studio franchise mark`）命中 G1a；manifest `brand_gate.hard_ok=true`；`docs/leads/*` 大量中文/品牌词；根 `README.md`、Bible、manifest 不在 text_audit |
| manifest | schema_version 2，122,256 B；含 4 个 `/home/vgpnk/...` 绝对路径；poster slot `label:"8K 2:3 poster"`，但 poster sidecar `honesty_label` 为 print-surrogate、`D_native 17.58 < 25`、明确 “NOT true 8K”；`reports.verification.sha256=beab4e2c…` 匹配当前文件；`reports.sha256sums` 只记 scope（正确） |
| verification.json | 360,248 B，14/14 checks；含多个 `/home/vgpnk/...` 绝对路径；`text_audit` 仅 42 artifacts；`environment.media_cli.path`、`target_root`、`expect/baseline` 绝对路径 |
| OpenTV | `opentv/dawn-trailer-v3.opentv.zip` 383,428,733 B，sha `7bd53184…`；5 entries 全为 `date_time=1980-01-01`，**但 `project.json`/`assets-index.json`/canvas 含 `createdAt/updatedAt=2026-12-18T04:10:08.626Z`** → 重新导出字节必变；MP4 用 deflate（191.81MB→191.71MB，仅省 ~0.05%）；`final.mp4` 与 `assets/videos/final.mp4` 各 191.8MB；`description:""` |
| release.json | `out` 写的是 `work/dawn/v3/release/spotify-v3b` / `youtube-v3b`，而包内目录是 `release/spotify-v3` / `youtube-v3`（字节相同，仅路径元数据不实） |
| README reproduce | 使用 `--emit-dir "$(mktemp -d -p /fast/scratch/dawn-v2/tmp)"`；依赖 `/fast` 且父目录需存在；harness 默认 `--expect <target>/reports/verify-expect-v3.json`、`DEFAULT_REPO=/home/vgpnk/Projects/ytchan`（硬编码）；并发巡检时还在 `reports/` 观察到瞬时 `__pycache__/verify_dawn_v2.cpython-314.pyc`（应加 `python3 -B` / `PYTHONDONTWRITEBYTECODE=1` 并在构建白名单剔除） |
| Drive-v2 | zip sha/bytes 与 receipt 一致；`core/` 8 文件与包内 hash 一致且有 reflink（`filefrag` 共享 extent）；**缺** `core.SHA256SUMS`、per-file sha256、`sha256sums.sha256`、`package_version`、远端 MD5 校验；core `README.md` 仍写 `out/dawn-of-the-planet-of-the-agents-v1/` 等本地路径（在 Drive core 上下文中失效） |
| v1/r32 闭环 | r32 缺陷 1/2/3/5/8 已修；4 部分修（README 干净、Bible 未修、scan 未扩）；6 半修（排序/no-dir/-X 已有，mtime 未归一化）；7 未修（重复仍在）；core reflink 已做，core sums 未做 |

## 3. 工具巡检（MEASURED；命令均在 `/fast/scratch/dawn-v4/tmp/28/` 实测，无安装）

- **PDF/HTML/press kit**：`pandoc 3.11`（md→HTML5 `--embed-resources`、md→PDF `--pdf-engine=weasyprint`、md→pptx 均可用）；`weasyprint 70.0` + Python 3.14.8 系统环境（`jinja2 3.1.6`、`Pillow 13.0.0`、`numpy` 可用）；`weasyprint` 支持 `--pdf-variant`（PDF/A、PDF/UA）、`--pdf-identifier`、`--xmp-metadata`、`--pdf-tags`。两次 `weasyprint`（含 1.2s sleep、含本地 PNG）输出 sha 完全相同：`38eb0072…`（纯文本）、`b6d56db0…`（含图）；`pdffonts` 显示嵌入 `JetBrainsMonoNL-Nerd-Font-Mono` 子集；`pdfinfo` 无 CreationDate/ModDate。
- **Chromium 155.0.8059.84**：headless `--no-sandbox --print-to-pdf --no-pdf-header-footer` 可出 PDF，但两次 sha 不同（`15e3b516…` vs `27220f64…`）→ 不用于确定性 PDF；继续用于 compose/卡片/封面截图。
- **PPTX**：`pandoc deck.md -o deck.pptx` 产出 PowerPoint 2007+（28,459 B）；`soffice --headless -env:UserInstallation=file://... --convert-to pptx slide.fodp` 产出 PowerPoint 2007+（8,174 B）；两者两次重建 sha 均不同（zip 头时间戳 + core props）→ 需归一化 OOXML 或冻结 deck 产物。`python-pptx` 未安装（若要用需 `uv run --with python-pptx`，本 lane 未装）。`typst`/`xelatex`/`marp`/`reveal-md`/`wkhtmltopdf` 缺失。
- **PDF 后处理**：`qpdf 12.4.2`（`--deterministic-id`/线性化）、poppler `26.10.0`（`pdfinfo/pdffonts/pdftoppm/pdfseparate`）、`gs`、`magick/convert`、`exiftool` 可用。
- **字体**：`/usr/share/fonts/TTF/JetBrainsMonoNLNerdFontMono-*.ttf` 共 16 字重（Regular/Bold 各 2.4MB）；OFL：`/usr/share/licenses/ttf-jetbrains-mono-nerd/OFL.txt`（4.3KB）→ 必须随包/随 press kit 分发。
- **网络/校验**：`rclone v1.75.2` 已配置 remote `slotsmith-drive:`（账号映射是否即 `jpveigao10@gmail.com` 未验证 `[INFERENCE]`）；`zip 3.0`/`unzip 6.00`/`7z`/`zstd` 可用；`ffmpeg n9.0.2`；Node v24.23.0 走 fnm（未用 mise）。

## 4. v4 最终包目录（公开交付树；v2 冻结为 sibling `out/dawn-of-the-planet-of-the-agents-v2/`，不放入包内）

```
out/dawn-of-the-planet-of-the-agents/                  # v4.0 公开包，单一真源
├─ README.md  DAWN_DIRECTION_BIBLE.md  LICENSE  THIRD_PARTY_NOTICES.md  OFL-JetBrainsMono.txt
├─ manifest.json  SHA256SUMS                           # 最后写 sums；manifest 不写自身/sums hash
├─ deliverables/
│  ├─ youtube/{video,cover,metadata}/                  # 2160p max-res + 1080p fallback；cover 3840×2160
│  ├─ vimeo/{video,cover,metadata}/                    # 平台所需镜像（reflink）；同 youtube 则元数据说明
│  ├─ tiktok/{video,cover,metadata}/                   # 1080×1920（若产出 4K 竖版则 2160×3840 优先）
│  ├─ x/{video,cover,metadata}/                        # 同 tiktok 镜像
│  ├─ poster/                                          # web + print/8K（唯 G5≥25 才标 8K）；PNG master + JPG + sidecars
│  ├─ stills/                                          # max-res plates/frames + sidecars
│  ├─ press-kit/                                       # press-kit.pdf/.html、fact-sheet.pdf/.html、deck.pptx/.pdf、media/、src/、CREDITS.md
│  ├─ web/                                             # index.html、provenance.json、assets/（缩略图）、fonts/、DEPLOY.md
│  └─ 180h-saga/                                       # 180h-blueprint.pdf/.html、15-ages.json、episode-matrix.csv、budget-model.csv、schedule.csv、pilot-e01.md、README（BLUEPRINT，NOT RENDERED）
├─ assets/{images,plates,shots,vfx,cards,covers,audio/{masters,sfx,vo,stems?},templates,3d,spatial,descriptions,chapters,tags}
├─ release/{spotify-v4,youtube-v4}/                    # FLAC/MP4 + covers + release.json/csv + 嵌套 SHA256SUMS
├─ opentv/dawn-trailer-v4.opentv.zip                   # 固定时间戳；尽量单份 final.mp4
├─ timeline/
├─ reports/{verification.json,verify-expect-v4.json,verify_dawn_v4.py,derived-lineage.json,provenance/,uploads-dry-run.json,opentv-export.json,waves/}
├─ tools/{build_package.py,build_zip.py,zipcheck.py,build_press_kit.py,build_web.py,build_180h.py,build_manifest.py,source/}
├─ docs/{public/...,recon-v4/}                          # 仅公开版；内部 leads/recon（含品牌词/中文）移到独立 internal 归档
└─ masters-index.json                                  # work/dawn/v4/masters/ 的 ProRes/WAV/8K hash 索引；主 zip 不含超大母带
work/dawn/drive-v4/
├─ DAWN_OF_THE_PLANET_OF_THE_AGENTS_v4_deliverables_<DATE>.zip (+ .sha256)
├─ zip-check.json  drive-upload-receipt.json  core/ (+ core.SHA256SUMS)
```

- **public/internal 分离** `[INFERENCE]`：`docs/leads` 与 `docs/recon*` 保留在 internal 归档（可选 Drive 单独文件），不进公开 zip；公开树 `docs/public/` 仅放无品牌词/无中文的摘要。构建门禁对**所有**公开 `.md/.json/.txt/.csv/.html`（含根 README、Bible、manifest、press kit、web）执行 G1a + CJK + PUA 扫描。
- **去重规则**：平台交付路径保持可被 `media verify` 直接消费；`assets/` 不再复制 `deliverables/` 的派生副本（封面/海报/剧照/OST cover 只在 `deliverables/` 或只在 `assets/` 一处），`derived-lineage.json` 记录派生关系；vimeo=x 的 youtube 母版、x=tiktok 的竖版是否镜像由平台命令需求决定，若保留需计入预算。
- **max-res** `[INFERENCE]`：平台交付放最高分辨率编码（4K 16:9 H.264/AAC、4K 竖版若产出、1080p fallback）；PNG/JPG 图像保持原始最大分辨率；ProRes/无损 WAV master 不进主 zip，放 `work/dawn/v4/masters/` 并写 `masters-index.json`（hash+bytes+ffprobe），可选 Drive `MASTERS/` 单独上传。poster 未过 G5 只能标 print-surrogate，禁止 “8K” 营销。
- **180h artifacts**：明确 “15 Ages × 12 episodes × 60 min = 180h，BLUEPRINT，未渲染”；输出 PDF/HTML/JSON/CSV 蓝图（来自 `docs/leads/180H_SAGA.md` + recon 23/31；成本/工期标 `[INFERENCE]`）；不伪造已渲染集数。
- **press kit**：单一 `src/data.json` + HTML/CSS（JBM only）→ WeasyPrint PDF（固定 `--pdf-identifier`）；fact sheet 1 页；pitch deck 用 pandoc pptx（或 LibreOffice）+ OOXML 时间戳归一化（或冻结并记录 hash）；每页含 synthetic disclosure、blueprint 声明、legal note、OFL；联系人仅 operator 提供，不编造。
- **web provenance**：静态单页 `deliverables/web/index.html` + `provenance.json`（schema 版本化），从 manifest + `derived-lineage.json` + 所有 sidecar + `LEDGER.jsonl` 生成：每资产表格（asset/type/provider/model/task/synthetic/sha256/sidecar 链接）、覆盖率、下载（manifest/SHA256SUMS/press kit）、legal/OFL、CSP meta、无外链 JS/CSS、字体本地 + OFL、缩略图放 `web/assets/`；生成器做链接检查/G1a/CJK/JBM-only 门禁；固定 `generated_at`。
- **v4 harness**：新建 `verify_dawn_v4.py` + `verify-expect-v4.json`（不硬编码 v3 或 `/home` 路径）；新增 checks：press-kit/web/180h 存在且链接有效、public 文本干净（含根 md/manifest）、无绝对路径、manifest/sums 自洽、无重复/临时/`__pycache__` 文件、zip 可复现（重建同 sha）、OpenTV inspect、core sums 归属校验。

## 5. manifest / SHA256SUMS / zip / OpenTV / Drive 规则

### 5.1 manifest.json（schema_version 3，version "4.0"）
字段：`kind, schema_version, version, generated_at`（来自 `SOURCE_DATE_EPOCH` 固定值，非当前时间）、`root:"dawn-of-the-planet-of-the-agents"`、`paths_relative_to`、`statement`、`status_ledger:{produced,blueprint,blocked}`、`supersedes:{v1_zip_sha256,v2_zip_sha256,v2_drive_folder_id}`、`deliverables`、`assets`、`sidecars`、`provenance`、`press_kit`、`web`、`h180`、`reports`、`checks`、`summary`、`build:{python,weasyprint,pandoc,ffmpeg,zip_builder,source_date_epoch}`（无绝对路径）、`environment` 仅工具版本。**禁止**：manifest 自身 hash、SHA256SUMS hash、zip hash、`/home/...` 绝对路径；`reports` 只记相对路径与 scope；验证 hash 如需记录必须固定生成顺序并校验一致（更稳：不写 hash，交给 SHA256SUMS/receipt）。poster label 用真实状态（如 `print surrogate 6656×9984 (G5 fail, not 8K)`）。

### 5.2 SHA256SUMS 顺序与格式（最后一步）
```bash
cd "$PKG"
# 先断言无 __pycache__/.*/.tmp/.part/符号链接/空目录，再生成
find . -type f ! -path ./SHA256SUMS -print0 | LC_ALL=C sort -z \
  | xargs -0 sha256sum > SHA256SUMS
sha256sum -c --quiet SHA256SUMS
```
- 路径统一 `./<rel>`；`LC_ALL=C` 字节序（大写在前：`./DAWN_DIRECTION_BIBLE.md`、`./LICENSE`、`./README.md`、`./THIRD_PARTY_NOTICES.md`、`./assets/...`）；每行 `<64hex>  ./<path>`（两个空格、LF、末尾换行）；**只排除** `./SHA256SUMS`，嵌套 `release/*/SHA256SUMS` 必须包含；生成后不再改任何文件；把 `SHA256SUMS` 的 sha256/bytes/entries 写入 `zip-check.json` 与 receipt（同一值）。

### 5.3 可复现 zip（Python 标准库，避免 `zip` mtime 问题）
实测 `zip -X` 两次不同 mtime 重建结果不同（`68f13f6c…` vs `2758329c…`），Python `zipfile` 固定 `date_time=(1980,1,1,0,0,0)` 两次相同（`bf48e3b8…`）。
- `tools/build_zip.py`：按 `LC_ALL=C` 排序的包内文件列表；arcname `dawn-of-the-planet-of-the-agents/<rel>`（含根 `SHA256SUMS`）；无目录项；无 extra/comment；`external_attr=(0o644<<16)`、`create_system=3`；非 ASCII 名统一 flag；`allowZip64=True`；流式写入。
- 压缩策略：媒体已压缩扩展名 `mp4,mov,mkv,webm,png,jpg,jpeg,webp,flac,mp3,wav,m4a,zip,glb,usdz` 用 `ZIP_STORED`；文本 `md,json,jsonl,csv,txt,html,css,py,sh,vf,sha256sums` 与 `SHA256SUMS` 用 `ZIP_DEFLATED, compresslevel=9`。
- 验收：连续构建两次 `sha256` 相同；`unzip -tq` exit 0；`zipcheck.py`（可复用 r32 的 streaming checker）核验：成员数=包文件数、缺失 0、多余仅 `SHA256SUMS`、每成员 sha 匹配、顺序 `LC_ALL=C` 有序、压缩类型符合策略；结果写 `work/dawn/drive-v4/zip-check.json` 并写 `.sha256`。
- 仅作兼容备用：若必须用 `zip` CLI，先 `touch -h -d @0` 统一 mtime 并 `TZ=UTC zip -X`，仍不推荐。

### 5.4 OpenTV
- 导出命令（示例）：`.venv/bin/media opentv export "$PKG/deliverables/youtube/video/<max-res>.mp4" --out "$PKG/opentv/dawn-trailer-v4.opentv.zip" --name "DAWN OF THE PLANET OF THE AGENTS" --description "..." --kind video --project-id dawn-trailer-v4 --aspect-ratio 16:9 --overwrite --json`；随后 `media opentv inspect ... --json` 断言 `missingAssets=[]`、`finalVideo` 存在、宽高/时长匹配；结果写 `reports/opentv-export.json`。
- 现有 CLI `export_project` 把 `createdAt/updatedAt` 设为当前时间且把 `final.mp4` 存两份、MP4 也 deflate（`src/trndsttr_media/opentv.py:1088-1130`）`[SOURCE]`。v4 前置修复（owner: pipeline）：支持 `SOURCE_DATE_EPOCH` 固定 JSON 时间戳；改为 MP4 `ZIP_STORED`；评估 OpenTV 是否必须保留两份 final.mp4（若只读 `assets/videos/final.mp4`，删根副本可省 ~0.2–1GB）；若暂不改 CLI，构建脚本在 zip 后将 JSON 时间戳归一化并记录。
- 若 OpenTV 仍约 2× 母版且 zip 过大，备选：把 `opentv/` 从主 zip 移出作为 Drive 独立文件（需同步调整 SHA256SUMS scope，不默认）。

### 5.5 Drive core / receipt（schema_version 3）
- `core/`（全部 `cp --reflink=always`，命名含 v4）：`00_READ_ME_FIRST.md`（面向 Drive 的说明：包内容、archive zip sha、v1/v2 归档位置）、`DAWN_DIRECTION_BIBLE.md`、`README.md`、`manifest.json`、`DAWN_poster_v4_web.jpg`、`DAWN_poster_v4_print.jpg`（或 max-res）、`DAWN_cover_youtube_v4_3840.jpg`、`DAWN_trailer_v4_2160p.mp4`（无 4K 则 1080p 并标名）、`DAWN_trailer_v4_1080x1920.mp4`、`DAWN_press_kit_v4.pdf`、`DAWN_fact_sheet_v4.pdf`、`DAWN_pitch_deck_v4.pptx`；生成 `core.SHA256SUMS` 并验证每个 hash 均出现在包 `SHA256SUMS`。
- `drive-v4/drive-upload-receipt.json`：`schema_version:3, package_version:"4.0", uploaded_at, method, drive_account, parent_folder(_id), folder(_id,_url), supersedes:{v1,v2}, files:[{name, local, bytes, sha256, drive_id, size_reported, md5_local}], zip:{name, local, bytes, sha256}, sums:{relative_path, sha256, bytes, entries}, remote_check:{rclone_remote:"slotsmith-drive:", md5_verified:[...], note}`；上传 operator-gated（本 wave 无 upload）。
- 上传后校验：WebBridge 回读文件名/字节数；若 `slotsmith-drive:` 映射同一账号，用 `rclone md5sum` 对每个文件比对本地 `md5sum`（并与 zip sha256 记录并存）；记录 Drive 容量变化；所有失败写入 receipt。
- 命名/归档：`work/dawn/drive-v4/` 存 zip + `.sha256` + `zip-check.json` + receipt + `core/`；v1/v2 archive 保持不动；不把 v2 包再复制进 v4 树。

## 6. 可复现构建顺序（在 `/home` 执行；v4 设计指令，本 lane 未执行写入）

```bash
set -euo pipefail
cd /home/vgpnk/Projects/ytchan
export LC_ALL=C TZ=UTC PYTHONDONTWRITEBYTECODE=1 SOURCE_DATE_EPOCH=1797552000  # 固定构建日期，示例
PKG=out/dawn-of-the-planet-of-the-agents
DRV=work/dawn/drive-v4
DATE=$(date -u +%F)
# 0) 冻结 v2（sibling reflink，不在包内；若已存在则校验跳过）
[ -e out/dawn-of-the-planet-of-the-agents-v2 ] || cp -a --reflink=always "$PKG" out/dawn-of-the-planet-of-the-agents-v2
# 1) v4 生产产物按第 4 节目录落位（reflink；去重；internal docs 不进公开树）
# 2) 生成 press kit / web / 180h（WeasyPrint 确定性 PDF；PPTX 归一化或冻结）
python3 -B "$PKG/tools/build_press_kit.py" --pkg "$PKG"
python3 -B "$PKG/tools/build_web.py"       --pkg "$PKG"
python3 -B "$PKG/tools/build_180h.py"      --pkg "$PKG"
# 3) 文本门禁（所有公开 md/json/txt/csv/html，含根文件）
rg -n -i 'dualsense|playstation|\bps5\b|\bsony\b|planet of the apes|golden gate|hal ?9000' "$PKG" \
  -g '*.md' -g '*.json' -g '*.txt' -g '*.csv' -g '*.html' -g '!**/*.generation.json' -g '!**/provenance.json'
# 4) v4 验证（先 --emit-dir 到 /home 临时目录，再 --finalize 一次）
python3 -B "$PKG/reports/verify_dawn_v4.py" "$PKG" --emit-dir "$(mktemp -d -p work/dawn/v4-tmp)"
python3 -B "$PKG/reports/verify_dawn_v4.py" "$PKG" --finalize
# 5) 根 SHA256SUMS 最后生成（只排除 ./SHA256SUMS）
(cd "$PKG" && find . -type f ! -path ./SHA256SUMS -print0 | LC_ALL=C sort -z | xargs -0 sha256sum > SHA256SUMS && sha256sum -c --quiet SHA256SUMS)
# 6) 确定性 zip（构建两次比对 sha）+ 校验
python3 -B "$PKG/tools/build_zip.py" --root "$PKG" --top-dir dawn-of-the-planet-of-the-agents --out "$DRV/DAWN_OF_THE_PLANET_OF_THE_AGENTS_v4_deliverables_${DATE}.zip"
unzip -tq "$DRV/DAWN_OF_THE_PLANET_OF_THE_AGENTS_v4_deliverables_${DATE}.zip"
python3 -B "$PKG/tools/zipcheck.py" "$DRV/DAWN_OF_THE_PLANET_OF_THE_AGENTS_v4_deliverables_${DATE}.zip" dawn-of-the-planet-of-the-agents
(cd "$DRV" && sha256sum "DAWN_OF_THE_PLANET_OF_THE_AGENTS_v4_deliverables_${DATE}.zip" > "DAWN_OF_THE_PLANET_OF_THE_AGENTS_v4_deliverables_${DATE}.zip.sha256")
# 7) core reflink + core.SHA256SUMS + receipt（operator 上传后再填 drive_id/remote_check）
```

## 7. 风险与行动清单

- **P0（切 v4 包前必须）**：① 冻结 v2 为 sibling；公开树移除 `docs/leads`/`docs/recon*`（放 internal 归档）；Bible L25/L160 与 manifest 文本清洗并把 G1a/CJK/PUA 门禁扩到全部公开文本；② manifest schema v3、去绝对路径、修正 poster label；③ 用 `tools/build_zip.py` 固定时间戳/排序/Zip64，并做两次重建同 sha 验证；④ SHA256SUMS 只排除根 sums、最后生成；⑤ OpenTV 时间戳归一化（与 duplicate final.mp4 决策）；⑥ 补 `LICENSE`、`THIRD_PARTY_NOTICES.md`、OFL、press kit、web provenance、180h 蓝图；⑦ 把真母带（WAV/ProRes/8K）纳入 `masters-index.json` 或独立 MASTERS 归档，删掉 345.6MB 旧 MP3→WAV stems；⑧ `/fast` 仅放报告/小 JSON，zip 构建在 `/home`。
- **P1**：去重（优先消除 asset↔deliverable 镜像 130MB；平台 trailer 镜像按需）；`release.json` 的 `out` 改相对包内路径；Drive receipt v3 补 per-file sha256/bytes/sums sha/远端校验；`core.SHA256SUMS` 与 `00_READ_ME_FIRST.md`；harness v4 增加 press/web/180h/确定性/重复/绝对路径 checks；`python3 -B`、禁止 `__pycache__`。
- **P2**：press kit 定稿视觉（JBM-only、PDF/A 或 PDF/UA 可选）、web 部署说明（Drive 不能托管 HTML，需 operator 选择静态宿主或本地打开）、PPTX 模板/字体规范；`slotsmith-drive:` 账号映射确认（operator）；标题/商标法务复核；v4 成本/时长仍受 402/余额与并发限制，所有 180h 成本数字继续标 `[INFERENCE]`。
- **本 lane 产物**：仅本报告 `/fast/scratch/dawn-v4/recon/28-packaging-delivery-v4.md`；临时测试文件在 `/fast/scratch/dawn-v4/tmp/28/`；无 repo/out/work 持久修改、无安装、无付费调用、无 upload。
