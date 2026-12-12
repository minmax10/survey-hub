#!/usr/bin/env python3
"""19편 도해 2장 — 사진 파일이 저장소에 없어 깨져 있던 자리를 도해로 바꾼다.

    python3 scripts/make_guide_figures_19.py

assets/guides/overseas-paid-surveys-1.webp  보상이 들어오는 방식 비교
assets/guides/overseas-paid-surveys-2.webp  가입 전에 보는 세 가지
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUTDIR = ROOT / "assets" / "guides"
KR = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf"

W, H = 1200, 675
PAPER = (255, 255, 255)
INK = (22, 20, 13)
INK2 = (79, 72, 56)
INK3 = (128, 120, 100)
RULE = (224, 216, 198)
SOFT = (247, 244, 237)
ACCENT = (162, 49, 28)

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
    text(d, (48, 86), title, 42, INK, bold=True)
    if sub:
        text(d, (48, 148), sub, 21, INK2)
    return img, d


def foot(d, source):
    d.line((48, 618, W - 48, 618), fill=RULE, width=1)
    text(d, (48, 630), source, 16, INK3)
    text(d, (W - 48, 630), "minmax10.com", 16, INK3, anchor="ra")


def wrap(d, s, size, maxw):
    lines, cur = [], ""
    for ch in s:
        if d.textlength(cur + ch, font=f(size)) > maxw:
            lines.append(cur)
            cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    return lines


def fig_payout():
    img, d = frame(
        "앤서픽 매거진 · 실전 · 해외 유료 리서치",
        "결국 돈이 들어오는 방식이 다릅니다",
        "가입 전에 출금 수단과 최소 금액을 확인하면, 시간을 버리는 일이 줄어듭니다.",
    )
    rows = [
        ("Prolific", "PayPal 현금", "£6 / $6", "스터디 단위로 바로 지급"),
        ("Prime Opinion", "포인트 → PayPal", "1,000점(10달러)", "1포인트 = 1센트"),
        ("Swagbucks", "기프트카드·PayPal", "$3~", "캐시백과 함께 써야 단가가 맞음"),
        ("Surveoo", "PayPal·기프트카드", "$20(한국)", "출금까지 최대 7일"),
        ("HeyCash", "PayPal", "$5", "수단에 따라 $1부터"),
        ("Surveyeah", "PayPal", "$10", "Western Union은 $50부터"),
    ]
    y = 220
    d.line((48, 206, W - 48, 206), fill=RULE, width=1)
    for name, way, minimum, note in rows:
        text(d, (48, y), name, 20, INK, bold=True)
        text(d, (300, y + 2), way, 18, INK2)
        text(d, (640, y + 2), minimum, 18, ACCENT, bold=True)
        text(d, (820, y + 2), note, 16, INK3)
        d.line((48, y + 44, W - 48, y + 44), fill=RULE, width=1)
        y += 62
    foot(d, "금액과 조건은 2026년 12월 각 사이트 안내 기준입니다. 가입 전에 다시 확인하세요.")
    return img


def fig_check():
    img, d = frame(
        "앤서픽 매거진 · 실전 · 가입 전 체크",
        "가입하기 전에 보는 세 가지",
        "이 세 개가 안 보이면, 그 사이트는 나중에 시간을 더 쓰게 만듭니다.",
    )
    items = [
        ("도메인", "공식 사이트인지. 앱스토어·공식 도움말에서 링크를 타고 들어오는 게 안전합니다."),
        ("출금 조건", "최소 출금액과 수단이 공개돼 있는지. 가입 뒤에 알게 되는 곳은 피합니다."),
        ("요구 정보", "주민등록번호·카드 비밀번호·선입금을 요구하면 그 자리에서 멈춥니다."),
    ]
    y = 216
    for i, (a, b) in enumerate(items, start=1):
        d.rectangle((48, y, W - 48, y + 108), outline=RULE, width=1, fill=SOFT)
        d.rectangle((48, y, 54, y + 108), fill=ACCENT)
        text(d, (80, y + 16), f"0{i}", 18, ACCENT, bold=True)
        text(d, (130, y + 14), a, 24, INK, bold=True)
        for j, line in enumerate(wrap(d, b, 18, W - 240)):
            text(d, (130, y + 50 + j * 26), line, 18, INK2)
        y += 124
    foot(d, "해외 설문은 결제 수단이 막히는 경우가 많습니다. PayPal 계정을 먼저 만들어 두면 편합니다.")
    return img


def main():
    OUTDIR.mkdir(parents=True, exist_ok=True)
    for fn, name in [(fig_payout, "overseas-paid-surveys-1.webp"), (fig_check, "overseas-paid-surveys-2.webp")]:
        path = OUTDIR / name
        fn().save(path, "WEBP", quality=90, method=6)
        print(f"{path.relative_to(ROOT)}  {path.stat().st_size // 1024}KB")


if __name__ == "__main__":
    main()
