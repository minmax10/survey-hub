# 설문레이더 (Survey Radar)

공공기관·기업이 공개한 **설문조사 · 경품 이벤트 · 유료 리서치**를 모아 마감 임박 순으로 보여 주는 정적 웹사이트입니다.
GitHub Pages 같은 정적 호스팅에 그대로 올릴 수 있고, 구글 애드센스 광고 슬롯이 준비되어 있습니다.

- 라이브: <https://minmax10.com/>
- 구성: HTML 1장 + CSS 2장 + JS 2장 + JSON 데이터 1장 (프레임워크·빌드 도구 없음)

---

## 1. 폴더 구조

```
.
├── index.html            # 메인(목록·필터·검색·FAQ) + SEO/OG/JSON-LD + 애드센스 슬롯
├── privacy.html          # 개인정보처리방침 (애드센스 심사 필수)
├── about.html            # 사이트 소개·선별 기준·문의 (심사 시 신뢰도에 도움)
├── 404.html              # GitHub Pages 오류 페이지
├── guides/               # 설문참여 꿀팁(매거진) — index.html 허브 + 글 3편
├── css/
│   ├── style.css         # 디자인 토큰·레이아웃·목록 카드·상세 뷰·반응형·다크모드
│   └── doc.css           # 문서형 페이지(방침·소개·404) + 매거진(글 읽기) 공통
├── js/
│   ├── app.js            # 데이터 로드 · 필터 · 검색 · 정렬 · 렌더링 · 공유
│   └── ads.js            # 애드센스 로더(플레이스홀더면 광고 영역 제거)
├── data/
│   └── surveys.json      # ★ 콘텐츠 원본 (여기만 고치면 목록이 바뀜)
├── scripts/
│   ├── build_jsonld.py   # JSON → index.html ItemList 구조화 데이터 재생성
│   └── make_og_image.py  # og-image.png / favicon.png 재생성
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
| `eligibility` | string[] | 참여 조건(연령·로그인·인증샷 등) |
| `summary` | string | 한 줄 설명 |
| `tip` | string | 참여 팁 (카드에서는 `summary` 를 표시, `tip` 은 상세 뷰와 검색에 사용) |
| `url` | string | **주최 측 원본 링크** (추적 파라미터 금지) |

> 마감이 지난 항목은 자동으로 숨겨집니다. 목록 위 ‘지난 항목 보기’로 확인할 수 있습니다.

### 상세 뷰(`?survey=<id>`)와 매거진(`/guides/`)

- 카드를 누르면 같은 페이지에서 목록이 사라지고 `?survey=<id>` 상세 뷰로 전환됩니다(`history.pushState` + `popstate`, 직접 URL 접근 지원). 상세 뷰는 `js/app.js` 가 `data/surveys.json` 으로 그리므로 **별도 HTML 파일을 만들 필요가 없습니다.**
- 상세 뷰 구성: `← 공고 목록으로` · 카테고리/출처 배지 · 경품·당첨 인원·마감·예상 소요 · 요약·참여 조건·참여 팁·참여 전 확인 · 공식 페이지 CTA · 꿀팁 글 링크 · 비슷한 마감 임박 공고 · 이전/다음 공고. `document.title` 도 공고 제목으로 바뀝니다.
- `/guides/` 는 ‘설문레이더 매거진’으로 부르는 읽기 전용 섹션입니다. 허브(`guides/index.html`) + 글 3편으로 이루어지고, 새 글은 같은 head(애드센스·canonical·OG·`Article` JSON-LD)를 복사해 추가합니다.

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
git init && git add . && git commit -m "feat: 설문레이더 초기 버전"
git branch -M main
git remote add origin https://github.com/<USER>/<REPO>.git
git push -u origin main
git push origin main:gh-pages      # gh-pages 브랜치가 생기면 Pages가 자동 게시된다
```

저장소 **Settings → Pages** 에서 Source 를 `main / (root)` 로 바꾸면 gh-pages 브랜치 없이 `git push origin main` 만으로 배포할 수 있습니다.

`.nojekyll` 이 포함되어 있어 Jekyll 처리는 생략됩니다.

도메인을 바꾸면 아래 파일의 `https://minmax10.com/` 를 함께 바꿔 주세요.
`index.html`(canonical·og:url·JSON-LD), `privacy.html`, `about.html`, `robots.txt`, `sitemap.xml`, `scripts/build_jsonld.py`.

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
