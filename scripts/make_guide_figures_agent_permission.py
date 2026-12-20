#!/usr/bin/env python3
"""특집 「AI 비서한테 카드 맡기는 세상, "그만 써" 한마디가 안 통하는 이유」 공유 이미지(1200x675 webp).

    python3 scripts/make_guide_figures_agent_permission.py

assets/guides/agent-permission-revocation-1.webp  OG 이미지 겸 특집 대표 그림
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


def cover():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)

    # 상단 키커·제목
    d.rectangle((48, 34, 96, 40), fill=ACCENT)
    text(d, (48, 56), "앤서픽 매거진 · 특집 · 규제와 기술", 19, INK3)
    text(d, (48, 88), "AI 비서한테 카드 맡기는 세상,", 46, INK, bold=True)
    text(d, (48, 148), "\"그만 써\" 한마디가 안 통하는 이유", 46, INK, bold=True)
    text(d, (48, 214), "권한을 내줄 때보다, 회수할 때가 더 어렵습니다.", 22, INK2)

    # 흐름 3칸: 권한 회수 → 받는 쪽 캐시 → 계속 통과
    top, bottom = 268, 474
    boxes = [
        (48, 398, "권한 회수", "발급자가 스위치를 내림", "방금 이 에이전트 권한을 뺏었어", "발급자는 이미 차단", ACCENT),
        (426, 776, "받는 쪽 캐시", "공개키를 외워 둔 시간", "10분 · 1시간 · 길게는 하루", "확인 없이 외워 둔 열쇠", INK2),
        (804, 1152, "그 사이의 서버", "정상 손님으로 계속 통과", "메모리를 새로 고치기 전까지", "당장은 멈추지 않음", ACCENT),
    ]
    for x0, x1, head, tag, line, foot_line, color in boxes:
        d.rectangle((x0, top, x1, bottom), outline=RULE, width=1, fill=(252, 251, 248))
        d.rectangle((x0, top, x0 + 6, bottom), fill=color)
        text(d, (x0 + 22, top + 16), head, 24, INK, bold=True)
        text(d, (x0 + 22, top + 58), tag, 15, INK3)
        lines = wrap(d, line, 18, x1 - x0 - 44)
        for i, ln in enumerate(lines):
            text(d, (x0 + 22, top + 88 + i * 28), ln, 18, INK if i == 0 else INK2, bold=(i == 0))
        d.line((x0 + 22, bottom - 44, x1 - 22, bottom - 44), fill=RULE, width=1)
        text(d, (x0 + 22, bottom - 34), foot_line, 15, INK3)
    # 화살표
    for ax in (406, 784):
        text(d, (ax, top + 90), "→", 26, INK3, anchor="ma")

    # 하단 정리 띠 (본문 마지막 문장)
    d.rectangle((48, 508, W - 48, 584), outline=RULE, width=1, fill=SOFT)
    text(d, (68, 520), "입구만 깐깐하게 막아놓고 출구 문고리가 고장 나 있으면,", 19, INK)
    text(d, (68, 548), "아무리 좋은 자물쇠를 채워도 안심이 안 된다.", 19, INK2)

    # 푸터
    d.line((48, 618, W - 48, 618), fill=RULE, width=1)
    text(d, (48, 630), "발행 2026.12.20 · 앤서픽 편집부", 15, INK3)
    text(d, (W - 48, 630), "minmax10.com", 15, INK3, anchor="ra")
    return img


def main():
    OUTDIR.mkdir(parents=True, exist_ok=True)
    img = cover()
    path = OUTDIR / "agent-permission-revocation-1.webp"
    img.save(path, "WEBP", quality=90, method=6)
    print(f"{path.relative_to(ROOT)}  {path.stat().st_size // 1024}KB")


if __name__ == "__main__":
    main()
