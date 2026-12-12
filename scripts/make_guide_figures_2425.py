#!/usr/bin/env python3
"""24편·25편 도해 4장을 만든다 (1200x675 webp).

    python3 scripts/make_guide_figures_2425.py

assets/guides/quiz-answer-speed-1.webp        초성·OX 정답을 찾는 세 단계
assets/guides/quiz-answer-speed-2.webp        제출 화면에서 걸리는 네 곳
assets/guides/public-survey-winning-tips-1.webp  당첨 인원 분포(2026-12-12 기준)
assets/guides/public-survey-winning-tips-2.webp  응모 전 30초 점검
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


# ---------------------------------------------------------------- 24-1
def fig_three_steps():
    img, d = frame(
        "앤서픽 매거진 · 실전 · 초성·OX 퀴즈",
        "정답은 문제 안에 다 있습니다",
        "검색어를 넣는 데 3초, 확인하는 데 30초. 순서만 정해 두면 됩니다.",
    )
    steps = [
        ("01", "문제 문장에서\n고유명사를 뽑기", ["'새 단장한 홈페이지 이름'", "'ㅇㅇㅇ' 세 글자", "기관이 방금 홍보한 것"], "무엇을 물었는지 먼저"),
        ("02", "기관 누리집\n첫 화면 보기", ["상단 배너·팝업", "이벤트 페이지 제목", "메뉴 이름 그대로"], "대개 여기에 답이"),
        ("03", "보도자료·웹진\n제목 확인", ["보도자료 목록", "월간 웹진 표지", "유튜브 영상 제목"], "안 보이면 여기까지"),
    ]
    x0, gap, bw = 48, 22, 344
    top, bh = 232, 330
    d.line((48, 210, W - 48, 210), fill=RULE, width=1)
    for i, (no, name, items, hint) in enumerate(steps):
        x = x0 + i * (bw + gap)
        d.rectangle((x, top, x + bw, top + bh), outline=RULE, width=1, fill=SOFT)
        d.ellipse((x + 24, 210 - 5, x + 34, 210 + 5), fill=ACCENT)
        text(d, (x + 24, top + 20), no, 19, ACCENT, bold=True)
        y = top + 50
        for line in name.split("\n"):
            text(d, (x + 24, y), line, 25, INK, bold=True)
            y += 34
        y += 12
        for it in items:
            text(d, (x + 24, y), "· " + it, 17, INK2)
            y += 30
        d.line((x + 24, top + bh - 58, x + bw - 24, top + bh - 58), fill=RULE, width=1)
        text(d, (x + 24, top + bh - 44), hint, 16, ACCENT, bold=True)
    foot(d, "한 단계에서 30초 안에 안 나오면 다음 단계로 넘어갑니다.")
    return img


# ---------------------------------------------------------------- 24-2
def fig_submit():
    img, d = frame(
        "앤서픽 매거진 · 실전 · 제출 화면",
        "답을 맞혀도 제출에서 걸립니다",
        "정답 칸이 아니라 그 옆 칸에서 빠지는 경우가 더 많습니다.",
    )
    # 폼 모형
    fx, fy, fw, fh = 60, 206, 470, 392
    d.rectangle((fx, fy, fx + fw, fy + fh), outline=RULE, width=1, fill=(252, 251, 248))
    text(d, (fx + 24, fy + 18), "응모 폼", 15, INK3)
    rows = [("정답", "온에어", False), ("이름", "홍 길 동", False),
            ("휴대전화", "010-0000-0000", True), ("개인정보 동의", "☑", False)]
    y = fy + 52
    for label, value, warn in rows:
        text(d, (fx + 24, y + 8), label, 16, INK3)
        box = (fx + 150, y, fx + fw - 60, y + 42)
        d.rectangle(box, outline=ACCENT if warn else RULE, width=2 if warn else 1, fill=PAPER)
        text(d, (fx + 162, y + 10), value, 18, INK)
        if warn:
            text(d, (fx + fw - 52, y + 10), "!", 20, ACCENT, bold=True)
        y += 66
    d.rectangle((fx + 150, fy + fh - 62, fx + fw - 60, fy + fh - 18), fill=INK)
    text(d, ((fx + 150 + fx + fw - 60) / 2, fy + fh - 50), "제출", 18, PAPER, bold=True, anchor="ma")
    # 오른쪽 메모
    mx = 590
    text(d, (mx, 214), "걸리는 곳은 네 군데", 22, INK, bold=True)
    notes = [
        ("띄어쓰기와 글자수", "정답이 '온 에 어'인지 '온에어'인지. 문제에 칸 수가 있으면 그대로."),
        ("연락처 오타", "자동완성으로 예전 번호가 들어갑니다. 제출 전에 한 번 읽으세요."),
        ("중복 제출", "한 번 더 누르면 두 번 기록될 수 있습니다. 완료 화면을 먼저 확인."),
        ("마감 직전 폼 닫힘", "마감 10분 전에는 폼이 잠기기도 합니다. 오전에 끝내는 편이 안전."),
    ]
    y = 262
    for a, b in notes:
        d.ellipse((mx, y + 8, mx + 7, y + 15), fill=ACCENT)
        text(d, (mx + 20, y), a, 19, INK, bold=True)
        for i, line in enumerate(wrap(d, b, 16, W - 48 - mx - 20)):
            text(d, (mx + 20, y + 30 + i * 21), line, 16, INK3)
        y += 82
    foot(d, "제출 뒤 완료 화면은 캡처해 두세요. 확인 요청이 올 때 가장 빠른 근거입니다.")
    return img


# ---------------------------------------------------------------- 25-1
def fig_winner_bars():
    img, d = frame(
        "앤서픽 매거진 · 실전 · 설문과 확률",
        "당첨 인원이 많은 공고부터 봅니다",
        "2026년 12월 12일 앤서픽 목록 114건을 당첨 인원으로 나눈 분포.",
    )
    data = [
        ("100명 이상", 50, "확률을 가늠하기 가장 쉬운 구간"),
        ("20~99명", 33, "경품 단가가 조금 더 높은 편"),
        ("20명 미만", 8, "단가가 높지만 인원이 적음"),
        ("인원 미기재", 23, "공고 원문을 봐야 함"),
    ]
    left, right = 300, W - 90
    maxv = 50
    y = 228
    for label, value, note in data:
        bar = (right - left) * (value / maxv)
        text(d, (left - 22, y + 2), label, 19, INK2, anchor="ra")
        d.rectangle((left, y, right, y + 34), fill=SOFT)
        d.rectangle((left, y, left + bar, y + 34), fill=ACCENT if value == maxv else (196, 150, 120))
        text(d, (left + bar + 12, y + 4), str(value) + "건", 18, INK, bold=True)
        text(d, (left, y + 42), note, 15, INK3)
        y += 92
    foot(d, "인원이 적힌 공고만 세었습니다. 응모자 수는 공개되지 않아 실제 확률은 알 수 없습니다.")
    return img


# ---------------------------------------------------------------- 25-2
def fig_check30():
    img, d = frame(
        "앤서픽 매거진 · 실전 · 응모 전 점검",
        "제출 버튼 앞에서 30초",
        "이 네 가지만 보고 누르면, 되돌릴 수 없는 실수가 줄어듭니다.",
    )
    items = [
        ("연락처", "문자 받는 번호인지. 번호를 바꾼 지 얼마 안 됐다면 더 꼼꼼히."),
        ("마감 시각", "날짜만 적힌 공고도 실제로는 오후 6시나 밤 11시 59분에 닫힙니다."),
        ("자격", "'관내 거주'인지 '전국'인지. 주소를 묻는 문항이 있으면 유의사항을 다시."),
        ("중복 응모", "같은 폼을 두 번 내지 않았는지. 가족 계정으로 대신 내는 것도 제외 사유입니다."),
    ]
    y = 216
    for i, (a, b) in enumerate(items, start=1):
        d.rectangle((48, y, W - 48, y + 84), outline=RULE, width=1, fill=SOFT)
        d.rectangle((48, y, 54, y + 84), fill=ACCENT)
        text(d, (78, y + 20), a, 24, INK, bold=True)
        text(d, (250, y + 24), b, 17, INK2)
        y += 96
    foot(d, "마감 10분 전에는 폼이 잠기거나 느려집니다. 여유를 두고 제출하세요.")
    return img


def main():
    jobs = [
        (fig_three_steps, "quiz-answer-speed-1.webp"),
        (fig_submit, "quiz-answer-speed-2.webp"),
        (fig_winner_bars, "public-survey-winning-tips-1.webp"),
        (fig_check30, "public-survey-winning-tips-2.webp"),
    ]
    OUTDIR.mkdir(parents=True, exist_ok=True)
    for fn, name in jobs:
        img = fn()
        path = OUTDIR / name
        img.save(path, "WEBP", quality=90, method=6)
        print(f"{path.relative_to(ROOT)}  {path.stat().st_size // 1024}KB")


if __name__ == "__main__":
    main()
