import os
import logging
from dotenv import load_dotenv

# 1. LOAD ENVIRONMENT VARIABLES FIRST!
load_dotenv()

# 2. NOW we can safely import our LangChain modules
from langchain_core.messages import HumanMessage
from src.agent import app_graph

# Configure logging
logging.basicConfig(
    filename='app.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def main():
    if not os.getenv("GOOGLE_API_KEY"):
        print("ERROR: GOOGLE_API_KEY is not set. Please check your .env file.")
        return

    print("==================================================")
    print("🤖 AutoStream Conversational Agent Initialized")
    print("Type 'exit' to stop.")
    print("==================================================\n")
    
    state = {
        "messages": [],
        "intent": "unknown",
        "collected_info": {},
        "lead_captured": False
    }

    while True:
        user_input = input("You: ")
        if user_input.lower() in ['exit', 'quit']:
            break
            
        state["messages"].append(HumanMessage(content=user_input))
        result = app_graph.invoke(state)
        state = result

        latest_msg = state["messages"][-1]
        if not isinstance(latest_msg, HumanMessage):
            print(f"Agent: {latest_msg.content}")

if __name__ == "__main__":
    main()