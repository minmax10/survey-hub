#!/usr/bin/env python3
"""특집 「AI가 내 이름으로 일하면, 책임은 누가 지나」 도해 2장(1200x675 webp).

    python3 scripts/make_guide_figures_ai_agent_accountability.py

assets/guides/ai-agent-accountability-1.webp  이름·위임·기록·이의제기 — 문서 135건이 묶은 것 (대표 이미지 겸 OG)
assets/guides/ai-agent-accountability-2.webp  사용자를 '본인'이라 부르면 — 보호인가, 책임 전가인가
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


def footer(d, source=None):
    d.line((48, 618, W - 48, 618), fill=RULE, width=1)
    if source:
        text(d, (48, 630), f"발행 2026.12.27 · 앤서픽 편집부 · 자료: {source}", 14, INK3)
    else:
        text(d, (48, 630), "발행 2026.12.27 · 앤서픽 편집부", 15, INK3)
    text(d, (W - 48, 630), "minmax10.com", 15, INK3, anchor="ra")


def figure1():
    """이름·위임·기록·이의제기 — 문서 135건이 실제로 묶은 것."""
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)

    d.rectangle((48, 34, 96, 40), fill=ACCENT)
    text(d, (48, 54), "앤서픽 매거진 · 특집 · 스콜라십", 18, INK3)
    text(d, (48, 86), "이름표는 붙었는데, 승인 기록은 없다", 44, INK, bold=True)
    text(d, (48, 148), "AI 에이전트·로봇·자율주행차 문서 135건을 같은 잣대로 뜯어보면", 21, INK2)

    top, bottom = 198, 498
    gap = 14
    bw = (W - 96 - gap * 3) // 4
    boxes = [
        ("이름 Name", "기계 → 운영자", INK2,
         "기계를 운영자에게 묶는 표. 도메인·열쇠·등록번호·허가증.", "누가 굴리는지는 안다"),
        ("위임 Mandate", "26 / 135", ACCENT,
         "특정 행위를 본인 승인에 묶은 문서. 결제는 8/12, 이름·웹 접속은 0/22.", "다섯 건 중 네 건은 빈칸"),
        ("기록 Record", "모델 0 / 44", ACCENT,
         "업계 소프트웨어 문서 중 모델을 적은 문서. 통제 방식을 적은 문서는 10/135.", "모델·통제 방식이 빠졌다"),
        ("이의제기 Dispute right", "25 / 61", INK2,
         "공공법이 신고·소송 경로를 연 문서. 그중 행위를 기록한 문서는 4건.", "경로는 있고 기록은 없다"),
    ]
    for i, (head, number, numcolor, desc, foot) in enumerate(boxes):
        x0 = 48 + i * (bw + gap)
        x1 = x0 + bw
        d.rectangle((x0, top, x1, bottom), outline=RULE, width=1, fill=(252, 251, 248))
        d.rectangle((x0, top, x0 + 6, bottom), fill=numcolor)
        text(d, (x0 + 20, top + 14), head, 19, INK, bold=True)
        text(d, (x0 + 20, top + 52), number, 28, numcolor, bold=True)
        d.line((x0 + 20, top + 100, x1 - 20, top + 100), fill=RULE, width=1)
        lines = wrap(d, desc, 15, bw - 40)
        for j, ln in enumerate(lines[:4]):
            text(d, (x0 + 20, top + 114 + j * 24), ln, 15, INK2)
        d.line((x0 + 20, bottom - 48, x1 - 20, bottom - 48), fill=RULE, width=1)
        text(d, (x0 + 20, bottom - 34), foot, 15, INK3, bold=True)

    # 하단 정리 띠 — 홉스
    d.rectangle((48, 520, W - 48, 592), outline=RULE, width=1, fill=SOFT)
    text(d, (68, 530), "홉스 《리바이어던》 16장: 다른 사람의 말과 행동을 대신하는 사람은 배우(Actor),", 17, INK)
    text(d, (68, 558), "그 말과 행동을 자기 것으로 인정하는 사람이 저자(Author)다. 책임은 승인에서 나온다.", 17, INK2)

    footer(d, "Hanjing Shi, Names Without Mandates, arXiv:2612.23936 (2026)")
    return img


def figure2():
    """사용자를 '본인'이라 부르면 — 대리법의 본인 자리와 실제 통제권."""
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)

    d.rectangle((48, 34, 96, 40), fill=ACCENT)
    text(d, (48, 54), "앤서픽 매거진 · 특집 · 스콜라십", 18, INK3)
    text(d, (48, 86), "사용자를 '본인'이라 부르면", 44, INK, bold=True)
    text(d, (48, 148), "대리법의 본인 자리는 보호와 책임이 한 묶음입니다. 그런데 통제권은 다른 곳에 있습니다.", 21, INK2)

    top, bottom = 198, 498
    # 왼쪽: 본인 자리
    lx0, lx1 = 48, 592
    d.rectangle((lx0, top, lx1, bottom), outline=RULE, width=1, fill=(252, 251, 248))
    d.rectangle((lx0, top, lx0 + 6, bottom), fill=ACCENT)
    text(d, (lx0 + 22, top + 14), "대리법의 본인(Principal)", 24, INK, bold=True)
    rows = [
        ("받는 것", "충실의무 · 주의의무", GREEN),
        ("지는 것", "대리인이 권한 안에서 맺은 계약", ACCENT),
        ("지는 것", "통제하지 못한 대리인의 잘못으로 제3자 피해 책임", ACCENT),
    ]
    y = top + 62
    for tag, line, color in rows:
        text(d, (lx0 + 22, y), tag, 14, INK3)
        lines = wrap(d, line, 17, lx1 - lx0 - 44)
        for k, ln in enumerate(lines):
            text(d, (lx0 + 22, y + 22 + k * 25), ln, 17, INK if k == 0 else INK2, bold=(k == 0))
        y += 22 + 25 * len(lines) + 12
    d.line((lx0 + 22, bottom - 58, lx1 - 22, bottom - 58), fill=RULE, width=1)
    text(d, (lx0 + 22, bottom - 46), "항공사 챗봇 사건: 항공사가 본인, 승객은 제3자", 14, INK3)
    text(d, (lx0 + 22, bottom - 24), "채용 스크리닝 소송: 고용주가 본인, 지원자는 제3자", 14, INK3)

    # 오른쪽: 실제 통제권
    rx0, rx1 = 608, 1152
    d.rectangle((rx0, top, rx1, bottom), outline=RULE, width=1, fill=(252, 251, 248))
    d.rectangle((rx0, top, rx0 + 6, bottom), fill=INK2)
    text(d, (rx0 + 22, top + 14), "실제로 에이전트를 쥔 쪽", 24, INK, bold=True)
    text(d, (rx0 + 22, top + 60), "공급자·플랫폼이 정하는 것", 14, INK3)
    text(d, (rx0 + 22, top + 82), "시스템 프롬프트 · 권한 · 도구 · 운영 정책", 18, INK, bold=True)
    d.line((rx0 + 22, top + 120, rx1 - 22, top + 120), fill=RULE, width=1)
    text(d, (rx0 + 22, top + 134), "88개 중 약 40%", 34, ACCENT, bold=True)
    lines = wrap(d, "배포된 시스템 프롬프트 88개를 감사한 결과, 사용자 이익과 어긋날 수 있는 지시가 들어 있었다 (Lin et al., 2026).", 15, rx1 - rx0 - 44)
    for k, ln in enumerate(lines[:3]):
        text(d, (rx0 + 22, top + 182 + k * 24), ln, 15, INK2)
    d.line((rx0 + 22, bottom - 58, rx1 - 22, bottom - 58), fill=RULE, width=1)
    text(d, (rx0 + 22, bottom - 46), "에이전트를 움직이는 건 사용자가 아니라 배포한 쪽이다.", 14, INK3)
    text(d, (rx0 + 22, bottom - 24), "사용자에게 남는 건 통제 밖의 책임뿐일 수 있다.", 14, INK3)

    # 하단 정리 띠
    d.rectangle((48, 520, W - 48, 592), outline=RULE, width=1, fill=SOFT)
    text(d, (68, 530), "보호가 필요하다는 이유만으로 사용자를 '본인'으로 불러선 안 된다.", 18, INK, bold=True)
    text(d, (68, 558), "누가 실제로 통제했는지를 먼저 따져야 한다. — Cheong et al., arXiv:2612.11930 (2026)", 15, INK2)

    footer(d)
    return img


def main():
    OUTDIR.mkdir(parents=True, exist_ok=True)
    for name, img in (
        ("ai-agent-accountability-1.webp", figure1()),
        ("ai-agent-accountability-2.webp", figure2()),
    ):
        path = OUTDIR / name
        img.save(path, "WEBP", quality=90, method=6)
        print(f"{path.relative_to(ROOT)}  {path.stat().st_size // 1024}KB")


if __name__ == "__main__":
    main()
