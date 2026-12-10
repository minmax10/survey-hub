/* =============================================================
   /en/subscription-bleed.html — Subscription Bleed Receipt
   Vanilla JS. No network, no storage. State can ride in the URL.
   ============================================================= */
(function () {
  'use strict';

  /* ---------- constants -------------------------------------- */
  var RATES = { USD: 1, EUR: 0.92, GBP: 0.79, KRW: 1380 };
  var LOCALE = { USD: 'en-US', EUR: 'en-IE', GBP: 'en-GB', KRW: 'ko-KR' };
  var SYMBOL = { USD: '$', EUR: '€', GBP: '£', KRW: '₩' };
  var WEEKS = 52;
  var DAYS_YEAR = 365;
  var MONTHS_5Y = 60;

  var CATS = [
    { key: 'stream', label: 'Streaming & music' },
    { key: 'ai', label: 'AI tools' },
    { key: 'cloud', label: 'Cloud & storage' },
    { key: 'fit', label: 'Fitness & health' },
    { key: 'deliv', label: 'Delivery & memberships' },
    { key: 'other', label: 'Everything else' }
  ];

  /* Typical prices for common plans, in US dollars. Editable, not a claim. */
  var ADD = {
    tv: { name: 'Streaming TV', usd: 15.49, cat: 'stream' },
    music: { name: 'Music streaming', usd: 11.99, cat: 'stream' },
    ai: { name: 'AI assistant', usd: 20.00, cat: 'ai' },
    cloud: { name: 'Cloud storage', usd: 2.99, cat: 'cloud' },
    fitness: { name: 'Gym / fitness', usd: 45.00, cat: 'fit' },
    delivery: { name: 'Delivery pass', usd: 9.99, cat: 'deliv' },
    saas: { name: 'Work software', usd: 12.00, cat: 'other' },
    news: { name: 'News subscription', usd: 8.00, cat: 'other' }
  };

  var DEFAULT_SUBS = [
    { id: 'tv', name: 'Streaming TV', usd: 15.49, period: 'mo', cat: 'stream', keep: true },
    { id: 'music', name: 'Music streaming', usd: 11.99, period: 'mo', cat: 'stream', keep: true },
    { id: 'ai', name: 'AI assistant', usd: 20.00, period: 'mo', cat: 'ai', keep: true },
    { id: 'cloud', name: 'Cloud storage', usd: 2.99, period: 'mo', cat: 'cloud', keep: true },
    { id: 'fitness', name: 'Gym / fitness', usd: 45.00, period: 'mo', cat: 'fit', keep: true },
    { id: 'delivery', name: 'Delivery pass', usd: 9.99, period: 'mo', cat: 'deliv', keep: true }
  ];

  var PAY_PRESETS = {
    us: { cur: 'USD', basis: 'salary', pay: 85000, hours: 40, days: 5 },
    uk: { cur: 'GBP', basis: 'salary', pay: 45000, hours: 37.5, days: 5 },
    eu: { cur: 'EUR', basis: 'salary', pay: 52000, hours: 38, days: 5 },
    kr: { cur: 'KRW', basis: 'salary', pay: 55000000, hours: 40, days: 5 }
  };

  var ITEMS = [
    { name: 'A laptop', usd: 999 },
    { name: 'A games console', usd: 499 },
    { name: 'A short-haul return flight', usd: 420 },
    { name: 'A month of rent', usd: 1450 },
    { name: 'A week away', usd: 2100 },
    { name: 'A used car', usd: 8500 }
  ].sort(function (a, b) { return a.usd - b.usd; });

  var REDUCE = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- element lookup --------------------------------- */
  function $(id) { return document.getElementById(id); }

  var el = {
    pay: $('fPay'), payRange: $('fPayRange'), payLabel: $('payLabel'), paySym: $('paySym'),
    payScaleMin: $('payScaleMin'), payScaleMax: $('payScaleMax'), payHint: $('payHint'),
    hours: $('fHours'), days: $('fDays'),
    rate: $('fRate'), rateRange: $('fRateRange'),
    subList: $('subList'), addRow: $('btnAddRow'),
    listMonth: $('listMonth'), listMonthMark: $('listMonthMark'), listTotalK: $('listTotalK'),
    bAnnual: $('bAnnual'), bAnnualMark: $('bAnnualMark'), bAnnualCap: $('bAnnualCap'),
    bandNote: $('bandNote'), catStack: $('catStack'), catKey: $('catKey'),
    oCount: $('oCount'), oMonth: $('oMonth'), oMonthMark: $('oMonthMark'),
    oYear: $('oYear'), oYearMark: $('oYearMark'),
    oDays: $('oDays'), oHours: $('oHours'), oRate: $('oRate'),
    oPaid: $('oPaid'), oPaidMark: $('oPaidMark'),
    oWorth: $('oWorth'), oWorthMark: $('oWorthMark'),
    oGrowth: $('oGrowth'), oGrowthMark: $('oGrowthMark'), oRateLabel: $('oRateLabel'),
    oDay: $('oDay'), oDayMark: $('oDayMark'),
    oWeek: $('oWeek'), oWeekMark: $('oWeekMark'),
    oFive: $('oFive'), oFiveMark: $('oFiveMark'),
    oShare: $('oShare'), cutLine: $('cutLine'), oBuys: $('oBuys'),
    barSubs: $('barSubs'), barSubsTxt: $('barSubsTxt'), barRestTxt: $('barRestTxt'),
    stamp: $('stamp'), stampH: $('stampH'), rDate: $('rDate'),
    btnImage: $('btnImage'), btnCopyPost: $('btnCopyPost'), btnShare: $('btnShare'),
    toast: $('toast'), toastMsg: $('toastMsg'), sr: $('srSummary')
  };

  var state = {
    cur: 'USD',
    basis: 'salary',
    pay: 85000,
    hours: 40,
    days: 5,
    rate: 7,
    subs: []
  };
  var LAST = null;     /* last state + computed result, for the canvas and copy */
  var PARAM_SUBS = false;  /* the URL carried its own list, even an empty one */

  /* ---------- helpers ---------------------------------------- */
  function clamp(v, lo, hi) { return Math.min(hi, Math.max(lo, v)); }
  function safeDecode(v) {
    try { return decodeURIComponent(v); } catch (e) { return v; }
  }
  function num(node, fallback) {
    var v = parseFloat(node.value);
    return isFinite(v) ? v : fallback;
  }
  function round2(v) { return Math.round(v * 100) / 100; }
  function convAmount(usd) {
    var v = usd * RATES[state.cur];
    return state.cur === 'KRW' ? Math.round(v / 100) * 100 : round2(v);
  }
  function roundNice(v, c, kind) {
    if (!isFinite(v) || v <= 0) return 0;
    var step;
    if (c === 'KRW') step = kind === 'hour' ? 100 : 10000;
    else step = kind === 'hour' ? 0.5 : 100;
    return Math.round(v / step) * step;
  }

  function moneyFormatter(c, dec) {
    var f;
    try {
      f = new Intl.NumberFormat(LOCALE[c] || 'en-US', {
        style: 'currency', currency: c,
        minimumFractionDigits: dec, maximumFractionDigits: dec
      });
    } catch (e) { f = null; }
    return function (v) { return f ? f.format(v) : (SYMBOL[c] || '$') + v.toFixed(dec); };
  }

  function plainFormatter(c, dec) {
    var f;
    try {
      f = new Intl.NumberFormat(LOCALE[c] || 'en-US', {
        minimumFractionDigits: dec, maximumFractionDigits: dec
      });
    } catch (e) { f = null; }
    return function (v) { return f ? f.format(v) : v.toFixed(dec); };
  }

  /* The won sign overhangs its cell in monospace, so for KRW the symbol gets
     its own small span and the number is formatted bare. */
  function setMoney(node, mark, value, c, dec) {
    if (c === 'KRW') {
      if (mark) mark.textContent = (value < 0 ? '\u2212' : '') + '\u20a9';
      tween(node, Math.abs(value), plainFormatter(c, dec));
    } else {
      if (mark) mark.textContent = '';
      tween(node, value, moneyFormatter(c, dec));
    }
  }

  function tween(node, target, format) {
    var prev = typeof node.__v === 'number' ? node.__v : target;
    node.__v = target;
    if (REDUCE || Math.abs(target - prev) < 0.005) {
      node.textContent = format(target);
      return;
    }
    if (node.__raf) cancelAnimationFrame(node.__raf);
    var start = performance.now();
    var dur = 220;
    function frame(now) {
      var k = Math.min(1, (now - start) / dur);
      var e = 1 - Math.pow(1 - k, 3);
      node.textContent = format(prev + (target - prev) * e);
      if (k < 1) node.__raf = requestAnimationFrame(frame);
      else { node.__raf = 0; node.textContent = format(target); }
    }
    node.__raf = requestAnimationFrame(frame);
  }

  function compactMoney(v) {
    var s = SYMBOL[state.cur] || '$';
    if (v >= 1e7) return s + (v / 1e6).toFixed(1).replace(/\.0$/, '') + 'M';
    if (v >= 1e4) return s + Math.round(v / 1000) + 'k';
    if (v >= 1000) return s + (v / 1000).toFixed(1).replace(/\.0$/, '') + 'k';
    return s + Math.round(v);
  }

  function fmtNum(v, dec) {
    return v.toLocaleString(LOCALE[state.cur] || 'en-US', {
      minimumFractionDigits: dec, maximumFractionDigits: dec
    });
  }

  function fmtHours(v) {
    if (v >= 100) return Math.round(v).toLocaleString('en-US') + ' h';
    var r = Math.round(v * 10) / 10;
    return (r % 1 === 0 ? r.toFixed(0) : r.toFixed(1)) + ' h';
  }

  function fmtDays(v) {
    if (v >= 100) return Math.round(v).toLocaleString('en-US');
    var r = Math.round(v * 10) / 10;
    return (r % 1 === 0 ? r.toFixed(0) : r.toFixed(1));
  }

  /* ---------- model ------------------------------------------ */
  function monthlyOf(sub) {
    var a = isFinite(sub.amount) ? sub.amount : 0;
    return sub.period === 'yr' ? a / 12 : a;
  }

  function compute() {
    var kept = state.subs.filter(function (s) { return s.keep; });
    var cut = state.subs.filter(function (s) { return !s.keep; });

    var month = 0, cutMonth = 0;
    kept.forEach(function (s) { month += monthlyOf(s); });
    cut.forEach(function (s) { cutMonth += monthlyOf(s); });

    var year = month * 12;
    var cutYear = cutMonth * 12;

    var hourly = state.basis === 'hourly'
      ? state.pay
      : (state.hours > 0 ? state.pay / (state.hours * WEEKS) : 0);
    var hoursDay = state.days > 0 ? state.hours / state.days : 0;
    var workYear = state.hours * WEEKS;

    var hoursToPay = hourly > 0 ? year / hourly : 0;
    var daysToPay = hoursDay > 0 ? hoursToPay / hoursDay : 0;
    var share = workYear > 0 ? hoursToPay / workYear : 0;

    var i = state.rate / 100 / 12;
    var factor = i > 0 ? (Math.pow(1 + i, MONTHS_5Y) - 1) / i : MONTHS_5Y;
    var paid5 = month * MONTHS_5Y;
    var worth5 = month * factor;
    var growth5 = worth5 - paid5;
    var cutWorth5 = cutMonth * factor;

    var byCat = {};
    CATS.forEach(function (c) { byCat[c.key] = 0; });
    kept.forEach(function (s) {
      var k = byCat.hasOwnProperty(s.cat) ? s.cat : 'other';
      byCat[k] += monthlyOf(s) * 12;
    });

    return {
      cur: state.cur,
      kept: kept.length, cut: cut.length,
      month: month, year: year,
      cutMonth: cutMonth, cutYear: cutYear, cutWorth5: cutWorth5,
      hourly: hourly, hours: hoursToPay, days: daysToPay, share: share,
      workYear: workYear, hoursDay: hoursDay,
      paid5: paid5, worth5: worth5, growth5: growth5,
      day: year / DAYS_YEAR, week: year / 52,
      byCat: byCat,
      rate: state.rate
    };
  }

  /* ---------- list ------------------------------------------- */
  var ROW_IDS = 0;

  function buildRow(sub) {
    var li = document.createElement('li');
    li.className = 'sub' + (sub.keep ? '' : ' is-cut');

    var keepWrap = document.createElement('label');
    keepWrap.className = 'sub-keep';
    var cb = document.createElement('input');
    cb.type = 'checkbox';
    cb.checked = sub.keep;
    cb.setAttribute('aria-label', 'Still paying for ' + sub.name);
    var box = document.createElement('span');
    box.className = 'sub-box';
    box.setAttribute('aria-hidden', 'true');
    box.innerHTML = '<svg viewBox="0 0 16 16"><path d="M3.3 8.4 6.2 11.3 12.7 4.9"/></svg>';
    keepWrap.appendChild(cb);
    keepWrap.appendChild(box);
    cb.addEventListener('change', function () {
      sub.keep = cb.checked;
      li.classList.toggle('is-cut', !sub.keep);
      refresh();
    });

    var name = document.createElement('input');
    name.type = 'text';
    name.className = 'sub-name';
    name.value = sub.name;
    name.autocomplete = 'off';
    name.spellcheck = false;
    name.setAttribute('aria-label', 'Subscription name');
    name.addEventListener('input', function () {
      sub.name = name.value;
      cb.setAttribute('aria-label', 'Still paying for ' + (name.value || 'this service'));
      refresh();
      queueUrl();
    });

    var amtWrap = document.createElement('div');
    amtWrap.className = 'num-box sub-amt';
    var mark = document.createElement('span');
    mark.className = 'cur';
    mark.setAttribute('aria-hidden', 'true');
    mark.textContent = SYMBOL[state.cur] || '$';
    var amt = document.createElement('input');
    amt.type = 'number';
    amt.className = 'num';
    amt.min = '0';
    amt.max = state.cur === 'KRW' ? '100000000' : '100000';
    amt.step = state.cur === 'KRW' ? '100' : '0.01';
    amt.value = String(sub.amount);
    amt.setAttribute('aria-label', 'Price for ' + sub.name);
    amt.addEventListener('input', function () {
      var v = parseFloat(amt.value);
      sub.amount = isFinite(v) ? Math.max(0, v) : 0;
      sizeField(amt);
      refresh();
      queueUrl();
    });
    amt.addEventListener('blur', function () {
      if (amt.value === '' || sub.amount === 0) { amt.value = '0'; }
      else { amt.value = String(sub.amount); }
      sizeField(amt);
    });
    amtWrap.appendChild(mark);
    amtWrap.appendChild(amt);

    var per = document.createElement('div');
    per.className = 'sub-per';
    per.setAttribute('role', 'group');
    per.setAttribute('aria-label', 'Billing period for ' + sub.name);
    ['mo', 'yr'].forEach(function (p) {
      var b = document.createElement('button');
      b.type = 'button';
      b.className = 'per-btn' + (sub.period === p ? ' is-on' : '');
      b.textContent = p;
      b.setAttribute('aria-pressed', sub.period === p ? 'true' : 'false');
      b.addEventListener('click', function () {
        sub.period = p;
        Array.prototype.forEach.call(per.children, function (child) {
          var on = child.getAttribute('data-p') === p;
          child.classList.toggle('is-on', on);
          child.setAttribute('aria-pressed', on ? 'true' : 'false');
        });
        refresh();
        queueUrl();
      });
      b.setAttribute('data-p', p);
      per.appendChild(b);
    });

    var del = document.createElement('button');
    del.type = 'button';
    del.className = 'sub-del';
    del.setAttribute('aria-label', 'Remove ' + sub.name);
    del.innerHTML = '&times;';
    del.addEventListener('click', function () {
      var idx = state.subs.indexOf(sub);
      if (idx > -1) state.subs.splice(idx, 1);
      renderList();
      refresh();
      queueUrl();
    });

    li.appendChild(keepWrap);
    li.appendChild(name);
    li.appendChild(amtWrap);
    li.appendChild(per);
    li.appendChild(del);
    sizeField(amt);
    return li;
  }

  function sizeField(node) {
    var v = String(node.value || '0');
    node.style.width = (Math.min(7.4, Math.max(2.2, v.length + 0.2))) + 'ch';
  }

  function renderList() {
    el.subList.textContent = '';
    state.subs.forEach(function (sub) {
      el.subList.appendChild(buildRow(sub));
    });
    if (!state.subs.length) {
      var li = document.createElement('li');
      li.className = 'sub-empty';
      li.textContent = 'Nothing here yet. Add the services you pay for — the list is the whole point.';
      el.subList.appendChild(li);
    }
  }

  function addSub(key) {
    var p = ADD[key];
    if (!p) return;
    var existing = state.subs.filter(function (s) { return s.id === key; })[0];
    if (existing) {
      if (!existing.keep) {
        existing.keep = true;
        renderList();
        refresh();
        queueUrl();
      } else {
        toast('Already on the list — untick it instead if you are cancelling.');
      }
      return;
    }
    state.subs.push({
      id: key,
      name: p.name,
      amount: convAmount(p.usd),
      period: 'mo',
      cat: p.cat,
      keep: true
    });
    renderList();
    refresh();
    queueUrl();
  }

  function markChips() {
    var f = moneyFormatter(state.cur, state.cur === 'KRW' ? 0 : 2);
    document.querySelectorAll('.add-chip').forEach(function (chip) {
      var key = chip.getAttribute('data-add');
      var on = state.subs.some(function (s) { return s.id === key && s.keep; });
      chip.classList.toggle('is-added', on);
      var preset = ADD[key];
      var val = chip.querySelector('.chip-val');
      if (preset && val) val.textContent = f(convAmount(preset.usd)) + ' /mo';
    });
  }

  /* ---------- render ----------------------------------------- */
  function refresh() {
    var p = compute();
    LAST = { s: state, p: p };

    var dec = state.cur === 'KRW' ? 0 : 2;
    var sym = SYMBOL[state.cur] || '$';

    /* list total */
    el.listMonthMark.textContent = state.cur === 'KRW' ? '\u20a9' : '';
    setMoney(el.listMonth, null, p.month, state.cur, dec);
    el.listTotalK.textContent = p.kept === 1 ? '1 renewing' : p.kept + ' renewing';

    /* pay hint */
    el.paySym.textContent = sym;
    el.payLabel.textContent = state.basis === 'hourly' ? 'Gross hourly rate' : 'Gross yearly salary';
    var money = moneyFormatter(state.cur, dec);
    el.payHint.textContent = '';
    if (state.basis === 'hourly') {
      el.payHint.textContent = 'Before tax. A working day is ' + fmtNum(state.hours / (state.days || 1), 1) + ' h at this schedule.';
    } else {
      var b = document.createElement('b');
      b.textContent = money(p.hourly);
      el.payHint.appendChild(document.createTextNode(
        'Before tax. ' + fmtNum(state.hours, 1).replace(/\.0$/, '') + ' h × 52 weeks makes this '));
      el.payHint.appendChild(b);
      el.payHint.appendChild(document.createTextNode(' an hour.'));
    }

    /* band */
    setMoney(el.bAnnual, el.bAnnualMark, p.year, state.cur, dec);
    el.bAnnualCap.textContent = 'a year, renewed automatically';
    renderCats(p, dec);

    /* receipt */
    el.oCount.textContent = String(p.kept);
    setMoney(el.oMonth, el.oMonthMark, p.month, state.cur, dec);
    setMoney(el.oYear, el.oYearMark, p.year, state.cur, dec);
    el.oDays.textContent = fmtDays(p.days);
    el.oHours.textContent = fmtHours(p.hours);
    el.oRate.textContent = money(p.hourly);

    var sharePct = clamp(p.share * 100, 0, 100);
    el.barSubs.style.width = (p.year > 0 ? Math.max(sharePct, 0.8) : 0).toFixed(2) + '%';
    el.barSubsTxt.textContent = fmtHours(p.hours);
    el.barRestTxt.textContent = fmtHours(Math.max(0, p.workYear - p.hours));

    setMoney(el.oPaid, el.oPaidMark, p.paid5, state.cur, 0);
    setMoney(el.oWorth, el.oWorthMark, p.worth5, state.cur, 0);
    setMoney(el.oGrowth, el.oGrowthMark, Math.abs(p.growth5), state.cur, 0);
    el.oRateLabel.textContent = fmtNum(state.rate, 1);

    setMoney(el.oDay, el.oDayMark, p.day, state.cur, dec);
    setMoney(el.oWeek, el.oWeekMark, p.week, state.cur, dec);
    setMoney(el.oFive, el.oFiveMark, p.worth5, state.cur, 0);
    el.oShare.textContent = (sharePct < 0.1 && sharePct > 0 ? '<0.1' : sharePct.toFixed(1)) + '%';

    /* stamp */
    if (p.year > 0 && p.hours > 0) {
      el.stamp.classList.remove('is-off');
      el.stampH.textContent = fmtHours(p.hours);
    } else {
      el.stamp.classList.add('is-off');
    }

    renderCut(p, money, dec);
    renderBuys(p, dec);

    var d = new Date();
    el.rDate.textContent = d.toLocaleDateString('en-US', {
      month: 'short', day: '2-digit', year: 'numeric'
    }).toUpperCase();

    syncSliders();
    markChips();
    queueSummary(p);
    queueUrl();
  }

  function renderCats(p, dec) {
    var total = p.year;
    var m2 = moneyFormatter(state.cur, dec);
    var any = 0;

    CATS.forEach(function (c) {
      var v = Math.max(0, p.byCat[c.key] || 0);
      if (v > 0.005) any++;
      var pct = total > 0 ? clamp(v / total * 100, 0, 100) : 0;
      var seg = el.catStack.querySelector('.sg[data-seg="' + c.key + '"]');
      if (seg) seg.style.width = pct.toFixed(2) + '%';
      var row = el.catKey.querySelector('li[data-seg="' + c.key + '"]');
      if (row) {
        row.classList.toggle('is-zero', v <= 0.005);
        var amt = row.querySelector('.k-amt');
        var pctNode = row.querySelector('.k-pct');
        if (amt) amt.textContent = m2(v);
        if (pctNode) pctNode.textContent = pct.toFixed(1) + '%';
      }
    });

    el.catStack.setAttribute('aria-label', total > 0
      ? 'Yearly subscriptions of ' + m2(total) + ' split by category: ' + CATS.map(function (c) {
        return c.label + ' ' + m2(p.byCat[c.key] || 0);
      }).join(', ') + '.'
      : 'No subscriptions added yet.');

    el.bandNote.textContent = '';
    if (total <= 0) {
      el.bandNote.textContent = p.cut > 0
        ? 'Everything is unticked: that is ' + m2(p.cutYear) + ' a year you would not spend.'
        : 'Add a subscription above and this band shows what a year of it adds up to.';
      return;
    }
    var b1 = document.createElement('b');
    b1.textContent = m2(total);
    var b2 = document.createElement('b');
    b2.textContent = p.kept === 1 ? '1 service' : p.kept + ' services';
    el.bandNote.appendChild(document.createTextNode('Keeping '));
    el.bandNote.appendChild(b2);
    el.bandNote.appendChild(document.createTextNode(' costs '));
    el.bandNote.appendChild(b1);
    el.bandNote.appendChild(document.createTextNode(' a year'));

    if (p.hours > 0) {
      var b3 = document.createElement('b');
      b3.textContent = fmtHours(p.hours);
      el.bandNote.appendChild(document.createTextNode(' — '));
      el.bandNote.appendChild(b3);
      el.bandNote.appendChild(document.createTextNode(' of your working life'));
      if (p.days >= 0.1) {
        el.bandNote.appendChild(document.createTextNode(', or ' + fmtDays(p.days) + ' working days'));
      }
      el.bandNote.appendChild(document.createTextNode('.'));
    } else {
      el.bandNote.appendChild(document.createTextNode('. Enter your pay to see the hours behind it.'));
    }

    if (p.cut > 0) {
      var b4 = document.createElement('b');
      b4.textContent = m2(p.cutYear);
      el.bandNote.appendChild(document.createTextNode(
        ' The ' + (p.cut === 1 ? 'one' : p.cut) + ' you unticked would give back '));
      el.bandNote.appendChild(b4);
      el.bandNote.appendChild(document.createTextNode(' a year.'));
    } else if (any === 0) {
      el.bandNote.appendChild(document.createTextNode(' Nothing is ticked as keeping — untick is how you plan a cancellation.'));
    }
  }

  function renderCut(p, money, dec) {
    el.cutLine.textContent = '';
    if (p.year <= 0 && p.cutYear <= 0) {
      el.cutLine.textContent = 'Tick off the ones you would cancel and this line counts what comes back.';
      return;
    }
    if (p.cut === 0) {
      el.cutLine.textContent = 'Nothing unticked. Try it: untick a row and this line counts what cancelling it would give back.';
      return;
    }
    var b1 = document.createElement('b');
    b1.textContent = money(p.cutYear);
    var b2 = document.createElement('b');
    b2.textContent = money(p.cutWorth5);
    el.cutLine.appendChild(document.createTextNode(
      (p.cut === 1 ? 'One subscription' : p.cut + ' subscriptions') + ' unticked: '));
    el.cutLine.appendChild(b1);
    el.cutLine.appendChild(document.createTextNode(' a year, or '));
    el.cutLine.appendChild(b2);
    el.cutLine.appendChild(document.createTextNode(' over five years at ' + fmtNum(state.rate, 1) + '%.'));
  }

  function renderBuys(p, dec) {
    var m0 = moneyFormatter(state.cur, 0);
    el.oBuys.textContent = '';
    ITEMS.forEach(function (item) {
      var price = item.usd * RATES[state.cur];
      var count = price > 0 ? Math.floor(p.worth5 / price) : 0;
      var li = document.createElement('li');
      if (count >= 1) li.className = 'is-on';
      var label = document.createElement('span');
      label.textContent = item.name + ' · ' + m0(price);
      var q = document.createElement('span');
      q.className = 'q';
      q.textContent = count >= 1 ? '\u00d7' + count.toLocaleString(LOCALE[state.cur] || 'en-US') : '\u2014';
      li.appendChild(label);
      li.appendChild(q);
      el.oBuys.appendChild(li);
    });
  }

  /* ---------- sliders & pay ---------------------------------- */
  function setRangeFill(node, ratio) {
    node.style.setProperty('--p', (clamp(ratio, 0, 1) * 100).toFixed(2) + '%');
  }

  function payBase() {
    if (state.basis === 'hourly') return state.cur === 'KRW' ? 60000 : 120;
    return state.cur === 'KRW' ? 100000000 : 200000;
  }
  function payStep() {
    if (state.basis === 'hourly') return state.cur === 'KRW' ? 500 : 1;
    return state.cur === 'KRW' ? 500000 : 500;
  }

  function syncSliders() {
    var base = payBase(), step = payStep();
    var max = Math.max(base, Math.ceil((state.pay * 1.2) / step) * step);
    if (Math.abs(parseFloat(el.payRange.max) - max) > 0.0001) el.payRange.max = String(max);
    el.payRange.value = String(clamp(state.pay, 0, max));
    setRangeFill(el.payRange, max > 0 ? state.pay / max : 0);
    el.payScaleMin.textContent = (SYMBOL[state.cur] || '$') + '0';
    el.payScaleMax.textContent = compactMoney(max);

    var rmax = Math.max(15, Math.ceil(state.rate));
    el.rateRange.max = String(rmax);
    el.rateRange.value = String(clamp(state.rate, 0, rmax));
    setRangeFill(el.rateRange, rmax > 0 ? state.rate / rmax : 0);

    var v = String(el.pay.value || '0');
    el.pay.style.width = (Math.min(11, Math.max(2.2, v.length + 0.2))) + 'ch';
  }

  function setBasis(next, convert) {
    if (next === state.basis) { setBasisUI(); return; }
    var was = state.basis;
    state.basis = next;
    setBasisUI();
    if (convert) {
      if (was === 'salary' && next === 'hourly') {
        var h = state.hours > 0 ? state.pay / (state.hours * WEEKS) : 0;
        state.pay = roundNice(h, state.cur, 'hour');
      } else if (was === 'hourly' && next === 'salary') {
        state.pay = roundNice(state.pay * state.hours * WEEKS, state.cur, 'salary');
      }
      el.pay.value = String(state.pay);
    }
    refresh();
  }

  function setBasisUI() {
    document.querySelectorAll('[data-basis]').forEach(function (b) {
      var on = b.getAttribute('data-basis') === state.basis;
      b.classList.toggle('is-on', on);
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
  }

  function setCurrencyUI() {
    document.querySelectorAll('[data-cur]').forEach(function (b) {
      var on = b.getAttribute('data-cur') === state.cur;
      b.classList.toggle('is-on', on);
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
  }

  function setCurrency(next, convert) {
    if (!RATES[next] || next === state.cur) { setCurrencyUI(); return; }
    var from = state.cur;
    state.cur = next;
    setCurrencyUI();
    if (convert) {
      var ratio = RATES[next] / RATES[from];
      state.subs.forEach(function (s) {
        s.amount = next === 'KRW'
          ? Math.round(s.amount * ratio / 100) * 100
          : round2(s.amount * ratio);
      });
      var kind = state.basis === 'hourly' ? 'hour' : 'salary';
      state.pay = roundNice(state.pay * ratio, next, kind);
      el.pay.value = String(state.pay);
      renderList();
    }
    refresh();
    queueUrl();
  }

  function applyPayPreset(key) {
    var p = PAY_PRESETS[key];
    if (!p) return;
    var ratio = RATES[p.cur] / RATES[state.cur];
    if (p.cur !== state.cur) {
      state.subs.forEach(function (s) {
        s.amount = p.cur === 'KRW'
          ? Math.round(s.amount * ratio / 100) * 100
          : round2(s.amount * ratio);
      });
      state.cur = p.cur;
      setCurrencyUI();
    }
    state.basis = p.basis;
    state.pay = p.pay;
    state.hours = p.hours;
    state.days = p.days;
    el.pay.value = String(p.pay);
    el.hours.value = String(p.hours);
    el.days.value = String(p.days);
    setBasisUI();
    renderList();
    refresh();
    queueUrl();
    toast('Starting point for ' + (p.cur === 'KRW' ? 'Seoul' : p.cur) + ' — edit anything.');
  }

  /* ---------- summary & URL ---------------------------------- */
  var srTimer = 0;
  function queueSummary(p) {
    clearTimeout(srTimer);
    srTimer = setTimeout(function () {
      var m0 = moneyFormatter(state.cur, 0);
      el.sr.textContent = p.year > 0
        ? 'Keeping ' + p.kept + ' subscriptions costs ' + m0(p.year) + ' a year, about ' +
          fmtHours(p.hours) + ' of work or ' + fmtDays(p.days) + ' working days. Five years of the same money would be ' +
          m0(p.worth5) + ' at ' + fmtNum(state.rate, 1) + ' per cent.'
        : 'No subscriptions kept. Add one to see the yearly cost.';
    }, 800);
  }

  var urlTimer = 0;
  function queueUrl() {
    clearTimeout(urlTimer);
    urlTimer = setTimeout(function () {
      try {
        var qs = params().toString();
        history.replaceState(null, '', location.pathname + (qs ? '?' + qs : ''));
      } catch (e) { /* file:// or sandboxed: ignore */ }
    }, 500);
  }

  function params() {
    var pr = new URLSearchParams();
    pr.set('b', state.basis);
    pr.set('cu', state.cur);
    pr.set('a', round2(state.pay));
    pr.set('h', round2(state.hours));
    pr.set('d', round2(state.days));
    pr.set('r', round2(state.rate));
    pr.set('s', state.subs.map(function (s) {
      return [
        String(s.name || 'Subscription').replace(/[|~]/g, '-'),
        round2(s.amount), s.period, s.cat, s.keep ? 1 : 0, s.id || ''
      ].join('|');
    }).join('~'));
    return pr;
  }

  function applyParams() {
    var q;
    try { q = new URLSearchParams(location.search); } catch (e) { return; }
    if (!q.has('cu') && !q.has('s') && !q.has('a')) return;

    var b = q.get('b');
    if (b === 'hourly' || b === 'salary') state.basis = b;
    var cu = q.get('cu');
    if (cu && RATES[cu]) state.cur = cu;

    function put(key, fallback) {
      var v = parseFloat(q.get(key));
      return isFinite(v) ? v : fallback;
    }
    state.pay = put('a', state.pay);
    state.hours = clamp(put('h', state.hours), 1, 100);
    state.days = clamp(put('d', state.days), 1, 7);
    state.rate = clamp(put('r', state.rate), 0, 30);

    if (q.has('s')) {
      PARAM_SUBS = true;
      var raw = q.get('s');
      var out = [];
      if (raw) {
        raw.split('~').forEach(function (chunk) {
          var f = chunk.split('|');
          if (f.length < 5) return;
          var amt = parseFloat(f[1]);
          if (!isFinite(amt)) amt = 0;
          out.push({
            id: f[5] || '',
            name: safeDecode(f[0] || 'Subscription'),
            amount: Math.max(0, amt),
            period: f[2] === 'yr' ? 'yr' : 'mo',
            cat: ADD[f[5]] ? ADD[f[5]].cat : (f[3] || 'other'),
            keep: f[4] !== '0'
          });
        });
      }
      state.subs = out;
    }

    el.pay.value = String(state.pay);
    el.hours.value = String(state.hours);
    el.days.value = String(state.days);
    el.rate.value = String(state.rate);
  }

  /* ---------- theme & toast ---------------------------------- */
  function setTheme(next) {
    if (next === 'system') document.documentElement.removeAttribute('data-theme');
    else document.documentElement.setAttribute('data-theme', next);
    document.querySelectorAll('.th-btn').forEach(function (b) {
      var on = b.getAttribute('data-theme') === next;
      b.classList.toggle('is-on', on);
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
    syncThemeColor();
  }

  function syncThemeColor() {
    var bg = getComputedStyle(document.body).backgroundColor;
    document.querySelectorAll('meta[name="theme-color"]').forEach(function (meta) {
      meta.removeAttribute('media');
      meta.setAttribute('content', bg);
    });
  }

  var toastTimer = 0;
  function toast(message) {
    el.toastMsg.textContent = message;
    el.toast.classList.add('is-on');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.toast.classList.remove('is-on'); }, 2800);
  }

  /* ---------- share text ------------------------------------- */
  function postText() {
    var p = LAST.p;
    var dec = state.cur === 'KRW' ? 0 : 2;
    var m2 = moneyFormatter(state.cur, dec);
    var m0 = moneyFormatter(state.cur, 0);
    var link = 'https://minmax10.com/en/subscription-bleed.html';

    if (p.year <= 0) {
      return 'I just audited my subscriptions and found nothing renewing, which is either impressive or a lie.\n\n' + link;
    }

    var first = m2(p.month) + ' a month in subscriptions is ' + m2(p.year) + ' a year';
    var second = '';
    if (p.hours >= 0.1) {
      second = ' — ' + fmtHours(p.hours) + ' of work';
      if (p.days >= 0.1) second += ', ' + fmtDays(p.days) + ' days at my desk';
    }
    var third = '. Invested for five years at ' + fmtNum(state.rate, 1) + '%, it is about ' + m0(p.worth5) + '.';

    var cutLine = p.cut > 0
      ? '\n\nI could give back ' + m0(p.cutYear) + ' a year by cancelling ' + p.cut + '.'
      : '';

    return first + second + third + cutLine + '\n\n' + link;
  }

  function copyText(text, done) {
    function ok() { toast(done); }
    function fail() { toast('Clipboard blocked — select the numbers and copy by hand.'); }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(ok, function () { legacyCopy(text, ok, fail); });
    } else {
      legacyCopy(text, ok, fail);
    }
  }

  function legacyCopy(text, ok, fail) {
    var ta = document.createElement('textarea');
    ta.value = text;
    ta.setAttribute('readonly', '');
    ta.style.position = 'fixed';
    ta.style.top = '-1000px';
    document.body.appendChild(ta);
    ta.select();
    var done = false;
    try { done = document.execCommand('copy'); } catch (e) { done = false; }
    document.body.removeChild(ta);
    if (done) ok(); else fail();
  }

  function flash(button) {
    button.classList.add('is-done');
    clearTimeout(button.__t);
    button.__t = setTimeout(function () { button.classList.remove('is-done'); }, 1600);
  }

  /* ---------- canvas receipt --------------------------------- */
  function splitMoney(str) {
    var s = String(str);
    var sign = '';
    if (s.charAt(0) === '\u2212' || s.charAt(0) === '-') { sign = '\u2212'; s = s.slice(1); }
    var m = s.match(/^[^\d.,]+/);
    var sym = '';
    if (m) { sym = m[0]; s = s.slice(sym.length); }
    return { sign: sign, sym: sym.trim(), body: s };
  }

  function drawReceipt() {
    var p = LAST.p;
    var dec = state.cur === 'KRW' ? 0 : 2;
    var W = 1080, H = 1350;
    var canvas = document.createElement('canvas');
    canvas.width = W; canvas.height = H;
    var ctx = canvas.getContext('2d');

    var paper = '#f4efe3';
    var card = '#fffdf7';
    var ink = '#16140d';
    var ink2 = '#4f4838';
    var ink3 = '#6f6754';
    var rule = '#d8cfba';
    var accent = '#a2311c';
    var pos = '#1f4a37';

    var m2 = moneyFormatter(state.cur, dec);
    var m0 = moneyFormatter(state.cur, 0);

    ctx.fillStyle = paper;
    ctx.fillRect(0, 0, W, H);

    /* card with a torn bottom edge */
    var left = 62, right = W - 62, top = 54, bottom = H - 58, tooth = 13;
    ctx.fillStyle = card;
    ctx.beginPath();
    ctx.moveTo(left, top);
    ctx.lineTo(right, top);
    ctx.lineTo(right, bottom - tooth);
    var x = right, dir = 1;
    while (x > left) {
      x -= tooth * 2;
      ctx.lineTo(Math.max(left, x + tooth), dir ? bottom : bottom - tooth * 1.5);
      dir = dir ? 0 : 1;
    }
    ctx.lineTo(left, bottom - tooth);
    ctx.closePath();
    ctx.fill();
    ctx.strokeStyle = rule;
    ctx.lineWidth = 2;
    ctx.stroke();

    var px = left + 58;
    var pright = right - 58;

    [left + 44, right - 44].forEach(function (hx) {
      ctx.beginPath();
      ctx.arc(hx, top + 30, 9, 0, Math.PI * 2);
      ctx.fillStyle = paper;
      ctx.fill();
      ctx.strokeStyle = 'rgba(22,20,13,.18)';
      ctx.lineWidth = 2;
      ctx.stroke();
    });

    function mono(size, weight) {
      ctx.font = (weight || 400) + ' ' + size + 'px "IBM Plex Mono", ui-monospace, Menlo, monospace';
    }
    function serif(size, italic) {
      ctx.font = (italic ? 'italic ' : '') + size + 'px "Instrument Serif", Georgia, serif';
    }
    function spaced(text, x0, y, gap) {
      var cx = x0;
      for (var i = 0; i < text.length; i++) {
        ctx.fillText(text[i], cx, y);
        cx += ctx.measureText(text[i]).width + gap;
      }
    }
    function ruleLine(y, dashed, color) {
      ctx.save();
      ctx.strokeStyle = color || rule;
      ctx.lineWidth = 2;
      if (dashed) ctx.setLineDash([4, 7]);
      ctx.beginPath();
      ctx.moveTo(px, y);
      ctx.lineTo(pright, y);
      ctx.stroke();
      ctx.restore();
    }
    var inkCache = {};
    /* The won sign is drawn wider than its monospace cell, so its ink can run
       into the first digit. Measure the actual ink and reserve that instead. */
    function inkWidth(str, size, weight) {
      var key = str + '|' + size + '|' + (weight || 400);
      if (inkCache[key]) return inkCache[key];
      var c = document.createElement('canvas');
      c.width = Math.ceil(size * 2);
      c.height = Math.ceil(size * 2);
      var x = c.getContext('2d');
      x.font = (weight || 400) + ' ' + size + 'px "IBM Plex Mono", ui-monospace, Menlo, monospace';
      x.textBaseline = 'alphabetic';
      x.fillStyle = '#000';
      x.fillText(str, size * 0.5, size * 1.4);
      var data = x.getImageData(0, 0, c.width, c.height).data;
      var maxX = -1, minX = c.width;
      for (var py = 0; py < c.height; py++) {
        for (var px = 0; px < c.width; px++) {
          if (data[(py * c.width + px) * 4 + 3] > 0) {
            if (px > maxX) maxX = px;
            if (px < minX) minX = px;
          }
        }
      }
      var w = maxX >= 0 ? maxX - minX + 1 : Math.round(size * 0.6);
      inkCache[key] = w;
      return w;
    }
    function money(str, x0, y, size, color, align, weight) {
      var parts = splitMoney(str);
      var w = weight || 500;
      var symSize = Math.round(size * 0.86);
      mono(size, w);
      ctx.fillStyle = color;
      var symW = 0;
      if (parts.sym) {
        var ink = inkWidth(parts.sym, symSize, 400);
        symW = Math.max(ctx.measureText(parts.sym).width, ink) + Math.round(size * 0.05);
      }
      var bodyW = ctx.measureText(parts.sign + parts.body).width;
      var total = symW + bodyW;
      var startX = align === 'right' ? x0 - total : x0;
      if (parts.sym) {
        mono(symSize, 400);
        ctx.fillText(parts.sym, startX, y);
        mono(size, w);
      }
      ctx.fillText(parts.sign + parts.body, startX + symW, y);
      return total;
    }
    function fit(str, max, size, weight) {
      size = size || 22;
      mono(size, weight || 400);
      while (size > 12 && ctx.measureText(str).width > max) {
        size -= 1;
        mono(size, weight || 400);
      }
      return size;
    }

    /* head */
    mono(18, 500);
    ctx.fillStyle = ink3;
    spaced('ANSWER PICK / BLEED 02', px, top + 82, 3);
    ctx.textAlign = 'right';
    mono(18, 400);
    ctx.fillText(el.rDate.textContent, pright, top + 82);
    ctx.textAlign = 'left';
    ruleLine(top + 104, false);

    /* title */
    serif(46);
    ctx.fillStyle = ink;
    ctx.fillText('Your year of renewals.', px, top + 176);

    /* stamp: the hours */
    if (p.year > 0 && p.hours > 0) {
      ctx.save();
      ctx.translate(pright - 92, top + 150);
      ctx.rotate(-0.1);
      ctx.strokeStyle = accent;
      ctx.lineWidth = 3;
      var sw = 184, sh = 72;
      ctx.globalAlpha = .85;
      ctx.strokeRect(-sw / 2, -sh / 2, sw, sh);
      ctx.fillStyle = accent;
      ctx.textAlign = 'center';
      mono(27, 500);
      ctx.fillText(fmtHours(p.hours), 0, 3);
      mono(10, 400);
      ctx.fillText('OF WORK, A YEAR', 0, 24);
      ctx.restore();
      ctx.textAlign = 'left';
    }

    /* big yearly total */
    var y = top + 232;
    mono(15, 400);
    ctx.fillStyle = ink3;
    spaced('THE YEAR, RENEWED', px, y, 2.8);
    y += 76;
    var yearStr = m2(p.year);
    var bigSize = 82;
    mono(bigSize, 500);
    while (bigSize > 46 && ctx.measureText(yearStr).width > (pright - px) * 0.92) {
      bigSize -= 4;
      mono(bigSize, 500);
    }
    money(yearStr, px, y, bigSize, ink, 'left', 500);

    y += 34;
    mono(20, 400);
    ctx.fillStyle = ink3;
    var monthStr = m2(p.month);
    var line = (p.kept === 1 ? '1 subscription' : p.kept + ' subscriptions') + '  ·  ' + monthStr + ' a month';
    if (p.cut > 0) line += '  ·  ' + p.cut + ' unticked';
    ctx.fillText(line, px, y);

    /* item lines */
    y += 30;
    ruleLine(y, true);
    y += 34;

    var maxRows = 6;
    var rows = state.subs.filter(function (s) { return s.keep; }).slice(0, maxRows);
    var rowH = 34;
    rows.forEach(function (sub) {
      y += rowH;
      var amount = m2(monthlyOf(sub));
      mono(20, 400);
      var amtW = ctx.measureText(amount).width;
      var label = sub.name || 'Subscription';
      var avail = pright - px - amtW - 34;
      var labelSize = fit(label, avail, 20, 400);
      ctx.fillStyle = ink2;
      var shown = label;
      mono(labelSize, 400);
      while (shown.length > 4 && ctx.measureText(shown).width > avail) {
        shown = shown.slice(0, -2) + '…';
      }
      ctx.fillText(shown, px, y);
      var lw = ctx.measureText(shown).width;
      ctx.fillStyle = rule;
      for (var dx = px + lw + 10; dx < pright - amtW - 10; dx += 10) {
        ctx.fillRect(dx, y - 2, 2, 2);
      }
      money(amount, pright, y, 20, ink, 'right', 500);
      ctx.textAlign = 'left';
    });
    if (p.kept > maxRows) {
      y += rowH;
      mono(18, 400);
      ctx.fillStyle = ink3;
      ctx.fillText('+ ' + (p.kept - maxRows) + ' more', px, y);
    }
    if (!rows.length) {
      y += rowH;
      mono(19, 400);
      ctx.fillStyle = ink3;
      ctx.fillText('nothing renewing', px, y);
    }

    /* working time */
    y += 26;
    ruleLine(y, false);
    y += 36;
    mono(15, 400);
    ctx.fillStyle = ink3;
    spaced('THAT IS, IN WORKING TIME', px, y, 2.8);
    y += 66;
    mono(62, 500);
    ctx.fillStyle = ink;
    var daysStr = fmtDays(p.days);
    ctx.fillText(daysStr, px, y);
    var dw = ctx.measureText(daysStr).width;
    mono(20, 400);
    ctx.fillStyle = ink3;
    ctx.fillText(p.days === 1 || p.days === 0 ? 'day' : 'days', px + dw + 10, y);

    y += 30;
    mono(19, 400);
    ctx.fillStyle = ink2;
    ctx.fillText(fmtHours(p.hours) + ' at ' + m2(p.hourly) + ' an hour', px, y);

    /* share bar */
    var barW = pright - px;
    var barY = y + 24;
    var share = clamp(p.share, 0, 1);
    ctx.fillStyle = '#e6ddc9';
    ctx.fillRect(px, barY, barW, 10);
    ctx.fillStyle = accent;
    ctx.fillRect(px, barY, Math.max(3, barW * share), 10);
    mono(14, 400);
    ctx.fillStyle = ink3;
    ctx.fillText((share * 100 < 0.1 && share > 0 ? '<0.1' : (share * 100).toFixed(1)) +
      '% OF YOUR WORKING YEAR', px, barY + 28);

    /* five years */
    y = barY + 62;
    ruleLine(y, true);
    y += 34;
    mono(15, 400);
    ctx.fillStyle = ink3;
    spaced('FIVE YEARS OF IT, AT ' + fmtNum(state.rate, 1) + '% A YEAR', px, y, 2.4);
    y += 60;
    var worthStr = m0(p.worth5);
    var wSize = 58;
    mono(wSize, 500);
    while (wSize > 36 && ctx.measureText(worthStr).width > (pright - px) * 0.56) {
      wSize -= 3;
      mono(wSize, 500);
    }
    money(worthStr, px, y, wSize, ink, 'left', 500);

    /* right of the big five-year number: paid in / growth */
    mono(15, 400);
    ctx.fillStyle = ink3;
    ctx.textAlign = 'right';
    ctx.fillText(m0(p.paid5) + ' PAID IN', pright, y - 22);
    ctx.fillStyle = pos;
    ctx.fillText(m0(p.growth5) + ' OF GROWTH', pright, y + 14);
    ctx.textAlign = 'left';

    if (p.cut > 0) {
      y += 32;
      mono(17, 400);
      ctx.fillStyle = accent;
      ctx.fillText(p.cut + ' unticked would give back ' + m0(p.cutYear) + ' a year', px, y);
    }

    /* what it buys — only if the card has room above the foot */
    var buys = [];
    ITEMS.forEach(function (item) {
      var price = item.usd * RATES[state.cur];
      var count = price > 0 ? Math.floor(p.worth5 / price) : 0;
      if (count >= 1 && buys.length < 3) buys.push({ name: item.name, count: count });
    });
    if (buys.length && y + 60 < bottom - 90) {
      y += 44;
      ruleLine(y, false);
      y += 32;
      mono(15, 400);
      ctx.fillStyle = ink3;
      spaced('FIVE YEARS OF IT, PRICED IN THINGS', px, y, 2.4);
      buys.forEach(function (item) {
        y += 30;
        mono(19, 400);
        ctx.fillStyle = ink2;
        ctx.fillText(item.name, px, y);
        ctx.textAlign = 'right';
        ctx.fillStyle = pos;
        mono(19, 500);
        ctx.fillText('\u00d7' + item.count.toLocaleString(LOCALE[state.cur] || 'en-US'), pright, y);
        ctx.textAlign = 'left';
      });
    }

    /* foot */
    mono(17, 400);
    ctx.fillStyle = ink3;
    ctx.fillText('minmax10.com/en', px, bottom - 30);
    ctx.textAlign = 'right';
    ctx.fillText('estimates, not advice', pright, bottom - 30);
    ctx.textAlign = 'left';

    return canvas;
  }

  function saveImage() {
    var canvas;
    try { canvas = drawReceipt(); }
    catch (e) { toast('Could not draw the image in this browser.'); return; }
    canvas.toBlob(function (blob) {
      if (!blob) { toast('Could not save the image here.'); return; }
      var url = URL.createObjectURL(blob);
      var a = document.createElement('a');
      a.href = url;
      a.download = 'subscription-bleed-receipt.png';
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      setTimeout(function () { URL.revokeObjectURL(url); }, 4000);
      flash(el.btnImage);
      toast('Saved as subscription-bleed-receipt.png');
    }, 'image/png');
  }

  /* ---------- wire up ---------------------------------------- */
  el.payRange.addEventListener('input', function () {
    state.pay = clamp(parseFloat(el.payRange.value) || 0, 0, 1e9);
    el.pay.value = String(state.pay);
    refresh();
    queueUrl();
  });
  el.pay.addEventListener('input', function () {
    state.pay = Math.max(0, num(el.pay, 0));
    refresh();
    queueUrl();
  });
  el.pay.addEventListener('blur', function () {
    el.pay.value = String(state.pay);
    syncSliders();
  });

  el.rateRange.addEventListener('input', function () {
    state.rate = clamp(parseFloat(el.rateRange.value) || 0, 0, 30);
    el.rate.value = String(state.rate);
    refresh();
    queueUrl();
  });
  el.rate.addEventListener('input', function () {
    state.rate = clamp(num(el.rate, 0), 0, 30);
    refresh();
    queueUrl();
  });

  el.hours.addEventListener('input', function () {
    state.hours = clamp(num(el.hours, 40), 1, 100);
    refresh();
    queueUrl();
  });
  el.days.addEventListener('input', function () {
    state.days = clamp(num(el.days, 5), 1, 7);
    refresh();
    queueUrl();
  });

  document.querySelectorAll('[data-basis]').forEach(function (b) {
    b.addEventListener('click', function () { setBasis(b.getAttribute('data-basis'), true); queueUrl(); });
  });

  document.querySelectorAll('[data-cur]').forEach(function (b) {
    b.addEventListener('click', function () { setCurrency(b.getAttribute('data-cur'), true); });
  });

  document.querySelectorAll('[data-pay]').forEach(function (b) {
    b.addEventListener('click', function () { applyPayPreset(b.getAttribute('data-pay')); });
  });

  document.querySelectorAll('.add-chip').forEach(function (chip) {
    chip.addEventListener('click', function () { addSub(chip.getAttribute('data-add')); });
  });

  el.addRow.addEventListener('click', function () {
    state.subs.push({
      id: '',
      name: 'New subscription',
      amount: 0,
      period: 'mo',
      cat: 'other',
      keep: true
    });
    renderList();
    refresh();
    queueUrl();
    var inputs = el.subList.querySelectorAll('.sub-name');
    var last = inputs[inputs.length - 1];
    if (last) { last.focus(); last.select(); }
  });

  document.querySelectorAll('.th-btn').forEach(function (b) {
    b.addEventListener('click', function () { setTheme(b.getAttribute('data-theme')); });
  });

  el.btnImage.addEventListener('click', function () {
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(saveImage, saveImage);
    else saveImage();
  });

  el.btnCopyPost.addEventListener('click', function () {
    copyText(postText(), 'Copied — paste it into Reddit or X.');
    flash(el.btnCopyPost);
  });

  el.btnShare.addEventListener('click', function () {
    var url = location.origin + location.pathname + '?' + params().toString();
    copyText(url, 'Link copied — it carries your list and figures.');
    flash(el.btnShare);
  });

  /* ---------- boot ------------------------------------------- */
  function seed() {
    state.subs = DEFAULT_SUBS.map(function (s) {
      return {
        id: s.id, name: s.name, amount: convAmount(s.usd), period: s.period, cat: s.cat, keep: s.keep
      };
    });
  }

  applyParams();
  if (!PARAM_SUBS && !state.subs.length) seed();
  setTheme('system');
  setBasisUI();
  setCurrencyUI();
  renderList();
  refresh();

  if (window.matchMedia) {
    var mq = window.matchMedia('(prefers-color-scheme: dark)');
    var onChange = function () { syncThemeColor(); };
    if (mq.addEventListener) mq.addEventListener('change', onChange);
    else if (mq.addListener) mq.addListener(onChange);
  }
})();
