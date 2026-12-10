#!/usr/bin/env python3
"""공고마다 고유 주소를 가진 정적 페이지(`events/<id>.html`)를 만든다.

    python3 scripts/build_event_pages.py            # 전체 생성
    python3 scripts/build_event_pages.py --only 3   # 앞에서 3건만(확인용)
    python3 scripts/build_event_pages.py --check    # 빠진 페이지·오래된 페이지 확인

페이지에 들어가는 것
- index.html 과 같은 보안 메타 헤더(CSP·Referrer-Policy·nosniff·Permissions-Policy)
  → guides/index.html 의 헤더를 그대로 읽어 와 사이트 전체가 같은 값을 쓰게 한다.
- 애드센스 <head> 로더(ca-pub-1010841568199131), OG/Twitter/canonical, JSON-LD
- 당첨확률·소요시간·개인정보·난이도 요약, 공고 상세·참여 팁·공식 링크(rel="noopener noreferrer")
- 같은 분류의 다른 공고 링크
- `events/index.html`: 전체 공고를 마감순으로 모은 목록(내부 링크용)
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

DATA_PATH = ROOT / "data" / "surveys.json"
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
        ("guides/public-survey-odds.html", "공공기관 설문, 왜 생각보다 잘 될까", "경쟁률"),
        ("guides/privacy-line.html", "개인정보 지키면서 응모하는 선", "개인정보"),
    ],
    "gift": [
        ("guides/quiz-answer-guide.html", "공공기관 퀴즈 정답 찾는 법", "퀴즈"),
        ("guides/winning-check-routine.html", "당첨 문자·기프티콘 확인 루틴", "당첨 확인"),
    ],
    "research": [
        ("guides/focus-group-screening.html", "좌담회·인터뷰 스크리닝 통과법", "리서치"),
        ("guides/privacy-line.html", "개인정보 지키면서 응모하는 선", "개인정보"),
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
        return "D-0", "today"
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


def description_of(item: dict) -> str:
    text = item.get("summary") or item.get("title", "")
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > 150:
        text = text[:149].rsplit(" ", 1)[0] + "…"
    return text


# ---------------------------------------------------------------------------
# 페이지 조각
# ---------------------------------------------------------------------------

def head_html(item: dict, head: dict, now) -> str:
    url = f"{SITE_URL}events/{item['id']}.html"
    title = f"{item['title']} | {SITE_NAME}"
    desc = description_of(item)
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
    if item.get("deadline") and start and start < item["deadline"]:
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
<meta name="robots" content="index,follow,max-image-preview:large,max-snippet:-1">
<link rel="canonical" href="{url}">
<meta name="google-adsense-account" content="{ADS_CLIENT}">
{head['ads_loader']}
{GA_HEAD}

<meta property="og:type" content="article">
<meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:locale" content="ko_KR">
<meta property="og:title" content="{esc(item['title'])}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{esc(image)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(item['title'])} — {SITE_NAME}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(item['title'])}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{esc(image)}">

<meta name="theme-color" content="#ffffff" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0a0a0a" media="(prefers-color-scheme: dark)">
<meta name="color-scheme" content="light dark">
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
    <a class="brand" href="../">{SITE_NAME}</a>
    <span class="brand-tag">공공기관 설문·경품 이벤트 큐레이션</span>
    <nav class="site-nav" aria-label="주요 메뉴">
      <a href="../">공고 목록</a>
      <a href="index.html">전체 공고</a>
      <a href="../guides/">참여 꿀팁</a>
      <a href="../about.html">소개</a>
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
      <a href="../guides/">설문참여 꿀팁</a>
      <a href="../about.html">사이트 소개</a>
      <a href="../privacy.html">개인정보처리방침</a>
    </nav>
    <p class="footer-legal">
      © 2026 {SITE_NAME}. 이 사이트는 각 기관의 공식 페이지가 아니며, 마감일·경품·참여 조건은 주최 기관의 공지가 우선합니다.<br>
      광고는 구글 애드센스를 통해 게재될 수 있으며, 광고임을 알아볼 수 있게 표시합니다.
    </p>
  </div>
</footer>

<script src="../js/ads.js?v={head['ads_v']}" defer></script>
</body>
</html>
"""


def facts_html(item: dict, now) -> str:
    days_label, urgency = dday_label(item.get("deadline"), now)
    deadline_value = format_deadline(item.get("deadline")) if item.get("deadline") else "상시"
    chance = item.get("winChance") or {}
    privacy = item.get("privacy") or {}
    difficulty = item.get("difficulty") or {}
    cells = [
        ("경품", item.get("reward") or "공고 참조", ""),
        ("당첨 인원", item.get("winners") or "공고 참조", ""),
        ("마감", deadline_value, days_label, "is-urgent" if urgency in ("today", "soon") else ""),
        ("예상 소요", f"약 {item['estimatedMinutes']}분" if item.get("estimatedMinutes") else "공고 참조", ""),
        ("당첨확률", chance.get("label") or "공고 참조", chance.get("note") or ""),
        ("개인정보", privacy.get("label") or "공고 참조", "로그인 필요" if privacy.get("login") else ""),
        ("참여 난이도", difficulty.get("label") or "공고 참조", difficulty.get("note") or ""),
    ]
    rows = []
    for cell in cells:
        term, value, sub = cell[0], cell[1], cell[2]
        sub_class = "sub" + (" " + cell[3] if len(cell) > 3 and cell[3] else "")
        sub_html = f'<span class="{sub_class}">{esc(sub)}</span>' if sub else ""
        rows.append(f"<div><dt>{esc(term)}</dt><dd>{esc(value)}{sub_html}</dd></div>")
    return '<dl class="detail-facts">' + "".join(rows) + "</dl>"


def checks_html(item: dict, now) -> str:
    """이 공고에만 해당하는 확인 사항 1~2줄.

    예전에는 106개 페이지가 거의 같은 4줄을 반복했는데(마감·도메인·개인정보·당첨 발표),
    그 고정 안내는 about.html 의 ‘응모 전 공통 확인’과 privacy.html 로 옮기고
    여기에는 마감 시각·참여 도메인처럼 이 공고에서만 달라지는 값만 남긴다.
    """
    checks = []
    if item.get("deadline"):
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


def related_html(item: dict, items: list[dict], now, limit: int = 5) -> str:
    pool = [
        other
        for other in items
        if other["id"] != item["id"] and not base.is_expired(other.get("deadline"), now)
    ]
    same = [other for other in pool if other["category"] == item["category"]]
    rest = [other for other in pool if other["category"] != item["category"]]

    def by_deadline(group):
        return sorted(group, key=lambda other: (other.get("deadline") is None, other.get("deadline") or ""))

    chosen = (by_deadline(same) + by_deadline(rest))[:limit]
    if not chosen:
        return ""
    rows = []
    for other in chosen:
        label, urgency = dday_label(other.get("deadline"), now)
        chance = (other.get("winChance") or {}).get("label", "")
        rows.append(
            f'<li><a href="{esc(other["id"])}.html">'
            f'<span class="rel-title">{esc(other["title"])}</span>'
            f'<span class="rel-meta">{esc(other.get("organizer", ""))} · 당첨확률 {esc(chance)}'
            f'<span class="dday-inline" data-urgency="{urgency}">{esc(label)}</span></span>'
            f"</a></li>"
        )
    return (
        '<section class="detail-more"><h2>마감이 가까운 다른 공고</h2>'
        '<ul class="rel-list">' + "".join(rows) + "</ul>"
        '<p class="detail-backline"><a href="index.html">전체 공고 목록 보기 →</a></p></section>'
    )


def guide_html(item: dict) -> str:
    guides = CATEGORY_GUIDE.get(item["category"], CATEGORY_GUIDE["vote"])
    rows = "".join(
        f'<li><a href="../{esc(path)}"><span>{esc(title)}</span><span class="kicker">{esc(kicker)}</span></a></li>'
        for path, title, kicker in guides
    )
    rows += '<li><a href="../guides/"><span>설문참여 꿀팁 전체 보기</span><span class="kicker">전체</span></a></li>'
    return f'<section class="detail-guides"><h2>함께 읽으면 좋은 글</h2><ul class="detail-link-list">{rows}</ul></section>'


def page_html(item: dict, items: list[dict], head: dict, now) -> str:
    expired = base.is_expired(item.get("deadline"), now)
    cta_url = item.get("url") or ""
    badges = [f'<span class="badge is-cat">{esc(CATEGORY_LABEL.get(item["category"], "공고"))}</span>']
    host = host_of(cta_url)
    if host:
        badges.append(f'<span class="badge is-source">출처 · {esc(host)}</span>')
    if expired:
        badges.append('<span class="badge">마감</span>')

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

    tip_html = section("이렇게 참여하면 빠릅니다", f"<p>{esc(item['tip'])}</p>") if item.get("tip") else ""

    cta = (
        f'<a class="detail-cta{" is-past" if expired else ""}" href="{esc(cta_url)}" target="_blank" '
        f'rel="noopener noreferrer">{esc("공식 페이지 열어보기" if expired else "공식 페이지에서 참여하기")}</a>'
        if cta_url
        else '<span class="detail-cta is-past">공식 페이지 주소를 확인할 수 없습니다</span>'
    )
    cta_note = (
        "마감 시각이 지난 공고입니다. 주최 기관의 공지로 다시 열렸는지 확인해 보세요."
        if expired
        else "주최 기관의 공식 페이지가 새 창에서 열립니다. 마감·경품 조건은 공지가 우선합니다."
    )

    # 예전에는 106개 페이지가 같은 300자 설명을 반복했다. 전체 설명은 허브(events/index.html)의
    # ‘표시 기준’ 한 곳에만 두고, 각 페이지에는 한 줄과 링크만 남긴다.
    indicator_note = (
        '<span>당첨확률·소요 시간·난이도·개인정보는 공고 기재만으로 매긴 참고 표시입니다.</span> '
        '<a href="index.html#indicators">표시 기준 보기</a>'
    )

    return f"""{head_html(item, head, now)}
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

  {facts_html(item, now)}

  <p class="indicator-note">{indicator_note}</p>

  {section('이런 조사입니다', f'<p>{esc(summary)}</p>')}
  {section('참여 조건', eligibility_html)}
  {tip_html}
  {section('참여 전에 확인할 것', checks_html(item, now))}

  <div class="detail-cta-block">
    {cta}
    <p class="detail-cta-note">{esc(cta_note)}</p>
  </div>

  {guide_html(item)}
  {related_html(item, items, now)}
</div>
</main>

{footer_html(head)}"""


def hub_html(items: list[dict], head: dict, now) -> str:
    url = SITE_URL + "events/"
    open_items = [item for item in items if not base.is_expired(item.get("deadline"), now)]
    open_items.sort(key=lambda item: (item.get("deadline") is None, item.get("deadline") or ""))
    expired_count = len(items) - len(open_items)

    groups = []
    for category, label in CATEGORY_LABEL.items():
        group = [item for item in open_items if item["category"] == category]
        if not group:
            continue
        rows = []
        for item in group:
            chance = (item.get("winChance") or {}).get("label", "공고 참조")
            privacy = (item.get("privacy") or {}).get("label", "공고 참조")
            difficulty = (item.get("difficulty") or {}).get("label", "공고 참조")
            label_dday, urgency = dday_label(item.get("deadline"), now)
            rows.append(
                f'<li class="item is-card">'
                f'<div class="item-head"><span class="cat">{esc(CATEGORY_LABEL[category])}</span>'
                f'<span class="dim" aria-hidden="true">·</span><span class="org">{esc(item.get("organizer", ""))}</span></div>'
                f'<div class="item-content">'
                f'<h3 class="item-title"><a href="{esc(item["id"])}.html">{esc(item["title"])}</a></h3>'
                f'<p class="hub-reward">경품 {esc(item.get("reward") or "공고 참조")} · 당첨 {esc(item.get("winners") or "공고 참조")}</p>'
                f'<ul class="item-meta">'
                f'<li class="meta-chip is-chance" data-level="{(item.get("winChance") or {}).get("level", "unknown")}"><span class="k">당첨확률</span><b>{esc(chance)}</b></li>'
                f'<li class="meta-chip"><span class="k">소요</span><b>{esc("약 " + str(item["estimatedMinutes"]) + "분" if item.get("estimatedMinutes") else "공고 참조")}</b></li>'
                f'<li class="meta-chip is-privacy"><span class="k">개인정보</span><b>{esc(privacy)}</b></li>'
                f'<li class="meta-chip is-level" data-level="{(item.get("difficulty") or {}).get("level", "normal")}"><span class="k">난이도</span><b>{esc(difficulty)}</b></li>'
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
<title>전체 공고 목록 — 마감·당첨확률·개인정보·난이도 한눈에 | {SITE_NAME}</title>
<meta name="description" content="앤서픽에 정리한 공공기관·지자체 설문과 경품 이벤트 전체 목록입니다. 마감 시각, 당첨 인원, 개인정보 요구 범위, 참여 난이도를 함께 표시합니다.">
<meta name="robots" content="index,follow,max-image-preview:large">
<link rel="canonical" href="{url}">
<meta name="google-adsense-account" content="{ADS_CLIENT}">
{head['ads_loader']}
{GA_HEAD}
<meta property="og:type" content="website">
<meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:title" content="전체 공고 목록 | {SITE_NAME}">
<meta property="og:description" content="마감·당첨확률·개인정보·난이도를 함께 정리한 공공기관 설문·경품 이벤트 전체 목록.">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE_URL}og-image.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#ffffff" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0a0a0a" media="(prefers-color-scheme: dark)">
<meta name="color-scheme" content="light dark">
<link rel="icon" href="../favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<link rel="stylesheet" href="../css/style.css?v={head['style_v']}">
</head>
<body>
<a class="skip-link" href="#main">목록 바로 보기</a>
<header class="site-header">
  <div class="header-inner">
    <a class="brand" href="../">{SITE_NAME}</a>
    <span class="brand-tag">공공기관 설문·경품 이벤트 큐레이션</span>
    <nav class="site-nav" aria-label="주요 메뉴">
      <a href="../">공고 목록</a>
      <a href="index.html" aria-current="page">전체 공고</a>
      <a href="../guides/">참여 꿀팁</a>
      <a href="../about.html">소개</a>
    </nav>
  </div>
</header>
<main id="main">
  <section class="wrap page-head">
    <p class="stamp"><span class="dot" aria-hidden="true"></span>{len(open_items)}건 응모 가능 · 마감 지난 {expired_count}건은 내려감</p>
    <h1 id="page-title">전체 공고 목록</h1>
    <p class="lede">공고마다 마감 시각과 당첨 인원, 개인정보 요구 범위, 참여 난이도를 함께 적었습니다. 제목을 누르면 공고별 페이지에서 참여 조건과 공식 링크를 볼 수 있습니다.</p>
  </section>
  <div class="wrap hub">
    {''.join(groups)}
  </div>
  <section class="wrap hub-notes" id="indicators">
    <h2>표시 기준</h2>
    <p>
      당첨확률은 공고에 적힌 당첨 인원을 100명 이상·20~99명·20명 미만으로 나눈 참고 표시입니다.
      응모자 수는 공개되지 않으므로 확률을 계산하지 않습니다. 소요 시간은 문항 수와 단계로,
      참여 난이도는 로그인·자격 확인·첨부 여부로 나눈 참고 표시이고, 개인정보 항목은 공고와 응답 폼에 적힌 것만 적었으며
      적혀 있지 않으면 ‘공고 참조’로 둡니다.
    </p>
    <p class="hub-notes-links">
      <a href="../about.html#entry-check">응모 전 공통 확인 사항</a>
      <span aria-hidden="true">·</span>
      <a href="../about.html">선별·검수 기준</a>
    </p>
  </section>
</main>
{footer_html(head)}"""


# ---------------------------------------------------------------------------
# 실행
# ---------------------------------------------------------------------------

def build(check_only: bool = False, only: int | None = None) -> int:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    items = data.get("items", [])
    # 데이터에 사이트가 모르는 category 값이 들어오면(예: 'survey') 허브 목록에서 빠져
    # 고아 페이지가 된다. 이벤트 페이지·허브에서는 설문·투표로 붙인다.
    for item in items:
        if item.get("category") not in CATEGORY_LABEL:
            item["category"] = "vote"
    head = read_head_parts()
    now = dt.datetime.now(base.KST)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    written = 0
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

    hub_target = OUT_DIR / "index.html"
    hub = hub_html(items, head, now)
    if check_only:
        if not hub_target.exists():
            print("  없음: events/index.html")
            stale += 1
        return 1 if stale else 0

    hub_target.write_text(hub, encoding="utf-8")

    # 목록에 없는 이벤트 페이지 정리(공고가 내려간 경우).
    known = {f"{item['id']}.html" for item in items} | {"index.html"}
    removed = 0
    for path in OUT_DIR.glob("*.html"):
        if path.name not in known:
            path.unlink()
            removed += 1

    print(f"이벤트 페이지 {written}건 + 목록 1건 생성 → {OUT_DIR.relative_to(ROOT)}/")
    if removed:
        print(f"목록에 없는 페이지 {removed}건 삭제")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="앤서픽 이벤트 정적 페이지 빌더")
    parser.add_argument("--check", action="store_true", help="빠졌거나 오래된 페이지만 확인")
    parser.add_argument("--only", type=int, default=None, help="앞에서 N건만 생성(확인용)")
    args = parser.parse_args()
    return build(check_only=args.check, only=args.only)


if __name__ == "__main__":
    raise SystemExit(main())
