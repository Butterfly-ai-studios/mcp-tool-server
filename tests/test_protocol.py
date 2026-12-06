import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

os.environ["NOTES_FILE"] = os.path.join(tempfile.mkdtemp(), "notes.json")

from server.protocol import handle, serve


def rpc(method, params=None, msg_id=1):
    return handle({"jsonrpc": "2.0", "id": msg_id, "method": method, "params": params or {}})


class HandshakeTest(unittest.TestCase):
    def test_initialize(self):
        resp = rpc("initialize")
        self.assertEqual(resp["result"]["serverInfo"]["name"], "mcp-tool-server")
        self.assertIn("tools", resp["result"]["capabilities"])

    def test_notification_has_no_reply(self):
        self.assertIsNone(rpc("notifications/initialized"))

    def test_unknown_method_is_jsonrpc_error(self):
        resp = rpc("bogus/method")
        self.assertEqual(resp["error"]["code"], -32601)


class ToolsTest(unittest.TestCase):
    def test_list(self):
        resp = rpc("tools/list")
        names = {t["name"] for t in resp["result"]["tools"]}
        self.assertEqual(names, {"calculator", "word_count", "note_add", "note_search"})

    def test_calculator_call(self):
        resp = rpc("tools/call", {"name": "calculator", "arguments": {"expression": "12 * (3 + 4)"}})
        self.assertEqual(resp["result"]["content"][0]["text"], "84")
        self.assertFalse(resp["result"]["isError"])

    def test_missing_argument_is_tool_error(self):
        resp = rpc("tools/call", {"name": "calculator", "arguments": {}})
        self.assertTrue(resp["result"]["isError"])

    def test_notes_round_trip(self):
        rpc("tools/call", {"name": "note_add", "arguments": {"title": "Demo", "body": "MCP notes work"}})
        resp = rpc("tools/call", {"name": "note_search", "arguments": {"query": "MCP"}})
        self.assertIn("MCP notes work", resp["result"]["content"][0]["text"])

    def test_stdio_stream(self):
        lines = "\n".join(json.dumps(m) for m in [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
        ]) + "\n"
        out = io.StringIO()
        serve(stdin=io.StringIO(lines), stdout=out)
        responses = [json.loads(l) for l in out.getvalue().splitlines()]
        self.assertEqual([r["id"] for r in responses], [1, 2])  # notification produced no reply


if __name__ == "__main__":
    unittest.main()
