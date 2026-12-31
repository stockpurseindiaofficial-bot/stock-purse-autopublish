"""Public news is a lead, never a publishable source on its own."""

from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime
from concurrent.futures import ThreadPoolExecutor
import requests, re
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup

SOURCES = {
    "Redbox": "https://t.me/s/indiaredboxglobal",
    "Moneycontrol": "https://t.me/s/moneycontrolcom",
    "Mint": "https://t.me/s/livemint",
    "CNBC-TV18": "https://t.me/s/cnbc_tv18",
    "ET Markets": "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms",
    "BusinessLine": "https://www.thehindubusinessline.com/markets/feeder/default.rss",
}


def read_feed(url):
    r = requests.get(url, timeout=9, headers={"User-Agent": "Mozilla/5.0"})
    r.raise_for_status()
    if url.startswith("https://t.me/"):
        for item in BeautifulSoup(r.content, "html.parser").select(
            ".tgme_widget_message"
        ):
            t = item.select_one("time[datetime]")
            body = item.select_one(".tgme_widget_message_text")
            if t and body:
                yield (
                    datetime.fromisoformat(t["datetime"]),
                    body.get_text(" ", strip=True),
                )
    else:
        for item in ET.fromstring(r.content).findall(".//item"):
            if item.findtext("pubDate") and item.findtext("title"):
                yield (
                    parsedate_to_datetime(item.findtext("pubDate")),
                    item.findtext("title"),
                )


def monitor(now):
    def fetch(pair):
        name, url = pair
        try:
            rows = list(read_feed(url))
            if not rows:
                raise ValueError("empty feed")
            fresh = [
                s[:360].upper()
                for t, s in rows
                if t.tzinfo and timedelta(0) <= now - t <= timedelta(minutes=90)
            ]
            print(
                name, "leads", len(fresh), "latest", max(t for t, _ in rows).isoformat()
            )
            return fresh
        except Exception as exc:
            print("::warning::Lead feed unavailable", name, type(exc).__name__)
            return []

    with ThreadPoolExecutor(max_workers=6) as pool:
        return list(
            dict.fromkeys(
                s for group in pool.map(fetch, SOURCES.items()) for s in group
            )
        )


def match(e, leads):
    name = re.sub(r"\s+(?:LIMITED|LTD)\.?$", "", e["name"].upper()).strip()
    return any(
        len(term) > 3
        and any(re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", s) for s in leads)
        for term in (name, e.get("symbol") or "")
    )
