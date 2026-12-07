#!/usr/bin/env python3
"""data/surveys.json 을 읽어 index.html 의 ItemList 구조화 데이터를 다시 만든다.

사용법:
    python3 scripts/build_jsonld.py

index.html 안의
    <!-- build:itemlist:start --> ... <!-- build:itemlist:end -->
구역만 교체하므로 나머지 마크업은 손대지 않는다.
목록을 갱신한 뒤에는 이 스크립트를 한 번 실행해 검색엔진용 구조화 데이터를 맞춘다.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "surveys.json"
INDEX_PATH = ROOT / "index.html"
SITE_URL = "https://minmax10.github.io/survey-hub/"
START = "<!-- build:itemlist:start -->"
END = "<!-- build:itemlist:end -->"


def build_item_list(data: dict) -> dict:
    items = data.get("items", [])
    elements = []
    for position, item in enumerate(items, start=1):
        elements.append(
            {
                "@type": "ListItem",
                "position": position,
                "name": item["title"],
                "url": item["url"],
                "description": item.get("summary", ""),
            }
        )
    return {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "@id": SITE_URL + "#itemlist",
        "name": "오늘의 설문조사·경품 이벤트 목록",
        "description": "마감 임박 순으로 정리한 공공기관 설문조사·경품 이벤트 목록",
        "numberOfItems": len(elements),
        "itemListOrder": "https://schema.org/ItemListOrderAscending",
        "itemListElement": elements,
    }


def main() -> None:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    item_list = build_item_list(data)

    index_html = INDEX_PATH.read_text(encoding="utf-8")
    pattern = re.compile(
        re.escape(START) + r".*?" + re.escape(END),
        re.DOTALL,
    )
    if not pattern.search(index_html):
        raise SystemExit("index.html 에서 build:itemlist 마커를 찾지 못했습니다.")

    block = (
        START
        + "\n<script type=\"application/ld+json\" id=\"ld-itemlist\">\n"
        + json.dumps(item_list, ensure_ascii=False, separators=(",", ":"))
        + "\n</script>\n"
        + END
    )
    INDEX_PATH.write_text(pattern.sub(lambda _: block, index_html), encoding="utf-8")
    print(f"updated ItemList: {item_list['numberOfItems']} items -> {INDEX_PATH}")


if __name__ == "__main__":
    main()
