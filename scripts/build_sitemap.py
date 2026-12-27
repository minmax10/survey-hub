#!/usr/bin/env python3
"""`sitemap.xml` 을 다시 만든다 — 개별 공고 페이지(`/events/*.html`)를 자동 반영한다.

    python3 scripts/build_sitemap.py

- 홈·전체 공고 목록·가이드 글·소개/개인정보 페이지는 고정 목록으로 넣는다.
- 공고는 `data/surveys.json` 을 읽어 마감이 지나지 않은 것만 넣는다(마감 지난 공고의
  페이지는 남겨 두지만 검색엔진에는 알리지 않는다).
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from collectors import base  # noqa: E402

DATA_PATH = ROOT / "data" / "surveys.json"
SITEMAP_PATH = ROOT / "sitemap.xml"
SITE_URL = "https://minmax10.com/"


def url_entry(loc: str, lastmod: str, changefreq: str, priority: str) -> str:
    return (
        "  <url>\n"
        f"    <loc>{loc}</loc>\n"
        f"    <lastmod>{lastmod}</lastmod>\n"
        f"    <changefreq>{changefreq}</changefreq>\n"
        f"    <priority>{priority}</priority>\n"
        "  </url>"
    )


def main() -> int:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    items = data.get("items", [])
    now = dt.datetime.now(base.KST)
    today = now.strftime("%Y-%m-%d")

    open_items = [item for item in items if not base.is_expired(item.get("deadline"), now)]
    open_items.sort(key=lambda item: (item.get("deadline") is None, item.get("deadline") or ""))

    entries = [
        url_entry(SITE_URL, today, "daily", "1.0"),
        url_entry(SITE_URL + "events/", today, "daily", "0.8"),
        url_entry(SITE_URL + "en/", today, "weekly", "0.7"),
        url_entry(SITE_URL + "en/subscription-bleed.html", today, "weekly", "0.7"),
        url_entry(SITE_URL + "en/meeting-cost-calculator.html", today, "weekly", "0.7"),
        url_entry(SITE_URL + "en/korea/", today, "weekly", "0.8"),
        url_entry(SITE_URL + "en/korea-first-30-days-checklist.html", today, "weekly", "0.7"),
        url_entry(SITE_URL + "en/korea-sourcing-precheck-guide.html", today, "weekly", "0.7"),
        url_entry(SITE_URL + "en/korea-troubleshooter.html", today, "weekly", "0.7"),
        url_entry(SITE_URL + "en/korea-phone-bank-verification.html", today, "weekly", "0.7"),
        url_entry(SITE_URL + "en/korea-housing-deposit-checklist.html", today, "weekly", "0.7"),
        url_entry(SITE_URL + "en/korea-delivery-transit-without-arc.html", today, "weekly", "0.7"),
        url_entry(SITE_URL + "en/kbank-2026-financial-emotion-part1.html", today, "monthly", "0.7"),
        url_entry(SITE_URL + "en/kbank-2026-financial-emotion-part2.html", today, "monthly", "0.7"),
        url_entry(SITE_URL + "en/kbank-2026-financial-emotion-part3.html", today, "monthly", "0.7"),
    ]
    for item in open_items:
        entries.append(url_entry(f"{SITE_URL}events/{item['id']}.html", today, "daily", "0.7"))

    guide_pages = sorted(path.name for path in (ROOT / "guides").glob("*.html") if path.name != "index.html")
    entries.append(url_entry(SITE_URL + "guides/", today, "weekly", "0.6"))
    for name in guide_pages:
        entries.append(url_entry(f"{SITE_URL}guides/{name}", today, "monthly", "0.5"))

    entries.append(url_entry(SITE_URL + "about.html", today, "monthly", "0.4"))
    entries.append(url_entry(SITE_URL + "api-access.html", today, "monthly", "0.4"))
    entries.append(url_entry(SITE_URL + "privacy.html", today, "monthly", "0.3"))

    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(entries)
        + "\n</urlset>\n"
    )
    SITEMAP_PATH.write_text(xml, encoding="utf-8")
    print(
        f"sitemap.xml 갱신 — 공고 {len(open_items)}건(마감 지남 {len(items) - len(open_items)}건 제외), "
        f"가이드 {len(guide_pages)}편, 합계 {len(entries)}개 주소"
    )

    # 네이버 서치어드바이저·검색 봇 수집용 RSS 피드도 같은 데이터로 함께 갱신한다.
    try:
        import build_rss

        build_rss.build()
    except Exception as exc:  # RSS 실패가 사이트맵 갱신을 막지 않게
        print(f"경고: rss.xml 갱신 실패 — {exc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
