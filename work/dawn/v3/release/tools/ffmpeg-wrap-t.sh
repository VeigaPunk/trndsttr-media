#!/bin/bash
# ffmpeg pass-through for `media release --ffmpeg`. For static-cover wrap renders
# (-loop 1 ... -shortest) without an explicit -t, it pins the output duration to the
# audio input's probed duration: on ffmpeg n9 `-shortest` alone lets the looped still
# overshoot by ~1.7-2.6 s and the release verifier (|dur - planned| <= 0.1 s) fails.
# Every other invocation is passed through unchanged.
args=("$@")
if [[ " ${args[*]} " == *" -loop 1 "* && " ${args[*]} " == *" -shortest "* && " ${args[*]} " != *" -t "* ]]; then
  audio=""; n=0
  for ((i=0;i<${#args[@]};i++)); do
    if [[ ${args[$i]} == -i ]]; then n=$((n+1)); [[ $n == 2 ]] && audio=${args[$((i+1))]}; fi
  done
  dur=$(ffprobe -v error -select_streams a:0 -show_entries format=duration -of default=nw=1:nk=1 "$audio")
  out=${args[-1]}; unset 'args[-1]'
  exec ffmpeg "${args[@]}" -t "$dur" "$out"
fi
exec ffmpeg "$@"
