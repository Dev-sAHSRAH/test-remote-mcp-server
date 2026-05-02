from fastmcp import FastMCP
import random
import json

mcp = FastMCP("Simple Calculator Server")

@mcp.tool
def add(a: int, b: int) -> int:
    """Add two numbers together."""
    return a + b

@mcp.tool
def generate_random_number(start: int = 1, end: int = 100) -> int:
    """Generate a random number between start and end."""
    return random.randint(start, end)

@mcp.resource("info://server")
def server_info() -> str:
    info = {
        "name": "Simple Calculator Server",
        "version": "1.0",
        "description": "A simple server that provides basic calculator functions.",
        "tools": ["add", "generate_random_number"],
        "authors": ["Harsha"],
    }
    return json.dumps(info, indent=2)


