# AI 드라마 키트 (ai-drama-kit)

AI로 한국어 웹드라마를 만든 **방법 전체**를 무료로 공개합니다.
유튜브 채널 **스튜디오아재**의 AI 드라마 《3조 경비원》 1~5화를 만들 때 실제로 쓴 순서, 규칙, 편집 도구를 그대로 담았습니다.

## 실제 결과 (숨기지 않고 공개)
첫 영상을 올리고 **6일 동안** 유튜브 스튜디오에 찍힌 숫자입니다(2026-12-13 기준).

| 항목 | 숫자 |
|---|---|
| 조회수 | 약 22.3만 |
| 시청 시간 | 약 7,200시간 |
| 구독자 | 732명 |
| 가장 많이 본 영상 | 1화, 11.1만 |

- 아직 **수익화 전**입니다. 시청 시간 조건(4,000시간)은 넘었고, 구독자 1,000명까지는 아직 남았습니다.
- 이 숫자는 우리 채널의 결과일 뿐이고, 다른 채널에서도 똑같이 나온다는 보장은 없습니다.
- 영상 AI 생성에는 **돈(크레딧)이 듭니다**. 한 화에 수천 크레딧쯤 썼습니다. 생성 전에 꼭 견적부터 확인하세요.

## 들어 있는 것
| 폴더 | 내용 |
|---|---|
| `skills/ai-drama-studio` | 한 화를 끝까지 만드는 순서(기획 → 대본 → 인물 기준 그림 → 장면 생성 → 검수 → 편집 → 자막 → 4K → 업로드 준비) |
| `skills/korean-drama-dialogue` | 대사를 낭독체가 아닌 입말로 쓰고 다듬는 법, 검사기·듣기 도구 |
| `skills/real-drama-directing` | AI 티가 덜 나는 연출(듣는 얼굴, 손·소품 컷, 큰 표정 아끼기, 위치 고정) |
| `tools/` | 편집 목록대로 자르고 붙이기, 받아쓰기, 자막 싱크 맞추기, 자막·로고 입히기 |
| `examples/` | 편집 목록, 자막 원본, 장면 생성 문구 예시 |

## 따라 하기
### 1. 준비물
- [Claude Code](https://claude.com/claude-code) (스킬을 읽고 일을 대신 해 줍니다)
- 영상 생성 AI 서비스(대사 장면이 되는 것). 유료입니다.
- [ffmpeg](https://ffmpeg.org/), Python 3.10 이상
- 받아쓰기용: `pip install faster-whisper numpy`
- 자막 글꼴: [Pretendard](https://github.com/orioncactus/pretendard)(무료, OFL)를 받아 `fonts/` 폴더에 넣습니다.

### 2. 받기
```bash
git clone https://github.com/findphotog-gif/ai-drama-kit.git
```

### 3. 스킬 넣기
내 작업 폴더의 `.claude/skills/`에 복사합니다.
```bash
mkdir -p .claude/skills && cp -R ai-drama-kit/skills/* .claude/skills/
```
그다음 Claude Code에게 이렇게 말하면 됩니다.
> AI 드라마 1화 만들자. 장르는 회귀물, 주인공은 ○○.

### 4. 편집 도구 바로 쓰기
```bash
python3 ai-drama-kit/tools/rough_cut.py 편집목록.txt 가편집.mp4
python3 ai-drama-kit/tools/map_subs.py 자막원본.json 가편집.timeline.json 자막.json
python3 ai-drama-kit/tools/burn_subs.py 가편집.mp4 자막.json 완성.mp4
```

## 꼭 지킬 것
- 남의 영상·인물·음악·목소리를 베끼지 마세요. 실존 회사·인물은 가상 이름으로 바꾸세요.
- 유튜브에 올릴 때 AI 생성(합성) 콘텐츠 표시를 하세요.
- 같은 영상을 대량으로 찍어 올리면 수익 정지 사유가 됩니다. 한 편 한 편 정성 들여 만드세요.

## 라이선스
MIT. 마음대로 쓰고 고치고 나눠도 됩니다. 출처를 남겨 주시면 고맙겠습니다.
