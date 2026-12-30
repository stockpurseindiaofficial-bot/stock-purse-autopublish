import os
import subprocess
import time
from pathlib import Path
from config.settings import (
    DRY_RUN,
    GITHUB_RAW_BASE_URL,
    META_ACCESS_TOKEN,
    IG_BUSINESS_ACCOUNT_ID,
    THREADS_ACCESS_TOKEN,
    THREADS_USER_ID,
)
from src.analyzer import sanitize_caption
from src.publishers.meta_publisher import publish_to_facebook_page, publish_to_instagram
from src.publishers.threads_publisher import publish_to_threads
from src.publishers.x_publisher import publish_to_x, publish_via_buffer


def _ensure_public_card_pushed(image_path: Path) -> None:
    """When running in GitHub Actions, commit & push the rendered PNG first so raw.githubusercontent.com returns HTTP 200."""
    if os.getenv("GITHUB_ACTIONS", "").lower() != "true":
        return
    try:
        repo_root = Path(__file__).resolve().parent.parent.parent
        subprocess.run(["git", "config", "user.name", "Stock Purse Bot"], cwd=repo_root, check=False)
        subprocess.run(["git", "config", "user.email", "stockpurseindiaofficial@gmail.com"], cwd=repo_root, check=False)
        subprocess.run(["git", "add", str(image_path)], cwd=repo_root, check=False)
        diff = subprocess.run(["git", "diff", "--staged", "--quiet"], cwd=repo_root)
        if diff.returncode != 0:
            subprocess.run(["git", "commit", "-m", f"chore: publish card {image_path.name}"], cwd=repo_root, check=False)
            subprocess.run(["git", "push"], cwd=repo_root, check=False)
            time.sleep(3)
    except Exception:
        pass


def dispatch_all(image_path: Path, caption: str, x_caption: str | None = None) -> dict:
    """
    Sanitizes text (enforces zero 'AI content' / 'AI done' / 'Through AI') and
    publishes to all platforms:
      - X (@stockpurseindia): Buffer Free GraphQL API (₹0)
      - Instagram (@stockpurseindia): Meta Graph API if configured, else Buffer Free API (₹0)
      - Threads (@stockpurseindia): Meta Threads API if configured, else Buffer Free API (₹0)
      - Facebook Page (Stock Purse): Meta Graph API (₹0)
    """
    clean_caption = sanitize_caption(caption)
    clean_x = sanitize_caption(x_caption or caption)

    if DRY_RUN:
        return {
            "mode": "DRY_RUN",
            "image": str(image_path),
            "caption_preview": clean_caption[:200],
        }

    _ensure_public_card_pushed(image_path)
    public_image_url = f"{GITHUB_RAW_BASE_URL.rstrip('/')}/{image_path.name}" if GITHUB_RAW_BASE_URL else ""
    results = {}

    # 1. X (Twitter) — Buffer Free API (₹0 forever)
    results["x"] = publish_to_x(image_path, clean_x, public_image_url=public_image_url)

    # 2. Instagram — Meta Graph API if configured, otherwise Buffer Free API (₹0)
    if META_ACCESS_TOKEN and IG_BUSINESS_ACCOUNT_ID and public_image_url:
        results["instagram"] = publish_to_instagram(public_image_url, clean_caption)
    else:
        results["instagram"] = publish_via_buffer("instagram", clean_caption, public_image_url=public_image_url)

    # 3. Threads — Meta Threads API if configured, otherwise Buffer Free API (₹0)
    if THREADS_ACCESS_TOKEN and THREADS_USER_ID and public_image_url:
        results["threads"] = publish_to_threads(public_image_url, clean_caption)
    else:
        results["threads"] = publish_via_buffer("threads", clean_caption, public_image_url=public_image_url)

    # 4. Facebook Page — Meta Graph API (₹0)
    if public_image_url:
        results["facebook"] = publish_to_facebook_page(public_image_url, clean_caption)

    return results
