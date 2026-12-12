#!/usr/bin/env python3
"""22편·23편 도해 4장을 만든다 (1200x675 webp).

    python3 scripts/make_guide_figures_2223.py

assets/guides/sns-event-checklist-1.webp  응모·발표·발송 세 관문
assets/guides/sns-event-checklist-2.webp  인증샷 잘라내는 위치
assets/guides/local-event-eligibility-1.webp  공고문에서 답이 있는 두 곳
assets/guides/local-event-eligibility-2.webp  유형별로 갈리는 쪽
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


# ---------------------------------------------------------------- 22-1
def fig_three_gates():
    img, d = frame(
        "앤서픽 매거진 · 실전 · SNS 이벤트",
        "응모는 세 번 걸러집니다",
        "어느 하나에서 걸리면 뒤 단계는 아예 진행되지 않습니다.",
    )
    steps = [
        ("01", "응모 마감", ["계정 공개 여부", "게시물 수와 프로필", "댓글 이력"], "명단에서 제외"),
        ("02", "당첨 발표", ["팔로우 유지", "댓글·리그램 잔존"], "당첨 취소, 재추첨"),
        ("03", "안내 발송", ["DM 수신 가능 상태", "요청함 확인"], "다음 순번으로"),
    ]
    x0, gap, bw = 48, 24, 344
    top, bh = 236, 300
    d.line((48, 214, W - 48, 214), fill=RULE, width=1)
    for i, (no, name, items, lose) in enumerate(steps):
        x = x0 + i * (bw + gap)
        d.rectangle((x, top, x + bw, top + bh), outline=RULE, width=1, fill=SOFT)
        d.ellipse((x + 24, 214 - 5, x + 34, 214 + 5), fill=ACCENT)
        text(d, (x + 24, top + 22), no, 20, ACCENT, bold=True)
        text(d, (x + 24, top + 50), name, 28, INK, bold=True)
        y = top + 104
        for it in items:
            text(d, (x + 24, y), it, 19, INK2)
            y += 32
        d.line((x + 24, top + bh - 62, x + bw - 24, top + bh - 62), fill=RULE, width=1)
        text(d, (x + 24, top + bh - 46), "걸리면 " + lose, 18, ACCENT, bold=True)
    foot(d, "응모 후에 고칠 수 있는 구간은 발표 전까지입니다.")
    return img


# ---------------------------------------------------------------- 22-2
def fig_screenshot():
    img, d = frame(
        "앤서픽 매거진 · 실전 · 인증샷",
        "인증샷은 아래를 자르고 위를 남깁니다",
        "아이디가 잘리면 참여 이력이 확인되지 않습니다.",
    )
    # 휴대폰 화면
    px, py, pw, ph = 60, 206, 288, 392
    d.rounded_rectangle((px, py, px + pw, py + ph), radius=18, outline=INK2, width=2, fill=(252, 251, 248))
    text(d, (px + pw / 2, py + 10), "11:42", 12, INK3, anchor="ma")
    # 프로필 줄
    d.ellipse((px + 20, py + 42, px + 66, py + 88), outline=INK3, width=2)
    text(d, (px + 78, py + 50), "@seon_daily26", 16, INK, bold=True)
    text(d, (px + 78, py + 72), "게시물 12 · 팔로워 84", 12, INK3)
    # 게시물 격자
    for r in range(2):
        for c in range(3):
            bx = px + 14 + c * 88
            by = py + 112 + r * 88
            d.rectangle((bx, by, bx + 82, by + 82), outline=RULE, width=1, fill=SOFT)
    # 남길 범위
    d.rectangle((px - 8, py + 24, px + pw + 8, py + ph - 74), outline=ACCENT, width=2)
    d.rectangle((px + 10, py + ph - 66, px + 168, py + ph - 38), fill=ACCENT)
    text(d, (px + 20, py + ph - 60), "여기까지 남긴다", 16, (255, 255, 255), bold=True)
    text(d, (px + 18, py + ph - 30), "탭 바와 빈 공간은 잘라도 됩니다", 13, INK3)
    # 오른쪽 메모
    mx = 420
    text(d, (mx, 214), "자주 나오는 네 가지", 22, INK, bold=True)
    notes = [
        ("촬영 대신 캡처", "손으로 찍으면 잘리고 압축됩니다. 캡처는 PNG로 저장돼요."),
        ("위에서부터 자르기", "아이디가 맨 위에 있어서, 아래를 기준으로 자르면 남습니다."),
        ("응모한 게시물 함께", "프로필만 찍으면 참여 사실이 확인되지 않습니다."),
        ("다른 사람 정보 지우기", "DM 목록이나 연락처가 같이 찍히지 않게 하세요."),
    ]
    y = 262
    for a, b in notes:
        d.ellipse((mx, y + 8, mx + 7, y + 15), fill=ACCENT)
        text(d, (mx + 20, y), a, 20, INK, bold=True)
        text(d, (mx + 20, y + 32), b, 17, INK3)
        y += 84
    foot(d, "사진을 올려야 한다면 HEIC 대신 JPEG로. 파일 이름에 실명을 넣지 않습니다.")
    return img


# ---------------------------------------------------------------- 23-1
def fig_notice():
    img, d = frame(
        "앤서픽 매거진 · 실전 · 참여 자격",
        "답은 제목이 아니라 두 곳에 있습니다",
        "참여 대상 한 줄, 그리고 유의사항 마지막 두 줄.",
    )
    # 공고문 모형
    bx, by, bw2, bh2 = 60, 206, 470, 390
    d.rectangle((bx, by, bx + bw2, by + bh2), outline=RULE, width=1, fill=(252, 251, 248))
    text(d, (bx + 24, by + 20), "공고문", 15, INK3)
    d.rectangle((bx + 24, by + 46, bx + bw2 - 90, by + 62), fill=(226, 220, 206))
    d.rectangle((bx + 24, by + 74, bx + bw2 - 150, by + 90), fill=(226, 220, 206))
    # ① 참여 대상
    y1 = by + 116
    d.rectangle((bx + 16, y1, bx + bw2 - 16, y1 + 62), outline=ACCENT, width=2, fill=(253, 245, 242))
    text(d, (bx + 30, y1 + 8), "① 참여 대상", 15, ACCENT, bold=True)
    text(d, (bx + 30, y1 + 32), "○○시 거주자 및 관내 재직자", 18, INK, bold=True)
    # 회색 문단
    for i in range(3):
        d.rectangle((bx + 24, y1 + 84 + i * 22, bx + bw2 - 40 - i * 40, y1 + 94 + i * 22), fill=(232, 227, 216))
    # ② 유의사항
    y2 = by + bh2 - 112
    d.rectangle((bx + 16, y2, bx + bw2 - 16, y2 + 92), outline=ACCENT, width=2, fill=(253, 245, 242))
    text(d, (bx + 30, y2 + 8), "② 유의사항", 15, ACCENT, bold=True)
    for i, line in enumerate(wrap(d, "관내 거주자가 아닌 경우 당첨이 취소될 수 있습니다.", 17, bw2 - 70)):
        text(d, (bx + 30, y2 + 32 + i * 24), line, 17, INK)
    # 오른쪽 해석
    mx = 590
    text(d, (mx, 220), "두 곳에 답이 없으면", 21, INK3)
    text(d, (mx, 250), "대개 전국형입니다", 30, INK, bold=True)
    rows = [
        ("'관심 있는 국민 누구나'", "바로 응모"),
        ("'관내 주민'·'○○시 거주자'", "내 주소 확인"),
        ("'당첨 후 주소지 확인'", "유의사항 다시 읽기"),
    ]
    y = 322
    for a, b in rows:
        d.line((mx, y - 14, W - 48, y - 14), fill=RULE, width=1)
        text(d, (mx, y), a, 19, INK2)
        text(d, (W - 48, y), b, 18, ACCENT, bold=True, anchor="ra")
        y += 84
    foot(d, "제목에 지역 이름이 있어도 전국형인 공고가 많습니다.")
    return img


# ---------------------------------------------------------------- 23-2
def fig_spectrum():
    img, d = frame(
        "앤서픽 매거진 · 실전 · 유형별 경향",
        "같은 지자체라도 이벤트마다 다릅니다",
        "표는 경향일 뿐, 판단은 그 공고의 문장으로 합니다.",
    )
    left, right = 300, W - 90
    axis_y = 214
    d.line((left, axis_y, right, axis_y), fill=INK3, width=2)
    text(d, (left, axis_y - 34), "누구나 참여", 17, INK2, bold=True)
    text(d, (right, axis_y - 34), "관내 한정", 17, INK2, bold=True, anchor="ra")
    items = [
        ("정책·캠페인 퀴즈, 만족도 조사", 0.06),
        ("문화재단·도시공사 SNS 이벤트", 0.32),
        ("축제·행사 현장 이벤트", 0.50),
        ("도서관·평생학습관·체육시설", 0.76),
        ("서포터즈·체험단", 0.90),
        ("지역화폐·농수산물", 0.96),
    ]
    y = 262
    for name, pos in items:
        x = left + (right - left) * pos
        text(d, (left - 24, y + 12), name, 19, INK2, anchor="ra")
        d.line((left, y + 22, right, y + 22), fill=(240, 236, 226), width=1)
        d.ellipse((x - 9, y + 13, x + 9, y + 31), fill=ACCENT)
        y += 56
    foot(d, "기관 종류가 아니라 '참여 대상'과 '유의사항' 문장으로 판단합니다.")
    return img


def main():
    jobs = [
        (fig_three_gates, "sns-event-checklist-1.webp"),
        (fig_screenshot, "sns-event-checklist-2.webp"),
        (fig_notice, "local-event-eligibility-1.webp"),
        (fig_spectrum, "local-event-eligibility-2.webp"),
    ]
    OUTDIR.mkdir(parents=True, exist_ok=True)
    for fn, name in jobs:
        img = fn()
        path = OUTDIR / name
        img.save(path, "WEBP", quality=90, method=6)
        print(f"{path.relative_to(ROOT)}  {path.stat().st_size // 1024}KB")


if __name__ == "__main__":
    main()
