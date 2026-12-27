# Muse Video

Muse Video 2 (`muse-video-2.0`) makes one clip with sound per request: 4 to 30 seconds, 720p, 24 fps, H.264 and AAC, in 16:9, 9:16, 4:3, 3:4, 1:1 or 21:9 (`documented`, [dev.meta.ai/docs/muse-video](https://dev.meta.ai/docs/muse-video), accessed 2026-12-27). A clip enters the pipeline as an input, like any other source: `plan → render → verify → metadata`.

There are three ways to get one. They differ in who pays and in what the pipeline can know about the clip.

| Route | Paid by | Command | Evidence |
| --- | --- | --- | --- |
| Muse app | The operator's Muse plan | `media generate import` | Import `empirically_tested` with a synthetic file of the documented format; no real app clip yet |
| Muse Code, `muse exec` | A Muse Code subscription, or an API key | `media generate import` on the MP4 in `generated_videos/` | `documented`; not run |
| Meta Model API | $0.08 per second, generated or sent as input | `media generate video --model muse-video-2.0` | `documented`; tested against a loopback server only, no real job yet |

## From the app

The app has no API that this package can call. Save the clip from the app and bring it in:

```sh
media generate import ~/Downloads/clip.mp4 --platform tiktok --prompt "the prompt you used" --out work/clip.mp4
media render work/clip.mp4 --platform tiktok --out out/tiktok.mp4
media metadata out/tiktok.mp4 --platform tiktok --title "…" --generated work/clip.mp4.generation.json --out out/tiktok.metadata.json
```

The file is copied unchanged. `work/clip.mp4.generation.json` records `provider: "muse-app"` and `synthetic: true`, so the disclosure gate applies as it does to any generated clip. The model and the prompt are the operator's word, so the manifest says `operator_required`; the job id and its times are `null`, because only the app knows them.

## From Muse Code

[Muse Code](https://dev.meta.ai/docs/muse-code/video-generation) 1.5.0 and later makes videos and saves each one in `generated_videos/`. Signed in with the browser it uses the subscription's allowance. `META_API_KEY`, when set, takes priority and is billed. An agent on the operator's machine can run it without a terminal UI:

```sh
muse exec --disable-approval "Make one 8-second 9:16 clip with this exact prompt and nothing else: …"
media generate import generated_videos/<file>.mp4 --platform tiktok --prompt "…" --out work/clip.mp4
```

`muse exec` exits 0 when its turn ends, not when a video exists, so check the file. This package does not start Muse Code itself.

## From the API

`MODEL_API_KEY` is read from the environment and sent only to `https://api.meta.ai/v1` (`MODEL_API_BASE_URL` overrides it). The model id selects the provider; nothing falls back from one to the other.

```sh
media generate video --model muse-video-2.0 --platform tiktok --duration 8 --prompt "…" --out work/one.mp4
media generate video --model muse-video-2.0 --platform tiktok --duration 6 --continue work/one.mp4 \
  --prompt "Continue seamlessly from the previous video: …" --out work/two.mp4
media generate video --model muse-video-2.0 --platform tiktok --duration 8 --edit work/one.mp4 \
  --prompt "Restyle @Video1 as a hand-painted watercolor." --out work/paint.mp4
```

- `--platform` sets the ratio. `--ref` sends an image, and the prompt must name each one as `@Image1`, `@Image2` in order.
- `--continue` and `--edit` take an earlier clip of this route and send its job id, which works for 30 days. The earlier clip's seconds are billed again as input. A continuation holds only the new footage.
- There is no seed. A wrong duration, ratio, tag or seed is refused before anything is submitted.
- A job is never sent twice. When one fails, the message says whether the same request may succeed.

## Test clips

Four clips that cover the channel's formats and the parts of the model worth testing. Paste a prompt into the app, or pass it to either command.

| # | Tests | Shape |
| --- | --- | --- |
| 1 | Ambient short, calm motion, sound without music | 9:16, 8 s |
| 2 | Spell effects for a Lunar Spellcast insert | 16:9, 8 s |
| 3 | Animating a cover: attach a cover made by `media compose cover` or any still | 16:9, 6 s |
| 4 | Continuing clip 1 without a visible join | 9:16, 6 s |

**1. Tidal**

> One continuous shot, no cuts. Calm ocean at dusk seen from just above the waterline, deep blue water with a thin band of orange on the horizon. A slow swell rolls toward the camera and lifts it gently. Sound of soft waves and light wind. No speech, no music.

**2. Lunar sigil**

> Night, a stone courtyard under a full moon. A hooded figure raises one hand and draws a glowing silver circle in the air; the circle locks into a rotating lunar sigil, then a bolt of blue-white lightning snaps from its center into the ground. Slow push-in, then a hard shake on the strike. Deep hum building, then a sharp crack of thunder. No speech, no music.

**3. Cover in motion**

> The clip opens directly on @Image1. The camera drifts slowly forward, the background layers separate with gentle parallax, and dust moves through the light. All lettering stays unchanged and readable. Quiet room tone. No speech, no music.

**4. Tidal, continued**

> Continue seamlessly from the previous video: the camera sinks below the surface, the light turns deep blue, and slow shafts of sunset fall through the water. The wave sound becomes muffled. No speech, no music.

What to look at: whether motion holds without cuts, whether "no music" is respected, whether lettering in clip 3 survives, how 720p looks scaled to 1080p, and whether the join from 1 to 4 shows.
