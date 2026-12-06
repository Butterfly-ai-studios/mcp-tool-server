"""A minimal Model Context Protocol (MCP) server over stdio.

MCP is JSON-RPC 2.0, one message per line on stdin/stdout. This file
implements the slice a tool server needs:

  initialize     -> handshake: protocol version + capabilities + server info
  notifications/initialized -> client is ready (no reply)
  ping           -> liveness
  tools/list     -> the tool catalogue with JSON Schemas
  tools/call     -> run one tool, return its text result

No SDK, no dependencies - the protocol is small enough to read end to
end, which is the point of this project. Anything written to stdout that
is not a JSON-RPC message corrupts the stream, so all logging goes to
stderr.
"""
from __future__ import annotations

import json
import sys

from .tools import TOOLS

PROTOCOL_VERSION = "2024-11-05"
SERVER_INFO = {"name": "mcp-tool-server", "version": "0.1.0"}


def handle(message: dict) -> dict | None:
    """Map one JSON-RPC message to its response (None = notification)."""
    method = message.get("method", "")
    msg_id = message.get("id")
    params = message.get("params") or {}

    if method == "initialize":
        return _result(msg_id, {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {"tools": {}},
            "serverInfo": SERVER_INFO,
        })
    if method.startswith("notifications/"):
        return None
    if method == "ping":
        return _result(msg_id, {})
    if method == "tools/list":
        return _result(msg_id, {"tools": [
            {"name": name, "description": spec["description"], "inputSchema": spec["schema"]}
            for name, spec in TOOLS.items()]})
    if method == "tools/call":
        return _call_tool(msg_id, params)
    return _error(msg_id, -32601, f"method not found: {method}")


def _call_tool(msg_id, params: dict) -> dict:
    name = params.get("name", "")
    args = params.get("arguments") or {}
    spec = TOOLS.get(name)
    if spec is None:
        return _result(msg_id, {"content": [{"type": "text", "text": f"unknown tool: {name}"}],
                                "isError": True})
    missing = [f for f in spec["schema"].get("required", []) if f not in args]
    if missing:
        return _result(msg_id, {"content": [{"type": "text",
                        "text": f"missing required arguments: {', '.join(missing)}"}],
                        "isError": True})
    try:
        text = spec["fn"](args)
        return _result(msg_id, {"content": [{"type": "text", "text": text}], "isError": False})
    except Exception as exc:  # tool errors are results, not protocol errors
        return _result(msg_id, {"content": [{"type": "text", "text": f"error: {exc}"}],
                                "isError": True})


def _result(msg_id, result: dict) -> dict:
    return {"jsonrpc": "2.0", "id": msg_id, "result": result}


def _error(msg_id, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": code, "message": message}}


def serve(stdin=None, stdout=None) -> None:
    stdin = stdin or sys.stdin
    stdout = stdout or sys.stdout
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            print("ignoring non-JSON line on stdin", file=sys.stderr)
            continue
        response = handle(message)
        if response is not None:
            stdout.write(json.dumps(response) + "\n")
            stdout.flush()
