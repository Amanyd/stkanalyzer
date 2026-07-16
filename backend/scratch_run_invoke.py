import asyncio
from agent import app
from langchain_core.messages import HumanMessage
import sys
import json

def main():
    print("Running query: 'should i buy persistent systems share'")
    initial_state = {"messages": [HumanMessage(content="should i buy persistent systems share (PERSISTENT.NS)?")]}
    
    result = app.invoke(initial_state)
    
    final_message = result["messages"][-1].content
    
    print("\n--- FINAL OUTPUT ---\n")
    print(final_message)
    
    tools_used = []
    for msg in result["messages"]:
        if msg.type == "tool_call" or getattr(msg, "tool_calls", None):
            for call in msg.tool_calls:
                tools_used.append(call["name"])
    
    print("\n--- TOOLS USED ---\n")
    print(tools_used)

if __name__ == "__main__":
    main()
