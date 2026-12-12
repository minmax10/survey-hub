/* =============================================================================
   /en/subscription-bleed.html — BLEED.EXE
   Vanilla JS. No network, no storage. State rides in the URL.
   Contents
   1) constants & sprites   2) helpers   3) model   4) inventory list
   5) render                6) HP / SFX  7) currency, basis, presets
   8) URL & summary         9) share text 10) pixel receipt PNG  11) wire-up
   ========================================================================== */
(function () {
  'use strict';

  /* ------------------------------------------------ 1) constants & sprites */
  var RATES = { USD: 1, EUR: 0.92, GBP: 0.79, KRW: 1380 };
  var LOCALE = { USD: 'en-US', EUR: 'en-IE', GBP: 'en-GB', KRW: 'ko-KR' };
  var SYMBOL = { USD: '$', EUR: '\u20ac', GBP: '\u00a3', KRW: '\u20a9' };
  var WEEKS = 52;
  var DAYS_YEAR = 365;
  var MONTHS_5Y = 60;
  var HP_DAYS_SCALE = 10;   /* a flatline is ten working days a year */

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
    tv: { name: 'Streaming TV', usd: 15.49, cat: 'stream', ico: 'tv' },
    music: { name: 'Music streaming', usd: 11.99, cat: 'stream', ico: 'music' },
    ai: { name: 'AI assistant', usd: 20.00, cat: 'ai', ico: 'ai' },
    cloud: { name: 'Cloud storage', usd: 2.99, cat: 'cloud', ico: 'cloud' },
    fitness: { name: 'Gym / fitness', usd: 45.00, cat: 'fit', ico: 'gym' },
    delivery: { name: 'Delivery pass', usd: 9.99, cat: 'deliv', ico: 'delivery' },
    saas: { name: 'Work software', usd: 12.00, cat: 'other', ico: 'saas' },
    news: { name: 'News subscription', usd: 8.00, cat: 'other', ico: 'news' }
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

  /* Whole stacks, priced at typical plan rates in US dollars. Not a claim about
     anyone: a loadout is a starting list that makes a real receipt appear in one
     press, and every row it loads stays editable. */
  var LOADOUTS = {
    'stream-ai': {
      label: 'Streaming + AI stack',
      subs: [
        { id: 'tv', name: 'Streaming TV', usd: 15.49, cat: 'stream' },
        { id: 'music', name: 'Music streaming', usd: 11.99, cat: 'stream' },
        { id: 'ai', name: 'AI assistant', usd: 20.00, cat: 'ai' },
        { id: 'cloud', name: 'Cloud storage', usd: 2.99, cat: 'cloud' }
      ]
    },
    work: {
      label: 'Productivity bro',
      subs: [
        { id: 'ai', name: 'AI assistant', usd: 20.00, cat: 'ai' },
        { id: 'saas', name: 'Work software', usd: 12.00, cat: 'other' },
        { id: 'cloud', name: 'Cloud storage', usd: 2.99, cat: 'cloud' },
        { id: 'news', name: 'News subscription', usd: 8.00, cat: 'other' }
      ]
    },
    wellness: {
      label: 'Fitness & wellness',
      subs: [
        { id: 'fitness', name: 'Gym / fitness', usd: 45.00, cat: 'fit' },
        { id: 'mind', name: 'Meditation app', usd: 12.99, cat: 'fit' },
        { id: 'music', name: 'Music streaming', usd: 11.99, cat: 'stream' }
      ]
    },
    minimal: {
      label: 'Minimalist',
      subs: [
        { id: 'music', name: 'Music streaming', usd: 11.99, cat: 'stream' },
        { id: 'cloud', name: 'Cloud storage', usd: 2.99, cat: 'cloud' }
      ]
    }
  };

  var ITEMS = [
    { name: 'A laptop', usd: 999, ico: 'laptop' },
    { name: 'A games console', usd: 499, ico: 'console' },
    { name: 'A short-haul flight', usd: 420, ico: 'plane' },
    { name: 'A month of rent', usd: 1450, ico: 'house' },
    { name: 'A week away', usd: 2100, ico: 'suitcase' },
    { name: 'A used car', usd: 8500, ico: 'car' }
  ].sort(function (a, b) { return a.usd - b.usd; });

  var REDUCE = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* 16 x 16 sprites. 'a' = ink (currentColor), 'b' = accent, '.' = empty. */
  var SPR = {
    tv: [
      '................',
      '..aaaaaaaaaaaa..',
      '..abbbbbbbbbba..',
      '..ab........ba..',
      '..ab...aa...ba..',
      '..ab..aaaa..ba..',
      '..ab..aaaa..ba..',
      '..ab..aaaa..ba..',
      '..ab...aa...ba..',
      '..ab........ba..',
      '..abbbbbbbbbba..',
      '..aaaaaaaaaaaa..',
      '.....a....a.....',
      '.....a....a.....',
      '................',
      '................'
    ],
    music: [
      '................',
      '................',
      '................',
      '................',
      '.........aaaa...',
      '.........abba...',
      '.........abba...',
      '.........ab.....',
      '.........ab.....',
      '.........ab.....',
      '.........ab.....',
      '......aaaab.....',
      '.....aaaaa......',
      '.....aaaa.......',
      '......aa........',
      '................'
    ],
    ai: [
      '................',
      '...a..a..a..a...',
      '...a..a..a..a...',
      '.aaaaaaaaaaaaaa.',
      '.abbbbbbbbbbbba.',
      '.ab..........ba.',
      '.ab..aaaaaa..ba.',
      '.ab..abbbba..ba.',
      '.ab..abbbba..ba.',
      '.ab..aaaaaa..ba.',
      '.ab..........ba.',
      '.abbbbbbbbbbbba.',
      '.aaaaaaaaaaaaaa.',
      '...a..a..a..a...',
      '...a..a..a..a...',
      '................'
    ],
    cloud: [
      '................',
      '................',
      '................',
      '................',
      '......aaaa......',
      '....aabbbbaa....',
      '...abbbbbbbba...',
      '..abbbbbbbbbba..',
      '.abbbbbbbbbbbba.',
      '.abbbbbbbbbbbba.',
      '.aaaaaaaaaaaaaa.',
      '................',
      '................',
      '................',
      '................',
      '................'
    ],
    gym: [
      '................',
      '................',
      '................',
      '................',
      '................',
      '...aa......aa...',
      '..aaaa....aaaa..',
      '..abaa....aaba..',
      'aaaaaaa..aaaaaaa',
      'aaaaaaaaaaaaaaaa',
      '..abaa....aaba..',
      '..aaaa....aaaa..',
      '...aa......aa...',
      '................',
      '................',
      '................'
    ],
    delivery: [
      '................',
      '................',
      '................',
      '.aaaaaaaaaaaa...',
      '.abbbbbbbbbba...',
      '.abbbbbbbbbba...',
      '.abbbbbbbbbba...',
      '.aaaaaaaaaaaa...',
      '.aa.......aaaa..',
      '.aa.......abba..',
      '.aa.......aaaa..',
      '.aaaaaaaaaaaaaa.',
      '...aa....aa.....',
      '...aa....aa.....',
      '................',
      '................'
    ],
    saas: [
      '................',
      '................',
      '.aaaaaaaaaaaaaa.',
      '.abbbbbbbbbbbba.',
      '.abbbbbbbbbbbba.',
      '.aaaaaaaaaaaaaa.',
      '.ab..........ba.',
      '.ab.aa.aa.aa.ba.',
      '.ab..........ba.',
      '.ab.aa.aa....ba.',
      '.ab..........ba.',
      '.ab.b........ba.',
      '.aaaaaaaaaaaaaa.',
      '................',
      '................',
      '................'
    ],
    news: [
      '................',
      '................',
      '.aaaaaaaaaaaaaa.',
      '.ab..........ba.',
      '.ab.aaa.aaaa.ba.',
      '.ab..........ba.',
      '.ab.aaaaaaaa.ba.',
      '.ab..........ba.',
      '.ab.aaa.aaaa.ba.',
      '.ab..........ba.',
      '.ab.aaaaaaaa.ba.',
      '.ab..........ba.',
      '.aaaaaaaaaaaaaa.',
      '................',
      '................',
      '................'
    ],
    laptop: [
      '................',
      '................',
      '................',
      '................',
      '..aaaaaaaaaaaa..',
      '..abbbbbbbbbba..',
      '..abbbbbbbbbba..',
      '..aaaaaaaaaaaa..',
      '.aaaaaaaaaaaaaa.',
      '.abbbbbbbbbbbba.',
      '.aaaaaaaaaaaaaa.',
      '................',
      '................',
      '................',
      '................',
      '................'
    ],
    console: [
      '................',
      '................',
      '..aaaaaaaaaaaa..',
      '..abbbbbbbbbba..',
      '..ab.aaaaaa.ba..',
      '..ab.a....a.ba..',
      '..ab.a.aa.a.ba..',
      '..ab.a....a.ba..',
      '..ab.aaaaaa.ba..',
      '..ab.b.b.b.b.ba.',
      '..abbbbbbbbbba..',
      '..aaaaaaaaaaaa..',
      '................',
      '................',
      '................',
      '................'
    ],
    plane: [
      '................',
      '................',
      '.......aa.......',
      '......aaaa......',
      '......aaba......',
      '.aaaaaaabaaaaaa.',
      '.aaaaaaaaaaaaaa.',
      '......aaba......',
      '......aaba......',
      '.....aabbaa.....',
      '......aaaa......',
      '.......aa.......',
      '................',
      '................',
      '................',
      '................'
    ],
    house: [
      '................',
      '................',
      '................',
      '.......aa.......',
      '......aaaa......',
      '.....aaaaaa.....',
      '....aaaaaaaa....',
      '...aaaaaaaaaa...',
      '..aaaaaaaaaaaa..',
      '..abbbbbbbbbba..',
      '..ab..aaaa..ba..',
      '..ab..a..a..ba..',
      '..ab..a..a..ba..',
      '..ab..aaaa..ba..',
      '..aaaaaaaaaaaa..',
      '................'
    ],
    suitcase: [
      '................',
      '................',
      '................',
      '.....aaaaaa.....',
      '.....a....a.....',
      '..aaaaaaaaaaaa..',
      '..abbbbbbbbbba..',
      '..abbbbbbbbbba..',
      '..abbaaaaaabba..',
      '..abbbbbbbbbba..',
      '..abbbbbbbbbba..',
      '..aaaaaaaaaaaa..',
      '..a..........a..',
      '................',
      '................',
      '................'
    ],
    car: [
      '................',
      '................',
      '................',
      '................',
      '................',
      '................',
      '....aaaaaaaa....',
      '..aaaaaaaaaaaa..',
      '..abbbbbbbbbba..',
      '.abbbbbbbbbbbba.',
      '.abbbbbbbbbbbba.',
      '.aaaaaaaaaaaaaa.',
      '..aa........aa..',
      '..aa........aa..',
      '................',
      '................'
    ],
    receipt: [
      '................',
      '................',
      '..aaaaaaaaaaaa..',
      '..abbbbbbbbbba..',
      '..abbaaaaaabba..',
      '..abbbbbbbbbba..',
      '..abbaaaaaabba..',
      '..abbbbbbbbbba..',
      '..abbaaaaabbba..',
      '..abbbbbbbbbba..',
      '..abbaaaaaabba..',
      '..abbbbbbbbbba..',
      '..aaaaaaaaaaaa..',
      '..a.a.a.a.a.a.a.',
      '................',
      '................'
    ],
    post: [
      '................',
      '................',
      '..aaaaaaaaaaaa..',
      '..abbbbbbbbbba..',
      '..ab........ba..',
      '..ab.aa..aa.ba..',
      '..ab.aa..aa.ba..',
      '..ab........ba..',
      '..abbbbbbbbbba..',
      '..aaaaaaaaaaaa..',
      '....a...........',
      '...a............',
      '................',
      '................',
      '................',
      '................'
    ],
    link: [
      '................',
      '................',
      '.....aaaaaa.....',
      '.....abbbba.....',
      '..aaaaabbbba....',
      '..abbbbbbbba....',
      '..abbbbaaaaa....',
      '..abbbba........',
      '..abbbba........',
      '..aaaaaa........',
      '................',
      '................',
      '................',
      '................',
      '................',
      '................'
    ],
    x: [
      '................',
      '................',
      '..aa........aa..',
      '..aaa......aaa..',
      '..aaaa....aaaa..',
      '...aaaa..aaaa...',
      '....aaaaaaaa....',
      '.....aaaaaa.....',
      '......aaaa......',
      '.....aaaaaa.....',
      '....aaaaaaaa....',
      '...aaaa..aaaa...',
      '..aaaa....aaaa..',
      '..aaa......aaa..',
      '..aa........aa..',
      '................'
    ]
  };
  SPR.chip = SPR.ai;

  function spriteSvg(name, cls) {
    var rows = SPR[name];
    if (!rows) return '';
    var out = '<svg class="spr ' + (cls || '') + '" viewBox="0 0 16 16" width="32" height="32" shape-rendering="crispEdges" aria-hidden="true" focusable="false">';
    for (var y = 0; y < 16; y++) {
      var row = rows[y] || '';
      var x = 0;
      while (x < 16) {
        var ch = row.charAt(x);
        if (!ch || ch === '.') { x++; continue; }
        var s = x;
        while (x < 16 && row.charAt(x) === ch) x++;
        out += '<rect class="p' + ch + '" x="' + s + '" y="' + y + '" width="' + (x - s) + '" height="1"/>';
      }
    }
    return out + '</svg>';
  }

  /* ------------------------------------------------ 2) helpers */
  function $(id) { return document.getElementById(id); }
  function clamp(v, lo, hi) { return Math.min(hi, Math.max(lo, v)); }
  function safeDecode(v) { try { return decodeURIComponent(v); } catch (e) { return v; } }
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
  /* The won sign overhangs its cell in the pixel font, so for KRW the symbol
     gets its own span and the number is formatted bare. */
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
    if (!node) return;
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
      if (k < 1) node.__raf = requestAnimationFrame(frame);
      else { node.__raf = 0; node.textContent = format(target); }
    }
    node.__raf = requestAnimationFrame(frame);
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

  /* ------------------------------------------------ 3) model */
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

    var hp = clamp(100 - (daysToPay / HP_DAYS_SCALE) * 100, 0, 100);

    return {
      cur: state.cur,
      kept: kept.length, cut: cut.length,
      month: month, year: year,
      cutMonth: cutMonth, cutYear: cutYear, cutWorth5: cutWorth5,
      hourly: hourly, hours: hoursToPay, days: daysToPay, share: share,
      workYear: workYear, hoursDay: hoursDay,
      paid5: paid5, worth5: worth5, growth5: growth5,
      day: year / DAYS_YEAR, week: year / 52,
      byCat: byCat, hp: hp,
      rate: state.rate
    };
  }

  /* ------------------------------------------------ 4) inventory */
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
    keepWrap.appendChild(cb);
    keepWrap.appendChild(box);
    cb.addEventListener('change', function () {
      sub.keep = cb.checked;
      li.classList.toggle('is-cut', !sub.keep);
      var before = LAST ? LAST.p.hp : null;
      refresh();
      if (sub.keep) {
        sfx('mount');
        pop('+' + fmtHours(LAST.p.days > 0 ? subYearHours(sub) : 0) + ' BLEED', 'is-bleed');
      } else {
        sfx('heal');
        healAnim(before === null ? LAST.p.hp : before, LAST.p.hp);
        pop('\u2212' + savedLabel(sub) + ' SAVED!', '');
      }
      hitBar();
      queueUrl();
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
    amtWrap.className = 'sub-amt';
    var mark = document.createElement('span');
    mark.className = 'cur';
    mark.setAttribute('aria-hidden', 'true');
    mark.textContent = SYMBOL[state.cur] || '$';
    var amt = document.createElement('input');
    amt.type = 'number';
    amt.className = 'numin';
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

    var per = document.createElement('button');
    per.type = 'button';
    per.className = 'sub-per' + (sub.period === 'yr' ? ' is-yr' : '');
    per.textContent = sub.period === 'yr' ? 'YR' : 'MO';
    per.setAttribute('aria-label', 'Billing period for ' + sub.name + ': ' + (sub.period === 'yr' ? 'yearly' : 'monthly') + '. Switch to ' + (sub.period === 'yr' ? 'monthly' : 'yearly'));
    per.addEventListener('click', function () {
      sub.period = sub.period === 'yr' ? 'mo' : 'yr';
      per.textContent = sub.period === 'yr' ? 'YR' : 'MO';
      per.classList.toggle('is-yr', sub.period === 'yr');
      per.setAttribute('aria-label', 'Billing period for ' + sub.name + ': ' + (sub.period === 'yr' ? 'yearly' : 'monthly') + '. Switch to ' + (sub.period === 'yr' ? 'monthly' : 'yearly'));
      sfx('blip');
      refresh();
      queueUrl();
    });

    var del = document.createElement('button');
    del.type = 'button';
    del.className = 'sub-del';
    del.setAttribute('aria-label', 'Remove ' + sub.name);
    del.textContent = '\u2715';
    del.addEventListener('click', function () {
      var idx = state.subs.indexOf(sub);
      if (idx > -1) state.subs.splice(idx, 1);
      renderList();
      sfx('blip');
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

  function fillSlots() {
    var list = el.subList;
    if (!list) return;
    var probe = list.querySelector('.sub');
    var rowH = probe ? probe.getBoundingClientRect().height : 0;
    if (!rowH) return;
    var rows = list.querySelectorAll('.sub').length;
    var have = list.querySelectorAll('.sub-slot').length;
    var free = Math.floor((list.clientHeight - rows * rowH) / rowH) - 1;
    free = clamp(free, 0, 12);
    if (free === have) return;
    Array.prototype.forEach.call(list.querySelectorAll('.sub-slot'), function (n) { n.remove(); });
    for (var i = 0; i < free; i++) {
      var slot = document.createElement('li');
      slot.className = 'sub-slot';
      slot.setAttribute('aria-hidden', 'true');
      slot.textContent = '\u00b7 EMPTY SLOT \u00b7';
      list.appendChild(slot);
    }
  }

  function subYearHours(sub) {
    if (!LAST || !LAST.p.hourly) return 0;
    return monthlyOf(sub) * 12 / LAST.p.hourly;
  }

  function savedLabel(sub) {
    var h = subYearHours(sub);
    if (h >= 0.05) return fmtHours(h);
    var m2 = moneyFormatter(state.cur, state.cur === 'KRW' ? 0 : 2);
    return m2(monthlyOf(sub) * 12);
  }

  function sizeField(node) {
    var v = String(node.value || '0');
    node.style.width = (Math.min(6.4, Math.max(2.4, v.length + 0.3))) + 'ch';
  }

  function renderList() {
    el.subList.textContent = '';
    state.subs.forEach(function (sub) {
      el.subList.appendChild(buildRow(sub));
    });
    if (!state.subs.length) {
      var li = document.createElement('li');
      li.className = 'sub-empty';
      li.textContent = 'Empty inventory. Slot a cartridge above, or add the services your bank statement keeps charging for.';
      el.subList.appendChild(li);
    }
    requestAnimationFrame(fillSlots);
  }

  function addSub(key) {
    var p = ADD[key];
    if (!p) return;
    var existing = state.subs.filter(function (s) { return s.id === key; })[0];
    if (existing) {
      if (!existing.keep) {
        existing.keep = true;
        renderList();
        var before = LAST ? LAST.p.hp : null;
        refresh();
        healAnim(before === null ? LAST.p.hp : before, LAST.p.hp);
        sfx('mount');
        queueUrl();
      } else {
        toast('Already slotted in — switch it off first if you are cancelling.');
        sfx('blip');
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
    var was = LAST ? LAST.p.hp : null;
    refresh();
    hitBar();
    sfx('mount');
    pop('+' + (subYearHours({ amount: convAmount(p.usd), period: 'mo' }) > 0
      ? fmtHours(subYearHours({ amount: convAmount(p.usd), period: 'mo' })) : '') + ' BLEED', 'is-bleed');
    queueUrl();
  }

  function markChips() {
    var f = moneyFormatter(state.cur, state.cur === 'KRW' ? 0 : 2);
    Array.prototype.forEach.call(document.querySelectorAll('.cart'), function (chip) {
      var key = chip.getAttribute('data-add');
      var on = state.subs.some(function (s) { return s.id === key && s.keep; });
      chip.classList.toggle('is-slotted', on);
      var preset = ADD[key];
      var val = chip.querySelector('.cart-v');
      if (preset && val) val.textContent = f(convAmount(preset.usd));
      chip.setAttribute('aria-label',
        (on ? 'Added: ' : 'Add ') + preset.name + ', about ' + f(convAmount(preset.usd)) + ' a month');
    });
  }

  /* ------------------------------------------------ 5) render */
  function refresh() {
    var p = compute();
    LAST = { s: state, p: p };

    var dec = state.cur === 'KRW' ? 0 : 2;
    var sym = SYMBOL[state.cur] || '$';

    /* inventory chrome */
    el.listMonthMark.textContent = state.cur === 'KRW' ? '\u20a9' : '';
    setMoney(el.listMonth, null, p.month, state.cur, dec);
    el.listTotalK.textContent = p.kept + ' ON';
    el.invCount.textContent = String(p.kept);
    el.invCut.textContent = String(p.cut);

    /* stats */
    el.paySym.textContent = sym;
    el.payLabel.textContent = state.basis === 'hourly' ? 'PAY / HR' : 'PAY / YR';
    var money = moneyFormatter(state.cur, dec);
    el.payHint.textContent = '';
    if (state.basis === 'hourly') {
      el.payHint.textContent = '1 day = ' + fmtNum(state.hours / (state.days || 1), 1).replace(/\.0$/, '') +
        ' h → ' + money(p.hourly * state.hours / (state.days || 1)) + ' /day';
    } else {
      el.payHint.textContent = fmtNum(state.hours, 1).replace(/\.0$/, '') + ' h × 52 wks → ' + money(p.hourly) + ' /h';
    }

    /* HP gauge */
    var hp = Math.round(p.hp);
    el.hpNum.textContent = String(hp);
    var low = hp > 25 && hp <= 60;
    var out = hp <= 25;
    el.hpNum.classList.toggle('is-low', low);
    el.hpNum.classList.toggle('is-out', out);
    el.hpFill.style.width = clamp(p.hp, 0, 100).toFixed(1) + '%';
    el.hpFill.classList.toggle('is-low', low);
    el.hpFill.classList.toggle('is-out', out);
    el.hpState.textContent = hp <= 0 ? 'FLATLINE' : (out ? 'CRITICAL' : (hp <= 80 ? 'BLEEDING' : 'HEALTHY'));
    el.hpState.classList.toggle('is-low', hp <= 80 && !out);
    el.hpState.classList.toggle('is-out', out);
    el.hpBleed.textContent = '\u2212' + fmtDays(p.days) + ' d / YR';
    el.hpBar.setAttribute('aria-label',
      'Health ' + hp + ' out of 100. Subscriptions take ' + fmtDays(p.days) +
      ' working days a year; ten days is a flatline.');

    /* receipt */
    el.oCount.textContent = String(p.kept);
    setMoney(el.oMonth, el.oMonthMark, p.month, state.cur, dec);
    setMoney(el.oYear, el.oYearMark, p.year, state.cur, dec);
    el.oDays.textContent = fmtDays(p.days);
    el.oHours.textContent = fmtHours(p.hours);
    el.oRate.textContent = money(p.hourly);

    setMoney(el.oWorth, el.oWorthMark, p.worth5, state.cur, 0);
    var gSign = p.growth5 >= 0.5 ? '+' : '';
    if (state.cur === 'KRW') {
      el.oGrowthMark.textContent = gSign + '\u20a9';
      el.oGrowth.textContent = plainFormatter(state.cur, 0)(Math.abs(p.growth5));
    } else {
      el.oGrowthMark.textContent = '';
      el.oGrowth.textContent = gSign + moneyFormatter(state.cur, 0)(Math.abs(p.growth5));
    }
    el.oRateLabel.textContent = fmtNum(state.rate, 1);

    renderCut(p, money);
    renderBuys(p);
    renderCats(p);
    setMoney(el.oDay, el.oDayMark, p.day, state.cur, dec);
    setMoney(el.oWeek, el.oWeekMark, p.week, state.cur, dec);
    el.oCharges.textContent = String(p.kept * 12);

    var d = new Date();
    el.rDate.textContent = d.toLocaleDateString('en-US', {
      month: 'short', day: '2-digit', year: 'numeric'
    }).toUpperCase();

    markChips();
    markLoadouts();
    queueSummary(p);
    queueUrl();
    updateShareX();
  }

  function renderCut(p, money) {
    el.cutLine.textContent = '';
    if (p.year <= 0 && p.cutYear <= 0) {
      el.cutLine.textContent = 'Nothing renewing. Slot a cartridge in and this receipt starts counting.';
      return;
    }
    if (p.cut === 0) {
      el.cutLine.textContent = 'Nothing switched off. Switch a row off and this line counts what cancelling it gives back.';
      return;
    }
    var b1 = document.createElement('b');
    b1.textContent = money(p.cutYear);
    var b2 = document.createElement('b');
    b2.textContent = money(p.cutWorth5);
    el.cutLine.appendChild(document.createTextNode(
      (p.cut === 1 ? 'One switched off: ' : p.cut + ' switched off: ') + 'gives back '));
    el.cutLine.appendChild(b1);
    el.cutLine.appendChild(document.createTextNode(' a year, '));
    el.cutLine.appendChild(b2);
    el.cutLine.appendChild(document.createTextNode(' over five years at ' + fmtNum(state.rate, 1) + '%.'));
  }

  function renderBuys(p) {
    var m0 = moneyFormatter(state.cur, 0);
    el.oBuys.textContent = '';
    ITEMS.forEach(function (item) {
      var price = item.usd * RATES[state.cur];
      var count = price > 0 ? Math.floor(p.worth5 / price) : 0;
      var li = document.createElement('li');
      if (count >= 1) li.className = 'is-on';
      li.innerHTML =
        '<span class="buy-ic">' + spriteSvg(item.ico) + '</span>' +
        '<span class="buy-n">' + item.name + ' · ' + m0(price) + '</span>' +
        '<span class="buy-x">' + (count >= 1 ? '\u00d7' + count.toLocaleString(LOCALE[state.cur] || 'en-US') : '\u2014') + '</span>';
      el.oBuys.appendChild(li);
    });
  }

  function renderCats(p) {
    var total = p.year;
    var seen = [];
    CATS.forEach(function (c) {
      var v = Math.max(0, p.byCat[c.key] || 0);
      var pct = total > 0 ? clamp(v / total * 100, 0, 100) : 0;
      var seg = el.catStack.querySelector('.sg[data-seg="' + c.key + '"]');
      if (seg) seg.style.width = pct.toFixed(2) + '%';
      if (v > 0.005) seen.push({ label: c.key.toUpperCase(), pct: pct });
    });
    seen.sort(function (a, b) { return b.pct - a.pct; });
    el.catLegend.textContent = total > 0 && seen.length
      ? seen.slice(0, 4).map(function (s) { return s.label + ' ' + s.pct.toFixed(0) + '%'; }).join(' \u00b7 ')
      : 'NOTHING RENEWING';
    var m0 = moneyFormatter(state.cur, state.cur === 'KRW' ? 0 : 2);
    el.catStack.setAttribute('aria-label', total > 0
      ? 'Yearly subscriptions of ' + m0(total) +
        ' split by category: ' + CATS.map(function (c) {
          return c.label + ' ' + m0(p.byCat[c.key] || 0);
        }).join(', ') + '.'
      : 'No subscriptions kept.');
  }

  /* ------------------------------------------------ 6) HP & SFX */
  var prevHp = null;

  function hitBar() {
    el.hpBar.classList.remove('is-hit');
    void el.hpBar.offsetWidth;
    el.hpBar.classList.add('is-hit');
    setTimeout(function () { el.hpBar.classList.remove('is-hit'); }, 500);
  }

  function healAnim(fromHp, toHp) {
    if (REDUCE || !(toHp > fromHp)) return;
    var bar = el.hpBar;
    var inner = bar.clientWidth - 6;
    var trail = el.hpTrail;
    if (inner <= 0) return;
    trail.style.transition = 'none';
    trail.style.left = (3 + inner * clamp(fromHp, 0, 100) / 100) + 'px';
    trail.style.width = (inner * clamp(toHp - fromHp, 0, 100) / 100) + 'px';
    trail.style.opacity = '1';
    requestAnimationFrame(function () {
      requestAnimationFrame(function () {
        trail.style.transition = 'width .95s steps(10, end), opacity .95s linear .25s';
        trail.style.width = '0px';
        trail.style.opacity = '0';
      });
    });
  }

  function pop(text, cls) {
    if (REDUCE || !text) return;
    var bar = el.hpBar;
    var inner = bar.clientWidth - 6;
    var hp = LAST ? LAST.p.hp : 50;
    var node = document.createElement('span');
    node.className = 'pop ' + (cls || '');
    node.textContent = text.replace(/\s+/g, ' ').trim();
    var left = el.hpBar.offsetLeft + 3 + inner * clamp(hp, 0, 100) / 100 - 14;
    var top = el.hpBar.offsetTop - 12;
    node.style.left = Math.max(4, Math.min(left, el.pops.clientWidth - 90)) + 'px';
    node.style.top = Math.max(2, top) + 'px';
    el.pops.appendChild(node);
    setTimeout(function () {
      if (node.parentNode) node.parentNode.removeChild(node);
    }, 1700);
  }

  /* Web Audio chiptune. No files: square and triangle oscillators only. */
  var AC = null;
  function audio() {
    if (AC) return AC;
    var C = window.AudioContext || window.webkitAudioContext;
    if (!C) return null;
    try { AC = new C(); } catch (e) { AC = null; }
    return AC;
  }
  function tone(freq, dur, type, delay, gain, freq2) {
    var c = audio();
    if (!c) return;
    if (c.state === 'suspended') c.resume();
    var t0 = c.currentTime + (delay || 0);
    var osc = c.createOscillator();
    var g = c.createGain();
    osc.type = type || 'square';
    osc.frequency.setValueAtTime(freq, t0);
    if (freq2) osc.frequency.setValueAtTime(freq2, t0 + dur);
    g.gain.setValueAtTime(0.0001, t0);
    g.gain.exponentialRampToValueAtTime(gain || 0.05, t0 + 0.008);
    g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur / 1000);
    osc.connect(g);
    g.connect(c.destination);
    osc.start(t0);
    osc.stop(t0 + dur / 1000 + 0.02);
  }
  function sfx(kind) {
    if (!state.sfxOn) return;
    switch (kind) {
      case 'mount':
        tone(392, 55, 'square', 0, 0.045);
        tone(587, 75, 'square', 55, 0.045);
        break;
      case 'heal':
        tone(523, 70, 'triangle', 0, 0.07);
        tone(659, 70, 'triangle', 60, 0.07);
        tone(784, 80, 'triangle', 120, 0.07);
        tone(1047, 120, 'triangle', 180, 0.06);
        break;
      case 'toggle':
        tone(880, 30, 'square', 0, 0.03);
        break;
      default:
        tone(220, 45, 'square', 0, 0.035, 330);
    }
  }

  /* ------------------------------------------------ 7b) loadouts */
  function applyLoadout(key) {
    var lo = LOADOUTS[key];
    if (!lo) return;
    state.subs = lo.subs.map(function (s) {
      return {
        id: s.id,
        name: s.name,
        amount: convAmount(s.usd),
        period: 'mo',
        cat: s.cat,
        keep: true
      };
    });
    renderList();
    refresh();
    sfx('mount');
    hitBar();
    var m0 = moneyFormatter(state.cur, 0);
    toast(lo.label + ' loaded \u2014 ' + m0(LAST.p.year) + ' a year. Edit any row.');
    queueUrl();
  }

  /* A loadout reads as on only while its exact stack is what is listed. */
  function markLoadouts() {
    var live = state.subs.filter(function (s) { return s.keep; })
      .map(function (s) { return s.id; }).sort().join(',');
    Array.prototype.forEach.call(document.querySelectorAll('.lo'), function (btn) {
      var lo = LOADOUTS[btn.getAttribute('data-lo')];
      var want = lo ? lo.subs.map(function (s) { return s.id; }).sort().join(',') : null;
      var on = !!want && want === live && state.subs.length === lo.subs.length;
      btn.classList.toggle('is-on', on);
      btn.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
  }

  /* ------------------------------------------------ 7) currency, basis, presets */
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
    sfx('blip');
    refresh();
  }
  function setBasisUI() {
    Array.prototype.forEach.call(document.querySelectorAll('[data-basis]'), function (b) {
      var on = b.getAttribute('data-basis') === state.basis;
      b.classList.toggle('is-on', on);
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
  }
  function setCurrencyUI() {
    Array.prototype.forEach.call(document.querySelectorAll('[data-cur]'), function (b) {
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
    sfx('toggle');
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
    sfx('mount');
    refresh();
    queueUrl();
    toast('Starting point for ' + (p.cur === 'KRW' ? 'Seoul' : p.cur) + ' — edit anything.');
  }

  /* ------------------------------------------------ 8) URL & summary */
  var srTimer = 0;
  function queueSummary(p) {
    clearTimeout(srTimer);
    srTimer = setTimeout(function () {
      var m0 = moneyFormatter(state.cur, 0);
      el.sr.textContent = p.year > 0
        ? 'Keeping ' + p.kept + ' subscriptions costs ' + m0(p.year) + ' a year, about ' +
          fmtHours(p.hours) + ' of work or ' + fmtDays(p.days) + ' working days. HP ' +
          Math.round(p.hp) + ' of 100. Five years of the same money would be ' + m0(p.worth5) +
          ' at ' + fmtNum(state.rate, 1) + ' per cent.'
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

  var PARAM_SUBS = false;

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

  /* ------------------------------------------------ 9) theme, toast, share */
  function setTheme(next) {
    document.documentElement.setAttribute('data-theme', next);
    var dark = next === 'dark';
    el.themeTxt.textContent = dark ? 'PICO' : 'PAPER';
    el.btnTheme.setAttribute('aria-label', dark ? 'Switch to the cream paper theme' : 'Switch to the dark arcade theme');
    syncThemeColor();
  }

  function syncThemeColor() {
    var bg = getComputedStyle(document.body).backgroundColor;
    Array.prototype.forEach.call(document.querySelectorAll('meta[name="theme-color"]'), function (meta) {
      meta.removeAttribute('media');
      meta.setAttribute('content', bg);
    });
  }

  var toastTimer = 0;
  function toast(message) {
    el.toastMsg.textContent = message;
    el.toast.classList.add('is-on');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.toast.classList.remove('is-on'); }, 2600);
  }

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
    var third = '. Invested for five years at ' + fmtNum(state.rate, 1) + '%, about ' + m0(p.worth5) + '.';

    var cutLine = p.cut > 0
      ? '\n\nI could give back ' + m0(p.cutYear) + ' a year by cancelling ' + p.cut + '.'
      : '';

    return first + second + third + cutLine + '\n\nIt prints a pixel receipt: ' + link;
  }

  /* One line someone would actually post, built from their own list. */
  function xText() {
    var p = LAST.p;
    if (p.year <= 0) {
      return 'I audited my subscriptions and found nothing renewing. Either impressive or a lie.';
    }
    var m0 = moneyFormatter(state.cur, 0);
    return 'My subscriptions cost ' + m0(p.year) + '/yr \u2014 that is ' + fmtDays(p.days) +
      ' full working days gone every year. Five years of the same money: ' + m0(p.worth5) + '.';
  }

  function shareUrl() {
    return location.origin + location.pathname + '?' + params().toString();
  }

  /* An anchor rather than a popup, so it opens without a blocked window and the
     phone can hand the post to the X app. Rebuilt with every render. */
  function updateShareX() {
    if (!el.btnShareX) return;
    var text = xText();
    el.btnShareX.href = 'https://twitter.com/intent/tweet?text=' + encodeURIComponent(text) +
      '&url=' + encodeURIComponent(shareUrl());
    el.btnShareX.title = text;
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
    button.__t = setTimeout(function () { button.classList.remove('is-done'); }, 1400);
  }

  /* ------------------------------------------------ 10) pixel receipt PNG */
  var FONT_PIX = '"Press Start 2P"';
  var FONT_SILK = 'Silkscreen';
  var FONT_MONO = '"IBM Plex Mono"';

  function fontsReady() {
    if (!document.fonts || !document.fonts.load) return Promise.resolve();
    var list = [
      '24px Silkscreen', '48px Silkscreen', '72px Silkscreen', '96px Silkscreen',
      '24px "Press Start 2P"', '48px "Press Start 2P"', '72px "Press Start 2P"',
      '24px "IBM Plex Mono"', '32px "IBM Plex Mono"'
    ];
    var jobs = list.map(function (f) {
      return document.fonts.load(f).catch(function () {});
    });
    return Promise.all(jobs).catch(function () {});
  }

  function drawSpritePx(ctx, name, x, y, scale, colorA, colorB) {
    var rows = SPR[name];
    if (!rows) return;
    for (var ry = 0; ry < 16; ry++) {
      var row = rows[ry] || '';
      var rx = 0;
      while (rx < 16) {
        var ch = row.charAt(rx);
        if (!ch || ch === '.') { rx++; continue; }
        var s = rx;
        while (rx < 16 && row.charAt(rx) === ch) rx++;
        ctx.fillStyle = ch === 'b' ? colorB : colorA;
        ctx.fillRect(x + s * scale, y + ry * scale, (rx - s) * scale, scale);
      }
    }
  }

  function drawReceipt() {
    var p = LAST.p;
    var dec = state.cur === 'KRW' ? 0 : 2;
    var W = 1080, H = 1350;
    var canvas = document.createElement('canvas');
    canvas.width = W; canvas.height = H;
    var ctx = canvas.getContext('2d');
    ctx.textBaseline = 'alphabetic';
    ctx.imageSmoothingEnabled = false;

    var BG = '#181425';
    var PAPER = '#f4eedc';
    var INK = '#1b1917';
    var DIM = '#6b6353';
    var RULE = '#c9bfa4';
    var RED = '#d92b33';
    var GREEN = '#2f7f28';
    var GOLD = '#b57a10';
    var SHADOW = '#000000';

    var m2 = moneyFormatter(state.cur, dec);
    var m0 = moneyFormatter(state.cur, 0);

    /* backdrop */
    ctx.fillStyle = BG;
    ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = 'rgba(244,244,244,0.05)';
    for (var gx = 0; gx < W; gx += 36) ctx.fillRect(gx, 0, 2, H);
    for (var gy = 0; gy < H; gy += 36) ctx.fillRect(0, gy, W, 2);

    /* paper + hard offset shadow */
    var px0 = 48, py0 = 48, pw = W - 96, ph = H - 96;
    ctx.fillStyle = SHADOW;
    ctx.fillRect(px0 + 12, py0 + 12, pw, ph);
    ctx.fillStyle = PAPER;
    ctx.fillRect(px0, py0, pw, ph);

    var x0 = px0 + 48;
    var x1 = px0 + pw - 48;
    var inner = x1 - x0;

    function font(size, which) {
      var fam = which === 'pix' ? FONT_PIX : (which === 'mono' ? FONT_MONO : FONT_SILK);
      ctx.font = (which === 'mono' ? '500 ' : '400 ') + size + 'px ' + fam + ', monospace';
    }
    function text(str, x, y, size, color, which, align) {
      font(size, which);
      ctx.fillStyle = color;
      ctx.textAlign = align || 'left';
      ctx.fillText(str, x, y);
      ctx.textAlign = 'left';
    }
    function spaced(str, x, y, size, color, gap, which) {
      font(size, which);
      ctx.fillStyle = color;
      var cx = x;
      for (var i = 0; i < str.length; i++) {
        ctx.fillText(str.charAt(i), cx, y);
        cx += ctx.measureText(str.charAt(i)).width + gap;
      }
      return cx - x - gap;
    }
    function spacedRight(str, xRight, y, size, color, gap) {
      font(size, 'silk');
      var w = 0;
      for (var i = 0; i < str.length; i++) w += ctx.measureText(str.charAt(i)).width + gap;
      w -= gap;
      spaced(str, xRight - w, y, size, color, gap, 'silk');
    }
    function fitSize(str, max, start, which, min) {
      var s = start;
      font(s, which);
      while (s > (min || 24) && ctx.measureText(str).width > max) {
        s -= 6;
        font(s, which);
      }
      return s;
    }
    function rule(y, dashed) {
      if (!dashed) {
        ctx.fillStyle = INK;
        ctx.fillRect(x0, y, inner, 3);
        return;
      }
      ctx.fillStyle = RULE;
      for (var x = x0; x < x1; x += 12) ctx.fillRect(x, y, 6, 3);
    }
    function squareDots(y) {
      ctx.fillStyle = RULE;
      for (var x = x0; x < x1; x += 10) ctx.fillRect(x, y, 4, 4);
    }
    function money(str, x, y, size, color, align) {
      /* draw the symbol a little smaller, the digits at full size */
      var s = String(str);
      var sign = '';
      if (s.charAt(0) === '\u2212' || s.charAt(0) === '-') { sign = '\u2212'; s = s.slice(1); }
      var mm = s.match(/^[^\d.,]+/);
      var sym = mm ? mm[0].trim() : '';
      var body = mm ? s.slice(mm[0].length) : s;
      font(size, 'silk');
      ctx.fillStyle = color;
      var symW = 0;
      if (sym) {
        font(Math.round(size * 0.82), 'silk');
        symW = ctx.measureText(sym).width + size * 0.08;
        font(size, 'silk');
      }
      var bodyW = ctx.measureText(sign + body).width;
      var startX = align === 'right' ? x - symW - bodyW : x;
      if (sym) {
        font(Math.round(size * 0.82), 'silk');
        ctx.fillText(sym, startX, y);
      }
      font(size, 'silk');
      ctx.fillText(sign + body, startX + symW, y);
      return symW + bodyW;
    }

    /* header */
    spaced('MINMAX10 // BLEED.EXE', x0, py0 + 54, 24, DIM, 2);
    text(el.rDate.textContent, x1, py0 + 54, 24, DIM, 'silk', 'right');
    rule(py0 + 72);

    /* title */
    text('BLEED.EXE', x0, py0 + 168, 72, INK, 'pix');
    spaced('SUBSCRIPTION RECEIPT // 02', x0, py0 + 204, 24, DIM, 2);

    /* the year */
    spaced('RENEWS A YEAR, WITHOUT ASKING', x0, py0 + 258, 24, DIM, 2);
    var yBig = py0 + 360;
    var bigStr = m2(p.year);
    var bigSize = fitSize(bigStr, inner * 0.94, 96, 'silk', 48);
    money(bigStr, x0, yBig, bigSize, INK, 'left');
    text((p.kept === 1 ? '1 RENEWING' : p.kept + ' RENEWING') + '  \u00b7  ' + m2(p.month) + ' A MONTH',
      x0, yBig + 42, 24, DIM, 'silk');

    rule(yBig + 66, true);

    /* rows */
    var rows = [
      ['IN WORKING TIME', fmtDays(p.days) + ' D \u00b7 ' + fmtHours(p.hours)],
      ['AN HOUR OF YOUR WORK', m2(p.hourly)],
      ['5 YEARS AT ' + fmtNum(state.rate, 1) + '%', m0(p.worth5)],
      ['OF THAT, GROWTH', m0(p.growth5)]
    ];
    var ry = yBig + 108;
    rows.forEach(function (r) {
      spaced(r[0], x0, ry, 24, DIM, 1.6);
      var tw = 0;
      font(24, 'silk');
      tw = ctx.measureText(r[1]).width;
      text(r[1], x1 - tw, ry, 24, r[0] === 'OF THAT, GROWTH' ? GREEN : INK, 'silk');
      squareDots(ry + 8);
      ry += 48;
    });

    /* HP gauge */
    var y = ry - 20;
    rule(y, true);
    y += 50;
    spaced('HP ' + Math.round(p.hp) + '/100', x0, y, 24, INK, 2);
    var stateTxt = p.hp <= 0 ? 'FLATLINE' : (p.hp <= 25 ? 'CRITICAL' : (p.hp <= 80 ? 'BLEEDING' : 'HEALTHY'));
    var stateCol = p.hp <= 25 ? RED : (p.hp <= 60 ? GOLD : GREEN);
    spacedRight(stateTxt, x1, y, 24, stateCol, 2);

    var barX = x0, barY = y + 16, barW = inner, barH = 30;
    ctx.fillStyle = INK;
    ctx.fillRect(barX, barY, barW, barH);
    ctx.fillStyle = PAPER;
    ctx.fillRect(barX + 3, barY + 3, barW - 6, barH - 6);
    var cells = 40, gap = 6;
    var cellW = Math.floor((barW - 12 - gap * (cells - 1)) / cells);
    var filled = Math.round(p.hp / 100 * cells);
    var hpCol = p.hp <= 25 ? [RED, '#f08b8e', '#8e1a21'] : (p.hp <= 60 ? [GOLD, '#ffd98a', '#8a5a06'] : [GREEN, '#8fd47a', '#1d5a18']);
    for (var c = 0; c < cells; c++) {
      var cx2 = barX + 6 + c * (cellW + gap);
      if (c < filled) {
        ctx.fillStyle = hpCol[0];
        ctx.fillRect(cx2, barY + 6, cellW, barH - 12);
        ctx.fillStyle = hpCol[1];
        ctx.fillRect(cx2, barY + 6, cellW, 5);
        ctx.fillStyle = hpCol[2];
        ctx.fillRect(cx2, barY + barH - 10, cellW, 4);
      } else {
        ctx.fillStyle = RULE;
        ctx.fillRect(cx2, barY + 6, cellW, barH - 12);
      }
    }

    /* five years */
    y = barY + barH + 26;
    rule(y, true);
    y += 50;
    spaced('FIVE YEARS OF THE SAME MONEY', x0, y, 24, DIM, 2);
    y += 62;
    var fyStr = m0(p.worth5);
    var fySize = fitSize(fyStr, inner * 0.5, 72, 'silk', 48);
    money(fyStr, x0, y, fySize, INK, 'left');

    spacedRight(m0(p.paid5) + ' PAID IN', x1, y - 26, 24, DIM, 1.4);
    spacedRight('+' + m0(p.growth5) + ' GROWTH', x1, y + 2, 24, GREEN, 1.4);

    /* what it buys, two columns */
    y += 44;
    spaced('FIVE YEARS OF IT, PRICED IN THINGS', x0, y, 24, DIM, 2);
    y += 16;
    var buys = [];
    ITEMS.forEach(function (item) {
      var price = item.usd * RATES[state.cur];
      var count = price > 0 ? Math.floor(p.worth5 / price) : 0;
      buys.push({ name: item.name, count: count, ico: item.ico, price: price });
    });
    var colW = inner / 2;
    for (var bi = 0; bi < buys.length; bi += 2) {
      y += 50;
      for (var bj = 0; bj < 2; bj++) {
        var b = buys[bi + bj];
        if (!b) continue;
        var bx = x0 + bj * colW;
        drawSpritePx(ctx, b.ico, bx, y - 26, 2, INK, GOLD);
        text(b.name.toUpperCase(), bx + 42, y, 24, b.count >= 1 ? INK : DIM, 'silk');
        var q = b.count >= 1 ? '\u00d7' + b.count.toLocaleString(LOCALE[state.cur] || 'en-US') : '\u2014';
        font(24, 'silk');
        text(q, bx + colW - 12 - ctx.measureText(q).width, y, 24, b.count >= 1 ? GREEN : DIM, 'silk');
      }
    }

    /* cut line */
    if (p.cut > 0) {
      y += 50;
      text(p.cut + ' SWITCHED OFF GIVES BACK ' + m0(p.cutYear) + ' A YEAR', x0, y, 24, RED, 'silk');
    }

    /* where it comes from */
    y += 56;
    spaced('WHERE THE BLEED COMES FROM', x0, y, 24, DIM, 2);
    y += 12;
    var catCols = { stream: RED, ai: '#29adff', cloud: '#1f6f9e', fit: GOLD, deliv: GREEN, other: '#a8a08a' };
    var cx3 = x0;
    var barTotal = p.year;
    CATS.forEach(function (cat) {
      var v = Math.max(0, p.byCat[cat.key] || 0);
      if (v <= 0.005 || barTotal <= 0) return;
      var w = Math.round(inner * v / barTotal);
      ctx.fillStyle = catCols[cat.key] || DIM;
      ctx.fillRect(cx3, y, Math.max(0, w - 2), 18);
      cx3 += w;
    });
    ctx.fillStyle = RULE;
    ctx.fillRect(x0, y - 2, inner, 2);
    ctx.fillRect(x0, y + 18, inner, 2);

    /* foot */
    rule(py0 + ph - 66);
    spaced('MINMAX10.COM/EN', x0, py0 + ph - 30, 24, DIM, 1.6);
    spacedRight('ESTIMATES, NOT ADVICE', x1, py0 + ph - 30, 24, DIM, 1.6);

    /* torn bottom edge */
    ctx.fillStyle = BG;
    for (var tx = px0; tx < px0 + pw; tx += 18) {
      ctx.fillRect(tx, py0 + ph - 6, 9, 6);
      ctx.fillRect(tx + 9, py0 + ph - 3, 9, 3);
    }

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
      sfx('heal');
      toast('Saved — 1080 × 1350 pixel receipt.');
    }, 'image/png');
  }

  /* ------------------------------------------------ 11) wire up */
  var el = {
    pay: $('fPay'), payLabel: $('payLabel'), paySym: $('paySym'), payHint: $('payHint'),
    hours: $('fHours'), days: $('fDays'), rate: $('fRate'),
    subList: $('subList'), addRow: $('btnAddRow'), invCount: $('invCount'), invCut: $('invCut'),
    listMonth: $('listMonth'), listMonthMark: $('listMonthMark'), listTotalK: $('listTotalK'),
    hpNum: $('hpNum'), hpFill: $('hpFill'), hpTrail: $('hpTrail'), hpBar: $('hpBar'),
    hpState: $('hpState'), hpBleed: $('hpBleed'), pops: $('pops'),
    receipt: $('receipt'), rDate: $('rDate'),
    oCount: $('oCount'), oMonth: $('oMonth'), oMonthMark: $('oMonthMark'),
    oYear: $('oYear'), oYearMark: $('oYearMark'),
    oDays: $('oDays'), oHours: $('oHours'), oRate: $('oRate'),
    oWorth: $('oWorth'), oWorthMark: $('oWorthMark'),
    oGrowth: $('oGrowth'), oGrowthMark: $('oGrowthMark'),
    oRateLabel: $('oRateLabel'), oBuys: $('oBuys'), cutLine: $('cutLine'),
    oDay: $('oDay'), oDayMark: $('oDayMark'), oWeek: $('oWeek'), oWeekMark: $('oWeekMark'),
    oCharges: $('oCharges'),
    catStack: $('catStack'), catLegend: $('catLegend'),
    btnImage: $('btnImage'), btnCopyPost: $('btnCopyPost'), btnShare: $('btnShare'),
    btnShareX: $('btnShareX'),
    btnSfx: $('btnSfx'), sfxTxt: $('sfxTxt'), btnTheme: $('btnTheme'), themeTxt: $('themeTxt'),
    btnGuide: $('btnGuide'), guide: $('guide'),
    toast: $('toast'), toastMsg: $('toastMsg'), sr: $('srSummary')
  };

  var state = {
    cur: 'USD',
    basis: 'salary',
    pay: 85000,
    hours: 40,
    days: 5,
    rate: 7,
    subs: [],
    sfxOn: true
  };
  var LAST = null;

  /* icons */
  Array.prototype.forEach.call(document.querySelectorAll('[data-ico]'), function (node) {
    var name = node.getAttribute('data-ico');
    node.innerHTML = spriteSvg(name);
  });

  el.pay.addEventListener('input', function () {
    state.pay = Math.max(0, num(el.pay, 0));
    refresh();
    queueUrl();
  });
  el.pay.addEventListener('blur', function () {
    el.pay.value = String(state.pay);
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

  Array.prototype.forEach.call(document.querySelectorAll('[data-basis]'), function (b) {
    b.addEventListener('click', function () { setBasis(b.getAttribute('data-basis'), true); queueUrl(); });
  });
  Array.prototype.forEach.call(document.querySelectorAll('[data-cur]'), function (b) {
    b.addEventListener('click', function () { setCurrency(b.getAttribute('data-cur'), true); });
  });
  Array.prototype.forEach.call(document.querySelectorAll('[data-pay]'), function (b) {
    b.addEventListener('click', function () { applyPayPreset(b.getAttribute('data-pay')); });
  });
  Array.prototype.forEach.call(document.querySelectorAll('.cart'), function (chip) {
    chip.addEventListener('click', function () { addSub(chip.getAttribute('data-add')); });
  });
  Array.prototype.forEach.call(document.querySelectorAll('.lo'), function (btn) {
    btn.addEventListener('click', function () { applyLoadout(btn.getAttribute('data-lo')); });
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
    sfx('blip');
    queueUrl();
    var inputs = el.subList.querySelectorAll('.sub-name');
    var last = inputs[inputs.length - 1];
    if (last) { last.focus(); last.select(); }
  });

  el.btnSfx.addEventListener('click', function () {
    state.sfxOn = !state.sfxOn;
    el.btnSfx.setAttribute('aria-pressed', state.sfxOn ? 'true' : 'false');
    el.btnSfx.setAttribute('aria-label', state.sfxOn ? 'Sound effects on' : 'Sound effects off');
    el.sfxTxt.textContent = state.sfxOn ? 'ON' : 'OFF';
    if (state.sfxOn) sfx('toggle'); else toast('Sound off.');
  });

  el.btnTheme.addEventListener('click', function () {
    var next = document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
    setTheme(next);
    sfx('blip');
  });

  el.btnImage.addEventListener('click', function () {
    fontsReady().then(saveImage, saveImage);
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

  if (el.btnShareX) {
    el.btnShareX.addEventListener('click', function () {
      if (typeof window.gtag === 'function') {
        try { window.gtag('event', 'share_x', { method: 'x_intent', item_id: 'en_bleed_receipt' }); } catch (e) { /* no analytics */ }
      }
    });
  }

  /* guide modal */
  var lastFocus = null;
  function openGuide() {
    lastFocus = document.activeElement;
    el.guide.hidden = false;
    document.body.classList.add('no-scroll');
    var body = el.guide.querySelector('.dialog-body');
    if (body) body.scrollTop = 0;
    var x = el.guide.querySelector('.dialog-x');
    if (x) x.focus();
    sfx('mount');
  }
  function closeGuide() {
    el.guide.hidden = true;
    document.body.classList.remove('no-scroll');
    if (lastFocus && lastFocus.focus) lastFocus.focus();
    sfx('blip');
  }
  el.btnGuide.addEventListener('click', openGuide);
  Array.prototype.forEach.call(el.guide.querySelectorAll('[data-close]'), function (node) {
    node.addEventListener('click', closeGuide);
  });
  document.addEventListener('keydown', function (e) {
    if (el.guide.hidden) return;
    if (e.key === 'Escape') { e.preventDefault(); closeGuide(); return; }
    if (e.key === 'Tab') {
      var f = el.guide.querySelectorAll('button, [href], summary, input, [tabindex]:not([tabindex="-1"])');
      if (!f.length) return;
      var first = f[0], last = f[f.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    }
  });

  /* boot */
  function seed() {
    state.subs = DEFAULT_SUBS.map(function (s) {
      return { id: s.id, name: s.name, amount: convAmount(s.usd), period: s.period, cat: s.cat, keep: s.keep };
    });
  }

  applyParams();
  if (!PARAM_SUBS && !state.subs.length) seed();
  var dark = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
  setTheme(dark ? 'dark' : 'light');
  setBasisUI();
  setCurrencyUI();
  renderList();
  refresh();

  window.addEventListener('resize', function () {
    clearTimeout(window.__slotT);
    window.__slotT = setTimeout(fillSlots, 120);
  });
  window.addEventListener('load', fillSlots);
  if (window.ResizeObserver) {
    var ro = new ResizeObserver(function () {
      clearTimeout(window.__slotT);
      window.__slotT = setTimeout(fillSlots, 60);
    });
    ro.observe(el.subList);
  }
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(fillSlots).catch(function () {});

  if (window.matchMedia) {
    var mq = window.matchMedia('(prefers-color-scheme: dark)');
    var onChange = function () { syncThemeColor(); };
    if (mq.addEventListener) mq.addEventListener('change', onChange);
    else if (mq.addListener) mq.addListener(onChange);
  }
})();
