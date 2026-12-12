#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""`work/indie-case-translator/cases_data.py` 의 검증된 28건을 `cases/cases.json` 으로 굽는다.

    python3 scripts/build_cases_json.py [cases_data.py 경로]

- 원문 확인이 끝난 항목만 그대로 옮긴다(제목·문제·해결·성과·원문 URL·태그).
- 화면 필터가 너무 잘게 쪼개지지 않도록 원본 태그를 8개 주제 묶음으로 매핑한다.
- 개인정보·응모정보·잔액 같은 값은 원본에 없으며 여기에도 넣지 않는다.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]          # work/adsense-site
SRC_DEFAULT = ROOT.parent / "indie-case-translator" / "cases_data.py"
OUT = ROOT / "cases" / "cases.json"

# 주제 묶음: 화면 라벨 + 묶음에 들어가는 원본 태그
GROUPS = [
    ("saas", "마이크로SaaS·1인", ["마이크로SaaS", "1인창업", "MVP", "프로덕트헌트"]),
    ("seo", "SEO·검색 유입", ["SEO/키워드", "SEO", "유기유입", "백링크", "비교콘텐츠", "랜딩페이지"]),
    ("launch", "런치·검증", ["런치", "프리런치", "크라우드펀딩", "웨이트리스트", "고객검증", "검증", "피드백루프"]),
    ("outreach", "커뮤니티·영업", ["레딧", "커뮤니티", "콜드이메일", "링크드인", "세일즈", "리드마그넷", "B2B", "콘텐츠", "바이럴", "입소문", "뉴스레터"]),
    ("price", "가격·결제", ["가격실험", "가격", "유료전환", "첫결제", "전환", "Stripe", "구독", "마진", "퍼널", "결제"]),
    ("ai", "AI·자동화", ["AI", "자동화", "API", "TTS", "오디오", "분석"]),
    ("product", "제품·도구 설계", ["노가입", "무료도구", "무료전략", "크롬확장", "브라우저", "앱스토어", "제품설계", "제품주도", "숏폼", "유통"]),
    ("fail", "실패·교훈", ["실패사례"]),
]


def main() -> int:
    src_path = Path(sys.argv[1]) if len(sys.argv) > 1 else SRC_DEFAULT
    spec = importlib.util.spec_from_file_location("cases_data", src_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    cases = mod.CASES

    tag_to_groups: dict[str, list[str]] = {}
    for key, label, tags in GROUPS:
        for t in tags:
            tag_to_groups.setdefault(t, []).append(key)

    out = []
    counts = {key: 0 for key, _, _ in GROUPS}
    unmapped: dict[str, int] = {}
    for c in cases:
        groups = []
        for t in c["tags"]:
            for g in tag_to_groups.get(t, []):
                if g not in groups:
                    groups.append(g)
            if t not in tag_to_groups:
                unmapped[t] = unmapped.get(t, 0) + 1
        for g in groups:
            counts[g] += 1
        out.append({
            "no": c["no"],
            "id": c["id"],
            "source": c["source"],          # reddit | indie
            "venue": c["sub"],              # r/SaaS, Marc Lou …
            "author": c["author"],
            "title_en": c["title_en"],
            "title_ko": c["title_ko"],
            "problem_ko": c["problem_ko"],
            "solution_ko": c["solution_ko"],
            "proof_ko": c["proof_ko"],
            "proof": c["proof"],
            "url": c["url"],
            "points": c["points"],
            "comments": c["comments"],
            "tags": c["tags"],
            "groups": groups,
        })

    payload = {
        "generated_from": "indie-case-translator/cases_data.py",
        "total": len(out),
        "source_counts": {
            "reddit": sum(1 for c in out if c["source"] == "reddit"),
            "indie": sum(1 for c in out if c["source"] == "indie"),
        },
        "groups": [
            {"key": key, "label": label, "count": counts[key]} for key, label, _ in GROUPS
        ],
        "cases": out,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    print("cases:", len(out), "→", OUT)
    print("groups:", {k: v for k, v in counts.items()})
    print("unmapped tags:", sorted(unmapped.items(), key=lambda kv: -kv[1]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
