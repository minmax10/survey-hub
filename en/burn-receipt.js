(function () {
  'use strict';

  /* ================= constants ================= */
  var HOURS_YEAR = 2080;      /* 40 h × 52 weeks */
  var REDUCE_RATE = 0.57;     /* one sec 6-week study */
  var MAX_MIN = 1440;
  var LOG_PREFIX = 'burn_log_';

  var CUR = {
    USD: {
      sym: '$', dec: 2,
      items: [
        { name: 'Coffee', price: 5.5, unit: 'cups', mode: 'count' },
        { name: 'Burrito', price: 12, unit: 'burritos', mode: 'count' },
        { name: 'AirPods Pro', price: 249, mode: 'share' },
        { name: 'Rent (1BR)', price: 1600, mode: 'share' }
      ],
      quick: { annual: [50000, 75000, 120000], monthly: [3000, 4500, 7000], hourly: [20, 30, 45] }
    },
    KRW: {
      sym: '\u20A9', dec: 0,
      items: [
        { name: 'Gukbap bowl', price: 9000, unit: 'bowls', mode: 'count' },
        { name: 'Iced americano', price: 4500, unit: 'cups', mode: 'count' },
        { name: 'AirPods Pro', price: 359000, mode: 'share' },
        { name: 'Seoul studio rent', price: 600000, mode: 'share' }
      ],
      quick: { annual: [36000000, 48000000, 70000000], monthly: [3000000, 4000000, 6000000], hourly: [15000, 20000, 30000] }
    },
    EUR: {
      sym: '\u20AC', dec: 2,
      items: [
        { name: 'Flat white', price: 3.6, unit: 'cups', mode: 'count' },
        { name: 'D\u00F6ner kebab', price: 7.5, unit: 'kebabs', mode: 'count' },
        { name: 'AirPods Pro', price: 279, mode: 'share' },
        { name: 'Berlin room rent', price: 700, mode: 'share' }
      ],
      quick: { annual: [36000, 48000, 72000], monthly: [2200, 3000, 4200], hourly: [15, 22, 32] }
    },
    GBP: {
      sym: '\u00A3', dec: 2,
      items: [
        { name: 'Flat white', price: 3.7, unit: 'cups', mode: 'count' },
        { name: 'Meal deal', price: 4.5, unit: 'meal deals', mode: 'count' },
        { name: 'AirPods Pro', price: 229, mode: 'share' },
        { name: 'London room rent', price: 950, mode: 'share' }
      ],
      quick: { annual: [30000, 42000, 60000], monthly: [2000, 2700, 3700], hourly: [14, 20, 28] }
    }
  };
  var FX = { USD: 1, KRW: 1380, EUR: 0.92, GBP: 0.79 };

  var PRESETS = [
    { label: 'Office average', min: 210, w: [35, 30, 20, 15] },
    { label: 'Short-form binge', min: 300, w: [55, 20, 15, 10] },
    { label: 'Weekend bender', min: 420, w: [40, 30, 20, 10] },
    { label: 'Digital minimalist', min: 60, w: [20, 30, 20, 30] }
  ];

  var SPLIT_META = [
    { key: 'short', label: 'Short-form' },
    { key: 'video', label: 'Video' },
    { key: 'social', label: 'Social' },
    { key: 'other', label: 'Other apps' }
  ];

  var PAPER_MM = 58; /* width of the thermal roll, for the printed bill length */

  var KEY = {
    cur: 'burn_cur', basis: 'burn_basis', pay: 'burn_pay', tax: 'burn_tax',
    awake: 'burn_awake',
    short: 'burn_m_short', video: 'burn_m_video', social: 'burn_m_social', other: 'burn_m_other'
  };

  /* ================= state ================= */
  var S = {
    cur: 'USD',
    basis: 'annual',
    pay: 60000,
    tax: 22,
    awake: 16,
    split: { short: 90, video: 60, social: 40, other: 20 }
  };

  var selDate = '';
  var calY = 0, calM = 0;

  /* ================= storage ================= */
  function ls(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function lsSet(k, v) { try { localStorage.setItem(k, String(v)); } catch (e) {} }
  function lsDel(k) { try { localStorage.removeItem(k); } catch (e) {} }

  function loadConfig() {
    var c = ls(KEY.cur);
    if (c && CUR[c]) S.cur = c;
    var b = ls(KEY.basis);
    if (b === 'annual' || b === 'monthly' || b === 'hourly') S.basis = b;
    var p = parseFloat(ls(KEY.pay));
    if (isFinite(p) && p > 0) S.pay = p;
    else S.pay = defaults(S.cur).pay;
    var t = parseFloat(ls(KEY.tax));
    if (isFinite(t) && t >= 0 && t <= 80) S.tax = t;
    var a = parseFloat(ls(KEY.awake));
    if (isFinite(a) && a >= 10 && a <= 20) S.awake = a;
    ['short', 'video', 'social', 'other'].forEach(function (k) {
      var v = parseFloat(ls(KEY[k]));
      if (isFinite(v) && v >= 0) S.split[k] = clamp(Math.round(v), 0, MAX_MIN);
    });
  }

  function defaults(code) {
    return { pay: CUR[code].quick.annual[0] === 36000000 ? 38400000 : (code === 'USD' ? 60000 : CUR[code].quick.annual[1]) };
  }

  /* One-time carry-over from the Korean won-only version (v1) so a returning
     user keeps the pay and screen time they had already entered. */
  function migrateV1() {
    if (ls(KEY.cur) || ls(KEY.pay) || ls(KEY.short)) return false;
    var sal = parseFloat(ls('burn_salary'));
    var mins = parseFloat(ls('burn_minutes'));
    var basis = ls('burn_basis');
    if (!isFinite(sal) && !isFinite(mins)) return false;

    S.cur = 'KRW';
    S.basis = basis === 'hour' ? 'hourly' : 'monthly';
    if (isFinite(sal) && sal > 0) S.pay = Math.round(sal);
    if (isFinite(mins) && mins >= 0) {
      var total = clamp(Math.round(mins), 0, MAX_MIN);
      var w = PRESETS[0].w, bd = Infinity;
      for (var i = 0; i < PRESETS.length; i++) {
        var d = Math.abs(PRESETS[i].min - total);
        if (d < bd) { bd = d; w = PRESETS[i].w; }
      }
      S.split = splitOf(total, w);
    }

    lsDel('burn_salary'); lsDel('burn_minutes'); lsDel('burn_basis');

    lsSet(KEY.cur, S.cur);
    lsSet(KEY.basis, S.basis);
    lsSet(KEY.pay, S.pay);
    lsSet(KEY.tax, S.tax);
    lsSet(KEY.awake, S.awake);
    lsSet(KEY.short, S.split.short);
    lsSet(KEY.video, S.split.video);
    lsSet(KEY.social, S.split.social);
    lsSet(KEY.other, S.split.other);
    return true;
  }

  /* ================= utilities ================= */
  function clamp(n, lo, hi) { return n < lo ? lo : (n > hi ? hi : n); }
  function pad(n) { return n < 10 ? '0' + n : '' + n; }

  function group(n, dec) {
    if (!isFinite(n)) n = 0;
    return Number(n).toLocaleString('en-US', {
      minimumFractionDigits: dec || 0,
      maximumFractionDigits: dec || 0
    });
  }
  function money(n, opt) {
    var c = CUR[S.cur];
    var dec = (opt && opt.dec != null) ? opt.dec : 0;
    var sign = (n < 0) ? '-' : '';
    return sign + c.sym + group(Math.abs(n), dec);
  }
  function pctText(n) {
    if (!isFinite(n)) n = 0;
    if (n === 0) return '0%';
    return (n >= 10 ? Math.round(n) : (Math.round(n * 10) / 10).toFixed(1)) + '%';
  }
  function fmtDays(n) {
    if (!isFinite(n)) n = 0;
    return n >= 10 ? String(Math.round(n)) : (Math.round(n * 10) / 10).toFixed(1);
  }
  function hm(min) {
    min = Math.max(0, Math.round(min));
    var h = Math.floor(min / 60), m = min % 60;
    if (h === 0) return m + 'm';
    if (m === 0) return h + 'h';
    return h + 'h ' + m + 'm';
  }
  function clockText(min) {
    min = Math.max(0, Math.round(min));
    return Math.floor(min / 60) + ':' + pad(min % 60);
  }
  function countText(n, unit) {
    if (!isFinite(n) || n <= 0) return '0 ' + unit;
    var v = n < 10 ? (Math.floor(n * 10) / 10).toFixed(1) : group(Math.round(n), 0);
    return v + ' ' + unit;
  }
  function dateStr(d) { return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); }
  function todayStr() { return dateStr(new Date()); }
  function daysAgo(n) { var d = new Date(); d.setDate(d.getDate() - n); return dateStr(d); }
  function parseDate(s) {
    var p = String(s || '').split('-');
    return new Date(parseInt(p[0], 10), parseInt(p[1], 10) - 1, parseInt(p[2], 10));
  }
  function longDate(d) {
    return (d || new Date()).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
  }
  function shortDate(s) {
    var d = parseDate(s);
    return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
  }
  function monthName(y, m) {
    return new Date(y, m, 1).toLocaleDateString('en-US', { month: 'long', year: 'numeric' });
  }
  function receiptNo() {
    var d = new Date();
    return '' + d.getFullYear() + pad(d.getMonth() + 1) + pad(d.getDate()) + '-' + pad(d.getHours()) + pad(d.getMinutes());
  }

  /* ================= calculation ================= */
  function totalMin() { return S.split.short + S.split.video + S.split.social + S.split.other; }

  function hourlyNet() {
    var t = clamp(S.tax, 0, 80) / 100;
    if (S.basis === 'monthly') return S.pay * 12 / HOURS_YEAR;
    if (S.basis === 'hourly') return S.pay * (1 - t);
    return S.pay * (1 - t) / HOURS_YEAR;
  }

  function compute() {
    var h = hourlyNet();
    var min = totalMin();
    var today = h * (min / 60);
    var awakeShare = S.awake > 0 ? (min / 60) / S.awake : 0;
    return {
      hourly: h,
      perMin: h / 60,
      minutes: min,
      today: today,
      month: today * 30,
      year: today * 365,
      yearDays: (min / 60) * 365 / 24,
      saveDay: today * REDUCE_RATE,
      saveYear: today * 365 * REDUCE_RATE,
      saveDays: (min / 60) * 365 / 24 * REDUCE_RATE,
      share: awakeShare,
      free: Math.max(0, S.awake - min / 60)
    };
  }

  function verdict(R) {
    var m = R.minutes, c = CUR[S.cur];
    if (m <= 0) return 'Zero burn. Close the day here and today is a clean win.';
    if (m < 30) return 'Under 30 minutes. That is not a loss, that is a <em>break</em>.';
    if (m < 120) {
      var cups = R.today / c.items[0].price;
      return 'That is <em>' + countText(cups, c.items[0].unit) + '</em>. You eat three meals a day and the feed already has ' + hm(m) + '.';
    }
    if (m < 240) {
      var rentPct = R.today / c.items[3].price * 100;
      return '<em>' + pctText(rentPct) + '</em> of a month of rent, scrolled away. ' + money(R.month) + ' if every day looks like this.';
    }
    if (m < 360) {
      return 'Past the office average (3:30). A year of this erases <em>' + fmtDays(R.yearDays) + ' days</em>.';
    }
    return 'This is not a hobby, it is a <em>fixed cost</em>: ' + money(R.year) + ' and ' + fmtDays(R.yearDays) + ' days a year.';
  }

  /* ================= elements ================= */
  var el = {};
  ['clock','todayOut','curSym','rateOut','verdictOut','gaugePct','gaugeFill','gaugeTime','gaugeFree','gaugeTrack',
   'roMonth','roYear','roDays','curSel','taxNum','taxLbl','taxNote','payNum','paySym','payLabel','payPer',
   'payHint','quickRow','awakeRange','awakeOut','awakeHint','awakeShare',
   'spShort','spVideo','spSocial','spOther','spTotal',
   'logPanel','logDate','logToday','logScreen','logSaved','logSave','logClear','logNote','streakTag','dateNote',
   'calTitle','calCount','calPrev','calNext','calJump','calGrid',
   'sumBurn','sumSave','sumAvg','sumShare','sumNote',
   'receipt','saveBtn','copyBtn','sharePanel','shareText','shareClose','xShare','xShareTail','toast','cv',
   'printer','paperStage','paperStageInner','printerState','printMeta','printBtn','printBtnLbl','soundBtn'
  ].forEach(function (id) { el[id] = document.getElementById(id); });

  var prefersReduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ================= number animation ================= */
  var shown = 0, target = 0, rafId = null;
  function animateTo(v) {
    target = v;
    if (prefersReduce) { shown = v; paintNumber(); return; }
    if (rafId === null) rafId = requestAnimationFrame(stepNum);
  }
  function stepNum() {
    var d = target - shown;
    if (Math.abs(d) < 0.6) { shown = target; paintNumber(); rafId = null; return; }
    shown += d * 0.24;
    paintNumber();
    rafId = requestAnimationFrame(stepNum);
  }
  function paintNumber() {
    el.todayOut.textContent = group(Math.round(shown), 0);
  }

  /* ================= board ================= */
  function renderBoard() {
    var R = compute(), c = CUR[S.cur];
    el.curSym.textContent = c.sym;
    animateTo(R.today);
    el.rateOut.textContent = money(R.hourly, { dec: c.dec }) + '/h net · ' + money(R.perMin, { dec: 2 }) + '/min';
    el.verdictOut.innerHTML = verdict(R);

    var sharePct = R.share * 100;
    el.gaugePct.textContent = pctText(sharePct);
    el.gaugeFill.style.width = Math.min(100, sharePct).toFixed(2) + '%';
    el.gaugeTime.textContent = hm(R.minutes);
    el.gaugeFree.textContent = 'of ' + S.awake.toFixed(1) + ' h awake · ' + (R.free > 0 ? hm(R.free * 60) + ' free' : 'no free hours left');
    el.gaugeTrack.setAttribute('aria-label', 'Screen time is ' + pctText(sharePct) + ' of ' + S.awake.toFixed(1) + ' awake hours');

    el.roMonth.innerHTML = money(R.month);
    el.roYear.innerHTML = money(R.year);
    el.roDays.innerHTML = fmtDays(R.yearDays) + '<small>d / yr</small>';
  }

  /* ================= setup ================= */
  function payFmt(v) {
    if (S.basis === 'hourly') {
      var dec = (Math.round(v) === v) ? 0 : 2;
      return group(v, dec);
    }
    return group(Math.round(v), 0);
  }
  function compact(n) {
    if (n >= 1000000) return trimNum(n / 1000000) + 'M';
    if (n >= 1000) return trimNum(n / 1000) + 'k';
    return String(n);
  }
  function trimNum(x) {
    var r = Math.round(x * 10) / 10;
    return String(r).replace(/\.0$/, '');
  }

  function renderSetup() {
    var c = CUR[S.cur];
    el.curSel.value = S.cur;
    el.paySym.textContent = c.sym;
    if (document.activeElement !== el.payNum) el.payNum.value = payFmt(S.pay);
    if (document.activeElement !== el.taxNum) el.taxNum.value = S.tax;

    var basisLabels = { annual: 'Annual salary, gross', monthly: 'Monthly take-home, net', hourly: 'Hourly rate, gross' };
    el.payLabel.textContent = basisLabels[S.basis];

    var segBtns = document.querySelectorAll('.seg button');
    for (var i = 0; i < segBtns.length; i++) {
      segBtns[i].setAttribute('aria-pressed', String(segBtns[i].getAttribute('data-basis') === S.basis));
    }

    /* tax applies to gross only */
    var taxApplies = S.basis !== 'monthly';
    el.taxNum.disabled = !taxApplies;
    el.taxNote.textContent = taxApplies ? 'Applied to gross amounts' : 'Not used · take-home is already net';

    var h = hourlyNet();
    el.payPer.textContent = money(h, { dec: c.dec }) + '/h net';
    el.payHint.innerHTML = 'Net ' + money(h, { dec: c.dec }) + '/h · ' + money(h * HOURS_YEAR / 12) +
      '/mo · ' + money(h * HOURS_YEAR) + '/yr';

    /* quick amounts */
    var qs = c.quick[S.basis] || c.quick.annual;
    var html = '';
    for (var q = 0; q < qs.length; q++) {
      html += '<button type="button" data-quick="' + qs[q] + '">' + c.sym + compact(qs[q]) + '</button>';
    }
    if (el.quickRow.getAttribute('data-cur') !== S.cur + S.basis) {
      el.quickRow.innerHTML = html;
      el.quickRow.setAttribute('data-cur', S.cur + S.basis);
    }

    /* awake */
    el.awakeRange.value = S.awake;
    el.awakeOut.textContent = S.awake.toFixed(1) + ' h';
    var share = totalMin() / 60 / S.awake * 100;
    el.awakeShare.textContent = pctText(share) + ' of it on screen';
    el.awakeHint.textContent = hm(Math.max(0, S.awake - totalMin() / 60) * 60) + ' screen-free';
  }

  /* ================= split ================= */
  function renderSplit() {
    if (document.activeElement !== el.spShort) el.spShort.value = S.split.short;
    if (document.activeElement !== el.spVideo) el.spVideo.value = S.split.video;
    if (document.activeElement !== el.spSocial) el.spSocial.value = S.split.social;
    if (document.activeElement !== el.spOther) el.spOther.value = S.split.other;
    el.spTotal.textContent = clockText(totalMin());

    var btns = document.querySelectorAll('.preset');
    for (var i = 0; i < btns.length; i++) {
      var idx = parseInt(btns[i].getAttribute('data-preset'), 10);
      btns[i].setAttribute('aria-pressed', String(PRESETS[idx].min === totalMin()));
    }
  }

  /* ================= daily log ================= */
  function logKey(d) { return LOG_PREFIX + d; }
  function readLog(d) {
    var raw = ls(logKey(d));
    if (!raw) return null;
    try {
      var o = JSON.parse(raw);
      var m = parseFloat(o.m), s = parseFloat(o.s), aw = parseFloat(o.aw);
      return {
        m: isFinite(m) ? clamp(Math.round(m), 0, MAX_MIN) : 0,
        s: isFinite(s) ? clamp(Math.round(s), 0, MAX_MIN) : 0,
        aw: isFinite(aw) && aw > 0 ? aw : null
      };
    } catch (e) { return null; }
  }
  function writeLog(d, rec) { lsSet(logKey(d), JSON.stringify(rec)); }

  function allLogs() {
    var out = [];
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i);
        if (k && k.indexOf(LOG_PREFIX) === 0) {
          var d = k.slice(LOG_PREFIX.length);
          if (/^\d{4}-\d{2}-\d{2}$/.test(d)) {
            var r = readLog(d);
            if (r) { r.date = d; out.push(r); }
          }
        }
      }
    } catch (e) {}
    return out;
  }

  function streak() {
    var count = 0;
    var first = readLog(todayStr());
    var startK = (first && first.s > 0) ? 0 : 1;
    for (var k = startK; k < 420; k++) {
      var r = readLog(daysAgo(k));
      if (r && r.s > 0) count++;
      else break;
    }
    return count;
  }

  function renderLogEditor() {
    el.logDate.value = selDate;
    el.logDate.max = todayStr();
    var rec = readLog(selDate);
    var isToday = selDate === todayStr();
    if (document.activeElement !== el.logScreen) {
      el.logScreen.value = rec ? rec.m : (isToday ? totalMin() : '');
    }
    if (document.activeElement !== el.logSaved) el.logSaved.value = rec ? rec.s : '';

    el.dateNote.textContent = isToday ? 'Today' : shortDate(selDate);

    var h = hourlyNet();
    if (!rec) {
      el.logNote.innerHTML = 'No entry for ' + (isToday ? 'today' : shortDate(selDate)) +
        ' yet. Screen time is filled in from the total above; add defended minutes and save.';
      return;
    }
    var txt = hm(rec.m) + ' screen · ' + money(h * rec.m / 60) + ' burned';
    if (rec.s > 0) txt += ' · ' + hm(rec.s) + ' defended · ' + money(h * rec.s / 60) + ' kept';
    txt += '  —  saved';
    el.logNote.innerHTML = txt;
  }

  function saveDay() {
    var m = clamp(Math.round(parseFloat(el.logScreen.value) || 0), 0, MAX_MIN);
    var s = clamp(Math.round(parseFloat(el.logSaved.value) || 0), 0, MAX_MIN);
    if (m === 0 && s === 0) { toast('Add screen or defended minutes first'); return; }
    writeLog(selDate, { m: m, s: s, aw: S.awake });
    var h = hourlyNet();
    renderAll(true);
    toast('Saved ' + shortDate(selDate) + ' · ' + hm(m) + ' burned · ' + hm(s) + ' defended (' + money(h * s / 60) + ')');
  }

  var clearArmed = false, clearTimer = null;
  function clearDay() {
    if (!readLog(selDate)) { toast('No entry on ' + shortDate(selDate)); return; }
    if (!clearArmed) {
      clearArmed = true;
      el.logClear.textContent = 'Tap again to delete';
      el.logClear.classList.add('armed');
      clearTimer = setTimeout(function () {
        clearArmed = false;
        el.logClear.textContent = 'Clear';
        el.logClear.classList.remove('armed');
      }, 3200);
      return;
    }
    clearTimeout(clearTimer);
    clearArmed = false;
    el.logClear.textContent = 'Clear';
    el.logClear.classList.remove('armed');
    lsDel(logKey(selDate));
    renderAll(true);
    toast('Deleted the entry for ' + shortDate(selDate));
  }

  /* ================= calendar ================= */
  function monthStats(y, m) {
    var days = new Date(y, m + 1, 0).getDate();
    var h = hourlyNet();
    var st = { n: 0, burned: 0, saved: 0, mn: 0, sMin: 0, shareSum: 0, shareN: 0, defDays: 0 };
    for (var d = 1; d <= days; d++) {
      var ds = y + '-' + pad(m + 1) + '-' + pad(d);
      var r = readLog(ds);
      if (!r) continue;
      st.n++;
      st.burned += h * r.m / 60;
      st.saved += h * r.s / 60;
      st.mn += r.m;
      st.sMin += r.s;
      if (r.s > 0) st.defDays++;
      if (r.aw) { st.shareSum += (r.m / 60) / r.aw; st.shareN++; }
    }
    return st;
  }

  function renderCalendar() {
    var y = calY, m = calM;
    el.calTitle.textContent = monthName(y, m);
    var first = new Date(y, m, 1);
    var startDow = first.getDay();
    var days = new Date(y, m + 1, 0).getDate();
    var today = todayStr();
    var h = hourlyNet();

    var html = '';
    var dows = ['S', 'M', 'T', 'W', 'T', 'F', 'S'];
    for (var i = 0; i < 7; i++) html += '<span class="dow">' + dows[i] + '</span>';

    for (var b = 0; b < startDow; b++) html += '<button class="cell blank" type="button" tabindex="-1" aria-hidden="true"></button>';

    for (var d = 1; d <= days; d++) {
      var ds = y + '-' + pad(m + 1) + '-' + pad(d);
      var rec = readLog(ds);
      var cls = 'cell';
      if (rec) cls += rec.s > 0 ? ' def' : ' burn';
      if (ds === today) cls += ' today';
      if (ds === selDate) cls += ' sel';
      var title = shortDate(ds);
      if (rec) {
        title += ' · ' + hm(rec.m) + ' · ' + money(h * rec.m / 60) + ' burned';
        if (rec.s > 0) title += ' · ' + hm(rec.s) + ' defended';
      } else {
        title += ' · no entry';
      }
      html += '<button class="' + cls + '" type="button" data-date="' + ds + '" title="' + title + '" aria-label="' + title + '">' +
        '<span class="dnum">' + d + '</span><i class="dot"></i></button>';
    }
    el.calGrid.innerHTML = html;

    var st = monthStats(y, m);
    el.calCount.textContent = st.n + (st.n === 1 ? ' day logged' : ' days logged');
    el.sumBurn.textContent = st.n ? money(st.burned) : '—';
    el.sumSave.textContent = st.n ? money(st.saved) : '—';
    el.sumAvg.textContent = st.n ? hm(st.mn / st.n) : '—';
    el.sumShare.textContent = st.shareN ? pctText(st.shareSum / st.shareN * 100) : '—';
    el.sumNote.textContent = st.n
      ? 'Avg ' + hm(st.sMin / st.n) + ' defended per logged day · valued at ' + money(h, { dec: CUR[S.cur].dec }) + '/h. Tap a day to edit it.'
      : 'Tap a day to log it. Empty months show nothing yet.';
  }

  function jumpMonth(delta) {
    var d = new Date(calY, calM + delta, 1);
    calY = d.getFullYear(); calM = d.getMonth();
    renderCalendar();
  }

  function selectDate(ds, scroll) {
    selDate = ds;
    renderLogEditor();
    renderCalendar();
    if (scroll) {
      try { el.logPanel.scrollIntoView({ behavior: prefersReduce ? 'auto' : 'smooth', block: 'center' }); } catch (e) {}
    }
  }

  function renderStreak() {
    var st = streak();
    var logs = allLogs();
    var h = hourlyNet();
    var totalSaved = 0;
    for (var i = 0; i < logs.length; i++) {
      totalSaved += h * logs[i].s / 60;
    }
    el.streakTag.textContent = 'Streak ' + st + (st === 1 ? ' day' : ' days') + ' · ' +
      logs.length + (logs.length === 1 ? ' entry' : ' entries') + ' · ' + money(totalSaved) + ' kept';
  }

  /* ================= receipt (screen) ================= */
  function kv(k, v, cls) {
    return '<div class="r-kv ' + (cls || '') + '">' +
      '<span class="k">' + k + '</span><span class="lead"></span>' +
      '<span class="v">' + v + '</span></div>';
  }
  function seedOf(R) {
    return (Math.round(R.minutes) * 7919 + Math.round(R.hourly * 100) * 104729) >>> 0;
  }
  function barcodeCode(R) {
    var s = seedOf(R), parts = [];
    for (var i = 0; i < 4; i++) {
      s = (s * 1664525 + 1013904223) >>> 0;
      parts.push(pad(s % 100));
    }
    return parts.join(' ');
  }
  function barcodeSVG(R) {
    var s = seedOf(R), bars = [], x = 0;
    for (var i = 0; i < 58; i++) {
      s = (s * 1103515245 + 12345) >>> 0;
      var w = 1 + (s % 4);
      var gap = 1 + ((s >>> 5) % 3);
      bars.push('<rect x="' + x + '" y="0" width="' + w + '" height="40" fill="currentColor"/>');
      x += w + gap;
    }
    return '<svg viewBox="0 0 ' + x + ' 40" preserveAspectRatio="none" role="img" aria-label="Receipt barcode">' + bars.join('') + '</svg>';
  }

  function renderReceipt(flash) {
    var R = compute(), c = CUR[S.cur];
    var L = [];

    L.push('<div class="r-head">');
    L.push('<h2 class="r-shop">Burn Receipt</h2>');
    L.push('<div class="r-sub">Screen Time · Loss Statement</div>');
    L.push('</div>');

    L.push('<div class="r-meta"><span>NO. ' + receiptNo() + '</span><span>' + longDate() + '</span></div>');
    L.push('<hr class="r-rule">');

    L.push(kv('Hourly (net)', money(R.hourly, { dec: c.dec })));
    L.push(kv('Screen time', clockText(R.minutes)));
    L.push(kv('Awake time', S.awake.toFixed(1) + ' h'));
    L.push(kv('Screen &divide; awake', pctText(R.share * 100)));

    L.push('<hr class="r-rule">');
    L.push(kv('Today&rsquo;s loss', money(R.today, { dec: c.dec }), 'big-line'));
    L.push(kv('30-day projection', money(R.month, { dec: c.dec }), 'sum'));
    L.push(kv('365-day projection', money(R.year, { dec: c.dec }), 'sum'));
    L.push(kv('Days gone / year', fmtDays(R.yearDays) + ' days', 'sum'));

    L.push('<div class="r-sec">Reality check</div>');
    for (var i = 0; i < c.items.length; i++) {
      var it = c.items[i];
      var k = it.name + ' <span class="pr">' + money(it.price, { dec: c.dec }) + '</span>';
      if (it.mode === 'count') L.push(kv(k, countText(R.today / it.price, it.unit)));
      else L.push(kv(k, pctText(R.today / it.price * 100)));
    }

    L.push('<hr class="r-rule">');
    L.push('<div class="r-sec">Where the time went</div>');
    for (var si = 0; si < SPLIT_META.length; si++) {
      var sp = SPLIT_META[si];
      var sm = S.split[sp.key];
      L.push(kv(sp.label, hm(sm) + ' &middot; ' + money(R.perMin * sm, { dec: c.dec })));
    }

    /* One receipt line per hour of screen time, so the bill gets longer
       the more you scrolled (and the feed takes longer to print it). */
    if (R.minutes > 0) {
      L.push('<hr class="r-rule">');
      L.push('<div class="r-sec">Hour ledger &middot; billed by the hour</div>');
      var left = R.minutes;
      var blocks = Math.min(24, Math.ceil(R.minutes / 60));
      for (var hi = 1; hi <= blocks; hi++) {
        var bm = Math.min(60, left);
        left -= bm;
        L.push(kv('Hour ' + pad(hi) + (bm < 60 ? ' <span class="pr">' + hm(bm) + '</span>' : ''),
          money(R.perMin * bm, { dec: c.dec }), 'ledger'));
      }
    }

    L.push('<hr class="r-rule">');
    L.push('<div class="r-sec">With a 57% cut</div>');
    L.push(kv('Back per day', '+' + money(R.saveDay, { dec: c.dec }), 'plus'));
    L.push(kv('Back per year', '+' + money(R.saveYear, { dec: c.dec }), 'plus'));
    L.push(kv('Time back / year', '+' + fmtDays(R.saveDays) + ' days', 'plus'));

    L.push('<div class="r-stamp-wrap"><div class="r-stamp">' + fmtDays(R.yearDays) + ' days<span>gone this year</span></div></div>');

    L.push('<div class="r-bar">' + barcodeSVG(R) + '</div>');
    L.push('<div class="r-code">' + barcodeCode(R) + '</div>');
    L.push('<div class="r-foot"><div class="ty">THANK YOU FOR SCROLLING</div>' +
      '<div class="brandline">* ' + clockText(R.minutes) + ' &times; ' + money(R.hourly, { dec: c.dec }) + '/h</div>' +
      '<div class="via">@minmax10_en · minmax10.com/en</div></div>');

    el.receipt.innerHTML = L.join('');
    if (!printing) paintPrintMeta(false);

    if (flash) {
      el.receipt.classList.remove('r-flash');
      void el.receipt.offsetWidth;
      el.receipt.classList.add('r-flash');
    }
  }

  /* ================= share text ================= */
  function shareText() {
    var R = compute(), c = CUR[S.cur];
    return 'My screen time today: ' + hm(R.minutes) + ' = ' + money(R.today) + ' gone.\n' +
      'At ' + money(R.hourly, { dec: c.dec }) + '/h that is ' + money(R.year) + ' and ' + fmtDays(R.yearDays) + ' days a year.\n' +
      'A 57% cut hands back ' + money(R.saveYear) + ' a year.\n' +
      '@minmax10_en · minmax10.com/en';
  }

  var SHARE_URL = 'https://minmax10.com/en/burn-receipt.html';
  var SHARE_TEXT_TAIL = '\n\nScreen time burn receipt (free, no sign-up):';
  function updateShareLink() {
    var href = 'https://x.com/intent/tweet?text=' +
      encodeURIComponent(shareText() + SHARE_TEXT_TAIL) +
      '&url=' + encodeURIComponent(SHARE_URL) +
      '&via=minmax10_en';
    if (el.xShare) el.xShare.href = href;
    if (el.xShareTail) el.xShareTail.href = href;
  }

  function openShare(show) {
    if (show) {
      el.shareText.textContent = shareText();
      el.sharePanel.hidden = false;
      el.copyBtn.setAttribute('aria-expanded', 'true');
      try {
        var range = document.createRange();
        range.selectNodeContents(el.shareText);
        var sel = window.getSelection();
        sel.removeAllRanges();
        sel.addRange(range);
      } catch (e) {}
    } else {
      el.sharePanel.hidden = true;
      el.copyBtn.setAttribute('aria-expanded', 'false');
    }
  }

  /* ================= thermal printer: feed the bill ================= */
  var printedOnce = false, printing = false, printTimer = null, pendingPrint = null;
  var soundOn = false, audioCtx = null;

  /* paper is a 58 mm roll: a taller bill is a longer strip of paper */
  function billCm() {
    var w = el.receipt.offsetWidth || 400;
    var h = el.receipt.offsetHeight || 0;
    return h / w * PAPER_MM / 10;
  }
  function feedMsFor() {
    var sec = 0.9 + (totalMin() / 60) * 0.36 + billCm() * 0.012;
    return Math.round(clamp(sec, 1.1, 7.5) * 1000);
  }
  function paintPrintMeta(live) {
    if (!el.printMeta) return;
    el.printMeta.textContent = 'Bill ' + billCm().toFixed(1) + ' cm \u00b7 feed ' +
      (feedMsFor() / 1000).toFixed(1) + ' s \u00b7 ' + hm(totalMin()) + ' on screen' + (live ? ' \u00b7 printing' : '');
    el.printMeta.classList.toggle('is-live', !!live);
  }

  /* ---- optional print sound (Web Audio, no files) ---- */
  function ensureAudio() {
    try {
      if (!audioCtx) {
        var C = window.AudioContext || window.webkitAudioContext;
        if (!C) return null;
        audioCtx = new C();
      }
      if (audioCtx.state === 'suspended' && audioCtx.resume) audioCtx.resume();
    } catch (e) { return null; }
    return audioCtx;
  }
  function tone(ctx, at, freq, len, vol) {
    try {
      var o = ctx.createOscillator(), g = ctx.createGain();
      o.type = 'square'; o.frequency.value = freq;
      g.gain.setValueAtTime(0.0001, at);
      g.gain.exponentialRampToValueAtTime(vol, at + 0.008);
      g.gain.exponentialRampToValueAtTime(0.0001, at + len);
      o.connect(g); g.connect(ctx.destination);
      o.start(at); o.stop(at + len + 0.02);
    } catch (e) {}
  }
  function playBlip() {
    var ctx = ensureAudio(); if (!ctx) return;
    try { tone(ctx, ctx.currentTime + 0.01, 1320, 0.07, 0.05); } catch (e) {}
  }
  function playDoneBeep() {
    var ctx = ensureAudio(); if (!ctx) return;
    try {
      var t = ctx.currentTime + 0.02;
      tone(ctx, t, 1760, 0.055, 0.05);
      tone(ctx, t + 0.09, 1760, 0.055, 0.05);
    } catch (e) {}
  }
  function playPrintSound(ms) {
    var ctx = ensureAudio(); if (!ctx) return;
    try {
      var now = ctx.currentTime + 0.01, dur = Math.max(0.3, ms / 1000);
      var len = Math.floor(ctx.sampleRate * 1.1);
      var buf = ctx.createBuffer(1, len, ctx.sampleRate);
      var d = buf.getChannelData(0);
      for (var i = 0; i < len; i++) d[i] = Math.random() * 2 - 1;
      var src = ctx.createBufferSource(); src.buffer = buf; src.loop = true;
      var hp = ctx.createBiquadFilter(); hp.type = 'highpass'; hp.frequency.value = 900;
      var bp = ctx.createBiquadFilter(); bp.type = 'bandpass'; bp.frequency.value = 2300; bp.Q.value = 0.7;
      var buzz = ctx.createGain(); buzz.gain.value = 0.55;
      var lfo = ctx.createOscillator(); lfo.type = 'square'; lfo.frequency.value = 52;
      var lfoAmt = ctx.createGain(); lfoAmt.gain.value = 0.55;
      lfo.connect(lfoAmt); lfoAmt.connect(buzz.gain);
      var master = ctx.createGain();
      master.gain.setValueAtTime(0.0001, now);
      master.gain.exponentialRampToValueAtTime(0.085, now + 0.06);
      master.gain.setValueAtTime(0.085, Math.max(now + 0.07, now + dur - 0.08));
      master.gain.exponentialRampToValueAtTime(0.0001, now + dur);
      src.connect(hp); hp.connect(bp); bp.connect(buzz); buzz.connect(master); master.connect(ctx.destination);
      src.start(now); lfo.start(now);
      var stopAt = now + dur + 0.03;
      src.stop(stopAt); lfo.stop(stopAt);
      src.onended = function () { try { master.disconnect(); } catch (e) {} };
      tone(ctx, stopAt + 0.02, 1760, 0.055, 0.05);
      tone(ctx, stopAt + 0.11, 1760, 0.055, 0.05);
    } catch (e) {}
  }

  /* ---- feed animation ---- */
  function stageHeight() { return el.paperStageInner.offsetHeight; }

  function finishPrint() {
    printing = false;
    el.printer.classList.remove('is-printing');
    el.printer.classList.add('is-printed');
    el.printerState.textContent = 'PRINTED';
    el.paperStage.style.transitionDuration = '0ms';
    el.paperStage.style.height = 'auto';
    if (el.printBtnLbl) el.printBtnLbl.textContent = 'Re-print Bill';
    paintPrintMeta(false);
  }

  function printBill(opts) {
    opts = opts || {};
    if (printing) return false;
    clearTimeout(printTimer);
    printing = true;
    printedOnce = true;
    renderReceipt(false);
    var H = stageHeight();
    var dur = prefersReduce ? 0 : feedMsFor();

    el.printer.classList.remove('is-printed');
    el.printer.classList.add('is-printing');
    el.printerState.textContent = 'PRINTING';
    paintPrintMeta(true);

    el.paperStage.style.transitionDuration = '0ms';
    el.paperStage.style.height = '0px';
    void el.paperStage.offsetHeight;

    if (dur === 0) {
      if (opts.sound && soundOn) playDoneBeep();
      finishPrint();
      return true;
    }
    el.paperStage.style.transitionDuration = dur + 'ms';
    el.paperStage.style.height = H + 'px';
    if (opts.sound && soundOn) playPrintSound(dur);
    printTimer = setTimeout(finishPrint, dur + 90);
    return true;
  }

  function autoPrint() {
    if (printedOnce || printing) return;
    printBill({ sound: false });
  }

  function setSound(on) {
    soundOn = !!on;
    el.soundBtn.setAttribute('aria-pressed', String(soundOn));
    el.soundBtn.textContent = soundOn ? 'SFX ON' : 'SFX OFF';
    if (soundOn) { ensureAudio(); playBlip(); }
    toast(soundOn ? 'Print sound on' : 'Print sound off');
  }

  /* ================= PNG 1080 × 1350 ================= */
  var MONO = '"JetBrains Mono", ui-monospace, monospace';
  var SANS = '"Pretendard", -apple-system, "Segoe UI", sans-serif';
  var PUNCH = '"Black Han Sans", "Pretendard", sans-serif';

  function drawReceipt() {
    var R = compute(), c = CUR[S.cur];
    var cv = el.cv, W = 1080, H = 1350;
    cv.width = W; cv.height = H;
    var x = cv.getContext('2d');

    /* counter */
    x.fillStyle = '#0E0E10';
    x.fillRect(0, 0, W, H);
    var g = x.createRadialGradient(W / 2, -120, 80, W / 2, 120, 1000);
    g.addColorStop(0, 'rgba(255,255,255,.07)');
    g.addColorStop(1, 'rgba(255,255,255,0)');
    x.fillStyle = g;
    x.fillRect(0, 0, W, H);

    var PX = 96, PW = 888, PY = 64, PH = 1222, PAD = 56;
    var CX = PX + PAD, CW = PW - PAD * 2;
    var RX = PX + PW - PAD;

    /* torn paper */
    var tooth = 12;
    var teeth = Math.round(PW / tooth);
    tooth = PW / teeth;
    function paperPath() {
      x.beginPath();
      x.moveTo(PX, PY + 9);
      for (var i = 0; i < teeth; i++) {
        x.lineTo(PX + i * tooth + tooth / 2, PY);
        x.lineTo(PX + (i + 1) * tooth, PY + 9);
      }
      x.lineTo(PX + PW, PY + 9);
      x.lineTo(PX + PW, PY + PH - 9);
      for (var j = teeth; j > 0; j--) {
        x.lineTo(PX + j * tooth - tooth / 2, PY + PH);
        x.lineTo(PX + (j - 1) * tooth, PY + PH - 9);
      }
      x.lineTo(PX, PY + PH - 9);
      x.closePath();
    }

    x.save();
    x.shadowColor = 'rgba(0,0,0,.65)';
    x.shadowBlur = 46;
    x.shadowOffsetY = 20;
    paperPath();
    x.fillStyle = '#F2EDE1';
    x.fill();
    x.restore();

    x.save();
    x.globalAlpha = 0.035;
    x.strokeStyle = '#000';
    x.lineWidth = 1;
    for (var ly = PY + 10; ly < PY + PH - 9; ly += 4) {
      x.beginPath(); x.moveTo(PX + 2, ly); x.lineTo(PX + PW - 2, ly); x.stroke();
    }
    x.restore();

    var ink = '#191814', dim = '#6B6558', rule = '#BDB4A0', stamp = '#B23A26', good = '#1F6B44';

    function txt(s, px, py, opt) {
      opt = opt || {};
      x.font = (opt.weight ? opt.weight + ' ' : '') + (opt.size || 30) + 'px ' + (opt.font || MONO);
      x.fillStyle = opt.color || ink;
      x.textAlign = opt.align || 'left';
      x.textBaseline = 'alphabetic';
      if (opt.spacing) {
        var chars = String(s).split('');
        var total = 0;
        for (var i = 0; i < chars.length; i++) total += x.measureText(chars[i]).width + opt.spacing;
        total -= opt.spacing;
        var startX = opt.align === 'center' ? px - total / 2 : opt.align === 'right' ? px - total : px;
        x.textAlign = 'left';
        var cx = startX;
        for (var k = 0; k < chars.length; k++) {
          x.fillText(chars[k], cx, py);
          cx += x.measureText(chars[k]).width + opt.spacing;
        }
        return;
      }
      x.fillText(String(s), px, py);
    }
    function txtFit(s, px, py, maxW, opt) {
      opt = opt || {};
      var size = opt.size || 30;
      var font = (opt.weight ? opt.weight + ' ' : '');
      while (size > 16) {
        x.font = font + size + 'px ' + (opt.font || MONO);
        if (x.measureText(String(s)).width <= maxW) break;
        size -= 2;
      }
      var o = {};
      for (var key in opt) if (Object.prototype.hasOwnProperty.call(opt, key)) o[key] = opt[key];
      o.size = size;
      txt(s, px, py, o);
    }
    function dashed(y) {
      x.save();
      x.strokeStyle = rule;
      x.lineWidth = 2;
      x.setLineDash([7, 7]);
      x.beginPath(); x.moveTo(CX, y); x.lineTo(RX, y); x.stroke();
      x.restore();
    }

    /* header */
    txt('BURN RECEIPT', W / 2, 152, { size: 64, font: PUNCH, align: 'center' });
    txt('SCREEN TIME · LOSS STATEMENT', W / 2, 196, { size: 20, color: dim, align: 'center', spacing: 4 });
    txt('NO. ' + receiptNo(), CX, 240, { size: 20, color: dim });
    txt(longDate(), RX, 240, { size: 20, color: dim, align: 'right' });
    dashed(262);

    var y = 300;
    function kvline(k, v, o) {
      o = o || {};
      txt(k, CX, y, { size: o.ks || 27, font: SANS, color: o.kc || ink });
      txt(v, RX, y, { size: o.vs || 27, font: MONO, weight: o.w || '500', color: o.vc || ink, align: 'right' });
      y += (o.gap || 32);
    }
    function sec(t) {
      txt(t, CX, y, { size: 19, color: dim, font: MONO, spacing: 3 });
      y += 32;
    }
    function sep() { dashed(y); y += 30; }

    kvline('Hourly (net)', money(R.hourly, { dec: c.dec }));
    kvline('Screen time', clockText(R.minutes));
    kvline('Awake time', S.awake.toFixed(1) + ' h');
    kvline('Screen ÷ awake', pctText(R.share * 100));
    sep();

    txt("TODAY'S LOSS", CX, y + 4, { size: 24, color: dim, font: SANS });
    txtFit(money(R.today, { dec: c.dec }), CX, y + 92, 450, { size: 88, weight: '700', font: MONO, color: stamp });
    y += 128;
    sep();

    kvline('30-day projection', money(R.month, { dec: c.dec }));
    kvline('365-day projection', money(R.year, { dec: c.dec }));
    kvline('Days gone / year', fmtDays(R.yearDays) + ' days');
    sep();

    sec('REALITY CHECK');
    for (var i = 0; i < c.items.length; i++) {
      var it = c.items[i];
      var key = it.name + ' (' + money(it.price, { dec: c.dec }) + ')';
      var val = it.mode === 'count' ? countText(R.today / it.price, it.unit) : pctText(R.today / it.price * 100);
      kvline(key, val, { ks: 26, vs: 26 });
    }
    sep();

    sec('WITH A 57% CUT');
    kvline('Back per day', '+' + money(R.saveDay, { dec: c.dec }), { vc: good, w: '600' });
    kvline('Back per year', '+' + money(R.saveYear, { dec: c.dec }), { vc: good, w: '600' });
    kvline('Time back / year', '+' + fmtDays(R.saveDays) + ' days', { vc: good, w: '600' });
    sep();

    /* stamp beside the headline figure */
    x.save();
    x.translate(RX - 106, 505);
    x.rotate(-7 * Math.PI / 180);
    x.strokeStyle = stamp;
    x.globalAlpha = 0.85;
    x.lineWidth = 4;
    x.strokeRect(-104, -46, 208, 92);
    x.globalAlpha = 0.3;
    x.lineWidth = 2;
    x.strokeRect(-98, -40, 196, 80);
    x.globalAlpha = 0.92;
    x.fillStyle = stamp;
    x.textAlign = 'center';
    x.font = '46px ' + PUNCH;
    x.fillText(fmtDays(R.yearDays), 0, 2);
    x.font = '22px ' + PUNCH;
    x.fillText('DAYS GONE', 0, 34);
    x.restore();

    /* barcode */
    var by = y, bh = 48, bx = CX, bw = CW;
    var sd = seedOf(R), barX = 0, bars = [];
    for (var k2 = 0; k2 < 76; k2++) {
      sd = (sd * 1103515245 + 12345) >>> 0;
      var barW = 1 + (sd % 4);
      var gap = 1 + ((sd >>> 5) % 3);
      bars.push([barX, barW]);
      barX += barW + gap;
    }
    var scale = bw / barX;
    x.fillStyle = ink;
    for (var b = 0; b < bars.length; b++) {
      x.fillRect(bx + bars[b][0] * scale, by, Math.max(1, bars[b][1] * scale), bh);
    }
    txt(barcodeCode(R), PX + PW / 2, by + bh + 30, { size: 20, color: dim, align: 'center', spacing: 5 });

    txt('THANK YOU FOR SCROLLING', PX + PW / 2, by + bh + 66, { size: 19, color: dim, align: 'center', spacing: 4 });
    txt('* ' + clockText(R.minutes) + ' × ' + money(R.hourly, { dec: c.dec }) + '/h', PX + PW / 2, by + bh + 92, { size: 18, color: dim, align: 'center' });
    txt('@minmax10_en · minmax10.com/en', PX + PW / 2, by + bh + 120, { size: 17, color: dim, align: 'center', spacing: 1 });

    return cv.toDataURL('image/png');
  }

  /* ================= toast ================= */
  var toastTimer = null;
  function toast(msg) {
    el.toast.textContent = msg;
    el.toast.classList.add('on');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.toast.classList.remove('on'); }, 2600);
  }

  /* ================= render ================= */
  function renderAll(flash) {
    renderBoard();
    renderSetup();
    renderSplit();
    renderLogEditor();
    renderCalendar();
    renderStreak();
    renderReceipt(flash);
    if (!el.sharePanel.hidden) el.shareText.textContent = shareText();
    updateShareLink();
  }

  /* ================= inputs ================= */
  function roundPay(v) {
    if (S.cur === 'KRW') {
      if (S.basis === 'hourly') return Math.max(100, Math.round(v / 100) * 100);
      return Math.max(10000, Math.round(v / 10000) * 10000);
    }
    if (S.basis === 'hourly') return Math.max(0.5, Math.round(v * 100) / 100);
    if (S.basis === 'monthly') return Math.max(1, Math.round(v / 10) * 10);
    return Math.max(100, Math.round(v / 100) * 100);
  }

  el.curSel.addEventListener('change', function () {
    var next = el.curSel.value;
    if (!CUR[next] || next === S.cur) return;
    var converted = S.pay / FX[S.cur] * FX[next];
    S.cur = next;
    S.pay = roundPay(converted);
    lsSet(KEY.cur, S.cur);
    lsSet(KEY.pay, S.pay);
    renderAll(true);
    toast('Switched to ' + next + '. Amount is an approximate conversion — set your own.');
  });

  el.payNum.addEventListener('input', function () {
    var raw = el.payNum.value;
    var cleaned;
    if (S.basis === 'hourly') {
      cleaned = raw.replace(/[^0-9.]/g, '');
      var parts = cleaned.split('.');
      cleaned = parts.shift();
      if (parts.length) cleaned += '.' + parts.join('').slice(0, 2);
    } else {
      cleaned = raw.replace(/[^0-9]/g, '');
    }
    if (raw !== cleaned) el.payNum.value = cleaned;
    var v = parseFloat(cleaned);
    if (!isFinite(v)) v = 0;
    S.pay = v;
    lsSet(KEY.pay, S.pay);
    renderAll(false);
  });
  el.payNum.addEventListener('blur', function () {
    if (S.pay < 1) S.pay = roundPay(CUR[S.cur].quick[S.basis][0]);
    S.pay = roundPay(S.pay);
    lsSet(KEY.pay, S.pay);
    el.payNum.value = payFmt(S.pay);
    renderAll(false);
  });
  el.payNum.addEventListener('focus', function () { el.payNum.select(); });

  el.taxNum.addEventListener('input', function () {
    var v = parseFloat(el.taxNum.value);
    if (!isFinite(v)) v = 0;
    S.tax = clamp(v, 0, 80);
    lsSet(KEY.tax, S.tax);
    renderAll(false);
  });
  el.taxNum.addEventListener('blur', function () {
    el.taxNum.value = S.tax;
    renderAll(false);
  });

  el.quickRow.addEventListener('click', function (e) {
    var b = e.target.closest ? e.target.closest('[data-quick]') : null;
    if (!b) return;
    S.pay = parseFloat(b.getAttribute('data-quick'));
    lsSet(KEY.pay, S.pay);
    renderAll(true);
  });

  var basisBtns = document.querySelectorAll('.seg button');
  for (var bi = 0; bi < basisBtns.length; bi++) {
    basisBtns[bi].addEventListener('click', function () {
      var next = this.getAttribute('data-basis');
      if (next === S.basis) return;
      var h = hourlyNet();
      var t = clamp(S.tax, 0, 80) / 100;
      S.basis = next;
      if (next === 'hourly') S.pay = h / (1 - t);
      else if (next === 'monthly') S.pay = h * HOURS_YEAR / 12;
      else S.pay = h * HOURS_YEAR / (1 - t);
      S.pay = roundPay(S.pay);
      lsSet(KEY.basis, S.basis);
      lsSet(KEY.pay, S.pay);
      renderAll(true);
    });
  }

  el.awakeRange.addEventListener('input', function () {
    S.awake = parseFloat(el.awakeRange.value);
    lsSet(KEY.awake, S.awake);
    renderAll(false);
  });

  var presetBtns = document.querySelectorAll('.preset');
  for (var p = 0; p < presetBtns.length; p++) {
    presetBtns[p].addEventListener('click', function () {
      var idx = parseInt(this.getAttribute('data-preset'), 10);
      var pre = PRESETS[idx];
      distribute(pre.min, pre.w);
      renderAll(true);
    });
  }

  function distribute(total, w) {
    S.split = splitOf(total, w);
    lsSet(KEY.short, S.split.short);
    lsSet(KEY.video, S.split.video);
    lsSet(KEY.social, S.split.social);
    lsSet(KEY.other, S.split.other);
  }

  function splitOf(total, w) {
    var out = [], sum = 0, i;
    for (i = 0; i < w.length; i++) { out.push(Math.round(total * w[i] / 100)); sum += out[i]; }
    out[3] += total - sum;
    if (out[3] < 0) out[3] = 0;
    return { short: out[0], video: out[1], social: out[2], other: out[3] };
  }

  var splitFields = [['spShort', 'short'], ['spVideo', 'video'], ['spSocial', 'social'], ['spOther', 'other']];
  splitFields.forEach(function (pair) {
    var input = el[pair[0]], key = pair[1];
    input.addEventListener('input', function () {
      var v = parseFloat(input.value);
      if (!isFinite(v) || v < 0) v = 0;
      S.split[key] = clamp(Math.round(v), 0, MAX_MIN);
      lsSet(KEY[key], S.split[key]);
      el.spTotal.textContent = clockText(totalMin());
      renderBoard();
      renderSetup();
      renderReceipt(false);
      renderLogEditor();
      if (!el.sharePanel.hidden) el.shareText.textContent = shareText();
    });
    input.addEventListener('blur', function () {
      input.value = S.split[key];
      renderAll(false);
    });
  });

  /* daily log */
  el.logDate.addEventListener('change', function () {
    var v = el.logDate.value;
    if (!/^\d{4}-\d{2}-\d{2}$/.test(v)) { el.logDate.value = selDate; return; }
    selDate = v;
    var d = parseDate(v);
    calY = d.getFullYear(); calM = d.getMonth();
    renderLogEditor();
    renderCalendar();
  });
  el.logToday.addEventListener('click', function () {
    var t = todayStr();
    selDate = t;
    calY = parseInt(t.slice(0, 4), 10);
    calM = parseInt(t.slice(5, 7), 10) - 1;
    renderLogEditor();
    renderCalendar();
  });
  el.logSave.addEventListener('click', saveDay);
  el.logClear.addEventListener('click', clearDay);
  el.logSaved.addEventListener('keydown', function (e) {
    if (e.key === 'Enter') { e.preventDefault(); saveDay(); }
  });

  el.calPrev.addEventListener('click', function () { jumpMonth(-1); });
  el.calNext.addEventListener('click', function () { jumpMonth(1); });
  el.calJump.addEventListener('click', function () {
    var d = new Date();
    calY = d.getFullYear(); calM = d.getMonth();
    selDate = todayStr();
    renderLogEditor();
    renderCalendar();
  });
  el.calGrid.addEventListener('click', function (e) {
    var b = e.target.closest ? e.target.closest('[data-date]') : null;
    if (!b) return;
    selectDate(b.getAttribute('data-date'), true);
  });

  /* actions */
  el.saveBtn.addEventListener('click', function () {
    var url;
    try {
      url = drawReceipt();
    } catch (e) {
      toast('Could not draw the image');
      return;
    }
    var a = document.createElement('a');
    a.href = url;
    a.download = 'screen-time-burn-receipt.png';
    document.body.appendChild(a);
    a.click();
    setTimeout(function () { document.body.removeChild(a); }, 1500);
    toast('Receipt ready · use the share sheet to save');
  });

  el.printBtn.addEventListener('click', function () {
    if (soundOn) ensureAudio();
    if (printing || pendingPrint) return;
    var r = el.printer.getBoundingClientRect();
    var inView = r.top < window.innerHeight * 0.8 && r.bottom > 60;
    if (inView) { printBill({ sound: soundOn }); return; }
    try { el.printer.scrollIntoView({ behavior: prefersReduce ? 'auto' : 'smooth', block: 'start' }); } catch (e) {}
    pendingPrint = setTimeout(function () {
      pendingPrint = null;
      printBill({ sound: soundOn });
    }, prefersReduce ? 40 : 430);
  });

  el.soundBtn.addEventListener('click', function () { setSound(!soundOn); });

  el.copyBtn.addEventListener('click', function () { openShare(el.sharePanel.hidden); });
  el.shareClose.addEventListener('click', function () { openShare(false); el.copyBtn.focus(); });

  /* ================= clock ================= */
  function paintClock() {
    var d = new Date();
    el.clock.textContent = pad(d.getMonth() + 1) + '.' + pad(d.getDate()) + ' ' + pad(d.getHours()) + ':' + pad(d.getMinutes());
  }

  /* ================= boot ================= */
  migrateV1();
  loadConfig();
  var now = new Date();  selDate = todayStr();
  calY = now.getFullYear();
  calM = now.getMonth();
  shown = compute().today * 0.55;
  paintClock();
  setInterval(paintClock, 20000);
  renderAll(false);
  setTimeout(function () { if (!prefersReduce) animateTo(compute().today); else paintNumber(); }, 60);

  /* feed the bill on open: right away on desktop, when scrolled into view on phones */
  if (window.matchMedia && window.matchMedia('(min-width: 900px)').matches) {
    setTimeout(autoPrint, 700);
  } else if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (entries) {
      for (var i = 0; i < entries.length; i++) {
        if (entries[i].isIntersecting) { io.disconnect(); autoPrint(); return; }
      }
    }, { threshold: 0.3 });
    io.observe(el.printer);
  } else {
    setTimeout(autoPrint, 1400);
  }

  /* hooks for verification */
  window.__burn = {
    state: function () { return S; },
    compute: compute,
    draw: drawReceipt,
    receiptText: function () { return el.receipt.innerText; },
    logs: allLogs,
    monthStats: monthStats,
    selectDate: selectDate,
    save: function (d, m, s) {
      selDate = d; renderLogEditor();
      el.logScreen.value = m; el.logSaved.value = s;
      saveDay();
    },
    setCal: function (y, m) { calY = y; calM = m; renderCalendar(); },
    readLog: readLog,
    print: function (opts) { return printBill(opts); },
    isPrinting: function () { return printing; },
    printed: function () { return printedOnce; },
    billCm: billCm,
    feedMs: feedMsFor
  };
})();
