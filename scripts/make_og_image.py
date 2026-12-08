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
CARD = (255, 255, 255)


def font(size, mono=False):
    return ImageFont.truetype(MONO_PATH if mono else FONT_PATH, size)


def text(draw, xy, value, f, fill, bold=0):
    """stroke_width 로 굵기를 흉내 낸다(폰트가 Regular 하나뿐이므로)."""
    draw.text(xy, value, font=f, fill=fill, stroke_width=bold, stroke_fill=fill)


def make_og():
    width, height = 1200, 630
    img = Image.new("RGB", (width, height), PAPER)
    draw = ImageDraw.Draw(img)

    # 오른쪽 응답지 카드 (브랜드 '앤서픽' — 답을 고르는 장면)
    card = [806, 148, 1128, 470]
    draw.rounded_rectangle(
        [card[0] + 4, card[1] + 8, card[2] + 4, card[3] + 8], radius=30, fill=(232, 227, 214)
    )
    draw.rounded_rectangle(card, radius=30, fill=CARD, outline=LINE, width=2)

    rows = [
        (0.78, False),
        (0.52, True),
        (0.66, False),
    ]
    row_y = 206
    for ratio, picked in rows:
        cy = row_y
        cx = card[0] + 44
        if picked:
            draw.ellipse([cx - 15, cy - 15, cx + 15, cy + 15], fill=GREEN)
            draw.line(
                [cx - 7, cy, cx - 2, cy + 6, cx + 8, cy - 7],
                fill=CARD,
                width=4,
                joint="curve",
            )
            bar = GREEN
        else:
            draw.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], outline=LINE, width=3)
            bar = LINE
        bar_w = int((card[2] - card[0] - 96) * ratio)
        draw.rounded_rectangle(
            [cx + 32, cy - 7, cx + 32 + bar_w, cy + 7], radius=7, fill=bar
        )
        row_y += 74

    # 카드 안 하단 라벨
    draw.line([card[0] + 40, 388, card[2] - 40, 388], fill=(236, 231, 220), width=2)
    text(draw, (card[0] + 40, 410), "오늘 마감  ·  조건 확인됨", font(21), INK_3)

    # 상단 워드마크
    brand_font = font(27)
    text(draw, (70, 64), "앤서픽", brand_font, GREEN, bold=1)
    brand_w = int(draw.textbbox((0, 0), "앤서픽", font=brand_font)[2])
    text(draw, (70 + brand_w + 20, 72), "ANSWER  PICK", font(19, mono=True), GREEN)

    # 제목 (첫 화면 H1)
    title_lines = ["헛걸음 없이 골라", "참여하는 공공기관", "설문·리서치"]
    title_font = font(62)
    y = 132
    for line in title_lines:
        text(draw, (68, y), line, title_font, INK, bold=2)
        y += 76

    # 부제
    text(draw, (72, 384), "마감 임박 순 · 경품·참여 조건까지 한눈에", font(28), INK_2)

    # 카테고리 칩
    chips = ["설문·투표", "기프티콘·이벤트", "고단가 리서치"]
    x = 72
    for label in chips:
        f = font(23)
        w = draw.textbbox((0, 0), label, font=f)[2]
        box = [x, 444, x + w + 44, 444 + 50]
        draw.rounded_rectangle(box, radius=25, fill=GREEN_SOFT)
        text(draw, (x + 22, 454), label, f, GREEN)
        x = box[2] + 12

    # 하단 주소
    text(draw, (72, 560), "minmax10.com", font(22, mono=True), INK_3)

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
