from datetime import datetime, timezone, timedelta
from src.collectors.nse_client import ExchangeClient

IST = timezone(timedelta(hours=5, minutes=30))

def fetch_fii_dii_daily() -> dict:
    """Fetches daily NSE provisional FII/FPI & DII cash market flows."""
    client = ExchangeClient()
    rows = client.get_nse_json("fiidiiTradeReact")
    fii_net, dii_net, trade_date = 0.0, 0.0, datetime.now(IST).strftime("%d %b %Y")
    for row in rows:
        cat = (row.get("category") or "").upper()
        net = float(str(row.get("netValue", "0")).replace(",", ""))
        if "FII" in cat or "FPI" in cat:
            fii_net = net
            trade_date = row.get("date", trade_date)
        elif "DII" in cat:
            dii_net = net
    return {
        "fii_net_cr": fii_net,
        "dii_net_cr": dii_net,
        "fii_mtd_cr": fii_net,
        "dii_mtd_cr": dii_net,
        "date_label": trade_date.upper(),
        "source_label": "NSE India Provisional FII/DII Data (nseindia.com)",
        "source_url": "https://www.nseindia.com/reports/fii-dii",
    }
