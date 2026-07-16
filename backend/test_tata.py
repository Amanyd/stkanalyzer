import asyncio
from agent import app

def test():
    inputs = {"messages": [("user", "should i buy tata motors today")]}
    print("Invoking agent...")
    result = app.invoke(inputs)
    print("Intent:", result.get("intent"))
    print("Ticker:", result.get("ticker"))
    print("Plan:", result.get("plan"))
    print("Evidence blocks:", len(result.get("evidence", [])))
    print("Final Message:\n")
    print(result["messages"][-1].content)

if __name__ == "__main__":
    test()
