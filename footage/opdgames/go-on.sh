#!/bin/bash
# Goes on filming in the chat that is open on the phone, once the model has nothing left to do.
#   FILM_PLAN=plan.json go-on.sh OUT LANG SCENE...     the log goes to /tmp/film.log, the project files to OUT/../v
set -u
here=$(cd "$(dirname "$0")" && pwd)
out=$1; shift
files() { sudo -n tar -C "/proc/$(pgrep -xo com.opdcode)/root/data/data/com.opdcode/files" --exclude='*key*' -czf - projects > "$out/../v/$1.tgz"; }
mkdir -p "$out" "$out/../v"
python3 "$here/patience.py" --wait >> /tmp/patience.log 2>&1
files "before-$2"
FILM_GO_ON=1 python3 "$here/../opdcode/film.py" "$out" "$@" >> /tmp/film.log 2>&1 &
sleep 4
python3 "$here/patience.py" >> /tmp/patience.log 2>&1 &
wait
files after
echo "went on to the end" >> /tmp/film.log
