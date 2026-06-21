"""Minimal LangGraph agent using pydoll-tools as browser tools.

Run: uv run --extra all python examples/langgraph_agent.py
Needs an Anthropic API key in ANTHROPIC_API_KEY.
"""

import asyncio

from langgraph.prebuilt import create_react_agent

from pydoll_tools.langchain import aclose_tools, get_tools


async def main() -> None:
    tools = get_tools()  # all tools share one browser SessionManager
    agent = create_react_agent("anthropic:claude-sonnet-4-6", tools=tools)
    try:
        result = await agent.ainvoke(
            {
                "messages": [
                    {
                        "role": "user",
                        "content": "Open https://example.com and tell me the page's H1 text.",
                    }
                ]
            }
        )
        print(result["messages"][-1].content)
    finally:
        await aclose_tools(tools)


if __name__ == "__main__":
    asyncio.run(main())
