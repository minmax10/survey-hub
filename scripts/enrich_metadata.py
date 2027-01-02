#!/usr/bin/env python3
"""`data/surveys.json` 의 모든 공고에 미리보기 4종 정보를 채운다.

    당첨확률(winChance) · 소요시간(estimatedMinutes) · 개인정보 요구 범위(privacy) · 참여 절차 메모(difficulty)

    python3 scripts/enrich_metadata.py            # 채우고 저장
    python3 scripts/enrich_metadata.py --check    # 비어 있는 항목만 확인
    python3 scripts/enrich_metadata.py --report   # 분포와 표를 출력

값을 만드는 방법
- 당첨확률: 공고에 적힌 당첨 인원(수)을 100명 이상 / 20~99명 / 20명 미만으로 나눈 참고 지표.
  확률 자체가 아니라 규모 표시다(사이트 원칙: 공지에 적힌 값만, 추정은 추정으로).
- 소요시간: 이미 적어 둔 estimatedMinutes 를 그대로 두고, 비어 있으면 공고문의 '약 N분' 표기만 옮긴다.
- 개인정보: 참여 조건·요약·팁에 적힌 입력 항목(성명·연락처·이메일·주소 등)만 모은다.
  적힌 내용이 없으면 '공고 참조'로 두고, OVERRIDES 에서 원문을 확인한 값만 덮어쓴다.
- 참여 절차 메모(difficulty): 단계 수·로그인·자격 확인·첨부 여부로 나눈 실제 단계 설명.
  화면에는 등급(쉬움/보통/까다로움)을 쓰지 않고, 실제 조건(로그인 필요·이름·연락처·캡처·첨부·
  대면 방문 등)과 이 메모만 보여 준다.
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
    # 2027-01-02 22:30 회차 신규 34건
    "dabom-books-picturebook-quiz-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·퀴즈 댓글"}},
    "wangchajaseo-newyear-wish-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "댓글"}},
    "suhomom-hotel-recommend-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "댓글"}},
    "harim-matdak-chicken-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "banapresso-newyear-wish-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "댓글"}},
    "mmeot-today-newyear-follow-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "bomnaln-best-dessert-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "댓글"}},
    "shilla-dutyfree-snow-trip-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "darda-popcorn-quiz-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·퀴즈 댓글"}},
    "excelbeef-happy-newyear-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글·좋아요 3개"}},
    "burgerking-hobby-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "좋아요·댓글"}},
    "hanains-winter-car-check-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "gourmetsquare-last-gift-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "packandpick-memorable-parcel-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "sparkplus-yongsan-open-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·퀴즈 댓글"}},
    "siheung-council-tarot-2027": {"privacy": {"label": "SNS 계정·네이버폼", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "SNS 구독·타로카드 캡처·네이버폼"}},
    "parisbaguette-2026-wrapup-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글·친구 태그"}},
    "parisbaguette-fresh-cream-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글·친구 태그"}},
    "dongguri-ne-newyear-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·스토리 공유·댓글"}},
    "forever-stories-friend-award-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글·친구 태그"}},
    "extrem-godinghyeongsa-ticket-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·친구 태그 댓글"}},
    "gs-thefresh-first-meal-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "댓글·친구 태그"}},
    "nobrandkorea-2027-wish-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글·친구 태그"}},
    "kwangdong-heotgaecha-age20-tag-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "댓글·친구 태그"}},
    "yukhaegong-calguksu-2000-followers-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·친구 태그"}},
    "toomuch-kimhoyoung-doctor-dolittle-2027": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "유튜브 댓글"}},
    "nutritionist-red-ginger-2027": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "유튜브 구독·댓글"}},
    "lifelife-2027-goal-2027": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "유튜브 구독·좋아요·댓글"}},
    "mudri-tv-200k-fila-bag-2027": {"privacy": {"label": "유튜브 계정·구글폼", "level": "login", "login": True, "fields": ["성명", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "유튜브 댓글·구글폼"}},
    "porings-pet-breed-2027": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "유튜브 댓글"}},
    "ryuhyeyoung-nyc-vintage-tee-2027": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "유튜브 댓글"}},
    "giftcar-playon-2027": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "유튜브 댓글 2종"}},
    "lig-webzine-quiz-2027": {"privacy": {"label": "이름·연락처 등 응모 폼", "level": "contact", "login": False, "fields": ["이름", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "웹진 퀴즈·개인정보 동의·응모"}},
    "kiom-heal-future-2027": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "유튜브 영상 시청·댓글"}},
    # 2027-01-02 19:00 회차 신규 26건
    "kims-dream-material-vote-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·투표 댓글"}},
    "korea-video-univ-movie-genre-vote-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·투표 댓글"}},
    "innon-newyear-greeting-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "therabreath-2027-resolution-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "jadamchicken-newyear-greeting-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "inherittax-first-coffee-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "shabu20-newyear-wish-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "namhyun-kimchi-bomdong-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "riroschool-winter-vacation-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "daewangnim-yeoju-rice-pascucci-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "daesang-tteokguk-story-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "댓글"}},
    "hyundaiwia-red-sheep-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "wepark-jeju-newyear-gift-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "roro-archives-newyear-greeting-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "weleda-newyear-wish-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "gugujok-2026-happy-memory-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "seoul-economy-minwoondove-ep8-2027": {"privacy": {"label": "유튜브 계정·네이버폼", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "유튜브 구독·댓글·퀴즈·네이버폼"}},
    "visitguam-lucky-card-2027": {"privacy": {"label": "응모 폼(이름·휴대폰)", "level": "contact", "login": False, "fields": ["이름", "휴대폰 번호"]}, "difficulty": {"level": "easy", "label": "쉬움", "note": "카드 6장 중 선택·이름·전화번호 입력"}},
    "olens-newyear-goal-tag-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글·친구 태그"}},
    "tongyeong-morebeer-story-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우 2개·스토리 공유·댓글"}},
    "tongyeong-ganggusikdang-story-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우 2개·스토리 공유·댓글"}},
    "kyobosbi-red-sheep-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "댓글·고정 댓글 확인 후 폼 작성"}},
    "fredpizza-newyear-fortune-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·스토리 공유·태그"}},
    "eungtteok-mala-friend-tag-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우 2개·좋아요·친구 태그"}},
    "aia-life-together-better-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "sodambooks-quiz-2027": {"privacy": {"label": "인스타그램 계정·응모 폼", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "퀴즈 풀이·결과 화면 응모 폼"}},
    # 2027-01-02 14:00 회차 신규 26건
    "pizza-alvolo-newyear-flag-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "sobang-jumanji-winter-safety-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "댓글"}},
    "nongshim-mentos-zaksim-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "yangyang-on-shanghai-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·친구 태그 댓글"}},
    "renu-lens-eye-care-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글·친구 태그"}},
    "leobeulli3-gift-event-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글·스토리 공유"}},
    "wave-sensle-module-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글·친구 태그"}},
    "millimom-newyear-wish-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "댓글"}},
    "bareunpet-newyear-wish-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "joyxjoy-newyear-gratitude-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "breadbarbershop-future-playground-quiz-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "퀴즈 댓글"}},
    "beautyjwajwa-youtube-subscriber-2027": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "구독·좋아요·댓글"}},
    "nst-toomuch-research-view-cert-2027": {"privacy": {"label": "유튜브 계정·구글폼", "level": "login", "login": True, "fields": ["성명", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "구독·댓글 2편·구글폼"}},
    "workman-workdol-alba-list-2027": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "구독·좋아요·댓글"}},
    "dupon-dakhyung-newyear-comment-2027": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "구독·댓글"}},
    "benefit-hanjang-tip-comment-2027": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "댓글"}},
    "kwangdong-heotgaecha-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·친구 태그·댓글"}},
    "gyeongju-donggungwon-jan-event-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·친구 태그"}},
    "peanutpick-2027-survey": {"privacy": {"label": "설문 폼", "level": "none", "login": False, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "홈페이지 4문항 설문"}},
    "seomin-finance-product-name-contest-2027": {"privacy": {"label": "네이버폼", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "네이버폼 6문항·명칭 제안"}},
    "dongnae-eolssu-quiz-366-2027": {"privacy": {"label": "홈페이지 응모", "level": "none", "login": False, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "홈페이지 퀴즈 응모"}},
    "sodam-pub-selfie-death-quiz-2027": {"privacy": {"label": "홈페이지 응모", "level": "none", "login": False, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "웹 퀴즈 10문제"}},
    "kaa-saf-quiz-2027": {"privacy": {"label": "홈페이지 응모", "level": "none", "login": False, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "홈페이지 퀴즈 응모"}},
    "kdn-ai-talktalk-ep6-quiz-2027": {"privacy": {"label": "네이버폼", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "네이버폼 11문항"}},
    "kdn-life-ep12-quiz-2027": {"privacy": {"label": "네이버폼", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "네이버폼 10문항"}},
    "gasapp-mydata-alert-2027": {"privacy": {"label": "네이버폼", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "네이버폼 알림 신청"}},
    # 2027-01-02 09:30 회차 신규 29건
    "skt-aidol-call-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "좋아요·댓글"}},
    "skt-aidol-certificate-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "좋아요·댓글"}},
    "skt-aidol-document-ep1-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "좋아요·댓글"}},
    "shinhancard-sheep-emoji-wish-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "gyeongju-mijungdang-newyear-wish-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "rhododendron-cellin-newyear-wish-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "hio-coffee-lucky-box-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "gramwon-lamb-skewer-quiz-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "jayeongongyu-konjac-wish-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "좋아요·댓글"}},
    "hotissueshop-oseak-tteok-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "saymyeon-newyear-wish-gift-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "jejurentcar-newyear-follow-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "woori-am-live-us-stock-survey-2027": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "유튜브 라이브 시청·설문 응답"}},
    "heukdam-smileboy-mv-comment-2027": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "유튜브 댓글"}},
    "hongeunji-bigeyes-year-end-gift-2027": {"privacy": {"label": "유튜브 계정·구글폼", "level": "login", "login": True, "fields": ["성명", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "유튜브 댓글·구글폼"}},
    "aladin-kyujang-brand-event-2027": {"privacy": {"label": "알라딘 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "알라딘 댓글"}},
    "old-jeonnam-office-quiz-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "monksu-new-product-quiz-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "busan-digital-univ-quiz-2027": {"privacy": {"label": "인스타그램 계정·응모 폼", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·퀴즈·네이버폼 제출"}},
    "hohoyemi-planet-quiz-2027": {"privacy": {"label": "인스타그램 계정·응모 폼", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "카카오톡 채널 추가·구글폼·댓글"}},
    "ilgokdong-barefaced-wish-2027": {"privacy": {"label": "인스타그램 계정·응모 폼", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·댓글·구글폼"}},
    "zeroseoul-2027-follow-cert-2027": {"privacy": {"label": "인스타그램 계정·응모 폼", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우 인증 캡처·네이버폼"}},
    "incheon-transit-survey-2027": {"privacy": {"label": "네이버 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "네이버폼 설문 응답"}},
    "liroschool-newyear-quiz-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "deardayclass-jan-performer-quiz-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "cleanlab-glassjar-wish-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "scone-sweethome-newyear-wish-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "cukies-newyear-cookie-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "wiccle-newyear-cheer-chocolate-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    # 2027-01-01 22:30 회차 신규 35건
    "ibk-ep7-bali-comment-2027": {'privacy': {'label': '인스타그램 계정', 'level': 'login', 'login': True, 'fields': []}, 'difficulty': {'level': 'easy', 'label': '쉬움', 'note': '좋아요·댓글'}},
    "goodday-trend-abundant-newyear-comment-2027": {'privacy': {'label': '인스타그램 계정', 'level': 'login', 'login': True, 'fields': []}, 'difficulty': {'level': 'easy', 'label': '쉬움', 'note': '팔로우·좋아요·댓글'}},
    "cocoxim-instagram-open-coconut-water-2027": {'privacy': {'label': '인스타그램 계정', 'level': 'login', 'login': True, 'fields': []}, 'difficulty': {'level': 'easy', 'label': '쉬움', 'note': '팔로우·좋아요·댓글'}},
    "robocare-chemifriends-newyear-comment-2027": {'privacy': {'label': '인스타그램 계정', 'level': 'login', 'login': True, 'fields': []}, 'difficulty': {'level': 'easy', 'label': '쉬움', 'note': '팔로우·좋아요·댓글'}},
    "numbers-math-newyear-goal-comment-2027": {'privacy': {'label': '인스타그램 계정', 'level': 'login', 'login': True, 'fields': []}, 'difficulty': {'level': 'easy', 'label': '쉬움', 'note': '팔로우·댓글'}},
    "hy-empro-gut-fortune-comment-2027": {'privacy': {'label': '인스타그램 계정', 'level': 'login', 'login': True, 'fields': []}, 'difficulty': {'level': 'easy', 'label': '쉬움', 'note': '팔로우·좋아요·댓글'}},
    "kream-2027-fate-newyear-item-2027": {'privacy': {'label': '인스타그램 계정', 'level': 'login', 'login': True, 'fields': []}, 'difficulty': {'level': 'normal', 'label': '보통', 'note': '팔로우·캡처·사진 댓글 또는 DM'}},
    "llumar-jjuni-newyear-comment-2027": {'privacy': {'label': '인스타그램 계정', 'level': 'login', 'login': True, 'fields': []}, 'difficulty': {'level': 'normal', 'label': '보통', 'note': '스토리 공유 태그·댓글'}},
    "royal-krakens-goal-vote-2027": {'privacy': {'label': '유튜브 계정·네이버폼', 'level': 'login', 'login': True, 'fields': []}, 'difficulty': {'level': 'normal', 'label': '보통', 'note': '유튜브 구독·댓글·네이버폼'}},
    "letspub-pz-acrostic-comment-2027": {'privacy': {'label': '인스타그램 계정', 'level': 'login', 'login': True, 'fields': []}, 'difficulty': {'level': 'normal', 'label': '보통', 'note': '팔로우·좋아요·저장·2행시 댓글'}},
    "letspub-coffee-bakery-acrostic-comment-2027": {'privacy': {'label': '인스타그램 계정', 'level': 'login', 'login': True, 'fields': []}, 'difficulty': {'level': 'normal', 'label': '보통', 'note': '팔로우·좋아요·저장·2행시 댓글'}},
    "ai-reverse-11th-draw-youtube-2027": {'privacy': {'label': '유튜브 계정', 'level': 'login', 'login': True, 'fields': []}, 'difficulty': {'level': 'easy', 'label': '쉬움', 'note': '유튜브 댓글'}},
    "baemin-academy-2027-menu-trend-2027": {'privacy': {'label': '유튜브 계정', 'level': 'login', 'login': True, 'fields': []}, 'difficulty': {'level': 'easy', 'label': '쉬움', 'note': '유튜브 구독·좋아요·댓글'}},
    "prome-tv-db-insurance-ox-quiz-2027": {'privacy': {'label': '유튜브 계정', 'level': 'login', 'login': True, 'fields': []}, 'difficulty': {'level': 'easy', 'label': '쉬움', 'note': '유튜브 구독·퀴즈 댓글'}},
    "haebol-gyeryong-2027-first-domino-2027": {'privacy': {'label': '유튜브 계정', 'level': 'login', 'login': True, 'fields': []}, 'difficulty': {'level': 'easy', 'label': '쉬움', 'note': '유튜브 구독·댓글'}},
    "daegu-weekly-quiz-2027-0103": {'privacy': {'label': '응모 폼(이름·연락처·거주지)', 'level': 'contact', 'login': False, 'fields': ['이름', '성별', '연령', '휴대폰 번호', '거주지역']}, 'difficulty': {'level': 'normal', 'label': '보통', 'note': '퀴즈 정답·개인정보 입력'}},
    "mobile-gift-5k-quiz-2027-0103": {'privacy': {'label': '응모 폼', 'level': 'contact', 'login': False, 'fields': []}, 'difficulty': {'level': 'normal', 'label': '보통', 'note': '응모처 접속·퀴즈·정보 입력'}},
    "llumar-youtube-jjuni-comment-2027": {'privacy': {'label': '유튜브 계정·인스타그램 계정', 'level': 'login', 'login': True, 'fields': []}, 'difficulty': {'level': 'normal', 'label': '보통', 'note': '인스타그램 이벤트 게시물 스토리 공유·댓글'}},
    "atelierg-pottermarie-coffee-comment-2027": {'privacy': {'label': '유튜브 계정·인스타그램 계정', 'level': 'login', 'login': True, 'fields': []}, 'difficulty': {'level': 'normal', 'label': '보통', 'note': '인스타그램 팔로우·친구 태그 댓글'}},
    "ttangiji-newyear-quizpop-2027": {'privacy': {'label': '땡기지 앱', 'level': 'login', 'login': True, 'fields': []}, 'difficulty': {'level': 'normal', 'label': '보통', 'note': '앱 설치·퀴즈 풀이'}},
    "eungmopick-newyear-follow-comment-2027": {'privacy': {'label': '유튜브 계정', 'level': 'login', 'login': True, 'fields': []}, 'difficulty': {'level': 'easy', 'label': '쉬움', 'note': '유튜브 팔로우·좋아요·댓글'}},
    "youngjohyang-plant-cafe-tour-2027": {'privacy': {'label': '유튜브 계정', 'level': 'login', 'login': True, 'fields': []}, 'difficulty': {'level': 'easy', 'label': '쉬움', 'note': '유튜브 구독·댓글'}},
    "mbass-newyear-wish-youtube-2027": {'privacy': {'label': '유튜브 계정', 'level': 'login', 'login': True, 'fields': []}, 'difficulty': {'level': 'easy', 'label': '쉬움', 'note': '유튜브 구독·좋아요·댓글'}},
    "nhangok-daiso-newyear-commitment-2027": {'privacy': {'label': '인스타그램 계정·네이버 로그인', 'level': 'login', 'login': True, 'fields': []}, 'difficulty': {'level': 'normal', 'label': '보통', 'note': '인스타 팔로우·좋아요·스마트스토어 알림'}},
    "gunpo-newyear-wish-icecream-2027": {'privacy': {'label': '네이버 계정·SNS 1개', 'level': 'login', 'login': True, 'fields': []}, 'difficulty': {'level': 'normal', 'label': '보통', 'note': '블로그 좋아요·SNS 팔로우·댓글'}},
    "opcl-monthly-retirement-survey-2027": {'privacy': {'label': '설문 응답', 'level': 'contact', 'login': False, 'fields': []}, 'difficulty': {'level': 'normal', 'label': '보통', 'note': '블로그 링크 설문 응답'}},
    "papajohns-ive-tvc-quiz-2027": {'privacy': {'label': '네이버 계정', 'level': 'login', 'login': True, 'fields': []}, 'difficulty': {'level': 'easy', 'label': '쉬움', 'note': '블로그 퀴즈 댓글'}},
    "shinsegae-shopping-newyear-commitment-2027": {'privacy': {'label': '인스타그램 계정', 'level': 'login', 'login': True, 'fields': []}, 'difficulty': {'level': 'easy', 'label': '쉬움', 'note': '인스타 팔로우·좋아요·댓글'}},
    "suhyup-eoseooiso-16-quiz-2027": {'privacy': {'label': '유튜브 계정·구글폼', 'level': 'login', 'login': True, 'fields': ['성명', '연락처']}, 'difficulty': {'level': 'normal', 'label': '보통', 'note': '유튜브 구독·퀴즈 댓글·응모 폼'}},
    "nongshim-power-o2-wish-comment-2027": {'privacy': {'label': '인스타그램 계정', 'level': 'login', 'login': True, 'fields': []}, 'difficulty': {'level': 'normal', 'label': '보통', 'note': '인스타 팔로우·좋아요·친구 태그 댓글'}},
    "korea-cyber-univ-jan-share-event-2027": {'privacy': {'label': '네이버 계정·네이버폼', 'level': 'login', 'login': True, 'fields': []}, 'difficulty': {'level': 'normal', 'label': '보통', 'note': '블로그 공유·공유 글 주소 폼 제출'}},
    "gyeongju-newyear-subscribe-2027": {'privacy': {'label': '네이버 계정·네이버폼', 'level': 'login', 'login': True, 'fields': []}, 'difficulty': {'level': 'normal', 'label': '보통', 'note': '구독·친구 소환 캡처·네이버폼'}},
    "samsung-2027-sale-festa-hashtag-2027": {'privacy': {'label': '유튜브 계정', 'level': 'login', 'login': True, 'fields': []}, 'difficulty': {'level': 'easy', 'label': '쉬움', 'note': '유튜브 댓글'}},
    "incheon-council-youtube-quiz-2027": {'privacy': {'label': '유튜브 계정·구글폼', 'level': 'login', 'login': True, 'fields': ['성명', '연락처']}, 'difficulty': {'level': 'normal', 'label': '보통', 'note': '유튜브 구독·좋아요·퀴즈 댓글·구글폼'}},
    "golfzon-chris-the-match-comment-2027": {'privacy': {'label': '유튜브 계정', 'level': 'login', 'login': True, 'fields': []}, 'difficulty': {'level': 'easy', 'label': '쉬움', 'note': '유튜브 댓글'}},
    # 2026-12-29 09:30 회차 신규 21건
    "hosigi-yearend-review-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "morningglory-imaginary-stationery-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "댓글"}},
    "firstcrack-garage-dripbag-giveaway-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "댓글"}},
    "goodday-trend-newyear-wish-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "mobis-item-car-awards-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "tirebank-winter-driver-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "withktcu-newsletter-412-quiz-2027": {"privacy": {"label": "인스타그램 계정·구글폼 정보", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "구독 캡처·퀴즈·구글폼"}},
    "kahp-medicheck-tangerine-quiz-2027": {"privacy": {"label": "인스타그램 계정·네이버폼 정보", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·댓글·네이버폼"}},
    "goodrich-newyear-bell-event-2027": {"privacy": {"label": "인스타그램 계정·네이버폼 정보", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "댓글·DM 링크·캡처·폼"}},
    "gs25-tangerine-winterprince-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "친구 태그·DM 공유·댓글"}},
    "impg-newyear-greeting-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "samsungcnt-sammul-store-content-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "barunchicken-newyear-wish-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "scanbyme-2027-wishlist-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "baekseok-univ-graduation-quiz-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·퀴즈 댓글"}},
    "littli-story-chosung-quiz-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·퀴즈 댓글"}},
    "visitguam-2027-redsheep-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "hanamoney-travelog-blog-comment-2026": {"privacy": {"label": "네이버 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "블로그 댓글·인스타 인증 댓글"}},
    "daiso-2027-newyear-sheep-comment-2027": {"privacy": {"label": "네이버 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "블로그 이웃·댓글"}},
    "kdca-jeonjijeok-seungwan-comment-2027": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "유튜브 댓글"}},
    "seoulsports-hangang-bike-quiz-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·좋아요·퀴즈·친구 2명 태그"}},
    # 2026-12-25 19:00 회차 신규 35건
    "upost-wish-santa-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "gkl-santa-chibion-quiz-2026": {"privacy": {"label": "성명·연락처·인스타그램 계정", "level": "contact", "login": False, "fields": ["성명", "연락처", "인스타그램 아이디"]}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·퀴즈·구글폼 제출"}},
    "hwaseong-koriyo-consung-quiz-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글·네이버폼"}},
    "moleg-saeryeong-level10-quiz-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·퀴즈 댓글"}},
    "michuhol-newyear-wish-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글·네이버폼"}},
    "kansai-airport-sorayan-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "tlj-holiday-cake-strawberry-vs-choco-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "nobrand-christmas-menu-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "ibk-ttumse-knitting-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "shilla-dutyfree-team-welcome-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "hshyosung-yearend-wish-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "suhyup-insurance-christmas-gift-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "shingihan-nara-christmas-wish-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "silvercross-yearend-cheer-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "alzipmat-balance-game-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "busan-premium-outlet-christmas-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "incheon-airport-dutyfree-airstar-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "hanscake-special-moment-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "bonggajangeo-yearend-quiz-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·퀴즈 댓글"}},
    "seoulfirst-dental-newyear-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "pine-hanwha-thanks-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "signature-library-love-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "happiness-alliance-box-story-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "스토리 공유"}},
    "seypen-cj-chosung-quiz-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·초성 퀴즈 댓글"}},
    "korea-history-museum-biroksobia-2026": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "유튜브 구독·댓글"}},
    "audi-dt-santa-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "ichibiya-cake-quiz-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·퀴즈 댓글"}},
    "skstoa-taste-shop-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "celltrion-christmas-story-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "kream-amasbin-draw-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "maximport-christmas-coffee-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "sobang-2026-policy-survey": {"privacy": {"label": "네이버 로그인", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "로그인·설문"}},
    "suncheon-youth-life-survey-2026": {"privacy": {"label": "공고 참조", "level": "unknown", "login": False, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "설문 10분"}},
    "cbcf-culture-ieum-10000-2026": {"privacy": {"label": "네이버 로그인", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글·폼"}},
    "seoul-kmedi-yearend-subscribe-2026": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "유튜브 구독·댓글"}},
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
    # 2026-12-21 15:02 회차 신규 등재분 — 원문(공고·폼)에서 확인한 개인정보 범위
    # 사이버진로교육센터: 홈페이지 팝업 → 네이버폼에 정답·개인정보(성명·연락처) 제출, 네이버 로그인 필요
    "cyberedu-blank-quiz-2026": {
        "privacy": {"label": "성명·연락처", "level": "contact", "login": True, "fields": ["성명", "연락처"]},
    },
    # 구글폼 11문항 끝: 개인정보 동의 '예' + 성함 + 휴대전화 번호 (구글 로그인 없이 제출)
    "aircenter-sns-survey-2026": {
        "privacy": {"label": "성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]},
    },
    # 모두의 광장 공지: 네이버폼(form.naver.com/response/3TJyRv59ERQ) — 네이버 로그인 필요, 경품 휴대폰 안내
    "korail-public-data-survey-2026": {
        "privacy": {"label": "연락처", "level": "contact", "login": True, "fields": ["연락처"]},
    },
    # 개인정보포털 설문(privacy.go.kr surveySeq=94) — 토스·온마이데이터 로그인 후 참여, 당첨 개별 안내
    "toss-onmydata-service-event-2026": {
        "privacy": {"label": "성명·연락처", "level": "contact", "login": True, "fields": ["성명", "연락처"]},
    },
    # 경상남도: 카카오톡 채널 추가 인증 캡처를 네이버폼으로 제출 (네이버 로그인 필요)
    "gyeongnam-kakao-channel-event-2026": {
        "privacy": {"label": "성명·연락처·캡처", "level": "wide", "login": True, "fields": ["성명", "연락처", "캡처 이미지"]},
    },
    # 부산경제진흥원: 네이버폼 투표 — 네이버 로그인 필요
    "bepa-best-project-vote-2026": {
        "privacy": {"label": "연락처", "level": "contact", "login": True, "fields": ["연락처"]},
    },
    # 던킨TV: 유튜브 구독·댓글만 (폼·개인정보 없음)
    "dunkin-tv-peanuts-comment-2026": {
        "privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []},
    },
    # 도시락통: 인스타그램 팔로우·댓글만 (폼·개인정보 없음, 당첨 개별 DM)
    "dosirak-esim-yearend-travel-2026": {
        "privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []},
    },
    # 고려사이버대: 인스타 팔로우 + 유튜브 시청 + 네이버폼 설문 (개별 문자 안내)
    "korea-cyber-univ-ai-video-2026": {
        "privacy": {"label": "연락처", "level": "contact", "login": True, "fields": ["연락처"]},
    },
    # KFE: 유튜브 구독 + 네이버폼 구독 인증샷 제출 + 게시물 댓글
    "kfe-youtube-subscribe-2026": {
        "privacy": {"label": "연락처·캡처", "level": "contact", "login": True, "fields": ["연락처", "캡처 이미지"]},
    },
    # 세라젬: 인스타 팔로우·좋아요 + 개인 계정에 반려동물 사진 업로드 + '참여 완료' 댓글
    "ceragem-pet-contest-2026": {
        "privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []},
    },
    # 손에 잡히는 경제: 유튜브 댓글 + 네이버폼 참여 인증 신청
    "coffeetime-b-comment-event-2026": {
        "privacy": {"label": "연락처", "level": "contact", "login": True, "fields": ["연락처"]},
    },
    # 국가교육위원회: 인스타그램 댓글에 학생·청소년 태그만
    "nec-youth-panel-comment-2026": {
        "privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []},
    },
    # 먼치극장: 유튜브 댓글·좋아요 + QR 참여 신청서 제출
    "munchi-theater-cheer-comment-2026": {
        "privacy": {"label": "연락처", "level": "contact", "login": True, "fields": ["연락처"]},
    },
    # 사이버한국외대: 구글폼에 성함·휴대폰 번호·주소 입력(도서 배송), 구글 로그인 없음
    "cufs-reading-campaign-dec-book-2026": {
        "privacy": {"label": "성명·연락처·주소", "level": "wide", "login": False, "fields": ["성명", "연락처", "주소"]},
    },
    # 2026-12-21 18:02 회차 — 인스타그램 댓글 이벤트(별도 폼 없음, 로그인 계정)
    "gogibonyun-quiz-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "moel-yearend-mind-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "bomnaln-christmas-box-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "kidstv-merry-awards-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "winix-newyear-fortune-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "snailoflove-soul-earcuff-quiz-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "ishikawa-winter-theme-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "qmir-santa-charaki-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "gmarket-merry-gmas-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "quiznos-yearend-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "oliveyoung-dec-new-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "landmuseum-story-awards-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "deokhwa-xmas-menu-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "donchicken-newyear-wish-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "yopokki-xmas-emoji-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "hufs-eu-newyear-wish-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "pointand-cleansing-ladder-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    # 폼·연락처 제출형
    "ifez-santa-order-comment-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": True, "fields": ["성명", "연락처"]}},
    "gybook-anchoru-story-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": True, "fields": ["성명", "연락처"]}},
    "gybook-anchoru-field-vote-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": True, "fields": ["성명", "연락처"]}},
    "hira-2027-fortune-comment-2026": {"privacy": {"label": "연락처", "level": "contact", "login": True, "fields": ["연락처"]}},
    "at-kati-wish-comment-2026": {"privacy": {"label": "연락처", "level": "contact", "login": True, "fields": ["연락처"]}},
    "seogyeong-yearend-comment-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": True, "fields": ["성명", "연락처"]}},
    "gist-yearend-follow-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": True, "fields": ["성명", "연락처"]}},
    "yeongdeungpo-nh-quiz-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": True, "fields": ["성명", "연락처"]}},
    "kict-newyear-cheer-comment-2026": {"privacy": {"label": "연락처", "level": "contact", "login": True, "fields": ["연락처"]}},
    "ubora-tv-realestate-survey-2026": {"privacy": {"label": "연락처", "level": "contact", "login": True, "fields": ["연락처"]}},
    "kolon-open-benefit-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": True, "fields": ["성명", "연락처"]}},
    "korail-retail-100days-comment-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": True, "fields": ["성명", "연락처"]}},
    "jecheonmall-jjim-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": True, "fields": ["성명", "연락처"]}},
    # SNS·블로그 로그인 참여형(직접 입력 폼 없음)
    "daegu-seogu-yearend-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "kccglass-news-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "pyeongtaek-blog-neighbor-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "gyeryong-cut-vote-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "suhyup-insurance-dec-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "millie-happy-book-year-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "breadbarbershop-heart-cert-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "bebesup-50k-follow-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "wjthinkbig-insider-family-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "tlj-holiday-friend-tag-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "renlearn-emoji-quiz-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "busan-premium-outlet-wish-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "hyundai-2027-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "hyimmune-emoji-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "vinibebe-wordspread-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "shellnis-shabu-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "hanulim-children-book-vote-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "tourpass-camellia-hill-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "kaist-podkai-ep11-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "lottecastle-house-read-ep3-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "worldvision-life-talk-ep4-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "korea-campaign-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "gyeongbuk-education-sns-survey-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "yuhanclorox-yearend-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "nongshim-caprisun-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "handok-motors-bmw-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "cses-2027-society-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "cu-getcoffee-morning-type-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "travellazy-filial-travel-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "xiaomi-korea-photo-contest-vote-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "kmcc-yearend-follow-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "neurotx-willsleep-giveaway-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "hanacard-narasarang-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "forderhome-tree-quiz-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "gunsan-sns-survey-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "shinhanwall-newyear-wish-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "sisterann-holiday-open-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "sisacook-lucky-food-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "stridex-bubble-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "panasonic-toothbrush-timing-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "bodylab-newyear-wish-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "tacobell-xmas-friend-tag-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "hallife-2027-health-routine-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "armoe-kimchi-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "cuckoo-curation-dec-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "mico-app-recommend-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "aviation-museum-open-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "yuseong-oncheon-follow-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "osurnia-ear-campaign-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "dtro-priority-seat-event-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "central-job-center-award-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "qnix-christmas-monitor-quiz-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "daegu-concert-hall-sns-survey-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "gentri-ai-ad-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "nhis-ilsan-youtube-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "orion-snack-quiz-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "gs-thefresh-chlorella-strawberry-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "dongwon-spring-2027-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "klacc-christmas-leisure-plan-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    # 2026-12-22 00:02 회차 — GS25 히든이벤트 인스타그램 댓글(별도 폼 없음, 로그인 계정)
    "gs25-hidden-flavor-predict-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    # 2026-12-22 03:01 회차 — 신규 22건(인스타그램·유튜브·웹 이벤트, 별도 폼 없음)
    "gangwonland-betting-ep2-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "maisondgourmet-butter-review-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "skt-merry-tmas-galaxy-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "neurun-zombie-watch-running-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "onyou-etelie-perfume-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "komsa-winter-marine-safety-quiz-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "yeungnam-jigaksaeng-mv-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "nh-wallet-ep3-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "gs25-choco-hazelnut-hidden-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "longji-pore-set-follow-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "obsbot-yearend-face-story-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "hackers-japanese-xmas-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "sb-seafood-pasta-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "seouljangsu-homepage-renewal-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "wolmae-makgeolli-pick-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "rincl-ecolabel-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "obangdogam-newyear-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "dudup-cica-pad-quiz-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "ibk-support-ep6-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "duho-7000-follower-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "maeil-soymilk-routine-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "cmc-homepage-renewal-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    # 2026-12-22: 구글폼 만족도 조사 — 응답 제출 시 연락처 입력
    "hot2seoul-sports-portal-survey-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}},
    # 2026-12-22 09:01 회차 신규 등재분 — 원문에서 확인한 개인정보 범위
    # 보건복지부 공지: 댓글 캡처 이미지를 구글 폼에 제출(구글 폼 로그인 필요)
    "kbiohealth-2027-wish-comment-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": True, "fields": ["성명", "연락처"]}},
    # 다정공감 공주 플랫폼 로그인 후 만족도 조사 참여(공주시 카카오스토리 공지)
    "gongju-gonggam-platform-survey-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    # 우주항공청: 정부 통합인증 또는 비회원 본인확인 로그인, 이름·휴대전화 번호 수집
    "kasa-homepage-survey-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": True, "fields": ["성명", "연락처"]}},
    # 서울시 엠보팅 정책투표 — 엠보팅 로그인 후 투표
    "seoul-creative-execution-vote-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    # 2026-12-22 10:01 회차 신규 등재분 — 원문에서 확인한 개인정보 범위
    # 서울시 엠보팅 100262: 약관·서울시민 서약 동의 + 휴대폰 문자 인증, 이름·연락처 입력(개인정보 수집·이용 및 제3자 제공 동의)
    "seoul-safecity-satisfaction-survey-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": True, "fields": ["성명", "연락처"]}},
    # 부천시 네이버 폼: 이름·연락처·주소 입력 + 개인정보 수집·이용 동의
    "bucheon-carbon-neutral-news-vote-2026": {"privacy": {"label": "성명·연락처·주소", "level": "wide", "login": True, "fields": ["성명", "연락처", "주소"]}},
    # 2026-12-22 12:01 회차 신규 등재분 — 인스타그램 댓글 이벤트(계정 로그인만, 별도 개인정보 입력 없음)
    "maisondgourmet-butter-reel-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    # 2026-12-22 21:51 회차 신규 등재분(이벤트하우스 21:48 신규 20건) — 상세 공고에서 확인한 개인정보 범위
    # 인스타그램 댓글·투표형(계정 로그인만)
    "osong-beauty-expo-slogan-vote-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "kpf-media-quiz-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "koroad-safety-rule-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "lotte-rentalcar-santa-hidden-car-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    # 유튜브 댓글·구독형(계정 로그인만)
    "climate-now-audiobook-poem-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "hankooktire-youtube-quiz-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "yangju-winter-story-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "baemin-youtube-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    # 폼·설문 제출형(성명·연락처 입력 + 계정 로그인)
    "fire-agency-safety-facility-photo-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": True, "fields": ["성명", "연락처"]}},
    "sandbox-kr-video-comment-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": True, "fields": ["성명", "연락처"]}},
    "gkl-santa-gift-count-quiz-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": True, "fields": ["성명", "연락처"]}},
    "naju-policy-preference-survey-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": True, "fields": ["성명", "연락처"]}},
    "pocheon-kakao-channel-chicken-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": True, "fields": ["성명", "연락처"]}},
    "koipa-sns-satisfaction-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": True, "fields": ["성명", "연락처"]}},
    "kdhn-dasomi-quiz-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": True, "fields": ["성명", "연락처"]}},
    "innopolis-gwatse-comment-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": True, "fields": ["성명", "연락처"]}},
    "ebs-education-youth-council-comment-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": True, "fields": ["성명", "연락처"]}},
    "seohae-gu-cheer-comment-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": True, "fields": ["성명", "연락처"]}},
    "snuh-gangnam-youtube-comment-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": True, "fields": ["성명", "연락처"]}},
    # 청년몽땅정보통 신규가입 화면 캡처 + 구글폼 정보 제출
    "seoul-youth-mongddang-signup-2026": {"privacy": {"label": "성명·연락처·캡처", "level": "wide", "login": True, "fields": ["성명", "연락처", "캡처 이미지"]}},
    # 2026-12-23 00:01 회차 신규 등재분(한푼줍줍 12-22 신규 27건) — 공고에서 확인한 개인정보 범위
    # 인스타그램 댓글·퀴즈·유튜브 댓글형(계정 로그인만)
    "cheese-tree-yearend-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "mawang-balance-game-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "lotteworld-busan-cookie-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "kopo-christmas-sock-quiz-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "yogurtworld-strawberry-tiramisu-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "gs25-postbox-gift-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "mowoo-mungsumugang-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "haetae-washyaorong-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "hilton-gyeongju-yearend-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "venetus-yearend-plan-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "groundtech-santa-coffee-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "gaettongbae-chicken-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "malgeunmule-christmas-table-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "neurun-voicephishing-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "theedit-heartwarmer-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "koreareg-maze-event-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "fineinfo-data-squad-webgame-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "cheonan-museum-character-naming-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "naver-ai-bird-signup-2026": {"privacy": {"label": "네이버 로그인", "level": "login", "login": True, "fields": []}},
    "seoul-love-yearend-gift-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    # 소통24 로그인 후 투표·설문
    "mafra-agri-rnd-vote-2026": {"privacy": {"label": "소통24 로그인", "level": "login", "login": True, "fields": []}},
    "hira-audit-satisfaction-survey-2026": {"privacy": {"label": "소통24 로그인", "level": "login", "login": True, "fields": []}},
    # 폼·설문 제출형(성명·연락처 입력 + 계정 로그인)
    "gyeryong-2027-newyear-comment-2026": {"privacy": {"label": "성명·연락처·캡처", "level": "wide", "login": True, "fields": ["성명", "연락처", "캡처 이미지"]}},
    "knrad-cleanuri-friend-2026": {"privacy": {"label": "성명·연락처·캡처", "level": "wide", "login": True, "fields": ["성명", "연락처", "캡처 이미지"]}},
    "goodday-busan-christmasoda-2026": {"privacy": {"label": "성명·연락처(DM 안내)", "level": "contact", "login": True, "fields": ["성명", "연락처"]}},
    "mofa-sns-satisfaction-survey-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": True, "fields": ["성명", "연락처"]}},
    "nabo-fiscal-quiz-2026-12": {"privacy": {"label": "성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}},
    # 2026-12-23 14:00 회차 신규 등재분(이벤트하우스 323811~323815) — 공고에서 확인한 개인정보 범위
    "kaeri-sns-satisfaction-survey-2026": {"privacy": {"label": "성명·연락처·캡처", "level": "wide", "login": True, "fields": ["성명", "연락처", "캡처 이미지"]}},
    # KIEP 캡션: 중복 참여(휴대폰 번호 기준) 불가 → 네이버폼 설문 + 휴대전화번호
    "kiep-sns-satisfaction-survey-2026": {"privacy": {"label": "연락처", "level": "contact", "login": True, "fields": ["연락처"]}},
    "educoca-instagram-follow-2026": {"privacy": {"label": "성명·연락처·캡처", "level": "wide", "login": True, "fields": ["성명", "연락처", "캡처 이미지"]}},
    "hsad-fandom-video-comment-2026": {"privacy": {"label": "성명·연락처·캡처", "level": "wide", "login": True, "fields": ["성명", "연락처", "캡처 이미지"]}},
    "climate-now-lights-out-photo-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    # 2026-12-23 22:40 회차 신규 등재분(한푼줍줍 12-23 오후 신규 48건) — 공고에서 확인한 개인정보 범위
    "soop-streamer-share-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "gugak-chosung-quiz-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}},
    "yeongju-festival-vote-2026": {"privacy": {"label": "연락처", "level": "contact", "login": False, "fields": ["연락처"]}},
    "dmz-saengsaengnuri-newyear-quiz-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "eoneososeang-english-character-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "eungddeok-awards-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "shinhan-now-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "brita-winter-running-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "hyundai-jumpschool-benefit-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "latte-las-yeomju-meal-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "starfield-cheongju-visit-2027": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "shinil-appliance-awards-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "sk-impact-booster-cheer-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "franklin-christmas-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "kurly-yearend-menu-share-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "moef-2027-policy-quiz-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "geumsan-santa-gift-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "xoxo-hotdog-quiz-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "kolon-song-singer-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "pocheon-kakao-friend-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "aurora-world-dongji-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "nomadjinpet-christmas-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "gyeongjuworld-yearend-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "busan-english-g20-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "eosikbaekse-fish-quiz-2026": {"privacy": {"label": "네이버 로그인", "level": "login", "login": True, "fields": []}},
    "modetour-quiz-2026": {"privacy": {"label": "네이버 로그인", "level": "login", "login": True, "fields": []}},
    "modetour-brand-award-comment-2026": {"privacy": {"label": "네이버 로그인", "level": "login", "login": True, "fields": []}},
    "honggeum-insurance-praise-comment-2027": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "officedepot-yearend-survey-2026": {"privacy": {"label": "네이버 로그인", "level": "login", "login": True, "fields": []}},
    "nps-webzine-reader-voice-2026": {"privacy": {"label": "성명·연락처·이메일", "level": "contact", "login": False, "fields": ["성명", "연락처", "이메일"]}},
    "brita-halfbath-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "simass-santa-memo-quiz-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "englishplus-christmas-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "cheonnyeon-moisture-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "jinju-satoori-quiz-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "jeongsanghun-skyline-luge-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "cuckoo-homeparty-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "vinoparadise-wine-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "mento-december-12ways-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "kyowon-kyogam-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "frebel-cubi-history-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "sparkplus-10th-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "duxmedy-holiday-friend-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "kbank-money-quiz-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "coway-lulu-bidet-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "nokian-tire-year-quiz-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "korea-garlic-hunt-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "visang-onlione-study-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "coast-mof-coastal-quiz-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}},
    "visit-gangwon-sns-survey-2026": {"privacy": {"label": "성명·연락처·이메일", "level": "contact", "login": False, "fields": ["성명", "연락처", "이메일"]}},
    "koem-edu-center-survey-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}},
    "ekr-webzine-quiz-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}},
    "kr-railway-ox-quiz-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}},
    "hangeul-museum-newsletter-quiz-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}},
    "hangeul-museum-monthly-scene-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}},
    "bworld-renewal-event-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}},
    "nia-onewindow-survey-2026": {"privacy": {"label": "성명·연락처·성별·연령대·직업", "level": "wide", "login": False, "fields": ["성명", "연락처", "성별", "연령대", "직업"]}},
    "mpm-recommend-first-sentence-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}},
    "gs25-hall-of-fame-naming-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "climate-council-newyear-pledge-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "cafe25-hugday-tag-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "shinhan-starbucks-festa-2026": {"privacy": {"label": "신한은행 앱 로그인", "level": "login", "login": True, "fields": []}},
    "seoul-model-taxpayer-survey-2027": {"privacy": {"label": "성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}},
    "mokpo-univ-hanbook-quiz-2027": {"privacy": {"label": "공고 참조", "level": "unknown", "login": False, "fields": []}},
    "visit-dubai-wishlist-2027": {"privacy": {"label": "네이버 로그인", "level": "login", "login": True, "fields": []}},
    "mof-busan-coastal-vote-2026": {"privacy": {"label": "국민생각함 로그인", "level": "login", "login": True, "fields": []}},
    "twosome-holiday-friendshot-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "krispykreme-letter-event-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "mpm-recommend-site-feedback-2027": {"privacy": {"label": "네이버 로그인", "level": "login", "login": True, "fields": []}},
    "austria-tourism-biscuit-quiz-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "goodnite-nightshift-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "seveneleven-xmas-chicken-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "forest-healing-xmas-wish-comment-2026": {"privacy": {"label": "인스타그램 아이디·연락처", "level": "contact", "login": True, "fields": ["인스타그램 아이디", "연락처"]}},
    "sisterann-santa-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "ibk-xmas-wish-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "parkmoonchi-29cm-yearend-comment-2026": {"privacy": {"label": "유튜브 로그인", "level": "login", "login": True, "fields": []}},
    "ggm-maru-content-share-2026": {"privacy": {"label": "공유 인증 제출", "level": "login", "login": True, "fields": []}},
    "kwater-sns-survey-2026": {"privacy": {"label": "성명·연락처·캡처", "level": "wide", "login": False, "fields": ["성명", "연락처", "캡처 이미지"]}},
    "befm-lcc-busan-comment-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}},
    "gwangmyeong-bike-survey-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}},
    "jikstech-mbn-design-quiz-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}},
    "jayworks-yearend-share-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "panasonic-goodbye2026-comment-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}},
    "galax-follow-event2-2026": {"privacy": {"label": "성명·연락처·캡처", "level": "wide", "login": False, "fields": ["성명", "연락처", "캡처 이미지"]}},
    "mois-innovation-review-vote-2026": {"privacy": {"label": "소통24 로그인", "level": "login", "login": True, "fields": []}},
    # 페리카나 크리스마스 양념 vs 후라이드 댓글 이벤트 — 페리카나치킨 4만
    "pelicana-xmas-chicken-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우+댓글 1개"}},
    # 광안천지식당 새해 첫 끼 메뉴 고르기 이벤트 — 배달의민족 상품권 2만원
    "gwangan-chunji-newyear-menu-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    # 오늘의산지 연말 특별 팔로우 이벤트 — 메가커피 아메리카노 (50명)
    "today-area-yearend-follow-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우+댓글"}},
    # 하나투어 "우리 언제 갈까?" 말로만 했던 여행지 댓글 이벤트 — 메가M
    "hanatour-where-shall-we-go-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우+댓글"}},
    # 이사부크루즈 공식 인스타그램 연말 팔로우 EVENT — 올리브영 모바일 
    "isabu-cruise-yearend-follow-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우+댓글"}},
    # aT atstory EP.39 크리스마스? 기대 안돼! 댓글 이벤트 — 
    "atstory-ep39-xmas-plan-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우+댓글"}},
    # KT 모두의 AI 이음큐브 퀴즈 댓글 이벤트 — CU 모바일상품권 3만원
    "kt-ieumcube-quiz-cu-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·퀴즈 댓글"}},
    # 대한민국 산림청 크리스마스 이벤트 연말 계획 댓글 — 커피 기프티콘 (2
    "forest-service-xmas-plan-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우+댓글"}},
    # 프렐린 연말 선물하고 싶은 겨울 아우터 댓글 이벤트 — 배스킨라빈스 1만
    "prelin-winter-outer-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·친구 태그 댓글"}},
    # 한국자산관리공사 키우미 리메리크리스마스 댓글 이벤트 — 크리스피크림 도넛
    "kamco-kiwoomi-xmas-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·친구 태그 댓글"}},
    # 예가람저축은행 2027 핑크스파이더스 응원 댓글 이벤트 — 홍콩반점 짜장
    "yegaram-spiders-cheer-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·친구 태그 댓글"}},
    # 파주 프리미엄아울렛 크리스마스 댓글 이벤트 — 신세계상품권 5천원권 (1
    "premiumoutlets-paju-santa-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·친구 태그"}},
    # 2026 메디잡 고객만족도 조사 — 네이버페이 포인트 5,000원 (10
    "medijob-satisfaction-survey-2026": {"privacy": {"label": "메디잡 회원 정보", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "회원 로그인 후 설문"}},
    # 서울문화재단 올해의 스파크(SPAC) 어땠나요? 설문 이벤트 — 추첨 상
    "seoul-foundation-spac-survey-2026": {"privacy": {"label": "로그인 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "로그인 후 설문"}},
    # NRC TV 우문연답 Ep.11 배터리 패권 댓글 이벤트 — 네이버페이 
    "nrc-tv-ep11-comment-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "유튜브 댓글+폼 인증"}},
    # 백일독서 유튜브 구독 이벤트 — 메가커피 핫초코 기프티콘 (10명)
    "baekil-reading-hotchoco-2026": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "구독+댓글"}},
    # KAIST Epilogue: 2026 댓글 이벤트 — 베스킨라빈스 싱글킹
    "kaist-epilogue-2026-comment": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "구독·좋아요·댓글"}},
    # 인생주막 연말 사연 노래 제작 선물 이벤트 — 맞춤 제작 노래 + 투썸 
    "insaeng-jumak-yearend-story-2026": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "유튜브 댓글"}},
    # 무림페이퍼 제7회 KOREAN CUP 종이비행기대회 가족 추억 댓글 이벤
    "murim-paper-family-page-2026": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "유튜브 댓글"}},
    # 에스원 대체자 영상 시리즈 6화 공개 이벤트 — 투썸 스트로베리 초콜릿 
    "s1-corporation-alterego-ep6-2026": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "영상 댓글+좋아요"}},
    # 한국건설기술연구원 KICT 무비톡 재난영화 댓글·설문 이벤트 — 백화점 
    "kict-movietalk-disaster-2026": {"privacy": {"label": "성명·연락처·캡처", "level": "wide", "login": False, "fields": ["성명", "연락처", "캡처 이미지"]}, "difficulty": {"level": "normal", "label": "보통", "note": "댓글+설문+캡처"}},
    # 보이소 TV 12월 영상 댓글 이벤트 — 메가커피 아메리카노 (총 200
    "boiso-tv-fairytale-comment-2026": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "유튜브 댓글"}},
    # 틈새줍줍 첫 구독자 이벤트 — 커피 기프티콘 (3명)
    "teumsae-jupjup-first-subscriber-2026": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "구독·좋아요·댓글"}},
    # 장수돌침대 2026 고생한 나에게 별 다섯개 리뷰 이벤트 — 편의점·네이
    "jangsoodol-bed-review-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우 2곳+리뷰 인증"}},
    # 제주현대미술관 이거 내 이모지야 댓글 이벤트 — 다이소 5천원 상품권 (
    "jeju-moca-emoji-comment-2026": {"privacy": {"label": "페이스북 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "페이스북 팔로우·좋아요·댓글"}},
    # 린나이몰 카톡 친구 맺고 연말 선물 받자 — 올리브영 모바일 상품권 5천
    "rinnaimall-kakao-friend-2026": {"privacy": {"label": "성명·연락처·캡처", "level": "wide", "login": False, "fields": ["성명", "연락처", "캡처 이미지"]}, "difficulty": {"level": "normal", "label": "보통", "note": "카톡 채널+캡처+폼"}},
    # 고용노동부 고드래곤 연말 이벤트 — 메가MGC커피 핫초코 (5명)
    "moel-godragon-yearend-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우+정책 댓글"}},
    # 멕시카나 절대 몰래 먹을 수 없는 치킨 퀴즈 이벤트 — 고추화삭 e쿠폰 
    "mexicana-chicken-quiz-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·리포스트·태그·정답"}},
    # CU 라즈베리머랭롤 출시 맛 제안 댓글 이벤트 — CU 5천원권 (10명
    "cu-raspberry-meringue-roll-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "댓글 1개"}},
    # SK텔레콤 에이닷올 한마디 댓글 이벤트 — CGV 1만원권 (20명)
    "skt-adotall-oneword-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "댓글 1개"}},
    # LG유플러스 착한 어른 찾기 크리스마스 댓글 이벤트 — 바디세트 등 (2
    "lgu-plus-kind-adult-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "댓글 1개"}},
    # 무신사 스탠다드 리커버리 홀리데이 에디션 댓글 이벤트 — 리커버리 웨어 
    "musinsa-standard-recovery-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "댓글 1개"}},
    # GS25 연말 홈파티 메이트 모집 댓글 이벤트 — GS25 모바일상품권 
    "gs25-homeparty-mate-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "댓글·친구 태그"}},
    # 세븐일레븐 길리안 초코케이크 친구 태그 댓글 이벤트 — 세븐일레븐 1만원
    "seveneleven-guylian-cake-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "댓글·친구 태그"}},
    # 냅냅 타임딜 희망상품 댓글 이벤트 — 투썸플레이스 아이스 아메리카노 R 
    "naepnaep-timedeal-coffee-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우+댓글"}},
    # 한국여성경제인협회 SHEO 영상 감상평 이벤트 — 네이버페이 5천원 상품
    "kwef-sheo-video-review-2026": {"privacy": {"label": "성명·연락처·캡처", "level": "wide", "login": False, "fields": ["성명", "연락처", "캡처 이미지"]}, "difficulty": {"level": "normal", "label": "보통", "note": "구독·댓글·캡처 제출"}},
    # 2026 경남관광 AI 콘텐츠 공모전 투표 이벤트 — 아마존 기프트카드 
    "gyeongnam-ai-content-vote-2026": {"privacy": {"label": "페이스북 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "페이스북 투표"}},
    # 빅이슈코리아 국립국악관현악단 2027 신년음악회 관람권 이벤트 — 1인 2매 (5명)
    "bigissue-kukak-2027-newyear-concert-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·댓글·스토리 공유"}},
    # 노스페이스에디션 간직할 물건 댓글 이벤트 — 경량 아우터 (1명)·커피쿠폰 3만원권 (5명)
    "northface-edition-keep-item-comment-2026": {"privacy": {"label": "네이버 블로그 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "블로그 이웃·댓글"}},    "hy-merry-qucurimas-comment-2026": {"privacy": {'label': '인스타그램 계정', 'level': 'login', 'login': True, 'fields': []}, "difficulty": {'level': 'easy', 'label': '쉬움', 'note': '팔로우·좋아요·댓글'}},
    "cu-fried-udon-topping-comment-2026": {"privacy": {'label': '인스타그램 계정', 'level': 'login', 'login': True, 'fields': []}, "difficulty": {'level': 'easy', 'label': '쉬움', 'note': '팔로우·댓글 1개'}},
    "ssg-strawberry-gift-comment-2026": {"privacy": {'label': '인스타그램 계정', 'level': 'login', 'login': True, 'fields': []}, "difficulty": {'level': 'easy', 'label': '쉬움', 'note': '팔로우·댓글 1개'}},
    "momstouch-achievement-comment-2026": {"privacy": {'label': '인스타그램 계정', 'level': 'login', 'login': True, 'fields': []}, "difficulty": {'level': 'easy', 'label': '쉬움', 'note': '팔로우·좋아요·댓글'}},
    "mfds-webdrama-oneday-comment-2026": {"privacy": {'label': '성명·연락처·캡처', 'level': 'wide', 'login': False, 'fields': ['성명', '연락처', '캡처 이미지']}, "difficulty": {'level': 'normal', 'label': '보통', 'note': '유튜브 댓글·폼 제출'}},
    "nobrandkorea-xmas-worry-comment-2026": {"privacy": {'label': '인스타그램 계정', 'level': 'login', 'login': True, 'fields': []}, "difficulty": {'level': 'easy', 'label': '쉬움', 'note': '팔로우·친구 태그 댓글'}},
    "makinoya-xmas-together-tag-2026": {"privacy": {'label': '인스타그램 계정', 'level': 'login', 'login': True, 'fields': []}, "difficulty": {'level': 'easy', 'label': '쉬움', 'note': '팔로우·친구 태그 댓글'}},
    "neca-shimcheong-quiz-2026": {"privacy": {'label': '네이버 블로그 계정', 'level': 'login', 'login': True, 'fields': []}, "difficulty": {'level': 'normal', 'label': '보통', 'note': '영상 시청·퀴즈 댓글'}},
    "koreg-yunsubin-ep3-comment-2026": {"privacy": {'label': '네이버 블로그 계정', 'level': 'login', 'login': True, 'fields': []}, "difficulty": {'level': 'easy', 'label': '쉬움', 'note': '블로그 댓글'}},
    "befm-kimjohan-ep5-comment-2026": {"privacy": {'label': '유튜브 계정', 'level': 'login', 'login': True, 'fields': []}, "difficulty": {'level': 'easy', 'label': '쉬움', 'note': '구독·댓글'}},
    "golfdad-ep104-comment-2026": {"privacy": {'label': '유튜브 계정', 'level': 'login', 'login': True, 'fields': []}, "difficulty": {'level': 'easy', 'label': '쉬움', 'note': '구독·좋아요·댓글'}},
    "befm-busan-coastline-comment-2026": {"privacy": {'label': '유튜브 계정', 'level': 'login', 'login': True, 'fields': []}, "difficulty": {'level': 'easy', 'label': '쉬움', 'note': '유튜브 댓글'}},
    "bonghwa-santamarket-subs-2026": {"privacy": {'label': '유튜브 계정', 'level': 'login', 'login': True, 'fields': []}, "difficulty": {'level': 'normal', 'label': '보통', 'note': '구독·댓글·폼 제출'}},
    "keci-jinsu-date-quiz-2026": {"privacy": {'label': '성명·연락처·캡처', 'level': 'wide', 'login': False, 'fields': ['성명', '연락처', '캡처 이미지']}, "difficulty": {'level': 'normal', 'label': '보통', 'note': '구독·좋아요·사진 인증'}},
    "imuri-am87-5haengsi-2026": {"privacy": {'label': '유튜브 계정', 'level': 'login', 'login': True, 'fields': []}, "difficulty": {'level': 'normal', 'label': '보통', 'note': '5행시 댓글'}},
    "imuri-am87-asmr-comment-2026": {"privacy": {'label': '유튜브 계정', 'level': 'login', 'login': True, 'fields': []}, "difficulty": {'level': 'normal', 'label': '보통', 'note': '구독·댓글'}},
    "alzza-memory-ssd-xmas-2026": {"privacy": {'label': '유튜브 계정', 'level': 'login', 'login': True, 'fields': []}, "difficulty": {'level': 'normal', 'label': '보통', 'note': '댓글 확인·응모'}},
    "cj-lifesapiens-ep7-comment-2026": {"privacy": {'label': '유튜브 계정', 'level': 'login', 'login': True, 'fields': []}, "difficulty": {'level': 'easy', 'label': '쉬움', 'note': '구독·댓글'}},
    "nipa-insight-tree-quiz-2026": {"privacy": {'label': '성명·연락처·캡처', 'level': 'wide', 'login': False, 'fields': ['성명', '연락처', '캡처 이미지']}, "difficulty": {'level': 'normal', 'label': '보통', 'note': '이웃추가·비밀댓글·폼 제출'}},
    "scnu-youth-culture-space-survey-2026": {"privacy": {'label': '성명·연락처', 'level': 'contact', 'login': False, 'fields': ['성명', '연락처']}, "difficulty": {'level': 'normal', 'label': '보통', 'note': '설문 응답'}},
    "kogas-gas-xx-quiz-2026": {"privacy": {'label': '네이버 블로그 계정', 'level': 'login', 'login': True, 'fields': []}, "difficulty": {'level': 'easy', 'label': '쉬움', 'note': '퀴즈·네이버폼 제출'}},
    "yuhan-psychology-program-2026": {"privacy": {'label': '네이버 블로그 계정', 'level': 'login', 'login': True, 'fields': []}, "difficulty": {'level': 'normal', 'label': '보통', 'note': '블로그 참여'}},
    "bhc-yangnyeomking-tree-story-2026": {"privacy": {'label': '인스타그램 계정', 'level': 'login', 'login': True, 'fields': []}, "difficulty": {'level': 'normal', 'label': '보통', 'note': '팔로우·스토리 공유'}},
    "ibk-ione-bank-cert-comment-2026": {"privacy": {'label': '인스타그램 계정', 'level': 'login', 'login': True, 'fields': []}, "difficulty": {'level': 'easy', 'label': '쉬움', 'note': '팔로우·친구 태그 댓글'}},
    "stonemusic-yearend-gift-2026": {"privacy": {'label': '성명·연락처·캡처', 'level': 'wide', 'login': False, 'fields': ['성명', '연락처', '캡처 이미지']}, "difficulty": {'level': 'normal', 'label': '보통', 'note': '팔로우·사진 인증·폼 제출'}},
    "jamsilsamsung-eye-christmas-comment-2026": {"privacy": {'label': '유튜브 계정', 'level': 'login', 'login': True, 'fields': []}, "difficulty": {'level': 'easy', 'label': '쉬움', 'note': '유튜브 댓글'}},
    "hanandul-chicken-winter-festa-2026": {"privacy": {'label': '카카오톡 계정', 'level': 'login', 'login': True, 'fields': []}, "difficulty": {'level': 'normal', 'label': '보통', 'note': '카카오 채널 추가·폼 작성'}},
    "nrich-yt-30k-subs-event-2026": {"privacy": {'label': '성명·연락처·캡처', 'level': 'wide', 'login': False, 'fields': ['성명', '연락처', '캡처 이미지']}, "difficulty": {'level': 'normal', 'label': '보통', 'note': '구독·댓글·폼 제출'}},
    "db-mini-cancer-balancegame-2026": {"privacy": {'label': '성명·연락처', 'level': 'contact', 'login': False, 'fields': ['성명', '연락처']}, "difficulty": {'level': 'easy', 'label': '쉬움', 'note': '밸런스게임 5문항'}},
    "heritage-care-pair-quiz-2026": {"privacy": {'label': '네이버 블로그 계정', 'level': 'login', 'login': True, 'fields': []}, "difficulty": {'level': 'easy', 'label': '쉬움', 'note': '이웃추가·댓글 정답'}},
    "bella-toeic-ets-book-giveaway-2026": {"privacy": {'label': '인스타그램 계정', 'level': 'login', 'login': True, 'fields': []}, "difficulty": {'level': 'easy', 'label': '쉬움', 'note': '팔로우·댓글 1개'}},
    "eh323923-gift-2026": {"privacy": {"label": "네이버 블로그 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "설문·투표 참여"}},
    "eh323924-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "eh323925-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "퀴즈 정답·댓글"}},
    "eh323929-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "eh323931-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "eh323932-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "eh323933-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "eh323935-gift-2026": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "구독·댓글"}},
    "eh323938-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "eh323940-gift-2026": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "구독·댓글"}},
    "eh323941-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "eh323943-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "퀴즈 정답·댓글"}},
    "eh323944-gift-2026": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "구독·댓글"}},
    "eh323945-gift-2026": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "구독·댓글"}},
    "eh323946-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "eh323948-gift-2026": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "구독·댓글"}},
    "eh323949-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "퀴즈 정답·댓글"}},
    "eh323950-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "eh323951-gift-2026": {"privacy": {"label": "공고 참조", "level": "unknown", "login": False, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "퀴즈 정답·댓글"}},
    "eh323953-gift-2026": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "구독·댓글"}},
    "eh323956-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "댓글 참여"}},
    "eh323957-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "댓글 참여"}},
    "eh323959-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "eh323960-gift-2026": {"privacy": {"label": "네이버 블로그 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "단순응모"}},
    "eh323961-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "eh323962-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "퀴즈 정답·댓글"}},
    "eh323964-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "eh323965-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "eh323966-gift-2026": {"privacy": {"label": "공고 참조", "level": "unknown", "login": False, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "퀴즈 정답·댓글"}},
    "eh323968-gift-2026": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "구독·댓글"}},
    "eh323969-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "eh323971-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "퀴즈 정답·댓글"}},
    "eh323972-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "설문·투표 참여"}},
    "eh323973-gift-2026": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "구독·댓글"}},
    "eh323974-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "eh323976-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "eh323977-gift-2026": {"privacy": {"label": "공고 참조", "level": "unknown", "login": False, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "단순응모"}},
    "eh323978-gift-2026": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "구독·댓글"}},
    "eh323980-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "퀴즈 정답·댓글"}},
    "eh323981-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "eh323982-gift-2026": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "구독·댓글"}},
    "eh323986-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "설문·투표 참여"}},
    "eh323987-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "eh323990-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "설문·투표 참여"}},
    "eh323991-gift-2026": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "구독·댓글"}},
    "eh323992-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "퀴즈 정답·댓글"}},
    "eh323993-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "단순응모"}},
    "eh323997-gift-2026": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "구독·댓글"}},
    "eh323998-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "단순응모"}},
    "eh324000-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "eh324001-gift-2026": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "구독·댓글"}},
    "eh324002-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "소문내기·태그"}},
    "eh324003-gift-2026": {"privacy": {"label": "공고 참조", "level": "unknown", "login": False, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "설문·투표 참여"}},
    "eh324004-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "소문내기·태그"}},
    "eh324005-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "퀴즈 정답·댓글"}},
    "eh324007-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "설문·투표 참여"}},
    "eh324008-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "eh324009-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "퀴즈 정답·댓글"}},
    "eh324011-gift-2026": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "구독·댓글"}},
    "eh324013-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "퀴즈 정답·댓글"}},
    "eh324014-gift-2026": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "구독·댓글"}},
    "eh324015-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "퀴즈 정답·댓글"}},
    "eh324016-gift-2026": {"privacy": {"label": "공고 참조", "level": "unknown", "login": False, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "설문·투표 참여"}},
    "eh324017-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "eh324018-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "eh324019-gift-2026": {"privacy": {"label": "네이버 블로그 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "블로그 댓글"}},
    "eh324021-gift-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "artisee-xmas-cake-developer-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "jadamchicken-xmas-greeting-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "fourpaws-ark-paw-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·이모지 댓글"}},
    "kakao-impact-senior-ai-goldenbell-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "dodalssu-santa-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "yuhan-univ-xmas-ox-quiz-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·퀴즈 댓글"}},
    "hyundaioutlets-songdo-hpoint-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "hyundaioutlets-jinglebells-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "seoul-library-writer-hiptalk-awards-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "설문·투표 참여"}},
    "hyehtaek-hanzang-survey-naverpay-2026": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "영상 확인·설문 응답"}},
    "hyehtaek-ai-lecture-coffee-2026": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "강의 수료·폼 제출"}},
    "kbank-walking-cash-comment-2026": {"privacy": {"label": "네이버 블로그 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "블로그 댓글"}},
    "redpeach-harudo-webtoon-comment-2026": {"privacy": {"label": "네이버 블로그 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "블로그 댓글"}},
    "hangame-newyork-chick-quiz-2026": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "영상 시청·퀴즈 댓글"}},
    "eugene-blog-awards-comment-2026": {"privacy": {"label": "네이버 블로그 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "공유·댓글"}},
    "gwangjusongjeong-station-xmas-share-2026": {"privacy": {"label": "네이버 블로그 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "공유"}},
    "sonypictures-jumanji-xmas-wish-comment-2026": {"privacy": {"label": "공고 참조", "level": "unknown", "login": False, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "댓글 참여"}},
    "busanport-record-quiz-2026": {"privacy": {"label": "공고 참조", "level": "unknown", "login": False, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·퀴즈 정답"}},
    "koreai815-winter-webzine-quiz-2026": {"privacy": {"label": "공고 참조", "level": "unknown", "login": False, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "웹진 읽기·퀴즈 응답"}},
    "skku-ai-usage-pilot-survey-2026": {"privacy": {"label": "공고 참조", "level": "unknown", "login": False, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "설문 응답"}},
    "hamotv-xmas-cake-comment-2026": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "구독·댓글·폼 제출"}},
    "pocheon-kakao-friend-chicken-2026": {"privacy": {"label": "카카오톡 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "카카오 채널 추가·폼 제출"}},
    "emart24-roll-cake-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "hubase-yakguk-infocommerce-quiz-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·퀴즈 댓글"}},
    "airgokr-2026-resolution-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "oliveyoung-december-olive-day-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "이모지 댓글"}},
    "yoontile-quiz-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·퀴즈 댓글"}},
    "allerman-bed-frame-quiz-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·퀴즈 댓글"}},
    "jmw-xmas-wish-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·스토리 공유·댓글"}},
    "cardgorilla-2027-wish-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "busan-english-ep6-comment-2026": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "구독·댓글"}},
    "at-weekly-grocery-quiz-2026": {"privacy": {"label": "네이버 블로그 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "블로그 댓글"}},
    "hansol-books-letter113-quiz-2026": {"privacy": {"label": "네이버 블로그 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "퀴즈 응답"}},
    "hansol-books-letter111-quiz-2026": {"privacy": {"label": "네이버 블로그 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "퀴즈 응답"}},
    "hadi-lenovo-ideapad-subscriber-2026": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "구독·댓글"}},
    "kofs-drugfree-satisfaction-survey-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "설문 응답"}},
    "uljin-marinescience-sns-survey-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·설문·댓글"}},
    "visitgangwon-sns-survey-2026": {"privacy": {"label": "네이버 로그인", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "설문 응답"}},
    "komacon-sns-survey-2026": {"privacy": {"label": "네이버 로그인", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "설문 응답"}},
    "museumfoundation-site-survey-2026": {"privacy": {"label": "네이버 로그인", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "설문 응답"}},
    "mariababy-satisfaction-survey-2026": {"privacy": {"label": "공고 참조", "level": "unknown", "login": False, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "설문 응답"}},
    "airportrailroad-job-film-comment-2026": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "구독·댓글·폼 제출"}},
    "seocheon-snow-character-quiz-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·퀴즈 댓글·캡처 제출"}},
    "kindoh-wish-tree-event-2026": {"privacy": {"label": "공고 참조", "level": "unknown", "login": False, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "소원트리 등록"}},
    "mcee-climate-pledge-cert-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "인증 게시"}},
    "kali-govtask-survey-2026": {"privacy": {"label": "공고 참조", "level": "unknown", "login": False, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "설문 응답"}},
    "dayu-insta-follow-event-2026": {"privacy": {"label": "로그인·캡처", "level": "login", "login": True, "fields": ["인스타 아이디", "캡처 이미지"]}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·캡처 제출"}},
    "tandy-wish-coffee-2026": {"privacy": {"label": "공고 참조", "level": "unknown", "login": False, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "게시판 댓글"}},
    "gb-boisotv-december-comment-2026": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "유튜브 댓글"}},
    "flashh-one-line-coffee-2026": {"privacy": {"label": "공고 참조", "level": "unknown", "login": False, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "한 줄 기록"}},
    "compose-baengshow-bucketlist-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "quiznos-santa-sandwich-game-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·게임·댓글"}},
    "ibk-moneytoring-heating-tip-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "ttobongee-doomstay-hero-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "sono-snolleo-travel-vote-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "desian-yearend-ending-test-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·테스트·댓글"}},
    "hug-vision-survey-2026": {"privacy": {"label": "인스타그램 아이디", "level": "login", "login": True, "fields": ["인스타그램 아이디"]}, "difficulty": {"level": "normal", "label": "보통", "note": "설문 14문항"}},
    "porkvalley-poki-foodlist-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·친구 태그·댓글"}},
    "gomesquare-one-pick-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글·친구 태그"}},
    "pizzaschool-carbonara-loins-ham-quiz-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·퀴즈 댓글·친구 태그"}},
    "hollys-10layer-choco-chapssal-share-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "공유·댓글"}},
    "sportsmuseum-ability-exam-ep4-2026": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "유튜브 구독·댓글·네이버폼"}},
    "korean-sports-council-nosports-survey-2026": {"privacy": {"label": "네이버 로그인", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "네이버폼 설문"}},
    "ikcc-eyetest-quiz-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·친구 태그·댓글"}},
    "ncip-newsletter-dec-quiz-2026": {"privacy": {"label": "공고 참조", "level": "unknown", "login": False, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "퀴즈·폼 제출"}},
    "gei-christmas-hidden-letter-quiz-2026": {"privacy": {"label": "공고 참조", "level": "unknown", "login": False, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "kiet-ksmr-jaeum-quiz-2026": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "유튜브 구독·퀴즈·구글폼"}},
    "hansol-books-letter115-quiz-2026": {"privacy": {"label": "네이버 로그인", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "설문"}},
    "hansol-books-letter117-quiz-2026": {"privacy": {"label": "네이버 로그인", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "설문"}},
    # 2026-12-26 09:30 회차 신규 35건
    "yunbonggil-return-welcome-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "samsungwelstory-dessert-yearend-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "hanains-winter-health-tip-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "hansalim-goyangpaju-newyear-wish-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글·DM 버튼"}},
    "topmart-seowon-santa-basket-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "bankit-veteran-wish-blank-quiz-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·퀴즈 댓글"}},
    "korea-ocean-favorite-content-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "kocca-sns-satisfaction-survey-2026": {"privacy": {"label": "연락처", "level": "contact", "login": False, "fields": ["연락처"]}, "difficulty": {"level": "easy", "label": "쉬움", "note": "인스타그램 팔로우·네이버폼 설문"}},
    "bucheon-christmas-wish-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "dapa-yearend-thanks-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "nhis-sns-satisfaction-survey-2026": {"privacy": {"label": "인스타그램 계정·캡처", "level": "login", "login": True, "fields": ["캡처 이미지"]}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·캡처·설문"}},
    "educoca-instagram-follow-event-2026": {"privacy": {"label": "인스타그램 계정·캡처", "level": "login", "login": True, "fields": ["캡처 이미지"]}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·캡처·폼 제출"}},
    "ncrc-youtube-cheer-comment-2026": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "유튜브 구독·댓글"}},
    "kei-yearend-03-safety-goods-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·좋아요·아이디어 댓글"}},
    "andong-chajeonnori-quiz-2026": {"privacy": {"label": "네이버 로그인", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·좋아요·댓글·네이버폼"}},
    "seongnam-disability-family-word-quiz-2026": {"privacy": {"label": "공고 참조", "level": "unknown", "login": False, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "퀴즈 5문제·정답 제출"}},
    "suwon-ai-saebitbot-survey-2026": {"privacy": {"label": "공고 참조", "level": "unknown", "login": False, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "새빛봇 질문·설문 제출·회원가입"}},
    "ebs-customer-satisfaction-survey-2026": {"privacy": {"label": "EBS 회원 로그인", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "EBS 로그인·설문"}},
    "yongin-homepage-satisfaction-survey-2026": {"privacy": {"label": "용인시 회원 로그인·성명·연락처", "level": "contact", "login": True, "fields": ["성명", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "용인시 로그인·설문 10문항"}},
    "ggcf-sns-satisfaction-survey-2026": {"privacy": {"label": "구글 로그인·성명·연락처", "level": "contact", "login": True, "fields": ["성명", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "구글 로그인·구글폼 설문"}},
    "koem-boryeong-bada-comment-2026": {"privacy": {"label": "네이버 로그인", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·댓글·네이버폼"}},
    "kali-small-facility-survey-2026": {"privacy": {"label": "공고 참조", "level": "unknown", "login": False, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "설문조사"}},
    "kati-agency-awareness-survey-2026": {"privacy": {"label": "공고 참조", "level": "unknown", "login": False, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "설문조사"}},
    "gumi-police-security-survey-2026": {"privacy": {"label": "공고 참조", "level": "unknown", "login": False, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "설문조사"}},
    "namhae-rainbow-observatory-name-contest-2026": {"privacy": {"label": "공고 참조", "level": "unknown", "login": False, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "명칭 공모"}},
    "huggies-christmas-delivery-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "kfcc-deposit-token-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "kogas-gas-is-quiz-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·퀴즈 댓글"}},
    "anyang-council-video-cheer-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "ibk-christmas-santa-wish-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "hansol-books-letter127-2026": {"privacy": {"label": "네이버 로그인", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "다른그림찾기·신청"}},
    "aurora-peppapig-english-quiz-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·퀴즈 댓글"}},
    "coupang-christmas-spot-diff-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·퀴즈 댓글"}},
    "samlip-hobang-master-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "gateman-christmas-wish-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "binggrae-softlab-hidden-butter-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·퀴즈 댓글"}},
    "gmarket-yearend-grocery-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "namuh-yearend-type-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "zeekr-navigation-destination-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "popcornprism-yearend-thanks2-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글·리포스트"}},
    "pureal-daily-award-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "trouve-furniture-bestseller-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "sobang-fire-safety-facility-cert-2026": {"privacy": {"label": "인스타그램 계정·인증 사진", "level": "login", "login": True, "fields": ["인증 사진"]}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·시설 사진 인증·폼 제출"}},
    "sol-etf-aidc-connectivity-quiz-2026": {"privacy": {"label": "네이버 로그인", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "네이버 로그인 후 퀴즈 폼 제출"}},
    "ktc-kakao-friend-event-2026": {"privacy": {"label": "카카오톡 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "카카오톡 채널 친구 추가"}},
    "gjkimkoo-history-quiz-2026": {"privacy": {"label": "연락처", "level": "contact", "login": False, "fields": ["연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "3문항 퀴즈·보안문자 입력"}},
    "korea-zinc-christmas-message-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·지인 태그·댓글"}},
    "jimbori-goodbye-2026-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·스토리 업로드·댓글"}},
    "indep-hall-webzine-quiz-2026": {"privacy": {"label": "공고 참조", "level": "unknown", "login": False, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "웹진 퀴즈 3문항"}},
    "hansol-books-letter128-2026": {"privacy": {"label": "네이버 로그인", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "설문·신청"}},
    "dimo-santa-slogan-2026": {"privacy": {"label": "네이버폼·캡처 제출", "level": "login", "login": True, "fields": ["캡처 이미지"]}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·슬로건 댓글·캡처 폼 제출"}},
    # 2026-12-26 19:00 회차 신규 29건
    "miraeasset-tiger-etf-blank-quiz-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·빈칸 퀴즈 댓글"}},
    "hopperoptics-december-chosung-quiz-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·퀴즈 댓글"}},
    "baseus-car-seat-quiz-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·퀴즈 댓글"}},
    "grainon-yearend-awards-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "kitchenart-newyear-wish-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "moksu-furniture-december-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "nintree-rokaus-santa-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "ncrc-children-day-blank-quiz-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·퀴즈 댓글"}},
    "conex-korea-2027-channel-event-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "breadbarbershop-wilke-newjob-quiz-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "게시물 좋아요·퀴즈 댓글"}},
    "almondbreeze-2026-ab-awards-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "idealhanstore-starbucks-extra-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "denserti-homepage-visit-cert-2026": {"privacy": {"label": "인스타그램 계정·인증 사진", "level": "login", "login": True, "fields": ["인증 사진"]}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·홈페이지 캡처·피드 게시·댓글"}},
    "gs25-hugday-cafe25-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·지인 태그·댓글"}},
    "makinochaya-christmas-tag-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·지인 태그·댓글"}},
    "bizppurio-customer-survey-2026": {"privacy": {"label": "공고 참조", "level": "unknown", "login": False, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "설문 응답"}},
    "sen-edu-basic-education-campaign-2026": {"privacy": {"label": "공고 참조", "level": "unknown", "login": False, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "캠페인 페이지 참여"}},
    "kori-nuclear-blog-comment-2026": {"privacy": {"label": "네이버 로그인", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "블로그 이웃추가·댓글"}},
    "fansnco-nanana-thanks-event-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "hanjintravel-santa-giftbag-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·카드 짝 맞추기·코드 응모"}},
    "kakaomap-bus-subway-event-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "인스타그램 참여"}},
    "moduar-ar-christmas-quiz-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "인스타그램 퀴즈 정답"}},
    "anua-movie-ticket-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "twosome-2026-recap-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "kind-haein-message-event-2026": {"privacy": {"label": "네이버 로그인", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·댓글·네이버폼 제출"}},
    "klid-chosung-quiz-2027": {"privacy": {"label": "공고 참조", "level": "unknown", "login": False, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "웹진 읽고 초성퀴즈·구글폼 제출"}},
    "kamco-debt-adjust-naming-2026": {"privacy": {"label": "네이버 로그인", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "네이버폼에 명칭 제안"}},
    "moef-polarization-policy-proposal-2026": {"privacy": {"label": "네이버 로그인", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "네이버폼에 정책 의견 제안"}},
    "hansol-books-letter132-2026": {"privacy": {"label": "네이버 로그인", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "표지 그림 퀴즈·응모"}},
    # 2026-12-26 22:30 회차 신규 16건
    "asobi-christmas-wish-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·소원 댓글"}},
    "edupark-follow-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "juyang-yearend-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "댓글만 작성"}},
    "wannab-homecare-yearend-follow-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "herjay-yearend-follower-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "yeonghwa-jeondang-satisfaction-movie-2026": {"privacy": {"label": "구글폼·성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "구글폼 설문 약 7분"}},
    "yeonghwa-jeondang-satisfaction-performance-2026": {"privacy": {"label": "구글폼·성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "구글폼 설문 약 7분"}},
    "sweetmag-december-quiz-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "잡지 지면 퀴즈 3종·QR 폼"}},
    "kcc-switzen-yearend-thanks-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·지인 태그 댓글"}},
    "gangjin-county-sns-comment-2026": {"privacy": {"label": "SNS 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "SNS 구독 + 응원 댓글 10자 이상"}},
    "franklin-2026-satisfaction-survey": {"privacy": {"label": "구글폼·성명·연락처·자사몰 ID", "level": "contact", "login": False, "fields": ["성명", "연락처", "자사몰 아이디"]}, "difficulty": {"level": "normal", "label": "보통", "note": "구매·사용 경험 설문 + 자사몰 ID"}},
    "hansol-books-letter146-2026": {"privacy": {"label": "네이버 블로그 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "뉴스레터 이벤트 참여"}},
    "redpeach-archive-contest-2026": {"privacy": {"label": "네이버 블로그 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "작품 PDF 제출 공모"}},
    "busan-bukgu-kakao-channel-2026": {"privacy": {"label": "카카오톡 계정·네이버폼", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "카톡 채널 친구 추가·네이버폼 설문"}},
    "yeosu-living-culture-survey-2026": {"privacy": {"label": "성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "네이버폼 설문 약 5분"}},
    "platon-growth-diary-share-2026": {"privacy": {"label": "네이버 블로그 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "블로그 공유·댓글"}},
    # 2026-12-27 09:30 회차 신규 28건
    "bebehug-2nd-anniversary-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·축하 댓글"}},
    "lgcns-christmas-gift-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "hyundai-livart-christmas-dessert-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "선택 댓글"}},
    "from-jeju-follow-event-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·응원 댓글"}},
    "lull-magazine-december-follow-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "cnu-ai-hub-instagram-open-2026": {"privacy": {"label": "구글폼·인스타그램 아이디·이름·연락처", "level": "contact", "login": False, "fields": ["인스타그램 아이디", "이름", "연락처"]}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글·구글폼 제출"}},
    "seacloud-hotel-newyear-travel-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "chemifriends-christmas-follow-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "tripholic-2027-travel-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "tofindpeter-beomgye-christmas-giveaway-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우 2개·좋아요·댓글"}},
    "bnk-gyeongnam-quiz-wassu-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·퀴즈 댓글"}},
    "aussielamb-busan-travel-taste-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·코스 댓글"}},
    "cu-lucky-2-friend-tag-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·친구 태그 댓글"}},
    "shakeshack-christmas-friend-tag-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·친구 태그 댓글"}},
    "uniqlo-yearend-bigfesta-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·친구 태그 댓글"}},
    "dunkin-peanuts-friend-tag-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "친구 태그 댓글"}},
    "baekmidang-icecream-sand-tag-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·친구 태그 댓글"}},
    "hongpick-yearend-follow-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·친구 태그 댓글"}},
    "wellisair-preorder-buzz-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·친구 태그 댓글"}},
    "daejeon-junggu-follow-naverpay-2026": {"privacy": {"label": "네이버폼·팔로잉 캡처", "level": "login", "login": True, "fields": ["캡처 이미지"]}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·캡처·네이버폼 제출"}},
    "kfisheries-eosikbaekse-follow-2026": {"privacy": {"label": "네이버폼·인증샷·연락처", "level": "login", "login": True, "fields": ["인증샷", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·인증샷·네이버폼 제출"}},
    "gyeongnam-yearend-thanks-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·친구 언급 댓글"}},
    "gwangju-talent-webzine-survey-2026": {"privacy": {"label": "네이버폼·성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "네이버폼 설문 약 5분"}},
    "cheonan-heungtaryeong-character-naming-2026": {"privacy": {"label": "네이버폼·성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}, "difficulty": {"level": "easy", "label": "쉬움", "note": "캐릭터 이름 아이디어 제출"}},
    "monthly-tongsang-quiz-2026": {"privacy": {"label": "구글폼·성함·핸드폰 번호", "level": "contact", "login": False, "fields": ["성함", "핸드폰 번호"]}, "difficulty": {"level": "normal", "label": "보통", "note": "구글폼 퀴즈·정보 입력"}},
    "printree-renewal-repost-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·리포스트·댓글"}},
    "highend-motors-yearend-follow-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글·공유"}},
    "jeonghee-dongmyeong-meal-voucher-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "댓글 참여"}},

    # 2026-12-27 14:00 회차 신규 12건
    "gipfel-2026-awards-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "utilpick-open-coffee-event-2026": {"privacy": {"label": "구글폼·이메일", "level": "contact", "login": False, "fields": ["이메일"]}, "difficulty": {"level": "easy", "label": "쉬움", "note": "구글폼 의견 한 줄"}},
    "yojeummal-ability-test-1-2026": {"privacy": {"label": "구글폼·이름·휴대전화·이메일", "level": "contact", "login": False, "fields": ["이름", "휴대전화", "이메일"]}, "difficulty": {"level": "normal", "label": "보통", "note": "구글폼 퀴즈 15문항"}},
    "soodal-multispray-quiz-2026": {"privacy": {"label": "네이버폼·성명·휴대폰·이메일", "level": "contact", "login": False, "fields": ["성명", "휴대폰", "이메일"]}, "difficulty": {"level": "easy", "label": "쉬움", "note": "네이버폼 퀴즈 1문항·정보 입력"}},
    "kocca-global-game-trend-vol79-survey-2026": {"privacy": {"label": "휴대전화번호", "level": "contact", "login": False, "fields": ["휴대전화번호"]}, "difficulty": {"level": "normal", "label": "보통", "note": "설문 약 5분"}},
    "kyowon-winter-reading-event-2026": {"privacy": {"label": "이름·휴대폰", "level": "contact", "login": False, "fields": ["이름", "휴대폰"]}, "difficulty": {"level": "normal", "label": "보통", "note": "검색 결과 숫자 3개 찾기"}},
    "samsungcnt-jobseeker-cheer-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "좋아요·친구 태그 응원 댓글"}},
    "seongwoo-picturebook-pick-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "leesabae-newyear-wish-comment-2026": {"privacy": {"label": "유튜브 계정·구글폼·성명·연락처", "level": "contact", "login": True, "fields": ["성명", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "유튜브 댓글·구글폼 제출"}},
    "kkaeal-threads-event2-2026": {"privacy": {"label": "스레드·인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "kiat-i-tube-shortform-quiz-2026": {"privacy": {"label": "SNS 계정·구글폼·인증 캡처", "level": "login", "login": True, "fields": ["인증 캡처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "숏폼 3편 시청·댓글·캡처 제출"}},
    "vegemil-webzine-q4-word-quiz-2026": {"privacy": {"label": "이름·휴대폰·이메일", "level": "contact", "login": False, "fields": ["이름", "휴대폰", "이메일"]}, "difficulty": {"level": "normal", "label": "보통", "note": "웹진 낱말 퀴즈 3문제"}},

    "byur-pompompurin-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·하트 댓글"}},
    "hallomarket-young-artist-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·응원 댓글"}},
    "eidersafety-newyear-wish-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·소원 댓글"}},
    "perk-scout-3channel-open-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글 한 줄"}},
    "seosan-newsletter-jan2027-quiz": {"privacy": {"label": "페이스북 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "페이스북 댓글·퀴즈 2종"}},
    "nise-data-system-naming-2027": {"privacy": {"label": "공모 신청서·성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "공모 서식 작성·제출"}},
    "fortunade-2027-money-fortune-comment": {"privacy": {"label": "홈페이지 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "홈페이지 댓글 작성"}},
    "asean-korea-centre-share-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·게시물 공유 인증"}},
    "seaworld-2027-signature-quiz-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "퀴즈 정답 댓글"}},
    "shillaipark-yongsan-newbrand-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·친구 태그 댓글"}},
    "hibeekorea-xmas-share-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·게시물 공유 인증"}},
    "seoul-on-emvoting-2026": {"privacy": {"label": "서울온 로그인", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "서울온 로그인·참여"}},
    # 2026-12-28 09:30 회차 신규 19건
    "cosmax-santa-urgent-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "suto-newyear-wish-prize-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "eballetshop-ballet-fortune-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·운세 댓글"}},
    "courtyard-pangyo-newyear-wish-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·소망 댓글"}},
    "kori-nsicc-newyear-question-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·질문 댓글·네이버폼 제출"}},
    "salvationarmy-kettle-quiz-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·퀴즈 정답 댓글"}},
    "gyeoligoen-chosung-quiz-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·초성퀴즈 댓글"}},
    "hug-vision-survey-2027": {"privacy": {"label": "홈페이지 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "구글폼 설문 응답"}},
    "ulju-ganjeolgot-invite-message-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "영상 감상·태그 댓글"}},
    "hanam-council-newyear-resolution-2026": {"privacy": {"label": "인스타그램 계정·폼 입력", "level": "contact", "login": False, "fields": ["성명", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "댓글 캡처·폼 제출"}},
    "seombiennale-100days-cheer-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·응원 댓글·스토리 공유"}},
    "shinhan-sec-kakao-yoajung-2027": {"privacy": {"label": "카카오톡 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "카카오톡 채널 추가·공유"}},
    "tops-pre-notify-daeso-2027": {"privacy": {"label": "홈페이지 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "사전알림 신청·네이버폼 제출"}},
    "cyber-career-newyear-wish-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·댓글 캡처·폼 제출"}},
    "gs25-best-product-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·DM 공유·댓글"}},
    "mofa-sns-content-survey-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·네이버폼 설문·댓글"}},
    "kepco-enc-sns-survey-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "네이버폼 설문"}},
    "yesan-10news-vote-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·투표·댓글"}},
    "db-life-gift-capture-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "릴스 캡처 댓글"}},
    "oliveyoung-newyear-luckycard-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "좋아요·댓글"}},
    "cu-2027-newyear-snack-comment": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "좋아요·댓글"}},
    "ninetree-parnas-yearend-event-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "woozy-coffee-700th-comment": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "좋아요·댓글"}},
    "gmarket-yearend-exam-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "좋아요·퀴즈 정답 댓글"}},
    "jackson9s-hotel-coffee-time-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "conarlt-year-word-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·한 단어 댓글"}},
    "ssis-welfare-member-emoticon-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·댓글 태그·카톡 채널"}},
    "okkudak-newyear-event-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·친구 태그 댓글"}},
    "coha-christmas-sspido-comment-2026": {"privacy": {"label": "홈페이지 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "사이트 댓글"}},
    "daegu-medical-sns-subscribe-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "SNS 3개 구독 인증"}},
    "khealth-thehealth-winter-quiz-2026": {"privacy": {"label": "홈페이지 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "매거진 퀴즈 응답"}},
    "sentient-winter-quiz-2026": {"privacy": {"label": "홈페이지 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "블로그 퀴즈"}},
    "lg-gram-pro-ai-2027-quiz": {"privacy": {"label": "홈페이지 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "사전 퀴즈 응답"}},
    "crezon-homepage-review-2027": {"privacy": {"label": "홈페이지 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "홈페이지 후기 작성"}},
    "haitai-hometown-dumpling-game-2027": {"privacy": {"label": "홈페이지 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "간편게임 참여"}},
    "nonsan-newyear-wish-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "SNS 팔로우·댓글 인증"}},
    "gov24-opinion-naverpay-2026": {"privacy": {"label": "홈페이지 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "의견 작성"}},
    "newyear-wish-blog-comment-2027": {"privacy": {"label": "홈페이지 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "블로그 댓글"}},
    "mega-coffee-kakao-channel-2027": {"privacy": {"label": "카카오톡 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "카카오톡 채널 추가"}},
    "kongju-univ-education-survey-2027": {"privacy": {"label": "홈페이지 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "의견조사 응답"}},
    # 2026-12-29 22:30 회차 신규 27건
    "seveneleven-resolution-letter-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "orion-yegam-newyear-wish-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글(배송형)"}},
    "froebel-oeunae-cheer-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "hanacard-2026-lastday-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "jadamchicken-selfpraise-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·해시태그 댓글"}},
    "momstouch-doenom-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "chickenmaru-newmenu-quiz-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·퀴즈 댓글"}},
    "booktree-quiz-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·퀴즈 댓글"}},
    "kellogg-chex-strawberry-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글(배송형)"}},
    "bmw-safety-together-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "hongruichen-friends-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "maeil-anbu-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "지인 태그·안부 댓글(배송형)"}},
    "pascucci-yeye-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "baskinrobbins-earphone-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "이어폰 청취·댓글"}},
    "hanpun-newyear-first-coffee-2027": {"privacy": {"label": "인스타그램 계정·유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "인스타+유튜브 두 곳 모두 참여"}},
    "ai-praise-nipa-2026": {"privacy": {"label": "네이버폼·성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "네이버폼 9문항·활용 사례 작성"}},
    "jai-beyondapartment-yearend-postbox-2026": {"privacy": {"label": "성명·연락처·이메일", "level": "contact", "login": False, "fields": ["성명", "연락처", "이메일"]}, "difficulty": {"level": "normal", "label": "보통", "note": "웹진 폼 작성·뉴스레터 동의"}},
    "daegu-weekly-quiz-385": {"privacy": {"label": "성명·연락처·성별", "level": "contact", "login": False, "fields": ["성명", "연락처"]}, "difficulty": {"level": "easy", "label": "쉬움", "note": "빈칸 퀴즈 1문항·정보 입력"}},
    "moef-money-budget-quiz-jan-2027": {"privacy": {"label": "폼 입력·성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "예산 퀴즈·폼 제출"}},
    "busan-gangseo-newsletter-quiz-dec-2026": {"privacy": {"label": "폼 입력·성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "구보 퀴즈·정답 제출"}},
    "incheon-credit-sns-survey-2027": {"privacy": {"label": "폼 입력·성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "SNS 팔로우·설문 응답"}},
    "kigam-newsletter-sns-survey-2027": {"privacy": {"label": "네이버폼·성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "네이버폼 설문"}},
    "knou-library-book-curation-survey-2027": {"privacy": {"label": "폼 입력·성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "설문 응답"}},
    "ts-magazine-h2-survey-2026": {"privacy": {"label": "구글폼·성명·이메일", "level": "contact", "login": False, "fields": ["성명", "이메일"]}, "difficulty": {"level": "normal", "label": "보통", "note": "구글폼 12문항"}},
    "kbiosafety-bio-quiz-27-6": {"privacy": {"label": "네이버폼·성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "웹진 퀴즈 2문항·네이버폼"}},
    "yuhan-christmas-sns-quiz-2-2026": {"privacy": {"label": "네이버 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "블로그 퀴즈 참여"}},
    "jeju-tourism-research-report-survey-2026": {"privacy": {"label": "구글폼·성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "보고서 열람·구글폼 설문"}},
    # 2026-12-30 09:30 회차 신규 24건
    "lghellovision-evergreen-shopping-tip-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "jangsoodol-2026-review-2027-resolution": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·별점 리뷰 댓글"}},
    "hanwha-waterpia-2026-content-awards": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "sinsin-pharma-santa-origin-quiz-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·퀴즈 댓글"}},
    "oliveyoung-glitter-yearend-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "iris-korea-rokucha-acrostic-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·2행시 댓글"}},
    "wellage-yearend-gift-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·댓글·친구 태그"}},
    "korcham-hrd-semiconductor-3-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·친구 태그 댓글"}},
    "allstories-twosome-strawberry-family-plan-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "블로그 경유·팔로우·댓글"}},
    "allstories-goldolive-chicken-comment-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "블로그 경유·팔로우·댓글"}},
    "seoulmaum-2026-warm-signal-vote-2026": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "프로필 링크 접속·투표"}},
    "seominkinfa-chosung-quiz-dec-2026": {"privacy": {"label": "인스타그램·페이스북 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "SNS 팔로우·초성퀴즈 댓글"}},
    "kyobosbi-best-spending-comment-2027": {"privacy": {"label": "인스타그램·페이스북 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "SNS 팔로우·좋아요·댓글"}},
    "chinaairlines-cheer-message-comment-2027": {"privacy": {"label": "인스타그램·페이스북 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "SNS 팔로우·좋아요·댓글"}},
    "impg-newyear-cheer-comment-2026": {"privacy": {"label": "인스타그램·페이스북 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "SNS 팔로우·좋아요·댓글"}},
    "maxbon-newyear-message-2027": {"privacy": {"label": "이메일 주소", "level": "contact", "login": False, "fields": ["이메일"]}, "difficulty": {"level": "easy", "label": "쉬움", "note": "공식 폼 선택·덕담·이메일"}},
    "anyang-ai-secretary-open-event-2027": {"privacy": {"label": "네이버폼·성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "AI시민비서 이용·네이버폼 설문"}},
    "hyetaekhanjang-one-line-coffee-2026": {"privacy": {"label": "네이버폼·성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "네이버폼 문구 작성"}},
    "moef-opinion-survey-200-culture-gift-2026": {"privacy": {"label": "네이버폼·성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "네이버폼 11쪽 설문"}},
    "hyeotaek-ideasurvey-1man-2026": {"privacy": {"label": "국민신문고 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "국민생각함 로그인·설문"}},
    "kocaf-newyear-wish-comment-2026": {"privacy": {"label": "인스타그램 계정·댓글 캡처", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·댓글 캡처·응모폼"}},
    "yongsan-facility-kakao-channel-2026": {"privacy": {"label": "카카오톡 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "카카오톡 채널 친구 추가"}},
    "yangju-byeolsan-winter-mt-comment-2027": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "유튜브 댓글"}},
    "yuribam-3line-poem-2027": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "유튜브 구독·3행시 댓글"}},
    # 2026-12-30 22:30 회차 신규 31건
    "shinhancard-2027-plan-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "댓글만"}},
    "seoulfood-2027-food-trend-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "yeoncheon-paleolithic-expo-quiz-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·퀴즈 댓글"}},
    "jakomo-newyear-oneword-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·한 단어 댓글"}},
    "cu-skyusha-milksand-fruit-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "lottedutyfree-seollal-item-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "lselectric-december-news-cheer-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "hanabank-retirement-irp-quiz-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "퀴즈 댓글"}},
    "momstouch-oldchicken-memory-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "hansol-nopigom-10k-followers-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "kwangdong-vita500-energy-tag-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "친구 태그 댓글"}},
    "mnd-donggodongrak-newyear-thanks-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "인스타 팔로우·좋아요·응원 댓글"}},
    "kigam-thankyou-2026-wish-2027": {"privacy": {"label": "참여 폼·성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "참여 폼 의견 작성"}},
    "mohw-nodam-plus-quiz-2027": {"privacy": {"label": "퀴즈 참여 폼·연락처", "level": "contact", "login": False, "fields": ["연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "사이트 접속·퀴즈 참여"}},
    "seoul-suicide-prevention-top10-vote-2026": {"privacy": {"label": "구글폼·성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}, "difficulty": {"level": "easy", "label": "쉬움", "note": "구글폼 투표"}},
    "kca-media-trend-77-quiz-2027": {"privacy": {"label": "네이버폼·성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "웹진 읽고 퀴즈 제출"}},
    "kca-media-trend-webzine-survey-2027": {"privacy": {"label": "네이버폼·성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "네이버폼 설문"}},
    "ebs-seoul-council-quizshow-s2-2027": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "유튜브 구독·퀴즈 댓글"}},
    "nh-hanip-finance-ep9-2027": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "유튜브 구독·댓글"}},
    "winix-winter-heating-comment-2027": {"privacy": {"label": "유튜브 계정·구글폼", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "유튜브 댓글·구글폼"}},
    "coway-icon-purifier-quiz-2026": {"privacy": {"label": "유튜브 계정·구글폼", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "유튜브 구독·좋아요·댓글·구글폼"}},
    "camco-10km-running-video-2027": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "유튜브 좋아요"}},
    "bullsone-f1-2026-quiz-2027": {"privacy": {"label": "유튜브 계정·구글폼", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "유튜브 퀴즈·구글폼"}},
    "happypoint-pascucci-interview-2027": {"privacy": {"label": "네이버 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "블로그 댓글"}},
    "songpa-innovation-evaluation-survey-2027": {"privacy": {"label": "네이버 로그인", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "로그인·설문"}},
    "toeic-communication-survey-2027": {"privacy": {"label": "네이버 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "블로그 경유 설문"}},
    "food-safety-video-watch-2027": {"privacy": {"label": "네이버 계정·사진 인증", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "영상 시청·사진 인증"}},
    "yongsan-snow-removal-photo-2027": {"privacy": {"label": "네이버 계정·사진", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "인증샷 제출"}},
    "yangcheon-snow-removal-photo-2027": {"privacy": {"label": "네이버 계정·사진", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "인증샷 제출"}},
    "allstories-newyear-wish-npay-2027": {"privacy": {"label": "네이버 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "블로그 댓글"}},
    "brita-awards-2026-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    # 2026-12-31 09:30 회차 신규 27건
    "binggrae-newyear-resolution-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "metlife-newyear-goal-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "cwnu-newyear-bucketlist-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "busan-shared-univ-quiz-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·퀴즈 댓글"}},
    "willu-last-question-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·3줄 이상 댓글"}},
    "nobrandburger-new-store-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "arawaterway-newyear-wish-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·좋아요·친구 태그 댓글"}},
    "royalhotel-seoul-newyear-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·친구 태그 댓글"}},
    "cjgroup-jamcon-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·친구 태그 댓글"}},
    "bebe-pohang-babyfair-coupon-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·좋아요·리그램"}},
    "dmarket-blank-quiz-2027": {"privacy": {"label": "네이버폼·인증 사진", "level": "contact", "login": False, "fields": ["성명", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·인증 사진·퀴즈 제출"}},
    "binggrae-lucky-charm-ai-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "댓글→DM→AI 이미지→스토리 업로드"}},
    "todayjupjup-newyear-3000-2027": {"privacy": {"label": "네이버 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "블로그 경유 응모"}},
    "misiklog-seoul-night-event-2027": {"privacy": {"label": "네이버 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "블로그 댓글"}},
    "misiklog-perk-scout-coffee-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "spaceadd-ott-survey-2027": {"privacy": {"label": "설문 폼", "level": "none", "login": False, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "스모어 설문 응답"}},
    "kiat-itube-survey2-2027": {"privacy": {"label": "구글폼·개인정보", "level": "contact", "login": False, "fields": ["성명", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "구글폼 설문"}},
    "yongsan-news-jan-quiz-2027": {"privacy": {"label": "응모 폼·연락처", "level": "contact", "login": False, "fields": ["연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "웹진 다른 그림 찾기"}},
    "hyundai-insight-dec-quiz-2026": {"privacy": {"label": "네이버 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "블로그 이웃·비공개 댓글"}},
    "cheongnyeon-tteokbokki-quiz-2027": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "유튜브 퀴즈 댓글"}},
    "jungkwanjang-wrapping-comment-2027": {"privacy": {"label": "유튜브 계정·참여 폼", "level": "contact", "login": True, "fields": ["성명", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "유튜브 댓글·MS 폼"}},
    "hangame-rap-lyrics-2027": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "유튜브 퀴즈 댓글"}},
    "goobne-teaser-guess-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·댓글"}},
    "butteobom-ai-comment-2027": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "유튜브 댓글"}},
    "seran-hospital-subscribe-2026": {"privacy": {"label": "구독 인증", "level": "none", "login": False, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "구독 인증 단순응모"}},
    "hwapuri-threads-coffee-2027": {"privacy": {"label": "스레드 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "스레드 팔로우·댓글·친구 태그"}},
    "cherrypoint-threads-newyear-2027": {"privacy": {"label": "스레드 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "스레드 투표·댓글"}},
    # 2026-12-31 22:30 회차 신규 33건
    "oliveyoung-2027-newyear-wish-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "oliveyoung-jan-preview-emoji-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "🍀 이모지 댓글"}},
    "oliveyoung-popup-preview-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "✨ 이모지 댓글"}},
    "gomesquare-2027-marketing-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "hyundainongsan-newyear-wish-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "tlj-sanghamokjang-collab-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "hana-2026-moments-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "minyoungfish-2027-plan-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "shillaipark-yearend-party-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "kleenex-56years-memory-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "yuksudang-newyear-bok-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "haitai-2026-best-bite-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "panasonic-korea-beauty-gift-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "touslesjours-2026-awards-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "kangwonland-newyear-wish-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "moel-godragon-newyear-wish-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "kamco-saedoyak-fund-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "baskinrobbins-churros-holic-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "dearday-class-jan-review-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "suto-5k-quiz-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·퀴즈 댓글"}},
    "oran-geyam-newyear-cake-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "공유·친구 태그·댓글"}},
    "atstory-ep40-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "megacoffee-jeonggwanjang-collab-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "incheon-transit-highlight-survey-2027": {"privacy": {"label": "페이스북 계정·설문", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "페이스북 경유 설문"}},
    "daegu-bukgu-buki-quiz-jan-2027": {"privacy": {"label": "네이버폼·성명·연락처", "level": "contact", "login": False, "fields": ["성명", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "웹진 퀴즈·폼 제출"}},
    "nnibr-sns-survey-2027": {"privacy": {"label": "페이스북 계정·사진 인증", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·인증·설문"}},
    "seoul-council-haetong-quiz-s2ep8-2027": {"privacy": {"label": "페이스북 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "페이스북 퀴즈"}},
    "haiwon-resort-winter-pick-youtube-2027": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "유튜브 댓글"}},
    "incheon-dementia-winter-campaign-2027": {"privacy": {"label": "인스타그램 계정·사진 인증", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "실천 인증·후기"}},
    "asobi-2027-wish-comment-2027": {"privacy": {"label": "네이버 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "블로그 댓글"}},
    "daegu-donggu-palgong-quiz-jan-2027": {"privacy": {"label": "응모 폼·연락처", "level": "contact", "login": False, "fields": ["연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "홈페이지 퀴즈 제출"}},
    "sellex-2027-health-goal-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "cu-mimi-pick-top3-quiz-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "퀴즈 댓글"}},
    # 2027-01-01 09:30 회차 신규 46건
    "kyungbok-univ-2027-resolution-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "tomntoms-2026-thanks-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "kamco-2026-glory-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "kamco-friends-hug-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "cu-one-day-left-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "댓글"}},
    "gourmetsquare-handletter-pov-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "댓글"}},
    "gourmetsquare-2026-awards-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "댓글"}},
    "xon-2026-joining-question-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "ibk-gift-myself-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "댓글"}},
    "gs25-jeongmi-newyear-greeting-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "댓글"}},
    "xiaomi-korea-newyear-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "eerae-lena-newyear-giveaway-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "maeil-2027-newyear-wish-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "jellyvely-2026-best-moment-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "samlip-figinthegarden-sauce-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "whittle-botanicaltherapy-open-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "kt-ieumcube-recipe-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "kt-winter-warmth-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "miraeasset-smartmoney-awards-vote-2027": {"privacy": {"label": "유튜브 계정·네이버폼", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "유튜브 댓글·네이버폼 투표"}},
    "muko-werewolf-trailer-ticket-2027": {"privacy": {"label": "무코 계정·네이버폼", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "로그인·댓글·응모 폼"}},
    "dbins-newyear-promise-blog-comment-2027": {"privacy": {"label": "네이버 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "블로그 댓글"}},
    "busan-city-newsletter-jan-hidden-picture-2027": {"privacy": {"label": "홈페이지 응모 폼·연락처", "level": "contact", "login": False, "fields": ["연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "홈페이지 숨은그림 정답"}},
    "seoul-climate-zeroseoul-follow-2027": {"privacy": {"label": "인스타그램 계정·네이버폼", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·캡처·네이버폼"}},
    "ajou-hospital-tv-2027-wish-2027": {"privacy": {"label": "유튜브 계정·구글폼 정보", "level": "contact", "login": True, "fields": ["성명", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "유튜브 구독·댓글·구글폼"}},
    "seowon-univ-youtube-subscribe-2027": {"privacy": {"label": "유튜브 계정·네이버폼", "level": "contact", "login": True, "fields": ["성명", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "유튜브 구독 캡처·네이버폼"}},
    "busan-digital-univ-newyear-quiz-2027": {"privacy": {"label": "네이버폼·개인정보", "level": "contact", "login": True, "fields": ["성명", "연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "퀴즈·SNS 인증·네이버폼"}},
    "kpfis-allfinance-betatest-2027": {"privacy": {"label": "페이스북 계정·네이버폼", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "베타테스트·의견 제출"}},
    "nts-vat-form-survey-2027": {"privacy": {"label": "페이스북 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "페이스북 댓글"}},
    "hanwha-tv-csr-animation-2027": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "유튜브 구독·좋아요·댓글"}},
    "uniqlo-dec-newarrivals-youtube-2027": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "유튜브 구독·좋아요·댓글"}},
    "hyundai-marine-ep12-2027": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "유튜브 구독·댓글"}},
    "tipa-alideuk-ep4-mobitech-2027": {"privacy": {"label": "유튜브 계정·구글폼", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "유튜브 시청·캡처·구글폼"}},
    "sh-2027-newyear-event-2027": {"privacy": {"label": "유튜브 계정·네이버폼", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "유튜브 구독·캡처·네이버폼"}},
    "haetteukhanjang-bravo-support-comment-2027": {"privacy": {"label": "홈페이지 회원가입·인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "회원가입·캡처·댓글·폼"}},
    "haetteukhanjang-keri-wish-comment-2027": {"privacy": {"label": "유튜브 계정·네이버폼", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "구독 2곳·댓글·네이버폼"}},
    "haetteukhanjang-anyang-ai-survey-2027": {"privacy": {"label": "네이버폼", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "홈페이지 이용·설문"}},
    "seoulmin-01-office-worker-2026-goal-2027": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "유튜브 구독·좋아요·댓글"}},
    "eastar-jeju-inflight-meal-vote-2027": {"privacy": {"label": "인스타그램 계정·투표 사이트", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "기내식 투표"}},
    "shinhan-invest-yoajung-kakao-2027": {"privacy": {"label": "카카오톡 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "카카오톡 채널 추가"}},
    "gmarket-jan-first-sale-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·좋아요·캡처 댓글"}},
    "seominkinfa-rename-proposal-2027": {"privacy": {"label": "페이스북 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "페이스북 댓글 제안"}},
    "malltail-blog-scrap-2027": {"privacy": {"label": "네이버 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "블로그 이웃·스크랩·댓글"}},
    "ppyonggeul-oliveyoung-comment-2027": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "유튜브 댓글"}},
    "usjunggu-tteokmuk-ep6-2027": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "유튜브 구독·좋아요·댓글"}},
    "pknu-library-worldreading-survey-2027": {"privacy": {"label": "구글폼·연락처", "level": "contact", "login": False, "fields": ["연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "구글폼 설문"}},
    "catholictube-zero-ad-ticket-2027": {"privacy": {"label": "유튜브 계정·네이버폼", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "유튜브 댓글·네이버폼"}},
    # 2027-01-01 14:00 회차 신규 50건
    "tlj-newyear-sheep-emoji-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "yogiyo-newyear-menu-combo-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "sklike-workout-resolution-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "shilla-ipark-dutyfree-newyear-wish-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "drpiel-happy-attic-stage3-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "dunkin-berry-chewy-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "emart24-first-taste-pick-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "emart24-newyear-first-meal-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "emart24-newyear-abundant-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "emart24-newyear-first-bite-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "hansot-price-rise-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "cu-newyear-greeting-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "ssg-seven-meme-wish-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "두 계정 팔로우·댓글"}},
    "bioclen-lens-care-yearend-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "modernhouse-500k-followers-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·댓글"}},
    "pascucci-hello-2027-wish-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "팔로우·좋아요·댓글"}},
    "ulju-sunrise-2027-resolution-youtube-2027": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "유튜브 댓글"}},
    "jeongsikpum-vegemil-jan-parenting-comment-2027": {"privacy": {"label": "네이버 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "블로그 댓글"}},
    "woori-fg-2027-moodboard-event-2027": {"privacy": {"label": "인스타그램 계정·구글폼", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "무드보드·스토리 공유·댓글·구글폼"}},
    "woori-am-live-seminar-question-2027": {"privacy": {"label": "유튜브 계정·설문", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "LIVE 세미나 질문·설문"}},
    "gs25-gaya-newyear-greeting-2027": {"privacy": {"label": "Threads 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "Threads 댓글"}},
    "saenghwal-health-assoc-yearend-survey-2027": {"privacy": {"label": "설문 폼·연락처", "level": "contact", "login": False, "fields": ["연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "온라인 설문"}},
    "gwangju-city-raising-kids-review-2027": {"privacy": {"label": "페이스북 계정·폼", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "페이스북 댓글·폼 제출"}},
    "napnap-newyear-greeting-blog-comment-2027": {"privacy": {"label": "네이버 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "블로그 댓글"}},
    "isu-group-jan-attendance-2027": {"privacy": {"label": "네이버 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "블로그 이웃·출석 댓글"}},
    "semas-jan-study-king-2027": {"privacy": {"label": "네이버 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "로그인·블로그 참여"}},
    "donghak-jan-quiz-youtube-2027": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "유튜브 퀴즈 댓글"}},
    "hanumul-jan-blank-quiz-2027": {"privacy": {"label": "유튜브 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "유튜브 구독·퀴즈 댓글"}},
    "touslesjours-please-keep-selling-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·좋아요·저장·댓글"}},
    "vanleeuwen-2027-giftcard-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·친구 태그·댓글"}},
    "haitai-butterring-instagram-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "팔로우·이벤트 참여(제품 배송)"}},
    "gangwon-edu-gambling-prevention-quiz-2027": {"privacy": {"label": "구글폼", "level": "contact", "login": False, "fields": ["연락처"]}, "difficulty": {"level": "normal", "label": "보통", "note": "영상 시청·구글폼 퀴즈"}},
    "raumclean-shinsegae-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "인스타그램 댓글"}},
    "samsung-cnt-trainee-cheer-comment-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "인스타그램 댓글"}},
    "changwon-univ-namhae-quiz-2027": {"privacy": {"label": "인스타그램 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "인스타그램 퀴즈 댓글"}},
    "kiat-itube-content-survey-2027": {"privacy": {"label": "구글폼", "level": "contact", "login": False, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "구글폼 설문"}},
    "uwon-univ-admissions-quiz-2027": {"privacy": {"label": "네이버 계정", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "블로그 퀴즈 참여"}},
    "nise-special-ed-satisfaction-2027": {"privacy": {"label": "설문 폼", "level": "contact", "login": False, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "설문 응답"}},
    "epost-logistics-budget-survey-2027": {"privacy": {"label": "네이버폼", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "네이버폼 설문"}},
    "khealth-quit-smoking-style-test-2027": {"privacy": {"label": "테스트 링크", "level": "contact", "login": False, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "인스타 프로필 링크 테스트"}},
    "seongbuk-newsletter-jan-quiz-2027": {"privacy": {"label": "네이버폼", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "소식지 퀴즈·네이버폼"}},
    "elle-voice-hanssem-safe-ground-survey-2027": {"privacy": {"label": "설문 폼", "level": "contact", "login": False, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "온라인 설문"}},
    "chungju-jan-puzzle-quiz-2027": {"privacy": {"label": "네이버폼", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "퍼즐퀴즈·네이버폼"}},
    "kvic-jan-satisfaction-survey-2027": {"privacy": {"label": "구글폼", "level": "contact", "login": False, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "구글폼 설문"}},
    "huenet-office-worker-newyear-plan-2027": {"privacy": {"label": "네이버폼", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "easy", "label": "쉬움", "note": "네이버폼 설문"}},
    "funkeys-typing-challenge-2027": {"privacy": {"label": "웹 챌린지", "level": "contact", "login": False, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "타자 챌린지 참여"}},
    "talent-academy-employment-survey-2027": {"privacy": {"label": "구글폼", "level": "contact", "login": False, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "구글폼 설문"}},
    "hotdealhunter-won-ui-haengbok-2027": {"privacy": {"label": "구글폼", "level": "contact", "login": False, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "구글폼 응모"}},
    "toeic-speaking-confidence-survey-2027": {"privacy": {"label": "구글폼", "level": "contact", "login": False, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "구글폼 설문"}},
    "daedeok-lifelong-learning-demand-2027": {"privacy": {"label": "네이버폼", "level": "login", "login": True, "fields": []}, "difficulty": {"level": "normal", "label": "보통", "note": "네이버폼 설문"}},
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
    print("  조건 메모:", dict(difficulty))
    unknown = [item["id"] for item in items if item["privacy"]["label"] == "공고 참조"]
    print(f"  개인정보 '공고 참조' {len(unknown)}건")

    if args.report:
        print()
        header = f"{'id':<38}{'당첨':<5}{'분':>4}  {'개인정보':<18}{'메모':<6} 근거"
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
