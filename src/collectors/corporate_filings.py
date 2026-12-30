import re
from datetime import datetime, timezone, timedelta
from src.collectors.nse_client import ExchangeClient

IST = timezone(timedelta(hours=5, minutes=30))

HIGH_IMPACT_KEYWORDS = [
    "order", "contract", "award", "loa", "letter of award", "bagged",
    "acquisition", "merger", "demerger", "buyback", "bonus", "split",
    "financial results", "sebi", "rbi", "usfda", "approval", "joint venture",
]
IGNORE_KEYWORDS = [
    "closure of trading window", "loss of share certificate", "duplicate share",
    "newspaper publication", "intimation of schedule", "compliance certificate",
    "reconciliation of share capital", "investor grievance",
]

def fetch_new_bse_filings(last_seen_id: str = "") -> list[dict]:
    """
    Polls BSE official Corporate Announcements API and returns ONLY high-impact
    new filings since `last_seen_id` (zero-miss sequential cursor).
    """
    client = ExchangeClient()
    today = datetime.now(IST).strftime("%Y%m%d")
    url = "https://api.bseindia.com/BseIndiaAPI/api/AnnSubCategoryGetData/w"
    params = {
        "pageno": 1,
        "strCat": "-1",
        "strPrevDate": today,
        "strScrip": "",
        "strSearch": "P",
        "strToDate": today,
        "strType": "C",
        "subcategory": "-1",
    }
    raw = client.get_bse_json(url, params=params)
    items = []
    for row in raw.get("Table", []):
        fid = str(row.get("NEWSID", ""))
        if last_seen_id and fid == last_seen_id:
            break
        headline = (row.get("NEWSSUB") or "").strip()
        low = headline.lower()
        if any(k in low for k in IGNORE_KEYWORDS):
            continue
        if not any(k in low for k in HIGH_IMPACT_KEYWORDS):
            continue
        pdf = row.get("ATTACHMENTNAME", "")
        pdf_url = f"https://www.bseindia.com/xml-data/corpfiling/AttachLive/{pdf}" if pdf else "https://www.bseindia.com/corporates/ann.html"
        items.append({
            "filing_id": fid,
            "company_name": (row.get("SLONGNAME") or "").strip(),
            "scrip_code": str(row.get("SCRIP_CD", "")),
            "headline": headline,
            "summary": (row.get("HEADLINE") or headline).strip(),
            "timestamp": row.get("NEWS_DT", ""),
            "sources": [{"name": "BSE Official Filing", "url": pdf_url}],
            "source_url": pdf_url,
        })
    return items
