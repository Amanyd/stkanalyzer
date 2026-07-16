import asyncio
from agent import app
from langchain_core.messages import HumanMessage
import sys
import json

async def main():
    print("Running query: 'should i buy persistent systems share'")
    initial_state = {"messages": [HumanMessage(content="should i buy persistent systems share (PERSISTENT.NS)?")]}
    
    tools_used = []
    final_message = ""
    
    async for event in app.astream_events(initial_state, version="v1"):
        kind = event["event"]
        if kind == "on_tool_start":
            tools_used.append(event.get("name"))
            print(f"-> TOOL CALLED: {event.get('name')}")
        elif kind == "on_chat_model_stream":
            chunk = event["data"]["chunk"].content
            if chunk:
                final_message += chunk
                
    print("\n--- FINAL OUTPUT ---\n")
    print(final_message)
    print("\n--- TOOLS USED ---\n")
    print(tools_used)

if __name__ == "__main__":
    asyncio.run(main())
