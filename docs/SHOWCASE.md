# A different video for each platform

`media showcase SPEC --out DIR` edits one set of recordings into one MP4 per cut. Film the product once, then write a cut for each place it goes. Do not post one vertical file everywhere.

## What each cut is for

| Cut | Length | Voice | Job |
| --- | --- | --- | --- |
| TikTok, vertical | 65 to 90 s | yes | A walkthrough. Rewards need more than a minute, so fill it with real steps. |
| Instagram Reel, vertical | 12 to 20 s | no | The result first, a few large captions, the product's own sound. The end leads back into the start, with no end card. |
| YouTube Short, vertical | 25 to 35 s | yes | One question and its answer. |
| YouTube, wide | 60 to 120 s | yes | What it is, how it works and how to install it, with chapters and links in the description. |

The lengths are working choices, not platform rules. The TikTok minute comes from its [rewards rule](PUBLISH.md#a-longer-cut-for-tiktok). The short Reel answers this channel's own figures: its recent showcase Reels were watched for 0.5 to 7 seconds on average, and 82 to 95% of the viewers of four of them left in the first 3 (`environment_observed`, Metricool, 2026-12-28; between 3 and 81 views each, so a weak sample).

Every cut opens on the product in use ([why](PUBLISH.md#open-on-gameplay)). A new video needs new material: when there is not enough footage for a minute, make a shorter TikTok cut on purpose instead of stretching one.

## The spec

```json
{
  "kind": "media-showcase", "schema_version": 1,
  "name": "OpenCode for Android", "accent": "#fab283", "background": "#0b0b0c",
  "clips": {"build": "clips/build.mp4", "result": "clips/result.mp4"},
  "music": "beat.wav", "music_gain_db": 0,
  "end": ["OpenCode for Android", "Free and open source.", "*github.com/VeigaPunk/opencode-android"],
  "cuts": {
    "reel": {"platform": "instagram", "shots": [
      {"clip": "result", "from": 1.4, "to": 4.8, "seconds": 3.4, "text": "Your phone can build this"},
      {"clip": "build", "from": 0.7, "to": 6.5, "seconds": 2.8, "focus": 0.3, "text": "Type what you want"}]},
    "wide": {"platform": "youtube", "frame": "landscape", "length": [60, 120], "shots": [
      {"clip": "build", "voice": "voice/ask.mp3", "say": "You type what you want."},
      {"end": true, "seconds": 2}]}
  }
}
```

Files resolve beside the spec. Unknown keys, missing files and impossible times are refused before anything is rendered.

| Shot key | Meaning |
| --- | --- |
| `clip`, `from`, `to` | Which part of which recording, in seconds |
| `seconds` | How long it runs. The footage is sped up or slowed to fit |
| `voice`, `say` | A recorded line, which sets the length of the shot, and its words, which become short captions |
| `text` | One caption for a shot without a voice |
| `focus`, `zoom` | Which part of a tall screen to show: 0 is the top, 1 the bottom. Zoom of 1 is the full width |
| `end` | The end card, from the spec's `end` lines. `*` marks the accent color. It cannot open a cut |

A cut also takes `frame` (portrait unless set) and `length`, which replaces the platform's own range.

## What it takes care of

- The app is as wide as the frame, so its text can be read on a phone. A phone drawn small in the middle cannot.
- Captions stay out of the area that the platform covers with its own buttons. The margins are in the `cut` block of [`platforms/`](../platforms/), with their source. They are a third party's measurements, and apps move their buttons.
- Music steps back while someone speaks, and the mix aims at -14 LUFS.
- A cut outside its length, or one that opens on a still, gets a warning. It is still written.

## Footage and voice

- Record at 1080 pixels wide or more. Trim typing and waiting with `from`, `to` and `seconds`.
- Say in the description what is not a plain recording of the product: footage from an emulator, scripted replies, faster playback, a synthetic voice.
- Use sound you own or made. A Short of more than a minute is blocked while it has a copyright claim.
- The command makes videos only. Look at them, then publish with [`media publish`](PUBLISH.md).
