/* Article comments (EchoThread). Loads after the page so it never delays first paint. */
(function () {
  var SHORTNAME = 'drhossamsamy-github-io';
  var API_KEY = 'Pbnqx39fRjWRyqRcIT02w3IrGle2npsqIv9EQx0frVY';
  var css = '.comments{margin-top:48px;padding-top:28px;border-top:1px solid #e0d8c8}' +
    '.comments h2{font-size:1.2rem;margin:0 0 10px}' +
    '.comments .comments-intro{color:#4f636b;font-size:15px;line-height:1.8;margin:0 0 18px}' +
    '.comments .comments-intro a{color:#a8480a;border-bottom:1px solid rgba(168,72,10,.35)}';

  function start() {
    var section = document.getElementById('comments');
    if (!section) return;
    var style = document.createElement('style');
    style.textContent = css;
    document.head.appendChild(style);

    var host = document.createElement('div');
    host.id = 'echothread';
    host.setAttribute('data-shortname', SHORTNAME);
    host.setAttribute('data-api-key', API_KEY);

    var old = document.getElementById('disqus_thread');
    if (old && old.parentNode) {
      old.parentNode.replaceChild(host, old);
    } else {
      section.appendChild(host);
    }

    var s = document.createElement('script');
    s.src = 'https://cdn.echothread.io/widget.js';
    s.async = true;
    (document.head || document.body).appendChild(s);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start);
  } else {
    start();
  }
})();
