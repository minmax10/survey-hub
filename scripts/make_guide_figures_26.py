#!/usr/bin/env python3
"""26편 도해 2장을 만든다 (1200x675 webp).

    python3 scripts/make_guide_figures_26.py

assets/guides/google-form-draft-save-1.webp  입력이 사라지는 네 지점
assets/guides/google-form-draft-save-2.webp  상단 문구 세 가지와 할 일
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


# ---------------------------------------------------------------- 26-1
def fig_four_places():
    img, d = frame(
        "앤서픽 매거진 · 실전 · 응모 폼",
        "입력이 사라지는 지점은 네 곳입니다",
        "폼이 나빠서가 아니라, 저장이 따라오기 전에 화면을 옮겨서 생깁니다.",
    )
    rows = [
        ("01", "저장이 끝나기 전에 '다음'",
         "답을 채우자마자 넘기면 마지막 몇 글자가 초안에 못 들어갑니다.",
         "페이지마다 상단 저장 표시를 한 번 봅니다"),
        ("02", "같은 폼을 두 곳에서 열기",
         "탭 두 개, 휴대폰과 PC. 서로 다른 초안이 생겨 확인 창이 뜹니다.",
         "폼은 한 탭, 한 기기에서만 엽니다"),
        ("03", "확인 창의 '업데이트'와 새로고침",
         "서버 초안을 다시 불러오면서 화면이 맨 앞 페이지로 돌아갑니다.",
         "창은 닫고, 열려 있는 답으로 끝까지 갑니다"),
        ("04", "제출 직전에 막히는 경우",
         "마감·로그인·중복 제한. 초안은 남지만 응답은 접수되지 않습니다.",
         "응모 전에 자격과 마감을 먼저 확인합니다"),
    ]
    y = 212
    for no, head, body, action in rows:
        d.rectangle((48, y, W - 48, y + 92), outline=RULE, width=1, fill=SOFT)
        d.rectangle((48, y, 54, y + 92), fill=ACCENT)
        text(d, (78, y + 14), no, 19, ACCENT, bold=True)
        text(d, (128, y + 12), head, 23, INK, bold=True)
        text(d, (128, y + 48), body, 17, INK2)
        text(d, (W - 66, y + 50), "→ " + action, 16, ACCENT, bold=True, anchor="ra")
        y += 100
    foot(d, "자료: 2026년 12월 13일 4페이지 구글폼 응답 기록과 Google 고객센터의 초안 자동저장 안내.")
    return img


# ---------------------------------------------------------------- 26-2
def fig_status_messages():
    img, d = frame(
        "앤서픽 매거진 · 실전 · 화면 읽기",
        "상단 문구가 지금 상태를 말해 줍니다",
        "같은 폼이라도 계정과 설정에 따라 세 가지로 나뉩니다.",
    )
    cards = [
        ("초안 저장됨", "답이 서버에 저장됐습니다. 30일 동안 남습니다.",
         "여기서 '다음'을 누르면 안전", True),
        ("저장 사용 중지됨", "만든 사람이 자동 저장을 껐습니다. 저장되는 곳이 없습니다.",
         "창을 닫으면 그대로 끝. 한 번에 채웁니다", False),
        ("초안을 저장할 수 없습니다", "오프라인이거나 일시적인 오류입니다. 입력은 계속됩니다.",
         "제출 전에 창을 닫지 않습니다", False),
    ]
    y = 212
    for label, desc, action, ok in cards:
        d.rectangle((48, y, W - 48, y + 104), outline=RULE, width=1, fill=(252, 251, 248))
        # 상태 막대 모형
        d.rectangle((68, y + 20, 372, y + 56), outline=RULE, width=1,
                    fill=(236, 242, 234) if ok else (247, 240, 236))
        if ok:
            d.ellipse((80, y + 31, 90, y + 41), fill=(39, 74, 45))
        text(d, (102 if ok else 86, y + 27), label, 19, (39, 74, 45) if ok else ACCENT, bold=True)
        text(d, (398, y + 24), desc, 16, INK2)
        d.line((398, y + 58, W - 68, y + 58), fill=RULE, width=1)
        text(d, (398, y + 66), "→ " + action, 17, INK, bold=True)
        y += 116
    d.rectangle((48, y + 4, W - 48, y + 56), fill=SOFT)
    text(d, (68, y + 18), "문구가 아예 없으면 로그인을 하지 않은 것입니다. 초안이 없는 대신 충돌도 없습니다.",
         16, INK2)
    foot(d, "문구와 의미는 Google 고객센터 'Google 양식에서 작성 중인 응답 자동저장하기'를 따랐습니다.")
    return img


def main():
    jobs = [
        (fig_four_places, "google-form-draft-save-1.webp"),
        (fig_status_messages, "google-form-draft-save-2.webp"),
    ]
    OUTDIR.mkdir(parents=True, exist_ok=True)
    for fn, name in jobs:
        img = fn()
        path = OUTDIR / name
        img.save(path, "WEBP", quality=90, method=6)
        print(f"{path.relative_to(ROOT)}  {path.stat().st_size // 1024}KB")


if __name__ == "__main__":
    main()
