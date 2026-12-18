#!/usr/bin/env bash
# DAWN v3 trailer audio print (104.2 s: r25 110 s map with 4 heartbeats spliced out after the narrator). Base: r25 mix.sh
# stand-in VO swapped for the v3 stems (work/dawn/v3/audio/stems/vo-{h4,dawn-no,n4}-v3.wav, each -16.0 LUFS-I).
# Zero paid calls. Usage: bash audio_mix.sh   (writes build/stems/* and build/trailer-v3-print.wav)
set -euo pipefail
R=/home/vgpnk/Projects/ytchan
A=$R/out/dawn-of-the-planet-of-the-agents/assets/audio
V=$R/work/dawn/v3/audio/stems
E_DIR=$R/work/dawn/v3/edit
S=$E_DIR/build/stems
OUTWAV=$E_DIR/build/trailer-v3-print.wav
D=110
mkdir -p "$S"
STEMS=$S python3 "$E_DIR/synth.py"            # SY_HB / SY_H4 / SY_PAD + beats.json
E=$S/beats.json; ms(){ jq -r ".events.$1*1000|round" "$E"; }
IGN1=$(ms ignition_1) HIT=$(ms drum_hit) TITLE=$(ms title) K3=59000 NO=73500 IGN2=74600 NAR=78000
# v3 nudge: HALCYON line +0.5 s (35.0 -> 35.5) so it lands on the v3-04 slit push (picture cut 34.8)
H4V=${H4V:-35500}
F="aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo"
P="apad=whole_dur=$D,atrim=0:$D"
M="pan=stereo|c0=c0|c1=c0"

# T1_DX — v3 stems are already -16.0 LUFS-I 48k stereo (p-audio); vo-k3 kept from r25 (pre-gain -0.1)
ffmpeg -y -v error -i $V/vo-h4-v3.wav -i $A/vo-k3.mp3 -i $V/vo-dawn-no-v3.wav -i $V/vo-n4-v3.wav -filter_complex "\
[0]$F,aecho=1:0.35:12:0.25,adelay=$H4V:all=1[h];\
[1]aresample=48000,$M,volume=-0.1dB,adelay=$K3:all=1[k];\
[2]$F,volume=${NOG:-2.5}dB,adelay=$NO:all=1[n];\
[3]$F,adelay=$NAR:all=1[r];\
[h][k][n][r]amix=inputs=4:normalize=0,highpass=f=80,alimiter=limit=0.79:attack=2:release=60:level=false,$P[o]" \
 -map "[o]" -c:a pcm_f32le $S/T1_DX_raw.wav
IDX=$(ffmpeg -hide_banner -nostats -i $S/T1_DX_raw.wav -af ebur128 -f null - 2>&1 | awk '/^ +I:/{i=$2} END{print i}')
ffmpeg -y -v error -i $S/T1_DX_raw.wav -af "volume=$(awk -v i="$IDX" 'BEGIN{printf "%.2f", -16 - i}')dB" -c:a pcm_f32le $S/T1_DX.wav
rm -f $S/T1_DX_raw.wav

# T2_MX — mx-01 D-minor cluster+celesta slice at 44.0; glassy-harmonic intro under narrator at 80.0
ffmpeg -y -v error -i $A/mx-01-trailer-cue-88s.mp3 -filter_complex "\
[0]$F,asplit=2[a][b];\
[a]atrim=10:31,asetpts=PTS-STARTPTS,volume=-4dB,afade=t=in:d=2,afade=t=out:st=19:d=2,adelay=44000:all=1[x];\
[b]atrim=1.4:11.4,asetpts=PTS-STARTPTS,volume=2dB,afade=t=in:d=1,afade=t=out:st=8.5:d=1.5,adelay=80000:all=1[y];\
[x][y]amix=inputs=2:normalize=0,$P[o]" -map "[o]" -c:a pcm_f32le $S/T2_MX.wav

# T3_HIT — the only drum hit
ffmpeg -y -v error -i $A/sfx-05-warhorn-stinger.mp3 -af "$F,atrim=0:0.45,afade=t=out:st=0.33:d=0.12,adelay=$HIT:all=1,$P" -c:a pcm_f32le $S/T3_HIT.wav

# T4_SUB — haptic braam at hit + title
ffmpeg -y -v error -i $A/sfx-06-haptic-braam.mp3 -filter_complex "[0]$F,asplit=2[a][b];[a]adelay=$HIT:all=1[x];[b]adelay=$TITLE:all=1[y];[x][y]amix=inputs=2:normalize=0,$P[o]" -map "[o]" -c:a pcm_f32le $S/T4_SUB.wav

# T5_AMB — monolith drone 6.0-58 (looped) + forest/server bed 15.5-31.0
ffmpeg -y -v error -stream_loop 4 -i $A/sfx-04-monolith-drone-loop.mp3 -stream_loop 1 -i $A/sfx-07-forest-server-amb.mp3 -filter_complex "\
[0]$F,atrim=0:52,asetpts=PTS-STARTPTS,volume=-8dB,afade=t=in:d=3,afade=t=out:st=48:d=4,adelay=6000:all=1[d];\
[1]$F,atrim=0:15.5,asetpts=PTS-STARTPTS,volume=12dB,afade=t=in:d=0.4,afade=t=out:st=14.5:d=1,adelay=15500:all=1[f];\
[d][f]amix=inputs=2:normalize=0,$P[o]" -map "[o]" -c:a pcm_f32le $S/T5_AMB.wav

# T6_HFX — ring ignition click x3 + ring hum after ignitions 1 and 2
ffmpeg -y -v error -i $A/sfx-02-trigger-snap.mp3 -i $A/sfx-01-controller-awaken.mp3 -filter_complex "\
[0]$F,atrim=0:0.45,asetpts=PTS-STARTPTS,afade=t=out:st=0.3:d=0.15,volume=4dB,asplit=3[c1][c2][c3];\
[c1]adelay=$IGN1:all=1[x1];[c2]adelay=$IGN2:all=1[x2];[c3]adelay=$TITLE:all=1[x3];\
[1]$F,volume=-8dB,asplit=2[h1][h2];\
[h1]atrim=0:1.995,asetpts=PTS-STARTPTS,afade=t=in:d=0.05,adelay=$IGN1:all=1[y1];\
[h2]atrim=0:3,asetpts=PTS-STARTPTS,afade=t=in:d=0.05,afade=t=out:st=1.5:d=1.5,adelay=$IGN2:all=1[y2];\
[x1][x2][x3][y1][y2]amix=inputs=5:normalize=0,$P[o]" -map "[o]" -c:a pcm_f32le $S/T6_HFX.wav

# PREMASTER — DX keys sidechains on MX/AMB/HB; synth stems at fixed trims
ffmpeg -y -v error -i $S/T1_DX.wav -i $S/T2_MX.wav -i $S/T3_HIT.wav -i $S/T4_SUB.wav -i $S/T5_AMB.wav -i $S/T6_HFX.wav \
 -i $S/SY_HB.wav -i $S/SY_H4.wav -i $S/SY_PAD.wav -filter_complex "\
[0]asplit=4[dx][k1][k2][k3];\
[1][k1]sidechaincompress=threshold=0.03:ratio=5:attack=40:release=450[mx];\
[4][k2]sidechaincompress=threshold=0.03:ratio=3:attack=60:release=600[amb];\
[6]volume=-2dB[hb0];[hb0][k3]sidechaincompress=threshold=0.03:ratio=2:attack=30:release=400[hb];\
[2]volume=-3dB[hit];[3]volume=-5dB[sub];[5]volume=-2dB[hfx];[7]volume=-10dB[box];[8]volume=-7dB[pad];\
[dx][mx][hit][sub][amb][hfx][hb][box][pad]amix=inputs=9:normalize=0:duration=longest,\
atrim=0:$D[o]" -map "[o]" -c:a pcm_f32le $S/sum.wav
I0=$(ffmpeg -hide_banner -nostats -i $S/sum.wav -af ebur128 -f null - 2>&1 | awk '/^ +I:/{i=$2} END{print i}')
G=$(awk -v i="$I0" -v o="${GOFF:--10.6}" 'BEGIN{printf "%.2f", o - i}')
echo "sum I=$I0 LUFS -> stage gain ${G} dB" >&2
# 4x-oversampled limiter (192 kHz) keeps the post-AAC true peak under -1 dBTP
ffmpeg -y -v error -i $S/sum.wav -af "volume=${G}dB,aresample=192000,alimiter=limit=${LIM:-0.75}:attack=2:release=120:level=false:asc=1,aresample=48000" -c:a pcm_f32le $S/premaster110.wav
rm -f $S/sum.wav

# v3 SPLICE (picture inventory after the grey-plate drop): remove exactly 4 heartbeats of the post-narrator glass bed,
# [84.388, 90.100) = 5.712 s, cut 0.088 s before each beat with a 50 ms crossfade so the heart grid stays continuous.
# Everything at/after the title (90.1 -> 84.388) moves up by 5.712 s; the 72.0-73.5 hole and "No." are untouched.
SA=84.325 SB=89.987 XF=0.05 D2=104.2
SPL="[0]atrim=0:$SA,asetpts=PTS-STARTPTS[a];[0]atrim=$SB:$D,asetpts=PTS-STARTPTS[b];[a][b]acrossfade=d=$XF:c1=tri:c2=tri,apad=whole_dur=$D2,atrim=0:$D2"
ffmpeg -y -v error -i $S/premaster110.wav -filter_complex "$SPL[o]" -map "[o]" -c:a pcm_f32le $S/premaster.wav
ffmpeg -y -v error -i $S/T1_DX.wav -filter_complex "$SPL[o]" -map "[o]" -c:a pcm_f32le $S/T1_DX_spliced.wav
rm -f $S/premaster110.wav

# 2-pass loudnorm (linear) -> -14 LUFS-I / TP -1.5, then hard digital silence 72.0-73.5
ffmpeg -hide_banner -nostats -i $S/premaster.wav -af loudnorm=I=-14:TP=${TPT:--1.5}:LRA=20:print_format=json -f null - 2>&1 | sed -n '/^{/,/^}/p' > $S/ln1.json
g(){ jq -r ".$1" $S/ln1.json; }
ffmpeg -y -hide_banner -nostats -i $S/premaster.wav -af "loudnorm=I=-14:TP=${TPT:--1.5}:LRA=20:measured_I=$(g input_i):measured_TP=$(g input_tp):measured_LRA=$(g input_lra):measured_thresh=$(g input_thresh):offset=$(g target_offset):linear=true:print_format=json,aresample=48000,volume=0:enable='between(t,72.0,73.5)'" \
 -c:a pcm_s24le $OUTWAV 2> $S/ln2.log
sed -n "/^{/,/^}/p" $S/ln2.log | jq -c "{input_i,output_i,output_tp,normalization_type}" >&2 || tail -5 $S/ln2.log
