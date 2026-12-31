#!/usr/bin/env python3
"""Build a small, source-linked GTA VI news feed from public RSS/Atom feeds."""
import json, re, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

FEEDS = [
    ("GTA6.how", "https://gta6.how/news/rss.xml"),
    ("RockstarINTEL", "https://rockstarintel.com/feed"),
    ("GTABase", "https://www.gtabase.com/news/?format=feed&type=rss"),
]
TERMS = {
    "Veicoli": ("vehicle", "car", "automobile", "auto", "motorcycle", "bike", "truck"),
    "Missioni e mancabili": ("mission", "missable", "heist", "story", "chapter"),
    "Mappe e luoghi": ("map", "location", "vice city", "leonida", "collectible"),
    "Patch e aggiornamenti": ("patch", "update", "hotfix", "fix", "version"),
    "Rockstar e annunci": ("rockstar", "official", "trailer", "release", "take-two"),
}
def text(el, names):
    for name in names:
        node = el.find(name)
        if node is not None and node.text:
            return node.text.strip()
    return ""
def parse_date(value):
    if not value: return ""
    try:
        dt = parsedate_to_datetime(value)
    except Exception:
        try: dt = datetime.fromisoformat(value.replace("Z","+00:00"))
        except Exception: return ""
    if dt.tzinfo is None: dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat()
items, errors = [], []
for source, url in FEEDS:
    try:
        req = urllib.request.Request(url, headers={"User-Agent":"GTA-VI-Companion-News/1.0"})
        with urllib.request.urlopen(req, timeout=20) as response:
            root = ET.fromstring(response.read())
        entries = root.findall(".//item")
        if not entries:
            entries = [e for e in root.iter() if e.tag.endswith("entry")]
        for entry in entries[:35]:
            title = text(entry, ["title"])
            link = text(entry, ["link"])
            if not link:
                for child in entry:
                    if child.tag.endswith("link"):
                        link = child.attrib.get("href","")
                        if link: break
            desc = text(entry, ["description", "summary"])
            date = text(entry, ["pubDate", "published", "updated"])
            if not title or not link: continue
            hay = (title+" "+desc).lower()
            if not any(k in hay for k in ("gta 6","gta vi","grand theft auto vi","grand theft auto 6")):
                continue
            category = "News"
            for label, words in TERMS.items():
                if any(w in hay for w in words):
                    category = label
                    break
            items.append({"title": re.sub(r"\\s+"," ",title), "source":source,
                          "url":link, "published":parse_date(date), "category":category,
                          "summary":re.sub(r"<[^>]+>"," ",desc)[:280].strip(),
                          "status":"Fonte indipendente — verifica l'articolo originale"})
    except Exception as exc:
        errors.append(source+": "+str(exc))
unique = {}
for item in items:
    unique.setdefault(item["url"], item)
result = {"updatedAt":datetime.now(timezone.utc).isoformat(),
          "sources":[{"name":n,"url":u} for n,u in FEEDS],
          "errors":errors,"items":sorted(unique.values(),key=lambda x:x["published"],reverse=True)[:60]}
with open("news.json","w",encoding="utf-8") as f:
    json.dump(result,f,ensure_ascii=False,indent=2)
print("Salvate",len(result["items"]),"notizie; feed con errori:",len(errors))
