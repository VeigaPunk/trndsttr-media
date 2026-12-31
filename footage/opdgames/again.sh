#!/bin/bash
# Makes a game again from the same requests, word for word, with the effort set in the app.
#   again.sh PLAN LANG EFFORT [SCENE...]    in a Vercel Sandbox, with OPD_AMR_KEY and VIEWER_URL set
# PLAN is poeira or feira. The scenes are runner art feel final. Every minute the project goes to /tmp/kept, so each
# stage can be opened later and the tokens and times read with ../opdcode/cost.py while the film goes on.
set -u
here=$(cd "$(dirname "$0")" && pwd)
plan=$1 lang=$2 level=$3
shift 3
[ $# -gt 0 ] || set -- runner art feel final
python3 - "$here/$plan.json" "$level" > /tmp/plan.json <<'P'
import json
import sys

plan = json.load(open(sys.argv[1], encoding="utf-8"))
plan["effort"] = {name: sys.argv[2] for name in plan["models"].values()}
print(json.dumps(plan, ensure_ascii=False))
P
mkdir -p /tmp/kept
(
  last=
  while sleep 60; do
    root=/proc/$(pgrep -xo com.opdcode)/root/data/data/com.opdcode/files
    sudo -n tar -C "$root" --exclude='*key*' --exclude=versions -cf /tmp/kept/now.tar projects 2>/dev/null || continue
    sum=$(tar -xOf /tmp/kept/now.tar --wildcards '*/chat.json' 2>/dev/null | sha256sum)
    [ "$sum" = "$last" ] && continue
    last=$sum
    gzip -c /tmp/kept/now.tar > "/tmp/kept/$(date -u +%H%M%S).tgz"
  done
) &
keeper=$!
(
  until pgrep -f '^python3 .*opdcode/film\.py' > /dev/null; do sleep 2; done
  exec python3 "$here/patience.py" >> /tmp/patience.log 2>&1
) &
FILM_PLAN=/tmp/plan.json FILM_LIMIT=${FILM_LIMIT:-17000} TAKE_PEM="$here/take.pem" bash "$here/../sandbox.sh" opdcode "$lang" "$@"
status=$?
sleep 65
kill "$keeper"
exit $status
