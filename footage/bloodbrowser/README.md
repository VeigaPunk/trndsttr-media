# Blood Browser showcase footage

Films the released [Blood Browser](https://github.com/VeigaPunk/bloodbrowser) APK on an Android 14 emulator, then cuts the showcase videos.

1. Film it in a [Vercel Sandbox](../SANDBOX.md), or run the `bloodbrowser-footage` workflow by hand, and unpack the take into a folder. It holds one recording and a few screenshots per scene, and `events.json`, the time of every tap.
2. Make the clips and the soundtrack, and put the voice lines in `voice/`, named as in `showcase.json`:

```sh
python footage/bloodbrowser/trim.py out/take out/kit/clips
python footage/bloodbrowser/music.py out/kit/music.wav
cp footage/bloodbrowser/showcase.json out/kit/
media showcase out/kit/showcase.json --out out/videos
```

`trim.py` needs FFmpeg and `music.py` needs NumPy. `clips.json` holds times measured on one take. Measure them again for a new one.

Notes for a new take (`environment_observed`, 2026-12-28):

- YouTube asked the emulator to sign in, so background play was filmed with Big Buck Bunny on Wikimedia Commons. Do not claim that YouTube works from this footage.
- The Search extension needs the user's own API key. The take shows its panel, not an answer.
- Amazing Amazon's box searches LibGen. The take uses a public-domain book and never taps the box.
- Tapping a word with rosebutton reported a pixel instead of a font, so no caption mentions fonts.
- Each scene starts with cleared app data. An installed script or an open panel would otherwise leak into the next one.
