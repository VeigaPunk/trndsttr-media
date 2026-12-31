# Two games and their ads, made on a phone

Films OPD Code while it makes a game, films OPD Studio while it makes the ad, and cuts both into one narrated video in Portuguese and English. First used for Poeira 82 and Feira Furiosa on 2026-12-30.

| Step | Command |
| --- | --- |
| Film the app while it builds the game | `FILM_PLAN=poeira.json` with [`opdcode/film.py`](../opdcode/film.py), in a [Vercel Sandbox](../SANDBOX.md) |
| Keep a long build going, and tap "Continue" | `patience.py` |
| Ask for one more change in the same chat | `go-on.sh OUT LANG final` |
| Film the key art, the music and the ad | `studio.py`, with the plan in `studio.json`. It buys nothing above the limit in the plan |
| Play the finished game, with its sound | `NODE_PATH=$(npm root -g) shoot.sh feira GAME_DIR OUT_DIR` |
| Split the narration into one file per shot | `voice.py` |
| Cut the film | `python3 edit.py pt OUT.mp4 --media DIR --voice DIR --frame portrait` |
| Draw the covers | `cover.js` |

`edit.py` prints when each shot starts, which gives the chapters. `--only ad1 --plain` cuts one ad alone, without the chips that name the model.

`story.json` says which clip each shot shows and from which second, so new takes need new times. `lines.json` holds the narration.

## The same games again, at another effort

The Effort chip came with OPD Code 0.4.0. To compare two levels, repeat the requests word for word and change nothing else.

| Step | Command |
| --- | --- |
| Repeat the plan of a game at one effort | `again.sh`, in a sandbox of its own for each game |
| Ask the model itself how much each level makes it write | `python effort.py MODEL none,low,high,max 4` |
| Read time and tokens of each request from the saved chat | [`opdcode/cost.py`](../opdcode/cost.py) |
| Play the games of the max run | `bot-poeira-max.js`, `bot-feira-max.js` with [`opdcode/play.js`](../opdcode/play.js) |
| Split the narration | `LINES=compare-lines.json python3 voice.py …` |
| Cut the comparison | `python3 edit.py pt OUT.mp4 --story compare.json --media DIR --voice DIR` |
| Draw its covers | `compare-cover.js` |

Open every version on the phone before believing its tests. On 2026-12-31 both first versions of the max run passed the tests they came with, and neither could be started.
