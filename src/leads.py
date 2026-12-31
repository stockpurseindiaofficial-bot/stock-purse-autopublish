"""Public alerts are leads only. Never publish their wording."""

from datetime import datetime, timedelta
import requests, re
from bs4 import BeautifulSoup


def redbox(now):
    r = requests.get("https://t.me/s/indiaredboxglobal", timeout=12)
    r.raise_for_status()
    items = BeautifulSoup(r.content, "html.parser").select(".tgme_widget_message")
    if not items:
        raise ValueError("Redbox unavailable")
    leads = []
    for item in items:
        t = item.select_one("time[datetime]")
        body = item.select_one(".tgme_widget_message_text")
        if not t or not body:
            continue
        if (
            not timedelta(0)
            <= now - datetime.fromisoformat(t["datetime"])
            <= timedelta(minutes=90)
        ):
            continue
        title = body.get_text(" ", strip=True).split(":")[0].upper()
        if 3 <= len(title) <= 60:
            leads.append(title)
    print("Redbox leads", len(leads))
    return leads


def match(e, leads):
    name = re.sub(r"\b(LIMITED|LTD|INDIA)\b", "", " " + e["name"].upper()).strip()
    return any(
        len(name) > 3 and (name == lead or name.startswith(lead + " "))
        for lead in leads
    )
