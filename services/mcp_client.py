from mcp import Client


MCP_SERVER_URL = "http://127.0.0.1:8001/mcp"


async def call_mcp_tool(
    tool_name: str,
    arguments: dict | None = None,
):
    """
    Connect to the internal MCP server
    and execute one MCP tool.
    """

    async with Client(MCP_SERVER_URL) as client:

        result = await client.call_tool(
            tool_name,
            arguments or {},
        )

        return result


def extract_mcp_result(result) -> str:
    """
    Convert an MCP tool result into readable text.
    """

    if hasattr(result, "structured_content"):
        structured = result.structured_content

        if structured is not None:
            return str(structured)

    if hasattr(result, "content"):
        return "\n".join(
            getattr(item, "text", str(item))
            for item in result.content
        )

    return str(result)