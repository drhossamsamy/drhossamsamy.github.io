/* Comments (Disqus) — loads only when the reader is about to see the comments,
   or 2.5s after the page settles, so it never delays first paint. */
(function () {
  var loaded = false;
  function load() {
    if (loaded) return;
    loaded = true;
    var c = document.querySelector('link[rel="canonical"]');
    var url = c ? c.href : location.href;
    var ident = c ? c.getAttribute('href') : location.pathname;
    window.disqus_config = function () {
      this.page.url = url;
      this.page.identifier = ident;
    };
    var s = document.createElement('script');
    s.src = 'https://drhossamsamy.disqus.com/embed.js';
    s.async = true;
    s.setAttribute('data-timestamp', +new Date());
    (document.head || document.body).appendChild(s);
  }
  var t = setTimeout(load, 2500);
  function kick() { clearTimeout(t); load(); }
  window.addEventListener('scroll', kick, { once: true, passive: true });
  window.addEventListener('touchstart', kick, { once: true, passive: true });
  if (!document.getElementById('disqus_thread')) load();
})();
