import json
from pathlib import Path
from src.collectors.nse_client import ExchangeClient
from config.settings import MIN_BULK_DEAL_CR, MIN_PROMOTER_BUY_CR

MARQUEE_FILE = Path(__file__).resolve().parent.parent.parent / "config" / "marquee_investors.json"

def _load_watchlist() -> list[str]:
    cfg = json.loads(MARQUEE_FILE.read_text(encoding="utf-8"))
    return [n.lower() for n in cfg["marquee_individuals"] + cfg["top_mutual_funds_and_fiis"]]

def filter_high_conviction_bulk_block_deals(deals: list[dict]) -> list[dict]:
    """
    Strictly filters daily Bulk & Block Deals so we ONLY post:
    - Promoters
    - Famous Marquee Investors
    - Top Mutual Funds / Sovereign FIIs
    Drops all noisy day-traders / HFT firms.
    """
    watchlist = _load_watchlist()
    kept = []
    for d in deals:
        client_name = (d.get("client_name") or "").lower()
        value_cr = float(d.get("value_cr", 0) or 0)
        is_promoter = bool(d.get("is_promoter", False))
        matched = is_promoter or any(w in client_name for w in watchlist)
        if matched and value_cr >= MIN_BULK_DEAL_CR:
            kept.append(d)
    kept.sort(key=lambda x: float(x.get("value_cr", 0)), reverse=True)
    return kept

def fetch_promoter_open_market_buys() -> list[dict]:
    """Fetches NSE Insider Trading (PIT) filings and filters for Promoter open-market buys >= ₹5 Cr."""
    client = ExchangeClient()
    data = client.get_nse_json("corporates-pit")
    buys = []
    for row in data.get("data", []):
        cat = (row.get("personCategory") or "").lower()
        txn = (row.get("tdpTransactionType") or "").lower()
        val = float(row.get("secVal", 0) or 0) / 1e7  # INR to ₹ Cr
        if "promoter" in cat and "buy" in txn and val >= MIN_PROMOTER_BUY_CR:
            buys.append({
                "symbol": row.get("symbol", ""),
                "company_name": row.get("company", ""),
                "promoter_name": row.get("acqName", ""),
                "value_cr": round(val, 2),
                "shares": row.get("secAcq", ""),
                "source_url": "https://www.nseindia.com/companies-listing/corporate-filings-insider-trading",
            })
    return buys

def build_mf_monthly_consensus(holdings_rows: list[dict]) -> dict:
    """
    Aggregates monthly AMFI/MF portfolio disclosure rows into the 3-Cap x 4-Action matrix:
    Large Cap / Mid Cap / Small Cap -> Fresh Entry, Complete Exit, Stake Increased, Stake Reduced
    ranked by the highest number of Mutual Funds taking the action.
    """
    matrix = {}
    for cap in ("Large Cap", "Mid Cap", "Small Cap"):
        sub = [r for r in holdings_rows if r.get("cap") == cap]
        def _top(action_key: str) -> list[dict]:
            filtered = [r for r in sub if r.get("action") == action_key]
            filtered.sort(key=lambda x: (int(x.get("mf_count", 0)), float(x.get("value_cr", 0))), reverse=True)
            return [
                {"stock": r["stock"], "detail": f"{r['mf_count']} MFs (₹{r['value_cr']:,.0f} Cr)"}
                for r in filtered[:4]
            ]
        matrix[cap] = {
            "cap_category": cap,
            "fresh_entry": _top("fresh_entry"),
            "complete_exit": _top("complete_exit"),
            "stake_increased": _top("stake_increased"),
            "stake_reduced": _top("stake_reduced"),
        }
    return matrix
