# Film Android kits in a Vercel Sandbox

`sandbox.sh` runs a kit's `host.sh` on the Android 16 phone that Vercel Labs publishes as a [sandbox image](https://vercel.com/docs/sandbox/examples/android). The phone boots in about 5 seconds, needs no emulator, and can be watched live in a browser.

## Which kits can move

| Kit | Vercel Sandbox | Why |
| --- | --- | --- |
| `bloodbrowser` | yes | All six scenes filmed there (`environment_observed`, 2026-12-29) |
| `opdcode` (Android) | yes | The 3D runner was built and filmed there (`environment_observed`, 2026-12-30). It reads `OPD_AMR_KEY` from the project's environment variables, saved as Config: a Secret cannot be read back |
| `opdstudio` (Android) | yes | [`opdgames/studio.py`](opdgames/studio.py) made key art, music and two 30-second ads there (`environment_observed`, 2026-12-30). It needs `OPD_AMR_KEY` too |
| `apk` | no | It films Chrome, and the image has no Chrome or Google Play services |
| `omegag` (Linux) | not tried | It needs Docker inside the sandbox |
| `ios`, `altstore`, `opdcode` (iPhone) | no | The iPhone simulator runs on macOS only |
| `omegag` (Windows) | no | Sandboxes are Linux |

An app needs `arm64-v8a` code, or no native code at all. The phone has no GPU: pages and menus are smoother than on the GitHub emulator, but full-screen canvas games are not smooth. Film the app there, and get smooth gameplay from the same game files with [`opdcode/play.js`](opdcode/play.js), which draws one frame at a time.

## Film a kit

The sandboxes belong to the Vercel project `ytchan-filming`. With the Sandbox CLI, signed in:

```sh
sandbox create --name film --image vercel-labs/sandbox/android:latest --architecture arm64 --region iad1 \
  --vcpus 8 --timeout 30m --non-persistent -p 8080 -p 8090
sandbox exec film -- git clone --depth 1 https://github.com/VeigaPunk/trndsttr-media /tmp/kit
sandbox exec --detach film -- env VIEWER_URL=$(sandbox domain film 8080) bash /tmp/kit/footage/sandbox.sh bloodbrowser
sandbox exec film -- tail -n 20 /tmp/film.log
sandbox rm film
```

An agent with the Vercel connector does the same with `create_sandboxes_v4`, `run_session_command` and `stop_session`. Connector calls end after 60 seconds, so start the filming without `wait` and read `/tmp/film.log`. Do not ask for the logs of a command that is still running, because that call waits for its end.

- Arguments after the kit go to its `host.sh`: `sandbox.sh bloodbrowser search rose` films two scenes. To film faster, give each scene its own sandbox.
- The last line of the log is the path of `take.tar` on port 8090, with its SHA-256. The port is public and the random folder name is the only lock, so download the take and stop the sandbox at once.
- `/tmp/live-url.txt` holds the link to watch the phone. Whoever has it also controls the phone. Give it to the operator only, and never write it in a log, a commit or a pull request.
- Pass `--non-persistent`, or every stop saves a snapshot that is billed.
- Metricool cannot fetch a finished video from port 8090: downloads of 48 MB and more timed out. Upload the file to Buffer (100 MB at most) and give Metricool the address that Buffer returns.

## Figures

All six Blood Browser scenes, same script and same 1080x2400 size (`environment_observed`, 2026-12-29). Motion is the mean frame rate while something moves.

| | GitHub emulator (run 52352553953) | Vercel Sandbox, 8 vCPUs |
| --- | --- | --- |
| Start to finished take | 9 min 48 s | about 6 min 35 s |
| Phone ready | 1 min 25 s after the job started | 4 to 5 s |
| Motion, search and rose | 7 and 8 fps | 28 and 25 fps |
| Motion, amazon and script | 6 and 8 fps | 38 and 22 fps |
| Motion, background and youtube | 6 and 7 fps | 48 and 32 fps |
| Cost | free, the repository is public | about $0.07, from the CPU and memory prices of the day |

Two games, on their first screen: Ash & Laurel gave 5 fps at 1080x2400 and 10 at 720x1600, Boteco Truco 18 and 29. YouTube asks for a sign-in there too.
