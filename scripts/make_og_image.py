#!/usr/bin/env python3
"""og-image.png / favicon.png 를 다시 만드는 스크립트.

사용법:
    python3 scripts/make_og_image.py

한글 폰트가 필요합니다(기본 경로: /usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf).
문구나 색을 바꾸면 이 스크립트를 고쳐 다시 실행하세요.
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONT_PATH = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf"
MONO_PATH = "/usr/share/fonts/pickle-hwp/NotoSansMonoCJKkr-Regular.otf"

PAPER = (247, 244, 236)
INK = (23, 26, 24)
INK_2 = (92, 95, 89)
INK_3 = (150, 148, 138)
GREEN = (15, 92, 70)
GREEN_SOFT = (226, 239, 232)
LINE = (207, 198, 176)


def font(size, mono=False):
    return ImageFont.truetype(MONO_PATH if mono else FONT_PATH, size)


def text(draw, xy, value, f, fill, bold=0):
    """stroke_width 로 굵기를 흉내 낸다(폰트가 Regular 하나뿐이므로)."""
    draw.text(xy, value, font=f, fill=fill, stroke_width=bold, stroke_fill=fill)


def make_og():
    width, height = 1200, 630
    img = Image.new("RGB", (width, height), PAPER)
    draw = ImageDraw.Draw(img)

    # 오른쪽 레이더 그래픽 (은은한 장식)
    cx, cy, base_r = 985, 300, 205
    for ring, alpha in ((1.0, 60), (0.72, 45), (0.46, 90), (0.2, 130)):
        r = int(base_r * ring)
        draw.ellipse(
            [cx - r, cy - r, cx + r, cy + r],
            outline=(15, 92, 70, alpha),
            width=2,
        )
    for angle in (0, 90, 180, 270):
        import math

        rad = math.radians(angle)
        draw.line(
            [
                cx - int(base_r * math.cos(rad)),
                cy - int(base_r * math.sin(rad)),
                cx + int(base_r * math.cos(rad)),
                cy + int(base_r * math.sin(rad)),
            ],
            fill=(15, 92, 70, 35),
            width=1,
        )
    import math

    sweep = math.radians(312)
    draw.line(
        [cx, cy, cx + int(base_r * math.cos(sweep)), cy + int(base_r * math.sin(sweep))],
        fill=(15, 92, 70, 120),
        width=3,
    )
    for (bx, by, br) in ((cx - 62, cy - 54, 7), (cx + 74, cy + 31, 5), (cx - 18, cy + 96, 6)):
        draw.ellipse([bx - br, by - br, bx + br, by + br], fill=GREEN)

    # 상단 라벨
    text(draw, (72, 74), "SURVEY  RADAR", font(22, mono=True), GREEN)
    draw.line([(72, 112), (72 + 48, 112)], fill=GREEN, width=3)

    # 제목
    text(draw, (70, 140), "오늘 열린 설문·이벤트,", font(66), INK, bold=2)
    text(draw, (70, 226), "한곳에 모았습니다", font(66), INK, bold=2)

    # 부제
    text(draw, (72, 330), "마감 임박 순 · 경품·참여 조건까지 한눈에", font(30), INK_2)

    # 카테고리 칩
    chips = ["설문·투표", "기프티콘·이벤트", "고단가 리서치"]
    x = 72
    for label in chips:
        f = font(24)
        w = draw.textbbox((0, 0), label, font=f)[2]
        box = [x, 402, x + w + 44, 402 + 52]
        draw.rounded_rectangle(box, radius=26, fill=GREEN_SOFT)
        text(draw, (x + 22, 413), label, f, GREEN)
        x = box[2] + 12

    # 하단 주소
    text(draw, (72, 546), "minmax10.github.io/survey-hub", font(22, mono=True), INK_3)

    img.save(ROOT / "og-image.png", optimize=True)
    print("saved", ROOT / "og-image.png")


def make_favicon():
    size = 512
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([0, 0, size - 1, size - 1], radius=120, fill=GREEN + (255,))
    cx = cy = size // 2
    for r, w in ((150, 12), (92, 12)):
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=PAPER + (200,), width=w)
    draw.ellipse([cx - 20, cy - 20, cx + 20, cy + 20], fill=PAPER + (255,))
    draw.line([cx, cy, cx + 120, cy - 120], fill=PAPER + (255,), width=12)
    img.save(ROOT / "favicon.png")
    print("saved", ROOT / "favicon.png")


if __name__ == "__main__":
    make_og()
    make_favicon()
