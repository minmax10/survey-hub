/* =============================================================
   /en/ — Real hourly wage & screen-time cost
   Vanilla JS. No network, no storage. State can ride in the URL.
   ============================================================= */
(function () {
  'use strict';

  /* ---------- constants -------------------------------------- */
  var RATES = { USD: 1, EUR: 0.92, GBP: 0.79, KRW: 1380 };
  var LOCALE = { USD: 'en-US', EUR: 'en-IE', GBP: 'en-GB', KRW: 'ko-KR' };
  var SYMBOL = { USD: '$', EUR: '€', GBP: '£', KRW: '₩' };

  /* Retail prices, in US dollars, converted at the same fixed rates. */
  var ITEMS = [
    { name: 'A games console', usd: 499 },
    { name: 'A laptop', usd: 999 },
    { name: 'A short-haul return flight', usd: 420 },
    { name: 'A month of rent', usd: 1450 },
    { name: 'A week away', usd: 2100 },
    { name: 'A used car', usd: 8500 }
  ].sort(function (a, b) { return a.usd - b.usd; });

  var WEEKS = 52;
  var DAYS_YEAR = 365;
  var WEEKS_MONTH = 52 / 12;

  /* Realistic starting points, not claims about anyone. One tap fills every
     field, screen time included, so a finished receipt exists before the first
     slider is touched. Everything stays editable afterwards. */
  var PRESETS = {
    nyc: {
      label: 'NYC commuter',
      cur: 'USD', basis: 'salary', amount: 7083, hours: 40, days: 5,
      tax: 30, costs: 320, commute: 70, prep: 25, brk: 30, recover: 25,
      screen: 3.5
    },
    remote: {
      label: 'Remote dev',
      cur: 'USD', basis: 'salary', amount: 10000, hours: 40, days: 5,
      tax: 30, costs: 120, commute: 0, prep: 10, brk: 20, recover: 25,
      screen: 4
    },
    barista: {
      label: 'Barista / retail',
      cur: 'USD', basis: 'hourly', amount: 18, hours: 32, days: 5,
      tax: 14, costs: 70, commute: 30, prep: 20, brk: 15, recover: 20,
      screen: 3
    },
    grad: {
      label: 'Grad / intern',
      cur: 'USD', basis: 'salary', amount: 4000, hours: 40, days: 5,
      tax: 20, costs: 150, commute: 45, prep: 25, brk: 30, recover: 20,
      screen: 4.5
    }
  };

  var REDUCE = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- element lookup --------------------------------- */
  function $(id) { return document.getElementById(id); }

  var el = {
    amount: $('fAmount'), amountRange: $('fAmountRange'), amountLabel: $('amountLabel'),
    curSym: $('curSym'), costSym: $('costSym'),
    hours: $('fHours'), days: $('fDays'), tax: $('fTax'), costs: $('fCosts'),
    commute: $('fCommute'), commuteRange: $('fCommuteRange'),
    prep: $('fPrep'), prepRange: $('fPrepRange'),
    brk: $('fBreak'), brkRange: $('fBreakRange'),
    recover: $('fRecover'), recoverRange: $('fRecoverRange'),
    hiddenSum: $('hiddenSum'), hiddenSumWeek: $('hiddenSumWeek'),
    screen: $('fScreen'), screenRange: $('fScreenRange'), cap: $('fCap'),
    capOut: $('oCap'), capSave2: $('oCapSave2'),
    oNominal: $('oNominal'), oNet: $('oNet'), oCostYear: $('oCostYear'), oTied: $('oTied'),
    oReal: $('oReal'), oDrop: $('oDrop'),
    barPaid: $('barPaid'), barHidden: $('barHidden'),
    barPaidTxt: $('barPaidTxt'), barHiddenTxt: $('barHiddenTxt'),
    oScreen: $('oScreen'), oScreenYear: $('oScreenYear'),
    oDay: $('oDay'), oMonth: $('oMonth'), oYear: $('oYear'), oTen: $('oTen'),
    oNominalMark: $('oNominalMark'), oNetMark: $('oNetMark'), oCostMark: $('oCostMark'),
    oRealMark: $('oRealMark'), oDayMark: $('oDayMark'), oMonthMark: $('oMonthMark'),
    oYearMark: $('oYearMark'), oTenMark: $('oTenMark'),
    oCapSave: $('oCapSave'), oBuys: $('oBuys'), rDate: $('rDate'),
    stamp: $('stamp'), stampPct: $('stampPct'),
    stack: $('stack'), lNominal: $('lNominal'), lNominalMark: $('lNominalMark'),
    kTax: $('kTax'), kTaxPct: $('kTaxPct'),
    kCost: $('kCost'), kCostPct: $('kCostPct'),
    kCommute: $('kCommute'), kCommutePct: $('kCommutePct'),
    kPrep: $('kPrep'), kPrepPct: $('kPrepPct'),
    kKeep: $('kKeep'), kKeepPct: $('kKeepPct'),
    leakNote: $('leakNote'),
    payScaleMin: $('payScaleMin'), payScaleMax: $('payScaleMax'),
    btnImage: $('btnImage'), btnCopyPost: $('btnCopyPost'), btnShare: $('btnShare'),
    btnShareX: $('btnShareX'),
    toast: $('toast'), toastMsg: $('toastMsg'), sr: $('srSummary')
  };

  var cur = 'USD';
  var basis = 'hourly';
  var preset = null;
  var STORAGE = null;   /* last computed result, for the canvas and copy */
  var LAST = null;      /* last state + result */

  /* ---------- helpers ---------------------------------------- */
  function clamp(v, lo, hi) { return Math.min(hi, Math.max(lo, v)); }
  function num(node, fallback) {
    var v = parseFloat(node.value);
    return isFinite(v) ? v : fallback;
  }
  function round2(v) { return Math.round(v * 100) / 100; }
  function roundTo(v, step) { return Math.round(v / step) * step; }

  function moneyFormatter(c, dec) {
    var f;
    try {
      f = new Intl.NumberFormat(LOCALE[c] || 'en-US', {
        style: 'currency', currency: c,
        minimumFractionDigits: dec, maximumFractionDigits: dec
      });
    } catch (e) { f = null; }
    return function (v) {
      if (f) return f.format(v);
      return (SYMBOL[c] || '$') + v.toFixed(dec);
    };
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

  /* The won sign is drawn wider than its cell in most monospace faces, so for
     KRW the symbol sits in its own small span and the number is formatted bare. */
  function setMoney(node, mark, value, c, dec) {
    if (c === 'KRW') {
      mark.textContent = (value < 0 ? '\u2212' : '') + '\u20a9';
      tween(node, Math.abs(value), plainFormatter(c, dec));
    } else {
      mark.textContent = '';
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

  function fmtHours(v) {
    var r = Math.round(v * 10) / 10;
    return (r % 1 === 0 ? r.toFixed(0) : r.toFixed(1)) + ' h';
  }

  function compactMoney(v) {
    var s = SYMBOL[cur] || '$';
    if (v >= 1e7) return s + (v / 1e6).toFixed(1).replace(/\.0$/, '') + 'M';
    if (v >= 1e4) return s + Math.round(v / 1000) + 'k';
    if (v >= 1000) return s + (v / 1000).toFixed(1).replace(/\.0$/, '') + 'k';
    return s + Math.round(v);
  }

  /* ---------- read + compute --------------------------------- */
  function readState() {
    var days = clamp(num(el.days, 5), 1, 7);
    var paid = clamp(num(el.hours, 40), 1, 168);
    var commute = clamp(num(el.commute, 0), 0, 600);
    var prep = clamp(num(el.prep, 0), 0, 600);
    var brk = clamp(num(el.brk, 0), 0, 600);
    var recover = clamp(num(el.recover, 0), 0, 600);

    return {
      cur: cur,
      basis: basis,
      amount: clamp(num(el.amount, 0), 0, 10000000),
      paid: paid,
      days: days,
      tax: clamp(num(el.tax, 0), 0, 80) / 100,
      costs: clamp(num(el.costs, 0), 0, 1000000),
      commute: commute, prep: prep, brk: brk, recover: recover,
      hiddenMin: commute + prep + brk + recover,
      screen: clamp(num(el.screen, 0), 0, 24),
      cap: clamp(num(el.cap, 0), 0, 24)
    };
  }

  function compute(s) {
    var grossAnnual = s.basis === 'hourly' ? s.amount * s.paid * WEEKS : s.amount * 12;
    var netAnnual = grossAnnual * (1 - s.tax);
    var costAnnual = s.costs * 12;
    var takeAnnual = netAnnual - costAnnual;

    var paidAnnual = s.paid * WEEKS;
    var hiddenAnnual = s.hiddenMin * s.days * WEEKS / 60;
    var totalAnnual = paidAnnual + hiddenAnnual;

    var nominal = paidAnnual > 0 ? grossAnnual / paidAnnual : 0;
    var real = totalAnnual > 0 ? takeAnnual / totalAnnual : 0;
    var cut = nominal > 0 ? 1 - real / nominal : 0;

    var hiddenWeek = s.hiddenMin * s.days / 60;
    var burnDay = real * s.screen;
    var burnMonth = real * s.screen * DAYS_YEAR / 12;
    var burnYear = real * s.screen * DAYS_YEAR;

    var capped = Math.min(s.cap, s.screen);

    return {
      cur: s.cur, basis: s.basis, screen: s.screen,
      grossAnnual: grossAnnual,
      nominal: nominal,
      net: nominal * (1 - s.tax),
      costAnnual: costAnnual,
      takeAnnual: takeAnnual,
      paidWeek: s.paid,
      hiddenWeek: hiddenWeek,
      tiedWeek: s.paid + hiddenWeek,
      hiddenAnnual: hiddenAnnual,
      paidShare: totalAnnual > 0 ? paidAnnual / totalAnnual : 0,
      real: real,
      cut: cut,
      burnDay: burnDay,
      burnMonth: burnMonth,
      burnYear: burnYear,
      burnTen: burnYear * 10,
      screenHoursYear: s.screen * DAYS_YEAR,
      screenDaysYear: s.screen * DAYS_YEAR / 8,
      cap: capped,
      capSave: (s.screen - capped) * DAYS_YEAR * real,
      capHours: (s.screen - capped) * DAYS_YEAR,
      taxPct: s.tax
    };
  }

  /* ---------- render ----------------------------------------- */
  function render() {
    var s = readState();
    var p = compute(s);
    STORAGE = p;
    LAST = { s: s, p: p };

    var dec = p.cur === 'KRW' ? 0 : 2;
    var m2 = moneyFormatter(p.cur, dec);
    var m0 = moneyFormatter(p.cur, 0);
    var sym = SYMBOL[p.cur] || '$';

    el.curSym.textContent = sym;
    el.costSym.textContent = sym;
    el.amountLabel.textContent = p.basis === 'hourly' ? 'Gross hourly rate' : 'Gross monthly salary';
    el.amountRange.setAttribute('aria-label', (p.basis === 'hourly' ? 'Gross hourly rate' : 'Gross monthly salary') + ', slider');

    /* hidden time summary */
    var hm = s.hiddenMin;
    el.hiddenSum.textContent = fmtHoursValue(hm / 60) + ' a workday';
    el.hiddenSumWeek.textContent = fmtHoursValue(p.hiddenWeek) + ' a week';

    /* step 1 lines */
    setMoney(el.oNominal, el.oNominalMark, p.nominal, p.cur, dec);
    setMoney(el.oNet, el.oNetMark, p.net, p.cur, dec);
    setMoney(el.oCostYear, el.oCostMark, Math.abs(p.costAnnual), p.cur, 0);
    el.oTied.textContent = fmtHours(p.tiedWeek);

    setMoney(el.oReal, el.oRealMark, p.real, p.cur, dec);
    el.oDrop.textContent = (p.cut >= 0 ? '\u2212' : '+') + Math.abs(p.cut * 100).toFixed(1) + '%';

    var paidPct = clamp(p.paidShare * 100, 0, 100);
    el.barPaid.style.width = paidPct.toFixed(2) + '%';
    el.barHidden.style.width = (100 - paidPct).toFixed(2) + '%';
    el.barPaidTxt.textContent = fmtHours(p.paidWeek);
    el.barHiddenTxt.textContent = fmtHours(p.hiddenWeek);

    /* step 2 lines */
    el.oScreen.textContent = p.screen.toFixed(1) + ' h';
    el.oScreenYear.textContent = Math.round(p.screenHoursYear).toLocaleString(LOCALE[p.cur] || 'en-US') +
      ' h · ' + Math.round(p.screenDaysYear) + ' workdays';

    setMoney(el.oDay, el.oDayMark, p.burnDay, p.cur, dec);
    setMoney(el.oMonth, el.oMonthMark, p.burnMonth, p.cur, 0);
    setMoney(el.oYear, el.oYearMark, p.burnYear, p.cur, 0);
    setMoney(el.oTen, el.oTenMark, p.burnTen, p.cur, 0);

    tween(el.oCapSave, p.capSave, m0);
    el.capOut.textContent = p.cap.toFixed(1);
    tween(el.capSave2, p.capSave, m0);

    el.oBuys.textContent = '';
    ITEMS.forEach(function (item) {
      var price = item.usd * RATES[p.cur];
      var count = price > 0 ? Math.floor(p.burnYear / price) : 0;
      var li = document.createElement('li');
      if (count >= 1) li.className = 'is-on';
      var label = document.createElement('span');
      label.textContent = item.name + ' · ' + m0(price);
      var q = document.createElement('span');
      q.className = 'q';
      q.textContent = count >= 1 ? '\u00d7' + count.toLocaleString(LOCALE[p.cur] || 'en-US') : '\u2014';
      li.appendChild(label);
      li.appendChild(q);
      el.oBuys.appendChild(li);
    });

    /* stamp */
    if (p.cut > 0.02 && p.nominal > 0) {
      el.stamp.classList.remove('is-off');
      el.stampPct.textContent = '\u2212' + Math.abs(p.cut * 100).toFixed(0) + '%';
    } else {
      el.stamp.classList.add('is-off');
    }

    renderLeak(s, p, dec);
    syncSliders(s, p);
    sizeNumberFields();

    /* date */
    var d = new Date();
    el.rDate.textContent = d.toLocaleDateString('en-US', { month: 'short', day: '2-digit', year: 'numeric' })
      .toUpperCase();

    markScreenPresets(s.screen);
    markChips();

    queueSummary(p, m2, m0);
    queueUrl();
    updateShareX();
  }

  function fmtHoursValue(v) {    var r = Math.round(v * 10) / 10;
    return (r % 1 === 0 ? r.toFixed(0) : r.toFixed(1)) + ' h';
  }

  /* ---------- leakage band ----------------------------------- */
  function renderLeak(s, p, dec) {
    var m2 = moneyFormatter(p.cur, dec);
    var total = p.nominal;
    var paidAnnual = p.paidWeek * WEEKS;

    var costPh = paidAnnual > 0 ? p.costAnnual / paidAnnual : 0;
    var perMin = paidAnnual > 0
      ? (s.days * WEEKS / 60) / paidAnnual * p.real
      : 0;

    var vals = {
      tax: total * s.tax,
      cost: costPh,
      commute: s.commute * perMin,
      prep: (s.prep + s.brk + s.recover) * perMin,
      keep: p.real
    };

    ['tax', 'cost', 'commute', 'prep', 'keep'].forEach(function (k) {
      var v = Math.max(0, vals[k]);
      var pct = total > 0 ? clamp(v / total * 100, 0, 100) : 0;
      var seg = el.stack.querySelector('.sg[data-seg="' + k + '"]');
      if (seg) seg.style.width = pct.toFixed(2) + '%';
    });

    var label = {
      tax: el.kTax, cost: el.kCost, commute: el.kCommute, prep: el.kPrep, keep: el.kKeep
    };
    var pctNode = {
      tax: el.kTaxPct, cost: el.kCostPct, commute: el.kCommutePct, prep: el.kPrepPct, keep: el.kKeepPct
    };

    Object.keys(vals).forEach(function (k) {
      var v = Math.max(0, vals[k]);
      var pct = total > 0 ? clamp(v / total * 100, 0, 100) : 0;
      label[k].textContent = m2(v);
      pctNode[k].textContent = pct.toFixed(1) + '%';
    });

    setMoney(el.lNominal, el.lNominalMark, total, p.cur, dec);

    /* accessible one-liner for the bar */
    el.stack.setAttribute('aria-label',
      'One quoted hour of ' + m2(total) + ' splits into ' +
      m2(vals.tax) + ' deductions, ' + m2(vals.cost) + ' work spending, ' +
      m2(vals.commute) + ' commute, ' + m2(vals.prep) + ' prep and switch-off, leaving ' +
      m2(vals.keep) + ' for an hour of life.');

    /* plain-language note */
    el.leakNote.textContent = '';
    if (total <= 0) {
      el.leakNote.textContent = 'Enter a pay rate above and this bar shows where each quoted hour goes.';
      return;
    }
    var lost = Math.max(0, total - p.real);
    var b1 = document.createElement('b'); b1.textContent = m2(lost);
    var b2 = document.createElement('b'); b2.textContent = m2(total);
    el.leakNote.appendChild(b1);
    el.leakNote.appendChild(document.createTextNode(" of every "));
    el.leakNote.appendChild(b2);
    el.leakNote.appendChild(document.createTextNode(
      " quoted never reaches an hour of your life \u2014 tax, the job's own costs and the unpaid time around it."
    ));
  }

  /* legend hover highlights its segment */
  function bindLegend() {
    var rows = document.querySelectorAll('.stack-key li');
    rows.forEach(function (row) {
      var key = row.getAttribute('data-seg');
      var seg = el.stack.querySelector('.sg[data-seg="' + key + '"]');
      if (!seg) return;
      function on() { el.stack.classList.add('has-hl'); seg.classList.add('is-hl'); }
      function off() { el.stack.classList.remove('has-hl'); seg.classList.remove('is-hl'); }
      row.addEventListener('mouseenter', on);
      row.addEventListener('mouseleave', off);
      row.addEventListener('focusin', on);
      row.addEventListener('focusout', off);
    });
  }

  /* ---------- sliders ---------------------------------------- */
  function payBase() {
    if (basis === 'hourly') return cur === 'KRW' ? 40000 : 100;
    return cur === 'KRW' ? 10000000 : 8000;
  }
  function payStep() {
    if (basis === 'hourly') return cur === 'KRW' ? 500 : 1;
    return cur === 'KRW' ? 100000 : 50;
  }

  function setRangeFill(node, ratio) {
    node.style.setProperty('--p', (clamp(ratio, 0, 1) * 100).toFixed(2) + '%');
  }

  function syncSlider(range, value, baseMax, step) {
    var max = Math.max(baseMax, Math.ceil((value * 1.25) / step) * step);
    if (Math.abs(parseFloat(range.max) - max) > 0.0001) {
      range.max = String(max);
    }
    if (Math.abs(parseFloat(range.value) - value) > 0.0001) {
      range.value = String(clamp(value, 0, max));
    }
    setRangeFill(range, max > 0 ? value / max : 0);
    return max;
  }

  function syncSliders(s) {
    var payMax = syncSlider(el.amountRange, s.amount, payBase(), payStep());
    el.payScaleMin.textContent = (SYMBOL[cur] || '$') + '0';
    el.payScaleMax.textContent = compactMoney(payMax);

    syncSlider(el.commuteRange, s.commute, 180, 5);
    syncSlider(el.prepRange, s.prep, 120, 5);
    syncSlider(el.brkRange, s.brk, 120, 5);
    syncSlider(el.recoverRange, s.recover, 180, 5);
    syncSlider(el.screenRange, s.screen, 12, 0.1);

    var capMax = Math.max(0.1, s.screen);
    el.cap.max = String(capMax);
    el.cap.value = String(Math.min(s.cap, s.screen));
    setRangeFill(el.cap, s.screen > 0 ? Math.min(s.cap, s.screen) / s.screen : 0);
  }

  var NUM_FIELDS = [];

  /* number boxes hug their value so a short number is not marooned in a wide box */
  function sizeNumberFields() {
    NUM_FIELDS.forEach(function (node) {
      var v = String(node.value || '0');
      node.style.width = (Math.min(10, Math.max(1.6, v.length + 0.2))) + 'ch';
    });
    var sv = String(el.screen.value || '0');
    el.screen.style.width = (Math.min(5, Math.max(1.4, sv.length + 0.3))) + 'ch';
  }

  function markScreenPresets(hours) {
    var buttons = document.querySelectorAll('.preset');
    for (var i = 0; i < buttons.length; i++) {
      var on = Math.abs(parseFloat(buttons[i].getAttribute('data-h')) - hours) < 0.05;
      buttons[i].classList.toggle('is-on', on);
    }
  }

  function markChips() {
    document.querySelectorAll('.chip').forEach(function (chip) {
      var on = chip.getAttribute('data-preset') === preset;
      chip.classList.toggle('is-on', on);
      chip.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
  }

  /* ---------- screen-reader summary (debounced) -------------- */
  var srTimer = 0;
  function queueSummary(p, m2, m0) {
    clearTimeout(srTimer);
    srTimer = setTimeout(function () {
      el.sr.textContent = 'Your real hourly wage is ' + m2(p.real) +
        ', about ' + Math.abs(p.cut * 100).toFixed(0) + ' per cent below your quoted rate. ' +
        p.screen.toFixed(1) + ' hours of screen time a day costs ' + m0(p.burnYear) + ' a year at that rate.';
    }, 900);
  }

  /* ---------- URL state -------------------------------------- */
  var urlTimer = 0;
  function currentParams() {
    var pr = new URLSearchParams();
    pr.set('b', basis);
    pr.set('cu', cur);
    pr.set('a', round2(num(el.amount, 0)));
    pr.set('ph', round2(num(el.hours, 40)));
    pr.set('wd', round2(num(el.days, 5)));
    pr.set('tx', round2(num(el.tax, 0)));
    pr.set('cs', round2(num(el.costs, 0)));
    pr.set('cm', Math.round(num(el.commute, 0)));
    pr.set('pp', Math.round(num(el.prep, 0)));
    pr.set('bk', Math.round(num(el.brk, 0)));
    pr.set('rc', Math.round(num(el.recover, 0)));
    pr.set('sc', round2(num(el.screen, 0)));
    return pr;
  }

  function queueUrl() {
    clearTimeout(urlTimer);
    urlTimer = setTimeout(function () {
      try {
        var qs = currentParams().toString();
        history.replaceState(null, '', location.pathname + (qs ? '?' + qs : ''));
      } catch (e) { /* file:// or sandboxed: ignore */ }
    }, 500);
  }

  function applyParams() {
    var q;
    try { q = new URLSearchParams(location.search); } catch (e) { return; }
    if (!q.has('a') && !q.has('sc') && !q.has('b')) return;

    function put(node, key) {
      if (!q.has(key)) return;
      var v = parseFloat(q.get(key));
      if (isFinite(v)) node.value = String(v);
    }

    var b = q.get('b');
    if (b === 'salary' || b === 'hourly') { basis = b; setBasisUI(); }
    var cu = q.get('cu');
    if (cu && RATES[cu]) { cur = cu; setCurrencyUI(); }

    put(el.amount, 'a');
    put(el.hours, 'ph');
    put(el.days, 'wd');
    put(el.tax, 'tx');
    put(el.costs, 'cs');
    put(el.commute, 'cm');
    put(el.prep, 'pp');
    put(el.brk, 'bk');
    put(el.recover, 'rc');
    put(el.screen, 'sc');

    el.cap.max = String(clamp(num(el.screen, 0), 0, 24));
    el.cap.value = String(Math.min(1, clamp(num(el.screen, 0), 0, 24)));
  }

  /* ---------- basis / currency / preset ---------------------- */
  function setBasisUI() {
    document.querySelectorAll('[data-basis]').forEach(function (button) {
      var on = button.getAttribute('data-basis') === basis;
      button.classList.toggle('is-on', on);
      button.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
  }

  function setBasis(next, convert) {
    if (next === basis) { setBasisUI(); return; }
    var was = basis;
    basis = next;
    setBasisUI();
    if (convert) {
      var amount = num(el.amount, 0);
      var paid = clamp(num(el.hours, 40), 1, 168);
      var converted;
      if (was === 'hourly' && next === 'salary') {
        converted = amount * paid * WEEKS_MONTH;
        converted = roundNice(converted, cur, 'salary');
      } else {
        converted = amount / (paid * WEEKS_MONTH);
        converted = roundNice(converted, cur, 'hour');
      }
      el.amount.value = String(converted);
    }
    preset = null;
    render();
  }

  function roundNice(v, c, kind) {
    if (!isFinite(v) || v <= 0) return 0;
    var step;
    if (c === 'KRW') step = kind === 'hour' ? 100 : 10000;
    else step = kind === 'hour' ? 0.5 : 10;
    return Math.round(v / step) * step;
  }

  function setCurrencyUI() {
    document.querySelectorAll('[data-cur]').forEach(function (button) {
      var on = button.getAttribute('data-cur') === cur;
      button.classList.toggle('is-on', on);
      button.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
  }

  function setCurrency(next, convert) {
    if (!RATES[next] || next === cur) { setCurrencyUI(); return; }
    var from = cur;
    cur = next;
    setCurrencyUI();
    if (convert) {
      var ratio = RATES[next] / RATES[from];
      var kind = basis === 'hourly' ? 'hour' : 'salary';
      var amount = num(el.amount, 0) * ratio;
      var costs = num(el.costs, 0) * ratio;
      el.amount.value = String(roundNice(amount, next, kind));
      var costStep = next === 'KRW' ? 1000 : 1;
      el.costs.value = String(Math.round(costs / costStep) * costStep);
      preset = null;
    }
    render();
  }

  function applyPreset(id) {
    var p = PRESETS[id];
    if (!p) return;
    cur = p.cur;
    basis = p.basis;
    setCurrencyUI();
    setBasisUI();

    el.amount.value = String(p.amount);
    el.hours.value = String(p.hours);
    el.days.value = String(p.days);
    el.tax.value = String(p.tax);
    el.costs.value = String(p.costs);
    el.commute.value = String(p.commute);
    el.prep.value = String(p.prep);
    el.brk.value = String(p.brk);
    el.recover.value = String(p.recover);
    el.screen.value = String(p.screen);
    el.cap.value = '1';

    preset = id;
    render();
    toast((p.label || 'Preset') + ' loaded \u2014 every number stays editable.');
    revealReceipt();
  }

  /* On a phone the receipt sits below the form, so a preset press scrolls it
     into view; on a wide screen it is already there and nothing moves. */
  function revealReceipt() {
    var node = document.getElementById('receipt');
    if (!node || !node.getBoundingClientRect) return;
    var r = node.getBoundingClientRect();
    var vh = window.innerHeight || document.documentElement.clientHeight || 0;
    if (r.top > vh * 0.55 || r.bottom < 80) {
      try {
        node.scrollIntoView({ behavior: REDUCE ? 'auto' : 'smooth', block: 'start' });
      } catch (e) {
        node.scrollIntoView();
      }
    }
  }

  /* ---------- theme ------------------------------------------ */
  function setTheme(next) {
    if (next === 'system') document.documentElement.removeAttribute('data-theme');
    else document.documentElement.setAttribute('data-theme', next);

    document.querySelectorAll('.th-btn').forEach(function (button) {
      var on = button.getAttribute('data-theme') === next;
      button.classList.toggle('is-on', on);
      button.setAttribute('aria-pressed', on ? 'true' : 'false');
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

  /* ---------- toast ------------------------------------------ */
  var toastTimer = 0;
  function toast(message) {
    el.toastMsg.textContent = message;
    el.toast.classList.add('is-on');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.toast.classList.remove('is-on'); }, 2800);
  }

  /* ---------- receipt text ----------------------------------- */
  function receiptText() {
    var p = STORAGE;
    var dec = p.cur === 'KRW' ? 0 : 2;
    var m2 = moneyFormatter(p.cur, dec);
    var m0 = moneyFormatter(p.cur, 0);
    var line = function (k, v) {
      var key = k.length > 29 ? k.slice(0, 28) + '…' : k;
      var padLen = 32 - key.length;
      return key + new Array(Math.max(1, padLen)).join(' ') + v;
    };
    var dash = '-----------------------------------';
    return [
      'THE REAL WAGE RECEIPT',
      el.rDate.textContent.toLowerCase(),
      dash,
      line('Nominal, per paid hour', m2(p.nominal)),
      line('After deductions', m2(p.net)),
      line('Real hourly wage', m2(p.real)),
      line('Cut from the quote', (p.cut >= 0 ? '-' : '+') + Math.abs(p.cut * 100).toFixed(1) + '%'),
      line('Hours work touches, weekly', fmtHours(p.tiedWeek)),
      line('   paid / unpaid', fmtHours(p.paidWeek) + ' / ' + fmtHours(p.hiddenWeek)),
      dash,
      line('Screen time, per day', p.screen.toFixed(1) + ' h'),
      line('That is, per year', Math.round(p.screenHoursYear) + ' h'),
      line('Today', m2(p.burnDay)),
      line('This month', m0(p.burnMonth)),
      line('This year', m0(p.burnYear)),
      line('Ten years', m0(p.burnTen)),
      dash,
      'minmax10.com/en',
      'Estimates, not advice.'
    ].join('\n');
  }

  /* social post, short enough for X and blunt enough for Reddit */
  function postText() {
    var p = STORAGE;
    var s = LAST.s;
    var dec = p.cur === 'KRW' ? 0 : 2;
    var m2 = moneyFormatter(p.cur, dec);
    var m0 = moneyFormatter(p.cur, 0);
    var hiddenH = Math.round(s.hiddenMin / 6) / 10;

    return 'The contract says ' + m2(p.nominal) + ' an hour. Add the tax, the ' +
      m0(p.costAnnual / 12) + ' a month the job costs, and ' +
      (hiddenH % 1 === 0 ? hiddenH.toFixed(0) : hiddenH.toFixed(1)) +
      ' unpaid hours a day: an hour of my life earns ' + m2(p.real) + '.\n\n' +
      (p.screen % 1 === 0 ? p.screen.toFixed(0) : p.screen.toFixed(1)) +
      'h of phone a day = ' + m0(p.burnYear) + ' a year at that rate.\n\n' +
      'minmax10.com/en';
  }

  /* The one line someone would actually post: their own numbers, no pitch. */
  function xPostText() {
    var p = STORAGE;
    if (!p || !(p.nominal > 0)) {
      return 'What an hour of your life actually earns, once the tax, the commute and the phone are counted.';
    }
    var dec = p.cur === 'KRW' ? 0 : 2;
    var m2 = moneyFormatter(p.cur, dec);
    var m0 = moneyFormatter(p.cur, 0);
    var sh = p.screen;
    var shTxt = (sh % 1 === 0 ? sh.toFixed(0) : sh.toFixed(1));
    return 'My contract says ' + m2(p.nominal) + '/hr. After tax, commute & prep my real wage is ' +
      m2(p.real) + '/hr \u2014 and ' + shTxt + 'h of phone a day costs me ' +
      m0(p.burnYear) + ' a year of my life.';
  }

  function shareUrl() {
    return location.origin + location.pathname + '?' + currentParams().toString();
  }

  /* The button is an anchor, so the link opens without a popup blocker and the
     phone can hand it to the X app. Its address is rebuilt with every render. */
  function updateShareX() {
    if (!el.btnShareX) return;
    var text = xPostText();
    el.btnShareX.href = 'https://twitter.com/intent/tweet?text=' + encodeURIComponent(text) +
      '&url=' + encodeURIComponent(shareUrl());
    el.btnShareX.title = text;
  }

  /* ---------- clipboard -------------------------------------- */
  function copyText(text, doneMessage) {
    function ok() { toast(doneMessage); }
    function fail() { toast('Clipboard blocked — select the receipt and copy by hand.'); }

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
    var p = STORAGE;
    var dec = p.cur === 'KRW' ? 0 : 2;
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

    var m2 = moneyFormatter(p.cur, dec);
    var m0 = moneyFormatter(p.cur, 0);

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

    /* punched filing holes */
    [left + 44, right - 44].forEach(function (hx) {
      ctx.beginPath();
      ctx.arc(hx, top + 30, 9, 0, Math.PI * 2);
      ctx.fillStyle = paper;
      ctx.fill();
      ctx.strokeStyle = 'rgba(22,20,13,.18)';
      ctx.lineWidth = 2;
      ctx.stroke();
    });

    function mono(size, weight, family) {
      ctx.font = (weight || 400) + ' ' + size + 'px ' + (family || '"IBM Plex Mono", ui-monospace, Menlo, monospace');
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
    /* money: the currency sign keeps its own advance plus air, so ₩ never
       runs into the first digit of the amount */
    function money(str, x0, y, size, color, align, weight) {
      var parts = splitMoney(str);
      var w = weight || 500;
      var symW = 0;
      var symSize = Math.round(size * 0.86);
      ctx.fillStyle = color;
      mono(size, w);
      if (parts.sym) {
        mono(symSize, 400);
        symW = ctx.measureText(parts.sym).width + Math.round(size * 0.14);
        mono(size, w);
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
    function row(y, label, value, opts) {
      opts = opts || {};
      mono(opts.size || 26, 400);
      ctx.fillStyle = ink2;
      ctx.textAlign = 'left';
      ctx.fillText(label, px, y);
      var labelW = ctx.measureText(label).width;
      ctx.fillStyle = ink3;
      for (var dx = px + labelW + 12; dx < pright - 8; dx += 11) {
        ctx.fillRect(dx, y - 3, 2, 2);
      }
      money(value, pright, y, opts.size || 26, opts.color || ink, 'right', 500);
      ctx.textAlign = 'left';
    }

    /* head */
    mono(19, 500);
    ctx.fillStyle = ink3;
    spaced('ANSWER PICK / STATEMENT 01', px, top + 82, 3.2);
    ctx.textAlign = 'right';
    mono(19, 400);
    ctx.fillText(el.rDate.textContent, pright, top + 82);
    ctx.textAlign = 'left';
    ruleLine(top + 104, false);

    /* title + ink stamp */
    var y = top + 172;
    serif(56);
    ctx.fillStyle = ink;
    ctx.fillText('Your hour, itemised.', px, y);

    if (p.cut > 0.02 && p.nominal > 0) {
      ctx.save();
      ctx.translate(pright - 95, top + 168);
      ctx.rotate(-0.1);
      ctx.strokeStyle = accent;
      ctx.lineWidth = 3;
      var sw = 186, sh = 74;
      ctx.globalAlpha = .85;
      ctx.strokeRect(-sw / 2, -sh / 2, sw, sh);
      ctx.fillStyle = accent;
      ctx.textAlign = 'center';
      mono(28, 500);
      ctx.fillText('\u2212' + Math.abs(p.cut * 100).toFixed(0) + '%', 0, 0);
      mono(11, 400);
      ctx.fillText('OFF THE QUOTE', 0, 23);
      ctx.restore();
      ctx.textAlign = 'left';
    }

    /* big number */
    y = top + 260;
    mono(18, 400);
    ctx.fillStyle = ink3;
    spaced('REAL HOURLY WAGE', px, y, 3);
    y += 90;
    var realStr = m2(p.real);
    var big = 96;
    mono(big, 500);
    while (big > 58 && ctx.measureText(realStr).width > (pright - px) * 0.62) {
      big -= 6;
      mono(big, 500);
    }
    var realW = money(realStr, px, y, big, ink, 'left', 500);
    mono(22, 400);
    ctx.fillStyle = ink3;
    ctx.fillText('/h', px + realW + 8, y);
    mono(22, 500);
    ctx.fillStyle = accent;
    y += 36;
    ctx.fillText((p.cut >= 0 ? '\u2212' : '+') + Math.abs(p.cut * 100).toFixed(1) + '% from the ' +
      m2(p.nominal) + ' you were quoted', px, y);

    /* rows */
    y += 34;
    ruleLine(y, true);
    y += 44;
    row(y, 'Paid hours, weekly', fmtHours(p.paidWeek));
    y += 40;
    row(y, 'Hours work takes', fmtHours(p.tiedWeek), { color: accent });
    y += 40;
    row(y, 'Screen time, daily', p.screen.toFixed(1) + ' h');

    /* burn block */
    y += 44;
    ruleLine(y, true);
    y += 50;
    mono(18, 400);
    ctx.fillStyle = ink3;
    spaced('AT THAT RATE, A YEAR OF IT', px, y, 3);
    y += 70;
    var burnStr = m0(p.burnYear);
    var burnSize = 74;
    mono(burnSize, 500);
    while (burnSize > 44 && ctx.measureText(burnStr).width > (pright - px) * 0.9) {
      burnSize -= 4;
      mono(burnSize, 500);
    }
    money(burnStr, px, y, burnSize, ink, 'left', 500);

    /* a month / ten years */
    y += 46;
    var cx = px;
    mono(23, 400);
    ctx.fillStyle = ink2;
    var seg = 'a month ';
    ctx.fillText(seg, cx, y);
    cx += ctx.measureText(seg).width;
    cx += money(m0(p.burnMonth), cx, y, 23, ink2, 'left', 400);
    mono(23, 400);
    seg = '   \u00b7   ten years ';
    ctx.fillText(seg, cx, y);
    cx += ctx.measureText(seg).width;
    money(m0(p.burnTen), cx, y, 23, ink2, 'left', 400);

    /* what it buys */
    y += 42;
    ruleLine(y, false);
    y += 44;
    mono(18, 400);
    ctx.fillStyle = ink3;
    spaced('A YEAR OF IT, PRICED IN THINGS', px, y, 3);
    y += 38;

    var shown = 0;
    ITEMS.forEach(function (item) {
      if (shown >= 3) return;
      var price = item.usd * RATES[p.cur];
      var count = price > 0 ? Math.floor(p.burnYear / price) : 0;
      if (count < 1) return;
      shown++;
      y += 38;
      mono(22, 400);
      ctx.fillStyle = ink2;
      ctx.fillText(item.name, px, y);
      mono(22, 500);
      ctx.fillStyle = pos;
      ctx.textAlign = 'right';
      ctx.fillText('\u00d7' + count.toLocaleString(LOCALE[p.cur] || 'en-US'), pright, y);
      ctx.textAlign = 'left';
    });
    if (shown === 0) {
      y += 38;
      mono(22, 400);
      ctx.fillStyle = ink3;
      ctx.fillText('not enough yet for any of them', px, y);
    }

    /* cap line */
    y += 34;
    ruleLine(y, true);
    y += 36;
    mono(15, 400);
    ctx.fillStyle = ink3;
    spaced('IF YOU CAP IT AT ' + p.cap.toFixed(1) + ' H A DAY, YOU KEEP', px, y, 2.6);
    y += 46;
    var capW = money(m0(p.capSave), px, y, 34, pos, 'left', 500);
    mono(19, 400);
    ctx.fillStyle = ink2;
    ctx.fillText('a year', px + capW + 10, y);

    /* paid / unpaid hours bar, anchored to the foot so it can never collide */
    var barY = bottom - 106;
    var barH = 12;
    ctx.fillStyle = rule;
    ctx.fillRect(px, barY, pright - px, barH);
    var paidW = (pright - px) * clamp(p.paidShare, 0, 1);
    ctx.fillStyle = ink;
    ctx.fillRect(px, barY, paidW, barH);
    ctx.fillStyle = accent;
    ctx.fillRect(px + paidW, barY, (pright - px) - paidW, barH);
    mono(16, 400);
    ctx.fillStyle = ink3;
    ctx.textAlign = 'left';
    ctx.fillText('PAID ' + fmtHours(p.paidWeek).toUpperCase() + '  \u00b7  UNPAID ' + fmtHours(p.hiddenWeek).toUpperCase(), px, barY + 38);

    /* foot */
    mono(18, 400);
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
      a.download = 'real-wage-receipt.png';
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      setTimeout(function () { URL.revokeObjectURL(url); }, 4000);
      flash(el.btnImage);
      toast('Saved as real-wage-receipt.png');
    }, 'image/png');
  }

  /* ---------- wire up ---------------------------------------- */
  function bindSliderPair(range, input) {
    range.addEventListener('input', function () {
      input.value = String(range.value);
      preset = null;
      render();
    });
    input.addEventListener('input', function () {
      preset = null;
      render();
    });
  }

  bindSliderPair(el.amountRange, el.amount);
  NUM_FIELDS = [el.amount, el.hours, el.days, el.tax, el.costs,
    el.commute, el.prep, el.brk, el.recover];
  bindSliderPair(el.commuteRange, el.commute);
  bindSliderPair(el.prepRange, el.prep);
  bindSliderPair(el.brkRange, el.brk);
  bindSliderPair(el.recoverRange, el.recover);
  bindSliderPair(el.screenRange, el.screen);

  [el.hours, el.days, el.tax, el.costs].forEach(function (node) {
    node.addEventListener('input', function () { preset = null; render(); });
  });

  el.cap.addEventListener('input', function () {
    var cap = clamp(num(el.cap, 0), 0, clamp(num(el.screen, 0), 0, 24));
    if (cap !== num(el.cap, 0)) el.cap.value = String(cap);
    render();
  });

  document.querySelectorAll('[data-basis]').forEach(function (button) {
    button.addEventListener('click', function () {
      setBasis(button.getAttribute('data-basis'), true);
    });
  });

  document.querySelectorAll('[data-cur]').forEach(function (button) {
    button.addEventListener('click', function () {
      setCurrency(button.getAttribute('data-cur'), true);
    });
  });

  document.querySelectorAll('.chip').forEach(function (chip) {
    chip.addEventListener('click', function () {
      applyPreset(chip.getAttribute('data-preset'));
    });
  });

  document.querySelectorAll('.th-btn').forEach(function (button) {
    button.addEventListener('click', function () {
      setTheme(button.getAttribute('data-theme'));
    });
  });

  document.querySelectorAll('.preset').forEach(function (button) {
    button.addEventListener('click', function () {
      var h = clamp(parseFloat(button.getAttribute('data-h')) || 0, 0, 24);
      el.screen.value = String(h);
      if (num(el.cap, 0) > h) el.cap.value = String(h);
      preset = null;
      render();
    });
  });

  el.btnImage.addEventListener('click', function () {
    if (document.fonts && document.fonts.ready) {
      document.fonts.ready.then(saveImage, saveImage);
    } else {
      saveImage();
    }
  });

  el.btnCopyPost.addEventListener('click', function () {
    copyText(postText(), 'Copied — paste it into Reddit or X.');
    flash(el.btnCopyPost);
  });

  el.btnShare.addEventListener('click', function () {
    var url = location.origin + location.pathname + '?' + currentParams().toString();
    copyText(url, 'Link copied — it carries only these numbers.');
    flash(el.btnShare);
  });

  if (el.btnShareX) {
    el.btnShareX.addEventListener('click', function () {
      if (typeof window.gtag === 'function') {
        try { window.gtag('event', 'share_x', { method: 'x_intent', item_id: 'en_wage_receipt' }); } catch (e) { /* no analytics */ }
      }
    });
  }

  /* number inputs: strip leading zeros and empty values on blur */
  var allNums = [el.amount, el.hours, el.days, el.tax, el.costs,
    el.commute, el.prep, el.brk, el.recover, el.screen];

  allNums.forEach(function (node) {
    node.addEventListener('blur', function () {
      if (node.value === '') node.value = '0';
      else if (isFinite(parseFloat(node.value))) node.value = String(parseFloat(node.value));
      render();
    });
  });

  /* ---------- boot ------------------------------------------- */
  applyParams();
  setTheme('system');
  setBasisUI();
  setCurrencyUI();
  render();
  bindLegend();

  if (window.matchMedia) {
    var mq = window.matchMedia('(prefers-color-scheme: dark)');
    var onChange = function () { syncThemeColor(); };
    if (mq.addEventListener) mq.addEventListener('change', onChange);
    else if (mq.addListener) mq.addListener(onChange);
  }
})();
