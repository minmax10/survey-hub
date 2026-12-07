/* =============================================================
   app.js — 설문레이더 목록 렌더링·필터·검색·정렬·공유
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
  var SOON_DAYS = 1;
  var WEEK_DAYS = 7;
  var SEARCH_DEBOUNCE_MS = 140;
  var ALL = 'all';

  var state = {
    items: [],
    categories: [],
    category: ALL,
    query: '',
    sort: 'deadline',
    includeExpired: false,
    now: new Date()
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
    if (days === 0) return '오늘';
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

  function filterItems(items, options, now) {
    return items.filter(function (item) {
      if (options.category !== ALL && item.category !== options.category) return false;
      if (!options.includeExpired && isExpired(item.deadline, now)) return false;
      return matchesQuery(item, options.query);
    });
  }

  function compareByTitle(a, b) {
    return String(a.title).localeCompare(String(b.title), 'ko');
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

  function countByCategory(items) {
    var counts = { all: items.length, vote: 0, gift: 0, research: 0 };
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
      attrs: { href: href, target: '_blank', rel: 'noopener noreferrer' }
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
          el('span', { className: 'amount', text: item.reward })
        ])
      );
    }
    if (item.winners) parts.push(el('span', { className: 'winners', text: item.winners }));
    return parts.length ? el('p', { className: 'item-reward' }, parts) : null;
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
    var button = externalLink(item.url, '참여하기', {
      className: 'go-btn',
      'aria-label': item.title + ' 참여 페이지 새 창에서 열기'
    });
    return el('div', { className: 'item-go' }, [minutes, button]);
  }

  function renderThumb(item) {
    if (!item.thumb) return null;
    var img = el('img', {
      className: 'item-thumb',
      attrs: {
        src: item.thumb,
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

  function renderItem(item, now) {
    var head = el('div', { className: 'item-head' }, [
      el('span', { className: 'cat', text: categoryLabel(item.category) }),
      el('span', { className: 'dim', text: '·', attrs: { 'aria-hidden': 'true' } }),
      el('span', { className: 'org', text: item.organizer })
    ]);

    var body = el('div', { className: 'item-body' }, [
      renderThumb(item),
      el('div', { className: 'item-content' }, [
        el('h3', { className: 'item-title' }, [
          externalLink(item.url, item.title, { 'aria-label': item.title + ' (새 창)' })
        ]),
        renderReward(item),
        item.summary ? el('p', { className: 'item-tip', text: item.summary }) : null,
        renderEligibility(item)
      ])
    ]);

    var foot = el('div', { className: 'item-foot' }, [renderDeadline(item, now), renderAction(item)]);

    return el(
      'li',
      { className: 'item', dataset: { category: item.category, id: item.id } },
      [head, body, foot]
    );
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
    var query = state.query.trim();
    if (query) {
      dom.resultCount.textContent = label + ' · ‘' + query + '’ ' + visibleCount + '건';
    } else {
      dom.resultCount.textContent = label + ' ' + visibleCount + '건';
    }
  }

  function renderStats(openItems, now) {
    var todayCount = 0;
    var weekCount = 0;
    openItems.forEach(function (item) {
      var days = daysLeft(item.deadline, now);
      if (days === null) return;
      if (days <= 0) todayCount += 1;
      if (days <= WEEK_DAYS) weekCount += 1;
    });
    setStat('open', openItems.length);
    setStat('today', todayCount);
    setStat('week', weekCount);
  }

  function setStat(key, value) {
    var node = document.querySelector('[data-stat="' + key + '"]');
    if (node) node.textContent = String(value);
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
      filterItems(pool, { category: state.category, query: state.query, includeExpired: state.includeExpired }, state.now),
      state.sort
    );

    renderList(visible);
    renderCounts(countByCategory(searched), visible.length);
    renderStats(openItems, state.now);
    renderExpiredToggle(hiddenExpired);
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
      render();
    });

    dom.resetFilters.addEventListener('click', function () {
      state.query = '';
      dom.search.value = '';
      dom.sort.value = 'deadline';
      state.sort = 'deadline';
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

    window.addEventListener('popstate', function () {
      state.category = readCategoryFromUrl();
      state.query = readQueryFromUrl();
      if (dom.search) dom.search.value = state.query;
      dom.chips.forEach(function (chip) {
        chip.setAttribute('aria-pressed', chip.dataset.cat === state.category ? 'true' : 'false');
      });
      render();
    });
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
    var url = window.location.origin + window.location.pathname;
    var shareData = {
      title: '오늘의 설문조사 이벤트 모음 | 설문레이더',
      text: '마감 임박 순으로 정리한 공공기관 설문·경품 이벤트 목록이에요.',
      url: url
    };

    if (navigator.share) {
      navigator
        .share(shareData)
        .then(function () {
          return null;
        })
        .catch(function (error) {
          if (error && error.name === 'AbortError') return null;
          return copyText(url).then(function (ok) {
            showToast(ok ? '링크를 복사했어요.' : '링크 복사에 실패했어요.');
            return null;
          });
        });
      return;
    }

    copyText(url).then(function (ok) {
      showToast(ok ? '링크를 복사했어요. 붙여넣기로 공유하세요.' : '링크 복사에 실패했어요.');
    });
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
    dom.toast = document.getElementById('toast');
    dom.updatedStamp = document.getElementById('updatedStamp');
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
        state.categories = Array.isArray(data.categories) ? data.categories : [];
        state.category = readCategoryFromUrl();
        state.query = readQueryFromUrl();
        if (dom.search) dom.search.value = state.query;

        if (dom.updatedStamp && data.updated) {
          dom.updatedStamp.textContent = formatUpdated(data.updated) + ' · 매일 갱신';
        }
        dom.chips.forEach(function (chip) {
          chip.setAttribute('aria-pressed', chip.dataset.cat === state.category ? 'true' : 'false');
        });

        bindEvents();
        render();
      })
      .catch(function (error) {
        console.error('[설문레이더] 데이터 로드 실패:', error);
        renderLoadError();
      });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
