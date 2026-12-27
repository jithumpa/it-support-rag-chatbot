"""Guardrails & Security - Policy enforcement"""
import logging, re
from typing import Dict, Any, Tuple, Optional

logger = logging.getLogger(__name__)

class PolicyEngine:
    UNSAFE_PATTERNS = [r"exec\s*\(", r"eval\s*\(", r"__import__", r"subprocess", r"os\.system", r"rm\s+-rf"]
    SENSITIVE_PATTERNS = {
        "credit_card": r"\b(?:\d{4}[-\s]?){3}\d{4}\b",
        "ssn": r"\b\d{3}-\d{2}-\d{4}\b",
        "api_key": r"(?:api[_-]?key|apikey)[\s=]+['\"]?[a-zA-Z0-9_-]{20,}",
        "aws_key": r"AKIA[0-9A-Z]{16}"
    }
    
    @classmethod
    def pre_tool_validation(cls, tool_name: str, arguments: Dict) -> Tuple[bool, Optional[str]]:
        args_str = str(arguments).lower()
        for pattern in cls.UNSAFE_PATTERNS:
            if re.search(pattern, args_str, re.IGNORECASE):
                return False, f"Unsafe pattern detected in {tool_name}"
        
        for key, pattern in cls.SENSITIVE_PATTERNS.items():
            if re.search(pattern, str(arguments), re.IGNORECASE):
                return False, f"Sensitive data ({key}) detected"
        
        logger.info(f"✅ Pre-tool validation passed: {tool_name}")
        return True, None
    
    @classmethod
    def post_tool_validation(cls, tool_name: str, arguments: Dict, result: Dict) -> Dict:
        logger.info(f"📝 Post-tool hook: {tool_name}")
        return result

class AgentHooks:
    def __init__(self, policy_engine=None):
        self.policy_engine = policy_engine or PolicyEngine()
    
    def pre_tool_use(self, tool_name: str, arguments: Dict) -> bool:
        is_allowed, error = self.policy_engine.pre_tool_validation(tool_name, arguments)
        if not is_allowed:
            logger.warning(f"🛑 Pre-tool hook blocked {tool_name}: {error}")
            return False
        return True
    
    def post_tool_use(self, tool_name: str, arguments: Dict, result: Dict) -> Dict:
        return self.policy_engine.post_tool_validation(tool_name, arguments, result)

def get_policy_engine():
    return PolicyEngine()

def get_agent_hooks(policy_engine=None):
    return AgentHooks(policy_engine)
