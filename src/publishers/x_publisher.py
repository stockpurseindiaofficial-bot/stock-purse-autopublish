from pathlib import Path
import tweepy
from config.settings import X_API_KEY, X_API_SECRET, X_ACCESS_TOKEN, X_ACCESS_SECRET

def publish_to_x(image_path: Path, caption: str) -> dict:
    """Publishes PNG card + caption to @stockpurseindia X (100% FREE X API v2 tier: 500 posts/mo)."""
    if not all([X_API_KEY, X_API_SECRET, X_ACCESS_TOKEN, X_ACCESS_SECRET]):
        return {"skipped": "Missing X API credentials"}
    auth = tweepy.OAuth1UserHandler(X_API_KEY, X_API_SECRET, X_ACCESS_TOKEN, X_ACCESS_SECRET)
    api_v1 = tweepy.API(auth)
    media = api_v1.media_upload(filename=str(image_path))
    client_v2 = tweepy.Client(
        consumer_key=X_API_KEY,
        consumer_secret=X_API_SECRET,
        access_token=X_ACCESS_TOKEN,
        access_token_secret=X_ACCESS_SECRET,
    )
    resp = client_v2.create_tweet(text=caption[:280], media_ids=[media.media_id])
    return {"id": resp.data["id"]}
