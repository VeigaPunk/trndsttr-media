# Assembles one cut from drawn frames: picks frame ranges, lays captions over them, adds the sound.
# python3 build.py spec.json
import json, subprocess, sys, os, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
spec = json.load(open(sys.argv[1])); FPS = 30
W, H = (1920, 1080) if spec['aspect'] == 'wide' else (1080, 1920)
frames = f"frames/{spec['aspect']}"; out = spec['out']; work = out + '.work'; os.makedirs(work, exist_ok=True)
FONT = '/usr/share/fonts/opentype/inter/Inter-SemiBold.otf'
def caption_png(text, path):
    size = 46 if W > H else 50; font = ImageFont.truetype(FONT, size); maxw = 1500 if W > H else 880
    d = ImageDraw.Draw(Image.new('RGBA', (8, 8))); lines = []
    for chunk in (text.split('|') if W < H else [text.replace('|', ' ')]):  # '|' is a line break in vertical cuts only
        cur = ''
        for w in chunk.split(' '):
            t = (cur + ' ' + w).strip()
            if d.textlength(t, font=font) <= maxw or not cur: cur = t
            else: lines.append(cur); cur = w
        lines.append(cur)
    lh = int(size * 1.32); tw = int(max(d.textlength(l, font=font) for l in lines)); th = lh * len(lines)
    px, py = 34, 20; im = Image.new('RGBA', (tw + 2 * px + 24, th + 2 * py + 24), (0, 0, 0, 0))
    box = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(box).rounded_rectangle((12, 12, im.width - 12, im.height - 12), radius=26, fill=(6, 8, 18, 150))
    im = Image.alpha_composite(im, box.filter(ImageFilter.GaussianBlur(1.2)))
    dr = ImageDraw.Draw(im)
    for i, l in enumerate(lines):
        x = (im.width - d.textlength(l, font=font)) / 2; y = 12 + py + i * lh - size * 0.08
        dr.text((x, y), l, font=font, fill=(250, 246, 238, 255))
    im.save(path); return im.size
# 1. video: frame ranges joined, captions on top
inputs = []; parts = []; n = 0; total = 0.0
for a, b in spec['segments']:
    fa, fb = round(a * FPS), round(b * FPS)
    inputs += ['-framerate', str(FPS), '-start_number', str(fa), '-i', f'{frames}/f%05d.jpg']; parts.append(f'[{n}:v]trim=end_frame={fb - fa},setpts=PTS-STARTPTS[s{n}]'); n += 1; total += (fb - fa) / FPS
tail = spec.get('tail', 1.0); length = total + tail
fc = parts + [''.join(f'[s{i}]' for i in range(n)) + f'concat=n={n}:v=1:a=0,tpad=stop_mode=clone:stop_duration={tail},format=yuv420p[v0]']
cy = spec.get('caption_y', 0.86 if W > H else 0.70); last = 'v0'
for i, (t0, t1, text) in enumerate(spec['captions']):
    p = f'{work}/c{i}.png'; cw, chh = caption_png(text, p)
    inputs += ['-loop', '1', '-framerate', str(FPS), '-t', f'{length:.3f}', '-i', p]
    fc.append(f'[{n}:v]format=rgba,fade=t=in:st={t0:.2f}:d=0.25:alpha=1,fade=t=out:st={t1 - 0.25:.2f}:d=0.25:alpha=1[c{i}]')
    fc.append(f"[{last}][c{i}]overlay=x={(W - cw) // 2}:y={int(H * cy - chh / 2)}:enable='between(t,{t0:.2f},{t1:.2f})'[v{i + 1}]"); last = f'v{i + 1}'; n += 1
# 2. sound: the full mix, or stems cut to the same ranges
if spec.get('audio') == 'full': audio = 'audio/mix.wav'
else:
    def load(p):
        w = wave.open(p); return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32).reshape(-1, 2) / 32768
    fw = load('audio/fireworks.wav'); R = 48000; segs = []
    for a, b in spec['segments']:
        s = fw[int(a * R):int(b * R)].copy(); k = int(0.04 * R); ramp = np.linspace(0, 1, k)[:, None]; s[:k] *= ramp; s[-k:] *= ramp[::-1]; segs.append(s)
    fwc = np.concatenate(segs + [np.zeros((int(tail * R) + R, 2), np.float32)])
    subprocess.run(['python3', 'music.py', f'{work}/music.wav', json.dumps(spec['music'])], check=True)
    mu = load(f'{work}/music.wav'); m = min(len(mu), len(fwc)); mix = fwc[:m] * 1.7 * 1.4 + mu[:m] * spec.get('music_gain', 0.3) * 1.4
    mix = np.tanh(mix * 1.0); a16 = (mix * 0.89 * 32767).astype(np.int16); audio = f'{work}/mix.wav'
    with wave.open(audio, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(R); w.writeframes(a16.tobytes())
cmd = ['ffmpeg', '-v', 'error', '-y'] + inputs + ['-i', audio, '-filter_complex', ';'.join(fc), '-map', f'[{last}]', '-map', f'{n}:a',
       '-af', f'volume=-1.5dB,afade=t=out:st={length - 1.2:.2f}:d=1.2', '-t', f'{length:.3f}', '-r', str(FPS), '-c:v', 'libx264', '-preset', 'medium', '-crf', str(spec.get('crf', 18)), '-maxrate', spec.get('maxrate', '11M'), '-bufsize', '22M',
       '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-movflags', '+faststart', out]
subprocess.run(cmd, check=True); print(out, f'{length:.2f}s', os.path.getsize(out) // 1024, 'KB')
