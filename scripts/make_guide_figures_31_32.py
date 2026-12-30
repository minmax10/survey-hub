#!/usr/bin/env python3
"""매거진 31·32편 도해를 만든다 (1200x675 webp).

    python3 scripts/make_guide_figures_31_32.py

assets/guides/climate-pass-breakeven-1.webp  월 이용금액별 정률형·정액형 환급액
assets/guides/giveaway-595-3-wins-1.webp    595건 응모 · 3건 당첨 대시보드 기록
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
BAR_MUTE = (206, 199, 184)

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


def comma(n: int) -> str:
    return f"{n:,}"


# ---------------------------------------------------------------- 31-1
def fig_breakeven():
    img, d = frame(
        "앤서픽 매거진 · 생활 · 교통비",
        "서울 청년, 월 78,571원이 갈림길",
        "정률 30%와 정액형(55,000원 초과분 환급)을 모두 계산해 큰 쪽이 적용된다. 수도권·1회 3,000원 미만 기준.",
    )

    groups = [
        ("4만", 40000, 12000, 0),
        ("5.5만", 55000, 16500, 0),
        ("7만", 70000, 21000, 15000),
        ("7.86만", 78571, 23571, 23571),
        ("9만", 90000, 27000, 35000),
        ("11만", 110000, 33000, 55000),
        ("13만", 130000, 39000, 75000),
    ]

    x0, x1 = 96, 1140
    y_top, y_bottom = 268, 540
    vmax = 80000
    gw = (x1 - x0) / len(groups)

    # 가로 눈금
    for val in (0, 20000, 40000, 60000, 80000):
        y = y_bottom - val / vmax * (y_bottom - y_top)
        d.line((x0, y, x1, y), fill=RULE if val else INK3, width=1)
        text(d, (x0 - 12, y), comma(val), 15, INK3, anchor="rm")

    # 범례
    lx = 660
    d.rectangle((lx, 196, lx + 18, 212), fill=ACCENT)
    text(d, (lx + 26, 193), "더 유리한 방식(적용)", 16, INK2)
    d.rectangle((lx + 226, 196, lx + 244, 212), fill=BAR_MUTE)
    text(d, (lx + 252, 193), "덜 유리한 방식", 16, INK2)

    for i, (label, spent, rate, flat) in enumerate(groups):
        cx = x0 + gw * i + gw / 2
        # 경계선 강조
        if spent == 78571:
            d.line((cx, 318, cx, y_bottom), fill=ACCENT, width=2)
            text(d, (cx, y_top - 30), "경계 78,571원", 18, ACCENT, bold=True, anchor="ma")
        bw = 34
        for j, val in enumerate((rate, flat)):
            h = val / vmax * (y_bottom - y_top)
            bx = cx - bw - 4 if j == 0 else cx + 4
            by = y_bottom - h
            win = val >= max(rate, flat) and val > 0
            fill = ACCENT if win else BAR_MUTE
            if h > 0:
                d.rectangle((bx, by, bx + bw, y_bottom), fill=fill)
            if rate == flat:
                if j == 0:
                    text(d, (cx, by - 7), comma(val), 14, INK, bold=True, anchor="mb")
            else:
                text(d, (bx + bw / 2, by - 7), comma(val), 14, INK if win else INK3,
                     bold=win, anchor="mb")
        text(d, (cx, y_bottom + 12), label, 17, INK2, anchor="ma")

    text(d, (x0, y_bottom + 46), "월 대중교통 이용금액(원)", 15, INK3)
    text(d, (x1, y_bottom + 46), "막대 왼쪽 = 정률형 30% · 오른쪽 = 정액형 일반(55,000원 초과분)", 15, INK3, anchor="ra")

    d.rectangle((48, 566, W - 48, 606), fill=SOFT)
    text(d, (66, 575),
         "78,571원 미만은 30% 정률형, 그 위는 55,000원을 뺀 금액 전액이 이득. 플러스형(90,000원)은 128,571원부터.",
         17, INK2)

    foot(d, "자료: 서울시 기후동행패스 FAQ(2026-12), 모두의카드 환급 기준. 환급액은 계산 예시.")
    return img


# ---------------------------------------------------------------- 32-1
def fig_wins():
    img, d = frame(
        "앤서픽 매거진 · 데이터 · 당첨 기록",
        "595건 응모, 3건 당첨",
        "이 사이트 대시보드에 남은 2026년 12월 한 달 기록. 595건 가운데 592건은 아무 일도 일어나지 않았다.",
    )

    stats = [
        ("595", "건 응모", INK),
        ("212", "건 직접 참여", INK),
        ("3", "건 당첨", ACCENT),
        ("200", "건당 1건", INK2),
    ]
    sx = 48
    sw = 272
    for i, (num, label, color) in enumerate(stats):
        x = sx + i * (sw + 8)
        d.rectangle((x, 188, x + sw, 300), outline=RULE, width=1, fill=(252, 251, 248))
        d.rectangle((x, 188, x + sw, 192), fill=color)
        text(d, (x + 22, 204), num, 54, color, bold=True)
        text(d, (x + 22, 266), label, 17, INK2)

    text(d, (48, 326), "걸린 3건 — 셋 다 당첨 인원이 세 자리였다", 26, INK, bold=True)

    rows = [
        ("한국관광공사", "야간관광 테마관 운영 만족도 조사", "메가커피 아메리카노", "103명"),
        ("행정안전부", "풍수해·지진재해보험 OX 퀴즈", "GS25 5,000원권", "1,000명"),
        ("소방청", "2026 공식 SNS 채널 만족도 조사", "메가커피 아메리카노", "590명"),
    ]
    y = 372
    for org, name, prize, winners in rows:
        d.rectangle((48, y, W - 48, y + 64), outline=RULE, width=1, fill=SOFT)
        d.rectangle((48, y, 54, y + 64), fill=ACCENT)
        text(d, (76, y + 10), org, 21, ACCENT, bold=True)
        text(d, (76, y + 36), name, 17, INK2)
        text(d, (760, y + 20), prize, 19, INK, bold=True)
        text(d, (W - 68, y + 20), f"당첨 {winners}", 20, GREEN, bold=True, anchor="ra")
        y += 72

    d.rectangle((48, 592, W - 48, 608), fill=SOFT)
    text(d, (48, 592), "1~10명을 뽑는 큰 상품은 한 건도 걸리지 않았다.", 16, INK2, anchor="la")

    foot(d, "자료: 앤서픽 응모 대시보드(2026-12-30) · 각 기관 발표 공고.")
    return img


def main():
    jobs = [
        (fig_breakeven, "climate-pass-breakeven-1.webp"),
        (fig_wins, "giveaway-595-3-wins-1.webp"),
    ]
    OUTDIR.mkdir(parents=True, exist_ok=True)
    for fn, name in jobs:
        img = fn()
        path = OUTDIR / name
        img.save(path, "WEBP", quality=90, method=6)
        print(f"{path.relative_to(ROOT)}  {path.stat().st_size // 1024}KB")


if __name__ == "__main__":
    main()
