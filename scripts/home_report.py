#!/usr/bin/env python3
"""01 실측 리포트 섹션을 data/surveys.json 에서 다시 만든다.

    python3 scripts/home_report.py            # index.html 의 01 섹션 갱신
    python3 scripts/home_report.py --check    # 달라졌는지만 확인

- 8개 조건(마감 요일·당첨 인원·이름·연락처·주소·로그인·캡처·대면)에 해당하는
  '지금 응모 가능한' 공고를 세고, 각 행을 누르면 실제 공고 목록이 펼쳐지도록
  <details> 아코디언을 index.html 안에 정적으로 넣는다.
- 표시 숫자와 펼쳐지는 목록 개수는 같은 목록에서 나오므로 항상 같다.
- build_event_pages.py 가 빌드할 때 refresh_home_report() 를 호출해
  앞으로 정기 리서치가 돌 때도 이 섹션이 다시 계산된다.

'참여 난이도' 같은 등급 대신 실제 조건(로그인 필요, 이름·연락처, 캡처·첨부,
대면 방문 등)만 보여 준다. 조건 판별 규칙은 js/app.js 의 conditionTags() 와
같은 기준을 쓴다(둘 중 하나를 고치면 다른 쪽도 같이 고친다).
"""
from __future__ import annotations

import datetime as dt
import html
import json
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from collectors import base  # noqa: E402

INDEX_PATH = ROOT / "index.html"

# 직접 응모하며 남긴 수동 기록(자동 집계 불가) — 바뀌면 이 두 값만 고친다.
DIRECT_APPLIED = 468
DIRECT_APPLIED_ASOF = "12월 25일 기준"
PRIZES_RECEIVED = 3
PRIZES_RECEIVED_LIST = "한국관광공사 커피 · 행안부 GS25 5천원권 · 소방청 메가커피"

FIRST_PAGE = 12  # 먼저 보여 주는 건수. 나머지는 '더 보기' 안에 접어 둔다.

CATEGORY_LABEL = {
    "vote": "설문·투표",
    "gift": "기프티콘·이벤트",
    "research": "고단가 리서치",
    "overseas": "해외 유료 리서치",
}

START_MARK = "<!-- build:home-report:start -->"
END_MARK = "<!-- build:home-report:end -->"

ATTACH_RE = re.compile(r"캡처|첨부|인증샷|구독\s*인증|이미지\s*업로드")
INPERSON_RE = re.compile(r"대면|현장|본사|방문")
CONSULT_RE = re.compile(r"좌담회")
ONLINE_RE = re.compile(r"온라인")


def esc(value) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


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


# ---------------------------------------------------------------------------
# 실제 조건 판별 (js/app.js 의 conditionTags 와 같은 규칙)
# ---------------------------------------------------------------------------

def item_text(item: dict) -> str:
    parts = []
    for key in ("title", "summary", "tip", "winners"):
        value = item.get(key)
        if value:
            parts.append(str(value))
    parts.extend(str(x) for x in (item.get("eligibility") or []))
    return " ".join(parts)


def privacy_of(item: dict) -> dict:
    return item.get("privacy") or {}


def fields_of(item: dict) -> list:
    return list(privacy_of(item).get("fields") or [])


def needs_login(item: dict) -> bool:
    return bool(privacy_of(item).get("login"))


def is_contact_only(item: dict) -> bool:
    fields = fields_of(item)
    return bool(fields) and set(fields) <= {"성명", "연락처"}


def has_address(item: dict) -> bool:
    privacy = privacy_of(item)
    return "주소" in fields_of(item) or "주소" in str(privacy.get("label") or "")


def is_capture(item: dict) -> bool:
    return bool(ATTACH_RE.search(item_text(item)))


def is_in_person(item: dict) -> bool:
    if item.get("category") != "research":
        return False
    text = item_text(item)
    return bool(INPERSON_RE.search(text)) or (
        bool(CONSULT_RE.search(text)) and not ONLINE_RE.search(text)
    )


def is_qualification(item: dict) -> bool:
    note = str((item.get("difficulty") or {}).get("note") or "")
    return "자격" in note or "스크리닝" in note


def condition_tags(item: dict) -> list[str]:
    """카드·상세에 보여 줄 실제 조건 (등급·난이도 표시 대신)."""
    tags = []
    if is_in_person(item):
        tags.append("대면 방문")
    if is_capture(item):
        tags.append("캡처·첨부")
    if is_qualification(item):
        tags.append("자격 확인")
    if needs_login(item):
        tags.append("로그인 필요")
    if has_address(item):
        tags.append("주소까지")
    if is_contact_only(item):
        tags.append("이름·연락처")
    return tags


def card_condition_tags(item: dict) -> list[str]:
    """목록 카드에 붙일 조건. 개인정보 칩이 이미 보여 주는 항목은 뺀다."""
    keep = ("대면 방문", "캡처·첨부", "자격 확인")
    return [tag for tag in condition_tags(item) if tag in keep]


def participation_note(item: dict) -> str:
    """참여 절차 메모(공고문에서 읽은 실제 단계). 예전 '난이도' 메모 자리."""
    return str((item.get("difficulty") or {}).get("note") or "")


def card_condition_chip(item: dict) -> str:
    """목록 카드의 '조건' 칩(실제 조건이 있을 때만). 없으면 빈 문자열."""
    tags = card_condition_tags(item)
    if not tags:
        return ""
    return (
        '<li class="meta-chip is-condition"><span class="k">조건</span>'
        f'<b>{esc(" · ".join(tags))}</b></li>'
    )


def fact_condition(item: dict) -> tuple[str, str]:
    """상세 표의 '참여 조건' 칸 값과 보조 줄."""
    tags = condition_tags(item)
    note = participation_note(item)
    value = " · ".join(tags) if tags else (note or "공고 참조")
    sub = note if tags and note else ""
    return value, sub


# ---------------------------------------------------------------------------
# 8개 조건 분류
# ---------------------------------------------------------------------------

def _win_count(item: dict):
    count = (item.get("winChance") or {}).get("count")
    return count if isinstance(count, (int, float)) else None


def _is_sunday(item: dict, now) -> bool:
    moment = parse_dt(item.get("deadline"))
    return moment is not None and moment.astimezone(base.KST).weekday() == 6


def _is_win100(item: dict, now) -> bool:
    return (_win_count(item) or 0) >= 100


def _is_win20(item: dict, now) -> bool:
    count = _win_count(item)
    return count is not None and 0 < count <= 20


REPORT_CATEGORIES = [
    ("sunday", "마감이 일요일에 몰린 공고", "공고에 적힌 마감일이 일요일인 곳", _is_sunday),
    ("win100", "당첨 인원 100명 이상", "공고에 적힌 당첨 인원이 100명 이상인 곳", _is_win100),
    ("win20", "당첨 인원 20명 이하", "공고에 적힌 당첨 인원이 1~20명인 곳", _is_win20),
    ("contact", "이름·연락처만 받는 곳", "입력 항목이 이름과 연락처뿐인 곳(주소·캡처 등은 받지 않음)", lambda it, now: is_contact_only(it)),
    ("address", "주소까지 받는 곳", "당첨 안내·배송에 주소를 입력받는 곳", lambda it, now: has_address(it)),
    ("login", "로그인이 필요한 곳", "인스타그램·네이버 등 계정 로그인 뒤에 참여하는 곳", lambda it, now: needs_login(it)),
    ("capture", "캡처·첨부가 필요한 곳", "화면 캡처·첨부·인증샷 제출을 요구하는 곳", lambda it, now: is_capture(it)),
    ("inperson", "대면 방문이 필요한 곳", "좌담회·방문 테스트처럼 현장에 가야 하는 리서치", lambda it, now: is_in_person(it)),
]


def open_items(items: list[dict], now) -> list[dict]:
    """지금 응모 가능한 공고(마감 시각이 지나지 않은 공고)."""
    return [item for item in items if not base.is_expired(item.get("deadline"), now)]


def report_lists(items: list[dict], now) -> list[dict]:
    pool = open_items(items, now)

    def sort_key(item):
        moment = parse_dt(item.get("deadline"))
        return (moment is None, moment.timestamp() if moment else 0, str(item.get("title") or ""))

    out = []
    for key, label, criteria, test in REPORT_CATEGORIES:
        matched = [item for item in pool if test(item, now)]
        matched.sort(key=sort_key)
        out.append({"key": key, "label": label, "criteria": criteria, "items": matched})
    return out


def summary_numbers(items: list[dict], now) -> dict:
    pool = open_items(items, now)
    minutes = [item.get("estimatedMinutes") for item in pool if item.get("estimatedMinutes")]
    median = statistics.median(minutes) if minutes else 0
    median_text = str(int(median)) if float(median).is_integer() else f"{median:.1f}"
    lists = {entry["key"]: len(entry["items"]) for entry in report_lists(items, now)}
    return {
        "open": len(pool),
        "organizers": len({item.get("organizer") for item in pool if item.get("organizer")}),
        "median": median_text,
        "short4": sum(1 for value in minutes if value <= 4),
        **lists,
    }


# ---------------------------------------------------------------------------
# HTML
# ---------------------------------------------------------------------------

def clip(text, limit: int) -> str:
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def deadline_short(item: dict, now) -> str:
    moment = parse_dt(item.get("deadline"))
    if not moment:
        return "상시"
    moment = moment.astimezone(base.KST)
    year = moment.year if moment.year != now.astimezone(base.KST).year else None
    date = f"{moment.month}.{moment.day}" if year is None else f"{year}.{moment.month}.{moment.day}"
    weekday = "월화수목금토일"[moment.weekday()]
    if moment.hour == 23 and moment.minute == 59:
        return f"마감 {date}({weekday})"
    return f"마감 {date}({weekday}) {moment.hour:02d}:{moment.minute:02d}"


def item_html(item: dict, now) -> str:
    title = str(item.get("title") or "")
    organizer = str(item.get("organizer") or "")
    reward_raw = re.sub(r"\s+", " ", str(item.get("reward") or "")).strip()
    meta = [CATEGORY_LABEL.get(item.get("category"), "공고")]
    # 제목에 이미 들어 있는 기관·경품은 한 번만 보여 준다.
    if organizer and organizer not in title:
        meta.append(organizer)
    meta.append(deadline_short(item, now))
    if reward_raw and reward_raw not in title and not (len(reward_raw) >= 8 and reward_raw[:8] in title):
        meta.append(clip(reward_raw, 20))
    meta_line = " · ".join(part for part in meta if part)
    return (
        f'<li class="rl-item"><a href="events/{esc(item.get("id"))}.html">'
        f'<span class="rl-title">{esc(title)}</span>'
        f'<span class="rl-meta">{esc(meta_line)}</span></a></li>'
    )


def line_html(entry: dict, now) -> str:
    matched = entry["items"]
    count = len(matched)
    head, rest = matched[:FIRST_PAGE], matched[FIRST_PAGE:]
    parts = [
        f'<details class="report-line" name="report-line" data-cat="{esc(entry["key"])}">',
        '<summary>'
        f'<span class="rl-label">{esc(entry["label"])}</span>'
        f'<span class="rl-side"><b class="rl-count">{count}</b><span class="rl-unit">건</span>'
        '<svg class="rl-chev" viewBox="0 0 12 12" aria-hidden="true">'
        '<path d="M2.5 4.5 6 8l3.5-3.5" fill="none" stroke="currentColor" stroke-width="1.4" '
        'stroke-linecap="round" stroke-linejoin="round"/></svg></span>'
        "</summary>",
        '<div class="rl-panel">',
        f'<p class="rl-criteria">{esc(entry["criteria"])} · 지금 응모 가능한 공고만 셉니다</p>',
    ]
    if count == 0:
        parts.append('<p class="rl-empty">지금 해당하는 공고가 없습니다.</p>')
    else:
        parts.append('<ul class="rl-list">' + "".join(item_html(item, now) for item in head) + "</ul>")
        if rest:
            parts.append(
                '<details class="rl-more"><summary>'
                f'<span class="rl-more-closed">더 보기 (+{len(rest)}건)</span>'
                '<span class="rl-more-open">접기</span></summary>'
                '<ul class="rl-list">' + "".join(item_html(item, now) for item in rest) + "</ul>"
                "</details>"
            )
    parts.append("</div></details>")
    return "".join(parts)


def render_section(items: list[dict], now) -> str:
    numbers = summary_numbers(items, now)
    lists = report_lists(items, now)
    day = now.astimezone(base.KST)
    date_label = f"{day.year}.{day.month:02d}.{day.day:02d}"
    lines = "\n          ".join(line_html(entry, now) for entry in lists)
    return f"""{START_MARK}
  <section class="wrap report" id="report" aria-labelledby="report-title">
    <div class="sec-head">
      <span class="sec-no">01</span>
      <h2 id="report-title">직접 해 보고 정리한 기록</h2>
      <p class="sec-sub">공고에 적힌 값만 세어 정리한 숫자입니다. 조건 항목을 누르면 해당하는 공고가 바로 펼쳐집니다.</p>
    </div>
    <ul class="report-stats">
      <li><span class="k">누적 직접 응모</span><b>{DIRECT_APPLIED}<small>건</small></b><span class="sub">{esc(DIRECT_APPLIED_ASOF)}</span></li>
      <li class="is-accent"><span class="k">실제로 받은 경품</span><b>{PRIZES_RECEIVED}<small>건</small></b><span class="sub">{esc(PRIZES_RECEIVED_LIST)}</span></li>
      <li><span class="k">지금 응모 가능</span><b>{numbers['open']}<small>건</small></b><span class="sub">주최 기관 {numbers['organizers']}곳</span></li>
      <li><span class="k">한 건에 걸리는 시간</span><b>{esc(numbers['median'])}<small>분</small></b><span class="sub">중앙값 · 4분 이하 {numbers['short4']}건</span></li>
      <li><span class="k">캡처·첨부가 필요한 곳</span><b>{numbers['capture']}<small>건</small></b><span class="sub">대면 방문 {numbers['inperson']}건</span></li>
    </ul>
    <div class="report-body">
      <div>
        <p>
          지금 올라와 있는 공고 {numbers['open']}건 가운데 {numbers['short4']}건은 4분 안에 끝나고, 중간값은 {esc(numbers['median'])}분입니다.
          짧아 보여도 들어가면 로그인이 먼저인 곳이 {numbers['login']}건, 화면 캡처나 첨부를 요구하는 곳이 {numbers['capture']}건,
          좌담회처럼 대면 방문이 필요한 곳이 {numbers['inperson']}건 있습니다. 응모 전에 무엇이 걸리는지 먼저 보라고
          조건 항목을 누르면 해당하는 공고 목록이 바로 펼쳐집니다.
        </p>
        <p>
          당첨 인원은 100명 이상이 {numbers['win100']}건, 20명 이하가 {numbers['win20']}건입니다. 인원이 적은 쪽은 경품이 큰 대신
          확률이 낮습니다. 시간이 없는 주에는 100명 이상부터 보는 편이 낫습니다. 개인정보는 이름·연락처만 받는 곳이
          {numbers['contact']}건으로 가장 많고, 주소까지 받는 곳은 {numbers['address']}건입니다.
        </p>
        <p class="report-note">
          {date_label} 데이터 기준, 공고에 적힌 값만으로 센 결과입니다. 마감 요일·당첨 인원·개인정보·소요 시간
          전체 표는 <a href="guides/event-data-158.html">연말 이벤트 158건 결산</a>에, 각 표시의 기준은
          <a href="#guide">선별 기준</a>에 정리했습니다.
        </p>
      </div>
      <div>
        <div class="report-lines">
          {lines}
        </div>
      </div>
    </div>
  </section>
{END_MARK}"""


def refresh(path: Path = INDEX_PATH, items: list[dict] | None = None, now=None, check_only: bool = False) -> bool:
    """index.html 의 01 리포트 구간을 다시 채운다. 달라졌으면 True."""
    if items is None or now is None:
        data = json.loads((ROOT / "data" / "surveys.json").read_text(encoding="utf-8"))
        items = [dict(item) for item in data.get("items", [])]
        now = dt.datetime.now(base.KST)
    # build_event_pages 와 같은 규칙: 모르는 category 값(예: 'survey')은 설문·투표로 붙인다.
    for item in items:
        if item.get("category") not in CATEGORY_LABEL:
            item["category"] = "vote"
    text = path.read_text(encoding="utf-8")
    if START_MARK not in text or END_MARK not in text:
        print("경고: index.html 에 01 리포트 마커(build:home-report)가 없습니다")
        return False
    head, rest = text.split(START_MARK, 1)
    _, tail = rest.split(END_MARK, 1)
    updated = head + render_section(items, now) + tail
    if updated == text:
        return False
    if not check_only:
        path.write_text(updated, encoding="utf-8")
    return True


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="앤서픽 01 실측 리포트 갱신")
    parser.add_argument("--check", action="store_true", help="달라졌는지만 확인")
    args = parser.parse_args()
    changed = refresh(check_only=args.check)
    if args.check:
        print("01 리포트: 갱신 필요" if changed else "01 리포트: 최신")
        return 1 if changed else 0
    print("01 리포트: 갱신했습니다" if changed else "01 리포트: 이미 최신")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
