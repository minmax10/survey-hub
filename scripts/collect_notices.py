#!/usr/bin/env python3
"""여러 사이트의 최신 공고를 모아 정규화·중복 제거·마감 정리하는 수집 스크립트.

    python3 scripts/collect_notices.py                     # 전체 소스, 소스당 20건
    python3 scripts/collect_notices.py --limit 5           # 빠른 확인
    python3 scripts/collect_notices.py --sources moapick,eventhouse
    python3 scripts/collect_notices.py --include-expired   # 마감 지난 것도 함께

결과는 `data/collected_notices.json` 에 '검토 후보'로 저장한다.
사이트에 싣는 값은 주최 기관의 원문에서 다시 확인한 것만 `data/surveys.json` 에 넣는다
(자동으로 사이트에 올리지 않는다 — README 의 수집·게재 원칙).

종료 코드: 0 정상(차단된 소스가 있어도 결과를 남기면 0), 2 --strict 에서 실패 소스가 있을 때.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from collectors import DEFAULT_ORDER, MODULES  # noqa: E402
from collectors import base  # noqa: E402

DATA_PATH = ROOT / "data" / "surveys.json"
OUT_PATH = ROOT / "data" / "collected_notices.json"

STATUS_LABEL = {
    "ok": "정상",
    "blocked": "차단",
    "error": "오류",
    "policy": "수집 안 함",
}


def load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default
    except json.JSONDecodeError as error:
        raise SystemExit(f"{path} 를 읽지 못했습니다: {error}")


def registered_index(surveys: dict) -> tuple[set[str], set[str]]:
    urls: set[str] = set()
    keys: set[str] = set()
    for item in surveys.get("items", []):
        urls.add(base.canonical_url(item.get("url", "")))
        keys.add(base.match_key(item.get("title", ""), item.get("organizer", "")))
    return urls, keys


def is_registered(notice: base.Notice, urls: set[str], keys: set[str]) -> bool:
    return base.canonical_url(notice.url) in urls or base.match_key(notice.title, notice.organizer) in keys


def run_source(name: str, limit: int, now: dt.datetime, pause: float) -> tuple[list[base.Notice], dict]:
    module = MODULES[name]
    meta = {
        "id": module.SOURCE["id"],
        "name": module.SOURCE["name"],
        "url": module.SOURCE["url"],
        "status": "ok",
        "items": 0,
        "note": module.SOURCE.get("policy", ""),
        "httpStatus": None,
    }
    try:
        notices = module.collect(limit=limit, now=now, pause=pause)
        meta["items"] = len(notices)
        return notices, meta
    except base.SourcePolicyBlocked as error:
        meta["status"] = "policy"
        meta["note"] = str(error)
        return [], meta
    except base.SourceBlocked as error:
        meta["status"] = "blocked"
        meta["httpStatus"] = error.status
        meta["note"] = f"{error} (파서 문제가 아니라 접속 거부입니다)"
        return [], meta
    except base.SourceError as error:
        meta["status"] = "error"
        meta["note"] = str(error)
        return [], meta
    except Exception as error:  # noqa: BLE001 — 한 소스의 버그가 전체를 멈추지 않게
        meta["status"] = "error"
        meta["note"] = f"{type(error).__name__}: {error}"
        return [], meta


def prune_expired(notices: list[base.Notice], now: dt.datetime) -> tuple[list[base.Notice], int]:
    alive: list[base.Notice] = []
    expired = 0
    for notice in notices:
        if base.is_expired(notice.deadline, now):
            expired += 1
            continue
        alive.append(notice)
    return alive, expired


def dedupe(items: list[base.Notice]) -> tuple[list[base.Notice], int]:
    """같은 공고가 두 사이트에 있으면 먼저 읽은 쪽을 남기고 뒤엣것을 버린다."""
    kept: list[base.Notice] = []
    by_url: dict[str, base.Notice] = {}
    by_key: dict[str, base.Notice] = {}
    dropped = 0
    for notice in items:
        url_key = base.canonical_url(notice.url)
        key = base.match_key(notice.title, notice.organizer)
        existing = by_url.get(url_key) or by_key.get(key)
        if existing is not None:
            dropped += 1
            existing.summary = (existing.summary + f" (중복: {notice.source_name})").strip()
            continue
        kept.append(notice)
        if url_key:
            by_url[url_key] = notice
        by_key[key] = notice
    return kept, dropped


def sort_by_deadline(items: list[base.Notice]) -> list[base.Notice]:
    return sorted(
        items,
        key=lambda notice: (notice.deadline is None, notice.deadline or "", notice.title),
    )


def apply_history(items: list[base.Notice], history: dict) -> None:
    """이전 실행에서 본 항목은 firstSeen 을 유지한다."""
    previous = {
        entry.get("id"): entry for entry in history.get("items", []) if isinstance(entry, dict)
    }
    stamp = dt.datetime.now(base.KST).replace(microsecond=0).isoformat()
    for notice in items:
        earlier = previous.get(notice.id)
        notice.first_seen = (earlier or {}).get("firstSeen") or stamp
        notice.last_seen = stamp


def print_report(sources: list[dict], notices: list[dict], counts: dict, out_path: Path) -> None:
    now_text = dt.datetime.now(base.KST).strftime("%Y-%m-%d %H:%M")
    width_name = 14
    print()
    print(f"앤서픽 공고 수집 — {now_text} KST")
    print("─" * 74)
    print(f"{'소스':<{width_name}}{'상태':<10}{'수집':>4}{'신규':>5}  비고")
    for source in sources:
        note = source["note"] or ""
        if len(note) > 46:
            note = note[:45] + "…"
        print(
            f"{source['name']:<{width_name}}{STATUS_LABEL.get(source['status'], source['status']):<10}"
            f"{source['items']:>4}{source['new']:>5}  {note}"
        )
    print("─" * 74)
    print(
        f"후보 {counts['total']}건 · 이미 등록 {counts['registered']}건 · "
        f"중복 {counts['duplicate']}건 · 마감 지남 {counts['expired']}건"
    )
    if notices:
        soonest = notices[0]
        print(f"가장 급한 후보: {soonest['title'][:46]} ({soonest['deadline'] or '마감 미상'})")
    print(f"저장 → {out_path.relative_to(ROOT)}")


def main() -> int:
    parser = argparse.ArgumentParser(description="앤서픽 공고 수집기")
    parser.add_argument("--sources", default=",".join(DEFAULT_ORDER), help="쉼표로 구분한 소스 id")
    parser.add_argument("--limit", type=int, default=20, help="소스당 최대 수집 건수")
    parser.add_argument("--pause", type=float, default=1.0, help="상세 요청 사이 간격(초)")
    parser.add_argument("--out", default=str(OUT_PATH))
    parser.add_argument("--include-expired", action="store_true", help="마감 지난 공고도 후보에 남긴다")
    parser.add_argument("--no-write", action="store_true", help="파일을 쓰지 않고 결과만 확인")
    parser.add_argument("--strict", action="store_true", help="차단·오류 소스가 있으면 종료 코드 2")
    parser.add_argument("--json", action="store_true", help="표 대신 JSON 요약을 출력")
    args = parser.parse_args()

    names = [name.strip() for name in args.sources.split(",") if name.strip()]
    unknown = [name for name in names if name not in MODULES]
    if unknown:
        raise SystemExit(f"모르는 소스: {', '.join(unknown)} (사용 가능: {', '.join(MODULES)})")

    now = dt.datetime.now(base.KST)
    surveys = load_json(DATA_PATH, {"items": []})
    urls, keys = registered_index(surveys)
    out_path = Path(args.out)
    history = load_json(out_path, {"items": []})

    collected: list[base.Notice] = []
    source_reports: list[dict] = []
    for name in names:
        notices, report = run_source(name, args.limit, now, args.pause)
        collected.extend(notices)
        source_reports.append(report)

    alive, expired = prune_expired(collected, now)
    if args.include_expired:
        alive = collected
        expired = 0

    unique, duplicate = dedupe(alive)
    new_items: list[base.Notice] = []
    registered = 0
    for notice in unique:
        if is_registered(notice, urls, keys):
            registered += 1
            continue
        new_items.append(notice)

    apply_history(new_items, history)
    ordered = sort_by_deadline(new_items)

    by_source: dict[str, int] = {}
    for notice in ordered:
        by_source[notice.source] = by_source.get(notice.source, 0) + 1
    for report in source_reports:
        report["new"] = by_source.get(report["id"], 0)

    payload = {
        "updated": now.replace(microsecond=0).isoformat(),
        "note": "검토 후보 목록입니다. 사이트에 싣기 전에 주최 기관 원문에서 값을 확인하세요.",
        "sources": source_reports,
        "counts": {
            "total": len(ordered),
            "registered": registered,
            "duplicate": duplicate,
            "expired": expired,
        },
        "items": [notice.to_dict() for notice in ordered],
    }

    if not args.no_write:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if args.json:
        summary = {
            "sources": [
                {key: report[key] for key in ("id", "name", "status", "items", "new", "note")}
                for report in source_reports
            ],
            "counts": payload["counts"],
            "out": str(out_path),
        }
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print_report(source_reports, payload["items"], payload["counts"], out_path)

    if args.strict and any(report["status"] in ("blocked", "error") for report in source_reports):
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
