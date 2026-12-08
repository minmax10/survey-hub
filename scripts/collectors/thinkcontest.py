"""씽굿(thinkcontest.com) 공모전 파서.

목록은 자바스크립트로 그려지므로, robots.txt 가 허용한 공개 sitemap 에서
공모전 상세 주소를 받아 최근 갱신분부터 상세 페이지를 읽는다.
상세 페이지의 접수기간·주최·참가자격·접수방법 표를 값으로 옮긴다.
"""
from __future__ import annotations

import datetime as dt
import re

from . import base
from .htmlmini import parse

SOURCE = {
    "id": "thinkcontest",
    "name": "씽굿",
    "url": "https://www.thinkcontest.com/thinkgood/user/contest/index.do",
    "policy": "robots.txt Allow: /. sitemap 의 공개 상세 주소만 읽고 1초 간격을 둔다.",
}

SITEMAP_URL = "https://www.thinkcontest.com/sitemap.xml"
BASE_URL = "https://www.thinkcontest.com"


def _sitemap_candidates(limit_pages: int) -> list[str]:
    _, xml = base.http_get(SITEMAP_URL, timeout=30)
    entries = re.findall(
        r"<loc>\s*(https?://[^<]*contest/view\.do\?contest_pk=\d+)\s*</loc>\s*"
        r"(?:<lastmod>\s*([^<]*?)\s*</lastmod>)?",
        xml,
    )
    if not entries:
        raise base.SourceError("sitemap 에서 공모전 주소를 찾지 못했습니다.")

    def sort_key(entry: tuple[str, str]) -> str:
        return entry[1] or "0000-00-00"

    ordered = sorted(entries, key=sort_key, reverse=True)
    seen: list[str] = []
    for url, _ in ordered:
        if url not in seen:
            seen.append(url)
    return seen[:limit_pages]


def _info_map(root) -> tuple[str, dict[str, str]]:
    title_node = root.find(cls="contest-view__title")
    title = base.clean_text(title_node.text()) if title_node else ""

    values: dict[str, str] = {}
    for info in root.find_all(cls="info"):
        for block in info.children_nodes("div"):
            label_node = block.find(cls="tit")
            value_node = block.find(cls="txt")
            if not label_node:
                continue
            label = base.clean_text(label_node.text())
            value = base.clean_text(value_node.text()) if value_node else ""
            if label and value and label not in values:
                values[label] = value
    return title, values


def _pick(values: dict[str, str], *keys: str) -> str:
    for key in keys:
        for label, value in values.items():
            if key in label:
                return value
    return ""


def collect(limit: int, now: dt.datetime, pause: float = 1.0) -> list[base.Notice]:
    notices: list[base.Notice] = []
    candidates = _sitemap_candidates(max(limit * 5, 15))
    for url in candidates:
        if len(notices) >= limit:
            break
        base.polite_sleep(pause)
        try:
            _, page = base.http_get(url, timeout=25)
        except (base.SourceBlocked, base.SourceError):
            continue
        root = parse(page)
        title, values = _info_map(root)
        if not title:
            continue

        period = _pick(values, "접수기간", "기간")
        deadline_iso, _ = base.parse_deadline(period, now)
        if not deadline_iso or base.is_expired(deadline_iso, now):
            continue

        organizer = _pick(values, "주최")
        prize = _pick(values, "시상", "경품", "상금")
        target = _pick(values, "참가자격", "응모자격")
        method = _pick(values, "접수방법", "응모방법")
        field_name = _pick(values, "응모분야", "분야")

        count, winners_label = base.parse_winners(prize)
        privacy = base.detect_privacy(method, target)
        minutes = base.parse_minutes(period)
        note_parts = [part for part in (period, field_name, ("시상 " + prize) if prize else "") if part]

        pk = re.search(r"contest_pk=(\d+)", url)
        identifier = pk.group(1) if pk else re.sub(r"\W+", "", url)[-12:]

        notices.append(
            base.Notice(
                id=f"thinkcontest-{identifier}",
                source=SOURCE["id"],
                source_name=SOURCE["name"],
                title=title,
                organizer=organizer,
                category="gift",
                tag="공모전",
                reward=prize,
                winners=winners_label,
                deadline=deadline_iso,
                deadline_note=" · ".join(note_parts),
                estimated_minutes=minutes,
                win_chance=base.win_chance(count, winners_label),
                privacy=privacy,
                difficulty=base.guess_difficulty("공모전", minutes, privacy, method, target, prize),
                url=url,
                source_url=url,
                summary=" ".join(part for part in (field_name, target) if part),
            )
        )
    return notices
