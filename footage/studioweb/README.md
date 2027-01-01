# Open Design Studio in the browser

A narrated tour of [Open Design Studio](https://open-design.ai/studio/agent), in Portuguese and English. First cut on 2026-12-31.

| Step | Command |
| --- | --- |
| Film one scene | `node film.js SCENE OUT_DIR`, with SCENE one of `home system model templates dashboard community game motion` |
| Split the narration into one file per line | [`opdgames/voice.py`](../opdgames/voice.py), reading `lines.json` from here |
| Cut the film | `python3 ../opdgames/edit.py pt OUT.mp4 --kit . --media DIR --voice DIR --frame portrait` |

`film.js` films what the Studio shows without an account, with a drawn pointer. Sending a request opens the sign-in window, which has a human check, and a browser in the cloud does not get past it. So the video shows a real build in OPD Code instead, on the phone.

Film from a machine that can load pictures from `r.open-design.ai`. Where they are refused, the template cards stay empty. `PW` names another copy of Playwright.

The Studio changes often: scenes find buttons by their text, and `story.json` holds the seconds of the takes of that day.
