/* =============================================================
   app.js — 앤서픽 목록 렌더링·필터·검색·정렬·공유
   -------------------------------------------------------------
   구조
     1) 상수와 상태
     2) 순수 유틸 (날짜·검색·정렬)
     3) DOM 헬퍼
     4) 렌더러
     5) 이벤트 핸들러
     6) 부트스트랩
   데이터: data/surveys.json (공개 정보만 담는다)
   ============================================================= */
(function () {
  'use strict';

  /* 1) 상수와 상태 --------------------------------------------- */
  var DATA_URL = 'data/surveys.json';
  var DAY_MS = 86400000;
  var KST_OFFSET_MS = 9 * 60 * 60 * 1000;
  var SOON_DAYS = 2;
  var WEEK_DAYS = 7;
  var SEARCH_DEBOUNCE_MS = 140;
  var ALL = 'all';

  var state = {
    items: [],
    categories: [],
    category: ALL,
    rewardType: 'all',
    method: 'all',
    query: '',
    sort: 'deadline',
    includeExpired: false,
    now: new Date(),
    detailId: null,
    lastOpenedId: null,
    listScrollY: 0
  };

  var DEFAULT_TITLE = document.title;

  /* 카테고리별로 함께 읽으면 좋은 꿀팁 글 */
  var GUIDE_LINKS = {
    vote: [
      { href: 'guides/public-survey-odds.html', kicker: '1편 · 경쟁률', title: '공공기관 설문 이벤트, 왜 생각보다 잘 될까?' },
      { href: 'guides/privacy-line.html', kicker: '2편 · 개인정보', title: '개인정보 지키면서 경품 챙기는 현실적인 선' }
    ],
    gift: [
      { href: 'guides/privacy-line.html', kicker: '2편 · 개인정보', title: '개인정보 지키면서 경품 챙기는 현실적인 선' },
      { href: 'guides/public-survey-odds.html', kicker: '1편 · 경쟁률', title: '공공기관 설문 이벤트, 왜 생각보다 잘 될까?' }
    ],
    research: [
      { href: 'guides/focus-group-screening.html', kicker: '3편 · 좌담회', title: '비대면 좌담회, 스크리닝에서 안 떨어지는 법' },
      { href: 'guides/privacy-line.html', kicker: '2편 · 개인정보', title: '개인정보 지키면서 경품 챙기는 현실적인 선' }
    ],
    overseas: [
      { href: 'guides/overseas-paid-surveys.html', kicker: '19편 · 해외 유료 리서치', title: '해외 유료 설문, 한국에서 받을 수 있는 곳만 골랐습니다' },
      { href: 'guides/privacy-line.html', kicker: '2편 · 개인정보', title: '개인정보 지키면서 경품 챙기는 현실적인 선' }
    ]
  };

  var dom = {};

  /* 2) 순수 유틸 ------------------------------------------------- */

  function parseDate(iso) {
    if (!iso) return null;
    var date = new Date(iso);
    return Number.isNaN(date.getTime()) ? null : date;
  }

  function kstDayIndex(date) {
    return Math.floor((date.getTime() + KST_OFFSET_MS) / DAY_MS);
  }

  /** 마감까지 남은 날짜 수(KST 기준). 마감일이 없으면 null. */
  function daysLeft(iso, now) {
    var date = parseDate(iso);
    if (!date) return null;
    return kstDayIndex(date) - kstDayIndex(now);
  }

  /** 마감 시각이 이미 지났는지. 마감일이 없으면 false. */
  function isExpired(iso, now) {
    var date = parseDate(iso);
    return date ? date.getTime() <= now.getTime() : false;
  }

  function urgencyOf(days) {
    if (days === null) return 'none';
    if (days < 0) return 'past';
    if (days === 0) return 'today';
    if (days <= SOON_DAYS) return 'soon';
    return 'normal';
  }

  function ddayLabel(days) {
    if (days === null) return '상시';
    if (days < 0) return '마감';
    if (days === 0) return 'D-DAY';
    return 'D-' + days;
  }

  /** '12.08 18:00' / '12.08' 형태의 KST 표기. */
  function formatDeadline(iso) {
    var date = parseDate(iso);
    if (!date) return '';
    var kst = new Date(date.getTime() + KST_OFFSET_MS);
    var month = String(kst.getUTCMonth() + 1).padStart(2, '0');
    var day = String(kst.getUTCDate()).padStart(2, '0');
    var hour = String(kst.getUTCHours()).padStart(2, '0');
    var minute = String(kst.getUTCMinutes()).padStart(2, '0');
    var isEndOfDay = hour === '23' && minute === '59';
    return isEndOfDay ? month + '.' + day : month + '.' + day + ' ' + hour + ':' + minute;
  }

  /** '2026.12.08 00:50 기준' 형태의 갱신 시각 표기. */
  function formatUpdated(iso) {
    var date = parseDate(iso);
    if (!date) return '업데이트 정보 없음';
    var kst = new Date(date.getTime() + KST_OFFSET_MS);
    var parts = [
      kst.getUTCFullYear(),
      String(kst.getUTCMonth() + 1).padStart(2, '0'),
      String(kst.getUTCDate()).padStart(2, '0')
    ];
    var time = [
      String(kst.getUTCHours()).padStart(2, '0'),
      String(kst.getUTCMinutes()).padStart(2, '0')
    ];
    return parts.join('.') + ' ' + time.join(':') + ' 기준';
  }

  function normalize(text) {
    return String(text == null ? '' : text)
      .toLowerCase()
      .replace(/\s+/g, '');
  }

  function searchableText(item) {
    return [
      item.title,
      item.organizer,
      item.reward,
      item.tag,
      item.summary,
      item.tip,
      (item.eligibility || []).join(' ')
    ].join(' ');
  }

  function matchesQuery(item, query) {
    var needle = normalize(query);
    if (!needle) return true;
    return normalize(searchableText(item)).indexOf(needle) !== -1;
  }

  /** 경품 유형: 포인트 · 상품권 · 기프티콘 · 현금(사례비) · 물건 */
  function rewardTypeOf(item) {
    var reward = String(item.reward || '');
    if (item.category === 'overseas') return 'cash';
    if (item.category === 'research') return 'cash';
    if (/포인트|네이버페이|페이|캐시|적립/.test(reward)) return 'point';
    if (/상품권|금액권|온누리|문화상품권/.test(reward)) return 'voucher';
    if (/기프티콘|쿠폰|교환권|커피|아메리카노|치킨|피자|케이크|아이스|음료|베이커리|디저트/.test(reward)) return 'gift';
    if (/원|권|상품|박스|제품|화장품|세트/.test(reward)) return 'gift';
    return 'goods';
  }

  /** 참여 방식: 초간단 퀴즈 · 설문·투표 · SNS · 리서치·체험 */
  function methodOf(item) {
    if (item.category === 'research' || item.category === 'overseas') return 'research';
    var text = String(item.title || '') + ' ' + String(item.tag || '');
    if (/퀴즈|낱말|가로세로|초성|O\/X|OX|정답|빈칸/.test(text)) return 'quiz';
    if (/인스타|SNS|팔로우|댓글|유튜브|구독|리그램|해시태그|블로그/.test(text)) return 'sns';
    return 'survey';
  }

  /* 실제 조건 (등급·난이도 대신): scripts/home_report.py 의 condition_tags 와 같은 규칙 */
  var ATTACH_RE = /캡처|첨부|인증샷|구독\s*인증|이미지\s*업로드/;
  var INPERSON_RE = /대면|현장|본사|방문/;
  var CONSULT_RE = /좌담회/;
  var ONLINE_RE = /온라인/;

  function conditionText(item) {
    return [
      item.title || '',
      item.summary || '',
      item.tip || '',
      item.winners || '',
      (item.eligibility || []).join(' ')
    ].join(' ');
  }

  function conditionTags(item) {
    var text = conditionText(item);
    var tags = [];
    if (item.category === 'research' && (INPERSON_RE.test(text) || (CONSULT_RE.test(text) && !ONLINE_RE.test(text)))) {
      tags.push('대면 방문');
    }
    if (ATTACH_RE.test(text)) tags.push('캡처·첨부');
    var note = (item.difficulty && item.difficulty.note) || '';
    if (/자격|스크리닝/.test(note)) tags.push('자격 확인');
    var privacy = item.privacy || {};
    var fields = privacy.fields || [];
    if (privacy.login) tags.push('로그인 필요');
    if (fields.indexOf('주소') !== -1 || String(privacy.label || '').indexOf('주소') !== -1) tags.push('주소까지');
    var contactOnly = fields.length > 0 && fields.every(function (field) {
      return field === '성명' || field === '연락처';
    });
    if (contactOnly) tags.push('이름·연락처');
    return tags;
  }

  /** 카드의 '조건' 칩에는 개인정보 칩이 이미 보여 주는 항목을 빼고 실제 걸리는 조건만 */
  function cardConditionTags(item) {
    return conditionTags(item).filter(function (tag) {
      return tag === '대면 방문' || tag === '캡처·첨부' || tag === '자격 확인';
    });
  }

  function filterItems(items, options, now) {
    return items.filter(function (item) {
      if (options.category !== ALL && item.category !== options.category) return false;
      if (options.rewardType && options.rewardType !== ALL && rewardTypeOf(item) !== options.rewardType) return false;
      if (options.method && options.method !== ALL && methodOf(item) !== options.method) return false;
      if (!options.includeExpired && isExpired(item.deadline, now)) return false;
      return matchesQuery(item, options.query);
    });
  }

  function compareByTitle(a, b) {
    return String(a.title).localeCompare(String(b.title), 'ko');
  }

  /** 금액 표기(예: '1만5천원', '5,000원')를 찾는 패턴. */
  var MONEY_RE = /(\d[\d,]*\s*(?:만\s*(?:\d+\s*천)?|천)?\s*원)/;

  function formatWon(value) {
    return String(value).replace(/\B(?=(\d{3})+(?!\d))/g, ',') + '원';
  }

  /** 경품 문구에서 금액만 짧게 뽑는다. 없으면 빈 문자열. */
  function priceToken(text) {
    var match = MONEY_RE.exec(String(text == null ? '' : text));
    return match ? match[1].replace(/\s+/g, '') : '';
  }

  function shortTitle(text, limit) {
    var value = String(text == null ? '' : text).trim();
    if (value.length <= limit) return value;
    return value.slice(0, limit - 1).trim() + '…';
  }

  /**
   * 경품 문구에서 원화 금액을 뽑아낸다.
   * "15만원" → 150000, "1만5천원" → 15000, "5천원" → 5000, "2,000원" → 2000.
   * 금액이 적혀 있지 않은 문구(예: "모바일 상품권", "홍보물품")는 null.
   * 여러 금액이 섞인 문구(예: "네이버페이 1만원·투썸")는 가장 큰 값을 쓴다.
   */
  function parseRewardValue(text) {
    if (!text) return null;
    var source = String(text).replace(/,/g, '');
    var values = [];
    var manWon = /(\d+)\s*만(?:\s*(\d+)\s*천)?\s*원?/g;
    var match = manWon.exec(source);
    while (match) {
      values.push(parseInt(match[1], 10) * 10000 + (match[2] ? parseInt(match[2], 10) * 1000 : 0));
      match = manWon.exec(source);
    }
    var cheonWon = /(\d+)\s*천\s*원/g;
    match = cheonWon.exec(source);
    while (match) {
      values.push(parseInt(match[1], 10) * 1000);
      match = cheonWon.exec(source);
    }
    var won = /(\d+)\s*원/g;
    match = won.exec(source);
    while (match) {
      values.push(parseInt(match[1], 10));
      match = won.exec(source);
    }
    var filtered = values.filter(function (value) {
      return value > 0;
    });
    return filtered.length ? Math.max.apply(null, filtered) : null;
  }

  function compareByReward(a, b, direction) {
    var left = parseRewardValue(a.reward);
    var right = parseRewardValue(b.reward);
    // 금액을 알 수 없는 항목은 어느 방향이든 뒤로 보낸다.
    if (left === null && right === null) return compareByDeadline(a, b, 1);
    if (left === null) return 1;
    if (right === null) return -1;
    if (left === right) return compareByDeadline(a, b, 1);
    return (left - right) * direction;
  }

  function compareByDeadline(a, b, direction) {
    var left = parseDate(a.deadline);
    var right = parseDate(b.deadline);
    if (!left && !right) return compareByTitle(a, b);
    if (!left) return 1;
    if (!right) return -1;
    return (left.getTime() - right.getTime()) * direction;
  }

  function sortItems(items, sort) {
    var copy = items.slice();
    if (sort === 'title') return copy.sort(compareByTitle);
    if (sort === 'reward-desc' || sort === 'reward-asc') {
      var direction = sort === 'reward-desc' ? -1 : 1;
      return copy.sort(function (a, b) {
        return compareByReward(a, b, direction);
      });
    }
    return copy.sort(function (a, b) {
      return compareByDeadline(a, b, sort === 'deadline-desc' ? -1 : 1);
    });
  }

  function categoryLabel(id) {
    var found = state.categories.find(function (category) {
      return category.id === id;
    });
    return found ? found.label : '기타';
  }

  /** 빠른 필터 칩의 보이는 이름(개수 숫자 제외). */
  function chipLabel(group, value) {
    var chips = (dom.filterChips && dom.filterChips[group]) || [];
    for (var i = 0; i < chips.length; i += 1) {
      if (chips[i].dataset[group] === value) return chips[i].dataset.label || value;
    }
    return value;
  }

  function countByCategory(items) {
    var counts = { all: items.length, vote: 0, gift: 0, research: 0, overseas: 0 };
    items.forEach(function (item) {
      if (Object.prototype.hasOwnProperty.call(counts, item.category)) counts[item.category] += 1;
    });
    return counts;
  }

  /* 3) DOM 헬퍼 -------------------------------------------------- */

  function el(tag, options, children) {
    var node = document.createElement(tag);
    var config = options || {};
    if (config.className) node.className = config.className;
    if (config.text != null) node.textContent = String(config.text);
    if (config.attrs) {
      Object.keys(config.attrs).forEach(function (key) {
        var value = config.attrs[key];
        if (value !== null && value !== undefined) node.setAttribute(key, String(value));
      });
    }
    if (config.dataset) {
      Object.keys(config.dataset).forEach(function (key) {
        node.dataset[key] = config.dataset[key];
      });
    }
    [].concat(children || []).forEach(function (child) {
      if (child === null || child === undefined) return;
      node.append(child);
    });
    return node;
  }

  function externalLink(href, text, extra) {
    var extras = extra || {};
    var options = {
      text: text,
      attrs: { href: safeUrl(href), target: '_blank', rel: 'noopener noreferrer' }
    };
    if (extras.className) options.className = extras.className;
    Object.keys(extras).forEach(function (key) {
      if (key === 'className') return;
      options.attrs[key] = extras[key];
    });
    return el('a', options);
  }

  function clear(node) {
    while (node.firstChild) node.removeChild(node.firstChild);
  }

  function isPlainClick(event) {
    return (
      event.button === 0 &&
      !event.metaKey &&
      !event.ctrlKey &&
      !event.shiftKey &&
      !event.altKey
    );
  }

  /**
   * 링크로 쓸 수 있는 주소만 통과시킨다.
   * http(s)와 같은 사이트의 상대 경로만 허용하고 javascript:, data:, vbscript:
   * 처럼 스크립트가 실행될 수 있는 스킴은 빈 문자열로 막는다.
   */
  function safeUrl(url, fallback) {
    var raw = typeof url === 'string' ? url.trim() : '';
    if (!raw) return fallback || '';
    try {
      var parsed = new URL(raw, window.location.origin);
      if (parsed.protocol === 'http:' || parsed.protocol === 'https:') {
        return parsed.href;
      }
    } catch (error) {
      return fallback || '';
    }
    return fallback || '';
  }

  function hostOf(url) {
    var safe = safeUrl(url);
    if (!safe) return '';
    try {
      return new URL(safe).hostname.replace(/^www\./, '');
    } catch (error) {
      return '';
    }
  }

  /** 공유할 수 있는 절대 주소. 개별 공고는 /events/<id>.html 정적 페이지다. */
  function absoluteSurveyUrl(item) {
    if (!item) return window.location.origin + '/';
    return window.location.origin + '/events/' + encodeURIComponent(item.id) + '.html';
  }

  /** 카드·공유 문구에 쓰는 한 줄 요약. */
  function shareText(item) {
    if (!item) return '마감 임박 순으로 정리한 공공기관 설문·경품 이벤트 목록이에요.';
    return (
      (item.deadline ? formatDeadline(item.deadline) : '상시') +
      ' 마감 · ' +
      (item.reward || '경품 공고') +
      ' — ' +
      item.organizer
    );
  }

  /* 4) 렌더러 ---------------------------------------------------- */

  function renderDeadline(item, now) {
    var days = daysLeft(item.deadline, now);
    var note = item.deadline ? formatDeadline(item.deadline) : item.deadlineNote || '상시';
    return el('div', { className: 'dday', attrs: { 'data-urgency': urgencyOf(days) } }, [
      el('span', { className: 'num', text: ddayLabel(days) }),
      el('span', { className: 'date', text: note })
    ]);
  }

  function renderReward(item) {
    var parts = [];
    if (item.reward) {
      parts.push(
        el('span', {}, [
          el('span', { className: 'k', text: '경품' }),
          el('span', { className: 'amount' }, moneyNodes(item.reward))
        ])
      );
    }
    if (item.winners) {
      parts.push(
        el('span', { className: 'winners' }, [
          el('span', { className: 'k', text: '당첨' }),
          el('b', { text: item.winners })
        ])
      );
    }
    return parts.length ? el('p', { className: 'item-reward' }, parts) : null;
  }

  /** 금액 표기만 고정폭 숫자 배지처럼 강조한다. */
  function moneyNodes(text) {
    var source = String(text == null ? '' : text);
    var nodes = [];
    var index = 0;
    var pattern = new RegExp(MONEY_RE.source, 'g');
    var match = pattern.exec(source);
    while (match) {
      if (match.index > index) nodes.push(document.createTextNode(source.slice(index, match.index)));
      nodes.push(el('b', { className: 'px', text: match[1] }));
      index = match.index + match[1].length;
      match = pattern.exec(source);
    }
    if (index < source.length) nodes.push(document.createTextNode(source.slice(index)));
    return nodes;
  }

  function renderEligibility(item) {
    if (!item.eligibility || !item.eligibility.length) return null;
    return el(
      'ul',
      { className: 'eligibility' },
      item.eligibility.map(function (label) {
        return el('li', { text: label });
      })
    );
  }

  function renderAction(item) {
    var minutes = item.estimatedMinutes
      ? el('span', { className: 'minutes', text: '약 ' + item.estimatedMinutes + '분' })
      : null;
    var more = el('a', {
      className: 'item-more',
      text: '자세히 보기',
      attrs: { href: detailHref(item.id), tabindex: '-1', 'aria-hidden': 'true' }
    });
    var button = externalLink(item.url, '참여하기', {
      className: 'go-btn',
      'aria-label': item.title + ' 참여 페이지 새 창에서 열기'
    });
    return el('div', { className: 'item-go' }, [minutes, more, button]);
  }

  function renderThumb(item) {
    if (!item.thumb) return null;
    var thumbUrl = safeUrl(item.thumb);
    if (!thumbUrl) return null;
    var img = el('img', {
      className: 'item-thumb',
      attrs: {
        src: thumbUrl,
        alt: '',
        width: '320',
        height: '180',
        loading: 'lazy',
        decoding: 'async'
      }
    });
    // 이미지가 깨지면 카드에서 조용히 빼고 텍스트만 남긴다.
    img.addEventListener('error', function () {
      if (img.parentNode) img.parentNode.removeChild(img);
    });
    return img;
  }

  function renderMeta(item) {
    var chips = [];
    var chance = item.winChance || null;
    if (chance && chance.label) {
      chips.push(
        el('li', { className: 'meta-chip is-chance', dataset: { level: chance.level || 'unknown' } }, [
          el('span', { className: 'k', text: '당첨확률' }),
          el('b', { text: chance.label }),
          chance.note ? el('em', { text: chance.note }) : null
        ])
      );
    }
    if (item.estimatedMinutes) {
      chips.push(
        el('li', { className: 'meta-chip' }, [
          el('span', { className: 'k', text: '소요' }),
          el('b', { text: '약 ' + item.estimatedMinutes + '분' })
        ])
      );
    }
    var privacy = item.privacy || null;
    if (privacy && privacy.label) {
      chips.push(
        el('li', { className: 'meta-chip is-privacy', dataset: { level: privacy.level || 'unknown' } }, [
          el('span', { className: 'k', text: '개인정보' }),
          el('b', { text: privacy.label })
        ])
      );
    }
    var conditionTagsOnCard = cardConditionTags(item);
    if (conditionTagsOnCard.length) {
      chips.push(
        el('li', { className: 'meta-chip is-condition' }, [
          el('span', { className: 'k', text: '조건' }),
          el('b', { text: conditionTagsOnCard.join(' · ') })
        ])
      );
    }
    if (!chips.length) return null;
    return el('ul', { className: 'item-meta', attrs: { 'aria-label': '미리보기 정보' } }, chips);
  }

  function renderItem(item, now) {
    var head = el('div', { className: 'item-head' }, [
      el('span', { className: 'cat', text: categoryLabel(item.category) }),
      el('span', { className: 'dim', text: '·', attrs: { 'aria-hidden': 'true' } }),
      el('span', { className: 'org', text: item.organizer })
    ]);

    var titleLink = el('a', {
      text: item.title,
      attrs: { href: detailHref(item.id), 'aria-label': item.title + ' 상세 보기' }
    });

    var body = el('div', { className: 'item-body' }, [
      renderThumb(item),
      el('div', { className: 'item-content' }, [
        el('h3', { className: 'item-title' }, [titleLink]),
        renderReward(item),
        renderMeta(item),
        item.summary ? el('p', { className: 'item-tip', text: item.summary }) : null,
        renderEligibility(item)
      ])
    ]);

    var foot = el('div', { className: 'item-foot' }, [renderDeadline(item, now), renderAction(item)]);

    var row = el(
      'li',
      {
        className: 'item is-card',
        dataset: {
          category: item.category,
          id: item.id,
          urgency: urgencyOf(daysLeft(item.deadline, now))
        }
      },
      [head, body, foot]
    );

    // 카드 어디를 눌러도 개별 공고 페이지로 이동한다(링크·버튼은 기본 동작 유지).
    row.addEventListener('click', function (event) {
      if (!event.target.closest || event.target.closest('a, button')) return;
      if (!isPlainClick(event)) return;
      window.location.href = detailHref(item.id);
    });

    return row;
  }

  function renderList(items) {
    var list = dom.list;
    clear(list);
    var fragment = document.createDocumentFragment();
    items.forEach(function (item) {
      fragment.append(renderItem(item, state.now));
    });
    list.append(fragment);
    list.setAttribute('aria-busy', 'false');
    dom.empty.hidden = items.length > 0;
    if (items.length === 0) renderEmptyMessage();
  }

  function renderEmptyMessage() {
    if (!dom.emptyDesc) return;
    var query = state.query.trim();
    var category = state.category === ALL ? '' : categoryLabel(state.category);
    if (query && category) {
      dom.emptyDesc.textContent =
        category + '에 ‘' + query + '’ 검색 결과가 없습니다. 검색어를 줄이거나 다른 카테고리를 눌러 보세요.';
    } else if (query) {
      dom.emptyDesc.textContent =
        '‘' + query + '’ 검색 결과가 없습니다. 기관 이름이나 경품으로 다시 찾아보세요.';
    } else if (category) {
      dom.emptyDesc.textContent =
        category + '에 지금 응모할 수 있는 항목이 없습니다. 다른 카테고리를 눌러 보세요.';
    } else {
      dom.emptyDesc.textContent = '검색어를 짧게 바꾸거나 필터를 초기화해 보세요.';
    }
  }

  function renderCounts(counts, visibleCount) {
    Object.keys(counts).forEach(function (key) {
      var node = document.querySelector('[data-count="' + key + '"]');
      if (node) node.textContent = String(counts[key]);
    });

    var label = state.category === ALL ? '전체' : categoryLabel(state.category);
    var extras = [];
    if (state.rewardType !== ALL) extras.push(chipLabel('reward', state.rewardType));
    if (state.method !== ALL) extras.push(chipLabel('method', state.method));
    var query = state.query.trim();
    // 좁은 화면의 고정 막대에서는 칸이 좁아 종류를 덧붙이지 않고 건수만 보여 준다(고른 칩은 막대에 표시됨).
    var narrow = window.matchMedia && window.matchMedia('(max-width: 760px)').matches;
    if (extras.length && !narrow) label += ' · ' + extras.join(' · ');
    if (query) {
      dom.resultCount.textContent = label + ' · ‘' + query + '’ ' + visibleCount + '건';
    } else {
      dom.resultCount.textContent = label + ' ' + visibleCount + '건';
    }
  }

  function renderStats(openItems, now) {
    var todayCount = 0;
    var weekCount = 0;
    var topReward = 0;
    openItems.forEach(function (item) {
      var days = daysLeft(item.deadline, now);
      if (days !== null) {
        if (days <= 0) todayCount += 1;
        if (days <= WEEK_DAYS) weekCount += 1;
      }
      var value = parseRewardValue(item.reward);
      if (value !== null && value > topReward) topReward = value;
    });
    setStat('open', openItems.length);
    setStat('today', todayCount, true);
    setStat('week', weekCount);
    setStat('top', topReward ? formatWon(topReward) : '—');
    var goTodayCount = document.getElementById('goTodayCount');
    if (goTodayCount) goTodayCount.textContent = String(todayCount);
  }

  function setStat(key, value, urgent) {
    var node = document.querySelector('[data-stat="' + key + '"]');
    if (!node) return;
    node.textContent = String(value);
    if (urgent) node.classList.toggle('is-urgent', Number(value) > 0);
  }

  function renderExpiredToggle(hiddenCount) {
    var button = dom.expiredToggle;
    if (!button) return;
    if (hiddenCount === 0 && !state.includeExpired) {
      button.hidden = true;
      return;
    }
    button.hidden = false;
    button.textContent = state.includeExpired ? '지난 항목 숨기기' : '지난 항목 ' + hiddenCount + '건 보기';
    button.setAttribute('aria-pressed', state.includeExpired ? 'true' : 'false');
  }

  /* 4a-2) 오늘 마감 하이라이트 · 빠른 필터 ------------------------ */

  /** 오늘 마감이 있으면 그것만, 없으면 7일 안에 닫히는 공고를 최대 4건. */
  function spotlightPick(openItems, now) {
    var todays = sortItems(
      openItems.filter(function (item) {
        return daysLeft(item.deadline, now) === 0;
      }),
      'deadline'
    );
    if (todays.length) return { kind: 'today', items: todays.slice(0, 4) };
    var soon = sortItems(
      openItems.filter(function (item) {
        var days = daysLeft(item.deadline, now);
        return days !== null && days > 0 && days <= WEEK_DAYS;
      }),
      'deadline'
    );
    return { kind: soon.length ? 'soon' : 'none', items: soon.slice(0, 4) };
  }

  function spotlightCard(item, now) {
    var days = daysLeft(item.deadline, now);
    var foot = el('span', { className: 'spot-foot' }, [
      el('span', {}, moneyNodes(item.reward || '경품 공고')),
      item.winners ? el('span', { className: 'sep', text: '·' }) : null,
      item.winners ? el('span', { text: item.winners }) : null,
      item.estimatedMinutes ? el('span', { className: 'sep', text: '·' }) : null,
      item.estimatedMinutes ? el('span', { text: '약 ' + item.estimatedMinutes + '분' }) : null
    ]);
    return el('li', { className: 'spot-card' }, [
      el('a', { attrs: { href: detailHref(item.id) } }, [
        el('span', { className: 'spot-top' }, [
          el('span', { className: 'spot-org', text: categoryLabel(item.category) + ' · ' + item.organizer }),
          el('span', { className: 'dday', attrs: { 'data-urgency': urgencyOf(days) } }, [
            el('span', { className: 'num', text: ddayLabel(days) }),
            el('span', { className: 'date', text: item.deadline ? formatDeadline(item.deadline) : '' })
          ])
        ]),
        el('strong', { className: 'spot-title', text: item.title }),
        foot
      ])
    ]);
  }

  function renderSpotlight(openItems) {
    if (!dom.spotlight || !dom.spotList) return;
    var pick = spotlightPick(openItems, state.now);
    if (!pick.items.length) {
      dom.spotlight.hidden = true;
      return;
    }
    dom.spotlight.hidden = false;
    if (dom.spotTitle) {
      dom.spotTitle.textContent = pick.kind === 'today' ? '오늘 마감' : '마감 임박';
    }
    if (dom.spotSub) {
      dom.spotSub.textContent =
        pick.kind === 'today'
          ? '오늘 안에 접수가 끝나는 공고입니다. 마감 시각을 확인하고 바로 참여하세요.'
          : '오늘 마감은 없습니다. 7일 안에 닫히는 공고부터 보여 드립니다.';
    }
    clear(dom.spotList);
    var fragment = document.createDocumentFragment();
    pick.items.forEach(function (item) {
      fragment.append(spotlightCard(item, state.now));
    });
    dom.spotList.append(fragment);
  }

  function renderFilterCounts(openItems) {
    ['reward', 'method'].forEach(function (group) {
      var counts = {};
      openItems.forEach(function (item) {
        var key = group === 'reward' ? rewardTypeOf(item) : methodOf(item);
        counts[key] = (counts[key] || 0) + 1;
      });
      counts.all = openItems.length;
      dom.filterChips[group].forEach(function (chip) {
        var node = chip.querySelector('.n');
        if (!node) return;
        var value = counts[chip.dataset[group]];
        node.textContent = value === undefined ? '0' : String(value);
      });
    });
  }

  function render() {
    var openItems = state.items.filter(function (item) {
      return !isExpired(item.deadline, state.now);
    });
    var hiddenExpired = state.items.length - openItems.length;
    var pool = state.includeExpired ? state.items : openItems;
    // 탭 개수는 현재 검색어 기준으로 계산해, 탭을 눌렀을 때 보이는 수와 맞춘다.
    var searched = pool.filter(function (item) {
      return matchesQuery(item, state.query);
    });
    var visible = sortItems(
      filterItems(
        pool,
        {
          category: state.category,
          rewardType: state.rewardType,
          method: state.method,
          query: state.query,
          includeExpired: state.includeExpired
        },
        state.now
      ),
      state.sort
    );

    renderList(visible);
    renderCounts(countByCategory(searched), visible.length);
    renderStats(openItems, state.now);
    renderExpiredToggle(hiddenExpired);
    renderSpotlight(openItems);
    renderFilterCounts(openItems);
  }

  /* 4a) 마감 시세 티커 ------------------------------------------- */

  /** 티커에 올릴 종목: 고단가 TOP 3 + 마감 임박(7일 내) 최대 9건. */
  function tickerQuotes(openItems, now) {
    var quotes = [];
    var used = {};
    var top = sortItems(
      openItems.filter(function (item) {
        return parseRewardValue(item.reward) !== null;
      }),
      'reward-desc'
    ).slice(0, 3);
    top.forEach(function (item) {
      used[item.id] = true;
      quotes.push({ item: item, kind: 'top' });
    });
    sortItems(openItems, 'deadline').some(function (item) {
      if (quotes.length >= 12) return true;
      if (used[item.id]) return false;
      var days = daysLeft(item.deadline, now);
      if (days === null || days < 0 || days > WEEK_DAYS) return false;
      used[item.id] = true;
      quotes.push({ item: item, kind: days === 0 ? 'today' : 'soon' });
      return false;
    });
    return quotes;
  }

  function tickerEntry(quote, interactive) {
    var item = quote.item;
    var days = daysLeft(item.deadline, state.now);
    var kickerText = quote.kind === 'top' ? '고단가' : quote.kind === 'today' ? '오늘 마감' : '마감 임박';
    var kickerClass = 'tick-kicker' + (quote.kind === 'top' ? ' is-top' : quote.kind === 'today' ? ' is-today' : '');
    var amount = priceToken(item.reward) || shortTitle(item.reward || '경품 공고', 10);

    var link = el(
      'a',
      {
        className: 'tick',
        attrs: {
          href: detailHref(item.id),
          title: item.title + ' · ' + item.organizer,
          tabindex: interactive ? null : '-1'
        }
      },
      [
        el('span', { className: kickerClass, text: kickerText }),
        el('span', { className: 'tick-org', text: item.organizer }),
        el('span', { className: 'tick-title', text: shortTitle(item.title, 28) }),
        el('span', { className: 'tick-amt', text: amount }),
        el('span', {
          className: 'tick-dday',
          text: ddayLabel(days),
          attrs: { 'data-urgency': urgencyOf(days) }
        })
      ]
    );
    return link;
  }

  /** 티커는 데이터를 받은 뒤 한 번만 그린다(필터와 무관한 전체 시세). */
  function buildTicker(openItems) {
    var group = dom.tickerGroup;
    var clone = dom.tickerClone;
    var track = dom.tickerTrack;
    if (!group || !clone || !track) return;

    clear(group);
    clear(clone);
    var quotes = tickerQuotes(openItems, state.now);

    if (!quotes.length) {
      group.append(el('span', { className: 'tick-empty', text: '지금 응모 가능한 공고가 없습니다. 새 공고가 올라오면 여기에 표시됩니다.' }));
      track.style.animation = 'none';
      return;
    }

    quotes.forEach(function (quote) {
      group.append(tickerEntry(quote, true));
      clone.append(tickerEntry(quote, false));
    });

    // 종목 수에 맞춰 흐르는 속도를 정한다(한 종목당 꼬박 6초).
    track.style.animationDuration = Math.max(48, quotes.length * 6) + 's';
  }

  /* 4b) 상세 뷰 -------------------------------------------------- */

  function detailHref(id) {
    return 'events/' + encodeURIComponent(id) + '.html';
  }

  function listHref() {
    var params = new URLSearchParams(window.location.search);
    params.delete('survey');
    var query = params.toString();
    return window.location.pathname + (query ? '?' + query : '');
  }

  function readSurveyIdFromUrl() {
    var params = new URLSearchParams(window.location.search);
    return params.get('survey') || '';
  }

  function findItem(id) {
    for (var i = 0; i < state.items.length; i += 1) {
      if (state.items[i].id === id) return state.items[i];
    }
    return null;
  }

  function isOpen(item, now) {
    return !isExpired(item.deadline, now);
  }

  /** 같은 카테고리의 마감 임박 공고를 먼저, 모자라면 다른 카테고리로 채운다. */
  function similarItems(item, limit) {
    var pool = state.items.filter(function (other) {
      return other.id !== item.id && isOpen(other, state.now);
    });
    var same = pool.filter(function (other) {
      return other.category === item.category;
    });
    var rest = pool.filter(function (other) {
      return other.category !== item.category;
    });
    return sortItems(same, 'deadline').concat(sortItems(rest, 'deadline')).slice(0, limit);
  }

  /** 마감 임박순으로 정렬한 목록에서 바로 앞·뒤 공고. */
  function neighbours(item) {
    var pool = state.items.filter(function (other) {
      return isOpen(other, state.now);
    });
    var present = pool.some(function (other) {
      return other.id === item.id;
    });
    if (!present) pool = state.items.slice();
    var ordered = sortItems(pool, 'deadline');
    var index = -1;
    ordered.some(function (other, position) {
      if (other.id === item.id) {
        index = position;
        return true;
      }
      return false;
    });
    return {
      prev: index > 0 ? ordered[index - 1] : null,
      next: index > -1 && index < ordered.length - 1 ? ordered[index + 1] : null
    };
  }

  function detailSection(title, children) {
    return el('section', { className: 'detail-section' }, [el('h2', { text: title })].concat(children));
  }

  function backButton() {
    var button = el('button', { className: 'detail-back', text: '← 공고 목록으로', attrs: { type: 'button' } });
    button.addEventListener('click', function () {
      closeDetail();
    });
    return button;
  }

  function factCell(term, value, sub, urgent) {
    var dd = el('dd', { text: value });
    if (sub) dd.append(el('span', { className: 'sub' + (urgent ? ' is-urgent' : ''), text: sub }));
    return el('div', {}, [el('dt', { text: term }), dd]);
  }

  /* 공유 버튼 ----------------------------------------------------- */

  function iconSpan(markup) {
    var span = document.createElement('span');
    span.className = 'share-action-icon';
    span.setAttribute('aria-hidden', 'true');
    span.innerHTML = markup;
    return span;
  }

  function copyLinkIcon() {
    return iconSpan(
      '<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6">' +
        '<rect x="7.5" y="7.5" width="9" height="9" rx="1.6"></rect>' +
        '<path d="M12.5 4.5H4.6A1.1 1.1 0 0 0 3.5 5.6v7.9" stroke-linecap="round"></path>' +
        '</svg>'
    );
  }

  function shareIcon() {
    return iconSpan(
      '<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6">' +
        '<path d="M7.6 11.4l4.8-2.8M7.6 8.6l4.8 2.8" stroke-linecap="round"></path>' +
        '<circle cx="5.2" cy="10" r="2"></circle>' +
        '<circle cx="14.8" cy="6.6" r="2"></circle>' +
        '<circle cx="14.8" cy="13.4" r="2"></circle>' +
        '</svg>'
    );
  }

  function copyLink(url, message) {
    copyText(url).then(function (ok) {
      showToast(
        ok
          ? message || '링크를 복사했어요. 붙여넣기로 공유하세요.'
          : '링크 복사에 실패했어요. 주소창의 주소를 복사해 주세요.'
      );
    });
  }

  /** 기기의 기본 공유 화면을 연다. 지원하지 않으면 링크 복사로 대신한다. */
  function nativeShare(data, fallbackUrl, message) {
    if (navigator.share) {
      navigator
        .share(data)
        .catch(function (error) {
          if (error && error.name === 'AbortError') return;
          copyLink(fallbackUrl, message);
        });
      return true;
    }
    return false;
  }

  function detailShare(item) {
    var url = absoluteSurveyUrl(item);

    var copyButton = el('button', { className: 'share-action', attrs: { type: 'button' } }, [
      copyLinkIcon(),
      el('span', { text: '공고 링크 복사' })
    ]);
    copyButton.addEventListener('click', function () {
      copyLink(url, '공고 링크를 복사했어요. 붙여넣기로 보내세요.');
    });

    var shareButton = el('button', { className: 'share-action', attrs: { type: 'button' } }, [
      shareIcon(),
      el('span', { text: '공유하기' })
    ]);
    shareButton.addEventListener('click', function () {
      var data = { title: item.title + ' | 앤서픽', text: shareText(item), url: url };
      if (!nativeShare(data, url, '공고 링크를 복사했어요. 붙여넣기로 보내세요.')) {
        copyLink(url, '공고 링크를 복사했어요. 붙여넣기로 보내세요.');
      }
    });

    return el('div', { className: 'detail-share' }, [
      el('span', { className: 'detail-share-label', text: '지인에게 보내기' }),
      copyButton,
      shareButton
    ]);
  }

  function detailChecks(item, expired) {
    var checks = [];
    if (item.deadline) {
      checks.push(
        '마감은 ' + formatDeadline(item.deadline) + '입니다. 마감 직전에는 폼이 느려지거나 닫히는 경우가 있어 미리 응모하는 편이 안전합니다.'
      );
    } else {
      checks.push('마감일이 따로 적히지 않은 상시 모집 공고입니다. 공식 페이지에서 현재 모집 여부를 확인하세요.');
    }
    var host = hostOf(item.url);
    if (host) {
      checks.push('참여 링크가 여는 주소는 ' + host + '입니다. 주최 기관의 공식 도메인인지 확인하세요.');
    }
    checks.push(
      '이름·휴대전화번호는 당첨 연락에 필요한 정보입니다. 주민등록번호·계좌 비밀번호·신분증 사진을 요구하면 응모하지 마세요.'
    );
    if (item.deadlineNote && /발표|당첨/.test(item.deadlineNote)) {
      checks.push(item.deadlineNote + '. 발표일이 지나도 연락이 없으면 기관 공지를 확인하세요.');
    } else if (!expired) {
      checks.push('당첨자는 개별 연락이나 기관 홈페이지 공지로 발표됩니다. 응모 뒤에도 공지를 한 번 확인해 두세요.');
    }
    return el(
      'ol',
      { className: 'detail-checks' },
      checks.map(function (text) {
        return el('li', { text: text });
      })
    );
  }

  function guideSection(item) {
    var guides = GUIDE_LINKS[item.category] || GUIDE_LINKS.vote;
    var rows = guides.map(function (guide) {
      return el('li', {}, [
        el('a', { attrs: { href: guide.href } }, [
          el('span', { text: guide.title }),
          el('span', { className: 'kicker', text: guide.kicker })
        ])
      ]);
    });
    rows.push(
      el('li', {}, [
        el('a', { attrs: { href: 'guides/' } }, [
          el('span', { text: '설문참여 꿀팁 전체 보기' }),
          el('span', { className: 'kicker', text: '3편' })
        ])
      ])
    );
    return el('section', { className: 'detail-guides' }, [
      el('h2', { text: '함께 읽으면 좋은 글' }),
      el('ul', { className: 'detail-link-list' }, rows)
    ]);
  }

  function similarSection(item) {
    var list = similarItems(item, 3);
    if (!list.length) return null;
    var rows = list.map(function (other) {
      var days = daysLeft(other.deadline, state.now);
      var link = el('a', { attrs: { href: detailHref(other.id) } }, [
        el('span', { text: other.title }),
        el('span', {
          className: 'dday-inline',
          text: ddayLabel(days),
          attrs: { 'data-urgency': urgencyOf(days) }
        })
      ]);
      return el('li', {}, [link]);
    });
    return el('section', { className: 'detail-more' }, [
      el('h2', { text: '비슷한 마감 임박 공고' }),
      el('ul', { className: 'detail-link-list' }, rows)
    ]);
  }

  function pagerSection(item) {
    var near = neighbours(item);
    var links = [];
    if (near.prev) {
      var prevLink = el('a', { className: 'is-prev', attrs: { href: detailHref(near.prev.id) } }, [
        el('span', { className: 'dir', text: '← 이전 공고' }),
        el('strong', { text: near.prev.title })
      ]);
      links.push(prevLink);
    }
    if (near.next) {
      var nextLink = el('a', { className: 'is-next', attrs: { href: detailHref(near.next.id) } }, [
        el('span', { className: 'dir', text: '다음 공고 →' }),
        el('strong', { text: near.next.title })
      ]);
      links.push(nextLink);
    }
    var nodes = [];
    if (links.length) {
      nodes.push(el('nav', { className: 'detail-pager', attrs: { 'aria-label': '이전·다음 공고' } }, links));
    }
    var back = el('a', { text: '← 공고 목록으로 돌아가기', attrs: { href: listHref() } });
    back.addEventListener('click', function (event) {
      if (!isPlainClick(event)) return;
      event.preventDefault();
      closeDetail();
    });
    nodes.push(el('p', { className: 'detail-backline' }, [back]));
    return el('div', {}, nodes);
  }

  function buildDetail(item) {
    if (!item) {
      var noticeBack = el('a', { className: 'btn', text: '공고 목록으로 돌아가기', attrs: { href: listHref() } });
      noticeBack.addEventListener('click', function (event) {
        if (!isPlainClick(event)) return;
        event.preventDefault();
        closeDetail();
      });
      return el('div', { className: 'wrap detail-wrap detail-notice' }, [
        backButton(),
        el('h1', { text: '공고를 찾을 수 없습니다', attrs: { id: 'detailTitle', tabindex: '-1' } }),
        el('p', { text: '주소의 공고 번호가 목록에 없습니다. 마감되어 내려갔거나 잘못된 링크일 수 있습니다.' }),
        noticeBack
      ]);
    }

    var days = daysLeft(item.deadline, state.now);
    var expired = isExpired(item.deadline, state.now);
    var deadlineValue = item.deadline ? formatDeadline(item.deadline) : '상시';
    var deadlineSub = [];
    if (item.deadline) deadlineSub.push(ddayLabel(days));
    if (item.deadlineNote) deadlineSub.push(item.deadlineNote);
    var urgent = days !== null && days >= 0 && days <= SOON_DAYS;
    var host = hostOf(item.url);

    var badges = el('div', { className: 'detail-badges' }, [
      el('span', { className: 'badge is-cat', text: categoryLabel(item.category) }),
      host ? el('span', { className: 'badge is-source', text: '출처 · ' + host }) : null,
      expired ? el('span', { className: 'badge', text: '마감' }) : null
    ]);

    var title = el('h1', {
      className: 'detail-title',
      text: item.title,
      attrs: { id: 'detailTitle', tabindex: '-1' }
    });

    var org = el('p', {
      className: 'detail-org',
      text: '주최 ' + item.organizer + (item.tag ? ' · ' + item.tag : '')
    });

    var facts = el('dl', { className: 'detail-facts' }, [
      factCell('경품', item.reward || '공고 참조'),
      factCell('당첨 인원', item.winners || '공고 참조'),
      factCell('마감', deadlineValue, deadlineSub.join(' · '), urgent),
      factCell('예상 소요', item.estimatedMinutes ? '약 ' + item.estimatedMinutes + '분' : '공고 참조'),
      factCell(
        '당첨확률',
        item.winChance && item.winChance.label ? item.winChance.label : '공고 참조',
        item.winChance && item.winChance.note ? item.winChance.note : ''
      ),
      factCell(
        '개인정보',
        item.privacy && item.privacy.label ? item.privacy.label : '공고 참조',
        item.privacy && item.privacy.login ? '로그인 필요' : ''
      ),
      factCell(
        '참여 조건',
        conditionTags(item).length
          ? conditionTags(item).join(' · ')
          : (item.difficulty && item.difficulty.note ? item.difficulty.note : '공고 참조'),
        conditionTags(item).length && item.difficulty && item.difficulty.note ? item.difficulty.note : ''
      )
    ]);

    var sections = [];

    sections.push(
      detailSection('이런 조사입니다', [
        el('p', {
          text:
            item.summary ||
            item.title + ' 공고입니다. 자세한 내용과 참여 방법은 주최 기관의 공식 페이지에서 확인하세요.'
        })
      ])
    );

    if (item.eligibility && item.eligibility.length) {
      sections.push(
        detailSection('참여 조건', [
          el(
            'ul',
            { className: 'detail-list' },
            item.eligibility.map(function (label) {
              return el('li', { text: label });
            })
          )
        ])
      );
    } else {
      sections.push(
        detailSection('참여 조건', [
          el('p', { text: '공고에 따로 적힌 참여 조건은 없습니다. 공식 페이지에서 대상과 유의 사항을 한 번 더 확인하세요.' })
        ])
      );
    }

    if (item.tip) {
      sections.push(detailSection('이렇게 참여하면 빠릅니다', [el('p', { text: item.tip })]));
    }

    sections.push(detailSection('참여 전에 확인할 것', [detailChecks(item, expired)]));

    var ctaUrl = safeUrl(item.url);
    var cta = ctaUrl
      ? el('a', {
          className: 'detail-cta' + (expired ? ' is-past' : ''),
          text: expired ? '공식 페이지 열어보기' : '공식 페이지에서 참여하기',
          attrs: { href: ctaUrl, target: '_blank', rel: 'noopener noreferrer' }
        })
      : el('span', {
          className: 'detail-cta is-past',
          text: '공식 페이지 주소를 확인할 수 없습니다'
        });

    var ctaBlock = el('div', { className: 'detail-cta-block' }, [
      cta,
      el('p', {
        className: 'detail-cta-note',
        text: expired
          ? '마감 시각이 지난 공고입니다. 주최 기관의 공지로 다시 열렸는지 확인해 보세요.'
          : '주최 기관의 공식 페이지가 새 창에서 열립니다. 마감·경품 조건은 공지가 우선합니다.'
      }),
      detailShare(item)
    ]);

    var wrapper = el('div', { className: 'wrap detail-wrap' }, [
      backButton(),
      badges,
      title,
      org,
      facts,
      el('div', {}, sections),
      ctaBlock,
      guideSection(item),
      similarSection(item),
      pagerSection(item)
    ]);

    return wrapper;
  }

  function renderDetail(item) {
    var view = dom.detailView;
    clear(view);
    view.append(buildDetail(item));
  }

  function focusDetailHeading() {
    var heading = dom.detailView.querySelector('#detailTitle');
    if (!heading) return;
    try {
      heading.focus({ preventScroll: true });
    } catch (error) {
      heading.focus();
    }
  }

  function openDetail(id, options) {
    var opts = options || {};
    var item = findItem(id);
    if (state.detailId === null) state.listScrollY = window.scrollY;
    state.detailId = id;
    state.lastOpenedId = id;

    renderDetail(item);
    document.body.classList.add('is-detail');
    dom.listView.hidden = true;
    dom.detailView.hidden = false;

    if (opts.push !== false) {
      var params = new URLSearchParams(window.location.search);
      params.set('survey', id);
      window.history.pushState({ survey: id }, '', window.location.pathname + '?' + params.toString());
    }

    document.title = item ? item.title + ' | 앤서픽' : '공고를 찾을 수 없습니다 | 앤서픽';

    if (opts.restoreScroll !== true) window.scrollTo(0, 0);
    focusDetailHeading();
  }

  function closeDetail(options) {
    var opts = options || {};
    if (state.detailId === null) return;

    state.detailId = null;
    document.body.classList.remove('is-detail');
    dom.detailView.hidden = true;
    clear(dom.detailView);
    dom.listView.hidden = false;
    document.title = DEFAULT_TITLE;

    if (opts.updateUrl !== false) {
      var params = new URLSearchParams(window.location.search);
      params.delete('survey');
      var query = params.toString();
      window.history.replaceState(null, '', window.location.pathname + (query ? '?' + query : ''));
    }

    window.scrollTo(0, state.listScrollY || 0);

    var focusId = state.lastOpenedId;
    if (!focusId || !dom.list) return;
    var card = null;
    Array.prototype.some.call(dom.list.children, function (li) {
      if (li.dataset && li.dataset.id === focusId) {
        card = li;
        return true;
      }
      return false;
    });
    var link = card ? card.querySelector('.item-title a') : null;
    if (!link) return;
    try {
      link.focus({ preventScroll: true });
    } catch (error) {
      link.focus();
    }
  }

  /* 5) 이벤트 ---------------------------------------------------- */

  function setCategory(category) {
    state.category = category;
    dom.chips.forEach(function (chip) {
      chip.setAttribute('aria-pressed', chip.dataset.cat === category ? 'true' : 'false');
    });
    syncUrl();
    render();
  }

  function syncUrl() {
    if (!window.history || !window.history.replaceState) return;
    var url = new URL(window.location.href);
    if (state.category === ALL) url.searchParams.delete('cat');
    else url.searchParams.set('cat', state.category);
    if (state.query.trim()) url.searchParams.set('q', state.query);
    else url.searchParams.delete('q');
    if (state.sort && state.sort !== 'deadline') url.searchParams.set('sort', state.sort);
    else url.searchParams.delete('sort');
    window.history.replaceState(null, '', url.toString());
  }

  function readCategoryFromUrl() {
    var params = new URLSearchParams(window.location.search);
    var cat = params.get('cat');
    var known = state.categories.some(function (category) {
      return category.id === cat;
    });
    return known ? cat : ALL;
  }

  function readQueryFromUrl() {
    var params = new URLSearchParams(window.location.search);
    var query = params.get('q');
    return query ? query : '';
  }

  var SORT_KEYS = ['deadline', 'deadline-desc', 'reward-desc', 'reward-asc', 'title'];

  function readSortFromUrl() {
    var params = new URLSearchParams(window.location.search);
    var sort = params.get('sort');
    return SORT_KEYS.indexOf(sort) !== -1 ? sort : 'deadline';
  }

  function debounce(fn, wait) {
    var timer = null;
    return function () {
      var args = arguments;
      window.clearTimeout(timer);
      timer = window.setTimeout(function () {
        fn.apply(null, args);
      }, wait);
    };
  }

  function bindEvents() {
    dom.chips.forEach(function (chip) {
      chip.addEventListener('click', function () {
        setCategory(chip.dataset.cat);
      });
    });

    dom.search.addEventListener(
      'input',
      debounce(function (event) {
        state.query = event.target.value;
        syncUrl();
        render();
      }, SEARCH_DEBOUNCE_MS)
    );

    dom.sort.addEventListener('change', function (event) {
      state.sort = event.target.value;
      syncUrl();
      render();
    });

    ['reward', 'method'].forEach(function (group) {
      dom.filterChips[group].forEach(function (chip) {
        chip.addEventListener('click', function () {
          if (group === 'reward') state.rewardType = chip.dataset.reward;
          else state.method = chip.dataset.method;
          dom.filterChips[group].forEach(function (other) {
            other.setAttribute('aria-pressed', other === chip ? 'true' : 'false');
          });
          render();
        });
      });
    });

    dom.resetFilters.addEventListener('click', function () {
      state.query = '';
      dom.search.value = '';
      dom.sort.value = 'deadline';
      state.sort = 'deadline';
      state.rewardType = ALL;
      state.method = ALL;
      ['reward', 'method'].forEach(function (group) {
        dom.filterChips[group].forEach(function (chip) {
          chip.setAttribute('aria-pressed', chip.dataset[group] === ALL ? 'true' : 'false');
        });
      });
      setCategory(ALL);
      dom.search.focus();
    });

    if (dom.expiredToggle) {
      dom.expiredToggle.addEventListener('click', function () {
        state.includeExpired = !state.includeExpired;
        render();
      });
    }

    if (dom.sharePage) {
      dom.sharePage.addEventListener('click', sharePage);
    }

    if (dom.copyPageLink) {
      dom.copyPageLink.addEventListener('click', function () {
        copyLink(window.location.href);
      });
    }

    window.addEventListener('popstate', function () {
      var surveyId = readSurveyIdFromUrl();
      if (surveyId) {
        if (surveyId !== state.detailId) openDetail(surveyId, { push: false });
        return;
      }
      if (state.detailId) closeDetail({ updateUrl: false });
      syncListFromUrl();
    });

    // 상세를 보는 중에 Esc 를 누르면 목록으로 돌아간다.
    document.addEventListener('keydown', function (event) {
      if (event.key !== 'Escape' || !state.detailId) return;
      closeDetail();
    });

    // 상세를 보는 중에 헤더·푸터의 '목록' 링크를 누르면 목록으로 돌아간다.
    document.addEventListener('click', function (event) {
      if (!state.detailId || !event.target.closest) return;
      var link = event.target.closest('a[href="#list"]');
      if (!link) return;
      event.preventDefault();
      closeDetail();
    });
  }

  function syncListFromUrl() {
    state.category = readCategoryFromUrl();
    state.query = readQueryFromUrl();
    state.sort = readSortFromUrl();
    if (dom.search) dom.search.value = state.query;
    if (dom.sort) dom.sort.value = state.sort;
    dom.chips.forEach(function (chip) {
      chip.setAttribute('aria-pressed', chip.dataset.cat === state.category ? 'true' : 'false');
    });
    render();
  }

  /* 공유 ---------------------------------------------------------- */

  function showToast(message) {
    if (!dom.toast) return;
    dom.toast.textContent = message;
    dom.toast.classList.add('is-on');
    window.clearTimeout(showToast.timer);
    showToast.timer = window.setTimeout(function () {
      dom.toast.classList.remove('is-on');
    }, 2600);
  }

  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text).then(
        function () {
          return true;
        },
        function () {
          return legacyCopy(text);
        }
      );
    }
    return Promise.resolve(legacyCopy(text));
  }

  function legacyCopy(text) {
    try {
      var area = document.createElement('textarea');
      area.value = text;
      area.setAttribute('readonly', '');
      area.style.position = 'fixed';
      area.style.top = '-1000px';
      area.style.opacity = '0';
      document.body.appendChild(area);
      area.select();
      area.setSelectionRange(0, text.length);
      var ok = document.execCommand('copy');
      document.body.removeChild(area);
      return ok;
    } catch (error) {
      return false;
    }
  }

  function sharePage() {
    var url = window.location.href;
    var item = state.detailId ? findItem(state.detailId) : null;
    if (item) url = absoluteSurveyUrl(item);
    var shareData = item
      ? { title: item.title + ' | 앤서픽', text: shareText(item), url: url }
      : {
          title: '공공기관 설문조사·경품 이벤트 모음 | 앤서픽',
          text: '마감 임박 순으로 정리한 공공기관 설문·경품 이벤트 목록이에요.',
          url: url
        };

    if (nativeShare(shareData, url)) return;
    copyLink(url);
  }

  /* 6) 부트스트랩 ------------------------------------------------- */

  function cacheDom() {
    dom.list = document.getElementById('list');
    dom.chips = Array.prototype.slice.call(document.querySelectorAll('.tab[data-cat]'));
    dom.search = document.getElementById('search');
    dom.sort = document.getElementById('sort');
    dom.resultCount = document.getElementById('resultCount');
    dom.empty = document.getElementById('emptyState');
    dom.emptyTitle = document.getElementById('emptyTitle');
    dom.emptyDesc = document.getElementById('emptyDesc');
    dom.resetFilters = document.getElementById('resetFilters');
    dom.expiredToggle = document.getElementById('expiredToggle');
    dom.sharePage = document.getElementById('sharePage');
    dom.copyPageLink = document.getElementById('copyPageLink');
    dom.toast = document.getElementById('toast');
    dom.updatedStamp = document.getElementById('updatedStamp');
    dom.listView = document.getElementById('listView');
    dom.detailView = document.getElementById('detailView');
    dom.tickerTrack = document.getElementById('tickerTrack');
    dom.tickerGroup = document.getElementById('tickerGroup');
    dom.tickerClone = document.getElementById('tickerClone');
    dom.spotlight = document.getElementById('todaySpotlight');
    dom.spotList = document.getElementById('spotList');
    dom.spotTitle = document.getElementById('todayTitle');
    dom.spotSub = document.getElementById('todaySub');
    dom.filterChips = {
      reward: Array.prototype.slice.call(document.querySelectorAll('.filter-chip[data-reward]')),
      method: Array.prototype.slice.call(document.querySelectorAll('.filter-chip[data-method]'))
    };
  }

  function renderLoadError() {
    clear(dom.list);
    dom.empty.hidden = false;
    dom.resultCount.textContent = '목록을 불러오지 못했습니다';
    if (dom.emptyTitle) dom.emptyTitle.textContent = '목록을 불러오지 못했습니다';
    if (dom.emptyDesc) dom.emptyDesc.textContent = '잠시 뒤 새로고침해 주세요.';
  }

  function init() {
    cacheDom();
    state.now = new Date();

    fetch(DATA_URL, { cache: 'no-cache' })
      .then(function (response) {
        if (!response.ok) throw new Error('HTTP ' + response.status);
        return response.json();
      })
      .then(function (data) {
        state.items = Array.isArray(data.items) ? data.items : [];
        // 데이터에 사이트가 모르는 category 값이 들어오면(예: 'survey') 카드가 필터에서 사라진다.
        // 알 수 없는 값은 설문·투표로 붙여 목록에서 빠지지 않게 한다.
        var KNOWN = { vote: 1, gift: 1, research: 1, overseas: 1 };
        state.items.forEach(function (item) {
          if (!KNOWN[item.category]) item.category = 'vote';
        });
        state.categories = Array.isArray(data.categories) ? data.categories : [];
        state.category = readCategoryFromUrl();
        state.query = readQueryFromUrl();
        state.sort = readSortFromUrl();
        if (dom.search) dom.search.value = state.query;
        if (dom.sort) dom.sort.value = state.sort;

        if (dom.updatedStamp && data.updated) {
          dom.updatedStamp.textContent = formatUpdated(data.updated);
        }
        var ledgerStamp = document.getElementById('ledgerStamp');
        if (ledgerStamp && data.updated) {
          ledgerStamp.textContent = formatUpdated(data.updated);
        }
        dom.chips.forEach(function (chip) {
          chip.setAttribute('aria-pressed', chip.dataset.cat === state.category ? 'true' : 'false');
        });

        bindEvents();
        render();
        buildTicker(
          state.items.filter(function (item) {
            return !isExpired(item.deadline, state.now);
          })
        );

        // 주소에 ?survey=<id> 가 있거나, 다른 경로로 들어온 상세 요청이면 바로 상세를 연다.
        var initialSurvey = readSurveyIdFromUrl();
        if (initialSurvey) openDetail(initialSurvey, { push: false });
      })
      .catch(function (error) {
        console.error('[앤서픽] 데이터 로드 실패:', error);
        renderLoadError();
      });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
