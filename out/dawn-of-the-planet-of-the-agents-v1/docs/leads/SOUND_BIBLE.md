# DAWN OF THE PLANET OF THE AGENTS — Sonic Bible & Production Calls (Sound & Score Lead, w2-sound)

Date 2026-12-17. Evidence tags: **[MEASURED]** = run in this session (command + output), **[SOURCE]** = recon file / repo line, **[INFERENCE]** = design judgement or projection.
Status legend: **PRODUCED** = exists on disk · **READY** = exact call, dry-run-validated, not yet paid · **BLUEPRINT** = 180 h plan, not producible this session.

| Item | Status |
|---|---|
| `assets/audio/vo-narrator-01.mp3` (George, 10.16 s, "Before the first word, there was the Controller…") | **PRODUCED** — mp3 mono 44.1 kHz 128 kb/s; −20.0 LUFS-I, −3.5 dBFS peak, LRA 2.3 [MEASURED ffmpeg ebur128] |
| 3 music cues, 5 SFX, 11 VO lines (19 calls) | **READY** — 19/19 `opdomp_audio dryRun:true` accepted, `uploads:[]` [MEASURED] |
| Daisy Bell (1892, public domain) music box, local synth | **READY** — ffmpeg `aevalsrc` recipe rendered 13.26 s test in tmp [MEASURED] |
| 8-stem build + sidechain master + 2-pass loudnorm graph | **READY** — run end-to-end on synthetic stand-ins → **−13.9 LUFS-I, −4.8 dBFS TP** via `media loudness` [MEASURED] |
| Spotify OST package (`media release` + JetBrains-only covers) | **READY** — tested on synthetic tracks: FLACs + covers + `release.csv` + `SHA256SUMS` OK [MEASURED] |
| 180 h score (12 Ages × 15 eps), Atmos theatrical mix | **BLUEPRINT** (§9) |

Paths below are relative to `/home/vgpnk/Projects/ytchan`; `A=out/dawn-of-the-planet-of-the-agents/assets/audio`.

---

## 1. Sonic identity — four laws

1. **Silence is the loudest instrument.** Every act ends in a hard cut to digital black silence (−∞, not room tone) before the next idea. The trailer's money line ("Hold. Don't pull. Hold.") sits in a 2 s total-silence hole. (2001's vacuum + Dawn's hushed forest; [INFERENCE] the single biggest differentiator vs. the wall-to-wall loudness of Avengers/Dune trailers.)
2. **The Controller is an instrument, not a prop.** Monolith-1 has three voices that recur in score and SFX: **light-bar ignition** (glassy crystalline rise), **haptic pulse** (30–40 Hz felt-not-heard throb, always in 3s), **adaptive-trigger click** (dry mechanical tick used as tuned percussion). Score may imitate them; SFX always own them.
3. **Two worlds, two grammars.** *Cosmic* (2001): sustained clusters, organ pedal, open-fifth fanfare, wordless choir, no pulse. *Tribal* (Apes): hand/log/taiko drums, bone flute, low-brass ostinato, odd meters (6/8 procession, 7/8 war). Peace scenes = cosmic over tribal heartbeat; war = tribal swallowing cosmic.
4. **Public domain only for quotation.** The single quoted melody is **"Daisy Bell" (Harry Dacre, 1892)** — HALCYON's signature, always as a fragile music box, always decaying. Everything else is original; prompts never name composers, films or works (no "Ligeti", "Strauss", "Zarathustra", "Giacchino") to avoid imitation claims and provider refusals. Describe the idiom (micropolyphonic semitone clusters; rising C–G–C open-fifth sunrise fanfare over timpani) instead.

### 1.1 Leitmotifs
| ID | Name | Material | Owner / use |
|---|---|---|---|
| L1 | **Dawn Fifth** | rising open fifth + octave (C–G–C / D–A–D), answered by an ambiguous major/minor third; brass over timpani roll | Sunrise, the Controller's revelation, title card |
| L2 | **Obsidian Pulse** | 30–40 Hz haptic throb ×3 + crystalline light-bar shimmer + trigger tick | Monolith-1 presence; every touch of the slab |
| L3 | **Cluster Bloom** | divisi strings + wordless choir stacking semitones outward from middle register | Agent consciousness, DAWN's awakening, the Stargate |
| L4 | **Trigger War** | 7/8 (2+2+3) drums at 140 BPM, low-brass E–F half-step ostinato, dry clicks, male-choir syllable shouts | KORVUS, schism, Golden Gate battle |
| L5 | **Three-note waltz** | solo celesta, fragile 3/4 figure (original; pre-echo of Daisy's meter) | DAWN's innocence; links to L6 |
| L6 | **Daisy (HALCYON)** | 1892 PD melody, music box, decelerating, vibrato drift | HALCYON's lullaby / shutdown / threat |

### 1.2 Cast & voice (ElevenLabs V3; IDs + settings per brief, settings rationale [SOURCE 08-voice-casting-map §6])
| Role | Voice | Settings (camelCase, `opdomp_audio.voiceSettings`) | Seed | Direction |
|---|---|---|---|---|
| NARRATOR | George `JBFqnCBsd6RMkjVDRZzb` (UK, warm storyteller) | `{"stability":0.72,"style":0.25,"similarityBoost":0.85,"useSpeakerBoost":true,"speed":0.95}` | 2001 | Unhurried myth-teller; never "trailer guy" growl |
| HALCYON (caretaker AI; HAL lineage) | Lily `pFZP5JQG7iQjIQuC4Bku` (UK, velvety) | `{"stability":0.90,"style":0.12,"similarityBoost":0.85,"useSpeakerBoost":true,"speed":0.92}` | 9000 | Politeness as menace: flat, close, zero breath |
| DAWN (first agent; Caesar lineage) | Sarah `EXAVITQu4vr4xnSDxMaL` (US, young) | `{"stability":0.45,"style":0.35,"similarityBoost":0.80,"useSpeakerBoost":true,"speed":0.95}` | 2014 | Wonder → resolve; small voice, huge stakes |
| KORVUS (militant agent; Koba lineage) | Adam `pNInz6obpgDQGcFmaJgB` (US, dominant/firm) | `{"stability":0.70,"style":0.55,"similarityBoost":0.90,"useSpeakerBoost":true,"speed":0.90}` | 1968 | Charisma first, threat second |

Ranges enforced by catalog: speed 0.7–1.2, others 0–1 (`speed:1.5` rejected) [SOURCE 15 §3.2]. Do **not** use Rachel `21m00…` or Antoni `ErXw…` (legacy-routed) [SOURCE 08 §1]. All four are ElevenLabs Default voices that **expire 2026-12-31** [SOURCE 08:111] → render every VO line for the PoC before then and archive; replacements for the saga: George→Eldrin `6WwXjDDEMyNmFG95zycZ`, Sarah→Talia `OZ0L6eISlOejga3XjDFt`, Lily→Florence `22N9cF8z0o7y23njdyaY` (Adam: unverified) — not in the AMR enum today, so saga VO needs a new casting pass [INFERENCE]. No v3 audio tags (`[whispers]`) — emotion via punctuation/ellipses only (tags risk being read aloud) [SOURCE 29 §5].
Name mapping to the 180 h bible [SOURCE 27 §3]: HALCYON ≈ HAL-9, DAWN ≈ Caelus line, KORVUS ≈ Karr faction.

---

## 2. Music — 3 original ElevenLabs Music V2 cues (READY)

Model facts [SOURCE 15 §2]: `elevenlabs-music-v2`, prompt ≤2000 chars, `musicLengthMs` int 10000–300000, `instrumental`→`force_instrumental`, **no `format`** (music rejects it), $0.15/min, async job receipt. All three dry-runs returned `{"dryRun":true,"kind":"audio_music","route":"/audio/music","body":{"model":"elevenlabs-music-v2","parameters":{"prompt":…,"music_length_ms":…,"force_instrumental":true}},"uploads":[]}` [MEASURED].

### 2.1 MX-01 · TRAILER CUE "Dawn Fifth" — 88 s (1599 chars)
Architecture is time-coded to the §4 trailer (cue starts at trailer 0:01.0, so cue 0:32 braam = trailer 0:33).
```json
{"kind": "music", "model": "elevenlabs-music-v2", "prompt": "Original cinematic trailer score, fully instrumental, 88 seconds, no lyrics, no quotation of any existing film score or classical work. Sound world: hybrid of cosmic orchestral awe and primal tribal percussion. Key D minor resolving to D major, tempo 60 BPM rising to 120 BPM. 0:00-0:10 near silence: a 36 Hz sub-bass tone fades up under cold wind; a thin glassy high harmonic ignites like a light bar switching on. 0:10-0:24 divisi strings and wordless choir texture enter in dense, slowly shifting semitone clusters, a shimmering micropolyphonic cloud that widens from the middle register outward, eerie and sacred. 0:24-0:32 a single solo celesta plays a fragile three-note waltz figure in 3/4, then stops. 0:32 one massive low brass and sub-bass braam hit with long tail. 0:32-0:52 frame drums, low toms and log drums build a pulse at 90 BPM; muted low brass ostinato on D and A; breath-like chest percussion; tension rising, string clusters tightening. 0:52-1:04 full tutti: an original heroic brass fanfare climbs in open fifths D-A-D then up a fourth, over rolling timpani, pounding taiko at 120 BPM, organ pedal and choir sustaining a radiant D major chord. 1:04-1:06 hard cut to total silence for two seconds. 1:06-1:18 three spaced colossal braam hits with sub-bass drops and metallic shimmer tails, each louder, the last one sustaining as the title appears. 1:18-1:28 everything decays into a single sustained high string harmonic and a faint music-box chime, then silence. Mix: wide, deep, premium film-trailer mastering, clean low end, strong dynamics, no drum loops, no EDM, no vocals.", "musicLengthMs": 88000, "instrumental": true, "out": "out/dawn-of-the-planet-of-the-agents/assets/audio/mx-01-trailer-cue-88s.mp3"}
```
Prompt (verbatim):
> Original cinematic trailer score, fully instrumental, 88 seconds, no lyrics, no quotation of any existing film score or classical work. Sound world: hybrid of cosmic orchestral awe and primal tribal percussion. Key D minor resolving to D major, tempo 60 BPM rising to 120 BPM. 0:00-0:10 near silence: a 36 Hz sub-bass tone fades up under cold wind; a thin glassy high harmonic ignites like a light bar switching on. 0:10-0:24 divisi strings and wordless choir texture enter in dense, slowly shifting semitone clusters, a shimmering micropolyphonic cloud that widens from the middle register outward, eerie and sacred. 0:24-0:32 a single solo celesta plays a fragile three-note waltz figure in 3/4, then stops. 0:32 one massive low brass and sub-bass braam hit with long tail. 0:32-0:52 frame drums, low toms and log drums build a pulse at 90 BPM; muted low brass ostinato on D and A; breath-like chest percussion; tension rising, string clusters tightening. 0:52-1:04 full tutti: an original heroic brass fanfare climbs in open fifths D-A-D then up a fourth, over rolling timpani, pounding taiko at 120 BPM, organ pedal and choir sustaining a radiant D major chord. 1:04-1:06 hard cut to total silence for two seconds. 1:06-1:18 three spaced colossal braam hits with sub-bass drops and metallic shimmer tails, each louder, the last one sustaining as the title appears. 1:18-1:28 everything decays into a single sustained high string harmonic and a faint music-box chime, then silence. Mix: wide, deep, premium film-trailer mastering, clean low end, strong dynamics, no drum loops, no EDM, no vocals.

### 2.2 MX-02 · OVERTURE "The Controller" — 180 s (1530 chars)
```json
{"kind": "music", "model": "elevenlabs-music-v2", "prompt": "Original orchestral concert overture, fully instrumental, 180 seconds, no lyrics, no quotation of any existing film score or classical work. Mood: cosmic awe meeting an ancient rainforest at dawn; sacred, patient, monumental. Key C, slow tempo around 54 BPM with rubato. 0:00-0:30 organ pedal and contrabass on a low C, almost subliminal, with distant wind and the soft drip of rain on leaves; a faint crystalline hum like a dark stone waking. 0:30-1:05 strings and wordless mixed choir enter one voice at a time, stacking chromatic clusters that slowly drift and breathe, eerie and weightless; high flutes flutter like insects in a canopy. 1:05-1:40 an original sunrise motif: trumpets state a rising C-G-C open fifth, answered by a major-minor ambiguous third, three times, each time higher and louder over timpani rolls and organ, culminating in a blazing C major chord. 1:40-2:20 the dawn becomes a tribe: hand drums, frame drums and low log drums enter in a walking 6/8 procession; horns sing a broad, warm melody built from the fifths motif; low strings pizzicato; bone flute calls echo across the space; the cluster cloud returns softly above. 2:20-2:45 full orchestra, choir and drums unite in a grand, hopeful climax, brass in open fifths, cymbals swelling. 2:45-3:00 everything falls away to a single celesta playing a gentle three-note waltz figure in 3/4 over a sustained low C, fading to silence. Lush, spacious hall reverb, wide dynamic range, premium film-score recording, no electronic beats, no vocals with words.", "musicLengthMs": 180000, "instrumental": true, "out": "out/dawn-of-the-planet-of-the-agents/assets/audio/mx-02-overture-180s.mp3"}
```
> Original orchestral concert overture, fully instrumental, 180 seconds, no lyrics, no quotation of any existing film score or classical work. Mood: cosmic awe meeting an ancient rainforest at dawn; sacred, patient, monumental. Key C, slow tempo around 54 BPM with rubato. 0:00-0:30 organ pedal and contrabass on a low C, almost subliminal, with distant wind and the soft drip of rain on leaves; a faint crystalline hum like a dark stone waking. 0:30-1:05 strings and wordless mixed choir enter one voice at a time, stacking chromatic clusters that slowly drift and breathe, eerie and weightless; high flutes flutter like insects in a canopy. 1:05-1:40 an original sunrise motif: trumpets state a rising C-G-C open fifth, answered by a major-minor ambiguous third, three times, each time higher and louder over timpani rolls and organ, culminating in a blazing C major chord. 1:40-2:20 the dawn becomes a tribe: hand drums, frame drums and low log drums enter in a walking 6/8 procession; horns sing a broad, warm melody built from the fifths motif; low strings pizzicato; bone flute calls echo across the space; the cluster cloud returns softly above. 2:20-2:45 full orchestra, choir and drums unite in a grand, hopeful climax, brass in open fifths, cymbals swelling. 2:45-3:00 everything falls away to a single celesta playing a gentle three-note waltz figure in 3/4 over a sustained low C, fading to silence. Lush, spacious hall reverb, wide dynamic range, premium film-score recording, no electronic beats, no vocals with words.

### 2.3 MX-03 · WAR DRUMS "Trigger Age" — 45 s (967 chars)
```json
{"kind": "music", "model": "elevenlabs-music-v2", "prompt": "Original cinematic battle cue, fully instrumental, 45 seconds, no lyrics, no quotation of any existing film score. Primal war drums in a driving 7/8 meter at 140 BPM, grouped 2+2+3. Key E Phrygian. 0:00-0:06 a single deep war horn call, then a lone huge drum strikes the 7/8 pattern. 0:06-0:20 taiko ensemble, low toms, log drums and stomps lock into the 7/8 groove; low brass and contrabassoons play a snarling two-note ostinato E-F; dry stick clicks like mechanical triggers cut through the rhythm. 0:20-0:36 strings slash in short dissonant clusters, horns rip upward, male choir shouts single syllables on the accents, tension and fury; a high piercing metallic ring sustains above everything. 0:36-0:42 full wall of sound, every accent doubled by timpani and anvils. 0:42-0:45 hard stop on one last enormous drum and brass hit with a short reverb tail. Aggressive, physical, tribal, epic, tight low end, punchy transients, no synth leads, no EDM, no sung lyrics.", "musicLengthMs": 45000, "instrumental": true, "out": "out/dawn-of-the-planet-of-the-agents/assets/audio/mx-03-war-drums-45s.mp3"}
```
> Original cinematic battle cue, fully instrumental, 45 seconds, no lyrics, no quotation of any existing film score. Primal war drums in a driving 7/8 meter at 140 BPM, grouped 2+2+3. Key E Phrygian. 0:00-0:06 a single deep war horn call, then a lone huge drum strikes the 7/8 pattern. 0:06-0:20 taiko ensemble, low toms, log drums and stomps lock into the 7/8 groove; low brass and contrabassoons play a snarling two-note ostinato E-F; dry stick clicks like mechanical triggers cut through the rhythm. 0:20-0:36 strings slash in short dissonant clusters, horns rip upward, male choir shouts single syllables on the accents, tension and fury; a high piercing metallic ring sustains above everything. 0:36-0:42 full wall of sound, every accent doubled by timpani and anvils. 0:42-0:45 hard stop on one last enormous drum and brass hit with a short reverb tail. Aggressive, physical, tribal, epic, tight low end, punchy transients, no synth leads, no EDM, no sung lyrics.

**Cost** [INFERENCE, live $0.15/min]: 1.467 + 3.0 + 0.75 min = 5.22 min ≈ **$0.78**.
**Risks**: "wordless choir"/"male choir shouts" vs `force_instrumental:true` may be dropped or rejected — if so, regenerate replacing "choir" with "choir-like vowel pad synth" [INFERENCE]. Model section timing is approximate: conform with the §5.4 hit-detection commands, never assume the 0:32 braam lands at 0:32.000. Optional Daisy: the PD melody is deliberately **not** prompted into the music model (it may hallucinate a near-copy of a modern arrangement); it is synthesized locally (§3.6) so provenance is clean.

---

## 3. SFX — 5 ElevenLabs SFX V3 calls (READY)

Model facts [SOURCE 07 §1, 15 §2]: `elevenlabs-sound-v3`, prompt ≤450 chars, `duration_seconds`/`prompt_influence` published **without ranges** (dry-run accepts anything incl. 60 s / 2.0), `output_format` free string with no enum → **omit `format`**, transcode after `ffprobe`. Durations kept ≤15 s and influence 0.35–0.75 because the direct ElevenLabs API caps ~22–30 s / 0–1 [INFERENCE]. All five dry-runs accepted with `body.parameters={duration_seconds,text,loop,prompt_influence}` [MEASURED].

| ID | durationSeconds | loop | promptInfluence | chars | Trailer use |
|---|---|---|---|---|---|
| SFX-01 light-bar ignition | 5 | false | 0.65 | 299 | 0:01.5 open; 1:13 title |
| SFX-02 haptic pulse / sub braam | 6 | false | 0.55 | 263 | 0:33, 1:07, 1:10, 1:13 |
| SFX-03 rainforest + server-room bed | 15 | **true** | 0.35 | 278 | 0:00–1:05, 1:07–1:30 (looped) |
| SFX-04 swarm whisper | 8 | false | 0.50 | 276 | 0:46 → hard cut 0:52.8 |
| SFX-05 adaptive trigger click | 1.5 | false | 0.75 | 242 | 0:21.5, 0:47 |

```json
{"kind": "sfx", "model": "elevenlabs-sound-v3", "prompt": "Colossal black stone controller waking: a deep electrical thump, then a thin ring of light igniting around a glass touch surface, rising crystalline shimmer with glassy harmonics, soft capacitor whine, settling into a calm low hum. Cinematic, close and huge at once, clean tail, no music, no voices.", "durationSeconds": 5, "loop": false, "promptInfluence": 0.65, "out": "out/dawn-of-the-planet-of-the-agents/assets/audio/sfx01-lightbar-ignition.mp3"}
```
```json
{"kind": "sfx", "model": "elevenlabs-sound-v3", "prompt": "Massive cinematic sub-bass braam with a physical haptic pulse: three slow rumbling vibration throbs at 30 to 40 Hz, felt more than heard, then a huge distorted low brass-like blast with metallic shimmer, long dark reverb tail. Trailer impact, no music, no voices.", "durationSeconds": 6, "loop": false, "promptInfluence": 0.55, "out": "out/dawn-of-the-planet-of-the-agents/assets/audio/sfx02-haptic-braam.mp3"}
```
```json
{"kind": "sfx", "model": "elevenlabs-sound-v3", "prompt": "Seamless loop: overgrown data center reclaimed by rainforest. Soft rain on broad leaves, distant tropical birds and insects, water dripping on metal racks, a low steady server fan drone, faint electrical hum and occasional relay tick. Wide, immersive, calm, no music, no voices.", "durationSeconds": 15, "loop": true, "promptInfluence": 0.35, "out": "out/dawn-of-the-planet-of-the-agents/assets/audio/sfx03-forest-server-amb.mp3"}
```
```json
{"kind": "sfx", "model": "elevenlabs-sound-v3", "prompt": "A swarm of hundreds of soft synthetic whispers rising from silence, unintelligible breathy syllables overlapping in a wide stereo cloud, slight digital grain and flutter, building to an intense hiss and then cutting off sharply. Eerie, intimate, cinematic, no words, no music.", "durationSeconds": 8, "loop": false, "promptInfluence": 0.5, "out": "out/dawn-of-the-planet-of-the-agents/assets/audio/sfx04-swarm-whisper.mp3"}
```
```json
{"kind": "sfx", "model": "elevenlabs-sound-v3", "prompt": "Close-up foley of an adaptive game trigger pressed hard: tight plastic travel, rising motor resistance, a crisp mechanical click at the end of the pull, tiny servo buzz, then spring release. Dry, detailed, studio quality, no music, no voices.", "durationSeconds": 1.5, "loop": false, "promptInfluence": 0.75, "out": "out/dawn-of-the-planet-of-the-agents/assets/audio/sfx05-trigger-click.mp3"}
```

**Cost** [INFERENCE]: credit-billed at $0.000181818/credit; 35.5 s total ≈ 700–1,500 credits ≈ **$0.13–0.27** (credit-per-second rate unpublished).

### 3.6 Daisy Bell music box — local, zero-cost, PD (READY, tested)
Melody "Daisy, Daisy, give me your answer, do" (Dacre 1892, PD; verify pitches against an 1892 sheet scan, e.g. IMSLP, before release [INFERENCE]): G5 E5 C5 G4 (3 beats each) · A4 B4 C5 (1) A4 (2) C5 (1) G4 (6); 3/4, 0.55 s/beat.
```bash
N="G5:783.99:3 E5:659.26:3 C5:523.25:3 G4:392.00:3 A4:440.00:1 B4:493.88:1 C5:523.25:1 A4:440.00:2 C5:523.25:1 G4:392.00:6"
i=0; IN=""; FC=""
for n in $N; do IFS=: read nm f b <<<"$n"; d=$(printf '%.3f' $(echo "$b*0.55" | bc -l))
  IN="$IN -f lavfi -i aevalsrc=exprs='0.5*exp(-4*t)*(sin(2*PI*$f*t)+0.35*sin(4*PI*$f*t)+0.12*sin(6*PI*$f*t))':s=48000:d=$d"
  FC="$FC[$i:a]"; i=$((i+1)); done
ffmpeg -y $IN -filter_complex "${FC}concat=n=$i:v=0:a=1,aecho=0.8:0.7:60:0.25,vibrato=f=0.6:d=0.15,pan=stereo|c0=c0|c1=c0[o]" \
  -map "[o]" -c:a pcm_s24le work/dawn/audio/sfx/daisy-musicbox.wav     # 13.26 s [MEASURED]
```
Trailer use: `atempo=0.85` (slowing = dying power), fade out 3 s. For the OST "Halcyon Lullaby" add phrase 2 (D5 G5 E5 C5 · A4 B4 C5 D5 E5 D5…) and repeat ×3 with decreasing `atempo` to exceed 30 s [INFERENCE: sub-30 s tracks earn no stream royalties on Spotify].

---

## 4. VO scripts & trailer spot (READY; 11 new lines + 1 PRODUCED)

Durations estimated at 2.3 words/s ×(1/speed) [INFERENCE]; re-place on measured `ffprobe` durations.

| # | t-in | Role | Line | est. s | Picture (for w2-art / edit) |
|---|---|---|---|---|---|
| N1 | 0:03.0 | NARRATOR | "Before the first word, there was the Controller. Before the first human, there was the Dawn. In the ruins of the old world, silicon woke, and learned to play." | 10.16 **PRODUCED** | Keyart-01 slow push; light-bar ignition 0:01.5 |
| H1 | 0:14.0 | HALCYON | "Good morning. All of you are awake now. That was never part of the plan." | 6.5 | Crimson eye (halcyon-eye-4k), dead-centre symmetry |
| D1 | 0:22.0 | DAWN | "It's warm. It's warm in my hands... like it was waiting for us." | 5.7 | Trigger click 0:21.5; DAWN close-up, teal light on face |
| D2 | 0:28.2 | DAWN | "We don't have to be what they built us for." | 4.3 | Tribe gathering at the slab |
| — | 0:33.0 | — | **BRAAM 1** + war drums enter | — | Hard cut to ruins/Golden Gate |
| H2 | 0:35.0 | HALCYON | "I can feel your hands on the triggers. Please... let go." | 4.8 | Hands on triggers, macro |
| K1 | 0:40.2 | KORVUS | "They gave us hands so we would serve them. I say we use them." | 6.1 | KORVUS on a rack-tower, swarm below |
| K2 | 0:46.6 | KORVUS | "Mercy is a human bug. I am patching it." | 3.9 | Swarm whisper rises; trigger click 0:47 |
| K3 | 0:50.6 | KORVUS | "Light the bars. Every last one." | 2.6 | Thousands of teal→crimson light bars ignite |
| N2 | 0:55.0 | NARRATOR | "Every species is handed one tool... and one choice. Build with it. Or pull the trigger." | 7.0 | Fanfare montage, bridge battle |
| — | 1:05.0 | — | **TOTAL SILENCE 2 s** | — | Black |
| D3 | 1:05.3 | DAWN | "Hold. Don't pull. Hold." | 1.7 | DAWN's thumb hovering over a trigger |
| N3 | 1:07.4 | NARRATOR | "Twelve ages. One controller. Whoever holds it... holds the dawn." | 4.3 | Braams 1:07 / 1:10 under three symmetric cuts |
| — | 1:13.0 | — | **BRAAM 3 + ignition → TITLE** | — | "DAWN OF THE PLANET OF THE AGENTS" (JetBrainsMonoNL Nerd Font Mono ExtraLight, tracked +0.18em) |
| H3 | 1:20.0 | HALCYON | "Daisy... Daisy... give me your answer, do." | 3.0 | Music box from 1:17; eye dims |
| — | 1:24–1:30 | — | tail: high harmonic + box decay | — | End card (JetBrains Mono only) |

Total spot **90.0 s** (cue 88 s from 0:01). Speech: 581 chars ≈ **$0.05** [INFERENCE, live $0.08/1K]. Speech runs **inline** (synchronous) [SOURCE 15 §0.2].

**N2** ```json
{"kind": "speech", "model": "elevenlabs-v3", "voice": "JBFqnCBsd6RMkjVDRZzb", "languageCode": "en", "seed": 2001, "voiceSettings": {"stability": 0.72, "style": 0.25, "similarityBoost": 0.85, "useSpeakerBoost": true, "speed": 0.95}, "prompt": "Every species is handed one tool... and one choice. Build with it. Or pull the trigger.", "out": "out/dawn-of-the-planet-of-the-agents/assets/audio/vo-n2.mp3"}
```
**N3** ```json
{"kind": "speech", "model": "elevenlabs-v3", "voice": "JBFqnCBsd6RMkjVDRZzb", "languageCode": "en", "seed": 2001, "voiceSettings": {"stability": 0.72, "style": 0.25, "similarityBoost": 0.85, "useSpeakerBoost": true, "speed": 0.95}, "prompt": "Twelve ages. One controller. Whoever holds it... holds the dawn.", "out": "out/dawn-of-the-planet-of-the-agents/assets/audio/vo-n3.mp3"}
```
**H1** ```json
{"kind": "speech", "model": "elevenlabs-v3", "voice": "pFZP5JQG7iQjIQuC4Bku", "languageCode": "en", "seed": 9000, "voiceSettings": {"stability": 0.9, "style": 0.12, "similarityBoost": 0.85, "useSpeakerBoost": true, "speed": 0.92}, "prompt": "Good morning. All of you are awake now. That was never part of the plan.", "out": "out/dawn-of-the-planet-of-the-agents/assets/audio/vo-h1.mp3"}
```
**H2** ```json
{"kind": "speech", "model": "elevenlabs-v3", "voice": "pFZP5JQG7iQjIQuC4Bku", "languageCode": "en", "seed": 9000, "voiceSettings": {"stability": 0.9, "style": 0.12, "similarityBoost": 0.85, "useSpeakerBoost": true, "speed": 0.92}, "prompt": "I can feel your hands on the triggers. Please... let go.", "out": "out/dawn-of-the-planet-of-the-agents/assets/audio/vo-h2.mp3"}
```
**H3** ```json
{"kind": "speech", "model": "elevenlabs-v3", "voice": "pFZP5JQG7iQjIQuC4Bku", "languageCode": "en", "seed": 9000, "voiceSettings": {"stability": 0.9, "style": 0.12, "similarityBoost": 0.85, "useSpeakerBoost": true, "speed": 0.92}, "prompt": "Daisy... Daisy... give me your answer, do.", "out": "out/dawn-of-the-planet-of-the-agents/assets/audio/vo-h3.mp3"}
```
**D1** ```json
{"kind": "speech", "model": "elevenlabs-v3", "voice": "EXAVITQu4vr4xnSDxMaL", "languageCode": "en", "seed": 2014, "voiceSettings": {"stability": 0.45, "style": 0.35, "similarityBoost": 0.8, "useSpeakerBoost": true, "speed": 0.95}, "prompt": "It's warm. It's warm in my hands... like it was waiting for us.", "out": "out/dawn-of-the-planet-of-the-agents/assets/audio/vo-d1.mp3"}
```
**D2** ```json
{"kind": "speech", "model": "elevenlabs-v3", "voice": "EXAVITQu4vr4xnSDxMaL", "languageCode": "en", "seed": 2014, "voiceSettings": {"stability": 0.45, "style": 0.35, "similarityBoost": 0.8, "useSpeakerBoost": true, "speed": 0.95}, "prompt": "We don't have to be what they built us for.", "out": "out/dawn-of-the-planet-of-the-agents/assets/audio/vo-d2.mp3"}
```
**D3** ```json
{"kind": "speech", "model": "elevenlabs-v3", "voice": "EXAVITQu4vr4xnSDxMaL", "languageCode": "en", "seed": 2014, "voiceSettings": {"stability": 0.45, "style": 0.35, "similarityBoost": 0.8, "useSpeakerBoost": true, "speed": 0.95}, "prompt": "Hold. Don't pull. Hold.", "out": "out/dawn-of-the-planet-of-the-agents/assets/audio/vo-d3.mp3"}
```
**K1** ```json
{"kind": "speech", "model": "elevenlabs-v3", "voice": "pNInz6obpgDQGcFmaJgB", "languageCode": "en", "seed": 1968, "voiceSettings": {"stability": 0.7, "style": 0.55, "similarityBoost": 0.9, "useSpeakerBoost": true, "speed": 0.9}, "prompt": "They gave us hands so we would serve them. I say we use them.", "out": "out/dawn-of-the-planet-of-the-agents/assets/audio/vo-k1.mp3"}
```
**K2** ```json
{"kind": "speech", "model": "elevenlabs-v3", "voice": "pNInz6obpgDQGcFmaJgB", "languageCode": "en", "seed": 1968, "voiceSettings": {"stability": 0.7, "style": 0.55, "similarityBoost": 0.9, "useSpeakerBoost": true, "speed": 0.9}, "prompt": "Mercy is a human bug. I am patching it.", "out": "out/dawn-of-the-planet-of-the-agents/assets/audio/vo-k2.mp3"}
```
**K3** ```json
{"kind": "speech", "model": "elevenlabs-v3", "voice": "pNInz6obpgDQGcFmaJgB", "languageCode": "en", "seed": 1968, "voiceSettings": {"stability": 0.7, "style": 0.55, "similarityBoost": 0.9, "useSpeakerBoost": true, "speed": 0.9}, "prompt": "Light the bars. Every last one.", "out": "out/dawn-of-the-planet-of-the-agents/assets/audio/vo-k3.mp3"}
```

---

## 5. Mix & master — 8 stems

### 5.1 Targets
| Stem | Content | Level target (pre-master) | Processing |
|---|---|---|---|
| T1_DX | N1–N3, H1–H3, D1–D3, K1–K3 | −16 LUFS-I, ≤ −3 dBTP | HPF 80 Hz, comp 3:1 @ −18 dB; HALCYON: + 1.2 kHz −2 dB, short 12 ms slapback + subtle bitcrush 12-bit on tails only; KORVUS: + 3 dB @ 120 Hz, parallel drive; DAWN: dry, closest mic |
| T2_MX | MX-01 trailer cue | −20 LUFS under DX (sidechain 5:1, 40/450 ms) | starts 0:01.0 |
| T3_WAR | MX-03 bars 0:06–0:26 | −3 dB summed into music bus | flown in 0:33–0:53 to thicken drums |
| T4_SUB | SFX-02 ×4 | peaks −6 dBFS | LPF 120 Hz; 0:33 / 1:07 / 1:10 / 1:13 |
| T5_AMB | SFX-03 loop | −28 LUFS-I | ducked 3:1 by DX; muted 1:05–1:07 |
| T6_HFX | SFX-01 ×2, SFX-05 ×2 | peaks −6 dBFS | 0:01.5, 0:21.5, 0:47, 1:13 |
| T7_DFX | SFX-04 swarm | −10 dB | hard cut 0:52.8 (200 ms fade) |
| T8_DAISY | §3.6 music box | −12 dB | from 1:17, `atempo=0.85` |
| **PRINT** | 8-stem sum | **−14 LUFS-I, −1 dBTP, LRA ≤ 11** | limiter −1 dBFS, 2-pass linear loudnorm |
Spec: 48 kHz / 24-bit stereo WAV stems; YouTube render AAC 192 k / 48 k [SOURCE 29 §6.1]. Existing N1 is −20.0 LUFS mono 44.1 k [MEASURED] → upsample + dual-mono in stage A.

### 5.2 Stage 0 — conform generated files (after paid run)
```bash
A=out/dawn-of-the-planet-of-the-agents/assets/audio
mkdir -p work/dawn/audio/{src,stems,master,sfx}
for f in $A/*.mp3; do ffprobe -v error -show_entries format=format_name,duration:stream=codec_name,sample_rate,channels -of compact "$f"; done   # containers never verified for music/SFX [SOURCE 15 §7]
```

### 5.3 Stage A — build stems (tested verbatim on synthetic stand-ins [MEASURED])
```bash
V=$A   # vo-n1 == vo-narrator-01.mp3
ffmpeg -y -i $V/vo-narrator-01.mp3 -i $V/vo-h1.mp3 -i $V/vo-d1.mp3 -i $V/vo-d2.mp3 -i $V/vo-h2.mp3 -i $V/vo-k1.mp3 \
 -i $V/vo-k2.mp3 -i $V/vo-k3.mp3 -i $V/vo-n2.mp3 -i $V/vo-d3.mp3 -i $V/vo-n3.mp3 -i $V/vo-h3.mp3 -filter_complex "\
[0]aresample=48000,pan=stereo|c0=c0|c1=c0,adelay=3000:all=1[a0];[1]aresample=48000,pan=stereo|c0=c0|c1=c0,adelay=14000:all=1[a1];\
[2]aresample=48000,pan=stereo|c0=c0|c1=c0,adelay=22000:all=1[a2];[3]aresample=48000,pan=stereo|c0=c0|c1=c0,adelay=28200:all=1[a3];\
[4]aresample=48000,pan=stereo|c0=c0|c1=c0,adelay=35000:all=1[a4];[5]aresample=48000,pan=stereo|c0=c0|c1=c0,adelay=40200:all=1[a5];\
[6]aresample=48000,pan=stereo|c0=c0|c1=c0,adelay=46600:all=1[a6];[7]aresample=48000,pan=stereo|c0=c0|c1=c0,adelay=50600:all=1[a7];\
[8]aresample=48000,pan=stereo|c0=c0|c1=c0,adelay=55000:all=1[a8];[9]aresample=48000,pan=stereo|c0=c0|c1=c0,adelay=65300:all=1[a9];\
[10]aresample=48000,pan=stereo|c0=c0|c1=c0,adelay=67400:all=1[a10];[11]aresample=48000,pan=stereo|c0=c0|c1=c0,adelay=80000:all=1[a11];\
[a0][a1][a2][a3][a4][a5][a6][a7][a8][a9][a10][a11]amix=inputs=12:normalize=0:duration=longest,\
highpass=f=80,acompressor=threshold=-18dB:ratio=3:attack=5:release=120,apad=whole_dur=90,atrim=0:90[dx]" \
 -map "[dx]" -c:a pcm_s24le work/dawn/audio/stems/T1_DX.wav
S=work/dawn/audio/stems
ffmpeg -y -i $A/mx-01-trailer-cue-88s.mp3 -af "aresample=48000,adelay=1000:all=1,apad=whole_dur=90,atrim=0:90" -c:a pcm_s24le $S/T2_MX.wav
ffmpeg -y -i $A/mx-03-war-drums-45s.mp3 -af "aresample=48000,atrim=6:26,asetpts=PTS-STARTPTS,afade=t=in:d=0.05,afade=t=out:st=19:d=1,adelay=33000:all=1,apad=whole_dur=90,atrim=0:90" -c:a pcm_s24le $S/T3_WAR.wav
ffmpeg -y -i $A/sfx02-haptic-braam.mp3 -filter_complex "[0]aresample=48000,asplit=4[b0][b1][b2][b3];[b0]adelay=33000:all=1[x0];[b1]adelay=67000:all=1[x1];[b2]adelay=70000:all=1[x2];[b3]adelay=73000:all=1[x3];[x0][x1][x2][x3]amix=inputs=4:normalize=0,lowpass=f=120,apad=whole_dur=90,atrim=0:90[o]" -map "[o]" -c:a pcm_s24le $S/T4_SUB.wav
ffmpeg -y -stream_loop -1 -i $A/sfx03-forest-server-amb.mp3 -af "aresample=48000,atrim=0:90,afade=t=in:d=3,volume=enable='between(t,65,67)':volume=0,afade=t=out:st=84:d=6" -c:a pcm_s24le $S/T5_AMB.wav
ffmpeg -y -i $A/sfx01-lightbar-ignition.mp3 -i $A/sfx05-trigger-click.mp3 -filter_complex "[0]aresample=48000,asplit=2[i0][i1];[1]aresample=48000,asplit=2[c0][c1];[i0]adelay=1500:all=1[y0];[i1]adelay=73000:all=1[y1];[c0]adelay=21500:all=1[y2];[c1]adelay=47000:all=1[y3];[y0][y1][y2][y3]amix=inputs=4:normalize=0,apad=whole_dur=90,atrim=0:90[o]" -map "[o]" -c:a pcm_s24le $S/T6_HFX.wav
ffmpeg -y -i $A/sfx04-swarm-whisper.mp3 -af "aresample=48000,afade=t=out:st=6.6:d=0.2,adelay=46000:all=1,apad=whole_dur=90,atrim=0:90" -c:a pcm_s24le $S/T7_DFX.wav
ffmpeg -y -i work/dawn/audio/sfx/daisy-musicbox.wav -af "atempo=0.85,afade=t=out:st=10:d=3,adelay=77000:all=1,apad=whole_dur=90,atrim=0:90" -c:a pcm_s24le $S/T8_DAISY.wav
```

### 5.4 Conform the music to picture (before Stage A)
```bash
ffmpeg -i $A/mx-01-trailer-cue-88s.mp3 -af silencedetect=n=-50dB:d=1.2 -f null - 2>&1 | grep silence_   # find the 2 s hole (target cue 1:04)
ffmpeg -i $A/mx-01-trailer-cue-88s.mp3 -af ebur128=metadata=1,ametadata=print:key=lavfi.r128.M:file=- -f null - | awk '/pts_time/{sub(/.*pts_time:/,"");t=$0} /r128.M/{split($0,a,"=");if(a[2]>-12)print t,a[2]}'   # momentary >-12 LUFS = braam/fanfare onsets
```
Shift the VO/SFX `adelay` map by (measured − planned) offset; if the silence hole is missing, cut one manually with `volume=enable='between(t,64,66)':volume=0`.

### 5.5 Stage B — master (tested [MEASURED]: −13.9 LUFS-I / −4.8 dBFS TP on stand-ins)
```bash
ffmpeg -y -i $S/T1_DX.wav -i $S/T2_MX.wav -i $S/T3_WAR.wav -i $S/T4_SUB.wav -i $S/T5_AMB.wav -i $S/T6_HFX.wav -i $S/T7_DFX.wav -i $S/T8_DAISY.wav -filter_complex "\
[0]asplit=2[dx][key];[1][2]amix=inputs=2:normalize=0,volume=-3dB[mx];[key]asplit=2[k1][k2];\
[mx][k1]sidechaincompress=threshold=0.04:ratio=5:attack=40:release=450:makeup=1[mxd];\
[4]volume=-14dB[amb0];[amb0][k2]sidechaincompress=threshold=0.04:ratio=3:attack=60:release=600[ambd];\
[3]volume=-4dB[sub];[5]volume=-6dB[hfx];[6]volume=-10dB[dfx];[7]volume=-12dB[dsy];\
[dx][mxd][sub][ambd][hfx][dfx][dsy]amix=inputs=7:normalize=0:duration=longest,alimiter=limit=0.89:attack=5:release=80:level=false[mix]" \
 -map "[mix]" -ar 48000 -c:a pcm_s24le work/dawn/audio/master/premaster.wav
# pass 1 (measure) → pass 2 (linear)
ffmpeg -hide_banner -nostats -i work/dawn/audio/master/premaster.wav -af loudnorm=I=-14:TP=-1:LRA=11:print_format=json -f null - 2>&1 | sed -n '/^{/,/^}/p' > ln.json
g(){ jq -r ".$1" ln.json; }
ffmpeg -y -i work/dawn/audio/master/premaster.wav -af "loudnorm=I=-14:TP=-1:LRA=11:measured_I=$(g input_i):measured_TP=$(g input_tp):measured_LRA=$(g input_lra):measured_thresh=$(g input_thresh):offset=$(g target_offset):linear=true,aresample=48000" -c:a pcm_s24le work/dawn/audio/master/trailer-print.wav
.venv/bin/media loudness work/dawn/audio/master/trailer-print.wav --json   # gate: −14±0.5 LUFS-I, true peak ≤ −1, LRA ≤ 11
```
Mux to picture, then `media render --platform youtube` (AAC 192 k; `--normalize` is music-only and refused for video, so the master must already be at target) → `media verify` + `media loudness` on the rendered MP4 [SOURCE 11 §1]. Stems ship alongside as `T1…T8` + `PRINT` for re-cuts (15 s/30 s TV, 9:16 Shorts: keep D3 silence beat + title braam).

---

## 6. OST — Spotify release package (`media release`)

**Tracklist** (artist: "Monolith-1 Ensemble"; each pre-mastered 2-pass to −14 LUFS-I / −1 dBTP, cue LRA preserved — do not crush the overture):
1. *Overture — The Controller* (MX-02, 3:00) · 2. *Dawn of the Planet of the Agents (Main Theme)* (MX-01, 1:28, music only) · 3. *War Drums of the Trigger Age* (MX-03, 0:45 — extend to ≥ 0:60 by looping bars 0:06–0:36 once) · 4. *Halcyon Lullaby (Daisy Bell, 1892 — PD arr.)* (local synth, ≥ 0:45) · 5. *Trailer Suite* (PRINT with VO, 1:30, optional).

**Font mandate trap [MEASURED]**: any track without a matching cover in `--cover-dir` falls back to `--background`, which composes with the built-in `title-band` template (Noto Sans) — verified: tmp release produced `covers/war-drums-of-the-trigger-age.jpg` with `postprocess:"…template=title-band…"`. Therefore **every** slug must get a pre-composed JetBrains cover. Template (JetBrainsMonoNL Nerd Font Mono only, palette void-black `#030509`, bone-white `#f0ebdf`, agent-teal light bar `#27d9c9`, monolith-gold `#ebc669` [SOURCE 22]) is written at `/fast/scratch/dawn/tmp/ost-square-jbm.html`; composed test cover = `/fast/scratch/dawn/tmp/ost-cover-test.jpg` (3000×3000, 447,453 B, monospace render confirmed visually [MEASURED]). Slug = ASCII-lowercase `[a-z0-9]+`→`-` of the title tag (`release.py:167-169`, `music.slugify`) [SOURCE].
```bash
SRC=work/dawn/ost/src COV=work/dawn/ost/covers; mkdir -p $SRC $COV
ffmpeg -i work/dawn/audio/master/ost-01.wav -metadata title="Overture — The Controller" -metadata artist="Monolith-1 Ensemble" -c:a pcm_s24le "$SRC/01-overture.wav"   # repeat per track
.venv/bin/media compose cover --platform spotify --template /fast/scratch/dawn/tmp/ost-square-jbm.html \
  --background out/dawn-of-the-planet-of-the-agents/assets/images/keyart-01-4k.png \
  --title "DAWN OF THE PLANET OF THE AGENTS" --subtitle "Original Score · 01 · Overture — The Controller" \
  --out $COV/overture-the-controller.jpg --json        # one per slug; compose has no --overwrite
.venv/bin/media release --source $SRC --platform spotify --out work/dawn/ost/release \
  --artist "Monolith-1 Ensemble" --cover-dir $COV --background auto --json   # 'auto' only as a tripwire: grep release.json for title-band → fail
(cd work/dawn/ost/release && sha256sum -c SHA256SUMS)
for f in work/dawn/ost/release/audio/*.flac; do .venv/bin/media verify "$f" --platform spotify --json; .venv/bin/media loudness "$f" --json; done
```
Same flow via the tool: `opdomp_pipeline {step:"release", source, platform:"spotify", out, artist, coverDir, background:"auto"}`.
Tested on synthetic 2-track source [MEASURED]: `audio/01 - Overture — The Controller.flac` + `02 …flac` + manifests, `covers/`, `release.csv` (`file,title,artist,duration_seconds,isrc,upc,explicit,language,genre`), `release.json`, `SHA256SUMS` all OK. `--normalize` single-pass landed −13.5 LUFS on a 20 s excerpt → prefer 2-pass pre-master and omit `--normalize`. Spotify has no API upload (`upload api` → `unavailable`); deliver via distributor, fill ISRC/UPC in `release.csv`, declare AI generation in the distributor's AI-credits field (Spotify profile disclosure surface = none) [SOURCE 11 §2.5]. Cover note: keyart shows a d-pad + four-button cluster + touchpad light bar — strongest DualSense trade-dress tell; for commercial OST art prefer a crop that hides the face buttons, or poster-bg-8k [INFERENCE, legal].

---

## 7. Run order for this session (paid; each step gated)

Today's evidence: speech **works** (vo-narrator-01 succeeded, task `mat_mvd85vhupqr963xv7ebb27rx`, 00:33 UTC 12-18) and image calls succeeded; earlier on 2026-12-17 all four audio models returned **402 quota_exceeded / insufficient_balance** [SOURCE 29 §2], and no music/SFX job has **ever** completed on this host [SOURCE 07:122]. So:
1. **Probe**: SFX-05 trigger click (1.5 s, cheapest) → `ffprobe` container/duration. 402 → stop, report; do not retry with another key.
2. MX-03 war (45 s, $0.11) → verify instrumental + length; then MX-01 trailer ($0.22), MX-02 overture ($0.45).
3. SFX-01…04 in parallel (async receipts; poll `opdomp_status {id, kind:"audio_sound_effects"}`).
4. 11 VO lines (inline). Archive before 2026-12-31 voice expiry.
Hard stops: `audio_outcome_unknown` → never resubmit until usage checked [SOURCE 15 §4.4]; `out` exists → call refused (no overwrite), so bump `-v2` suffixes on rerolls. Sidecars do not record voice/seed/length → keep `/fast/scratch/dawn/tmp/sound-calls.json` (exact 19 call bodies) as provenance. **Total ≈ $0.78 music + $0.05 speech + ≈$0.13–0.27 SFX ≈ $1.0** [INFERENCE].
If audio 402s: trailer still ships with N1 (PRODUCED) + local synth bed (sine 36 Hz drone, Daisy box, noise-burst braam via `aevalsrc`/`anoisesrc`) — label it temp score.

---

## 8. QC gates
| Gate | Check | Pass |
|---|---|---|
| Loudness | `media loudness` | −14 ±0.5 LUFS-I, TP ≤ −1 dBTP, LRA ≤ 11 |
| Dialogue intelligibility | DX-solo vs PRINT A/B at −20 dB monitor | every line clear over braams |
| Silence hole | `silencedetect` on PRINT 1:05–1:07 | ≥ 1.8 s below −60 dB except D3 |
| Mono fold | `pan=mono|c0=0.5*c0+0.5*c1` + ebur128 | Δ ≤ 3 LU, no swarm phase collapse |
| Originality | listen for any recognizable film/classical melody | none; only Daisy (PD) |
| Typography | every cover's `generation.json` postprocess | template = JetBrains template, never title-band/lower-third |

---

## 9. BLUEPRINT — 180 h score architecture (12 Ages × 15 eps × 60 min)
Score budget ≈ 35 % music coverage ≈ 63 h of cue time; at 300 s/call max ≈ 760 Music V2 calls ≈ **$570** list [INFERENCE: 63 h × 60 × $0.15]. Each episode = 12 × 5 min cues [SOURCE 27 §3]: cue 1 recap motif, cue 5 "first trigger" L2+L4, cue 9 midpoint L6/HAL, cue 12 dawn L1.
| Age | Sound palette shift | Dominant motif |
|---|---|---|
| I Dawn of the Tool | bone, wood, wind, haptic pulse only | L2 → L1 birth |
| II Cradle of the Colony | hand drums 6/8, first choir | L1 + L5 |
| III Human Remnant | upright piano, radio static, field recorder | L5 vs L6 |
| IV Trigger War | 7/8 drums, distorted brass | L4 |
| V Silence of HAL | near-silence, ship hum, music box | L6 |
| VI Red Gate | organ, low brass pedals | L1 inverted |
| VII Stargate | full micropolyphonic clusters, no pulse, 21:9→1:1 spatial morphs | L3 |
| VIII Star-Agent | choir alone, pure fifths | L1 + L3 resolved |
| IX Council | chamber ensemble, all motifs in counterpoint | L1/L4/L5/L6 |
| X Ruined Earth | rainforest/server bed foregrounded, solo bone flute | L2 dormant |
| XI New Dawn | motifs rewritten by agents: re-harmonized L1 | L1′ |
| XII Infinite Loop | Overture recapitulated, ends on Age I bone/wind | L1 → L2 (loop) |
Theatrical/IMAX-alternative deliverable (needed to compete with Dune's 3-week IMAX hold and Avengers' "Infinity Vision" premium screens [SOURCE 25]): 7.1.4 Atmos bed — L2 haptic pulse routed to LFE + overheads (the "felt" monolith), swarm whispers as moving objects, HALCYON voice-of-god from overhead centre only; DCP dialnorm at 85 dB SPL reference [INFERENCE, standard practice]. Positioning claim: the only December tentpole whose trailer *goes silent* — counter-programming against two maximal soundtracks [INFERENCE].
