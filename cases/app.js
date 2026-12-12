/* =====================================================================
   /cases/ — 해외 인디 사례 28건: 검색 · 주제 필터 · 출처 필터
   데이터는 같은 폴더의 cases.json (scripts/build_cases_json.py 로 생성).
   외부 요청 없음, 로그인 없음.
   ===================================================================== */
(function () {
  'use strict';

  var DATA_URL = 'cases.json?v=20261213a';
  var SOURCE_LABEL = { reddit: '레딧', indie: '인디 블로그' };

  var state = { q: '', group: 'all', source: 'all' };
  var DATA = null;

  var listEl = document.getElementById('caseList');
  var chipsEl = document.getElementById('topicChips');
  var sourceEl = document.getElementById('sourceSegs');
  var searchEl = document.getElementById('caseSearch');
  var countEl = document.getElementById('resultCount');
  var resetEl = document.getElementById('resetFilters');
  var emptyEl = document.getElementById('caseEmpty');
  var emptyMsg = document.getElementById('caseEmptyMsg');

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function escRe(s) {
    return String(s).replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  }

  /* 검색어를 <mark> 로 감싼다(먼저 이스케이프한 뒤, 원문 기준 위치를 다시 찾는다). */
  function hi(text) {
    var raw = String(text == null ? '' : text);
    var q = state.q.trim();
    if (!q) return esc(raw);
    var re;
    try { re = new RegExp(escRe(q), 'gi'); } catch (e) { return esc(raw); }
    var out = '', last = 0, m;
    while ((m = re.exec(raw)) !== null) {
      out += esc(raw.slice(last, m.index)) + '<mark>' + esc(m[0]) + '</mark>';
      last = m.index + m[0].length;
      if (m[0].length === 0) re.lastIndex++;
    }
    return out + esc(raw.slice(last));
  }

  function haystack(c) {
    return [c.title_ko, c.title_en, c.problem_ko, c.solution_ko, c.proof_ko, c.proof,
      c.venue, c.author, (c.tags || []).join(' ')].join(' ').toLowerCase();
  }

  function matches(c) {
    if (state.group !== 'all' && (c.groups || []).indexOf(state.group) === -1) return false;
    if (state.source !== 'all' && c.source !== state.source) return false;
    var q = state.q.trim().toLowerCase();
    if (!q) return true;
    /* 여러 단어를 띄어 쓰면 모두 포함해야 한다. */
    var words = q.split(/\s+/).filter(Boolean);
    var hay = haystack(c);
    for (var i = 0; i < words.length; i++) {
      if (hay.indexOf(words[i]) === -1) return false;
    }
    return true;
  }

  function cardHTML(c) {
    var tags = (c.tags || []).map(function (t) {
      return '<li><button type="button" data-tag="' + esc(t) + '">#' + esc(t) + '</button></li>';
    }).join('');

    var meta = '';
    if (c.points != null) {
      meta = '▲' + c.points + (c.comments != null ? ' · 댓글 ' + c.comments : '');
    }

    return '' +
      '<li>' +
      '<article class="case-card" data-no="' + c.no + '">' +
        '<div class="case-top">' +
          '<span class="case-no">' + (c.no < 10 ? '0' : '') + c.no + '</span>' +
          '<span class="case-src-chip' + (c.source === 'indie' ? ' is-indie' : '') + '">' + esc(SOURCE_LABEL[c.source] || c.source) + '</span>' +
          '<span class="who">' + hi(c.venue) + (c.author && c.author !== c.venue ? ' · ' + hi(c.author) : '') + '</span>' +
          (meta ? '<span class="meta">' + esc(meta) + '</span>' : '') +
        '</div>' +
        '<div class="case-h">' +
          '<h2>' + hi(c.title_ko) + '</h2>' +
          '<span class="case-proof">' + hi(c.proof) + '</span>' +
        '</div>' +
        '<p class="case-title-en" lang="en">' + hi(c.title_en) + '</p>' +
        '<dl class="case-3">' +
          '<div><dt>① 문제</dt><dd>' + hi(c.problem_ko) + '</dd></div>' +
          '<div><dt>② 해결 방법</dt><dd>' + hi(c.solution_ko) + '</dd></div>' +
          '<div class="k-proof"><dt>③ 검증 성과</dt><dd>' + hi(c.proof_ko) + '</dd></div>' +
        '</dl>' +
        '<div class="case-foot">' +
          '<ul class="case-tags">' + tags + '</ul>' +
          '<a class="case-go" href="' + esc(c.url) + '" target="_blank" rel="noopener nofollow">' +
            esc(SOURCE_LABEL[c.source] || '원문') + ' 원문 보기 <span aria-hidden="true">↗</span>' +
            '<span class="visually-hidden"> (새 창)</span>' +
          '</a>' +
        '</div>' +
      '</article>' +
      '</li>';
  }

  function render() {
    if (!DATA) return;
    var rows = DATA.cases.filter(matches);
    listEl.innerHTML = rows.map(cardHTML).join('');

    var total = DATA.total;
    countEl.textContent = state.q || state.group !== 'all' || state.source !== 'all'
      ? total + '건 중 ' + rows.length + '건'
      : total + '건 전체';

    if (emptyEl) {
      emptyEl.hidden = rows.length !== 0;
      if (rows.length === 0 && emptyMsg) {
        var bits = [];
        if (state.q.trim()) bits.push('‘' + state.q.trim() + '’');
        if (state.group !== 'all') {
          var g = DATA.groups.filter(function (x) { return x.key === state.group; })[0];
          if (g) bits.push(g.label);
        }
        if (state.source !== 'all') bits.push(SOURCE_LABEL[state.source] || state.source);
        emptyMsg.textContent = bits.length
          ? bits.join(' · ') + ' 조건에 맞는 사례가 없습니다.'
          : '조건에 맞는 사례가 없습니다.';
      }
    }

    if (resetEl) resetEl.hidden = !(state.q || state.group !== 'all' || state.source !== 'all');
    syncURL();
  }

  function syncURL() {
    var params = [];
    if (state.q.trim()) params.push('q=' + encodeURIComponent(state.q.trim()));
    if (state.group !== 'all') params.push('topic=' + encodeURIComponent(state.group));
    if (state.source !== 'all') params.push('src=' + encodeURIComponent(state.source));
    var url = location.pathname + (params.length ? '?' + params.join('&') : '');
    try { history.replaceState(null, '', url); } catch (e) {}
  }

  function setPressed(container, attr, value) {
    if (!container) return;
    Array.prototype.forEach.call(container.querySelectorAll('[' + attr + ']'), function (b) {
      b.setAttribute('aria-pressed', String(b.getAttribute(attr) === value));
    });
  }

  function reset() {
    state.q = ''; state.group = 'all'; state.source = 'all';
    if (searchEl) searchEl.value = '';
    setPressed(chipsEl, 'data-group', 'all');
    setPressed(sourceEl, 'data-source', 'all');
    render();
    if (searchEl) searchEl.focus();
  }

  function boot() {
    var q = new URLSearchParams(location.search);
    if (q.get('q')) state.q = q.get('q');
    if (q.get('topic')) state.group = q.get('topic');
    if (q.get('src')) state.source = q.get('src');
    if (searchEl && state.q) searchEl.value = state.q;

    fetch(DATA_URL, { credentials: 'same-origin' })
      .then(function (r) {
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return r.json();
      })
      .then(function (json) {
        DATA = json;
        /* 주제 칩: 데이터의 counts 를 그대로 쓴다. */
        if (chipsEl) {
          var html = '<button type="button" class="c-chip" data-group="all" aria-pressed="true">전체<span class="n">' + DATA.total + '</span></button>';
          DATA.groups.forEach(function (g) {
            html += '<button type="button" class="c-chip" data-group="' + esc(g.key) + '" aria-pressed="false">' +
              esc(g.label) + '<span class="n">' + g.count + '</span></button>';
          });
          chipsEl.innerHTML = html;
          setPressed(chipsEl, 'data-group', state.group);
        }
        if (sourceEl) {
          var s = '<button type="button" class="c-seg" data-source="all" aria-pressed="true">전체<span class="n">' + DATA.total + '</span></button>' +
            '<button type="button" class="c-seg" data-source="reddit" aria-pressed="false">레딧<span class="n">' + DATA.source_counts.reddit + '</span></button>' +
            '<button type="button" class="c-seg" data-source="indie" aria-pressed="false">인디 블로그<span class="n">' + DATA.source_counts.indie + '</span></button>';
          sourceEl.innerHTML = s;
          setPressed(sourceEl, 'data-source', state.source);
        }
        /* 존재하지 않는 topic 파라미터는 무시한다. */
        if (state.group !== 'all' && !DATA.groups.some(function (g) { return g.key === state.group; })) {
          state.group = 'all';
          setPressed(chipsEl, 'data-group', 'all');
        }
        render();
      })
      .catch(function () {
        listEl.innerHTML = '';
        if (countEl) countEl.textContent = '목록을 불러오지 못했습니다.';
        if (emptyEl) {
          emptyEl.hidden = false;
          if (emptyMsg) emptyMsg.textContent = '사례 목록을 불러오지 못했습니다. 새로고침해 주세요.';
        }
      });
  }

  if (chipsEl) {
    chipsEl.addEventListener('click', function (e) {
      var b = e.target.closest('[data-group]');
      if (!b) return;
      state.group = b.getAttribute('data-group');
      setPressed(chipsEl, 'data-group', state.group);
      render();
    });
  }

  if (sourceEl) {
    sourceEl.addEventListener('click', function (e) {
      var b = e.target.closest('[data-source]');
      if (!b) return;
      state.source = b.getAttribute('data-source');
      setPressed(sourceEl, 'data-source', state.source);
      render();
    });
  }

  if (listEl) {
    listEl.addEventListener('click', function (e) {
      var b = e.target.closest('[data-tag]');
      if (!b) return;
      if (searchEl) searchEl.value = b.getAttribute('data-tag');
      state.q = b.getAttribute('data-tag');
      state.group = 'all'; state.source = 'all';
      setPressed(chipsEl, 'data-group', 'all');
      setPressed(sourceEl, 'data-source', 'all');
      render();
      window.scrollTo({ top: listEl.getBoundingClientRect().top + window.scrollY - 120, behavior: 'smooth' });
    });
  }

  if (searchEl) {
    var t = null;
    searchEl.addEventListener('input', function () {
      clearTimeout(t);
      t = setTimeout(function () {
        state.q = searchEl.value;
        render();
      }, 90);
    });
    searchEl.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') {
        searchEl.value = '';
        state.q = '';
        render();
      }
    });
  }

  if (resetEl) resetEl.addEventListener('click', reset);
  var emptyBtn = document.getElementById('emptyReset');
  if (emptyBtn) emptyBtn.addEventListener('click', reset);

  boot();
})();
