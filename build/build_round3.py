#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json, glob, os, datetime, re

ROOT = '/downloads/hossam-site'
TODAY = datetime.date.today().isoformat()
SITE = 'https://drhossamsamy.github.io'


import re as _re
def _orig_dates():
    m = {}
    try:
        s = open(os.path.join(ROOT, 'sitemap.xml'), encoding='utf-8').read()
        for loc, lm in _re.findall(r'<loc>([^<]+)</loc>\s*<lastmod>([^<]+)</lastmod>', s):
            slug = loc.rsplit('/', 1)[-1].replace('.html', '')
            if slug and slug != 'articles':
                m[slug] = lm
    except FileNotFoundError:
        pass
    return m
ORIG = _orig_dates()
NEW = set(os.environ.get("NEWSLUGS", "").split())

SEED = [
 dict(slug='inventory-count-blind-count', order=100, built=True,
      title='إزاي تعمل جرد مخزن دواء صح: العدّ الأعمى ومطابقة الفروق',
      desc='العدّ العمى، تقسيم الفريق، وتحليل الفروق قبل ما تسجلها كعجز.',
      excerpt='العدّ الأعمى، تقسيم الفريق، وتحليل الفروق قبل ما تسجلها كعجز.', cat='صيدلة ومخزون'),
 dict(slug='reorder-point-consumption', order=99, built=True,
      title='حد الطلب ومعدل الاستهلاك: إزاي تحسبهم صح',
      desc='المعادلة كاملة بمثال: معدل الاستهلاك، فترة التوريد، ومخزون الأمان.',
      excerpt='المعادلة كاملة بمثال: معدل الاستهلاك، فترة التوريد، ومخزون الأمان.', cat='صيدلة ومخزون'),
 dict(slug='stagnant-stock', order=98, built=True,
      title='الرواكد في مخزن الأدوية: إزاي تكتشفها وتقلّلها',
      desc='إزاي تحسب قيمة الرواكد وتقلّلها بترتيب من التحويل للشطب.',
      excerpt='إزاي تحسب قيمة الرواكد وتقلّلها بترتيب من التحويل للشطب.', cat='صيدلة ومخزون'),
 dict(slug='custody-ledger-permits', order=97, built=True,
      title='دفتر العهدة وأذون الصرف والإضافة: تنظيم مستندات المخزن',
      desc='دورة المستند الصح، الترقيم والتوقيعات، والمطابقة الثلاثية.',
      excerpt='دورة المستند الصح، الترقيم والتوقيعات، والمطابقة الثلاثية.', cat='صيدلة ومخزون'),
 dict(slug='unified-procurement-medic', order=96, built=True,
      title='الشراء الموحد (UPA/MedIQ) للمبتدئين',
      desc='المصطلحات ودورة العمل من الاحتياج للرف، وأخطاء المبتدئين.',
      excerpt='المصطلحات ودورة العمل من الاحتياج للرف، وأخطاء المبتدئين.', cat='صيدلة ومخزون'),
]

CATS = [
 ('أدوية', 'adwya'),
 ('أدوية الأورام', 'awram'),
 ('صحة عامة', 'sihha'),
 ('صحة الطفل', 'tefl'),
 ('تحاليل', 'tahlil'),
 ('صيدلة ومخزون', 'makhzan'),
]
CAT_ANCHOR = dict(CATS)
DATE_LABEL = 'ديسمبر ٢٠٢٦'

DISCLAIMER = ('<p class="disclaimer">تنويه: المعلومات في المقال عامة وبهدف التوعية، ومش بديل عن استشارة الطبيب '
              'أو الصيدلي في حالتك الخاصة. الجرعات والقرارات العلاجية بتختلف من شخص لآخر، ومينفعش توقف أو تغيّر '
              'دوا من نفسك.</p>')

HEAD = '''<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-1920247251502629" crossorigin="anonymous"></script>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} | د. حسام سامي</title>
<meta name="description" content="{desc}">
<meta name="author" content="حسام سامي">
<meta name="robots" content="index, follow">
<link rel="canonical" href="{site}/articles/{slug}.html">
<meta property="og:type" content="article">
<meta property="og:locale" content="ar_EG">
<meta property="og:site_name" content="د. حسام سامي">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{site}/articles/{slug}.html">
<meta property="og:image" content="{og_image}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="../assets/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Arabic:wght@400;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="../assets/style.css">
<script>document.documentElement.classList.add('js');</script>
<style>
  .post{{max-width:44em;margin:0 auto}}
  .post h1{{margin-top:34px;font-size:clamp(1.6rem,4.5vw,2.2rem);line-height:1.35}}
  .post .meta{{color:var(--muted);font-size:14px;margin:8px 0 28px}}
  .post p{{margin:0 0 18px}}
  .post h2{{margin:34px 0 10px;font-size:1.15rem}}
  .post ul{{padding-inline-start:22px;color:#3b4d58}}
  .post li{{margin:4px 0}}
  .post strong{{color:var(--ink)}}
  .post .hero{{margin:0 0 26px}}
  .post .hero img{{width:100%;height:auto;display:block;border-radius:14px;box-shadow:0 10px 30px rgba(16,42,56,.10)}}
  .post .hero figcaption{{font-size:12.5px;color:var(--muted);margin-top:8px;line-height:1.6}}
  .post .disclaimer{{margin-top:38px;padding-top:16px;border-top:1px solid var(--line);font-size:14px;color:var(--muted);line-height:1.75}}
  .back{{display:inline-block;margin-top:30px;font-size:15px}}
  .related{{margin-top:44px;padding-top:20px;border-top:1px solid var(--line)}}
  .related h2{{font-size:1rem;margin:0 0 10px}}
  .related ul{{list-style:none;padding:0;margin:0}}
  .related li{{margin:6px 0;font-size:15px}}
</style>
<script type="application/ld+json">
{{
  "@context": "https://schema.org",
  "@type": "Article",
  "headline": {title_json},
  "description": {desc_json},
  "datePublished": "{date}",
  "dateModified": "{date}",
  "inLanguage": "ar",
  "image": {og_image_json},
  "articleSection": {cat_json},
  "author": {{"@type": "Person", "name": "د. حسام سامي", "jobTitle": "صيدلي، مدير إدارة الإمداد بمستشفى التأمين الصحي بالمنيا", "url": "{site}/author/"}},
  "publisher": {{"@type": "Person", "name": "د. حسام سامي"}},
  "mainEntityOfPage": "{site}/articles/{slug}.html"
}}
</script>
</head>
<body>

<header class="site-head">
  <a class="brand" href="../">حسام سامي</a>
  <nav class="site-nav" aria-label="أقسام الصفحة">
    <a href="../index.html">الرئيسية</a>
    <a href="../about.html">نبذة</a>
    <a href="../articles/">مقالات</a>
  </nav>
  <a class="lang-switch" href="../en/" hreflang="en" lang="en">English</a>
</header>

<main class="post">
  <h1>{title}</h1>
  <p class="meta">{date_label} · {cat} · د. حسام سامي</p>
  <p class="meta byline">د. حسام سامي — صيدلي، مدير إدارة الإمداد بمستشفى التأمين الصحي بالمنيا · <a href="../author/">نبذة عن الكاتب</a></p>
  <p class="meta updated">آخر تحديث: {date_label_full}</p>

{body}
{disclaimer}
'''

TAIL = '''
  <a class="back" href="../articles/">→ كل المقالات</a>
{related}

  <section class="comments" id="comments">
    <h2>التعليقات</h2>
    <p class="comments-intro">اكتب تعليقك أو سؤالك هنا، وهتلاقي ردّي في أقرب وقت. لو عندك سؤال شخصي عن حالتك، ابعته على <a href="mailto:thehoss251997@gmail.com">thehoss251997@gmail.com</a>.</p>
    <div id="waline"></div>
    <noscript><p class="comments-intro">التعليقات محتاجة جافاسكريبت شغال في المتصفح. تقدر تبعتلي على الميل: thehoss251997@gmail.com</p></noscript>
  </section>

</main>

<footer>
  <span>© 2026 د. حسام سامي</span>
  <span class="spacer"></span>
  <a href="../">الصفحة الرئيسية</a>
</footer>

  <script src="../assets/comments.js" defer></script>
</body>
</html>
'''


def ar(n):
    return str(n).translate(str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩'))


def load_articles():
    arts = [dict(a, date=ORIG.get(a['slug'], TODAY), date_label=DATE_LABEL) for a in SEED]
    for f in sorted(glob.glob(os.path.join(ROOT, 'build/content/*.json'))):
        d = json.load(open(f, encoding='utf-8'))
        d['date'] = ORIG.get(d['slug'], TODAY)
        d.setdefault('date_label', DATE_LABEL)
        d['built'] = False
        arts.append(d)
    arts.sort(key=lambda a: (-a['order'], a['slug']))
    return arts


def j(v):
    return json.dumps(v, ensure_ascii=False)


def write_article(a, arts):
    rel = [x for x in arts if x['cat'] == a['cat'] and x['slug'] != a['slug']][:3]
    if len(rel) < 3:
        rel += [x for x in arts if x['slug'] != a['slug'] and x not in rel][:3 - len(rel)]
    related = ''
    if rel:
        items = '\n'.join('    <li><a href="%s.html">%s</a></li>' % (x['slug'], x['title']) for x in rel)
        related = '\n  <div class="related">\n    <h2>مقالات قريبة من الموضوع</h2>\n    <ul>\n%s\n    </ul>\n  </div>' % items
    img = a.get('img')
    og_image = '%s/%s' % (SITE, img.lstrip('/')) if img else '%s/assets/og-cover.png' % SITE
    page = HEAD.format(title=a['title'], desc=a['desc'], slug=a['slug'], site=SITE, date=a['date'],
                       date_label=a['date_label'], date_label_full=a.get('date_label_full', '٢٦ ديسمبر ٢٠٢٦'), cat=a['cat'], body=a['body'].strip(),
                       disclaimer=DISCLAIMER, title_json=j(a['title']), desc_json=j(a['desc']),
                       cat_json=j(a['cat']), og_image=og_image, og_image_json=j(og_image))
    page += TAIL.format(related=related)
    open(os.path.join(ROOT, 'articles', a['slug'] + '.html'), 'w', encoding='utf-8').write(page)


def card(a, prefix='articles/'):
    return ('      <li class="reveal">\n'
            '        <a class="card" href="%s%s.html">\n'
            '          <span class="date">%s</span>\n'
            '          <span class="title">%s</span>\n'
            '          <span class="excerpt">%s</span>\n'
            '          <span class="more">اقرأ المقال ←</span>\n'
            '        </a>\n'
            '      </li>' % (prefix, a['slug'], a['date_label'], a['title'], a['excerpt']))


def update_home(arts):
    p = os.path.join(ROOT, 'index.html')
    s = open(p, encoding='utf-8').read()
    newest = arts[:6]
    chips = '\n'.join('      <li><a href="articles/#%s"><span class="k"></span>%s</a></li>' % (CAT_ANCHOR[c], c) for c, _ in CATS)
    block = '''  <section id="articles">
    <div class="sec-head reveal">
      <h2>مقالات</h2>
    </div>
    <p class="sec-note reveal">كل اللي محتاجه عشان مخزنك يشتغل بأرقام مش بتقديرات، ومعلومات دوائية مكتوبة بلغة البيت.</p>

    <ul class="chips-row reveal">
%s
    </ul>

    <ul class="article-list">
%s
    </ul>

    <p class="reveal" style="text-align:center;margin-top:26px"><a class="btn ghost" href="articles/">كل المقالات (%s) <span class="arw">←</span></a></p>
  </section>''' % (chips, '\n'.join(card(a) for a in newest), ar(len(arts)))
    new = re.sub(r'  <section id="articles">.*?\n  </section>', block, s, count=1, flags=re.S)
    if new == s:
        print('home: no change')
    else:
        open(p, 'w', encoding='utf-8').write(new)


def write_archive(arts):
    blocks = []
    for c, anchor in CATS:
        group = [a for a in arts if a['cat'] == c]
        if not group:
            continue
        blocks.append('    <section id="%s" class="cat-block">\n      <h2>%s <span class="count">%s</span></h2>\n      <ul class="article-list">\n%s\n      </ul>\n    </section>'
                      % (anchor, c, ar(len(group)), '\n'.join(card(a, prefix='') for a in group)))
    page = '''<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-1920247251502629" crossorigin="anonymous"></script>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>كل المقالات | د. حسام سامي</title>
<meta name="description" content="كل مقالات د. حسام سامي: أدوية وصحة عامة وصحة الطفل وتحاليل، وصيدلة ومخزون وإمداد طبي.">
<meta name="author" content="حسام سامي">
<meta name="robots" content="index, follow">
<link rel="canonical" href="%s/articles/">
<meta property="og:type" content="website">
<meta property="og:locale" content="ar_EG">
<meta property="og:site_name" content="د. حسام سامي">
<meta property="og:title" content="كل المقالات | د. حسام سامي">
<meta property="og:description" content="كل مقالات د. حسام سامي: أدوية وصحة عامة وصحة الطفل وتحاليل، وصيدلة ومخزون وإمداد طبي.">
<meta property="og:url" content="%s/articles/">
<meta property="og:image" content="%s/assets/og-cover.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="../assets/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Arabic:wght@400;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="../assets/style.css">
<script>document.documentElement.classList.add('js');</script>
<style>
  .archive{{max-width:var(--max);margin:0 auto;padding:0 22px}}
  .archive h1{{margin-top:34px;font-size:clamp(1.6rem,4.5vw,2.2rem)}}
  .archive .lead{{color:var(--muted);margin:6px 0 30px;max-width:40em}}
  .cat-block{{margin:0 0 38px}}
  .cat-block h2{{font-size:1.1rem;margin:0 0 14px;display:flex;align-items:center;gap:10px}}
  .cat-block h2::before{{content:"";width:4px;height:20px;border-radius:2px;background:var(--grad)}}
  .cat-block .count{{font-size:13px;color:var(--muted);font-weight:600;background:#fff;border:1px solid var(--line);border-radius:999px;padding:1px 9px}}
</style>
</head>
<body>

<header class="site-head">
  <a class="brand" href="../">حسام سامي</a>
  <nav class="site-nav" aria-label="أقسام الصفحة">
    <a href="../index.html">الرئيسية</a>
    <a href="../about.html">نبذة</a>
    <a href="./" aria-current="page">مقالات</a>
  </nav>
  <a class="lang-switch" href="../en/" hreflang="en" lang="en">English</a>
</header>

<main class="archive">
  <h1>كل المقالات</h1>
  <p class="lead">%s مقال، مقسّمين على حسب الموضوع: الأدوية، أدوية الأورام والبيولوجيك، الصحة العامة، صحة الطفل، التحاليل، وصيدلة ومخزون وإمداد طبي.</p>
%s
</main>

<footer>
  <span>© 2026 د. حسام سامي</span>
  <span class="spacer"></span>
  <a href="../">الصفحة الرئيسية</a>
</footer>

</body>
</html>
''' % (SITE, SITE, SITE, ar(len(arts)), '\n'.join(blocks))
    open(os.path.join(ROOT, 'articles', 'index.html'), 'w', encoding='utf-8').write(page)


def write_sitemap(arts):
    urls = [('/', '1.0', TODAY), ('/about.html', '0.8', '2026-12-13'), ('/articles/', '0.9', TODAY), ('/en/', '0.7', '2026-12-13'), ('/en/about.html', '0.6', '2026-12-13')]
    urls += [('/articles/%s.html' % a['slug'], '0.8', a['date']) for a in arts]
    body = '\n'.join('  <url>\n    <loc>%s%s</loc>\n    <lastmod>%s</lastmod>\n    <priority>%s</priority>\n  </url>' % (SITE, u, lastmod, p) for u, p, lastmod in urls)
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n%s\n</urlset>\n' % body
    open(os.path.join(ROOT, 'sitemap.xml'), 'w', encoding='utf-8').write(xml)


def ensure_disclaimers():
    n = 0
    for f in glob.glob(os.path.join(ROOT, 'articles', '*.html')):
        if f.endswith('index.html') or f.endswith('article-template.html'):
            continue
        s = open(f, encoding='utf-8').read()
        if 'class="disclaimer"' in s:
            continue
        if '<a class="back"' in s:
            s = s.replace('  <a class="back"', '  ' + DISCLAIMER + '\n  <a class="back"', 1)
            open(f, 'w', encoding='utf-8').write(s)
            n += 1
    return n


def fix_archive_reveal():
    """The archive page ships .reveal cards but no observer script, so they stay invisible."""
    p = os.path.join(ROOT, 'articles', 'index.html')
    s = open(p, encoding='utf-8').read()
    if 'IntersectionObserver' in s:
        return
    js = ("<script>\n(function(){\n"
          "  var els = document.querySelectorAll('.reveal');\n"
          "  if (!('IntersectionObserver' in window)) { els.forEach(function(e){e.classList.add('in');}); return; }\n"
          "  var io = new IntersectionObserver(function(entries){\n"
          "    entries.forEach(function(en){ if(en.isIntersecting){ en.target.classList.add('in'); io.unobserve(en.target); } });\n"
          "  }, {rootMargin:'0px 0px -8% 0px', threshold:0.08});\n"
          "  els.forEach(function(e){ io.observe(e); });\n"
          "})();\n</script>\n")
    s = s.replace('</body>', js + '</body>', 1)
    open(p, 'w', encoding='utf-8').write(s)


def main():
    arts = load_articles()
    for a in arts:
        if a['slug'] in NEW:
            write_article(a, arts)
    update_home(arts)
    write_archive(arts)
    fix_archive_reveal()
    write_sitemap(arts)
    fixed = ensure_disclaimers()
    print('articles total:', len(arts), '| generated pages:', sum(1 for a in arts if not a.get('built')),
          '| disclaimers added to old pages:', fixed)


if __name__ == '__main__':
    main()
