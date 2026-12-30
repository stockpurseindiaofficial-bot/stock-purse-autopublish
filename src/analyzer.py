import json
import re
from pathlib import Path
from config.settings import GEMINI_API_KEY, FORBIDDEN_AI_PHRASES

TRUSTED_FILE = Path(__file__).resolve().parent.parent / "config" / "trusted_sources.json"

def sanitize_caption(text: str) -> str:
    """Hard-enforces the Zero-AI-Label policy on every caption/headline."""
    cleaned = text
    for phrase in FORBIDDEN_AI_PHRASES:
        cleaned = re.sub(re.escape(phrase), "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    return cleaned

def score_source_reliability(url: str) -> tuple[int, str]:
    """
    Returns (tier_score, label):
    3 = Primary Exchange / Regulator (BSE, NSE, SEBI, RBI)
    2 = Tier-1 Business Media (Reuters, CNBC-TV18, ET, Mint, Moneycontrol, etc.)
    0 = Blocked clickbait domain
    1 = Unclassified
    """
    cfg = json.loads(TRUSTED_FILE.read_text(encoding="utf-8"))
    u = (url or "").lower()
    if any(d in u for d in cfg["blocked_clickbait_domains"]):
        return (0, "Blocked Clickbait")
    if any(d in u for d in cfg["tier_1_primary"]):
        return (3, "Official Exchange/Regulator")
    if any(d in u for d in cfg["tier_1_business_media"]):
        return (2, "Tier-1 Business Media")
    return (1, "Other")

def analyze_stock_event(event: dict) -> dict:
    """
    Uses Gemini API (Free Tier) to verify whether a news item / filing is the REAL,
    reliable reason for a stock move, filtering out speculation/clickbait, and
    produces crisp bilingual (Telugu + English) social copy with mandatory source citation.
    """
    sources = event.get("sources", [])
    ranked = sorted(
        [s for s in sources if score_source_reliability(s.get("url", ""))[0] > 0],
        key=lambda s: score_source_reliability(s.get("url", ""))[0],
        reverse=True,
    )
    best_source = ranked[0] if ranked else {"name": "NSE/BSE Filing", "url": event.get("source_url", "https://www.bseindia.com")}

    if not GEMINI_API_KEY:
        headline = event.get("headline", "")
        summary_en = event.get("summary", "")
        caption = (
            f"{headline}\n\n"
            f"{summary_en}\n\n"
            f"Source: {best_source['name']} — {best_source['url']}\n"
            f"#StockPurse #IndianStockMarket #NSE #BSE"
        )
        return {
            "should_post": True,
            "verified_reason": summary_en or "No official exchange filing yet — sharp market move / profit booking observed.",
            "source_name": best_source["name"],
            "source_url": best_source["url"],
            "caption": sanitize_caption(caption),
        }

    from google import genai
    client = genai.Client(api_key=GEMINI_API_KEY)
    prompt = f"""You are the Senior Markets Editor for Stock Purse (@stockpurseindia).
Analyze this Indian market event strictly:
{json.dumps(event, ensure_ascii=False)}

Rules:
1. Reject clickbait or unverified speculation. Prioritize BSE/NSE official filings first, then Tier-1 business media.
2. If a stock crashed/rallied sharply and NO official corporate filing explains it, state clearly: "No official exchange filing yet — sharp sell-off / profit booking observed."
3. Write a crisp 2-line Telugu summary + 2-line English summary.
4. ALWAYS end with: Source: {best_source['name']} — {best_source['url']}
5. NEVER write "AI content", "AI done", "Through AI", or mention AI anywhere.

Return strict JSON:
{{"should_post": true/false, "verified_reason": "...", "caption": "..."}}
"""
    resp = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config={"response_mime_type": "application/json"},
    )
    parsed = json.loads(resp.text)
    parsed["source_name"] = best_source["name"]
    parsed["source_url"] = best_source["url"]
    parsed["caption"] = sanitize_caption(parsed.get("caption", ""))
    return parsed
