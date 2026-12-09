#!/usr/bin/env python3
"""guides/*.html 에 댓글 섹션·CSP 허용·스크립트 태그를 붙인다 (재실행해도 안전).

- guides/index.html 은 제외(글 목록 페이지).
- 이미 <section id="comments" 가 있으면 건너뛴다.
- CSP: script-src / connect-src / frame-src 에 https://challenges.cloudflare.com 추가.
- doc.css 버전을 갱신해 캐시된 옛 스타일을 밀어낸다.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GUIDES = ROOT / "guides"
SITEKEY = "0x4AAAAAAGn4G2dHAVhLA7af"
CSS_VERSION = "20261210b"
JS_VERSION = "20261210a"
TURNSTILE_ORIGIN = "https://challenges.cloudflare.com"

SECTION = """    <section id="comments" class="comments" data-slug="{slug}" data-turnstile-sitekey="{sitekey}" aria-labelledby="comments-title">
      <div class="comments-head">
        <h2 class="comments-title" id="comments-title">댓글<span class="comments-count" data-count hidden></span></h2>
        <p class="comments-note">이름과 비밀번호만으로 남길 수 있습니다. 비밀번호는 댓글을 지울 때만 쓰고, 되돌릴 수 없는 형태로 저장합니다. 이메일은 받지 않습니다.</p>
      </div>
      <form class="comment-form" novalidate>
        <div class="comment-fields">
          <p class="comment-field">
            <label for="comment-nick">이름</label>
            <input id="comment-nick" name="nickname" type="text" maxlength="20" autocomplete="nickname" placeholder="1~20자" required>
          </p>
          <p class="comment-field">
            <label for="comment-pass">삭제용 비밀번호</label>
            <input id="comment-pass" name="password" type="password" maxlength="20" autocomplete="new-password" placeholder="4~20자" required>
          </p>
        </div>
        <p class="comment-field">
          <label for="comment-body">댓글</label>
          <textarea id="comment-body" name="content" rows="4" maxlength="1000" placeholder="이 글에 대한 생각을 남겨 주세요." required></textarea>
        </p>
        <div class="comment-foot">
          <div class="comment-turnstile" data-turnstile></div>
          <button class="comment-submit" type="submit">댓글 남기기</button>
        </div>
        <p class="comment-status" data-status role="status" aria-live="polite" hidden></p>
      </form>
      <ol class="comment-list" data-list></ol>
      <p class="comment-empty" data-empty>아직 댓글이 없습니다. 첫 댓글을 남겨 보세요.</p>
      <noscript><p class="comments-note">댓글은 자바스크립트를 켜야 볼 수 있습니다.</p></noscript>
    </section>

"""

SCRIPTS = """<!-- 댓글: Cloudflare Worker + D1, 사람 확인은 Turnstile -->
<script src="../js/comments.js?v={js}" defer></script>
<script src="{origin}/turnstile/v0/api.js?render=explicit" async defer></script>
"""

CSP_RE = re.compile(r'(http-equiv="Content-Security-Policy"\s+content=")([^"]*)(")')


def add_csp_origin(content: str) -> str:
    parts = [p.strip() for p in content.split(";") if p.strip()]
    out = []
    for idx, part in enumerate(parts):
        tokens = part.split()
        name = tokens[0]
        if name in ("script-src", "connect-src", "frame-src") and TURNSTILE_ORIGIN not in tokens:
            tokens.append(TURNSTILE_ORIGIN)
        out.append(" ".join(tokens))
    return "; ".join(out) + ";"


def process(path: Path) -> str:
    html = path.read_text(encoding="utf-8")
    slug = path.stem
    changed = []

    if 'id="comments"' in html:
        return "skip"

    # 1) CSP
    m = CSP_RE.search(html)
    if not m:
        changed.append("no-csp")
    else:
        new_csp = add_csp_origin(m.group(2))
        if new_csp != m.group(2):
            html = html[: m.start(2)] + new_csp + html[m.end(2):]
            changed.append("csp")

    # 2) doc.css 버전
    html, n = re.subn(
        r'href="\.\./css/doc\.css\?v=[0-9a-z]+"',
        f'href="../css/doc.css?v={CSS_VERSION}"',
        html,
    )
    if n:
        changed.append("css")

    # 3) 댓글 섹션 — article 마지막(관련 글 아래)
    section = SECTION.format(slug=slug, sitekey=SITEKEY)
    anchor = "  </article>"
    if anchor not in html:
        return "error:no-article-end"
    if 'class="guide-foot"' not in html:
        return "error:no-guide-foot"
    html = html.replace(anchor, section + anchor, 1)
    changed.append("section")

    # 4) 스크립트 태그
    scripts = SCRIPTS.format(js=JS_VERSION, origin=TURNSTILE_ORIGIN)
    if "</body>" not in html:
        return "error:no-body"
    html = html.replace("</body>", scripts + "</body>", 1)
    changed.append("scripts")

    path.write_text(html, encoding="utf-8")
    return ",".join(changed)


def main() -> int:
    files = sorted(p for p in GUIDES.glob("*.html") if p.name != "index.html")
    if not files:
        print("no guide files", file=sys.stderr)
        return 1
    for path in files:
        print(f"{path.name}: {process(path)}")
    print(f"total files: {len(files)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
