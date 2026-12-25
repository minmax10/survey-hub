/* 앤서픽 — 전체 공고(/events/) 검색·필터
   정적 HTML 카드는 그대로 두고, 검색어·카테고리·경품 유형에 맞지 않는 카드만 hidden 으로 감춘다.
   CSP 가 인라인 스크립트를 막으므로 이 파일은 외부 스크립트로만 불러온다. */
(function () {
  'use strict';

  var ALL = 'all';
  var CAT_LABEL = { vote: '설문·투표', gift: '기프티콘·이벤트', research: '고단가 리서치' };
  var REWARD_LABEL = {
    gift: '기프티콘',
    voucher: '상품권',
    point: '포인트',
    cash: '현금·사례비',
    goods: '물건·기타'
  };

  function norm(text) {
    return String(text == null ? '' : text).toLowerCase().replace(/\s+/g, '');
  }

  function init() {
    var toolbar = document.getElementById('hubToolbar');
    if (!toolbar) return;

    var input = document.getElementById('hubSearch');
    var countEl = document.getElementById('hubCount');
    var resetBtn = document.getElementById('hubReset');
    var emptyBox = document.getElementById('hubEmpty');
    var emptyReset = document.getElementById('hubEmptyReset');
    var archive = document.getElementById('closed');
    var tabs = [].slice.call(document.querySelectorAll('#hubCats .tab'));
    var rewards = [].slice.call(document.querySelectorAll('#hubRewardChips .filter-chip'));
    var groups = [].slice.call(document.querySelectorAll('.hub-group')).filter(function (g) {
      return g.id !== 'closed';
    });

    var cards = [];
    [].slice.call(document.querySelectorAll('.hub-group .item')).forEach(function (el) {
      var group = el.closest ? el.closest('.hub-group') : null;
      if (!group || group.id === 'closed') return;
      var titleNode = el.querySelector('.item-title');
      var orgNode = el.querySelector('.org');
      var rewardNode = el.querySelector('.hub-reward');
      cards.push({
        el: el,
        group: group,
        cat: el.getAttribute('data-cat') || (group.id || '').replace('cat-', ''),
        reward: el.getAttribute('data-reward-type') || 'goods',
        text: norm(
          (titleNode ? titleNode.textContent : '') +
            ' ' +
            (orgNode ? orgNode.textContent : '') +
            ' ' +
            (rewardNode ? rewardNode.textContent : '')
        )
      });
    });

    var state = { cat: ALL, reward: ALL };

    function setPressed(list, key, value) {
      list.forEach(function (node) {
        node.setAttribute('aria-pressed', node.getAttribute('data-' + key) === value ? 'true' : 'false');
      });
    }

    function setCount(node, value) {
      var n = node.querySelector('.n');
      if (n) n.textContent = String(value);
    }

    function apply() {
      var query = norm(input ? input.value : '');
      var active = !!(query || state.cat !== ALL || state.reward !== ALL);

      // 검색어만 적용한 집합 — 탭·경품 칩의 건수는 이 기준으로 센다(누르면 보일 수와 맞춤).
      var searched = cards.filter(function (c) {
        return !query || c.text.indexOf(query) !== -1;
      });
      var catCounts = { all: searched.length };
      var rewardCounts = { all: 0 };
      searched.forEach(function (c) {
        catCounts[c.cat] = (catCounts[c.cat] || 0) + 1;
        if (state.cat === ALL || c.cat === state.cat) {
          rewardCounts[c.reward] = (rewardCounts[c.reward] || 0) + 1;
          rewardCounts.all += 1;
        }
      });

      tabs.forEach(function (tab) {
        setCount(tab, catCounts[tab.getAttribute('data-cat')] || 0);
      });
      rewards.forEach(function (chip) {
        var key = chip.getAttribute('data-reward');
        setCount(chip, key === ALL ? rewardCounts.all : rewardCounts[key] || 0);
      });

      var visible = 0;
      var groupCounts = {};
      cards.forEach(function (c) {
        var ok =
          (!query || c.text.indexOf(query) !== -1) &&
          (state.cat === ALL || c.cat === state.cat) &&
          (state.reward === ALL || c.reward === state.reward);
        c.el.hidden = !ok;
        if (ok) {
          visible += 1;
          groupCounts[c.group.id] = (groupCounts[c.group.id] || 0) + 1;
        }
      });

      groups.forEach(function (group) {
        var n = groupCounts[group.id] || 0;
        group.hidden = n === 0;
        var badge = group.querySelector('.hub-count');
        if (badge) badge.textContent = String(n);
      });

      if (archive) archive.hidden = active;
      if (emptyBox) emptyBox.hidden = visible !== 0;
      if (resetBtn) {
      resetBtn.hidden = !active;
      resetBtn.textContent = window.matchMedia && window.matchMedia('(max-width: 760px)').matches ? '초기화' : '필터 초기화';
    }

      if (countEl) {
        var label = state.cat === ALL ? '전체' : CAT_LABEL[state.cat] || state.cat;
        var typed = input ? input.value.trim() : '';
        var narrow = window.matchMedia && window.matchMedia('(max-width: 760px)').matches;
        if (!narrow && state.reward !== ALL) label += ' · ' + (REWARD_LABEL[state.reward] || state.reward);
        if (narrow) {
          // 좁은 화면의 고정 막대에서는 검색어와 건수만 보여 준다(고른 칩은 바로 위에 표시됨).
          countEl.textContent = typed ? '‘' + typed + '’ ' + visible + '건' : label + ' ' + visible + '건';
        } else {
          countEl.textContent = typed
            ? label + ' · ‘' + typed + '’ ' + visible + '건'
            : label + ' ' + visible + '건';
        }
      }
    }

    function reset() {
      state.cat = ALL;
      state.reward = ALL;
      if (input) input.value = '';
      setPressed(tabs, 'cat', ALL);
      setPressed(rewards, 'reward', ALL);
      apply();
      if (input) input.focus();
    }

    tabs.forEach(function (tab) {
      tab.addEventListener('click', function () {
        state.cat = tab.getAttribute('data-cat') || ALL;
        setPressed(tabs, 'cat', state.cat);
        apply();
      });
    });

    rewards.forEach(function (chip) {
      chip.addEventListener('click', function () {
        state.reward = chip.getAttribute('data-reward') || ALL;
        setPressed(rewards, 'reward', state.reward);
        apply();
      });
    });

    if (input) {
      input.addEventListener('input', apply);
      input.addEventListener('search', apply);
    }
    if (resetBtn) resetBtn.addEventListener('click', reset);
    if (emptyReset) emptyReset.addEventListener('click', reset);

    apply();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
