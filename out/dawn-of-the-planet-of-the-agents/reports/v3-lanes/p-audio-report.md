# p-audio — DAWN v3 audio production report

Date 2026-12-18. Output dir: `/home/vgpnk/Projects/ytchan/work/dawn/v3/audio/` (sources + `.generation.json` sidecars + `LEDGER.jsonl`), stems in `stems/` (19 × 48 kHz stereo pcm_s24le WAV).
Every paid call was preceded by a `dryRun:true` (all passed) and a target+sidecar non-existence check. No installs. No uploads. No repo source edits. Scratch: `/fast/scratch/dawn-v2/tmp/p-audio/` (prompt texts, `stems.sh`, `measure.txt`).

## Result
- **All deliverables were produced.**
- In the first batch, 4 of the 6 music jobs failed provider-side with `failed: server_busy`. Remote status was `failed` with `assetCount 0`. These were mx-trailer-v3-a, ost-01, ost-02 and ost-03.
- Main then authorized **one resubmit each**, run one at a time, with `-r2` names. All 4 resubmits succeeded on the first try.
- The final music masters are therefore `mx-trailer-v3-a-r2`, `ost-01-…-r2`, `ost-02-…-r2` and `ost-03-…-r2`. No file exists under the original names for those four.
- **WAV probe: honored.** `format:"wav_48000"` returned real `pcm_s16le 48000 Hz 2ch` WAV. Because of that, all 4 non-looping SFX (01/07/09/10) were generated with `wav_48000` and a `.wav` extension, after their own dryRun showed `output_format:"wav_48000"`. The loops (05/06) kept the default mp3, since provider docs say WAV is not available for loops.

## Files (ffprobe duration · source integrated loudness / true peak · stem loudness)

| file | model / settings | dur s | src I LUFS / TP | stem I / TP |
|---|---|---|---|---|
| vo-n4-v3.mp3 | v3 George JBFq… seed 2001, .72/.20/.90/.90 | 4.640 | −19.3 / −4.9 | **−16.0** / −4.6 |
| vo-h4-v3.mp3 | v3 Lily pFZP… seed 9000, .95/.05/.85/.90 | 2.560 | −18.2 / −3.0 | **−16.0** / −3.8 |
| vo-dawn-no-v3.mp3 | v3 Sarah EXAV… seed 2014, .30/.45/.80/.85 | 1.360 | −26.3 / −10.9 | **−16.0** / −3.6 |
| vo-k4-v3.mp3 | v3 Adam pNIn… seed 1968, .35/.70/.90/.90 | 2.240 | −14.5 / −1.0 | **−16.0** / −5.5 |
| vo-e1-v3.mp3 | v3 Brian nPcz… seed 1979, .50/.15/.85/.88 | 4.160 | −19.5 / −2.2 | **−16.0** / −4.4 |
| mx-trailer-v3-b.mp3 (bed) | music-v2 120000 ms, instrumental | 120.024 | −13.1 / −0.8 | −13.1 / −0.8 |
| mx-trailer-v3-a-r2.mp3 | music-v2 120000 ms, instrumental (heartbeat in prompt) | 120.024 | −15.8 / −0.7 | −15.8 / −0.7 |
| ost-01-overture-the-controller-r2.mp3 | 300000 ms | 300.024 | −11.4 / −0.4 | same |
| ost-02-cluster-bloom-r2.mp3 | 300000 ms | 300.024 | −14.2 / −0.5 | same |
| ost-03-trigger-war-r2.mp3 | 300000 ms | 300.024 | −13.1 / −0.3 | same |
| ost-04-new-dawn.mp3 | 300000 ms | 300.024 | −13.1 / −0.2 | same |
| sfx-v3-01-haptic-heartbeat.wav | 8 s, infl .6, wav_48000 | 8.000 | −15.6 / −1.0 | same |
| sfx-v3-05-server-cathedral-amb.mp3 | 30 s loop, infl .4 | 30.000 | −15.3 / −3.9 | −15.4 / −3.9 |
| sfx-v3-06-redwood-wind-loop.mp3 | 30 s loop, infl .4 | 30.000 | **−38.1** / −24.1 | same (needs ≈ +15–20 dB in mix) |
| sfx-v3-07-tribe-vocalization.wav | 6 s, infl .6, wav_48000 | 6.000 | −20.3 / −5.0 | same |
| sfx-v3-09-digital-silence-tail.wav | 6 s, infl .6, wav_48000 | 6.000 | −18.4 / −5.5 | same |
| sfx-v3-10-star-child-tone.wav | 12 s, infl .5, wav_48000 | 12.000 | −27.7 / −16.7 | same |
| sfx-v3-02-trigger-click-probe.wav | 1 s, infl .75, wav_48000 (format probe) | 1.000 | −21.9 / −0.7 | same |
| heartbeat-38hz-52to40.wav (+beats.json) | local, copied from r06 | 120.000 | −27.5 / −8.3 | −27.5 / −11.3 (mono→stereo, −3 dB/ch) |

Format notes:
- **VO sources:** mp3, 44.1 kHz, mono.
- **Music:** mp3, 48 kHz, stereo.
- **SFX:** loops are mp3 at 44.1 kHz stereo; the others are 48 kHz s16 WAV.

How the VO stems were made:
1. Two-pass `loudnorm` (I=−16, TP=−1.5, linear) followed by resampling to 48 kHz stereo s24.
2. A final linear trim to −16.0 LUFS. After pass 2 the stems read between −15.9 and −16.9, because the short clips fall back to dynamic mode.
3. Final stems: all **−16.0 LUFS**, TP ≤ −3.6 dBTP.

Music and SFX stems are straight conversions with no gain change.

## QC measurements (free, local)

**mx-trailer-v3-a-r2**
- It has a clean silence hole at **66.59 → 72.10 s** (5.51 s at −50 dB), which matches the 1:05–1:12 prompt.
- The tail is silent from 116.98 s.
- Its sub-60 Hz band reads −22.3 LUFS, which means it contains its own heartbeat.

**mx-trailer-v3-b (bed)**
- The silence hole did **not** come out clean. There is no −50 dB gap at 1:05–1:12; there are only short −40 dB dips at 71.77–72.65, 79.0 and 84.1 s, and a tail silent from 112.8 s.
- The sub-60 Hz band reads −30.0 LUFS against −13.1 overall, about 17 LU down.
- To lock it to the local heartbeat's hole, apply `highpass=f=55` as r06 suggests and duck or cut 66–72 s in the mix. The alternative is to use A-r2, which hit the hole.

**ost-04** opens with 2.33 s of silence and ends with 2.64 s of silence.

Not yet verified: whether the ♭VI landing and "no recognizable tune" hold. These need a human listen and were not checked by ear.

## Cost (INFERENCE, list prices)

| item | basis | estimate |
|---|---|---|
| VO | 182 chars at $0.08–0.10 per 1K chars | ≈ $0.02 |
| Music, succeeded | 2 × 2 min + 4 × 5 min = 24 min at $0.15/min | $3.60 |
| Music, failed `server_busy` | 1 × 2 min + 3 × 5 min = 17 min | $0.00 if not billed; worst case **+$2.55** |
| SFX | 93 s at ≈ $0.0066/s | ≈ $0.61 |
| **Total** | | **≈ $4.23** (worst case ≈ $6.78), under the $10 cap |

## Failures (verbatim)

| provider task | job | track | remote result |
|---|---|---|---|
| mat_f8mxvsexnk7x2ff2y8hmk1a1 | opendesign-music | mx-trailer-v3-a | `failed: server_busy` |
| mat_i11e81v0sxy9q7mwg34swpm5 | opendesign-music-6 | ost-01 | `failed: server_busy`; remote `{status:"failed", assetCount:0, error:"server_busy"}` |
| mat_jk3vjc9o1tigtiby57m0dk30 | opendesign-music-5 | ost-02 | `failed: server_busy` |
| mat_ntlr2m1ff0hmrh7zaqlio25b | opendesign-music-4 | ost-03 | `failed: server_busy` |

All four had been submitted in the same burst as 2 other music jobs. That points to concurrency on the provider side. Running them one at a time succeeded, so music jobs should be serialized from now on.

## LEDGER.jsonl
LEDGER.jsonl has 39 lines:
- one `submitted` row per call, with the full settings (model, voice, seed, voiceSettings, languageCode, musicLengthMs, instrumental, durationSeconds, loop, promptInfluence, format, out, full prompt), the provider_task_id, the jobId and the raw response;
- `job_failed` rows for the 4 `server_busy` failures;
- `job_succeeded` rows with sha256, bytes and duration for each async job.

The 4 resubmits carry a `note` field recording Main's authorization.
