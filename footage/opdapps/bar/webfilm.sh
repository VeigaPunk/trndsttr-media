#!/bin/bash
# webfilm.sh SITE_DIR PREFIX OUT   films the site (wide and phone) and the app (phone) in pt and en as OUT/PREFIX-{site,phone,app}-LANG.mp4.
# Each .log beside a clip keeps the marks that resolve.py turns into the story's clip times.
D=$1; P=$2; O=$3; here=$(cd "$(dirname "$0")" && pwd); S=$here/steps; W=$here/../web.js; export NODE_PATH=$(npm root -g); mkdir -p "$O"
for l in pt en; do L=$([ $l = pt ] && echo pt-BR || echo en-US)
  node "$W" "$D" "$O/$P-site-$l.mp4" "$S/site-$l.json" --lang $L > "$O/$P-site-$l.log" 2>&1 &
  node "$W" "$D" "$O/$P-phone-$l.mp4" "$S/site-$l.json" --phone yes --width 412 --height 892 --lang $L > "$O/$P-phone-$l.log" 2>&1 &
  node "$W" "$D" "$O/$P-app-$l.mp4" "$S/app-$l.json" --phone yes --width 412 --height 892 --lang $L > "$O/$P-app-$l.log" 2>&1 &
done; wait
tail -n 2 "$O"/$P-*.log
