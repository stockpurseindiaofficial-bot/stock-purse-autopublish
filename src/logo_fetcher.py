import base64
import re
from pathlib import Path
import requests

CACHE_DIR = Path(__file__).resolve().parent.parent / "logos_cache"
ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets" / "logos"

# Common Indian company official domains for crisp transparent logo lookup
KNOWN_DOMAINS = {
    "phonepe": "phonepe.com",
    "zepto": "zeptonow.com",
    "tcs": "tcs.com",
    "infosys": "infosys.com",
    "reliance": "ril.com",
    "hdfc bank": "hdfcbank.com",
    "icici bank": "icicibank.com",
    "sbi": "sbi.co.in",
    "tata motors": "tatamotors.com",
    "maruti suzuki": "marutisuzuki.com",
    "bajaj finance": "bajajfinserv.in",
    "zomato": "zomato.com",
    "eternal": "zomato.com",
    "swiggy": "swiggy.com",
    "paytm": "paytm.com",
    "nse": "nseindia.com",
    "bse": "bseindia.com",
    "lt": "larsentoubro.com",
    "l&t": "larsentoubro.com",
    "bel": "bel-india.in",
    "hal": "hal-india.co.in",
    "irctc": "irctc.co.in",
    "itc": "itcportal.com",
    "sun pharma": "sunpharma.com",
    "dr reddy": "drreddys.com",
    "dixon": "dixoninfo.com",
    "trent": "trentlimited.com",
    "varun beverages": "varunbeverages.com",
}

def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")

def _svg_monogram_data_uri(company_name: str) -> str:
    words = [w for w in re.split(r"\s+", company_name.strip()) if w]
    initials = "".join(w[0].upper() for w in words[:2]) or "SP"
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240" viewBox="0 0 240 240">
      <defs>
        <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#14533c"/>
          <stop offset="100%" stop-color="#0b2e22"/>
        </linearGradient>
      </defs>
      <rect width="240" height="240" rx="44" fill="url(#g)" stroke="#e6c36a" stroke-width="6"/>
      <text x="50%" y="54%" dominant-baseline="middle" text-anchor="middle"
            font-family="Arial, Helvetica, sans-serif" font-weight="800" font-size="96" fill="#f5d98c">{initials}</text>
    </svg>'''
    b64 = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{b64}"

def get_company_logo_data_uri(company_name: str, domain_hint: str = "") -> str:
    """
    Resolves an official company logo as a base64 data URI for embedding into HTML/CSS cards:
    1. Checks local curated `assets/logos/<slug>.png|svg`
    2. Checks cached `logos_cache/<slug>.png`
    3. Fetches via Google S2 Favicon / Logo endpoint for the official domain (100% free)
    4. Falls back to a clean Stock Purse gold-emerald monogram SVG (never broken image)
    """
    slug = _slug(company_name)
    for ext, mime in (("png", "image/png"), ("svg", "image/svg+xml"), ("jpg", "image/jpeg")):
        local = ASSETS_DIR / f"{slug}.{ext}"
        if local.exists():
            b64 = base64.b64encode(local.read_bytes()).decode("ascii")
            return f"data:{mime};base64,{b64}"

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cached = CACHE_DIR / f"{slug}.png"
    if cached.exists() and cached.stat().st_size > 200:
        b64 = base64.b64encode(cached.read_bytes()).decode("ascii")
        return f"data:image/png;base64,{b64}"

    domain = domain_hint.strip() or KNOWN_DOMAINS.get(company_name.lower().strip(), "")
    if domain:
        urls = [
            f"https://logo.clearbit.com/{domain}?size=256",
            f"https://www.google.com/s2/favicons?domain={domain}&sz=256",
        ]
        for url in urls:
            try:
                r = requests.get(url, timeout=6, headers={"User-Agent": "Mozilla/5.0"})
                if r.status_code == 200 and len(r.content) > 400 and "image" in r.headers.get("Content-Type", ""):
                    cached.write_bytes(r.content)
                    mime = r.headers.get("Content-Type", "image/png").split(";")[0]
                    b64 = base64.b64encode(r.content).decode("ascii")
                    return f"data:{mime};base64,{b64}"
            except Exception:
                continue

    return _svg_monogram_data_uri(company_name)
