# 앤서픽 (AnswerPick)

[![AnswerPick x402 API uptime on x402-list](https://x402-list.com/badge/answerpick-x402-api.svg?data=uptime)](https://x402-list.com/services/answerpick-x402-api?utm_source=badge&utm_medium=referral&utm_campaign=embed)

공공기관·기업이 공개한 **설문조사 · 경품 이벤트 · 유료 리서치**를 모아 마감 임박 순으로 보여 주는 정적 웹사이트입니다.
GitHub Pages 같은 정적 호스팅에 그대로 올릴 수 있고, 구글 애드센스 광고 슬롯이 준비되어 있습니다.

- 라이브: <https://minmax10.com/>
- 구성: 정적 HTML(목록 1장 + 공고별 페이지) + CSS 2장 + JS 2장 + JSON 데이터

---

## 1. 폴더 구조

```
.
├── index.html            # 메인(목록·필터·검색·FAQ) + SEO/OG/JSON-LD + 애드센스 슬롯
├── events/               # 공고별 정적 페이지 (<id>.html) + 전체 목록(index.html) — build_event_pages.py 가 생성
├── privacy.html          # 개인정보처리방침 (애드센스 심사 필수)
├── about.html            # 사이트 소개·선별 기준·문의 (심사 시 신뢰도에 도움)
├── 404.html              # GitHub Pages 오류 페이지
├── guides/               # 설문참여 꿀팁(매거진) — index.html 허브 + 글 25편
├── indie/                # 인디 랩 — 영문 도구 2종과 해외 인디 사례 허브
├── cases/                # 해외 인디 사례 28건 (cases.json + 검색·필터 app.js)
│   ├── cases.json        # ★ 원본은 work/indie-case-translator/cases_data.py — build_cases_json.py 로 굽는다
│   └── og-cases.png      # 공유 미리보기 이미지
├── en/                   # 영문 단일 목적 도구(/en/ 허브 · real wage · BLEED.EXE · burn-receipt)
├── css/
│   ├── style.css         # 디자인 토큰·레이아웃·목록 카드·상세 뷰·반응형·다크모드
│   └── doc.css           # 문서형 페이지(방침·소개·404) + 매거진(글 읽기) 공통
├── js/
│   ├── app.js            # 데이터 로드 · 필터 · 검색 · 정렬 · 렌더링 · 공유
│   └── ads.js            # 애드센스 로더(플레이스홀더면 광고 영역 제거)
├── data/
│   ├── surveys.json      # ★ 콘텐츠 원본 (여기만 고치면 목록이 바뀜)
│   ├── event_archive.json      # 마감돼 빠진 공고 기록 (build_event_pages.py 가 자동 관리)
│   └── collected_notices.json  # 수집기가 모은 '검토 후보' (사이트에 바로 올라가지 않음)
├── scripts/
│   ├── collect_notices.py      # 여러 사이트 최신 공고 수집 → 정규화·중복 제거·마감 정리
│   ├── collectors/             # 사이트별 파서 모듈(moapick·eventhouse·thinkcontest·ppomppu·suto)
│   ├── enrich_metadata.py      # 모든 공고에 당첨확률·소요시간·개인정보·참여 절차 메모 채우기
│   ├── home_report.py          # 01 실측 리포트(조건별 숫자 + 펼침 공고 목록) 갱신 — build_event_pages.py 가 호출
│   ├── build_event_pages.py    # events/<id>.html 생성 + 마감 페이지 유지(아카이브)
│   ├── restore_deleted_events.py # git 이력에서 지워진 공고를 아카이브로 복원(종료 안내 페이지)
│   ├── build_sitemap.py        # sitemap.xml 재생성(공고 페이지 자동 반영)
│   ├── build_cases_json.py     # 인디 사례 원본 → cases/cases.json (주제 묶음 매핑)
│   ├── build_cases_page.py     # cases.json → cases/index.html (JSON-LD·noscript 목록 포함)
│   ├── build_jsonld.py         # JSON → index.html ItemList 구조화 데이터 재생성
│   └── make_og_image.py        # og-image.png / favicon.png 재생성
├── robots.txt
├── sitemap.xml
├── ads.txt               # 애드센스 승인 후 pub ID 입력
├── site.webmanifest
├── favicon.svg / favicon.png / og-image.png
└── .nojekyll             # GitHub Pages에서 Jekyll 처리 생략
```

---

## 2. 로컬에서 보기

`data/surveys.json` 을 `fetch` 로 읽기 때문에 파일을 더블클릭하면 목록이 나오지 않습니다. 간단한 서버를 띄우세요.

```bash
python3 -m http.server 8080
# 브라우저에서 http://localhost:8080 접속
```

---

## 3. 목록 갱신하기

1. `data/surveys.json` 의 `items` 배열에 항목을 추가·수정합니다.
2. `updated` 값을 현재 시각(ISO 8601, KST)으로 바꿉니다. → 화면 상단 “○○ 기준 · 매일 갱신”에 표시됩니다.
3. 구조화 데이터를 다시 만듭니다.

```bash
python3 scripts/build_jsonld.py
```

4. 커밋 & 푸시하면 1~2분 안에 Pages에 반영됩니다.

### 항목 스키마

| 필드 | 형식 | 설명 |
|---|---|---|
| `id` | string | 고유 ID (영문·하이픈). 앵커·디버깅에 사용 |
| `title` | string | 공고 제목 (주최 측 표기 그대로) |
| `organizer` | string | 주최 기관·기업 |
| `category` | `vote` \| `gift` \| `research` | 필터 분류 |
| `tag` | string | `설문` `투표` `퀴즈` `이벤트` `체험단` `좌담회` `인터뷰` `모집` |
| `reward` | string | 경품·사례금 (공지에 적힌 값만) |
| `winners` | string | 당첨 인원 또는 모집 규모 |
| `deadline` | ISO 8601 \| `null` | 마감 시각. `null` 이면 상시/미정 |
| `deadlineNote` | string | `당첨 발표 12/15` 처럼 보조 설명 |
| `estimatedMinutes` | number \| `null` | 예상 소요 시간(분) |
| `winChance` | object | `{level: high\|mid\|low\|unknown, label: 높음\|보통\|낮음\|공고 참조, note: '400명 추첨', count}` — 당첨 인원 규모를 나눈 참고 지표 |
| `privacy` | object | `{label: '성명·연락처', level, login: bool, fields: []}` — 공고·폼에 적힌 수집 항목만. 모르면 `label: '공고 참조'` |
| `difficulty` | object | `{level: easy\|normal\|hard, label: 쉬움\|보통\|까다로움, note}` — 문항 수·로그인·자격 확인 기준 참고 표시 |
| `eligibility` | string[] | 참여 조건(연령·로그인·인증샷 등) |
| `summary` | string | 한 줄 설명 |
| `tip` | string | 참여 팁 (카드에서는 `summary` 를 표시, `tip` 은 상세 뷰와 검색에 사용) |
| `url` | string | **주최 측 원본 링크** (추적 파라미터 금지) |

> 마감이 지난 항목은 자동으로 숨겨집니다. 목록 위 ‘지난 항목 보기’로 확인할 수 있습니다.

### 공고 페이지(`/events/<id>.html`)와 매거진(`/guides/`)

- 카드를 누르면 `events/<id>.html` 로 이동합니다. 페이지는 `scripts/build_event_pages.py` 가 `data/surveys.json` 으로 만듭니다(직접 고치지 마세요 — 다음 빌드에 덮어씁니다).
- 페이지 구성: 보안 메타 헤더(CSP 등, `guides/index.html` 값을 그대로 복사) · 애드센스 `<head>` 로더 · canonical/OG/Twitter · JSON-LD(WebPage·Breadcrumb·Organization, 접수 시작일을 알 수 있으면 Event) · 당첨확률/소요/개인정보/참여 조건 요약 · 요약·참여 조건·참여 팁·참여 전 확인 · 공식 링크(`rel="noopener noreferrer") · 실전 가이드 카드 2편 · 지금 참여 가능한 비슷한 이벤트 카드 4개.
- 제목·설명은 `seo_title`/`seo_description` 이 만든다. `제목 — 경품·당첨 인원·마감` 형태로 검색 스니펫에서 바로 값이 보이게 하고, 공고별로 다르게 쓰고 싶으면 `surveys.json` 항목에 `seoTitle`·`seoDescription` 을 넣으면 그 값이 우선한다.
- 마감돼 `surveys.json` 에서 빠진 공고는 `data/event_archive.json` 에 남는다. `build_event_pages.py` 가 그 공고의 `events/<id>.html` 을 지우지 않고 "해당 설문·이벤트는 마감(종료)되었습니다" 안내 + `지금 진행 중인 설문·이벤트 보러가기` 버튼 + 지금 접수 중인 공고 4건으로 다시 그려 HTTP 200 으로 유지한다(검색 유입 자산 보존). 목록·`sitemap.xml` 에는 넣지 않는다.
- 2026-12-11 이전 회차가 `events/<id>.html` 을 직접 지워 아카이브에 기록이 없는 공고는 `python3 scripts/restore_deleted_events.py` 로 `data/surveys.json` 의 git 이력에서 되살린다(같은 종료 안내 페이지로 생성).
- 마감일이 아직 남았는데 목록에서 빠진 건(중복·정정)은 `closedReason: moved` 로 두고 같은 제목의 공고 페이지로 보낸다.
- 공고된 마감일이 남았는데 주최 측이 먼저 접수를 닫은 경우는 `closedReason: early` 로 아카이브에 넣는다. 마감 페이지가 "이미 지났습니다" 대신 "주최 측이 더 일찍 접수를 닫았습니다"로 그려지고, `closedNote` 에 확인한 날짜·경로를 적는다(예: `ai-assistant-interview-2026`).
- `events/index.html` 은 전체 공고를 분류별로 모은 목록입니다. `sitemap.xml` 은 `scripts/build_sitemap.py` 가 마감이 지나지 않은 공고만 넣습니다.
- 예전 공유 링크(`?survey=<id>`)도 계속 열립니다(같은 화면에서 상세 뷰로 전환, canonical 은 홈).
- `/guides/` 는 ‘앤서픽 매거진’으로 부르는 읽기 전용 섹션입니다. 허브(`guides/index.html`) + 글 25편(2026-12-12 기준)으로 이루어지고, 새 글은 같은 head(애드센스·canonical·OG·`Article` JSON-LD)를 복사해 추가합니다. 도해는 `scripts/make_guide_figures_*.py` 가 `assets/guides/` 에 만듭니다.

---

### 수집 → 반영 → 빌드 순서

```bash
# 1) 여러 사이트에서 최신 공고 '후보' 모으기 (사이트에 바로 올라가지 않습니다)
python3 scripts/collect_notices.py --limit 20
#    → data/collected_notices.json · 소스별 상태/신규 건수 표

# 2) 후보 중 실을 공고를 주최 기관 원문에서 확인하고 data/surveys.json 에 추가

# 3) 미리보기(당첨확률·소요시간·개인정보·참여 절차 메모) 채우기
python3 scripts/enrich_metadata.py

# 4) 공고 페이지·구조화 데이터·사이트맵
python3 scripts/build_event_pages.py
python3 scripts/build_jsonld.py
python3 scripts/build_sitemap.py
```

수집기 원칙

- 수집 결과는 **검토 후보**입니다. 사이트에 싣는 값은 주최 기관 원문에서 다시 확인한 것만 `surveys.json` 에 넣습니다(자동 게재 없음).
- 모르는 값은 비워 두고 `공고 참조`로 표시합니다. 추정해서 채우지 않습니다.
- **슈퍼투데이(suto.co.kr)는 푸터에서 자동 수집·타 서비스 이용을 명시적으로 금지**합니다. 그래서 `collectors/suto.py` 는 값을 가져오지 않고 그 사실만 보고합니다(운영진 허락·API 없이는 수집하지 않습니다).
- 뽐뿌는 robots.txt 가 `/zboard/` 를 허용하지만 이 작업 환경(해외 회선)에서는 403 으로 막힙니다. 접속되는 환경에서만 값을 긁습니다.
- 요청은 목록 1장(씽굿은 sitemap + 상세 몇 장)만, 요청 사이 1초 간격으로 보냅니다.

---

## 4. 애드센스 연결 (승인 후 3분)

1. 애드센스에서 **게시자 ID**(`ca-pub-0000000000000000`)와 **디스플레이 광고 단위 ID**(`1234567890`)를 만듭니다.
2. `index.html` 맨 첫 줄의 `<html>` 태그에서 두 값을 바꿉니다.

```html
<html lang="ko" data-ads-client="ca-pub-0000000000000000" data-ads-slot="1234567890">
```

3. `ads.txt` 의 주석을 풀고 pub ID를 넣습니다.

```
google.com, pub-0000000000000000, DIRECT, f08c47fec0942fa0
```

4. 푸시 후 애드센스 **사이트 → 사이트 추가**에서 `minmax10.github.io/survey-hub` 를 등록하고 심사를 요청합니다.

동작 방식
- 값이 `ca-pub-XXXXXXXXXXXXXXXX` 그대로면 `js/ads.js` 가 광고 영역을 **DOM에서 제거**합니다(승인 전 빈 광고칸 방지).
- 값이 채워지면 광고 스크립트를 불러오고 상단·하단 슬롯을 초기화합니다.
- 광고는 `광고` 라벨과 함께 본문과 분리되어 있고, 클릭을 유도하는 문구·배치는 넣지 않았습니다(정책 준수).

---

## 5. GitHub Pages 배포 (현재 배포됨)

- 라이브: <https://minmax10.com/>
- 저장소: `minmax10/survey-hub` (public)
- Pages 설정: **Source = `gh-pages` 브랜치 / (root)**

이 저장소는 이미 위 주소로 게시되어 있습니다. GitHub 연결 토큰에 Pages API 권한이 없어
`gh-pages` 브랜치 푸시로 최초 게시를 열었기 때문에, **게시 브랜치는 `gh-pages`** 이고 `main` 은 작업 이력용입니다.

### 갱신할 때

```bash
git add -A
git commit -m "feat: 12/09 마감 항목 3건 추가"
git push origin main
git push origin main:gh-pages     # 게시 브랜치 동기화 → 1~2분 뒤 라이브 반영
```

### 새로 만들 때(다른 저장소에 배포)

```bash
git init && git add . && git commit -m "feat: 앤서픽 초기 버전"
git branch -M main
git remote add origin https://github.com/<USER>/<REPO>.git
git push -u origin main
git push origin main:gh-pages      # gh-pages 브랜치가 생기면 Pages가 자동 게시된다
```

저장소 **Settings → Pages** 에서 Source 를 `main / (root)` 로 바꾸면 gh-pages 브랜치 없이 `git push origin main` 만으로 배포할 수 있습니다.

`.nojekyll` 이 포함되어 있어 Jekyll 처리는 생략됩니다.

도메인을 바꾸면 아래 파일의 `https://minmax10.com/` 를 함께 바꿔 주세요.
`index.html`(canonical·og:url·JSON-LD), `privacy.html`, `about.html`, `robots.txt`, `sitemap.xml`, `scripts/build_jsonld.py`, `scripts/build_event_pages.py`, `scripts/build_sitemap.py`.

```bash
grep -rl "minmax10.github.io/survey-hub" . --exclude-dir=.git | xargs sed -i 's|https://minmax10.com|https://내도메인|g'
python3 scripts/build_jsonld.py
```

---

## 6. 검색엔진 등록 (SEO)

- **구글 서치콘솔**: 속성 추가 → `index.html` 의 `google-site-verification` 주석을 풀고 코드 입력 → `sitemap.xml` 제출.
- **네이버 서치어드바이저**: 사이트 등록 → `naver-site-verification` 메타 입력 → 사이트맵 제출.
- 이미 적용된 SEO 요소
  - `<title>`, `meta description`, `keywords`, `canonical`, `robots(max-image-preview)`
  - Open Graph / Twitter Card + 1200×630 `og-image.png`
  - JSON-LD: `WebSite`, `Organization`, `CollectionPage`, `FAQPage`, `ItemList`(전체 항목)
  - 시맨틱 마크업(`header`/`main`/`section`/`article`/`footer`), `h1` 1개, 스킵 링크, `aria-*`
  - 하단 정보성 콘텐츠(선별 기준·참여 전 확인사항·FAQ 8문항)

---

## 7. 커스터마이즈

- **색·타이포**: `css/style.css` 상단 `:root` 토큰만 바꾸면 전체에 반영됩니다(다크모드 값도 함께).
- **문구·FAQ**: `index.html` 의 `#guide`, `#check`, `#faq` 섹션. FAQ를 고치면 같은 내용을 JSON-LD `FAQPage` 에도 반영하세요.
- **OG 이미지**: `scripts/make_og_image.py` 의 문구·색을 고친 뒤 `python3 scripts/make_og_image.py`.

---

## 8. 운영 원칙 (꼭 지켜 주세요)

- 공개된 공식 공고만 싣습니다. 개인 게시글·재배포 캡처·출처 불명 링크는 넣지 않습니다.
- 경품·마감일·인원은 **공지에 적힌 값만** 적습니다. 추정값을 사실처럼 쓰지 않습니다.
- 참여 링크에는 제휴·추적 파라미터를 붙이지 않습니다.
- 방문자의 개인정보(이름·연락처·계정·잔액·응모 이력)는 사이트에 넣지 않습니다. 이 저장소는 공개 저장소입니다.
- 설문 응답 대행·자동 응모·부정 클릭 유도 코드는 넣지 않습니다.

---

## 9. 라이선스

코드는 자유롭게 사용하세요. 목록에 실린 각 공고의 내용과 상표는 해당 기관·기업에 귀속됩니다.
