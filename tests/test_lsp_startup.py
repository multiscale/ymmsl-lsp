import json
import subprocess


def send(proc, message):
    body = json.dumps(message).encode()
    header = f"Content-Length: {len(body)}\r\n\r\n".encode()

    proc.stdin.write(header + body)
    proc.stdin.flush()


def receive(proc):
    headers = {}

    while True:
        line = proc.stdout.readline().decode()

        if not line:
            raise RuntimeError("Server closed stdout")

        if line == "\r\n":
            break

        if ":" not in line:
            raise RuntimeError(f"Invalid LSP header line: {line!r}")

        key, value = line.split(":", 1)
        headers[key.lower()] = value.strip()

    length = int(headers["content-length"])
    payload = proc.stdout.read(length)

    return json.loads(payload)


proc = subprocess.Popen(
    ["./scripts/launch_language_server.py"],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
)

send(
    proc,
    {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "processId": None,
            "rootUri": None,
            "capabilities": {},
        },
    },
)

response = receive(proc)

assert response["id"] == 1
assert "capabilities" in response["result"]

send(
    proc,
    {
        "jsonrpc": "2.0",
        "id": 2,
        "method": "shutdown",
        "params": None,
    },
)

receive(proc)

send(
    proc,
    {
        "jsonrpc": "2.0",
        "method": "exit",
        "params": None,
    },
)

proc.wait(timeout=10)
assert proc.returncode == 0
