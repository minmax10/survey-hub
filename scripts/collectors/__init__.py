"""공고 수집기 모음.

각 사이트의 목록 구조를 아는 모듈 하나가 SOURCE 정보와 collect()를 제공한다.
collect(limit, now, pause) 는 base.Notice 목록을 돌려주고, 접속 거부·구조 변경 같은
상황은 base 의 예외로 알린다. 스크립트(scripts/collect_notices.py)가 이를 모아
정규화·중복 제거·마감 정리를 한다.
"""
from __future__ import annotations

from . import eventhouse, moapick, ppomppu, suto, thinkcontest

MODULES = {
    "moapick": moapick,
    "eventhouse": eventhouse,
    "thinkcontest": thinkcontest,
    "ppomppu": ppomppu,
    "suto": suto,
}

# 실행 순서(가벼운 목록 → 상세를 여러 장 읽는 소스 순)
DEFAULT_ORDER = ["eventhouse", "moapick", "thinkcontest", "ppomppu", "suto"]


def get(name: str):
    return MODULES[name]
