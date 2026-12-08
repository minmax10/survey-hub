/* 임시 진단용: 페이지 로드 중 발생한 CSP 위반을 숨은 div(#cspv)에 기록한다. 검증 후 제거한다. */
(function () {
  try {
    var list = [];
    function render() {
      var host = document.getElementById('cspv');
      if (!host) {
        host = document.createElement('div');
        host.id = 'cspv';
        host.setAttribute('data-csp-watch', '1');
        host.style.display = 'none';
        (document.body || document.documentElement).appendChild(host);
      }
      host.textContent = list.length ? list.join(' ;; ') : 'NONE';
    }
    document.addEventListener('securitypolicyviolation', function (e) {
      list.push([e.violatedDirective, e.blockedURI || '-', e.sourceFile || '-'].join(' | '));
      render();
    });
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', render);
    } else {
      render();
    }
  } catch (err) {}
})();
