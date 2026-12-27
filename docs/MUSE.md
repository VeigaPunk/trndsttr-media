# Muse Video

Muse Video 2 (`muse-video-2.0`) makes one clip with sound per request: 4 to 30 seconds, 720p, 24 fps, H.264 and AAC, in 16:9, 9:16, 4:3, 3:4, 1:1 or 21:9 (`documented`, [dev.meta.ai/docs/muse-video](https://dev.meta.ai/docs/muse-video), accessed 2026-12-27). A clip enters the pipeline as an input, like any other source: `plan → render → verify → metadata`.

The pipeline never picks Muse and calls no Meta service. A clip that the operator made in the Muse app, or in Muse Code, comes in by hand. The import is `empirically_tested` with a synthetic file of the documented format; no clip from the app has gone through it yet.

Meta also sells this model through an API at $0.08 per second. That route was built, not run against the real service, and left out on 2026-12-27: the operator judged a clip from the app usable but not one the channel should rely on.

## From the app

Save the clip from the app and bring it in:

```sh
media generate import ~/Downloads/clip.mp4 --platform tiktok --prompt "the prompt you used" --out work/clip.mp4
media render work/clip.mp4 --platform tiktok --out out/tiktok.mp4
media metadata out/tiktok.mp4 --platform tiktok --title "…" --generated work/clip.mp4.generation.json --out out/tiktok.metadata.json
```

The file is copied unchanged. `work/clip.mp4.generation.json` records `provider: "muse-app"` and `synthetic: true`, so the disclosure gate applies as it does to any generated clip. The model and the prompt are the operator's word, so the manifest says `operator_required`; the job id and its times are `null`, because only the app knows them.

[Muse Code](https://dev.meta.ai/docs/muse-code/video-generation) saves its clips in `generated_videos/`; import those the same way (`documented`; not run).

## Test clips

Four clips that cover the channel's formats and the parts of the model worth testing. Paste a prompt into the app.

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
