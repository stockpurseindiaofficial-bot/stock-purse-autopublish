import time
import requests

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.nseindia.com/",
}

class ExchangeClient:
    """Session-aware NSE & BSE HTTP client with automatic cookie warm-up."""
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(HEADERS)
        self._warmed = False

    def _warm_nse(self):
        if not self._warmed:
            try:
                self.session.get("https://www.nseindia.com", timeout=10)
                time.sleep(0.8)
                self._warmed = True
            except Exception:
                pass

    def get_nse_json(self, path: str, params: dict | None = None) -> dict | list:
        self._warm_nse()
        url = f"https://www.nseindia.com/api/{path.lstrip('/')}"
        r = self.session.get(url, params=params, timeout=15)
        r.raise_for_status()
        return r.json()

    def get_bse_json(self, url: str, params: dict | None = None) -> dict | list:
        headers = {**HEADERS, "Referer": "https://www.bseindia.com/"}
        r = requests.get(url, params=params, headers=headers, timeout=15)
        r.raise_for_status()
        return r.json()
