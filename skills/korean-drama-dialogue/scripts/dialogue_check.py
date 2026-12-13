# 대본 대사 검사기: 문장 길이, 물음 비율, 말끝 분포, 번역투·문어체 후보를 보여 준다.
# 실행: python dialogue_check.py <대본.md>
import re, sys, statistics as st, collections

LINE = re.compile(r'([가-힣A-Za-z ]{1,12}?)(?:\([^)]*\))?\s*:\s*["“]?([^"”|]+)["”]?')
BAD = {
    "번역투": [r"에 있어서", r"를 가지고 있", r"되어지", r"그것은", r"것이 가능", r"라고 생각한다", r"그녀", r"(?<![가-힣])당신"],
    "문어체": [r"리라[.!…]", r"이니라", r"하였다", r"노라", r"도다", r"구나[.!…]", r"는가[.?…]"],
    "감정 이름": [r"배신감", r"화가 나", r"슬프다", r"분노를", r"두렵다"],
}

def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.?!…])\s+", text) if s.strip()]

def ending(s):
    return re.sub(r"[.?!…\s—\-]+$", "", s)[-2:]

def main(path):
    by = collections.defaultdict(list)
    order = []
    for raw in open(path, encoding="utf-8"):
        for cell in raw.split("|"):
            for part in cell.split(" / "):
                m = LINE.search(part)
                if not m or not re.search("[가-힣]", m.group(2)):
                    continue
                who = m.group(1).strip()
                if len(who) > 8 or who in ("자막", "소리", "화면"):
                    continue
                for s in sentences(m.group(2)):
                    by[who].append(s); order.append((who, s))
    allS = [s for _, s in order]
    if not allS:
        print("대사를 찾지 못했습니다. `인물: \"대사\"` 꼴인지 확인하세요."); return
    L = [len(s.replace(" ", "")) for s in allS]
    n = len(allS)
    print(f"문장 {n}개 | 글자 수 중앙값 {st.median(L)} (기준 8~16) | 6자 이하 {sum(x<=6 for x in L)*100//n}% | 20자 초과 {sum(x>20 for x in L)*100//n}%")
    q = sum(s.rstrip().endswith("?") for s in allS) * 100 // n
    nida = sum(ending(s) == "니다" for s in allS) * 100 // n
    print(f"물음 {q}% (기준 20% 안팎) | '~니다' {nida}% (기준 10% 이하)")
    print("말끝 상위:", collections.Counter(ending(s) for s in allS).most_common(12))
    print("\n[인물별]")
    for who, ss in sorted(by.items(), key=lambda x: -len(x[1])):
        ll = [len(s.replace(" ", "")) for s in ss]
        print(f"  {who}: {len(ss)}문장, 중앙값 {st.median(ll)}자, 말끝 {collections.Counter(ending(s) for s in ss).most_common(4)}")
    print("\n[같은 말끝 3연속]")
    hit = False
    for i in range(n - 2):
        e = [ending(order[i + k][1]) for k in range(3)]
        if e[0] == e[1] == e[2]:
            hit = True; print("  ", " / ".join(f"{order[i+k][0]}: {order[i+k][1]}" for k in range(3)))
    if not hit: print("   없음")
    print("\n[단답 3연속(6자 이하)]")
    hit = False
    for i in range(n - 2):
        if all(len(order[i + k][1].replace(" ", "")) <= 6 for k in range(3)):
            hit = True; print("  ", " / ".join(f"{order[i+k][0]}: {order[i+k][1]}" for k in range(3)))
    if not hit: print("   없음")
    print("\n[번역투·문어체·감정 이름 후보]")
    hit = False
    for who, s in order:
        for kind, pats in BAD.items():
            if any(re.search(p, s) for p in pats):
                hit = True; print(f"   ({kind}) {who}: {s}")
    if not hit: print("   없음")

if __name__ == "__main__":
    main(sys.argv[1])
