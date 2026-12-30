import requests
from config.settings import META_ACCESS_TOKEN, IG_BUSINESS_ACCOUNT_ID, FB_PAGE_ID

GRAPH = "https://graph.facebook.com/v21.0"

def publish_to_facebook_page(image_url: str, caption: str) -> dict:
    """Publishes PNG card + caption to Stock Purse Facebook Page (100% FREE Meta Graph API)."""
    if not (META_ACCESS_TOKEN and FB_PAGE_ID):
        return {"skipped": "Missing META_ACCESS_TOKEN or FB_PAGE_ID"}
    r = requests.post(
        f"{GRAPH}/{FB_PAGE_ID}/photos",
        data={"url": image_url, "message": caption, "access_token": META_ACCESS_TOKEN},
        timeout=25,
    )
    r.raise_for_status()
    return r.json()

def publish_to_instagram(image_url: str, caption: str) -> dict:
    """Publishes PNG card + caption to @stockpurseindia Instagram (100% FREE Meta Graph API)."""
    if not (META_ACCESS_TOKEN and IG_BUSINESS_ACCOUNT_ID):
        return {"skipped": "Missing META_ACCESS_TOKEN or IG_BUSINESS_ACCOUNT_ID"}
    c = requests.post(
        f"{GRAPH}/{IG_BUSINESS_ACCOUNT_ID}/media",
        data={"image_url": image_url, "caption": caption, "access_token": META_ACCESS_TOKEN},
        timeout=25,
    )
    c.raise_for_status()
    creation_id = c.json()["id"]
    p = requests.post(
        f"{GRAPH}/{IG_BUSINESS_ACCOUNT_ID}/media_publish",
        data={"creation_id": creation_id, "access_token": META_ACCESS_TOKEN},
        timeout=25,
    )
    p.raise_for_status()
    return p.json()
