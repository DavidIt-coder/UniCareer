"""独立的校招宝 MCP 客户端。演示流程不访问外部服务。"""
import asyncio

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from app.config import MCP_URL


async def list_tools():
    async with asyncio.timeout(20):
        async with streamable_http_client(MCP_URL) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.list_tools()
                return result.tools


# TODO MCP：对照工具 schema 实现 search_campus_jobs 和 get_job_detail。
if __name__ == "__main__":
    try:
        tools = asyncio.run(list_tools())
    except Exception as error:
        while isinstance(error, BaseExceptionGroup):
            error = error.exceptions[0]
        raise SystemExit(f"MCP 工具发现失败（{type(error).__name__}）：{error}") from None
    for tool in tools:
        print(tool.name, list(tool.inputSchema.get("properties", {})))
