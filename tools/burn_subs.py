# 한글(크게)·영어(작게) 두 줄 자막을 영상에 입힌다. 이지스식: 흰 글자, 상자 없음, 얇은 그림자, 화면 아래 가운데.
# 자막 파일(JSON): [{"start": 초, "end": 초, "ko": "한글", "en": "English", "style": "dialog"}, ...]
#   style: dialog(대사, 흰색) / thought(속말, 연한 금색) / place(왼쪽 위 날짜·장소) / title(해설 문구, 아래 가운데) / center(화면 가운데 문구) / info(오른쪽 위 설명 상자)
# 사용법: python3 scripts/burn_subs.py <영상.mp4> <자막.json> <출력.mp4> [--ko 58] [--en 34] [--font 글꼴폴더] [--phone]
# --logo 로고.png --timeline 타임라인.json: 왼쪽 위 제목 로고(투명 PNG, scripts/make_title_badge.py)를 얹는다.
#   타임라인에서 파일 이름에 --logo-hide 글자(기본: 오프닝, 카드_, 검은 화면)가 들어간 구간에서는 숨긴다. 로고가 있으면 장소 자막은 로고 아래로 내려간다.
# --phone 을 주면 휴대폰용 720p 사본(_휴대폰용.mp4)도 만든다(기본은 만들지 않음). 같은 이름의 .ass와 .srt(한글)도 남겨 유튜브 자막 업로드에 쓸 수 있다.
import argparse, json, os, subprocess

ap = argparse.ArgumentParser()
ap.add_argument('video'); ap.add_argument('subs'); ap.add_argument('out')
ap.add_argument('--ko', type=int, default=58, help='한글 글자 크기(1080p 기준 px)')
ap.add_argument('--en', type=int, default=34, help='영어 글자 크기')
ap.add_argument('--margin', type=int, default=70, help='화면 아래 여백')
ap.add_argument('--phone', action='store_true', help='휴대폰용 사본도 만든다')
ap.add_argument('--logo', help='왼쪽 위 제목 로고(1920x1080 투명 PNG)')
ap.add_argument('--timeline', help='rough_cut.py가 만든 타임라인 JSON(로고 숨길 구간 계산용)')
ap.add_argument('--logo-hide', default='오프닝,카드_,검은 화면', help='이 글자가 파일 이름에 있는 구간은 로고를 숨김(쉼표로 구분)')
ap.add_argument('--logo-start', type=float, default=0, help='이 시각(초) 전에는 로고를 숨김(미리보기·인트로 구간)')
ap.add_argument('--place-y', type=int, default=None, help='장소 자막 위쪽 여백(기본: 로고 있으면 168, 없으면 70)')
ap.add_argument('--font', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fonts'), help='Pretendard 글꼴이 든 폴더(README 참고)')
a = ap.parse_args()

subs = json.load(open(a.subs, encoding='utf-8'))
PY = a.place_y if a.place_y is not None else (178 if a.logo else 70)  # 로고(2번 디자인)는 그림자까지 위에서 약 175px

def ts(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f'{h}:{m:02d}:{s:05.2f}'

def srt_ts(t):
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f'{h:02d}:{m:02d}:{s:02d},{ms:03d}'

def esc(x):
    return x.replace('{', '(').replace('}', ')').replace('\n', '\\N')

ass = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: KO,Pretendard,{a.ko},&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,1.6,1.2,2,80,80,{a.margin + int(a.en * 1.35)},1
Style: EN,Pretendard,{a.en},&H00F0F0F0,&H00F0F0F0,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,1.2,1.0,2,80,80,{a.margin},1
Style: TKO,Pretendard,{a.ko},&H00A8E9FF,&H00A8E9FF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,1.6,1.2,2,80,80,{a.margin + int(a.en * 1.35)},1
Style: TEN,Pretendard,{a.en},&H00C8EEFF,&H00C8EEFF,&H00000000,&H64000000,0,-1,0,0,100,100,0,0,1,1.2,1.0,2,80,80,{a.margin},1
Style: PKO,Pretendard,40,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,1,0,1,1.4,1.2,7,90,80,{PY},1
Style: PEN,Pretendard,26,&H00E6E6E6,&H00E6E6E6,&H00000000,&H64000000,0,0,0,0,100,100,1,0,1,1.0,1.0,7,92,80,{PY + 54},1
Style: IKO,Pretendard,38,&H00FFFFFF,&H00FFFFFF,&H40101010,&H40101010,-1,0,0,0,100,100,0,0,3,14,0,9,80,90,80,1
Style: IEN,Pretendard,25,&H00E6E6E6,&H00E6E6E6,&H40101010,&H40101010,0,0,0,0,100,100,0,0,3,10,0,9,80,90,190,1
Style: XKO,Pretendard,56,&H00FFFFFF,&H00FFFFFF,&H00000000,&H78000000,-1,0,0,0,100,100,0,0,1,2.0,1.6,5,80,80,0,1
Style: XEN,Pretendard,32,&H00F0F0F0,&H00F0F0F0,&H00000000,&H78000000,0,0,0,0,100,100,0,0,1,1.4,1.2,5,80,80,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
STY = {'dialog': ('KO', 'EN', '', ''), 'thought': ('TKO', 'TEN', '', ''),
       'place': ('PKO', 'PEN', '{\\fad(300,300)}', '{\\fad(300,300)}'),
       'title': ('KO', 'EN', '{\\fad(500,500)}', '{\\fad(500,500)}'),   # 해설 문구: 대사 자리(아래 가운데)에 천천히 나타남
       'info': ('IKO', 'IEN', '{\\fad(400,400)}', '{\\fad(400,400)}'),   # 설명 상자: 오른쪽 위, 반투명 검은 상자
       'center': ('XKO', 'XEN', '{\\fad(500,500)\\pos(960,515)}', '{\\fad(500,500)\\pos(960,580)}')}
for s in subs:
    k, e, tk, te = STY[s.get('style', 'dialog')]
    if s.get('ko'):
        ass += f"Dialogue: 0,{ts(s['start'])},{ts(s['end'])},{k},,0,0,0,,{tk}{esc(s['ko'])}\n"
    if s.get('en'):
        ass += f"Dialogue: 0,{ts(s['start'])},{ts(s['end'])},{e},,0,0,0,,{te}{esc(s['en'])}\n"

base = os.path.splitext(a.out)[0]
ass_path = base + '.ass'
open(ass_path, 'w', encoding='utf-8').write(ass)
with open(base + '.ko.srt', 'w', encoding='utf-8') as f:
    for i, s in enumerate(subs, 1):
        f.write(f"{i}\n{srt_ts(s['start'])} --> {srt_ts(s['end'])}\n{s['ko']}\n\n")
with open(base + '.en.srt', 'w', encoding='utf-8') as f:
    for i, s in enumerate(subs, 1):
        f.write(f"{i}\n{srt_ts(s['start'])} --> {srt_ts(s['end'])}\n{s['en']}\n\n")

def q(p):  # ffmpeg 필터 인자용 따옴표 처리
    return p.replace('\\', '\\\\').replace(':', '\\:').replace("'", "\\'")

font_dir = os.path.abspath(a.font)
vf = f"ass='{q(os.path.abspath(ass_path))}':fontsdir='{q(font_dir)}'"
cmd = ['ffmpeg', '-v', 'error', '-y', '-i', a.video]
if a.logo:
    hide = []
    if a.timeline:
        keys = [k for k in a.logo_hide.split(',') if k]
        for seg in json.load(open(a.timeline, encoding='utf-8')):
            if any(k in seg['file'] for k in keys):
                if hide and abs(hide[-1][1] - seg['film_start']) < 0.01: hide[-1][1] = seg['film_end']  # 붙은 구간은 합침
                else: hide.append([seg['film_start'], seg['film_end']])
    if a.logo_start > 0: hide.insert(0, [0.0, a.logo_start])
    off = '+'.join(f'between(t,{s0:.3f},{s1:.3f})' for s0, s1 in hide) or '0'
    print('로고 숨김 구간:', ', '.join(f'{s0:.1f}~{s1:.1f}' for s0, s1 in hide) or '없음')
    cmd += ['-loop', '1', '-i', a.logo, '-filter_complex',
            f"[0:v][1:v]overlay=0:0:shortest=1:enable='not({off})',{vf}[v]", '-map', '[v]', '-map', '0:a']
else:
    cmd += ['-vf', vf]
subprocess.run(cmd + ['-c:v', 'libx264', '-preset', 'fast', '-crf', '19', '-c:a', 'copy', a.out], check=True)
phone = base + '_휴대폰용.mp4'
if a.phone: subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', a.out, '-vf', 'scale=1280:-2', '-c:v', 'libx264',
                '-preset', 'slow', '-b:v', '480k', '-maxrate', '760k', '-bufsize', '1600k', '-c:a', 'aac', '-b:a', '96k', phone], check=True)  # 6분 20초면 약 27MB(전송 한도 30MB)
print(f'완료: {a.out}' + (f', 휴대폰용: {phone}' if a.phone else '') + f', 자막 {len(subs)}줄')
