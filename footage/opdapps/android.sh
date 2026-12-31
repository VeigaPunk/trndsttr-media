#!/bin/bash
# Builds the release APK of a wrapped site and keeps the log with the time of every line, for the film.
#   android.sh APP_DIR OUT      needs ANDROID_HOME, and the files of the site added to git. The APK is unsigned: the owner's key is not here.
#   android.sh --phone APK      signs a copy with a key made on the spot, so that a filming phone installs it. Never release that copy.
set -uo pipefail
tools=$(ls -d "$ANDROID_HOME"/build-tools/* | sort -V | tail -1)
if [ "$1" = --phone ]; then
  key=$(mktemp -d)/film.jks
  keytool -genkeypair -keystore "$key" -storepass filming -alias film -keyalg RSA -keysize 2048 -validity 30 -dname CN=filming 2> /dev/null
  "$tools/apksigner" sign --ks "$key" --ks-pass pass:filming --out "${2%.apk}-phone.apk" "$2"; rm -f "$key"
  exit
fi
dir=$(cd "$1" && pwd); mkdir -p "$2"; out=$(cd "$2" && pwd)
name=$(sed -n 's/^name: //p' "$dir/ios/project.yml")
stamp() { while IFS= read -r line; do printf '%s\t%s\n' "$(date +%s.%2N)" "$line"; done; }
cd "$dir/android"
{
  echo "\$ ./gradlew clean assembleRelease"
  ./gradlew --console=plain --no-build-cache clean assembleRelease 2>&1 | grep --line-buffered -E '^> Task|^Bundled|^BUILD|FAILED|error:' | sed -u "s#$dir#.#g"
  cp app/build/outputs/apk/release/app-release-unsigned.apk "$out/$name-unsigned.apk"
  "$tools/zipalign" -c 4 "$out/$name-unsigned.apk" && echo "apk: $name.apk, $(du -k "$out/$name-unsigned.apk" | cut -f1) KB, $("$tools/aapt2" dump badging "$out/$name-unsigned.apk" | sed -n "s/^package: name='\([^']*\)'.*versionName='\([^']*\)'.*/\1 \2/p")"
} | stamp | tee "$out/android.tsv" | cut -f2-
[ -s "$out/$name-unsigned.apk" ] && ! grep -q FAILED "$out/android.tsv"
