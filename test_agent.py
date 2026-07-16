import os
import sys
from dotenv import load_dotenv

sys.path.append(os.path.join(os.getcwd(), 'backend'))

try:
    from backend.agent import graph
    from langchain_core.messages import HumanMessage
    
    result = graph.invoke({"messages": [HumanMessage(content="Hello")]})
    print("Success:", result)
except Exception as e:
    import traceback
    traceback.print_exc()
