from pathlib import Path
import requests, re
from config.settings import BUFFER_API_KEY, BUFFER_X_CHANNEL_ID

BUFFER_GRAPHQL_URL = "https://api.buffer.com"
_CHANNELS_CACHE: list[dict] | None = None


def _buffer_graphql(query: str, variables: dict | None = None) -> dict:
    headers = {
        "Authorization": f"Bearer {BUFFER_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {"query": query}
    if variables:
        payload["variables"] = variables
    resp = requests.post(BUFFER_GRAPHQL_URL, headers=headers, json=payload, timeout=30)
    resp.raise_for_status()
    return resp.json()


def _get_buffer_channels() -> list[dict]:
    global _CHANNELS_CACHE
    if _CHANNELS_CACHE is not None:
        return _CHANNELS_CACHE
    org_res = _buffer_graphql("query { account { organizations { id } } }")
    orgs = org_res.get("data", {}).get("account", {}).get("organizations", [])
    if len(orgs)!=1:
        return []
    org_id = orgs[0]["id"]
    ch_res = _buffer_graphql(
        """
        query GetChannels($orgId: OrganizationId!) {
          channels(input: { organizationId: $orgId }) {
            id
            service
            isDisconnected
            isLocked
            isQueuePaused
            name
          }
        }
        """,
        {"orgId": org_id},
    )
    if ch_res.get("errors"):
        ch_res = _buffer_graphql(
            "query($orgId: OrganizationId!) { channels(input:{organizationId:$orgId}) { id service name } }",
            {"orgId": org_id},
        )
    _CHANNELS_CACHE = (ch_res.get("data") or {}).get("channels") or []
    return _CHANNELS_CACHE


def _resolve_channel_id(service_aliases: tuple[str, ...], override_id: str = "") -> str:
    if override_id:
        return override_id
    for ch in _get_buffer_channels():
        if str(ch.get("service", "")).lower() in service_aliases and re.sub("[^a-z0-9]", "", ch["name"].lower()) in {"stockpurseindia", "stockpurse"}:
            return ch["id"]
    return ""


def publish_via_buffer(
    service: str,
    caption: str,
    public_image_url: str = "",
    override_channel_id: str = "",
) -> dict:
    """
    Publishes a post + PNG card via Buffer Free GraphQL API (₹0 forever).
    Supports: 'x' (Twitter/X), 'instagram', and 'threads'.
    """
    if not BUFFER_API_KEY:
        return {"skipped": "Missing BUFFER_API_KEY"}

    svc = service.lower()
    aliases = {
        "x": ("twitter", "x"),
        "twitter": ("twitter", "x"),
        "instagram": ("instagram",),
        "threads": ("threads",),
    }.get(svc, (svc,))

    channel_id = _resolve_channel_id(aliases, override_id=override_channel_id)
    if not channel_id:
        return {"skipped": f"No {service} channel connected in Buffer", "reason": "channel-missing"}

    for channel in (_CHANNELS_CACHE or []):
        if channel.get("id") == channel_id:
            for flag in ("isDisconnected", "isLocked", "isQueuePaused"):
                if channel.get(flag):
                    return {"skipped": flag, "reason": flag}

    char_limit = {"x": 280, "twitter": 280, "facebook": 500, "threads": 500, "instagram": 2200}.get(svc, 280)

    if not public_image_url or len(caption)>char_limit:
        raise ValueError("Card or caption invalid")
    mutation = """
    mutation CreatePost($input: CreatePostInput!) {
      createPost(input: $input) {
        ... on PostActionSuccess {
          post { id status }
        }
        ... on MutationError {
          message
        }
      }
    }
    """
    post_input: dict = {
        "text": caption,
        "channelId": channel_id,
        "schedulingType": "automatic",
        "mode": "shareNow",
    }
    if svc == "instagram":
        post_input["metadata"] = {"instagram": {"type": "post", "shouldShareToFeed": True}}
    if public_image_url:
        post_input["assets"] = [{"image": {"url": public_image_url}}]

    res = _buffer_graphql(mutation, {"input": post_input})
    create_result = res.get("data", {}).get("createPost", {})

    if create_result.get("post"):
        return {"id": create_result["post"]["id"], "status": create_result["post"].get("status") or "unknown", "via": "buffer_free_api"}
    message = str(create_result.get("message") or "").lower()
    if message:
        reason = next((word for word in ("disconnect", "reconnect", "expired", "permission",
                       "limit", "locked", "paused", "image", "media", "duplicate", "invalid")
                       if word in message), "buffer-refusal")
        return {"error": reason, "reason": reason, "refused": reason != "duplicate"}
    return {"error": "Unconfirmed Buffer response"}


def publish_to_x(image_path: Path, caption: str, public_image_url: str = "") -> dict:
    """Publishes PNG card + caption to @stockpurseindia X via Buffer Free GraphQL API (₹0)."""
    return publish_via_buffer(
        service="x",
        caption=caption,
        public_image_url=public_image_url,
        override_channel_id=BUFFER_X_CHANNEL_ID,
    )
