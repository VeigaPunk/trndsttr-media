#!/usr/bin/env bash
# Upload dry-runs only: never passes --execute or --yes.
set -u
cd /home/vgpnk/Projects/ytchan
export TMPDIR=/home/vgpnk/Projects/ytchan/work/lunar-spellcast/tmp/prod
OUT=out/lunar-spellcast
WRAP=$TMPDIR/logs/dryrun
mkdir -p "$WRAP"

run_one() {
  local p="$1" surface="$2" outfile="$3"; shift 3
  local raw="$WRAP/${p}-${surface}.stdout.json" err="$WRAP/${p}-${surface}.stderr.log"
  PYTHONPATH=src .venv/bin/python -m trndsttr_media upload "$@" > "$raw" 2> "$err"
  local ec=$?
  python3 - "$p" "$surface" "$ec" "$raw" "$outfile" "$OUT" <<'PY'
import json, sys, pathlib
p, surface, ec, raw, outfile, root = sys.argv[1:]
result = json.loads(pathlib.Path(raw).read_text())
wrap = {
    "kind": "media-upload-dryrun",
    "schema_version": 1,
    "platform": p,
    "surface": surface,
    "dry_run": True,
    "executed": False,
    "exit_code": int(ec),
    "result": result,
}
pathlib.Path(outfile).write_text(json.dumps(wrap, indent=2) + "\n", encoding="utf-8")
print(p, surface, "exit=" + ec, result.get("code"), result.get("success"))
PY
}

for p in youtube vimeo tiktok x pornhub; do
  video="$OUT/deliverables/$p/video/lunar-spellcast-$p.mp4"
  meta="$OUT/deliverables/$p/metadata/$p.metadata.json"
  title=$(jq -r .title "$meta")
  case "$p" in
    youtube)
      run_one "$p" "api" "$OUT/reports/$p/upload-api-dryrun.json" api --platform youtube --file "$video" --title "$title" --privacy private --metadata-file "$meta" --synthetic-media true --ack-disclosure
      ;;
    vimeo)
      run_one "$p" "api" "$OUT/reports/$p/upload-api-dryrun.json" api --platform vimeo --file "$video" --title "$title" --privacy nobody --metadata-file "$meta" --ack-disclosure
      ;;
    *)
      run_one "$p" "api" "$OUT/reports/$p/upload-api-dryrun.json" api --platform "$p" --file "$video" --title "$title" --metadata-file "$meta" --ack-disclosure
      ;;
  esac
  if [ "$p" = "pornhub" ]; then
    run_one "$p" "webbridge-attach" "$OUT/reports/$p/upload-webbridge-attach-dryrun.json" webbridge attach --platform "$p" --file "$video" --metadata-file "$meta" --ack-disclosure --entry-url "https://www.pornhub.com/upload"
    run_one "$p" "agent-browser-attach" "$OUT/reports/$p/upload-agent-browser-attach-dryrun.json" agent-browser attach --platform "$p" --file "$video" --metadata-file "$meta" --ack-disclosure --entry-url "https://www.pornhub.com/upload"
  else
    run_one "$p" "webbridge-attach" "$OUT/reports/$p/upload-webbridge-attach-dryrun.json" webbridge attach --platform "$p" --file "$video" --metadata-file "$meta" --ack-disclosure
    run_one "$p" "agent-browser-attach" "$OUT/reports/$p/upload-agent-browser-attach-dryrun.json" agent-browser attach --platform "$p" --file "$video" --metadata-file "$meta" --ack-disclosure
  fi
done
