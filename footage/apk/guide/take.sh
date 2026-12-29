# take.sh RUN: fetch the filmed takes, cut them into frames and note the steps
cd "$(dirname "$0")"; R=repos/VeigaPunk/trndsttr-media/actions
one(){ l=$1; d=take/$l; rm -rf $d f/$l; mkdir -p $d f/$l; id=$(gh api $R/runs/$2/artifacts -q ".artifacts[]|select(.name|startswith(\"apk-$l\"))|.id"); gh api $R/artifacts/$id/zip > $d/a.zip; (cd $d; unzip -qo a.zip); ffmpeg -v error -y -i $d/take.mp4 -vf fps=30,scale=720:-2 -q:v 2 f/$l/%05d.jpg; tr -d '\n ' < $d/events.json; echo; montage $d/*.png -resize 300x -tile 8x -geometry +4+4 take-$l.jpg; }
one en $1 & one pt $1 & wait
python3 - <<'P'
import json,os
c={}
for l in('en','pt'):
  c[l]={'n':len(os.listdir('f/'+l)),'off':0,'site':9,'e':{x[1]:[x[0],*x[2:]] for x in json.load(open(f'take/{l}/events.json'))}}
json.dump(c,open('clips.json','w'));print({l:c[l]['n'] for l in c})
P
