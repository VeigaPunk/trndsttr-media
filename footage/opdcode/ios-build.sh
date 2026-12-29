#!/bin/bash
# Builds OPD Code and its filming script for the iPhone simulator, once for all scenes.   ios-build.sh OPD_CHECKOUT OUT.tar
# Needs a Mac with Xcode and a JDK 21 in JAVA_HOME.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
out=$(cd "$(dirname "$2")" && pwd)/$(basename "$2")
cp "$here/Film.swift" "$1/ios/UITests/Code/OpdCodeUITests.swift"
cd "$1/ios"
bash tools/build-kit.sh code simulator
zip=$(mktemp -d)/xcodegen.zip
curl -fsSL --retry 3 -o "$zip" https://github.com/yonaskolb/XcodeGen/releases/download/2.49.0/xcodegen.zip
echo "ae5598b33a19ad1e23e775d6648f97375c3529c970905f489358a21055b65e53  $zip" | shasum -a 256 -c -
unzip -q -o "$zip" -d "$(dirname "$zip")"
"$(dirname "$zip")/xcodegen/bin/xcodegen" generate
xcodebuild build-for-testing -project Opd.xcodeproj -scheme OpdCode -destination 'generic/platform=iOS Simulator' -derivedDataPath build/dd -quiet
tar -C build/dd/Build/Products -cf "$out" .
