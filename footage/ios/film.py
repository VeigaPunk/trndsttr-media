"""Film an iOS app while its repository's own simulator tests use it.

python3 film.py REPO_DIR OUT_DIR   (on a Mac with Xcode)

Runs the shell steps of the repository's .github/workflows/ios.yml, without the device build and the uploads,
and records the screen of whichever simulator is booted. A step that fails does not stop the filming.
"""
import json
import os
import re
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

SKIP = re.compile(r"build the ipa|for iphone and package|build device|build for device|package|check the ipa|verify ipa"
                  r"|diagnostics|smoke|upload|export|zip test|unit tests|core and the torrent|engine tests|own tests"
                  r"|page reported|screenshots upright|collect|list downloaded|for iphones$|test the core$", re.I)


def record(out, stop):
    take = 0
    while not stop.is_set():
        listed = subprocess.run(["xcrun", "simctl", "list", "devices", "booted", "-j"], capture_output=True, text=True)
        try:
            booted = [d["udid"] for group in json.loads(listed.stdout)["devices"].values() for d in group]
        except (ValueError, KeyError):
            booted = []
        if not booted:
            time.sleep(1)
            continue
        udid = booted[0]
        subprocess.run(["xcrun", "simctl", "bootstatus", udid], capture_output=True)
        subprocess.run(["xcrun", "simctl", "status_bar", udid, "override", "--time", "9:41", "--batteryState", "charged",
                        "--batteryLevel", "100", "--wifiBars", "3", "--cellularBars", "4"], capture_output=True)
        take += 1
        camera = subprocess.Popen(["xcrun", "simctl", "io", udid, "recordVideo", "--codec", "h264", "--force",
                                   str(out / f"take-{take}.mov")])
        while camera.poll() is None and not stop.is_set():
            time.sleep(0.5)
        if camera.poll() is None:
            camera.send_signal(signal.SIGINT)
            camera.wait(120)
        time.sleep(1)


def pairs(path):
    found, lines = {}, iter(path.read_text().splitlines())
    for line in lines:
        if "<<" in line and "=" not in line.split("<<")[0]:
            key, end = line.split("<<", 1)
            body = []
            for inner in lines:
                if inner == end:
                    break
                body.append(inner)
            found[key] = "\n".join(body)
        elif "=" in line:
            key, value = line.split("=", 1)
            found[key] = value
    return found


def main():
    repo, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    temp = Path(os.environ["RUNNER_TEMP"])
    flow = json.loads(subprocess.run(
        ["ruby", "-ryaml", "-rjson", "-e", "puts JSON.dump(YAML.load(STDIN.read, aliases: true))"],
        input=(repo / ".github/workflows/ios.yml").read_text(), capture_output=True, text=True, check=True).stdout)
    job = next(j for j in flow["jobs"].values() if str(j["runs-on"]).startswith("macos"))
    env = dict(os.environ, GITHUB_WORKSPACE=str(repo))
    files = {}
    for name in ("GITHUB_ENV", "GITHUB_PATH", "GITHUB_OUTPUT", "GITHUB_STEP_SUMMARY"):
        files[name] = temp / f"film-{name}"
        env[name] = str(files[name])

    def fill(text):
        def value(match):
            key = match[1].strip()
            if key.startswith("env."):
                return env.get(key[4:], "")
            return {"runner.temp": str(temp), "github.workspace": str(repo)}.get(key, "")
        return re.sub(r"\$\{\{(.*?)\}\}", value, str(text))

    for scope in (flow, job):
        for key, value in (scope.get("env") or {}).items():
            env[key] = fill(value)
    base = ((job.get("defaults") or flow.get("defaults") or {}).get("run") or {}).get("working-directory", ".")
    stop = threading.Event()
    camera = threading.Thread(target=record, args=(out, stop))
    camera.start()
    try:
        for step in job["steps"]:
            name = step.get("name", "")
            if "run" not in step or SKIP.search(name):
                print("--- skip", name or step.get("uses"), flush=True)
                continue
            for path in files.values():
                path.write_text("")
            began = time.time()
            print("--- run", name, flush=True)
            extra = {key: fill(value) for key, value in (step.get("env") or {}).items()}
            script = temp / "film-step.sh"
            script.write_text(fill(step["run"]))
            code = subprocess.run(["bash", "-eo", "pipefail", str(script)], env={**env, **extra},
                                  cwd=repo / fill(step.get("working-directory", base))).returncode
            print(f"--- exit {code} after {time.time() - began:.0f} s: {name}", flush=True)
            env.update(pairs(files["GITHUB_ENV"]))
            env["PATH"] = ":".join([*reversed(files["GITHUB_PATH"].read_text().split()), env["PATH"]])
    finally:
        stop.set()
        camera.join(180)


if __name__ == "__main__":
    main()
