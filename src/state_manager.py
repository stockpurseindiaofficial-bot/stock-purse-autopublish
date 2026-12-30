import hashlib
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path

IST = timezone(timedelta(hours=5, minutes=30))
STATE_FILE = Path(__file__).resolve().parent.parent / "state" / "seen_items.json"

class StateManager:
    def __init__(self, path: Path = STATE_FILE):
        self.path = path
        self.data = self._load()

    def _load(self) -> dict:
        if self.path.exists():
            return json.loads(self.path.read_text(encoding="utf-8"))
        return {"last_bse_filing_id": "", "seen_hashes": [], "daily_counts": {}}

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # Keep last 2000 hashes to keep state file tiny
        self.data["seen_hashes"] = self.data.get("seen_hashes", [])[-2000:]
        self.path.write_text(json.dumps(self.data, indent=2), encoding="utf-8")

    @staticmethod
    def make_hash(category: str, key: str) -> str:
        return hashlib.sha256(f"{category}::{key}".encode("utf-8")).hexdigest()[:16]

    def is_seen(self, category: str, key: str) -> bool:
        return self.make_hash(category, key) in self.data.get("seen_hashes", [])

    def mark_seen(self, category: str, key: str):
        h = self.make_hash(category, key)
        if h not in self.data["seen_hashes"]:
            self.data["seen_hashes"].append(h)

    def today_key(self) -> str:
        return datetime.now(IST).strftime("%Y-%m-%d")

    def increment_daily_count(self, platform: str) -> int:
        day = self.today_key()
        self.data.setdefault("daily_counts", {}).setdefault(day, {})
        val = self.data["daily_counts"][day].get(platform, 0) + 1
        self.data["daily_counts"][day][platform] = val
        return val

    def get_daily_count(self, platform: str) -> int:
        return self.data.get("daily_counts", {}).get(self.today_key(), {}).get(platform, 0)
