/* =============================================================
   ads.js — 구글 애드센스 로더
   -------------------------------------------------------------
   <html data-ads-client="ca-pub-..." data-ads-slot="..."> 값이
   실제 값일 때만 스크립트를 불러오고 광고 슬롯을 초기화합니다.
   값이 플레이스홀더인 동안에는 광고 영역을 DOM에서 제거해
   승인 전 빈 광고칸이 보이지 않게 합니다.
   ============================================================= */
(function () {
  'use strict';

  var SCRIPT_SELECTOR = 'script[src*="adsbygoogle.js"]';
  var CLIENT_PATTERN = /^ca-pub-\d{12,}$/;
  // 슬롯 번호는 0으로 시작하지 않는다. 0000000000 같은 자리표시자는 미설정으로 본다.
  var SLOT_PATTERN = /^[1-9]\d{5,}$/;

  var root = document.documentElement;
  var client = (root.getAttribute('data-ads-client') || '').trim();
  var slot = (root.getAttribute('data-ads-slot') || '').trim();
  var pushed = new WeakSet();

  function isConfigured() {
    return CLIENT_PATTERN.test(client) && SLOT_PATTERN.test(slot);
  }

  function removeAdZones() {
    document.querySelectorAll('[data-ad-zone]').forEach(function (zone) {
      zone.remove();
    });
  }

  function loadScript() {
    if (document.querySelector(SCRIPT_SELECTOR)) return;
    var script = document.createElement('script');
    script.async = true;
    script.crossOrigin = 'anonymous';
    script.src =
      'https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=' +
      encodeURIComponent(client);
    document.head.appendChild(script);
  }

  function prepareSlots() {
    document.querySelectorAll('ins.adsbygoogle').forEach(function (ins) {
      ins.setAttribute('data-ad-client', client);
      ins.setAttribute('data-ad-slot', slot);
    });
  }

  function pushZone(zone) {
    var ins = zone.querySelector('ins.adsbygoogle');
    if (!ins || pushed.has(ins)) return;
    pushed.add(ins);
    (window.adsbygoogle = window.adsbygoogle || []).push({});
  }

  function init() {
    if (!isConfigured()) {
      removeAdZones();
      return;
    }
    prepareSlots();
    loadScript();
    document.querySelectorAll('[data-ad-zone]').forEach(pushZone);
  }

  init();
})();
