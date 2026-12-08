/* 임시 진단용: 페이지 로드 중 발생한 CSP 위반을 sessionStorage에 기록한다. 검증 후 제거한다. */
(function () {
  try {
    var store = window.sessionStorage;
    store.removeItem('cspv');
    document.addEventListener('securitypolicyviolation', function (e) {
      var list = [];
      try { list = JSON.parse(store.getItem('cspv') || '[]'); } catch (err) { list = []; }
      list.push([e.violatedDirective, e.blockedURI || '-', e.sourceFile || '-'].join(' | '));
      store.setItem('cspv', JSON.stringify(list));
    });
  } catch (err) {}
})();
