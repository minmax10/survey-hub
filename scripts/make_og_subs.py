#!/usr/bin/env python3
"""en/og-subs.png — 공유 카드(1200×630)를 다시 만든다.

    python3 scripts/make_og_subs.py

Subscription Bleed Receipt(/en/subscription-bleed.html)의 OG 이미지.
문구·숫자를 바꾸면 이 스크립트를 고쳐 다시 실행한다.
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "en" / "og-subs.png"

MONO = "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf"
MONO_B = "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf"
SERIF = "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"

PAPER = (245, 241, 232)
CARD = (255, 253, 247)
INK = (22, 20, 13)
INK2 = (79, 72, 56)
INK3 = (111, 103, 84)
RULE = (216, 207, 186)
ACCENT = (162, 49, 28)
GREEN = (31, 74, 55)


def f(path, size):
    return ImageFont.truetype(path, size)


def spaced(draw, xy, text, font, fill, gap):
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill)
        x += draw.textlength(ch, font=font) + gap


def dashed(draw, x0, x1, y, fill, dash=4, gap=7):
    x = x0
    while x < x1:
        draw.line((x, y, min(x + dash, x1), y), fill=fill, width=2)
        x += dash + gap


def main():
    W, H = 1200, 630
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)

    left, right, top, bottom = 92, W - 92, 44, H - 44
    d.rounded_rectangle((left, top, right, bottom), radius=6, fill=CARD, outline=RULE, width=2)

    px, pright = left + 56, right - 56

    for hx in (left + 30, right - 30):
        d.ellipse((hx - 8, top + 26 - 8, hx + 8, top + 26 + 8), fill=PAPER, outline=(215, 208, 194), width=2)

    # head
    spaced(d, (px, top + 32), "ANSWER PICK / BLEED 02", f(MONO, 16), INK3, 2.4)
    date = "DEC 11, 2026"
    d.text((pright - d.textlength(date, font=f(MONO, 16)), top + 32), date, font=f(MONO, 16), fill=INK3)
    d.line((px, top + 62, pright, top + 62), fill=RULE, width=2)

    # title
    d.text((px, top + 78), "Your year of renewals.", font=f(SERIF, 46), fill=INK)

    # yearly total
    spaced(d, (px, top + 148), "THE YEAR, RENEWED", f(MONO, 13), INK3, 2.2)
    d.text((px, top + 170), "$1,265.52", font=f(MONO_B, 74), fill=INK)

    # stamp
    sx, sy = pright - 146, top + 96
    d.rectangle((sx, sy, sx + 146, sy + 64), outline=ACCENT, width=3)
    tw = d.textlength("31 h", font=f(MONO_B, 28))
    d.text((sx + (146 - tw) / 2, sy + 7), "31 h", font=f(MONO_B, 28), fill=ACCENT)
    tw = d.textlength("OF WORK, A YEAR", font=f(MONO, 8))
    d.text((sx + (146 - tw) / 2, sy + 44), "OF WORK, A YEAR", font=f(MONO, 8), fill=ACCENT)

    d.text((px, top + 252), "6 subscriptions  ·  $105.46 a month", font=f(MONO, 19), fill=INK2)
    dashed(d, px, pright, top + 288, RULE)

    # left: renewals
    bx = px + 470
    rows = [
        ("Streaming TV", "$15.49"),
        ("Music streaming", "$11.99"),
        ("AI assistant", "$20.00"),
        ("Cloud storage", "$2.99"),
        ("Gym / fitness", "$45.00"),
    ]
    y = top + 316
    for name, amount in rows:
        d.text((px, y), name, font=f(MONO, 17), fill=INK2)
        aw = d.textlength(amount, font=f(MONO_B, 17))
        d.text((px + 430 - aw, y), amount, font=f(MONO_B, 17), fill=INK)
        y += 26

    # left: share of the working year
    d.text((px, top + 470), "1.5% OF YOUR WORKING YEAR", font=f(MONO, 10), fill=INK3)
    d.rectangle((px, top + 488, px + 430, top + 496), fill=(230, 221, 201))
    d.rectangle((px, top + 488, px + 4, top + 496), fill=ACCENT)

    # right: working time
    d.text((bx, top + 300), "THAT IS, IN WORKING TIME", font=f(MONO, 11), fill=INK3)
    d.text((bx, top + 314), "3.9 days", font=f(MONO_B, 50), fill=INK)
    d.text((bx, top + 384), "31 h at $40.87 an hour", font=f(MONO, 15), fill=INK2)

    d.line((bx, top + 412, pright, top + 412), fill=RULE, width=2)
    d.text((bx, top + 422), "FIVE YEARS, INVESTED", font=f(MONO, 11), fill=INK3)
    d.text((bx, top + 436), "$7,549", font=f(MONO_B, 34), fill=INK)
    d.text((bx, top + 478), "on $6,328 paid in", font=f(MONO, 13), fill=GREEN)

    # foot
    d.line((px, bottom - 34, pright, bottom - 34), fill=RULE, width=2)
    d.text((px, bottom - 24), "minmax10.com/en", font=f(MONO, 15), fill=INK3)
    note = "estimates, not advice"
    d.text((pright - d.textlength(note, font=f(MONO, 15)), bottom - 24), note, font=f(MONO, 15), fill=INK3)

    img.save(OUT, optimize=True)
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
