import re
import os
from typing import Any, Optional
from pathlib import Path

class SecurityManager:
    """Handles security-related tasks: secret redaction and input validation"""
    
    # Patterns for common API keys
    SECRET_PATTERNS = [
        re.compile(r"sk-[a-zA-Z0-9]{32,}"), # OpenAI-style
        re.compile(r"sk-ant-api03-[a-zA-Z0-9\-_]{90,}"), # Anthropic-style
        re.compile(r"AIza[0-9A-Za-z-_]{35}"), # Google-style
    ]

    @classmethod
    def redact_secrets(cls, text: str) -> str:
        """Removes potential API keys from a string"""
        if not text:
            return text
        
        redacted_text = text
        for pattern in cls.SECRET_PATTERNS:
            redacted_text = pattern.sub("[REDACTED]", redacted_text)
        return redacted_text

    @classmethod
    def validate_path(cls, base_dir: Path, requested_path: str) -> Optional[Path]:
        """
        Prevents path traversal attacks by ensuring the requested path 
        is within the base directory.
        """
        try:
            # Resolve absolute paths
            base_abs = base_dir.resolve()
            target_abs = (base_dir / requested_path).resolve()
            
            if base_abs in target_abs.parents or base_abs == target_abs:
                return target_abs
        except Exception:
            pass
        return None

    @classmethod
    def sanitize_input(cls, text: str) -> str:
        """Basic sanitization of input to prevent simple injection"""
        # This is a basic implementation. In a real system, 
        # we'd use a library like bleach or similar.
        if not text:
            return text
        # Remove null bytes and common injection characters
        return text.replace("\x00", "").replace(";", "").replace("`", "")
