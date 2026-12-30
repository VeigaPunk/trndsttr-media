# Filming OPD Code

Two showcases are made from here. The first one (a website, a habit tracker, a game) is cut by `edit.py` and `music.py` from `lines.json`. This page is about the second: a whole 3D game made on the phone, `runner.json`.

## The take

[`host.sh`](host.sh) runs [`film.py`](film.py) on an Android phone, in a [Vercel Sandbox](../SANDBOX.md) or on GitHub. The requests are in [`plan.json`](plan.json), one set for each language. The scenes go in this order, all in one chat of the app:

| Scene | Model | What is asked |
| --- | --- | --- |
| `runner` | DeepSeek V4.1 Flash 1214 | The whole game |
| `art` | Kimi K3.2 Flash | New art and assets |
| `fix` | Kimi K3.2 Flash | A fault seen while playing, in a player's words |
| `feel` | Kimi K3.2 Flash | Controls, camera, effects, sound |
| `final` | Kimi K3.2 Flash | The ten weakest points |

`fix` is written after playing the build, so it is only run when it is named: `film.py OUT pt fix`. A pass takes 10 to 35 minutes. `join:feel` goes on with a build that is already running, and `FILM_AGAIN=1` skips the key on a phone that has it.

The app's own preview check finds script errors only. Both faults of this take went past it: a world that drew black, and a score display that never showed. Play every build before the next request.

## What it cost

[`cost.py`](cost.py) reads the tokens of every answer from the app's files and turns them into a share of an OpenDesign Go week. The price basis is inferred; the file says how.

## The cut

```bash
python watch.py GAME COPY expressa                       # a copy that bot.js can read
node play.js COPY pt-hero-tall.mp4 --bot bot.js --fps 60 --seed 2 --skip 8 --seconds 15 --width 412 --height 732
node play.js COPY pt-hero.wav --bot bot.js --fps 60 --seed 2 --skip 8 --seconds 15 --width 412 --height 732 --sound yes --stem fx
node play.js card pt-cost-tall.mp4 --seconds 20 --fps 60 --width 412 --height 732      # needs card/cost.js
python voice.py READING.mp3 WORDS.json VOICE/pt hook trip ask …
python cut.py runner.json pt tall OUT.mp4 --voice VOICE --take TAKE --plays PLAYS --music MUSIC.wav
```

`card/cost.js` holds `window.COST = {lang, game, pct, runs, rows, many, models: [{name, tokens, minutes, pct}]}`, with `rows` and `many` the seconds at which those parts come in. The wide frame is `--width 960 --height 540 --scale 2`.

Record the sounds while nothing else is running: they keep the pace of a real clock, and `play.js` says how late a run got. More than about 150 ms is heard. The same seed gives the same run in both frames, so one `pt-hero.wav` serves both; when a run does differ, `pt-hero-wide.wav` is used for the wide one.

Say with the video that the phone runs in a cloud sandbox and is driven by a script, that waiting is sped up, that the smooth gameplay is the same game files played in a browser by an automated player, and that the voice is AI generated.

## The game on its own

`python pack.py GAME OUT` makes a copy that plays with no network: three.js and the Google Fonts letters go into `vendor/`, and the model's test files stay out. It is what goes into a game's own repository and its Android app.
