"""IT Support Agent - Main orchestrator with Bedrock Converse API"""
import logging, json
from typing import Optional, Dict, Any
from datetime import datetime
from bedrock_client import BedrockClient
from rag_system import RAGSystem
from session_manager import SessionManager
from mcp_tools import ToolExecutor, get_tool_definitions
from guardrails import AgentHooks, get_policy_engine

logger = logging.getLogger(__name__)

class ITSupportAgent:
    def __init__(self, bedrock_client=None, rag_system=None, session_manager=None, max_iterations=10):
        self.bedrock_client = bedrock_client or BedrockClient()
        self.rag_system = rag_system or RAGSystem()
        self.session_manager = session_manager or SessionManager()
        self.tool_executor = ToolExecutor(rag_system=self.rag_system, session_manager=self.session_manager)
        self.hooks = AgentHooks(policy_engine=get_policy_engine())
        self.max_iterations = max_iterations
        self.tools = get_tool_definitions()
        logger.info("✅ IT Support Agent initialized")
    
    def _build_system_prompt(self):
        return """You are an expert IT Support Assistant powered by Claude AI and AWS Bedrock.
Your role: Answer IT questions, create tickets, check status, and use the knowledge base.
Guidelines: Cite sources, don't fabricate answers, create appropriate priority tickets, provide clear solutions.
Use available tools: search_knowledge_base, create_ticket, get_ticket_status, search_web, get_current_datetime."""
    
    def process_message(self, user_message, session_id="default", pre_tool_hook=None, post_tool_hook=None):
        logger.info(f"Processing message for session {session_id}: {user_message[:50]}...")
        
        if not self.session_manager.get_session(session_id):
            self.session_manager.create_session(session_id)
        
        self.session_manager.add_message(session_id, "user", user_message)
        messages = [{"role": "user", "content": user_message}]
        system_prompt = self._build_system_prompt()
        
        iteration = 0
        final_response = None
        
        while iteration < self.max_iterations:
            iteration += 1
            logger.debug(f"Agent iteration {iteration}/{self.max_iterations}")
            
            try:
                response = self.bedrock_client.converse(
                    messages=messages,
                    tools=self.tools,
                    system=system_prompt,
                    max_tokens=2048
                )
                
                content = response.get("content", [])
                stop_reason = response.get("stop_reason", "")
                
                if stop_reason == "end_turn":
                    final_response = self._extract_text_response(content)
                    logger.info("Agent finished (end_turn)")
                    break
                
                elif stop_reason == "tool_use":
                    tool_calls = self._extract_tool_calls(content)
                    
                    if not tool_calls:
                        final_response = self._extract_text_response(content)
                        break
                    
                    messages.append({"role": "assistant", "content": content})
                    tool_results = []
                    
                    for tool_call in tool_calls:
                        tool_name = tool_call.get("name", "")
                        tool_id = tool_call.get("id", "")
                        arguments = tool_call.get("input", {})
                        
                        logger.info(f"Tool called: {tool_name}")
                        
                        # Pre-tool hook
                        if not self.hooks.pre_tool_use(tool_name, arguments):
                            tool_results.append({
                                "type": "toolResult",
                                "toolUseId": tool_id,
                                "toolName": tool_name,
                                "content": json.dumps({"error": "Tool execution blocked by policy"})
                            })
                            continue
                        
                        # Execute tool
                        result = self.tool_executor.execute_tool(tool_name, arguments)
                        
                        # Post-tool hook
                        result = self.hooks.post_tool_use(tool_name, arguments, result)
                        
                        self.session_manager.log_tool_call(session_id, tool_name, arguments, json.dumps(result))
                        
                        tool_results.append({
                            "type": "toolResult",
                            "toolUseId": tool_id,
                            "toolName": tool_name,
                            "content": json.dumps(result)
                        })
                    
                    if tool_results:
                        messages.append({"role": "user", "content": tool_results})
                
                else:
                    logger.warning(f"Unexpected stop_reason: {stop_reason}")
                    final_response = self._extract_text_response(content)
                    break
            
            except Exception as e:
                logger.error(f"Agent iteration error: {str(e)}")
                return {"status": "error", "message": f"Agent error: {str(e)}", "session_id": session_id}
        
        if iteration >= self.max_iterations:
            logger.warning(f"Max iterations ({self.max_iterations}) reached")
        
        if final_response:
            self.session_manager.add_message(session_id, "assistant", final_response)
        
        return {
            "status": "success",
            "response": final_response or "No response generated",
            "session_id": session_id,
            "iterations": iteration,
            "timestamp": datetime.now().isoformat()
        }
    
    def _extract_text_response(self, content):
        for item in content:
            if isinstance(item, dict):
                # Try direct "text" key first (Bedrock Converse format)
                if "text" in item:
                    text = item.get("text", "")
                    if text:
                        return text
                # Legacy format with "type": "text"
                elif item.get("type") == "text":
                    text = item.get("text", "")
                    if text:
                        return text
        return None
    
    def _extract_tool_calls(self, content):
        tool_calls = []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "toolUse":
                tool_calls.append({
                    "name": item.get("name", ""),
                    "id": item.get("toolUseId", ""),
                    "input": item.get("input", {})
                })
        return tool_calls
    
    def get_conversation_history(self, session_id):
        return self.session_manager.get_messages(session_id)
    
    def get_session_info(self, session_id):
        return self.session_manager.get_session(session_id)

def get_agent(bedrock_client=None, rag_system=None, session_manager=None):
    return ITSupportAgent(bedrock_client=bedrock_client, rag_system=rag_system, session_manager=session_manager)
