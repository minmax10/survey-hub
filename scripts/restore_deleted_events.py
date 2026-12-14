#!/usr/bin/env python3
"""git 이력에서 지워진 `/events/*.html` 공고를 되살려 `data/event_archive.json` 에 넣는다.

    python3 scripts/restore_deleted_events.py          # 복원(이미 있으면 건너뜀)
    python3 scripts/restore_deleted_events.py --check  # 복원 대상만 확인

왜 필요한가
- 마감된 공고를 `data/surveys.json` 에서 빼면서 `events/<id>.html` 파일까지 지우면
  그 주소가 404 가 되고, 검색·외부 링크로 들어온 사람은 빈 오류 화면을 본다.
- 2026-12-11 이전 회차들은 파일을 직접 지웠기 때문에(커밋 9c44695·e9fc8de·5432a72·
  059b4bc·788f906·add51f4·f099298) 그 공고들은 `event_archive.json` 에 기록이 없다.
- 이 스크립트는 `data/surveys.json` 의 과거 커밋을 거슬러 올라가, 지금 `surveys.json` 에도
  `event_archive.json` 에도 없는 id 를 찾아 가장 최근 내용으로 아카이브에 다시 넣는다.
  이후 `build_event_pages.py` 가 그 id 들을 '마감(종료) 안내' 페이지로 다시 그린다.

되살릴 내용이 없으면 아무것도 바꾸지 않는다(여러 번 실행해도 안전).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "surveys.json"
ARCHIVE_PATH = ROOT / "data" / "event_archive.json"


def git(*args: str) -> str:
    result = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    if result.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} 실패: {result.stderr.strip()}")
    return result.stdout


def historical_items() -> dict[str, dict]:
    """`data/surveys.json` 의 모든 커밋을 최신순으로 훑어 id → 가장 최근 항목."""
    commits = git("log", "--all", "--format=%H", "--", "data/surveys.json").split()
    found: dict[str, dict] = {}
    for commit in commits:  # 최신 커밋이 먼저 오므로 처음 만난 값이 가장 최근 값이다
        try:
            blob = git("show", f"{commit}:data/surveys.json")
            payload = json.loads(blob)
        except (SystemExit, json.JSONDecodeError):
            continue
        for item in payload.get("items", []):
            item_id = (item or {}).get("id")
            if item_id and item_id not in found:
                found[item_id] = item
    return found


def parse_dt(value):
    if not value:
        return None
    try:
        moment = dt.datetime.fromisoformat(value)
    except ValueError:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=dt.timezone(dt.timedelta(hours=9)))
    return moment


def normalize_title(value: str | None) -> str:
    return re.sub(r"[\s\[\]()·,.'\"”’]+", "", value or "")


def main() -> int:
    parser = argparse.ArgumentParser(description="지워진 공고 페이지 되살리기")
    parser.add_argument("--check", action="store_true", help="복원 대상만 보고 쓰지 않음")
    args = parser.parse_args()

    payload = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    live_items = payload.get("items", [])
    live = {item["id"] for item in live_items}
    archive_payload = json.loads(ARCHIVE_PATH.read_text(encoding="utf-8")) if ARCHIVE_PATH.exists() else {"items": []}
    archive = {
        entry["id"]: entry
        for entry in archive_payload.get("items", [])
        if isinstance(entry, dict) and entry.get("id")
    }
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))

    restored = []
    for item_id, item in historical_items().items():
        if item_id in live or item_id in archive:
            continue
        moment = parse_dt(item.get("deadline"))
        if moment and moment > now:
            # 마감일이 아직 남았는데 목록에서 빠진 공고 = 중복·정정으로 정리된 건.
            # 같은 제목의 공고가 살아 있으면 그 주소로 보내고, 아니면 '정리됨'으로 둔다.
            twins = [
                other
                for other in live_items
                if normalize_title(other.get("title")) == normalize_title(item.get("title"))
            ]
            item["closedReason"] = "moved" if twins else "removed"
            if twins:
                item["movedTo"] = twins[0]["id"]
        restored.append(item)
        archive[item_id] = item

    restored.sort(key=lambda item: item.get("deadline") or "0000", reverse=True)
    print(f"되살릴 공고 {len(restored)}건 / 기존 아카이브 {len(archive) - len(restored)}건")
    for item in restored[:60]:
        print(f"  + {item['id']} — {item.get('title', '')[:48]}")
        print(f"      마감 {item.get('deadline') or '미기재'} · {item.get('organizer', '')}")

    if args.check or not restored:
        return 0

    ordered = sorted(archive.values(), key=lambda item: item.get("deadline") or "0000", reverse=True)
    payload = {
        "updated": archive_payload.get("updated"),
        "note": archive_payload.get(
            "note",
            "마감돼 surveys.json 에서 빠진 공고 기록. events/<id>.html 을 지우지 않고 마감 페이지로 다시 그린다.",
        ),
        "items": ordered,
    }
    ARCHIVE_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"data/event_archive.json 갱신 — {len(ordered)}건")
    return 0


if __name__ == "__main__":
    sys.exit(main())
