import json
import os
import re
import xml.etree.ElementTree as ET
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

FEED_URL = "https://webhostlens.com/feed.xml"
POSTED_FILE = "posted_devto.json"
PUBLISH_LIVE = True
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


def build_markdown(item):
    title_clean = clean_title(item["title"])
    utm_link = f"{item['link']}?utm_source=devto&utm_medium=article"
    sections_md = []

    try:
        r = requests.get(item["link"], timeout=25)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")
        main = soup.find("main") or soup.find("article") or soup.body
        if main:
            for h2 in main.find_all("h2"):
                heading = clean_text(h2.get_text())
                if not heading or any(s in heading.lower() for s in ["related", "table of contents", "faq", "comment"]):
                    continue
                paras = []
                for sib in h2.find_next_siblings():
                    if sib.name in ["h1", "h2"]:
                        break
                    if sib.name == "p":
                        txt = clean_text(sib.get_text())
                        if len(txt) > 25:
                            paras.append(txt)
                    elif sib.name in ["ul", "ol"]:
                        bullets = [f"- {clean_text(li.get_text())}" for li in sib.find_all("li") if len(clean_text(li.get_text())) > 10]
                        if bullets:
                            paras.append("\n".join(bullets[:5]))
                    if len(paras) >= 2:
                        break
                if paras:
                    sections_md.append(f"## {heading}\n\n" + "\n\n".join(paras))
                if len(sections_md) >= 4:
                    break
    except Exception as e:
        print("Page parse fallback:", e)

    body = (
        f"{item['summary']}\n\n"
        + ("\n\n".join(sections_md) + "\n\n" if sections_md else "")
        + f"---\n\n*Originally published on [Web Host Lens]({utm_link}). "
        f"Check current renewal pricing and full comparison tables in the original guide.*"
    )
    return title_clean, body


def devto_tags(item):
    """Dev.to allows at most 4 lowercase alphanumeric tags; pick them from the page type."""
    section = urlparse(item["link"]).path.strip("/").split("/")[0]
    text = (item["title"] + " " + item["link"]).lower()
    tags = ["webdev", "hosting"]
    if "wordpress" in text or "wp-engine" in text or "wp engine" in text:
        tags.append("wordpress")
    if section == "tutorials":
        tags += ["tutorial", "beginners"]
    elif section == "providers":
        tags.append("review")
    elif "domain" in text or "dns" in text:
        tags.append("dns")
    elif "backup" in text or "security" in text:
        tags.append("security")
    elif section in ("services", "countries", "markets"):
        tags.append("cloud")
    return list(dict.fromkeys(tags))[:4]


def publish_to_devto(item, title_clean, body_md):
    tags = devto_tags(item)
    payload = {
        "article": {
            "title": title_clean,
            "published": PUBLISH_LIVE,
            "body_markdown": body_md,
            "tags": tags,
            "canonical_url": clean_url(item["link"]),
            "description": item["summary"][:150],
        }
    }
    headers = {
        "api-key": os.environ["DEVTO_API_KEY"],
        "Content-Type": "application/json",
    }
    r = requests.post("https://dev.to/api/articles", json=payload, headers=headers, timeout=30)
    if r.status_code not in (200, 201):
        raise RuntimeError(f"Dev.to API error {r.status_code}: {r.text}")
    data = r.json()
    print("Created Dev.to article:", data.get("url"), "| published_at:", data.get("published_at"), "| tags:", tags)


def main():
    posted = load_posted()
    item = fetch_newest_unposted(set(posted))
    print("Selected page for Dev.to:", item["title"], item["link"])

    title_clean, body_md = build_markdown(item)
    publish_to_devto(item, title_clean, body_md)

    posted.append(item["link"])
    save_posted(posted)


if __name__ == "__main__":
    main()
