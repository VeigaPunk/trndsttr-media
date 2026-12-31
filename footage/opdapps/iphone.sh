#!/bin/bash
# Builds the IPA of a wrapped site and films the app in an iPhone simulator, in each language of "film" in configs/APP.json.
#   iphone.sh APP_DIR OUT      needs a Mac with Xcode. The build is unsigned; package-ipa.sh signs it ad hoc.
set -uo pipefail
dir=$(cd "$1" && pwd); plan=$(cd "$(dirname "$0")" && pwd)/configs/$(basename "$dir").json; mkdir -p "$2"; out=$(cd "$2" && pwd)
cd "$dir/ios"
name=$(sed -n 's/^name: //p' project.yml); version=$(sed -n 's/.*MARKETING_VERSION: "\(.*\)"/\1/p' project.yml); label=$(/usr/libexec/PlistBuddy -c 'Print CFBundleDisplayName' App/Info.plist)
stamp() { while IFS= read -r line; do printf '%s\t%s\n' "$(python3 -c 'import time; print(f"{time.time():.2f}")')" "$line"; done; }
zip=$(mktemp -d)/xcodegen.zip
curl -fsSL --retry 3 -o "$zip" https://github.com/yonaskolb/XcodeGen/releases/download/2.49.0/xcodegen.zip
echo "ae5598b33a19ad1e23e775d6648f97375c3529c970905f489358a21055b65e53  $zip" | shasum -a 256 -c - || exit 1
unzip -q -o "$zip" -d "$(dirname "$zip")"
{
  echo "\$ tools/bundle-web.sh"; bash tools/bundle-web.sh
  echo "\$ xcodegen generate"; "$(dirname "$zip")/xcodegen/bin/xcodegen" generate
  echo "\$ xcodebuild -configuration Release -sdk iphoneos"
  xcodebuild build -project "$name.xcodeproj" -scheme "$name" -configuration Release -sdk iphoneos -derivedDataPath build/dd CODE_SIGNING_ALLOWED=NO 2>&1 | grep -E '^(CompileSwift|SwiftCompile|SwiftDriver|CompileAssetCatalog|CpResource|Ld|ProcessInfoPlist|Validate|\*\*)|error:|warning:' | sed -E "s#$dir/##g; s#/Users/[^ ]*/build/dd/#…/#g" | cut -c1-160
  echo "\$ tools/package-ipa.sh $name.app"; bash tools/package-ipa.sh "build/dd/Build/Products/Release-iphoneos/$name.app" "$out/$name-$version.ipa"
} 2>&1 | stamp | tee "$out/build.tsv" | cut -f2-
[ -f "$out/$name-$version.ipa" ] || exit 1
udid=$(xcrun simctl list devices available -j | python3 -c '
import json, re, sys
found = [(tuple(map(int, re.findall(r"\d+", runtime.split("iOS-")[-1]))), len(d["name"]), d["name"], d["udid"])
         for runtime, devices in json.load(sys.stdin)["devices"].items() if "iOS-" in runtime
         for d in devices if re.fullmatch(r"iPhone \d+ Pro", d["name"])]
print(max(found)[3])')
xcrun simctl bootstatus "$udid" -b > /dev/null
xcrun simctl status_bar "$udid" override --time 9:41 --batteryState charged --batteryLevel 100 --wifiBars 3 --cellularMode notSupported
xcodebuild build-for-testing -project "$name.xcodeproj" -scheme "$name" -destination "id=$udid" -derivedDataPath build/dd -quiet || exit 1
failed=0
for lang in $(python3 -c 'import json, sys; print(*json.load(open(sys.argv[1]))["film"])' "$plan"); do
  mkdir -p "$out/shots-$lang"
  xcrun simctl uninstall "$udid" "$(sed -n 's/.*PRODUCT_BUNDLE_IDENTIFIER: \(.*\)/\1/p' project.yml | head -1)" 2> /dev/null
  rm -f "$out/rec.log"
  xcrun simctl io "$udid" recordVideo --codec=h264 --force "$out/iphone-$lang.mp4" 2> "$out/rec.log" &
  recorder=$!
  until grep -qi started "$out/rec.log"; do sleep 0.2; done
  python3 -c 'import time; print(f"FILM\t{time.time():.2f}\trec")' > "$out/marks-$lang.tsv"
  TEST_RUNNER_SHOTS_DIR=$out/shots-$lang TEST_RUNNER_APP_NAME=$label TEST_RUNNER_STEPS=$(python3 -c 'import json, sys; print("\n".join(json.load(open(sys.argv[1]))["film"][sys.argv[2]]))' "$plan" "$lang") \
    xcodebuild test-without-building -project "$name.xcodeproj" -scheme "$name" -destination "id=$udid" -derivedDataPath build/dd -collect-test-diagnostics never -parallel-testing-enabled NO > "$out/test-$lang.log" 2>&1 || failed=1
  kill -INT $recorder; wait $recorder
  grep '^FILM' "$out/test-$lang.log" >> "$out/marks-$lang.tsv"
  grep -E 'error:|\*\* TEST|Executed' "$out/test-$lang.log" | sort -u | head
done
exit $failed
