#!/usr/bin/env python3
"""`sitemap.xml` 을 다시 만든다 — 독창적 장문 콘텐츠와 핵심 허브만 싣는다.

    python3 scripts/build_sitemap.py

- 2026-12-29 애드센스 '가치가 별로 없는 콘텐츠' 재심사 대응으로 구성을 바꿨다.
  개별 공고 페이지(`/events/<id>.html`)는 진행 중이어도 검색 색인에서 빼고(`noindex,follow`)
  사이트맵에도 넣지 않는다. 2026-12-25 기준 검색 색인 880개 중 832개가 같은 템플릿으로 찍어 낸
  공고 페이지였고 그중 501개는 이미 마감된 페이지여서, 검색엔진에 '자동 생성·중복성 얇은
  콘텐츠 사이트'로 읽힐 수 있었다.
- 사이트맵에는 홈·공고 전체 목록 허브(`/events/`)·매거진 35편·영문 Korea Field Guide·인디 랩·
  해외 사례·소개/개인정보/약관/문의 같은 핵심 페이지만 넣는다.
- 공고 목록은 `/events/` 허브 한 곳에서 계속 색인되고, 개별 공고 페이지는 그 목록과 내부 링크를
  따라 누구나 열 수 있다(사용자에게는 그대로 남아 있고 파일도 지우지 않는다).
- 마감된 공고 페이지는 `data/event_archive.json` 으로 빌드해 HTTP 200 마감 안내로 유지한다(404 방지).
"""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from collectors import base  # noqa: E402

SITEMAP_PATH = ROOT / "sitemap.xml"
SITE_URL = "https://minmax10.com/"

# 핵심 페이지만 고정으로 넣는다. (경로, changefreq, priority)
EN_PAGES = [
    ("en/", "weekly", "0.8"),
    ("en/korea/", "weekly", "0.8"),
    ("en/korea-first-30-days-checklist.html", "weekly", "0.7"),
    ("en/korea-sourcing-precheck-guide.html", "weekly", "0.7"),
    ("en/korea-troubleshooter.html", "weekly", "0.7"),
    ("en/korea-phone-bank-verification.html", "weekly", "0.7"),
    ("en/korea-housing-deposit-checklist.html", "weekly", "0.7"),
    ("en/korea-delivery-transit-without-arc.html", "weekly", "0.7"),
    ("en/burn-receipt.html", "monthly", "0.6"),
    ("en/subscription-bleed.html", "monthly", "0.6"),
    ("en/meeting-cost-calculator.html", "monthly", "0.6"),
    ("en/kbank-2026-financial-emotion-part1.html", "monthly", "0.7"),
    ("en/kbank-2026-financial-emotion-part2.html", "monthly", "0.7"),
    ("en/kbank-2026-financial-emotion-part3.html", "monthly", "0.7"),
]

HUB_PAGES = [
    ("", "daily", "1.0"),
    ("events/", "daily", "0.8"),
    ("guides/", "weekly", "0.8"),
    ("indie/", "monthly", "0.7"),
    ("indie/burn-receipt.html", "monthly", "0.6"),
    ("cases/", "monthly", "0.6"),
]

INFO_PAGES = [
    ("about.html", "monthly", "0.5"),
    ("contact.html", "monthly", "0.4"),
    ("privacy.html", "monthly", "0.3"),
    ("terms.html", "monthly", "0.3"),
    ("api-access.html", "monthly", "0.4"),
]


def url_entry(loc: str, lastmod: str, changefreq: str, priority: str) -> str:
    return (
        "  <url>\n"
        f"    <loc>{loc}</loc>\n"
        f"    <lastmod>{lastmod}</lastmod>\n"
        f"    <changefreq>{changefreq}</changefreq>\n"
        f"    <priority>{priority}</priority>\n"
        "  </url>"
    )


def file_lastmod(path: Path, fallback: str) -> str:
    """파일이 있으면 그 파일이 마지막으로 바뀐 날짜(한국 시간)를 쓴다."""
    if not path.exists():
        return fallback
    moment = dt.datetime.fromtimestamp(path.stat().st_mtime, base.KST)
    return moment.strftime("%Y-%m-%d")


def main() -> int:
    now = dt.datetime.now(base.KST)
    today = now.strftime("%Y-%m-%d")

    entries: list[str] = []
    for rel, changefreq, priority in HUB_PAGES:
        path = ROOT / rel
        target = path / "index.html" if rel.endswith("/") or rel == "" else path
        entries.append(url_entry(SITE_URL + rel, file_lastmod(target, today), changefreq, priority))

    guide_pages = sorted(path for path in (ROOT / "guides").glob("*.html") if path.name != "index.html")
    for path in guide_pages:
        entries.append(
            url_entry(f"{SITE_URL}guides/{path.name}", file_lastmod(path, today), "monthly", "0.6")
        )

    for rel, changefreq, priority in EN_PAGES:
        entries.append(url_entry(SITE_URL + rel, file_lastmod(ROOT / rel, today), changefreq, priority))

    for rel, changefreq, priority in INFO_PAGES:
        entries.append(url_entry(SITE_URL + rel, file_lastmod(ROOT / rel, today), changefreq, priority))

    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(entries)
        + "\n</urlset>\n"
    )
    SITEMAP_PATH.write_text(xml, encoding="utf-8")
    print(
        f"sitemap.xml 갱신 — 핵심 허브 {len(HUB_PAGES)}개, 매거진 {len(guide_pages)}편, "
        f"영문 {len(EN_PAGES)}개, 안내 {len(INFO_PAGES)}개, 합계 {len(entries)}개 주소 "
        "(개별 공고 페이지는 noindex,follow 로 빼고 넣지 않음)"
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
