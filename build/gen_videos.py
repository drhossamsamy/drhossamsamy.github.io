#!/usr/bin/env python3
"""Generate /videos/ and /en/videos/ from the YouTube channel.

Source of truth: the channel's uploads playlist (UU...), which lists every
public video including Shorts, plus the RSS feed for publish dates.

Run from the repo root:  python3 build/gen_videos.py
It rewrites videos/index.html and en/videos/index.html only.
"""
from __future__ import annotations

import html
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

CHANNEL_ID = "UCURRblUB_Vl7buhkZv_O52w"
CHANNEL_URL = f"https://www.youtube.com/channel/{CHANNEL_ID}"
PLAYLIST_URL = f"https://www.youtube.com/playlist?list=UU{CHANNEL_ID[2:]}"
FEED_URL = f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL_ID}"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"

SERIES = [
    ("drugs", "أدوية", "Medicines",
     "شرح دواء واحد في كل فيديو: استخدامه وأهم تحذير، بلغة البيت.",
     "One medicine per clip: what it is used for and the warning that matters, in plain Arabic."),
    ("produce", "فواكه وخضار", "Fruit & vegetables",
     "خضار وفاكهة بتتكلم عن نفسها وتقول فايدتها في دقيقة.",
     "Fruit and vegetables that talk about themselves and their benefit in under a minute."),
    ("store", "مخزن وصيدلة", "Store & pharmacy",
     "كوميديا ومعلومات من شغل المخزن والصيدلية.",
     "Comedy and practical notes from hospital store and pharmacy work."),
    ("other", "فيديوهات أخرى", "Other videos", "", ""),
]

# Series for known videos (kept explicit so a title edit never moves a video).
KNOWN = {
    # medicines
    "oknJWbBT-4A": "drugs", "id4Qw9S6wAQ": "drugs", "eCnD2E4BrSc": "drugs",
    "1l7jP77PDJ4": "drugs", "rFPHpvIh0qA": "drugs", "aCFicYMH2-E": "drugs",
    "OBA8LA2hN9Y": "drugs", "tdZFPCjUJ9Q": "drugs", "8WfeKvg2xkU": "drugs",
    "Er7mhFlAQnA": "drugs", "N1PxqxzaQYU": "drugs", "pLvzhvcs9Ws": "drugs",
    "K1UIPgepxZs": "drugs", "4f4xZ6i62VQ": "drugs", "GT-Nj6vkqVc": "drugs",
    "IRBFr2umi6E": "drugs",
    # fruit & vegetables
    "0oS7V0HN-TM": "produce", "cIC0yx4H-DI": "produce", "bGFcc-OaJ7o": "produce",
    "ueCUfApS7pM": "produce", "O1jPSaw8YgQ": "produce", "ocEOjtrSrww": "produce",
    "0yGGFd4suVg": "produce", "RHuwXEFJXkg": "produce", "VcigxCfhj4M": "produce",
    "opcSDIa8fdE": "produce",
    # store & pharmacy
    "mPaqMjkyhV8": "store", "hcXiz_sVoz0": "store", "NFQl9TGTbbA": "store",
    "8Olark1tU28": "store", "1NmXT9V8gRY": "store", "1GWKncLktl8": "store",
}

# Public videos that are not part of the three series (the 2020 off-topic
# uploads and one live stream). They stay on YouTube but off this page.
EXCLUDE = {
    "_g7DJPSidyU", "wx44kDVcNoo", "g4fO-u5G9E0", "s3rdNFzsjMc",
    "kfXuD7UH8lQ", "XaCQ2NWIHyk", "Ui9aJg1EkGk",
}


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "ar,en"})
    return urllib.request.urlopen(req, timeout=40).read().decode("utf-8", "replace")


def yt_initial_data(page: str) -> dict:
    m = re.search(r"var ytInitialData = (\{.*?\});</script>", page, re.S)
    if not m:
        raise SystemExit("Could not find ytInitialData on the channel page")
    return json.loads(m.group(1))


def collect(node, key, out):
    if isinstance(node, dict):
        if key in node:
            out.append(node[key])
        for v in node.values():
            collect(v, key, out)
    elif isinstance(node, list):
        for v in node:
            collect(v, key, out)


def channel_videos() -> list[tuple[str, str]]:
    data = yt_initial_data(fetch(PLAYLIST_URL))
    lockups = []
    collect(data, "lockupViewModel", lockups)
    videos, seen = [], set()
    for l in lockups:
        vid = l.get("contentId")
        if not vid or vid in seen:
            continue
        title = ""
        try:
            title = l["metadata"]["lockupMetadataViewModel"]["title"]["content"]
        except Exception:
            pass
        if not title:
            continue
        seen.add(vid)
        videos.append((vid, title))
    if not videos:
        raise SystemExit("No videos found in the uploads playlist")
    if len(videos) % 100 == 0:
        print("WARNING: playlist page returned a full 100 videos; a continuation "
              "page may hold more. Extend channel_videos() before relying on the count.",
              file=sys.stderr)
    return videos


def feed_dates() -> dict[str, str]:
    ns = {"a": "http://www.w3.org/2005/Atom", "y": "http://www.youtube.com/xml/schemas/2015"}
    root = ET.fromstring(fetch(FEED_URL).encode("utf-8"))
    out = {}
    for e in root.findall("a:entry", ns):
        vid = e.findtext("y:videoId", namespaces=ns)
        pub = e.findtext("a:published", namespaces=ns)
        if vid and pub:
            out[vid] = pub[:10]
    return out


def classify(vid: str, title: str) -> str | None:
    if vid in EXCLUDE:
        return None
    if vid in KNOWN:
        return KNOWN[vid]
    if "معلومة سريعة" in title:
        return "produce"
    if "المخزن" in title:
        return "store"
    return "drugs"


def ar_num(n: int) -> str:
    return str(n).translate(str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩"))


def card(vid: str, title: str, lang: str) -> str:
    t = html.escape(title, quote=True)
    label = ("تشغيل: " if lang == "ar" else "Play: ") + t
    return f"""        <article class="video-item">
          <button class="video-btn" type="button" data-id="{vid}" aria-label="{label}">
            <img src="https://i.ytimg.com/vi/{vid}/oar2.jpg" alt="" loading="lazy" decoding="async" width="1080" height="1920">
            <span class="play" aria-hidden="true"></span>
          </button>
          <p class="video-title"><a href="https://www.youtube.com/watch?v={vid}" target="_blank" rel="noopener">{t}</a></p>
        </article>"""


PAGE_CSS = """  <style>
    .videos-jump{display:flex;gap:8px;flex-wrap:wrap;margin:22px 0 0}
    .videos-jump a{font-size:14px;padding:6px 14px;border:1px solid var(--line);border-radius:999px;color:var(--muted);background:rgba(255,255,255,.65)}
    .videos-jump a:hover{color:#07332e;border-color:#b9cfc7;background:rgba(14,101,83,.08)}
    .series-block{margin-top:44px}
    .series-block .sec-head{display:flex;align-items:baseline;gap:14px;justify-content:space-between;flex-wrap:wrap}
    .series-count{margin:0;color:var(--muted);font-size:14px}
    .video-grid.cols4{grid-template-columns:repeat(4,minmax(0,1fr))}
    .video-title a{color:inherit}
    .video-title a:hover{color:#0b5647}
    @media (max-width:900px){.video-grid.cols4{grid-template-columns:repeat(3,minmax(0,1fr))}}
    @media (max-width:560px){.video-grid.cols4{grid-template-columns:repeat(2,minmax(0,1fr))}}
  </style>
"""

PLAY_JS = """
/* فيديوهات: تحميل الـembed عند الضغط فقط (nocookie) */
document.querySelectorAll('.video-btn').forEach(function(btn){
  btn.addEventListener('click', function(){
    var id = btn.getAttribute('data-id');
    if (!id || btn.querySelector('iframe')) return;
    var f = document.createElement('iframe');
    f.src = 'https://www.youtube-nocookie.com/embed/' + id + '?autoplay=1&rel=0';
    f.title = btn.getAttribute('aria-label') || 'YouTube video';
    f.setAttribute('allow','accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share');
    f.setAttribute('allowfullscreen','');
    f.loading = 'lazy';
    btn.innerHTML = '';
    btn.appendChild(f);
    btn.classList.add('playing');
  });
});
"""

REVEAL_JS = """(function(){
  var els = document.querySelectorAll('.reveal');
  if (!('IntersectionObserver' in window)) { els.forEach(function(e){e.classList.add('in');}); return; }
  var io = new IntersectionObserver(function(entries){
    entries.forEach(function(en){ if(en.isIntersecting){ en.target.classList.add('in'); io.unobserve(en.target); } });
  }, {rootMargin:'0px 0px -8% 0px', threshold:0.08});
  els.forEach(function(e){ io.observe(e); });
})();
"""


def build_page(lang: str, groups: list[tuple[str, list[tuple[str, str]]]], total: int) -> str:
    ar = lang == "ar"
    prefix = "../" if ar else "../../"
    if ar:
        title = "فيديوهات | د. حسام سامي"
        desc = ("كل فيديوهات د. حسام سامي القصيرة في مكان واحد: شرح أدوية، فواكه وخضار بتتكلم، "
                "ومعلومات وكوميديا من المخزن والصيدلية. تتفرج هنا أو على يوتيوب.")
        h1 = "فيديوهات"
        lead = ("كل المقاطع القصيرة اللي نزلت على القناة، مرتبة بالمجلدات: أدوية، فواكه وخضار، "
                "ومخزن وصيدلة. دوس على أي واحد يتفرج عليه هنا من غير ما تسيب الصفحة.")
        count_line = f"{ar_num(total)} فيديو"
        nav = [("../", "الرئيسية", False), ("../about.html", "نبذة", False),
               ("../#articles", "مقالات", False), ("./", "فيديوهات", True), ("../#contact", "تواصل", False)]
        lang_switch = ('<a class="lang-switch" href="../en/videos/" hreflang="en" lang="en">English</a>')
        cta_title = "قناة د. حسام سامي على يوتيوب"
        cta_text = "فيديوهات جديدة كل فترة عن الأدوية وإدارة المخزون. اشترك عشان يوصلك اللي بينزل."
        cta_btn = "اشترك في القناة"
        footer_extra = ('<a href="../about.html">نبذة</a>\n  '
                        '<a href="../en/videos/" hreflang="en" lang="en">English version</a>')
        brand_href = "../"
        jump = "اقفز لـ"
    else:
        title = "Videos | Dr. Hossam Samy"
        desc = ("Every short video from Dr. Hossam Samy's channel in one place: medicine explainers, "
                "fruit and vegetables that talk, and pharmacy and store videos. Watch here or on YouTube.")
        h1 = "Videos"
        lead = ("Every short clip published on the channel, grouped by series: medicines, fruit and "
                "vegetables, and store and pharmacy. Tap any one to watch it here without leaving the page.")
        count_line = f"{total} videos"
        nav = [("../en/", "Home", False), ("../en/about.html", "About", False),
               ("../en/#articles", "Articles", False), ("./", "Videos", True), ("../en/#contact", "Contact", False)]
        lang_switch = '<a class="lang-switch" href="../../videos/" hreflang="ar" lang="ar">العربية</a>'
        cta_title = "Dr. Hossam Samy on YouTube"
        cta_text = "New short videos on medicines and store management. Subscribe to get the next ones."
        cta_btn = "Subscribe to the channel"
        footer_extra = ('<a href="../en/about.html">About</a>\n  '
                        '<a href="../../" hreflang="ar" lang="ar">النسخة العربية</a>')
        brand_href = "../en/"
        jump = "Jump to"

    canonical = "https://drhossamsamy.github.io/videos/" if ar else "https://drhossamsamy.github.io/en/videos/"
    nav_lines = []
    for href, label, active in nav:
        cls = ' class="active"' if active else ''
        nav_lines.append(f'    <a href="{href}"{cls}>{label}</a>')
    nav_html = "\n".join(nav_lines)
    brand = "حسام سامي" if ar else "Hossam Samy"

    sections = []
    jumps = []
    for key, items in groups:
        meta = next(s for s in SERIES if s[0] == key)
        name = meta[1] if ar else meta[2]
        note = meta[3] if ar else meta[4]
        n = len(items)
        jumps.append(f'<a href="#{key}">{name} ({ar_num(n) if ar else n})</a>')
        cards = "\n".join(card(vid, t, lang) for vid, t in items)
        note_html = f'\n      <p class="sec-note reveal">{note}</p>' if note else ""
        sections.append(f"""  <section class="series-block" id="{key}">
    <div class="sec-head reveal">
      <h2>{name}</h2>
      <p class="series-count">{ar_num(n) if ar else n} {"فيديو" if ar else ("video" if n == 1 else "videos")}</p>
    </div>{note_html}
    <div class="video-grid cols4 reveal">
{cards}
    </div>
  </section>""")

    sections_html = "\n\n".join(sections)
    jumps_html = "\n".join(jumps)

    return f"""<!doctype html>
<html lang="{"ar" if ar else "en"}" dir="{"rtl" if ar else "ltr"}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta name="author" content="{"حسام سامي" if ar else "Hossam Samy"}">
<meta name="robots" content="index, follow">
<meta name="theme-color" content="#0f6b63">
<link rel="canonical" href="{canonical}">
<link rel="alternate" hreflang="ar" href="https://drhossamsamy.github.io/videos/">
<link rel="alternate" hreflang="en" href="https://drhossamsamy.github.io/en/videos/">
<link rel="alternate" hreflang="x-default" href="https://drhossamsamy.github.io/videos/">
<meta property="og:type" content="website">
<meta property="og:locale" content="{"ar_EG" if ar else "en_US"}">
<meta property="og:site_name" content="{"د. حسام سامي" if ar else "Dr. Hossam Samy"}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{canonical}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{prefix}assets/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Arabic:wght@400;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{prefix}assets/style.css">
{PAGE_CSS}<script>document.documentElement.classList.add('js');</script>
<script type="application/ld+json">
{{
  "@context": "https://schema.org",
  "@type": "CollectionPage",
  "name": "{title}",
  "url": "{canonical}",
  "inLanguage": "{lang}",
  "about": "{"فيديوهات قصيرة عن الأدوية وإدارة المخازن" if ar else "Short videos on medicines and store management"}",
  "isPartOf": {{"@type": "WebSite", "url": "https://drhossamsamy.github.io/"}},
  "mainEntity": {{
    "@type": "ItemList",
    "numberOfItems": {total},
    "itemListElement": [
{chr(10).join(f'      {{"@type": "ListItem", "position": {i + 1}, "url": "https://www.youtube.com/watch?v={vid}", "name": {json.dumps(t, ensure_ascii=False)}}}' + ("," if i + 1 < total else "") for i, (vid, t) in enumerate([x for _, items in groups for x in items]))}
    ]
  }}
}}
</script>
</head>
<body class="videos-page">

<div class="bg-art" aria-hidden="true">
  <span class="blob b1"></span>
  <span class="blob b2"></span>
  <span class="blob b3"></span>
</div>

<header class="site-head">
  <a class="brand" href="{brand_href}"><span class="dot"></span>{brand}</a>
  <nav class="site-nav" aria-label="{"أقسام الصفحة" if ar else "Sections"}">
{nav_html}
  </nav>
  {lang_switch}
</header>

<main>

  <section class="hero reveal">
    <p class="eyebrow">{"يوتيوب · توعية دوائية · مخازن" if ar else "YouTube · Medicine awareness · Stores"}</p>
    <h1>{h1}</h1>
    <p class="lead">{lead}</p>
    <ul class="chips-row">
      <li><span class="k"></span>{count_line}</li>
      <li><span class="k"></span>{"٣ سلاسل" if ar else "3 series"}</li>
      <li><span class="k"></span>{"من قناة د. حسام سامي" if ar else "From Dr. Hossam Samy's channel"}</li>
    </ul>
    <nav class="videos-jump reveal" aria-label="{jump}">
{jumps_html}
    </nav>
  </section>

{sections_html}

  <section class="series-block">
    <div class="videos-cta">
      <div class="yt-card reveal">
        <div class="yt-body">
          <div class="yt-badge" aria-hidden="true"></div>
          <div>
            <h3>{cta_title}</h3>
            <p>{cta_text}</p>
          </div>
        </div>
        <div class="yt-actions">
          <a class="btn light" href="{CHANNEL_URL}?sub_confirmation=1">{cta_btn}</a>
        </div>
      </div>
    </div>
  </section>

</main>

<footer>
  <span>© <span id="year">2026</span> {"د. حسام سامي" if ar else "Dr. Hossam Samy"}</span>
  <span class="spacer"></span>
  {footer_extra}
</footer>

<script>
{REVEAL_JS}{PLAY_JS}</script>
</body>
</html>
"""


def main() -> None:
    videos = channel_videos()
    dates = feed_dates()
    groups_map: dict[str, list[tuple[str, str]]] = {k: [] for k, *_ in SERIES}
    for vid, title in videos:
        key = classify(vid, title)
        if key is None:
            continue
        groups_map[key].append((vid, title))
    groups = [(k, groups_map[k]) for k, *_ in SERIES if groups_map[k]]
    total = sum(len(items) for _, items in groups)

    root = Path(__file__).resolve().parent.parent
    changed = []
    for lang, rel in (("ar", "videos/index.html"), ("en", "en/videos/index.html")):
        path = root / rel
        page = build_page(lang, groups, total)
        old = path.read_text(encoding="utf-8") if path.exists() else ""
        if old != page:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(page, encoding="utf-8")
            changed.append(rel)

    print(f"videos: {total} across {len(groups)} series "
          f"({', '.join(f'{k}={len(v)}' for k, v in groups)})")
    print("updated: " + (", ".join(changed) if changed else "nothing (already current)"))
    print("latest six (for the homepage strip):")
    for vid, title in videos[:6]:
        print(f"  {vid}  {title}  {dates.get(vid, '')}")


if __name__ == "__main__":
    main()
