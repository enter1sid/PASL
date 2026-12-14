import pytest
from pathlib import Path
from pasl.core.security import SecurityManager

def test_redact_secrets():
    # OpenAI key
    text = "My key is sk-123456789012345678901234567890123456"
    assert "[REDACTED]" in SecurityManager.redact_secrets(text)
    
    # Anthropic key
    text_ant = "Key: sk-ant-api03-1234567890abcdefghijklmnopqrstuvwxyz1234567890abcdefghijklmnopqrstuvwxyz1234567890abcdefghijklmnopqrstuvwxyz"
    assert "[REDACTED]" in SecurityManager.redact_secrets(text_ant)

def test_redact_secrets_clean():
    text = "This is a normal sentence."
    assert SecurityManager.redact_secrets(text) == text

def test_validate_path_success(tmp_path):
    subdir = tmp_path / "data"
    subdir.mkdir()
    result = SecurityManager.validate_path(tmp_path, "data/file.txt")
    assert result is not None
    assert result == tmp_path / "data" / "file.txt"

def test_validate_path_traversal(tmp_path):
    result = SecurityManager.validate_path(tmp_path, "../etc/passwd")
    assert result is None

def test_sanitize_input():
    text = "Hello; DROP TABLE users; --"
    sanitized = SecurityManager.sanitize_input(text)
    assert ";" not in sanitized
    assert "Hello DROP TABLE users --" in sanitized
