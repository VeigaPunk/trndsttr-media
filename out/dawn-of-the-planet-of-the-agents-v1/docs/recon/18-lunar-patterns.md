# Wave1 / Lane 18 — Lunar Spellcast 可复用生产模式（lunar-patterns）

范围：只读研究 `out/lunar-spellcast/`、`evidence/lunar-*`、`work/lunar-spellcast/tmp/prod/`、`docs/VERIFICATION.md`、`README.md`。未修改任何仓库文件，未调用付费生成；未运行 `media` 渲染；仅运行 `sha256sum -c SHA256SUMS`（只读）。

## 0. 本 lane 实测命令与总览
- `cd out/lunar-spellcast && sha256sum -c SHA256SUMS | tail -5; echo exit=$?` → 最后几行 `...: OK`，`exit=0`，耗时 2.06s（50 条全通过）。**MEASURED**
- `find out/lunar-spellcast ...` / `jq ...` 读取各报告与清单；`du`/`ls`/`stat` 确认存在性与时间戳。**MEASURED**
- `work/lunar-spellcast/tmp/prod/gen_manifest.py`、`run_dryruns.sh` 仍在仓库（gitignored `work/`），可直接复用为 dawn 模板。**SOURCE** `work/lunar-spellcast/tmp/prod/gen_manifest.py:13,155,311,337`，`run_dryruns.sh`
- 产物根目录 `out/lunar-spellcast/` 总大小约 2.9G（含 5 个平台视频 3 份 323MB + tiktok/x 2 份 716MB + x 720p 315MB，共 2.717GB deliverable bytes）。**MEASURED** `du -sh out/lunar-spellcast` → `2.9G`；`manifest.json.summary.total_deliverable_bytes=2717216153`。**SOURCE** `out/lunar-spellcast/manifest.json:.summary`
- 重要结构事实：本地 5 平台包（`out/lunar-spellcast/`）之后还有一轮独立 **live publish wave**（Kimi WebBridge UI 上传，YouTube/Vimeo/TikTok/X 公开成功，Pornhub `operator_required`），其证据在 `evidence/lunar-publish-*.json` / `evidence/lunar-verify-*.json`，浏览器原始 logs/shots 在 `out/lunar-spellcast/publish/<platform>/{logs,shots,verify-logs,verify-shots}/`。生产报告（`reports/production.json`）明确写的是 0 live uploads；发布波次不在 `manifest.json`/`SHA256SUMS` 里。**SOURCE** `reports/production.json:.limitations[0]`、`evidence/lunar-publish-2026-12-17.json:.wave_summary`

## 1. 目录布局（实测）
```
out/lunar-spellcast/                       # gitignored (out/ in .gitignore)
├── manifest.json                          # 40,974 B, kind=lunar-production-manifest v1
├── SHA256SUMS                             # 5,395 B, 50 行
├── timeline/
│   └── lunar-timeline.json                # media-timeline v1 (7 cues, 2 markers, 7 chapters)
├── assets/
│   ├── style.json                         # media-style v1: captions + overlays
│   ├── chapters.json                      # [{time,title}] x7
│   ├── tags-<platform>.json               # 5 个平台 tags 数组
│   ├── sfx/
│   │   ├── sfx.json                       # media-sfx v1: source_gain_db + 11 tracks
│   │   └── *.wav                          # bed-lunar-drone.wav 66.6MB + 7 cue + 3 mark (pcm_s16le 48k stereo)
│   ├── vfx/
│   │   ├── lunar-sigil.png, chidori-bolt.png, generate_assets.py
│   │   └── test/                          # verify_style.py + verification.json + frames
│   ├── images/                            # 2 张付费生成的背景图 + .generation.json sidecar
│   │   ├── lunar-cover-tiktok.jpg (+ .generation.json)
│   │   └── lunar-cover-youtube.png (+ .generation.json)
│   └── palette/
│       ├── palette.json                   # lunar-palette v1 (10 frames, 1870 samples)
│       └── frames/                        # 抽帧 PNG
├── deliverables/<platform>/{video,cover,metadata}/
│   ├── video/lunar-spellcast-<p>.mp4 (+ .manifest.json for y/v/t/p; x 复用 tiktok manifest; x 另有 -720x1280.mp4)
│   ├── cover/<p>-cover.jpg (+ .generation.json) ; pornhub: pornhub-thumb-640x360.jpg (无 sidecar)
│   └── metadata/<p>.metadata.json
├── reports/
│   ├── production.json, verification.json, uploads-dry-run.json
│   ├── image-gen.json, sfx.json, vfx.json, parsing.json, palette.json, recursive-si.json
│   ├── frames/{tiktok,youtube}_<raw>.png      # 20 张 cue/marker/end 帧
│   └── <platform>/{ffprobe,verify,loudness}.json + upload-{api,webbridge-attach,agent-browser-attach}-dryrun.json
│       # x 另有 ffprobe/verify/loudness-720x1280.json；tiktok 另有 poster-1333.png
└── publish/<platform>/{logs,shots,verify-logs,verify-shots}/
    # WebBridge 发布/验证原始 JSON/HTML/TXT/PNG（gitignored）；youtube logs186/verify-logs68/verify-shots13，x logs79 等
```
**MEASURED**（`find out/lunar-spellcast -maxdepth 3`、`ls -la`、各 `find` 计数）。**SOURCE** 布局与 `reports/production.json` steps 一致。

evidence 目录（tracked，只放 JSON，不放媒体；`.gitignore` 排除 `evidence/*.mp4|wav|srt` 等）：
- `evidence/lunar-spellcast-2026-12-17.json`：总记录（`schema: trndsttr-media/evidence/v1`）
- `evidence/lunar-publish-2026-12-17.json`：发布波次总记录
- `evidence/lunar-publish-<platform>-2026-12-17.json` ×5、`evidence/lunar-verify-<platform>-2026-12-17.json` ×5
**SOURCE** `.gitignore:11-23`、`git ls-files | grep lunar`、文件内容。

## 2. 各 schema 精确字段（建议 dawn 沿用同名 kind 前缀换 slug）

### 2.1 `manifest.json`（生成器：`gen_manifest.py`）
顶层 keys：`kind="lunar-production-manifest"`, `schema_version=1`, `generated_at` (UTC Z), `root="out/lunar-spellcast"`, `paths_relative_to="out/lunar-spellcast"`, `source_clip{name,sha256,trim{source_start_seconds,source_end_seconds,duration_seconds,source_start_time,source_end_time}}`, `timeline{relative_path,sha256}`, `platforms{}`, `assets[]`, `cue_frames[]`, `reports{production,uploads_dry_run}`, `summary{}`, `evidence{manifest:"MEASURED",verification:"MEASURED"}`。**SOURCE** `gen_manifest.py:311-335`、`out/lunar-spellcast/manifest.json`
- `platforms.<p>.video`：`relative_path, sha256, bytes, width, height, fps (float), avg_frame_rate, duration_sec, codecs{video,video_profile,pix_fmt,audio,audio_profile,sample_rate,channels}, manifest, verify_ok, verify_report, probe_report, loudness_report, edit_manifest_checks_ok`；x 额外 `source_copy, note, borrowed_edit_manifest, borrowed_edit_manifest_platform, borrowed_edit_manifest_checks_ok` 及 `.fallback`（同 video 结构 + `note, command`；`manifest:null`）。**SOURCE** `gen_manifest.py:48-82,183-222`
- `platforms.<p>.cover`：`relative_path, sha256, bytes, width, height, sidecar, synthetic, provider, model, sidecar_kind, sidecar_role, sidecar_platform, sidecar_sha256_matches, sidecar_sha256_declared`；无 sidecar 时 `synthetic:null, sidecar:null, sidecar_note`。**SOURCE** `gen_manifest.py:84-109`
- `platforms.<p>.metadata`：`relative_path, sha256, bytes, title, title_chars, description_chars, tags_count, tags_joined_chars, chapters, chapters_count, limits, synthetic_media{declared,field,value,surface,assets_count,operator_required} | null, checks_ok, checks[]`。**SOURCE** `gen_manifest.py:111-137`
- `platforms.<p>.reports{ffprobe,verify,loudness,upload_api_dryrun,upload_webbridge_attach_dryrun,upload_agent_browser_attach_dryrun[,poster][,fallback_*]}`；`platforms.<p>.uploads{api,webbridge,agent-browser}`（每个 `{report,exit_code,success,code,message,synthetic_media}` 来自 wrapper 的 `.result`）。**SOURCE** `gen_manifest.py:139-153,198-267`
- `assets[]`：`{role, relative_path, sha256, bytes}`，role 含 `style,sfx_manifest,vfx_*,palette,cover_background_* (+sidecar),chapters,sfx_<stem>,tags_<p>` 共 26 项。**SOURCE** `gen_manifest.py:269-284`
- `cue_frames[]`：`{relative_path, sha256, bytes}` 共 20 项。
- `summary`：`platforms,videos,videos_verified,covers,metadata,synthetic_declared_platforms,synthetic_null_platforms,assets,cue_frames,total_deliverable_bytes,all_checks_ok,problems[]`。**SOURCE** `manifest.json.summary`
- 注意：manifest 不含 reports 文件的 sha256（只引用路径）；`all_checks_ok` 由脚本内联复算（verify_ok、edit manifest checks、metadata checks、cover sidecar sha、video/cover hash vs 实际文件）。**SOURCE** `gen_manifest.py:286-308`

### 2.2 `reports/production.json`（kind `lunar-production-report`, v1）
keys：`kind, schema_version, generated_at, slice, environment{ffmpeg,python,runtime,installs_or_updates}, worktree{path,branch,tracked_edits,clean,note}, main_checkout{branch,head}, source{name,sha256,probe{},trim{},evidence}, paths_relative_to="out/lunar-spellcast", generated_at, steps[21], deliverables_summary{}, metadata_summary{}, uploads_dry_run{summary_report,summary,entries[]}, checks{10 booleans}, timing_note, limitations[], evidence_legend{MEASURED,SOURCE,INFERENCE}`。**SOURCE** `reports/production.json`
- `steps[]` 元素：`{name, description?, command (array, 截断/占位允许), exit_code?, wall_seconds (timed 或 null), ...step-specific (outputs, frames[], exit_codes, statuses, live_uploads_executed, evidence)}`。21 步：render 5 + copy 1 + thumb 1 + metadata 5 + reports 6 + cue_frames 1 + upload_dry_runs 1 + manifest 1。
- `checks`：`all_platform_verify_ok, all_edit_manifests_ok, all_metadata_ok, all_metadata_chapters_7, durations_347_0, dimensions_ok, all_codecs_h264_yuv420p_aac_48k_stereo, cue_frames_no_missing_or_black, no_live_uploads, no_tracked_repo_edits`。
- `cue_frames` 步内嵌每帧实测：`{kind,raw,timeline_seconds,frame_time_seconds,path,exists,bytes,mean_luma_yavg,black_frame}` + `missing_frames, black_frames, dimensions, visual_review{method,frames_inspected,findings}`。**SOURCE** `reports/production.json:.steps[name=cue_frames]`

### 2.3 `reports/verification.json`（L8 独立验证，kind `lunar-verification-report`, v1）
keys：`kind, schema_version, generated_at, slice, worktree{branch,base_commit,tracked_edits_in_this_slice}, out_workdir_relative, paths_relative_to, environment{host_os,ffmpeg,ffprobe,python,node,bun,git}, checks[21]{id,ok,detail,evidence}, warnings[3]{id,severity,detail}, failures[], counts{checks_total,checks_passed,checks_failed,warnings,platforms,videos_verified,covers_checked,metadata_checked,upload_reports_checked,sha256sums_entries_checked,tests{passed,skipped,subtests_passed}}, overall_ok`。**SOURCE** `reports/verification.json`
- 21 个 check id：`timeline_cli_rerun_identical, timeline_structure, source_integrity, videos_probe_verify, videos_hashes_manifests, video_trim_boundary_crop, covers_targets_sidecars, cover_pornhub_frame_provenance, metadata_validation, uploads_dry_run_only, audio_sfx_alignment, loudness_and_audio_streams, captions_vfx_frames_and_timestamps, rosebuttonxxt_final_frame_parse, image_gen_report_crosscheck, recursive_si_crosscheck, parsing_palette_crosscheck, sfx_vfx_reports_crosscheck, production_report_crosscheck, full_test_suite, cli_syntax_and_help`。
- 3 个 warnings 都是真实漂移/边界点（见 §5）。
- 这是最值得 dawn 完全照抄的“独立验收报告”范式：checks + warnings + failures + counts + overall_ok，且每项带 `evidence`（命令/退出码）。

### 2.4 `reports/uploads-dry-run.json`（kind `lunar-uploads-dry-run`, v1）
`paths_relative_to, live_uploads_executed:0, executed_flag_used:false, ack_disclosure_passed:true, note, summary{entries:15,status_dry_run:11,status_unavailable:4,status_other:0,entries_with_operator_required_step:14,api_dry_run_platforms,api_unavailable_platforms,browser_attach_dry_run_platforms,disclosure_operator_required_platforms,disclosure_null_platforms}, entries[15]`；entry：`{platform, surface(api|webbridge|agent-browser), report, command_kind, exit_code, result_code, success, status(dry_run|unavailable), executed:false, live_upload:false, message, entry_url, file{name,bytes}|null, privacy, planned_requests|null, operator_handoff_required, handoff_required|null, synthetic_media_declared, synthetic_media|null, disclosure_operator_required}`。**SOURCE** `reports/uploads-dry-run.json`
- 单平台 wrapper（`reports/<p>/upload-*-dryrun.json`，kind `media-upload-dryrun`, v1）：`{kind,schema_version,platform,surface,dry_run:true,executed:false,exit_code,result:{...CLI JSON...}}`；由 `run_dryruns.sh` 的 `run_one()` 生成，所有调用都带 `--ack-disclosure`，从不带 `--execute/--yes`。**SOURCE** `work/lunar-spellcast/tmp/prod/run_dryruns.sh:17-31,48-63`、`reports/youtube/upload-api-dryrun.json`

### 2.5 其它报告 kind 一览（键名已核）
- `reports/image-gen.json`：`kind=lunar-image-gen-report, schema_version, generated_at, paths_relative_to, models{}, paid_calls[], covers{<p>:{path,bytes,width,height,sha256,checks_ok,sidecar{sidecar_path,kind,role,platform,provider,model,synthetic,provider_task_id,request{prompt,negative_prompt,width,height,duration_seconds,seed,title,subtitle,references[]},output{name,sha256,bytes,width,height,duration_seconds,postprocess[]},started_at,finished_at,evidence,checks{10 booleans}}}}, tests[], limitations[], ...`。含 2 次付费 `gpt-image-2.6-flare` 调用 + 1 次本地校验拒绝（exit 2）+ 本地 compose 5 covers + rosebuttonxxt 采样。**SOURCE** `reports/image-gen.json`
- `reports/sfx.json`：`kind=lunar-sfx-report, schema_version, slice, date, paths_relative_to, generator, opdomp_files, sfx_manifest, timeline_fit, cue_mapping, mix_design, mix_verification, assets[11]{name,path,bytes,sha256,codec,sample_format,bits_per_sample,sample_rate,channels,container,duration_seconds,frames,peak_db,rms_db,mean_volume_db,peak_count,flat_factor,dc_offset,full_scale_samples,first/last_8_samples_max_abs}, checks[25]{...}, checks_all_passed:true, summary, limitations[], ...`。**SOURCE** `reports/sfx.json`
- `reports/vfx.json`：`kind=lunar-vfx-report, schema_version, generated_at, slice, worktree, references, outputs, style_summary, colors, verification{script,json,command,exit_code,frame_source,encode_args,segments[9]{id,source_start,rel_start,duration,encoded_probe,baseline_probe,render_exit_code,baseline_exit_code,active_captions,active_overlays,active_flashes,total_seconds},frames[20]{segment,label,rel_time,portrait/landscape_png,baseline_png,changed_pixels,bbox,safe_rect_ok,yavg_*},flash_yavg_measurements[],clean_tail_frames[],summary}, glyph_tests, crop_visibility_proof, full_timeline_schedule_validation, cli_integration{runs,all_runs_14_checks_ok,...}, independent_review, evidence_grades, evidence_legend, installs_or_updates, limitations[]`。**SOURCE** `reports/vfx.json`
- `reports/parsing.json`（`lunar-parsing-report`: sections a_color_core,b_png_reader,c_font_core,d_agent_tools,e_bridge,f_test_subsets,g_palette,h_recommended_vfx_colors,environment,source_frames,evidence,limitations）、`reports/palette.json`（`lunar-palette`: `ok, frames[10], samples, palette, accents, checks[5]`）、`reports/recursive-si.json`（`recursive-si-report`: colour_loop/decode_loop/eval_image/environment/verification/limitations）。**SOURCE** 上述文件

### 2.6 平台级报告与元数据
- `reports/<p>/ffprobe.json`：原生 `ffprobe -show_streams -show_format` JSON（`streams[]`,`format{}`）。**SOURCE** `reports/youtube/ffprobe.json`
- `reports/<p>/verify.json`：CLI `media verify --platform <p> --json`：`{kind:"media-verify",schema_version,platform,input{name},ok,checks[7]{name,ok,detail}}`（video_stream,container,video_codec,pix_fmt,audio_codec,max_bytes,max_duration）。**SOURCE** `reports/youtube/verify.json`
- `reports/<p>/loudness.json`：`{kind:"media-loudness",schema_version,input{name},filter:"ebur128=peak=true",command{program,args},integrated_lufs,integrated_threshold_lufs,loudness_range_lu,lra_threshold_lufs,lra_low_lufs,lra_high_lufs,true_peak_dbfs,note}`。**SOURCE** `reports/youtube/loudness.json`
- `deliverables/<p>/metadata/<p>.metadata.json`（kind `media-metadata` v1）：`{kind,schema_version,platform,input{name,duration},title,description,tags[],chapters[{time,seconds,title}],limits{title_max_chars,description_max_chars,tags_max_chars},tags_length_rule,synthetic_media{declared,field,value,surface,assets[{role,model,sha256}],operator_required}|null,checks[4]{name,ok,detail}}`。**SOURCE** `deliverables/youtube/metadata/youtube.metadata.json`
- 视频 `.<ext>.manifest.json`（CLI `media edit` 写出，kind `media-edit` v1）：`{kind,schema_version,platform,input,output,command,ffmpeg_version,decisions{clip,frame,fit,crop,target,style,sfx,audio,poster_at,timeline,window_source},checks[14]{name,ok},evidence}`。**SOURCE** `deliverables/youtube/video/lunar-spellcast-youtube.mp4.manifest.json`
- `timeline/lunar-timeline.json`（CLI `media timeline`）：`{kind:"media-timeline",schema_version:1,source,trim{source_start_seconds,source_end_seconds,duration_seconds,source_start_time,source_end_time,duration_time},timestamps[],cues[],markers[],chapters[],checks}`。**SOURCE** `timeline/lunar-timeline.json`
- `assets/style.json`（`media-style` v1：`font,font_size,fg,bg,box_alpha,border,border_width,shadow,caption_y,display_seconds,fade_seconds,captions{slug:{text,accent?,display_seconds?,flash?{color,alpha,seconds}}},overlays[{file,at,duration,width,x,y,alpha?}]`）；`assets/sfx/sfx.json`（`media-sfx` v1：`source_gain_db,tracks[{file,at,duration,gain_db,label}]`）。**SOURCE** 两文件

### 2.7 sidecar（`.generation.json`）契约
字段：`schema_version:1, kind:"image", role:"cover", platform, provider("amr"|"local-compose"), model, request{prompt,negative_prompt,width,height,duration_seconds,seed,(title,subtitle),references[{name,sha256,role,synthetic?,provider?,model?}]}, provider_task_id, output{name,sha256,bytes,width,height,duration_seconds,postprocess[]}, synthetic:true, started_at, finished_at, evidence:"empirically_tested"`。**SOURCE** `assets/images/lunar-cover-tiktok.jpg.generation.json`、`deliverables/tiktok/cover/tiktok-cover.jpg.generation.json`
- 链路：AMR 生成背景（带 sidecar，记录 `provider_task_id mit_...` 与 prompt）→ 本地 Chromium `title-band` 模板合成 cover（`provider:"local-compose"`, request.references 指向背景图 sha256 + `title-band.html` sha256，output.postprocess 记录 Chromium/ffmpeg 参数）→ cover 自己的 sidecar。`image-gen.json` 的 `checks` 10 项校验 kind/role/platform/synthetic/output name/sha/bytes/dims/no_secrets/evidence。**SOURCE** `reports/image-gen.json`
- 非合成帧（Pornhub 缩略图）**不写** sidecar，manifest 中 `sidecar:null, synthetic:null, sidecar_note`，metadata `synthetic_media:null`；不要为它伪造 sidecar。**SOURCE** `gen_manifest.py:105-109`、`manifest.json.platforms.pornhub.cover`
- 但 live Pornhub 上传表有 AI 自声明控件（未渲染/未观测），operator 需自行声明。**SOURCE** `evidence/lunar-verify-pornhub-2026-12-17.json:.logged_in_validation.disclosure`
- 本次教训：最终文件一旦替换（pornhub thumb 由合成图改为 final-video 帧），旧报告 `reports/image-gen.json` 未回写导致 stale entry（见 §5 warning 1）。**SOURCE** `reports/verification.json:.warnings[0]`

## 3. SHA256SUMS 生成与校验
- 实现：扫描 `deliverables/**` 全部非隐藏文件 ∪ `manifest.assets[]` 中 `relative_path` 指向的 `assets/` 文件；逐文件流式 sha256（1MiB chunk）；按 `(hash, relpath)` 排序；格式 `f"{hash}  {rel}\n"`（两空格，GNU `sha256sum -c` 兼容）；路径相对于 `out/<slug>/`。**SOURCE** `work/lunar-spellcast/tmp/prod/gen_manifest.py:20-25,337-345`
- 覆盖范围：50 项 = deliverables 24 项（cover 9 = 5 cover 文件 + 4 cover sidecar；metadata 5；video 10 = 5 平台主视频 + 4 `.manifest.json` + 1 x 720p fallback）+ assets 26 项（style.json 1、chapters.json 1、tags-* 5、palette.json 1、sfx 12 = 11 wav + sfx.json、vfx 2、images 4 = 2 背景图 + 2 背景 sidecar）。**MEASURED** Python 分类统计 `SHA256SUMS`；`wc -l` = 50
- **不包含**：`reports/`（0 行）、`timeline/lunar-timeline.json`（0 行，其 sha256 记在 `manifest.json.timeline.sha256`）、`manifest.json` 自身、`SHA256SUMS` 自身、`publish/`、`assets/palette/frames/`、`assets/vfx/test/`、`assets/vfx/generate_assets.py`。**MEASURED** `grep -c` 输出 0/0；**SOURCE** `gen_manifest.py:337-345`
- 校验：`sha256sum -c out/lunar-spellcast/SHA256SUMS` → exit 0，50/50 OK；`reports/verification.json` 也记录 50/50。**MEASURED**（本轮重跑，2.06s）
- 生成顺序：先做完全部 deliverables/reports/sidecars → 再跑 `gen_manifest.py` 写 `manifest.json` + `SHA256SUMS`（脚本末返回 `all_ok ? 0 : 1`，并打印 `{ok,problems,summary,sha256sums_entries}`）。**SOURCE** `gen_manifest.py:346-349`

## 4. 验证门（verification gates）清单
本地包门禁（`reports/production.json.checks` + `reports/verification.json`）：
1. **probe/verify**：每个平台 `media probe` + `media verify --platform <p>` exit 0, `ok:true`, 0 failed；x 720p fallback 同样过 verify。**SOURCE** `reports/verification.json.checks[videos_probe_verify]`
2. **edit manifest checks**：每个 `media edit` 输出 `.manifest.json` 的 14 个 checks 全 true（dimensions, planned codecs, duration, audio_stream, audio_sample_rate, audio_channels, video_stream, container, video_codec, pix_fmt, audio_codec, max_bytes, max_duration）。**SOURCE** edit manifest、`manifest.json.platforms.*.video.edit_manifest_checks_ok`
3. **metadata checks**：title/description/tags 长度按 `platforms/<p>.json` 限额；chapters 7 条、首条 00:00、严格递增且 < duration；`synthetic_media` 的 field/value/surface 与 profile 一致，且 assets 列出合成 cover 的 sha256。**SOURCE** `metadata_validation`
4. **cover target + sidecar**：尺寸/格式/字节限额符合 `generation.targets.cover`；sidecar `synthetic:true` 且 `output.sha256 ==` 实际文件 sha。**SOURCE** `covers_targets_sidecars`
5. **source integrity / trim**：源文件 sha256、ffprobe 旋转/尺寸/fps/时长记录；用 SSIM 在 trim 边界与内部帧对比源（portrait 0.97/0.80/0.97 等）。**SOURCE** `source_integrity, video_trim_boundary_crop`
6. **cue frames**：每个 timeline 事件（cues 7 + markers 2 + end）从最终 portrait(tiktok) 与 landscape(youtube) 视频抽 t+0.5s 帧；检查 exists、bytes、`mean_luma_yavg`（阈值判 black_frame）、人工 image 查看可读性；20/20 无 missing/black，最小 luma 30.58（暗场）。**SOURCE** `production.json.steps[cue_frames]`
7. **audio/SFX alignment**：11 个 WAV 全 pcm_s16le 48k stereo，时长与 `sfx.json` 一致，峰 ≤ -2 dBFS（bed -30 dBFS），边界静音；总音频与 timeline 事件对齐。**SOURCE** `audio_sfx_alignment`
8. **loudness**：全部 6 个报告一致 finite：I -22.9 LUFS / LRA 22.4 LU / TP -1.8 dBFS（测量不设目标）。**SOURCE** `loudness_and_audio_streams`
9. **hash/manifest cross-check**：`sha256sum -c` 50/50；manifest 的 video/cover/metadata/assets/cue_frames hash+bytes 与实际文件一致；per-video edit manifest sha 一致。**SOURCE** `videos_hashes_manifests`、本轮重跑
10. **upload dry-run only**：15 份报告全 `dry_run:true, executed:false`；`uploads-dry-run.json` `live_uploads_executed:0, executed_flag_used:false`；grep 确认没有命令携带 `--execute/--yes`（仅 guidance 文本）；0 live uploads/publications。**SOURCE** `uploads_dry_run_only`
11. **timeline determinism**：从原始脚本重跑 `media timeline` 与存储文件 byte-identical（cmp）且 JSON-equal，sha256 与 manifest 一致。**SOURCE** `timeline_cli_rerun_identical`
12. **full test suite**：合并后 worktree `pytest` 593 passed / 2 skipped / 323 subtests / 22.00s exit 0（含 test_timeline.py 37、test_edit.py 21）。**SOURCE** `full_test_suite`
13. **CLI syntax/help**：`node --check scripts/lunar_palette.mjs`、`media timeline --help`、`media edit --help` exit 0。**SOURCE** `cli_syntax_and_help`
14. **independent cross-check**：每个子报告（image-gen/sfx/vfx/parsing/palette/recursive-si/production）都有交叉核对 entry，且发现 3 条 warning。**SOURCE** `verification.json.checks[image_gen_report_crosscheck..production_report_crosscheck]`

发布波次门禁（live publish，非本地包）：
- 5 个 publish lane + 5 个 verify lane，每平台一个独立 WebBridge session/tab（`lunar-publish-<p>` / `lunar-verify-<p>`），`group_title` 隔离，tab 保持打开；publish 证据必须含 tiers `{transferred, processed, public}` 三阶段 + 匿名 curl 校验（无 cookies）。**SOURCE** `evidence/lunar-publish-*.json`、`evidence/lunar-verify-*.json`
- 公开可达验证方法：匿名 curl oEmbed/公开页/RSS/thumbnail/短链/API JSON；bot 保护造成的 401/403 明确记为不是可见性信号（Vimeo player 401、TikTok playAddr 403、X 裸 status URL 只给 JS shell 需 `?s=20`）。**SOURCE** `evidence/lunar-publish-2026-12-17.json:.limitations`
- 披露回读：每个平台在 UI 里设置 AI 披露控件，reload 后读回 `aria-checked/checked` 并记录 DOM/日志/截图，再匿名校验公开 HTML 的嵌入字段（YouTube `AI` badge + howThisWasMade；Vimeo `Includes AI` badge + `metadata.ai_content{audio:true,visual:true}`；TikTok `ShowAIGC=true, aigcLabelType="1"`；X `content_disclosure.ai_generated_disclosure.has_ai_generated_media=true` + `digitalsourcetype=trainedAlgorithmicMedia` + `Made with AI` chip）。**SOURCE** 各 publish/verify 文件
- Pornhub 门禁：age/legal 自声明 modal（`#modalWrapMTubes.ageDisclaimer.isVisibleMTubes`，不点击）+ `.disabledUploads`（"only available to members of our Model Program and Content Partner Program"，0 个 `input[type=file]`）+ 匿名 `/upload` 301 → `/login`；记为 `operator_required`，不绕过。**SOURCE** `evidence/lunar-verify-pornhub-2026-12-17.json:.blockers`、`evidence/lunar-publish-2026-12-17.json:.pornhub`

## 5. 失败/拒绝/摩擦点（含原因与规避）
| # | 现象 | 原因/证据 | 对 dawn 的启示 | 级别 |
|---|---|---|---|---|
| 1 | `media generate image` tiktok `.png` → exit 2，无付费调用 | `platforms/tiktok.json` cover formats 仅 `["jpg"]`，本地校验在 provider 请求前拒绝 | 输出扩展名先对 profile 校验；失败未产生文件 | **SOURCE** `evidence/lunar-spellcast-2026-12-17.json` image_generation tests[0]；`reports/image-gen.json.limitations[1]` |
| 2 | 父会话 `opdomp_image` 付费尝试 HTTP 404 `image_task_not_found`；`opdomp_audio` SFX HTTP 402 `insufficient_balance` | parent-reported，未在本 slice 复现；随后改用 `media generate image`（2 次）与本地 Python+numpy 合成 11 个 WAV | 不要依赖 opdomp_audio 付费平衡；先 dryRun/查余额；保留本地合成 fallback 与失败记录 | **SOURCE** `evidence/lunar-spellcast-2026-12-17.json.limitations[3]`、`not_claimed[3]` |
| 3 | 上传 API：youtube exit 3 unavailable（`YOUTUBE_ACCESS_TOKEN is not set`）；tiktok/x/pornhub API exit 3 `not implemented by this tool`；仅 vimeo API dry_run exit 0 | CLI 能力限制 | 生产阶段一律只做 dry-run + wrapper；live 发布走 WebBridge UI 波次 | **MEASURED/SOURCE** `reports/<p>/upload-api-dryrun.json` |
| 4 | X 1080x1920 主视频 716,025,555 B 超过常见 512MB 默认上限 | 实际发布用 720x1280 fallback（315,201,712 B）成功；`platforms/x.json` 未设 max_bytes/max_duration，verify 不做维度检查 | 对长片/大文件提前生成降码率 fallback 并同验；X 的 verify 不能代替 ffprobe 维度检查 | **SOURCE** `evidence/lunar-publish-2026-12-17.json.platforms.x`、`reports/production.json.limitations` |
| 5 | X web composer v2 无独立 cover 上传控件，自动取视频首帧作 poster | 上传了 x-cover.jpg 但未使用；发布证据注明 `cover.uploaded=false` | 不要假设所有平台都能设封面；metadata 仍要产出，发布证据如实写 | **SOURCE** `evidence/lunar-publish-x-2026-12-17.json.limitations` |
| 6 | Pornhub 完全无法上传 | 年龄/法律 modal 未接受 + 账号 COVIDadoVIP `.disabledUploads`（Model Program/CPP 会员限定），0 文件输入 | 将 Pornhub 作为 `operator_required` 交付就绪包，不尝试绕过 | **SOURCE** `evidence/lunar-verify-pornhub-2026-12-17.json` |
| 7 | TikTok 发布后先 `Content under review`/`Only me`，约 2.5 分钟后转 `Everyone`；审核中隐私下拉改 Everyone 会回退；发布后 Studio 列表无 Edit 入口 | review 期间平台强制 Only me；无编辑入口导致披露只能从公开页 `ShowAIGC/aigcLabelType` 验证 | 发布后等待 review 清除再设公开/验证；验证脚本需轮询而非立即断言 | **SOURCE** `evidence/lunar-publish-tiktok-2026-12-17.json.limitations[2]` |
| 8 | YouTube 当前 Studio UI 的 AI use 控件不在 “Attributes” tab，而在 Details → Show more → `#altered-content`；公开页自动生成 9 章（来自 description 里的 Cues/Markers 时间戳行）而非 7 章 | UI 变化；description 文本含额外时间戳 | 发布用 DOM 名（`VIDEO_HAS_ALTERED_CONTENT_YES`）而非 tab 名；若只想要 7 章，description 里不要放额外 `MM:SS` 行 | **SOURCE** `evidence/lunar-publish-youtube-2026-12-17.json.limitations`、`evidence/lunar-verify-youtube-2026-12-17.json.logged_in_validation.chapters` |
| 9 | 后台 tab 视频不加载（player readyState 0） | Chrome 隐藏 tab 不解码；用 WebBridge CDP `Emulation.setFocusEmulationEnabled(true)` 解决（不抢用户焦点） | 发布/验证脚本对隐藏 tab 启用 focus emulation | **SOURCE** `evidence/lunar-publish-x-2026-12-17.json.limitations[1]`、`lunar-verify-youtube` |
| 10 | 部分匿名播放/配置受限：`player.vimeo.com` 401、TikTok `playAddr` 403、X 裸 URL JS shell（`?s=20` 才返回嵌入 JSON） | bot/CDN 保护 | 匿名验证以公开 HTML/oEmbed/嵌入 JSON/封面可达为准，不要求匿名拉流；X 用 `?s=20` | **SOURCE** `evidence/lunar-publish-2026-12-17.json.limitations` |
| 11 | Vimeo 内容分级未设置（平台警告部分观众不可见）；自动字幕 `failed`；快速输入 tags 触发重叠 PUT 导致 1 个 tag 需重加 | UI/平台行为 | 发布清单里把 content rating 列为待办；tag 逐条确认服务端 total | **SOURCE** `evidence/lunar-publish-vimeo-2026-12-17.json.limitations` |
| 12 | `reports/image-gen.json` 的 pornhub cover 为旧值（41,469 B / c084c5a9...），最终文件被替换为 final-video 帧（39,758 B / ba4c5e4f...）；仅 report stale，manifest/SHA 一致 | 生成后直接替换文件未回写 image-gen 报告 | 任何替换步骤后重生成/回写相关报告，再跑 `gen_manifest.py`；保留 warnings 记录 | **SOURCE** `reports/verification.json.warnings[0]` |
| 13 | caption key `1510` 起始于相对 347.0s == trim 时长，被 edit 引擎跳过（10 个 caption 只有 9 个生效） | 严格 `< duration` 规则；用 345.4–347.0 的 sigil overlay + `mark-1510-end` SFX 实现结尾 | 结尾哨兵用 overlay/SFX + 提前一点的非零时长 caption，或设置 key 在 345.x | **SOURCE** `reports/verification.json.warnings[1]`、`limitations[0]` |
| 14 | youtube/vimeo/pornhub 三个 landscape 输出 byte-identical（同 crop/fit/filter/encoder plan） | profile 共享相同 plan | 允许复用渲染结果但每个平台仍各自 `media edit` + `verify`；x 主视频直接 `cp` 并借 tiktok edit manifest | **SOURCE** `reports/verification.json.warnings[2]`、`production.json.limitations[3]` |
| 15 | 相邻项目 OST 波次 YouTube 曾遇到 `Daily upload limit reached`（0/21）；**不是 lunar run 的失败** | `docs/VERIFICATION.md:430` 前一段（OST） | dawn 发布前要留 YouTube 日限额/多账号预案，勿假设无限 | **SOURCE** `docs/VERIFICATION.md` OST 段（非 lunar） |
| 16 | 无人类听觉/审美评审；loudness 固定 -22.9 LUFS 无平台目标断言；字幕无 OCR | 明确记录为 limitations | dawn 若要求“max-quality”，应加人工/模型审片与响度规格门（如 -14 LUFS） | **SOURCE** `evidence/lunar-spellcast-2026-12-17.json.limitations` |

## 6. 耗时（实测时间戳 + wall_seconds）
- 渲染（MEASURED，`reports/production.json.steps`）：
  - tiktok portrait master（trim+captions+flashes+overlays+SFX+poster）: **57 s**
  - x 720x1280 ffmpeg fallback: **24 s**
  - youtube / vimeo / pornhub landscape edit: **47 / 48 / 47 s**
  - x video copy / pornhub thumb ffmpeg: 未单独计时（<1 s 量级）
  - metadata ×5、probe/verify/loudness ×6、dry-run ×15、cue_frames、manifest：每条约 1–2 s，未逐条计时（`wall_seconds:null`）；`timing_note` 明确说明。
- 文件 mtime 时间线（**MEASURED**）：素材/图片 ~00:00–00:02（本地 UTC-3，即 03:00–03:02Z），timeline 00:10（03:10Z），chapters/tags/vfx 00:18，deliverables 00:18–00:21，uploads-dry-run+production 00:25:54，manifest 00:25:59，SHA256SUMS 00:26:00（`gen_manifest.py` 约 1.4 s 含 2.7GB 哈希? 实际 mtime 差 00:25:59.27→00:26:00.38 ≈ 1.1 s，之前可能已算过；dawn 2.7GB 哈希按本轮实测 `sha256sum -c` 50 文件 2.06 s 估）；verification.json 00:33:02；publish wave 03:38:50Z–03:48:10Z（**约 9 分 20 秒**，5 平台并行）；verify wave 03:48:20Z–03:52:35Z（**约 4 分 15 秒**）。**SOURCE** 各 `generated_at`/`started_at`/`finished_at`、`find -printf mtime`。
- 总本地生产窗口 ~26 分钟 + 独立验证 ~数分钟 + 发布/验证 ~14 分钟（并行 lead 波次）。**INFERENCE**（按 mtime/generated_at）

## 7. 对 `out/dawn-of-the-planet-of-the-agents/` 的精确建议

### 7.1 推荐目录
```
out/dawn-of-the-planet-of-the-agents/
├── manifest.json                      # kind="dawn-production-manifest" v1（其余 schema 同 lunar 2.1）
├── SHA256SUMS                         # 同 §3 生成规则（deliverables/** + manifest.assets**）
├── timeline/dawn-timeline.json        # media timeline 输出
├── assets/
│   ├── style.json                     # media-style v1（字幕/闪白/overlay）
│   ├── chapters.json, tags-<p>.json
│   ├── sfx/{sfx.json, *.wav}          # 或 dawn-audio.json + stems（若含 speech/music，保留对应 manifest+sidecar）
│   ├── vfx/…                          # 3D/世界渲染帧/overlay png + 验证脚本与 verification.json
│   ├── images/… (+ .generation.json)  # 付费生成底图 + sidecar（含 provider_task_id）
│   ├── spatial/…                       # 新增：opdomp_3d / world 资产 + 各自 .generation.json sidecar
│   └── palette/{palette.json,frames/} # 若做色彩分析
├── deliverables/<platform>/{video,cover,metadata}/...   # 5 平台；如 8K/大文件预先生成 fallback
├── reports/
│   ├── production.json (dawn-production-report v1, 含 steps[].wall_seconds)
│   ├── verification.json (dawn-verification-report v1, checks+warnings+failures+counts+overall_ok)
│   ├── uploads-dry-run.json (dawn-uploads-dry-run v1, 15 条或按新平台清单)
│   ├── image-gen.json, audio.json, spatial.json, vfx.json, parsing.json, palette.json, ...
│   ├── frames/{tiktok,youtube}_<raw>.png
│   └── <platform>/{ffprobe,verify,loudness,upload-*-dryrun}.json [+ -fallback 变体]
├── publish/<platform>/{logs,shots,verify-logs,verify-shots}/   # live wave 原始证据（gitignored）
└── work/... 不放在 out 下；脚本放 work/dawn-of-the-planet-of-the-agents/tmp/prod/（gen_manifest.py, run_dryruns.sh, build_reports.py）
```
evidence/ 命名（与 lunar 同构，日期换成运行日）：
`evidence/dawn-of-the-planet-of-the-agents-<date>.json`（总记录，schema `trndsttr-media/evidence/v1`）、`evidence/dawn-publish-<date>.json`、`evidence/dawn-publish-<platform>-<date>.json`、`evidence/dawn-verify-<platform>-<date>.json`。**SOURCE** lunar 命名惯例 + `.gitignore` 媒体规则。

### 7.2 `manifest.json` 必要增补（相对 lunar）
- `kind: "dawn-production-manifest"`，`root/paths_relative_to: "out/dawn-of-the-planet-of-the-agents"`。
- `source_clip` 若为多源/生成素材：改为 `sources[]`（保留 `source_clip` 兼容或明确列出原始视频 + AMR 资产）。
- `assets[]` 增补 `role` 类别：`image_bg_*`, `spatial_3d_*`, `world_*`, `audio_speech_*`, `audio_music_*`, `audio_sfx_*`，每个 asset 增加 `sha256,bytes,sidecar(relative_path|null),provider,model,provider_task_id`（或引用 sidecar 路径）。
- 新增顶层 `generation:{paid_calls:[{kind,model,provider_task_id,output,sha256,started_at,finished_at}], tool_installs:[]}`，把所有 AMR/opdomp 付费调用与 dryRun 记录入账（lunar 只有 `reports/image-gen.json` 局部记录）。
- `platforms.<p>.video` 保留 lunar `video_entry` 全字段；如为长片/8K 增加 `fallback` 与 `max_bytes_note`（X 教训）。
- `platforms.<p>.cover` 保留 sidecar 字段；若 dawn 封面为纯 3D/world 帧（非合成），沿用 pornhub 的 `sidecar:null, synthetic:null, sidecar_note` 处理，metadata `synthetic_media` 按平台 profile 判定。
- `reports` 增补 `image_gen, audio, spatial, vfx, verification` 路径（仍可不入 SHA256SUMS，与 lunar 一致，但建议至少把 `reports/verification.json` sha 写入 manifest 顶层 `evidence.verification_sha256` 以自洽）。
- `summary` 增加 `spatial_assets`, `audio_assets`, `paid_calls_count`；保持 `all_checks_ok` + `problems[]`，失败时脚本 exit 1。
- 所有路径必须相对 out 根（`gen_manifest.py` 已有 `rel()` 保护）；禁止绝对路径/密钥入报告（image-gen 有 `no_secrets_or_abs_paths` check 可复用）。

### 7.3 报告模板直接复用 vs 需新建
**可直接复用（源码在仓库，零新代码或小改）**
- `media timeline` / `media edit` / `metadata` / `probe` / `verify` / `loudness` / `generate image` / `compose cover` / `upload` dry-run CLI 及其输出 schema（lunar 已验证）。
- `gen_manifest.py`：改 `ROOT`、`PLATFORMS`、slug 文件名、`kind`、cover 文件名/是否 pornhub 特例、assets 清单；`SHA256SUMS` 逻辑原样复用。
- `run_dryruns.sh`：改路径/slug；保持无 `--execute/--yes`。
- `reports/verification.json` 的 21-check 结构、warnings/failures/counts/overall_ok 范式；`reports/uploads-dry-run.json` wrapper 范式；`reports/production.json` 的 steps/timing/limitations/evidence_legend 范式。
- `evidence` 命名与总记录 schema `trndsttr-media/evidence/v1`；publish/verify per-platform 证据 schema（tiers transferred/processed/public + anonymous_verification + disclosure + limitations + not_claimed）。
- WebBridge 发布/验证脚本要点：每平台独立 session+tab+group_title；`--ack-disclosure`；reload 读回；匿名 curl oEmbed/HTML/封面；后台 tab 开 `Emulation.setFocusEmulationEnabled`；Pornhub 遇 gate 只记录不绕过。
- cover sidecar 契约与校验（kind/role/platform/synthetic/output sha/bytes/dims/references/postprocess/provider_task_id）。
- 帧级验证（cue frames + mean_luma black 检测 + SSIM trim 边界）。

**必须新建**
- dawn 专属 `timeline` 原始脚本与 `style.json`（caption/overlay 时间、字体、配色；注意结尾 key 必须在 `< duration`）、`sfx.json`/音频轨道与 stem 制作（若用 opdomp_audio 则需新增 audio sidecar/report，lunar 没有 AMR audio sidecar 样本）。
- 3D/world 资产管线与报告：`reports/spatial.json`（或 `3d.json`/`world.json`）需定义新 schema（asset sidecar、渲染帧、相机/机位、预览）、`assets/spatial/` 目录、manifest 关联 checks；lunar 没有 3D/world 先例。**INFERENCE**
- 新片名/标题/描述/tags（5 平台）与封面模板 `title-band.html` 变体；两张以上底图需重新做付费生成预算表与 `generation` 计费记录。**INFERENCE**
- 8K/长片/高码率章节的 fallback 策略与验证（X 512MB 教训推广到所有平台；`platforms/*.json` 的 max_bytes 若为 null 需在校验脚本中补 ffprobe 维度/体积门）。**INFERENCE**
- 新 `work/dawn-of-the-planet-of-the-agents/tmp/prod/{gen_manifest.py,run_dryruns.sh,build_reports.py}`（从 lunar 复制改写；注意 `gen_manifest.py` 硬编码了 `lunar-spellcast` 文件名与 `PLATFORMS` 列表，不能原样直接跑）。
- 若 dawn 发布要 live：沿用 WebBridge 波次但需先检查各平台当前 UI/限额（YouTube 日上传限额、TikTok 审核延迟、X 512MB、Pornhub gate）。**INFERENCE**

## 8. 剩余未知 / 本 lane 未验证
- 未重新执行 `media timeline/edit/metadata/probe/verify/loudness`（只读约束；其行为依据 `reports/verification.json` 的独立验证记录与现存产物）。**UNKNOWN**
- 未验证 dawn 源素材规格（分辨率/时长/旋转）、3D/world 生成耗时与体积（本 lane 未看其它 lane 报告）。**UNKNOWN**
- `gen_manifest.py` 中有一行无意义自检 `if pe["video"]["bytes"] != pe["video"]["bytes"]`（恒 false，疑似笔误，应为与实际文件 stat 比较）；照抄时建议修正为 `path.stat().st_size` 比较。**SOURCE** `work/lunar-spellcast/tmp/prod/gen_manifest.py:282`
- `gen_manifest.py` 硬编码了 `lunar-spellcast` 文件名、`out/lunar-spellcast` 根路径和 5 平台列表（`gen_manifest.py:13,155` 及各 `f"lunar-spellcast-{p}.mp4"`），dawn 需复制改写而非直接执行。**SOURCE** `work/lunar-spellcast/tmp/prod/gen_manifest.py:13,155,174,192`
- live publish 波次是否会被平台后续下架/审核（lunar 证据只到 03:52Z 验证时刻，声明不保证长期）。**SOURCE** `evidence/lunar-publish-2026-12-17.json.not_claimed`
- 未运行 `opdomp_*` 工具（本 lane 无需调用；其它 lane 的 probe 报告已有可用性结论）。
