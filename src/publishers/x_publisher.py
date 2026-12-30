from pathlib import Path
import requests
from config.settings import BUFFER_API_KEY, BUFFER_X_CHANNEL_ID

BUFFER_GRAPHQL_URL = "https://api.buffer.com"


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


def _resolve_x_channel_id() -> str:
    """Auto-discovers the connected X/Twitter channel ID from Buffer Free API."""
    if BUFFER_X_CHANNEL_ID:
        return BUFFER_X_CHANNEL_ID
    org_res = _buffer_graphql("query { account { organizations { id } } }")
    orgs = org_res.get("data", {}).get("account", {}).get("organizations", [])
    if not orgs:
        return ""
    org_id = orgs[0]["id"]
    ch_res = _buffer_graphql(
        """
        query GetChannels($orgId: OrganizationId!) {
          channels(input: { organizationId: $orgId }) {
            id
            service
            name
          }
        }
        """,
        {"orgId": org_id},
    )
    for ch in ch_res.get("data", {}).get("channels", []):
        if str(ch.get("service", "")).lower() in ("twitter", "x"):
            return ch["id"]
    return ""


def publish_to_x(image_path: Path, caption: str, public_image_url: str = "") -> dict:
    """
    Publishes PNG card + caption to @stockpurseindia X via Buffer Free GraphQL API (₹0 forever).
    Avoids X Developer Console's paid Pay-Per-Use API ($0.015-$0.20/post).
    """
    if not BUFFER_API_KEY:
        return {"skipped": "Missing BUFFER_API_KEY (free personal key from publish.buffer.com/settings/api)"}

    channel_id = _resolve_x_channel_id()
    if not channel_id:
        return {"skipped": "No X/Twitter channel connected in Buffer account"}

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
    post_input = {
        "text": caption[:280],
        "channelId": channel_id,
        "schedulingType": "automatic",
        "mode": "shareNow",
    }
    if public_image_url:
        post_input["assets"] = [{"image": {"url": public_image_url}}]

    res = _buffer_graphql(mutation, {"input": post_input})
    create_result = res.get("data", {}).get("createPost", {})

    # Graceful fallback to text-only if Buffer rejects URL-based asset attachment
    if public_image_url and ("errors" in res or "message" in create_result):
        post_input.pop("assets", None)
        res = _buffer_graphql(mutation, {"input": post_input})
        create_result = res.get("data", {}).get("createPost", {})

    if "post" in create_result:
        return {"id": create_result["post"]["id"], "status": create_result["post"].get("status", "sent")}
    return {"error": create_result.get("message") or res.get("errors") or res}
