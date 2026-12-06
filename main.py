"""Run the MCP server on stdio:  python main.py
Point any MCP client (Claude Desktop, Cursor, an agent framework) at
that command and the tools in server/tools.py become callable."""
from server.protocol import serve

if __name__ == "__main__":
    serve()
