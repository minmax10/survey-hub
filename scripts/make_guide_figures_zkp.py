#!/usr/bin/env python3
"""특집 「신원은 안 밝히고 '사람'만 증명하는 법 — 영지식 증명(ZKP)과 다음 웹」 도해 2장을 만든다 (1200x675 webp).

    python3 scripts/make_guide_figures_zkp.py

assets/guides/zkp-next-web-1.webp  연령 확인: 신분증 사본이 오가는 것 vs 영지식 증명이 오가는 것
assets/guides/zkp-next-web-2.webp  확인 방식 네 가지가 증명하는 것 · 숨기는 것 · 믿어야 하는 것
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUTDIR = ROOT / "assets" / "guides"
KR = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"

W, H = 1200, 675
PAPER = (255, 255, 255)
INK = (22, 20, 13)
INK2 = (79, 72, 56)
INK3 = (128, 120, 100)
RULE = (224, 216, 198)
SOFT = (247, 244, 237)
ACCENT = (162, 49, 28)
GREEN = (39, 74, 45)

_cache: dict[int, ImageFont.FreeTypeFont] = {}


def f(size: int) -> ImageFont.FreeTypeFont:
    if size not in _cache:
        _cache[size] = ImageFont.truetype(KR, size)
    return _cache[size]


def text(d, xy, s, size, fill=INK, bold=False, anchor="la"):
    d.text(xy, s, font=f(size), fill=fill, anchor=anchor,
           stroke_width=1 if bold else 0, stroke_fill=fill)


def frame(kicker, title, sub):
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle((48, 34, 96, 40), fill=ACCENT)
    text(d, (48, 56), kicker, 19, INK3)
    text(d, (48, 86), title, 40, INK, bold=True)
    if sub:
        text(d, (48, 144), sub, 21, INK2)
    return img, d


def foot(d, source):
    d.line((48, 618, W - 48, 618), fill=RULE, width=1)
    text(d, (48, 630), source, 15, INK3)
    text(d, (W - 48, 630), "minmax10.com", 15, INK3, anchor="ra")


def wrap(d, s, size, maxw):
    """공백 단위로 먼저 줄을 나누고, 한 단어가 너무 길 때만 글자 단위로 자른다."""
    lines = []
    for para in s.split("\n"):
        cur = ""
        for word in para.split(" "):
            cand = word if not cur else cur + " " + word
            if d.textlength(cand, font=f(size)) <= maxw:
                cur = cand
                continue
            if cur:
                lines.append(cur)
                cur = ""
            if d.textlength(word, font=f(size)) <= maxw:
                cur = word
            else:
                for ch in word:
                    if d.textlength(cur + ch, font=f(size)) > maxw:
                        lines.append(cur)
                        cur = ch
                    else:
                        cur += ch
        if cur:
            lines.append(cur)
    return lines


def wrapped(d, xy, s, size, maxw, fill=INK, bold=False, lh=None):
    x, y = xy
    lh = lh or int(size * 1.42)
    for i, line in enumerate(wrap(d, s, size, maxw)):
        text(d, (x, y + i * lh), line, size, fill, bold=bold)
    return y + len(wrap(d, s, size, maxw)) * lh


# ---------------------------------------------------------------- zkp-1
def fig_age_check():
    img, d = frame(
        "앤서픽 매거진 · 특집 · 규제와 기술",
        "신분증 대신 '조건 충족'만 보냅니다",
        "연령 확인 한 번에 오가는 정보. 문서를 통째로 주는 쪽과, 조건만 증명하는 쪽.",
    )
    top, bottom = 182, 546
    panels = [
        (48, 588, "지금의 확인", "문서를 통째로", ACCENT),
        (612, 1152, "영지식 증명", "조건만", GREEN),
    ]
    for x0, x1, head, tag, color in panels:
        d.rectangle((x0, top, x1, bottom), outline=RULE, width=1, fill=(252, 251, 248))
        d.rectangle((x0, top, x0 + 6, bottom), fill=color)
        text(d, (x0 + 24, top + 16), head, 27, INK, bold=True)
        text(d, (x1 - 22, top + 26), tag, 17, color, bold=True, anchor="ra")
        d.line((x0 + 24, top + 62, x1 - 22, top + 62), fill=RULE, width=1)

    # 왼쪽 패널: 지금의 확인
    x = 72
    text(d, (x, 258), "서버가 받는 것", 15, INK3)
    text(d, (x, 282), "이름 · 생년월일 · 신분증 번호", 19, INK)
    text(d, (x, 310), "얼굴 사진 · 주소", 19, INK)
    d.line((x, 344, 564, 344), fill=RULE, width=1)
    text(d, (x, 354), "서버가 확인하는 것", 15, INK3)
    text(d, (x, 378), "문서가 진짜인지, 만 18세가 넘는지", 19, INK2)
    d.line((x, 412, 564, 412), fill=RULE, width=1)
    text(d, (x, 422), "남는 것", 15, INK3)
    text(d, (x, 446), "신원과 방문 기록이 한 계정에 묶인다", 19, INK2)
    d.rectangle((x, 486, 564, 530), fill=SOFT)
    text(d, (x + 14, 496), "확인에 쓰지 않은 항목까지 서버에 쌓인다.", 16, INK2)

    # 오른쪽 패널: 영지식 증명
    x = 636
    text(d, (x, 258), "서버가 받는 것", 15, INK3)
    text(d, (x, 282), "만 18세 이상 — 참", 21, GREEN, bold=True)
    text(d, (x, 314), "검증에 필요한 공개값 · 요청 난수", 18, INK)
    d.line((x, 344, 1128, 344), fill=RULE, width=1)
    text(d, (x, 354), "서버가 보지 못하는 것", 15, INK3)
    text(d, (x, 378), "이름 · 생년월일 · 여권번호 · 얼굴", 19, INK2)
    d.line((x, 412, 1128, 412), fill=RULE, width=1)
    text(d, (x, 422), "남는 것", 15, INK3)
    text(d, (x, 446), "서비스마다 다른 가명 하나 (선택)", 19, INK2)
    d.rectangle((x, 486, 1128, 530), fill=SOFT)
    text(d, (x + 14, 496), "서명과 유효기간은 증명 안에서 확인한다.", 16, INK2)

    # 하단 정리 띠
    d.rectangle((48, 556, W - 48, 606), outline=RULE, width=1, fill=PAPER)
    text(d, (68, 564), "뿌리는 같습니다. 발급기관의 서명과 유효기간을 확인하는 일은 그대로이고,",
         17, INK)
    text(d, (68, 586), "영지식 증명은 그 확인에 필요 없는 부분만 지웁니다.", 17, INK2)
    foot(d, "자료: EU Age Verification Blueprint Annex A·B(2026), ZKPassport, Frigo & shelat, Anonymous Credentials from ECDSA(2026).")
    return img


# ---------------------------------------------------------------- zkp-2
def fig_what_each_proves():
    img, d = frame(
        "앤서픽 매거진 · 특집 · 규제와 기술",
        "무엇을 증명하고, 무엇을 믿어야 하나",
        "확인 방식 네 가지가 서버에 보여 주는 것과 감추는 것.",
    )
    cols = [(60, "방식"), (296, "증명하는 것"), (612, "숨기는 것"), (898, "무엇을 믿어야 하나")]
    y_head = 184
    d.rectangle((48, y_head, W - 48, y_head + 34), fill=SOFT)
    for cx, name in cols:
        text(d, (cx, y_head + 6), name, 15, INK3)

    rows = [
        ("Privacy Pass", "RFC 9576~9578",
         "이미 확인을 통과한 발급자의 토큰이다",
         "어느 사용자인지, 어디서 받았는지",
         "발급자와 확인자(Attester)의 서명", ACCENT),
        ("ZK 연령 증명", "EU 연령확인 · Google Wallet · ZKPassport",
         "만 18세 이상, 국적 등 요청한 조건",
         "이름 · 생년월일 · 여권번호 · 서명", 
         "정부·여권 발급기관의 원본 서명과 유효기간", GREEN),
        ("Semaphore · World ID", "그룹 구성원 증명과 널리파이어",
         "확인된 그룹의 구성원이다. 이 행동은 한 번",
         "그룹 안의 어느 구성원인지",
         "그룹 등록(오비 홍채 등)과 발급자", ACCENT),
        ("패스키", "WebAuthn (W3C 권고)",
         "이 사이트 계정의 열쇠를 가진 기기다",
         "개인키 (사이트마다 다른 열쇠)",
         "사이트 계정과 기기. 조건 충족은 말하지 못한다", INK2),
    ]
    y = y_head + 34
    rh = 94
    for title, sub, proves, hides, trusts, color in rows:
        d.rectangle((48, y, W - 48, y + rh), outline=RULE, width=1)
        d.rectangle((48, y, 54, y + rh), fill=color)
        text(d, (cols[0][0], y + 18), title, 20, INK, bold=True)
        wrapped(d, (cols[0][0], y + 48), sub, 12, 224, INK3, lh=17)
        wrapped(d, (cols[1][0], y + 22), proves, 16, 302, INK, lh=23)
        wrapped(d, (cols[2][0], y + 22), hides, 16, 272, INK2, lh=23)
        wrapped(d, (cols[3][0], y + 22), trusts, 15, 238, INK2, lh=22)
        y += rh

    foot(d, "자료: RFC 9576~9578 · W3C WebAuthn Level 3(2026) · EU Age Verification Blueprint Annex B · World ID 4.0 사양 · Semaphore 문서")
    return img


def main():
    jobs = [
        (fig_age_check, "zkp-next-web-1.webp"),
        (fig_what_each_proves, "zkp-next-web-2.webp"),
    ]
    OUTDIR.mkdir(parents=True, exist_ok=True)
    for fn, name in jobs:
        img = fn()
        path = OUTDIR / name
        img.save(path, "WEBP", quality=90, method=6)
        print(f"{path.relative_to(ROOT)}  {path.stat().st_size // 1024}KB")


if __name__ == "__main__":
    main()
