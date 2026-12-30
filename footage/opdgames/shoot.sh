#!/bin/bash
# Plays the finished games for the film, a few takes at a time, and records their sound (the same in both languages).
#   NODE_PATH=$(npm root -g) shoot.sh poeira|feira GAME_DIR OUT_DIR [TAKE...]     makes OUT_DIR/<game>-<take>-<pt|en>.mp4
set -u
here=$(cd "$(dirname "$0")" && pwd)
game=$1 dir=$2 out=$3; shift 3
declare -A takes seconds
if [ "$game" = poeira ]; then
  takes=([title]="TITLE=6" [day]="STAGE=1 PROG=0.06" [sun]="STAGE=5 PROG=0.55" [dust]="STAGE=6 PROG=0.36" [night]="STAGE=7 PROG=0.7" [rain]="STAGE=4 PROG=0.86" [home]="STAGE=2 PROG=0.965")
  seconds=([title]=5 [day]=9 [sun]=9 [dust]=9 [night]=9 [rain]=9 [home]=12)
else
  takes=([menu]="MENU=5" [vendors]="SETUP=6" [crate]="MODE=crate ARENA=0 VENDOR=0" [storm]="MODE=storm ARENA=1 VENDOR=5" [rain]="MODE=crate ARENA=2 VENDOR=4")
  seconds=([menu]=4 [vendors]=6 [crate]=33 [storm]=16 [rain]=14)
fi
mkdir -p "$out"
[ $# -gt 0 ] || set -- "${!takes[@]}"
for take; do for lang in pt en; do
  echo "env GAME_LANG=$lang ${takes[$take]} node $here/../opdcode/play.js $dir $out/$game-$take-$lang.mp4 --bot $here/bot-$game.js --height 732 --seconds ${seconds[$take]} --skip ${SKIP:-0} --lang $([ $lang = pt ] && echo pt-BR || echo en-US)"
  [ $lang = pt ] && echo "env GAME_LANG=$lang ${takes[$take]} node $here/../opdcode/play.js $dir $out/$game-$take-$lang.wav --sound yes --bot $here/bot-$game.js --height 732 --seconds ${seconds[$take]} --skip ${SKIP:-0} --lang pt-BR"
done; done | xargs -P "${JOBS:-3}" -I{} bash -c '{} > /dev/null 2>&1 || echo "failed: {}"'
for sound in "$out/$game"-*-pt.wav; do ln -sf "$(basename "$sound")" "${sound/-pt.wav/-en.wav}"; done
