"""Fail closed on order size, attribution and an unavailable filing."""

import re
from decimal import Decimal
from urllib.parse import urlparse
from bs4 import BeautifulSoup
from datetime import datetime
import requests


def rbi_items(html, now):
    soup = BeautifulSoup(html, "html.parser")
    cards = soup.select(".card")
    seen = set()
    parsed = 0
    for card in cards:
        title = card.select_one('a.card__title[href^="/press-releases/"]')
        stamp = card.select_one(".card__date")
        if not title or not stamp:
            continue
        path = title["href"]
        if not re.fullmatch(r"/press-releases/[\w-]+", path):
            continue
        for fmt in ("%d/%m/%Y", "%B %d, %Y", "%b %d, %Y"):
            try:
                date = datetime.strptime(stamp.get_text(strip=True), fmt).date()
                break
            except ValueError:
                continue
        else:
            continue
        parsed += 1
        if date != now.date() or path in seen:
            continue
        seen.add(path)
        for extra in title.select(".sr-only"):
            extra.decompose()
        yield " ".join(title.stripped_strings), "https://www.rbi.org.in" + path
    if not parsed:
        raise ValueError("RBI press release layout unavailable")
    print("RBI official releases", parsed, "today", len(seen))


def extract_order(text):
    if re.search(
        r"(?i)\b(?:JV|consortium|joint venture|cancelled|termination|withdrawn|not received|bidder|proposed|subsidiary|including earlier)\b",
        text,
    ):
        return
    results = set()
    for match in re.finditer(
        r"(?i)(?:₹|rs\.?|inr)\s*([\d,]+(?:\.\d+)?)\s*(crores?|cr\b|lakhs?|million|billion)?",
        text,
    ):
        context = text[max(0, match.start() - 120) : match.start()]
        if not re.search(
            r"(?i)\b(?:contract|order|orders|award|loa|consideration|contract value)\b",
            context,
        ):
            continue
        value = Decimal(match[1].replace(",", ""))
        unit = (match[2] or "").lower()
        if not unit and value < 1000000:
            continue
        factor = (
            1
            if unit.startswith("cr")
            else Decimal(".01")
            if unit.startswith("lakh")
            else Decimal(".1")
            if unit == "million"
            else 100
            if unit == "billion"
            else Decimal("0.0000001")
        )
        results.add(round(value * factor, 2))
    if len(results) == 1:
        amount = results.pop()
        if 0 < amount < 1000000:
            return f"₹{amount:,.2f} Cr"


def order_details(e):
    url = e["url"]
    if urlparse(url).hostname not in (
        "www.bseindia.com",
        "nsearchives.nseindia.in",
        "nsearchives.nseindia.com",
    ) or not url.lower().endswith(".pdf"):
        return
    import io
    from pypdf import PdfReader

    with requests.get(url, timeout=9, allow_redirects=False, stream=True) as r:
        r.raise_for_status()
        data = bytearray()
        for block in r.iter_content(65536):
            data.extend(block)
            if len(data) > 6000000:
                return
    if not data.startswith(b"%PDF"):
        return
    pdf = PdfReader(io.BytesIO(data))
    if len(pdf.pages) > 8:
        return
    text = " ".join(" ".join(p.extract_text() for p in pdf.pages).split())
    if not re.search(r"(?i)\b(received|awarded|secured|bagged|won|receipt)\b", text):
        return
    amount = extract_order(text)
    if not amount:
        return
    from src.materiality import order_reason
    reason = order_reason(text, amount)
    if not reason:
        return
    name = re.sub(
        r"(?i)\s*(?:limited|ltd\.?)?(?:\s*\(\d{6}\))?$", "", e["name"]
    ).strip()
    durations = set(re.findall(r"(?i)\b(\d{1,3}) (?:calendar )?months\b", text))
    detail = (
        "Execution • " + durations.pop() + " months"
        if len(durations) == 1
        else "Order value as disclosed"
    )
    if re.search(r"(?i)excluding (?:applicable )?GST", text):
        detail += " • Excl. GST"
    e.update(
        tag="Order win",
        name=name,
        metric=amount,
        lines=[reason, detail],
        summary=(f"{name}కి {amount} ఆర్డర్ వచ్చింది.", f"{name} won {amount} • {reason} • {detail}"),
        visual="order",
        strict=True,
    )
    return e
