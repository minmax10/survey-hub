#!/usr/bin/env python3
"""`data/surveys.json` 의 모든 공고에 미리보기 4종 정보를 채운다.

    당첨확률(winChance) · 소요시간(estimatedMinutes) · 개인정보 요구 범위(privacy) · 참여 난이도(difficulty)

    python3 scripts/enrich_metadata.py            # 채우고 저장
    python3 scripts/enrich_metadata.py --check    # 비어 있는 항목만 확인
    python3 scripts/enrich_metadata.py --report   # 분포와 표를 출력

값을 만드는 방법
- 당첨확률: 공고에 적힌 당첨 인원(수)을 100명 이상 / 20~99명 / 20명 미만으로 나눈 참고 지표.
  확률 자체가 아니라 규모 표시다(사이트 원칙: 공지에 적힌 값만, 추정은 추정으로).
- 소요시간: 이미 적어 둔 estimatedMinutes 를 그대로 두고, 비어 있으면 공고문의 '약 N분' 표기만 옮긴다.
- 개인정보: 참여 조건·요약·팁에 적힌 입력 항목(성명·연락처·이메일·주소 등)만 모은다.
  적힌 내용이 없으면 '공고 참조'로 두고, OVERRIDES 에서 원문을 확인한 값만 덮어쓴다.
- 난이도: 단계 수·로그인·자격 확인·첨부 여부로 나눈 참고 표시.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from collectors import base  # noqa: E402

DATA_PATH = ROOT / "data" / "surveys.json"

# 원문(공고문·응답 폼)을 직접 확인해 규칙 결과를 덮어쓰는 값. 키는 공고 id.
# 2026-12-08: 구글폼 응답 페이지의 개인정보 동의 문구에서 '수집 항목'을 직접 확인한 값.
OVERRIDES: dict[str, dict] = {
    # "수집 정보: 성함 / 핸드폰 번호"
    "kofice-kwave-dashboard-survey-2026": {
        "privacy": {"label": "성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]},
    },
    # "③ 수집 항목: 성함, 휴대전화 번호"
    "kmrb": {
        "privacy": {"label": "성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]},
    },
    # "▪ 수집 항목 : 휴대전화 번호"
    "ssal-test": {
        "privacy": {"label": "연락처", "level": "contact", "login": False, "fields": ["연락처"]},
    },
    # "수집 항목 이름·연락처(휴대전화번호)"
    "kofice": {
        "privacy": {"label": "성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]},
    },
    # "수집하는 개인정보 : 휴대폰번호"
    "kape-pr-satisfaction-2026": {
        "privacy": {"label": "연락처", "level": "contact", "login": False, "fields": ["연락처"]},
    },
    # 폼 문항 "가. 성명 / 나. 휴대전화번호" 와 "Q11. 성별"
    "mogef-homepage-2026": {
        "privacy": {
            "label": "성명·연락처·성별",
            "level": "wide",
            "login": False,
            "fields": ["성명", "연락처", "성별"],
        },
    },
    # 폼 문항 "성명 / 연락처 / 인스타그램 아이디"
    "suwon-media": {
        "privacy": {
            "label": "성명·연락처·SNS 아이디",
            "level": "wide",
            "login": False,
            "fields": ["성명", "연락처", "SNS 아이디"],
        },
    },
    # 2026-12-08: 각 기관 응모 페이지의 '개인정보 수집·이용' 고지문 확인
    # "[필수] 항목 휴대전화번호"
    "nifs-survey-2026": {
        "privacy": {"label": "연락처", "level": "contact", "login": False, "fields": ["연락처"]},
    },
    # 응모 스크립트의 개인정보 동의 항목: 휴대폰 번호
    "kwater-drought": {
        "privacy": {"label": "연락처", "level": "contact", "login": False, "fields": ["연락처"]},
    },
    # "수집하려는 개인정보의 항목 : 이름, 휴대폰 번호"
    "ftc-consumer24": {
        "privacy": {"label": "성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]},
    },
    # "개인정보 수집 및 이용 항목 : 이름, 연락처"
    "seoul-news10": {
        "privacy": {"label": "성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]},
    },
    # "수집하려는 개인정보의 항목 1) 이벤트 참여 : 이름, 휴대전화번호"
    "kostat-ox": {
        "privacy": {"label": "성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]},
    },
    # 원문: 네이버 블로그 이웃 추가 + 댓글 + 네이버폼(네이버 로그인 필요, 배송용 신청 정보·이메일 안내)
    "onew-toner-1plus1-christmas-2026": {
        "privacy": {"label": "성명·연락처·주소", "level": "wide", "login": True, "fields": ["성명", "연락처", "주소"]},
        "difficulty": {"level": "easy", "label": "쉬움", "note": "짧은 댓글·폼 작성"},
    },
    # 원문: 광명시 공식 블로그의 네이버폼(form.naver.com) 링크 — 네이버 로그인 필요
    "gwangmyeong-citizen-dialogue-survey-2027": {
        "privacy": {"label": "연락처", "level": "contact", "login": True, "fields": ["연락처"]},
    },
}


def item_texts(item: dict) -> list[str]:
    texts = [item.get("title", ""), item.get("summary", ""), item.get("tip", "")]
    texts.extend(item.get("eligibility") or [])
    texts.append(item.get("winners", ""))
    return [text for text in texts if text]


def describe(item: dict) -> dict:
    texts = item_texts(item)
    count, winners_label = base.parse_winners(item.get("winners", ""))
    privacy = base.detect_privacy(*texts)
    minutes = item.get("estimatedMinutes")
    difficulty = base.guess_difficulty(item.get("tag", ""), minutes, privacy, *texts)
    return {
        "winChance": base.win_chance(count, winners_label or item.get("winners", "")),
        "privacy": privacy,
        "difficulty": difficulty,
    }


def build_item(item: dict) -> dict:
    computed = describe(item)
    computed.update(OVERRIDES.get(item["id"], {}))
    ordered = {}
    for key in (
        "id", "title", "organizer", "category", "tag", "reward", "winners",
        "deadline", "deadlineNote", "estimatedMinutes", "winChance", "privacy",
        "difficulty", "eligibility", "summary", "tip", "url", "thumb",
    ):
        if key in item:
            ordered[key] = item[key]
    ordered["winChance"] = computed["winChance"]
    ordered["privacy"] = computed["privacy"]
    ordered["difficulty"] = computed["difficulty"]
    # 알려진 키 뒤에 남은 키가 있으면 그대로 뒤에 붙인다.
    for key, value in item.items():
        if key not in ordered:
            ordered[key] = value
    return ordered


def missing_fields(item: dict) -> list[str]:
    missing = []
    if not item.get("winChance"):
        missing.append("winChance")
    if not item.get("estimatedMinutes"):
        missing.append("minutes")
    if not item.get("privacy") or item["privacy"].get("label") in (None, "", "공고 참조"):
        missing.append("privacy")
    if not item.get("difficulty"):
        missing.append("difficulty")
    return missing


def main() -> int:
    parser = argparse.ArgumentParser(description="앤서픽 미리보기 메타 채우기")
    parser.add_argument("--check", action="store_true", help="비어 있는 항목을 확인만 한다")
    parser.add_argument("--report", action="store_true", help="분포와 전체 표를 출력한다")
    args = parser.parse_args()

    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    items = [build_item(item) for item in data.get("items", [])]

    if args.check:
        gaps = [(item["id"], missing_fields(item)) for item in items]
        gaps = [(identifier, fields) for identifier, fields in gaps if fields]
        if not gaps:
            print(f"모든 공고 {len(items)}건에 4종 정보가 채워져 있습니다.")
            return 0
        print(f"비어 있는 항목 {len(gaps)}건 / 전체 {len(items)}건")
        for identifier, fields in gaps:
            print(f"  - {identifier}: {', '.join(fields)}")
        return 1

    updated = json.loads(json.dumps(data))
    updated["items"] = items
    DATA_PATH.write_text(json.dumps(updated, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    chance = Counter(item["winChance"]["level"] for item in items)
    privacy = Counter(item["privacy"]["label"] for item in items)
    difficulty = Counter(item["difficulty"]["label"] for item in items)
    print(f"공고 {len(items)}건에 미리보기 정보를 채웠습니다 → {DATA_PATH.relative_to(ROOT)}")
    print("  당첨확률:", dict(chance))
    print("  개인정보:", dict(privacy))
    print("  난이도  :", dict(difficulty))
    unknown = [item["id"] for item in items if item["privacy"]["label"] == "공고 참조"]
    print(f"  개인정보 '공고 참조' {len(unknown)}건")

    if args.report:
        print()
        header = f"{'id':<38}{'당첨':<5}{'분':>4}  {'개인정보':<18}{'난이도':<6} 근거"
        print(header)
        print("─" * 110)
        for item in items:
            chance_label = item["winChance"]["label"]
            minutes = item.get("estimatedMinutes")
            print(
                f"{item['id']:<38}{chance_label:<5}{(minutes if minutes else '-'):>4}  "
                f"{item['privacy']['label']:<18}{item['difficulty']['label']:<6}"
                f"{item['winChance'].get('note', '')[:34]}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
