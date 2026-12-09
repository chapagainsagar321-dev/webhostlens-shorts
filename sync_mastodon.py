import json
import os
import re
import xml.etree.ElementTree as ET

import requests
from bs4 import BeautifulSoup

FEED_URL = "https://webhostlens.com/feed.xml"
POSTED_FILE = "posted_mastodon.json"
VISIBILITY = "public"
TITLE_SUFFIX = " | Web Host Lens"


def load_posted():
    if os.path.exists(POSTED_FILE):
        with open(POSTED_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def save_posted(posted):
    with open(POSTED_FILE, "w", encoding="utf-8") as f:
        json.dump(posted, f, indent=2)


def clean_text(raw):
    text = BeautifulSoup(raw or "", "html.parser").get_text(" ", strip=True)
    return re.sub(r"\s+", " ", text).strip()


def clean_url(url):
    """Drop tracking parameters (the feed links carry Pinterest UTM tags)."""
    return (url or "").split("#")[0].split("?")[0].strip()


def url_key(url):
    return clean_url(url).rstrip("/")


def clean_title(title):
    """Remove the brand suffix and the feed's category tag (e.g. " | Web hosting")."""
    title = (title or "").replace(TITLE_SUFFIX, "").strip()
    head = title.split(" | ")[0].strip()
    return head if len(head) >= 15 else title


def fetch_newest_unposted(posted_urls):
    posted_urls = {url_key(u) for u in posted_urls}
    resp = requests.get(FEED_URL, timeout=30)
    resp.raise_for_status()
    root = ET.fromstring(resp.content)

    items = []
    for item in root.findall(".//item"):
        title = clean_text(item.findtext("title"))
        link = clean_url(item.findtext("link"))
        summary = clean_text(item.findtext("description"))
        if link and url_key(link) not in posted_urls:
            items.append({"title": title, "link": link, "summary": summary})

    if not items:
        ns = {"atom": "http://www.w3.org/2005/Atom"}
        for entry in root.findall(".//atom:entry", ns):
            title = clean_text(entry.findtext("atom:title", default="", namespaces=ns))
            link_el = entry.find("atom:link", ns)
            link = clean_url(link_el.attrib.get("href", "") if link_el is not None else "")
            summary = clean_text(
                entry.findtext("atom:summary", default="", namespaces=ns)
                or entry.findtext("atom:content", default="", namespaces=ns)
            )
            if link and url_key(link) not in posted_urls:
                items.append({"title": title, "link": link, "summary": summary})

    if not items:
        raise RuntimeError("No new unposted pages found in feed.xml.")
    return items[0]


def build_post(item):
    title_clean = clean_title(item["title"])
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", item["summary"]) if len(s.strip()) > 20]
    fact = sentences[0] if sentences else item["summary"][:180]
    if len(fact) > 180:
        fact = fact[:177].rsplit(" ", 1)[0] + "..."

    utm_link = f"{item['link']}?utm_source=mastodon&utm_medium=social"
    hashtags = "#WebHosting #WebsiteTips #HostingComparison #SmallBusiness"
    text = (item["title"] + " " + item["link"]).lower()
    if "wordpress" in text or "wp-engine" in text:
        hashtags += " #WordPress"

    # Mastodon counts any link as 23 characters; trim the fact, never the link or tags.
    fixed = len(title_clean) + 23 + len(hashtags) + len("\n\n\n\nFull guide: \n\n")
    room = max(60, 490 - fixed)
    if len(fact) > room:
        fact = fact[:room - 3].rsplit(" ", 1)[0] + "..."
    return f"{title_clean}\n\n{fact}\n\nFull guide: {utm_link}\n\n{hashtags}"


def post_to_mastodon(status_text):
    instance = os.environ["MASTODON_INSTANCE"].rstrip("/")
    token = os.environ["MASTODON_TOKEN"]

    r = requests.post(
        f"{instance}/api/v1/statuses",
        headers={"Authorization": f"Bearer {token}"},
        json={"status": status_text, "visibility": VISIBILITY},
        timeout=30,
    )
    if r.status_code not in (200, 201):
        raise RuntimeError(f"Mastodon API error {r.status_code}: {r.text}")
    data = r.json()
    print("Posted to Mastodon:", data.get("url"))


def main():
    posted = load_posted()
    item = fetch_newest_unposted(set(posted))
    print("Selected page for Mastodon:", item["title"], item["link"])

    status_text = build_post(item)
    post_to_mastodon(status_text)

    posted.append(item["link"])
    save_posted(posted)


if __name__ == "__main__":
    main()
