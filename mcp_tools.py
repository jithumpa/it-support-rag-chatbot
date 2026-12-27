"""
MCP Tools Definition - FastAPI REST Server Integration
Implements tool execution by calling FastAPI endpoints
Provides fallback mock responses when server is unavailable
"""

import json
import logging
import requests
from typing import Dict, Any, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

# FastAPI REST Server endpoint
TICKET_SERVER_URL = "http://localhost:8000"
REQUEST_TIMEOUT = 5


# Tool Definitions in JSON Schema format for Bedrock Converse API
MCP_TOOLS = [
    {
        "toolName": "search_knowledge_base",
        "description": "Search the IT knowledge base for information about IT issues, solutions, and best practices",
        "inputSchema": {
            "json": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search query to find relevant IT documentation"
                    },
                    "max_results": {
                        "type": "integer",
                        "description": "Maximum number of results to return (default: 5)",
                        "default": 5
                    },
                    "include_citations": {
                        "type": "boolean",
                        "description": "Whether to include source citations",
                        "default": True
                    }
                },
                "required": ["query"]
            }
        }
    },
    {
        "toolName": "create_ticket",
        "description": "Create a new IT support ticket for tracking issues",
        "inputSchema": {
            "json": {
                "type": "object",
                "properties": {
                    "issue": {
                        "type": "string",
                        "description": "Brief description of the IT issue"
                    },
                    "description": {
                        "type": "string",
                        "description": "Detailed description of the problem"
                    },
                    "priority": {
                        "type": "string",
                        "enum": ["Low", "Medium", "High", "Critical"],
                        "description": "Priority level of the ticket"
                    }
                },
                "required": ["issue"]
            }
        }
    },
    {
        "toolName": "get_ticket_status",
        "description": "Check the status and details of an existing support ticket",
        "inputSchema": {
            "json": {
                "type": "object",
                "properties": {
                    "ticket_id": {
                        "type": "string",
                        "description": "The ticket ID to look up"
                    }
                },
                "required": ["ticket_id"]
            }
        }
    },
    {
        "toolName": "search_web",
        "description": "Search the web for additional information",
        "inputSchema": {
            "json": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search query"
                    }
                },
                "required": ["query"]
            }
        }
    },
    {
        "toolName": "get_current_datetime",
        "description": "Get the current date and time for reference",
        "inputSchema": {
            "json": {
                "type": "object",
                "properties": {
                    "timezone": {
                        "type": "string",
                        "description": "Timezone for the datetime (default: UTC)",
                        "default": "UTC"
                    }
                }
            }
        }
    }
]


class ToolExecutor:
    """Executes MCP tools by calling FastAPI REST endpoints"""

    def __init__(self, rag_system=None, mcp_server=None, session_manager=None):
        """
        Initialize tool executor
        
        Args:
            rag_system: RAG system for knowledge base search
            mcp_server: MCP server instance (for reference)
            session_manager: Session manager for logging
        """
        self.rag_system = rag_system
        self.mcp_server = mcp_server
        self.session_manager = session_manager

    def execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute a tool by calling FastAPI REST endpoints
        Falls back to mock data if server is unavailable
        
        Args:
            tool_name: Name of the tool to execute
            arguments: Tool arguments
            
        Returns:
            Tool execution result
        """
        logger.info(f"Executing tool: {tool_name}")

        try:
            if tool_name == "search_knowledge_base":
                return self._search_knowledge_base(arguments)
            elif tool_name == "create_ticket":
                return self._create_ticket(arguments)
            elif tool_name == "get_ticket_status":
                return self._get_ticket_status(arguments)
            elif tool_name == "get_current_datetime":
                return self._get_current_datetime(arguments)
            elif tool_name == "search_web":
                return self._search_web(arguments)
            else:
                return {"error": f"Unknown tool: {tool_name}"}

        except Exception as e:
            logger.error(f"Tool execution error for {tool_name}: {str(e)}")
            return {"error": str(e)}

    def _search_knowledge_base(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """
        Search the IT knowledge base using RAG system
        
        Args:
            arguments: {"query": str, "max_results": int (optional), "include_citations": bool (optional)}
            
        Returns:
            Search results with citations
        """
        query = arguments.get("query", "")
        max_results = arguments.get("max_results", 5)
        include_citations = arguments.get("include_citations", True)

        if not query:
            return {"error": "Search query is required", "results": [], "count": 0}

        try:
            # Use RAG system to search
            if self.rag_system:
                results = self.rag_system.search(query, max_results=max_results)
                logger.info(f"✅ Knowledge base search: found {len(results)} results for '{query}'")
                
                if include_citations:
                    formatted_results = [
                        {"content": r.get("content", ""), "source": r.get("source", "Unknown")}
                        for r in results
                    ]
                else:
                    formatted_results = [r.get("content", "") for r in results]
                
                return {
                    "query": query,
                    "count": len(formatted_results),
                    "results": formatted_results,
                    "source": "RAG Knowledge Base"
                }
            else:
                logger.warning("RAG system not available, returning empty results")
                return {"query": query, "count": 0, "results": [], "source": "RAG (unavailable)"}

        except Exception as e:
            logger.error(f"Knowledge base search error: {str(e)}")
            return {"error": f"Search failed: {str(e)}", "results": [], "count": 0}

    def _create_ticket(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a support ticket via FastAPI REST endpoint
        
        Args:
            arguments: {"issue": str, "description": str (optional), "priority": str (optional)}
            
        Returns:
            Created ticket details
        """
        issue = arguments.get("issue", "")
        description = arguments.get("description", "")
        priority = arguments.get("priority", "Medium")

        if not issue:
            return {"error": "Issue description is required"}

        try:
            # Try to call FastAPI server
            response = requests.post(
                f"{TICKET_SERVER_URL}/tickets/",
                json={
                    "issue": issue,
                    "description": description,
                    "priority": priority,
                },
                timeout=REQUEST_TIMEOUT,
            )

            if response.status_code == 200:
                result = response.json()
                logger.info(f"✅ Ticket created via FastAPI: {result.get('ticket_id')}")
                return result
            else:
                logger.error(f"FastAPI server error: {response.status_code}")
                return self._create_ticket_fallback(issue, description, priority)

        except requests.exceptions.ConnectionError:
            logger.warning("FastAPI server not available, using fallback")
            return self._create_ticket_fallback(issue, description, priority)
        except Exception as e:
            logger.error(f"Ticket creation error: {str(e)}")
            return self._create_ticket_fallback(issue, description, priority)

    def _create_ticket_fallback(self, issue: str, description: str, priority: str) -> Dict[str, Any]:
        """Fallback ticket creation when FastAPI is unavailable"""
        ticket_id = f"TKT-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        now = datetime.now().isoformat()
        
        logger.info(f"⚠️ Using fallback for ticket creation: {ticket_id}")
        
        return {
            "ticket_id": ticket_id,
            "issue": issue,
            "description": description,
            "priority": priority,
            "status": "OPEN",
            "created_at": now,
            "updated_at": now,
            "note": "Created in fallback mode (FastAPI server unavailable)"
        }

    def _get_ticket_status(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """
        Get ticket status via FastAPI REST endpoint
        
        Args:
            arguments: {"ticket_id": str}
            
        Returns:
            Ticket details
        """
        ticket_id = arguments.get("ticket_id", "")

        if not ticket_id:
            return {"error": "Ticket ID is required"}

        try:
            # Try to call FastAPI server
            response = requests.get(
                f"{TICKET_SERVER_URL}/tickets/{ticket_id}",
                timeout=REQUEST_TIMEOUT,
            )

            if response.status_code == 200:
                result = response.json()
                logger.info(f"✅ Ticket status retrieved via FastAPI: {ticket_id}")
                return result
            elif response.status_code == 404:
                return {"error": f"Ticket {ticket_id} not found"}
            else:
                logger.error(f"FastAPI server error: {response.status_code}")
                return self._get_ticket_status_fallback(ticket_id)

        except requests.exceptions.ConnectionError:
            logger.warning("FastAPI server not available, using fallback")
            return self._get_ticket_status_fallback(ticket_id)
        except Exception as e:
            logger.error(f"Get ticket status error: {str(e)}")
            return self._get_ticket_status_fallback(ticket_id)

    def _get_ticket_status_fallback(self, ticket_id: str) -> Dict[str, Any]:
        """Fallback ticket status when FastAPI is unavailable"""
        logger.info(f"⚠️ Using fallback for ticket status: {ticket_id}")
        
        return {
            "ticket_id": ticket_id,
            "status": "OPEN",
            "note": "Retrieved in fallback mode (FastAPI server unavailable)"
        }

    def _get_current_datetime(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """
        Get current date and time
        
        Args:
            arguments: {"timezone": str (optional)}
            
        Returns:
            Current datetime in ISO format and readable format
        """
        timezone = arguments.get("timezone", "UTC")
        now = datetime.now()

        return {
            "datetime": now.isoformat(),
            "readable": now.strftime("%Y-%m-%d %H:%M:%S"),
            "timezone": timezone,
            "timestamp": now.timestamp()
        }

    def _search_web(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """
        Search the web
        
        Args:
            arguments: {"query": str}
            
        Returns:
            Search results (requires external API integration)
        """
        query = arguments.get("query", "")

        if not query:
            return {"error": "Search query is required", "results": []}

        logger.info(f"Web search requested: {query}")
        
        # Placeholder for web search - would require API key
        return {
            "query": query,
            "results": [],
            "note": "Web search API integration required (not implemented)",
            "suggestion": "Consider integrating Brave Search, Google Custom Search, or similar"
        }


def get_tool_definitions():
    """Get MCP tool definitions"""
    return MCP_TOOLS
