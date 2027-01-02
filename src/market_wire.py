"""Evidence gates for the five-minute loop. No social post is itself evidence."""

from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor
from email.utils import parsedate_to_datetime
from urllib.parse import urlparse, quote
import re
import xml.etree.ElementTree as ET
import requests
from src.bulletins import event, IST

WIRES = {
    "BBC": (
        "https://feeds.bbci.co.uk/news/world/rss.xml",
        ("www.bbc.com", "www.bbc.co.uk"),
    ),
    "Sky": ("https://feeds.skynews.com/feeds/rss/world.xml", ("news.sky.com",)),
    "AJ": ("https://www.aljazeera.com/xml/rss/all.xml", ("www.aljazeera.com",)),
    "CNBC": (
        "https://www.cnbc.com/id/100727362/device/rss/rss.html",
        ("www.cnbc.com",),
    ),
}
# Match a specific actor, action and target in two separate publishers' headlines.
RULES = [
    (
        r"(?:US|Israel|US and Israel|US-Israel|US, Israel) (?:strikes?|attacks?|bombs?|launch(?:es)? (?:new |joint |fresh )*(?:air)?strikes (?:on|against)) Iran\b",
        "Strikes on Iran",
        "ఇరాన్‌పై దాడులు",
        "Oil supply risk",
        "Gulf shipping and oil import costs",
    ),
    (
        r"Iran (?:strikes|attacks|launches (?:missiles|strikes) (?:at|on|against)) Israel\b",
        "Iran strikes Israel",
        "ఇజ్రాయెల్‌పై ఇరాన్ దాడి",
        "Regional escalation",
        "Watch oil and freight costs",
    ),
    (
        r"Iran (?:attacks|strikes|launches (?:missiles|strikes) (?:on|at|against)) (?:the )?Gulf (?:states|nations|countries)",
        "Iran strikes Gulf states",
        "గల్ఫ్ దేశాలపై ఇరాన్ దాడులు",
        "Gulf supply risk",
        "Watch tanker routes and shipping costs",
    ),
    (
        r"(?:OPEC\+|OPEC and allies) (?:agrees? to cut|cuts?) (?:oil )?(?:production|output)",
        "OPEC+ output cut",
        "చమురు ఉత్పత్తి తగ్గించేందుకు ఒపెక్ ప్లస్ నిర్ణయం",
        "Supply policy",
        "Watch oil import costs",
    ),
    (
        r"(?:OPEC\+|OPEC and allies) (?:agrees? to raise|raises?|increases?) (?:oil )?(?:production|output)",
        "OPEC+ output increase",
        "చమురు ఉత్పత్తి పెంచేందుకు ఒపెక్ ప్లస్ నిర్ణయం",
        "Supply policy",
        "Watch crude import prices",
    ),
    (
        r"Iran (?:closes|blocks|shuts) (?:the )?Strait of Hormuz\b",
        "Iran blocks Hormuz",
        "హార్ముజ్ మార్గాన్ని ఇరాన్ మూసింది",
        "Oil transit risk",
        "Gulf cargoes may face delays",
    ),
    (
        r"Iran reopens (?:the )?Strait of Hormuz\b",
        "Iran reopens Hormuz",
        "హార్ముజ్ మార్గాన్ని ఇరాన్ తెరిచింది",
        "Oil transit",
        "Watch tanker traffic and freight rates",
    ),
    (
        r"(?:US and Iran|Iran and US) (?:agree to|agree|announce|reach) (?:a )?(?:new |temporary )?ceasefire\b",
        "US–Iran ceasefire deal",
        "అమెరికా, ఇరాన్ కాల్పుల విరమణకు అంగీకరించాయి",
        "Agreement announced",
        "Watch Gulf oil shipping",
    ),
    (
        r"(?:US|Trump) (?:imposes|levies) (?:new )?tariffs on (?:India|Indian imports)\b",
        "US tariffs on India",
        "భారత్‌పై అమెరికా టారిఫ్‌లు విధించింది",
        "Trade policy",
        "Check product coverage and exemptions",
    ),
    (
        r"(?:US|Trump) (?:imposes|announces) (?:new )?sanctions on (?:Russian oil|Russia.s oil)",
        "US sanctions on Russian oil",
        "రష్యా ఆయిల్‌పై అమెరికా ఆంక్షలు",
        "Supply risk",
        "Watch crude sourcing costs for India",
    ),
]


def report_id(title):
    title = title.replace("U.S.", "US").strip()
    if re.search(
        r"\?|\b(if|could|may|might|not|denies|claim\w*|would|plans?|reportedly|rumou?r|says|said|warns?|unless|threatens?|after|before|since|recap|last year|anniversary|how|why|live|updates)\b",
        title,
        re.I,
    ):
        return
    title = re.sub(r"^(?:Breaking|Just in):\s*", "", title, flags=re.I)
    title = re.sub(
        r"\s+(?:as|amid|following|in response to|during|overnight|for the first time|in retaliation for)\b.*$",
        "",
        title,
        flags=re.I,
    )
    title = re.sub(
        r"^(?:US and Israeli|US-Israeli|US-Israel) (?:air)?strikes hit (?:cities across |targets in )?Iran$",
        "US and Israel strike Iran",
        title,
        flags=re.I,
    )
    for n, (pattern, *_) in enumerate(RULES):
        if re.fullmatch(pattern + r"[.!]?", title, re.I):
            return n


def read_wire(name, now):
    url, hosts = WIRES[name]
    resp = requests.get(url, timeout=8, headers={"User-Agent": "Mozilla/5.0"})
    resp.raise_for_status()
    items = ET.fromstring(resp.content).findall(".//item")
    if not items:
        raise ValueError("empty feed")
    found = []
    for item in items:
        try:
            t = parsedate_to_datetime(item.findtext("pubDate", ""))
            link = item.findtext("link", "").strip()
            title = item.findtext("title", "").strip()
            if not (
                t.tzinfo
                and timedelta(0) <= now - t < timedelta(minutes=90)
                and urlparse(link).hostname in hosts
                and link.startswith("https://")
            ):
                continue
            link = link.split("?")[0]
            n = report_id(title)
            if n is not None:
                found.append((n, t, link, name, title))
            elif re.search(
                "Hormuz|Iran|tariff|OPEC|sanctions|crude|Russia|Taiwan", title, re.I
            ):
                print("Global review", name, link[:175])
        except (ValueError, TypeError):
            continue
    print("Global feed", name, len(items), "items", len(found), "matched")
    return found


def pair_reports(rows, now):
    for n, (_, heading, te, metric, note) in enumerate(RULES):
        hits = {r[3]: r for r in sorted(rows, key=lambda r: r[1]) if r[0] == n}
        if len(hits) < 2 or (n == 0 and now.date().isoformat() == "2027-01-02"):
            continue
        a, b = sorted(hits.values(), key=lambda r: r[1])[-2:]
        if b[1] - a[1] > timedelta(minutes=60) or a[2] == b[2]:
            continue
        e = event(
            f"world:{n}:{a[1].astimezone(IST).date()}",
            "World • India watch",
            heading,
            metric,
            [note],
            a[3] + " + " + b[3],
            b[2],
        )
        e.update(
            summary=(te + ".", heading + ". " + note + "."),
            extra_url=a[2],
            visual="trade" if "tariffs" in heading else "oil",
            strict=True,
        )
        yield e


QUOTES = {
    "BZ=F": ("Brent futures", "బ్రెంట్ క్రూడ్", 3, "Oil import costs", "$/barrel"),
    "GC=F": ("Gold futures", "గోల్డ్ ఫ్యూచర్స్", 2, "India also tracks USD/INR", "$/troy oz"),
    "INR=X": ("USD/INR", "డాలర్ రేటు", 1, "Import costs in rupees", "INR per USD"),
    "^GSPC": ("S&P 500", "ఎస్ అండ్ పీ 500", 2, "US equities", "points"),
}


def price_event(sym, m, now):
    name, te, threshold, note, unit = QUOTES[sym]
    t = datetime.fromtimestamp(m["regularMarketTime"], IST)
    if m["symbol"] != sym or not timedelta(0) <= now - t <= timedelta(minutes=20):
        return
    start, end = map(float, (m["previousClose"], m["regularMarketPrice"]))
    if not (0 < start < 1e6 and 0 < end < 1e6):
        return
    change = (end / start - 1) * 100
    if not threshold <= abs(change) < 30:
        return
    session = m["currentTradingPeriod"]["regular"]
    if not session["start"] <= t.timestamp() <= session["end"]:
        return
    move = f"{change:+.2f}%"
    stamp = t.strftime("%d %b %H:%M IST")
    e = event(
        f"quote:{sym}:{session['start']}:{change > 0}",
        name + " • " + t.strftime("%d %b"),
        name,
        move,
        [note],
        "Yahoo Finance",
        "https://finance.yahoo.com/quote/" + quote(sym, safe="") + "/",
    )
    e.update(
        summary=(
            f"{te} గత క్లోజ్‌తో పోలిస్తే {move}.",
            f"{name} {start:,.2f} → {end:,.2f} {unit} • {stamp}",
        ),
        chart=(start, end, "Prev close", t.strftime("%H:%M IST"), unit),
        visual="oil" if sym == "BZ=F" else "price",
        strict=True,
    )
    return e


def fetch_quote(sym, now):
    url = "https://query1.finance.yahoo.com/v8/finance/chart/" + quote(sym, safe="=")
    r = requests.get(
        url,
        params=dict(range="1d", interval="5m"),
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=8,
    )
    r.raise_for_status()
    return price_event(sym, r.json()["chart"]["result"][0]["meta"], now)


def fed(now):
    url = "https://www.federalreserve.gov/feeds/press_monetary.xml"
    r = requests.get(url, timeout=8)
    r.raise_for_status()
    for i in ET.fromstring(r.content).findall(".//item"):
        link = i.findtext("link", "")
        if not re.fullmatch(
            r"https://www.federalreserve.gov/newsevents/pressreleases/monetary\d{8}a.htm",
            link,
        ):
            continue
        if (
            not timedelta(0)
            <= now - parsedate_to_datetime(i.findtext("pubDate"))
            < timedelta(minutes=90)
        ):
            continue
        from bs4 import BeautifulSoup

        page = requests.get(link, timeout=8)
        page.raise_for_status()
        body = " ".join(BeautifulSoup(page.content, "html.parser").stripped_strings)
        match = re.search(
            r"decided to (raise|lower|maintain) the target range for the federal funds rate (?:by [\d/]+ percentage point[s]? )?(?:to |at )?([0-9](?:-\d/\d)?) to ([0-9](?:-\d/\d)?) percent",
            body,
        )
        if match:
            act, lo, hi = match.groups()
            verb, tel = {
                "raise": ("hiked", "పెంచింది"),
                "lower": ("cut", "తగ్గించింది"),
                "maintain": ("held", "మార్చలేదు"),
            }[act]
            rate = f"{lo.replace('-', ' ')}% – {hi.replace('-', ' ')}%"
            e = event(
                link,
                "US monetary policy",
                "Federal Reserve",
                rate,
                ["Target range • " + verb],
                "Federal Reserve",
                link,
            )
            e.update(
                summary=(
                    f"అమెరికా ఫెడ్ వడ్డీ రేటు {tel}.",
                    f"Fed {verb} • {rate} target range.",
                ),
                visual="rates",
                strict=True,
            )
            return e


def global_news(now):
    rows = []
    with ThreadPoolExecutor(max_workers=10) as pool:
        jobs = {name: pool.submit(read_wire, name, now) for name in WIRES}
        jobs.update({s: pool.submit(fetch_quote, s, now) for s in QUOTES})
        jobs["Fed"] = pool.submit(fed, now)
        for name, future in jobs.items():
            try:
                result = future.result()
                if name in WIRES:
                    rows.extend(result)
                elif result:
                    yield result
            except Exception as exc:
                print("::warning::Global source unavailable", name, type(exc).__name__)
    yield from pair_reports(rows, now)
