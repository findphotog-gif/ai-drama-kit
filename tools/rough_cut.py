# 편집 목록(EDL)대로 영상 구간을 잘라 이어 붙여 가편집본을 만든다.
# 모든 구간을 1920x1080·30fps·48kHz 스테레오로 맞춘 뒤 이어 붙이고, 효과음을 얹고, 음량을 -14 LUFS로 맞춘다.
# 자막 맞추기용 타임라인(<출력>.timeline.json)도 함께 만든다.
#
# 편집 목록 형식(한 줄에 하나, # 뒤는 설명):
#   <파일> <시작초> <끝초> [옵션...]     # 한 구간
#   <파일> all [옵션...]                 # 파일 전체
#   @black <초> [name=이름]              # 검은 화면 + 무음. 자막은 '(검은 화면)' 줄이 붙는다. 자막 없는 검은 화면은 name=끝여운 처럼 띄어쓰기 없는 다른 이름을 준다
#   @sfx <소리파일> [off=초] [vol=1] [fadein=초] [fadeout=초] [dur=초] [duck=1] [voice=1]
#                                        # 바로 앞 구간이 시작하는 시점 + off 에 효과음을 얹는다(duck=1: 배경 음악, 대사 때 자동으로 낮춤 / voice=1: 속말·내레이션, 대사처럼 음악을 낮춤)
#                                        # 배경 음악끼리는 자동으로 다듬는다: 다음 음악이 시작되면 앞 음악은 1.2초에 걸쳐 끝나고, 영상 끝을 넘으면 끝에 맞춰 줄어든다.
# 구간 옵션: fadein=초(검은 화면에서), fadeout=초(검은 화면으로), vol=배수, mute=1,
#            vf=<ffmpeg 영상 필터>(공백 없이, 크기 맞춘 뒤에 적용)
# 파일 경로는 편집 목록 파일이 있는 폴더 기준 상대 경로도 된다. 잘라 낸 구간은 캐시해서 다시 돌릴 때 빠르다.
#
# 사용법: python3 scripts/rough_cut.py <편집목록.txt> <출력.mp4> [--fade 0.04] [--phone]
# 휴대폰용 720p 사본(_휴대폰용.mp4)은 --phone 을 줄 때만 만든다(사용자 요청 2026-12-07: 기본으로 만들지 않음).
import argparse, hashlib, json, os, subprocess, sys

ap = argparse.ArgumentParser()
ap.add_argument('edl'); ap.add_argument('out')
ap.add_argument('--fade', type=float, default=0.04, help='구간 경계 소리 튐 방지 페이드(초)')
ap.add_argument('--phone', action='store_true', help='휴대폰용 사본도 만든다')
ap.add_argument('--no-phone', action='store_true', help='(예전 옵션, 지금은 기본값)')
ap.add_argument('--cache', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '.cut_cache'))
a = ap.parse_args()
os.makedirs(a.cache, exist_ok=True)

def probe_dur(p):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                                          '-of', 'csv=p=0', p]).decode())

def has_audio(p):
    return bool(subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'a', '-show_entries',
                                         'stream=index', '-of', 'csv=p=0', p]).decode().strip())

def opts(tokens):
    o = {}
    for t in tokens:
        k, _, v = t.partition('=')
        o[k] = v
    return o

base = os.path.dirname(os.path.abspath(a.edl))
def resolve(p, ln):
    p = p if os.path.isabs(p) else os.path.join(base, p)
    if not os.path.exists(p): sys.exit(f'{ln}번째 줄: 파일 없음 {p}')
    return p

items, sfx = [], []   # items: dict(kind, path, s, e, o) / sfx: dict(path, seg_index, o)
for ln, line in enumerate(open(a.edl, encoding='utf-8'), 1):
    line = line.split('#', 1)[0].strip()
    if not line: continue
    t = line.split()
    if t[0] == '@black':
        items.append({'kind': 'black', 'path': None, 's': 0.0, 'e': float(t[1]), 'o': opts(t[2:])})
    elif t[0] == '@sfx':
        if not items: sys.exit(f'{ln}번째 줄: @sfx 앞에 구간이 없음')
        sfx.append({'path': resolve(t[1], ln), 'seg': len(items) - 1, 'o': opts(t[2:])})
    else:
        p = resolve(t[0], ln)
        if t[1] == 'all':
            s, e, rest = 0.0, probe_dur(p), t[2:]
        else:
            s, e, rest = float(t[1]), float(t[2]), t[3:]
        items.append({'kind': 'clip', 'path': p, 's': s, 'e': e, 'o': opts(rest)})

BASEVF = 'scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,fps=30,format=yuv420p,setsar=1'
parts, timeline, t0 = [], [], 0.0
for i, it in enumerate(items):
    d = it['e'] - it['s']; o = it['o']
    key = hashlib.md5(json.dumps([it['path'], it['s'], it['e'], o, a.fade,
                                  os.path.getmtime(it['path']) if it['path'] else 0]).encode()).hexdigest()[:16]
    out = os.path.join(a.cache, key + '.mp4')
    if not os.path.exists(out):
        f = min(a.fade, d / 4)
        vf = BASEVF + (',' + o['vf'] if o.get('vf') else '')
        af = 'aresample=48000,aformat=channel_layouts=stereo'
        if o.get('vol'): af += f",volume={o['vol']}"
        if o.get('mute') == '1': af += ',volume=0'
        fi, fo = float(o.get('fadein', 0)), float(o.get('fadeout', 0))
        if fi: vf += f',fade=t=in:st=0:d={fi}'
        if fo: vf += f',fade=t=out:st={d - fo}:d={fo}'
        af += f',afade=t=in:d={max(f, fi)},afade=t=out:st={max(0, d - max(f, fo))}:d={max(f, fo)}'
        if it['kind'] == 'black':
            cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'color=c=black:s=1920x1080:r=30:d={d}',
                   '-f', 'lavfi', '-i', f'anullsrc=r=48000:cl=stereo', '-map', '0:v', '-map', '1:a']
        else:
            cmd = ['ffmpeg', '-v', 'error', '-y', '-ss', str(it['s']), '-t', str(d), '-i', it['path']]
            if has_audio(it['path']):
                cmd += ['-map', '0:v:0', '-map', '0:a:0']
            else:
                cmd += ['-f', 'lavfi', '-t', str(d), '-i', 'anullsrc=r=48000:cl=stereo', '-map', '0:v:0', '-map', '1:a:0']
        cmd += ['-vf', vf, '-af', af, '-c:v', 'libx264', '-preset', 'fast', '-crf', '18',
                '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-t', str(d), out]
        subprocess.run(cmd, check=True)
    parts.append(out)
    name = os.path.basename(it['path']) if it['path'] else it['o'].get('name', '(검은 화면)')
    d = probe_dur(out)  # 실제로 이어 붙는 길이(프레임·오디오 단위로 반올림됨). 계획 길이를 쓰면 컷마다 조금씩 밀려 자막이 앞당겨진다
    timeline.append({'film_start': round(t0, 3), 'film_end': round(t0 + d, 3), 'file': name,
                     'src_start': it['s'], 'src_end': it['e']})
    print(f'[{i + 1}/{len(items)}] {t0:7.2f}  {name} {it["s"]:.2f}~{it["e"]:.2f} ({d:.3f}초)')
    t0 += d

work = os.path.join(a.cache, 'work'); os.makedirs(work, exist_ok=True)
lst = os.path.join(work, 'list.txt')
with open(lst, 'w') as fh:
    for o in parts: fh.write(f"file '{o}'\n")
joined = os.path.join(work, 'joined.mp4')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', joined], check=True)

# 효과음 얹기 → 음량 맞추기
cmd = ['ffmpeg', '-v', 'error', '-y', '-i', joined]
duck = [k for k, s in enumerate(sfx) if s['o'].get('duck') == '1']
voice = [k for k, s in enumerate(sfx) if s['o'].get('voice') == '1']   # 속말·내레이션: 대사처럼 음악을 낮추게 한다
fc, labels, music, voices = [], [], [], []
# 배경 음악(duck=1)끼리 겹치거나 뚝 끊기지 않게 자동으로 다듬는다.
#  - 다음 음악이 시작되면 앞 음악은 XF초에 걸쳐 줄어들며 끝난다(짧은 교차). 다음 음악은 살짝 올라오며 시작한다.
#  - 영상 끝을 넘는 음악은 영상 끝에 맞춰 줄어들며 끝난다. 중간에서 자른 음악(dur)에 끝 줄임이 없으면 1.5초를 넣는다.
XF = 1.2
film_total = timeline[-1]['film_end']
cues = []
for k in duck:
    o = sfx[k]['o']
    at = timeline[sfx[k]['seg']]['film_start'] + float(o.get('off', 0))
    full = probe_dur(sfx[k]['path'])
    cues.append([at, min(float(o.get('dur') or full), full), full, k])
cues.sort()
for n, (at, d, full, k) in enumerate(cues):
    o = sfx[k]['o']; fo = float(o.get('fadeout') or 0); note = []
    if n + 1 < len(cues) and cues[n + 1][0] < at + d:           # 다음 음악과 겹친다
        d = cues[n + 1][0] - at + XF; fo = XF; note.append('다음 음악과 교차')
        o2 = sfx[cues[n + 1][3]]['o']
        if not o2.get('fadein'): o2['fadein'] = '0.8'
    if at + d > film_total - 0.05:                               # 영상 끝을 넘는다
        d = film_total - at; fo = max(fo, 2.5); note.append('영상 끝에 맞춤')
    if d < full - 0.05 and fo == 0: fo = 1.5; note.append('끝 줄임 추가')
    if d < full - 0.05: o['dur'] = f'{d:.2f}'
    if fo: o['fadeout'] = f'{min(fo, d):.2f}'
    print(f'  음악 {at:7.1f}~{at + d:7.1f}  {os.path.basename(sfx[k]["path"]):<16} {" / ".join(note)}')
for k, s in enumerate(sfx):
    o = s['o']
    at = timeline[s['seg']]['film_start'] + float(o.get('off', 0))
    cmd += ['-i', s['path']]
    chain = f'[{k + 1}:a]aresample=48000,aformat=channel_layouts=stereo'
    if o.get('dur'): chain += f",atrim=0:{o['dur']}"
    if o.get('fadein'): chain += f",afade=t=in:d={o['fadein']}"
    if o.get('fadeout'):
        dur = float(o.get('dur') or probe_dur(s['path']))
        chain += f",afade=t=out:st={max(0, dur - float(o['fadeout']))}:d={o['fadeout']}"
    chain += f",volume={o.get('vol', 1)},adelay={int(at * 1000)}|{int(at * 1000)}[s{k}]"
    fc.append(chain)
    (music if k in duck else voices if k in voice else labels).append(f'[s{k}]')
base = '[0:a]'
if voices:
    fc.append(f"[0:a]{''.join(voices)}amix=inputs={len(voices) + 1}:normalize=0:duration=first[base]"); base = '[base]'
if music:
    fc.append(f'{base}asplit=2[main][key]'); labels.insert(0, '[main]')
else:
    labels.insert(0, base)
if music:  # 배경 음악: 대사(원래 소리)가 나오면 자동으로 낮춘다
    fc.append(f"{''.join(music)}amix=inputs={len(music)}:normalize=0[mus]" if len(music) > 1 else f'{music[0]}anull[mus]')
    fc.append('[mus][key]sidechaincompress=threshold=0.04:ratio=4:attack=80:release=1200[musd]')
    labels.append('[musd]')
fc.append(f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11[a]")
cmd += ['-filter_complex', ';'.join(fc), '-map', '0:v', '-map', '[a]', '-c:v', 'copy',
        '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', a.out]
subprocess.run(cmd, check=True)
json.dump(timeline, open(os.path.splitext(a.out)[0] + '.timeline.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

if a.phone:
    phone = os.path.splitext(a.out)[0] + '_휴대폰용.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', a.out, '-vf', 'scale=1280:-2', '-c:v', 'libx264',
                    '-preset', 'slow', '-b:v', '520k', '-maxrate', '800k', '-bufsize', '1600k', '-c:a', 'aac', '-b:a', '96k', phone], check=True)  # 6분이면 약 26MB(전송 한도 30MB)
total = probe_dur(a.out)
print(f'완료: {a.out} ({int(total // 60)}분 {total % 60:.1f}초)')
