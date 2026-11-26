import json
import subprocess
import sys
from pathlib import Path

transcript = []

process = subprocess.Popen(
    [sys.executable, "tool_server.py"],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    text=True
)

def send(request):
    transcript.append({
        "direction": "client_to_server",
        "message": request
    })

    process.stdin.write(json.dumps(request) + "\n")
    process.stdin.flush()

    if "id" not in request:
        return None

    line = process.stdout.readline()

    if not line:
        raise RuntimeError("Server returned no response")

    response = json.loads(line)

    transcript.append({
        "direction": "server_to_client",
        "message": response
    })

    return response

def request(rid, method, params=None):
    return send({
        "jsonrpc": "2.0",
        "id": rid,
        "method": method,
        "params": params or {}
    })

def tool(rid, name, args):
    return request(rid, "tools/call", {
        "name": name,
        "arguments": args
    })["result"]

try:
    response = request(1, "initialize", {
        "protocolVersion": "2024-11-05",
        "capabilities": {},
        "clientInfo": {
            "name": "local-python-test-client",
            "version": "1.0"
        }
    })

    assert "tools" in response["result"]["capabilities"]
    print("PASS: initialize")

    send({
        "jsonrpc": "2.0",
        "method": "notifications/initialized"
    })

    response = request(2, "tools/list")
    assert len(response["result"]["tools"]) == 3
    print("PASS: tools/list")

    result = tool(3, "search_jobs", {
        "query": "Full Stack",
        "limit": 3
    })

    assert not result["isError"]
    jobs = json.loads(result["content"][0]["text"])
    assert 0 < len(jobs) <= 3
    print("PASS: search_jobs")

    posting_id = jobs[0]["id"]

    result = tool(4, "get_posting", {"id": posting_id})
    posting = json.loads(result["content"][0]["text"])
    assert posting["id"] == posting_id
    assert "source" in posting
    print("PASS: get_posting")

    result = tool(5, "explain_score", {"id": posting_id})
    explanation = json.loads(result["content"][0]["text"])
    assert explanation["score"] == jobs[0]["score"]
    print("PASS: explain_score")

    result = tool(6, "get_posting", {"id": "missing"})
    assert result["isError"]
    print("PASS: unknown posting rejected")

    result = tool(7, "search_jobs", {
        "query": "Engineer",
        "limit": 1000
    })
    assert result["isError"]
    print("PASS: invalid limit rejected")

    result = tool(8, "apply_for_job", {})
    assert result["isError"]
    print("PASS: unauthorized tool rejected")

    result = tool(9, "get_posting", {
        "id": "../../etc/passwd"
    })
    assert result["isError"]
    print("PASS: path traversal input rejected")

    print("All 9 local protocol checks passed.")

finally:
    process.stdin.close()
    process.wait(timeout=5)

    Path("reports/tool_transcript.json").write_text(
        json.dumps(transcript, indent=2)
    )

    print("Saved reports/tool_transcript.json")
