# mux.sh LANG [tall]: join parts, add the voice, music and loudness
set -e; cd /tmp/site/tut; n=$1${2:+-tall}
P="part0 part1 part2 part3"; [ -f o/$n-part0.mp4 ] || P="q0 part2 part3"; [ $1 = pt ] && P="${P/part2 part3/q1}"
for i in $P part4 part5 part6 part7; do echo "file '$PWD/o/$n-$i.mp4'"; done > o/$n.txt
ffmpeg -v error -y -f concat -safe 0 -i o/$n.txt -c copy o/$n-silent.mp4
python3 - $1 $n <<'P'
import json,subprocess,sys
l,n=sys.argv[1:];d=json.load(open(l+'.json'));tot=d[-1]['at']+d[-1]['len']
a=['ffmpeg','-v','error','-y','-i',f'o/{n}-silent.mp4','-stream_loop','-1','-i','music.wav'];f=''
for i,s in enumerate(d):
    a+=['-i',f'a/{l}{i+1:02d}.mp3'];ms=int((s['at']+.15)*1000);f+=f'[{i+2}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={ms}:all=1[v{i}];'
f+=''.join(f'[v{i}]' for i in range(len(d)))+f'amix=inputs={len(d)}:normalize=0:duration=longest,apad=whole_dur={tot},asplit[v][k];[1:a]aresample=48000,atrim=0:{tot},volume=0.35,afade=t=out:st={tot-1.5}:d=1.5[m];[m][k]sidechaincompress=threshold=0.03:ratio=6:attack=40:release=500[md];[v][md]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]'
subprocess.run(a+['-filter_complex',f,'-map','0:v','-map','[a]','-t',str(tot),'-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart',f'o/{n}.mp4'],check=True)
P
