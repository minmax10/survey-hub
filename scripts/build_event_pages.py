#!/usr/bin/env python3
"""공고마다 고유 주소를 가진 정적 페이지(`events/<id>.html`)를 만든다.

    python3 scripts/build_event_pages.py            # 전체 생성
    python3 scripts/build_event_pages.py --only 3   # 앞에서 3건만(확인용)
    python3 scripts/build_event_pages.py --check    # 빠진 페이지·오래된 페이지 확인

페이지에 들어가는 것
- index.html 과 같은 보안 메타 헤더(CSP·Referrer-Policy·nosniff·Permissions-Policy)
  → guides/index.html 의 헤더를 그대로 읽어 와 사이트 전체가 같은 값을 쓰게 한다.
- 애드센스 <head> 로더(ca-pub-1010841568199131), OG/Twitter/canonical, JSON-LD
- 당첨확률·소요시간·개인정보·참여 조건 요약, 공고 상세·참여 팁·공식 링크(rel="noopener noreferrer")
- 지금 참여 가능한 비슷한 이벤트 카드 4개 + 실전 가이드 카드 2편(내부 순환)
- 마감돼 `surveys.json` 에서 빠진 공고도 `data/event_archive.json` 에 남겨 페이지를 404로
  날리지 않고 "해당 설문·이벤트는 마감(종료)되었습니다" 안내 + 지금 접수 중인 공고 4건으로
  다시 그린다(HTTP 200, 검색 자산 보존). 목록·sitemap 에는 넢지 않는다.
- 2026-12-11 이전에 파일을 직접 지웠던 공고는 `scripts/restore_deleted_events.py` 로
  git 이력에서 되살려 같은 아카이브에 넣는다(종료 안내 페이지).
- `events/index.html`: 전체 공고를 마감순으로 모은 목록 + 마감된 공고 30건(내부 링크용)
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from collectors import base  # noqa: E402
import home_report  # noqa: E402

DATA_PATH = ROOT / "data" / "surveys.json"
# 마감돼 surveys.json 에서 빠진 공고도 페이지를 지우지 않고 여기에 남긴다(SEO 자산 보존).
ARCHIVE_PATH = ROOT / "data" / "event_archive.json"
OUT_DIR = ROOT / "events"
INDEX_PATH = ROOT / "index.html"
HEAD_SOURCE = ROOT / "guides" / "index.html"
SITE_URL = "https://minmax10.com/"
SITE_NAME = "앤서픽"
ADS_CLIENT = "ca-pub-1010841568199131"
GA_ID = "G-4FF2WR5F5H"
# events/ 아래 페이지용 GA4 로더(경로는 events/ 기준). CSP 때문에 인라인 대신 외부 js/ga.js 를 쓴다.
GA_HEAD = (
    f'<script async src="https://www.googletagmanager.com/gtag/js?id={GA_ID}"></script>\n'
    '<!-- GA4: CSP 때문에 인라인 대신 외부 파일로 큐를 채운다 -->\n'
    '<script src="../js/ga.js"></script>'
)

CATEGORY_LABEL = {"vote": "설문·투표", "gift": "기프티콘·이벤트", "research": "고단가 리서치"}

CATEGORY_GUIDE = {
    "vote": [
        ("guides/public-survey-winning-tips.html", "공공기관 설문, 당첨 확률 높이는 실전 팁", "25편 · 설문"),
        ("guides/public-survey-odds.html", "공공기관 설문, 왜 생각보다 잘 될까", "1편 · 경쟁률"),
    ],
    "gift": [
        ("guides/quiz-answer-speed.html", "초성·OX 퀴즈 정답 빨리 확인하는 법", "24편 · 퀴즈"),
        ("guides/winning-check-routine.html", "당첨 문자·기프티콘 확인 루틴", "5편 · 당첨 확인"),
    ],
    "research": [
        ("guides/focus-group-screening.html", "좌담회·인터뷰 스크리닝 통과법", "3편 · 리서치"),
        ("guides/privacy-line.html", "개인정보 지키면서 응모하는 선", "2편 · 개인정보"),
    ],
}


# ---------------------------------------------------------------------------
# 원본 헤더 읽기
# ---------------------------------------------------------------------------

def read_head_parts() -> dict:
    """index.html/guides/index.html 에서 보안 헤더·애드센스·CSS 버전을 그대로 가져온다."""
    index_html = INDEX_PATH.read_text(encoding="utf-8")
    guide_html = HEAD_SOURCE.read_text(encoding="utf-8") if HEAD_SOURCE.exists() else index_html
    source = guide_html

    csp = re.search(r'<meta http-equiv="Content-Security-Policy" content="([^"]+)">', source)
    referrer = re.search(r'<meta name="referrer" content="([^"]+)">', source)
    nosniff = re.search(r'<meta http-equiv="X-Content-Type-Options" content="([^"]+)">', source)
    permissions = re.search(r'<meta http-equiv="Permissions-Policy" content="([^"]+)">', source)
    ads_loader = re.search(
        r'<script async src="https://pagead2\.googlesyndication\.com/pagead/js/adsbygoogle\.js\?client='
        + ADS_CLIENT
        + r'" crossorigin="anonymous"></script>',
        index_html,
    )
    style_version = re.search(r'href="(?:\.\./)?css/style\.css\?v=([\w.-]+)"', source)
    doc_version = re.search(r'href="(?:\.\./)?css/doc\.css\?v=([\w.-]+)"', source)
    ads_version = re.search(r'src="(?:\.\./)?js/ads\.js\?v=([\w.-]+)"', source)

    missing = [
        name
        for name, match in [
            ("Content-Security-Policy", csp),
            ("Referrer-Policy", referrer),
            ("X-Content-Type-Options", nosniff),
            ("Permissions-Policy", permissions),
            ("애드센스 로더", ads_loader),
        ]
        if not match
    ]
    if GA_ID not in index_html:
        print(f"경고: index.html 에 GA4({GA_ID}) 로더가 없습니다(생성 페이지에는 템플릿 값으로 들어감)")
    if missing:
        raise SystemExit(f"head 원본에서 찾지 못했습니다: {', '.join(missing)}")

    if "cloudflareinsights" not in (csp.group(1) if csp else ""):
        print("경고: CSP 에 static.cloudflareinsights.com 이 없습니다(다른 페이지와 다를 수 있음)")

    return {
        "csp": csp.group(1),
        "referrer": referrer.group(1),
        "nosniff": nosniff.group(1),
        "permissions": permissions.group(1),
        "ads_loader": ads_loader.group(0),
        "style_v": style_version.group(1) if style_version else "20261208s",
        "doc_v": doc_version.group(1) if doc_version else "20261208k",
        "ads_v": ads_version.group(1) if ads_version else "20261208f",
    }


# ---------------------------------------------------------------------------
# 표기 도우미
# ---------------------------------------------------------------------------

def esc(value) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def esc_attr(value: str) -> str:
    """속성값용 — 쌍따옴표로 감싸므로 따옴표 문자는 그대로 둔다(CSP 문자열 가독성)."""
    return str(value or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def parse_dt(value):
    if not value:
        return None
    try:
        moment = dt.datetime.fromisoformat(value)
    except ValueError:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=base.KST)
    return moment


def format_deadline(value) -> str:
    moment = parse_dt(value)
    if not moment:
        return "상시"
    moment = moment.astimezone(base.KST)
    weekday = "월화수목금토일"[moment.weekday()]
    return f"{moment.year}.{moment.month:02d}.{moment.day:02d}({weekday}) {moment.hour:02d}:{moment.minute:02d}"


def dday_label(value, now) -> tuple[str, str]:
    moment = parse_dt(value)
    if not moment:
        return "상시", "none"
    today = now.astimezone(base.KST).date()
    days = (moment.astimezone(base.KST).date() - today).days
    if days < 0:
        return f"D+{-days}", "past"
    if days == 0:
        return "D-DAY", "today"
    if days <= 7:
        return f"D-{days}", "soon"
    return f"D-{days}", "none"


def host_of(url: str) -> str:
    match = re.match(r"https?://([^/]+)", url or "")
    return match.group(1).replace("www.", "") if match else ""


def range_start(note: str, now) -> str | None:
    if not note:
        return None
    first = re.split(r"~|～|〜", note)[0]
    iso, _ = base.parse_deadline(first, now)
    return iso


MONEY_RE = re.compile(r"(\d[\d,]*\s*(?:만\s*(?:\d+\s*천)?|천)?\s*원)")
# 경품 문구에서 브랜드만 남길 때 같이 지우는 군더더기
GENERIC_REWARD_WORDS = {
    "모바일", "금액권", "상품권", "기프티콘", "쿠폰", "상당", "추첨", "증정", "제공",
    "아이스", "세트", "정", "명", "외", "등", "및", "또는", "권", "개", "매",
}


def price_token(text: str) -> str:
    """경품 문구에서 눈에 띄는 금액 표기 하나를 뽑는다('5,000원', '1만원')."""
    match = MONEY_RE.search(text or "")
    return re.sub(r"\s+", "", match.group(1)) if match else ""


def reward_headline(item: dict) -> str:
    """스니펫용 짧은 경품 표기. '다이소 5,000원', '네이버페이 5천원', '커피'처럼."""
    reward = re.sub(r"\s+", " ", (item.get("reward") or "")).strip()
    money = price_token(reward)
    brand = MONEY_RE.sub(" ", reward)
    words = [w.strip("()[]·,+%") for w in re.split(r"[\s,·/]+", brand) if w.strip("()[]·,+%")]
    keep: list[str] = []
    for word in words:
        if len(word) < 2 or word in GENERIC_REWARD_WORDS:
            continue
        keep.append(word[:8])
        if len(keep) == 2:
            break
    head = " ".join(keep).strip()
    if len(head) > 10 and len(keep) > 1:
        head = keep[0]
    head = head[:12].strip()
    if head and money:
        return f"{head} {money}"
    if money:
        return money
    if head:
        return head
    return reward[:10].strip()


def value_line(item: dict, now, core: str = "") -> str:
    """제목 뒤에 붙는 한 줄 — 무엇을 얼마에 언제까지."""
    parts = []
    head = reward_headline(item)
    # 제목에 이미 있는 브랜드를 한 번 더 반복하지 않는다.
    if head and core and head.split(" ")[0] in core:
        head = price_token(item.get("reward") or "")
    if head:
        parts.append(head)
    winners = re.sub(r"\s+", "", item.get("winners") or "")
    if winners and len(winners) <= 8:
        parts.append(winners)
    moment = parse_dt(item.get("deadline"))
    if moment:
        moment = moment.astimezone(base.KST)
        label, urgency = dday_label(item.get("deadline"), now)
        parts.append("오늘 마감" if urgency == "today" else f"{moment.month}/{moment.day} 마감")
    else:
        parts.append("상시")
    line = "·".join(part for part in parts if part)
    if len(line) > 26 and len(parts) > 2:
        line = "·".join([parts[0], parts[-1]])
    return line


def clean_core_title(item: dict) -> str:
    """스니펫에서 잘리지 않게 앞의 [기관] 머리와 끝의 '이벤트'를 덜어 낸다.

    다만 기관 이름이 제목에서 통째로 사라지면 검색에서 불리하므로, 남는 제목에 기관명이
    들어 있을 때만 머리를 덜어 낸다.
    """
    core = re.sub(r"\s+", " ", item.get("title") or "").strip()
    organizer = (item.get("organizer") or "").strip()
    match = re.match(r"^\[([^\]]+)\]\s*(.+)$", core)
    if match and organizer and (match.group(1) in organizer or organizer in match.group(1)):
        rest = match.group(2).strip()
        key = organizer[:6]
        if rest and key and key in rest:
            core = rest
    core = re.sub(r"\s*(이벤트|EVENT)$", "", core, flags=re.IGNORECASE).strip()
    if len(core) > 40:
        # 긴 제목은 영문 괄호 안 부연을 덜어 스니펫에서 잘리는 폭을 줄인다.
        core = re.sub(r"\s*\([^)]*[A-Za-z][^)]*\)", "", core)
        core = re.sub(r"\s+", " ", core).strip()
    return core or item.get("title") or ""


# ---------------------------------------------------------------------------
# 검색 유입용 표현 — 퀴즈 정답·선착순·만족도 조사·당첨자 발표
# ---------------------------------------------------------------------------

ANNOUNCE_FWD = re.compile(
    r'발표(?:일|일은|는)?\s*[:：]?\s*(20\d{2}[.\-/]\d{1,2}[.\-/]\d{1,2}|\d{1,2}\s*월\s*\d{1,2}\s*일|\d{1,2}[-/]\d{1,2})'
)
ANNOUNCE_REV = re.compile(
    r'(\d{1,2}\s*월\s*\d{1,2}\s*일|20\d{2}[.\-/]\d{1,2}[.\-/]\d{1,2})\s*(?:에\s*)?(?:당첨자\s*)?발표'
)
ANSWER_POINTER = re.compile(
    r'(있습니다|있음|나옵니다|나와|볼 수|확인할 수|확인하면|알 수|없습니다|없음|찾을 수|힌트|본문에|기사|자료|카드|보고서|게시물|누리집|페이지|영상|폼 |사이트|등장한|쪽 내용)'
)
GIFT_REWARD_RE = re.compile(
    r'(원권|원\b|상품권|페이|쿠폰|기프티콘|기프트카드|금액권|교환권|아메리카노|라떼|커피|치킨|떡|파리바게뜨|투썸|메가|스타벅스|올리브영|배달|배민|다이소|공차|이디야|교촌|컴포즈|뚜레쥬르)'
)
PHYSICAL_REWARD_RE = re.compile(r'(세트|박스|BOX|키트|쌀|달력|캐리어|헤드폰|상자|1kg|10개|반마리)')


def normalize_date_text(value: str) -> str:
    text = re.sub(r'\s+', '', value or '')
    match = re.match(r'(20\d{2})[.\-/](\d{1,2})[.\-/](\d{1,2})$', text)
    if match:
        return f"{match.group(1)}년 {int(match.group(2))}월 {int(match.group(3))}일"
    match = re.match(r'(\d{1,2})[.\-/](\d{1,2})$', text)
    if match:
        return f"{int(match.group(1))}월 {int(match.group(2))}일"
    match = re.match(r'(\d{1,2})월(\d{1,2})일$', text)
    if match:
        return f"{int(match.group(1))}월 {int(match.group(2))}일"
    return text


def announcement_of(item: dict) -> str:
    """공고의 '당첨자 발표' 날짜 — deadlineNote·summary·tip 에서 찾아 '12월 24일' 꼴로."""
    for source in (item.get("deadlineNote") or "", item.get("summary") or "", item.get("tip") or ""):
        match = ANNOUNCE_FWD.search(source) or ANNOUNCE_REV.search(source)
        if match:
            return normalize_date_text(match.group(1))
    return ""


def quiz_answer(item: dict, short: bool = False) -> str:
    """퀴즈 공고의 정답 — 제목 괄호 '(정답 …)' 또는 '정답은 …입니다' 문장에서만 뽑는다."""
    match = re.search(r'\(\s*정답\s*([^)]+)\)', item.get("title") or "")
    if match:
        return match.group(1).strip()
    for source in (item.get("tip") or "", item.get("summary") or "", " ".join(item.get("eligibility") or [])):
        for sentence in re.split(r'(?<=[.!?])\s+', source):
            if "정답은" not in sentence:
                continue
            found = re.search(r'정답은\s*(.+)', sentence)
            if not found:
                continue
            value = found.group(1).strip()
            value = re.sub(r'\s*(?:입니다|이다|이에요|예요)?\s*[.!?]?$', '', value).strip()
            if value and value[0] in "'\"‘’“”" and value[-1] in "'\"‘’“”":
                value = value[1:-1].strip()
            if len(value) > 60 or ANSWER_POINTER.search(value):
                continue
            if short and len(value) > 24 and "(" in value:
                value = value.split("(", 1)[0].strip()
            if not value or len(value) > 60:
                continue
            return value
    return ""


def is_quiz_item(item: dict) -> bool:
    return "퀴즈" in (item.get("title") or "") or "퀴즈" in (item.get("tag") or "")


def is_satisfaction_item(item: dict) -> bool:
    return "만족도" in (item.get("title") or "") or (item.get("tag") or "") == "만족도"


def is_firstcome_item(item: dict) -> bool:
    blob = " ".join([
        item.get("title") or "", item.get("reward") or "", item.get("winners") or "",
        item.get("summary") or "", item.get("tip") or "",
    ])
    return "선착순" in blob


def firstcome_phrase(item: dict) -> str:
    """'선착순 400명' 처럼 짧은 표기 — winners·reward·summary 에서 먼저 찾는다."""
    for source in (item.get("winners") or "", item.get("reward") or "", item.get("summary") or ""):
        match = re.search(r'선착순\s*\d[\d,]*\s*명', source)
        if match:
            return re.sub(r'\s+', ' ', match.group(0)).strip()
    return "선착순"


def reward_type_of(item: dict) -> str:
    """허브 빠른 필터용 경품 유형 — 첫 화면 app.js 의 rewardTypeOf 와 같은 규칙."""
    reward = str(item.get("reward") or "")
    if item.get("category") in ("research", "overseas"):
        return "cash"
    if re.search(r"포인트|네이버페이|페이|캐시|적립", reward):
        return "point"
    if re.search(r"상품권|금액권|온누리|문화상품권", reward):
        return "voucher"
    if re.search(r"기프티콘|쿠폰|교환권|커피|아메리카노|치킨|피자|케이크|아이스|음료|베이커리|디저트", reward):
        return "gift"
    if re.search(r"원|권|상품|박스|제품|화장품|세트", reward):
        return "gift"
    return "goods"


def is_gift_reward(item: dict) -> bool:
    reward = item.get("reward") or ""
    return bool(GIFT_REWARD_RE.search(reward)) and not bool(PHYSICAL_REWARD_RE.search(reward))


def split_event_title(item: dict) -> tuple[str, str]:
    """'이벤트명 — 경품 100명' 꼴에서 이벤트 이름과 경품 줄을 나눈다(경품 줄의 '(정답 …)'는 뺀다)."""
    raw = re.sub(r"\s+", " ", item.get("title") or "").strip()
    if " — " in raw:
        head, tail = raw.split(" — ", 1)
        tail = re.sub(r"\s*\(\s*정답[^)]*\)", "", tail).strip()
        if item.get("reward") or item.get("winners") or re.search(r'(\d+\s*명|원|쿠폰|기프티콘|추첨|상품권)', tail):
            return head.strip(), tail
    return raw, ""


def clean_event_name(item: dict, name: str) -> str:
    """기관 머리말·끝의 '이벤트'를 덜고, '만족도 조사 이벤트'는 '만족도 조사'로 다듬는다."""
    org = (item.get("organizer") or "").strip()
    match = re.match(r'^\[([^\]]+)\]\s*(.+)$', name)
    if match and org and (match.group(1) in org or org in match.group(1)):
        rest = match.group(2).strip()
        key = org[:6]
        if rest and key and key in rest:
            name = rest
    name = re.sub(r'(\s*(?:만족도\s*조사|설문\s*조사|고객만족도\s*조사))\s*(?:이벤트|EVENT)$', r'\1', name, flags=re.IGNORECASE)
    name = re.sub(r'(\s*(?:퀴즈|QUIZ|조사|설문(?:\s*조사)?))\s*(?:이벤트|EVENT)$', r'\1', name, flags=re.IGNORECASE).strip()
    return name or (item.get("title") or "")


def has_value_in_name(name: str, item: dict) -> bool:
    """이벤트 이름 안에 이미 경품 금액·인원이 들어 있는지(제목 뒤에 또 붙이지 않게)."""
    compact = re.sub(r'\s+', '', name or '')
    for token in re.findall(r'\d[\d,]*(?:\s*만)?\s*(?:원권|원|명)', (item.get("reward") or "") + " " + (item.get("winners") or "")):
        if re.sub(r'\s+', '', token) in compact:
            return True
    brand = re.split(r'[\s,/·+(]', (item.get("reward") or "").strip())[0].replace('모바일', '')
    if len(brand) >= 2 and brand in name:
        return True
    return False


def compact_value(item: dict) -> str:
    reward = re.sub(r'\s+', ' ', (item.get("reward") or "")).strip()
    reward = re.sub(r'\s*\([^)]*\)', '', reward).strip()
    winners = re.sub(r'\s+', ' ', (item.get("winners") or "")).strip()
    if len(reward) > 22:
        reward = price_token(reward) or reward[:22].rsplit(' ', 1)[0]
    has_count = bool(re.search(r'\d', winners))
    if reward and has_count:
        return f"{reward} {winners}"
    if reward:
        return reward
    return winners if has_count else ""


def seo_title(item: dict, now) -> str:
    """검색결과에서 바로 눌러 볼 수 있게 '이벤트명 — 정답/선착순 · 경품 · 마감'을 담는다.

    사람들이 실제로 검색하는 'OO 퀴즈 정답', 'OO 만족도 조사 기프티콘', '선착순',
    '마감일' 표현을 제목 안에 자연스럽게 둔다.
    """
    override = (item.get("seoTitle") or "").strip()
    if override:
        return override
    name, title_tail = split_event_title(item)
    name = clean_event_name(item, name)
    answer = quiz_answer(item, short=True) if is_quiz_item(item) else ""
    value = title_tail
    if not value and not has_value_in_name(name, item):
        value = compact_value(item)
    feature = ""
    if is_quiz_item(item) and answer:
        short = answer
        if len(short) > 16:
            short = ""
        feature = f" 정답 {short}" if short else " 정답"
    elif is_firstcome_item(item):
        feature = f" {firstcome_phrase(item)}"
    elif (
        is_satisfaction_item(item)
        and is_gift_reward(item)
        and "기프티콘" not in name
        and "기프티콘" not in value
        and not has_value_in_name(name, item)
    ):
        feature = " 기프티콘"
    if "선착순" in feature:
        value = re.sub(r'선착순\s*\d[\d,]*\s*명\s*', '', value).strip()
        value = re.sub(r'^선착순\s*', '', value).strip()
    moment = parse_dt(item.get("deadline"))
    if moment:
        moment = moment.astimezone(base.KST)
        _, urgency = dday_label(item.get("deadline"), now)
        deadline = "오늘 마감" if urgency == "today" else f"{moment.month}/{moment.day} 마감"
    else:
        deadline = "" if ("상시" in name or "상시" in value) else "상시"

    def compose(v: str, feat: str | None = None) -> str:
        use_feat = feature if feat is None else feat
        parts = [part for part in (v, deadline) if part]
        return f"{name}{use_feat} — {' · '.join(parts)}" if parts else f"{name}{use_feat}"

    title = compose(value)
    if len(title) > 72 and value:
        # 긴 제목은 경품 줄을 금액(또는 브랜드)·인원만 남기거나 덜어 낸다.
        money = price_token(item.get("reward") or "")
        if money:
            title = compose(money)
        else:
            brand = re.split(r'[\s,/·+(]', (item.get("reward") or "").strip())[0].replace('모바일', '')
            winners = re.sub(r'\s+', ' ', item.get("winners") or "").strip()
            shorter = f"{brand} {winners}" if (len(brand) >= 2 and re.search(r'\d', winners)) else ""
            title = compose(shorter)
    if len(title) > 72 and feature and "정답" not in feature and "선착순" not in feature:
        title = compose(value if len(compose(value, "")) <= 72 else "", "")
    if len(title) > 72:
        title = f"{name}{feature} — {deadline}" if deadline else f"{name}{feature}"
    return title


def seo_description(item: dict, now) -> str:
    """정답·경품·마감·당첨자 발표를 앞세우고, 남는 자리에 요약을 채운다."""
    override = (item.get("seoDescription") or "").strip()
    if override:
        return override
    bits = []
    answer = quiz_answer(item, short=True) if is_quiz_item(item) else ""
    if answer:
        bits.append(f"정답은 {answer}")
    reward = re.sub(r"\s+", " ", (item.get("reward") or "")).strip()
    winners = re.sub(r"\s+", " ", item.get("winners") or "").strip()
    has_count = bool(re.search(r'\d', winners))
    if reward and has_count and winners not in ("공고 참조", "공고 미표기", "미공지"):
        bits.append(f"{reward}, {winners}" if "선착순" in winners else f"{reward}, {winners} 추첨")
    elif reward:
        bits.append(reward)
    elif has_count:
        bits.append(winners if "선착순" in winners else f"{winners} 추첨")
    moment = parse_dt(item.get("deadline"))
    if moment:
        moment = moment.astimezone(base.KST)
        label, urgency = dday_label(item.get("deadline"), now)
        closing = f"{moment.month}월 {moment.day}일 마감"
        bits.append(f"{closing} ({'오늘' if urgency == 'today' else label})")
    else:
        bits.append("상시 모집")
    announce = announcement_of(item)
    if announce:
        bits.append(f"당첨자 발표 {announce}")
    if item.get("estimatedMinutes"):
        bits.append(f"약 {item['estimatedMinutes']}분")
    tags = home_report.condition_tags(item)
    if tags:
        bits.append(tags[0])
    lead = " · ".join(bits)
    if len(lead) > 150:
        return lead[:149].rsplit(" ", 1)[0] + "…"
    summary = re.sub(r"\s+", " ", (item.get("summary") or "")).strip()
    room = 155 - len(lead) - 2
    if summary and room > 24:
        body = summary
        if len(body) > room:
            body = body[: room - 1].rsplit(" ", 1)[0] + "…"
        return f"{lead}. {body}"
    return lead[:155]


def description_of(item: dict) -> str:
    """(구) 한 줄 요약 — 다른 스크립트가 참고할 수 있어 남겨 둔다."""
    text = item.get("summary") or item.get("title", "")
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > 150:
        text = text[:149].rsplit(" ", 1)[0] + "…"
    return text


# ---------------------------------------------------------------------------
# 페이지 조각
# ---------------------------------------------------------------------------

def closed_title(item: dict) -> str:
    """마감 페이지 제목 — 검색 결과에서도 '끝난 공고'임을 먼저 알린다."""
    core = re.sub(r"\s+", " ", item.get("title") or "").strip()
    if len(core) > 46:
        core = core[:45].rsplit(" ", 1)[0] + "…"
    if item.get("closedReason") == "moved":
        return f"[주소 변경] {core}"
    return f"[마감] {core}"


def closed_description(item: dict) -> str:
    """마감 페이지 설명 — 마감 시각과 '지금은 접수하지 않는다'를 앞에 둔다."""
    if item.get("closedReason") == "moved":
        return (
            "이 주소의 공고는 같은 내용의 공고로 정리되어 다른 페이지에서 안내하고 있습니다. "
            "앤서픽에서 지금 진행 중인 공공기관 설문·경품 이벤트를 확인하세요."
        )
    when = format_deadline(item.get("deadline")) if item.get("deadline") else "공고 기간 종료"
    if item.get("closedReason") == "early":
        dated = f"공고상 마감일은 {when}이었지만, " if item.get("deadline") else ""
        return (
            f"{dated}주최 측이 그보다 먼저 신청을 마감했습니다. 지금은 접수하지 않습니다. "
            "이 페이지는 검색으로 들어온 분을 위해 남겨 두었고, 지금 진행 중인 설문·경품 이벤트는 앤서픽 목록에서 볼 수 있습니다."
        )
    return (
        f"{when} 마감된 공고입니다. 지금은 접수하지 않습니다. "
        "이 페이지는 검색으로 들어온 분을 위해 남겨 두었고, 지금 진행 중인 설문·경품 이벤트는 앤서픽 목록에서 볼 수 있습니다."
    )


def head_html(item: dict, head: dict, now, closed: bool = False) -> str:
    url = f"{SITE_URL}events/{item['id']}.html"
    canonical = url
    if item.get("closedReason") == "moved" and item.get("movedTo"):
        # 같은 공고가 다른 주소에서 안내 중이면 그쪽을 정본으로 알린다.
        canonical = f"{SITE_URL}events/{item['movedTo']}.html"
    expired = closed or base.is_expired(item.get("deadline"), now)
    if expired:
        title = closed_title(item)
        desc = closed_description(item)
    else:
        title = seo_title(item, now)
        desc = seo_description(item, now)
    # 개별 공고 페이지는 진행 중이든 마감이든 검색 색인에서 뺀다(2026-12-29 애드센스
    # '가치가 별로 없는 콘텐츠' 재심사 대응). 2026-12-25 검색 색인 880개 중 832개가 같은
    # 템플릿으로 찍어 낸 개별 공고 페이지였고 그중 501개는 이미 마감된 페이지였다.
    # Google 이 자동 생성·중복성 얇은 콘텐츠로 판단하지 않도록 개별 공고는 noindex,follow 로 둔다
    # (사용자에게는 그대로 열리고 내부 링크는 따라가게 한다). 검색 색인은 매거진·허브 같은
    # 독창적 콘텐츠로 채우고, 공고 목록은 /events/ 허브에서 계속 색인된다.
    robots = "noindex,follow"

    image = SITE_URL + "og-image.png"
    thumb = item.get("thumb") or ""
    if thumb.startswith("http"):
        image = thumb

    ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebPage",
                "@id": url + "#page",
                "url": url,
                "name": item["title"],
                "description": desc,
                "inLanguage": "ko-KR",
                "isPartOf": {"@id": SITE_URL + "#website"},
                "about": [item.get("tag") or "이벤트", CATEGORY_LABEL.get(item["category"], "이벤트")],
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": SITE_NAME, "item": SITE_URL},
                    {
                        "@type": "ListItem",
                        "position": 2,
                        "name": CATEGORY_LABEL.get(item["category"], "공고"),
                        "item": SITE_URL + f"?cat={item['category']}",
                    },
                    {"@type": "ListItem", "position": 3, "name": item["title"]},
                ],
            },
            {
                "@type": "Organization",
                "@id": SITE_URL + "#publisher",
                "name": SITE_NAME,
                "url": SITE_URL,
                "logo": SITE_URL + "og-image.png",
            },
        ],
    }

    start = range_start(item.get("deadlineNote", ""), now)
    if expired:
        pass  # 마감 페이지에는 Event 구조화 데이터를 넣지 않는다(검색이 '진행 중'으로 읽지 않게).
    elif item.get("deadline") and start and start < item["deadline"]:
        ld["@graph"].append(
            {
                "@type": "Event",
                "@id": url + "#event",
                "name": item["title"],
                "description": desc,
                "startDate": start,
                "endDate": item["deadline"],
                "eventAttendanceMode": "https://schema.org/OnlineEventAttendanceMode",
                "eventStatus": "https://schema.org/EventScheduled",
                "isAccessibleForFree": True,
                "location": {"@type": "VirtualLocation", "url": item.get("url", "")},
                "organizer": {"@type": "Organization", "name": item.get("organizer", "")},
                "offers": {
                    "@type": "Offer",
                    "price": "0",
                    "priceCurrency": "KRW",
                    "availability": "https://schema.org/InStock",
                    "url": item.get("url", ""),
                },
            }
        )

    return f"""<!DOCTYPE html>
<html lang="ko" data-ads-client="{ADS_CLIENT}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<!-- 보안 헤더: index.html·guides 와 같은 값(애드센스·폰트 CDN 허용 범위) -->
<meta http-equiv="Content-Security-Policy" content="{esc_attr(head['csp'])}">
<meta name="referrer" content="{esc_attr(head['referrer'])}">
<meta http-equiv="X-Content-Type-Options" content="{esc_attr(head['nosniff'])}">
<meta http-equiv="Permissions-Policy" content="{esc_attr(head['permissions'])}">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="author" content="{SITE_NAME}">
<meta name="robots" content="{robots}">
<link rel="canonical" href="{canonical}">
<meta name="google-adsense-account" content="{ADS_CLIENT}">
{head['ads_loader']}
{GA_HEAD}

<meta property="og:type" content="article">
<meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:locale" content="ko_KR">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{esc(image)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(item['title'])} — {SITE_NAME}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{esc(image)}">

<meta name="theme-color" content="#f6f2ea">
<meta name="color-scheme" content="light">
<meta name="format-detection" content="telephone=no">

<link rel="icon" href="../favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="../favicon.png">
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<link rel="stylesheet" href="../css/style.css?v={head['style_v']}">
<link rel="stylesheet" href="../css/doc.css?v={head['doc_v']}">

<script type="application/ld+json">
{json.dumps(ld, ensure_ascii=False, indent=2)}
</script>
</head>"""


def header_html() -> str:
    return f"""<body>
<a class="skip-link" href="#main">본문 바로 보기</a>

<header class="site-header">
  <div class="header-inner">
    <a class="brand" href="/">{SITE_NAME}</a>
    <nav class="site-nav" aria-label="주요 메뉴">
      <a href="/">공고 목록</a>
      <a href="/events/" aria-current="page">전체 공고</a>
      <a href="/guides/">매거진</a>
      <a href="/indie/">인디 랩</a>
      <a href="/about.html">소개</a>
      <a href="/en/" hreflang="en">English</a>
    </nav>
  </div>
</header>
"""


def footer_html(head: dict) -> str:
    return f"""<footer class="site-footer">
  <div class="wrap">
    <nav class="footer-nav" aria-label="푸터 메뉴">
      <a href="../" class="strong">공고 목록</a>
      <a href="index.html">전체 공고</a>
      <a href="../guides/">매거진</a>
      <a href="../indie/">인디 랩</a>
      <a href="../about.html">사이트 소개</a>
      <a href="../privacy.html">개인정보처리방침</a>
      <a href="../terms.html">이용약관</a>
      <a href="../contact.html">문의</a>
    </nav>
    <p class="footer-legal">
      © 2026 {SITE_NAME}. 이 사이트는 각 기관의 공식 페이지가 아니며, 마감일·경품·참여 조건은 주최 기관의 공지가 우선합니다.<br>
      광고는 구글 애드센스를 통해 게재될 수 있으며, 광고임을 알아볼 수 있게 표시합니다.
    </p>
    <p class="footer-badges" aria-label="디렉토리 등재 배지">
      <a href="https://curlship.com" target="_blank" rel="noopener"><img src="https://curlship.com/badge.svg" alt="Listed on CurlShip" width="120" height="20" loading="lazy"></a>
      <a href="https://botpages.net/" target="_blank" rel="noopener"><img src="https://botpages.net/badge-dark.svg" alt="BotPages" width="74" height="20" loading="lazy"></a>
      <a href="https://x402-list.com/services/answerpick-x402-api?utm_source=badge&amp;utm_medium=referral&amp;utm_campaign=embed" target="_blank" rel="noopener"><img src="https://x402-list.com/badge/answerpick-x402-api.svg?data=uptime" alt="AnswerPick x402 API uptime on x402-list" width="217" height="28" loading="lazy"></a>
    </p>
  </div>
</footer>

<script src="../js/ads.js?v={head['ads_v']}" defer></script>
</body>
</html>
"""


def facts_html(item: dict, now, closed: bool = False) -> str:
    days_label, urgency = dday_label(item.get("deadline"), now)
    if closed:
        days_label, urgency = "마감", "past"
    deadline_value = format_deadline(item.get("deadline")) if item.get("deadline") else "상시"
    chance = item.get("winChance") or {}
    privacy = item.get("privacy") or {}
    cond_value, cond_sub = home_report.fact_condition(item)
    cells = [
        ("경품", item.get("reward") or "공고 참조", ""),
        ("당첨 인원", item.get("winners") or "공고 참조", ""),
        ("마감", deadline_value, days_label, "is-urgent" if urgency in ("today", "soon") else ""),
        ("예상 소요", f"약 {item['estimatedMinutes']}분" if item.get("estimatedMinutes") else "공고 참조", ""),
        ("당첨확률", chance.get("label") or "공고 참조", chance.get("note") or ""),
        ("개인정보", privacy.get("label") or "공고 참조", "로그인 필요" if privacy.get("login") else ""),
        ("참여 조건", cond_value, cond_sub),
    ]
    rows = []
    for cell in cells:
        term, value, sub = cell[0], cell[1], cell[2]
        sub_class = "sub" + (" " + cell[3] if len(cell) > 3 and cell[3] else "")
        sub_html = f'<span class="{sub_class}">{esc(sub)}</span>' if sub else ""
        rows.append(f"<div><dt>{esc(term)}</dt><dd>{esc(value)}{sub_html}</dd></div>")
    return '<dl class="detail-facts">' + "".join(rows) + "</dl>"


def checks_html(item: dict, now, closed: bool = False) -> str:
    """이 공고에만 해당하는 확인 사항 1~2줄.

    예전에는 106개 페이지가 거의 같은 4줄을 반복했는데(마감·도메인·개인정보·당첨 발표),
    그 고정 안내는 about.html 의 ‘응모 전 공통 확인’과 privacy.html 로 옮기고
    여기에는 마감 시각·참여 도메인처럼 이 공고에서만 달라지는 값만 남긴다.
    """
    checks = []
    if closed and item.get("closedReason") == "early":
        # 공고된 마감일이 아직 남았는데 주최 측이 먼저 닫은 경우. '이미 지났다'고 쓰면 사실과 다르다.
        if item.get("deadline"):
            checks.append(f"공고상 마감 시각은 {format_deadline(item['deadline'])}이었지만, 주최 측이 그보다 먼저 접수를 닫았습니다.")
        else:
            checks.append("주최 측이 공고된 마감일보다 먼저 접수를 닫았습니다.")
    elif item.get("deadline") and closed:
        checks.append(f"공고상 마감 시각은 {format_deadline(item['deadline'])}입니다. 이미 지나 참여할 수 없습니다.")
    elif item.get("deadline"):
        checks.append(f"마감은 {format_deadline(item['deadline'])}입니다. 마감 직전에는 폼이 닫히기도 하니 미리 응모하세요.")
    else:
        checks.append("마감일이 따로 적히지 않은 상시 모집 공고입니다. 공식 페이지에서 현재 모집 여부를 확인하세요.")
    host = host_of(item.get("url", ""))
    if host:
        checks.append(f"참여 링크는 {host}로 열립니다. 주최 기관의 공식 도메인인지 확인하세요.")
    note = item.get("deadlineNote") or ""
    if "발표" in note or "당첨" in note:
        checks.append(f"공고 기간은 {note}. 발표일이 지나도 연락이 없으면 기관 공지를 확인하세요.")
    return (
        '<ol class="detail-checks">'
        + "".join(f"<li>{esc(text)}</li>" for text in checks)
        + "</ol>"
        + '<p class="note detail-check-note">이름·휴대전화번호는 당첨 연락에 필요한 정보입니다. '
        "주민등록번호·계좌 비밀번호·신분증 사진을 요구하는 폼은 응모하지 마세요. "
        '<a href="../about.html#entry-check">응모 전 공통 확인 사항</a></p>'
    )


def section(title: str, body_html: str) -> str:
    return f'<section class="detail-section"><h2>{esc(title)}</h2>{body_html}</section>'


def related_choice(item: dict, items: list[dict], now, limit: int = 4) -> list[dict]:
    """같은 분류의 마감 임박 공고를 먼저, 모자라면 다른 분류로 채운다."""
    pool = [
        other
        for other in items
        if other["id"] != item["id"] and not base.is_expired(other.get("deadline"), now)
    ]
    same = [other for other in pool if other["category"] == item["category"]]
    rest = [other for other in pool if other["category"] != item["category"]]

    def by_deadline(group):
        return sorted(group, key=lambda other: (other.get("deadline") is None, other.get("deadline") or ""))

    return (by_deadline(same) + by_deadline(rest))[:limit]


def event_cards_html(chosen: list[dict], now, compact: bool = False) -> str:
    cards = []
    for other in chosen:
        label, urgency = dday_label(other.get("deadline"), now)
        moment = parse_dt(other.get("deadline"))
        date = f"{moment.month}.{moment.day:02d}" if moment else "상시"
        reward = (other.get("reward") or "경품 공고").strip()
        cards.append(
            f'<li class="ev-card"><a href="{esc(other["id"])}.html">'
            f'<span class="ev-cat">{esc(CATEGORY_LABEL.get(other["category"], "공고"))} · {esc(other.get("organizer", ""))}</span>'
            f'<strong class="ev-title">{esc(other["title"])}</strong>'
            f'<span class="ev-foot"><span class="ev-reward">{esc(reward)}</span>'
            f'<span class="dday" data-urgency="{urgency}"><span class="num">{esc(label)}</span>'
            f'<span class="date">{esc(date)}</span></span></span>'
            f"</a></li>"
        )
    return f'<ul class="ev-cards{" is-compact" if compact else ""}">' + "".join(cards) + "</ul>"


def related_html(item: dict, items: list[dict], now, limit: int = 4) -> str:
    chosen = related_choice(item, items, now, limit)
    if not chosen:
        return ""
    return (
        '<section class="detail-more"><h2>지금 참여 가능한 비슷한 이벤트</h2>'
        + event_cards_html(chosen, now)
        + '<p class="detail-backline"><a href="index.html">전체 공고 목록 보기 →</a></p></section>'
    )


def guide_html(item: dict) -> str:
    guides = CATEGORY_GUIDE.get(item["category"], CATEGORY_GUIDE["vote"])
    cards = "".join(
        f'<li class="guide-mini"><a href="../{esc(path)}">'
        f'<span class="guide-mini-kicker">{esc(kicker)}</span>'
        f'<strong>{esc(title)}</strong>'
        f'<span class="guide-mini-more">읽기 →</span></a></li>'
        for path, title, kicker in guides
    )
    return (
        '<section class="detail-guides"><h2>함께 읽으면 좋은 실전 가이드</h2>'
        f'<ul class="guide-mini-cards">{cards}</ul>'
        '<p class="detail-backline"><a href="../guides/">매거진 전체 보기 →</a></p></section>'
    )


def closed_banner_html(item: dict, items: list[dict], now) -> str:
    """마감 페이지 상단 — 404 대신 종료 상태를 분명히 알리고 진행 중인 공고로 보낸다."""
    chosen = related_choice(item, items, now, 4)
    picks = event_cards_html(chosen, now, compact=True) if chosen else ""
    deadline = format_deadline(item.get("deadline")) if item.get("deadline") else ""

    if item.get("closedReason") == "moved":
        moved_to = item.get("movedTo") or ""
        target = next((other for other in items if other["id"] == moved_to), None)
        if target and not base.is_expired(target.get("deadline"), now):
            link = f'<a class="detail-cta closed-cta" href="{esc(target["id"])}.html">같은 공고로 이동하기</a>'
            body = (
                "이 주소의 공고는 같은 내용의 공고로 정리되어 다른 주소에서 안내하고 있습니다. "
                f"<strong>{esc(target['title'])}</strong> 페이지에서 지금도 참여할 수 있는지 확인해 보세요."
            )
        elif target:
            link = f'<a class="detail-cta closed-cta" href="{esc(target["id"])}.html">같은 공고 보기</a>'
            body = "이 주소의 공고는 같은 내용의 공고로 정리되어 다른 주소에서 안내하고 있습니다. 그 공고도 마감되었습니다."
        else:
            link = '<a class="detail-cta closed-cta" href="../">지금 진행 중인 설문·이벤트 보러가기</a>'
            body = "이 주소의 공고는 목록에서 정리되어 지금은 안내하지 않습니다."
        return (
            '<div class="closed-banner" role="status">'
            '<p class="closed-mark">주소가 정리된 공고입니다</p>'
            f'<p class="closed-text">{body}</p>'
            f'{link}'
            + (f'<p class="closed-sub">지금 참여 가능한 공고 {len(chosen)}건</p>{picks}' if chosen else '')
            + "</div>"
        )

    if item.get("closedReason") == "early":
        dated = f"공고상 마감일은 <strong>{esc(deadline)}</strong>이었지만, " if deadline else ""
        note = item.get("closedNote") or ""
        return (
            '<div class="closed-banner" role="status">'
            '<p class="closed-mark">주최 측이 더 일찍 접수를 닫았습니다</p>'
            f'<p class="closed-text">{dated}공고에 적힌 날짜보다 먼저 신청이 마감됐습니다. 지금은 접수할 수 없습니다. '
            "이 페이지는 검색·외부 링크로 들어온 분을 위해 남겨 두었습니다. 아래에서 지금 접수 중인 공고를 확인해 보세요.</p>"
            + (f'<p class="closed-sub">{esc(note)}</p>' if note else '')
            + '<a class="detail-cta closed-cta" href="../">지금 진행 중인 설문·이벤트 보러가기</a>'
            + (f'<p class="closed-sub">지금 참여 가능한 공고 {len(chosen)}건</p>{picks}' if chosen else '')
            + "</div>"
        )

    when = (
        f"공고상 마감일은 <strong>{esc(deadline)}</strong>으로 이미 지났습니다."
        if deadline
        else "공고 기간이 끝났습니다."
    )
    return (
        '<div class="closed-banner" role="status">'
        '<p class="closed-mark">해당 설문·이벤트는 마감(종료)되었습니다</p>'
        f'<p class="closed-text">{when} 지금은 접수할 수 없습니다. 이 페이지는 검색·외부 링크로 '
        "들어온 분을 위해 남겨 두었습니다. 아래에서 지금 접수 중인 공고를 확인해 보세요.</p>"
        '<a class="detail-cta closed-cta" href="../">지금 진행 중인 설문·이벤트 보러가기</a>'
        + (f'<p class="closed-sub">지금 참여 가능한 공고 {len(chosen)}건</p>{picks}' if chosen else '')
        + "</div>"
    )


def page_html(item: dict, items: list[dict], head: dict, now, closed: bool = False) -> str:
    expired = closed or base.is_expired(item.get("deadline"), now)
    cta_url = item.get("url") or ""
    badges = [f'<span class="badge is-cat">{esc(CATEGORY_LABEL.get(item["category"], "공고"))}</span>']
    host = host_of(cta_url)
    if host:
        badges.append(f'<span class="badge is-source">출처 · {esc(host)}</span>')
    if expired:
        badges.append('<span class="badge is-closed">마감</span>')

    summary = item.get("summary") or (
        item["title"] + " 공고입니다. 자세한 내용과 참여 방법은 주최 기관의 공식 페이지에서 확인하세요."
    )
    eligibility = item.get("eligibility") or []
    if eligibility:
        eligibility_html = '<ul class="detail-list">' + "".join(
            f"<li>{esc(label)}</li>" for label in eligibility
        ) + "</ul>"
    else:
        eligibility_html = (
            '<p class="note">공고에 따로 적힌 참여 조건은 없습니다. 공식 페이지에서 대상과 유의 사항을 한 번 더 확인하세요.</p>'
        )

    tip_html = (
        section("이렇게 참여하면 빠릅니다", f"<p>{esc(item['tip'])}</p>")
        if item.get("tip") and not expired
        else ""
    )

    if expired:
        cta = '<a class="detail-cta" href="../">지금 진행 중인 설문·이벤트 보러가기</a>'
        cta_note = (
            f"{item.get('organizer', '주최 기관')} 공지에서 다시 열렸는지 확인하려면 "
            f'<a href="{esc(cta_url)}" target="_blank" rel="noopener noreferrer">공식 페이지</a>를 열어보세요.'
            if cta_url
            else "주최 기관 공지에서 같은 이벤트가 다시 열리는지 확인해 보세요."
        )
    else:
        cta = (
            f'<a class="detail-cta" href="{esc(cta_url)}" target="_blank" '
            f'rel="noopener noreferrer">공식 페이지에서 참여하기</a>'
            if cta_url
            else '<span class="detail-cta is-past">공식 페이지 주소를 확인할 수 없습니다</span>'
        )
        cta_note = "주최 기관의 공식 페이지가 새 창에서 열립니다. 마감·경품 조건은 공지가 우선합니다."

    # 예전에는 106개 페이지가 같은 300자 설명을 반복했다. 전체 설명은 허브(events/index.html)의
    # ‘표시 기준’ 한 곳에만 두고, 각 페이지에는 한 줄과 링크만 남긴다.
    indicator_note = (
        '<span>당첨확률·소요 시간·개인정보·참여 조건은 공고 기재만으로 정리한 참고 표시입니다.</span> '
        '<a href="index.html#indicators">표시 기준 보기</a>'
    )

    closed_note = closed_banner_html(item, items, now) if expired else ""
    tail = "" if expired else related_html(item, items, now)

    # 본문 상단 리드 — 요약을 첫 화면에 바로 두고, 검색으로 들어오는 사람이 찾는
    # 정답·선착순·만족도 조사·당첨자 발표 표현이 자연스럽게 머리 부분에 오게 한다.
    lead_text = summary
    announce = announcement_of(item)
    if not expired and announce and "발표" not in summary:
        lead_text = summary.rstrip() + f" 당첨자 발표는 {announce}입니다."
    answer = quiz_answer(item) if (not expired and is_quiz_item(item)) else ""
    answer_html = (
        f'<p class="detail-answer"><strong>퀴즈 정답</strong> {esc(answer)}</p>'
        if answer
        else ""
    )

    return f"""{head_html(item, head, now, expired)}
{header_html()}
<main id="main">
<div class="wrap detail-wrap">
  <nav class="crumb" aria-label="현재 위치">
    <a href="../">공고 목록</a> <span aria-hidden="true">›</span>
    <a href="index.html#cat-{esc(item['category'])}">{esc(CATEGORY_LABEL.get(item['category'], '공고'))}</a>
  </nav>

  <div class="detail-badges">{''.join(badges)}</div>
  <h1 class="detail-title">{esc(item['title'])}</h1>
  <p class="detail-org">주최 {esc(item.get('organizer', '정보 없음'))}{(' · ' + esc(item['tag'])) if item.get('tag') else ''}</p>

  {closed_note}
  <p class="detail-lead">{esc(lead_text)}</p>
  {answer_html}
  {facts_html(item, now, expired)}

  <p class="indicator-note">{indicator_note}</p>

  {section('참여 조건', eligibility_html)}
  {tip_html}
  {section('참여 전에 확인할 것', checks_html(item, now, expired))}

  <div class="detail-cta-block">
    {cta}
    <p class="detail-cta-note">{cta_note}</p>
  </div>

  {guide_html(item)}
  {tail}
</div>
</main>

{footer_html(head)}"""


def hub_html(items: list[dict], head: dict, now, closed_items: list[dict] | None = None) -> str:
    url = SITE_URL + "events/"
    open_items = [item for item in items if not base.is_expired(item.get("deadline"), now)]
    open_items.sort(key=lambda item: (item.get("deadline") is None, item.get("deadline") or ""))
    closed_items = closed_items or []
    expired_count = len(items) - len(open_items) + len(closed_items)
    # 허브 하단의 ‘이 목록을 보는 법’과 FAQ. JSON-LD(FAQPage)도 같은 목록으로 만든다.
    hub_faq = [
        (
            "목록은 얼마나 자주 새로워지나요?",
            "하루 네 번(09:30·14:00·19:00·22:30) 새 공고를 확인해 반영합니다. 마감된 공고는 다음 갱신에 목록에서 내리고, 선착순·정원 도달로 먼저 닫힌 공고는 마감 안내로 바꿉니다.",
        ),
        (
            "마감된 공고를 누르면 없는 페이지가 나오나요?",
            "아니요. 주소는 그대로 두고 ‘해당 설문·이벤트는 마감되었습니다’ 안내와 지금 접수 중인 공고를 보여 줍니다. 검색이나 외부 링크로 들어온 분이 빈 화면을 보지 않게 하려는 것이고, 마감된 페이지는 검색 색인에 넣지 않습니다.",
        ),
        (
            "로그인·본인인증·인증샷 같은 조건은 어디서 확인하나요?",
            "카드 아래 조건 칩과 공고 상세 페이지의 ‘참여 조건’에 적어 두었습니다. 공고문이나 응답 폼에 적혀 있지 않은 조건은 추측하지 않고 ‘공고 참조’로 표시합니다.",
        ),
        (
            "공고가 마감됐는데 목록에 아직 보일 때는요?",
            "갱신이 하루 네 번이라 조기에 닫힌 공고가 잠시 남아 있을 수 있습니다. 상세 페이지의 마감 안내와 주최 기관의 공지를 기준으로 판단해 주세요. 잘못된 항목은 문의 페이지로 알려주시면 확인 후 고칩니다.",
        ),
        (
            "새 공고 제보나 정보 수정은 어떻게 하나요?",
            "문의 페이지(minmax10.com/contact.html)에 적어 둔 이메일이나 GitHub 이슈로 보내 주세요. 공고 주소와 바뀐 내용을 함께 적어 주시면 확인이 빠릅니다.",
        ),
    ]
    hub_faq_html = "".join(
        f'<p><strong>{esc(q)}</strong><br>{esc(a)}</p>' for q, a in hub_faq
    )
    hub_ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "CollectionPage",
                "@id": url + "#page",
                "url": url,
                "name": "공공기관 설문조사·기프티콘 이벤트 전체 목록",
                "description": "마감일·선착순·당첨자 발표일·당첨 인원과 참여 조건을 함께 정리한 공공기관 설문조사·기프티콘 이벤트 전체 목록",
                "inLanguage": "ko-KR",
                "isPartOf": {"@id": SITE_URL + "#website"},
            },
            {
                "@type": "FAQPage",
                "@id": url + "#faq",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": q,
                        "acceptedAnswer": {"@type": "Answer", "text": a},
                    }
                    for q, a in hub_faq
                ],
            },
        ],
    }
    archive_html = ""
    if closed_items:
        rows = []
        for entry in closed_items[:30]:
            moment = parse_dt(entry.get("deadline"))
            when = f"{moment.year}.{moment.month:02d}.{moment.day:02d} 마감" if moment else "기간 종료"
            rows.append(
                f'<li class="archive-row"><a href="{esc(entry["id"])}.html">'
                f'<span class="archive-title">{esc(entry.get("title", ""))}</span>'
                f'<span class="archive-meta">{esc(entry.get("organizer", ""))} · {esc(when)}</span></a></li>'
            )
        archive_html = (
            '<section class="hub-group hub-archive" id="closed"><h2>마감된 공고 <span class="hub-count">'
            f'{len(closed_items)}</span></h2>'
            '<p class="note">마감된 공고는 검색으로 들어올 수 있어 페이지를 지우지 않고 남겨 둡니다. '
            '최근 것부터 30건만 보여 줍니다.</p>'
            f'<ul class="archive-list">{"".join(rows)}</ul></section>'
        )

    groups = []
    for category, label in CATEGORY_LABEL.items():
        group = [item for item in open_items if item["category"] == category]
        if not group:
            continue
        rows = []
        for item in group:
            chance = (item.get("winChance") or {}).get("label", "공고 참조")
            privacy = (item.get("privacy") or {}).get("label", "공고 참조")
            cond_chip = home_report.card_condition_chip(item)
            label_dday, urgency = dday_label(item.get("deadline"), now)
            rows.append(
                f'<li class="item is-card" data-cat="{esc(category)}" data-reward-type="{esc(reward_type_of(item))}">'
                f'<div class="item-head"><span class="cat">{esc(CATEGORY_LABEL[category])}</span>'
                f'<span class="dim" aria-hidden="true">·</span><span class="org">{esc(item.get("organizer", ""))}</span></div>'
                f'<div class="item-content">'
                f'<h3 class="item-title"><a href="{esc(item["id"])}.html">{esc(item["title"])}</a></h3>'
                f'<p class="hub-reward">경품 {esc(item.get("reward") or "공고 참조")} · 당첨 {esc(item.get("winners") or "공고 참조")}</p>'
                f'<ul class="item-meta">'
                f'<li class="meta-chip is-chance" data-level="{(item.get("winChance") or {}).get("level", "unknown")}"><span class="k">당첨확률</span><b>{esc(chance)}</b></li>'
                f'<li class="meta-chip"><span class="k">소요</span><b>{esc("약 " + str(item["estimatedMinutes"]) + "분" if item.get("estimatedMinutes") else "공고 참조")}</b></li>'
                f'<li class="meta-chip is-privacy"><span class="k">개인정보</span><b>{esc(privacy)}</b></li>'
                f'{cond_chip}'
                f'</ul></div>'
                f'<div class="item-foot"><span class="dday" data-urgency="{urgency}"><span class="num">{esc(label_dday)}</span>'
                f'<span class="date">{esc(format_deadline(item.get("deadline")))}</span></span></div>'
                f"</li>"
            )
        groups.append(
            f'<section class="hub-group" id="cat-{esc(category)}"><h2>{esc(label)} <span class="hub-count">{len(group)}</span></h2>'
            f'<ul class="list">{"".join(rows)}</ul></section>'
        )

    return f"""<!DOCTYPE html>
<html lang="ko" data-ads-client="{ADS_CLIENT}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta http-equiv="Content-Security-Policy" content="{esc_attr(head['csp'])}">
<meta name="referrer" content="{esc_attr(head['referrer'])}">
<meta http-equiv="X-Content-Type-Options" content="{esc_attr(head['nosniff'])}">
<meta http-equiv="Permissions-Policy" content="{esc_attr(head['permissions'])}">
<title>공공기관 설문조사·기프티콘 이벤트 전체 목록 — 마감일·선착순·당첨자 발표 | {SITE_NAME}</title>
<meta name="description" content="앤서픽에 정리한 공공기관·지자체 설문조사와 기프티콘·경품 이벤트 전체 목록입니다. 마감일, 선착순 여부, 당첨자 발표일, 당첨 인원과 개인정보 요구 범위, 로그인·캡처·첨부 같은 참여 조건을 함께 표시합니다.">
<meta name="robots" content="index,follow,max-image-preview:large">
<link rel="canonical" href="{url}">
<meta name="google-adsense-account" content="{ADS_CLIENT}">
{head['ads_loader']}
{GA_HEAD}
<script type="application/ld+json">
{json.dumps(hub_ld, ensure_ascii=False, indent=2)}
</script>
<meta property="og:type" content="website">
<meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:title" content="공공기관 설문조사·기프티콘 이벤트 전체 목록 | {SITE_NAME}">
<meta property="og:description" content="마감일·선착순·당첨자 발표일·당첨 인원을 함께 정리한 공공기관 설문조사·기프티콘 이벤트 전체 목록.">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE_URL}og-image.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#f6f2ea">
<meta name="color-scheme" content="light">
<link rel="icon" href="../favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<link rel="stylesheet" href="../css/style.css?v={head['style_v']}">
</head>
<body>
<a class="skip-link" href="#main">목록 바로 보기</a>
<header class="site-header">
  <div class="header-inner">
    <a class="brand" href="/">{SITE_NAME}</a>
    <nav class="site-nav" aria-label="주요 메뉴">
      <a href="/">공고 목록</a>
      <a href="/events/" aria-current="page">전체 공고</a>
      <a href="/guides/">매거진</a>
      <a href="/indie/">인디 랩</a>
      <a href="/about.html">소개</a>
      <a href="/en/" hreflang="en">English</a>
    </nav>
  </div>
</header>
<main id="main">
  <section class="wrap page-head">
    <p class="stamp"><span class="dot" aria-hidden="true"></span>{len(open_items)}건 응모 가능 · 마감된 {expired_count}건은 내렸습니다</p>
    <h1 id="page-title">공공기관 설문조사·기프티콘 이벤트 전체 목록</h1>
    <p class="lede">만족도 조사, 퀴즈 정답 이벤트, 선착순 경품까지 — 공고마다 마감일과 당첨 인원, 당첨자 발표일, 개인정보 요구 범위와 참여할 때 필요한 조건(로그인·캡처·첨부·대면 방문 등)을 함께 적었습니다. 제목을 누르면 공고별 페이지에서 참여 조건과 공식 링크를 볼 수 있습니다.</p>
  </section>

  <div class="toolbar" id="hubToolbar">
    <div class="toolbar-inner">
      <div class="tabs" role="group" aria-label="카테고리 필터" id="hubCats">
        <button class="tab" type="button" data-cat="all" aria-pressed="true">전체<span class="n" data-count="all">{len(open_items)}</span></button>
        <button class="tab" type="button" data-cat="vote" aria-pressed="false">설문·투표<span class="n">–</span></button>
        <button class="tab" type="button" data-cat="gift" aria-pressed="false">기프티콘·이벤트<span class="n">–</span></button>
        <button class="tab" type="button" data-cat="research" aria-pressed="false">고단가 리서치<span class="n">–</span></button>
      </div>
      <div class="tools">
        <div class="search-field">
          <svg class="icon" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true">
            <circle cx="8.5" cy="8.5" r="5.5"></circle>
            <path d="M13 13l4 4" stroke-linecap="round"></path>
          </svg>
          <label class="visually-hidden" for="hubSearch">공고 검색</label>
          <input id="hubSearch" type="search" inputmode="search" autocomplete="off" placeholder="기관·제목·경품 검색">
        </div>
      </div>
    </div>
    <div class="toolbar-meta">
      <span class="result-count" id="hubCount" aria-live="polite">전체 {len(open_items)}건</span>
      <button class="link-btn" type="button" id="hubReset" hidden>필터 초기화</button>
    </div>
  </div>

  <div class="wrap filter-bar" id="hubFilterBar">
    <div class="filter-row" role="group" aria-label="경품 유형 필터">
      <span class="filter-label">경품</span>
      <div class="filter-chips" id="hubRewardChips">
        <button class="filter-chip" type="button" data-reward="all" aria-pressed="true">전체<span class="n">–</span></button>
        <button class="filter-chip" type="button" data-reward="gift" aria-pressed="false">기프티콘<span class="n">–</span></button>
        <button class="filter-chip" type="button" data-reward="voucher" aria-pressed="false">상품권<span class="n">–</span></button>
        <button class="filter-chip" type="button" data-reward="point" aria-pressed="false">포인트<span class="n">–</span></button>
        <button class="filter-chip" type="button" data-reward="cash" aria-pressed="false">현금·사례비<span class="n">–</span></button>
        <button class="filter-chip" type="button" data-reward="goods" aria-pressed="false">물건·기타<span class="n">–</span></button>
      </div>
    </div>
  </div>

  <div class="wrap hub">
    <div class="empty hub-empty" id="hubEmpty" hidden>
      <strong>조건에 맞는 공고가 없습니다</strong>
      <p class="empty-desc">검색어를 짧게 바꾸거나 필터를 초기화해 보세요.</p>
      <div style="margin-top:14px"><button class="btn" type="button" id="hubEmptyReset">필터 초기화</button></div>
    </div>
    {''.join(groups)}
    {archive_html}
  </div>
  <section class="wrap hub-notes" id="howto">
    <h2>이 목록을 보는 법</h2>
    <p>
      앤서픽은 공공기관·지자체와 기업이 공개한 설문조사, 정책 투표, 퀴즈·댓글 이벤트를 직접 확인해 한곳에 모읍니다.
      목록은 하루 네 번(09:30·14:00·19:00·22:30) 새 공고를 확인해 갱신하고, 마감이 지난 공고는 목록에서 내립니다.
    </p>
    <p>
      카드에는 제목·주최·경품·마감과 함께 참여 전에 걸러야 할 조건(로그인, 본인인증, 인증샷 첨부, 대면 방문)을 적었습니다.
      조건은 공고문과 응답 폼에 적힌 것만 옮겼고, 적혀 있지 않으면 ‘공고 참조’로 둡니다.
      제목을 누르면 공고별 상세 페이지에서 참여 조건과 공식 링크를 볼 수 있고, 마감된 공고의 주소는 지우지 않고 마감 안내로 남깁니다.
    </p>
    <p class="hub-notes-links">
      고르는 기준과 응모 요령은 <a href="../guides/">매거진</a>에,
      사이트 운영 방식은 <a href="../about.html">소개</a>에,
      오류 제보와 문의는 <a href="../contact.html">문의</a>에 적어 두었습니다.
    </p>
  </section>
  <section class="wrap hub-notes" id="hub-faq">
    <h2>자주 묻는 질문</h2>
    {hub_faq_html}
  </section>
  <section class="wrap hub-notes" id="indicators">
    <h2>표시 기준</h2>
    <p>
      당첨확률은 공고에 적힌 당첨 인원을 100명 이상·20~99명·20명 미만으로 나눈 참고 표시입니다.
      응모자 수는 공개되지 않으므로 확률을 계산하지 않습니다. 소요 시간은 문항 수와 단계로,
      참여 조건은 공고와 응답 폼에 적힌 로그인·이름·연락처·주소·캡처·첨부·대면 방문 여부만 옮겨 적었고,
      개인정보 항목은 공고와 응답 폼에 적힌 것만 적었으며 적혀 있지 않으면 ‘공고 참조’로 둡니다.
    </p>
    <p class="hub-notes-links">
      <a href="../about.html#entry-check">응모 전 공통 확인 사항</a>
      <span aria-hidden="true">·</span>
      <a href="../about.html">선별 기준</a>
    </p>
  </section>
  <section class="wrap" aria-label="구독 안내">
    <aside class="subscribe subscribe-wide" aria-labelledby="subscribe-title">
      <p class="subscribe-kicker">재방문 구독</p>
      <h2 class="subscribe-title" id="subscribe-title">새 공고가 올라오면 RSS로 받아 보세요</h2>
      <p class="subscribe-desc">공고 목록과 매거진을 RSS 리더(Feedly, Inoreader 등)에 넣으면 새 글이 올라올 때 바로 받을 수 있어요. 가입도, 이메일 주소도 필요 없습니다.</p>
      <div class="subscribe-actions">
        <a class="subscribe-rss" href="../rss.xml" type="application/rss+xml"><span class="rss-ico" aria-hidden="true">RSS</span> RSS 구독</a>
        <button class="subscribe-copy" type="button" data-copy-rss="https://minmax10.com/rss.xml" aria-label="RSS 주소 복사">주소 복사</button>
      </div>
      <p class="subscribe-url"><code>https://minmax10.com/rss.xml</code></p>
      <p class="subscribe-note">텔레그램·이메일 알림은 준비 중입니다. 지금은 RSS로 새 공고를 받아 보세요.</p>
    </aside>
  </section>
</main>
<script src="../js/events.js?v=20261226a" defer></script>
<script src="../js/subscribe.js?v=20261231a" defer></script>
{footer_html(head)}"""


# ---------------------------------------------------------------------------
# 실행
# ---------------------------------------------------------------------------

def archive_sort_key(item: dict) -> str:
    return item.get("deadline") or "0000"


def load_archive() -> dict:
    if not ARCHIVE_PATH.exists():
        return {"items": []}
    try:
        data = json.loads(ARCHIVE_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        print("경고: data/event_archive.json 을 읽지 못해 빈 기록으로 시작합니다")
        return {"items": []}
    return data if isinstance(data, dict) else {"items": []}


def save_archive(entries: dict[str, dict], now) -> None:
    ordered = sorted(entries.values(), key=archive_sort_key, reverse=True)
    payload = {
        "updated": now.isoformat(timespec="seconds"),
        "note": "마감돼 surveys.json 에서 빠진 공고 기록. events/<id>.html 을 지우지 않고 마감 페이지로 다시 그린다.",
        "items": ordered,
    }
    ARCHIVE_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


HOME_LIST_START = "<!-- 홈 정적 목록 시작: app.js 가 로드되면 이 내용을 지우고 다시 그린다 -->"
HOME_LIST_END = "<!-- 홈 정적 목록 끝 -->"


def home_static_list(items: list[dict], now, limit: int = 12) -> str:
    """첫 화면 목록의 정적 사본.

    첫 화면 목록은 app.js 가 data/surveys.json 을 받아 그린다. 그래서 스크립트를
    실행하지 않는 크롤러(애드센스 심사 포함)에게는 첫 화면이 빈 목록으로 보였다.
    마감 임박 순 상위 몇 건을 같은 카드 마크업으로 미리 넣어 두고, app.js 가 뜨면
    renderList() 가 목록을 비우고 다시 그린다(중복 없음).
    """
    open_items = [item for item in items if not base.is_expired(item.get("deadline"), now)]
    open_items.sort(key=lambda item: (item.get("deadline") is None, item.get("deadline") or ""))
    rows = []
    for item in open_items[:limit]:
        category = item.get("category")
        chance = (item.get("winChance") or {}).get("label", "공고 참조")
        privacy = (item.get("privacy") or {}).get("label", "공고 참조")
        cond_chip = home_report.card_condition_chip(item)
        label_dday, urgency = dday_label(item.get("deadline"), now)
        rows.append(
            f'<li class="item is-card">'
            f'<div class="item-head"><span class="cat">{esc(CATEGORY_LABEL.get(category, "공고"))}</span>'
            f'<span class="dim" aria-hidden="true">·</span><span class="org">{esc(item.get("organizer", ""))}</span></div>'
            f'<div class="item-content">'
            f'<h3 class="item-title"><a href="events/{esc(item["id"])}.html">{esc(item.get("title", ""))}</a></h3>'
            f'<p class="hub-reward">경품 {esc(item.get("reward") or "공고 참조")} · 당첨 {esc(item.get("winners") or "공고 참조")}</p>'
            f'<ul class="item-meta">'
            f'<li class="meta-chip is-chance" data-level="{(item.get("winChance") or {}).get("level", "unknown")}"><span class="k">당첨확률</span><b>{esc(chance)}</b></li>'
            f'<li class="meta-chip"><span class="k">소요</span><b>{esc("약 " + str(item["estimatedMinutes"]) + "분" if item.get("estimatedMinutes") else "공고 참조")}</b></li>'
            f'<li class="meta-chip is-privacy"><span class="k">개인정보</span><b>{esc(privacy)}</b></li>'
            f'{cond_chip}'
            f'</ul></div>'
            f'<div class="item-foot"><span class="dday" data-urgency="{urgency}"><span class="num">{esc(label_dday)}</span>'
            f'<span class="date">{esc(format_deadline(item.get("deadline")))}</span></span></div>'
            f"</li>"
        )
    return "\n      ".join(rows)


def refresh_home_static_list(items: list[dict], now, check_only: bool = False) -> int:
    """index.html 의 정적 목록 구간을 다시 채운다. 구간 표시가 없으면 아무것도 하지 않는다."""
    target = OUT_DIR.parent / "index.html"
    if not target.exists():
        return 0
    html = target.read_text(encoding="utf-8")
    if HOME_LIST_START not in html or HOME_LIST_END not in html:
        return 0
    head_part, rest = html.split(HOME_LIST_START, 1)
    _, tail = rest.split(HOME_LIST_END, 1)
    body = home_static_list(items, now)
    updated = f"{head_part}{HOME_LIST_START}\n      {body}\n    {HOME_LIST_END}{tail}"
    # 목록 건수 표시도 같이 맞춘다(app.js가 뜨기 전 문구).
    live_count = sum(1 for item in items if not base.is_expired(item.get("deadline"), now))
    updated = re.sub(
        r'(id="resultCount" aria-live="polite">)[^<]*(</span>)',
        lambda m: f"{m.group(1)}전체 {live_count}건{m.group(2)}",
        updated,
    )
    if check_only:
        return 0 if updated == html else 1
    if updated != html:
        target.write_text(updated, encoding="utf-8")
    return 0


def build(check_only: bool = False, only: int | None = None) -> int:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    items = data.get("items", [])
    # 01 리포트(조건별 펼침 목록)에는 원래 category(overseas 포함)를 그대로 쓴다.
    report_items = [dict(item) for item in items]
    # 데이터에 사이트가 모르는 category 값이 들어오면(예: 'survey') 허브 목록에서 빠져
    # 고아 페이지가 된다. 이벤트 페이지·허브에서는 설문·투표로 붙인다.
    for item in items:
        if item.get("category") not in CATEGORY_LABEL:
            item["category"] = "vote"
    head = read_head_parts()
    now = dt.datetime.now(base.KST)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # 아카이브: 지금 목록 + 지난 빌드에서 살아 있던 공고. 마감으로 빠져도 페이지는 남긴다.
    archive = {
        entry["id"]: entry
        for entry in load_archive().get("items", [])
        if isinstance(entry, dict) and entry.get("id")
    }
    live_ids = set()
    for item in items:
        live_ids.add(item["id"])
        item.pop("archivedAt", None)
        archive[item["id"]] = item
    closed_items = [
        entry for key, entry in archive.items() if key not in live_ids
    ]
    closed_items.sort(key=archive_sort_key, reverse=True)
    for entry in closed_items:
        entry.setdefault("archivedAt", now.isoformat(timespec="seconds"))

    written = 0
    closed_written = 0
    stale = 0
    for item in items if only is None else items[:only]:
        target = OUT_DIR / f"{item['id']}.html"
        markup = page_html(item, items, head, now)
        if check_only:
            if not target.exists():
                print(f"  없음: {target.name}")
                stale += 1
            elif target.read_text(encoding="utf-8") != markup:
                print(f"  갱신 필요: {target.name}")
                stale += 1
            continue
        target.write_text(markup, encoding="utf-8")
        written += 1

    # 마감 페이지: 404 대신 상태 배너 + 대체 공고 4건으로 다시 그린다.
    if only is None:
        for entry in closed_items:
            target = OUT_DIR / f"{entry['id']}.html"
            markup = page_html(entry, items, head, now, closed=True)
            if check_only:
                if not target.exists():
                    print(f"  없음(마감): {target.name}")
                    stale += 1
                elif target.read_text(encoding="utf-8") != markup:
                    print(f"  갱신 필요(마감): {target.name}")
                    stale += 1
                continue
            target.write_text(markup, encoding="utf-8")
            closed_written += 1

    hub_target = OUT_DIR / "index.html"
    hub = hub_html(items, head, now, closed_items)
    if check_only:
        if not hub_target.exists():
            print("  없음: events/index.html")
            stale += 1
        elif hub_target.read_text(encoding="utf-8") != hub:
            print("  갱신 필요: events/index.html")
            stale += 1
        if refresh_home_static_list(items, now, check_only=True):
            print("  갱신 필요: index.html 정적 목록")
            stale += 1
        if home_report.refresh(INDEX_PATH, report_items, now, check_only=True):
            print("  갱신 필요: index.html 01 리포트")
            stale += 1
        return 1 if stale else 0

    hub_target.write_text(hub, encoding="utf-8")
    # 첫 화면(index.html)의 정적 목록과 01 실측 리포트(조건별 펼침 목록)도 같이 갱신한다.
    refresh_home_static_list(items, now)
    home_report.refresh(INDEX_PATH, report_items, now)
    save_archive(archive, now)

    # 마감된 페이지는 지우지 않는다. 아카이브에도 데이터에도 없는 파일만 알려 둔다.
    known = {f"{entry['id']}.html" for entry in archive.values()} | {"index.html"}
    unknown = sorted(path.name for path in OUT_DIR.glob("*.html") if path.name not in known)

    print(f"이벤트 페이지 {written}건 + 마감 페이지 {closed_written}건 + 목록 1건 생성 → {OUT_DIR.relative_to(ROOT)}/")
    if closed_items:
        print(f"마감 공고 페이지 {len(closed_items)}건 유지(404 방지)")
    if unknown:
        print(f"경고: 데이터에 없는 페이지 {len(unknown)}건 — 지우지 않고 그대로 둡니다: {', '.join(unknown[:5])}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="앤서픽 이벤트 정적 페이지 빌더")
    parser.add_argument("--check", action="store_true", help="빠졌거나 오래된 페이지만 확인")
    parser.add_argument("--only", type=int, default=None, help="앞에서 N건만 생성(확인용)")
    args = parser.parse_args()
    return build(check_only=args.check, only=args.only)


if __name__ == "__main__":
    raise SystemExit(main())
