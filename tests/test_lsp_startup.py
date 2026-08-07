#!/usr/bin/env python3

import json
import subprocess
import sys
from typing import Any


def send(proc: subprocess.Popen[bytes], message: Any):
    body = json.dumps(message).encode("utf-8")
    header = f"Content-Length: {len(body)}\r\n\r\n".encode("ascii")
    assert proc.stdin
    proc.stdin.write(header + body)
    proc.stdin.flush()


def receive(proc: subprocess.Popen[bytes]):
    headers = {}
    assert proc.stdout
    while True:

        line = proc.stdout.readline().decode("ascii")

        if not line:
            returncode = proc.poll()

            stderr = ""
            if proc.stderr is not None:
                stderr = proc.stderr.read().decode("utf-8", errors="replace")

            raise RuntimeError(
                f"Language server closed stdout "
                f"(returncode={returncode})\n\n"
                f"stderr:\n{stderr}"
            )

        if line == "\r\n":
            break

        key, value = line.split(":", 1)
        headers[key.lower()] = value.strip()

    length = int(headers["content-length"])
    payload = proc.stdout.read(length)

    return json.loads(payload)


if len(sys.argv) != 2:
    print(f"Usage: {sys.argv[0]} <language-server-executable>")
    sys.exit(1)

executable = sys.argv[1]

proc = subprocess.Popen(
    [executable],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
)

try:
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

    response = receive(proc)
    assert response["id"] == 2

    send(
        proc,
        {
            "jsonrpc": "2.0",
            "method": "exit",
            "params": None,
        },
    )

    proc.wait(timeout=10)

    if proc.returncode != 0:
        stderr = (
            proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
        )

        raise RuntimeError(
            f"Language server exited with code {proc.returncode}\n\n"
            f"stderr:\n{stderr}"
        )

    print("PASS: LSP initialize/shutdown cycle completed successfully")

except Exception as e:

    stderr = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""

    if stderr.strip():
        print("\n=== Language server stderr ===", file=sys.stderr)
        print(e, file=sys.stderr)
        print(stderr, file=sys.stderr)


finally:
    if proc.poll() is None:
        proc.kill()
        proc.wait()
