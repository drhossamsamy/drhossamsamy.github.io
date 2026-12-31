#!/usr/bin/env python3
"""Generate the channel's video listings and watch pages, and keep the homepage strip/counts and sitemap entries in sync.

Source of truth: the uploads playlist for all public videos, plus channel RSS
for newest-first homepage order, exact titles, publish dates and descriptions.
Durations and thumbnail variants come from build/videos-meta.json, refreshed
from yt-dlp when it is installed.

Run from the repo root:  python3 build/gen_videos.py
It rewrites both video listings, each watch page, the video sitemap and metadata
cache, and ensures both listings stay present in sitemap.xml.

Each listing carries VideoObject structured data built from channel metadata.
Videos with missing dates or descriptions stay listed but are omitted from
structured data rather than emitting incomplete objects.
"""
from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

CHANNEL_ID = "UCURRblUB_Vl7buhkZv_O52w"
CHANNEL_URL = f"https://www.youtube.com/channel/{CHANNEL_ID}"
PLAYLIST_URL = f"https://www.youtube.com/playlist?list=UU{CHANNEL_ID[2:]}"
FEED_URL = f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL_ID}"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
META_FILE = "build/videos-meta.json"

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


def feed_meta() -> dict[str, dict]:
    """The 15 newest uploads in RSS order, with title, date and description."""
    ns = {"a": "http://www.w3.org/2005/Atom",
          "y": "http://www.youtube.com/xml/schemas/2015",
          "media": "http://search.yahoo.com/mrss/"}
    root = ET.fromstring(fetch(FEED_URL).encode("utf-8"))
    # Keep insertion order: the RSS feed is newest first, which drives the home strips.
    out = {}
    for e in root.findall("a:entry", ns):
        vid = e.findtext("y:videoId", namespaces=ns)
        if not vid:
            continue
        title = e.findtext("a:title", namespaces=ns)
        pub = e.findtext("a:published", namespaces=ns)
        desc = e.findtext("media:group/media:description", namespaces=ns)
        entry = {}
        if title:
            entry["title"] = title.strip()
        if pub:
            entry["date"] = pub
        if desc:
            entry["description"] = desc
        if entry:
            out[vid] = entry
    return out


def iso_utc(value: str) -> str:
    """One timezone for every uploadDate: the same instant, written in UTC."""
    try:
        return datetime.fromisoformat(value).astimezone(timezone.utc).isoformat()
    except (TypeError, ValueError):
        return value


def load_meta(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"warning: {path} unreadable ({exc}); starting a fresh cache", file=sys.stderr)
        return {}
    videos = data.get("videos")
    return videos if isinstance(videos, dict) else {}


def save_meta(path: Path, meta: dict[str, dict]) -> bool:
    payload = {
        "note": ("YouTube metadata cache for build/gen_videos.py. Dates and descriptions "
                 "are refreshed from the channel RSS feed; durations from yt-dlp when it is "
                 "installed; thumb records which thumbnail file exists. Descriptions must "
                 "match the video, so do not hand-edit them."),
        "videos": {k: meta[k] for k in sorted(meta)},
    }
    text = json.dumps(payload, ensure_ascii=False, indent=1) + "\n"
    if path.exists() and path.read_text(encoding="utf-8") == text:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return True


def ytdlp_durations() -> dict[str, int]:
    """Durations for the whole uploads playlist in one yt-dlp call, when it is installed."""
    exe = shutil.which("yt-dlp")
    if not exe:
        print("note: yt-dlp not installed; durations come from build/videos-meta.json", file=sys.stderr)
        return {}
    try:
        proc = subprocess.run([exe, "--flat-playlist", "-J", PLAYLIST_URL],
                              capture_output=True, text=True, timeout=240)
        data = json.loads(proc.stdout or "{}")
    except Exception as exc:
        print(f"note: yt-dlp duration refresh skipped ({exc})", file=sys.stderr)
        return {}
    out = {}
    for e in data.get("entries") or []:
        if e.get("id") and e.get("duration"):
            try:
                out[e["id"]] = int(e["duration"])
            except (TypeError, ValueError):
                pass
    return out


def pick_thumb(vid: str) -> str:
    """The best thumbnail file that actually exists for this video."""
    for name in ("maxresdefault", "hqdefault"):
        url = f"https://i.ytimg.com/vi/{vid}/{name}.jpg"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=20) as resp:
                if resp.status == 200 and resp.read(1):
                    return name
        except Exception:
            continue
    return "hqdefault"


def iso_duration(seconds: int) -> str:
    m, s = divmod(max(int(seconds), 0), 60)
    h, m = divmod(m, 60)
    out = "PT"
    if h:
        out += f"{h}H"
    if m:
        out += f"{m}M"
    if s or out == "PT":
        out += f"{s}S"
    return out


def clean_desc(text: str, limit: int = 300) -> str:
    """The video's own description, first paragraph, no links, cut at a sentence end."""
    t = re.split(r"\n\s*\n", (text or "").strip())[0]
    t = re.sub(r"https?://\S+", "", t)
    t = re.sub(r"\s+", " ", t).strip(" -\u2013\u2014\u060c,")
    if len(t) <= limit:
        return t
    cut = t[:limit]
    end = max(cut.rfind("."), cut.rfind("\u061f"), cut.rfind("!"))
    if end >= limit * 0.5:
        return cut[:end + 1].strip()
    space = cut.rfind(" ")
    return (cut[:space] if space > limit * 0.6 else cut).rstrip(" \u060c,;:")


def video_object(vid: str, title: str, entry: dict, ar: bool) -> dict | None:
    """One VideoObject, or None when the metadata Google requires is not available."""
    date = (entry.get("date") or "").strip()
    desc = clean_desc(entry.get("description") or "")
    if not date or not desc:
        return None
    thumb = entry.get("thumb") or "hqdefault"
    thumbs = [f"https://i.ytimg.com/vi/{vid}/{thumb}.jpg"]
    if thumb != "oar2":
        thumbs.append(f"https://i.ytimg.com/vi/{vid}/oar2.jpg")
    vo = {
        "@type": "VideoObject",
        "name": title,
        "description": desc,
        "thumbnailUrl": thumbs,
        "uploadDate": date,
        "embedUrl": f"https://www.youtube-nocookie.com/embed/{vid}",
        "url": f"https://www.youtube.com/watch?v={vid}",
        "inLanguage": "ar",
        "creator": {
            "@type": "Person",
            "name": "\u062f. \u062d\u0633\u0627\u0645 \u0633\u0627\u0645\u064a" if ar else "Dr. Hossam Samy",
            "url": CHANNEL_URL,
        },
    }
    dur = entry.get("duration")
    if dur:
        try:
            vo["duration"] = iso_duration(int(dur))
        except (TypeError, ValueError):
            pass
    return vo


def build_ldjson(lang: str, groups: list[tuple[str, list[tuple[str, str]]]],
                 total: int, meta: dict[str, dict], canonical: str,
                 page_title: str, page_desc: str) -> tuple[str, list[str]]:
    """CollectionPage + ItemList of VideoObjects. Returns (json, ids left out)."""
    ar = lang == "ar"
    items, skipped = [], []
    pos = 0
    for _, vids in groups:
        for vid, title in vids:
            pos += 1
            vo = video_object(vid, title, meta.get(vid) or {}, ar)
            if vo is None:
                skipped.append(vid)
                items.append({"@type": "ListItem", "position": pos,
                              "url": f"https://www.youtube.com/watch?v={vid}", "name": title})
            else:
                items.append({"@type": "ListItem", "position": pos, "item": vo})
    graph = [
        {
            "@type": "CollectionPage",
            "@id": canonical + "#page",
            "url": canonical,
            "name": page_title,
            "description": page_desc,
            "inLanguage": lang,
            "isPartOf": {"@type": "WebSite", "url": "https://drhossamsamy.github.io/"},
            "mainEntity": {"@id": canonical + "#videos"},
        },
        {
            "@type": "ItemList",
            "@id": canonical + "#videos",
            "numberOfItems": total,
            "itemListElement": items,
        },
    ]
    text = json.dumps({"@context": "https://schema.org", "@graph": graph},
                      ensure_ascii=False, indent=1)
    return text.replace("</", "<\\/"), skipped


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


def update_homepage_video_counts(root: Path, total: int) -> list[str]:
    """Keep homepage links in sync with the generated video listing count."""
    patterns = {
        "index.html": re.compile(
            r'(<a href="videos/">كل الفيديوهات \()[٠-٩0-9]+(\) ←</a>)'
        ),
        "en/index.html": re.compile(
            r'(<a href="videos/">All videos \()[0-9]+(\) →</a>)'
        ),
    }
    changed = []
    for rel, pattern in patterns.items():
        path = root / rel
        text = path.read_text(encoding="utf-8")
        count = ar_num(total) if rel == "index.html" else str(total)
        updated, replacements = pattern.subn(lambda m: m.group(1) + count + m.group(2), text, count=1)
        if replacements != 1:
            raise SystemExit(f"Could not find the homepage video count link in {rel}")
        if updated != text:
            path.write_text(updated, encoding="utf-8")
            changed.append(rel)
    return changed


def update_homepage_video_tiles(root: Path, latest: list[tuple[str, str]]) -> list[str]:
    """Render the newest RSS videos into both homepages without touching their handlers."""
    if len(latest) != 6:
        raise SystemExit(f"Expected six homepage videos, got {len(latest)}")
    start_marker = '<div class="video-grid reveal">'
    end_marker = '    </div>\n    <p class="videos-more reveal">'
    changed = []
    expected_ids = [vid for vid, _ in latest]
    for rel in ("index.html", "en/index.html"):
        path = root / rel
        text = path.read_text(encoding="utf-8")
        if text.count(start_marker) != 1 or text.count(end_marker) != 1:
            raise SystemExit(f"Could not locate the homepage video grid in {rel}")
        handler_marker = "document.querySelectorAll('.video-btn')"
        if handler_marker not in text or "https://www.youtube-nocookie.com/embed/" not in text:
            raise SystemExit(f"The existing nocookie click handler is missing in {rel}")
        handler_before = text[text.index(handler_marker):]
        start = text.index(start_marker) + len(start_marker)
        end = text.index(end_marker, start)
        cards = []
        for vid, title in latest:
            if not re.fullmatch(r"[A-Za-z0-9_-]{11}", vid):
                raise SystemExit(f"Invalid YouTube video ID from RSS: {vid!r}")
            safe_title = html.escape(title.strip(), quote=True)
            cards.append(
                '        <article class="video-item">\n'
                f'          <button class="video-btn" type="button" data-id="{vid}" aria-label="تشغيل: {safe_title}">\n'
                f'            <img src="https://i.ytimg.com/vi/{vid}/oar2.jpg" alt="" loading="lazy" decoding="async" width="1080" height="1920">\n'
                '            <span class="play" aria-hidden="true"></span>\n'
                '          </button>\n'
                f'          <p class="video-title">{safe_title}</p>\n'
                '        </article>'
            )
        updated = text[:start] + "\n" + "\n".join(cards) + "\n" + text[end:]
        grid_end = updated.index(end_marker, start)
        grid = updated[start:grid_end]
        actual_ids = re.findall(r'<button class="video-btn"[^>]*data-id="([^"]+)"', grid)
        thumb_ids = re.findall(r'<img src="https://i\.ytimg\.com/vi/([^/]+)/oar2\.jpg"', grid)
        if actual_ids != expected_ids or thumb_ids != expected_ids:
            raise SystemExit(f"Homepage tile validation failed in {rel}")
        if updated[updated.index(handler_marker):] != handler_before:
            raise SystemExit(f"The video click handler changed in {rel}")
        if updated != text:
            path.write_text(updated, encoding="utf-8")
            changed.append(rel)
    return changed


def newest_feed_videos(videos: list[tuple[str, str]], feed: dict[str, dict], count: int = 6) -> list[tuple[str, str]]:
    """Pick the newest eligible videos in RSS order, with the RSS title for each tile."""
    playlist_titles = dict(videos)
    latest = []
    for vid, details in feed.items():
        playlist_title = playlist_titles.get(vid)
        if not playlist_title or classify(vid, playlist_title) is None:
            continue
        title = (details.get("title") or playlist_title).strip()
        if not title:
            continue
        latest.append((vid, title))
        if len(latest) == count:
            return latest
    raise SystemExit(f"RSS did not provide {count} eligible videos also present in the uploads playlist")


def ensure_video_listing_urls(root: Path) -> bool:
    """Restore the two generated video listings in the main sitemap if either is missing."""
    path = root / "sitemap.xml"
    if not path.exists():
        raise SystemExit("sitemap.xml is missing; refusing to generate without its video listing URLs")
    text = path.read_text(encoding="utf-8")
    try:
        parsed = ET.fromstring(text)
    except ET.ParseError as exc:
        raise SystemExit(f"sitemap.xml is not valid XML: {exc}") from exc
    if parsed.tag.rsplit("}", 1)[-1] != "urlset":
        raise SystemExit("sitemap.xml root element is not urlset")
    namespace = parsed.tag[1:].split("}", 1)[0] if parsed.tag.startswith("{") else ""
    loc_tag = f"{{{namespace}}}loc" if namespace else "loc"
    existing = {node.text.strip() for node in parsed.iter(loc_tag) if node.text}
    required = [
        "https://drhossamsamy.github.io/videos/",
        "https://drhossamsamy.github.io/en/videos/",
    ]
    missing = [url for url in required if url not in existing]
    if not missing:
        return False

    root_open = text.find("<urlset")
    close_at = text.rfind("</urlset>")
    if root_open < 0 or close_at < 0:
        raise SystemExit("Could not locate the sitemap.xml urlset element")
    line_start = text.rfind("\n", 0, close_at) + 1
    blocks = "".join(
        "  <url>\n    <loc>" + html.escape(url, quote=False) + "</loc>\n  </url>\n"
        for url in missing
    )
    updated = text[:line_start] + blocks + text[line_start:]
    try:
        verified = ET.fromstring(updated)
    except ET.ParseError as exc:
        raise SystemExit(f"Adding video listing URLs made sitemap.xml invalid: {exc}") from exc
    after = {node.text.strip() for node in verified.iter(loc_tag) if node.text}
    if not set(required).issubset(after):
        raise SystemExit("sitemap.xml validation failed after adding video listing URLs")
    path.write_text(updated, encoding="utf-8")
    return True


entry_lookup: dict[str, dict] = {}


def slugify(text: str) -> str:
    """ASCII slug, taken from the English half of a bilingual title when there is one."""
    t = (text or "").strip()
    if "|" in t:
        t = t.rsplit("|", 1)[1]
    t = t.lower()
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    return t[:60].strip("-")


def make_slug(title: str, vid: str, used: set[str]) -> str:
    base = slugify(title)
    if len(base) < 3:
        base = vid.lower()
    slug, n = base, 2
    while slug in used:
        slug = f"{base}-{n}"
        n += 1
    used.add(slug)
    return slug


def description_paragraphs(text: str) -> list[str]:
    return [p.strip() for p in re.split(r"\n\s*\n", (text or "").strip()) if p.strip()]


def lead_and_body(text: str, lang: str) -> tuple[str, list[str]]:
    """A one-line summary (the video's own first sentence) plus the rest of its description."""
    paras = description_paragraphs(text)
    if not paras:
        return "", []
    pick = 0
    if lang == "en":
        for i, p in enumerate(paras):
            latin = sum(1 for ch in p if ch.isascii() and ch.isalpha())
            if latin > len(p) * 0.4:
                pick = i
                break
    first = paras[pick]
    lead, rest = first, ""
    m = re.search(r"[.!?\u061f]\s", first + " ")
    if m and m.start() <= 240:
        lead = first[: m.start() + 1]
        rest = first[m.start() + 1:].strip()
    body = ([rest] if rest else []) + [p for i, p in enumerate(paras) if i != pick]
    return lead, body


def paragraphs_html(paras: list[str], extra_class: str = "") -> str:
    out = []
    for p in paras:
        text = html.escape(p, quote=False)
        text = re.sub(r"(https?://[^\s<]+)", r'<a href="\1" rel="nofollow noopener">\1</a>', text)
        cls = f' class="{extra_class}"' if extra_class else ""
        out.append(f"        <p{cls}>{text}</p>")
    return "\n".join(out)


WATCH_CSS = """  <style>
    .watch{max-width:760px;margin:0 auto}
    .watch h1{font-size:clamp(22px,3.2vw,34px);line-height:1.4;margin:8px 0 6px}
    .watch .player{position:relative;margin:22px auto 20px;width:min(100%,380px);aspect-ratio:9/16;border-radius:18px;overflow:hidden;background:#0b1f1b;box-shadow:0 16px 38px rgba(11,31,27,.18)}
    .watch .player iframe{position:absolute;inset:0;width:100%;height:100%;border:0}
    .watch-body{margin-top:6px}
    .watch-body p{line-height:1.95;color:#22392f;margin:0 0 14px}
    .watch-body p.lead{font-size:18px;color:#0f2c27;font-weight:600}
    .watch-actions{display:flex;gap:10px;flex-wrap:wrap;margin:24px 0 6px}
    .watch-rel{margin-top:32px;border-top:1px solid var(--line);padding-top:16px}
    .watch-rel ul{list-style:none;padding:0;margin:10px 0 0;display:grid;gap:8px}
    .watch-rel a{color:#0b5647}
    .watch-nav{display:flex;justify-content:space-between;gap:12px;margin-top:22px;flex-wrap:wrap}
    .watch-nav a{color:#0b5647}
  </style>
"""

MARKER = "<!-- generated by build/gen_videos.py -->"

AR_MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
             "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]
EN_MONTHS = ["January", "February", "March", "April", "May", "June", "July",
             "August", "September", "October", "November", "December"]


def pretty_date(iso: str, ar: bool) -> str:
    try:
        d = datetime.fromisoformat(iso)
    except (TypeError, ValueError):
        return ""
    months = AR_MONTHS if ar else EN_MONTHS
    return f"{d.day} {months[d.month - 1]} {d.year}"


def clock(seconds: int) -> str:
    m, s = divmod(int(seconds), 60)
    return f"{m}:{s:02d}"


def build_video_page(lang: str, vid: str, title: str, entry: dict, series_name: str,
                     prev_item, next_item, related) -> str:
    """One watch page: the player is the main content and the video's own description is on the page."""
    ar = lang == "ar"
    slug = entry["slug"]
    root = "../" if ar else "../../"
    listing = "./" if ar else "../"
    canonical = (f"https://drhossamsamy.github.io/videos/{slug}.html" if ar
                 else f"https://drhossamsamy.github.io/en/videos/{slug}.html")
    other = (f"../en/videos/{slug}.html" if ar else f"../../videos/{slug}.html")
    site = "https://drhossamsamy.github.io/"
    t = html.escape(title, quote=False)
    te = html.escape(title, quote=True)
    desc_full = re.sub(r"\s+", " ", (entry.get("description") or "")).strip()
    short = html.escape(clean_desc(entry.get("description") or "", 155), quote=True)
    lead, body = lead_and_body(entry.get("description") or "", lang)
    dur = entry.get("duration")
    dur_text = clock(dur) if dur else ""
    date_text = pretty_date(entry.get("date") or "", ar)

    labels = {
        "ar": {"home": "الرئيسية", "videos": "فيديوهات", "watch": "اتفرج عليه على يوتيوب",
               "sub": "اشترك في القناة", "series": "السلسلة", "more": "فيديوهات تانية من السلسلة",
               "prev": "السابق", "next": "التالي", "len": "المدة", "date": "نُشر",
               "channel": "من قناة د. حسام سامي", "note": "الكلام ده معلومة عامة، مش بديل عن استشارة دكتورك أو الصيدلي."},
        "en": {"home": "Home", "videos": "Videos", "watch": "Watch on YouTube",
               "sub": "Subscribe to the channel", "series": "Series", "more": "More from this series",
               "prev": "Previous", "next": "Next", "len": "Length", "date": "Published",
               "channel": "From Dr. Hossam Samy's channel", "note": "General information only, not a substitute for advice from your doctor or pharmacist."},
    }[lang]

    chips = []
    if date_text:
        chips.append(f"<li><span class=\"k\"></span>{labels['date']}: {date_text}</li>")
    if dur_text:
        chips.append(f"<li><span class=\"k\"></span>{labels['len']}: {dur_text}</li>")
    chips.append(f"<li><span class=\"k\"></span>{labels['series']}: {html.escape(series_name)}</li>")
    chips_html = "\n      ".join(chips)

    def rel_link(item):
        if not item:
            return ""
        rvid, rtitle = item
        rslug = (entry_lookup.get(rvid) or {}).get("slug")
        if not rslug:
            return ""
        return f'<li><a href="{rslug}.html">{html.escape(rtitle, quote=False)}</a></li>'

    rel_html = "\n        ".join(x for x in (rel_link(i) for i in related) if x)
    rel_block = ""
    if rel_html:
        rel_block = f"""    <section class="watch-rel">
      <h2>{labels['more']}</h2>
      <ul>
        {rel_html}
      </ul>
    </section>"""

    prev_link = ""
    if prev_item:
        pslug = (entry_lookup.get(prev_item[0]) or {}).get("slug")
        if pslug:
            prev_link = f'<a href="{pslug}.html">&rarr; {labels["prev"]}</a>'
    next_link = ""
    if next_item:
        nslug = (entry_lookup.get(next_item[0]) or {}).get("slug")
        if nslug:
            next_link = f'<a href="{nslug}.html">{labels["next"]} &larr;</a>'
    nav_block = f'<nav class="watch-nav">{next_link}{prev_link}</nav>' if (prev_link or next_link) else ""

    lead_html = f'        <p class="lead">{html.escape(lead, quote=False)}</p>\n' if lead else ""
    body_html = paragraphs_html(body)

    vo = {
        "@type": "VideoObject",
        "@id": canonical + "#video",
        "name": title,
        "description": desc_full,
        "thumbnailUrl": [f"https://i.ytimg.com/vi/{vid}/{entry.get('thumb') or 'hqdefault'}.jpg",
                         f"https://i.ytimg.com/vi/{vid}/oar2.jpg"],
        "uploadDate": entry.get("date"),
        "embedUrl": f"https://www.youtube-nocookie.com/embed/{vid}",
        "url": canonical,
        "sameAs": f"https://www.youtube.com/watch?v={vid}",
        "inLanguage": "ar",
        "creator": {
            "@type": "Person",
            "name": "د. حسام سامي" if ar else "Dr. Hossam Samy",
            "url": CHANNEL_URL,
        },
    }
    if dur:
        try:
            vo["duration"] = iso_duration(int(dur))
        except (TypeError, ValueError):
            pass
    crumbs = {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "د. حسام سامي" if ar else "Dr. Hossam Samy", "item": site if ar else site + "en/"},
            {"@type": "ListItem", "position": 2, "name": labels["videos"],
             "item": canonical.rsplit("/", 1)[0] + "/"},
            {"@type": "ListItem", "position": 3, "name": series_name, "item": canonical.rsplit("/", 1)[0] + "/#" + entry.get("series", "")},
            {"@type": "ListItem", "position": 4, "name": title},
        ],
    }
    ld = json.dumps({"@context": "https://schema.org", "@graph": [vo, crumbs]},
                    ensure_ascii=False, indent=1).replace("</", "<\\/")

    return f"""<!doctype html>
{MARKER}
<html lang="{lang}" dir="{"rtl" if ar else "ltr"}">
<head>
<meta charset="utf-8">
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-1920247251502629" crossorigin="anonymous"></script>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t} | {"د. حسام سامي" if ar else "Dr. Hossam Samy"}</title>
<meta name="description" content="{short}">
<meta name="author" content="{"حسام سامي" if ar else "Hossam Samy"}">
<meta name="robots" content="index, follow">
<meta name="theme-color" content="#0f6b63">
<link rel="canonical" href="{canonical}">
<link rel="alternate" hreflang="ar" href="https://drhossamsamy.github.io/videos/{slug}.html">
<link rel="alternate" hreflang="en" href="https://drhossamsamy.github.io/en/videos/{slug}.html">
<link rel="alternate" hreflang="x-default" href="https://drhossamsamy.github.io/videos/{slug}.html">
<meta property="og:type" content="video.other">
<meta property="og:locale" content="{"ar_EG" if ar else "en_US"}">
<meta property="og:site_name" content="{"د. حسام سامي" if ar else "Dr. Hossam Samy"}">
<meta property="og:title" content="{te}">
<meta property="og:description" content="{short}">
<meta property="og:url" content="{canonical}">
<meta property="og:video" content="https://www.youtube.com/embed/{vid}">
<meta property="og:image" content="https://i.ytimg.com/vi/{vid}/maxresdefault.jpg">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{root}assets/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Arabic:wght@400;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{root}assets/style.css">
{WATCH_CSS}<script>document.documentElement.classList.add('js');</script>
<script type="application/ld+json">
{ld}
</script>
</head>
<body class="videos-page">

<div class="bg-art" aria-hidden="true">
  <span class="blob b1"></span>
  <span class="blob b2"></span>
  <span class="blob b3"></span>
</div>

<header class="site-head">
  <a class="brand" href="{root}"><span class="dot"></span>{"حسام سامي" if ar else "Hossam Samy"}</a>
  <nav class="site-nav" aria-label="{"أقسام الصفحة" if ar else "Sections"}">
    <a href="{root}">{labels['home']}</a>
    <a href="{listing}" class="active">{labels['videos']}</a>
  </nav>
  <a class="lang-switch" href="{other}" hreflang="{"en" if ar else "ar"}" lang="{"en" if ar else "ar"}">{"English" if ar else "العربية"}</a>
</header>

<main>
  <article class="watch">
    <p class="eyebrow">{html.escape(series_name)} · {"فيديو" if ar else "video"}</p>
    <h1>{t}</h1>
    <div class="player">
      <iframe src="https://www.youtube-nocookie.com/embed/{vid}?rel=0" title="{te}"
              allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
              allowfullscreen loading="eager"></iframe>
    </div>
    <ul class="chips-row">
      {chips_html}
    </ul>
    <div class="watch-body">
{lead_html}{body_html}
        <p><small>{labels['note']}</small></p>
    </div>
    <div class="watch-actions">
      <a class="btn" href="https://www.youtube.com/watch?v={vid}" target="_blank" rel="noopener">{labels['watch']}</a>
      <a class="btn light" href="{CHANNEL_URL}?sub_confirmation=1" target="_blank" rel="noopener">{labels['sub']}</a>
    </div>
{rel_block}
{nav_block}
  </article>
</main>

<footer>
  <span>© <span id="year">2026</span> {"د. حسام سامي" if ar else "Dr. Hossam Samy"}</span>
  <span class="spacer"></span>
  <a href="{root}">{labels['home']}</a>
  <a href="../privacy.html">{"سياسة الخصوصية" if ar else "Privacy policy"}</a>
  <a href="{listing}">{labels['videos']}</a>
</footer>
</body>
</html>
"""


def write_video_pages(root: Path, groups, meta: dict[str, dict]) -> list[str]:
    """Write one watch page per video in both languages; drop pages for videos that are gone."""
    global entry_lookup
    entry_lookup = meta
    changed: list[str] = []
    keep = set()
    for key, items in groups:
        series = next(s for s in SERIES if s[0] == key)
        for i, (vid, title) in enumerate(items):
            entry = meta.get(vid) or {}
            entry["series"] = key
            if not entry.get("slug"):
                continue
            prev_item = items[i - 1] if i > 0 else None
            next_item = items[i + 1] if i + 1 < len(items) else None
            related = [x for j, x in enumerate(items) if j != i][:3]
            for lang, folder in (("ar", "videos"), ("en", "en/videos")):
                name = series[1] if lang == "ar" else series[2]
                page = build_video_page(lang, vid, title, entry, name, prev_item, next_item, related)
                path = root / folder / f"{entry['slug']}.html"
                keep.add(path)
                old = path.read_text(encoding="utf-8") if path.exists() else ""
                if old != page:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(page, encoding="utf-8")
                    changed.append(str(path.relative_to(root)))
    for folder in ("videos", "en/videos"):
        for f in sorted((root / folder).glob("*.html")):
            if f.name == "index.html" or f in keep:
                continue
            if MARKER in f.read_text(encoding="utf-8")[:400]:
                f.unlink()
                changed.append("removed " + str(f.relative_to(root)))
    return changed


def write_video_sitemap(root: Path, groups, meta: dict[str, dict]) -> bool:
    urls = []
    for _, items in groups:
        for vid, _title in items:
            entry = meta.get(vid) or {}
            slug = entry.get("slug")
            if not slug:
                continue
            lastmod = (entry.get("date") or "")[:10] or "2026-12-25"
            urls.append((f"https://drhossamsamy.github.io/videos/{slug}.html", lastmod))
            urls.append((f"https://drhossamsamy.github.io/en/videos/{slug}.html", lastmod))
    body = "\n".join('  <url>\n    <loc>%s</loc>\n    <lastmod>%s</lastmod>\n    <priority>0.7</priority>\n  </url>' % u
                     for u in urls)
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n%s\n</urlset>\n') % body
    path = root / "sitemap-videos.xml"
    if path.exists() and path.read_text(encoding="utf-8") == xml:
        return False
    path.write_text(xml, encoding="utf-8")
    return True


def card(vid: str, title: str, lang: str, slug: str = "") -> str:
    t = html.escape(title, quote=True)
    label = ("تشغيل: " if lang == "ar" else "Play: ") + t
    return f"""        <article class="video-item">
          <button class="video-btn" type="button" data-id="{vid}" aria-label="{label}">
            <img src="https://i.ytimg.com/vi/{vid}/oar2.jpg" alt="" loading="lazy" decoding="async" width="1080" height="1920">
            <span class="play" aria-hidden="true"></span>
          </button>
          <p class="video-title"><a href="{slug}.html">{t}</a> <a class="yt-mini" href="https://www.youtube.com/watch?v={vid}" target="_blank" rel="noopener" aria-label="YouTube">&#9654;</a></p>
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


def build_page(lang: str, groups: list[tuple[str, list[tuple[str, str]]]], total: int,
               meta: dict[str, dict]) -> tuple[str, list[str]]:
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
        nav = [("../", "Home", False), ("../about.html", "About", False),
               ("../#articles", "Articles", False), ("./", "Videos", True), ("../#contact", "Contact", False)]
        lang_switch = '<a class="lang-switch" href="../../videos/" hreflang="ar" lang="ar">العربية</a>'
        cta_title = "Dr. Hossam Samy on YouTube"
        cta_text = "New short videos on medicines and store management. Subscribe to get the next ones."
        cta_btn = "Subscribe to the channel"
        footer_extra = ('<a href="../about.html">About</a>\n  '
                        '<a href="../../" hreflang="ar" lang="ar">النسخة العربية</a>')
        brand_href = "../"
        jump = "Jump to"

    canonical = "https://drhossamsamy.github.io/videos/" if ar else "https://drhossamsamy.github.io/en/videos/"
    ld_json, skipped = build_ldjson(lang, groups, total, meta, canonical, title, desc)
    nav_lines = []
    for href, label, active in nav:
        cls = ' class="active"' if active else ''
        nav_lines.append(f'    <a href="{href}"{cls}>{label}</a>')
    nav_html = "\n".join(nav_lines)
    brand = "حسام سامي" if ar else "Hossam Samy"

    sections = []
    jumps = []
    for key, items in groups:
        series = next(s for s in SERIES if s[0] == key)
        name = series[1] if ar else series[2]
        note = series[3] if ar else series[4]
        n = len(items)
        jumps.append(f'<a href="#{key}">{name} ({ar_num(n) if ar else n})</a>')
        cards = "\n".join(card(vid, t, lang, (meta.get(vid) or {}).get("slug") or "") for vid, t in items)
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
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-1920247251502629" crossorigin="anonymous"></script>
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
{ld_json}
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
""", skipped


def main() -> None:
    videos = channel_videos()
    feed = feed_meta()
    root = Path(__file__).resolve().parent.parent
    meta_path = root / META_FILE
    meta = load_meta(meta_path)

    durations = ytdlp_durations()
    for vid, _title in videos:
        entry = meta.setdefault(vid, {})
        fresh = feed.get(vid) or {}
        if fresh.get("date"):
            entry["date"] = fresh["date"]
        if fresh.get("description"):
            entry["description"] = fresh["description"]
        if entry.get("date"):
            entry["date"] = iso_utc(entry["date"])
        if vid in durations:
            entry["duration"] = durations[vid]
        if not entry.get("thumb"):
            entry["thumb"] = pick_thumb(vid)

    used_slugs = {e.get("slug") for e in meta.values() if e.get("slug")}
    for vid, title in videos:
        entry = meta.setdefault(vid, {})
        if not entry.get("slug"):
            entry["slug"] = make_slug(title, vid, used_slugs)

    groups_map: dict[str, list[tuple[str, str]]] = {k: [] for k, *_ in SERIES}
    for vid, title in videos:
        key = classify(vid, title)
        if key is None:
            continue
        groups_map[key].append((vid, title))
    groups = [(k, groups_map[k]) for k, *_ in SERIES if groups_map[k]]
    total = sum(len(items) for _, items in groups)

    home_tiles = newest_feed_videos(videos, feed)
    changed, skipped = [], set()
    changed.extend(update_homepage_video_counts(root, total))
    changed.extend(update_homepage_video_tiles(root, home_tiles))
    for lang, rel in (("ar", "videos/index.html"), ("en", "en/videos/index.html")):
        path = root / rel
        page, missing = build_page(lang, groups, total, meta)
        skipped.update(missing)
        old = path.read_text(encoding="utf-8") if path.exists() else ""
        if old != page:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(page, encoding="utf-8")
            changed.append(rel)

    changed.extend(write_video_pages(root, groups, meta))
    if write_video_sitemap(root, groups, meta):
        changed.append("sitemap-videos.xml")
    if ensure_video_listing_urls(root):
        changed.append("sitemap.xml")

    if save_meta(meta_path, meta):
        changed.append(META_FILE)

    with_data = total - len(skipped)
    print(f"videos: {total} across {len(groups)} series "
          f"({', '.join(f'{k}={len(v)}' for k, v in groups)})")
    print(f"structured data: {with_data} VideoObject entries on each page")
    print(f"watch pages: {with_data * 2} (ar + en)")
    if skipped:
        print(f"WARNING: {len(skipped)} video(s) listed without structured data "
              f"(no upload date or description known): {', '.join(sorted(skipped))}",
              file=sys.stderr)
    print("updated: " + (", ".join(changed) if changed else "nothing (already current)"))
    print("latest six (for the homepage strip):")
    for vid, title in home_tiles:
        print(f"  {vid}  {title}  {(meta.get(vid) or {}).get('date', '')[:10]}")


if __name__ == "__main__":
    main()
