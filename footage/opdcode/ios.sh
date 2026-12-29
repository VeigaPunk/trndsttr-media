#!/bin/bash
# Films OPD Code in an iPhone simulator.   ios.sh BUILD.tar OUT LANG TEST...
# BUILD.tar comes from ios-build.sh, a TEST is a function of Film.swift. Needs a Mac with Xcode and the key in OPD_AMR_KEY.
set -u
build=$1 out=$2 lang=$3
shift 3
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$out/shots" "$out/rec"
out=$(cd "$out" && pwd)
[ -n "${OPD_AMR_KEY:-}" ] || { echo "OPD_AMR_KEY is not set: add it as a repository secret"; exit 1; }
products=$(mktemp -d)
tar -C "$products" -xf "$build"
say() { python3 -c 'import json,sys; p=json.load(open(sys.argv[1])); print(p[sys.argv[2]][sys.argv[3]])' "$here/plan.json" "$1" "$2"; }
export TEST_RUNNER_SHOTS_DIR=$out/shots TEST_RUNNER_REC_DIR=$out/rec TEST_RUNNER_OPD_AMR_KEY=$OPD_AMR_KEY
export TEST_RUNNER_GAME="$(say "$lang" game)" TEST_RUNNER_CODE="$(say "$lang" code)" TEST_RUNNER_KIMI="$(say models kimi)" TEST_RUNNER_DEEPSEEK="$(say models deepseek)"
[ "$lang" = pt ] && export TEST_RUNNER_NOBODY="Decida você, com bom gosto." || export TEST_RUNNER_NOBODY="You decide, with good taste."
udid=$(xcrun simctl list devices available -j | python3 -c '
import json, re, sys
found = [(tuple(map(int, re.findall(r"\d+", runtime.split("iOS-")[-1]))), d["udid"])
         for runtime, devices in json.load(sys.stdin)["devices"].items() if "iOS-" in runtime
         for d in devices if re.fullmatch(r"iPhone \d+", d["name"])]
print(max(found)[1])')
xcrun simctl bootstatus "$udid" -b > /dev/null
xcrun simctl spawn "$udid" defaults write com.apple.keyboard.preferences DidShowContinuousPathIntroduction -bool true
xcrun simctl status_bar "$udid" override --time 9:41 --batteryState charged --batteryLevel 100 --wifiBars 3 --cellularMode notSupported
python3 "$here/recorder.py" "$udid" "$out/rec" &
recorder=$!
only=(-only-testing:OpdCodeUITests/OpdCodeUITests/test1Key)
for t in "$@"; do only+=("-only-testing:OpdCodeUITests/OpdCodeUITests/$t"); done
xcodebuild test-without-building -xctestrun "$(ls "$products"/*.xctestrun | head -1)" -destination "id=$udid" "${only[@]}" \
  -collect-test-diagnostics never -parallel-testing-enabled NO > "$out/xcodebuild.log" 2>&1
filmed=$?
kill -TERM $recorder; wait $recorder
grep -E 'Test Case|error:|\*\* TEST|Executed' "$out/xcodebuild.log" | sed "s/${OPD_AMR_KEY}/[key]/g"
python3 "$here/tell.py" "$([ $filmed = 0 ] && echo success || echo failure)" "$([ $filmed = 0 ] && echo filmed || echo 'a scene is missing')"
python3 - "$out" <<'PY'
import os, pathlib, sys
key = os.environ["OPD_AMR_KEY"].encode()
for f in pathlib.Path(sys.argv[1]).rglob("*"):
    if f.suffix in (".log", ".txt", ".tsv"):
        f.write_bytes(f.read_bytes().replace(key, b"[key]"))
PY
bash "$here/lock.sh" "$out"
exit $filmed
