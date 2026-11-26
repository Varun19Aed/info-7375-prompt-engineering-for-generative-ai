import json
import sys
from engine import load, score

POSTINGS = {p["id"]: p for p in load()}

TOOLS = [
    {
        "name": "search_jobs",
        "description": "Search local job posting titles.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 20
                }
            },
            "required": ["query"],
            "additionalProperties": False
        }
    },
    {
        "name": "get_posting",
        "description": "Retrieve a local posting and its source evidence.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "id": {"type": "string"}
            },
            "required": ["id"],
            "additionalProperties": False
        }
    },
    {
        "name": "explain_score",
        "description": "Explain the baseline deterministic score.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "id": {"type": "string"}
            },
            "required": ["id"],
            "additionalProperties": False
        }
    }
]

def call_tool(name, args):
    if not isinstance(args, dict):
        raise ValueError("Arguments must be an object")

    if name == "search_jobs":
        if set(args) - {"query", "limit"}:
            raise ValueError("Unexpected arguments")

        query = args.get("query")
        limit = args.get("limit", 5)

        if not isinstance(query, str) or not query.strip():
            raise ValueError("Query must be a nonempty string")

        if type(limit) is not int or not 1 <= limit <= 20:
            raise ValueError("Limit must be between 1 and 20")

        matches = [
            {
                "id": p["id"],
                "title": p["title"],
                "company": p["company"],
                "score": score(p)["score"]
            }
            for p in POSTINGS.values()
            if query.lower() in p["title"].lower()
        ]

        matches.sort(key=lambda p: (-p["score"], p["id"]))
        return matches[:limit]

    if name not in ("get_posting", "explain_score"):
        raise ValueError("Unknown tool")

    if set(args) != {"id"}:
        raise ValueError("Exactly one id is required")

    posting_id = args["id"]

    if not isinstance(posting_id, str):
        raise ValueError("ID must be a string")

    if posting_id not in POSTINGS:
        raise ValueError("Unknown posting ID")

    p = POSTINGS[posting_id]

    if name == "get_posting":
        return p

    return {
        "id": p["id"],
        "title": p["title"],
        **score(p),
        "limitation": "Score indicates relevance, not eligibility."
    }

def handle(request):
    rid = request.get("id")
    method = request.get("method")
    params = request.get("params", {})

    if method == "notifications/initialized":
        return None

    if "id" not in request:
        return None

    response = {"jsonrpc": "2.0", "id": rid}

    if method == "initialize":
        response["result"] = {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {}},
            "serverInfo": {
                "name": "js3-job-tools",
                "version": "1.0.0"
            }
        }

    elif method == "ping":
        response["result"] = {}

    elif method == "tools/list":
        response["result"] = {"tools": TOOLS}

    elif method == "tools/call":
        try:
            result = call_tool(
                params.get("name"),
                params.get("arguments", {})
            )

            response["result"] = {
                "content": [{
                    "type": "text",
                    "text": json.dumps(result)
                }],
                "isError": False
            }

        except (ValueError, TypeError) as e:
            response["result"] = {
                "content": [{
                    "type": "text",
                    "text": str(e)
                }],
                "isError": True
            }

    else:
        response["error"] = {
            "code": -32601,
            "message": "Method not found"
        }

    return response

if __name__ == "__main__":
    for line in sys.stdin:
        try:
            request = json.loads(line)
            response = handle(request)

            if response is not None:
                print(json.dumps(response), flush=True)

        except Exception:
            print(json.dumps({
                "jsonrpc": "2.0",
                "id": None,
                "error": {
                    "code": -32600,
                    "message": "Invalid request"
                }
            }), flush=True)
