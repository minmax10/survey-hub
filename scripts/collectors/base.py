"""공고 수집 공통 모듈 — 값 정규화, 마감 계산, 당첨 인원 해석, 접속 도구.

원칙(README 의 수집·게재 원칙과 같음)
- 담는 값은 원문에 적힌 것만 담는다. 비어 있으면 비워 두고, 추정으로 채우지 않는다.
- 수집 결과는 '검토 후보'다. 사이트에 싣기 전에 주최 기관의 원문에서 다시 확인한다.
- 사이트가 자동 수집을 금지한 곳은 긁지 않는다(collectors/suto.py 참고).
"""
from __future__ import annotations

import dataclasses
import datetime as dt
import re
import time
import urllib.error
import urllib.parse
import urllib.request

KST = dt.timezone(dt.timedelta(hours=9))
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/122.0 Safari/537.36"
)
DEFAULT_TIMEOUT = 20


class SourceBlocked(Exception):
    """사이트가 접속을 거부했다(403/429/503 등). 파서 문제가 아니다."""

    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


class SourceError(Exception):
    """응답은 왔지만 예상과 다른 경우(오류 페이지, 빈 목록 등)."""


class SourcePolicyBlocked(Exception):
    """사이트가 자동 수집을 명시적으로 금지해 수집하지 않는다."""


# ---------------------------------------------------------------------------
# 접속
# ---------------------------------------------------------------------------

def http_get(
    url: str,
    *,
    timeout: int = DEFAULT_TIMEOUT,
    encoding: str | None = None,
    referer: str | None = None,
) -> tuple[int, str]:
    """URL 하나를 가져와 (상태코드, 본문문자열)을 돌려준다. 실패는 예외로 알린다."""
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "ko-KR,ko;q=0.9,en;q=0.6",
    }
    if referer:
        headers["Referer"] = referer
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read()
            status = getattr(response, "status", 200)
            content_type = response.headers.get("Content-Type", "")
    except urllib.error.HTTPError as error:
        code = error.code
        if code in (401, 403, 429, 503):
            raise SourceBlocked(f"HTTP {code} — 사이트가 접속을 거부했습니다.", code) from None
        raise SourceError(f"HTTP {code} — {url}") from None
    except urllib.error.URLError as error:
        raise SourceBlocked(f"연결 실패 — {error.reason}", None) from None
    except TimeoutError:
        raise SourceBlocked("응답 시간 초과", None) from None

    charset = None
    match = re.search(r"charset=([\w\-]+)", content_type, re.I)
    if match:
        charset = match.group(1).lower()
    # 선언된 charset 이 틀린 사이트가 있어(euc_kr 선언 + UTF-8 본문) 순서대로 시도한다.
    for candidate in [encoding, charset, "utf-8", "cp949"]:
        if not candidate:
            continue
        try:
            return status, body.decode(candidate)
        except (UnicodeDecodeError, LookupError):
            continue
    return status, body.decode("utf-8", "replace")


def polite_sleep(seconds: float) -> None:
    if seconds > 0:
        time.sleep(seconds)


# ---------------------------------------------------------------------------
# 공고 한 건
# ---------------------------------------------------------------------------

@dataclasses.dataclass
class Notice:
    id: str
    source: str
    source_name: str
    title: str
    organizer: str = ""
    category: str = "vote"
    tag: str = ""
    reward: str = ""
    winners: str = ""
    deadline: str | None = None          # ISO 8601 (+09:00)
    deadline_note: str = ""
    estimated_minutes: int | None = None
    win_chance: dict | None = None
    privacy: dict | None = None
    difficulty: dict | None = None
    url: str = ""                        # 참여 링크
    source_url: str = ""                 # 수집처의 원문 카드
    summary: str = ""
    first_seen: str | None = None
    last_seen: str | None = None

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "source": self.source,
            "sourceName": self.source_name,
            "title": self.title,
            "organizer": self.organizer,
            "category": self.category,
            "tag": self.tag,
            "reward": self.reward,
            "winners": self.winners,
            "deadline": self.deadline,
            "deadlineNote": self.deadline_note,
            "estimatedMinutes": self.estimated_minutes,
            "winChance": self.win_chance,
            "privacy": self.privacy,
            "difficulty": self.difficulty,
            "url": self.url,
            "sourceUrl": self.source_url,
            "summary": self.summary,
            "firstSeen": self.first_seen,
            "lastSeen": self.last_seen,
        }


# ---------------------------------------------------------------------------
# 문자열 정리
# ---------------------------------------------------------------------------

_WS = re.compile(r"\s+")


def clean_text(value: str | None) -> str:
    return _WS.sub(" ", (value or "")).strip()


def strip_brackets_prefix(title: str) -> tuple[str, str]:
    """"[기관] 제목" 꼴이면 (기관, 제목)으로 나눈다."""
    title = clean_text(title)
    match = re.match(r"^\[([^\]]{1,40})\]\s*(.+)$", title)
    if match:
        return clean_text(match.group(1)), clean_text(match.group(2))
    return "", title


def match_key(title: str, organizer: str = "") -> str:
    """중복 판정용 키 — 공백·문장부호·대괄호를 걷어낸 제목(+기관)."""
    def squash(text: str) -> str:
        return re.sub(r"[^0-9a-z가-힣]", "", (text or "").lower())
    return squash(title) + "|" + squash(organizer)[:12]


def canonical_url(url: str) -> str:
    """추적 파라미터를 떼고 비교용 주소로 만든다."""
    if not url:
        return ""
    parts = urllib.parse.urlsplit(url)
    query = [
        (key, value)
        for key, value in urllib.parse.parse_qsl(parts.query, keep_blank_values=True)
        if not key.lower().startswith(("utm_", "fbclid", "gclid"))
    ]
    return urllib.parse.urlunsplit(
        (parts.scheme, parts.netloc.lower(), parts.path, urllib.parse.urlencode(query), "")
    )


def absolute(base: str, href: str) -> str:
    return urllib.parse.urljoin(base, href)


# ---------------------------------------------------------------------------
# 마감 시각
# ---------------------------------------------------------------------------

_FULL_DATE = re.compile(r"(20\d{2})\s*[.\-/년]\s*(\d{1,2})\s*[.\-/월]\s*(\d{1,2})\s*일?")
_SHORT_DATE = re.compile(r"(?<![\d.])(\d{1,2})\s*[./]\s*(\d{1,2})(?![\d.])")
_TIME = re.compile(r"(\d{1,2})\s*[:시]\s*(\d{2})?\s*분?")
_DDAY = re.compile(r"D\s*-\s*(\d{1,3})")


def _clamp_hour(hour: int) -> tuple[int, int]:
    if hour >= 24:
        return 23, 59
    return hour, 0


def parse_deadline(text: str, now: dt.datetime) -> tuple[str | None, str]:
    """공고문에 적힌 마감 표기를 ISO 8601(+09:00)로 바꾼다.

    돌려주는 값: (ISO 문자열 또는 None, 원문 표기 메모)
    - "2026-12-06 ~ 2026-12-13 24:00" 처럼 기간이면 끝 날짜를 쓴다.
    - 시각이 없으면 그날 23:59(한국시간)로 본다(공고에 시각이 없을 때의 관례).
    """
    raw = clean_text(text)
    if not raw:
        return None, ""

    dday = _DDAY.search(raw)
    if dday and not _FULL_DATE.search(raw) and not _SHORT_DATE.search(raw):
        target = (now.astimezone(KST) + dt.timedelta(days=int(dday.group(1)))).replace(
            hour=23, minute=59, second=0, microsecond=0
        )
        return target.isoformat(), raw

    matches = list(_FULL_DATE.finditer(raw))
    if matches:
        last = matches[-1]
        year, month, day = int(last.group(1)), int(last.group(2)), int(last.group(3))
        tail = raw[last.end(): last.end() + 20]
        time_match = _TIME.search(tail)
        if time_match:
            hour = int(time_match.group(1))
            minute = int(time_match.group(2) or 0) if hour < 24 else 59
        else:
            hour, minute = 23, 59
        try:
            moment = dt.datetime(year, month, day, hour, minute, tzinfo=KST)
        except ValueError:
            return None, raw
        return moment.isoformat(), raw

    short = _SHORT_DATE.search(raw)
    if short:
        month, day = int(short.group(1)), int(short.group(2))
        year = now.astimezone(KST).year
        if month < now.astimezone(KST).month - 6:
            year += 1
        tail = raw[short.end(): short.end() + 16]
        time_match = _TIME.search(tail)
        if time_match:
            hour = int(time_match.group(1))
            minute = int(time_match.group(2) or 0) if hour < 24 else 59
        else:
            hour, minute = 23, 59
        try:
            moment = dt.datetime(year, month, day, hour, minute, tzinfo=KST)
        except ValueError:
            return None, raw
        return moment.isoformat(), raw

    return None, raw


def parse_range(text: str) -> list[tuple[str, str]]:
    """"2026-12-01 ~ 2026-12-13 24:00" 같은 기간 표기를 (시작, 끝) 문자열로 나눈다."""
    raw = clean_text(text)
    if not raw:
        return []
    chunks = re.split(r"\s*(?:~|∼|～|〜|-{2,}|부터)\s*", raw)
    return [(chunk, chunk) for chunk in chunks if chunk.strip()]


def is_expired(deadline_iso: str | None, now: dt.datetime) -> bool:
    if not deadline_iso:
        return False
    try:
        deadline = dt.datetime.fromisoformat(deadline_iso)
    except ValueError:
        return False
    if deadline.tzinfo is None:
        deadline = deadline.replace(tzinfo=KST)
    return deadline < now.astimezone(KST)


# ---------------------------------------------------------------------------
# 당첨 인원 · 당첨확률 · 소요시간
# ---------------------------------------------------------------------------

_WINNERS_UNKNOWN = re.compile(r"미공지|미표기|공고\s*참조|공고\s*기준|인원\s*공지|선발\s*인원|모집\s*인원|모집\s*중|활동")


def parse_winners(text: str) -> tuple[int | None, str]:
    """당첨 인원 표기에서 숫자를 뽑는다. 공고에 인원이 없으면 (None, 원문)."""
    raw = clean_text(text)
    if not raw:
        return None, ""
    if _WINNERS_UNKNOWN.search(raw) and "선착순" not in raw and "추첨" not in raw:
        return None, raw
    numbers = [int(value.replace(",", "")) for value in re.findall(r"\d[\d,]*", raw)]
    if not numbers:
        return None, raw
    return max(numbers), raw


def win_chance(count: int | None, label: str) -> dict:
    """당첨 인원 규모로 나눈 참고 지표. 확률 자체가 아니라 인원 규모 표시다."""
    label = clean_text(label)
    if count is None:
        return {"level": "unknown", "label": "공고 참조", "note": label}
    if count >= 100:
        level, word = "high", "높음"
    elif count >= 20:
        level, word = "mid", "보통"
    else:
        level, word = "low", "낮음"
    note = label or f"{count:,}명"
    if "선착순" in label:
        note = label
    return {"level": level, "label": word, "note": note, "count": count}


_MINUTES = re.compile(r"(?:약\s*)?(\d{1,3})\s*분")


def parse_minutes(text: str) -> int | None:
    match = _MINUTES.search(clean_text(text))
    if not match:
        return None
    value = int(match.group(1))
    if 0 < value <= 180:
        return value
    return None


# ---------------------------------------------------------------------------
# 개인정보 요구 범위 · 참여 절차 메모
# ---------------------------------------------------------------------------

_PRIVACY_FIELDS = [
    ("성명", r"성명|성함|이름|실명"),
    ("연락처", r"연락처|휴대전화|휴대폰|핸드폰|전화번호"),
    ("이메일", r"이메일|메일\s*주소"),
    ("주소", r"주소"),
    ("생년월일", r"생년월일|나이"),
    ("성별", r"성별"),
    ("SNS 아이디", r"인스타그램\s*(?:아이\s*디|ID)|인스타\s*(?:아이디|ID)|SNS\s*(?:아이디|ID)|유튜브\s*(?:아이디|ID)|인스타그램\s*계정"),
]
_NEGATION = re.compile(r"없|불필요|미수집|수집하지|요구하지|안\s*받|미입력")


def _has_affirmed(pattern: str, text: str) -> bool:
    """패턴이 '부정되지 않은' 자리에 나오는지 본다.

    "전 국민 누구나(연령·지역 제한 없음)", "이름·휴대폰 번호만 입력(주소 없음)" 처럼
    같은 문장 안에서 '없음'이 붙은 항목을 입력 항목으로 오인하지 않기 위한 장치다.
    """
    for match in re.finditer(pattern, text):
        window = text[max(0, match.start() - 22): match.end() + 26]
        if not _NEGATION.search(window):
            return True
    return False


def _affirmed_markers(markers: list[str], text: str) -> list[str]:
    return [marker for marker in markers if _has_affirmed(marker, text)]


def _privacy_segments(text: str) -> tuple[list[str], list[str]]:
    """입력 항목 후보를 (긍정 구절, 부정 구절)로 나눈다.

    괄호 안은 따로 때어 내 살핀다. "(성명·연락처)"는 긍정, "(주소 없음)"은 부정이다.
    "(주소·회원가입 없음)"처럼 괄호 끝에 부정어가 붙으면 괄호 안 항목 전체를 부정으로 본다.
    """
    positives: list[str] = []
    negatives: list[str] = []
    for match in re.finditer(r"[([][^)\]]*[)\]]", text):
        group = match.group(0)[1:-1]
        (negatives if _NEGATION.search(group) else positives).append(group)

    outer = re.sub(r"[([][^)\]]*[)\]]", " ", text)
    for chunk in re.split(r"[·,|;/\n]|\.\s| 및 | 그리고 | 와 | 과 ", outer):
        chunk = chunk.strip()
        if not chunk:
            continue
        (negatives if _NEGATION.search(chunk) else positives).append(chunk)
    return positives, negatives


def detect_privacy(*texts: str) -> dict:
    """공고문에 적힌 입력 항목만으로 개인정보 범위를 만든다.

    적힌 내용이 없으면 '공고 참조'로 둔다(추정 금지).
    """
    joined = " ".join(clean_text(text) for text in texts if text)
    # "이메일 주소"는 이메일 항목이지 우편 주소가 아니다.
    field_text = joined.replace("이메일 주소", "이메일").replace("메일 주소", "이메일")

    positives, _negatives = _privacy_segments(field_text)
    found: list[str] = []
    for name, pattern in _PRIVACY_FIELDS:
        if any(re.search(pattern, segment) for segment in positives):
            found.append(name)

    login_absent = bool(
        re.search(r"(?:로그인|회원가입)[^.]{0,12}(?:없이|불필요|필요\s*없|없음)", joined)
    )
    explicit_login = _has_affirmed(
        r"(?:로그인|회원가입|본인인증)(?:\s*(?:이|을|은|는))?\s*(?:필요|해야|후|하여야)",
        joined,
    ) or _has_affirmed(r"앱\s*전용|패널\s*가입|관광인\s*가입", joined)
    if not explicit_login and not login_absent:
        # "무신사 로그인"처럼 뒤에 '필요' 없이 계정만 적힌 경우
        bare_login = any(
            re.search(r"(?:^|\s)(?:로그인|회원가입)(?=\s|$)", segment)
            for segment in positives
        )
        explicit_login = bare_login
    login_required = explicit_login and not login_absent

    if found:
        label = "·".join(found[:3]) + ("+더" if len(found) > 3 else "")
        level = "wide" if len(found) >= 3 else ("contact" if "연락처" in found or "이메일" in found else "basic")
    elif login_required:
        label = "로그인 계정"
        level = "login"
    elif login_absent:
        # 계정은 필요 없다는 것만 공고에 적혀 있고, 어떤 항목을 받는지는 적히지 않은 경우
        label = "로그인 불필요"
        level = "unknown"
    elif re.search(r"(?:개인정보|인적사항)[^.]{0,12}(?:입력|수집|요구)[^.]{0,8}없", joined):
        label = "없음"
        level = "none"
    else:
        label = "공고 참조"
        level = "unknown"

    return {"label": label, "level": level, "login": login_required, "fields": found}


_HARD_HINTS = [
    r"서류",
    r"면접",
    r"스크리닝",
    r"과제\s*제출|과제물",
    r"기획서",
    r"포트폴리오",
    r"2차\s*(?:심사|평가|면접)",
    r"촬영|편집",
    r"앱\s*전용",
    r"자격\s*확인",
    r"본인인증",
    r"리뷰\s*작성",
    r"활동\s*조건",
]
_ATTACH_HINTS = [r"캡처", r"첨부", r"인증샷", r"구독\s*인증", r"이미지\s*업로드"]
_RESEARCH_TAGS = {"좌담회", "인터뷰", "모집"}


def guess_difficulty(tag: str, minutes: int | None, privacy: dict, *texts: str) -> dict:
    """참여 단계·로그인·자격 조건으로 나눈 참여 절차 메모(등급 표시가 아니라 화면에 보여 줄 실제 단계 설명)."""
    joined = " ".join(clean_text(text) for text in texts if text)
    login = bool(privacy.get("login"))

    if tag in _RESEARCH_TAGS:
        return {"level": "hard", "label": "까다로움", "note": "자격·스크리닝 확인"}
    if _affirmed_markers(_HARD_HINTS, joined):
        return {
            "level": "hard",
            "label": "까다로움",
            "note": "로그인·자격 확인 필요" if login else "자격 확인·제출 절차 있음",
        }
    if minutes is not None and minutes >= 12:
        return {"level": "hard", "label": "까다로움", "note": f"{minutes}분 분량"}
    if tag == "체험단":
        return {"level": "normal", "label": "보통", "note": "선정 후 활동"}
    if _affirmed_markers(_ATTACH_HINTS, joined):
        return {"level": "normal", "label": "보통", "note": "캡처·인증 첨부 필요"}
    if login:
        return {"level": "normal", "label": "보통", "note": "로그인 후 참여"}
    if tag in ("퀴즈", "투표") or (minutes is not None and minutes <= 2):
        return {"level": "easy", "label": "쉬움", "note": "짧은 문항"}
    if minutes is not None and minutes >= 8:
        return {"level": "normal", "label": "보통", "note": f"{minutes}분 분량"}
    return {"level": "normal", "label": "보통", "note": "설문 응답"}


# ---------------------------------------------------------------------------
# 분류
# ---------------------------------------------------------------------------

CATEGORY_BY_TAG = {
    "설문": "vote",
    "투표": "vote",
    "퀴즈": "gift",
    "이벤트": "gift",
    "공모전": "gift",
    "체험단": "gift",
    "인터뷰": "research",
    "좌담회": "research",
    "모집": "research",
}


def guess_tag(*texts: str) -> str:
    joined = " ".join(texts)
    for tag, pattern in [
        ("좌담회", r"좌담회|FGI"),
        ("인터뷰", r"인터뷰|심층"),
        ("퀴즈", r"퀴즈|OX|낱말|초성|골든벨"),
        ("투표", r"투표"),
        ("공모전", r"공모전|공모"),
        ("체험단", r"체험단|서포터즈"),
        ("설문", r"설문|만족도|조사"),
        ("이벤트", r"이벤트|응모"),
    ]:
        if re.search(pattern, joined, re.I):
            return tag
    return "이벤트"


def category_for_tag(tag: str) -> str:
    return CATEGORY_BY_TAG.get(tag, "gift")
