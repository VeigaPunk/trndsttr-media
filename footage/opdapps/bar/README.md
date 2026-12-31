# Bar Quinto Risco: a story film

One more site and app made with the kit in this folder, told as a first-person story in Portuguese and English. The bar and its owner are fictional, and every shot of the film says so.

| Step | Command |
| --- | --- |
| Film the prototype and the three polish passes | `FILM_PLAN=bar.json` with `opdcode/film.py` (scene `runner`), then `opdgames/go-on.sh OUT pt art`, `feel` and `final` |
| Check a build before filming it | `node bar/snap.js SITE OUT/PREFIX`, `node bar/order.js SITE OUT/PREFIX`, `node bar/close.js SITE OUT/PREFIX` |
| Film the site and the app in both languages | `bar/webfilm.sh SITE bar TAKES/web`; the prototype with `steps/ds-app.json` and `steps/ds-app-en.json` |
| Film the Android app on the filming phone | `python bar/ship.py OUT.mp4 PHONE.apk`, after `android.sh --phone` |
| Turn the marks of the web takes into clip times | `python bar/resolve.py film/bar-story.json LANG TAKES OUT.json` |
| Cut the film | `python film/build.py OUT.json LANG wide\|tall OUT.mp4 --takes TAKES --voice DIR --music FILE` |

`bar-lines.json` holds the narration, `configs/bar-quinto-risco.json` the app's name, colours and icon, `apps/bar-quinto-risco` the finished site with its Android and iPhone wrappers, and `unsigned/` the APK that waits for the owner's key.

`ship.py` taps by position, for a 1080 by 2400 phone: a WebView does not tell the phone what its page says.

One line of the site is not Kimi's: `flex: none` on the menu links in `css/base.css`. The last pass gave the links a minimum width for fingers, and with it they shrank into each other on a phone. `bar/cover.js` draws the covers.
