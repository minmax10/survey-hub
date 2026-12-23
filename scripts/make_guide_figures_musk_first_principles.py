#!/usr/bin/env python3
"""특집 「일론 머스크는 100만 달러를 만들기 전에 두려움부터 숫자로 적었다」 도해 2장(1200x675 webp).

    python3 scripts/make_guide_figures_musk_first_principles.py

assets/guides/musk-first-principles-1.webp  네 갈래 곱셈(대표 이미지 겸 OG)
assets/guides/musk-first-principles-2.webp  첫 7일 실행표 + 100만 달러까지의 계단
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


def wrap(d, s, size, maxw):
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


def header(d, kicker, title_lines, sub):
    d.rectangle((48, 34, 96, 40), fill=ACCENT)
    text(d, (48, 54), kicker, 18, INK3)
    y = 88
    for line in title_lines:
        text(d, (48, y), line, 44, INK, bold=True)
        y += 58
    text(d, (48, y + 6), sub, 21, INK2)


def footer(d, date="발행 2026.12.23"):
    d.line((48, 618, W - 48, 618), fill=RULE, width=1)
    text(d, (48, 630), f"{date} · 앤서픽 편집부", 15, INK3)
    text(d, (W - 48, 630), "minmax10.com", 15, INK3, anchor="ra")


def figure1():
    """100만 달러는 마법이 아니라 곱셈 — 네 갈래."""
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    header(
        d,
        "앤서픽 매거진 · 특집 · 수익화",
        ["100만 달러는 마법이 아니라", "곱셈이었다"],
        "일론 머스크의 제1원칙 사고 — AI로 첫 1,000달러까지",
    )

    rows = [
        ("10,000명", "$100", "100만 달러", False),
        ("1,000명", "$1,000", "100만 달러", False),
        ("100곳", "$10,000", "100만 달러", False),
        ("84명", "매달 $1,000", "100만 달러", True),
    ]
    top, h, gap = 248, 56, 10
    for i, (a, b, c, hi) in enumerate(rows):
        y = top + i * (h + gap)
        color = ACCENT if hi else RULE
        fill = SOFT if hi else (252, 251, 248)
        for x0, x1, label in ((48, 372, a), (420, 760, b), (810, 1152, c)):
            d.rectangle((x0, y, x1, y + h), outline=color, width=2 if hi else 1, fill=fill)
            text(d, ((x0 + x1) // 2, y + h // 2), label, 22, INK, bold=(hi or label == a), anchor="mm")
        text(d, (396, y + h // 2), "×", 22, INK3, anchor="mm")
        text(d, (785, y + h // 2), "=", 22, INK3, anchor="mm")

    d.rectangle((48, 532, W - 48, 596), outline=RULE, width=1, fill=SOFT)
    text(d, (68, 544), "두려움은 숫자로 적으면 작아진다. 한 달 $30으로 버티는 실험부터.", 18, INK)
    text(d, (68, 570), "초보자는 마지막 갈래 — 84명에게 매달 1,000달러.", 15, INK3)
    footer(d)
    return img


def figure2():
    """첫 7일 실행표 + 100만 달러까지의 네 계단."""
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    header(
        d,
        "앤서픽 매거진 · 특집 · 수익화",
        ["첫 7일, 그리고 100만 달러까지의", "네 계단"],
        "1,000달러는 수익이 아니라 누군가 돈을 냈다는 증명",
    )

    days = [
        ("1일", "최악의 경우를 숫자로 적고 경로 고르기"),
        ("2일", "AI에게 물어 제안 하나·가격 하나 정하기"),
        ("3일", "결과물 데모를 AI로 만들기"),
        ("4일", "필요한 업체 50곳 적기"),
        ("5일", "25곳에 데모와 가격 보내기"),
        ("6일", "나머지 25곳에 보내고 유료 시험 제안"),
        ("7일", "첫 고객에게 납품하고 소개 부탁"),
    ]
    text(d, (48, 248), "첫 7일", 26, INK, bold=True)
    for i, (day, body) in enumerate(days):
        y = 296 + i * 40
        d.rectangle((48, y - 2, 112, y + 28), outline=RULE, width=1, fill=SOFT)
        text(d, (80, y + 13), day, 16, ACCENT, bold=True, anchor="mm")
        text(d, (126, y + 13), body, 17, INK, anchor="lm")

    tiers = [
        ("$1,000", "누군가 돈을 냈다", 640, 920, 456),
        ("$10,000", "다른 고객에게 반복된다", 670, 990, 382),
        ("$100,000", "나 없이 굴러가는 시스템", 700, 1070, 308),
        ("$1,000,000", "고객이 늘고 단가가 오른다", 730, 1152, 234),
    ]
    for i, (amount, desc, x0, x1, y) in enumerate(tiers):
        hi = i == 3
        d.rectangle((x0, y, x1, y + 64), outline=ACCENT if hi else RULE, width=2 if hi else 1,
                    fill=SOFT if hi else (252, 251, 248))
        text(d, (x0 + 18, y + 10), amount, 24, INK, bold=True)
        text(d, (x0 + 18, y + 38), desc, 14, INK3)
    text(d, (640, 530), "84명 × 매달 $1,000 = 연 100만 달러", 15, INK3)
    text(d, (640, 214), "100만 달러까지의 계단", 16, INK3)

    d.rectangle((48, 578, W - 48, 608), outline=RULE, width=1, fill=SOFT)
    text(d, (64, 585), "8일 차엔 누가 답했고 누가 냈는지 보고, 한 가지만 바꿔 다시 돌린다.", 15, INK2)
    footer(d)
    return img


def main():
    OUTDIR.mkdir(parents=True, exist_ok=True)
    for name, img in (
        ("musk-first-principles-1.webp", figure1()),
        ("musk-first-principles-2.webp", figure2()),
    ):
        path = OUTDIR / name
        img.save(path, "WEBP", quality=90, method=6)
        print(f"{path.relative_to(ROOT)}  {path.stat().st_size // 1024}KB")


if __name__ == "__main__":
    main()
