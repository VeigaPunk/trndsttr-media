#!/usr/bin/env bash
# Copies the site into ios/Web/, which the app bundles: the same git-tracked files that the Android app bundles
# (android/app/build.gradle.kts, webPaths). ios/Web/ is generated and not tracked: the pages are only ever edited at the root.
set -euo pipefail
cd "$(dirname "$0")/../.."
rm -rf ios/Web; mkdir -p ios/Web
git ls-files -z --cached -- . ':!android' ':!ios' ':!.github' ':!*.md' ':!vercel.json' ':!.vercelignore' ':!get' ':!.gitignore' |
  while IFS= read -r -d '' f; do
    mkdir -p "ios/Web/$(dirname "$f")"
    cp "$f" "ios/Web/$f"
  done
[ -f "ios/Web/app/index.html" ] || { echo "app/index.html is not tracked" >&2; exit 1; }
echo "bundled $(find ios/Web -type f | wc -l | tr -d ' ') web files"
