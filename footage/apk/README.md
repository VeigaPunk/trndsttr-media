# Android APK install guide

`apk-footage.yml` films a real install in an Android 15 emulator, in English and Portuguese: veigapunk.dev in Chrome, the download warning, the permission and the install. `host.sh` prepares the emulator and `film.py` taps through the steps.

`guide/` turns the takes into the two tutorials:

- `take.sh RUN_ID` downloads a run and cuts its clips.
- `lines.py` writes `en.json` and `pt.json`, the scene times and the words of the voiceover. They also drive the subtitles.
- `node render.js en shot 12 40` saves stills, and `node render.js en part 2 0` renders one of two parts. `TALL=1` renders the 1080x1920 version.
- `mux.sh en` (or `mux.sh en tall`) joins the parts and adds the voice and the music. `srt.py` writes the subtitle files.

The clips, the voice files (`a/en01.mp3`) and the music are not in the repository.
