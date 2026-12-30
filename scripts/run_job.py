import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.state_manager import StateManager
from src.analyzer import analyze_stock_event
from src.card_renderer import (
    render_market_open_card,
    render_breaking_news_card,
    render_fii_dii_card,
)
from src.collectors.market_pulse import fetch_indices_snapshot, scan_sharp_intraday_movers
from src.collectors.corporate_filings import fetch_new_bse_filings
from src.collectors.smart_money import fetch_promoter_open_market_buys
from src.collectors.fii_dii_macro import fetch_fii_dii_daily
from src.publishers.dispatcher import dispatch_all

OUT_DIR = Path(__file__).resolve().parent.parent / "published"
OUT_DIR.mkdir(parents=True, exist_ok=True)

def run_market_snapshot(mode: str, state: StateManager):
    snap = fetch_indices_snapshot()
    is_up = snap["direction"] == "UP"
    badge = {
        "premarket": "PRE-MARKET GAP UP" if is_up else "PRE-MARKET GAP DOWN",
        "open": "MARKET OPEN — GREEN" if is_up else "MARKET OPEN — RED",
        "close": "MARKET CLOSE WRAP",
    }[mode]
    snap["badge"] = badge
    snap["headline"] = f"Nifty 50 {'Opens Higher' if is_up else 'Opens Lower'}" if mode != "close" else "Indian Markets Closing Bell"
    snap["subline"] = "Live NSE Index Levels • Verified Exchange Data"
    snap["cues"] = "Tracking Nifty 50, Bank Nifty, Midcap 100 & India VIX live from NSE India."
    img = render_market_open_card(snap, OUT_DIR / f"{mode}_{state.today_key()}.png")
    cap = f"{badge} | Nifty 50 & Bank Nifty Update\n\nSource: NSE India — {snap['source_url']}\n#StockPurse #Nifty50 #IndianStockMarket"
    print(dispatch_all(img, cap))

def run_intraday_scan(state: StateManager):
    # 1. Sharp ±10% crashes / rallies
    for m in scan_sharp_intraday_movers()[:3]:
        key = f"{state.today_key()}_{m['symbol']}_{'UP' if m['pct_change'] > 0 else 'DOWN'}"
        if state.is_seen("mover", key):
            continue
        analysis = analyze_stock_event({
            "company": m["company_name"],
            "headline": f"{m['company_name']} moves {m['pct_change']:+.2f}% intraday to ₹{m['last_price']:,.2f}",
            "summary": f"Sharp intraday move of {m['pct_change']:+.2f}% on NSE.",
            "sources": [{"name": "NSE India", "url": m["source_url"]}],
        })
        if not analysis.get("should_post", True):
            continue
        img = render_breaking_news_card({
            "company_name": m["company_name"],
            "badge": "SHARP RALLY ALERT" if m["pct_change"] > 0 else "SHARP FALL ALERT",
            "sentiment": m["sentiment"],
            "metric_label": "INTRADAY MOVE (NSE)",
            "metric_value": f"{m['pct_change']:+.2f}%",
            "metric_sub": f"Trading near ₹{m['last_price']:,.2f}",
            "bullets": [analysis["verified_reason"]],
            "date_label": state.today_key(),
            "source_label": f"{analysis['source_name']} ({analysis['source_url']})",
        }, OUT_DIR / f"mover_{m['symbol']}_{state.today_key()}.png")
        print(dispatch_all(img, analysis["caption"]))
        state.mark_seen("mover", key)

    # 2. High-impact BSE Corporate Filings (Order wins, Earnings, SEBI/RBI)
    filings = fetch_new_bse_filings(state.data.get("last_bse_filing_id", ""))
    for f in filings[:3]:
        if state.is_seen("bse", f["filing_id"]):
            continue
        analysis = analyze_stock_event(f)
        if not analysis.get("should_post", True):
            continue
        img = render_breaking_news_card({
            "company_name": f["company_name"],
            "badge": "BSE CORPORATE FILING",
            "sentiment": "POSITIVE",
            "metric_label": "EXCHANGE ANNOUNCEMENT",
            "metric_value": f["scrip_code"] or "BSE",
            "metric_sub": f["headline"][:90],
            "bullets": [analysis["verified_reason"]],
            "date_label": state.today_key(),
            "source_label": f"{analysis['source_name']} ({analysis['source_url']})",
        }, OUT_DIR / f"bse_{f['filing_id']}.png")
        print(dispatch_all(img, analysis["caption"]))
        state.mark_seen("bse", f["filing_id"])
    if filings:
        state.data["last_bse_filing_id"] = filings[0]["filing_id"]

def run_fii_dii(state: StateManager):
    data = fetch_fii_dii_daily()
    img = render_fii_dii_card(data, OUT_DIR / f"fii_dii_{state.today_key()}.png")
    cap = (
        f"FII vs DII Daily Cash Flow ({data['date_label']})\n"
        f"FII Net: ₹{data['fii_net_cr']:+,.2f} Cr | DII Net: ₹{data['dii_net_cr']:+,.2f} Cr\n\n"
        f"Source: NSE India — {data['source_url']}\n#StockPurse #FIIDII #IndianStockMarket"
    )
    print(dispatch_all(img, cap))

def run_smart_money(state: StateManager):
    buys = fetch_promoter_open_market_buys()
    for b in buys[:3]:
        key = f"{state.today_key()}_{b['symbol']}_{b['promoter_name']}"
        if state.is_seen("promoter", key):
            continue
        img = render_breaking_news_card({
            "company_name": b["company_name"],
            "badge": "PROMOTER OPEN-MARKET BUY",
            "sentiment": "POSITIVE",
            "metric_label": "PROMOTER STAKE INCREASE",
            "metric_value": f"₹{b['value_cr']:,.2f} Cr",
            "metric_sub": f"Buyer: {b['promoter_name']} ({b['shares']} shares)",
            "bullets": [
                f"Promoter {b['promoter_name']} increased stake via open-market purchase.",
                "Verified directly from NSE PIT Insider Trading disclosure.",
            ],
            "date_label": state.today_key(),
            "source_label": f"NSE PIT Insider Filing ({b['source_url']})",
        }, OUT_DIR / f"promoter_{b['symbol']}_{state.today_key()}.png")
        cap = (
            f"Promoter Buying Alert: {b['company_name']}\n"
            f"{b['promoter_name']} bought ₹{b['value_cr']:,.2f} Cr worth of shares.\n\n"
            f"Source: NSE PIT Filing — {b['source_url']}\n#StockPurse #PromoterBuying #SmartMoney"
        )
        print(dispatch_all(img, cap))
        state.mark_seen("promoter", key)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--job", required=True, choices=["premarket", "open", "intraday", "close", "fii_dii", "smart_money"])
    args = parser.parse_args()
    state = StateManager()
    try:
        if args.job in ("premarket", "open", "close"):
            run_market_snapshot(args.job, state)
        elif args.job == "intraday":
            run_intraday_scan(state)
        elif args.job == "fii_dii":
            run_fii_dii(state)
        elif args.job == "smart_money":
            run_smart_money(state)
    finally:
        state.save()

if __name__ == "__main__":
    main()
