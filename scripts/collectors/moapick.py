"""모아픽(moapick24.com) 목록 파서.

목록 카드에 기관·당첨 인원·소요 시간·마감·로그인 필요 여부가 함께 적혀 있어
후보 목록을 만들기 좋다. robots.txt 는 전체 허용이며 목록 페이지 1장만 읽는다.
값은 카드에 적힌 것만 담고, 카드에 없는 경품 내용은 비워 둔다.
"""
from __future__ import annotations

import datetime as dt

from . import base
from .htmlmini import parse

SOURCE = {
    "id": "moapick",
    "name": "모아픽",
    "url": "https://moapick24.com/",
    "policy": "robots.txt 전체 허용(대량 수집 봇만 차단). 목록 1장만 읽는다.",
}

LIST_URL = "https://moapick24.com/"

# 카드의 분류 칩 → (카테고리 id, 태그)
CHIP_MAP = {
    "설문": ("vote", "설문"),
    "투표": ("vote", "투표"),
    "퀴즈": ("gift", "퀴즈"),
    "이벤트": ("gift", "이벤트"),
    "댓글": ("gift", "이벤트"),
    "SNS": ("gift", "이벤트"),
    "체험단": ("gift", "체험단"),
    "공모전": ("gift", "공모전"),
    "좌담회": ("research", "좌담회"),
    "인터뷰": ("research", "인터뷰"),
}


def _split_meta(line: str) -> tuple[str, str, str]:
    """'10명 추첨 · 약 5분 · 12.08 18:00 마감' → (당첨, 소요, 마감)"""
    winners = minutes = deadline = ""
    for chunk in [part.strip() for part in line.split("·")]:
        if "분" in chunk and not minutes:
            minutes = chunk
        elif ("마감" in chunk or "까지" in chunk) and not deadline:
            deadline = chunk
        elif ("추첨" in chunk or "명" in chunk or "선착순" in chunk) and not winners:
            winners = chunk
    return winners, minutes, deadline


def collect(limit: int, now: dt.datetime, pause: float = 1.0) -> list[base.Notice]:
    _, page = base.http_get(LIST_URL)
    root = parse(page)
    articles = [
        node
        for node in root.find_all("article")
        if node.has_class("card") and node.get("data-id")
    ]
    if not articles:
        raise base.SourceError("목록 카드를 찾지 못했습니다(마크업 변경 가능성).")

    notices: list[base.Notice] = []
    for article in articles[: max(limit * 3, limit)]:
        source_id = article.get("data-id") or ""
        title_node = article.find("h3", cls="card-title") or article.find(cls="card-title")
        link = article.find("a", cls="card-title-link") or article.find("a", cls="card-hero")
        title = base.clean_text(title_node.text() if title_node else "")
        if not title or not link:
            continue

        org_node = article.find(cls="card-org")
        organizer = base.clean_text(org_node.text() if org_node else "")
        organizer = organizer.replace("주최", "").lstrip("· ").strip()

        chip = article.find(cls="card-chip")
        chip_text = base.clean_text(chip.text() if chip else "")
        if chip_text in CHIP_MAP:
            category, tag = CHIP_MAP[chip_text]
        else:
            tag = base.guess_tag(title, chip_text)
            category = base.category_for_tag(tag)

        login_node = article.find(cls="card-login")
        login_text = base.clean_text(login_node.text() if login_node else "")

        meta_node = article.find(cls="card-metaline")
        meta_line = base.clean_text(meta_node.text() if meta_node else "")
        winners_text, minutes_text, deadline_text = _split_meta(meta_line)

        day_node = article.find(cls="dday")
        deadline_iso = None
        if day_node and day_node.get("title"):
            deadline_iso, _ = base.parse_deadline(day_node.get("title") or "", now)
        if not deadline_iso and deadline_text:
            deadline_iso, _ = base.parse_deadline(deadline_text, now)

        badges = [base.clean_text(node.text()) for node in article.find_all(cls="badge-official")]
        badges += [base.clean_text(node.text()) for node in article.find_all(cls="badge-cert")]
        badges = [badge for badge in badges if "공공기관" in badge]

        count, winners_label = base.parse_winners(winners_text)
        privacy = base.detect_privacy(meta_line, login_text, " ".join(badges))
        if "로그인 불필요" in login_text:
            privacy["login"] = False
            if privacy["level"] == "login":
                privacy["level"] = "unknown"
                privacy["label"] = "공고 참조"
        minutes = base.parse_minutes(minutes_text)

        notice = base.Notice(
            id=f"moapick-{source_id}",
            source=SOURCE["id"],
            source_name=SOURCE["name"],
            title=title,
            organizer=organizer,
            category=category,
            tag=tag,
            reward="",
            winners=winners_label,
            deadline=deadline_iso,
            deadline_note=" · ".join(value for value in (deadline_text, " ".join(badges)) if value),
            estimated_minutes=minutes,
            win_chance=base.win_chance(count, winners_label),
            privacy=privacy,
            difficulty=base.guess_difficulty(tag, minutes, privacy, meta_line, login_text),
            url=base.absolute(LIST_URL, link.get("href") or ""),
            source_url=LIST_URL,
            summary=login_text,
        )
        notices.append(notice)

    base.polite_sleep(pause)
    return notices[:limit]
