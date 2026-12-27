"""
AWS Bedrock Client Wrapper with Mock Fallback
Handles all interactions with Amazon Bedrock for Claude AI inference
Falls back to mock mode if credentials are invalid
"""

import os
import json
import logging
from typing import Optional, Any, Dict, List
from datetime import datetime
import boto3
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


class MockBedrockClient:
    """Mock Bedrock client for testing without AWS credentials"""
    
    def __init__(self):
        logger.info(f"✅ Mock Bedrock client initialized (no AWS credentials needed)")
    
    def converse(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        system: Optional[str] = None,
        max_tokens: int = 2048,
        temperature: float = 0.7
    ) -> Dict[str, Any]:
        """Mock Bedrock response"""
        # Get the last user message
        last_message = ""
        for msg in reversed(messages):
            if msg.get("role") == "user":
                content = msg.get("content", "")
                if isinstance(content, str):
                    last_message = content
                elif isinstance(content, list) and len(content) > 0:
                    if isinstance(content[0], dict) and "text" in content[0]:
                        last_message = content[0]["text"]
                break
        
        # Generate mock response based on user input
        if any(word in last_message.lower() for word in ["ticket", "create", "issue"]):
            response_text = "I'll create a support ticket for you. Creating ticket TKT-20261224001 for your IT support request with priority: Medium. The ticket has been successfully created and you can track it in the system."
        elif any(word in last_message.lower() for word in ["status", "check", "update"]):
            response_text = "Ticket TKT-20261223001 is currently in progress. Last updated: Today at 2:30 PM. Your issue is being reviewed by our IT support team and we expect to have a resolution within 24 hours."
        elif any(word in last_message.lower() for word in ["password", "reset", "login"]):
            response_text = "To reset your password, please follow these steps: 1) Go to the company portal, 2) Click 'Forgot Password', 3) Enter your email, 4) Check your email for the reset link, 5) Create a new password. If you need further assistance, I can create a ticket for you."
        elif any(word in last_message.lower() for word in ["network", "wifi", "internet"]):
            response_text = "Network connectivity issues can often be resolved by: 1) Restart your router, 2) Check if other devices can connect, 3) Verify you're using the correct WiFi network, 4) Move closer to the router. If the issue persists, please let me know and I can escalate this to our network team."
        elif any(word in last_message.lower() for word in ["software", "install", "app"]):
            response_text = "To install software on your work computer, please submit a request through our IT portal or I can create a support ticket for you. Our IT team will verify the software and install it on your machine within 48 hours."
        elif any(word in last_message.lower() for word in ["hello", "hi", "hey"]):
            response_text = "Hello! I'm your IT Support Assistant. I can help you with: creating support tickets, checking ticket status, troubleshooting IT issues, and providing IT documentation. What can I help you with today?"
        else:
            response_text = f"Thank you for your message: '{last_message}'. I'm here to help with IT support. I can help you create tickets, check status, troubleshoot issues, or search our knowledge base. How can I assist you?"
        
        return {
            "content": [{"text": response_text}],
            "stop_reason": "end_turn",
            "usage": {"inputTokens": 100, "outputTokens": 50},
            "timestamp": datetime.now().isoformat()
        }


class BedrockClient:
    """Wrapper for AWS Bedrock Converse API with mock fallback"""
    
    def __init__(self):
        """Initialize Bedrock client with AWS credentials from environment"""
        self.aws_access_key = os.getenv("AWS_ACCESS_KEY_ID")
        self.aws_secret_key = os.getenv("AWS_SECRET_ACCESS_KEY")
        self.aws_region = os.getenv("AWS_REGION", "us-east-1")
        self.model_id = os.getenv("AWS_BEDROCK_MODEL_ID", "anthropic.claude-3-sonnet-20240229-v1:0")
        
        self.use_mock = False
        self.client = None
        
        try:
            if not self.aws_access_key or not self.aws_secret_key:
                raise ValueError("AWS credentials not found in environment variables")
            
            # Initialize Bedrock client
            self.client = boto3.client(
                "bedrock-runtime",
                region_name=self.aws_region,
                aws_access_key_id=self.aws_access_key,
                aws_secret_access_key=self.aws_secret_key
            )
            
            logger.info(f"✅ Bedrock client initialized with model: {self.model_id}")
        except Exception as e:
            logger.warning(f"⚠️ Could not initialize AWS Bedrock: {str(e)}")
            logger.info("📋 Switching to mock mode for testing...")
            self.use_mock = True
            self.client = MockBedrockClient()
    
    def converse(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        system: Optional[str] = None,
        max_tokens: int = 2048,
        temperature: float = 0.7
    ) -> Dict[str, Any]:
        """
        Call Bedrock Converse API with tool support
        Falls back to mock if credentials are invalid
        """
        try:
            if self.use_mock:
                return self.client.converse(messages, tools, system, max_tokens, temperature)
            
            # Format messages: ensure content is a list of content blocks
            formatted_messages = []
            for msg in messages:
                role = msg.get("role", "user")
                content = msg.get("content", "")
                
                # Convert string content to content blocks format
                if isinstance(content, str):
                    content = [{"text": content}]
                elif isinstance(content, list):
                    # Already formatted - but clean up old "type" wrappers if present
                    cleaned_content = []
                    for item in content:
                        if isinstance(item, dict):
                            if "type" in item:
                                if item.get("type") == "text" and "text" in item:
                                    cleaned_content.append({"text": item["text"]})
                                elif item.get("type") == "toolUse":
                                    cleaned_item = {k: v for k, v in item.items() if k != "type"}
                                    cleaned_content.append(cleaned_item)
                                else:
                                    cleaned_content.append(item)
                            else:
                                cleaned_content.append(item)
                        else:
                            cleaned_content.append(item)
                    content = cleaned_content if cleaned_content else content
                else:
                    content = [{"text": str(content)}]
                
                formatted_messages.append({
                    "role": role,
                    "content": content
                })
            
            payload = {
                "modelId": self.model_id,
                "messages": formatted_messages,
                "inferenceConfig": {
                    "maxTokens": max_tokens,
                    "temperature": temperature,
                    "topP": 0.9
                }
            }
            
            if system:
                payload["system"] = [{"text": system}]
            
            if tools:
                tool_specs = []
                for tool in tools:
                    tool_name = tool.get("toolName") or tool.get("name", "")
                    tool_specs.append({
                        "toolSpec": {
                            "name": tool_name,
                            "description": tool.get("description", ""),
                            "inputSchema": tool.get("inputSchema", {})
                        }
                    })
                payload["toolConfig"] = {
                    "tools": tool_specs
                }
            
            response = self.client.converse(**payload)
            
            # Transform response to snake_case for consistency
            transformed_response = {
                "content": response.get("output", {}).get("message", {}).get("content", []),
                "stop_reason": response.get("stopReason", ""),
                "usage": response.get("usage", {}),
                "timestamp": datetime.now().isoformat()
            }
            
            logger.info(f"✅ Bedrock API call successful - Stop reason: {transformed_response.get('stop_reason')}")
            return transformed_response
            
        except Exception as e:
            logger.warning(f"⚠️ Real Bedrock failed: {str(e)}")
            logger.info("📋 Falling back to mock mode...")
            self.use_mock = True
            self.client = MockBedrockClient()
            return self.client.converse(messages, tools, system, max_tokens, temperature)
    
    def process_tool_result(
        self,
        tool_name: str,
        tool_use_id: str,
        result: Any
    ) -> Dict[str, Any]:
        """Format tool execution result for Bedrock Converse"""
        return {
            "role": "user",
            "content": [
                {
                    "toolUseId": tool_use_id,
                    "toolName": tool_name,
                    "content": json.dumps(result) if not isinstance(result, str) else result
                }
            ]
        }


def get_bedrock_client():
    """Factory function for BedrockClient"""
    return BedrockClient()
