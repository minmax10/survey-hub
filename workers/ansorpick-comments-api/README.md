# ansorpick-comments-api — 앤서픽 매거진 댓글 API

Cloudflare에 배포된 댓글 Worker의 소스 백업이다. 배포된 Worker에서 가져온 원본을 그대로 저장한 것이며, 임의로 수정하지 않았다.

- Worker: `ansorpick-comments-api`
- 라우트: `minmax10.com/api/comments*`
- D1: `ansorpick-comments` (바인딩 이름 `DB`)
- Turnstile 위젯: `ansorpick-comments` (사이트키는 가이드 HTML의 `data-turnstile-sitekey`에 공개되어 있다)
- 프론트: `js/comments.js` — API `/api/comments`, 이름 1~20자, 내용 2~1000자, 비밀번호 4~20자로 Worker의 제한과 일치한다

## API

- `GET /api/comments?slug=<slug>` — 댓글 목록(등록순, 최대 200개)
- `POST /api/comments` — 댓글 등록 `{slug, nickname, content, password, turnstileToken}`
- `DELETE /api/comments` — 본인 삭제 `{id, slug, password}` 또는 관리자 삭제 헤더 `x-admin-key`
- `GET /api/comments/count?slugs=a,b` — 글별 댓글 수(최대 50개 슬러그)

서버 동작: Turnstile 검증, 같은 IP에서 10분에 3개까지 등록 제한, 링크 2개 초과 차단, 비밀번호는 HMAC-SHA256 해시로만 저장, IP는 해시만 저장한다. 자세한 내용은 `worker.js` 주석을 볼 것.

## 배포

```bash
cd workers/ansorpick-comments-api
npx wrangler deploy
```

처음 배포하거나 시크릿을 다시 설정할 때는 아래 시크릿을 Cloudflare 대시보드 또는 `wrangler secret put`으로 설정한다. 시크릿 값은 이 저장소에 절대 넣지 않는다.

## 필요한 시크릿 (이름만)

- `TURNSTILE_SECRET` — Turnstile 시크릿 키
- `ADMIN_KEY` — 관리자 삭제 키 (`x-admin-key` 헤더)
- `HASH_PEPPER` — 비밀번호·IP 해시용 서버 측 페퍼

## 주의

- 이 폴더는 `main` 브랜치(작업용)에만 있다. `gh-pages`는 게시용이므로 건드리지 않는다.
- 배포된 Worker를 바꾸면 반드시 이 폴더의 `worker.js`도 같은 내용으로 업데이트한다. 한쪽만 바꾸면 소스와 배포가 어긋난다.
