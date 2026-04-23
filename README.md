# AutoStream Social-to-Lead Agent

A Conversational AI Agent built for AutoStream to convert social media conversations into qualified business leads using LangGraph and Gemini 1.5 Flash / 2.5 Flash.

## How to Run Locally

1. **Clone the repository and navigate to the project directory:**
   `cd autostream-agent`

2. **Create and activate a virtual environment:**
   `python -m venv venv`
   *(On Windows: `venv\Scripts\activate`)*
   *(On Mac/Linux: `source venv/bin/activate`)*

3. **Install dependencies:**
   `pip install -r requirements.txt`

4. **Set up Environment Variables:**
   Create a `.env` file in the root directory and add your Google Gemini API key:
   `GOOGLE_API_KEY=your_gemini_api_key_here`

5. **Run the Agent:**
   `python app.py`

## Logging Details
The application automatically generates an `app.log` file that tracks the conversation flow, intent routing, and any tool executions. Ensure that you include this log file in your final project submission as requested.

## Architecture Explanation

This agent is built using **LangGraph** because it provides explicit, cyclic state management, which is crucial for robust agentic workflows. Unlike standard LangChain chains, LangGraph models the conversation as a state machine. 

State is managed via a `TypedDict` that retains the conversation history (`messages`), the current `intent`, the `collected_info` (name, email, platform), and a `lead_captured` boolean. 

When a user messages the bot, the graph enters the **Intent Classifier** node. A conditional edge routes the flow based on intent: casual greetings and product inquiries are routed to a **RAG Node** that queries a local JSON file. If the intent is classified as `high_intent`, traffic is routed to the **Lead Collector** node. This node uses structured LLM output to extract user details, updating the state. A secondary conditional edge evaluates if all three required fields exist in the state. Only when the state is fully populated does it transition to the **Tool Executor** node, ensuring the `mock_lead_capture` tool is never triggered prematurely.

## WhatsApp Deployment Integration

To integrate this LangGraph agent with WhatsApp using Webhooks, the following architecture would be used:

1. **Webhook Server:** Deploy a lightweight web server (e.g., FastAPI or Flask) on a cloud provider (AWS, Heroku, Render).
2. **Meta Developer Setup:** Configure a Meta App with the WhatsApp Business API. Set the Webhook URL to point to a `POST` endpoint on the deployed server and verify it using a verify token.
3. **Message Ingestion:** When a user sends a message on WhatsApp, Meta triggers an HTTP POST request to the Webhook containing the user's phone number and message payload.
4. **Agent Processing:** The FastAPI server parses the payload and feeds the user's text into the graph function. The session state must be stored externally (e.g., in Redis or a database keyed by the user's phone number) to maintain memory across asynchronous webhook calls.
5. **Response Delivery:** Once the LangGraph agent generates a response or triggers the lead capture tool, the server sends an HTTP POST request back to the Meta Graph API messages endpoint to deliver the AI's text back to the user's WhatsApp chat.