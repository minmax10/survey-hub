/* Google Analytics 4 (G-4FF2WR5F5H)
 *
 * 페이지 CSP 가 script-src 에 'unsafe-inline' 을 두지 않으므로 표준 인라인 스니펫을 쓸 수 없다.
 * 각 페이지는 <script async src="https://www.googletagmanager.com/gtag/js?id=G-4FF2WR5F5H"></script>
 * 뒤에 이 파일을 일반 <script> 로 불러 dataLayer 큐를 먼저 채운다(표준 스니펫과 같은 순서).
 */
(function () {
  window.dataLayer = window.dataLayer || [];
  window.gtag = function gtag() {
    window.dataLayer.push(arguments);
  };
  window.gtag('js', new Date());
  window.gtag('config', 'G-4FF2WR5F5H');
})();
