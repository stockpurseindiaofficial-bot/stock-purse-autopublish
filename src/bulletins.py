"""Only source-backed events reach the Telugu publisher. All dates are IST."""

import re, io, json, math
from pathlib import Path
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from urllib.parse import urlparse, urlencode, urljoin
from email.utils import parsedate_to_datetime
import xml.etree.ElementTree as ET
import requests
from bs4 import BeautifulSoup
from src.collectors.nse_client import ExchangeClient, HEADERS
from config.settings import MIN_BULK_DEAL_CR

IST = ZoneInfo("Asia/Kolkata")
NSE = "https://www.nseindia.com/api/"
client = ExchangeClient()
get = client.get_nse_json
watch = json.loads(Path("config/marquee_investors.json").read_text())
names = [n for group in watch.values() for n in group]


def normalized(value):
    return " ".join(re.findall(r"\w+", value.casefold().replace("&", " and ")))


# Match longest first. Search hits are not proof of personal ownership.
_lookup = sorted(((f" {normalized(n)} ", n) for n in names), key=lambda p: -len(p[0]))


def watched(s):
    text = f" {normalized(s)} "
    return next((name for token, name in _lookup if token in text), None)


def archive_deals(snapshot, now):
    """Record every public NSE deal before editorial filters. Keep the legal client name."""
    import os
    if os.getenv("GITHUB_ACTIONS") != "true":
        return
    from src.delivery import cfg, persist
    if cfg.DRY_RUN:
        return
    by_day = {}
    for kind in ("BULK", "BLOCK"):
        for row in snapshot.get(kind + "_DEALS_DATA", []):
            try:
                day = dateof(row["date"])
                if not 0 <= (now.date() - day).days <= 5:
                    continue
                party = row["clientName"].strip()
                qty, price = number(row["qty"]), number(row["watp"])
                by_day.setdefault(day, []).append(dict(
                    type=kind, client=party, symbol=row["symbol"], side=row["buySell"],
                    quantity=qty, average_price=price, value_inr=round(qty*price, 2),
                    watch_hit=watched(party),
                ))
            except (ValueError, TypeError, KeyError, AttributeError):
                print("::warning::Malformed NSE deal row")
    for day, rows in by_day.items():
        path = Path("state/deals") / f"{day}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        rows.sort(key=lambda r: (r["client"], r["symbol"], r["type"], r["side"], r["quantity"], r["average_price"]))
        data = json.dumps(dict(date=str(day), source=NSE+"snapshot-capital-market-largedeal",
                               deals=rows), indent=2, ensure_ascii=False)
        if path.exists():
            old = path.read_text()
            if old == data or len(json.loads(old)["deals"]) > len(rows):
                continue
        path.write_text(data)
        persist(path)


def dateof(s):
    for fmt in (
        "%d-%b-%Y",
        "%d-%m-%Y",
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%d %b %Y",
        "%d %b, %Y",
        "%d-%B-%Y",
    ):
        try:
            return datetime.strptime(str(s).replace(" +0530", "").strip(), fmt).date()
        except ValueError:
            pass
    raise ValueError(f"Unexpected date {s}")


def number(v):
    n = float(str(v).replace(",", ""))
    if not math.isfinite(n):
        raise ValueError(v)
    return n


def event(key, tag, name, metric, lines, source, url, symbol=None):
    if not name or not metric or not url.startswith("https://"):
        raise ValueError("Incomplete event")
    return dict(
        key=key,
        tag=tag,
        name=name,
        metric=metric,
        lines=lines,
        source=source,
        url=url,
        symbol=symbol,
    )


def deals(now):
    path = "snapshot-capital-market-largedeal"
    d = get(path)
    try:
        archive_deals(d, now)
    except Exception as exc:
        print("::warning::Deal archive unavailable", type(exc).__name__)
    import csv

    response = requests.get(
        "https://nsearchives.nseindia.in/content/equities/EQUITY_L.csv",
        headers=HEADERS,
        timeout=15,
    )
    response.raise_for_status()
    companies = {
        row[0]: row[1] for row in csv.reader(response.text.splitlines()) if len(row) > 1
    }
    for kind, label in [("BULK", "Bulk"), ("BLOCK", "Block")]:
        for r in d[kind + "_DEALS_DATA"]:
            day = dateof(r["date"])
            if not 1 <= (now.date() - day).days <= 5:
                continue
            party = r["clientName"].strip()
            side = {"BUY": "కొనుగోలు", "SELL": "అమ్మకం"}.get(r["buySell"].upper())
            qty, price = number(r["qty"]), number(r["watp"])
            value = qty * price / 1e7
            if (
                not side
                or value <= 0
                or (value < MIN_BULK_DEAL_CR and not watched(party))
                or not (watched(party) or "MUTUAL FUND" in party.upper())
            ):
                continue
            yield event(
                f"{kind}:{day}:{party}:{side}:{r['symbol']}:{qty}:{price}",
                f"{label} Deal • {day:%d %b}",
                companies.get(r["symbol"], r["name"]),
                f"{r['buySell'].title()} • ₹{value:,.2f} Cr",
                [party, f"{qty:,.0f} Shares • Avg Price ₹{price:,.2f}"],
                "NSE • " + kind,
                NSE + path,
                r["symbol"],
            )


def market(now, mode):
    if mode == "flows":
        rows = get("fiidiiTradeReact")
        flows = {
            r["category"].split("/")[0]: number(r["netValue"])
            for r in rows
            if dateof(r["date"]) == now.date()
        }
        if not {"FII", "DII"} <= flows.keys():
            return
        yield event(
            "flows" + str(now.date()),
            "Provisional Data",
            "Cash Market",
            "Net Flows",
            [f"{k}  ₹{flows[k]:+,.2f} Cr" for k in ("FII", "DII")],
            "NSE • FII/DII",
            NSE + "fiidiiTradeReact",
        )
        return
    d = get("allIndices")
    t = datetime.strptime(d["timestamp"][:17], "%d-%b-%Y %H:%M").replace(tzinfo=IST)
    if not timedelta(0) <= now - t < timedelta(minutes=35):
        return
    if t.hour * 60 + t.minute < {"pre": 540, "open": 555, "close": 930}[mode]:
        return
    rows = {r["index"]: r for r in d["data"]}
    lines, moves = [], []
    for k in ["NIFTY 50", "NIFTY BANK", "NIFTY MIDCAP 100", "INDIA VIX"]:
        r = rows[k]
        v = number(r["open" if mode == "open" else "last"])
        prev = number(r["previousClose"])
        if min(v, prev) <= 0:
            return
        delta = round(v - prev, 2) or 0.0
        pct = 100 * delta / prev
        change = f"{delta:+,.2f}" if delta else "0.00"
        percent = f"{pct:+.2f}%" if delta else "0.00%"
        if delta and abs(pct) < 0.005:
            percent = f"{pct:+.4f}%"
        moves.append((k, f"{v:,.2f}", delta, change, percent))
        lines.append(f"{k}  {v:,.2f}  {change} pts ({percent})")
    bulletin = event(
        mode + str(now.date()),
        {"pre": "Pre-Market • Indicative", "open": "Market Open", "close": "Market Close"}[
            mode
        ],
        "మార్కెట్ ఓపెనింగ్" if mode == "open" else f"Indices • {t:%H:%M} IST",
        "vs Previous Close",
        lines,
        "NSE • Indices",
        NSE + "allIndices",
    )
    bulletin["moves"] = moves
    yield bulletin


def latest(s, now):
    try:
        t = datetime.strptime(s, "%d-%b-%Y %H:%M:%S").replace(tzinfo=IST)
    except ValueError:
        try:
            t = parsedate_to_datetime(s)
            if not t.tzinfo:
                t = t.replace(tzinfo=IST)
        except ValueError:
            return dateof(s) == now.date()
    return timedelta(0) <= now - t <= timedelta(minutes=90)


topics = [
    (
        r"award(?:ing)? of (?:order|contract)|orders? received|bagged|receipt of (?:a |an )?(?:order|contract|letter of award)",
        "New Order",
    ),
    (
        r"open market purchase|acquisition of shares|stake acquisition|preferential allotment|acquisition of stake",
        "Stake Update",
    ),
    (
        r"\bacquisition\b|\bmerger\b|scheme of arrangement|demerger",
        "M&A Update",
    ),
    (r"buy.?back|bonus issue|stock split|sub.division of shares", "Corporate Action"),
    (r"usfda|us fda|drug approval", "Pharma Update"),
    (
        r"monetary policy|repo rate|cash reserve ratio|financial stability report",
        "RBI Update",
    ),
    (
        r"framework for|mutual funds? regulations|index derivatives|margin requirements|short selling",
        "Regulatory Update",
    ),
    (
        r"default on payment|insolvency resolution|credit rating downgrade",
        "Debt Update",
    ),
]


def filing(sym, name, text, url, source):
    text = " ".join(text.split())
    if re.search(
        "trading window|newspaper|meeting schedule|loss of share|rumou?r|clarification|investor meet|disclosure under regulation 29\\(2\\)",
        text,
        re.I,
    ):
        return
    investor = watched(text)
    topic = next(
        (label for pattern, label in topics if re.search(pattern, text, re.I)), None
    )
    if investor and re.search(
        "acqui|allot|purchas|invested|stake|subscription to", text, re.I
    ):
        topic = "Investor Filing"
    if source in ("NSE", "BSE"):
        from src.materiality import corporate_topic
        topic = corporate_topic(topic, text, investor)
    if not topic or not text or len(text) > 480:
        return
    yield event(url, source + " • News Update", name, topic, [text], source, url, sym)


def filings(now):
    rows = get(
        "corporate-announcements",
        {
            "index": "equities",
            "from_date": (now - timedelta(minutes=90)).strftime("%d-%m-%Y"),
            "to_date": now.strftime("%d-%m-%Y"),
        },
    )
    for r in reversed(rows):
        url = r.get("attchmntFile") or ""
        if not latest(r["an_dt"], now) or not url.startswith(
            "https://nsearchives.nseindia.in/corporate/"
        ):
            continue
        txt = r.get("voiceSummary") or r.get("attchmntText") or ""
        sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z])", txt)
        brief = " ".join(sentences[:2]) if len(txt) > 360 else txt
        yield from filing(r["symbol"], r["sm_name"], brief, url, "NSE")


feeds = {
    "RBI": "https://www.rbi.org.in/press-releases",
    "SEBI": "https://www.sebi.gov.in/sebirss.xml",
    "BSE": "https://www.bseindia.com/data/xml/announcements.xml",
}


def rss(now, source):
    r = requests.get(feeds[source], headers=HEADERS, timeout=12)
    r.raise_for_status()
    if source=="RBI":
        from src.evidence import rbi_items
        for headline,link in rbi_items(r.content,now):
            yield from filing(None,source,headline,link,source)
        return
    for item in ET.fromstring(r.content).findall(".//item"):
        url = item.findtext("link", "").strip()
        if urlparse(url).hostname != urlparse(
            feeds[source]
        ).hostname or not url.startswith("https://"):
            continue
        if not latest(item.findtext("pubDate", ""), now):
            continue
        if source == "BSE":
            code = item.findtext("scripcode", "")
            if not code.isdigit():
                continue
            yield from filing(
                "BSE-" + code,
                item.findtext("title"),
                item.findtext("description", ""),
                url,
                source,
            )
        else:
            yield from filing(None, source, item.findtext("title", ""), url, source)


def ipo(now, mode, state):
    today = now.date()
    path = (
        "all-upcoming-issues?category=ipo"
        if mode == "tomorrow"
        else "ipo-current-issue"
    )
    rows = get(path)
    for r in rows:
        try:
            if (
                "IPO" not in str(r.get("issueType", "IPO")).upper()
                and "INITIAL PUBLIC" not in str(r["issueType"]).upper()
            ):
                continue
            start, end = dateof(r["issueStartDate"]), dateof(r["issueEndDate"])
            sym, name = r["symbol"].strip(), r["companyName"].strip()
            if not sym or not name:
                continue
            key = f"IPO:{sym}:{start}"
            info = [f"Open {start:%d %b}  •  Close {end:%d %b}"]
            if r.get("issuePrice"):
                info.append("Issue Price " + str(r["issuePrice"]))
            if mode == "tomorrow":
                if start == today + timedelta(days=1):
                    yield event(
                        key + mode,
                        "రేపటి IPO",
                        name,
                        "రేపు Open అవుతోంది",
                        info,
                        "NSE • IPO",
                        NSE + path,
                        sym,
                    )
                continue
            if not start <= today <= end:
                continue
            saved = state.get(key, {})
            if mode == "brief":
                label = (
                    "ఈరోజు Open అవుతోంది"
                    if today == start
                    else "ఈరోజే Last Day"
                    if today == end
                    else "Bidding ఇంకా Open ఉంది"
                )
                if saved and dateof(saved["date"]) < today:
                    day = dateof(saved["date"])
                    prefix = "Day 1" if day == start else day.strftime("%d %b")
                    info.append(
                        f"{prefix} • {saved['time']} వరకు Subscription {saved['ratio']}×"
                    )
                    info += saved["details"]
                yield event(
                    key + str(today) + mode,
                    "IPO Morning Brief",
                    name,
                    label,
                    info,
                    "NSE • IPO",
                    NSE + path,
                    sym,
                )
                continue
            if saved.get("hour") == now.strftime("%Y%m%d%H") and mode == "record":
                continue
            ratio = r.get("noOfTotalMeantcons")
            bids = r.get("noOfSharesBidcons")
            if ratio in (None, "", "-"):
                ratio = r.get("noOfTime")
                bids = r.get("noOfsharesBid")
            if ratio in (None, "", "-") or number(ratio) < 0:
                continue
            ratio = f"{number(ratio):.2f}"
            details = []
            if bids not in (None, "", "-"):
                details.append(f"Shares Bid {number(bids):,.0f}")
            if r.get("noOfSharesOffered") not in (None, "", "-"):
                details.append(f"Shares Offered {number(r['noOfSharesOffered']):,.0f}")
            stamp = now.strftime("%H:%M")
            if saved.get("date") != str(today) or saved.get("hour") != now.strftime(
                "%Y%m%d%H"
            ):
                state[key] = dict(
                    date=str(today),
                    time=stamp,
                    ratio=ratio,
                    details=details,
                    hour=now.strftime("%Y%m%d%H"),
                )
            if mode != "record":
                yield event(
                    key + now.strftime("%Y%m%d%H"),
                    "IPO Update",
                    name,
                    f"{ratio}× Subscription",
                    details + info + [f"{stamp} IST NSE Update"],
                    "NSE • IPO",
                    NSE + path,
                    sym,
                )
        except (KeyError, ValueError, TypeError) as err:
            print("::warning::IPO data withheld", r.get("symbol"), type(err).__name__)


AMC = "https://amc.ppfas.com/downloads/portfolio-disclosure/"


def portfolio(url):
    import openpyxl

    if not url.startswith(AMC):
        raise ValueError("unexpected disclosure host")
    r = requests.get(url, timeout=30)
    r.raise_for_status()
    w = openpyxl.load_workbook(io.BytesIO(r.content), read_only=True, data_only=True)
    data = {}
    active = False
    for row in w.active.values:
        if len(row) < 6:
            continue
        _, name, isin, _, qty, value = row[:6]
        if "listed / awaiting" in str(name).lower():
            active = True
        if active and "sub total" in str(name).lower():
            break
        if (
            active
            and str(isin).startswith("INE")
            and isinstance(qty, (float, int))
            and qty > 0
        ):
            data[isin] = (name, int(qty), number(value))
    w.close()
    if len(data) < 5:
        raise ValueError("Incomplete portfolio")
    return data


def monthly(now):
    r = requests.get(AMC, timeout=20)
    r.raise_for_status()
    links = [
        urljoin(AMC, a["href"])
        for a in BeautifulSoup(r.content, "html.parser").select("a[href]")
    ]
    last = now.date().replace(day=1) - timedelta(days=1)
    prev = last.replace(day=1) - timedelta(days=1)
    for fund, title in [
        ("PPFCF", "Parag Parikh Flexi Cap"),
        ("PPTSF", "Parag Parikh ELSS"),
        ("PPLCF", "Parag Parikh Large Cap"),
    ]:
        urls = [
            next(
                (
                    u
                    for u in links
                    if f"/{fund}_PPFAS_Monthly_Portfolio_Report_{d:%B_%d_%Y}.xlsx" in u
                ),
                None,
            )
            for d in (last, prev)
        ]
        if not all(urls):
            continue
        new, old = map(portfolio, urls)
        changes = []
        for isin in new.keys() | old.keys():
            name, qty, val = new.get(isin, (old.get(isin, [""])[0], 0, 0))
            _, before, prior = old.get(isin, ("", 0, 0))
            if qty == before:
                continue
            action = (
                "కొత్తగా"
                if not before
                else "నిష్క్రమణ"
                if not qty
                else "పెరుగుదల"
                if qty > before
                else "తగ్గుదల"
            )
            changes.append(
                (
                    abs(qty - before) * (val / qty if qty else prior / before),
                    f"{name} • {action} {abs(qty - before):,}",
                )
            )
        if changes:
            yield event(
                f"{fund}{last}",
                "మ్యూచువల్ ఫండ్స్ • " + last.strftime("%b %Y"),
                title,
                "హోల్డింగ్స్‌లో మార్పులు",
                [v for _, v in sorted(changes, reverse=True)[:3]]
                + [f"{prev:%b}తో పోలిస్తే షేర్ల సంఖ్యలో మార్పు. కార్పొరేట్ చర్యల ప్రభావం ఉండవచ్చు."],
                "PPFAS AMC",
                AMC,
            )
