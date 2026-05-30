# pip install anthropic httpx
"""
Claude agent that drives the Campaign Manager API via tool use.
Run:  python claude_agent.py
      python claude_agent.py --base-url http://localhost:8000
"""

import argparse
import json
import sys
import httpx
import anthropic

BASE_URL = "http://localhost:8000"
MODEL = "claude-sonnet-4-6"

# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------

def register_and_login(base_url: str) -> str:
    """Register a new agent and return a Bearer token."""
    with httpx.Client(base_url=base_url, timeout=30) as http:
        reg = http.post("/api/auth/register-agent", json={
            "name": "claude-agent",
            "scopes": ["read", "write"],
        })
        reg.raise_for_status()
        creds = reg.json()

        tok = http.post("/api/auth/token", json={
            "client_id": creds["client_id"],
            "client_secret": creds["client_secret"],
        })
        tok.raise_for_status()
        return tok.json()["access_token"]


# ---------------------------------------------------------------------------
# Tool definitions
# ---------------------------------------------------------------------------

TOOLS: list[anthropic.types.ToolParam] = [
    {
        "name": "list_campaigns",
        "description": "Return all campaigns.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "create_campaign",
        "description": "Create a new campaign.",
        "input_schema": {
            "type": "object",
            "required": ["name", "start_date", "end_date"],
            "properties": {
                "name":       {"type": "string"},
                "start_date": {"type": "string", "description": "YYYY-MM-DD"},
                "end_date":   {"type": "string", "description": "YYYY-MM-DD"},
            },
        },
    },
    {
        "name": "get_campaign",
        "description": "Get details of a single campaign by its UUID.",
        "input_schema": {
            "type": "object",
            "required": ["campaign_id"],
            "properties": {"campaign_id": {"type": "string", "description": "Campaign UUID"}},
        },
    },
    {
        "name": "update_campaign",
        "description": "Update an existing campaign. All fields are optional.",
        "input_schema": {
            "type": "object",
            "required": ["campaign_id"],
            "properties": {
                "campaign_id": {"type": "string"},
                "name":        {"type": "string"},
                "start_date":  {"type": "string", "description": "YYYY-MM-DD"},
                "end_date":    {"type": "string", "description": "YYYY-MM-DD"},
            },
        },
    },
    {
        "name": "delete_campaign",
        "description": "Delete a campaign by UUID.",
        "input_schema": {
            "type": "object",
            "required": ["campaign_id"],
            "properties": {"campaign_id": {"type": "string"}},
        },
    },
    {
        "name": "list_values",
        "description": "List all budget values for a campaign.",
        "input_schema": {
            "type": "object",
            "required": ["campaign_id"],
            "properties": {"campaign_id": {"type": "string"}},
        },
    },
    {
        "name": "create_value",
        "description": "Add a budget value to a campaign.",
        "input_schema": {
            "type": "object",
            "required": ["campaign_id", "value_type", "value"],
            "properties": {
                "campaign_id": {"type": "string"},
                "value_type":  {"type": "string", "enum": ["budget_1", "budget_2", "budget_3", "budget_4"]},
                "value":       {"type": "number", "minimum": 0},
            },
        },
    },
    {
        "name": "update_value",
        "description": "Update the amount or lock state of a budget value.",
        "input_schema": {
            "type": "object",
            "required": ["campaign_id", "value_id"],
            "properties": {
                "campaign_id": {"type": "string"},
                "value_id":    {"type": "string"},
                "value":       {"type": "number", "minimum": 0},
                "is_locked":   {"type": "boolean"},
            },
        },
    },
    {
        "name": "delete_value",
        "description": "Delete a budget value.",
        "input_schema": {
            "type": "object",
            "required": ["campaign_id", "value_id"],
            "properties": {
                "campaign_id": {"type": "string"},
                "value_id":    {"type": "string"},
            },
        },
    },
    {
        "name": "update_status",
        "description": (
            "Advance the status of a budget value. "
            "Valid transitions: draft → ready → in_approval → approved."
        ),
        "input_schema": {
            "type": "object",
            "required": ["campaign_id", "value_id", "status"],
            "properties": {
                "campaign_id": {"type": "string"},
                "value_id":    {"type": "string"},
                "status":      {"type": "string", "enum": ["ready", "in_approval", "approved"]},
            },
        },
    },
    {
        "name": "toggle_lock",
        "description": "Lock or unlock a budget value.",
        "input_schema": {
            "type": "object",
            "required": ["campaign_id", "value_id", "is_locked"],
            "properties": {
                "campaign_id": {"type": "string"},
                "value_id":    {"type": "string"},
                "is_locked":   {"type": "boolean"},
            },
        },
    },
    {
        "name": "get_campaign_history",
        "description": "Return the full audit log for a campaign.",
        "input_schema": {
            "type": "object",
            "required": ["campaign_id"],
            "properties": {"campaign_id": {"type": "string"}},
        },
    },
    {
        "name": "get_value_history",
        "description": "Return the audit log for a single budget value.",
        "input_schema": {
            "type": "object",
            "required": ["campaign_id", "value_id"],
            "properties": {
                "campaign_id": {"type": "string"},
                "value_id":    {"type": "string"},
            },
        },
    },
]


# ---------------------------------------------------------------------------
# Tool executor
# ---------------------------------------------------------------------------

def execute_tool(name: str, inputs: dict, http: httpx.Client) -> str:
    """Call the Campaign Manager API and return the result as a JSON string."""
    try:
        cid = inputs.get("campaign_id", "")
        vid = inputs.get("value_id", "")

        match name:
            case "list_campaigns":
                r = http.get("/api/campaigns")
            case "create_campaign":
                r = http.post("/api/campaigns", json={
                    "name": inputs["name"],
                    "start_date": inputs["start_date"],
                    "end_date": inputs["end_date"],
                })
            case "get_campaign":
                r = http.get(f"/api/campaigns/{cid}")
            case "update_campaign":
                body = {k: v for k, v in inputs.items() if k != "campaign_id"}
                r = http.put(f"/api/campaigns/{cid}", json=body)
            case "delete_campaign":
                r = http.delete(f"/api/campaigns/{cid}")
            case "list_values":
                r = http.get(f"/api/campaigns/{cid}/values")
            case "create_value":
                r = http.post(f"/api/campaigns/{cid}/values", json={
                    "value_type": inputs["value_type"],
                    "value": inputs["value"],
                })
            case "update_value":
                body = {k: v for k, v in inputs.items() if k not in ("campaign_id", "value_id")}
                r = http.put(f"/api/campaigns/{cid}/values/{vid}", json=body)
            case "delete_value":
                r = http.delete(f"/api/campaigns/{cid}/values/{vid}")
            case "update_status":
                r = http.put(f"/api/campaigns/{cid}/values/{vid}/status",
                             json={"status": inputs["status"]})
            case "toggle_lock":
                r = http.put(f"/api/campaigns/{cid}/values/{vid}/lock",
                             json={"is_locked": inputs["is_locked"]})
            case "get_campaign_history":
                r = http.get(f"/api/campaigns/{cid}/history")
            case "get_value_history":
                r = http.get(f"/api/campaigns/{cid}/values/{vid}/history")
            case _:
                return json.dumps({"error": f"Unknown tool: {name}"})

        try:
            return json.dumps(r.json(), indent=2)
        except Exception:
            return r.text or f"HTTP {r.status_code}"

    except httpx.HTTPStatusError as exc:
        return json.dumps({"error": f"HTTP {exc.response.status_code}", "detail": exc.response.text})
    except Exception as exc:
        return json.dumps({"error": str(exc)})


# ---------------------------------------------------------------------------
# Agent loop
# ---------------------------------------------------------------------------

SYSTEM = """\
You are a Campaign Manager assistant. You have tools to create and manage marketing campaigns,
their budget values, statuses, and audit history. When the user asks about campaigns or budgets,
use the available tools to fetch or mutate data and give a clear, concise answer.
If a tool call fails, explain the error and suggest what the user could do next.
"""


def run_turn(
    user_input: str,
    messages: list,
    client: anthropic.Anthropic,
    http: httpx.Client,
) -> str:
    """Run one user turn, executing tools until Claude produces a final text response."""
    messages.append({"role": "user", "content": user_input})

    while True:
        response = client.messages.create(
            model=MODEL,
            max_tokens=4096,
            system=[{
                "type": "text",
                "text": SYSTEM,
                "cache_control": {"type": "ephemeral"},   # cache the (large) tool+system prefix
            }],
            tools=TOOLS,
            messages=messages,
        )

        # Append the full assistant content so tool_use blocks are preserved
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "end_turn":
            # Return the text portion
            return next(
                (block.text for block in response.content if block.type == "text"),
                "(no text response)"
            )

        if response.stop_reason != "tool_use":
            return f"(unexpected stop_reason: {response.stop_reason})"

        # Execute every requested tool and collect results
        tool_results = []
        for block in response.content:
            if block.type != "tool_use":
                continue
            print(f"  → calling {block.name}({json.dumps(block.input)})")
            result = execute_tool(block.name, block.input, http)
            tool_results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": result,
            })

        messages.append({"role": "user", "content": tool_results})


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default=BASE_URL)
    args = parser.parse_args()

    print("Campaign Manager Agent")
    print("======================")
    print(f"API: {args.base_url}")
    print("Registering agent and obtaining token …", end=" ", flush=True)

    try:
        token = register_and_login(args.base_url)
    except Exception as exc:
        print(f"\nFailed to authenticate: {exc}", file=sys.stderr)
        sys.exit(1)

    print("done.\n")
    print("Type your request, or 'exit' to quit.\n")

    anthropic_client = anthropic.Anthropic()
    headers = {"Authorization": f"Bearer {token}"}
    conversation: list = []

    with httpx.Client(base_url=args.base_url, headers=headers, timeout=30) as http:
        while True:
            try:
                user_input = input("You: ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nBye!")
                break

            if not user_input:
                continue
            if user_input.lower() in ("exit", "quit", "q"):
                print("Bye!")
                break

            answer = run_turn(user_input, conversation, anthropic_client, http)
            print(f"\nAssistant: {answer}\n")


if __name__ == "__main__":
    main()
