import requests
from config.settings import THREADS_ACCESS_TOKEN, THREADS_USER_ID

THREADS_API = "https://graph.threads.net/v1.0"

def publish_to_threads(image_url: str, caption: str) -> dict:
    """Publishes PNG card + caption to @stockpurseindia Threads (100% FREE Threads Graph API)."""
    if not (THREADS_ACCESS_TOKEN and THREADS_USER_ID):
        return {"skipped": "Missing THREADS_ACCESS_TOKEN or THREADS_USER_ID"}
    c = requests.post(
        f"{THREADS_API}/{THREADS_USER_ID}/threads",
        data={
            "media_type": "IMAGE",
            "image_url": image_url,
            "text": caption[:500],
            "access_token": THREADS_ACCESS_TOKEN,
        },
        timeout=25,
    )
    c.raise_for_status()
    creation_id = c.json()["id"]
    p = requests.post(
        f"{THREADS_API}/{THREADS_USER_ID}/threads_publish",
        data={"creation_id": creation_id, "access_token": THREADS_ACCESS_TOKEN},
        timeout=25,
    )
    p.raise_for_status()
    return p.json()
