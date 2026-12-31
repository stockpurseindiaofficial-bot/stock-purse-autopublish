from functools import lru_cache
import requests
from config.settings import META_ACCESS_TOKEN, IG_BUSINESS_ACCOUNT_ID, FB_PAGE_ID, FB_PAGE_TOKEN

GRAPH = "https://graph.facebook.com/v24.0"

@lru_cache(maxsize=1)
def verify_page():
    if not FB_PAGE_TOKEN:
        raise RuntimeError("Missing Facebook Page token")
    headers={"Authorization":"Bearer "+FB_PAGE_TOKEN}
    response=requests.get(GRAPH+"/me",headers=headers,params={"fields":"id,name"},timeout=15,allow_redirects=False)
    response.raise_for_status()
    page=response.json()
    if str(page.get("id")) != FB_PAGE_ID or page.get("name")!="Stock Purse":
        raise RuntimeError("Unexpected Facebook Page")
    return True

def publish_to_facebook_page(image_url: str, caption: str) -> dict:
    verify_page()
    response=requests.post(
        f"{GRAPH}/{FB_PAGE_ID}/photos",
        headers={"Authorization":"Bearer "+FB_PAGE_TOKEN},
        data={"url": image_url, "message": caption, "published":"true"},
        timeout=30,allow_redirects=False)
    if 400<=response.status_code<500:
        return {"error":"Facebook rejected request "+str(response.status_code)}
    response.raise_for_status()
    result=response.json()
    if not result.get("id"):
        raise RuntimeError("Unconfirmed Facebook upload")
    return {"id":result.get("post_id") or result["id"],"status":"published"}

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
