#!/usr/bin/env python3
"""모든 HTML <head>에 GA4(G-4FF2WR5F5H) 로더를 넣고 CSP를 함께 넓힌다.

- 대상: 루트·하위 폴더의 *.html (drafts/ 제외)
- 이미 G-4FF2WR5F5H 가 있으면 건너뛴다(중복 삽입 방지).
- 인라인 스크립트는 CSP(script-src 에 'unsafe-inline' 없음)에서 막히므로,
  표준 async 태그 + 외부 js/ga.js 조합으로 넣는다(표준 스니펫과 같은 실행 순서).
- 기존 허용 목록(애드센스·Cloudflare·Turnstile·폰트 CDN)은 지우지 않고 덧붙이기만 한다.
"""
import pathlib
import re
import sys

GA_ID = "G-4FF2WR5F5H"
GTM_SRC = f'<script async src="https://www.googletagmanager.com/gtag/js?id={GA_ID}"></script>'

SCRIPT_SRC_ADD = ["https://www.googletagmanager.com"]
CONNECT_SRC_ADD = [
    "https://www.google-analytics.com",
    "https://*.google-analytics.com",
    "https://*.analytics.google.com",
    "https://www.googletagmanager.com",
]
IMG_SRC_ADD = ["https://www.google-analytics.com", "https://www.googletagmanager.com"]

ADS_LINE = re.compile(
    r'^\s*<script async src="https://pagead2\.googlesyndication\.com/pagead/js/adsbygoogle\.js\?client=[^"]+" crossorigin="anonymous"></script>\s*$',
    re.M,
)
CSP_TAG = re.compile(r'(<meta http-equiv="Content-Security-Policy" content=")([^"]+)(">)')


def ga_block(depth: int) -> str:
    prefix = "" if depth == 0 else "../" * depth
    return f'{GTM_SRC}\n<!-- GA4: CSP 때문에 인라인 대신 외부 파일로 큐를 채운다 -->\n<script src="{prefix}js/ga.js"></script>'


def add_tokens(directive: str, tokens: list[str]) -> str:
    present = directive.split()
    missing = [t for t in tokens if t not in present]
    if not missing:
        return directive
    return directive.rstrip() + " " + " ".join(missing)


def patch_csp(csp: str) -> str:
    parts = [p.strip() for p in csp.split(";") if p.strip()]
    out = []
    for part in parts:
        name, _, value = part.partition(" ")
        if name == "script-src":
            part = add_tokens(part, SCRIPT_SRC_ADD)
        elif name == "connect-src":
            part = add_tokens(part, CONNECT_SRC_ADD)
        elif name == "img-src" and not re.search(r"(^|\s)https:(\s|$)", value):
            part = add_tokens(part, IMG_SRC_ADD)
        out.append(part)
    return "; ".join(out)


def main() -> int:
    root = pathlib.Path(".")
    files = sorted(
        p for p in root.rglob("*.html")
        if "drafts" not in p.parts and ".git" not in p.parts
    )
    changed, skipped, failed = [], [], []
    for f in files:
        text = f.read_text(encoding="utf-8")
        notes = []
        if GA_ID in text:
            skipped.append(str(f))
            continue
        m = ADS_LINE.search(text)
        if not m:
            failed.append(f"{f}: 애드센스 로더 줄을 찾지 못함")
            continue
        depth = len(f.relative_to(root).parts) - 1
        text = text[: m.end()] + "\n" + ga_block(depth) + text[m.end():]

        def csp_repl(match):
            new = patch_csp(match.group(2))
            if new != match.group(2):
                notes.append("csp")
            return match.group(1) + new + match.group(3)

        text, n = CSP_TAG.subn(csp_repl, text)
        if n != 1:
            failed.append(f"{f}: CSP 메타태그 {n}개")
            continue
        f.write_text(text, encoding="utf-8")
        changed.append(str(f))

    print(f"대상 {len(files)}개 · 수정 {len(changed)}개 · 이미 있음 {len(skipped)}개 · 실패 {len(failed)}개")
    for row in failed:
        print("  실패:", row)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
