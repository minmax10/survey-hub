/* Korea life troubleshooter — search, category filter, deep links.
   No dependencies, nothing leaves the browser. */
(function () {
  'use strict';

  function $(s, r) { return (r || document).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }
  function escHTML(s) {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  var qInput = $('#q');
  var searchBox = $('#searchBox');
  var clearBtn = $('#clear');
  var countEl = $('#count');
  var tabs = $$('#tabs .tab');
  var sections = $$('.cat');
  var fixes = $$('.fix');
  var empty = $('#empty');
  var emptyQ = $('#emptyQ');
  var emptyClear = $('#emptyClear');
  var toggleAll = $('#toggleAll');
  if (!qInput || !fixes.length) return;

  var state = { cat: 'all', q: '' };
  var bulk = false;

  // Lower-cased search text, built once from everything inside each fix.
  fixes.forEach(function (el) {
    el._hay = (el.textContent + ' ' + el.id).toLowerCase();
  });

  var totals = { all: fixes.length };
  sections.forEach(function (s) {
    totals[s.getAttribute('data-cat')] = $$('.fix', s).length;
  });

  function terms() {
    return state.q.trim().toLowerCase().split(/\s+/).filter(Boolean);
  }

  function matches(el, ts) {
    if (!ts.length) return true;
    var h = el._hay;
    for (var i = 0; i < ts.length; i++) {
      if (h.indexOf(ts[i]) === -1) return false;
    }
    return true;
  }

  function activeQuery() { return state.q.trim(); }

  function visibleFixes() {
    return fixes.filter(function (el) { return !el.hidden; });
  }

  function updateToggle() {
    if (!toggleAll) return;
    var vis = visibleFixes();
    if (!vis.length) { toggleAll.hidden = true; return; }
    toggleAll.hidden = false;
    var openCount = vis.filter(function (el) { return el.open; }).length;
    toggleAll.textContent = openCount === vis.length ? 'Close all' : 'Open all ' + vis.length;
  }

  function apply() {
    var ts = terms();
    var shown = 0;
    var perCat = {};

    sections.forEach(function (sec) {
      var cat = sec.getAttribute('data-cat');
      var inCat = $$('.fix', sec);
      var visibleInCat = 0;
      var matchAll = 0;
      inCat.forEach(function (el) {
        var hit = matches(el, ts);
        if (hit) matchAll++;
        var ok = hit && (state.cat === 'all' || state.cat === cat);
        el.hidden = !ok;
        if (ok) visibleInCat++;
      });
      perCat[cat] = matchAll;
      var cc = $('.cat-count', sec);
      if (cc) {
        cc.textContent = activeQuery()
          ? visibleInCat + ' of ' + inCat.length + ' fixes'
          : inCat.length + ' fixes';
      }
      sec.hidden = visibleInCat === 0;
      shown += visibleInCat;
    });

    if (shown === 0) {
      empty.classList.add('is-on');
      emptyQ.textContent = activeQuery();
    } else {
      empty.classList.remove('is-on');
    }

    var text = '<b>' + shown + '</b> of ' + fixes.length + ' fixes';
    if (activeQuery()) text += ' for “' + escHTML(activeQuery()) + '”';
    countEl.innerHTML = text;

    tabs.forEach(function (tab) {
      var cat = tab.getAttribute('data-cat');
      var span = $('.n', tab);
      var val;
      if (activeQuery()) {
        val = cat === 'all'
          ? Object.keys(perCat).reduce(function (a, k) { return a + perCat[k]; }, 0)
          : perCat[cat];
      } else {
        val = totals[cat];
      }
      if (span) span.textContent = val;
      tab.classList.toggle('is-zero', !!activeQuery() && val === 0);
    });

    searchBox.classList.toggle('has-q', state.q.length > 0);
    updateToggle();
  }

  function setTab(cat) {
    state.cat = cat;
    tabs.forEach(function (t) {
      t.setAttribute('aria-pressed', t.getAttribute('data-cat') === cat ? 'true' : 'false');
    });
  }

  function clearSearch(focus) {
    qInput.value = '';
    state.q = '';
    apply();
    if (focus) qInput.focus();
  }

  // Search
  var deb;
  qInput.addEventListener('input', function () {
    clearTimeout(deb);
    deb = setTimeout(function () {
      state.q = qInput.value;
      apply();
    }, 45);
  });
  qInput.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && qInput.value) {
      e.preventDefault();
      clearSearch(false);
    }
  });
  if (clearBtn) clearBtn.addEventListener('click', function () { clearSearch(true); });
  if (emptyClear) emptyClear.addEventListener('click', function () { clearSearch(true); });

  // Category tabs
  tabs.forEach(function (tab) {
    tab.addEventListener('click', function () {
      setTab(tab.getAttribute('data-cat'));
      apply();
    });
  });

  // Quick try chips
  $$('.qbtn').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var q = btn.getAttribute('data-q') || '';
      qInput.value = q;
      state.q = q;
      if (state.cat !== 'all') setTab('all');
      apply();
      qInput.focus();
    });
  });

  // Open / close every visible fix
  if (toggleAll) {
    toggleAll.addEventListener('click', function () {
      var vis = visibleFixes();
      var allOpen = vis.length && vis.every(function (el) { return el.open; });
      bulk = true;
      vis.forEach(function (el) { el.open = !allOpen; });
      bulk = false;
      updateToggle();
    });
  }

  // Open details on load if the URL names a fix
  function openFromHash() {
    var m = /^#(fix-\d{2})$/.exec(location.hash);
    if (!m) return;
    var el = document.getElementById(m[1]);
    if (!el) return;
    if (el.hidden) {
      state.q = '';
      qInput.value = '';
      setTab('all');
      apply();
    }
    el.open = true;
    if (typeof el.scrollIntoView === 'function') {
      el.scrollIntoView({ block: 'start' });
    }
  }

  // Keep the address bar in step with the open fix so it can be shared
  document.addEventListener('toggle', function (e) {
    var el = e.target;
    if (!el || !el.classList || !el.classList.contains('fix')) return;
    if (!bulk && window.history && history.replaceState) {
      if (el.open) {
        history.replaceState(null, '', '#' + el.id);
      } else if (location.hash === '#' + el.id) {
        history.replaceState(null, '', location.pathname + location.search);
      }
    }
    updateToggle();
  }, true);

  window.addEventListener('hashchange', openFromHash);

  apply();
  openFromHash();
})();
