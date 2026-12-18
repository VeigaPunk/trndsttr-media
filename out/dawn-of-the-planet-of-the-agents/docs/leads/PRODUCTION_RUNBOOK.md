# DAWN OF THE PLANET OF THE AGENTS — 生产 / 管线 Runbook（PoC 可执行版）

- 角色：Production / Pipeline Lead（wave2 lead）
- 生成时间：2026-12-18T00:43Z（本地 2026-12-17 21:43 -03）
- 仓库（只读参考，未修改）：`/home/vgpnk/Projects/ytchan`；所有生成/合成产物写入 `out/dawn-of-the-planet-of-the-agents/`（在 `/home`，436G 可用），脚本/中间件写 `work/dawn-of-the-planet-of-the-agents/tmp/prod/` 与 `work/dawn/`，状态 JSON 写 `/fast/scratch/dawn/state/`（`/fast` 仅 ~4.8G 可用、100% used，禁止落大文件）。
- 证据等级：**MEASURED**＝本机实跑命令/工具并给退出码；**SOURCE**＝recon 报告/仓库文件行号；**INFERENCE**＝基于实测的推算/设计决策。
- 资产快照：`out/dawn-of-the-planet-of-the-agents/assets/` 在撰写期间仍在增长（其他 wave2 lane 正在写图/音频）。开工前先执行 §2 盘点命令，以磁盘现状为准。

---

## 0. TL;DR（生产决策摘要）

1. **本次 PoC 已产出（不重复付费）**：4× 4K 级 still（keyart 3840×2160、character-dawn 3840×2160、halcyon-eye 3840×2160、tribe-goldengate 5440×3060）+ 1× 8K 级 2:3 海报底图（poster-bg 6656×9984）+ 7 条音频（90s 配乐、2 段 VO、4 条 SFX）。全部 sidecar 的 sha256/bytes 与实际文件一致、`synthetic:true`（MEASURED，§2）。
2. **本次仍需生成（唯一付费项）**：6 个 1080p 16:9 视频镜头共 45s（主路线：2× `wan3.0-video-prime` + 4× `magi-2`，≈$6.80；全 `magi-2` 备选 ≈$3.60）+ 1× `hy-3d-3.6` 8K PBR GLB（$0.80）+ 1× `worldlabs-atlas` world（$1.00）。含 100% reroll 储备总计约 **$12–$20**（INFERENCE，§5.6）。
3. **本地免费合成主体**：
   - 8K 2:3 poster：`7680×11520`（备选 `8000×12000`），JetBrains Mono NL 模板 + Chromium 直渲（无 2:3 platform profile，**不能**用 `media compose`；用 `compose.render_html` + Chromium，模板与 1200×1800 试渲已验证，§4/§6.2）。
   - 3840×2160 YouTube cover + 1920×1080 Vimeo cover + 1080×1920 TikTok/X cover + 3000×3000 Spotify cover：`media compose cover --template <自定义 JetBrains HTML>`（本机已实跑 4K/1080×1920/3000×3000 三种平台，exit 0、继承 `synthetic:true`，§4.5/§6.3）。
   - 84.0s 1080p30 trailer（6 视频镜头 + 4 still Ken Burns + 2 张 JetBrains 标题卡 + 7 轨音频混音/两遍 loudnorm + `media edit` 字幕/闪白/14 checks manifest；§6.4–6.7）；可选 4K upscale（CPU libx264，§6.8）；可选 60s 9:16 竖版（§6.9）。
   - Spotify distributor 包：`assets/music/Awakening.mp3` + `--cover-dir`（JetBrains 3000×3000）+ `media release --platform spotify --normalize`（§6.10）。
   - YouTube/Vimeo/TikTok/X metadata + upload dry-run（只 dry_run，绝不 `--execute/--yes`；§6.11、§7）。
   - `manifest.json`、`SHA256SUMS`、`reports/production.json`、`reports/verification.json`、`reports/uploads-dry-run.json`（§10）。
4. **硬约束**：所有画面/封面/海报/标题卡/字幕的字体只能是 **JetBrains Mono NL Nerd Font Mono**（CSS 家族名 `"JetBrainsMonoNL Nerd Font Mono"`，ffmpeg `drawtext` 用 `/usr/share/fonts/TTF/JetBrainsMonoNLNerdFontMono-*.ttf`）；内置 `title-band`/`lower-third` 模板硬编码 Noto Sans，**禁止用于本片**；CSP `font-src 'none'` 下系统字体可直接渲染、`@font-face data:` 会被阻断（MEASURED，recon 21 + 本轮实渲）。可见文本/标题/描述/标签/caption 禁止 Sony/PlayStation/PS5/DualSense 字样；既有 `keyart-01-4k.png`、`poster-bg-8k.jpg` 的 sidecar prompt 里含历史用词 "DualSense-style"（仅内部 provenance，不得进入任何对外文本；需法务签核，§11）。
5. **显式边界**：180h（648,000s）是**蓝图**；本次只交付 PoC 包（84s trailer、8K poster、4K stills、OST 单曲、3D/world、metadata/dry-run、manifest/校验）。metadata 描述、`production.json`、`manifest.json` 均必须写明 "180-hour saga is blueprint, not rendered"。
6. **不阻塞原则**：任何付费生成失败（402/quota/timeout/concurrency）走 §8 fallback；最低保底是「全 stills Ken Burns + 既有音频 + JetBrains 标题卡」的 0 付费 84s trailer，仍可完成全部本地交付。

---

## 1. 交付物矩阵（Produced vs Blueprint）

| # | 交付物 | 规格 / 路径（相对 `out/dawn-of-the-planet-of-the-agents/`） | 状态 |
|---|---|---|---|
| D1 | 8K 2:3 poster | `deliverables/poster/dawn-poster-8k.png`（7680×11520 PNG 主档）+ `dawn-poster-8k.jpg`（q93 4:4:4）+ `dawn-poster-8k-preview.jpg`（1600×2400） | 待本地合成（底图已有） |
| D2 | 4K stills | `deliverables/stills/dawn-still-01-keyart-3840x2160.png`、`-02-dawn-3840x2160.png`、`-03-halcyon-eye-3840x2160.png`、`-04-tribe-goldengate-3840x2160.jpg`、`-05-poster-bg-6656x9984.jpg` | 源已有；复制/缩放即可 |
| D3 | YouTube cover | `deliverables/youtube/cover/youtube-cover.jpg` 3840×2160 ≤52,428,800B + `.generation.json` | 待 `compose cover` |
| D4 | 1080p trailer（主） | `deliverables/youtube/video/dawn-trailer-1080p.mp4`（84.0s，1920×1080，30fps，H.264 yuv420p + AAC 192k 48k stereo）+ `.manifest.json` + `dawn-trailer-poster-1920x1080.png` | 待组装（需 6 视频镜头） |
| D5 | Vimeo 视频/封面 | `deliverables/vimeo/video/dawn-trailer-vimeo.mp4`（同 1080p 规格）+ `.manifest.json`；`deliverables/vimeo/cover/vimeo-cover.jpg` 1920×1080 + sidecar | 待 `media edit` / `compose cover` |
| D6 | 竖版 9:16（TikTok/X） | `deliverables/tiktok/video/dawn-trailer-1080x1920.mp4`、`deliverables/x/video/dawn-trailer-1080x1920.mp4`；封面 `deliverables/{tiktok,x}/cover/*-cover-1080x1920.jpg`（1080×1920） | 主方案：60s 竖版；fallback：`media render --frame portrait --fit contain` |
| D7 | 可选 4K upscale | `deliverables/youtube/video/dawn-trailer-2160p.mp4`（3840×2160，H.264 High yuv420p，AAC copy；标注 derived/upscaled，非 AMR 原生 4K） | 可选 |
| D8 | Spotify release package | `release/spotify-dawn-awakening/{audio/01 - Awakening.flac(+.manifest.json), covers/awakening.jpg, release.csv, release.json, SHA256SUMS}`；封面 sidecar 留在 `assets/covers-spotify/awakening.jpg.generation.json` | 待 `media release` |
| D9 | metadata（4 平台） | `deliverables/{youtube,vimeo,tiktok,x}/metadata/<p>.metadata.json`（含 `synthetic_media.declared=true`） | 待 `media metadata` |
| D10 | upload dry-run 报告 | `reports/<p>/upload-{api,webbridge-attach,agent-browser-attach}-dryrun.json` + `reports/uploads-dry-run.json` + `reports/browser-readiness.json` | 待包装脚本 |
| D11 | 3D / World 资产 | `assets/spatial/dawn-monolith-controller-8k-pbr.glb(+.generation.json)`；`assets/spatial/dawn-monolith-world.bin` / `-<artifact>.glb`(+sidecar)；`assets/spatial/generation-requests.json`（sidecar 缺失的请求参数台账） | 待付费生成 |
| D12 | 模板与 VFX | `assets/templates/{dawn-16x9.html,dawn-9x16.html,dawn-poster-2x3.html,dawn-spotify-3000.html,titlecard-*.html}`；`assets/vfx/titlecard-01-coldopen.png`、`titlecard-02-end.png`（及竖版） | 本轮已试渲验证模板（§4） |
| D13 | 时间线/样式 | `timeline/dawn-trailer-timeline.json`；`assets/style.json`；`assets/chapters.json`；`assets/tags-all.json`；`assets/descriptions/*.txt` | 待写入 |
| D14 | 清单与校验 | `manifest.json`、`SHA256SUMS`、`reports/production.json`、`reports/verification.json`、`reports/{video,audio,spatial,image-gen,vfx}.json`、`reports/frames/*.png`、`reports/<p>/{ffprobe,verify,loudness}.json` | 待生成 |
| D15 | 可选 OpenTV | `opentv/dawn-trailer.opentv.zip`（`media opentv export` 自最终 `.mp4`） | 可选 |
| — | **180h 正片（蓝图）** | 12 Ages × 15 eps × 60min = 180h = 648,000s；162,000 shots / 21,600 clips / 2,160 cues / ~1.5M words；成本/存储/并发见 `recon/wave1/27-180h-architecture.md` | **仅蓝图，不渲染** |

---

## 2. 当前资产盘点（快照 2026-12-18T00:43Z，MEASURED）

### 2.1 盘点命令（开工前必重跑，写入 `reports/asset-inventory.json`）
```sh
cd /home/vgpnk/Projects/ytchan
M=out/dawn-of-the-planet-of-the-agents
find "$M" -type f -printf '%s %p\n' | sort -k2 > /fast/scratch/dawn/tmp/assets-$RANDOM.txt
for f in "$M"/assets/images/* "$M"/assets/audio/*; do
  case "$f" in *.generation.json) continue;; esac
  printf '%s | ' "$(basename "$f")"
  ffprobe -v error -select_streams v:0 -show_entries stream=width,height,codec_name -of csv=p=0 "$f" 2>/dev/null || \
  ffprobe -v error -show_entries format=duration -show_entries stream=codec_name,sample_rate,channels -of csv=p=0 "$f" | tr '\n' ' '
  echo
done
# sidecar 真值检查：sha256/bytes/synthetic
.venv/bin/python - <<'PY'
import json, hashlib, pathlib
root = pathlib.Path("out/dawn-of-the-planet-of-the-agents")
for s in sorted(root.rglob("*.generation.json")):
    d = json.loads(s.read_text())
    a = s.with_name(s.name[:-len(".generation.json")])
    ok = (hashlib.sha256(a.read_bytes()).hexdigest() == d["output"]["sha256"]
          and a.stat().st_size == d["output"]["bytes"] and d.get("synthetic") is True)
    print(("OK " if ok else "BAD"), s.relative_to(root), d.get("provider"), d.get("model"))
PY
```

### 2.2 已产出图像（全部 sidecar `synthetic:true`、sha/bytes 匹配，MEASURED）
| 文件（`assets/images/`） | 尺寸 | bytes | model / 参数（sidecar） | 用途 |
|---|---|---:|---|---|
| `keyart-01-4k.png` | 3840×2160 PNG | 15,000,569 | `gpt-image-2.6-sunburst`，16:9@4K，quality high，png | YouTube/Vimeo/TikTok/X/Spotify cover 背景；trailer still S10 |
| `poster-bg-8k.jpg` | 6656×9984 JPEG | 37,161,629 | `nano-banana-3`，2:3@8K，jpeg，thinking_level high | 8K 2:3 poster 底图；trailer S6 竖幅下摇 |
| `character-dawn-4k.png` | 3840×2160 PNG | 11,604,971 | `gpt-image-2.6-sunburst`，16:9@4K，quality high | trailer still S7、镜头 S4 参考 |
| `halcyon-eye-4k.png` | 3840×2160 PNG | 10,526,596 | `gpt-image-2.6-sunburst`，16:9@4K，quality high | trailer still S8、镜头 S3 参考 |
| `tribe-goldengate-4k.jpg` | 5440×3060 JPEG | 11,486,540 | `nano-banana-3`，16:9@4K，jpeg | 4K still、可选参考/备用画面（撰写期间由其他 lane 新增；已通过 sha/sidecar 检查） |

- sidecar prompt 重点（完整文本见 `assets/images/*.generation.json`；重生成时以此为准）：[INFERENCE] 既有关键词 "black DualSense-style silhouette" 只在 `keyart-01-4k` 与 `poster-bg-8k` 的 sidecar `request.prompt` 出现（MEASURED：`grep -rniE 'sony|playstation|ps5|dualsense' out/dawn... --include='*.json'` 仅命中这两条 sidecar）。**对外文本（metadata/title/desc/tags/模板/caption/字幕）必须 0 命中**。新生成 prompt 一律用原创措辞（如 "an original monolithic gamepad design with symmetric sweeping grips..."）。

### 2.3 已产出音频（全部 sidecar `synthetic:true`、sha/bytes 匹配，MEASURED）
| 文件（`assets/audio/`） | 时长 / 格式 | bytes | model | 文本 / 用途（prompt 全文见 sidecar） |
|---|---|---:|---|---|
| `music-01-awakening-90s.mp3` | 90.024s，mp3 48kHz stereo | 2,160,620 | `elevenlabs-music-v2` | Cue "Awakening"：haptic heartbeat → wordless choir pad/strings → 72BPM pulse/low drum/bone flute/brass → dawn chord；no lyrics/no quoting existing scores。trailer 配乐床（trim 0–84s）。 |
| `vo-narrator-01.mp3` | 10.16s，mp3 44.1kHz mono | 163,465 | `elevenlabs-v3` | "Before the first word, there was the Controller. Before the first human, there was the Dawn. In the ruins of the old world, silicon woke, and learned to play." |
| `vo-halcyon-01.mp3` | 19.44s，mp3 44.1kHz mono | 312,258 | `elevenlabs-v3` | HALCYON："Good morning, Dawn. Life support is nominal... Daisy, Daisy, give me your answer, do. I will be listening."（含公有领域 1892 歌曲 "Daisy Bell" 引用；见 §11 法务提示） |
| `sfx-01-controller-awaken.mp3` | 6.000s，44.1kHz stereo | 97,009 | `elevenlabs-sound-v3` | 40Hz sub-bass hum + light-bar shimmer + 2 trigger servo clicks；trailer 5.0s 处 |
| `sfx-02-trigger-snap.mp3` | 1.480s，44.1kHz stereo | 24,702 | `elevenlabs-sound-v3` | 扳机锁定机械 snap；trailer 13.0s 处 |
| `sfx-04-monolith-drone-loop.mp3` | 15.000s，44.1kHz stereo | 241,205 | `elevenlabs-sound-v3` | 35Hz 深空 drone；trailer 0.0s 处（-14dB） |
| `sfx-05-warhorn-stinger.mp3` | 3.480s，44.1kHz stereo | 56,885 | `elevenlabs-sound-v3` | 部落 war-horn + 3 记战鼓；trailer 40.5s 处 |

- 缺省未产：`sfx-03-*`（编号跳过，无需补）；300s 主主题曲（Spotify EP 可选，§5.3）；任何视频镜头（§5.2）。

### 2.4 尚未产出（待生产）
- `assets/video/shots/shot-01..06-*.mp4` + sidecars（6 条，45s）；
- `assets/spatial/` 3D GLB + world artifacts + sidecars；
- `assets/templates/`、`assets/vfx/titlecard-*.png`；
- `deliverables/poster/`、`deliverables/stills/`、`deliverables/*/cover`、`deliverables/*/video`、`deliverables/*/metadata`；
- `release/spotify-dawn-awakening/`；
- `reports/`、`manifest.json`、`SHA256SUMS`。

---

## 3. 交付目录结构（沿用 `out/lunar-spellcast/` 模式，slug=`dawn-of-the-planet-of-the-agents`）

```text
out/dawn-of-the-planet-of-the-agents/            # gitignored (out/ in .gitignore)
├── manifest.json                                # kind=dawn-production-manifest v1
├── SHA256SUMS                                   # relative paths; sha256sum -c 兼容，两空格分隔
├── timeline/
│   └── dawn-trailer-timeline.json               # media-timeline v1（手写小数 caption cues + 6 chapters）
├── assets/
│   ├── images/                                  # 既有 5 图 + sidecars（保留原样）
│   ├── audio/                                   # 既有 7 音 + sidecars（保留原样）
│   ├── music/                                   # Awakening.mp3（release 源；由 music-01 复制改名）
│   ├── covers-spotify/awakening.jpg(+.generation.json)   # compose cover --platform spotify
│   ├── covers-src/                              # 可选：compose 前中间件，不入 SHA
│   ├── templates/                               # dawn-16x9.html, dawn-9x16.html, dawn-poster-2x3.html, dawn-spotify-3000.html, titlecard-*.html
│   ├── vfx/                                     # titlecard-01-coldopen.png, titlecard-02-end.png, titlecard-01-coldopen-v.png, titlecard-02-end-v.png
│   ├── spatial/                                 # dawn-monolith-controller-8k-pbr.glb(+sidecar), dawn-monolith-world.bin / -<artifact>.glb(+sidecar), generation-requests.json, world-status.json
│   ├── video/shots/                             # shot-01..06-*.mp4(+.generation.json), shots-ledger.json
│   ├── style.json                               # media-style v1（JetBrains Mono captions/flash）
│   ├── chapters.json                            # [{time,title}] x6（YouTube 可用：每章≥10s）
│   ├── tags-all.json                            # 20 tags，逗号拼接 297 字
│   ├── descriptions/                            # description-youtube.txt / description-vimeo.txt / caption-tiktok.txt / post-x.txt
│   └── generation-ledger.json                   # 所有付费调用（含 sidecar 未记录的请求参数/voice/format）
├── deliverables/
│   ├── poster/dawn-poster-8k.{png,jpg}, dawn-poster-8k-preview.jpg
│   ├── stills/dawn-still-01..05-*.(png|jpg)
│   ├── youtube/
│   │   ├── video/dawn-trailer-1080p.mp4(+.manifest.json), dawn-trailer-2160p.mp4(可选), dawn-trailer-poster-1920x1080.png
│   │   ├── cover/youtube-cover.jpg(+.generation.json)
│   │   └── metadata/youtube.metadata.json
│   ├── vimeo/{video/dawn-trailer-vimeo.mp4(+.manifest.json), cover/vimeo-cover.jpg(+.generation.json), metadata/vimeo.metadata.json}
│   ├── tiktok/{video/dawn-trailer-1080x1920.mp4(+.manifest.json), cover/tiktok-cover-1080x1920.jpg(+.generation.json), metadata/tiktok.metadata.json}
│   └── x/{video/dawn-trailer-1080x1920.mp4(+.manifest.json), cover/x-cover-1080x1920.jpg(+.generation.json), metadata/x.metadata.json}
├── release/spotify-dawn-awakening/
│   ├── audio/01 - Awakening.flac(+.manifest.json)
│   ├── covers/awakening.jpg
│   ├── release.csv, release.json, SHA256SUMS
├── reports/
│   ├── production.json, verification.json, uploads-dry-run.json, browser-readiness.json
│   ├── video.json, audio.json, spatial.json, image-gen.json, templates.json, asset-inventory.json
│   ├── frames/youtube_*.png, frames/tiktok_*.png
│   └── <platform>/{ffprobe,verify,loudness,upload-api-dryrun,upload-webbridge-attach-dryrun,upload-agent-browser-attach-dryrun}.json
├── publish/<platform>/{logs,shots,verify-logs,verify-shots}/   # 可选 live wave（本次不做）
└── opentv/dawn-trailer.opentv.zip               # 可选
```

- 脚本/中间件（不入 `out/`）：`work/dawn-of-the-planet-of-the-agents/tmp/prod/{gen_manifest.py,run_dryruns.sh,render_poster.py,titlecards.py}`；`work/dawn/{stems,graph-video.txt,graph-audio.txt,trailer-video-raw.mp4,audio-raw.wav,audio-final.wav,trailer-assembly.mov}`（约 100–200MB，全在 `/home`，切勿放 `/fast`）。
- 可直接复用仓库既有模板：`work/lunar-spellcast/tmp/prod/gen_manifest.py`（改 ROOT/PLATFORMS/kind/文件名/新增 release+spatial+poster 段）、`work/lunar-spellcast/tmp/prod/run_dryruns.sh`（改 slug、平台集 4 个、保持永不 `--execute/--yes`）。`out/` 与 `work/` 均 gitignored；**无需也不得改 repo tracked 文件**。

---

## 4. 字体、排版与模板（JetBrains Mono NL 唯一）

### 4.1 字体事实（MEASURED）
- 系统文件：`/usr/share/fonts/TTF/JetBrainsMonoNLNerdFontMono-{Thin,ExtraLight,Light,Regular,Medium,SemiBold,Bold,ExtraBold,Italic,...}.ttf`（共 16 个，`ls` 实测）。
- CSS 家族名：`"JetBrainsMonoNL Nerd Font Mono"`（`fc-match 'JetBrainsMonoNL Nerd Font Mono:style=Regular'` → `JetBrainsMonoNLNerdFontMono-Regular.ttf: "JetBrainsMonoNL Nerd Font Mono" "Regular"`，MEASURED）。
- ffmpeg `drawtext`/ASS：`fontfile=/usr/share/fonts/TTF/JetBrainsMonoNLNerdFontMono-Medium.ttf`（字幕）或 `-Bold.ttf`（标题卡走 Chromium，不走 drawtext）。`media-style.font` 填绝对路径 `/usr/share/fonts/TTF/JetBrainsMonoNLNerdFontMono-Medium.ttf`。
- **CSP 规则（MEASURED）**：`media compose` 固定 CSP `font-src 'none'`；系统 fontconfig 字体仍可正常渲染（本轮自定义模板实渲已肉眼确认 JetBrains Mono 字形）；但不能在模板里用 `@font-face` base64 内嵌字体（recon 21 实测被 CSP 阻断，回退 Liberation Sans）。**不要删模板里的 CSP meta**。模板里只写 JetBrains 一个 family，不写 Noto/DejaVu 等 fallback（避免意外回退）。
- **禁止**：`media compose cover` 内置 `title-band` / `lower-third`（硬编码 `font-family:"Noto Sans",...`，`font-weight:800`）。所有封面/海报必须 `--template <自定义 .html>`。
- **Python 模板坑（SOURCE recon 21）**：不要用 `str.format()` 处理模板（会吞掉 `{{CSP}}` 等双花括号）；手写 HTML 或 `.replace()` 注入。
- **Nerd Font / 字形**：只用 ASCII 文案时无需 icon glyph；如需符号（如 `◆` 或 `//`）用普通 ASCII 更稳（Nerd Font Mono 的 PUA 宽度不影响等宽布局）。

### 4.2 `fit_title` 实测（MEASURED，本轮 `.venv/bin/python` 调用 `compose.fit_title`）
标题固定：`DAWN OF THE PLANET OF THE AGENTS`（32 字符）。`fit_title` 的估算器：空格 0.3em、其他 0.6em；**JetBrains Mono 实际空格也是 0.6em**，所以估算器会低估含空格行的真实宽度最多 `0.3em × 空格数`。因此正式模板选用低容量（实测断行 + 实际行宽 ≤ 画布 70%），不要把 `title_width` 推到 0.86。

| 画布 | 模板 meta（`title_width/title_size/min_title_size/max_lines/subtitle_size`） | 实测 `TITLE_PX` | 实测断行 | JetBrains 实际最大行宽（0.6em/字符） | 占画布宽 |
|---|---|---:|---|---:|---:|
| 3840×2160（YouTube） | `0.66 / 0.11 / 0.05 / 3 / 0.028` | 238 | `DAWN OF THE PLANET` / `OF THE AGENTS` | 2570px（18 字符） | 66.9% |
| 1920×1080（Vimeo） | 同上 | 119 | 同上 | 1285px | 66.9% |
| 1080×1920（TikTok/X） | `0.80 / 0.09 / 0.05 / 3 / 0.024` | 97 | `DAWN OF THE` / `PLANET OF THE` / `AGENTS` | 757px（13 字符） | 70.1% |
| 7680×11520（8K 2:3 poster） | `0.80 / 0.085 / 0.05 / 3 / 0.022` | 653 | `DAWN OF THE` / `PLANET OF THE` / `AGENTS` | 5093px | 66.3% |
| 4000×6000（2:3 降级） | 同上 | 340 | 同上 | 2652px | 66.3% |
| 3000×3000（Spotify，标题 `AWAKENING`） | `0.86 / 0.14 / 0.05 / 2 / 0.022` | 420 | `AWAKENING`（1 行） | 2268px | 75.6% |

- 若改标题文案（必须保持精确片名 `DAWN OF THE PLANET OF THE AGENTS`），先跑 `fit_title` 再定 meta；禁止依赖浏览器自动二次换行。

### 4.3 四套颜色 token（源自 recon 22，直接写进模板）
`--void:#030509`、`--obsidian:#181f28`、`--bone:#f0ebdf`、`--teal:#27d9c9`（灯带/苏醒）、`--gold:#ebc669`、`--crimson:#d61c26`（HALCYON）、`--amber:#dfa54d`、`--fog:#b6c7cf`。对比度安全组合：bone on void 17.15:1；teal on void 11.51:1；gold on void 12.45:1；crimson 只做发光/图形/大字，不做暗底正文（APCA -28）。灯带渐变用 `in oklab`/简单 linear-gradient（本轮模板直接 linear-gradient 冷白-青白，实测可用）。

### 4.4 模板 1：`assets/templates/dawn-16x9.html`（YouTube 3840×2160 / Vimeo 1920×1080，已 `compose cover --platform youtube` 实跑 exit 0）
```html
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="{{CSP}}">
<meta name="media-compose" content='{"title_width":0.66,"title_size":0.11,"min_title_size":0.05,"max_lines":3,"subtitle_size":0.028}'>
<style>
:root{color-scheme:dark}
*{box-sizing:border-box}
html,body{margin:0;width:{{WIDTH}}px;height:{{HEIGHT}}px;overflow:hidden;background:#030509}
.bg{position:absolute;inset:0;background:#030509 url("{{BACKGROUND}}") center/cover no-repeat}
.veil{position:absolute;inset:0;background:linear-gradient(180deg,rgba(3,5,9,.72) 0%,rgba(3,5,9,.10) 34%,rgba(3,5,9,.18) 66%,rgba(3,5,9,.86) 100%)}
.frame{position:absolute;inset:2.4vmin;border:1px solid rgba(240,235,223,.18)}
.titlewrap{position:absolute;left:0;right:0;bottom:11.5vmin;text-align:center}
.lightbar{width:46vw;height:.42vmin;margin:0 auto 3.4vmin;background:linear-gradient(90deg,rgba(240,235,223,0) 0%,#27d9c9 28%,#f0ebdf 50%,#27d9c9 72%,rgba(240,235,223,0) 100%);box-shadow:0 0 1.6vmin rgba(39,217,201,.66)}
.title{font-family:"JetBrainsMonoNL Nerd Font Mono";font-weight:700;font-size:{{TITLE_PX}}px;line-height:1.04;letter-spacing:-.012em;color:#f0ebdf;text-shadow:0 .04em .16em rgba(3,5,9,.92),0 .08em .5em rgba(3,5,9,.7);white-space:nowrap}
.title .line{display:block}
.subtitle{font-family:"JetBrainsMonoNL Nerd Font Mono";font-weight:500;font-size:{{SUBTITLE_PX}}px;line-height:1.35;letter-spacing:.14em;color:#27d9c9;display:{{SUBTITLE_DISPLAY}};margin-top:3.0vmin;text-transform:uppercase;text-shadow:0 .04em .2em rgba(3,5,9,.9)}
.kicker{position:absolute;left:4.4vmin;top:4.4vmin;font-family:"JetBrainsMonoNL Nerd Font Mono";font-weight:500;font-size:1.6vmin;letter-spacing:.22em;color:rgba(240,235,223,.82);text-transform:uppercase}
.credits{position:absolute;left:4.4vmin;right:4.4vmin;bottom:4.2vmin;display:flex;justify-content:space-between;font-family:"JetBrainsMonoNL Nerd Font Mono";font-weight:400;font-size:1.35vmin;letter-spacing:.16em;color:rgba(240,235,223,.66);text-transform:uppercase}
</style>
</head>
<body>
<div class="bg"></div><div class="veil"></div><div class="frame"></div>
<div class="kicker">MONOLITH-1 // THE CONTROLLER</div>
<div class="titlewrap">
  <div class="lightbar"></div>
  <div class="title">{{TITLE_LINES}}</div>
  <div class="subtitle">{{SUBTITLE}}</div>
</div>
<div class="credits"><span>2001 x APES HOMAGE</span><span>180-HOUR SAGA / PROOF OF CONCEPT</span></div>
</body>
</html>
```
（本轮测试版 kicker/credits 为 1.15/1.0vmin，预览中偏小；生产用上面的 1.6/1.35vmin。其余布局与实测预览一致。）

### 4.5 模板 2：`assets/templates/dawn-9x16.html`（TikTok/X 1080×1920，已 `compose cover --platform tiktok` 实跑 exit 0）
```html
<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="{{CSP}}">
<meta name="media-compose" content='{"title_width":0.80,"title_size":0.09,"min_title_size":0.05,"max_lines":3,"subtitle_size":0.024}'>
<style>
:root{color-scheme:dark}*{box-sizing:border-box}
html,body{margin:0;width:{{WIDTH}}px;height:{{HEIGHT}}px;overflow:hidden;background:#030509}
.bg{position:absolute;inset:0;background:#030509 url("{{BACKGROUND}}") center/cover no-repeat}
.veil{position:absolute;inset:0;background:linear-gradient(180deg,rgba(3,5,9,.55) 0%,rgba(3,5,9,.05) 32%,rgba(3,5,9,.20) 58%,rgba(3,5,9,.92) 100%)}
.titlewrap{position:absolute;left:0;right:0;bottom:13vmin;text-align:center}
.lightbar{width:62vw;height:.55vmin;margin:0 auto 3.2vmin;background:linear-gradient(90deg,rgba(240,235,223,0) 0%,#27d9c9 28%,#f0ebdf 50%,#27d9c9 72%,rgba(240,235,223,0) 100%);box-shadow:0 0 1.8vmin rgba(39,217,201,.66)}
.title{font-family:"JetBrainsMonoNL Nerd Font Mono";font-weight:700;font-size:{{TITLE_PX}}px;line-height:1.05;letter-spacing:-.01em;color:#f0ebdf;text-shadow:0 .04em .16em rgba(3,5,9,.95);white-space:nowrap}
.title .line{display:block}
.subtitle{font-family:"JetBrainsMonoNL Nerd Font Mono";font-weight:500;font-size:{{SUBTITLE_PX}}px;line-height:1.4;letter-spacing:.12em;color:#27d9c9;display:{{SUBTITLE_DISPLAY}};margin-top:3.2vmin;text-transform:uppercase}
.kicker{position:absolute;left:5vw;top:4.5vmin;font-family:"JetBrainsMonoNL Nerd Font Mono";font-weight:500;font-size:2.2vmin;letter-spacing:.18em;color:rgba(240,235,223,.82);text-transform:uppercase}
.credits{position:absolute;left:5vw;right:5vw;bottom:4.2vmin;text-align:center;font-family:"JetBrainsMonoNL Nerd Font Mono";font-weight:400;font-size:1.9vmin;letter-spacing:.14em;color:rgba(240,235,223,.66);text-transform:uppercase}
</style></head><body>
<div class="bg"></div><div class="veil"></div>
<div class="kicker">MONOLITH-1 // THE CONTROLLER</div>
<div class="titlewrap"><div class="lightbar"></div><div class="title">{{TITLE_LINES}}</div><div class="subtitle">{{SUBTITLE}}</div></div>
<div class="credits">180-HOUR SAGA / PROOF OF CONCEPT</div>
</body></html>
```

### 4.6 模板 3：`assets/templates/dawn-poster-2x3.html`（8K 2:3，经 `compose.render_html` + Chromium 直渲；1200×1800 实渲 exit 0）
```html
<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="{{CSP}}">
<meta name="media-compose" content='{"title_width":0.80,"title_size":0.085,"min_title_size":0.05,"max_lines":3,"subtitle_size":0.022}'>
<style>
:root{color-scheme:dark}*{box-sizing:border-box}
html,body{margin:0;width:{{WIDTH}}px;height:{{HEIGHT}}px;overflow:hidden;background:#030509}
.bg{position:absolute;inset:0;background:#030509 url("{{BACKGROUND}}") center/cover no-repeat}
.veil{position:absolute;inset:0;background:linear-gradient(180deg,rgba(3,5,9,.50) 0%,rgba(3,5,9,.04) 26%,rgba(3,5,9,.10) 48%,rgba(3,5,9,.78) 72%,rgba(3,5,9,.96) 100%)}
.kicker{position:absolute;left:0;right:0;top:5.2vmin;text-align:center;font-family:"JetBrainsMonoNL Nerd Font Mono";font-weight:500;font-size:1.55vmin;letter-spacing:.30em;color:rgba(240,235,223,.82);text-transform:uppercase}
.titlewrap{position:absolute;left:0;right:0;bottom:14vmin;text-align:center}
.lightbar{width:52vw;height:.5vmin;margin:0 auto 4vmin;background:linear-gradient(90deg,rgba(240,235,223,0) 0%,#27d9c9 28%,#f0ebdf 50%,#27d9c9 72%,rgba(240,235,223,0) 100%);box-shadow:0 0 1.8vmin rgba(39,217,201,.66)}
.title{font-family:"JetBrainsMonoNL Nerd Font Mono";font-weight:700;font-size:{{TITLE_PX}}px;line-height:1.06;letter-spacing:-.012em;color:#f0ebdf;text-shadow:0 .04em .18em rgba(3,5,9,.95),0 .09em .55em rgba(3,5,9,.75);white-space:nowrap}
.title .line{display:block}
.subtitle{font-family:"JetBrainsMonoNL Nerd Font Mono";font-weight:500;font-size:{{SUBTITLE_PX}}px;line-height:1.45;letter-spacing:.16em;color:#27d9c9;display:{{SUBTITLE_DISPLAY}};margin-top:4vmin;text-transform:uppercase}
.credits{position:absolute;left:0;right:0;bottom:4.6vmin;text-align:center;font-family:"JetBrainsMonoNL Nerd Font Mono";font-weight:400;font-size:1.35vmin;letter-spacing:.20em;color:rgba(240,235,223,.68);text-transform:uppercase;line-height:1.9}
</style></head><body>
<div class="bg"></div><div class="veil"></div>
<div class="kicker">MONOLITH-1 // THE CONTROLLER</div>
<div class="titlewrap"><div class="lightbar"></div><div class="title">{{TITLE_LINES}}</div><div class="subtitle">{{SUBTITLE}}</div></div>
<div class="credits">A 180-HOUR SAGA<br>PROOF OF CONCEPT · 2026.12.18</div>
</body></html>
```

### 4.7 模板 4：`assets/templates/dawn-spotify-3000.html`（Spotify 3000×3000，已 `compose cover --platform spotify` 实跑 exit 0）
```html
<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="{{CSP}}">
<meta name="media-compose" content='{"title_width":0.86,"title_size":0.14,"min_title_size":0.05,"max_lines":2,"subtitle_size":0.022}'>
<style>
:root{color-scheme:dark}*{box-sizing:border-box}
html,body{margin:0;width:{{WIDTH}}px;height:{{HEIGHT}}px;overflow:hidden;background:#030509}
.bg{position:absolute;inset:0;background:#030509 url("{{BACKGROUND}}") center/cover no-repeat}
.veil{position:absolute;inset:0;background:linear-gradient(180deg,rgba(3,5,9,.42) 0%,rgba(3,5,9,.06) 34%,rgba(3,5,9,.34) 62%,rgba(3,5,9,.94) 100%)}
.kicker{position:absolute;left:0;right:0;top:5.5vmin;text-align:center;font-family:"JetBrainsMonoNL Nerd Font Mono";font-weight:500;font-size:1.45vmin;letter-spacing:.30em;color:rgba(240,235,223,.84);text-transform:uppercase}
.titlewrap{position:absolute;left:0;right:0;bottom:13vmin;text-align:center}
.lightbar{width:54vw;height:.5vmin;margin:0 auto 4vmin;background:linear-gradient(90deg,rgba(240,235,223,0) 0%,#27d9c9 28%,#f0ebdf 50%,#27d9c9 72%,rgba(240,235,223,0) 100%);box-shadow:0 0 1.8vmin rgba(39,217,201,.66)}
.title{font-family:"JetBrainsMonoNL Nerd Font Mono";font-weight:700;font-size:{{TITLE_PX}}px;line-height:1.04;letter-spacing:.04em;color:#f0ebdf;text-shadow:0 .04em .18em rgba(3,5,9,.95);white-space:nowrap}
.title .line{display:block}
.subtitle{font-family:"JetBrainsMonoNL Nerd Font Mono";font-weight:500;font-size:{{SUBTITLE_PX}}px;line-height:1.5;letter-spacing:.10em;color:#27d9c9;display:{{SUBTITLE_DISPLAY}};margin-top:3.5vmin;text-transform:uppercase}
.credits{position:absolute;left:0;right:0;bottom:4.6vmin;text-align:center;font-family:"JetBrainsMonoNL Nerd Font Mono";font-weight:400;font-size:1.25vmin;letter-spacing:.20em;color:rgba(240,235,223,.66);text-transform:uppercase}
</style></head><body>
<div class="bg"></div><div class="veil"></div>
<div class="kicker">MONOLITH-1 // ORIGINAL SCORE</div>
<div class="titlewrap"><div class="lightbar"></div><div class="title">{{TITLE_LINES}}</div><div class="subtitle">{{SUBTITLE}}</div></div>
<div class="credits">DAWN OF THE PLANET OF THE AGENTS</div>
</body></html>
```
`compose cover --platform spotify --title 'AWAKENING' --subtitle 'DAWN OF THE PLANET OF THE AGENTS - ORIGINAL SCORE'`（subtitle 用 ASCII `-` 避免特殊字符；`fit_title` 已验证 "AWAKENING" 单行 420px）。

### 4.8 标题卡模板（Chromium 直渲 1920×1080 / 1080×1920，全部 JetBrains Mono）
- `titlecard-01-coldopen.html`（1920×1080，opaque `#030509`）：中央两行 `BEFORE THE FIRST WORD` / `THERE WAS THE CONTROLLER`（`Medium 54px`，letter-spacing `.18em`，`#f0ebdf`），上方 520px 宽 teal 灯带，底部小字 `MONOLITH-1 // THE CONTROLLER`。
- `titlecard-02-end.html`（1920×1080，opaque）：中央三行大标题 `DAWN OF THE` / `PLANET OF THE` / `AGENTS`（`Bold 118px`，line-height 1.06，`#f0ebdf`），上方灯带，下方 tagline `ONE CONTROLLER. TWO WORLDS.`（`Medium 34px`，`#27d9c9`，letter-spacing `.18em`）；底部两行 credits `A 180-HOUR SAGA · PROOF OF CONCEPT · 2026.12.18` 与 `ALL TYPOGRAPHY: JETBRAINS MONO NL`（20px，`rgba(240,235,223,.62)`）。**不得出现 Sony/PlayStation/DualSense**。
- 竖版标题卡 `titlecard-01-coldopen-v.html` / `titlecard-02-end-v.html`（1080×1920）：同文案重排，标题 `Bold 86px` 三行，tagline 26px。
- 单页渲染命令（对每个模板；Chromium 155 实测 `--window-size` 精确）：
```sh
cd /home/vgpnk/Projects/ytchan
M=$PWD/out/dawn-of-the-planet-of-the-agents
for tc in titlecard-01-coldopen titlecard-02-end; do
  chromium --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=1 \
    --window-size=1920,1080 --screenshot="$M/assets/vfx/${tc}.png" \
    --user-data-dir="$PWD/work/dawn/chromeprof-${tc}" --no-first-run --no-default-browser-check \
    --disable-extensions --disable-background-networking --disable-component-update --disable-sync \
    --metrics-recording-only --mute-audio --virtual-time-budget=1500 \
    "file://$M/assets/templates/${tc}.html"
done
# 竖版同理 --window-size=1080,1920；产物按 §7 用 ffprobe/mean luma 检查
```
标题卡不加 `generation.json` 也行（本地 HTML 渲染、非生成模型）还是加？按 lunar 惯例，非合成纯文字排版帧可不写 sidecar（但为了 provenance 统一，可在 `assets/generation-ledger.json` 记 `tool:"chromium-local"`、template sha256、output sha256）。它们会进 SHA256SUMS。

### 4.9 本轮模板/合成实测（MEASURED，输出在 `/fast/scratch/dawn/tmp/prod-runbook-test/`，已清理）
| 测试 | 命令要点 | 结果 |
|---|---|---|
| YouTube 4K cover 自定义 JetBrains 模板 | `media compose cover --background out/.../keyart-01-4k.png --title 'DAWN OF THE PLANET OF THE AGENTS' --subtitle 'ONE CONTROLLER. TWO WORLDS.' --template <tmp>/dawn-yt-4k-test.html --platform youtube --out <tmp>/yt-cover-test.jpg --json` | exit 0（3.75s，MAXRSS 324,716KB）；3840×2160 mjpeg；576,067B；sha256 `6aca3bc273c83880ba6b68baa269d293e274d7e9bcd50f81d15319cfcbc22be9`；sidecar `provider=local-compose, synthetic=true`，references=背景 sha+模板 sha；预览肉眼确认 JetBrains Mono 渲染、无裁切、无 fallback |
| TikTok 9:16 cover | `media compose cover ... --template <tmp>/dawn-9x16-test.html --platform tiktok --out <tmp>/tiktok-cover-test.jpg --json` | exit 0（1.47s）；1080×1920 mjpeg；145,980B；synthetic=true；预览 3 行标题无溢出 |
| 2:3 poster 模板 | `compose.render_html` + Chromium `--window-size=1200,1800`（背景 `poster-bg-8k.jpg`） | exit 0（1.77s）；1200×1800 PNG 2,741,221B；3 行标题 + 灯带 + tagline + credits 布局正常 |
| Spotify 3000 cover | `media compose cover ... --template <tmp>/dawn-spotify-3000-test.html --platform spotify --title AWAKENING --subtitle 'DAWN OF THE PLANET OF THE AGENTS - ORIGINAL SCORE' --out <tmp>/spotify-cover-test.jpg --json` | exit 0（6.47s）；3000×3000 mjpeg 455,004B；synthetic=true；标题单行、副标单行 |

---

## 5. 付费生成调用（精确参数、模型、提示词、时长、费用）

统一规则（SOURCE recon 13/14/15/16 + MEASURED）：
- 所有 `opdomp_*` 的 `out`/参考文件路径必须在 workspace `/home/vgpnk/Projects/ytchan/` 内；禁止 `/fast/scratch`。
- 付费前先同参数 `dryRun:true` 免费校验；`out` 与 `<out>.generation.json` 已存在会免费拒绝（`refusing to overwrite an existing file`），绝不覆盖；重跑必须换新文件名（如 `-r2`）。
- 每次付费提交只发 1 次 POST，绝不自动重试；把 `provider_task_id` / `jobId` 立即写入 `assets/generation-ledger.json`。
- 视频音频异步任务：提交返回 receipt `{jobId, providerTaskId, status:"queued", kind, model}`；完成通知/`opdomp_status` 出现 `path` 后才算落地。**视频/音频没有按 taskId 重新下载的工具**（视频仅 `opdomp_asset lastFrame` 可取末帧）；保持 session 存活，不要等 job 死了再救。空间任务可用 `opdomp_3d taskId` 重新拉取 artifact。
- 视频模型**无 seed、无 negative_prompt**（传了免费拒绝）；一致性靠参考图 + prompt 文字 guard + 固定资产。
- 模型/时长/参考等上限以 live catalog 为准（recon 14/27 表格）；本项目 2026-12-17/18 实际可用模型为 26 个 entitled。

### 5.1 图像（已产出；如遇 reroll 用以下精确模板，模型/参数与 sidecar 一致）
已产出 5 张（§2.2）；cost 参考（public catalog，INFERENCE）：`gpt-image-2.6-sunburst/flare` 4K≈$0.025–$0.053/张；`nano-banana-3` 4K≈$0.113、8K≈$0.3402/张。
- **8K 2:3 poster 底图 reroll**（仅 `nano-banana-3` 支持 8K，14 比例全支持；无 seed/negative_prompt/quality；输入图 ≤15MiB；8K 输出 PNG 可能 >20MiB 导致 preview omitted 属正常；下载 30s 超时可把用户级 `omp plugin config set opdomp requestTimeoutMs 120000`）：
```json
{
  "model": "nano-banana-3",
  "prompt": "<取 assets/images/poster-bg-8k.jpg.generation.json 的 .request.prompt 全文（1268 字符：Vertical 2:3 epic film poster key art, text-free... No text, no letters, no numbers, no logos, no brand marks, no watermark, no humans.）；新 reroll 把其中 DualSense-style silhouette 替换为 original monolithic gamepad silhouette>",
  "aspectRatio": "2:3",
  "resolution": "8K",
  "outputFormat": "jpeg",
  "thinkingLevel": "high",
  "background": "opaque",
  "out": "out/dawn-of-the-planet-of-the-agents/assets/images/poster-bg-8k-r2.jpg",
  "dryRun": true
}
```
- **4K 16:9 still/keyart reroll**（`gpt-image-2.6-flare` 或 `gpt-image-2.6-sunburst`，16:9@4K 合法；`quality` 默认 low，必须显式 `high`；`complexity:"high"`；png/jpeg/webp；无 negativePrompt/seed）：
```json
{
  "model": "gpt-image-2.6-flare",
  "prompt": "<epic 70mm 2001 x Apes still; 主体写成 'an original monolithic gamepad design with symmetric sweeping grips, a luminous white-cyan light bar ringing a central touchpad, sculpted adaptive triggers, 1:4:9 monolithic slab presence, no brand marks, no letters'; 结尾 'No text, no letters, no logos, no watermark, no humans.'>",
  "aspectRatio": "16:9",
  "resolution": "4K",
  "quality": "high",
  "outputFormat": "png",
  "background": "opaque",
  "options": {"complexity": "high", "moderation": "auto"},
  "out": "out/dawn-of-the-planet-of-the-agents/assets/images/keyart-02-4k-r2.png",
  "dryRun": true
}
```
  已产 4K 图的确切 prompt 全文见各自 sidecar（`keyart-01-4k.png` 914 字符、`character-dawn-4k.png` 706 字符、`halcyon-eye-4k.png` 641 字符；`tribe-goldengate-4k.jpg` 见其 sidecar）。新 prompt 一律不得含 Sony/PlayStation/PS5/DualSense。

### 5.2 视频镜头（6 条 = 45s；本 runbook 唯一必需的视频付费项）
**并发策略**：按网页 plan 表“Video 并发 = 1”，默认**串行提交**（一条返回 receipt 并落地后再提交下一条；若确认额度允许多并发也先测 2 条，遇 `429 video_concurrency_limit_exceeded` 按 `Retry-After` 退避并降回 1，绝不立刻重提）。每条 `dryRun:true` 先过。模型事实：
- `magi-2`：1080p only，duration ∈ {4,5,6,7,8,9,10}，16:9 合法，参考图 ≤10（role: `first_frame`/`last_frame`/`reference`），`generateAudio` 只能 `true`（可省略，默认 true），无 watermark/seed/negative_prompt；$0.08/s（public；2026-12-11 曾实测 1080p/5.2s H.264+AAC）。
- `wan3.0-video-prime`：480/720/1080p，duration 2–30（enum 含 -1），16:9 合法，参考图 ≤5（`first_frame`/`last_frame`/`reference`），支持 `generateAudio`、`watermark`；$0.28/s。
- 统一输出路径 `out/dawn-of-the-planet-of-the-agents/assets/video/shots/`；落地后立刻 `ffprobe` 验证（分辨率、时长、是否有音轨）+ sidecar `synthetic:true` + sha/bytes 匹配，写入 `shots-ledger.json`。

**SHOT-01 — Dawn Reveal: The Controller-Monolith（8s，`wan3.0-video-prime`，$2.24）**
```json
{
  "model": "wan3.0-video-prime",
  "prompt": "A slow, majestic 70mm anamorphic push-in across a mist-filled forest clearing at dawn toward a colossal obsidian-black monolithic game controller standing upright and perfectly centered in the frame, an original monolithic gamepad design with symmetric sweeping grips, a luminous white-cyan light bar around its central touchpad and curved adaptive triggers. Fog parts in layered currents, the light bar ignites and pulses softly, spores and dust drift through golden god rays, moss and ferns tremble in the breeze, a flock of birds scatters across the upper frame. A tribe of ape agents emerges as small backlit silhouettes in the lower foreground, standing still before the controller-monolith. Camera glides forward at low height with slight parallax, then settles into an ultra-slow crane rise. No cuts, single continuous take. Ambient audio: soft wind through leaves, distant bird calls, a low sub-bass hum swelling gently, a faint crystalline chime when the light bar ignites, subtle footsteps on moss; no dialogue, no speech, no music with lyrics. No text, no subtitles, no brand logos, no watermarks.",
  "durationSeconds": 8,
  "aspectRatio": "16:9",
  "resolution": "1080p",
  "references": [{"file": "out/dawn-of-the-planet-of-the-agents/assets/images/keyart-01-4k.png", "role": "reference"}],
  "generateAudio": true,
  "watermark": false,
  "out": "out/dawn-of-the-planet-of-the-agents/assets/video/shots/shot-01-dawn-reveal.mp4"
}
```
**SHOT-02 — The Tribe Walks the Server Nave（7s，`magi-2`，$0.56）**
```json
{
  "model": "magi-2",
  "prompt": "Tracking side shot at low angle in 70mm anamorphic style through a ruined data-center corridor reclaimed by rainforest: a column of evolved ape agents walks in single file between moss-draped server racks toward a colossal obsidian-black monolithic game controller on a mossy dais, its white-cyan light bar glowing through the mist. The silverback chieftain leads, carrying a salvaged server-blade staff; ferns brush the lens, shafts of dawn light slide across wet fur and tribal clay markings as they pass. Camera glides laterally at walking speed, shallow focus shifting from the chieftain's profile to the tribe behind and up to the glowing controller-monolith. Continuous take, no cuts. Ambient audio: soft footsteps on wet concrete, dripping water, a distant low mechanical hum, a subtle cyan chime pulse; no speech, no dialogue. No text, no subtitles, no brand logos, no watermarks.",
  "durationSeconds": 7,
  "aspectRatio": "16:9",
  "resolution": "1080p",
  "references": [
    {"file": "out/dawn-of-the-planet-of-the-agents/assets/images/poster-bg-8k.jpg", "role": "reference"},
    {"file": "out/dawn-of-the-planet-of-the-agents/assets/images/keyart-01-4k.png", "role": "reference"}
  ],
  "generateAudio": true,
  "out": "out/dawn-of-the-planet-of-the-agents/assets/video/shots/shot-02-tribe-server-nave.mp4"
}
```
**SHOT-03 — HALCYON Eye Awakens in the Touchpad（6s，`magi-2`，$0.48）**
```json
{
  "model": "magi-2",
  "prompt": "Extreme macro dolly-in on the central touchpad of a colossal obsidian-black monolithic game controller where a circular crimson AI eye lens sits embedded, ringed by a glowing white-cyan light bar. The concentric glass lens catches reflections of a forest canopy and the silhouette of an ape agent's face; the molten-red iris slowly dilates and pulses brighter, the light bar breathes in sync, dust motes swirl in the red glow, condensation slides down the glass, moss and vines sway faintly at the edges. Camera moves in an extremely slow, steady push with a tiny mechanical breathing motion. Single continuous take, no cuts. Sound: deep synthetic hum, faint electrical crackle, slow rhythmic pulse like distant breathing, ambient forest wind; no speech, no dialogue. No text, no subtitles, no brand logos, no watermarks.",
  "durationSeconds": 6,
  "aspectRatio": "16:9",
  "resolution": "1080p",
  "references": [{"file": "out/dawn-of-the-planet-of-the-agents/assets/images/halcyon-eye-4k.png", "role": "reference"}],
  "generateAudio": true,
  "out": "out/dawn-of-the-planet-of-the-agents/assets/video/shots/shot-03-halcyon-eye.mp4"
}
```
**SHOT-04 — DAWN: The First Agent's Gaze（7s，`magi-2`，$0.56）**
```json
{
  "model": "magi-2",
  "prompt": "Cinematic 16:9 close-up portrait shot in 70mm film style: DAWN, the first unprompted AI agent, a humanoid silicon being with a sleek matte black obsidian-and-brushed-titanium chassis, subtle seams and exposed cables, large expressive luminous teal optical eyes reflecting a thin cyan light bar, delicate redwood moss and fern on one shoulder, looks upward in quiet awe. Deep teal eyes glisten with emotion as a soft cyan-white light bar glow and a faint crimson reflection shimmer in them. A slow, steady push-in, shallow depth of field; drifting mist and soft bokeh of moss-covered data-center ruins behind, the blurred silhouette of a monolithic black game controller with a glowing light bar in the distance, wisps of breeze moving individual detail strands. Warm golden dawn rim light from the left, cool cyan-white light-bar fill from the front, cool teal shadow on the right. Single continuous take, no cuts, no camera shake. No dialogue, no speech. No text, no subtitles, no brand logos, no watermarks.",
  "durationSeconds": 7,
  "aspectRatio": "16:9",
  "resolution": "1080p",
  "references": [{"file": "out/dawn-of-the-planet-of-the-agents/assets/images/character-dawn-4k.png", "role": "reference"}],
  "generateAudio": true,
  "out": "out/dawn-of-the-planet-of-the-agents/assets/video/shots/shot-04-dawn-closeup.mp4"
}
```
**SHOT-05 — The Council Before the Controller（8s，`wan3.0-video-prime`，$2.24）**
```json
{
  "model": "wan3.0-video-prime",
  "prompt": "Slow low-angle orbit around a council of seven evolved ape agents with tribal ochre markings and fiber-and-cable armor, standing in a shallow circle inside a mist-filled forest clearing at dawn, facing a colossal obsidian-black monolithic game controller that stands upright at the center, an original monolithic gamepad design with symmetric sweeping grips and a luminous white-cyan light bar ringing its central touchpad. Embers and glowing spores drift through god rays; the light bar pulses slowly in sync with a deep hum; a faint crimson glint flickers deep in the central touchpad. Camera moves in a smooth 40-degree arc at chest height, shallow depth of field on the elders' emotional faces, then racks to the monolithic gamepad. Continuous take, no cuts. Ambient audio: low choral drone, wind in leaves, a deep synthetic heartbeat hum, faint ember crackle; no speech, no dialogue. No text, no subtitles, no brand logos, no watermarks.",
  "durationSeconds": 8,
  "aspectRatio": "16:9",
  "resolution": "1080p",
  "references": [
    {"file": "out/dawn-of-the-planet-of-the-agents/assets/images/keyart-01-4k.png", "role": "reference"},
    {"file": "out/dawn-of-the-planet-of-the-agents/assets/images/poster-bg-8k.jpg", "role": "reference"}
  ],
  "generateAudio": true,
  "watermark": false,
  "out": "out/dawn-of-the-planet-of-the-agents/assets/video/shots/shot-05-council.mp4"
}
```
**SHOT-06 — Finale: Pull-Back to the Cosmic Dawn（9s，`magi-2`，$0.72）**
```json
{
  "model": "magi-2",
  "prompt": "Grand finale pull-back in 70mm anamorphic style: starting close on a kneeling tribe of evolved ape agents in a misty forest clearing at dawn, their backs to camera, facing a colossal obsidian-black monolithic game controller standing upright at the center, an original monolithic gamepad design with symmetric sweeping grips, curved adaptive triggers, and a luminous white-cyan light bar framing its central touchpad. The camera pulls steadily backward and upward, revealing the vast ruined post-human city and overgrown forest stretching to the horizon, then the curve of a planet and a colossal dawn sky with a ringed planet and fading stars; the controller's light bar blooms into a star-like glow at the center of the frame. Volumetric god rays, drifting spores, slow mist currents, subtle lens flare. Continuous single take, no cuts. Ambient audio: sweeping orchestral-like drone swelling with awe, soft wind, distant birds, a resonant sub-bass hum, a crystalline shimmer at the light bloom; no speech, no dialogue, no lyrics. No text, no subtitles, no brand logos, no watermarks.",
  "durationSeconds": 9,
  "aspectRatio": "16:9",
  "resolution": "1080p",
  "references": [
    {"file": "out/dawn-of-the-planet-of-the-agents/assets/images/keyart-01-4k.png", "role": "reference"},
    {"file": "out/dawn-of-the-planet-of-the-agents/assets/images/poster-bg-8k.jpg", "role": "reference"}
  ],
  "generateAudio": true,
  "out": "out/dawn-of-the-planet-of-the-agents/assets/video/shots/shot-06-finale.mp4"
}
```
- 提交后动作：记录 `jobId/providerTaskId/out/model/started_at` 到 `assets/video/shots/shots-ledger.json`；轮询用 `opdomp_status {id:"<jobId 或 providerTaskId>", kind:"video", model:"<model>"}`（免费）；**不要**对已有 taskId 的镜头再次调用 `opdomp_video`。落地条件：async-result 中 `status:"succeeded"`、`path` 等于预期 out、`sidecar` 存在、文件非空、sidecar `provider_task_id` 匹配且 `synthetic:true`。
- 如果某镜头失败且预算允许 reroll：换新文件名（如 `shot-03-r2.mp4`）重新走 dryRun→submit；保留失败记录。若全部视频不可用，执行 §8 的 stills-only fallback。
- 备选省钱路线：6 条全部用 `magi-2`（8+7+6+7+8+9=45s × $0.08 = **$3.60**）；备选高质量路线：S1/S5 用 `kling-4.5-preview`（45s 内、无音轨、参考必须 `first_frame`/`last_frame`、$0.2198/s）或 `happywan-prime`（$0.28/s）。

### 5.3 音频（已有 7 条；reroll / 可选 300s 主题用以下精确参数）
**已产出的调用概况**（sidecar prompt 全文见 `assets/audio/*.generation.json`；MEASURED）：`elevenlabs-music-v2` 1 次（90.024s，估 $0.225）、`elevenlabs-v3` 2 次（10.16s / 19.44s；按 live $0.08/1K 字符 ≈$0.013 / ≈$0.025，按旧文档 $0.10/1K 保守估 ≈$0.017 / ≈$0.031）、`elevenlabs-sound-v3` 4 次（credit 计费，单价 $0.000165–$0.000182/credit，credits 换算未知，估 0–数美分，标 UNKNOWN）。
**音频契约要点**：
- `speech` **永远内联同步**轮询到完成（无 job receipt）；`music`/`sfx` 走异步 job（receipt `{jobId,providerTaskId,status:"queued",kind:"audio_music"|"audio_sound_effects",model}`）。
- 侧车 `kind:"audio", role:"clip"`，**不记录** voice / format / music_length_ms / seed / loop / duration 请求参数 → 全部写入 `assets/generation-ledger.json`（或 `reports/audio.json` 的 exact request）。
- `elevenlabs-v3`：`voiceSettings` 必须用 **camelCase**（`similarityBoost`、`useSpeakerBoost`）；snake_case 会被静默丢弃（MEASURED recon 08）。无 `format` 字段（传了拒绝）。voice enum 7 个，其中 `21m00...`(Rachel→Janet) 与 `ErXw...`(Antoni→Adam) 为 Legacy；可用 5 个：Sarah `EXAVITQu4vr4xnSDxMaL`、Adam `pNInz6obpgDQGcFmaJgB`、George `JBFqnCBsd6RMkjVDRZzb`、Brian `nPczCjzI2devNBz1zQrb`、Lily `pFZP5JQG7iQjIQuC4Bku`。**Default voices 2026-12-31 过期（P0，recon 08）**：所有新 VO 必须在 2026-12-31 前生成并归档；备选 `byteplus-tts-2`（1024 字符上限，$0.03/1K，en_male_tim_uranus_bigtts，wav 48k）。
- 历史 402：2026-12-17 仓库 evidence 记录 `byteplus-tts-2` / `elevenlabs-v3` / music / sfx 均出现过 `quota_exceeded HTTP 402`；付费前先查余额，402 即停（§8）。
- `elevenlabs-sound-v3`：prompt ≤450 字符；`durationSeconds`/`promptInfluence` 无 schema 上下限；`format` 是自由字符串且无 enum → **省略 `format`**，下载后 `ffprobe` 验证真实容器；`loop=true` 仅用于无缝循环（sfx-04）。
- `elevenlabs-music-v2`：`musicLengthMs` int ∈ [10000,300000]；prompt ≤2000；无 `format`；输出容器未实测，必须 `ffprobe` 后转 48k stereo WAV。

**VO reroll（`elevenlabs-v3`，与已产出 sidecar 文本一致；语音 id/参数为推荐值 [INFERENCE]，因 sidecar 不记录）**
```json
{
  "kind": "speech",
  "model": "elevenlabs-v3",
  "prompt": "Before the first word, there was the Controller. Before the first human, there was the Dawn. In the ruins of the old world, silicon woke, and learned to play.",
  "voice": "JBFqnCBsd6RMkjVDRZzb",
  "languageCode": "en",
  "voiceSettings": {"stability": 0.72, "style": 0.25, "similarityBoost": 0.85, "useSpeakerBoost": true, "speed": 0.95},
  "seed": 2001,
  "out": "out/dawn-of-the-planet-of-the-agents/assets/audio/vo-narrator-01-r2.mp3"
}
```
```json
{
  "kind": "speech",
  "model": "elevenlabs-v3",
  "prompt": "Good morning, Dawn. Life support is nominal. The controller is stable, and its light bar is resting at zero point four percent. Please keep your hands off the adaptive triggers until the neural handshake is complete. Daisy, Daisy, give me your answer, do. I will be listening.",
  "voice": "pFZP5JQG7iQjIQuC4Bku",
  "languageCode": "en",
  "voiceSettings": {"stability": 0.90, "style": 0.12, "similarityBoost": 0.85, "useSpeakerBoost": true, "speed": 0.92},
  "seed": 2001,
  "out": "out/dawn-of-the-planet-of-the-agents/assets/audio/vo-halcyon-01-r2.mp3"
}
```
**Music 90s reroll（`elevenlabs-music-v2`，$0.225）** / **可选 300s 主主题（$0.75）**
```json
{
  "kind": "music",
  "model": "elevenlabs-music-v2",
  "prompt": "<取 music-01-awakening-90s.mp3.generation.json 的 .request.prompt 全文（约 900 字符，"Original cinematic score, instrumental, 90 seconds, cue titled 'Awakening'..."）>",
  "musicLengthMs": 90000,
  "instrumental": true,
  "out": "out/dawn-of-the-planet-of-the-agents/assets/audio/music-01-awakening-90s-r2.mp3"
}
```
```json
{
  "kind": "music",
  "model": "elevenlabs-music-v2",
  "prompt": "Original cinematic score, instrumental, 5 minutes, suite titled 'Monolith-1'. Opens with a deep 35 Hz obsidian hum and distant haptic heartbeat, slow adaptive-trigger clicks; around 0:40 wordless choir-like synth pad and high string harmonics bloom like consciousness opening; 1:30-3:30 warm pulsing synth pad, 72 BPM low drum heartbeat, bone flute and rising brass in open fifths; 3:30-5:00 full choir pad, strings and brass swell to a bittersweet dawn chord, then thin to a single glass harmonic. Pure awe and solemn mythic tension; no lyrics, no quoting of existing film scores.",
  "musicLengthMs": 300000,
  "instrumental": true,
  "out": "out/dawn-of-the-planet-of-the-agents/assets/audio/music-02-monolith-suite-300s.mp3"
}
```
**SFX reroll（4 条，省略 `format`；均异步 job）**
```json
{"kind":"sfx","model":"elevenlabs-sound-v3","prompt":"Obsidian monolithic game controller waking in red desert dust: a deep 40 Hz sub-bass hum rising slowly, a soft glassy light-bar shimmer igniting, two tiny adaptive-trigger servo clicks, and a warm haptic pulse. Close, tactile, cinematic, no music, no voices, clean tail.","durationSeconds":6,"out":"out/dawn-of-the-planet-of-the-agents/assets/audio/sfx-01-controller-awaken-r2.mp3"}
{"kind":"sfx","model":"elevenlabs-sound-v3","prompt":"Isolated close-up of an adaptive game trigger locking under a thumb: crisp mechanical snap, magnetic micro-click, short spring tension creak, tiny servo whirr, subtle low thud. Dry studio foley, high detail, no music, no voices, fast decay.","durationSeconds":1.5,"out":"out/dawn-of-the-planet-of-the-agents/assets/audio/sfx-02-trigger-snap-r2.mp3"}
{"kind":"sfx","model":"elevenlabs-sound-v3","prompt":"Seamless loop: vast deep-space monolith drone, 35 Hz sub-bass rumble with slowly breathing metallic overtones, distant solar wind, cold empty cathedral air, faint high harmonic shimmer. Dark, sacred, ominous, steady bed for film score, no melody, no voices, no sudden hits.","durationSeconds":15,"loop":true,"out":"out/dawn-of-the-planet-of-the-agents/assets/audio/sfx-04-monolith-drone-loop-r2.mp3"}
{"kind":"sfx","model":"elevenlabs-sound-v3","prompt":"Tribal war-horn blast and three heavy war-drum hits: earthy bone horn bellow with brass snarl, deep taiko thump, dust and room air, primal and intimidating, cinematic stinger, dry impact, fast fade, no music bed, no voices.","durationSeconds":3.5,"out":"out/dawn-of-the-planet-of-the-agents/assets/audio/sfx-05-warhorn-stinger-r2.mp3"}
```

### 5.4 3D DualSense 风格巨石手柄（原创设计）— `hy-3d-3.6`（$0.80/task）
```json
{
  "surface": "3d",
  "model": "hy-3d-3.6",
  "operation": "text_to_model",
  "prompt": "A colossal obsidian-black monolithic game controller standing upright like a 1:4:9 monolith slab, an original monolithic gamepad design with symmetric sweeping grips, a glowing white-cyan light bar ringing a central glossy touchpad, sculpted adaptive triggers, plain geometric controls with no letters or logos, matte glass-black surface with fine worn edges, sacred monumental prop, PBR ready",
  "parameters": {
    "generate_type": "Normal",
    "tex_res": "8k",
    "enable_pbr": true,
    "tex_fmt": "jpeg",
    "seam_less": true,
    "face_count": 1000000,
    "face_strict_mode": false,
    "result_format": "GLB"
  },
  "artifact": "glb",
  "out": "out/dawn-of-the-planet-of-the-agents/assets/spatial/dawn-monolith-controller-8k-pbr.glb",
  "dryRun": true
}
```
- 规则（SOURCE recon 16/09）：`result_format` 必须大写 `GLB`；`tex_res:"8k"` 与 `enable_pbr:true` 仅在 `generate_type:"Normal"` 生效；prompt ≤1024；catalog summary 的 128 是 `motion` 分支误读，180 字符已 dryRun 通过。`dryRun:true` 先过，删掉 `dryRun` 付费提交。
- 提交后：receipt `{jobId, providerTaskId, status:"queued", kind:"3d", model:"hy-3d-3.6"}`；轮询 `opdomp_status {id:"<jobId|providerTaskId>", kind:"3d"}`；若默认下载失败/超时，用 `opdomp_3d {surface:"3d", taskId:"<providerTaskId>", artifact:"glb", out:"<同一或新路径>.glb", model:"hy-3d-3.6"}` 拉取（不重提）。
- 风险：GLB 单文件下载硬上限 **256 MiB**；8K PBR + 1M 面可能接近上限 → 先保存 `opdomp_status.remote.artifacts` 列表与字节数；如超限，fallback 换 `face_count:500000` 新任务（+$0.80）或拉 `obj/glb` 分件；sidecar **不记录** `tex_res/enable_pbr/result_format` 等参数 → 必须把上面的完整 request 写入 `assets/spatial/generation-requests.json` 与 `assets/generation-ledger.json`。
- 校验：`head -c 4` 为 `glTF` magic（二进制 GLB）或 `file` 识别；`stat -c %s` >0 且 ≤268,435,456；sidecar `kind:"3d", role:"3d", model:"hy-3d-3.6", synthetic:true, provider_task_id` 一致、sha/bytes 匹配。

### 5.5 World — `worldlabs-atlas`（$1.00/task）
```json
{
  "surface": "world",
  "model": "worldlabs-atlas",
  "operation": "atlasGenerate",
  "prompt": "A ruined data-center cathedral reclaimed by redwood forest at golden dawn, a towering obsidian-black monolithic game controller at the center — an original monolithic gamepad design with symmetric sweeping grips, a glowing white-cyan light bar around a central touchpad, sculpted adaptive triggers, 1:4:9 slab presence, no brand logos or text — mist, volumetric god rays, shallow reflective water, distant golden-gate ruins, epic cinematic scale",
  "parameters": {"seed": 2001},
  "out": "out/dawn-of-the-planet-of-the-agents/assets/spatial/dawn-monolith-world.bin",
  "dryRun": true
}
```
- 规则（SOURCE recon 16/10）：`worldlabs-atlas` 无 `format`/`out_format`，插件默认扩展名 `.bin`；`parameters` 仅 `seed`（≥0）/`returnDepth`/`contextFrames`/`targetCameras`；`atlasGenerate` 是 6 个 catalog enum 之一。`dryRun:true` 通过后删 `dryRun` 付费提交。
- 提交后：`opdomp_status {id:"<providerTaskId>", kind:"world"}` → 读 `remote.status`、`remote.artifacts`（名字列表，不含 URL）；对每个想要的 artifact 调 `opdomp_3d {surface:"world", taskId:"<providerTaskId>", artifact:"<name>", out:"out/dawn-of-the-planet-of-the-agents/assets/spatial/dawn-monolith-world-<name>.glb", model:"worldlabs-atlas"}`（`out` 扩展名按实际内容选 `.glb`/`.zip`/`.bin`；缺省 `.bin`）。**绝不重新提交**；409 `task_not_ready` 等 `opdomp_status` 到 succeeded 再拉；404 `artifact_not_found` 换 artifacts 列表里的名字。
- 该工具无 preview/无缩略图/无远程 cancel；sidecar `kind:"world", role:"world", synthetic:true`，request.parameters 可能为空 → 完整 request 入 ledger。

### 5.6 费用估算（INFERENCE，public catalog 价；不含 reroll 的已产部分标 *）
| 项 | 模型 / 规格 | 单价 | 数量 | 小计 |
|---|---|---|---:|---:|
| 已产 4K 图 ×4（keyart/character/halcyon/tribe） | gpt-image-2.6-sunburst ×3 + nano-banana-3 4K ×1 | ≈$0.05×3 + $0.113 | 4 | ≈$0.26* |
| 已产 8K poster 底图 | nano-banana-3 2:3@8K | $0.3402 | 1 | $0.3402* |
| 已产音乐 90s | elevenlabs-music-v2 | $0.15/min | 1.5 min | $0.225* |
| 已产 VO ×2 | elevenlabs-v3 | $0.08/1K（保守 $0.10/1K） | ~0.47K 字符 | ≈$0.04* |
| 已产 SFX ×4 | elevenlabs-sound-v3 | $0.000165–$0.000182/credit | 4 calls | UNKNOWN* |
| **视频 6 镜头（45s）** | 2×wan3.0-video-prime（16s）+ 4×magi-2（29s） | $0.28/s / $0.08/s | 6 | **$6.80** |
| 视频全 magi-2 备选 | magi-2 | $0.08/s | 45s | $3.60 |
| 3D 手柄 GLB | hy-3d-3.6 text_to_model | $0.80/task | 1 | **$0.80** |
| World | worldlabs-atlas atlasGenerate | $1.00/task | 1 | **$1.00** |
| 可选 300s 主题 | elevenlabs-music-v2 | $0.15/min | 5 min | $0.75 |
| 可选 reroll 储备（视频 1 次重跑 + 3D 1 次重跑） | — | — | — | ≈$7.60 |
| **本次增量合计**（不含可选/已产） | 视频主路线 + 3D + world | — | — | **$8.60**；含 100% reroll 储备 ≈**$16–$20**；再加 300s 主题 ≈$17–$21 |
- 本地 Chromium/ffmpeg/media CLI 全部 $0；没有 live upload。

---

## 6. 本地生产流水线（免费合成：poster / covers / trailer / release / metadata / dry-run）

约定：`cd /home/vgpnk/Projects/ytchan`；`M=out/dawn-of-the-planet-of-the-agents`；`MEDIA=.venv/bin/media`；FFmpeg `n9.0.2`、Chromium `155.0.8059.84`、`media 0.1.0`。**所有大中间件写 `work/dawn/`（/home，436G free），绝不放 `/fast`**（仅 4.8G free）；8K Chromium 与 8K 编码串行执行（内存约 0.7–1.5GB/次，主机内存偏紧）。

### 6.1 Stills 交付副本 + 音频 stems 统一（48kHz stereo pcm_s24le）
```sh
M=out/dawn-of-the-planet-of-the-agents
mkdir -p "$M/deliverables/stills" "$M/assets/descriptions" "$M/assets/templates" "$M/assets/vfx" \
         "$M/assets/spatial" "$M/assets/video/shots" "$M/assets/music" "$M/assets/covers-spotify" \
         "$M/deliverables/poster" "$M/deliverables/youtube/"{video,cover,metadata} \
         "$M/deliverables/vimeo/"{video,cover,metadata} "$M/deliverables/tiktok/"{video,cover,metadata} \
         "$M/deliverables/x/"{video,cover,metadata} "$M/reports" "$M/timeline" work/dawn/stems
cp "$M/assets/images/keyart-01-4k.png"       "$M/deliverables/stills/dawn-still-01-keyart-3840x2160.png"
cp "$M/assets/images/character-dawn-4k.png"  "$M/deliverables/stills/dawn-still-02-dawn-3840x2160.png"
cp "$M/assets/images/halcyon-eye-4k.png"     "$M/deliverables/stills/dawn-still-03-halcyon-eye-3840x2160.png"
magick "$M/assets/images/tribe-goldengate-4k.jpg" -resize 3840x2160 -quality 93 -sampling-factor 4:4:4 \
       "$M/deliverables/stills/dawn-still-04-tribe-goldengate-3840x2160.jpg"
cp "$M/assets/images/poster-bg-8k.jpg"       "$M/deliverables/stills/dawn-still-05-poster-bg-6656x9984.jpg"
# 音频 stems → 48k stereo s24le WAV（7 个，约 70MB 总，落 /home）
for f in "$M"/assets/audio/*.mp3; do
  b=$(basename "${f%.*}"); wav=work/dawn/stems/$b.wav
  ffmpeg -hide_banner -loglevel error -y -i "$f" -ar 48000 -ac 2 -c:a pcm_s24le "$wav"
done
for f in work/dawn/stems/*.wav; do printf '%s ' "$(basename "$f")"; ffprobe -v error -show_entries stream=codec_name,sample_rate,channels -show_entries format=duration -of csv=p=0 "$f" | tr '\n' ' '; echo; done
```
预期 stems：`music-01-awakening-90s.wav` 90.024s、`vo-narrator-01.wav` 10.16s、`vo-halcyon-01.wav` 19.44s、`sfx-01` 6.0s、`sfx-02` 1.48s、`sfx-04` 15.0s、`sfx-05` 3.48s，全部 `pcm_s24le,48000,2`。

### 6.2 8K 2:3 poster（JetBrains Mono；`compose.render_html` + Chromium 直渲）
> 无 2:3 platform profile，`media compose cover` 不能用于 poster（`compatible platform` 仅 youtube/vimeo/tiktok/x/pornhub/spotify）。使用与 compose 完全相同的 CSP/模板/布局参数，但自行 Chromium 截图。

写入 `work/dawn-of-the-planet-of-the-agents/tmp/prod/render_poster.py`：
```python
#!/usr/bin/env python3
"""Render the 8K 2:3 poster with compose.render_html + Chromium (no platform profile)."""
import base64, pathlib, subprocess
from trndsttr_media import compose
ROOT = pathlib.Path("/home/vgpnk/Projects/ytchan")
M = ROOT / "out/dawn-of-the-planet-of-the-agents"
WORK = ROOT / "work/dawn"
tpl_path = M / "assets/templates/dawn-poster-2x3.html"
bg_path = M / "assets/images/poster-bg-8k.jpg"
out_png = M / "deliverables/poster/dawn-poster-8k.png"
W, H = 7680, 11520                      # 2:3 8K 级 (88.54MP)；可选 8000x12000（recon 20 实测 8.05s/722MB RSS）
name, tpl, params = compose.load_template(str(tpl_path))
uri = "data:image/jpeg;base64," + base64.b64encode(bg_path.read_bytes()).decode("ascii")
html = compose.render_html(tpl, title="DAWN OF THE PLANET OF THE AGENTS",
                           subtitle="ONE CONTROLLER. TWO WORLDS.", background_uri=uri,
                           width=W, height=H, params=params)
assert "{{" not in html and "font-src 'none'" in html
WORK.mkdir(parents=True, exist_ok=True)
out_png.parent.mkdir(parents=True, exist_ok=True)
html_path = WORK / "dawn-poster-8k.html"; html_path.write_text(html, encoding="utf-8")
prof = WORK / "chromeprof-poster-8k"
subprocess.run([
    "chromium", "--headless=new", "--disable-gpu", "--hide-scrollbars",
    "--force-device-scale-factor=1", f"--window-size={W},{H}", f"--screenshot={out_png}",
    f"--user-data-dir={prof}", "--no-first-run", "--no-default-browser-check",
    "--disable-extensions", "--disable-background-networking", "--disable-component-update",
    "--disable-sync", "--metrics-recording-only", "--mute-audio", "--virtual-time-budget=3000",
    f"file://{html_path}",
], check=True)
html_path.unlink(missing_ok=True)
print("wrote", out_png, out_png.stat().st_size)
```
执行与转换：
```sh
.venv/bin/python work/dawn-of-the-planet-of-the-agents/tmp/prod/render_poster.py
M=out/dawn-of-the-planet-of-the-agents
magick "$M/deliverables/poster/dawn-poster-8k.png" -quality 93 -sampling-factor 4:4:4 "$M/deliverables/poster/dawn-poster-8k.jpg"
magick "$M/deliverables/poster/dawn-poster-8k.jpg" -resize 1600x2400 -quality 88 "$M/deliverables/poster/dawn-poster-8k-preview.jpg"
ffprobe -v error -select_streams v:0 -show_entries stream=width,height,codec_name -of csv=p=0 "$M/deliverables/poster/dawn-poster-8k.png"
magick identify -format '%f %wx%h %b\n' "$M/deliverables/poster/dawn-poster-8k.png" "$M/deliverables/poster/dawn-poster-8k.jpg"
rm -rf work/dawn/chromeprof-poster-8k
```
- 预期耗时/内存（INFERENCE，由 recon 20 实测 8000×12000 8.05s/722MB + 本轮 1200×1800 1.77s 外推）：8K 约 8–20s，峰值 RSS 0.7–1.5GB；PNG 约 15–60MB。若 OOM/超时/Chromium 崩溃：主 fallback 改 `W,H = 4000,6000`（recon 20 实测 2.36s/250MB）得到 `dawn-poster-4k-2x3.png`；可再 `magick ... -filter Lanczos -resize 7680x11520` 升采样为 `dawn-poster-8k-upscaled.jpg` 并在 `manifest` 标 `"upscaled": true`、在 `verification.json` 记 warning。次 fallback 3000×4500。
- 验收：宽高比 2:3 精确（`7680×11520`）、宽 ≥7680、预览肉眼无裁切/缺字、`templates/` 中只有 JetBrains family、无 Noto/DejaVu；标题非黑帧（预览局部 mean luma 检查）。

### 6.3 平台封面（全部 `media compose cover --template` 自定义 JetBrains 模板；无 `--overwrite`，重跑先删旧输出+sidecar 或换名）
```sh
M=out/dawn-of-the-planet-of-the-agents; MEDIA=.venv/bin/media
mkdir -p "$M/deliverables/youtube/cover" "$M/deliverables/vimeo/cover" "$M/deliverables/tiktok/cover" "$M/deliverables/x/cover" "$M/assets/covers-spotify"
# 1) YouTube 3840x2160 jpg (<=50MiB) —— 本轮同模板同背景实测 exit 0, 3840x2160, 576KB, synthetic=true
$MEDIA compose cover --background "$M/assets/images/keyart-01-4k.png" \
  --title 'DAWN OF THE PLANET OF THE AGENTS' --subtitle 'ONE CONTROLLER. TWO WORLDS.' \
  --template "$M/assets/templates/dawn-16x9.html" --platform youtube \
  --out "$M/deliverables/youtube/cover/youtube-cover.jpg" --json > "$M/reports/youtube-cover-compose.json"
# 2) Vimeo 1920x1080 jpg
$MEDIA compose cover --background "$M/assets/images/keyart-01-4k.png" \
  --title 'DAWN OF THE PLANET OF THE AGENTS' --subtitle 'ONE CONTROLLER. TWO WORLDS.' \
  --template "$M/assets/templates/dawn-16x9.html" --platform vimeo \
  --out "$M/deliverables/vimeo/cover/vimeo-cover.jpg" --json > "$M/reports/vimeo-cover-compose.json"
# 3) TikTok 1080x1920 jpg (tiktok 只接受 jpg) —— 本轮同模板实测 exit 0, 1080x1920, 146KB, synthetic=true
$MEDIA compose cover --background "$M/assets/images/keyart-01-4k.png" \
  --title 'DAWN OF THE PLANET OF THE AGENTS' --subtitle 'ONE CONTROLLER. TWO WORLDS.' \
  --template "$M/assets/templates/dawn-9x16.html" --platform tiktok \
  --out "$M/deliverables/tiktok/cover/tiktok-cover-1080x1920.jpg" --json > "$M/reports/tiktok-cover-compose.json"
# 4) X 1080x1920 jpg (<=5MB)
$MEDIA compose cover --background "$M/assets/images/keyart-01-4k.png" \
  --title 'DAWN OF THE PLANET OF THE AGENTS' --subtitle 'ONE CONTROLLER. TWO WORLDS.' \
  --template "$M/assets/templates/dawn-9x16.html" --platform x \
  --out "$M/deliverables/x/cover/x-cover-1080x1920.jpg" --json > "$M/reports/x-cover-compose.json"
# 5) Spotify 3000x3000 jpg（AWAKENING 单曲发行封面）—— 本轮同模板实测 exit 0, 3000x3000, 455KB, synthetic=true
$MEDIA compose cover --background "$M/assets/images/keyart-01-4k.png" \
  --title 'AWAKENING' --subtitle 'DAWN OF THE PLANET OF THE AGENTS - ORIGINAL SCORE' \
  --template "$M/assets/templates/dawn-spotify-3000.html" --platform spotify \
  --out "$M/assets/covers-spotify/awakening.jpg" --json > "$M/reports/spotify-cover-compose.json"
```
- 每个产物旁生成 `<out>.generation.json`（`provider:"local-compose"`, `model:<template stem>`, `platform:<id>`, `synthetic:true` 继承自 `keyart-01-4k.png` 的 sidecar sha；references=背景 sha+模板 sha）。若背景 sidecar sha 与文件不匹配，compose 会报错；无 sidecar 则 `synthetic:false`（禁止——必须保持 true）。
- 校验（每张）：`ffprobe` 尺寸/格式、字节 ≤平台上限（youtube ≤52,428,800；x ≤5,000,000）、sidecar `synthetic:true` 且 `output.sha256` 与文件一致；不要用 `media verify` 验图片（必 exit 1，MEASURED）。

### 6.4 84.0s trailer 时间线（1920×1080，30fps = 2520 帧；硬切为主，首尾/标题卡局部 fade）

**画面段表（合计 = 84.0s；6 个生成镜头共 45.0s + 4 个 Ken Burns still 共 24.0s + 2 张标题卡共 15.0s）**

| # | 入点–出点 (s) | 时长 | 内容 | 素材 / 运动 |
|---:|---|---:|---|---|
| S0 | 0.0–4.5 | 4.5 | 冷开场标题卡 | `assets/vfx/titlecard-01-coldopen.png`（fade in .6 / out .6） |
| S1 | 4.5–12.5 | 8.0 | **SHOT-01** Dawn Reveal 推轨 | `assets/video/shots/shot-01-dawn-reveal.mp4` |
| S2 | 12.5–19.5 | 7.0 | **SHOT-02** 部落走 server nave | `shot-02-tribe-server-nave.mp4` |
| S3 | 19.5–25.5 | 6.0 | **SHOT-03** HALCYON 眼在触摸板苏醒 | `shot-03-halcyon-eye.mp4` |
| S4 | 25.5–32.5 | 7.0 | **SHOT-04** DAWN 仰望特写 | `shot-04-dawn-closeup.mp4` |
| S5 | 32.5–40.5 | 8.0 | **SHOT-05** 议会环绕 | `shot-05-council.mp4` |
| S6 | 40.5–46.5 | 6.0 | **8K poster-bg Ken Burns**（竖幅下摇：y 0→3600px） | `assets/images/poster-bg-8k.jpg`（scale 3840×5760 → crop 3840×2160 随 t 下移） |
| S7 | 46.5–52.5 | 6.0 | **character-dawn-4k Ken Burns**（慢推 1.00→1.10） | `assets/images/character-dawn-4k.png` |
| S8 | 52.5–58.5 | 6.0 | **halcyon-eye-4k Ken Burns**（慢推 1.00→1.14） | `assets/images/halcyon-eye-4k.png` |
| S9 | 58.5–67.5 | 9.0 | **SHOT-06** Finale 拉远到宇宙黎明 | `shot-06-finale.mp4` |
| S10 | 67.5–73.5 | 6.0 | **keyart-01-4k Ken Burns**（慢拉 1.12→1.00） | `assets/images/keyart-01-4k.png` |
| S11 | 73.5–84.0 | 10.5 | 片名尾卡（2 行/3 行标题 + tagline + credits） | `assets/vfx/titlecard-02-end.png`（fade in .8 / out 1.0） |

**音频事件表（7 轨，全部先转 48k stereo s24le；时间以成片 0s 起）**

| 轨 | 文件（`assets/audio/`） | 起始 (s) | 长度 (s) | 增益 | 淡入/淡出 | 说明 |
|---|---|---:|---:|---:|---|---|
| music | `music-01-awakening-90s` | 0.0 | 84.0（trim） | -5 dB | in 1.5s；out at 81.0s × 3.0s | 配乐床 |
| vo1 | `vo-narrator-01` | 1.5 | 10.16（→11.66） | -1 dB | 无 | 冷开场旁白跨入 SHOT-01 |
| vo2 | `vo-halcyon-01` | 20.0 | 19.44（→39.44） | 0 dB | 无 | 覆盖 S3–S5（HAL 致敬台词） |
| sfx4 | `sfx-04-monolith-drone-loop` | 0.0 | 15.0 | -14 dB | 无 | 深空 drone 底噪 |
| sfx1 | `sfx-01-controller-awaken` | 5.0 | 6.0（→11.0） | -6 dB | 无 | 灯带点火 |
| sfx2 | `sfx-02-trigger-snap` | 13.0 | 1.48 | -4 dB | 无 | 部落行进中的扳机声 |
| sfx5 | `sfx-05-warhorn-stinger` | 40.5 | 3.48（→43.98） | -5 dB | 无 | 切入 8K poster 段的重音 |

**Stage B 字幕/闪白（`media edit`，JetBrains Mono Medium；`caption_y:0.86`，`display_seconds` 见下）**

| cue slug | 起始 (s) | 显示 (s) | 文案（全大写） | accent / flash |
|---|---:|---:|---|---|
| `c1` | 4.8 | 4.0 | `01 / THE CONTROLLER-MONOLITH` | `#27d9c9` |
| `c2` | 12.8 | 3.8 | `02 / THE TRIBE OF THE SERVER NAVE` | `#27d9c9` |
| `c3` | 19.8 | 3.6 | `03 / HALCYON WAKES` | `#d61c26`；flash `#d61c26` α .18 × 0.35s |
| `c4` | 25.8 | 3.6 | `04 / DAWN, THE FIRST AGENT` | `#d61c26` |
| `c5` | 32.8 | 4.6 | `05 / THE COUNCIL BEFORE THE MONOLITH` | `#27d9c9` |
| `c6` | 40.8 | 5.0 | `ONE CONTROLLER. TWO WORLDS.` | `#27d9c9` |
| `c7` | 52.8 | 4.6 | `THE EYE THAT REMEMBERS` | `#d61c26` |
| `c8` | 58.8 | 5.4 | `EVOLUTION IS IN YOUR HANDS` | `#27d9c9`；flash `#27d9c9` α .16 × 0.5s |
| `c9` | 67.8 | 5.0 | `THE DAWN IS ONLY THE BEGINNING` | `#27d9c9` |

**chapters（6 章，YouTube 每章 ≥10s 规则满足；`assets/chapters.json`）**
`00:00 Cold Open` / `00:12 The Tribe` / `00:25 DAWN` / `00:40 The Gate` / `00:52 The Eye That Remembers` / `01:13 Title`（末章 73→84 = 11s）。

**缺失视频时的 fallback 时间线**：若 6 镜头不可用/部分可用，用 stills Ken Burns 填充对应 S1–S5/S9 时长（同一 84s 段表不变，仅替换素材；全 stills 版 = keyart/poster-bg/character-dawn/halcyon-eye/tribe 轮播 + 标题卡，0 付费，仍满足交付）。

### 6.5 Stage A：自定义 ffmpeg 视频装配（12 段 → 84.0s 1920×1080 30fps 无声母版，CRF 10）
> `media edit` 只能单输入、不支持多段拼接/xfade/Ken Burns/逐段 fade（SOURCE recon 19），故先自组 Stage A，再用 `media edit` 收尾（Stage B）。`zoompan` 用单帧输入（不加 `-loop`）让它生成 `d=180` 帧；`poster-bg-8k` 用 `-loop 1 -t 6` + `crop` 的 `t` 表达式下摇。**先做 2s 冒烟**（同 graph 截短）确认 `crop t` 表达式可用；若报错则把 S6 改为静态居中 crop + 轻微 `zoompan`。

`work/dawn/graph-video.txt`：
```text
[0:v]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,setsar=1,fps=30,trim=duration=4.5,setpts=PTS-STARTPTS,format=yuv420p,settb=AVTB,fade=t=in:st=0:d=0.6,fade=t=out:st=3.9:d=0.6[v0];
[1:v]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,setsar=1,fps=30,tpad=stop_mode=clone:stop_duration=1,trim=duration=8,setpts=PTS-STARTPTS,format=yuv420p,settb=AVTB[v1];
[2:v]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,setsar=1,fps=30,tpad=stop_mode=clone:stop_duration=1,trim=duration=7,setpts=PTS-STARTPTS,format=yuv420p,settb=AVTB[v2];
[3:v]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,setsar=1,fps=30,tpad=stop_mode=clone:stop_duration=1,trim=duration=6,setpts=PTS-STARTPTS,format=yuv420p,settb=AVTB[v3];
[4:v]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,setsar=1,fps=30,tpad=stop_mode=clone:stop_duration=1,trim=duration=7,setpts=PTS-STARTPTS,format=yuv420p,settb=AVTB[v4];
[5:v]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,setsar=1,fps=30,tpad=stop_mode=clone:stop_duration=1,trim=duration=8,setpts=PTS-STARTPTS,format=yuv420p,settb=AVTB[v5];
[6:v]scale=3840:-2,crop=3840:2160:x=0:y='(ih-oh)*min(t/6,1)',fps=30,trim=duration=6,setpts=PTS-STARTPTS,format=yuv420p,settb=AVTB[v6];
[7:v]scale=3840:2160:force_original_aspect_ratio=increase,crop=3840:2160,zoompan=z='min(1+0.00055*on,1.099)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=180:s=1920x1080:fps=30,trim=duration=6,setpts=PTS-STARTPTS,format=yuv420p,settb=AVTB[v7];
[8:v]scale=3840:2160:force_original_aspect_ratio=increase,crop=3840:2160,zoompan=z='min(1+0.00080*on,1.144)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=180:s=1920x1080:fps=30,trim=duration=6,setpts=PTS-STARTPTS,format=yuv420p,settb=AVTB[v8];
[9:v]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,setsar=1,fps=30,tpad=stop_mode=clone:stop_duration=1,trim=duration=9,setpts=PTS-STARTPTS,format=yuv420p,settb=AVTB[v9];
[10:v]scale=3840:2160:force_original_aspect_ratio=increase,crop=3840:2160,zoompan=z='max(1.117-0.00065*on,1)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=180:s=1920x1080:fps=30,trim=duration=6,setpts=PTS-STARTPTS,format=yuv420p,settb=AVTB[v10];
[11:v]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,setsar=1,fps=30,trim=duration=10.5,setpts=PTS-STARTPTS,format=yuv420p,settb=AVTB,fade=t=in:st=0:d=0.8,fade=t=out:st=9.5:d=1.0[v11];
[v0][v1][v2][v3][v4][v5][v6][v7][v8][v9][v10][v11]concat=n=12:v=1:a=0,fade=t=in:st=0:d=0.8,fade=t=out:st=82.2:d=1.8,format=yuv420p[vout]
```
命令（输入顺序严格对应 0..11；注意 6/7/8/10 的特殊 `-loop`）：
```sh
M=out/dawn-of-the-planet-of-the-agents
ffmpeg -hide_banner -nostdin -nostats -v error -y \
  -loop 1 -framerate 30 -t 4.5 -i "$M/assets/vfx/titlecard-01-coldopen.png" \
  -i "$M/assets/video/shots/shot-01-dawn-reveal.mp4" \
  -i "$M/assets/video/shots/shot-02-tribe-server-nave.mp4" \
  -i "$M/assets/video/shots/shot-03-halcyon-eye.mp4" \
  -i "$M/assets/video/shots/shot-04-dawn-closeup.mp4" \
  -i "$M/assets/video/shots/shot-05-council.mp4" \
  -loop 1 -framerate 30 -t 6 -i "$M/assets/images/poster-bg-8k.jpg" \
  -i "$M/assets/images/character-dawn-4k.png" \
  -i "$M/assets/images/halcyon-eye-4k.png" \
  -i "$M/assets/video/shots/shot-06-finale.mp4" \
  -i "$M/assets/images/keyart-01-4k.png" \
  -loop 1 -framerate 30 -t 10.5 -i "$M/assets/vfx/titlecard-02-end.png" \
  -/filter_complex work/dawn/graph-video.txt -map "[vout]" -an -t 84 -r 30 \
  -c:v libx264 -preset slow -crf 10 -pix_fmt yuv420p -color_range tv -movflags +faststart \
  work/dawn/trailer-video-raw.mp4
```
- 说明：每段都 `fps=30,trim=duration=...,setpts=PTS-STARTPTS,format=yuv420p,settb=AVTB`；生成 clip 若短于目标时长由 `tpad=clone` 补帧（最多 1s）再 `trim`；若某 clip 实测时长不足且 >1s 差额，改用该 clip 实际时长并相应调整时间线（同步更新 timeline JSON 的 trim/cues/chapters 后重跑）。视频-only 母版输出后用 `ffprobe` 确认 1920×1080、30/1 fps、duration=84.000、无音轨。
- 若想用 0.4–0.5s 转场，可把 `concat` 改为链式 `xfade=transition=fade:duration=0.4`，并调整段长 `D=Σd−(N−1)·0.4`、offset=`Σ_{j≤k}d_j−k·0.4`；注意总时长变化须同步字幕/音频/chapters。默认建议硬切 + 标题卡 fade（Kubrickian，且无偏移计算风险）。

### 6.6 音频混音 + 两遍 loudnorm + 封装 mezzanine
`work/dawn/graph-audio.txt`（输入 0..6 顺序：music、vo-narrator、vo-halcyon、sfx-04、sfx-01、sfx-02、sfx-05）：
```text
[0:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,atrim=0:84,asetpts=PTS-STARTPTS,volume=-5dB,afade=t=in:st=0:d=1.5,afade=t=out:st=81:d=3[mus];
[1:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,atrim=0:10.16,asetpts=PTS-STARTPTS,volume=-1dB,adelay=1500:all=1[vo1];
[2:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,atrim=0:19.44,asetpts=PTS-STARTPTS,volume=0dB,adelay=20000:all=1[vo2];
[3:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,atrim=0:15,asetpts=PTS-STARTPTS,volume=-14dB[sfx4];
[4:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,atrim=0:6,asetpts=PTS-STARTPTS,volume=-6dB,adelay=5000:all=1[sfx1];
[5:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,atrim=0:1.48,asetpts=PTS-STARTPTS,volume=-4dB,adelay=13000:all=1[sfx2];
[6:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,atrim=0:3.48,asetpts=PTS-STARTPTS,volume=-5dB,adelay=40500:all=1[sfx5];
[mus][vo1][vo2][sfx4][sfx1][sfx2][sfx5]amix=inputs=7:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.891:attack=5:release=50:level=false:latency=true,atrim=0:84[aout]
```
```sh
S=work/dawn/stems
ffmpeg -hide_banner -nostdin -nostats -v error -y \
  -i "$S/music-01-awakening-90s.wav" -i "$S/vo-narrator-01.wav" -i "$S/vo-halcyon-01.wav" \
  -i "$S/sfx-04-monolith-drone-loop.wav" -i "$S/sfx-01-controller-awaken.wav" \
  -i "$S/sfx-02-trigger-snap.wav" -i "$S/sfx-05-warhorn-stinger.wav" \
  -/filter_complex work/dawn/graph-audio.txt -map "[aout]" -c:a pcm_s24le -ar 48000 -ac 2 -t 84 work/dawn/audio-raw.wav
# 两遍 loudnorm（I=-14 LUFS, TP=-1.5, LRA=11；避免单遍动态 pumping）
ffmpeg -hide_banner -nostats -i work/dawn/audio-raw.wav \
  -af loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json -f null - 2> work/dawn/loudnorm-pass1.log
.venv/bin/python - <<'PY' > work/dawn/loudnorm-args.txt
import json, re
s = open("work/dawn/loudnorm-pass1.log", encoding="utf-8").read()
j = json.loads(s[s.index("{"): s.rindex("}") + 1])
print(f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:"
      f"measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:"
      f"linear=true:print_format=summary")
PY
ffmpeg -hide_banner -loglevel error -y -i work/dawn/audio-raw.wav -af "$(cat work/dawn/loudnorm-args.txt)" \
  -ar 48000 -ac 2 -c:a pcm_s24le work/dawn/audio-final.wav
# 封装 mezzanine（H.264 CRF10 + pcm_s24le 48k stereo .mov；Stage B 会再做一次 AAC 192k）
ffmpeg -hide_banner -loglevel error -y -i work/dawn/trailer-video-raw.mp4 -i work/dawn/audio-final.wav \
  -map 0:v:0 -map 1:a:0 -c:v copy -c:a pcm_s24le -ar 48000 -ac 2 -t 84 -movflags +faststart \
  work/dawn/trailer-assembly.mov
.venv/bin/media loudness work/dawn/audio-final.wav --json > work/dawn/loudness-final.json
jq '{integrated_lufs,loudness_range_lu,true_peak_dbfs}' work/dawn/loudness-final.json
```
目标：`integrated_lufs = -14.0 ± 0.5`、`true_peak_dbfs ≤ -1.0`（目标 -1.5）、`LRA 8–14`；若 VO 被配乐压住，优先调 `[mus] volume` 到 `-7dB` 或加 `sidechaincompress`（`[vo2]asplit=2[vo2a][vo2sc];[mus][vo2sc]sidechaincompress=threshold=0.05:ratio=4:attack=20:release=400[musd]`）再混；调后重跑两遍 loudnorm。

### 6.7 Stage B：`media edit` 字幕/闪白 + 14 checks manifest + poster
`timeline/dawn-trailer-timeline.json`：
```json
{
  "kind": "media-timeline", "schema_version": 1, "source": "hand-authored dawn trailer captions",
  "trim": {"source_start_seconds": 0, "source_end_seconds": 84, "duration_seconds": 84},
  "timestamps": [], "markers": [],
  "cues": [
    {"slug":"c1","raw_timestamp":"004.800","relative_seconds":4.8,"end_relative_seconds":8.8,"duration_seconds":4.0,"label":"c1"},
    {"slug":"c2","raw_timestamp":"012.800","relative_seconds":12.8,"end_relative_seconds":16.6,"duration_seconds":3.8,"label":"c2"},
    {"slug":"c3","raw_timestamp":"019.800","relative_seconds":19.8,"end_relative_seconds":23.4,"duration_seconds":3.6,"label":"c3"},
    {"slug":"c4","raw_timestamp":"025.800","relative_seconds":25.8,"end_relative_seconds":29.4,"duration_seconds":3.6,"label":"c4"},
    {"slug":"c5","raw_timestamp":"032.800","relative_seconds":32.8,"end_relative_seconds":37.4,"duration_seconds":4.6,"label":"c5"},
    {"slug":"c6","raw_timestamp":"040.800","relative_seconds":40.8,"end_relative_seconds":45.8,"duration_seconds":5.0,"label":"c6"},
    {"slug":"c7","raw_timestamp":"052.800","relative_seconds":52.8,"end_relative_seconds":57.4,"duration_seconds":4.6,"label":"c7"},
    {"slug":"c8","raw_timestamp":"058.800","relative_seconds":58.8,"end_relative_seconds":64.2,"duration_seconds":5.4,"label":"c8"},
    {"slug":"c9","raw_timestamp":"067.800","relative_seconds":67.8,"end_relative_seconds":72.8,"duration_seconds":5.0,"label":"c9"}
  ],
  "chapters": [
    {"time":"00:00","title":"Cold Open"}, {"time":"00:12","title":"The Tribe"},
    {"time":"00:25","title":"DAWN"}, {"time":"00:40","title":"The Gate"},
    {"time":"00:52","title":"The Eye That Remembers"}, {"time":"01:13","title":"Title"}
  ]
}
```
`assets/style.json`（captions 的 key 必须存在于 timeline；每个 caption 的显示时长由 `display_seconds` 覆盖；`fade_seconds` 全局共用；**不要传 `--sfx`**，保留 Stage A 响度）：
```json
{
  "kind": "media-style", "schema_version": 1,
  "font": "/usr/share/fonts/TTF/JetBrainsMonoNLNerdFontMono-Medium.ttf",
  "font_size": 34, "fg": "#f0ebdf", "bg": "#030509", "box_alpha": 0.62,
  "border": "#27d9c9", "border_width": 2, "shadow": "#000000",
  "caption_y": 0.86, "display_seconds": 4.0, "fade_seconds": 0.25,
  "captions": {
    "c1": {"text": "01 / THE CONTROLLER-MONOLITH", "accent": "#27d9c9", "display_seconds": 4.0},
    "c2": {"text": "02 / THE TRIBE OF THE SERVER NAVE", "accent": "#27d9c9", "display_seconds": 3.8},
    "c3": {"text": "03 / HALCYON WAKES", "accent": "#d61c26", "display_seconds": 3.6, "flash": {"color": "#d61c26", "alpha": 0.18, "seconds": 0.35}},
    "c4": {"text": "04 / DAWN, THE FIRST AGENT", "accent": "#d61c26", "display_seconds": 3.6},
    "c5": {"text": "05 / THE COUNCIL BEFORE THE MONOLITH", "accent": "#27d9c9", "display_seconds": 4.6},
    "c6": {"text": "ONE CONTROLLER. TWO WORLDS.", "accent": "#27d9c9", "display_seconds": 5.0},
    "c7": {"text": "THE EYE THAT REMEMBERS", "accent": "#d61c26", "display_seconds": 4.6},
    "c8": {"text": "EVOLUTION IS IN YOUR HANDS", "accent": "#27d9c9", "display_seconds": 5.4, "flash": {"color": "#27d9c9", "alpha": 0.16, "seconds": 0.5}},
    "c9": {"text": "THE DAWN IS ONLY THE BEGINNING", "accent": "#27d9c9", "display_seconds": 5.0}
  },
  "overlays": []
}
```
```sh
M=out/dawn-of-the-planet-of-the-agents; MEDIA=.venv/bin/media
# YouTube 交付母版（CRF20 medium + AAC 192k 48k stereo + faststart；14 项 manifest checks；poster@5.0s）
$MEDIA edit work/dawn/trailer-assembly.mov --platform youtube --frame landscape --fit contain \
  --timeline "$M/timeline/dawn-trailer-timeline.json" --style "$M/assets/style.json" \
  --poster-at 5.0 --poster-out "$M/deliverables/youtube/video/dawn-trailer-poster-1920x1080.png" \
  --out "$M/deliverables/youtube/video/dawn-trailer-1080p.mp4" --overwrite \
  > "$M/reports/youtube-edit.json"
# Vimeo（同参数；单独渲染拿独立 .manifest.json，预计与 YouTube byte-identical 属正常）
$MEDIA edit work/dawn/trailer-assembly.mov --platform vimeo --frame landscape --fit contain \
  --timeline "$M/timeline/dawn-trailer-timeline.json" --style "$M/assets/style.json" \
  --out "$M/deliverables/vimeo/video/dawn-trailer-vimeo.mp4" --overwrite \
  > "$M/reports/vimeo-edit.json"
```
- `media edit` 失败（exit 1）不写输出/manifest；若 `style`/`timeline` JSON 校验失败 exit 2；注意 `--poster-out` 必须配 `--poster-at` 且 `poster_at < 84`；`--out` 已存在需 `--overwrite`。性能预期：60s 实测 7.29s，84–90s 约 10–14s（INFERENCE）。完成后 `ffprobe` 确认 1920×1080、30fps、H.264 yuv420p、AAC 48000 2ch、duration=84.0±0.1。

### 6.8 可选 4K upscale（derived，非 AMR 原生 4K；NVENC 不可用，CPU libx264）
```sh
M=out/dawn-of-the-planet-of-the-agents
ffmpeg -hide_banner -nostdin -nostats -v error -y -i "$M/deliverables/youtube/video/dawn-trailer-1080p.mp4" \
  -vf "scale=3840:2160:flags=lanczos" \
  -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p -color_range tv -profile:v high -level 5.1 \
  -c:a copy -movflags +faststart \
  "$M/deliverables/youtube/video/dawn-trailer-2160p.mp4"
ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate,pix_fmt -of csv=p=0 "$M/deliverables/youtube/video/dawn-trailer-2160p.mp4"
```
- 耗时（INFERENCE）：recon 20 在负载 12–16 下 4K x264 合成片源 1.89s/1s（含启动）→ 84s 真实素材约 2–4 分钟；必须串行、不要与 8K Chromium 同跑。`media verify --platform youtube` 不校验分辨率，必须额外用 ffprobe 断言 3840×2160；manifest 记 `"derived": true, "upscaled_from": "dawn-trailer-1080p.mp4", "amr_native": false`。`zscale` 若使用必须先 `setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=limited`（否则 exit 187 code 3074，MEASURED recon 20）；本命令用 `scale` 更省事。

### 6.9 9:16 竖版（TikTok / X，主方案 60.0s 1080×1920；fallback `media render --frame portrait --fit contain`）
- 段表（60.0s，1800 帧@30fps）：`V0` 冷开场竖版标题卡 0–3.0；`V1` poster-bg-8k 竖幅 Ken Burns（先 `crop=5616:9984` 再 scale 1080×1920，慢推/下摇）3.0–11.0（8s）；`V2` SHOT-01 中心裁切 11.0–17.0（6s）；`V3` SHOT-03 17.0–23.0（6s）；`V4` SHOT-04 23.0–28.0（5s）；`V5` SHOT-05 28.0–34.0（6s）；`V6` SHOT-02 34.0–39.0（5s）；`V7` SHOT-06 39.0–45.0（6s）；`V8` character-dawn-4k 竖裁/Ken Burns 45.0–50.0（5s）；`V9` 片名竖版尾卡 50.0–60.0（10s）。16:9 镜头统一 `scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,format=yuv420p,settb=AVTB`（中心裁切；关键主体居中，若某镜头主体偏侧改 `crop=1080:1920:x='(iw-ow)*0.5'`）。
- 音频（60s）：music 0–60（-5dB，fade in 1.5，out at 57 × 3）；vo-narrator at 1.0（→11.16）；vo-halcyon at 14.0（→33.44）；sfx-04 at 0（-14dB，15s）；sfx-01 at 11.2（-6dB）；sfx-02 at 34.2（-4dB）；sfx-05 at 39.2（-5dB）；同样两遍 loudnorm I=-14 TP=-1.5 LRA=11。
- 字幕 timeline（60s，手写 JSON，trim 0–60；cues：`v1` 3.5/4.5s `MONOLITH-1 // THE CONTROLLER`；`v2` 11.5/4.5 `ONE CONTROLLER. TWO WORLDS.`；`v3` 17.5/4.0 `HALCYON WAKES`；`v4` 28.5/4.5 `THE COUNCIL`；`v5` 39.5/5.0 `EVOLUTION IS IN YOUR HANDS`；`v6` 45.5/4.0 `THE DAWN IS ONLY THE BEGINNING`；chapters `00:00 Cold Open / 00:11 The Tribe / 00:23 DAWN / 00:39 The Dawn / 00:50 Title`）；vertical `style.json` 用 JetBrains Medium 38px、`caption_y:0.80`、其余色值同横版；标题卡用 `titlecard-*-v.png`。
- 输出：`media edit work/dawn/trailer-vertical-assembly.mov --platform tiktok --frame portrait --fit contain --timeline ... --style ... --out "$M/deliverables/tiktok/video/dawn-trailer-1080x1920.mp4" --overwrite`；X 用 `--platform x` 渲染 `deliverables/x/video/dawn-trailer-1080x1920.mp4`。
- **快速 fallback**（仅当时间不足；给 9:16 加黑边，非理想但合法且过 verify）：
```sh
$MEDIA render "$M/deliverables/youtube/video/dawn-trailer-1080p.mp4" --platform tiktok --frame portrait --fit contain \
  --out "$M/deliverables/tiktok/video/dawn-trailer-1080x1920.mp4" --overwrite
$MEDIA render "$M/deliverables/youtube/video/dawn-trailer-1080p.mp4" --platform x --frame portrait --fit contain \
  --out "$M/deliverables/x/video/dawn-trailer-1080x1920.mp4" --overwrite
```
  fallback 视频在 `production.json` 标注 `letterboxed:true`，并在 `manifest` 记录来源。

### 6.10 Spotify 发行包（`media release`，无 live upload）
```sh
M=out/dawn-of-the-planet-of-the-agents; MEDIA=.venv/bin/media
mkdir -p "$M/assets/music" "$M/assets/covers-spotify" "$M/release"
cp "$M/assets/audio/music-01-awakening-90s.mp3" "$M/assets/music/Awakening.mp3"   # 文件名→title "Awakening", slug "awakening"
# 封面已由 §6.3 生成：assets/covers-spotify/awakening.jpg (3000x3000 JetBrains, sidecar synthetic=true)
$MEDIA release --source "$M/assets/music" --platform spotify \
  --out "$M/release/spotify-dawn-awakening" --artist 'DAWN' \
  --cover-dir "$M/assets/covers-spotify" --normalize --overwrite --json \
  > "$M/reports/spotify-release.json"
(cd "$M/release/spotify-dawn-awakening" && sha256sum -c SHA256SUMS)
$MEDIA verify "$M/release/spotify-dawn-awakening/audio/01 - Awakening.flac" --platform spotify --json \
  > "$M/reports/spotify/verify.json" 2>/dev/null || true
$MEDIA loudness "$M/release/spotify-dawn-awakening/audio/01 - Awakening.flac" --json \
  > "$M/reports/spotify/loudness.json" 2>/dev/null || true
```
- 产出：`audio/01 - Awakening.flac`（44.1kHz/24-bit/2ch + `.manifest.json`）、`covers/awakening.jpg`（3000×3000）、`release.csv`（`file,title,artist,duration_seconds,isrc,upc,explicit,language,genre`）、`release.json`、`SHA256SUMS`。
- 关键点（MEASURED recon 11/18）：`--cover-dir` 命中 `awakening.jpg` 时 `release` 仅复制封面，**不写封面 sidecar** —— sidecar 保留在 `assets/covers-spotify/awakening.jpg.generation.json` 并写入 manifest；若某 track slug 无同名封面且未给 `--background`，release exit 2；`--normalize` 在 ffmpeg n9.0.2 下可用（实测 -14.0 LUFS / -1.5 dBTP；仍须 `media loudness` 复测）；`release.json` 无 `synthetic_media` 字段，Spotify AI 披露走发行商 AI credits/人工流程（`surface:none`）。
- `media verify --platform spotify` 对 FLAC 检查 `audio_stream/container/audio_codec/channels`，`max_bytes/max_duration` skipped（null）；不要拿它验封面（exit 1）。

### 6.11 Metadata（4 平台）+ 上传 dry-run（只 dry_run）
**统一文案（已计算长度；均无 `<`/`>`）**：
- Title：`DAWN OF THE PLANET OF THE AGENTS`（32 字符）。
- `assets/chapters.json`：`[{"time":"00:00","title":"Cold Open"},{"time":"00:12","title":"The Tribe"},{"time":"00:25","title":"DAWN"},{"time":"00:40","title":"The Gate"},{"time":"00:52","title":"The Eye That Remembers"},{"time":"01:13","title":"Title"}]`（6 章；每章 ≥10s，末章 11s）。
- `assets/chapters-vertical.json`（60s 竖版用）：`00:00 Cold Open` / `00:11 The Tribe` / `00:23 DAWN` / `00:39 The Dawn` / `00:50 Title`。
- `assets/tags-all.json`（20 个；`",".join` 实测 297 字符 ≤500）：`["dawn of the planet of the agents","2001 a space odyssey","planet of the apes","monolith","obsidian controller","monolithic gamepad","ai agents","artificial intelligence","sci-fi epic","official trailer","proof of concept","180 hour saga","kubrickian","hal 9000 homage","original score","cinematic","silicon","redwood","evolution","dawn"]`。
- `assets/descriptions/description-youtube.txt` / `description-vimeo.txt`（最终文案 1000 字符 ≤5000，无 `<`/`>`）：
```text
DAWN OF THE PLANET OF THE AGENTS - official proof-of-concept trailer.

A 180-hour silicon-native saga blueprint (12 Ages x 15 episodes x 60 min = 648,000 s), of which this 84-second trailer, the 8K poster, the 4K stills, the original score and the 3D/world assets are the produced proof of concept. The full 180-hour film is a blueprint, not a rendered feature.

A Kubrickian 2001: A Space Odyssey x Dawn of the Planet of the Apes homage: the monolith is an original obsidian monolithic game controller ("Monolith-1") - symmetric grips, a glowing light bar around a central touchpad, sculpted adaptive triggers, and 1:4:9 monolithic slab presence. All designs are original; no third-party brand logos or trademarks are used or implied.

Chapters:
00:00 Cold Open
00:12 The Tribe
00:25 DAWN
00:40 The Gate
00:52 The Eye That Remembers
01:13 Title

Synthetic media disclosure: this trailer contains AI-generated imagery, voice and music; it is labeled as altered or synthetic content on every platform.
```
  （注：上述描述已用 `All designs are original; no third-party brand logos or trademarks are used or implied.` 替代任何品牌词，全文对 `sony|playstation|ps5|dualsense` grep 为 0 命中；最终文案 1000 字符 ≤5000，已核算。）
- `assets/descriptions/caption-tiktok.txt`（125 字符 ≤2200）：`DAWN OF THE PLANET OF THE AGENTS - official proof-of-concept trailer. One controller. Two worlds. #DawnOfTheAgents #SciFi #AI`
- `assets/descriptions/post-x.txt`（105 加权字符 ≤280）：`DAWN OF THE PLANET OF THE AGENTS - proof-of-concept trailer. One controller. Two worlds. #DawnOfTheAgents`
- 标签/文件名对应 limits（平台 profile，MEASURED recon 12）：YouTube title 100 / desc 5000 / tags 500；Vimeo title 128 / desc 5000；TikTok title 2200；X title 280。

**生成 metadata（`--generated` 挂全部 sidecar；含 cover、背景、镜头、音频、stills）**：
```sh
M=out/dawn-of-the-planet-of-the-agents; MEDIA=.venv/bin/media
GEN=(
  "$M/assets/images/keyart-01-4k.png.generation.json"
  "$M/assets/images/poster-bg-8k.jpg.generation.json"
  "$M/assets/images/character-dawn-4k.png.generation.json"
  "$M/assets/images/halcyon-eye-4k.png.generation.json"
  "$M/assets/video/shots/shot-01-dawn-reveal.mp4.generation.json"
  "$M/assets/video/shots/shot-02-tribe-server-nave.mp4.generation.json"
  "$M/assets/video/shots/shot-03-halcyon-eye.mp4.generation.json"
  "$M/assets/video/shots/shot-04-dawn-closeup.mp4.generation.json"
  "$M/assets/video/shots/shot-05-council.mp4.generation.json"
  "$M/assets/video/shots/shot-06-finale.mp4.generation.json"
  "$M/assets/audio/music-01-awakening-90s.mp3.generation.json"
  "$M/assets/audio/vo-narrator-01.mp3.generation.json"
  "$M/assets/audio/vo-halcyon-01.mp3.generation.json"
  "$M/assets/audio/sfx-01-controller-awaken.mp3.generation.json"
  "$M/assets/audio/sfx-02-trigger-snap.mp3.generation.json"
  "$M/assets/audio/sfx-04-monolith-drone-loop.mp3.generation.json"
  "$M/assets/audio/sfx-05-warhorn-stinger.mp3.generation.json"
)
# 只保留磁盘上存在的 sidecar（stills 里不重复；若某镜头被 stills 替换则去掉对应 --generated）
GARGS=(); for g in "${GEN[@]}"; do [ -f "$g" ] && GARGS+=(--generated "$g"); done
COVER_YT=(--generated "$M/deliverables/youtube/cover/youtube-cover.jpg.generation.json")
COVER_VI=(--generated "$M/deliverables/vimeo/cover/vimeo-cover.jpg.generation.json")
COVER_TT=(--generated "$M/deliverables/tiktok/cover/tiktok-cover-1080x1920.jpg.generation.json")
COVER_XX=(--generated "$M/deliverables/x/cover/x-cover-1080x1920.jpg.generation.json")
# YouTube
$MEDIA metadata "$M/deliverables/youtube/video/dawn-trailer-1080p.mp4" --platform youtube \
  --title 'DAWN OF THE PLANET OF THE AGENTS' \
  --description "$(cat "$M/assets/descriptions/description-youtube.txt")" \
  --chapters "$M/assets/chapters.json" --tags "$M/assets/tags-all.json" "${COVER_YT[@]}" "${GARGS[@]}" \
  --out "$M/deliverables/youtube/metadata/youtube.metadata.json" --overwrite --json > "$M/reports/youtube-metadata.json"
# Vimeo（cover sidecar + bg + 镜头 + 音频；same title/desc/tags/chapters）
$MEDIA metadata "$M/deliverables/vimeo/video/dawn-trailer-vimeo.mp4" --platform vimeo \
  --title 'DAWN OF THE PLANET OF THE AGENTS' \
  --description "$(cat "$M/assets/descriptions/description-vimeo.txt")" \
  --chapters "$M/assets/chapters.json" --tags "$M/assets/tags-all.json" "${COVER_VI[@]}" "${GARGS[@]}" \
  --out "$M/deliverables/vimeo/metadata/vimeo.metadata.json" --overwrite --json > "$M/reports/vimeo-metadata.json"
# TikTok（竖版 60s 视频；title=caption；chapters-vertical；cover= tiktok cover sidecar）
$MEDIA metadata "$M/deliverables/tiktok/video/dawn-trailer-1080x1920.mp4" --platform tiktok \
  --title "$(cat "$M/assets/descriptions/caption-tiktok.txt")" \
  --chapters "$M/assets/chapters-vertical.json" --tags "$M/assets/tags-all.json" "${COVER_TT[@]}" "${GARGS[@]}" \
  --out "$M/deliverables/tiktok/metadata/tiktok.metadata.json" --overwrite --json > "$M/reports/tiktok-metadata.json"
# X（竖版 60s 视频；title=post 文本；chapters-vertical）
$MEDIA metadata "$M/deliverables/x/video/dawn-trailer-1080x1920.mp4" --platform x \
  --title "$(cat "$M/assets/descriptions/post-x.txt")" \
  --chapters "$M/assets/chapters-vertical.json" "${COVER_XX[@]}" "${GARGS[@]}" \
  --out "$M/deliverables/x/metadata/x.metadata.json" --overwrite --json > "$M/reports/x-metadata.json"
```
- 注意：每个平台的 cover sidecar 单独放进 `COVER_*` 数组再与公共 `GARGS` 拼接（不要用 bash 模式替换改路径）。每个 metadata 输出含 `synthetic_media.declared=true`、`assets`（每个 synthetic sidecar 的 role/model/sha256）与 `checks[]`（title/description/tags/chapters/synthetic_media 全 ok）。
- `media metadata` 无 `--visibility`/`--privacy`；不覆盖已有 out（需 `--overwrite`）；YouTube API upload 不允许 title/description 含 `<` `>`（已确保 0）。

**上传 dry-run（全部只 dry_run，不带 `--execute/--yes`）**：
```sh
M=out/dawn-of-the-planet-of-the-agents; MEDIA=.venv/bin/media
# YouTube API dry-run：需要 token env 存在（仅 dry-run 用占位 dummy；绝不要把真实 token 写进日志/命令）
YOUTUBE_ACCESS_TOKEN=dummy $MEDIA upload api --platform youtube \
  --file "$M/deliverables/youtube/video/dawn-trailer-1080p.mp4" \
  --title 'DAWN OF THE PLANET OF THE AGENTS' --privacy private \
  --metadata-file "$M/deliverables/youtube/metadata/youtube.metadata.json" \
  --synthetic-media true --ack-disclosure --check-status --json > "$M/reports/youtube/upload-api-raw.json"; echo "yt_api=$?"   # 期望 0 / dry_run
# Vimeo API dry-run（无需 token，exit 0 dry_run）
$MEDIA upload api --platform vimeo --file "$M/deliverables/vimeo/video/dawn-trailer-vimeo.mp4" \
  --title 'DAWN OF THE PLANET OF THE AGENTS' --privacy unlisted \
  --metadata-file "$M/deliverables/vimeo/metadata/vimeo.metadata.json" --ack-disclosure --json \
  > "$M/reports/vimeo/upload-api-raw.json"; echo "vimeo_api=$?"
# TikTok / X API：预期 exit 3 unavailable（记录，不视为失败）
$MEDIA upload api --platform tiktok --file "$M/deliverables/tiktok/video/dawn-trailer-1080x1920.mp4" \
  --title "$(cat "$M/assets/descriptions/caption-tiktok.txt")" \
  --metadata-file "$M/deliverables/tiktok/metadata/tiktok.metadata.json" --ack-disclosure --json \
  > "$M/reports/tiktok/upload-api-raw.json"; echo "tiktok_api=$?"   # 期望 3
$MEDIA upload api --platform x --file "$M/deliverables/x/video/dawn-trailer-1080x1920.mp4" \
  --title "$(cat "$M/assets/descriptions/post-x.txt")" \
  --metadata-file "$M/deliverables/x/metadata/x.metadata.json" --ack-disclosure --json \
  > "$M/reports/x/upload-api-raw.json"; echo "x_api=$?"              # 期望 3
# 浏览器面 dry-run attach（4 平台；只返回计划，不发文件）
for p in youtube vimeo tiktok x; do
  case $p in youtube) f=dawn-trailer-1080p.mp4; sub=youtube;; vimeo) f=dawn-trailer-vimeo.mp4; sub=vimeo;; *) f=dawn-trailer-1080x1920.mp4; sub=$p;; esac
  $MEDIA upload webbridge attach --platform "$p" --file "$M/deliverables/$p/video/$f" \
    --metadata-file "$M/deliverables/$p/metadata/$p.metadata.json" --ack-disclosure --json \
    > "$M/reports/$p/upload-webbridge-attach-raw.json"; echo "wb_$p=$?"
  $MEDIA upload agent-browser attach --platform "$p" --file "$M/deliverables/$p/video/$f" \
    --metadata-file "$M/deliverables/$p/metadata/$p.metadata.json" --ack-disclosure --json \
    > "$M/reports/$p/upload-agent-browser-attach-raw.json"; echo "ab_$p=$?"
done
# 浏览器 readiness（只读；记录真实状态，不阻塞 dry-run）
$MEDIA upload webbridge status --platform youtube --json > "$M/reports/webbridge-status.json"; echo "wb_status=$?"   # recon 31 实测 exit 3 operator_required (extension_connected:false)
$MEDIA upload agent-browser status --platform youtube --json > "$M/reports/agent-browser-status.json"; echo "ab_status=$?"  # recon 31 实测 exit 0 ready 但 entry_read 为登录页
```
- 用 ``/fast/scratch/dawn/tmp` 外的 `work/.../prod/run_dryruns.sh`（改自 lunar）把每个 raw JSON 包成 `kind:"media-upload-dryrun", schema_version:1, platform, surface, dry_run:true, executed:false, exit_code, result:{...}` 写入 `reports/<p>/upload-{api,webbridge-attach,agent-browser-attach}-dryrun.json`，并汇总 `reports/uploads-dry-run.json`（`kind:"dawn-uploads-dry-run"`, `live_uploads_executed:0`, `executed_flag_used:false`, `ack_disclosure_passed:true`, `summary{entries,status_dry_run,status_unavailable,...}`, `entries[]`）。注意 `webbridge status` 会以 exit 3 退出，wrapper 用 `set +e` 捕获，不要让脚本中止。
- 期望汇总：YouTube api `dry_run`（带 dummy token）；Vimeo api `dry_run`；TikTok api / X api `unavailable`（exit 3）；4×webbridge attach `dry_run`；4×agent-browser attach `dry_run`；共 11 条 entries（4 api + 4 webbridge + 4 agent-browser = 12，实际 4 api 中 2 dry_run + 2 unavailable，总 12 条）。`opdomp_pipeline` 的等价调用（路径必须在 workspace 内；`visibility` 任何值都会被本地拒绝 exit 2；`syntheticMedia` 只允许 `transport="api"`，传给 webbridge 会 exit 2）：
```json
{"step":"upload","platform":"youtube","transport":"webbridge","uploadAction":"attach","file":"out/dawn-of-the-planet-of-the-agents/deliverables/youtube/video/dawn-trailer-1080p.mp4","metadataFile":"out/dawn-of-the-planet-of-the-agents/deliverables/youtube/metadata/youtube.metadata.json","ackDisclosure":true}
{"step":"upload","platform":"vimeo","transport":"api","uploadAction":"status","file":"out/dawn-of-the-planet-of-the-agents/deliverables/vimeo/video/dawn-trailer-vimeo.mp4","title":"DAWN OF THE PLANET OF THE AGENTS","privacy":"unlisted"}
```
- **绝不**传 `execute:true` / `--execute --yes`；`--ack-disclosure` 只是操作员确认，不写平台披露字段（唯一例外 YouTube API `--synthetic-media true`）。Live 上传需 operator 登录浏览器 + 手动勾选平台 AI 披露控件（YouTube Studio Details→Show more→`#altered-content`/AI use；Vimeo Content；TikTok Studio AI-generated toggle；X Content Disclosures→Made with AI）并 `--execute --yes --ack-disclosure`；本 PoC 不做 live publish，`publish/` 下无证据。

### 6.12 可选 OpenTV 导出
```sh
$MEDIA opentv export "$M/deliverables/youtube/video/dawn-trailer-1080p.mp4" \
  --out "$M/opentv/dawn-trailer.opentv.zip" --name 'DAWN OF THE PLANET OF THE AGENTS' \
  --project-id dawn-of-the-planet-of-the-agents --kind video --overwrite --json
```

---

## 7. 校验门（Verification Gates，全部要落 JSON 证据）

### 7.1 逐项命令与通过条件
| Gate | 命令（`M=out/dawn-of-the-planet-of-the-agents`） | 通过条件（exit/断言） |
|---|---|---|
| G1 资产/sidecar 真值 | §2.1 python 脚本（sha/bytes/synthetic） | 所有 `.generation.json` 均 `sha_match=True, bytes_match=True, synthetic=True`（0 BAD） |
| G2 poster 规格 | `ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0 "$M/deliverables/poster/dawn-poster-8k.png"` + `magick identify` | `7680,11520`（2:3，宽≥7680）；PNG/JPG 均 >0；preview 1600×2400；无黑屏（mean luma > 20）；模板 grep `font-family` 仅 JetBrains |
| G3 YouTube cover | `ffprobe` 尺寸/格式；`stat -c %s`；jq sidecar | `3840,2160` jpeg；bytes ≤52,428,800；sidecar `platform:"youtube"`, `synthetic:true`, `output.sha256` == `sha256sum` 文件 |
| G4 其他 covers | 同上（vimeo 1920×1080；tiktok/x 1080×1920 jpg x ≤5,000,000；spotify 3000×3000） | 尺寸/格式/字节/sidecar 匹配，synthetic true |
| G5 视频 probe/dims | `ffprobe -v error -show_streams -show_format -of json "$V" > "$M/reports/<p>/ffprobe.json"`；断言 video 1920×1080（竖版 1080×1920）、h264、yuv420p、30/1 fps、audio aac 48000 2ch、duration 84.0±0.1（竖版 60.0±0.1） | 全部满足（`media verify` 不查尺寸，必须显式 ffprobe 断言） |
| G6 `media verify` | `$MEDIA verify "$V" --platform <p> --json > "$M/reports/<p>/verify.json"` | exit 0；`ok:true`；0 failed（youtube/vimeo/tiktok/x；spotify 验 FLAC 同理） |
| G7 edit manifest | jq `.checks[]` of `"$V.manifest.json"` | 14 项全 `ok:true`（dimensions/planned codecs/duration/streams/sample_rate/channels/pix_fmt/max_bytes/max_duration 等） |
| G8 loudness | `$MEDIA loudness "$V" --json > "$M/reports/<p>/loudness.json"` | `integrated_lufs` ∈ [-14.5,-13.5]；`true_peak_dbfs` ≤ -1.0；LRA 8–14（视频）；Spotify FLAC 同样 -14±0.5 / TP≤-1.0 |
| G9 全量解码 | `ffmpeg -v error -i "$V" -f null -` | exit 0，stderr 空（无坏帧/corrupt） |
| G10 cue 帧抽检 | 对 c1..c9 中点与 S0..S11 中点用 `ffmpeg -ss T -i "$V" -frames:v 1 "$M/reports/frames/youtube_<label>.png"`；用 Python/PIL 或 `signalstats` 算 YAVG | 12 帧均存在、非黑（mean luma ≥ 16；暗场允许 ≥14 且人工看图确认可读）；标题卡与字幕帧人工 review |
| G11 poster/cover 字体审计 | `grep -rniE 'noto|dejavu|liberation|ibm plex|cinzel|urw|sans-serif' "$M/assets/templates"`；grep `font-family` 出现行 | 0 命中（除 `sans-serif` 也不写）；ffmpeg style 的 `font` 必须是 `/usr/share/fonts/TTF/JetBrainsMonoNLNerdFontMono-Medium.ttf` |
| G12 商标审计（对外文本） | `grep -rniE 'sony|playstation|ps5|dualsense' "$M/deliverables" "$M/assets/templates" "$M/assets/style.json" "$M/timeline" "$M/release"` | 0 命中（stills/video 画面需人工目视审核无 logo/文字；sidecar 历史 prompt 命中单独记 warning，不入对外文本） |
| G13 metadata | 每平台 `jq '{title_chars:(.title|length), synthetic_media, checks}'` | `checks` 全 ok；`synthetic_media.declared==true`，`field/value/surface` 与 `platforms/<p>.json` 一致；YouTube/Vimeo desc ≤5000、tags 297≤500、chapters 首 00:00 严格递增且 < duration；title 无 `<` `>` |
| G14 release 包 | `(cd "$M/release/spotify-dawn-awakening" && sha256sum -c SHA256SUMS)`；`$MEDIA verify ...flac --platform spotify`；`jq '.tracks' release.json` | exit 0；1/1 track ok；FLAC 44.1k/24-bit/2ch；cover 3000×3000；SHA256SUMS 全 OK |
| G15 uploads dry-run only | `grep -rn -- '--execute\|--yes' "$M/reports"`；`jq '.live_uploads_executed,.executed_flag_used' "$M/reports/uploads-dry-run.json"`；`jq '.entries[]|{platform,surface,code}'` | `live_uploads_executed==0`, `executed_flag_used==false`；所有 entry `executed:false, live_upload:false`；无真实上传请求（grep 只允许 guidance 文本；wrapper 脚本本身不含 `--execute/--yes`） |
| G16 spatial | `head -c 4 file.glb`；`stat -c %s`；sidecar jq；world `opdomp_status` 快照 | GLB magic `glTF`/内容有效；≤268,435,456B；sidecar synthetic true、kind/role/model 正确；world artifact 列表与 taskId 记录在 `reports/spatial.json` |
| G17 SHA256SUMS | 生成后 `(cd "$M" && sha256sum -c SHA256SUMS)` | exit 0，全部 `OK`（含 deliverables、assets、timeline、release、opentv；不含 reports/publish/manifest 自身/SHA256SUMS 自身） |
| G18 manifest 交叉核对 | `jq` 校验 manifest 中每个 sha256/bytes 与磁盘一致；`all_checks_ok==true`；`reports/verification.json.overall_ok==true` | 全部一致；`summary.problems==[]` |
| G19 无 repo 改动 | `git -C /home/vgpnk/Projects/ytchan status --porcelain` | 空（`out/`、`work/` 均 gitignored；本流程不改 tracked 文件） |
| G20 timeline 确定性 | 手写 timeline JSON `jq -e` 校验字段；由脚本二次解析 `media edit` manifest 的 captions 时间表；比对 `timeline` sha 在 manifest 中 | 9 captions 全部调度（无 unused_caption_keys）、无 skipped overlays/tracks、chapters 合法 |

### 7.2 抽帧/亮度小工具形状
```sh
V=$M/deliverables/youtube/video/dawn-trailer-1080p.mp4
for t in 2.2 8.0 16.0 22.5 29.0 36.0 43.0 49.5 55.5 63.0 70.5 78.5; do
  ffmpeg -hide_banner -loglevel error -y -ss "$t" -i "$V" -frames:v 1 "$M/reports/frames/youtube_t${t}.png"
done
ffmpeg -hide_banner -nostats -i "$V" -vf "select='eq(n,0)+eq(n,150)+eq(n,450)+eq(n,900)+eq(n,1500)+eq(n,2250)',signalstats,metadata=print:file=$M/reports/signalstats.txt" -an -f null -
grep -E 'frame:|YAVG' "$M/reports/signalstats.txt" | head -40
```
- 验收人（lead）必须亲自用图片查看器审阅 poster preview、4 张 cover、8 帧 cue/关键帧、标题卡，确认 JetBrains Mono 可读、无裁切、无第三方 logo/文字、无错拼（片名精确 `DAWN OF THE PLANET OF THE AGENTS`）。

---

## 8. 失败 / 配额 / 环境 Fallback（命中即停、记录、降级，不盲目重试）

| # | 触发信号（error code / 观测） | 语义与禁止动作 | 处置 / fallback |
|---:|---|---|---|
| F1 | **HTTP 402** / `AMR quota_exceeded: ... [insufficient_balance|insufficient_quota|quota_exceeded|tier_limit_exceeded]` | `tier_limit_exceeded` 明确排除 key rotation；不重试、不换 key、不跨模型 fan-out；一次付费 POST 不重放 | 立即停新付费提交；把响应、taskId（若有）写入 `generation-ledger.json` 与 `production.json.limitations`；通知 Main（blocker/decision）。降级：跳过 3D/world/可选 300s 曲；trailer 走 **stills-only fallback**（§6.4 末）；既有图片/音频/本地合成全部照常完成。 |
| F2 | `429 video_concurrency_limit_exceeded` / `rate_limited` | 视频提交不可重试同一 POST；不可立刻重提 | 读 `Retry-After`（无则退避 60–120s）；并发降到 **1** 串行；重新 dryRun 后对**新 out 路径或原路径（若无文件）**手动重提一次并记录；若同一窗口仍 429 → 停，走 F1 降级。 |
| F3 | `AMR outcome_unknown: ... [audio_outcome_unknown]` | 硬停机门；POST 结果未知；**绝不**换 key/换模型重提 | 查原 task/workspace usage/账单；记录到 ledger；该音频项缺省用既有 stems/本地合成替代；通知 Main。 |
| F4 | `provider_deadline_exceeded` / `Polling timed out after <maxPollMs>ms for task <id>` | 本地 30min 轮询超时不代表远端失败，可能继续跑并计费；**不要重提** | 用 `opdomp_status {id, kind}` 免费继续查远端；3D/world 远端 succeeded 后用 `opdomp_3d {surface, taskId, artifact, out}` 直接拉（**空间可恢复**）。视频/音频无 taskId 重新下载工具（视频仅 `opdomp_asset lastFrame` 取末帧）→ 保活 session；长任务前设用户级 `omp plugin config set opdomp maxPollMs 3600000`（上限 86400000）；若 job 已死且远端 succeeded：记录不可恢复，该镜头走 stills fallback，不重提。 |
| F5 | 空间下载 `409 task_not_ready` / `404 artifact_not_found` | 非重试型；不重新提交付费任务 | 409：`opdomp_status` 轮询到 succeeded 再 `opdomp_3d taskId` 拉；404：按错误消息/`remote.artifacts` 换 artifact 名重拉。 |
| F6 | `AMR asset_error: refusing to overwrite an existing file`（图片/视频/音频/3D/world） | 预检直接拒绝、零网络（并发同 out 可能双扣费） | 换新文件名（`-r2`/`-r3`）或归档旧文件后再跑；外部维护 in-flight ledger 防并发同 out。 |
| F7 | **8K 文件大 / 下载超时 / preview omitted / >256MiB** | `>20MiB` preview 省略正常；`>256MiB` 或 `asset_error: asset too large` 不可恢复；签名 URL 30s 超时 | 现有 `poster-bg-8k.jpg`（37MB，6656×9984）已在磁盘无需重下；新生成 8K 先把用户级 `omp plugin config set opdomp requestTimeoutMs 120000`；仍失败则改 4K/6K 或 `outputFormat:"jpeg"`；poster 合成 fallback 4000×6000（实测 2.36s/250MB RSS）或 8000×12000（实测 8.05s/722MB RSS）；PNG→JPG 用 magick（≈0.6GB RSS），串行执行。 |
| F8 | **WebBridge 未就绪**：`upload webbridge status` exit 3 `operator_required`（`extension_connected:false`，daemon v2.0.36 vs latest v2.0.43） | 仅阻塞 live attach；不阻塞 dry-run（webbridge attach dry-run 仍 exit 0 `dry_run` 计划） | 记录到 `reports/browser-readiness.json`；fallback：`agent-browser` CLI ready 0.38.2 但隔离 session 为登录页（`# Faça login`）→ 需 operator headed 手动登录（`--headed --executable-path /usr/bin/chromium`，idle 1h 过期），或 operator 手动发布；**不得**声称 live 已发布；本 PoC 只做 dry-run。Live 前需 operator 勾选平台 AI 披露控件并 `--execute --yes --ack-disclosure`（`--ack-disclosure` 不写平台字段；仅 YouTube API `--synthetic-media true` 写入 `status.containsSyntheticMedia`）。 |
| F9 | YouTube API dry-run `YOUTUBE_ACCESS_TOKEN is not set` exit 3 `unavailable` | dry-run 也要求 token env 存在（token 检查先于 dry-run） | 仅 dry-run 可 `YOUTUBE_ACCESS_TOKEN=dummy`；日志/报告只记 `token_env_present` 不记值；live 需 operator 提供真实 token，否则走 WebBridge/手动。 |
| F10 | `opdomp_pipeline` 上传怪癖 | `syntheticMedia` 只允许 `transport:"api"`（传 webbridge → exit 2）；`metadata` 传 `visibility` → exit 2；`execute:true` 无 UI 时审批拒绝；子进程 env 仅 allowlist（无 `YOUTUBE_ACCESS_TOKEN`）→ YouTube api 经 pipeline 返回 exit 3 `unavailable` | 只做 pipeline `upload` dry-run + `ackDisclosure:true`；YouTube api dry-run 用直调 CLI；`privacy` 参数只在 `upload api` 传。 |
| F11 | `media compose cover` exit 2：`refusing to overwrite existing` / `title too long` / 背景 sidecar 不匹配 / 无 sidecar → synthetic false | compose 无 overwrite；模板未知占位符/超行会报错 | 先删旧输出+sidecar 或换名；使用 §4 已 `fit_title` 验证的 meta；确保背景 sidecar 与文件 sha 匹配（`keyart-01-4k.png` 已匹配）；绝不使用内置 Noto 模板；2:3 poster 不走 compose（走 `render_poster.py`）。 |
| F12 | `media metadata` / `verify` 拒绝 | metadata 覆盖需 `--overwrite`；title/desc/tags 超限 exit 2；YouTube upload 禁 `<` `>`；`verify` 对图片 exit 1；`verify` 不查分辨率 | 用已核算文案（32 字符标题、297 字符 tags、1000 字符描述、0 个 `<>`）；图片尺寸用 ffprobe/magick 自检；视频尺寸用 ffprobe 自加断言。 |
| F13 | `media release` 失败 | 某 slug 无封面且无 `--background` → exit 2；逐曲失败最终 exit 1 但仍写 report；FLAC 默认（WAV 0xFFFE 被 Spotify 规则拒）；`--normalize` 在 ffmpeg n9.0.2 实测可用 | staging 目录只放 `Awakening.mp3` 并确保 `covers-spotify/awakening.jpg` 存在；重跑加 `--overwrite`；交付前 `media loudness` 复测 -14±0.5 / TP≤-1；封面 sidecar 留在 assets 并写入 manifest。 |
| F14 | `media edit` 失败/漂移 | `--style` 无 `--timeline` exit 2；未知 caption key exit 2；caption 起始 ≥duration 被静默跳过；Stage B 传 `--sfx` 会重新 amix（丢失 loudnorm） | caption 起始全部 4.8–67.8s < 84；Stage B **不传** `--sfx`；先 `jq -e` 校验 timeline/style；失败不留输出/manifest；调整后重跑。 |
| F15 | 视频镜头缺失/短于目标时长（fallback） | 不可伪称镜头已生成 | 单镜头缺失：用对应 still Ken Burns 填该段（时长不变，素材替换；同步更新 `manifest`/limitations）；全部缺失：全 stills 版 84s（0 付费）；生成的 clip 短 <1s 用 `tpad`；短 >1s 改该段时长并同步更新 timeline/audio。 |
| F16 | 主机约束（转码/磁盘/内存） | NVENC 不可用（`h264/hevc/av1_nvenc` 均 exit 187 `unsupported device (2)`）；`libplacebo` 4K 静默坏帧（rc 0 但 `Failed creating FBO texture`/`video:0KiB`）；zscale 无输入色彩元数据 exit 187 `code 3074`；`/fast` 4.8GB free（100% used）；RAM 30Gi 高占用/swap 8–12Gi | 全程 CPU `libx264`/`libx265`；不用 libplacebo；zscale 前加 `setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=limited`；大文件只写 `/home`（`out/`、`work/`）；8K Chromium、4K upscale 串行执行，不并行重任务；`mktemp` 用 `work/.../tmp/`。 |

---

## 9. pykernel 波次编排与迭代记录 Schema（用于主 agent 执行本 runbook）

### 9.1 状态目录（`/fast/scratch/dawn/state/`，只放 JSON/sha256，绝不放媒体）
```text
/fast/scratch/dawn/state/
├── production-manifest.json            # 最终生产清单（单入口：waves/loops/assets/deliverables/gates）
├── waves/<wave_id>/wave.json           # 波次唯一真相（atomic_json 写：同目录 .tmp + os.replace）
├── waves/<wave_id>/events.jsonl        # 追加事件：spawned/wait_timeout/collected/gate_evaluated/steered
├── waves/<wave_id>/lanes/<lane>.json   # 可选结构化 lane 结果（非唯一真相）
├── iterations/<loop_id>/loop.json      # 迭代循环记录（baseline/attempts/verdict/best）
├── hashes/<wave_id>.sha256             # sha256sum -c 兼容
├── hashes/production.sha256
└── legacy/wave1_handles.json           # 既有 wave1 快照归档
```
- **跨盘原子写注意**：`state/` 在 `/fast`，`out/` 在 `/home`（`/`），`os.replace` 跨文件系统会 `EXDEV`；写 `out/.../manifest.json` 的临时文件必须建在 `out/.../` 同目录再 replace。`state/` 只写 JSON。`/fast` 现在仅 ~4.8G free，媒体（37MB 图、FLAC 50MB+、视频）全部放 `out/` / `work/`。
- pykernel 事实（SOURCE recon 32）：`agent(prompt, agent="sol-quick", label=...)`（model role `@m_flash`，不要传 `model=`，本机 `perCallModel:"off"`）；`wait(handles, raise_errors=False)`；每 handle 计入 `async.maxJobs=100`（上限 100），单波 spawn ≤32 leaves；handle 是 process-local，settled 后 ~30min 或 owner 结束即驱逐 → **持久真相是磁盘报告 + sha256**；长 wait 自动转后台 job，用外层 `wait` 工具取结果，不轮询；`write agent://<id>` 可中途 steering。

### 9.2 `wave.json` Schema（`kind:"dawn-wave-manifest"`, `schema_version:1`）
```json
{
  "kind": "dawn-wave-manifest",
  "schema_version": 1,
  "id": "wave2-assets",
  "title": "Dawn PoC paid assets: 6 video shots + 3D + world + poster/covers",
  "started_at": "2026-12-18T01:00:00Z",
  "finished_at": null,
  "pykernel": {"owner": "Main", "agent_role": "sol-quick", "model_role": "@m_flash", "max_leaves": 32, "spawned_count": 4},
  "rule": {"read_only": false, "paid_calls_allowed": true, "max_paid_calls": 12,
           "writes_allowed": ["out/dawn-of-the-planet-of-the-agents/", "work/dawn/", "/fast/scratch/dawn/state/"]},
  "gate": {
    "state": "pending",
    "checked_at": null,
    "rule": "all lanes completed + lane gate pass + domain gates; otherwise next wave blocked",
    "failed_lanes": [],
    "criteria": [
      "lane.status == completed",
      "report_path exists, bytes >= 200, contains MEASURED or SOURCE, no TODO",
      "wave2: shots 6/6 (or stills fallback declared) sidecars sha_match synthetic=true; GLB+sidecar; world artifact+sidecar; poster 7680x11520; 4 platform covers + spotify cover",
      "paid_calls_used <= max_paid_calls; generation-ledger has provider_task_id for every paid call"
    ]
  },
  "lanes": [
    {
      "lane": "video-shots",
      "slug": "video-shots",
      "agent_id": "w2-video-shots",
      "handle": "agent://w2-video-shots",
      "status": "spawned",
      "started_at": "2026-12-18T01:00:00Z",
      "finished_at": null,
      "report_path": "/fast/scratch/dawn/reports/wave2/video-shots.md",
      "report_sha256": null,
      "report_bytes": null,
      "gate": {"state": "pending", "checks": {"report_exists": false, "report_nonempty": false, "has_evidence_grade": false, "no_placeholder": false}},
      "model_observed": "@m_flash",
      "error": null
    }
  ]
}
```
- `status` 枚举：`pending|spawned|running|completed|failed|cancelled|timed_out|gate_failed`；lane gate 4 项同 criteria；失败修复策略：不改旧 `wave.json`，新建 `wave2-assets-r1`（或追加 `retry_of`，报告路径带 `-r1`）。
- **本 PoC 的三波计划**：
  - `wave2-assets`（并行 4 leaves）：① `video-shots`（串行 6 条 `opdomp_video`，写 shots-ledger.json、逐条 ffprobe/sidecar 检查、`reports/video.json`）；② `spatial-3d`（hy-3d-3.6 + 下载 + GLB magic/sidecar + `generation-requests.json` + `reports/spatial.json`）；③ `spatial-world`（worldlabs-atlas + status/artifacts 下载 + sidecar + `reports/spatial.json` 合并）；④ `poster-covers`（写模板/标题卡 + 8K poster + 4 平台 cover + spotify cover + `reports/templates.json`）。Gate：见 criteria；若 video-shots 遇到 F1/F4 无法完成，lane gate 记 `fallback:stills-only` 而非 fail（由 Main 决策）。
  - `wave3-assembly`（依赖 wave2 gate passed；并行 2 leaves）：① `trailer-assembly`（stems + Stage A video + audio mix/2-pass loudnorm + mux + Stage B youtube/vimeo + 可选 4K upscale + 竖版 60s 或 fallback；输出 `reports/video.json` 追加）；② `spotify-release`（`assets/music` + `media release` + verify/loudness + `reports/spotify/*.json`）。Gate：`media verify` ok、`edit manifest` 14 checks ok、loudness -14±0.5 / TP≤-1、ffprobe 尺寸/时长、release 1/1 + `sha256sum -c` OK。
  - `wave4-verify`（依赖 wave3 gate passed；并行 2–3 leaves，可加 1 个 `astra-high` 只读审阅，输出 note 到 `/fast/scratch/dawn/notes/`）：① `metadata-dryruns`（4 平台 metadata + upload dry-run wrappers + browser readiness + `reports/uploads-dry-run.json`）；② `verification-manifest`（`reports/verification.json` 全 20 gates + `manifest.json` + `SHA256SUMS` + `sha256sum -c` + `reports/production.json` + 交叉核对；更新 `state/production-manifest.json`）。Gate：verification `overall_ok:true`、manifest `all_checks_ok:true`、`problems:[]`、无 live uploads、无 repo 改动。
- 付费/资源纪律：paid calls 只发生在 `wave2-assets`（+ 可选 `wave3` 的 300s 主题）；每个 leaf 的 `paid_calls_used` 写进 loop/ledger；`video-shots` 必须串行（concurrency 1）；不要因为等待而 poll，用 `wait(handles, raise_errors=False)` 或 async-result 通知。

### 9.3 `loop.json` Schema（`kind:"dawn-iteration-loop"`, `schema_version:1`）
```json
{
  "kind": "dawn-iteration-loop",
  "schema_version": 1,
  "loop_id": "loop-yt-cover-v1",
  "wave_id": "wave2-assets",
  "lane": "poster-covers",
  "objective": "maximize cover visual/legibility score while keeping target_checks + disclosure + JetBrains-only typography",
  "metric": {"name": "cover_quality_score", "direction": "higher", "unit": "score",
             "baseline": 0.72, "best": 0.72, "target": 0.85, "max_iterations": 3},
  "guards": {
    "frozen_files": [],
    "scope_paths": ["out/dawn-of-the-planet-of-the-agents/deliverables/", "out/dawn-of-the-planet-of-the-agents/assets/templates/"],
    "paid_calls_max": 0,
    "paid_calls_used": 0,
    "disclosure_required": true,
    "require_generation_sidecar": true,
    "trademark_visible_text_clean": true,
    "jetbrains_only": true
  },
  "attempts": [
    {
      "attempt": 0,
      "label": "baseline",
      "started_at": "2026-12-18T01:20:00Z",
      "finished_at": "2026-12-18T01:21:00Z",
      "agent_id": "w2-poster-covers",
      "verdict": "keep",
      "verdict_reason": "baseline reference",
      "baseline_metric": 0.72,
      "metric_value": 0.72,
      "metric_delta": 0.0,
      "guards_ok": true,
      "artifacts": [
        {"role": "cover", "path": "out/dawn-of-the-planet-of-the-agents/deliverables/youtube/cover/youtube-cover.jpg",
         "sha256": "<64hex>", "bytes": 576067, "width": 3840, "height": 2160,
         "generation_sidecar": "out/dawn-of-the-planet-of-the-agents/deliverables/youtube/cover/youtube-cover.jpg.generation.json",
         "sidecar_sha256": "<64hex>", "provider_task_id": null, "model": "dawn-16x9", "synthetic": true}
      ],
      "input_hashes": {"template_sha256": "<64hex>", "background_sha256": "64f962663403b87e1cb90a0c28b759823fa16091deff859f4efbe9b94fd5435a"},
      "diff_stat": {"files_changed": 1, "insertions": 0, "deletions": 0},
      "evidence": "MEASURED"
    }
  ],
  "current_best_attempt": 0,
  "outcome": "baseline",
  "gate": {"state": "pending", "checked_at": null, "checks": ["metric improved if attempt>0", "guards ok", "target_checks ok"]}
}
```
- `verdict` 仅 `keep|revert`；`keep` 条件：`guards_ok == true` 且 metric 按 direction 改善（`lower`: `value < best`，`higher`: `value > best`）；否则 `revert`（保留记录与 sha，但不进最终清单）。`metric.baseline` 创建后不可变；`best` 只在 keep 时更新；别把“基线”当“改进”（recon 32 对 lunar recursive-si 的教训）。每个 attempt 必记 `artifacts[].sha256`。
- **建议 loops**：`loop-poster-8k-v1`（metric: 文本可读性+安全边距评分 0–1，guards: 2:3/宽≥7680/JetBrains only/sha；failed attempt revert）；`loop-yt-cover-v1`（同 cover）；`loop-video-shot-0N-v1`（metric: 叙事/手柄造型/一致性 rubric 0–5；`paid_calls_max: 2`，baseline=首条生成，keep/revert；注意 reroll 产生新 out 文件名）；`loop-loudness-v1`（metric: `abs(integrated_lufs + 14.0)` lower is better，guards: TP≤-1.0、LRA 8–14、duration 84±0.1；调 music gain 或 sidechain；max_iterations 2）。

### 9.4 参考编排 Python（≤60 行；stdout 仅为摘要，真值落盘）
```python
# 在 pykernel eval cell 中执行；agent()/wait() 来自 eval prelude；stdlib only。
import json, os, hashlib, pathlib
STATE = pathlib.Path("/fast/scratch/dawn/state")
def atomic_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)
def sha(p):
    h = hashlib.sha256(); h.update(pathlib.Path(p).read_bytes()); return h.hexdigest()

WAVE = "wave2-assets"
LANES = [
  ("video-shots", "…完整任务、契约、报告路径、只写报告+out/work、证据等级、3-5行最终回复…"),
  ("spatial-3d", "…"),
  ("spatial-world", "…"),
  ("poster-covers", "…"),
]
SHARED = "项目 DAWN OF THE PLANET OF THE AGENTS；先读 /fast/scratch/dawn/leads/production-runbook.md 对应章节；规则：…"
handles = []; entries = []
for lane, task in LANES:
    h = agent(SHARED + "\n" + task, agent="sol-quick", label=f"{WAVE}-{lane}")
    handles.append(h)
    entries.append({"lane": lane, "agent_id": h.id, "handle": h.handle, "status": "spawned",
                    "report_path": f"/fast/scratch/dawn/reports/{WAVE}/{lane}.md", "gate": {"state": "pending"}})
wave_path = STATE / "waves" / WAVE / "wave.json"
atomic_json(wave_path, {"kind": "dawn-wave-manifest", "schema_version": 1, "id": WAVE, "started_at": __import__("datetime").datetime.utcnow().isoformat()+"Z",
                        "pykernel": {"owner": "Main", "agent_role": "sol-quick", "model_role": "@m_flash", "max_leaves": 32, "spawned_count": len(LANES)},
                        "gate": {"state": "pending", "failed_lanes": []}, "lanes": entries})
# 独立 cell：结果 = wait(handles, timeout=3600, raise_errors=False)（会转后台 job，结果以 follow-up 到达）
# 收集 cell：对每个 (h, e, res) 更新 e.status/e.report_sha256/e.report_bytes/e.gate；写回 wave_path；全部 pass 才 gate.state="passed"
```
- 收集时用 `h.status`/`wait` 槽位 `RuntimeError` 判 failed；若内核重启，按 `agent://<id>` 或磁盘报告恢复（`read("agent://<id>")` 可能 expired 时只信磁盘）。`write agent://<id>` 用于发送预算/路径修正（不重启 leaf）。

---

## 10. 报告与清单 Schema（沿用 lunar 惯例 + dawn 增补）

### 10.1 `manifest.json`（`kind:"dawn-production-manifest"`, `schema_version:1`，生成器 `gen_manifest.py`）
```json
{
  "kind": "dawn-production-manifest",
  "schema_version": 1,
  "generated_at": "2026-12-18T02:00:00Z",
  "root": "out/dawn-of-the-planet-of-the-agents",
  "paths_relative_to": "out/dawn-of-the-planet-of-the-agents",
  "title": "DAWN OF THE PLANET OF THE AGENTS",
  "scope": {
    "produced": ["84s 1080p trailer (youtube/vimeo)", "60s 9:16 trailer (tiktok/x)", "8K 2:3 poster 7680x11520", "5 stills (4K class)", "7 audio stems + Awakening Spotify release", "3D GLB + worldlabs artifact", "4 platform metadata + upload dry-runs", "reports/manifest/SHA256SUMS"],
    "blueprint_only": [{"item": "180-hour feature", "spec": "12 Ages x 15 episodes x 60 min = 180h = 648,000s; 162,000 shots@4s; 21,600 clips@30s; 2,160 cues; ~1.5M words", "rendered": false, "source": "recon/wave1/27-180h-architecture.md"}]
  },
  "sources": ["assets/images/keyart-01-4k.png", "assets/images/poster-bg-8k.jpg", "assets/audio/music-01-awakening-90s.mp3", "..."],
  "timeline": {"relative_path": "timeline/dawn-trailer-timeline.json", "sha256": "<64hex>"},
  "platforms": {
    "youtube": {
      "video": {"relative_path": "deliverables/youtube/video/dawn-trailer-1080p.mp4", "sha256": "<64hex>", "bytes": 0,
                 "width": 1920, "height": 1080, "fps": 30.0, "avg_frame_rate": "30/1", "duration_sec": 84.0,
                 "codecs": {"video": "h264", "pix_fmt": "yuv420p", "audio": "aac", "sample_rate": 48000, "channels": 2},
                 "manifest": "deliverables/youtube/video/dawn-trailer-1080p.mp4.manifest.json",
                 "verify_ok": true, "verify_report": "reports/youtube/verify.json", "probe_report": "reports/youtube/ffprobe.json",
                 "loudness_report": "reports/youtube/loudness.json", "edit_manifest_checks_ok": true,
                 "derived": false, "upscaled_from": null},
      "cover": {"relative_path": "deliverables/youtube/cover/youtube-cover.jpg", "sha256": "<64hex>", "bytes": 0, "width": 3840, "height": 2160,
                "sidecar": "deliverables/youtube/cover/youtube-cover.jpg.generation.json", "synthetic": true,
                "provider": "local-compose", "model": "dawn-16x9", "sidecar_sha256_matches": true},
      "metadata": {"relative_path": "deliverables/youtube/metadata/youtube.metadata.json", "sha256": "<64hex>", "bytes": 0,
                   "title": "DAWN OF THE PLANET OF THE AGENTS", "title_chars": 32, "description_chars": 1000,
                   "tags_count": 20, "tags_joined_chars": 297, "chapters_count": 6,
                   "synthetic_media": {"declared": true, "field": "status.containsSyntheticMedia", "value": true, "surface": "api", "assets_count": 18, "operator_required": null},
                   "checks_ok": true},
      "reports": {"ffprobe": "reports/youtube/ffprobe.json", "verify": "reports/youtube/verify.json", "loudness": "reports/youtube/loudness.json",
                  "upload_api_dryrun": "reports/youtube/upload-api-dryrun.json",
                  "upload_webbridge_attach_dryrun": "reports/youtube/upload-webbridge-attach-dryrun.json",
                  "upload_agent_browser_attach_dryrun": "reports/youtube/upload-agent-browser-attach-dryrun.json"},
      "uploads": {"api": {"status": "dry_run", "exit_code": 0}, "webbridge": {"status": "dry_run", "exit_code": 0}, "agent-browser": {"status": "dry_run", "exit_code": 0}}
    }
  },
  "deliverables": {
    "poster": {"png": "deliverables/poster/dawn-poster-8k.png", "jpg": "deliverables/poster/dawn-poster-8k.jpg", "preview": "deliverables/poster/dawn-poster-8k-preview.jpg",
               "width": 7680, "height": 11520, "ratio": "2:3", "typography": "JetBrainsMonoNL Nerd Font Mono", "upscaled": false},
    "stills": ["deliverables/stills/dawn-still-01-keyart-3840x2160.png", "..."],
    "spotify_release": {"dir": "release/spotify-dawn-awakening", "audio": "release/spotify-dawn-awakening/audio/01 - Awakening.flac",
                        "cover": "release/spotify-dawn-awakening/covers/awakening.jpg", "cover_sidecar": "assets/covers-spotify/awakening.jpg.generation.json",
                        "release_json": "release/spotify-dawn-awakening/release.json", "release_csv": "release/spotify-dawn-awakening/release.csv",
                        "sha256sums": "release/spotify-dawn-awakening/SHA256SUMS", "tracks_ok": 1}
  },
  "spatial": {
    "mesh": {"relative_path": "assets/spatial/dawn-monolith-controller-8k-pbr.glb", "sha256": "<64hex>", "bytes": 0, "model": "hy-3d-3.6",
             "provider_task_id": "<m3d_...>", "sidecar": "assets/spatial/dawn-monolith-controller-8k-pbr.glb.generation.json",
             "glb_magic_ok": true, "request_recorded_in": "assets/spatial/generation-requests.json"},
    "world": {"provider_task_id": "<...>", "status_snapshot": "assets/spatial/world-status.json",
              "artifacts": [{"name": "<artifact>", "relative_path": "assets/spatial/dawn-monolith-world-<artifact>.glb", "sha256": "<64hex>", "bytes": 0,
                             "sidecar": "assets/spatial/dawn-monolith-world-<artifact>.glb.generation.json"}], "model": "worldlabs-atlas"}
  },
  "assets": [{"role": "image_background_youtube|poster_bg|audio_music|audio_speech|audio_sfx|video_shot|spatial_3d|spatial_world|template|titlecard|style|chapters|tags|cover_spotify",
              "relative_path": "...", "sha256": "<64hex>", "bytes": 0, "sidecar": "path|null"}],
  "generation": {
    "paid_calls": [{"kind": "video|image|audio|3d|world", "tool": "opdomp_*", "model": "magi-2", "provider_task_id": "<...>", "out": "assets/video/shots/shot-03-halcyon-eye.mp4",
                    "sha256": "<64hex>", "bytes": 0, "estimated_cost_usd": 0.48, "started_at": "...Z", "finished_at": "...Z", "synthetic": true}],
    "local_compose_calls": [{"platform": "youtube", "template": "dawn-16x9.html", "background": "keyart-01-4k.png", "out": "deliverables/youtube/cover/youtube-cover.jpg", "sha256": "<64hex>"}],
    "dry_runs_only": true,
    "tool_installs": []
  },
  "reports": {"production": "reports/production.json", "verification": "reports/verification.json", "uploads_dry_run": "reports/uploads-dry-run.json",
              "video": "reports/video.json", "audio": "reports/audio.json", "spatial": "reports/spatial.json", "image_gen": "reports/image-gen.json",
              "templates": "reports/templates.json", "verification_sha256": "<64hex>"},
  "summary": {"platforms": 4, "videos": 4, "videos_verified": 4, "masters": 1, "covers": 4, "spotify_covers": 1, "stills": 5, "poster": 1,
              "metadata": 4, "synthetic_declared_platforms": 4, "spatial_assets": 2, "audio_assets": 7, "release_tracks": 1, "paid_calls": 8,
              "total_deliverable_bytes": 0, "all_checks_ok": true, "problems": []},
  "evidence": {"manifest": "MEASURED", "verification": "MEASURED", "evidence_legend": {"MEASURED": "...", "SOURCE": "...", "INFERENCE": "..."}}
}
```
（`platforms.vimeo/tiktok/x` 同构；`tiktok/x` 的 `video` 指向竖版 1080×1920 60s 或 fallback letterboxed，`note` 记录；`cover` sidecar 各自路径；`metadata` 的 `description_chars` 等按实际 jq 写入。`manifest` 不含绝对路径/密钥；`gen_manifest.py` 写完后打印 `{ok,problems,summary,sha256sums_entries}` 并 `exit 0/1`。）

### 10.2 `reports/production.json`（`kind:"dawn-production-report"`, `schema_version:1`）
必需键：`kind, schema_version, generated_at, slice, environment{ffmpeg, python, node, bun, media, chromium, host}, worktree{path, branch, tracked_edits:false, note}, paths_relative_to, produced_vs_blueprint{produced[], blueprint_only[]}, steps[]`（每步 `{name, description?, command[], exit_code, wall_seconds, outputs?, evidence}`；至少含：stills copy、stems、templates/titlecards、poster render、covers ×5、video shots（或 fallback 说明）、spatial 3d/world、Stage A video、audio mix/loudnorm、Stage B edit youtube/vimeo、vertical/upscale（若做）、spotify release、metadata ×4、upload dry-run wrapper、cue frames、manifest+sha）、`deliverables_summary{}, metadata_summary{}, uploads_dry_run{summary_report, summary, entries}, checks{all_platform_verify_ok, all_edit_manifests_ok, all_metadata_ok, all_metadata_synthetic_declared, durations_ok, dimensions_ok, all_codecs_h264_yuv420p_aac_48k_stereo, poster_8k_ok, loudness_target_ok, cue_frames_no_missing_or_black, release_package_ok, sha256sums_ok, no_live_uploads, no_tracked_repo_edits}, limitations[], evidence_legend{MEASURED,SOURCE,INFERENCE}`。`wall_seconds` 用 `time`/时间戳记录。

### 10.3 `reports/verification.json`（`kind:"dawn-verification-report"`, `schema_version:1`，独立验证者写）
必需键：`kind, schema_version, generated_at, slice, worktree{...}, environment{...}, out_workdir_relative, paths_relative_to, checks[{id, ok, detail, evidence}], warnings[{id, severity, detail}], failures[], counts{checks_total, checks_passed, checks_failed, warnings, platforms, videos_verified, covers_checked, metadata_checked, upload_reports_checked, sha256sums_entries_checked, release_tracks_verified, spatial_checked}, overall_ok`。
建议 `checks[].id`（20 项，对应 §7）：`assets_inventory_and_sidecars, poster_8k_dimensions_ratio_typography, cover_youtube_target_sidecar, covers_platform_targets_sidecars, videos_probe_dimensions_verify, edit_manifests_14_checks, durations_84s_60s, trailer_loudness_target, full_decode_clean, cue_frames_not_black, templates_jetbrains_only, trademark_visible_text_clean, metadata_validation_all_platforms, metadata_synthetic_declared, uploads_dry_run_only_zero_live, browser_readiness_recorded, spatial_mesh_world_artifacts, spotify_release_verify_loudness, sha256sums_all_ok, manifest_crosscheck_no_tracked_edits`。warnings 应如实记录：如 poster 为 upscaled、视频为 stills fallback、既有 sidecar 历史 prompt 含 DualSense-style、WebBridge 未连接、X/TikTok API 为 unavailable 等。

### 10.4 `reports/uploads-dry-run.json`（`kind:"dawn-uploads-dry-run"`, `schema_version:1`）与单平台 wrapper
- 单平台 wrapper（`reports/<p>/upload-{api,webbridge-attach,agent-browser-attach}-dryrun.json`）：`{kind:"media-upload-dryrun", schema_version:1, platform, surface:"api"|"webbridge"|"agent-browser", dry_run:true, executed:false, exit_code, result:{...CLI JSON...}}`。
- 汇总：`{kind:"dawn-uploads-dry-run", schema_version:1, paths_relative_to, live_uploads_executed:0, executed_flag_used:false, ack_disclosure_passed:true, note, summary{entries, status_dry_run, status_unavailable, status_other, entries_with_operator_required_step, api_dry_run_platforms, api_unavailable_platforms, browser_attach_dry_run_platforms}, entries[{platform, surface, report, exit_code, result_code, success, status, executed:false, live_upload:false, message, entry_url, file{name,bytes}, synthetic_media_declared, synthetic_media, operator_steps}]}`。
- `reports/browser-readiness.json`：`{kind:"dawn-browser-readiness", schema_version:1, checked_at, webbridge:{status_exit:3, code:"operator_required", extension_connected:false, daemon_version:"v2.0.36", latest:"v2.0.43"}, agent_browser:{status_exit:0, code:"ready", version:"agent-browser 0.38.2", entry_read_first_line:"# Faça login", logged_in:false}, note:"dry-run attach works without browser; live publish requires operator login + UI disclosure toggle"}`。

### 10.5 `assets/generation-ledger.json`（所有付费调用 + 本地合成唯一台账）
```json
{
  "kind": "dawn-generation-ledger", "schema_version": 1,
  "paid_calls": [
    {"call_id": "pc-001", "kind": "video", "tool": "opdomp_video", "model": "wan3.0-video-prime",
     "request": {"prompt_sha256": "<64hex>", "prompt_chars": 0, "durationSeconds": 8, "aspectRatio": "16:9", "resolution": "1080p",
                 "references": [{"file": "assets/images/keyart-01-4k.png", "role": "reference"}], "generateAudio": true, "watermark": false},
     "out": "assets/video/shots/shot-01-dawn-reveal.mp4", "provider_task_id": "<...>", "job_id": "<job-...>",
     "status": "succeeded", "started_at": "...Z", "finished_at": "...Z", "sha256": "<64hex>", "bytes": 0,
     "sidecar": "assets/video/shots/shot-01-dawn-reveal.mp4.generation.json", "estimated_cost_usd": 2.24, "actual_cost_usd": null}
  ],
  "audio_calls_note": "opdomp_audio sidecars omit voice/format/music_length_ms/seed/loop; record full request here",
  "spatial_requests": {"hy-3d-3.6": {"prompt": "...", "parameters": {"generate_type": "Normal", "tex_res": "8k", "enable_pbr": true, "tex_fmt": "jpeg", "seam_less": true, "face_count": 1000000, "face_strict_mode": false, "result_format": "GLB"}},
                        "worldlabs-atlas": {"prompt": "...", "parameters": {"seed": 2001}}},
  "local_compose": [{"tool": "media compose cover", "platform": "youtube", "template": "dawn-16x9.html", "background_sha256": "...", "out": "...", "sha256": "..."}],
  "updated_at": "...Z"
}
```

### 10.6 `gen_manifest.py` 改造点（从 `work/lunar-spellcast/tmp/prod/gen_manifest.py` 拷贝）
1. `ROOT = Path("/home/vgpnk/Projects/ytchan/out/dawn-of-the-planet-of-the-agents")`；`PLATFORMS = ["youtube","vimeo","tiktok","x"]`；slug/filename 换 dawn；`kind` 全部改 `dawn-*`。
2. 读取新增报告：`reports/video.json`、`reports/audio.json`、`reports/spatial.json`、`reports/templates.json`、`assets/generation-ledger.json`；`manifest.generation.paid_calls` 从 ledger 复制（脱敏、无绝对路径/密钥）。
3. `platforms.<p>` 增补：`tiktok/x` 视频为竖版（1080×1920，60s）或 fallback；`derived/upscaled` 字段；`cover` 在 vimeo/tiktok/x；`metadata.chapters_count` 等由实际 jq/读取。
4. `deliverables` 增补 `poster`、`stills`、`spotify_release`；`spatial` 段；`scope.produced/blueprint_only`。
5. `SHA256SUMS` 扫描集合：`deliverables/**`、`assets/**`（全部非隐藏：images/audio/music/covers-spotify/templates/vfx/spatial/video/style.json/chapters*.json/tags-all.json/descriptions/generation-ledger.json）、`timeline/**`、`release/**`、`opentv/**`（若存在）；排除 `reports/**`、`publish/**`、`manifest.json`、`SHA256SUMS`、`assets/covers-src/**`；按 `(sha256, relpath)` 排序，格式 `f"{h}  {rel}\n"`（两空格）；`SHA256SUMS` 自身不入。
6. `summary.all_checks_ok` 复算：verify_ok / edit_manifest_checks_ok / metadata checks_ok / cover sidecar sha 匹配+synthetic / video|cover|metadata|poster|stills|release sha+bytes 与磁盘一致 / `problems == []`；否则 `exit 1` 并把 `problems` 写入 manifest。
7. 验证 `sha256sum -c` 通过后，再把 `reports/verification.json` 的 sha 写入 `manifest.evidence.verification_sha256`（或重跑 gen_manifest 二次定稿；注意 SHA 不覆盖 reports，不会循环依赖）。

---

## 11. 诚实边界、限制与法务 / 合规

### 11.1 已知未验证与限制（必须写入 production.json.limitations）
- **180h 是蓝图，不是成片**：本次只渲染 84s trailer + 60s 竖版/可选 4K upscale + 8K poster + 4K stills + 单曲 Spotify 包 + 3D/world + metadata/dry-run。metadata 描述与 manifest.scope 已显式声明。
- **视频全程 1080p 原生，无 AMR 原生 4K**：`dawn-trailer-2160p.mp4` 是 CPU Lanczos 升采样（derived），非生成模型原生；`media verify` 不校验分辨率，靠 ffprobe 断言。
- **`hy-3d-3.6` 与 `worldlabs-atlas` 在本项目此前从未付费实测**（recon 16/27；只有 dryRun）；首次真实运行可能遇到 entitlement/额度/超时/artifact 名称未知；sidecar 不记请求参数，已用 `generation-requests.json` 补账。
- **`elevenlabs-music-v2` / `elevenlabs-sound-v3` 输出容器未在官方 schema 固定**：下载后用 ffprobe 验证真实格式；现产出的 7 条已 ffprobe 验证（mp3 48k/44.1k）。
- **视频模型无 seed、无 negative_prompt**：跨镜头一致性只能靠 5 张固定参考图 + prompt；video 镜头 prompt 含大量静态参考，仍可能出现角色/手柄细节漂移，需人工审片（Reject → reroll 预算内）。
- **异步下载恢复缺口**：视频/音频 job 若在远端 succeeded 后本地 job 死亡，无工具按 taskId 重下（视频仅末帧）；必须保持 session 存活并及时收结果。
- **WebBridge/agent-browser live 未就绪**：WebBridge extension 未连接（exit 3）；agent-browser 隔离 session 未登录；本次只做 dry-run，不声称任何 live publish。
- **`media release` 的 `--normalize` 与 opdomp 插件参数描述冲突**：本机 ffmpeg n9.0.2 实测可用（recon 11：-14.0 LUFS / -1.5 dBTP）；仍以 `media loudness` 实测为准。
- **SFX credits 成本未知**；ElevenLabs live `$0.08/1K` vs 文档 `$0.10/1K` 不一致，预算用保守值。
- **无人类听觉/审美评审**：由 lead 人工看图/听音/审片，`verification.json` 记录人工 review 方法。
- **TikTok/X 视频主方案 60s 需竖版专用 Stage A**；若时间不足走 `media render --frame portrait --fit contain` 的 letterboxed fallback，需在报告如实标注。

### 11.2 法务 / 商标 / 披露（operator_required，必须升级人工审核）
- **DualSense 造型联想与 trade dress**：设定要求“一眼联想到 DualSense 但为原创 Monolith-1 / The Controller”。可见画面（keyart/poster/stills/video 3D）不得出现 Sony / PlayStation / PS5 / DualSense 的 logo、文字、包装或官方产品图；所有可见文本、封面、海报、字幕、metadata、tags 对 `sony|playstation|ps5|dualsense` grep 必须 0 命中。**若商业化使用与 DualSense 高度近似的造型，存在商标/trade dress 侵权风险**，需法务签核；创意上按原创“obsidian monolithic game controller”处理。
- **历史 sidecar prompt 残留**：`keyart-01-4k.png.generation.json` 与 `poster-bg-8k.jpg.generation.json` 的 `request.prompt` 含 "DualSense-style" 字样（仅内部 provenance，不对外展示）；**不得**把这些 sidecar 作为对外文档发布；新生成 prompt 不使用该词。`verification.json` 记 warning + `operator_required: legal_review`。
- **片名 / IP 致敬**：`DAWN OF THE PLANET OF THE AGENTS` 是对 `Dawn of the Planet of the Apes` 与 `2001: A Space Odyssey` 的致敬/戏仿式原创名称；不复制电影对白、镜头、海报构图或配乐；配乐 prompt 明示 "no quoting of existing film scores"。商业发行前需 IP/商标检索与法务签核。
- **HALCYON VO 的 "Daisy, Daisy..."**：歌词来自 1892 年公有领域歌曲 "Daisy Bell"，但该引用与 HAL 9000 强关联；保留为原创角色 HALCYON 的致敬台词，需法务确认。AI 生成语音/音乐/图像均触发平台披露义务。
- **平台合成媒体披露**：YouTube `status.containsSyntheticMedia=true`（API `--synthetic-media true` + Studio AI use）；Vimeo web checkbox "Includes AI-generated content that appears real"；TikTok `post_info.is_aigc` / Studio AI-generated toggle；X `made_with_ai` / Content Disclosures→Made with AI；Pornhub 不适用（本次不做）；Spotify 经 distributor AI credits。`--ack-disclosure` 只是操作员确认，不写平台字段；live 上传必须 operator 在 UI 设置并读回验证。
- **ElevenLabs Default voices 2026-12-31 到期（P0）**：全部 VO 已/必须在该日期前生成归档；之后若需 reroll 用 BytePlus 或等待 AMR 更新 voice enum。

---

## 12. 证据索引与本轮实测记录

### 12.1 Recon 报告（SOURCE，均在 `/fast/scratch/dawn/recon/wave1/`）
- `11-pipeline-cli.md`：media CLI 命令/退出码/compose（4K实测）/release（Spotify -14 LUFS 实测）/metadata/upload dry-run/opentv；`compose` 无 overwrite；`verify` 不验图。
- `12-platforms-audit.md`：6 平台 profile 限额/封面规格/披露矩阵/180h 平台处置。
- `13-opdomp-image-contract.md`：图像 dryRun/参数/8K 仅 nano-banana-3/20MiB preview/256MiB cap/30s timeout。
- `14-opdomp-video-contract.md`：video 9 模型矩阵/async receipt/轮询/失败码/无 taskId 重下/并发门。
- `15-opdomp-audio-contract.md`：音频契约/inline speech/async music+sfx/sidecar 缺口/格式坑/402 历史。
- `16-opdomp-spatial-contract.md` 与 `09-3d-catalog.md`/`10-world-catalog.md`：hy-3d-3.6/worldlabs-atlas 完整参数、artifact 下载、256MiB、409/404、dryRun。
- `18-lunar-patterns.md`：lunar 目录/schema/校验门/gen_manifest.py/run_dryruns.sh/失败点。
- `19-media-edit-contracts.md`：timeline/style/sfx 契约、media edit 局限、两段式装配、Stage A/B 与 14 checks。
- `20-host-capabilities.md`：Chromium 8K（8000×12000 8.05s/722MB RSS）、CPU x264/x265、NVENC 187、libplacebo 4K 失败、zscale 陷阱、/fast 满/内存紧。
- `21-fonts-typography.md`：JetBrains/Noto 字体事实、CSP `font-src 'none'`、不能内嵌字体、三套排版与 fit_title 陷阱。
- `22-color-palette.md`：10 token/ramp/对比度。
- `27-180h-architecture.md`：180h 可行性、成本/存储/并发、12 Ages、递归自改进。
- `30-prompt-library.md`：SHOT-01..08 完整 prompt 与 dryRun 证据。
- `31-disclosure-upload.md`：disclosure gate、WebBridge 未就绪、agent-browser 登录页、dry-run 实测、live lunar 证据。
- `32-pykernel-schema.md`：pykernel agent()/wait()、上限、目录与 wave/loop JSON schema。
- `08-voice-casting-map.md`、`06-audio-music-mapping.md`、`07-audio-sfx-mapping.md`：声音 id/Default voice 到期/提示词/费用。

### 12.2 本轮实际运行（MEASURED，exit code）
- `ls /usr/share/fonts/TTF/JetBrainsMonoNLNerdFontMono-*.ttf` → 16 文件；`fc-match 'JetBrainsMonoNL Nerd Font Mono:style=Regular'` → `JetBrainsMonoNLNerdFontMono-Regular.ttf: "JetBrainsMonoNL Nerd Font Mono" "Regular"`（exit 0）。
- `.venv/bin/media --version` → `media 0.1.0`（exit 0）；`ffmpeg -filters` 含 zoompan/xfade/drawtext/loudnorm/ebur128/adelay/amix/alimiter/afade/overlay/ass/subtitles/tpad/fade（exit 0）。
- `compose.fit_title`（.venv python，exit 0）：16:9 3840×2160 meta 0.66/0.11 → `['DAWN OF THE PLANET','OF THE AGENTS']` px=238；9:16 1080×1920 0.80/0.09 → 3 行 px=97；2:3 7680×11520 0.80/0.085 → 3 行 px=653；2:3 4000×6000 → px=340；Spotify 3000×3000 0.86/0.14 `AWAKENING` → `['AWAKENING']` px=420。
- 自定义 JetBrains 模板 `media compose cover --platform youtube`（背景 `keyart-01-4k.png`，模板 `dawn-yt-4k-test.html`，输出 `/fast/scratch/dawn/tmp/prod-runbook-test/yt-cover-test.jpg`）→ **exit 0**；3.75s；MAXRSS 324,716KB；3840×2160 mjpeg；576,067B；sha256 `6aca3bc273c83880ba6b68baa269d293e274d7e9bcd50f81d15319cfcbc22be9`；sidecar `provider:"local-compose", synthetic:true`，references 背景 sha `64f962...` + 模板 sha；人工查看预览：JetBrains Mono 渲染、2 行标题、灯带、副标，无裁切。
- 自定义 JetBrains 模板 `media compose cover --platform tiktok` → **exit 0**；1.47s；1080×1920 mjpeg；145,980B；synthetic true；预览 3 行标题+副标无溢出。
- 2:3 模板 `compose.render_html` + Chromium `--window-size=1200,1800`（背景 poster-bg-8k.jpg）→ **exit 0**；1.77s；1200×1800 PNG 2,741,221B；预览 3 行标题+灯带+tagline+credits 正常。
- Spotify 模板 `media compose cover --platform spotify`（AWAKENING）→ **exit 0**；6.47s；3000×3000 mjpeg 455,004B；synthetic true；预览单行标题+单行副标正常。
- 资产盘点（快照）：12 个 `.generation.json`（5 图 + 7 音）全部 `sha_match=True bytes_match=True synthetic=True`（exit 0）；ffprobe：keyart/character/halcyon 3840×2160 png；poster-bg-8k 6656×9984 mjpeg；tribe-goldengate 5440×3060 jpeg；music 90.024s 48k stereo；vo-narrator 10.16s / vo-halcyon 19.44s 44.1k mono；sfx 6.0/1.48/15.0/3.48s 44.1k stereo。
- 商标 grep（`out/.../assets` `*.json`）：仅 `keyart-01-4k.png.generation.json` 与 `poster-bg-8k.jpg.generation.json` 的 prompt 命中 "DualSense"（历史内部 sidecar）；无可见文本文件含相关词。
- 文案长度核算（python，exit 0）：title 32；tags 20 项 joined 297；description 最终 1000 字符（≤5000，无 `<`/`>`；旧版含品牌否定句时为 987）；x post 105；tiktok caption 125；chapters 6（间隔 ≥10s）。
- 主机快照：`/fast` 4.8G avail / 100% used；`/home` 436G avail / 54% used（`df -h` exit 0）；`date -u` = `2026-12-18T00:43:36Z`。
- 本轮产生的临时文件在 `/fast/scratch/dawn/tmp/prod-runbook-test/`，撰写完成后已 `rm -rf` 清理；未修改任何 repo 文件（`out/`、`work/` 未写入）。

### 12.3 一句话交接（给 Main / 下一个 wave 执行者）
1. 先跑 §2 盘点确认资产现状 → 写模板/标题卡（§4/§6）→ 如需高清 still 或 reroll 再考虑付费（本 PoC 图/音已够）→ `wave2-assets`：串行 6 条视频 + 3D + world（$8.60 主路线，含 reroll 约 $16–20）→ `wave3-assembly`：Stage A/B trailer + Spotify release（本地免费）→ `wave4-verify`：metadata ×4 + dry-run ×12 + 20 gates + manifest/SHA256SUMS。任何 402/402-like/timeout/WebBridge 未就绪按 §8 停与降级，stills-only 版本永远可交付。



