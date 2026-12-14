import os
import json
import pytest
from pathlib import Path
from pasl.core.config import Config, ConfigManager

def test_config_defaults():
    # Test that default values are applied when no config file exists
    manager = ConfigManager(config_path=Path("non_existent.json"))
    config = manager.load()
    assert config.home_dir == str(Path.home() / ".personal-ai")
    assert config.port == 1567

def test_config_load_file(tmp_path):
    # Test loading config from a file
    config_file = tmp_path / "config.json"
    data = {"port": 8080, "home_dir": "/tmp/pasl_home"}
    config_file.write_text(json.dumps(data))
    
    manager = ConfigManager(config_path=config_file)
    config = manager.load()
    assert config.port == 8080
    assert config.home_dir == "/tmp/pasl_home"

def test_config_env_override(tmp_path, monkeypatch):
    # Test that environment variables override file settings
    config_file = tmp_path / "config.json"
    data = {"port": 8080}
    config_file.write_text(json.dumps(data))
    
    monkeypatch.setenv("PASL_PORT", "9090")
    
    manager = ConfigManager(config_path=config_file)
    config = manager.load()
    assert config.port == 9090

def test_config_invalid_type(tmp_path):
    # Test validation failure for incorrect types
    config_file = tmp_path / "config.json"
    data = {"port": "not-a-number"}
    config_file.write_text(json.dumps(data))
    
    manager = ConfigManager(config_path=config_file)
    with pytest.raises(Exception):
        manager.load()
