import os
import httpx


class AstralGramAPIError(Exception):
    pass


async def issue_asset(*, asset_id: int, category: str, asset_key: str, payload: dict,
                      astralgram_user_id: str, idempotency_key: str) -> str:
    base_url = os.getenv("ASTRALGRAM_API_URL", "").rstrip("/")
    api_token = os.getenv("ASTRALGRAM_API_TOKEN", "")
    if not base_url or not api_token:
        raise AstralGramAPIError("AstralGram server API is not configured")
    from urllib.parse import urlsplit
    parsed = urlsplit(base_url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise AstralGramAPIError("ASTRALGRAM_API_URL must be a clean HTTPS URL without credentials, query, or fragment")
    url = f"{base_url}/internal/astralgram/v1/issue"
    headers = {
        "Authorization": f"Bearer {api_token}",
        "Idempotency-Key": idempotency_key,
        "Accept": "application/json",
    }
    body = {
        "asset_id": asset_id,
        "category": category,
        "asset_key": asset_key,
        "payload": payload,
        "astralgram_user_id": astralgram_user_id,
    }
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(15.0, connect=5.0), verify=True) as client:
            response = await client.post(url, json=body, headers=headers)
    except httpx.HTTPError as exc:
        # A timeout may happen after the server committed the asset. Do not retry blindly.
        raise AstralGramAPIError(f"Delivery outcome is uncertain ({type(exc).__name__}); reconcile by idempotency key") from exc
    if response.status_code < 200 or response.status_code >= 300:
        raise AstralGramAPIError(f"AstralGram API returned HTTP {response.status_code}")
    try:
        data = response.json()
    except ValueError as exc:
        raise AstralGramAPIError("AstralGram API returned invalid JSON; reconcile manually") from exc
    if data.get("status") != "issued":
        raise AstralGramAPIError("AstralGram API did not confirm status=issued; reconcile manually")
    return "issued"
