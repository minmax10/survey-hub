/* RSS 주소 복사 버튼 — 재방문 구독 배너 (2026-12-31)
   CSP 때문에 인라인 스크립트를 쓸 수 없어 외부 파일로 둔다.
   [data-copy-rss] 버튼을 누르면 그 값(없으면 기본 주소)을 클립보드에 넣고
   버튼 글자를 잠시 '복사됨'으로 바꾼다. */
(function () {
  var DEFAULT_URL = 'https://minmax10.com/rss.xml';

  function markDone(button) {
    if (button.getAttribute('data-copied') === '1') return;
    button.setAttribute('data-copied', '1');
    button.setAttribute('data-label', button.textContent);
    button.textContent = '복사됨';
    button.classList.add('is-done');
    window.setTimeout(function () {
      button.textContent = button.getAttribute('data-label') || '주소 복사';
      button.classList.remove('is-done');
      button.setAttribute('data-copied', '0');
    }, 1800);
  }

  function fallbackCopy(value) {
    var area = document.createElement('textarea');
    area.value = value;
    area.setAttribute('readonly', '');
    area.style.position = 'fixed';
    area.style.top = '-1000px';
    area.style.left = '-1000px';
    document.body.appendChild(area);
    area.select();
    var ok = false;
    try {
      ok = document.execCommand('copy');
    } catch (err) {
      ok = false;
    }
    document.body.removeChild(area);
    return ok;
  }

  document.addEventListener('click', function (event) {
    var target = event.target;
    var button = target && target.closest ? target.closest('[data-copy-rss]') : null;
    if (!button) return;
    var value = button.getAttribute('data-copy-rss') || DEFAULT_URL;
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(value).then(
        function () { markDone(button); },
        function () { if (fallbackCopy(value)) markDone(button); }
      );
    } else if (fallbackCopy(value)) {
      markDone(button);
    }
  });
})();
