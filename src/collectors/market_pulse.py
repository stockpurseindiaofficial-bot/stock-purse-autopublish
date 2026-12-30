from datetime import datetime, timezone, timedelta
from config.settings import MIN_INTRADAY_MOVE_PCT
from src.collectors.nse_client import ExchangeClient

IST = timezone(timedelta(hours=5, minutes=30))

def fetch_indices_snapshot() -> dict:
    """Fetches live Nifty 50, Nifty Bank, and India VIX snapshot from NSE."""
    client = ExchangeClient()
    data = client.get_nse_json("allIndices")
    wanted = {"NIFTY 50", "NIFTY BANK", "NIFTY MIDCAP 100", "INDIA VIX"}
    indices = []
    nifty_change = 0.0
    for row in data.get("data", []):
        name = row.get("index", "")
        if name in wanted:
            chg = float(row.get("variation", 0) or 0)
            pct = float(row.get("percentChange", 0) or 0)
            if name == "NIFTY 50":
                nifty_change = chg
            indices.append({
                "name": name,
                "level": f"{float(row.get('last', 0)):,.2f}",
                "change": f"{'+' if chg >= 0 else ''}{chg:,.2f}",
                "pct": f"{'+' if pct >= 0 else ''}{pct:.2f}%",
            })
    now = datetime.now(IST)
    return {
        "direction": "UP" if nifty_change >= 0 else "DOWN",
        "indices": indices,
        "date_label": now.strftime("%d %b %Y • %I:%M %p IST").upper(),
        "source_label": "NSE India (nseindia.com)",
        "source_url": "https://www.nseindia.com/market-data/live-market-indices",
    }

def scan_sharp_intraday_movers(min_pct: float = MIN_INTRADAY_MOVE_PCT) -> list[dict]:
    """
    Scans NSE Nifty 500 for sharp crashes or rallies (>= ±10% intraday)
    so big drops (like a 28% morning crash) are caught within minutes.
    """
    client = ExchangeClient()
    data = client.get_nse_json("equity-stockIndices", params={"index": "NIFTY 500"})
    alerts = []
    for row in data.get("data", []):
        sym = row.get("symbol", "")
        if not sym or sym == "NIFTY 500":
            continue
        pct = float(row.get("pChange", 0) or 0)
        if abs(pct) >= min_pct:
            alerts.append({
                "symbol": sym,
                "company_name": row.get("meta", {}).get("companyName", sym),
                "last_price": float(row.get("lastPrice", 0) or 0),
                "pct_change": pct,
                "sentiment": "POSITIVE" if pct > 0 else "NEGATIVE",
                "source_url": f"https://www.nseindia.com/get-quotes/equity?symbol={sym}",
            })
    alerts.sort(key=lambda x: abs(x["pct_change"]), reverse=True)
    return alerts
