#!/usr/bin/env python3
"""매거진 글 하단에 재방문 구독(RSS) 배너와 복사 스크립트를 붙인다.

    python3 scripts/add_subscribe_banner.py

- 대상: guides/*.html (index.html 제외)
- 이미 배너가 있는 글은 건너뛴다(멱등).
- 배너는 글 본문(guide-foot) 뒤, 댓글 영역 앞에 들어간다.
- 스크립트는 `</body>` 앞에 한 줄 추가한다(인라인 금지 CSP 때문에 외부 파일).
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GUIDES = ROOT / "guides"
SCRIPT_TAG = '<script src="../js/subscribe.js?v=20261231a" defer></script>'

BANNER = '''    <aside class="subscribe" aria-labelledby="subscribe-title">
      <p class="subscribe-kicker">재방문 구독</p>
      <h2 class="subscribe-title" id="subscribe-title">새 공고가 올라오면 RSS로 받아 보세요</h2>
      <p class="subscribe-desc">공고 목록과 매거진을 RSS 리더(Feedly, Inoreader 등)에 넣으면 새 글이 올라올 때 바로 받을 수 있어요. 가입도, 이메일 주소도 필요 없습니다.</p>
      <div class="subscribe-actions">
        <a class="subscribe-rss" href="../rss.xml" type="application/rss+xml"><span class="rss-ico" aria-hidden="true">RSS</span> RSS 구독</a>
        <button class="subscribe-copy" type="button" data-copy-rss="https://minmax10.com/rss.xml" aria-label="RSS 주소 복사">주소 복사</button>
      </div>
      <p class="subscribe-url"><code>https://minmax10.com/rss.xml</code></p>
      <p class="subscribe-note">텔레그램·이메일 알림은 준비 중입니다. 지금은 RSS로 새 공고를 받아 보세요.</p>
    </aside>

'''


def main() -> int:
    added_banner = 0
    added_script = 0
    skipped = 0
    for path in sorted(GUIDES.glob("*.html")):
        if path.name == "index.html":
            continue
        html = path.read_text(encoding="utf-8")
        changed = False
        if 'class="subscribe"' not in html:
            marker = '    <section id="comments"'
            if marker not in html:
                print(f"건너뜀(댓글 영역 없음): {path.name}")
                skipped += 1
                continue
            html = html.replace(marker, BANNER + marker, 1)
            added_banner += 1
            changed = True
        if "js/subscribe.js" not in html:
            if "</body>" not in html:
                print(f"건너뜀(</body> 없음): {path.name}")
                skipped += 1
                continue
            html = html.replace("</body>", SCRIPT_TAG + "\n</body>", 1)
            added_script += 1
            changed = True
        if changed:
            path.write_text(html, encoding="utf-8")
    print(f"배너 {added_banner}편 · 스크립트 {added_script}편 추가 · 건너뜀 {skipped}편")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
