/* =============================================================
   comments.js — 앤서픽 매거진 댓글 (Cloudflare Worker + D1 + Turnstile)
   · 모든 사용자 입력은 textContent 로만 그립니다 (innerHTML 사용 없음).
   · API: 같은 도메인의 /api/comments
   ============================================================= */
(function () {
  'use strict';

  var section = document.getElementById('comments');
  if (!section) return;

  var slug = section.getAttribute('data-slug') || '';
  var sitekey = section.getAttribute('data-turnstile-sitekey') || '';
  var API = '/api/comments';
  var MAX = { nickname: 20, content: 1000, password: 20 };
  var MIN = { nickname: 1, content: 2, password: 4 };

  var form = section.querySelector('.comment-form');
  var listEl = section.querySelector('[data-list]');
  var emptyEl = section.querySelector('[data-empty]');
  var countEl = section.querySelector('[data-count]');
  var statusEl = section.querySelector('[data-status]');
  var submitBtn = form ? form.querySelector('.comment-submit') : null;
  var nickEl = form ? form.querySelector('#comment-nick') : null;
  var passEl = form ? form.querySelector('#comment-pass') : null;
  var bodyEl = form ? form.querySelector('#comment-body') : null;
  var turnstileEl = section.querySelector('[data-turnstile]');

  var token = '';
  var widgetId = null;
  var busy = false;

  /* ---------- 작은 도우미 ---------- */

  function charLen(str) {
    return Array.from(str).length;
  }

  function setStatus(message, kind) {
    if (!statusEl) return;
    statusEl.textContent = message || '';
    statusEl.className = 'comment-status' + (kind ? ' is-' + kind : '');
    statusEl.hidden = !message;
  }

  function pad(n) {
    return n < 10 ? '0' + n : String(n);
  }

  /* 한국 시간 기준. 오늘이면 시:분, 올해면 월.일 시:분, 그 전이면 연.월.일 */
  function formatTime(iso) {
    var d = new Date(iso);
    if (isNaN(d.getTime())) return '';
    var now = new Date();
    var kst = new Date(d.getTime() + 9 * 3600 * 1000);
    var kstNow = new Date(now.getTime() + 9 * 3600 * 1000);
    var hm = pad(kst.getUTCHours()) + ':' + pad(kst.getUTCMinutes());
    if (
      kst.getUTCFullYear() === kstNow.getUTCFullYear() &&
      kst.getUTCMonth() === kstNow.getUTCMonth() &&
      kst.getUTCDate() === kstNow.getUTCDate()
    ) {
      return '오늘 ' + hm;
    }
    var md = pad(kst.getUTCMonth() + 1) + '.' + pad(kst.getUTCDate());
    if (kst.getUTCFullYear() === kstNow.getUTCFullYear()) return md + ' ' + hm;
    return kst.getUTCFullYear() + '.' + md;
  }

  /* ---------- 목록 ---------- */

  function buildComment(item, index) {
    var li = document.createElement('li');
    li.className = 'comment';
    li.setAttribute('data-id', String(item.id));

    var head = document.createElement('div');
    head.className = 'comment-meta';

    var who = document.createElement('span');
    who.className = 'comment-name';
    who.textContent = item.nickname;

    var no = document.createElement('span');
    no.className = 'comment-no';
    no.textContent = '#' + (index + 1);

    var time = document.createElement('time');
    time.className = 'comment-time';
    time.setAttribute('datetime', item.created_at || '');
    time.textContent = formatTime(item.created_at);

    var del = document.createElement('button');
    del.type = 'button';
    del.className = 'comment-del';
    del.textContent = '삭제';
    del.setAttribute('aria-label', item.nickname + ' 님의 댓글 삭제');
    del.addEventListener('click', function () {
      openDelete(li, item);
    });

    head.appendChild(who);
    head.appendChild(no);
    head.appendChild(time);
    head.appendChild(del);

    var text = document.createElement('p');
    text.className = 'comment-body';
    text.textContent = item.content;

    li.appendChild(head);
    li.appendChild(text);
    return li;
  }

  function renderList(items) {
    if (!listEl) return;
    listEl.textContent = '';
    items.forEach(function (item, i) {
      listEl.appendChild(buildComment(item, i));
    });
    if (emptyEl) emptyEl.hidden = items.length !== 0;
    if (countEl) {
      countEl.textContent = items.length ? String(items.length) : '';
      countEl.hidden = items.length === 0;
    }
  }

  function updateCount() {
    if (!listEl) return;
    var n = listEl.querySelectorAll('.comment').length;
    if (countEl) {
      countEl.textContent = n ? String(n) : '';
      countEl.hidden = n === 0;
    }
    if (emptyEl) emptyEl.hidden = n !== 0;
  }

  function loadComments() {
    return fetch(API + '?slug=' + encodeURIComponent(slug), {
      headers: { accept: 'application/json' },
      cache: 'no-store',
    })
      .then(function (res) {
        return res.json().catch(function () {
          return null;
        });
      })
      .then(function (data) {
        if (!data || !data.ok || !Array.isArray(data.comments)) {
          throw new Error('load');
        }
        renderList(data.comments);
      })
      .catch(function () {
        setStatus('댓글을 불러오지 못했습니다. 잠시 뒤 새로고침해 주세요.', 'error');
      });
  }

  /* ---------- 삭제 ---------- */

  function closeDelete(li) {
    var box = li.querySelector('.comment-delbox');
    if (box) box.remove();
  }

  function openDelete(li, item) {
    Array.prototype.forEach.call(listEl.querySelectorAll('.comment-delbox'), function (box) {
      box.parentNode.removeChild(box);
    });

    var box = document.createElement('div');
    box.className = 'comment-delbox';

    var label = document.createElement('label');
    label.className = 'comment-delbox-label';
    label.textContent = '삭제하려면 댓글 쓸 때 정한 비밀번호를 넣어 주세요.';
    label.setAttribute('for', 'comment-del-' + item.id);

    var input = document.createElement('input');
    input.type = 'password';
    input.id = 'comment-del-' + item.id;
    input.className = 'comment-delbox-input';
    input.maxLength = MAX.password;
    input.autocomplete = 'off';
    input.placeholder = '비밀번호';

    var ok = document.createElement('button');
    ok.type = 'button';
    ok.className = 'comment-delbox-ok';
    ok.textContent = '삭제';

    var cancel = document.createElement('button');
    cancel.type = 'button';
    cancel.className = 'comment-delbox-cancel';
    cancel.textContent = '취소';

    var note = document.createElement('p');
    note.className = 'comment-delbox-note';
    note.setAttribute('role', 'status');
    note.setAttribute('aria-live', 'polite');

    var row = document.createElement('div');
    row.className = 'comment-delbox-row';
    row.appendChild(input);
    row.appendChild(ok);
    row.appendChild(cancel);

    box.appendChild(label);
    box.appendChild(row);
    box.appendChild(note);
    li.appendChild(box);
    input.focus();

    cancel.addEventListener('click', function () {
      box.remove();
    });

    function attempt() {
      var pw = input.value;
      if (charLen(pw) < MIN.password) {
        note.textContent = '비밀번호는 4자 이상입니다.';
        input.focus();
        return;
      }
      ok.disabled = true;
      ok.textContent = '삭제 중';
      fetch(API, {
        method: 'DELETE',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ id: item.id, slug: slug, password: pw }),
      })
        .then(function (res) {
          return res.json().catch(function () {
            return null;
          });
        })
        .then(function (data) {
          if (data && data.ok) {
            li.remove();
            updateCount();
            setStatus('댓글을 삭제했습니다.', 'ok');
            return;
          }
          var msg = (data && data.message) || '삭제하지 못했습니다.';
          note.textContent = msg;
          ok.disabled = false;
          ok.textContent = '삭제';
        })
        .catch(function () {
          note.textContent = '삭제하지 못했습니다. 잠시 뒤 다시 시도해 주세요.';
          ok.disabled = false;
          ok.textContent = '삭제';
        });
    }

    ok.addEventListener('click', attempt);
    input.addEventListener('keydown', function (e) {
      if (e.key === 'Enter') {
        e.preventDefault();
        attempt();
      }
      if (e.key === 'Escape') box.remove();
    });
  }

  /* ---------- Turnstile ---------- */

  function resetTurnstile() {
    token = '';
    if (widgetId !== null && window.turnstile) {
      try {
        window.turnstile.reset(widgetId);
      } catch (err) {
        /* 무시 */
      }
    }
  }

  function mountTurnstile(tries) {
    if (!turnstileEl || !sitekey) return;
    if (window.turnstile && typeof window.turnstile.render === 'function') {
      try {
        widgetId = window.turnstile.render(turnstileEl, {
          sitekey: sitekey,
          theme: 'auto',
          language: 'ko',
          size: 'flexible',
          callback: function (t) {
            token = t;
          },
          'expired-callback': function () {
            token = '';
          },
          'error-callback': function () {
            token = '';
            setStatus('사람 확인을 불러오지 못했습니다. 새로고침 후 다시 시도해 주세요.', 'error');
          },
        });
      } catch (err) {
        setStatus('사람 확인을 불러오지 못했습니다. 새로고침 후 다시 시도해 주세요.', 'error');
      }
      return;
    }
    if ((tries || 0) > 40) {
      setStatus('사람 확인을 불러오지 못했습니다. 네트워크를 확인한 뒤 새로고침해 주세요.', 'error');
      return;
    }
    window.setTimeout(function () {
      mountTurnstile((tries || 0) + 1);
    }, 250);
  }

  /* ---------- 등록 ---------- */

  function validate() {
    var nickname = nickEl ? nickEl.value.trim() : '';
    var password = passEl ? passEl.value : '';
    var content = bodyEl ? bodyEl.value.trim() : '';

    if (charLen(nickname) < MIN.nickname || charLen(nickname) > MAX.nickname) {
      setStatus('이름은 1~20자로 적어 주세요.', 'error');
      if (nickEl) nickEl.focus();
      return null;
    }
    if (charLen(password) < MIN.password || charLen(password) > MAX.password) {
      setStatus('비밀번호는 4~20자로 정해 주세요. 댓글을 지울 때 씁니다.', 'error');
      if (passEl) passEl.focus();
      return null;
    }
    if (charLen(content) < MIN.content) {
      setStatus('댓글은 두 글자 이상 적어 주세요.', 'error');
      if (bodyEl) bodyEl.focus();
      return null;
    }
    if (charLen(content) > MAX.content) {
      setStatus('댓글은 1000자까지 쓸 수 있습니다.', 'error');
      if (bodyEl) bodyEl.focus();
      return null;
    }
    if (!token) {
      setStatus('아래 사람 확인을 먼저 마쳐 주세요.', 'error');
      return null;
    }
    return { slug: slug, nickname: nickname, password: password, content: content, turnstileToken: token };
  }

  function submitComment(event) {
    event.preventDefault();
    if (busy) return;
    var payload = validate();
    if (!payload) return;

    busy = true;
    if (submitBtn) {
      submitBtn.disabled = true;
      submitBtn.classList.add('is-busy');
    }
    setStatus('남기는 중…', 'info');

    fetch(API, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify(payload),
    })
      .then(function (res) {
        return res.json().catch(function () {
          return null;
        });
      })
      .then(function (data) {
        if (!data || !data.ok) {
          var msg = (data && data.message) || '댓글을 남기지 못했습니다. 잠시 뒤 다시 시도해 주세요.';
          if (data && data.code === 'turnstile_failed') {
            resetTurnstile();
          }
          setStatus(msg, 'error');
          return;
        }
        try {
          window.localStorage.setItem('answerpick.comment.nickname', payload.nickname);
        } catch (err) {
          /* 저장 못 해도 괜찮다 */
        }
        if (bodyEl) bodyEl.value = '';
        if (passEl) passEl.value = '';
        resetTurnstile();
        setStatus('댓글을 남겼습니다.', 'ok');
        return loadComments().then(function () {
          var last = listEl ? listEl.lastElementChild : null;
          if (last && last.scrollIntoView) last.scrollIntoView({ block: 'nearest' });
        });
      })
      .catch(function () {
        setStatus('댓글을 남기지 못했습니다. 네트워크를 확인해 주세요.', 'error');
      })
      .then(function () {
        busy = false;
        if (submitBtn) {
          submitBtn.disabled = false;
          submitBtn.classList.remove('is-busy');
        }
      });
  }

  /* ---------- 시작 ---------- */

  if (nickEl) {
    try {
      var saved = window.localStorage.getItem('answerpick.comment.nickname');
      if (saved && !nickEl.value) nickEl.value = saved.slice(0, MAX.nickname);
    } catch (err) {
      /* 무시 */
    }
  }

  if (bodyEl) {
    var counter = section.querySelector('[data-counter]');
    if (counter) {
      var updateCounter = function () {
        counter.textContent = charLen(bodyEl.value) + ' / ' + MAX.content;
      };
      bodyEl.addEventListener('input', updateCounter);
      updateCounter();
    }
  }

  if (form) form.addEventListener('submit', submitComment);
  loadComments();
  mountTurnstile(0);
})();
