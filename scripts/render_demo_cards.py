import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.card_renderer import (
    render_ipo_subscription_card,
    render_market_open_card,
    render_breaking_news_card,
    render_mf_monthly_card,
    render_fii_dii_card,
)

OUT = Path(__file__).resolve().parent.parent / "demo_cards"

def main():
    # 1. IPO Subscription Card (Company Logo in Background + Amount-wise & Application-wise)
    render_ipo_subscription_card({
        "company_name": "PhonePe",
        "domain": "phonepe.com",
        "status_badge": "DAY 2 LIVE IPO SUBSCRIPTION",
        "price_band": "₹480 – ₹505",
        "issue_size": "₹12,000 Cr",
        "as_of": "Day 2 • 3:00 PM IST",
        "date_label": "SAMPLE CARD",
        "source_label": "NSE / BSE Official Bid Data & Chittorgarh",
        "categories": [
            {"category": "QIB (Ex-Anchor)", "amount_cr": "₹18,420 Cr", "applications": "114", "times": "5.12x"},
            {"category": "NII (bNII + sNII)", "amount_cr": "₹7,890 Cr", "applications": "42,810", "times": "4.38x"},
            {"category": "Retail Investors", "amount_cr": "₹9,150 Cr", "applications": "6,18,450", "times": "2.18x"},
        ],
        "total": {"amount_cr": "₹35,460 Cr", "applications": "6,61,374", "times": "3.69x"},
        "marquee_investors": "Anchor Book: GIC Singapore, PPFAS MF, HDFC MF, SBI MF, Goldman Sachs",
    }, OUT / "01_ipo_subscription_sample.png")

    # 2. Pre-Market / Market Open Gap-Up Card
    render_market_open_card({
        "direction": "UP",
        "badge": "PRE-MARKET GAP UP",
        "headline": "Nifty 50 Opens +142 Pts Higher",
        "subline": "NSE Pre-Open Settled at 9:08 AM IST • Broad Buying Across Banking & IT",
        "date_label": "SAMPLE CARD",
        "source_label": "NSE India Pre-Open Market (nseindia.com)",
        "indices": [
            {"name": "NIFTY 50", "level": "24,685.40", "change": "+142.30", "pct": "+0.58%"},
            {"name": "NIFTY BANK", "level": "52,410.15", "change": "+368.80", "pct": "+0.71%"},
            {"name": "NIFTY MIDCAP 100", "level": "57,120.00", "change": "+415.60", "pct": "+0.73%"},
        ],
        "cues": "GIFT Nifty signalled +135 pts open; US Tech closed strong; DIIs net buyers of ₹2,840 Cr yesterday.",
    }, OUT / "02_premarket_open_sample.png")

    # 3. Monthly Mutual Fund Consensus Card (Mid Cap — 4 Quadrants)
    render_mf_monthly_card({
        "cap_category": "Mid Cap",
        "month_label": "December 2026",
        "date_label": "SAMPLE CARD",
        "source_label": "AMFI / Monthly AMC Portfolio Disclosures",
        "fresh_entry": [
            {"stock": "Dixon Tech", "detail": "14 MFs (₹1,120 Cr)"},
            {"stock": "KPIT Tech", "detail": "11 MFs (₹640 Cr)"},
            {"stock": "Persistent Sys", "detail": "9 MFs (₹580 Cr)"},
            {"stock": "Coforge", "detail": "8 MFs (₹490 Cr)"},
        ],
        "complete_exit": [
            {"stock": "Paytm", "detail": "12 MFs exited"},
            {"stock": "Vodafone Idea", "detail": "10 MFs exited"},
            {"stock": "Bandhan Bank", "detail": "8 MFs exited"},
            {"stock": "Zee Ent.", "detail": "7 MFs exited"},
        ],
        "stake_increased": [
            {"stock": "BEL", "detail": "26 MFs (+₹1,840 Cr)"},
            {"stock": "Federal Bank", "detail": "21 MFs (+₹920 Cr)"},
            {"stock": "Max Health", "detail": "18 MFs (+₹780 Cr)"},
            {"stock": "Cummins India", "detail": "15 MFs (+₹610 Cr)"},
        ],
        "stake_reduced": [
            {"stock": "IRCTC", "detail": "19 MFs (-₹740 Cr)"},
            {"stock": "RVNL", "detail": "16 MFs (-₹620 Cr)"},
            {"stock": "Tata Elxsi", "detail": "13 MFs (-₹510 Cr)"},
            {"stock": "Voltas", "detail": "11 MFs (-₹390 Cr)"},
        ],
    }, OUT / "03_mf_monthly_midcap_sample.png")

    print("Rendered 3 demo PNG cards to:", OUT)

if __name__ == "__main__":
    main()
