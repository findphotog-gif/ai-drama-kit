# 대본의 대사를 macOS say(한국어 목소리)로 읽혀 한 파일로 만든다. 인물마다 목소리를 다르게 붙인다.
# 실행: python dialogue_listen.py <대본.md> <출력.m4a> [인물=목소리 ...]
# 목소리: Yuna, Sandy, Shelley, Flo, Grandma (여) / Eddy, Reed, Rocko, Grandpa (남)
import re, sys, subprocess, tempfile, os, itertools

LINE = re.compile(r'([가-힣A-Za-z ]{1,12}?)(?:\([^)]*\))?\s*:\s*["“]?([^"”|]+)["”]?')
POOL = ["Yuna", "Eddy", "Sandy", "Reed", "Shelley", "Rocko", "Flo", "Grandpa", "Grandma"]

def main(src, out, pairs):
    voice = dict(p.split("=", 1) for p in pairs)
    pool = itertools.cycle([v for v in POOL if v not in voice.values()])
    lines = []
    for raw in open(src, encoding="utf-8"):
        for cell in raw.split("|"):
            for part in cell.split(" / "):
                m = LINE.search(part)
                if m and re.search("[가-힣]", m.group(2)) and len(m.group(1).strip()) <= 8 and m.group(1).strip() not in ("자막", "소리", "화면"):
                    lines.append((m.group(1).strip(), m.group(2).strip()))
    if not lines:
        print("대사를 찾지 못했습니다."); return
    tmp = tempfile.mkdtemp()
    parts = []
    for i, (who, text) in enumerate(lines):
        if who not in voice:
            voice[who] = next(pool)
        f = os.path.join(tmp, f"{i:04d}.aiff")
        subprocess.run(["say", "-v", voice[who], "-o", f, text.replace("…", ", ").replace("—", ", ")], check=True)
        parts.append(f)
    lst = os.path.join(tmp, "list.txt")
    sil = os.path.join(tmp, "sil.aiff")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=22050:cl=mono", "-t", "0.45", sil], check=True)
    with open(lst, "w") as fh:
        for p in parts:
            fh.write(f"file '{p}'\nfile '{sil}'\n")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-ar", "44100", "-c:a", "aac", "-b:a", "96k", out], check=True)
    print(f"{len(lines)}줄 → {out}")
    print("목소리:", ", ".join(f"{k}={v}" for k, v in voice.items()))

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
