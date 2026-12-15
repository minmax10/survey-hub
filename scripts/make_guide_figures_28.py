#!/usr/bin/env python3
"""특집 「AI가 내 대신 돈을 낼 때, 은행은 무엇을 믿을까」 도해 2장을 만든다 (1200x675 webp).

    python3 scripts/make_guide_figures_28.py

assets/guides/kya-agentic-payments-1.webp  AuTHENA의 세 단계 확인 구조
assets/guides/kya-agentic-payments-2.webp  RelPay가 본 수명주기 경계 세 곳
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


# ---------------------------------------------------------------- 28-1
def fig_three_tokens():
    img, d = frame(
        "앤서픽 매거진 · 특집 · 규제와 기술",
        "사람의 서명은 세 번, 열쇠는 쥐여주지 않는다",
        "JPMorgan Chase가 공개한 AuTHENA(arXiv:2612.19981)의 확인 순서.",
    )
    steps = [
        ("01", "신원 토큰", "에이전트의 키와 지출 상한을 하나로 묶는다.",
         "누가 대신하는가"),
        ("02", "과제 토큰", "이번 심부름에만 통하는 범위로 좁힌다.",
         "이번 일에만"),
        ("03", "사용자 승인", "계좌 등록·큰 결제처럼 되돌리기 어려운 행위마다,\n정확한 금액과 대상을 묶어 사람이 서명한다.",
         "얼마까지, 어디로"),
    ]
    y = 188
    for no, head, body, tag in steps:
        d.rectangle((48, y, W - 48, y + 104), outline=RULE, width=1, fill=SOFT)
        d.rectangle((48, y, 54, y + 104), fill=ACCENT)
        text(d, (78, y + 14), no, 20, ACCENT, bold=True)
        text(d, (128, y + 12), head, 26, INK, bold=True)
        for j, line in enumerate(body.split("\n")):
            text(d, (128, y + 50 + j * 24), line, 18, INK2)
        text(d, (W - 66, y + 38), tag, 20, ACCENT, bold=True, anchor="ra")
        d.line((W - 66 - d.textlength(tag, font=f(20)), y + 66, W - 66, y + 66), fill=ACCENT, width=1)
        y += 112
    d.rectangle((48, y + 4, W - 48, y + 76), fill=(252, 251, 248), outline=RULE, width=1)
    text(d, (68, y + 14), "기존 OAuth 2.0(RAR·JWT·DPoP) 위에 얹어 기존 인증 서버에서도 돌아간다.", 17, INK2)
    text(d, (68, y + 42), "지출 한도·가맹점 이름 같은 민감한 값은 영지식 증명으로 가리고, 범위 안의 거래라는 사실만 확인한다.",
         17, INK)
    foot(d, "자료: AuTHENA — Verifiable Identity, Delegation, and Mandates for Autonomous AI Agents (2026-12-12).")
    return img


# ---------------------------------------------------------------- 28-2
def fig_lifecycle():
    img, d = frame(
        "앤서픽 매거진 · 특집 · 결제 프로토콜",
        "프로토콜 7종을 뜯어보니 결함 22건",
        "RelPay(arXiv:2612.20927)가 명세와 소스코드를 검증해 정리한 수명주기 경계.",
    )
    cards = [
        ("권한 확인", "서명 없는 위임 재사용 주장을\n현재 요청자의 권한 확인 없이 받아준다",
         "이 요청을 누가 허락했는가"),
        ("사용량 차감", "같은 저장소를 쓰는 두 SDK가\n같은 이체를 두 번 인정한다",
         "같은 돈을 두 번 세지 않는가"),
        ("대금 회수", "지불자가 채널을 닫고 잠적하면\n이미 준 서비스 대금을 받지 못한다",
         "준 만큼 받을 수 있는가"),
    ]
    y = 188
    for head, body, q in cards:
        d.rectangle((48, y, W - 48, y + 104), outline=RULE, width=1, fill=(252, 251, 248))
        d.rectangle((48, y, 54, y + 104), fill=GREEN)
        text(d, (78, y + 12), head, 25, INK, bold=True)
        for j, line in enumerate(body.split("\n")):
            text(d, (78, y + 50 + j * 23), line, 17, INK2)
        d.line((680, y + 18, 680, y + 86), fill=RULE, width=1)
        text(d, (704, y + 22), "물어야 할 것", 15, INK3)
        text(d, (704, y + 48), q, 20, GREEN, bold=True)
        y += 112
    d.rectangle((48, y + 4, W - 48, y + 80), fill=SOFT)
    text(d, (68, y + 14), "서명 한 조각이 맞다고 거래 전체가 안전하지는 않다.", 19, INK, bold=True)
    text(d, (68, y + 46), "권한 확인 · 사용량 차감 · 대금 회수 경계마다 누가 무엇을 검증할지 맞물려야 한다.",
         16, INK2)
    text(d, (68, y + 68), "대상 7종: x402 · MPP · AP2 · ACP · UCP · TAP · Solana Pay", 15, INK3)
    foot(d, "자료: Beyond Payment Verification — A Lifecycle Relational Security Analysis of Agentic Payment Protocols (2026-12-13).")
    return img


def main():
    jobs = [
        (fig_three_tokens, "kya-agentic-payments-1.webp"),
        (fig_lifecycle, "kya-agentic-payments-2.webp"),
    ]
    OUTDIR.mkdir(parents=True, exist_ok=True)
    for fn, name in jobs:
        img = fn()
        path = OUTDIR / name
        img.save(path, "WEBP", quality=90, method=6)
        print(f"{path.relative_to(ROOT)}  {path.stat().st_size // 1024}KB")


if __name__ == "__main__":
    main()
