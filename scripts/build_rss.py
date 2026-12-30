#!/usr/bin/env python3
"""`rss.xml` — 매거진 글과 진행 중인 설문·이벤트를 담은 RSS 2.0 피드.

    python3 scripts/build_rss.py

- 앞쪽에 매거진 글(최신순, <category>매거진</category>), 뒤에 진행 중인 공고(마감 임박순).
- 네이버 서치어드바이저의 RSS 제출과 검색 봇 수집에 쓰인다.
- 홈 <head> 의 `<link rel="alternate" type="application/rss+xml">` 로도 알린다.
- `build_sitemap.py` 가 사이트맵을 다시 만들 때 함께 호출한다.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
from email.utils import format_datetime
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from collectors import base  # noqa: E402
import build_event_pages as pages  # noqa: E402

DATA_PATH = ROOT / "data" / "surveys.json"
GUIDES_DIR = ROOT / "guides"
RSS_PATH = ROOT / "rss.xml"
SITE_URL = "https://minmax10.com/"
FEED_TITLE = "앤서픽 — 공공기관 설문조사·기프티콘 이벤트"
FEED_DESC = "공공기관·지자체 설문조사와 기프티콘·경품 이벤트를 마감일 순으로 정리합니다."


def _guide_meta(path: Path) -> tuple[str, str, str]:
    """매거진 글 HTML에서 제목·설명·발행일(YYYY-MM-DD)을 읽는다."""
    html = path.read_text(encoding="utf-8")

    def grab(pattern: str) -> str:
        match = re.search(pattern, html, re.S)
        return match.group(1).strip() if match else ""

    title = grab(r'<meta property="og:title" content="([^"]+)"') or grab(r"<h1>(.*?)</h1>")
    desc = grab(r'<meta name="description" content="([^"]+)"')
    date = grab(r'"datePublished":\s*"(\d{4}-\d{2}-\d{2})"') or grab(
        r'<meta name="article:published_time" content="(\d{4}-\d{2}-\d{2})"'
    )
    return title, desc, date


def guide_items(now: dt.datetime) -> list[str]:
    """매거진 글을 최신 발행일 순으로 RSS item으로 만든다."""
    parsed = []
    for path in GUIDES_DIR.glob("*.html"):
        if path.name == "index.html":
            continue
        title, desc, date = _guide_meta(path)
        if not title:
            continue
        parsed.append((date or "", path.name, title, desc))
    parsed.sort(key=lambda row: (row[0], row[1]), reverse=True)
    rows = []
    for date, name, title, desc in parsed:
        link = f"{SITE_URL}guides/{name}"
        try:
            year, month, day = (int(part) for part in date.split("-"))
            page_dt = dt.datetime(year, month, day, 9, 0, tzinfo=base.KST)
        except Exception:
            page_dt = now
        rows.append(
            "    <item>\n"
            f"      <title>{escape(title)}</title>\n"
            f"      <link>{escape(link)}</link>\n"
            f'      <guid isPermaLink="true">{escape(link)}</guid>\n'
            f"      <description>{escape(desc)}</description>\n"
            "      <category>매거진</category>\n"
            f"      <pubDate>{format_datetime(page_dt)}</pubDate>\n"
            "    </item>"
        )
    return rows


def build() -> int:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    items = data.get("items", [])
    now = dt.datetime.now(base.KST)
    open_items = [item for item in items if not base.is_expired(item.get("deadline"), now)]
    open_items.sort(key=lambda item: (item.get("deadline") is None, item.get("deadline") or ""))

    try:
        updated = dt.datetime.fromisoformat(data.get("updated") or "")
        if updated.tzinfo is None:
            updated = updated.replace(tzinfo=base.KST)
    except ValueError:
        updated = now
    pub_date = format_datetime(updated)
    build_date = format_datetime(now)

    entries = []
    for item in open_items:
        link = f"{SITE_URL}events/{item['id']}.html"
        title = pages.seo_title(item, now)
        desc = pages.seo_description(item, now)
        entries.append(
            "    <item>\n"
            f"      <title>{escape(title)}</title>\n"
            f"      <link>{escape(link)}</link>\n"
            f'      <guid isPermaLink="true">{escape(link)}</guid>\n'
            f"      <description>{escape(desc)}</description>\n"
            f"      <pubDate>{pub_date}</pubDate>\n"
            "    </item>"
        )

    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n'
        "  <channel>\n"
        f"    <title>{escape(FEED_TITLE)}</title>\n"
        f"    <link>{SITE_URL}</link>\n"
        f"    <description>{escape(FEED_DESC)}</description>\n"
        "    <language>ko</language>\n"
        f"    <lastBuildDate>{build_date}</lastBuildDate>\n"
        f'    <atom:link href="{SITE_URL}rss.xml" rel="self" type="application/rss+xml"/>\n'
        "    <image>\n"
        f"      <url>{SITE_URL}og-image.png</url>\n"
        f"      <title>{escape(FEED_TITLE)}</title>\n"
        f"      <link>{SITE_URL}</link>\n"
        "    </image>\n"
        + "\n".join(guide_items(now) + entries)
        + ("\n" if entries else "")
        + "  </channel>\n"
        "</rss>\n"
    )
    RSS_PATH.write_text(xml, encoding="utf-8")
    print(f"rss.xml 갱신 — 매거진 {len(guide_items(now))}편 + 진행 중 공고 {len(open_items)}건")
    return 0


if __name__ == "__main__":
    raise SystemExit(build())
