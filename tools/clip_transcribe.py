# 편집 목록에 쓰인 원본 영상마다 받아써서, map_subs.py가 읽는 "장면 기준 자막 원본" 초안을 만든다(파일·원본초·한글).
# 사용: python tools/clip_transcribe.py <편집목록.txt> <출력.json>
import sys, os, json, subprocess, numpy as np
from faster_whisper import WhisperModel
edl, out = sys.argv[1], sys.argv[2]
base = os.path.dirname(os.path.abspath(edl))
files = []
for ln in open(edl, encoding='utf-8'):
    ln = ln.split('#')[0].strip()
    if not ln or ln.startswith('@'): continue
    p = ln.split()[0]
    if p.endswith('.mp4') and p not in files and '카드' not in p and '안내' not in p and '시작화면' not in p: files.append(p)
m = WhisperModel('medium', compute_type='int8')
res = []
for p in files:
    a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(base, p), '-ar', '16000', '-ac', '1', '-f', 's16le', '-'],
                                     capture_output=True).stdout, np.int16).astype(np.float32) / 32768
    for s in m.transcribe(a, language='ko', vad_filter=True)[0]:
        res.append({'file': os.path.basename(p), 's': round(s.start, 2), 'e': round(s.end, 2), 'ko': s.text.strip(), 'en': '', 'style': 'dialog'})
    print(os.path.basename(p), flush=True)
json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
