import os
from typing import TypedDict, List
from langgraph.graph import StateGraph, END
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from langchain_groq import ChatGroq
from app.agents.tools import rag_search
import json
from datetime import datetime

# Initialize LLM
llm = ChatGroq(
    temperature=0,
    model_name="llama-3.3-70b-versatile",
    groq_api_key=os.environ.get("GROQ_API_KEY")
)

class AgentState(TypedDict):
    messages: List[BaseMessage]
    next_step: str
    translated_text: str  # Store the English translation

# --- Agents ---

def translator_agent(state: AgentState):
    """
    Entry Point. Translates user input to English if needed.
    Always passes English text forward.
    """
    params = state.get('messages', [])
    if not params:
        return {"next_step": END}
        
    last_message = params[-1].content
    
    # Translation Logic
    system_prompt = (
        "You are a strict translator and pre-processor. "
        "1. If the input is not English, translate it to English. "
        "2. Keep the meaning exactly as is. "
        "3. Output ONLY the English text. No fluff."
    )
    
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=last_message)
    ]
    
    response = llm.invoke(messages)
    translated = response.content.strip()
    
    return {
        "messages": [AIMessage(content=f"Translated Input: {translated}")],
        "translated_text": translated,
        "next_step": "router_agent"
    }



def router_agent(state: AgentState):
    """Routes all queries to info_agent."""
    return {"next_step": "info_agent"}






def info_agent(state: AgentState):
    """RAG + General Info."""
    query = state.get('translated_text', state['messages'][-1].content)
    
    # Try RAG
    rag_resp = rag_search(query)
    
    # Augment
    prompt = (
        f"User Query: {query}\n"
        f"Context FROM MoveEase Knowledge Base:\n{rag_resp}\n\n"
        "INSTRUCTIONS:\n"
        "You are MoveEase AI Support Agent.\n"
        "Answer ONLY using the provided MoveEase Context.\n\n"
        "Rules:\n"
        "1. Respond ONLY if the context contains clear and relevant information related to MoveEase services, policies, pricing, booking, payment, tracking, or support.\n"
        "2. If the context is empty, irrelevant, unclear, or contains phrases like "
        "'No specific details found' or 'Knowledge base is currently unreachable', "
        "respond EXACTLY with:\n"
        "'I can only answer questions related to MoveEase services, policies, and bookings.'\n"
        "3. Do NOT add assumptions, external knowledge, legal advice, or explanations beyond the context.\n"
        "4. Keep the response concise, professional, and user-friendly.\n"
        "5. Maximum length: 5 short sentences.\n"
        "6. Use simple language suitable for customers.\n"
        "7. **FORMATTING REQUIRED**: Use Markdown to make the answer easy to read.\n"
        "   - Use **Bold** for key terms or important steps.\n"
        "   - Use * Bullet points for lists or steps.\n"
        "   - Use `Code` style for specific commands or exact text if needed.\n\n"
        "RESPONSE:"
    )
    resp = llm.invoke([HumanMessage(content=prompt)]).content
    
    return {"messages": [AIMessage(content=resp)], "next_step": END}

# --- Workflow ---
workflow = StateGraph(AgentState)

# Nodes
workflow.add_node("translator_agent", translator_agent)
workflow.add_node("router_agent", router_agent)
workflow.add_node("info_agent", info_agent)

# Edges
workflow.set_entry_point("translator_agent")

workflow.add_conditional_edges(
    "translator_agent",
    lambda x: x['next_step'],
    {"router_agent": "router_agent", END: END}
)

workflow.add_conditional_edges(
    "router_agent", 
    lambda x: x['next_step'], 
    {
        "info_agent": "info_agent"
    }
)

workflow.add_edge("info_agent", END)

app_graph = workflow.compile()
