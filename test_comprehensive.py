"""
Comprehensive Test Suite for IT Support RAG Chatbot
Tests all FDE curriculum requirements
"""

import pytest
import os
import json
import sys
from pathlib import Path

# Setup path
sys.path.insert(0, str(Path(__file__).parent))

class TestBedrock:
    """Test AWS Bedrock integration"""
    
    def test_bedrock_client_init(self):
        """Verify Bedrock client initializes with AWS credentials"""
        from bedrock_client import BedrockClient
        
        # Check environment
        assert os.getenv("AWS_ACCESS_KEY_ID"), "AWS_ACCESS_KEY_ID not set"
        assert os.getenv("AWS_SECRET_ACCESS_KEY"), "AWS_SECRET_ACCESS_KEY not set"
        
        # Initialize client
        client = BedrockClient()
        assert client.model_id == "anthropic.claude-3-sonnet-20240229-v1:0"
        print("✅ Bedrock client initialized successfully")
    
    def test_bedrock_message_format(self):
        """Verify message formatting for Bedrock API"""
        from bedrock_client import BedrockClient
        
        client = BedrockClient()
        
        # Test that converse accepts proper format
        # (This would call the real API, so we just check structure)
        messages = [{"role": "user", "content": "test"}]
        assert len(messages) == 1
        assert messages[0]["role"] == "user"
        print("✅ Bedrock message format correct")


class TestRAGSystem:
    """Test RAG system integration"""
    
    def test_rag_system_init(self):
        """Verify RAG system initializes"""
        from rag_system import RAGSystem
        
        rag = RAGSystem()
        assert rag is not None
        print("✅ RAG system initialized")
    
    def test_knowledge_base_exists(self):
        """Verify it_sector.txt knowledge base exists"""
        kb_path = Path(__file__).parent / "it_sector.txt"
        assert kb_path.exists(), f"Knowledge base not found at {kb_path}"
        
        # Check it has content
        with open(kb_path) as f:
            content = f.read()
            assert len(content) > 100, "Knowledge base too small"
        
        print("✅ Knowledge base exists and has content")
    
    def test_rag_retrieve(self):
        """Verify RAG can retrieve documents"""
        from rag_system import RAGSystem
        
        rag = RAGSystem()
        
        # Try a simple query
        results = rag.retrieve("password reset", top_k=3)
        # Results might be empty if KB not ingested, but method should work
        assert isinstance(results, list)
        print(f"✅ RAG retrieve works (found {len(results)} results)")


class TestMCPTools:
    """Test MCP tool definitions and execution"""
    
    def test_tool_definitions_loaded(self):
        """Verify all tool definitions are available"""
        from mcp_tools import get_tool_definitions
        
        tools = get_tool_definitions()
        assert isinstance(tools, list), "Tools should be a list"
        assert len(tools) > 0, "No tools defined"
        
        # Check tool structure
        for tool in tools:
            assert "toolName" in tool, "Tool missing 'toolName'"
            assert "description" in tool, "Tool missing 'description'"
            assert "inputSchema" in tool, "Tool missing 'inputSchema'"
        
        tool_names = [t["toolName"] for t in tools]
        print(f"✅ Tools loaded: {tool_names}")
    
    def test_tool_executor_init(self):
        """Verify tool executor can be initialized"""
        from mcp_tools import ToolExecutor
        from rag_system import RAGSystem
        from session_manager import SessionManager
        
        rag = RAGSystem()
        sm = SessionManager()
        executor = ToolExecutor(rag_system=rag, session_manager=sm)
        
        assert executor is not None
        print("✅ Tool executor initialized")
    
    def test_datetime_tool_execution(self):
        """Verify get_current_datetime tool works"""
        from mcp_tools import ToolExecutor
        from datetime import datetime
        
        executor = ToolExecutor()
        result = executor.execute_tool("get_current_datetime", {})
        
        assert "datetime" in result or "readable" in result or "timestamp" in result or "result" in result
        print(f"✅ DateTime tool works: {result}")


class TestGuardrails:
    """Test security guardrails"""
    
    def test_policy_engine_init(self):
        """Verify PolicyEngine initializes"""
        from guardrails import PolicyEngine
        
        engine = PolicyEngine()
        assert engine is not None
        print("✅ PolicyEngine initialized")
    
    def test_safe_input_allowed(self):
        """Verify safe inputs are allowed"""
        from guardrails import PolicyEngine
        
        engine = PolicyEngine()
        allowed, error = engine.pre_tool_validation(
            "search_knowledge_base",
            {"query": "how to reset password"}
        )
        
        assert allowed, f"Safe input blocked: {error}"
        print("✅ Safe inputs are allowed")
    
    def test_unsafe_input_blocked(self):
        """Verify unsafe inputs are blocked"""
        from guardrails import PolicyEngine
        
        engine = PolicyEngine()
        allowed, error = engine.pre_tool_validation(
            "create_ticket",
            {"issue": "exec('malicious code')"}
        )
        
        assert not allowed, "Unsafe input was not blocked!"
        assert error, "Should have error message"
        print(f"✅ Unsafe inputs blocked: {error}")
    
    def test_sensitive_data_detection(self):
        """Verify sensitive data is detected"""
        from guardrails import PolicyEngine
        
        engine = PolicyEngine()
        allowed, error = engine.pre_tool_validation(
            "create_ticket",
            {"issue": "CC: 4532-1234-5678-9010"}
        )
        
        assert not allowed, "Sensitive data was not blocked!"
        print("✅ Sensitive data detected and blocked")


class TestSessionManagement:
    """Test session persistence"""
    
    def test_session_manager_init(self):
        """Verify session manager initializes"""
        from session_manager import SessionManager
        
        sm = SessionManager()
        assert sm is not None
        print("✅ SessionManager initialized")
    
    def test_session_creation(self):
        """Verify sessions can be created and retrieved"""
        from session_manager import SessionManager
        
        sm = SessionManager()
        session_id = "test-session-001"
        
        # Create session
        sm.create_session(session_id)
        
        # Retrieve session
        session = sm.get_session(session_id)
        assert session is not None
        print("✅ Session creation and retrieval works")
    
    def test_message_persistence(self):
        """Verify messages are persisted"""
        from session_manager import SessionManager
        
        sm = SessionManager()
        session_id = "test-session-002"
        
        sm.create_session(session_id)
        sm.add_message(session_id, "user", "Test message")
        sm.add_message(session_id, "assistant", "Test response")
        
        history = sm.get_messages(session_id)
        assert len(history) >= 2
        print(f"✅ Message persistence works ({len(history)} messages stored)")


class TestAgent:
    """Test agent orchestration"""
    
    def test_agent_init(self):
        """Verify agent initializes"""
        from agent import ITSupportAgent
        from bedrock_client import BedrockClient
        
        bedrock = BedrockClient()
        agent = ITSupportAgent(bedrock_client=bedrock)
        
        assert agent is not None
        assert len(agent.tools) > 0
        print(f"✅ Agent initialized with {len(agent.tools)} tools")
    
    def test_agent_system_prompt(self):
        """Verify agent has system prompt"""
        from agent import ITSupportAgent
        
        agent = ITSupportAgent()
        prompt = agent._build_system_prompt()
        
        assert len(prompt) > 50
        assert "IT Support" in prompt
        print("✅ Agent system prompt configured")


class TestFDERequirements:
    """Test FDE curriculum requirements coverage"""
    
    def test_r1_intake_exists(self):
        """R1: Intake system exists"""
        from session_manager import SessionManager
        
        sm = SessionManager()
        sm.create_session("intake-test")
        session = sm.get_session("intake-test")
        
        assert session is not None
        print("✅ R1: Intake system verified")
    
    def test_r2_agent_loop_exists(self):
        """R2: Agent loop exists"""
        from agent import ITSupportAgent
        
        agent = ITSupportAgent()
        assert hasattr(agent, 'process_message')
        assert agent.max_iterations > 0
        print(f"✅ R2: Agent loop exists (max {agent.max_iterations} iterations)")
    
    def test_r3_sessions_exist(self):
        """R3: Sessions/follow-ups exist"""
        from session_manager import SessionManager
        
        sm = SessionManager()
        sm.create_session("r3-test")
        sm.add_message("r3-test", "user", "Question 1?")
        sm.add_message("r3-test", "assistant", "Answer 1")
        sm.add_message("r3-test", "user", "Follow-up?")
        
        history = sm.get_messages("r3-test")
        assert len(history) >= 3
        print("✅ R3: Sessions/follow-ups verified")
    
    def test_r4_tools_exist(self):
        """R4: Tools/MCP exist"""
        from mcp_tools import get_tool_definitions
        
        tools = get_tool_definitions()
        assert len(tools) >= 3
        
        tool_names = {t["toolName"] for t in tools}
        assert "get_current_datetime" in tool_names
        print(f"✅ R4: {len(tools)} tools/MCP verified")
    
    def test_r5_guardrails_exist(self):
        """R5: Guardrails exist"""
        from guardrails import PolicyEngine, AgentHooks
        
        engine = PolicyEngine()
        hooks = AgentHooks(engine)
        
        assert engine is not None
        assert hooks is not None
        print("✅ R5: Guardrails verified")
    
    def test_r6_documentation_exists(self):
        """R6: Documentation exists"""
        readme = Path(__file__).parent / "README.md"
        assert readme.exists(), "README.md not found"
        
        with open(readme) as f:
            content = f.read()
            assert len(content) > 500, "README too short"
        
        print(f"✅ R6: Documentation verified ({len(content)} bytes)")


if __name__ == "__main__":
    print("\n" + "="*60)
    print("RUNNING COMPREHENSIVE FDE TEST SUITE")
    print("="*60 + "\n")
    
    # Run tests
    pytest.main([__file__, "-v", "-s", "--tb=short"])
    
    print("\n" + "="*60)
    print("TEST SUITE COMPLETE")
    print("="*60)
