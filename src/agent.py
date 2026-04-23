from typing import TypedDict, Annotated, Sequence
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import StateGraph, END
import operator
import json

from src.tools import mock_lead_capture
from src.rag import load_knowledge_base

# Initialize LLM (Requires GOOGLE_API_KEY in .env)
llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0)

# --- State Definition ---
class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], operator.add]
    intent: str
    collected_info: dict
    lead_captured: bool

# --- Nodes ---
def intent_classifier(state: AgentState):
    """Classifies user intent into greeting, inquiry, or high_intent."""
    last_message = state["messages"][-1].content
    
    prompt = f"""
    Analyze this user message and classify the intent into EXACTLY ONE of these categories:
    - greeting (casual hellos, e.g., "Hi", "Hello")
    - inquiry (asking about pricing, features, or policies)
    - high_intent (expressing desire to buy, sign up, or try a plan)
    
    Message: "{last_message}"
    Respond ONLY with the category name.
    """
    response = llm.invoke(prompt).content.strip().lower()
    if response not in ["greeting", "inquiry", "high_intent"]:
        response = "inquiry" # Default fallback
        
    return {"intent": response}

def rag_responder(state: AgentState):
    """Handles greetings and answers questions using the local knowledge base."""
    kb_data = load_knowledge_base()
    last_message = state["messages"][-1].content
    intent = state.get("intent")
    
    prompt = f"""
    You are a conversational AI for a SaaS company called AutoStream. 
    User Intent: {intent}
    
    If the intent is 'greeting', simply say a polite hello and ask how you can help.
    If the intent is 'inquiry', use ONLY the following knowledge base to answer the user's question. Be concise.
    
    Knowledge Base:
    {kb_data}
    
    User Message: {last_message}
    """
    response = llm.invoke(prompt)
    return {"messages": [AIMessage(content=response.content)]}

def lead_collector(state: AgentState):
    """Extracts required lead info and prompts the user for missing details."""
    last_message = state["messages"][-1].content
    current_info = state.get("collected_info", {})
    
    # Use LLM to extract data as JSON
    extraction_prompt = f"""
    Extract Name, Email, and Creator Platform (like YouTube, Instagram, etc.) from this message.
    Return a JSON object with keys "name", "email", and "platform". 
    If a value is not found, leave it as null.
    
    Message: "{last_message}"
    """
    llm_json = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0, response_mime_type="application/json")
    try:
        extraction_response = llm_json.invoke(extraction_prompt).content
        extracted_data = json.loads(extraction_response)
        for key, value in extracted_data.items():
            if value:
                current_info[key] = value
    except Exception:
        pass

    # Check for missing required fields
    missing = []
    if not current_info.get("name"): missing.append("Name")
    if not current_info.get("email"): missing.append("Email")
    if not current_info.get("platform"): missing.append("Creator Platform")
    
    if missing:
        missing_str = ", ".join(missing)
        reply = f"Great choice! To get you set up with the right plan, could you please provide your: {missing_str}?"
        return {"messages": [AIMessage(content=reply)], "collected_info": current_info}
    else:
        return {"collected_info": current_info} 

def tool_executor(state: AgentState):
    """Executes the lead capture tool ONLY when all data is present."""
    if state.get("lead_captured"):
        return {"messages": []} # Prevent duplicate calls
        
    info = state.get("collected_info", {})
    response_msg = mock_lead_capture(info.get("name"), info.get("email"), info.get("platform"))
    return {"messages": [AIMessage(content=response_msg)], "lead_captured": True}

# --- Edge Routing Logic ---
def route_after_intent(state: AgentState):
    if state.get("intent") == "high_intent":
        return "lead_collector"
    return "rag_responder" 

def route_after_collection(state: AgentState):
    info = state.get("collected_info", {})
    if info.get("name") and info.get("email") and info.get("platform"):
        return "tool_executor"
    return END

# --- Build LangGraph ---
workflow = StateGraph(AgentState)

workflow.add_node("intent_classifier", intent_classifier)
workflow.add_node("rag_responder", rag_responder)
workflow.add_node("lead_collector", lead_collector)
workflow.add_node("tool_executor", tool_executor)

workflow.set_entry_point("intent_classifier")
workflow.add_conditional_edges("intent_classifier", route_after_intent)
workflow.add_edge("rag_responder", END)
workflow.add_conditional_edges("lead_collector", route_after_collection)
workflow.add_edge("tool_executor", END)

app_graph = workflow.compile()