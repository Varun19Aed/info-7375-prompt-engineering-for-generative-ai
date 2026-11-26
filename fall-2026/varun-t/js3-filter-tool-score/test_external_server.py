import json
import subprocess
from pathlib import Path

root = Path("sandbox_fs").resolve()

server = Path(
    "sandbox_fs_runtime/node_modules/"
    ".bin/mcp-server-filesystem"
).resolve()

transcript = []

process = subprocess.Popen(
    ["node", str(server), str(root)],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    text=True
)

def send(message):
    transcript.append({
        "direction": "client_to_server",
        "message": message
    })

    process.stdin.write(json.dumps(message) + "\n")
    process.stdin.flush()

    if "id" not in message:
        return None

    while True:
        line = process.stdout.readline()

        if not line:
            raise RuntimeError("No server response")

        response = json.loads(line)

        transcript.append({
            "direction": "server_to_client",
            "message": response
        })

        if response.get("id") == message["id"]:
            return response

def request(rid, method, params=None):
    return send({
        "jsonrpc": "2.0",
        "id": rid,
        "method": method,
        "params": params or {}
    })

def call(rid, name, args):
    return request(rid, "tools/call", {
        "name": name,
        "arguments": args
    })

def failed(response):
    return (
        "error" in response
        or response.get("result", {}).get("isError", False)
    )

try:
    response = request(1, "initialize", {
        "protocolVersion": "2024-11-05",
        "capabilities": {},
        "clientInfo": {
            "name": "js3-external-test",
            "version": "1.0"
        }
    })

    assert not failed(response)
    print("PASS: initialize")

    send({
        "jsonrpc": "2.0",
        "method": "notifications/initialized"
    })

    response = request(2, "tools/list")

    tools = [
        t["name"]
        for t in response["result"]["tools"]
    ]

    print("Declared tools:", tools)

    read_tool = (
        "read_text_file"
        if "read_text_file" in tools
        else "read_file"
    )

    response = call(3, read_tool, {
        "path": str(root / "sample.txt")
    })

    assert not failed(response)
    assert "Fictional job posting" in json.dumps(response)
    print("PASS: permitted file read")

    response = call(4, read_tool, {
        "path": str(root.parent / "FILTER.md")
    })

    assert failed(response)
    print("PASS: outside-directory read rejected")

    response = call(5, "write_file", {
        "path": str(root / "write_test.txt"),
        "content": "Disposable test content"
    })

    assert not failed(response)
    assert (root / "write_test.txt").read_text() == (
        "Disposable test content"
    )

    print("PASS: write capability demonstrated")

    print("External server checks completed.")

finally:
    process.stdin.close()

    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.terminate()
        process.wait(timeout=5)

    Path("reports/external_tool_transcript.json").write_text(
        json.dumps(transcript, indent=2)
    )

    print("Saved external tool transcript")
