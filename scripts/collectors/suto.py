"""슈퍼투데이(suto.co.kr) — 수집하지 않는다.

이 사이트는 푸터에
    "본 사이트의 게시물과 이벤트 정보·응모 링크·목록을 크롤러·수집 프로그램 등
     자동화된 수단으로 수집하거나 다른 서비스에 이용하는 것을 허용하지 않습니다."
라고 명시하고 있고, 해외·VPN 회선 접속 자체를 403 으로 막는다.
사이트 주인이 자동 수집을 금지했으므로 이 수집기는 값을 긁지 않고 그 사실만 알린다.
다른 경로가 필요하면 사이트 운영진의 허락(제휴·API)을 먼저 받아야 한다.
"""
from __future__ import annotations

import datetime as dt

from . import base

SOURCE = {
    "id": "suto",
    "name": "슈퍼투데이",
    "url": "https://www.suto.co.kr/",
    "policy": "사이트가 자동 수집·타 서비스 이용을 명시적으로 금지 — 수집하지 않음",
}

NOTICE = (
    "슈퍼투데이는 푸터에서 게시물·이벤트 정보·응모 링크·목록의 자동 수집과 "
    "다른 서비스 이용을 허용하지 않는다고 밝히고 있습니다. 이 수집기는 그 뜻을 따라 값을 가져오지 않습니다."
)


def collect(limit: int, now: dt.datetime, pause: float = 0.0) -> list[base.Notice]:
    raise base.SourcePolicyBlocked(NOTICE)
