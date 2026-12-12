'use strict';
/* Meeting Cost Burn Calculator — all arithmetic in-browser.
   Salary -> hourly divides by 2,080 paid hours (40h x 52wk), stated on page. */
(function () {
  var RATES = { USD: 1, EUR: 0.92, GBP: 0.79, KRW: 1380 };
  var SYMBOL = { USD: '$', EUR: '€', GBP: '£', KRW: '₩' };
  var LOCALE = { USD: 'en-US', EUR: 'en-IE', GBP: 'en-GB', KRW: 'ko-KR' };
  var PAID_HOURS_YEAR = 2080;
  var STORE_KEY = 'meeting_cost_inputs_v1';

  function calc(s) {
    var hourly = s.basis === 'hourly' ? s.pay : s.pay / PAID_HOURS_YEAR;
    var perMinute = s.people * hourly / 60;
    var meeting = perMinute * s.minutes;
    var week = meeting * s.perWeek;
    var year = week * s.weeks;
    return {
      hourly: hourly,
      perMinute: perMinute,
      perSecond: perMinute / 60,
      meeting: meeting,
      week: week,
      month: year / 12,
      year: year,
      personHoursMeeting: s.people * s.minutes / 60,
      personHoursYear: s.people * s.minutes / 60 * s.perWeek * s.weeks,
      halfSaveYear: year / 2
    };
  }
  if (typeof module !== 'undefined' && module.exports) { module.exports = { calc: calc, RATES: RATES }; }
  if (typeof document === 'undefined') return;

  var $ = function (id) { return document.getElementById(id); };
  var state = { cur: 'USD', basis: 'salary', people: 8, pay: 85000, minutes: 60, perWeek: 3, weeks: 48 };
  var last = null;

  try {
    var saved = JSON.parse(localStorage.getItem(STORE_KEY) || 'null');
    if (saved && RATES[saved.cur]) {
      ['cur', 'basis', 'people', 'pay', 'minutes', 'perWeek', 'weeks'].forEach(function (k) {
        if (saved[k] !== undefined && saved[k] !== null) state[k] = saved[k];
      });
    }
  } catch (e) { /* private mode etc. — defaults stand */ }

  var els = {
    people: $('fPeople'), peopleRange: $('fPeopleRange'), pay: $('fPay'),
    minutes: $('fMinutes'), perWeek: $('fPerWeek'), weeks: $('fWeeks')
  };

  function num(v, fallback, min, max) {
    var n = parseFloat(v);
    if (!isFinite(n)) n = fallback;
    return Math.min(max, Math.max(min, n));
  }
  function money(v, decimals) {
    var d = decimals !== undefined ? decimals : (state.cur === 'KRW' ? 0 : (Math.abs(v) >= 1000 ? 0 : 2));
    return new Intl.NumberFormat(LOCALE[state.cur], {
      minimumFractionDigits: d, maximumFractionDigits: d
    }).format(v);
  }
  function plain(v, d) {
    return new Intl.NumberFormat('en-US', { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0 }).format(v);
  }
  function toast(msg) {
    var t = $('toast'); $('toastMsg').textContent = msg;
    t.classList.add('is-on');
    setTimeout(function () { t.classList.remove('is-on'); }, 2600);
  }

  function readInputs() {
    state.people = Math.round(num(els.people.value, 8, 1, 500));
    state.pay = num(els.pay.value, 0, 0, 1e12);
    state.minutes = num(els.minutes.value, 60, 1, 1440);
    state.perWeek = num(els.perWeek.value, 0, 0, 100);
    state.weeks = num(els.weeks.value, 48, 1, 52);
  }

  function render() {
    readInputs();
    var r = calc(state); last = r;
    var sym = SYMBOL[state.cur];
    $('rDate').textContent = new Date().toISOString().slice(0, 10);
    $('stampPerMin').textContent = sym + money(r.perMinute);
    $('oPeople').textContent = plain(state.people);
    $('oHourly').textContent = sym + money(r.hourly);
    $('oLength').textContent = plain(state.minutes) + ' min';
    $('oPersonHours').textContent = plain(r.personHoursMeeting, r.personHoursMeeting % 1 ? 1 : 0) + ' h';
    $('oMeetingMark').textContent = sym; $('oMeeting').textContent = money(r.meeting);
    $('oPerMin').textContent = sym + money(r.perMinute);
    $('oWeekMark').textContent = sym; $('oWeek').textContent = money(r.week);
    $('oMonthMark').textContent = sym; $('oMonth').textContent = money(r.month);
    $('oYearMark').textContent = sym; $('oYear').textContent = money(r.year);
    $('oYearHours').textContent = plain(Math.round(r.personHoursYear)) + ' h';
    $('oHalfSave').textContent = sym + money(r.halfSaveYear);
    $('payMark').textContent = sym;
    $('meterMark').textContent = sym;
    $('payLabel').textContent = state.basis === 'hourly'
      ? 'Average hourly rate, gross' : 'Average annual salary, gross';
    els.peopleRange.value = Math.min(40, state.people);
    document.querySelectorAll('.preset[data-min]').forEach(function (b) {
      var on = parseFloat(b.dataset.min) === state.minutes;
      b.classList.toggle('is-on', on);
    });
    $('srSummary').textContent = 'One meeting costs ' + sym + money(r.meeting) +
      ', ' + sym + money(r.perMinute) + ' per minute, ' + sym + money(r.year) + ' per year.';
    try { localStorage.setItem(STORE_KEY, JSON.stringify(state)); } catch (e) {}
    drawMeter();
  }

  /* inputs */
  [els.people, els.pay, els.minutes, els.perWeek, els.weeks].forEach(function (el) {
    el.addEventListener('input', render);
  });
  els.peopleRange.addEventListener('input', function () { els.people.value = els.peopleRange.value; render(); });
  document.querySelectorAll('.preset[data-min]').forEach(function (b) {
    b.addEventListener('click', function () { els.minutes.value = b.dataset.min; render(); });
  });

  /* currency: convert the entered pay at fixed indicative rates */
  document.querySelectorAll('[data-cur]').forEach(function (b) {
    b.addEventListener('click', function () {
      var next = b.dataset.cur;
      if (next === state.cur) return;
      readInputs();
      state.pay = state.pay / RATES[state.cur] * RATES[next];
      state.cur = next;
      els.pay.value = state.cur === 'KRW' ? Math.round(state.pay) : Math.round(state.pay * 10000) / 10000;
      syncSegs(); render();
    });
  });
  /* basis: salary <-> hourly via 2,080 h */
  document.querySelectorAll('[data-basis]').forEach(function (b) {
    b.addEventListener('click', function () {
      if (b.dataset.basis === state.basis) return;
      readInputs();
      state.pay = b.dataset.basis === 'hourly' ? state.pay / PAID_HOURS_YEAR : state.pay * PAID_HOURS_YEAR;
      state.basis = b.dataset.basis;
      els.pay.value = Math.round(state.pay * 10000) / 10000;
      syncSegs(); render();
    });
  });
  function syncSegs() {
    document.querySelectorAll('[data-cur]').forEach(function (b) {
      var on = b.dataset.cur === state.cur;
      b.classList.toggle('is-on', on); b.setAttribute('aria-pressed', on);
    });
    document.querySelectorAll('[data-basis]').forEach(function (b) {
      var on = b.dataset.basis === state.basis;
      b.classList.toggle('is-on', on); b.setAttribute('aria-pressed', on);
    });
  }

  /* theme */
  document.querySelectorAll('.th-btn').forEach(function (b) {
    b.addEventListener('click', function () {
      document.querySelectorAll('.th-btn').forEach(function (x) {
        var on = x === b; x.classList.toggle('is-on', on); x.setAttribute('aria-pressed', on);
      });
      if (b.dataset.theme === 'system') document.documentElement.removeAttribute('data-theme');
      else document.documentElement.setAttribute('data-theme', b.dataset.theme);
    });
  });

  /* live meter */
  var meter = { running: false, startedAt: 0, elapsedMs: 0, raf: 0 };
  function elapsed() { return meter.elapsedMs + (meter.running ? Date.now() - meter.startedAt : 0); }
  function drawMeter() {
    var ms = elapsed(), sec = Math.floor(ms / 1000);
    var hh = Math.floor(sec / 3600), mm = Math.floor(sec % 3600 / 60), ss = sec % 60;
    var pad = function (n) { return (n < 10 ? '0' : '') + n; };
    $('meterClock').textContent = (hh ? pad(hh) + ':' : '') + pad(mm) + ':' + pad(ss);
    var burned = last ? last.perSecond * ms / 1000 : 0;
    $('meterBurn').textContent = money(burned, state.cur === 'KRW' ? 0 : 2);
  }
  function tick() { drawMeter(); if (meter.running) meter.raf = requestAnimationFrame(tick); }
  $('btnMeter').addEventListener('click', function () {
    if (meter.running) {
      meter.elapsedMs = elapsed(); meter.running = false;
      cancelAnimationFrame(meter.raf);
      this.textContent = 'Resume the meter';
    } else {
      meter.startedAt = Date.now(); meter.running = true;
      this.textContent = 'Pause the meter';
      tick();
    }
    drawMeter();
  });
  $('btnMeterReset').addEventListener('click', function () {
    meter.running = false; meter.elapsedMs = 0;
    cancelAnimationFrame(meter.raf);
    $('btnMeter').textContent = 'Start the meter';
    drawMeter();
  });

  /* receipt PNG 1080x1350 */
  function drawReceipt() {
    var W = 1080, H = 1350;
    var c = document.createElement('canvas'); c.width = W; c.height = H;
    var x = c.getContext('2d'), sym = SYMBOL[state.cur], r = last;
    x.fillStyle = '#f5f1e8'; x.fillRect(0, 0, W, H);
    x.fillStyle = '#fffdf7'; x.fillRect(90, 70, W - 180, H - 140);
    x.strokeStyle = '#ddd4bf'; x.strokeRect(90.5, 70.5, W - 181, H - 141);
    x.fillStyle = '#16140d'; x.textBaseline = 'top';
    x.font = '500 26px "IBM Plex Mono", monospace';
    x.fillText('ANSWERPICK / STATEMENT', 150, 130);
    x.textAlign = 'right'; x.fillText(new Date().toISOString().slice(0, 10), W - 150, 130); x.textAlign = 'left';
    x.strokeStyle = '#c9bea6'; x.beginPath(); x.moveTo(150, 185); x.lineTo(W - 150, 185); x.stroke();
    x.font = '64px "Instrument Serif", Georgia, serif';
    x.fillText('This meeting,', 150, 220);
    x.fillText('itemised.', 150, 295);
    /* stamp */
    x.save(); x.translate(W - 300, 250); x.rotate(-0.15);
    x.strokeStyle = '#a2311c'; x.lineWidth = 4; x.strokeRect(-130, -55, 260, 110);
    x.fillStyle = '#a2311c'; x.textAlign = 'center';
    x.font = '500 44px "IBM Plex Mono", monospace';
    x.fillText(sym + money(r.perMinute), 0, -38);
    x.font = '500 20px "IBM Plex Mono", monospace';
    x.fillText('PER MINUTE', 0, 18); x.restore(); x.textAlign = 'left';
    var rows = [
      ['People in the room', plain(state.people)],
      ['Average pay, per hour', sym + money(r.hourly)],
      ['One meeting', plain(state.minutes) + ' min'],
      ['Person-hours, one meeting', plain(r.personHoursMeeting, r.personHoursMeeting % 1 ? 1 : 0) + ' h']
    ];
    x.font = '30px "IBM Plex Mono", monospace';
    rows.forEach(function (row, i) {
      var y = 430 + i * 56;
      x.fillStyle = '#4f4838'; x.fillText(row[0], 150, y);
      x.fillStyle = '#16140d'; x.textAlign = 'right'; x.fillText(row[1], W - 150, y); x.textAlign = 'left';
    });
    x.fillStyle = '#6f6754'; x.font = '500 24px "IBM Plex Mono", monospace';
    x.fillText('COST OF ONE MEETING', 150, 680);
    x.fillStyle = '#16140d'; x.font = '500 110px "IBM Plex Mono", monospace';
    x.fillText(sym + money(r.meeting), 150, 720);
    x.fillStyle = '#a2311c'; x.font = '30px "IBM Plex Mono", monospace';
    x.fillText(sym + money(r.perMinute) + ' for every minute it runs.', 150, 860);
    x.strokeStyle = '#c9bea6'; x.setLineDash([8, 8]);
    x.beginPath(); x.moveTo(150, 935); x.lineTo(W - 150, 935); x.stroke(); x.setLineDash([]);
    var cadence = [
      ['Per week', sym + money(r.week)], ['Per month', sym + money(r.month)],
      ['Per year', sym + money(r.year)], ['Person-hours / year', plain(Math.round(r.personHoursYear)) + ' h']
    ];
    x.font = '30px "IBM Plex Mono", monospace';
    cadence.forEach(function (row, i) {
      var y = 975 + i * 56;
      x.fillStyle = '#4f4838'; x.fillText(row[0], 150, y);
      x.fillStyle = i === 2 ? '#a2311c' : '#16140d';
      x.textAlign = 'right'; x.fillText(row[1], W - 150, y); x.textAlign = 'left';
    });
    x.fillStyle = '#6f6754'; x.font = '24px "IBM Plex Mono", monospace';
    x.fillText('minmax10.com/en', 150, H - 165);
    x.textAlign = 'right'; x.fillText('Estimates, not advice', W - 150, H - 165); x.textAlign = 'left';
    return c;
  }
  $('btnImage').addEventListener('click', function () {
    drawReceipt().toBlob(function (blob) {
      if (!blob) { toast('Could not draw the receipt.'); return; }
      var a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = 'meeting-cost-receipt.png';
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000);
      toast('Receipt PNG saved.');
    }, 'image/png');
  });
  $('btnCopyPost').addEventListener('click', function () {
    var sym = SYMBOL[state.cur], r = last;
    var text = plain(state.people) + ' people, ' + plain(state.minutes) + ' minutes: this meeting costs ' +
      sym + money(r.meeting) + ' (' + sym + money(r.perMinute) + '/min). At ' + plain(state.perWeek) +
      'x a week that is ' + sym + money(r.year) + ' a year.\nPriced at minmax10.com/en/meeting-cost-calculator.html';
    function done() { toast('Copied for Reddit / X.'); }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(done, function () { toast('Copy blocked by the browser.'); });
    } else toast('Copy blocked by the browser.');
  });

  /* restore saved inputs into the form */
  els.people.value = state.people; els.pay.value = state.pay;
  els.minutes.value = state.minutes; els.perWeek.value = state.perWeek; els.weeks.value = state.weeks;
  syncSegs();
  render();
})();
