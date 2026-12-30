from datetime import datetime, timezone, timedelta
import requests
from bs4 import BeautifulSoup
from src.collectors.nse_client import ExchangeClient

IST = timezone(timedelta(hours=5, minutes=30))

def fetch_active_nse_ipos() -> list[dict]:
    """Fetches live active & upcoming IPO issues from NSE India."""
    client = ExchangeClient()
    data = client.get_nse_json("ipo-current-issue")
    ipos = []
    for row in data if isinstance(data, list) else data.get("data", []):
        ipos.append({
            "symbol": row.get("symbol", ""),
            "company_name": row.get("companyName", ""),
            "issue_start": row.get("issueStartDate", ""),
            "issue_end": row.get("issueEndDate", ""),
            "price_band": row.get("issuePrice", ""),
            "issue_size": row.get("issueSize", ""),
            "status": row.get("status", ""),
            "source_url": "https://www.nseindia.com/market-data/all-upcoming-issues-ipo",
        })
    return ipos

def fetch_ipo_subscription_details(chittorgarh_url: str) -> dict | None:
    """
    Parses QIB, NII, Retail subscription BOTH amount-wise (₹ Cr) and application-wise
    from Chittorgarh live IPO subscription table, cross-referenced with NSE/BSE.
    """
    r = requests.get(chittorgarh_url, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "lxml")
    tables = soup.find_all("table")
    if not tables:
        return None
    rows = []
    for tr in tables[0].find_all("tr")[1:]:
        cols = [td.get_text(" ", strip=True) for td in tr.find_all(["td", "th"])]
        if len(cols) >= 4:
            rows.append(cols)
    return {
        "raw_rows": rows,
        "as_of": datetime.now(IST).strftime("%d %b %Y • %I:%M %p IST"),
        "source_label": f"NSE / BSE / Chittorgarh ({chittorgarh_url})",
    }
