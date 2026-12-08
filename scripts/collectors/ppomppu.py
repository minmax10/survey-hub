"""뽐뿌 이벤트 게시판(ppomppu.co.kr/zboard/zboard.php?id=event2).

robots.txt 는 `/zboard/` 를 허용하지만, 이 작업 환경(해외 회선)에서는 목록·상세 모두
403 Forbidden 을 돌려준다(nginx). 접속이 되면 zboard 표준 목록 구조에서
제목·날짜를 읽도록 관대하게 파싱해 두었다. 실제 수집 여부는 아래 상태로 알린다.
"""
from __future__ import annotations

import datetime as dt
import re

from . import base
from .htmlmini import parse

SOURCE = {
    "id": "ppomppu",
    "name": "뽐뿌 이벤트",
    "url": "https://www.ppomppu.co.kr/zboard/zboard.php?id=event2",
    "policy": "robots.txt Allow: /zboard/. 다만 현재 접속이 403 으로 막혀 있다.",
}

LIST_URL = "https://www.ppomppu.co.kr/zboard/zboard.php?id=event2"
BASE_URL = "https://www.ppomppu.co.kr"

_DATE = re.compile(r"(?<!\d)(\d{1,2})[./](\d{1,2})(?!\d)")
_TIME = re.compile(r"(?<!\d)(\d{1,2}):(\d{2})(?!\d)")


def _row_of(node):
    current = node
    while current is not None and current.tag not in ("tr", "li"):
        current = current.parent
    return current


def collect(limit: int, now: dt.datetime, pause: float = 1.0) -> list[base.Notice]:
    _, page = base.http_get(LIST_URL, referer="https://www.ppomppu.co.kr/")
    root = parse(page)
    links = [
        link
        for link in root.find_all("a")
        if "view.php" in (link.get("href") or "")
        and "id=event2" in (link.get("href") or "")
        and "no=" in (link.get("href") or "")
    ]
    if not links:
        raise base.SourceError("목록 행을 찾지 못했습니다(마크업 변경 또는 차단 페이지 가능성).")

    notices: list[base.Notice] = []
    seen: set[str] = set()
    for link in links:
        href = link.get("href") or ""
        if href in seen:
            continue
        seen.add(href)
        title = base.clean_text(link.text())
        if len(title) < 6:
            continue
        row = _row_of(link)
        row_text = row.text() if row is not None else ""
        date_match = _DATE.search(row_text)
        deadline_iso = None
        if date_match:
            deadline_iso, _ = base.parse_deadline(date_match.group(0), now)
        notices.append(
            base.Notice(
                id="ppomppu-" + (re.search(r"no=(\d+)", href).group(1) if re.search(r"no=(\d+)", href) else href[-10:]),
                source=SOURCE["id"],
                source_name=SOURCE["name"],
                title=title,
                organizer="",
                category="gift",
                tag=base.guess_tag(title),
                deadline=deadline_iso,
                deadline_note=date_match.group(0) if date_match else "",
                url=base.absolute(BASE_URL, href),
                source_url=LIST_URL,
            )
        )
        if len(notices) >= limit:
            break

    base.polite_sleep(pause)
    return notices
