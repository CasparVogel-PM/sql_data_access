# pip install mcp httpx
"""
Campaign Manager MCP server for the Claude desktop app.
Communicates via stdio — do not run directly; the Claude app launches it.

To test manually:
    python mcp_server.py          (exits immediately — that is normal without a client)
"""

import json
import httpx
from mcp.server.fastmcp import FastMCP

BASE_URL = "http://localhost:8000"

mcp = FastMCP(
    "Campaign Manager",
    instructions=(
        "Tools to create and manage marketing campaigns, budget values, "
        "status workflows, and audit history. "
        "Budget value types are: budget_1, budget_2, budget_3, budget_4. "
        "Status progression is: draft → ready → in_approval → approved. "
        "Dates are always YYYY-MM-DD."
    ),
)

_http_client: httpx.Client | None = None


def _client() -> httpx.Client:
    """Return an authenticated httpx client, creating it on first call."""
    global _http_client
    if _http_client is None:
        with httpx.Client(base_url=BASE_URL, timeout=30) as tmp:
            reg = tmp.post("/api/auth/register-agent", json={
                "name": "mcp-agent",
                "scopes": ["read", "write"],
            })
            reg.raise_for_status()
            creds = reg.json()
            tok = tmp.post("/api/auth/token", json={
                "client_id": creds["client_id"],
                "client_secret": creds["client_secret"],
            })
            tok.raise_for_status()
            token = tok.json()["access_token"]

        _http_client = httpx.Client(
            base_url=BASE_URL,
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
    return _http_client


def _call(method: str, path: str, **kwargs) -> str:
    try:
        r = _client().request(method, path, **kwargs)
        try:
            return json.dumps(r.json(), indent=2)
        except Exception:
            return r.text or f"HTTP {r.status_code}"
    except Exception as exc:
        return json.dumps({"error": str(exc)})


# ---------------------------------------------------------------------------
# Campaign tools
# ---------------------------------------------------------------------------

@mcp.tool()
def list_campaigns() -> str:
    """List all campaigns."""
    return _call("GET", "/api/campaigns")


@mcp.tool()
def create_campaign(name: str, start_date: str, end_date: str) -> str:
    """
    Create a new campaign.

    Args:
        name: Campaign name.
        start_date: Start date in YYYY-MM-DD format.
        end_date: End date in YYYY-MM-DD format. Must be after start_date.
    """
    return _call("POST", "/api/campaigns", json={
        "name": name,
        "start_date": start_date,
        "end_date": end_date,
    })


@mcp.tool()
def get_campaign(campaign_id: str) -> str:
    """
    Get full details of a campaign.

    Args:
        campaign_id: UUID of the campaign.
    """
    return _call("GET", f"/api/campaigns/{campaign_id}")


@mcp.tool()
def update_campaign(
    campaign_id: str,
    name: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
) -> str:
    """
    Update a campaign. Only supplied fields are changed.

    Args:
        campaign_id: UUID of the campaign.
        name: New name (optional).
        start_date: New start date YYYY-MM-DD (optional).
        end_date: New end date YYYY-MM-DD (optional).
    """
    body = {k: v for k, v in {"name": name, "start_date": start_date, "end_date": end_date}.items() if v is not None}
    return _call("PUT", f"/api/campaigns/{campaign_id}", json=body)


@mcp.tool()
def delete_campaign(campaign_id: str) -> str:
    """
    Delete a campaign and all its values.

    Args:
        campaign_id: UUID of the campaign.
    """
    return _call("DELETE", f"/api/campaigns/{campaign_id}")


# ---------------------------------------------------------------------------
# Budget value tools
# ---------------------------------------------------------------------------

@mcp.tool()
def list_values(campaign_id: str) -> str:
    """
    List all budget values for a campaign.

    Args:
        campaign_id: UUID of the campaign.
    """
    return _call("GET", f"/api/campaigns/{campaign_id}/values")


@mcp.tool()
def create_value(campaign_id: str, value_type: str, value: float) -> str:
    """
    Add a budget value to a campaign.

    Args:
        campaign_id: UUID of the campaign.
        value_type: One of: budget_1, budget_2, budget_3, budget_4.
        value: Monetary amount (must be >= 0).
    """
    return _call("POST", f"/api/campaigns/{campaign_id}/values", json={
        "value_type": value_type,
        "value": value,
    })


@mcp.tool()
def update_value(
    campaign_id: str,
    value_id: str,
    value: float | None = None,
    is_locked: bool | None = None,
) -> str:
    """
    Update the amount or lock state of a budget value. Locked values cannot be edited.

    Args:
        campaign_id: UUID of the campaign.
        value_id: UUID of the budget value.
        value: New amount (optional).
        is_locked: Set lock state (optional).
    """
    body = {k: v for k, v in {"value": value, "is_locked": is_locked}.items() if v is not None}
    return _call("PUT", f"/api/campaigns/{campaign_id}/values/{value_id}", json=body)


@mcp.tool()
def delete_value(campaign_id: str, value_id: str) -> str:
    """
    Delete a budget value.

    Args:
        campaign_id: UUID of the campaign.
        value_id: UUID of the budget value.
    """
    return _call("DELETE", f"/api/campaigns/{campaign_id}/values/{value_id}")


# ---------------------------------------------------------------------------
# Status / lock tools
# ---------------------------------------------------------------------------

@mcp.tool()
def update_status(campaign_id: str, value_id: str, status: str) -> str:
    """
    Advance the status of a budget value. Transitions are one-way:
    draft → ready → in_approval → approved.

    Args:
        campaign_id: UUID of the campaign.
        value_id: UUID of the budget value.
        status: Target status — one of: ready, in_approval, approved.
    """
    return _call(
        "PUT",
        f"/api/campaigns/{campaign_id}/values/{value_id}/status",
        json={"status": status},
    )


@mcp.tool()
def toggle_lock(campaign_id: str, value_id: str, is_locked: bool) -> str:
    """
    Lock or unlock a budget value. Locked values cannot have their amount changed.

    Args:
        campaign_id: UUID of the campaign.
        value_id: UUID of the budget value.
        is_locked: True to lock, False to unlock.
    """
    return _call(
        "PUT",
        f"/api/campaigns/{campaign_id}/values/{value_id}/lock",
        json={"is_locked": is_locked},
    )


# ---------------------------------------------------------------------------
# Audit / history tools
# ---------------------------------------------------------------------------

@mcp.tool()
def get_campaign_history(campaign_id: str) -> str:
    """
    Return the full audit log for a campaign (all value changes, newest first).

    Args:
        campaign_id: UUID of the campaign.
    """
    return _call("GET", f"/api/campaigns/{campaign_id}/history")


@mcp.tool()
def get_value_history(campaign_id: str, value_id: str) -> str:
    """
    Return the audit log for a specific budget value.

    Args:
        campaign_id: UUID of the campaign.
        value_id: UUID of the budget value.
    """
    return _call("GET", f"/api/campaigns/{campaign_id}/values/{value_id}/history")


if __name__ == "__main__":
    mcp.run()
