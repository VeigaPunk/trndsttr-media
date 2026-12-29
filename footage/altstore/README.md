# AltStore install guide

`altstore-footage.yml` films the phone part (Settings, veigapunk.dev in Safari and a simulator build of AltStore) and the computer part (the real AltServer on macOS and Windows).

`guide/` turns the takes into the two tutorials:

- `stage.html` and `scenes.js` draw a frame for any second. `en.json` and `pt.json` hold the scene times and the words of the voiceover, which also drive the subtitles.
- `node render.js en shot 12 75` saves stills, and `node render.js en part 4 0` renders one of four parts. `TALL=1` renders the 1080x1920 version.
- `mux.sh en` joins the parts and adds the voice and the music.

The clips (`f/<name>/0001.jpg`, 30 fps, counted in `clips.json`), the voice files (`a/en01.mp3`) and the music are not in the repository.

A simulator cannot sign apps, so those steps are drawn and marked "Illustration" on screen.
