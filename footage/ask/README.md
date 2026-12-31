# Two websites that answer from their own rules

Films the two sites in [`sites/ask`](../../sites/ask/README.md) and cuts one narrated video in English (a park guide) and one in Portuguese (a building's rulebook).

| Step | Command |
| --- | --- |
| Film a site, tall and wide | `ASK_CODE=... NODE_PATH=$(npm root -g) node film.js URL en phone MEDIA/en-tall`, then `wide MEDIA/en-wide` |
| Split the narration | `LINES=lines.json python3 ../opdgames/voice.py en TAKE.mp3 WORDS.json VOICE hook ask answer rule old how muse go build phone get` |
| Cut the film | `python3 ../opdgames/edit.py en OUT.mp4 --of . --media MEDIA --voice VOICE --frame portrait` |
| Draw the covers | `NODE_PATH=$(npm root -g) node cover.js MEDIA OUT_DIR` |

`film.js` writes the moment of every step next to each take, so `story.json` names moments ("sent", "tap0") and new takes need no new times. The questions are real and answered live. Read the answers before you cut: a model words them differently every time.
