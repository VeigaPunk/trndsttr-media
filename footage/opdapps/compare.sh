#!/bin/bash
# Film the same taps in two versions of an app, for a before and after.
# compare.sh APP STEPS OLD_COMMIT NEW_COMMIT OUT_DIR WIDTH LANG...      STEPS is a name in compare/, WIDTH is 390 (phone) or 1400 (computer)
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); repo=$(git -C "$here" rev-parse --show-toplevel)
app=$1 steps=$2 old=$3 new=$4 out=$5 width=$6; shift 6
export NODE_PATH=${NODE_PATH:-$(npm root -g)}
size=(--width "$width" --height 788); name=$steps-wide
[ "$width" = 390 ] && size=(--width 390 --height 844 --phone yes) && name=$steps
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT; mkdir -p "$out"
for side in "before $old" "after $new"; do
  read -r when commit <<< "$side"; mkdir "$work/$when"
  git -C "$repo" archive "$commit" "footage/opdapps/apps/$app" | tar -x -C "$work/$when"
  for lang in "$@"; do
    # The clock is fixed, so both versions show the same day and hour.
    node "$here/web.js" "$work/$when/footage/opdapps/apps/$app" "$out/$name-$when-$lang.mp4" "$here/compare/$steps.json" "${size[@]}" \
      --lang "$([ "$lang" = pt ] && echo pt-BR || echo en-US)" --at "${AT:-2026-12-30T19:06:00}"
  done
done
