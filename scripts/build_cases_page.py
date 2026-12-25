#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""`cases/cases.json` 을 읽어 공개 페이지 `cases/index.html` 을 만든다.

    python3 scripts/build_cases_json.py     # 1) 원본 28건 → cases.json
    python3 scripts/build_cases_page.py     # 2) cases.json → cases/index.html

페이지는 JS 없이도 읽히도록 <noscript> 에 전체 28건 목록을 함께 넣는다.
"""
from __future__ import annotations

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]          # work/adsense-site
DATA = json.loads((ROOT / "cases" / "cases.json").read_text(encoding="utf-8"))
OUT = ROOT / "cases" / "index.html"

SITE = "https://minmax10.com/"
TOTAL = DATA["total"]
REDDIT = DATA["source_counts"]["reddit"]
INDIE = DATA["source_counts"]["indie"]
FAILS = sum(1 for c in DATA["cases"] if "fail" in c["groups"])

CSP = ("default-src 'self'; script-src 'self' https://static.cloudflareinsights.com https://pagead2.googlesyndication.com https://*.googlesyndication.com https://googleads.g.doubleclick.net https://*.doubleclick.net https://tpc.googlesyndication.com https://www.google.com https://*.google.com https://www.gstatic.com https://*.gstatic.com https://ep1.adtrafficquality.google https://ep2.adtrafficquality.google https://*.adtrafficquality.google https://fundingchoicesmessages.google.com https://www.googleadservices.com https://cdn.jsdelivr.net https://www.googletagmanager.com; "
      "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://fonts.googleapis.com https://www.gstatic.com; "
      "font-src 'self' data: https://cdn.jsdelivr.net https://fonts.gstatic.com https://www.gstatic.com; "
      "img-src 'self' data: https:; "
      "connect-src 'self' https://cloudflareinsights.com https://static.cloudflareinsights.com https://pagead2.googlesyndication.com https://*.googlesyndication.com https://googleads.g.doubleclick.net https://*.doubleclick.net https://www.google.com https://*.google.com https://ep1.adtrafficquality.google https://ep2.adtrafficquality.google https://*.adtrafficquality.google https://fundingchoicesmessages.google.com https://cdn.jsdelivr.net https://www.google-analytics.com https://*.google-analytics.com https://*.analytics.google.com https://www.googletagmanager.com; "
      "frame-src 'self' https:; media-src 'self'; manifest-src 'self'; worker-src 'self' blob:; object-src 'none'; base-uri 'self'; form-action 'self'; upgrade-insecure-requests")

item_list = {
    "@type": "ItemList",
    "@id": SITE + "cases/#list",
    "name": f"해외 인디 사례 {TOTAL}건",
    "numberOfItems": TOTAL,
    "itemListOrder": "https://schema.org/ItemListOrderAscending",
    "itemListElement": [
        {
            "@type": "ListItem",
            "position": c["no"],
            "name": c["title_ko"],
            "url": c["url"],
        }
        for c in DATA["cases"]
    ],
}

jsonld = {
    "@context": "https://schema.org",
    "@graph": [
        {
            "@type": "CollectionPage",
            "@id": SITE + "cases/#page",
            "url": SITE + "cases/",
            "name": f"해외 인디 사례 {TOTAL}건 — 문제·해결·성과",
            "description": "레딧 r/SideProject·r/SaaS·r/indiehackers 게시물과 인디해커 본인 블로그에서 확인한 실제 사례를 ① 문제 ② 해결 방법 ③ 검증 성과로 정리한 큐레이션.",
            "inLanguage": "ko-KR",
            "isPartOf": {"@id": SITE + "#website"},
            "publisher": {"@type": "Organization", "name": "앤서픽", "url": SITE},
            "about": ["인디해커", "마이크로SaaS", "1인 창업", "부수입", "해외 사례"],
            "mainEntity": {"@id": SITE + "cases/#list"},
        },
        item_list,
        {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "앤서픽", "item": SITE},
                {"@type": "ListItem", "position": 2, "name": "인디 랩", "item": SITE + "indie/"},
                {"@type": "ListItem", "position": 3, "name": "해외 인디 사례", "item": SITE + "cases/"},
            ],
        },
    ],
}

noscript_items = "\n".join(
    f'      <li><a href="{html.escape(c["url"])}" target="_blank" rel="noopener nofollow">{html.escape(c["title_ko"])}</a>'
    f' — {html.escape(c["venue"])} · {html.escape(c["proof"])}</li>'
    for c in DATA["cases"]
)

page = f"""<!DOCTYPE html>
<html lang="ko" data-ads-client="ca-pub-1010841568199131">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<!-- 보안 헤더: 애드센스(adsbygoogle.js·Mediapartners-Google)와 폰트 CDN을 막지 않는 범위에서 설정 -->
<meta http-equiv="Content-Security-Policy" content="{CSP}">
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta http-equiv="X-Content-Type-Options" content="nosniff">
<meta http-equiv="Permissions-Policy" content="camera=(), microphone=(), geolocation=(), payment=(), usb=(), serial=(), hid=(), idle-detection=(), screen-wake-lock=(), accelerometer=(), gyroscope=(), magnetometer=(), display-capture=(), interest-cohort=(), browsing-topics=()">
<title>해외 인디 사례 {TOTAL}건 — 문제·해결·성과로 읽는 1인 창업 기록 | 앤서픽</title>
<meta name="description" content="레딧 r/SideProject·r/SaaS·r/indiehackers 게시물 {REDDIT}건과 인디해커 본인 블로그 {INDIE}건에서 확인한 실제 사례를 ① 겪은 문제 ② 해결 방법 ③ 검증 성과로 정리했습니다. 로그인 없이 키워드 검색과 주제 필터로 {TOTAL}건을 바로 찾아보세요.">
<meta name="keywords" content="인디해커 사례, 사이드 프로젝트 성공 사례, 마이크로SaaS, 1인 창업 사례, 레딧 사이드프로젝트, 부수입 아이디어, MRR 사례, 해외 인디 사례">
<meta name="author" content="앤서픽">
<meta name="robots" content="index,follow,max-image-preview:large,max-snippet:-1">
<meta name="google-adsense-account" content="ca-pub-1010841568199131">
<link rel="canonical" href="{SITE}cases/">
<link rel="alternate" hreflang="ko" href="{SITE}cases/">
<link rel="alternate" hreflang="x-default" href="{SITE}cases/">

<meta property="og:type" content="website">
<meta property="og:site_name" content="앤서픽">
<meta property="og:locale" content="ko_KR">
<meta property="og:title" content="해외 인디 사례 {TOTAL}건 — 문제·해결·성과">
<meta property="og:description" content="레딧과 인디해커 블로그에서 확인한 실제 사례를 ① 문제 ② 해결 방법 ③ 검증 성과로 정리했습니다.">
<meta property="og:url" content="{SITE}cases/">
<meta property="og:image" content="{SITE}cases/og-cases.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="해외 인디 사례 카드 목록 화면">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="해외 인디 사례 {TOTAL}건 — 문제·해결·성과">
<meta name="twitter:description" content="레딧·인디해커가 직접 남긴 숫자로 읽는 1인 창업 기록.">
<meta name="twitter:image" content="{SITE}cases/og-cases.png">

<meta name="theme-color" content="#ffffff" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0a0a0a" media="(prefers-color-scheme: dark)">
<meta name="color-scheme" content="light dark">
<meta name="format-detection" content="telephone=no">

<link rel="icon" href="../favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="../favicon.png">
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<link rel="stylesheet" href="../css/style.css?v=20261218e">
<link rel="stylesheet" href="cases.css?v=20261218e">

<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-1010841568199131" crossorigin="anonymous"></script>
<script async src="https://www.googletagmanager.com/gtag/js?id=G-4FF2WR5F5H"></script>
<!-- GA4: CSP 때문에 인라인 대신 외부 파일로 큐를 채운다 -->
<script src="../js/ga.js"></script>
<script type="application/ld+json">
{json.dumps(jsonld, ensure_ascii=False, indent=2)}
</script>
</head>
<body>
<header class="site-header">
  <div class="header-inner">
    <a class="brand" href="/">앤서픽</a>
    <nav class="site-nav" aria-label="주요 메뉴">
      <a href="/">공고 목록</a>
      <a href="/events/">전체 공고</a>
      <a href="/guides/">매거진</a>
      <a href="/indie/" aria-current="page">인디 랩</a>
      <a href="/about.html">소개</a>
      <a href="/en/" hreflang="en">English</a>
    </nav>
  </div>
</header>

<main id="main">
  <section class="wrap cases-head">
    <p class="crumb"><a href="../indie/">인디 랩</a> / 해외 인디 사례</p>
    <h1>무엇이 문제였고, 어떻게 풀었고, 숫자가 어떻게 바뀌었나</h1>
    <p class="lede">
      레딧 r/SideProject·r/SaaS·r/indiehackers 게시물과 인디해커 본인이 쓴 글에서 직접 확인한 사례 {TOTAL}건입니다.
      각 사례를 ① 겪은 문제 ② 실제 해결 방법 ③ 원문에 적힌 성과로 나눠 정리했고, 숫자는 원문 표기를 그대로 옮겼습니다.
      실패를 그대로 남긴 기록도 {FAILS}건 있습니다. 같은 방법이 늘 같은 결과를 내는 건 아니지만,
      무엇을 먼저 고치고 무엇을 포기했는지는 비슷한 흐름이 보입니다.
    </p>
    <ul class="cases-facts">
      <li><b>{TOTAL}</b>건의 사례</li>
      <li><b>{REDDIT}</b>건 레딧 게시물</li>
      <li><b>{INDIE}</b>건 인디해커 블로그</li>
      <li><b>{FAILS}</b>건은 실패 기록</li>
    </ul>
  </section>

  <div class="wrap">
    <div class="cases-bar">
      <div class="cases-bar-in">
        <div class="c-search">
          <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true">
            <circle cx="8.5" cy="8.5" r="5.5"></circle>
            <path d="M13 13l4 4" stroke-linecap="round"></path>
          </svg>
          <label class="visually-hidden" for="caseSearch">사례 검색</label>
          <input id="caseSearch" type="search" inputmode="search" autocomplete="off" placeholder="제목·문제·해결·태그 검색 (예: SEO, 노가입, 레딧)">
        </div>
        <span class="c-lbl" id="srcLbl">출처</span>
        <div class="c-segs" id="sourceSegs" role="group" aria-labelledby="srcLbl"></div>
        <div class="c-topic">
          <span class="c-lbl" id="topicLbl">주제</span>
          <div class="c-chips" id="topicChips" role="group" aria-labelledby="topicLbl"></div>
        </div>
      </div>
    </div>
    <div class="cases-meta">
      <span id="resultCount" aria-live="polite">사례를 불러오는 중…</span>
      <button class="cases-reset" type="button" id="resetFilters" hidden>필터 초기화</button>
    </div>

    <ul class="case-list" id="caseList"></ul>

    <div class="cases-empty" id="caseEmpty" hidden>
      <p id="caseEmptyMsg">조건에 맞는 사례가 없습니다.</p>
      <button type="button" id="emptyReset">전체 사례로 돌아가기</button>
    </div>

    <noscript>
      <p class="cases-meta">아래는 자바스크립트 없이도 읽을 수 있도록 전체 {TOTAL}건을 그대로 적어 둔 목록입니다. 검색과 필터는 자바스크립트를 켜면 쓸 수 있습니다.</p>
      <ul class="case-list">
{noscript_items}
      </ul>
    </noscript>
  </div>

  <section class="wrap cases-note">
    <h2>읽는 방법과 한계</h2>
    <p>
      수익·사용자 수는 모두 작성자가 스스로 공개한 값입니다. 매출 공개가 습관인 사람의 글은 잘 남지만,
      조용히 접은 사람의 기록은 남지 않습니다. 그래서 이 목록은 “이렇게 하면 된다”가 아니라
      “이런 순서로 막혔고 이렇게 넘겼다”를 읽는 재료로 봐 주세요.
    </p>
    <p>
      출처는 각 게시물·글로 바로 갑니다. 시간이 지나 삭제되거나 비공개로 바뀐 글은 열리지 않을 수 있습니다.
      이 페이지에는 개인정보·응모 정보·계좌 잔액 같은 값은 싣지 않습니다.
    </p>
    <p>
      같은 방식으로 만든 도구가 궁금하면 <a href="../en/burn-receipt.html">영문 팩폭 영수증</a>과
      <a href="../en/subscription-bleed.html">BLEED.EXE</a>를, 다른 큐레이션은 <a href="../indie/">인디 랩</a>에서 볼 수 있습니다.
    </p>
  </section>
</main>

<footer class="site-footer">
  <div class="wrap">
    <nav class="footer-nav" aria-label="푸터 메뉴">
      <a href="../" class="strong">설문 목록</a>
      <a href="../guides/">매거진</a>
      <a href="../indie/">인디 랩</a>
      <a href="./">해외 인디 사례</a>
      <a href="../about.html">사이트 소개</a>
      <a href="../privacy.html">개인정보처리방침</a>
    </nav>
    <p class="footer-legal">
      © 2026 앤서픽. 이 사이트는 각 기관의 공식 페이지가 아니며, 마감일·경품·참여 조건은 주최 기관의 공지가 우선합니다.<br>
      광고는 구글 애드센스를 통해 게재될 수 있으며, 광고임을 알아볼 수 있게 표시합니다.
    </p>
  </div>
</footer>

<script src="app.js?v=20261213a"></script>
</body>
</html>
"""

OUT.write_text(page, encoding="utf-8")
print("written:", OUT, len(page), "bytes")
