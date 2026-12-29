cut(){ # cut OUT SRC start,end,speed ... : 30 fps jpg frames at 720 px wide
local o=$1 s=$2 f="" n=0 c="" lo=99999 hi=0; shift 2
for r in "$@"; do IFS=, read a b v <<<"$r"; lo=$(python3 -c "print(min($lo,$a))"); hi=$(python3 -c "print(max($hi,$b))"); f+="[v$n]trim=$a:$b,setpts=(PTS-STARTPTS)/$v[c$n];"; c+="[c$n]"; n=$((n+1)); done
local sp; sp="[0:v]trim=$(python3 -c "print(max(0,$lo-45))"):$hi,fps=60:start_time=$lo,scale=720:-2,split=$n"; for i in $(seq 0 $((n-1))); do sp+="[v$i]"; done
rm -rf f/$o; mkdir -p f/$o; ffmpeg -v error -y -i $s -filter_complex "$sp;$f${c}concat=n=$n,fps=30[o]" -map '[o]' -q:v 2 f/$o/%04d.jpg; echo $o $(ls f/$o | wc -l); }
