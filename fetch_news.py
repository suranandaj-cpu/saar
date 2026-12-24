"""Reads RSS feeds and writes site/news.json. Standard library only."""
import json, re, html, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime

H = "https://www.thehindu.com/"
IE = "https://indianexpress.com/section/"
B = "https://feeds.bbci.co.uk/"
FEEDS = {  # (region, topic): feed addresses. Add or remove freely.
    ("India", "Top"): [H+"news/national/feeder/default.rss", IE+"india/feed/"],
    ("India", "Politics"): [IE+"political-pulse/feed/"],
    ("India", "Geopolitics"): [H+"news/international/feeder/default.rss"],
    ("India", "Business"): [H+"business/feeder/default.rss", IE+"business/feed/"],
    ("India", "Tech"): [H+"sci-tech/technology/feeder/default.rss", IE+"technology/feed/"],
    ("India", "Science"): [H+"sci-tech/science/feeder/default.rss"],
    ("India", "Sports"): [H+"sport/feeder/default.rss", IE+"sports/feed/"],
    ("India", "Health"): [H+"sci-tech/health/feeder/default.rss"],
    ("India", "Entertainment"): [IE+"entertainment/feed/"],
    ("World", "Top"): [B+"news/rss.xml"],
    ("World", "Politics"): [B+"news/politics/rss.xml"],  # mostly UK politics
    ("World", "Geopolitics"): [B+"news/world/rss.xml", "https://www.aljazeera.com/xml/rss/all.xml"],
    ("World", "Business"): [B+"news/business/rss.xml"],
    ("World", "Tech"): [B+"news/technology/rss.xml"],
    ("World", "Science"): [B+"news/science_and_environment/rss.xml"],
    ("World", "Sports"): [B+"sport/rss.xml"],
    ("World", "Health"): [B+"news/health/rss.xml"],
    ("World", "Entertainment"): [B+"news/entertainment_and_arts/rss.xml"],
}

def clean(text, words=None):
    text = html.unescape(re.sub(r"<[^>]+>", " ", html.unescape(text or "")))
    parts = text.split()
    if words and len(parts) > words:
        return " ".join(parts[:words]) + "…"
    return " ".join(parts)

def read(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (personal news reader)"})
    with urllib.request.urlopen(req, timeout=20) as r:
        root = ET.fromstring(r.read().strip())
    source = "The Hindu" if "thehindu" in url else "Indian Express" if "indianexpress" in url else "BBC" if "bbc" in url else "Al Jazeera"
    for item in root.iter("item"):
        image = ""
        for el in item:
            if el.tag.endswith(("}content", "}thumbnail")) or el.tag == "enclosure":
                image = el.get("url") or image
        try:
            date = parsedate_to_datetime(item.findtext("pubDate").strip())
            if date.tzinfo is None:
                date = date.replace(tzinfo=timezone.utc)
        except Exception:
            date = None
        yield {"title": clean(item.findtext("title")), "summary": clean(item.findtext("description"), 60),
               "link": (item.findtext("link") or "").strip(), "image": image, "source": source, "date": date}

now = datetime.now(timezone.utc)
items = []
for (region, topic), urls in FEEDS.items():
    found, seen = [], set()
    for url in urls:
        try:
            for x in read(url):
                key = x["title"].lower()
                if key and key not in seen and (not x["date"] or now - x["date"] < timedelta(days=4)):
                    seen.add(key)
                    found.append(x)
        except Exception as e:
            print("FAILED", url, e)
    found.sort(key=lambda x: x["date"] or now - timedelta(days=4), reverse=True)
    print(region, topic, len(found))
    for x in found[:25]:
        items.append({**x, "region": region, "topic": topic, "date": x["date"].isoformat() if x["date"] else None})

if not items:
    raise SystemExit("No stories fetched; keeping the previous site.")
with open("site/news.json", "w", encoding="utf-8") as f:
    json.dump({"updated": now.isoformat(), "items": items}, f, ensure_ascii=False)
