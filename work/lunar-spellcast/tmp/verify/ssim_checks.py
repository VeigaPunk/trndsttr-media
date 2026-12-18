import subprocess, json, os, re, sys
BASE='/home/vgpnk/Projects/ytchan'
F=os.path.join(BASE,'work/lunar-spellcast/tmp/verify/frames')
T=os.path.join(BASE,'work/lunar-spellcast/tmp/verify/xforms')
os.makedirs(T, exist_ok=True)

def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)

def ssim(a,b):
    r=run(['ffmpeg','-hide_banner','-nostats','-loglevel','info','-i',a,'-i',b,'-lavfi','[0:v][1:v]ssim','-f','null','-'])
    m=re.search(r'All:([0-9.]+)', r.stderr)
    return float(m.group(1)) if m else None

def yavg(path):
    r=run(['ffmpeg','-hide_banner','-loglevel','error','-i',path,'-vf','signalstats,metadata=print:file=-','-f','null','-'])
    m=re.search(r'lavfi\.signalstats\.YAVG=([0-9.]+)', r.stdout)
    return float(m.group(1)) if m else None

def crop_scale(src,dst):
    r=run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',src,'-vf','crop=1080:608:0:180,scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,setsar=1,format=rgb24','-frames:v','1','-update','1',dst])
    if r.returncode!=0: raise RuntimeError(r.stderr)

def pngify(src,dst,extra_filter=None):
    vf='format=rgb24' if not extra_filter else extra_filter
    r=run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',src,'-vf',vf,'-frames:v','1','-update','1',dst])
    if r.returncode!=0: raise RuntimeError(r.stderr)

def diff_bbox(a,b,thresh=32):
    filt=f"[0:v][1:v]blend=all_mode=difference,format=gray,lut=y='if(gt(val,{thresh}),255,0)',bbox"
    r=run(['ffmpeg','-hide_banner','-nostats','-i',a,'-i',b,'-lavfi',filt,'-f','null','-'])
    m=re.search(r'x1:(\d+) x2:(\d+) y1:(\d+) y2:(\d+)', r.stderr)
    if not m:
        m2=re.search(r'\[Parsed_bbox_0 @ [^\]]+\] (.*)', r.stderr)
        return m2.group(1) if m2 else None
    return {'x1':int(m.group(1)),'x2':int(m.group(2)),'y1':int(m.group(3)),'y2':int(m.group(4))}

res={}

# clean interior frames
clean={'t2':('2','565'),'t100':('100','663'),'t340':('340','903')}
res['clean']={}
for k,(tt,src) in clean.items():
    tt_p=f'{F}/tiktok_t{tt}.png'; yt_p=f'{F}/youtube_t{tt}.png'; src_p=f'{F}/src_{src}.png'
    yt_tt=f'{T}/yt_from_tt_{k}.png'; crop_scale(tt_p,yt_tt)
    src_yt=f'{T}/yt_from_src_{k}.png'; crop_scale(src_p,src_yt)
    res['clean'][k]={
        'tiktok_vs_source_ssim':ssim(tt_p,src_p),
        'youtube_vs_source_cropped_ssim':ssim(yt_p,src_yt),
        'youtube_vs_tiktok_cropped_ssim':ssim(yt_p,yt_tt),
        'tiktok_yavg':yavg(tt_p),'source_yavg':yavg(src_p),'youtube_yavg':yavg(yt_p),
    }

# boundary frames
res['boundary']={}
for lab,tt,src in [('start_t0_src563','0','563'),('end_t346_src909','346','909')]:
    tt_p=f'{F}/tiktok_t{tt}.png'; yt_p=f'{F}/youtube_t{tt}.png'; src_p=f'{F}/src_{src}.png'
    yt_tt=f'{T}/yt_boundary_{lab}.png'; crop_scale(tt_p,yt_tt)
    src_yt=f'{T}/yt_src_boundary_{lab}.png'; crop_scale(src_p,src_yt)
    res['boundary'][lab]={
        'tiktok_vs_source_ssim':ssim(tt_p,src_p),
        'youtube_vs_cropped_source_ssim':ssim(yt_p,src_yt),
        'youtube_vs_cropped_tiktok_ssim':ssim(yt_p,yt_tt),
        'tiktok_yavg':yavg(tt_p),'youtube_yavg':yavg(yt_p),
        'source_yavg':yavg(src_p),
    }

# cue frames vs source + tail vs source + bbox
cues=[('0','0.5','563.5','1.7','564.7'),('54','54.5','617.5','56.0','619.0'),('97','97.5','660.5','98.8','661.8'),
      ('111','111.5','674.5','113.2','676.2'),('121','121.5','684.5','122.4','685.4'),('213','213.5','776.5','215.2','778.2'),
      ('218','218.5','781.5','219.4','782.4'),('250','250.5','813.5','252.0','816.0'),('343','343.5','906.5','345.0','908.0'),
      ('345.8','345.8','908.8',None,None)]
res['cues']={}
for rel,cue_t,src_cue,tail_t,src_tail in cues:
    cue=f'{F}/tiktok_cue_{cue_t}.png'; sc=f'{F}/src_cue_{src_cue}.png'
    entry={'cue_t':float(cue_t),'cue_vs_source_ssim':ssim(cue,sc),'cue_yavg':yavg(cue),'source_cue_yavg':yavg(sc),
           'diff_bbox_vs_source':diff_bbox(sc,cue)}
    if tail_t:
        tail=f'{F}/tiktok_tail_{tail_t}.png'; st=f'{F}/src_tail_{src_tail}.png'
        entry.update({'tail_t':float(tail_t),'tail_vs_source_ssim':ssim(tail,st),'tail_yavg':yavg(tail),'source_tail_yavg':yavg(st)})
    res['cues'][rel]=entry

# landscape cue crop visibility: youtube cue vs crop-scaled tiktok cue
res['landscape_cues']={}
for rel,cue_t,*_ in cues:
    tt_p=f'{F}/tiktok_cue_{cue_t}.png'; yt_p=f'{F}/youtube_cue_{cue_t}.png'
    x=f'{T}/yt_from_tt_cue_{rel}.png'; crop_scale(tt_p,x)
    res['landscape_cues'][rel]={'youtube_vs_cropped_tiktok_ssim':ssim(yt_p,x),'youtube_yavg':yavg(yt_p),
                                'diff_bbox_vs_cropped_tiktok':diff_bbox(x,yt_p)}

# pornhub thumb provenance
cover=f'{BASE}/out/lunar-spellcast/deliverables/pornhub/cover/pornhub-thumb-640x360.jpg'
cover_png=f'{T}/pornhub_cover.png'; pngify(cover,cover_png,'format=rgb24')
src813_crop=f'{T}/src813_crop640.png'
run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',f'{F}/src_813.png','-vf','crop=1080:608:0:180,scale=640:360:flags=lanczos,setsar=1,format=rgb24','-frames:v','1','-update','1',src813_crop])
yt250_crop=f'{T}/yt250_crop640.png'
run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',f'{F}/youtube_t250.png','-vf','scale=640:360:flags=lanczos,setsar=1,format=rgb24','-frames:v','1','-update','1',yt250_crop])
res['pornhub_cover']={
    'vs_source_813_crop640_ssim':ssim(cover_png,src813_crop),
    'vs_final_landscape_250_crop640_ssim':ssim(cover_png,yt250_crop),
    'cover_yavg':yavg(cover_png),'src813_yavg':yavg(src813_crop),'yt250_yavg':yavg(yt250_crop),
    'diff_bbox_source813':diff_bbox(src813_crop,cover_png),
    'diff_bbox_final250':diff_bbox(yt250_crop,cover_png),
}

# cover vs generated backgrounds and sizes
res['covers']={}
for p,cov,bg in [('youtube','youtube/cover/youtube-cover.jpg','assets/images/lunar-cover-youtube.png'),
                 ('vimeo','vimeo/cover/vimeo-cover.jpg','assets/images/lunar-cover-youtube.png'),
                 ('tiktok','tiktok/cover/tiktok-cover.jpg','assets/images/lunar-cover-tiktok.jpg'),
                 ('x','x/cover/x-cover.jpg','assets/images/lunar-cover-tiktok.jpg')]:
    covp=f'{BASE}/out/lunar-spellcast/deliverables/{cov}'
    bgp=f'{BASE}/out/lunar-spellcast/{bg}'
    cpng=f'{T}/cover_{p}.png'; pngify(covp,cpng,'format=rgb24')
    bpng=f'{T}/bg_{p}.png'; pngify(bgp,bpng,'format=rgb24')
    if p in ('youtube','vimeo'):
        run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',bpng,'-vf','scale=1920:1080:flags=lanczos,format=rgb24' if p=='vimeo' else 'format=rgb24','-frames:v','1','-update','1',f'{T}/bg_{p}_cmp.png'])
    else:
        run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',bpng,'-vf','scale=1080:1920:flags=lanczos,format=rgb24','-frames:v','1','-update','1',f'{T}/bg_{p}_cmp.png'])
    bgcmp=f'{T}/bg_{p}_cmp.png'
    if p=='youtube':
        run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',bpng,'-vf','scale=3840:2160:flags=lanczos,format=rgb24','-frames:v','1','-update','1',bgcmp])
    res['covers'][p]={'cover_vs_background_ssim':ssim(cpng,bgcmp),'cover_yavg':yavg(cpng),'background_yavg':yavg(bgcmp)}

print(json.dumps(res,indent=2))
