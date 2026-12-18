# SOUND v2 — DAWN OF THE PLANET OF THE AGENTS

Lead doc · lane `p-docs-craft` · 2026-12-18 · written direction only (no paid calls, no repo edits).

**Sources**
- Recon `25-sound-v2.md`: the 110 s trailer-v3 print, the motif specs, and the OST package plan.
- `p-audio-report.md`: what v3 actually delivered, in `work/dawn/v3/audio/`.
- v1 `docs/leads/SOUND_BIBLE.md` (L1–L6 motifs, 8-stem graph) and `CRITIQUE_AND_ITERATION.md` §4.9/§4.10/§5.1 G6.

**Labels.** MEASURED (the lane that ran it is cited, or "this lane") · SOURCE · INFERENCE.

**Hard laws, in every cut:**
- DAWN's first and only trailer line is **"No."**
- Keep the **1.5 s digital silence** before it.
- **One drum hit** only.
- The **B♭ never resolves** in the trailer.
- The retired v1 sung HALCYON cue (`vo-halcyon-01`), `music-01` (A-centred) and the `mx-01` tutti (52–78 s) are banned.
- No name puns in VO: `vo-n3` and `vo-k2` are retired (STORY_V2 §4).

---

## 1. The measured 110 s audio print (trailer v3) — G6 PASS

Built by r25 from existing assets plus local synthesis, at **$0 spend**.
- Chain: `/fast/scratch/dawn-v2/tmp/r25/synth.py`, then `mix.sh`, which runs in about 8 s.
- Print: `/fast/scratch/dawn-v2/tmp/r25/stems/trailer-v3-print.wav` (sha256 prefix `8b4fd2640583da7a`).
- Format: 110.000 s, 48 kHz / 24-bit stereo.

### 1.1 Gate results (MEASURED by r25, 2026-12-18)

| G6 gate (CRITIQUE §5.1) | Target | Measured | |
|---|---|---|---|
| Print I / TP / LRA (`media loudness`) | −14 ±1 LUFS / ≤ −1 dBTP | **−14.0 LUFS / −2.6 dBTP / 7.9 LU** | PASS |
| **After AAC 192k encode** | ≤ −1 dBTP | **−14.0 LUFS / −2.1 dBTP** | PASS |
| loudnorm pass 2 | linear | `"normalization_type":"linear"`, out −13.97 | PASS |
| Dialogue stem T1_DX | −16 ±1 LUFS-I | **−16.0 LUFS-I**, −3.5 dBTP | PASS |
| Digital silence | 1.5 s | WAV `silencedetect -90dB`: **72.0028–73.5573 s** (1.555 s). AAC at −80 dB: 1.547 s | PASS |
| "No." position | after the hole | **73.500 s**, dry, over black | PASS |
| "No." vs heartbeat bed | ≥ 10 LU | "No." M-max −8.8 vs heartbeat M-max −19.1 → **10.3 LU** (15 LU short-term) | PASS |
| Heartbeat | 38 Hz, 52 → 40 bpm | spectral peak **37.6 Hz**; first/last IOI 1.155 s / 1.491 s = **51.9 → 40.2 bpm**; 78 beats | PASS |
| Mono fold | Δ ≤ 3 LU | ≈ 0.8 LU after removing the 3.01 dB single-channel offset | PASS |
| Duration / format | 100–120 s | 110.000 s, 48 kHz / 24-bit | PASS |

### 1.2 The 4× oversampled limiter finding (MEASURED by r25)

- A plain sample-peak `alimiter` printed **−2.0 dBTP in the WAV but −0.6 dBTP after AAC**, which fails ≤ −1.
- The fix is to **gain-stage first, then limit at 192 kHz (4× oversampling), then resample back to 48 kHz**:

  ```bash
  G = -10.6 - I(sum)            # MEASURED I(sum) = -21.0 → G = +10.4 dB
  volume=${G}dB,aresample=192000,alimiter=limit=0.75:attack=2:release=120:level=false:asc=1,aresample=48000
  ```

  This gives **−2.1 dBTP after AAC**.
- **Stage the gain before loudnorm.** Feeding loudnorm the unstaged sum (I −20.3, TP −0.99) made it fall back to **dynamic** mode, which pumps the intro and the hole.
- **Run loudnorm in two passes, linear,** then force true digital zero in the hole:

  ```bash
  loudnorm=I=-14:TP=-1.5:LRA=20:print_format=json                     # pass 1 → ln1.json
  loudnorm=I=-14:TP=-1.5:LRA=20:measured_I=…:measured_TP=…:measured_LRA=…:measured_thresh=…:offset=…:linear=true,
    aresample=48000,volume=0:enable='between(t,72.0,73.5)'           # pass 2 → pcm_s24le
  ```

- **"No." vs the bed started at only 4 LU.** The re-entry beat was doubled and returned at −6 dB. The fix was a re-phased beat grid (at 74.60 s) and a −12 dB → −3 dB return.
- **Rule for every future master** (trailer re-cuts, episodes, OST): oversampled limiter → two-pass linear loudnorm → gate **after** the AAC encode, never on the WAV alone.

### 1.3 Sound map (event times snapped to the heartbeat; picture cuts follow the heart)

| t (s) | Picture | Sound |
|---|---|---|
| 0.00–0.50 | black | digital black |
| 0.50–11.0 | black → edge-on slab sliver → orbit reveal | **heartbeat alone** (fades in over 4 beats at 52 bpm); drone in from 6.0 |
| **11.005** | ring ignites | ignition click #1 + ring hum |
| 13.0–15.5 | card `IT WAS NEVER A MONOLITH.` | heartbeat only |
| 15.5–31.0 | redwood migration; DAWN close-up | forest/server ambience + drone + heartbeat |
| **31.564** | HALCYON's slit opens | **H4 #1** (A5–D6–B♭5–A5) |
| 35.0–39.2 | HALCYON | "Dawn. Please put it down." (12 ms slapback) |
| **40.328** | — | H4 #2 (−5 dB echo) |
| 44.0–65.0 | DAWN's hand over the teal ring | semitone clusters + celesta, D minor |
| **50.578** | ring snaps teal → crimson | **the only drum hit** (war-horn strike + haptic braam) |
| 58.0–72.0 | KORVUS among the kneeling | pad open fifth D–A crescendo; K3 line at 59.0 |
| **67.817** | — | **A → B♭: the fifth resolves to the flat sixth** |
| **72.000–73.500** | smash to black | **DIGITAL SILENCE 1.5 s, every stem, including the heartbeat** |
| **73.500** | black | **DAWN: "No."** (dry) |
| **74.600** | the ring flares; white room | ignition #2; heartbeat returns at −12 dB, ~42 bpm |
| 78.0–85.3 | Second Player arc | Narrator: "Every species is handed one tool… Ours was made to be held." |
| **90.100** | title `DAWN OF THE PLANET` / `OF THE AGENTS` + `PRESS TO BEGIN.` | ignition #3 + braam + full D–A–B♭ |
| **97.37** | date line `SAT 12:00 ET · 180:00:00` | H4 #3 dying; **stops on B♭** |
| 103.3 | — | last heartbeat (40 bpm); the next one never comes |
| 104–110 | end slate + disclosure | decay → digital silence from 108.0 |

**Picture cut points:** 11.005 / 50.578 / 67.817 / 72.0 / 73.5 / 74.6 / 90.1 / 97.37.

**Mux** (no `--normalize`; the master is already at target):

```bash
ffmpeg -i <110s picture> -i trailer-v3-print.wav -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 192k -ar 48000 -movflags +faststart <out>.mp4
```

Then run `media verify` and `media loudness`.

### 1.4 What the measured print contains versus v3 (an honest note)

The PASS above was measured with the **v2 fallbacks** in the dialogue stem:
- `vo-h2` for HALCYON;
- `vo-n2` for the narrator;
- `vo-dawn-no.mp3` (0.72 s);
- `vo-k3`.

The v3 VO has since been delivered (§2). **The v3-swap print has not been built or gated yet: BLUEPRINT.** To build it:
1. Swap the lines in `mix.sh`: HALCYON → `vo-h4-v3` at 35000 ms; narrator → `vo-n4-v3` at 78000 ms; "No." → `vo-dawn-no-v3` at 73500 ms.
2. Re-run `mix.sh`.
3. Re-gate every row of §1.1 after the AAC encode.

Fit check (MEASURED this lane, `silencedetect -45dB:d=0.08`):

| Line | Speech span | Fit |
|---|---|---|
| `vo-dawn-no-v3` | 0.08–0.50 s of 1.36 s | Placed at 73.5, the word ends ≈ 74.0, **before** the 74.6 ignition. |
| `vo-h4-v3` | 0.08–0.54 and 1.15–2.56 s ("Dawn." / "Please put it down.") | Fits the 35.0–39.2 window. |
| `vo-n4-v3` | 0.09–2.30 and 3.27–4.64 s | Fits the 78.0–85.3 window. |

---

## 2. Delivered v3 audio assets — `work/dawn/v3/audio/`

Every file has its `.generation.json` sidecar, and the call settings are in `LEDGER.jsonl` (39 rows). The 48 kHz stereo pcm_s24le mix stems are in `stems/` (19 files). Each paid call was preceded by a `dryRun`. Spend was **≈ $4.23** (worst case $6.78 if the failed jobs were billed; INFERENCE, list prices). Source: p-audio.

### 2.1 VO: 5 lines, all stems at −16.0 LUFS

**Pipeline:**
1. Two-pass loudnorm (I −16, TP −1.5, linear).
2. Resample to 48 kHz stereo s24.
3. A final linear trim to −16.0 LUFS. This is needed because short clips fall back to dynamic mode in pass 2.

| File | Voice / seed / settings | Line | Dur | Source I / TP | Stem I / TP |
|---|---|---|---|---|---|
| `vo-dawn-no-v3.mp3` | Sarah `EXAV…`, 2014, .30/.45/.80/.85 | "[whispers] No." | 1.360 | −26.3 / −10.9 | **−16.0** / −3.6 |
| `vo-h4-v3.mp3` | Lily `pFZP…`, 9000, .95/.05/.85/.90 | "Dawn. Please put it down." | 2.560 | −18.2 / −3.0 | **−16.0** / −3.8 |
| `vo-n4-v3.mp3` | George `JBFq…`, 2001, .72/.20/.90/.90 | "Every species is handed one tool. … Ours was made to be held." | 4.640 | −19.3 / −4.9 | **−16.0** / −4.6 |
| `vo-k4-v3.mp3` | Adam `pNIn…`, 1968, .35/.70/.90/.90 | "[angry] They are not your tribe." | 2.240 | −14.5 / −1.0 | **−16.0** / −5.5 |
| `vo-e1-v3.mp3` | Brian `nPcz…`, 1979, .50/.15/.85/.88 | "[sighs] We built it to serve. It learned to want." | 4.160 | −19.5 / −2.2 | **−16.0** / −4.4 |

- Source format: mp3, 44.1 kHz mono.
- **The default voices expire 2026-12-31** (SOURCE SOUND_BIBLE §1.2). Any remaining Lily or Sarah lines, such as HALCYON's two other E01 cold-open lines, must be generated before then. Brian is the HALCYON fallback.

### 2.2 Trailer music: 2 takes (music-v2, 120 s, instrumental)

| File | I / TP | Silence hole | Sub < 60 Hz | Use |
|---|---|---|---|---|
| `mx-trailer-v3-a-r2.mp3` (take A, heartbeat in the prompt) | −15.8 / −0.7 | **Clean: 66.59 → 72.10 s** (5.51 s at −50 dB); tail silent from 116.98 | −22.3 LUFS: **carries its own heartbeat** | Preferred drop-in for T2_MX |
| `mx-trailer-v3-b.mp3` (take B, bed with the low end left empty) | −13.1 / −0.8 | **No gap.** Only −40 dB dips at 71.77–72.65, 79.0 and 84.1; tail silent from 112.8 | −30.0 LUFS (≈17 LU down) | **Needs ducking** |

**Conform rules.** Shift by the **measured** offset, never by trust: mx-01 proved the model drifts and skips silences (r25). Keep the local `SY_HB` heartbeat under either take, and keep `SY_H4` as the authoritative box pitches.

**Take A:**
- Its hole (66.59–72.10) opens 5.4 s before the print's hole (72.0–73.5). There are two choices; both are INFERENCE, so pick by ear:
  - **Option 1:** place it at t = 0. The pad crescendo (`SY_PAD`, 58–72) carries 66.6–72.0 alone. The forced digital zero (`volume=0:enable='between(t,72.0,73.5)'`) masks take A's re-entry at 72.10.
  - **Option 2:** offset so the hole ends at ≤ 74.6. Then the music returns with the ring flare.
- Either way, add `highpass=f=55` to take A. Its own sub-heartbeat at 52 → 40 bpm would beat against `SY_HB` (INFERENCE).

**Take B:**
- Apply `highpass=f=55`.
- Duck or hard-cut **66–72 s** in the mix (a volume automation or sidechain on T2_MX). The forced digital zero covers 72.0–73.5.
- Then re-gate the silence row at −90 dB in the WAV and −80 dB after AAC.

**Ongoing:**
- Recheck the onset scan: momentary > −12 LUFS should land at about 50.6 and 90.1.
- **Serialize all music jobs.** In p-audio, 4 of 6 jobs submitted in one burst failed provider-side with `server_busy`. All 4 `-r2` resubmits, run one at a time, succeeded.

### 2.3 OST: 4 tracks at the music maximum (300.024 s each)

| File | Title (from the delivered prompt) | I / TP | Notes |
|---|---|---|---|
| `ost-01-overture-the-controller-r2.mp3` | Overture: The Controller | −11.4 / −0.4 | Key D, 52 bpm; open fifth D–A; bone flute and hand drums in 6/8 |
| `ost-02-cluster-bloom-r2.mp3` | Cluster Bloom | −14.2 / −0.5 | No pulse; semitone clusters bloom outward; corridor of light |
| `ost-03-trigger-war-r2.mp3` | Trigger War | −13.1 / −0.3 | E Phrygian, 7/8 (2+2+3) at 140 bpm; E–F ostinato |
| `ost-04-new-dawn.mp3` | New Dawn | −13.1 / −0.2 | Finale, key D; celesta 3-note figure in 3/4; **opens with 2.33 s of silence and ends with 2.64 s** |

- The delivered tracks are **not** the four r25 planned (Obsidian Heart / Halcyon's Music Box / The Flat Sixth / No.). **The OST v2 release uses the delivered titles.** The r25 titles stay BLUEPRINT for a later volume.
- **Unverified by ear:** whether the ♭VI landing and "no recognisable tune" hold. Needs a human listen before release.
- All four peak hotter than −1 dBTP, and three of them are louder than −14. **None can go to `media release` as-is** (§3.2).

### 2.4 SFX: 6 cues (plus 1 format probe)

| File | Spec | Dur | I / TP | Use / note |
|---|---|---|---|---|
| `sfx-v3-01-haptic-heartbeat.wav` | 48 kHz s16 WAV, **non-loop**, influence .6 | 8.000 | −15.6 / −1.0 | Bed under THE HEARTBEAT; pairs with local `heartbeat-38hz-52to40.wav` (+`beats.json`, 120 s, −27.5 LUFS) |
| `sfx-v3-05-server-cathedral-amb.mp3` | 30 s **loop** mp3, influence .4 | 30.000 | −15.3 / −3.9 | Redwood Hall interior |
| `sfx-v3-06-redwood-wind-loop.mp3` | 30 s **loop** mp3, influence .4 | 30.000 | **−38.1** / −24.1 | **Needs +15–20 dB in the mix** (MEASURED −38.1 LUFS again this lane) |
| `sfx-v3-07-tribe-vocalization.wav` | 48 kHz WAV, non-loop, influence .6 | 6.000 | −20.3 / −5.0 | The "No." **uproar** (N4) and tribe wides |
| `sfx-v3-09-digital-silence-tail.wav` | 48 kHz WAV, non-loop, influence .6 | 6.000 | −18.4 / −5.5 | Decay into a hole. **Never inside the 1.5 s hole itself**, which stays at true digital zero. |
| `sfx-v3-10-star-child-tone.wav` | 48 kHz WAV, non-loop, influence .5 | 12.000 | −27.7 / −16.7 | THE SECOND PLAYER tone. The filename keeps a retired term, so credit it as "Second Player tone". |
| `sfx-v3-02-trigger-click-probe.wav` | 1 s WAV (format probe) | 1.000 | −21.9 / −0.7 | Ring ignition click candidate |

**Format finding (MEASURED by p-audio):** `format:"wav_48000"` returns real `pcm_s16le` 48 kHz stereo WAV. Use it for every **non-loop** SFX. Loops stay mp3, because provider docs say WAV is unavailable for loops.

### 2.5 Local motifs (r25 `synth.py`, $0)

- **M2 heartbeat.** Lub-dub, with the dub +0.30 s later at −5 dB. Pitch drops 42 → 38 Hz in 30 ms. Partials at 76 and 114 Hz (0.22 / 0.10) let phones "hear" it. A 70 Hz low-passed noise rumble sits under it. Tempo runs 52 → 40 bpm.
- **H4 HALCYON box.** **A5–D6–B♭5–A5**, in 3/4, as tine synthesis (partials 1 / 2 / 5.4). The last statement slows ×1.35 per note, sags −18 ¢ per note, and **stops on B♭**. The contour is unrelated to any existing song.
- **Open fifth → flat sixth.** D2–A2–D3 plus an A3 top voice that glides to **B♭3** over 0.45 s, at 67.817 s and at the title.

---

## 3. OST v2 package rules (Spotify)

### 3.1 Covers: JetBrains Mono NL only, composed before release

- **Template:** `out/dawn-of-the-planet-of-the-agents/assets/templates/dawn-ost-square.html`.
  - Font: `--mono:"JetBrainsMonoNL Nerd Font Mono"`, with `font-variant-ligatures:none`.
  - Weights: title 800, subtitle 500, kicker 300.
  - Kicker text: `ORIGINAL SOUNDTRACK // MONOLITH-1`.
- **Compose all four covers with this template before `media release`.**
  - Background: a v2/v3 plate, never a v1 asset.
  - Slugs (INFERENCE, using the same slugify that turned "Halcyon's Music Box" into `halcyon-s-music-box`): `overture-the-controller`, `cluster-bloom`, `trigger-war`, `new-dawn`.
  - Confirm the slugs with a free stand-in release pass, as r25 did with sine stand-ins in `tmp/r25/reltest/`.

  | Slug | `--title` | `--subtitle` | `--background` |
  |---|---|---|---|
  | `overture-the-controller` | `OVERTURE: THE CONTROLLER` | `OST v2 · 01 · D–A · 52 BPM` | `work/dawn/v3/plates/monolith1-plate-v3.png` |
  | `cluster-bloom` | `CLUSTER BLOOM` | `OST v2 · 02 · SEMITONE CLUSTERS` | `assets/images/keyart-01-v2-4k.png` |
  | `trigger-war` | `TRIGGER WAR` | `OST v2 · 03 · 7/8 · E PHRYGIAN` | `assets/images/halcyon-eye-v2-4k.png` |
  | `new-dawn` | `NEW DAWN` | `OST v2 · 04 · D` | `work/dawn/v3/plates/dawn-head-v3.png` |

- **Never let the `title-band` fallback happen.** MEASURED by r25: any slug without a composed cover in `--cover-dir` falls back to `template=title-band`, which renders in **Noto** and breaks the font mandate. Fail the build on it:

  ```bash
  grep -l 'template=title-band' work/dawn/ost-v2/release/covers/*.generation.json && echo "FAIL: Noto fallback" && exit 1
  ```

- **Keep compose sidecars in the cover dir.** MEASURED: a composed cover is copied **byte-identical, without its sidecar**, so the sidecars in `$COV` are the only provenance. `compose cover` has no `--overwrite`, so use new names on rerolls.
- **Characters.** ♭, the en dash and the middle dot rendered in JBM by eye on a 3000×3000 test cover (MEASURED by eye; `fc-list` coverage unverified). Keep subtitles inside the typography allowlist (ART_DIRECTION_V2 §5.6).
- **Template fixes owed** (r16): add `text-wrap:balance` and `padding-left:var(--ls)` tracking compensation on `.title/.subtitle/.kicker`, and `font-synthesis:none` on `body`.

### 3.2 Loudness: two-pass loudnorm before `media release`

**`media release --normalize` misses −14** (r25 finding). Do not use it, and omit `--normalize`. Instead, run a two-pass linear loudnorm on each source **before** release.

Recommended order:
1. Convert each source to 48 kHz.
2. Apply the r25 4× oversampled limiter (§1.2) if the track's true peak is over −1.5.
3. Pass 1: `loudnorm=I=-14:TP=-1.5:LRA=20:print_format=json`.
4. Pass 2 with the measured values and `linear=true`.
5. Verify every track reads `"normalization_type":"linear"` and lands at −14 ±0.5 LUFS, ≤ −1.5 dBTP.

All four delivered tracks need this: TP −0.2 to −0.5, and ost-01 is at −11.4 LUFS.

**Album target (INFERENCE):** −14 LUFS-I, −1.5 dBTP, per track (Spotify normalizes per track by default). Keep ost-04's 2.3 s and 2.6 s silences; do not trim them.

### 3.3 Release run

1. **Tag the sources.** The release title comes from the source file's `title` tag (MEASURED on `reltest/src/01.wav`: `tag:title=Obsidian Heart`). Tag each normalized source with `title=` and `artist="Monolith-1 Ensemble"`, and name the files `01.wav` … `04.wav`.
2. **Compose the covers:**

   ```bash
   cd /home/vgpnk/Projects/ytchan; T=out/dawn-of-the-planet-of-the-agents/assets; COV=work/dawn/ost-v2/covers; mkdir -p $COV
   .venv/bin/media compose cover --platform spotify --template $T/templates/dawn-ost-square.html \
     --background <plate> --title "<TITLE>" --subtitle "<SUB>" --out $COV/<slug>.jpg --json      # ×4
   ```

3. **Release:**

   ```bash
   .venv/bin/media release --source work/dawn/ost-v2/src --platform spotify --out work/dawn/ost-v2/release \
     --artist "Monolith-1 Ensemble" --cover-dir $COV --background auto --json                    # no --normalize
   ```

4. **Run the Noto gate** (§3.1).
5. **Spot-check the output.** Check `release.csv` titles, and `media loudness` on each `NN - Title.flac`.
6. **Scale-out (BLUEPRINT).** 15 volumes × 144 cues (one volume per Age, r23). At list price that is **$108 per 12 h Age** of score (INFERENCE).

---

## 4. Rules for the episode mix (carried from the print into the 180 h)

- **Dialogue:** −16 LUFS stems. **Mix:** −14 ±1 LUFS, ≤ −1 dBTP after encode. Dialogue sits **≥ 10 LU** above the heartbeat bed.
- **Silence.**
  - Holes are **true digital zero**, forced with `volume=0:enable=…` after loudnorm.
  - The Age I E01 cold open has **two** holes: 1.5 s before "No." and 1.5 s of stunned silence after it (STORY_V2 §3).
  - Then the uproar, using `sfx-v3-07`.
- **Sidechains** keyed by dialogue: music 5:1, ambience 3:1, heartbeat 2:1 (r25 `mix.sh`).
- **One drum hit per trailer.** No drums under DAWN.
- **The B♭ resolves to B♮ / D major only at the album finale, never in a trailer.**
- **Haptic notation.** `[[HAPTIC]]` / `[[MIX]]` notes in each Cue 1 Fountain file drive the heartbeat and haptic stems mechanically.

---

## 5. Ledger

| Item | Status |
|---|---|
| 110 s trailer-v3 print, G6 PASS after AAC | **PRODUCED** (scratch, `tmp/r25/stems/`). Not yet copied to `work/dawn/audio_v3/` or `assets/audio-master/`. |
| v3 VO ×5, music ×6 (2 trailer + 4 OST), SFX ×6 + probe, 19 stems | **PRODUCED** (`work/dawn/v3/audio/`) |
| Print rebuilt with v3 VO and a music take | BLUEPRINT (§1.4, §2.2) |
| OST v2 covers ×4, normalized sources, Spotify package | BLUEPRINT (§3) |
| HALCYON E01 lines "Good morning." / "DWN-01. That is facility property." | BLUEPRINT. Needs Lily **before 2026-12-31**. |
| 180 h score (15 volumes × 144 cues) | BLUEPRINT |

**Provenance to keep with any shipped print:** `synth.py` and `mix.sh` beside the stems, since the synth stems carry no generation sidecar; `LEDGER.jsonl`; and the `ln1.json` / `ln2.log` loudnorm logs.
