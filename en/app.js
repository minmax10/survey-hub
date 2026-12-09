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

  var REDUCE = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- element lookup --------------------------------- */
  function $(id) { return document.getElementById(id); }

  var el = {
    amount: $('fAmount'), amountLabel: $('amountLabel'),
    currency: $('fCurrency'), curSym: $('curSym'), costSym: $('costSym'),
    hours: $('fHours'), days: $('fDays'), tax: $('fTax'), costs: $('fCosts'),
    commute: $('fCommute'), prep: $('fPrep'), brk: $('fBreak'), recover: $('fRecover'),
    hiddenSum: $('hiddenSum'), hiddenSumWeek: $('hiddenSumWeek'),
    screen: $('fScreen'), cap: $('fCap'),
    screenOut: $('oScreenSlider'), capOut: $('oCap'), capSave2: $('oCapSave2'),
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
    btnCopy: $('btnCopy'), btnImage: $('btnImage'), btnShare: $('btnShare'),
    note: $('actionNote'), sr: $('srSummary')
  };

  var basis = 'hourly';
  var STORAGE = null;

  /* ---------- helpers ---------------------------------------- */
  function clamp(v, lo, hi) { return Math.min(hi, Math.max(lo, v)); }
  function num(node, fallback) {
    var v = parseFloat(node.value);
    return isFinite(v) ? v : fallback;
  }

  function moneyFormatter(cur, dec) {
    var f;
    try {
      f = new Intl.NumberFormat(LOCALE[cur] || 'en-US', {
        style: 'currency', currency: cur,
        minimumFractionDigits: dec, maximumFractionDigits: dec
      });
    } catch (e) {
      f = null;
    }
    return function (v) {
      if (f) return f.format(v);
      return (SYMBOL[cur] || '$') + v.toFixed(dec);
    };
  }

  function plainFormatter(cur, dec) {
    var f;
    try {
      f = new Intl.NumberFormat(LOCALE[cur] || 'en-US', {
        minimumFractionDigits: dec, maximumFractionDigits: dec
      });
    } catch (e) {
      f = null;
    }
    return function (v) { return f ? f.format(v) : v.toFixed(dec); };
  }

  /* The won sign is drawn wider than its cell in most monospace faces, so for
     KRW the symbol sits in its own small span and the number is formatted bare. */
  function setMoney(node, mark, value, cur, dec) {
    if (cur === 'KRW') {
      mark.textContent = (value < 0 ? '\u2212' : '') + '\u20a9';
      tween(node, Math.abs(value), plainFormatter(cur, dec));
    } else {
      mark.textContent = '';
      tween(node, value, moneyFormatter(cur, dec));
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
    var dur = 260;
    function frame(now) {
      var k = Math.min(1, (now - start) / dur);
      var e = 1 - Math.pow(1 - k, 3);
      node.textContent = format(prev + (target - prev) * e);
      if (k < 1) {
        node.__raf = requestAnimationFrame(frame);
      } else {
        node.__raf = 0;
        node.textContent = format(target);
      }
    }
    node.__raf = requestAnimationFrame(frame);
  }

  /* ---------- read + compute --------------------------------- */
  function readState() {
    var cur = el.currency.value;
    var days = clamp(num(el.days, 5), 1, 7);
    var paid = clamp(num(el.hours, 40), 1, 168);
    var hiddenMin = clamp(num(el.commute, 0), 0, 600) +
      clamp(num(el.prep, 0), 0, 600) +
      clamp(num(el.brk, 0), 0, 600) +
      clamp(num(el.recover, 0), 0, 600);

    return {
      cur: cur,
      basis: basis,
      amount: clamp(num(el.amount, 0), 0, 10000000),
      paid: paid,
      days: days,
      tax: clamp(num(el.tax, 0), 0, 80) / 100,
      costs: clamp(num(el.costs, 0), 0, 1000000),
      hiddenMin: hiddenMin,
      screen: clamp(num(el.screen, 0), 0, 24),
      cap: clamp(num(el.cap, 0), 0, 24)
    };
  }

  function compute(s) {
    var grossAnnual = s.basis === 'hourly'
      ? s.amount * s.paid * WEEKS
      : s.amount * 12;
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

    var m2 = moneyFormatter(p.cur, p.cur === 'KRW' ? 0 : 2);
    var m0 = moneyFormatter(p.cur, 0);
    var sym = SYMBOL[p.cur];

    el.curSym.textContent = sym;
    el.costSym.textContent = sym;

    el.amountLabel.textContent = p.basis === 'hourly' ? 'Gross hourly rate' : 'Gross monthly salary';

    /* hidden time summary */
    var hm = s.hiddenMin;
    el.hiddenSum.textContent = (hm % 60 === 0 ? (hm / 60) : (hm / 60).toFixed(1)).toString()
      .replace(/\.0$/, '') + ' h a workday';
    el.hiddenSumWeek.textContent = (p.hiddenWeek % 1 === 0 ? p.hiddenWeek : p.hiddenWeek.toFixed(1))
      .toString().replace(/\.0$/, '') + ' h a week';

    /* step 1 lines */
    setMoney(el.oNominal, el.oNominalMark, p.nominal, p.cur, p.cur === 'KRW' ? 0 : 2);
    setMoney(el.oNet, el.oNetMark, p.net, p.cur, p.cur === 'KRW' ? 0 : 2);
    setMoney(el.oCostYear, el.oCostMark, Math.abs(p.costAnnual), p.cur, 0);
    el.oTied.textContent = fmtHours(p.tiedWeek);

    setMoney(el.oReal, el.oRealMark, p.real, p.cur, p.cur === 'KRW' ? 0 : 2);
    el.oDrop.textContent = (p.cut >= 0 ? '−' : '+') + Math.abs(p.cut * 100).toFixed(1) + '%';

    var paidPct = clamp(p.paidShare * 100, 0, 100);
    el.barPaid.style.width = paidPct.toFixed(2) + '%';
    el.barHidden.style.width = (100 - paidPct).toFixed(2) + '%';
    el.barPaidTxt.textContent = fmtHours(p.paidWeek) + ' paid';
    el.barHiddenTxt.textContent = fmtHours(p.hiddenWeek) + ' unpaid';

    /* step 2 lines */
    el.oScreen.textContent = p.screen.toFixed(1) + ' h';
    el.oScreenYear.textContent = Math.round(p.screenHoursYear).toLocaleString(LOCALE[p.cur] || 'en-US') +
      ' h · ' + Math.round(p.screenDaysYear) + ' workdays';

    setMoney(el.oDay, el.oDayMark, p.burnDay, p.cur, p.cur === 'KRW' ? 0 : 2);
    setMoney(el.oMonth, el.oMonthMark, p.burnMonth, p.cur, 0);
    setMoney(el.oYear, el.oYearMark, p.burnYear, p.cur, 0);
    setMoney(el.oTen, el.oTenMark, p.burnTen, p.cur, 0);

    tween(el.oCapSave, p.capSave, m0);
    el.screenOut.textContent = p.screen.toFixed(1);
    el.capOut.textContent = p.cap.toFixed(1);
    tween(el.capSave2, p.capSave, m0);

    el.oBuys.innerHTML = '';
    ITEMS.forEach(function (item) {
      var price = item.usd * RATES[p.cur];
      var count = price > 0 ? Math.floor(p.burnYear / price) : 0;
      var li = document.createElement('li');
      if (count >= 1) li.className = 'is-on';
      var label = document.createElement('span');
      label.textContent = item.name + ' · ' + m0(price);
      var q = document.createElement('span');
      q.className = 'q';
      q.textContent = count >= 1 ? '×' + count.toLocaleString(LOCALE[p.cur] || 'en-US') : '—';
      li.appendChild(label);
      li.appendChild(q);
      el.oBuys.appendChild(li);
    });

    /* range fills */
    setRangeFill(el.screen, s.screen / 12);
    el.cap.max = String(s.screen);
    setRangeFill(el.cap, s.screen > 0 ? Math.min(s.cap, s.screen) / s.screen : 0);

    markPresets(s.screen);

    /* date */
    var d = new Date();
    el.rDate.textContent = d.toLocaleDateString('en-US', { month: 'short', day: '2-digit', year: 'numeric' })
      .toUpperCase();

    queueSummary(p, m2, m0);
    queueUrl();
  }

  function fmtHours(v) {
    var r = Math.round(v * 10) / 10;
    return (r % 1 === 0 ? r.toFixed(0) : r.toFixed(1)) + ' h';
  }

  function setRangeFill(node, ratio) {
    node.style.setProperty('--p', (clamp(ratio, 0, 1) * 100).toFixed(2) + '%');
  }

  function markPresets(hours) {
    var buttons = document.querySelectorAll('.preset');
    for (var i = 0; i < buttons.length; i++) {
      var on = Math.abs(parseFloat(buttons[i].getAttribute('data-h')) - hours) < 0.05;
      buttons[i].classList.toggle('is-on', on);
    }
  }

  /* ---------- screen-reader summary (debounced) -------------- */
  var srTimer = 0;
  function queueSummary(p, m2, m0) {
    clearTimeout(srTimer);
    srTimer = setTimeout(function () {
      var phrase = 'Your real hourly wage is ' + m2(p.real) +
        ', about ' + Math.abs(p.cut * 100).toFixed(0) + ' per cent below your quoted rate. ' +
        p.screen.toFixed(1) + ' hours of screen time a day costs ' + m0(p.burnYear) + ' a year at that rate.';
      el.sr.textContent = phrase;
    }, 900);
  }

  /* ---------- URL state -------------------------------------- */
  var urlTimer = 0;
  function currentParams() {
    var pr = new URLSearchParams();
    pr.set('b', basis);
    pr.set('cu', el.currency.value);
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
  function round2(v) { return Math.round(v * 100) / 100; }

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

    if (q.get('b') === 'salary' || q.get('b') === 'hourly') setBasis(q.get('b'), false);
    var cu = q.get('cu');
    if (cu && RATES[cu]) el.currency.value = cu;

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

  /* ---------- basis toggle ----------------------------------- */
  function setBasis(next, convert) {
    if (next === basis) return;
    var was = basis;
    basis = next;
    var buttons = document.querySelectorAll('.seg');
    for (var i = 0; i < buttons.length; i++) {
      var on = buttons[i].getAttribute('data-basis') === next;
      buttons[i].classList.toggle('is-on', on);
      buttons[i].setAttribute('aria-pressed', on ? 'true' : 'false');
    }
    if (convert) {
      var cur = el.currency.value;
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
    render();
  }

  function roundNice(v, cur, kind) {
    if (!isFinite(v) || v <= 0) return 0;
    var step;
    if (cur === 'KRW') step = kind === 'hour' ? 100 : 10000;
    else step = kind === 'hour' ? 0.5 : 10;
    return Math.round(v / step) * step;
  }

  /* ---------- currency switch -------------------------------- */
  function changeCurrency(next) {
    // the select already holds the new value when change fires; data-prev holds the old one
    var from = el.currency.getAttribute('data-prev') || next;
    el.currency.setAttribute('data-prev', next);
    if (from === next) { render(); return; }

    var ratio = RATES[next] / RATES[from];
    var kind = basis === 'hourly' ? 'hour' : 'salary';
    var amount = num(el.amount, 0) * ratio;
    var costs = num(el.costs, 0) * ratio;
    el.amount.value = String(roundNice(amount, next, kind));
    var costStep = next === 'KRW' ? 1000 : 1;
    el.costs.value = String(Math.round(costs / costStep) * costStep);
    render();
  }

  /* ---------- receipt text ----------------------------------- */
  function receiptText() {
    var p = STORAGE;
    var m2 = moneyFormatter(p.cur, p.cur === 'KRW' ? 0 : 2);
    var m0 = moneyFormatter(p.cur, 0);
    var line = function (k, v) {
      var key = k.length > 29 ? k.slice(0, 28) + '…' : k;
      var padLen = 32 - key.length;
      return key + new Array(Math.max(1, padLen)).join(' ') + v;
    };
    var dash = '-----------------------------------';
    var d = el.rDate.textContent;
    var out = [
      'THE REAL WAGE RECEIPT',
      d.toLowerCase(),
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
    ];
    return out.join('\n');
  }

  function flash(button, text) {
    var original = button.getAttribute('data-label') || button.textContent;
    button.setAttribute('data-label', original);
    button.textContent = text;
    button.classList.add('is-done');
    clearTimeout(button.__t);
    button.__t = setTimeout(function () {
      button.textContent = original;
      button.classList.remove('is-done');
    }, 1800);
  }

  function copy(text, button, doneText) {
    function ok() { flash(button, doneText); el.note.textContent = 'Copied. Paste it anywhere.'; }
    function fail() { el.note.textContent = 'Your browser blocked the clipboard — select the receipt and copy it by hand.'; }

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
    var W = 1080, H = 1350;
    var canvas = document.createElement('canvas');
    canvas.width = W; canvas.height = H;
    var ctx = canvas.getContext('2d');

    var paper = '#f4efe3';
    var card = '#fffdf7';
    var ink = '#16140d';
    var ink2 = '#5b5442';
    var ink3 = '#8a8270';
    var rule = '#d8cfba';
    var accent = '#a2311c';
    var pos = '#1f4a37';

    var m2 = moneyFormatter(p.cur, p.cur === 'KRW' ? 0 : 2);
    var m0 = moneyFormatter(p.cur, 0);

    ctx.fillStyle = paper;
    ctx.fillRect(0, 0, W, H);

    /* card with a torn bottom edge */
    var left = 64, right = W - 64, top = 56, bottom = H - 64, tooth = 14;
    ctx.fillStyle = card;
    ctx.beginPath();
    ctx.moveTo(left, top);
    ctx.lineTo(right, top);
    ctx.lineTo(right, bottom - tooth);
    var x = right;
    var dir = 1;
    while (x > left) {
      x -= tooth * 2;
      ctx.lineTo(Math.max(left, x + tooth), dir ? bottom : bottom - tooth * 1.6);
      dir = dir ? 0 : 1;
    }
    ctx.lineTo(left, bottom - tooth);
    ctx.closePath();
    ctx.fill();

    var px = left + 58;
    var pright = right - 58;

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
    function ruleLine(y, dashed) {
      ctx.save();
      ctx.strokeStyle = rule;
      ctx.lineWidth = 2;
      if (dashed) ctx.setLineDash([4, 7]);
      ctx.beginPath();
      ctx.moveTo(px, y);
      ctx.lineTo(pright, y);
      ctx.stroke();
      ctx.restore();
    }
    /* money with the currency sign set small, so ₩ never runs into its digits */
    function money(str, x0, y, size, color, align, weight) {
      var parts = splitMoney(str);
      var w = weight || 500;
      var symSize = Math.max(11, Math.round(size * 0.56));
      var symW = 0;
      ctx.fillStyle = color;
      if (parts.sym) {
        mono(symSize, w);
        symW = ctx.measureText(parts.sym).width + Math.round(size * 0.06);
      }
      mono(size, w);
      var bodyW = ctx.measureText(parts.sign + parts.body).width;
      var total = symW + bodyW;
      var startX = align === 'right' ? x0 - total : x0;
      if (parts.sym) {
        mono(symSize, w);
        ctx.fillText(parts.sym, startX, y);
        mono(size, w);
        ctx.fillText(parts.sign + parts.body, startX + symW, y);
      } else {
        ctx.fillText(parts.sign + parts.body, startX, y);
      }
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
    spaced('ANSWER PICK / STATEMENT 01', px, top + 64, 3.2);
    ctx.textAlign = 'right';
    mono(19, 400);
    ctx.fillText(el.rDate.textContent, pright, top + 64);
    ctx.textAlign = 'left';
    ruleLine(top + 88, false);

    serif(58);
    ctx.fillStyle = ink;
    ctx.fillText('Your hour, itemised.', px, top + 158);

    /* big number, shrunk if the amount is long */
    var y = top + 236;
    mono(18, 400);
    ctx.fillStyle = ink3;
    spaced('REAL HOURLY WAGE', px, y, 3);
    y += 92;
    var realStr = m2(p.real);
    var big = 96;
    mono(big, 500);
    while (big > 58 && ctx.measureText(realStr).width > (pright - px) * 0.72) {
      big -= 6;
      mono(big, 500);
    }
    var realW = money(realStr, px, y, big, ink, 'left', 500);
    mono(22, 400);
    ctx.fillStyle = ink3;
    ctx.fillText('/h', px + realW + 8, y);
    mono(22, 500);
    ctx.fillStyle = accent;
    y += 34;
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
    y += 52;
    ruleLine(y, true);
    y += 50;
    mono(18, 400);
    ctx.fillStyle = ink3;
    spaced('AT THAT RATE, A YEAR OF IT', px, y, 3);
    y += 72;
    var burnStr = m0(p.burnYear);
    var burnSize = 76;
    mono(burnSize, 500);
    while (burnSize > 48 && ctx.measureText(burnStr).width > (pright - px) * 0.92) {
      burnSize -= 4;
      mono(burnSize, 500);
    }
    money(burnStr, px, y, burnSize, ink, 'left', 500);

    /* a month / ten years, each with its own sign */
    y += 44;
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
    y += 56;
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
      y += 37;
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
      y += 37;
      mono(22, 400);
      ctx.fillStyle = ink3;
      ctx.fillText('not enough yet for any of them', px, y);
    }

    /* cap line */
    y += 50;
    ruleLine(y, true);
    y += 34;
    mono(15, 400);
    ctx.fillStyle = ink3;
    spaced('IF YOU CAP IT AT ' + p.cap.toFixed(1) + ' H A DAY, YOU KEEP', px, y, 2.6);
    y += 44;
    var capW = money(m0(p.capSave), px, y, 34, pos, 'left', 500);
    mono(19, 400);
    ctx.fillStyle = ink2;
    ctx.fillText('a year', px + capW + 10, y);

    /* stamp */
    if (p.cut > 0.02) {
      ctx.save();
      ctx.translate(pright - 104, 700);
      ctx.rotate(-0.085);
      ctx.strokeStyle = accent;
      ctx.lineWidth = 3;
      var sw = 196, sh = 78;
      ctx.strokeRect(-sw / 2, -sh / 2, sw, sh);
      ctx.fillStyle = accent;
      ctx.textAlign = 'center';
      mono(29, 500);
      ctx.fillText('\u2212' + Math.abs(p.cut * 100).toFixed(0) + '%', 0, 2);
      mono(12, 400);
      ctx.fillText('OFF THE QUOTE', 0, 26);
      ctx.restore();
      ctx.textAlign = 'left';
    }

    /* foot */
    mono(18, 400);
    ctx.fillStyle = ink3;
    ctx.fillText('minmax10.com/en', px, bottom - 32);
    ctx.textAlign = 'right';
    ctx.fillText('estimates, not advice', pright, bottom - 32);
    ctx.textAlign = 'left';

    return canvas;
  }

  function saveImage() {
    var canvas;
    try { canvas = drawReceipt(); } catch (e) { el.note.textContent = 'Could not draw the image in this browser.'; return; }
    canvas.toBlob(function (blob) {
      if (!blob) { el.note.textContent = 'Could not save the image here.'; return; }
      var url = URL.createObjectURL(blob);
      var a = document.createElement('a');
      a.href = url;
      a.download = 'real-wage-receipt.png';
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      setTimeout(function () { URL.revokeObjectURL(url); }, 4000);
      flash(el.btnImage, 'Saved');
      el.note.textContent = 'Saved as real-wage-receipt.png';
    }, 'image/png');
  }

  /* ---------- wire up ---------------------------------------- */
  function onInput(event) {
    var node = event.target;

    if (node === el.screen) {
      var s = clamp(num(el.screen, 0), 0, 24);
      el.cap.max = String(s);
      if (num(el.cap, 0) > s) el.cap.value = String(s);
    }

    if (node === el.cap) {
      var cap = clamp(num(el.cap, 0), 0, clamp(num(el.screen, 0), 0, 24));
      if (cap !== num(el.cap, 0)) el.cap.value = String(cap);
    }

    render();
  }

  var inputs = [el.amount, el.hours, el.days, el.tax, el.costs,
    el.commute, el.prep, el.brk, el.recover, el.screen, el.cap];

  inputs.forEach(function (node) {
    node.addEventListener('input', onInput);
    node.addEventListener('change', onInput);
  });

  el.currency.addEventListener('change', function () {
    changeCurrency(el.currency.value);
  });
  el.currency.setAttribute('data-prev', el.currency.value);

  document.querySelectorAll('.seg').forEach(function (button) {
    button.addEventListener('click', function () {
      setBasis(button.getAttribute('data-basis'), true);
    });
  });

  document.querySelectorAll('.preset').forEach(function (button) {
    button.addEventListener('click', function () {
      var h = clamp(parseFloat(button.getAttribute('data-h')) || 0, 0, 24);
      el.screen.value = String(h);
      el.cap.max = String(h);
      if (num(el.cap, 0) > h) el.cap.value = String(h);
      render();
    });
  });

  el.btnCopy.addEventListener('click', function () {
    copy(receiptText(), el.btnCopy, 'Copied');
  });

  el.btnShare.addEventListener('click', function () {
    var url = location.origin + location.pathname + '?' + currentParams().toString();
    copy(url, el.btnShare, 'Link copied');
  });

  el.btnImage.addEventListener('click', function () {
    if (document.fonts && document.fonts.ready) {
      document.fonts.ready.then(saveImage, saveImage);
    } else {
      saveImage();
    }
  });

  /* ---------- boot ------------------------------------------- */
  applyParams();
  render();
  if (el.currency.value) el.currency.setAttribute('data-prev', el.currency.value);

  /* number inputs: strip leading zeros on blur */
  inputs.forEach(function (node) {
    node.addEventListener('blur', function () {
      if (node.value === '') node.value = '0';
      else if (isFinite(parseFloat(node.value))) node.value = String(parseFloat(node.value));
      render();
    });
  });
})();
