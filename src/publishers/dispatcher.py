from pathlib import Path
from config.settings import DRY_RUN, GITHUB_RAW_BASE_URL
from src.analyzer import sanitize_caption
from src.publishers.meta_publisher import publish_to_facebook_page, publish_to_instagram
from src.publishers.threads_publisher import publish_to_threads
from src.publishers.x_publisher import publish_to_x

def dispatch_all(image_path: Path, caption: str, x_caption: str | None = None) -> dict:
    """
    Sanitizes text (enforces zero 'AI content' / 'AI done' / 'Through AI') and
    publishes to all 4 platforms: X, Instagram, Facebook Page, and Threads.
    """
    clean_caption = sanitize_caption(caption)
    clean_x = sanitize_caption(x_caption or caption)

    if DRY_RUN:
        return {
            "mode": "DRY_RUN",
            "image": str(image_path),
            "caption_preview": clean_caption[:200],
        }

    public_image_url = f"{GITHUB_RAW_BASE_URL.rstrip('/')}/{image_path.name}" if GITHUB_RAW_BASE_URL else ""
    results = {}
    results["x"] = publish_to_x(image_path, clean_x, public_image_url=public_image_url)
    if public_image_url:
        results["instagram"] = publish_to_instagram(public_image_url, clean_caption)
        results["facebook"] = publish_to_facebook_page(public_image_url, clean_caption)
        results["threads"] = publish_to_threads(public_image_url, clean_caption)
    else:
        results["meta_note"] = "Set GITHUB_RAW_BASE_URL so Meta/Threads Graph API can fetch the rendered PNG."
    return results
