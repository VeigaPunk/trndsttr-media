# Two apps with websites, made on a phone

Films OPD Code while an Open Design Go subscription makes two apps, turns each result into a website, an APK and an IPA, and cuts everything into one narrated film in Portuguese and English. First used for Forno Miúdo (a restaurant) and Ateliê Nácar (a hair and nail studio) on 2026-12-31. A second film adds what Claude Fable changed in a review afterwards.

| Step | Command |
| --- | --- |
| Make the salon's photos in OPD Studio, filmed | `studio.sh photos.json NAME...` in a [Vercel Sandbox](../SANDBOX.md). `photos.json` has a price limit |
| Film the prototype | `FILM_PLAN=forno.json` with [`opdcode/film.py`](../opdcode/film.py), scene `runner`. `"effort"` in the plan sets the level the app asks each model for |
| Film a polish pass in the same chat | [`opdgames/go-on.sh`](../opdgames/go-on.sh) `OUT LANG art`, then `feel` and `final` |
| Film the code while a build runs | `peek.py OUT NAME SECONDS FILE` |
| Make the result ready to release | `offline.py SITE apps/NAME`, then `wrap.py configs/NAME.json apps/NAME` |
| Build the APK | `android.sh apps/NAME OUT`. It is unsigned; `--phone APK` signs a copy for the filming phone only |
| Build the IPA and film the iPhone app | `iphone.sh apps/NAME OUT`, run by [`opdapps.yml`](../../.github/workflows/opdapps.yml) on a Mac |
| Film a website, or an app in the browser | `node web.js URL|DIR OUT.mp4 STEPS.json` |
| Film a before and after | `compare.sh APP STEPS OLD_COMMIT NEW_COMMIT OUT_DIR WIDTH LANG...` |
| Cut the film | `python film/build.py film/story.json pt wide OUT.mp4 --takes DIR --voice DIR --music FILE` |
| Make the covers | `node film/cover.js FORNO_SHOT NACAR_SHOT OUT_DIR LANG...` |

`lines.json` holds the narration. `film/story.json` says what each line shows, and `film/story-polish.json` does it for the second film; a part can start at a spoken word, so one story serves both languages. New takes need new times.

The effort setting needs OPD Code 0.4.0 or newer.

The finished apps are in `apps/`. Vercel serves them from there: [forno-miudo.vercel.app](https://forno-miudo.vercel.app) and [atelie-nacar.vercel.app](https://atelie-nacar.vercel.app). The signed APK and the IPA of each app are in its `get/` folder; no signing key is in this repository.
