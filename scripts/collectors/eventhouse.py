"""이벤트하우스(eventhouse.kr) 목록 파서.

`/site/website.php` 의 표 한 장에 응모형태·주최·경품내역·응모기간·응모방법이
접힌 상세 블록까지 함께 들어 있어, 목록 페이지만 읽어도 후보를 만들 수 있다.
"""
from __future__ import annotations

import datetime as dt

from . import base
from .htmlmini import parse

SOURCE = {
    "id": "eventhouse",
    "name": "이벤트하우스",
    "url": "https://www.eventhouse.kr/site/website.php",
    "policy": "robots.txt 없음. 목록 1장만 읽고 1초 간격을 둔다.",
}

LIST_URL = "https://www.eventhouse.kr/site/website.php"
BASE_URL = "https://www.eventhouse.kr/site/"

TAG_BY_CATE = [
    ("설문", "설문"),
    ("투표", "투표"),
    ("퀴즈", "퀴즈"),
    ("공모", "공모전"),
    ("체험", "체험단"),
    ("SNS", "이벤트"),
    ("단순", "이벤트"),
    ("경품", "이벤트"),
]


def _text_without(node, skip_tags: set[str]) -> str:
    parts: list[str] = []

    def walk(current):
        for child in current.children:
            if isinstance(child, str):
                if child.strip():
                    parts.append(child.strip())
            elif child.tag not in skip_tags:
                walk(child)

    walk(node)
    return base.clean_text(" ".join(parts))


def _detail_map(detail) -> dict[str, str]:
    """상세 블록의 ㆍ라벨 → 값 표를 만든다."""
    values: dict[str, str] = {}
    if detail is None:
        return values
    for row in detail.find_all(cls="detail_td"):
        label_node = row.find(cls="td_left") or row.find(cls="td_left_name")
        value_node = row.find(cls="td_r") or row.find(cls="td_rd") or row.find(cls="td_g")
        if not label_node:
            continue
        label = base.clean_text(label_node.text()).lstrip("ㆍ·- ").strip()
        value = base.clean_text(value_node.text() if value_node else "")
        if label and value:
            values[label] = value
    return values


def _pick(values: dict[str, str], *keys: str) -> str:
    for key in keys:
        for label, value in values.items():
            if key in label:
                return value
    return ""


def collect(limit: int, now: dt.datetime, pause: float = 1.0) -> list[base.Notice]:
    _, page = base.http_get(LIST_URL, encoding="utf-8")
    root = parse(page)
    rows = [node for node in root.find_all("div") if node.has_class("list_row")]
    if not rows:
        raise base.SourceError("목록 행을 찾지 못했습니다(마크업 변경 가능성).")

    notices: list[base.Notice] = []
    for row in rows[: max(limit * 3, limit)]:
        token = row.get("data-eh-fgo-token") or ""
        number = row.get("data-eh-fgo-no") or ""
        if not token or not number:
            continue

        detail_id = ""
        onclick = row.get("onclick") or ""
        found = onclick.split("'")
        if len(found) > 1:
            detail_id = found[1]
        detail = root.find(attrs={"id": detail_id}) if detail_id else None
        values = _detail_map(detail)

        subject = row.find(cls="list_subject")
        title = _text_without(subject, {"sup"}) if subject else ""
        organizer_bracket, title = base.strip_brackets_prefix(title)
        if not title:
            continue

        cate_node = row.find(cls="list_cates")
        cate = base.clean_text(cate_node.text()) if cate_node else ""
        tag = next((tag for word, tag in TAG_BY_CATE if word in cate), base.guess_tag(title))

        organizer = _pick(values, "주최") or organizer_bracket
        period = _pick(values, "응모기간", "접수기간", "기간")
        gift = _pick(values, "경품")
        method = _pick(values, "응모방법")
        announce = _pick(values, "발표")

        deadline_iso, _ = base.parse_deadline(period, now)
        if not deadline_iso:
            day_node = row.find(cls="list_day")
            day_text = base.clean_text(day_node.text()) if day_node else ""
            deadline_iso, _ = base.parse_deadline(day_text, now)

        gift_node = row.find(cls="list_gift")
        gift_type = base.clean_text(gift_node.text()) if gift_node else ""
        gift_text = gift or gift_type
        count, winners_label = base.parse_winners(gift_text)
        minutes = base.parse_minutes(" ".join([method, title]))
        privacy = base.detect_privacy(method, gift_text)
        note_parts = [part for part in (period, cate, announce and f"발표 {announce}") if part]

        notices.append(
            base.Notice(
                id=f"eventhouse-{number}",
                source=SOURCE["id"],
                source_name=SOURCE["name"],
                title=title,
                organizer=organizer,
                category=base.category_for_tag(tag),
                tag=tag,
                reward=gift_type,
                winners=winners_label,
                deadline=deadline_iso,
                deadline_note=" · ".join(note_parts),
                estimated_minutes=minutes,
                win_chance=base.win_chance(count, winners_label),
                privacy=privacy,
                difficulty=base.guess_difficulty(tag, minutes, privacy, method, gift_text),
                url=base.absolute(LIST_URL, f"./fgo.php?fnum={token}&go=2"),
                source_url=base.absolute(LIST_URL, f"./fgo.php?fnum={token}&go=1"),
                summary=method,
            )
        )

    base.polite_sleep(pause)
    return notices[:limit]
