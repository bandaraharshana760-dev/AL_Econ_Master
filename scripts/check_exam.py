import os
import json
import urllib.request
import re
from datetime import datetime

OUT_FILE = "output/exam_alerts.json"
URL = "https://www.doenets.lk/"
KEYWORDS = ["2027", "a/l", "advanced level", "application", "උසස් පෙළ", "g.c.e"]

def load_alerts():
    if os.path.exists(OUT_FILE):
        with open(OUT_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"updated_at": "", "alerts": []}

def main():
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    try:
        html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", errors="ignore")
    except Exception as e:
        print(f"Fetch error: {e}")
        return

    matches = re.findall(r'<a[^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', html, re.S | re.I)
    data = load_alerts()
    existing_links = {item["link"] for item in data["alerts"]}
    added = 0

    for href, raw_text in matches:
        clean = re.sub(r"<[^>]+>", " ", raw_text)
        clean = re.sub(r"\s+", " ", clean).strip()
        if not clean or len(clean) < 10:
            continue
        if any(k in clean.lower() for k in KEYWORDS):
            full_link = href if href.startswith("http") else f"https://www.doenets.lk/{href.lstrip('/')}"
            if full_link not in existing_links:
                data["alerts"].insert(0, {
                    "title": clean,
                    "link": full_link,
                    "date": datetime.utcnow().strftime("%Y-%m-%d")
                })
                existing_links.add(full_link)
                added += 1

    # අලුත්ම 10 විතරක් තියාගන්න
    data["alerts"] = data["alerts"][:10]
    data["updated_at"] = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")

    os.makedirs("output", exist_ok=True)
    with open(OUT_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"Done. Added {added} new alert(s).")

if __name__ == "__main__":
    main()
