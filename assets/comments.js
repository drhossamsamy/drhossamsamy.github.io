/* Article comments (Waline). Loads after the page so it never delays first paint. */
(function () {
  var SERVER = 'https://waline-comments.onrender.com';
  var css = '.comments{margin-top:48px;padding-top:28px;border-top:1px solid #e0d8c8}' +
    '.comments h2{font-size:1.2rem;margin:0 0 10px}' +
    '.comments .comments-intro{color:#4f636b;font-size:15px;line-height:1.8;margin:0 0 18px}' +
    '.comments .comments-intro a{color:#a8480a;border-bottom:1px solid rgba(168,72,10,.35)}' +
    '#waline{--waline-font-size:15px}';

  function start() {
    var section = document.getElementById('comments');
    if (!section) return;
    var style = document.createElement('style');
    style.textContent = css;
    document.head.appendChild(style);

    var host = document.createElement('div');
    host.id = 'waline';

    var old = document.getElementById('disqus_thread');
    if (old && old.parentNode) {
      old.parentNode.replaceChild(host, old);
    } else {
      section.appendChild(host);
    }

    var link = document.createElement('link');
    link.rel = 'stylesheet';
    link.href = 'https://unpkg.com/@waline/client@v3/dist/waline.css';
    document.head.appendChild(link);

    var s = document.createElement('script');
    s.type = 'module';
    s.textContent = 'import { init } from "https://unpkg.com/@waline/client@v3/dist/waline.js";' +
      'init({ el: "#waline", serverURL: "' + SERVER + '", lang: "ar", requiredMeta: ["nick"], login: "disable", pageview: false, comment: true });';
    document.head.appendChild(s);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start);
  } else {
    start();
  }
})();
