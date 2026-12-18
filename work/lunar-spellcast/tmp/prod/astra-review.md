# Independent L7 production audit — `out/lunar-spellcast`

**Auditor:** `Lead7Production.ProdAudit` (independent read-only check)
**Date:** 2026-12-17
**Scope:** `/home/vgpnk/Projects/ytchan/out/lunar-spellcast` (repo `/home/vgpnk/Projects/ytchan`)
**Tools observed:** `ffprobe`/`ffmpeg` n9.0.2, `jq`, Python 3.15.0, Pillow 13.0.0, `sha256sum`, `stat`, `git`.
**Changes made:** Only this note. No packages installed/updated, no uploads executed, no video encodes run. One single-frame extraction was made in a temporary `/tmp/astra-review-*` directory and deleted (verified absent afterward).

## Verdict

All requested quantitative content checks pass: manifest structure/paths, 50/50 `SHA256SUMS`, all six video probes, all verify/edit checks, metadata limits/disclosures, all 15 upload dry-runs, 20 non-black cue frames, production checks, cover preservation, Pornhub thumbnail provenance, and clean git worktrees.

Three reporting clarifications/discrepancies to be aware of:

1. **Only 4 edit manifests exist, not 5:** `deliverables/{youtube,vimeo,tiktok,pornhub}/video/*.mp4.manifest.json` (14/14 checks OK each). There is **no** `deliverables/x/video/*.manifest.json`. `manifest.json` explicitly records `platforms.x.video.manifest: null` and `borrowed_edit_manifest: deliverables/tiktok/video/lunar-spellcast-tiktok.mp4.manifest.json` with `borrowed_edit_manifest_checks_ok: true` (X main video is a byte-identical copy of the TikTok master). The assignment wording says "all 5 edit manifests (youtube/vimeo/tiktok/pornhub)" listing only 4 names; all 4 existing direct edit manifests are OK, and the X borrow reference is OK, but a dedicated X edit manifest is absent.
2. **`production.json` wall times are incomplete per-step:** `checks` are 10/10 `true` and `limitations` has 9 entries, but among 21 steps only 5 have numeric `wall_seconds` (57+24+47+48+47 = 223 s); 2 have explicit `null` (`x_video_copy`, `pornhub_thumbnail_from_final_video`); 14 omit `wall_seconds`. Commands/exit codes are present in direct or nested form for 20/21 steps; `upload_dry_runs` references the summary report plus its 15 exit codes.
3. **`--execute`/`--yes` literal strings occur in dry-run explanatory messages:** They appear only in message prose such as `"nothing sent; rerun with --execute --yes to attach the file"`. Argument-token scans of all 15 report commands/args/planned requests found zero `--execute`/`--yes` flags; all dry-run flags are false/true as required.

---

## 1. Manifest parse, relative paths, platform structure

Commands run from `/home/vgpnk/Projects/ytchan/out/lunar-spellcast`:

```bash
jq empty manifest.json                                  # exit 0
python3 <recursive manifest path/string scan>           # exit 0
```

Measured:

- `manifest.json` parses as JSON (exit 0); `kind=lunar-production-manifest`, `schema_version=1`.
- `root = "out/lunar-spellcast"`, `paths_relative_to = "out/lunar-spellcast"` (relative).
- Recursive scan of all manifest strings: **0** strings starting with `/`, containing `/home/`, `/tmp/`, `file://`, a Windows drive path, or a backslash.
- 144 path-like fields checked: all relative, no `..` components, all files/dirs exist; every object with `relative_path` plus `bytes` matches actual `stat` size (`problems=[]`).
- Platforms: `youtube`, `vimeo`, `tiktok`, `x`, `pornhub`.
  - `youtube`, `vimeo`, `tiktok`, `pornhub` each contain `video`, `cover`, `metadata`, `reports`, `uploads`.
  - `x` contains all five plus `fallback` (`deliverables/x/video/lunar-spellcast-x-720x1280.mp4`).
- `summary.all_checks_ok = true`, `summary.problems = []`, `videos=6`, `videos_verified=6`, `covers=5`, `metadata=5`.
- All 54 JSON files under `deliverables/` and `reports/` parse cleanly (`jq empty` loop: 54 checked, 0 failures).

## 2. Independent sha256 + byte-size checks

Method: for every required deliverable, recomputed with `sha256sum <path>` and `stat -c '%s' <path>`, compared to `manifest.json` via `jq`, and checked each line against `SHA256SUMS`; also checked each cover sidecar's `output.sha256` against the actual cover hash. Loop exit 0.

### Required videos, metadata, covers, thumbnail

All rows below have `SHA_MATCH=YES`, `BYTES_MATCH=YES`, and their `SHA256SUMS` line equals the recomputed hash (`MATCH`).

| Kind | Platform | Relative path | Actual bytes | Actual sha256 | Sidecar output.sha match |
|---|---|---|---:|---|---|
| video | youtube | `deliverables/youtube/video/lunar-spellcast-youtube.mp4` | 323024579 | `bfae46c135c9e0b8b31a88b79f93d129082d9f85025e97f0e9e0897b448b68a6` | — |
| video | vimeo | `deliverables/vimeo/video/lunar-spellcast-vimeo.mp4` | 323024579 | `bfae46c135c9e0b8b31a88b79f93d129082d9f85025e97f0e9e0897b448b68a6` | — |
| video | tiktok | `deliverables/tiktok/video/lunar-spellcast-tiktok.mp4` | 716025555 | `ccca42f238abb6269eb69aa278e19c8b9e9adc4fb889b36959edb38399ead02d` | — |
| video | pornhub | `deliverables/pornhub/video/lunar-spellcast-pornhub.mp4` | 323024579 | `bfae46c135c9e0b8b31a88b79f93d129082d9f85025e97f0e9e0897b448b68a6` | — |
| video | x (main) | `deliverables/x/video/lunar-spellcast-x.mp4` | 716025555 | `ccca42f238abb6269eb69aa278e19c8b9e9adc4fb889b36959edb38399ead02d` | — |
| video | x (fallback) | `deliverables/x/video/lunar-spellcast-x-720x1280.mp4` | 315201712 | `9e28f81887d8e4339a10ed4ac4e20f22e4ff3b86bf38baedda036c25d863ccd4` | — |
| metadata | youtube | `deliverables/youtube/metadata/youtube.metadata.json` | 3838 | `9becd36ca6f4537c39ca203d77f4dc58ddf46cf23c6196427b76fbece4645818` | — |
| metadata | vimeo | `deliverables/vimeo/metadata/vimeo.metadata.json` | 3885 | `761ea0c7227196698a070312302cce95520a2151c5ef52df99535a949beea3ca` | — |
| metadata | tiktok | `deliverables/tiktok/metadata/tiktok.metadata.json` | 3696 | `9e1202a7a1b72dc0d0318987ab0a946369a065108d29e7c296431d476dca12c5` | — |
| metadata | x | `deliverables/x/metadata/x.metadata.json` | 3592 | `148d6b88e52504e98d09a370467afd3b34235edea641a734fbff01a78c95deaa` | — |
| metadata | pornhub | `deliverables/pornhub/metadata/pornhub.metadata.json` | 3170 | `da8bc4fddf073f9d6bbd0666ae54930492fe9338580a3e84c7ca59e1ac721c8b` | — |
| cover | youtube | `deliverables/youtube/cover/youtube-cover.jpg` | 384007 | `36b03b376eccd44a28ff17b5511461ee55607b4dbd4ec8121dbcdba562c5d3b1` | YES |
| cover | vimeo | `deliverables/vimeo/cover/vimeo-cover.jpg` | 153556 | `42bd26f5020ed37873325fa4d215ee0c5517d302bb74896dcc16f2d7ab5a0ea4` | YES |
| cover | tiktok | `deliverables/tiktok/cover/tiktok-cover.jpg` | 147046 | `ab944c7f3036cc0aa4d3816b7cb6ec146cfcfaae63793298e06a912080e4f342` | YES |
| cover | x | `deliverables/x/cover/x-cover.jpg` | 147046 | `ab944c7f3036cc0aa4d3816b7cb6ec146cfcfaae63793298e06a912080e4f342` | YES |
| cover/thumb | pornhub | `deliverables/pornhub/cover/pornhub-thumb-640x360.jpg` | 39758 | `ba4c5e4f4030dde5986888d64e1e2620afd67e185532d367a68758ed8323352d` | N/A (no sidecar) |

### Cover generation sidecars

| Platform | Sidecar file | Sidecar bytes | Sidecar actual sha256 | In `SHA256SUMS` | `output.sha256` == actual cover | `output.bytes` / dims == actual |
|---|---|---:|---|---|---|---|
| youtube | `deliverables/youtube/cover/youtube-cover.jpg.generation.json` | 1469 | `7071020bd098689daf420b72bd9e859835a01801c86138fd25c01b758c3efe08` | MATCH | YES | 384007 / 3840x2160 YES |
| vimeo | `deliverables/vimeo/cover/vimeo-cover.jpg.generation.json` | 1465 | `e650833e29ff7a5ae9cc6b792cc720c5b234c3eeb224cb0fa384c19343cca674` | MATCH | YES | 153556 / 1920x1080 YES |
| tiktok | `deliverables/tiktok/cover/tiktok-cover.jpg.generation.json` | 1466 | `bea91d3cea63191155257c91d9b0af276b07a46e935b7cf81386522670294924` | MATCH | YES | 147046 / 1080x1920 YES |
| x | `deliverables/x/cover/x-cover.jpg.generation.json` | 1456 | `91edbccc7b91539509ee709819af82d4e66d6e96e8cc9ea22f49ec7677d526e2` | MATCH | YES | 147046 / 1080x1920 YES |

### `SHA256SUMS`

```bash
cd /home/vgpnk/Projects/ytchan/out/lunar-spellcast && sha256sum -c SHA256SUMS
```

- Exit code **0**; **50/50** lines reported `OK`; `total=50 ok=50`; required video/metadata/cover/sidecar/thumbnail paths all matched their recomputed hashes.

## 3. Independent ffprobe + verify/edit reports

### Independent ffprobe (all 6 videos)

Command pattern:

```bash
ffprobe -v error -show_entries format=duration:stream=index,codec_type,codec_name,profile,width,height,pix_fmt,sample_rate,channels,avg_frame_rate,duration -of json <video>
```

All 6 calls exited **0**.

| Deliverable | Dimensions | Video | Audio | Format duration | Video stream duration | Audio stream duration |
|---|---|---|---|---|---|---:|---:|
| youtube | 1920x1080 | h264 High yuv420p | aac LC 48000 Hz 2 ch | 347.000000 s | 347.000000 s | 346.983646 s |
| vimeo | 1920x1080 | h264 High yuv420p | aac LC 48000 Hz 2 ch | 347.000000 s | 347.000000 s | 346.983646 s |
| tiktok | 1080x1920 | h264 High yuv420p | aac LC 48000 Hz 2 ch | 347.000000 s | 347.000000 s | 346.983646 s |
| pornhub | 1920x1080 | h264 High yuv420p | aac LC 48000 Hz 2 ch | 347.000000 s | 347.000000 s | 346.983646 s |
| x (main) | 1080x1920 | h264 High yuv420p | aac LC 48000 Hz 2 ch | 347.000000 s | 347.000000 s | 346.983646 s |
| x (fallback) | 720x1280 | h264 High yuv420p | aac LC 48000 Hz 2 ch | 347.000000 s | 347.000000 s | 346.983646 s |

All required dimensions/codecs/pixel format/audio rate/channels/duration match; format duration is exactly `347.000000` (within `±0.1`), average frame rate `10400/347`.

### Verify reports

All `verify.json` reports have `ok: true`, 7 checks, and **0 checks with `ok != true`**:

- `reports/youtube/verify.json`: ok=true, 7 checks, 0 failed, 0 skipped.
- `reports/vimeo/verify.json`: ok=true, 7 checks, 0 failed, 0 skipped.
- `reports/tiktok/verify.json`: ok=true, 7 checks, 0 failed, 1 skipped (`audio_codec`, undocumented).
- `reports/x/verify.json`: ok=true, 7 checks, 0 failed, 2 skipped (`max_bytes`, `max_duration`).
- `reports/pornhub/verify.json`: ok=true, 7 checks, 0 failed, 3 skipped (`video_codec`, `audio_codec`, `max_duration`).
- Extra fallback report `reports/x/verify-720x1280.json`: ok=true, 7 checks, 0 failed, 2 skipped (`max_bytes`, `max_duration`).

### Edit manifests

Four direct edit manifests exist under `deliverables/{youtube,vimeo,tiktok,pornhub}/video/*.mp4.manifest.json`; each has `kind=media-edit`, 14 checks, 0 failed, and `output.sha256` equals the actual video sha256 above:

- youtube: 14 checks, 0 failed, 0 skipped.
- vimeo: 14 checks, 0 failed, 0 skipped.
- tiktok: 14 checks, 0 failed, 1 skipped (`audio_codec`).
- pornhub: 14 checks, 0 failed, 3 skipped (`video_codec`, `audio_codec`, `max_duration`).
- **X has no direct edit manifest**; see Verdict discrepancy #1. `manifest.json` sets `platforms.x.video.manifest=null`, `borrowed_edit_manifest=deliverables/tiktok/video/lunar-spellcast-tiktok.mp4.manifest.json`, `borrowed_edit_manifest_checks_ok=true`.

## 4. Metadata JSON checks

Command: Python direct reads of `deliverables/<p>/metadata/<p>.metadata.json` and `platforms/<p>.json`; all 5 JSONs parse and all internal `.checks` entries have `ok: true` (0 failures).

| Platform | Title chars / limit | OK | Chapters | Tags joined chars / rule | Synthetic media declaration | Matches `platforms/<p>.json` `generation.disclosure`? |
|---|---|---:|---:|---|---|---|
| youtube | 48 / 100 | YES | 7 | 272 / ≤500 YES | `declared=true`, field=`status.containsSyntheticMedia`, value=`true`, surface=`api` | YES (field/value/surface match) |
| vimeo | 70 / 128 | YES | 7 | 109 (no limit defined) | `declared=true`, field=`Includes AI-generated content that appears real`, value=`true`, surface=`web` | YES (field/value/surface match) |
| tiktok | 113 / 2200 | YES | 7 | 76 (no limit defined) | `declared=true`, field=`post_info.is_aigc`, value=`true`, surface=`api` | YES (field/value/surface match) |
| x | 143 / 280 | YES | 7 | 33 (no limit defined) | `declared=true`, field=`made_with_ai`, value=`true`, surface=`api` | YES (field/value/surface match) |
| pornhub | 41 / 65 | YES | 7 | 169 (no limit defined) | `null` | Required `null` present (profile documents a web self-declaration; metadata intentionally null per production limitations) |

All five chapter arrays contain 7 entries with identical times `['00:00','00:54','01:37','01:51','03:33','04:10','05:43']`. YouTube tags joined by `,` = `272` characters (`<=500`). Description lengths: youtube 1474, vimeo 1541, tiktok 1495, x 1452, pornhub 1359; no internal check failures.

## 5. Upload dry-runs

Exactly **15** files match `reports/*/upload-*-dryrun.json`; all 15 parse cleanly. Every report has top-level `dry_run: true`, `executed: false`; no report has an unexpected result code or exit code.

| Platform | Surface | `dry_run` | `executed` | Exit | Result success | Result code |
|---|---|---|---:|---:|---|---|
| youtube | api | true | false | 3 | false | `unavailable` |
| youtube | webbridge-attach | true | false | 0 | true | `dry_run` |
| youtube | agent-browser-attach | true | false | 0 | true | `dry_run` |
| vimeo | api | true | false | 0 | true | `dry_run` |
| vimeo | webbridge-attach | true | false | 0 | true | `dry_run` |
| vimeo | agent-browser-attach | true | false | 0 | true | `dry_run` |
| tiktok | api | true | false | 3 | false | `unavailable` |
| tiktok | webbridge-attach | true | false | 0 | true | `dry_run` |
| tiktok | agent-browser-attach | true | false | 0 | true | `dry_run` |
| x | api | true | false | 3 | false | `unavailable` |
| x | webbridge-attach | true | false | 0 | true | `dry_run` |
| x | agent-browser-attach | true | false | 0 | true | `dry_run` |
| pornhub | api | true | false | 3 | false | `unavailable` |
| pornhub | webbridge-attach | true | false | 0 | true | `dry_run` |
| pornhub | agent-browser-attach | true | false | 0 | true | `dry_run` |

- Exit codes match requirements: API exit 3 (`unavailable`) for youtube/tiktok/x/pornhub; API exit 0 (`dry_run`) for vimeo; all 10 webbridge/agent-browser attach reports exit 0 (`dry_run`).
- Argument/flag scan: 15 reports scanned; **0** `--execute`/`--yes` tokens in commands/args/planned requests. All 5 agent-browser `result.commands` arrays (3 commands each) contain no `--execute`/`--yes`. The literal tokens exist only in explanatory `.result.message` prose (`"rerun with --execute --yes..."`).
- Summary `reports/uploads-dry-run.json`:
  - `entries=15` (15 unique platform/surface entries), all 15 entries have `executed: false` and `live_upload: false`.
  - `executed_flag_used=false`, `live_uploads_executed=0`, `ack_disclosure_passed=true`.
  - `result_code`/`status` values only `dry_run` (11) and `unavailable` (4), `status_other=0`.
  - Summary lists match counts: `api_dry_run_platforms=["vimeo"]`, `api_unavailable_platforms=["youtube","tiktok","x","pornhub"]`, `browser_attach_dry_run_platforms` all 5, `disclosure_operator_required_platforms` y/v/t/x, `disclosure_null_platforms=["pornhub"]`.
  - `entries_with_operator_required_step=14` matches union of `disclosure_operator_required` (12: y/v/t/x × 3 surfaces) and `operator_handoff_required` (10: all 5 browser attach entries): 12 + 2 pornhub browser entries = 14. Every summary entry exit/result/status/declaration flag matched its individual report (**0 mismatch issues**).

## 6. Cue frames (`reports/frames`)

Exactly **20 PNGs**, no missing or extra; names match raws `923,1017,1100,1114,1124,1256,1301,1333,1506,1510` for both `tiktok_*` (1080x1920) and `youtube_*` (1920x1080). All 20 decoded cleanly with Pillow 13.0.0; dimensions exact. Luminance measured as RGB luma `0.2126R + 0.7152G + 0.0722B` (0–255); all max luma `255`. Non-black evidence:

| Raw | TikTok bytes | TikTok mean luma | YouTube bytes | YouTube mean luma |
|---:|---:|---:|---:|---:|
| 923 | 1859205 | 123.208 | 1509393 | 195.038 |
| 1017 | 1915600 | 122.001 | 1311517 | 194.025 |
| 1100 | 1661038 | 113.386 | 1419906 | 198.936 |
| 1114 | 1492688 | 103.578 | 1255692 | 164.622 |
| 1124 | 1483570 | 102.019 | 681519 | 148.745 |
| 1256 | 1470508 | 72.869 | 620366 | 16.972 |
| 1301 | 1713377 | 89.072 | 719225 | 74.928 |
| 1333 | 1701942 | 82.154 | 1053711 | 85.442 |
| 1506 | 1540404 | 79.253 | 1162467 | 92.427 |
| 1510 | 1574505 | 95.483 | 1010083 | 129.564 |

Darkest frame: `youtube_1256.png` (620366 bytes, mean luma 16.972, std 33.092, max 255, 43.25% pixels with luma >8); dark scene but not black. All other frames have mean luma ≥72.869 (tiktok_1256) or ≥74.928 (next-lowest youtube). No missing or black frames. (Production's own ffmpeg `YAVG` for `youtube_1256` is 30.581; different luma computation, same non-black conclusion.)

## 7. `production.json`, cover preservation, Pornhub thumbnail provenance

### `reports/production.json`

Parses cleanly. Measured:

- `checks`: **10/10 `true`**, false list `[]` (`all_platform_verify_ok`, `all_edit_manifests_ok`, `all_metadata_ok`, `all_metadata_chapters_7`, `durations_347_0`, `dimensions_ok`, `all_codecs_h264_yuv420p_aac_48k_stereo`, `cue_frames_no_missing_or_black`, `no_live_uploads`, `no_tracked_repo_edits`).
- `limitations`: **9** entries (dry-runs only; API unavailability; platform operator disclosure steps; identical landscape hashes; X main/fallback rationale; loudness measurement only; cover/sidecar verification and Pornhub thumb replacement; 65-char title limit; no repo changes).
- `steps`: 21 total:
  - 14 steps have direct `command` arrays and `exit_code: 0`.
  - 6 `*_reports` steps have nested `commands` (3 per platform) and `exit_codes` all `0`.
  - 1 `upload_dry_runs` step has no direct command array, records 15 `exit_codes` (four API=3, eleven dry-run=0) and 15 statuses matching individual reports, and points to `reports/uploads-dry-run.json`.
  - `wall_seconds` numeric for 5 steps: tiktok 57, x fallback 24, youtube 47, vimeo 48, pornhub 47 (sum 223 s); `x_video_copy` and `pornhub_thumbnail_from_final_video` have explicit `null`; 14 steps omit `wall_seconds` (see Verdict discrepancy #2).
  - Metadata step command arrays redact title/description as `<title from metadata JSON>` / `<from scratch description file>` placeholders, while input/output/platform/tags/chapters args are recorded.

### Covers untouched

All four covers (youtube/vimeo/tiktok/x) have actual sha256/bytes/dims matching their manifest entries, sidecar `output.*`, and `SHA256SUMS`. Sidecar finish times and cover mtimes are old relative to production completion:

| Cover | Sidecar finished UTC | Cover mtime UTC (local -0300) | Production generated_at |
|---|---|---|---|
| youtube | 2026-12-17T03:01:20Z | 2026-12-17T03:01:20.284562Z (00:01:20) | 2026-12-17T03:22:36Z |
| vimeo | 2026-12-17T03:01:21Z | 2026-12-17T03:01:21.546530Z (00:01:21) | 2026-12-17T03:22:36Z |
| tiktok | 2026-12-17T03:01:22Z | 2026-12-17T03:01:22.343512Z (00:01:22) | 2026-12-17T03:22:36Z |
| x | 2026-12-17T03:01:23Z | 2026-12-17T03:01:23.133728Z (00:01:23) | 2026-12-17T03:22:36Z |

Render mtimes are later (tiktok 03:18:00Z through pornhub 03:21:04Z), confirming covers were not regenerated during production.

### Pornhub thumbnail is from final Pornhub video at t=250s

- `ffprobe` on `deliverables/pornhub/cover/pornhub-thumb-640x360.jpg`: `mjpeg`, `640x360`, `yuvj420p` (exit 0).
- Extracted one frame from `deliverables/pornhub/video/lunar-spellcast-pornhub.mp4` with the recorded command into a temporary scratch dir:

```bash
SCRATCH=$(mktemp -d /tmp/astra-review-XXXXXX)
ffmpeg -hide_banner -nostdin -nostats -v error -y -ss 250 \
  -i out/lunar-spellcast/deliverables/pornhub/video/lunar-spellcast-pornhub.mp4 \
  -frames:v 1 -vf scale=640:360:flags=lanczos -q:v 2 \
  "$SCRATCH/frame-250.jpg"
```

- `ffmpeg` exit **0**; extracted frame is `640x360` mjpeg and **byte-identical** to the deliverable thumbnail:
  - both sha256: `ba4c5e4f4030dde5986888d64e1e2620afd67e185532d367a68758ed8323352d`
  - `cmp -s` exit **0**; Pillow pixel compare: MAE=0, RMSE=0, PSNR=inf, 100.0000% exact pixels, Pearson corr=1.00000000.
  - Control frame at t=100 vs thumb: MAE=126.696, PSNR=5.12, corr=-0.078396 (confirms measurement discriminates correctly).
- Thumbnail mtime 03:21:10Z is 6 s after final Pornhub video mtime 03:21:04Z.
- Scratch dir removed after comparison; verified no `/tmp/astra-review-*` remains.

## 8. Repository / worktree cleanliness

Exact commands and results:

```text
git -C /home/vgpnk/Projects/ytchan rev-parse --show-toplevel
  -> /home/vgpnk/Projects/ytchan (exit 0), branch main, HEAD baec9dee7f1128715d9e033c96c7468741e360f3
git -C /home/vgpnk/Projects/ytchan status --porcelain=v1 --untracked-files=all
  -> no output, exit 0, lines=0
git -C /home/vgpnk/Projects/ytchan diff --quiet            -> exit 0
git -C /home/vgpnk/Projects/ytchan diff --cached --quiet   -> exit 0
git -C /home/vgpnk/Projects/ytchan check-ignore -v out/lunar-spellcast
  -> .gitignore:10:out/  out/lunar-spellcast (exit 0)

git -C /home/vgpnk/Projects/worktrees/lunar-production rev-parse --show-toplevel
  -> /home/vgpnk/Projects/worktrees/lunar-production (exit 0), branch tower/lunar/production, HEAD 482b00fd10376c71141a7bde97401b7f9f7937a4
git -C /home/vgpnk/Projects/worktrees/lunar-production status --porcelain=v1 --untracked-files=all
  -> no output, exit 0, lines=0
git -C /home/vgpnk/Projects/worktrees/lunar-production diff --quiet          -> exit 0
git -C /home/vgpnk/Projects/worktrees/lunar-production diff --cached --quiet -> exit 0
```

`production.json` records `main_checkout.head=baec9dee7f1128715d9e033c96c7468741e360f3` (matches main HEAD) and `worktree.branch=tower/lunar/production` (matches worktree branch). No tracked repo edits; outputs reside under gitignored `out/`. The only artifact written by this audit is this note.
