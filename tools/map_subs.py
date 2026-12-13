# 장면(원본 파일) 기준으로 적은 자막을 가편집 타임라인 시각으로 옮긴다.
# 컷을 다시 잘라도 자막 원본은 그대로 두고 이것만 다시 돌리면 싱크가 맞는다.
# 자막 원본(JSON): [{"file": "1화_G02_경비실.mp4", "s": 원본초, "e": 원본초, "ko": .., "en": .., "style": "dialog|thought|place|title", "hold": 최소 표시 초(선택)}]
# 타임라인(JSON): rough_cut.py가 만드는 <출력>.timeline.json
# 사용법: python3 scripts/map_subs.py <자막원본.json> <타임라인.json> <출력.json> [--min 0.9] [--tail 0.25]
import argparse, json

ap = argparse.ArgumentParser()
ap.add_argument('lines'); ap.add_argument('timeline'); ap.add_argument('out')
ap.add_argument('--min', type=float, default=0.9, help='대사 자막 최소 표시 시간(초)')
ap.add_argument('--tail', type=float, default=0.25, help='말이 끝난 뒤 더 보여 줄 시간(초)')
a = ap.parse_args()
lines = json.load(open(a.lines, encoding='utf-8'))
tl = json.load(open(a.timeline, encoding='utf-8'))

out, dropped = [], []
for ln in lines:
    pieces = []
    for seg in tl:
        if seg['file'] != ln['file']: continue
        s, e = max(ln['s'], seg['src_start']), min(ln['e'], seg['src_end'])
        if e - s < 0.15: continue
        pieces.append([seg['film_start'] + s - seg['src_start'], seg['film_start'] + e - seg['src_start'], seg['film_end']])
    if not pieces:
        dropped.append(ln['ko']); continue
    pieces.sort()
    runs = [list(pieces[0])]
    for p in pieces[1:]:  # 이어진 조각은 합치고, 떨어진 조각(미리보기 등에서 같은 장면을 또 쓴 곳)은 따로 띄운다
        if p[0] - runs[-1][1] < 0.05: runs[-1][1], runs[-1][2] = p[1], p[2]
        else: runs.append(list(p))
    for st, en, lim in runs:
        if ln.get('hold'): en = max(en, st + ln['hold'])  # 속말 목소리가 구간을 넘어가도 자막은 끝까지
        out.append({'start': round(st, 2), 'end': round(en, 2), 'limit': lim, 'ko': ln['ko'], 'en': ln.get('en', ''),
                    'style': ln.get('style', 'dialog')})

out.sort(key=lambda x: (x['style'] != 'dialog', x['start']))
# 대사 자막: 읽을 시간을 조금 더 주되 다음 대사와 겹치지 않게
dia = [x for x in out if x['style'] == 'dialog']
for i, x in enumerate(dia):
    nxt = dia[i + 1]['start'] - 0.05 if i + 1 < len(dia) else 1e9
    x['end'] = round(min(max(x['end'] + a.tail, x['start'] + a.min), nxt), 2)
for x in out: x.pop('limit', None)
out.sort(key=lambda x: x['start'])
json.dump(out, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f'{len(out)}줄 → {a.out}' + (f' (편집에서 빠진 줄 {len(dropped)}: {", ".join(dropped)})' if dropped else ''))
